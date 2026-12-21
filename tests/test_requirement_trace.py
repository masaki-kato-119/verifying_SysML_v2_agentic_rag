"""要求の追跡（requirement_trace、linter の _check_requirement_trace・_check_verification_verdict_literal、
MCP の trace_requirements_file）のテスト（F3）。表の形は Pilot の trace_sysml と同じ。"""

from pathlib import Path

from sysml_v2_checker_advanced import mcp_server
from sysml_v2_checker_advanced.requirement_trace import Trace, unit_from_text

REQS = """package Reqs {
    private import ScalarValues::*;
    part def Agv { attribute mass : Real; }
    requirement def <'R-001'> MassReq {
        doc /* Mass limit. */
        subject a : Agv;
        attribute limit : Real;
        require constraint { a.mass <= limit }
    }
    requirement def SpeedReq;
    requirement def LonelyReq;
    requirement massReq : MassReq;
    requirement speedReq : SpeedReq;
}
"""

DESIGN = """package Design {
    private import Reqs::*;
    part agv : Agv;
    satisfy massReq by agv;
    satisfy requirement extra : SpeedReq by agv;
    verification def MassTest {
        subject a : Agv;
        objective { verify massReq; }
        return verdict : ScalarValues::Boolean = a.mass <= 250;
    }
    allocation a1 allocate agv to agv;
}
"""


def units():
    return [unit_from_text("Reqs.sysml", REQS), unit_from_text("Design.sysml", DESIGN)]


def rows(table):
    return {r["name"]: r for r in table["requirements"]}


def test_rows_and_relations():
    table = Trace(units(), targets=["Reqs.sysml"]).to_dict()
    r = rows(table)
    assert list(r) == ["MassReq", "SpeedReq", "LonelyReq", "massReq", "speedReq"]
    assert r["MassReq"]["kind"] == "definition" and r["MassReq"]["shortName"] == "R-001"
    assert r["MassReq"]["doc"] == "Mass limit."
    assert r["massReq"]["definition"] == "Reqs::MassReq" and r["massReq"]["qname"] == "Reqs::massReq"
    # 使用への satisfy は、使用とその型の定義の両方に付く
    assert [s["text"] for s in r["massReq"]["satisfiedBy"]] == ["satisfy massReq by agv"]
    assert r["MassReq"]["satisfiedBy"] == r["massReq"]["satisfiedBy"]
    assert r["massReq"]["satisfiedBy"][0] == {"text": "satisfy massReq by agv", "path": "Design.sysml", "line": 4}
    # 要求を宣言する satisfy は、型の定義の行に付く。satisfy の文は行にならない
    assert [s["text"] for s in r["SpeedReq"]["satisfiedBy"]] == ["satisfy requirement extra : SpeedReq by agv"]
    assert r["speedReq"]["satisfiedBy"] == []
    # verify は検証ケースの名前を前に付ける
    assert [v["text"] for v in r["massReq"]["verifiedBy"]] == ["MassTest: verify massReq"]
    assert table["summary"] == {"requirements": 5, "notSatisfied": ["LonelyReq", "speedReq"],
                                "notVerified": ["SpeedReq", "LonelyReq", "speedReq"]}
    assert table["allocations"] == []  # 対象のファイル（Reqs）には allocation が無い


def test_other_file_requirements_become_rows():
    table = Trace(units(), targets=["Design.sysml"]).to_dict()
    # Design が satisfy / verify する Reqs の要求（使用の型の定義）が行になる
    assert [r["name"] for r in table["requirements"]] == ["MassReq", "SpeedReq"]
    assert [a["text"] for a in table["allocations"]] == ["allocation a1 allocate agv to agv"]


def test_lint_info_and_verdict_warning(tmp_path: Path):
    (tmp_path / "Reqs.sysml").write_text(REQS, encoding="utf-8")
    (tmp_path / "Design.sysml").write_text(DESIGN, encoding="utf-8")
    r = mcp_server.lint_sysml_file(str(tmp_path / "Reqs.sysml"), str(tmp_path))
    trace = [(i["severity"], i["line"], i["message"].split("。")[0]) for i in r["issues"]
             if i["rule"] == "_check_requirement_trace"]
    # 使用のある定義（MassReq・SpeedReq）は使用の行で案内する。使用の無い LonelyReq は定義で
    assert trace == [
        ("info", 11, "要求の定義 'LonelyReq' を満たす要素が無い（この型の要求の使用も satisfy も無い）"),
        ("info", 11, "要求の定義 'LonelyReq' を検証するもの（verify）が無い"),
        ("info", 13, "要求 'speedReq' を満たす要素が無い（satisfy が無い）"),
        ("info", 13, "要求 'speedReq' を検証するもの（verify）が無い"),
    ]
    d = mcp_server.lint_sysml_file(str(tmp_path / "Design.sysml"), str(tmp_path))
    verdict = [(i["severity"], i["line"]) for i in d["issues"] if i["rule"] == "_check_verification_verdict_literal"]
    assert verdict == [("warning", 6)]


