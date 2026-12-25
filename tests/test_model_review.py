"""書く → 検証 → 直すの流れ（F4: model_review.py、pilot_client.py、MCP の 3 つのツールとプロンプト）。"""

import json
import re
import sys
from pathlib import Path

import pytest

from sysml_v2_checker_advanced import mcp_server, model_review, pilot_client
from sysml_v2_checker_advanced.pilot_client import PilotClient, PilotError
from sysml_v2_checker_advanced.syntax_hints import RESERVED_WORDS, hint_for_error

GOOD = """package Good {
    private import ScalarValues::*;
    part def Pump { attribute level : Real; }
}
"""
BAD_IMPORT = GOOD.replace("private import", "import").replace("package Good", "package Bad")
UNKNOWN_TYPE = GOOD.replace(": Real", ": Reel").replace("package Good", "package Unknown")
LITERAL = """package Lit {
    private import ScalarValues::*;
    part def Agv { attribute mass : Real; }
    requirement def MassReq { subject a : Agv; attribute limit : Real; require constraint { a.mass <= limit } }
    requirement massReq : MassReq;
    verification def Check {
        subject a : Agv;
        objective { verify massReq; }
        attribute passed : Boolean = a.mass <= 250;
    }
}
"""


@pytest.fixture(autouse=True)
def no_pilot(monkeypatch):
    monkeypatch.delenv(pilot_client.ENV, raising=False)


def write(folder: Path, **files: str) -> str:
    for name, text in files.items():
        (folder / f"{name}.sysml").write_text(text, encoding="utf-8")
    return str(folder)


class FakePilot:
    """validate_folder が決まった答えを返す（答えが例外なら投げる）。"""

    def __init__(self, *answers):
        self.answers = list(answers)

    def validate_folder(self, directory):
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


def review(folder, pilot=None, **kw):
    return model_review.review_folder(
        folder, lambda text, others: mcp_server._lint_result(text, others, None, folder), pilot, **kw)


def issue(line, message, syntax=False, **kw):
    return {"severity": "error", "line": line, "syntax_error": syntax, "message": message, **kw}


# ---------------------------------------------------------------- 検証のまとめ

def test_clean_model_is_done(tmp_path):
    r = mcp_server.review_sysml_model(write(tmp_path, Good=GOOD))
    assert (r["success"], r["status"], r["stop_reason"], r["round"]) == (True, "done", "clean", 1)
    assert r["problems"] == [] and r["pilot"]["used"] is False


def test_lint_part_agrees_with_lint_sysml_file(tmp_path):
    """パースを 1 回で済ませても、lint_sysml_file に directory を渡したときと同じ指摘を使う。"""
    folder = write(tmp_path, Good=GOOD, Bad=BAD_IMPORT, Unknown=UNKNOWN_TYPE)
    files = model_review.load_folder(tmp_path)
    for f in files:
        ours = mcp_server._lint_result(f.text, model_review._others(files, f), None, folder)
        theirs = mcp_server.lint_sysml_file(str(tmp_path / f.name), folder)
        assert ours["issues"] == theirs["issues"]


def test_bare_import_is_one_problem_and_its_cascade_is_counted(tmp_path):
    r = mcp_server.review_sysml_model(write(tmp_path, Bad=BAD_IMPORT, Bad2=BAD_IMPORT.replace("Bad", "Bad2")))
    assert r["status"] == "continue"
    [p] = r["problems"]
    assert (p["kind"], p["count"]) == ("syntax", 2)
    assert {x["file"] for x in p["places"]} == {"Bad.sysml", "Bad2.sysml"}
    assert p["places"][0]["source"] == "import ScalarValues::*;"
    assert "private import" in p["hint"]


def test_name_that_exists_nowhere_is_not_a_cascade(tmp_path):
    r = mcp_server.review_sysml_model(write(tmp_path, Bad=BAD_IMPORT, Unknown=UNKNOWN_TYPE))
    assert any("Reel" in p["message"] for p in r["problems"])


def test_pilot_and_checker_are_merged_by_line(tmp_path):
    folder = write(tmp_path, Unknown=UNKNOWN_TYPE)
    pilot = FakePilot({"files": [{"file": "Unknown.sysml", "issues": [
        issue(3, "Couldn't resolve reference to Type 'Reel'.", hint="lookup_sysml で確かめる"),
        issue(3, "An attribute must be typed by attribute definitions.")]}]})
    r = review(folder, pilot)
    [p] = r["problems"]
    assert p["found_by"] == ["pilot", "checker"] and "lookup_sysml で" not in p["hint"]
    assert r["summary"]["errors"] == 2 and "1 件" in r["note"]


