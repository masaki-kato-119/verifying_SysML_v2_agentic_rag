"""変更の提案（F6）: viewer/proposals.py、viewer/backend/propose.py と、その API。"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from sysml_v2_checker_advanced.text_edit import Edit
from viewer.backend import propose as propose_module
from viewer.backend.app import app
from viewer.proposals import (
    ProposalError,
    build_request,
    match_nodes,
    preview,
    read_proposals,
)

client = TestClient(app)

MODEL = """package Plant {
    private import ScalarValues::*;
    // 水をくみ上げる
    part def Pump { attribute level : Real = 1.0; port outlet; }
    part def Tank { port inlet; }
    part plant {
        part pump : Pump;
        part tank : Tank;
        connect pump.outlet to tank.inlet;
        attribute total : Real = pump.level;
    }
}
"""
RENAME = {"op": "rename", "target": "$root::Pump", "name": "WaterPump"}
BAD_TYPE = {"op": "insert", "parent": "$root::Tank", "text": "attribute size : Nope;"}
DELETE = {"op": "delete", "target": "$root::plant::total"}
MISSING = {"op": "delete", "target": "$root::nope"}


def _all(*changes, text=MODEL, **options):
    return preview(text, changes, range(len(changes)), **options)


# --- 提案を読む ---

@pytest.mark.parametrize("wrap", ["{}", "こうします。\n```json\n{}\n```\n以上", "案: {} です"])
def test_read_a_proposal(wrap):
    answer = json.dumps({"title": "案", "summary": "s", "changes": [{**DELETE, "reason": "不要"}]}, ensure_ascii=False)
    assert read_proposals(wrap.replace("{}", answer)) == [
        {"title": "案", "summary": "s", "changes": [{"reason": "不要", "change": DELETE}]}]


def test_read_several_proposals_and_a_bare_list():
    two = json.dumps({"proposals": [{"title": "A", "changes": [DELETE]}, {"changes": [RENAME]}]})
    assert [p["title"] for p in read_proposals(two)] == ["A", "提案 2"]
    assert read_proposals(json.dumps([DELETE, RENAME]))[0]["changes"][1]["change"] == RENAME


@pytest.mark.parametrize("answer", ["", "できません", "{\"title\": \"x\"}", "{\"changes\": []}", "[1]", "[]", "{\"changes\": [1]}"])
def test_read_errors(answer):
    with pytest.raises(ProposalError):
        read_proposals(answer)


# --- 選んだ変更だけを当てる ---

def test_only_the_selected_changes_are_applied():
    changes = [RENAME, BAD_TYPE, DELETE]
    r = preview(MODEL, changes, [2])
    assert r["text"] == MODEL.replace("        attribute total : Real = pump.level;\n", "")
    assert preview(MODEL, changes, [])["text"] == MODEL
    both = preview(MODEL, changes, [0, 2])["text"]
    assert "WaterPump" in both and "total" not in both and "size" not in both


def test_finding_changes():
    findings = _all(BAD_TYPE)["findings"]
    assert (findings["before"], findings["after"], len(findings["added"]), findings["removed"]) == (0, 1, 1, [])
    broken = _all(BAD_TYPE)["text"]
    fixed = _all({"op": "delete", "target": "$root::Tank::size"}, text=broken)["findings"]
    assert (len(fixed["removed"]), fixed["added"]) == (1, [])
    # 文面に出る名前が変わっても、同じ指摘は増減に入れない
    text = "package P { part def A { attribute x : Nope; } part a : A { attribute :>> nope; } }"
    renamed = _all({"op": "rename", "target": "$root::A", "name": "B"}, text=text)["findings"]
    assert (renamed["before"], renamed["removed"], renamed["added"]) == (renamed["after"], [], [])


def test_errors_name_the_change_in_the_whole_list():
    r = preview(MODEL, [RENAME, DELETE, {"op": "delete", "target": "$root::plant"}], [1, 2])
    assert "変更 3 と変更 2 の範囲が重なっています" in r["error"]
    assert "変更 3: op は" in preview(MODEL, [RENAME, DELETE, {"op": "x"}], [2])["error"]
    assert "ありません" in _all(MISSING)["error"]
    # 要素の名前に「変更 N」が入っていても、番号とみなさない
    named = preview(MODEL, [RENAME, {"op": "delete", "target": "変更 1: 変更 99"}], [1])
    assert named["error"] == "要素 '変更 1: 変更 99' がありません"
    assert "構文エラー" in _all(DELETE, text="package P { part def }")["error"]


def test_changes_outside_the_selected_elements():
    r = _all(RENAME, BAD_TYPE, DELETE, MISSING, element_ids=["$root::plant"])
    assert r["outside_scope"] == [0, 1]
    assert _all(RENAME)["outside_scope"] == []


# --- 差分の図 ---

def _status(*changes, view_type="structure", text=MODEL):
    d = _all(*changes, view_type=view_type, text=text)["diagram"]
    return d["nodes"], d["edges"], d["svg"]


def test_diagram_marks_added_removed_and_changed():
    text = MODEL.replace("part tank : Tank;", "part tank : Tank;\n        part spare : Tank;")
    nodes, edges, svg = _status(BAD_TYPE, DELETE, {"op": "delete", "target": "$root::plant::spare"}, text=text)
    assert nodes == {"$root::Tank::size": "added", "-$root::plant::total": "removed", "-$root::plant::spare": "removed"}
    assert list(edges.values()) == ["removed"] and "feature_typing" in next(iter(edges))
    for node_id in nodes:  # 消えた要素も図に残る
        assert f'data-element-id="{node_id}"' in svg


def test_rename_is_a_change_not_a_removal():
    nodes, edges, _ = _status(RENAME)
    assert nodes == {"$root::WaterPump": "changed", "$root::plant::pump": "changed"} and edges == {}
    d = _all(RENAME, view_type="structure")["diagram"]
    assert d["before_ids"]["$root::WaterPump::level"] == "$root::Pump::level"


def test_reused_name_does_not_collide():
    # 前の A が B になり、前の B は消える: 消えた B と新しい B は、図の中で別の id
    before = {"$root": _node(0, 60), "$root::A": _node(12, 22), "$root::B": _node(24, 34)}
    after = {"$root": _node(0, 48), "$root::B": _node(12, 22)}
    assert match_nodes(before, after, [Edit(21, 22, "B", 0), Edit(23, 35, "", 1)]) == {
        "$root": "$root", "$root::A": "$root::B"}


def _node(start, end):
    return {"type": "part_def", "source_range": {"start_offset": start, "end_offset": end}}


def test_new_text_for_a_connection_changes_the_line_only():
    nodes, edges, _ = _status({"op": "insert", "parent": "$root::plant", "text": "connect tank.inlet to pump.outlet;"})
    # 足した接続そのもの（区画の行）と線だけ。囲む plant は変わったことにしない
    assert nodes == {"$root::plant/connect_usage#1": "added"} and list(edges.values()) == ["added"]


def test_comments_and_format_are_not_changes():
    body = "part def Pump {\n  // 別のコメント\n  attribute level : Real = 1.0;\n  port outlet;\n}"
    nodes, edges, _ = _status({"op": "replace", "target": "$root::Pump", "text": body})
    assert (nodes, edges) == ({}, {})


def test_diagram_of_another_view():
    text = "package P { state def S { state a; state b; transition t first a then b; } part def X; }"
    nodes, edges, _ = _status({"op": "delete", "target": "$root::S::t"}, {"op": "delete", "target": "$root::X"},
                              view_type="state_machine", text=text)
    assert nodes == {} and list(edges.values()) == ["removed"]


def test_elements_that_only_come_into_view_are_not_added():
    # 検証ビュー: level を消すと、それを使う total に指摘が付き、前からある要素が図に入ってくる
    delete = {"op": "delete", "target": "$root::Pump::level"}
    before = client.post("/api/model", json={"text": MODEL, "view_type": "verification"}).json()["graph_ir"]["nodes"]
    d = _all(delete, view_type="verification")["diagram"]
    assert before == [] and "$root::plant::total" in d["before_ids"]
    assert "added" not in d["nodes"].values() and "added" not in d["edges"].values()


# --- 頼む ---

def test_request_lists_the_scope_and_the_text():
    request = build_request(MODEL, "容量を足す", ["$root::Tank"], ["前の案"])
    assert "- $root::Tank（part_def Tank）\n- $root::Tank::inlet" in request
    assert "- $root::Pump" not in request and MODEL in request and "- 前の案" in request
    with pytest.raises(ProposalError):
        build_request(MODEL, "x", ["$root::nope"])


class _FakeOpenAI:
    def __init__(self, answers):
        self.answers, self.seen = list(answers), []

    def __call__(self, api_key):
        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=self.create)))

    def create(self, messages, **options):
        self.seen.append([dict(m) for m in messages])
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=answer))],
                               usage=SimpleNamespace(total_tokens=100))


def _propose(monkeypatch, *answers, element_ids=()):
    fake = _FakeOpenAI(a if isinstance(a, (str, Exception)) else json.dumps({"changes": a}) for a in answers)
    monkeypatch.setenv("OPENAI_API_KEY", "dummy-key-for-test")
    monkeypatch.setattr("openai.OpenAI", fake)
    return propose_module.propose(MODEL, "変えて", element_ids), fake.seen


def test_propose_feeds_problems_back(monkeypatch):
    r, seen = _propose(monkeypatch, "できません", [MISSING], [BAD_TYPE])
    assert (r["available"], r["rounds"], r["tokens"]) == (True, 3, 300)
    assert "JSON" in seen[1][-1]["content"] and "ありません" in seen[2][-1]["content"]
    assert len(r["problems"]) == 1  # 直り切らなければ、残った問題も返す


def test_propose_stops_when_clean(monkeypatch):
    r, seen = _propose(monkeypatch, [RENAME], [DELETE], element_ids=["$root::plant"])
    assert (r["rounds"], r["problems"], r["proposal"]["changes"][0]["change"]) == (2, [], DELETE)
    assert "範囲の外" in seen[1][-1]["content"]


def test_propose_failures(monkeypatch):
    assert _propose(monkeypatch, RuntimeError("down"))[0] == {"available": False, "error": "down"}
    r, _ = _propose(monkeypatch, [BAD_TYPE], RuntimeError("down"))
    assert r["available"] and r["problems"]  # それまでの提案は捨てない
    monkeypatch.delenv("OPENAI_API_KEY")
    assert "OPENAI_API_KEY" in propose_module.propose(MODEL, "x")["error"]


# --- API ---

def test_api():
    body = {"text": MODEL, "changes": [RENAME, DELETE], "selected": [1], "view_type": "structure",
            "pinned_positions": {"$root::Pump": {"x": 300, "y": 20}}}
    r = client.post("/api/proposal/preview", json=body).json()
    assert r["error"] is None and "total" not in r["text"] and r["diagram"]["svg"].startswith("<svg")
    assert client.post("/api/proposal/preview", json={**body, "selected": [2]}).json()["error"]
    assert client.post("/api/proposal/preview", json={**body, "selected": [-1]}).json()["error"]
    assert "view_type" in client.post("/api/proposal/preview", json={**body, "view_type": "x"}).json()["error"]
    assert client.post("/api/proposal/read", json={"answer": "x"}).json()["error"]
    assert len(client.post("/api/proposal/read", json={"answer": json.dumps([DELETE])}).json()["proposals"]) == 1
    asked = client.post("/api/proposal/request", json={"text": MODEL, "intent": "足す"}).json()
    assert asked["error"] is None and "足す" in asked["request"]