def test_verdict_by_requirement_attribute_is_fine(tmp_path: Path):
    text = DESIGN.replace("a.mass <= 250", "a.mass <= massReq.limit")
    (tmp_path / "Reqs.sysml").write_text(REQS, encoding="utf-8")
    (tmp_path / "Design.sysml").write_text(text, encoding="utf-8")
    d = mcp_server.lint_sysml_file(str(tmp_path / "Design.sysml"), str(tmp_path))
    assert not [i for i in d["issues"] if i["rule"] == "_check_verification_verdict_literal"]


def test_mcp_tool(tmp_path: Path):
    (tmp_path / "Reqs.sysml").write_text(REQS, encoding="utf-8")
    (tmp_path / "Design.sysml").write_text(DESIGN, encoding="utf-8")
    r = mcp_server.trace_requirements_file(directory=str(tmp_path))
    assert r["success"] and r["loaded"] == ["Design.sysml", "Reqs.sysml"]
    assert r["summary"]["requirements"] == 5
    first = r["requirements"][0]
    assert first["file"] == "Reqs.sysml" and "path" not in first
    assert first["satisfiedBy"][0]["file"] == "Design.sysml"
    one = mcp_server.trace_requirements_file(str(tmp_path / "Design.sysml"))
    assert [q["name"] for q in one["requirements"]] == ["MassReq", "SpeedReq"]
    alone = mcp_server.trace_requirements_file(str(tmp_path / "Reqs.sysml"), "")
    assert alone["loaded"] == ["Reqs.sysml"] and alone["summary"]["notSatisfied"] == [
        "MassReq", "SpeedReq", "LonelyReq", "massReq", "speedReq"]
    assert mcp_server.trace_requirements_file()["success"] is False


RESOLVE = """package Reqs {
    requirement def <'D1'> MassReq;
    requirement <'1.1'> massReq : MassReq;
    requirement speedReq;
    requirement subReq :> massReq;
}
package Design {
    private import Reqs::*;
    part agv;
    satisfy '1.1' by agv;
    satisfy subReq by agv;
    verification def T { objective { verify requirement speedReq; } }
}
package Elsewhere {
    part p;
    satisfy speedReq by p;
}
"""


def test_resolution_follows_imports_short_names_and_declarations():
    table = Trace([unit_from_text("M.sysml", RESOLVE)]).to_dict()
    r = rows(table)
    # 短い名前の参照（'1.1'）も解決する。subsets した使用の型（MassReq）は継ぐ
    assert [s["text"] for s in r["massReq"]["satisfiedBy"]] == ["satisfy '1.1' by agv"]
    assert [s["text"] for s in r["MassReq"]["satisfiedBy"]] == ["satisfy '1.1' by agv", "satisfy subReq by agv"]
    assert r["subReq"]["definition"] == "Reqs::MassReq"
    # import していないパッケージからの参照は解決しない（Pilot と同じ）
    assert r["speedReq"]["satisfiedBy"] == []
    # `verify requirement speedReq;` は新しい要求の宣言なので、既存の speedReq を検証しない
    assert r["speedReq"]["verifiedBy"] == []
    assert r["speedReq"]["definition"] == "Requirements::RequirementCheck"


def test_frames_and_requirement_parameters_are_rows():
    text = """package V {
    concern def C;
    concern c : C;
    viewpoint def VP { frame V::c; }
    analysis def A { in requirement fe : C; }
}
"""
    table = Trace([unit_from_text("V.sysml", text)]).to_dict()
    assert [(q["name"], q["kind"], q.get("definition")) for q in table["requirements"]] == [
        ("C", "definition", None), ("c", "usage", "V::C"), ("VP", "definition", None),
        ("c", "usage", "Requirements::ConcernCheck"), ("fe", "usage", "V::C")]