def test_import_hint_names_the_package_of_the_model(tmp_path):
    folder = write(tmp_path, Good=GOOD, User="package User {\n    part p : Pump;\n}\n")
    pilot = FakePilot({"files": [{"file": "User.sysml", "issues": [
        issue(2, "Couldn't resolve reference to Type 'Pump'.")]}]})
    assert "`private import Good::*;`" in review(folder, pilot)["problems"][0]["hint"]


def test_checker_only_error_does_not_block_done_when_pilot_is_clean(tmp_path):
    r = review(write(tmp_path, Unknown=UNKNOWN_TYPE), FakePilot({"files": []}))
    assert r["status"] == "done"
    assert [p["kind"] for p in r["problems"]] == ["checker_only"]


def test_pilot_failure_falls_back_to_the_checker(tmp_path):
    r = review(write(tmp_path, Unknown=UNKNOWN_TYPE), FakePilot(PilotError("時間切れ")))
    assert r["success"] and r["pilot"]["used"] is False and "時間切れ" in r["pilot"]["reason"]
    assert r["problems"][0]["kind"] == "model"


def test_errors_of_the_call(tmp_path):
    assert mcp_server.review_sysml_model(str(tmp_path / "none"))["success"] is False
    assert mcp_server.review_sysml_model(str(tmp_path))["success"] is False  # .sysml が無い
    assert mcp_server.review_sysml_model(write(tmp_path, Good=GOOD), max_rounds=0)["success"] is False


# ---------------------------------------------------------------- 往復と止める条件

def test_rounds_progress_and_finish(tmp_path):
    folder = write(tmp_path, M=BAD_IMPORT)
    assert review(folder)["round"] == 1
    write(tmp_path, M=GOOD)
    r = review(folder)
    assert (r["round"], r["status"], r["summary"]["fixed_since_last"]) == (2, "done", 1)
    assert [h["round"] for h in r["history"]] == [1, 2]
    # 終わったあとに書き換えたら、新しい往復
    write(tmp_path, M=BAD_IMPORT)
    assert review(folder)["round"] == 1


def test_same_text_is_not_a_new_round(tmp_path):
    folder = write(tmp_path, M=BAD_IMPORT)
    for _ in range(5):
        r = review(folder)
        assert (r["round"], r["status"]) == (1, "continue")
    assert "変わっていません" in r["next_action"]


def test_stops_when_the_same_problem_stays(tmp_path):
    folder = write(tmp_path, M=UNKNOWN_TYPE)
    seen = []
    for i in range(3):
        write(tmp_path, M="\n" * i + UNKNOWN_TYPE)  # 行がずれるだけで、指摘は同じ
        seen.append(review(folder)["stop_reason"])
    assert seen == [None, None, "stalled"]


def test_stops_at_max_rounds_and_start_resets(tmp_path):
    folder = write(tmp_path, M=UNKNOWN_TYPE)
    assert review(folder, max_rounds=2)["status"] == "continue"
    write(tmp_path, M=UNKNOWN_TYPE.replace("Reel", "Reall"))
    r = review(folder)  # 上限は 1 回目の値
    assert (r["status"], r["stop_reason"], r["max_rounds"]) == ("stop", "max_rounds", 2)
    assert review(folder, start=True)["round"] == 1


def test_design_findings_get_one_round_then_stop(tmp_path):
    folder = write(tmp_path, M=LITERAL)
    r = review(folder)
    assert r["status"] == "continue" and r["summary"]["errors"] == 0
    [p] = [p for p in r["problems"] if p["kind"] == "design"]
    assert p["places"][0]["detail"] == "Check" and p["places"][0]["line"] == 6
    write(tmp_path, M=LITERAL + "\n")
    assert review(folder)["stop_reason"] == "design_only"


def test_syntax_error_in_an_exhibited_state_def_is_reported(tmp_path):
    # The recovered body holds an empty child; the design checks used to fail on it.
    folder = write(tmp_path, M="""package P {
    state def Life { entry; then a; state a; final b; }
    part def Order { exhibit state life : Life; }
}
""")
    r = review(folder)
    assert r["success"] and r["status"] == "continue"
    assert any(p["kind"] == "syntax" and p["places"][0]["line"] == 2 for p in r["problems"])


def test_broken_record_is_ignored(tmp_path):
    (tmp_path / model_review.RECORD_NAME).write_text("{", encoding="utf-8")
    assert review(write(tmp_path, M=GOOD))["round"] == 1


# ---------------------------------------------------------------- Pilot のクライアント

SERVER = """import json, sys
mode = sys.argv[1]
sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    if m["method"] == "initialize":
        result = {"protocolVersion": "2025-06-18", "capabilities": {}, "serverInfo": {"name": "f", "version": "1"}}
    elif mode == "exit":
        sys.exit(0)
    elif mode == "hang":
        continue
    else:
        print("log line", flush=True)
        data = {"ok": True, "files": [], "directory": m["params"]["arguments"]["directory"]}
        result = {"content": [{"type": "text", "text": json.dumps(data)}], "isError": mode == "error"}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": result}), flush=True)
"""


@pytest.fixture
def server(tmp_path):
    script = tmp_path / "server.py"
    script.write_text(SERVER, encoding="utf-8")
    clients = []

    def make(mode, timeout=20.0):
        clients.append(PilotClient([sys.executable, str(script), mode], timeout))
        return clients[-1]

    yield make
    for c in clients:
        c.close()


def test_pilot_client_round_trip_and_reuse(server):
    client = server("ok")
    assert client.validate_folder("フォルダ")["directory"] == "フォルダ"
    proc = client._proc
    client.validate_folder("b")
    assert client._proc is proc
    client.close()
    assert proc.poll() is not None


@pytest.mark.parametrize("mode, timeout", [("exit", 20.0), ("error", 20.0), ("hang", 3.0)])
def test_pilot_client_reports_failures(server, mode, timeout):
    client = server(mode, timeout)
    with pytest.raises(PilotError):
        client.validate_folder("a")
    # ツールのエラー応答ならサーバーは使い回し、時間切れ・終了なら止めて次に起動し直す
    assert (client._proc is None) == (mode != "error")


def test_pilot_command_from_env(monkeypatch):
    assert pilot_client.command_from_env() is None
    monkeypatch.setenv(pilot_client.ENV, '["py", "-m", "x"]')
    assert pilot_client.command_from_env() == ["py", "-m", "x"]
    monkeypatch.setenv(pilot_client.ENV, r'"C:\a b\sysml-mcp.exe"')
    assert pilot_client.command_from_env() == [r"C:\a b\sysml-mcp.exe"]
    monkeypatch.setenv(pilot_client.ENV, "[1]")
    with pytest.raises(PilotError):
        pilot_client.command_from_env()


# ---------------------------------------------------------------- 名前・手引き・案内

def test_lookup_name(tmp_path):
    r = mcp_server.lookup_sysml_name("Real")
    assert r["found"] and r["matches"][0]["import"] == "private import ScalarValues::*;"
    assert mcp_server.lookup_sysml_name("ISQ::MassValue")["matches"][0]["kind"] == "attribute def"
    r = mcp_server.lookup_sysml_name("ISQ::Mass")
    assert not r["found"] and "ISQ::MassValue" in r["similar"]
    r = mcp_server.lookup_sysml_name("Pump", write(tmp_path, Good=GOOD))
    assert {k: r["matches"][-1][k] for k in ("qname", "kind", "file", "line")} == {
        "qname": "Good::Pump", "kind": "part def", "file": "Good.sysml", "line": 3}
    assert "Pump" in mcp_server.lookup_sysml_name("Pumpp", str(tmp_path))["similar"]


def test_guide_example_is_clean(tmp_path):
    guide = mcp_server.get_sysml_writing_guide()
    files = re.findall(r"### (\w+)\.sysml\n\n```sysml\n(.*?)```", guide, flags=re.S)
    assert len(files) == 4
    r = mcp_server.review_sysml_model(write(tmp_path, **dict(files)))
    assert (r["status"], r["problems"], r["requirements"]) == ("done", [], [])


def test_guide_reserved_words_are_reserved():
    words = re.search(r"予約語（(.+?) など）", mcp_server.get_sysml_writing_guide()).group(1).split("、")
    assert set(words) <= RESERVED_WORDS and {"decide", "filter", "state"} <= set(words)


@pytest.mark.parametrize("text, line, part", [
    ("transition t\n  first a\n  then b\n  accept E;", 4, "句の順"),
    ("transition t first a then b accept E;", 1, "句の順"),
    ("return (a * b);", 1, "return : Real"),
])
def test_new_syntax_hints(text, line, part):
    assert part in hint_for_error(text.splitlines(), line)


def test_right_order_gets_no_hint():
    assert hint_for_error(["transition t first a accept E then b;"], 1) is None


def test_anonymous_redefinition_is_not_a_reserved_name():
    hint = hint_for_error(["in attribute :>> headLoss = filter.headLoss;"], 1)
    assert "`filter` は予約語" in hint
    assert "`attribute`" not in (hint_for_error(["in attribute :>> headLoss = pump.headLoss;"], 1) or "")
    assert "`frame` は予約語" in hint_for_error(["part frame :>> body;"], 1)


def test_record_is_json(tmp_path):
    review(write(tmp_path, M=BAD_IMPORT))
    data = json.loads((tmp_path / model_review.RECORD_NAME).read_text(encoding="utf-8"))
    assert data["rounds"][0]["status"] == "continue" and data["max_rounds"] == 6
