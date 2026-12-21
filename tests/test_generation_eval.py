"""eval/generation（F2 の生成の評価）の数え方のテスト。"""

import sys
from pathlib import Path

import pytest

GEN = Path(__file__).resolve().parents[1] / "eval" / "generation"
sys.path.insert(0, str(GEN))

import measure  # noqa: E402
import run  # noqa: E402


def folder_of(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def errors_of(tmp_path, text):
    return measure.semantic_errors(measure.parse_folder(folder_of(tmp_path, {"M.sysml": text})))


def test_tasks_load_with_splits():
    tasks = measure.load_tasks()
    assert len(tasks) == 30
    assert sum(t.split == "heldout" for t in tasks) == 10
    assert {t.size for t in tasks} == {"small", "medium"}
    for t in tasks:
        assert t.spec.startswith("SysML v2 テキスト記法")
        assert set(t.checks) == {"parts", "external", "attributes", "ports", "actions", "states", "calc", "counts"}


def test_split_files_strips_fences():
    files = run.split_files("=== file: A.sysml ===\n```sysml\npackage A;\n```\n=== file: dir/B.sysml ===\npackage B;\n")
    assert files == {"A.sysml": "package A;\n", "B.sysml": "package B;\n"}
    glued = run.split_files("=== file: A.sysml ===\npackage A {\n}=== file: B.sysml ===\npackage B;\n")
    assert glued == {"A.sysml": "package A {\n}\n", "B.sysml": "package B;\n"}


VERIFY = """package M {
    private import ScalarValues::*;
    part def Agv { attribute mass : Real; }
    requirement def MassReq { subject a : Agv; attribute limit : Real; require constraint { a.mass <= limit } }
    requirement massReq : MassReq;
    verification def LiteralCheck {
        subject a : Agv;
        objective { verify massReq; }
        return verdict : Boolean = a.mass <= 250;
    }
    verification def AttributeCheck {
        subject a : Agv;
        objective { verify massReq; }
        return verdict : Boolean = a.mass <= massReq.limit;
    }
}
"""


def test_verify_literal(tmp_path):
    e = errors_of(tmp_path, VERIFY)
    assert e["verify_literal"] == {"count": 1, "where": ["LiteralCheck"]}


EXHIBIT = """package M {
    private import ScalarValues::*;
    attribute def Tick;
    state def Mode {
        in attribute level : Real;
        attribute charge : Real;
        attribute low : Real default 0.2;
        entry; then idle;
        state idle;
        state charging;
        transition first idle accept Tick if level < low or charge < low then charging;
    }
    part def Battery { attribute level : Real; }
    part def Bound {
        part battery : Battery;
        exhibit state mode : Mode { in attribute :>> level = battery.level; }
    }
}
"""


def test_exhibit_unbound_counts_guard_inputs_without_binding(tmp_path):
    e = errors_of(tmp_path, EXHIBIT)
    # level は結んである。charge は値も既定値も無く結ばれていない。low は既定値のあるしきい値
    assert e["exhibit_unbound"]["where"] == ["mode.charge"]


CONNECT = """package M {
    port def P;
    part def Inner { port p : P; }
    part def Sys { port boundary : P; part inner : Inner; }
    part def Ext { port p : P; }
    part ctx {
        part ext : Ext;
        part sys : Sys;
        connect ext.p to sys.inner.p;
        connect ext.p to sys.boundary;
    }
}
"""


def test_boundary_bypass(tmp_path):
    e = errors_of(tmp_path, CONNECT)
    assert e["boundary_bypass"]["where"] == ["ext.p / sys.inner.p"]


NAMES = """package M {
    private import ScalarValues::*;
    action def Run {
        in done : Boolean;
        out ok : Boolean;
        first start;
        then done;
    }
}
"""


def test_inherited_name_counts_declarations_only(tmp_path):
    e = errors_of(tmp_path, NAMES)
    assert e["inherited_name"]["where"] == ["param done"]


def test_coverage_names_and_counts(tmp_path):
    task = measure.Task(id="t", title="", size="small", split="dev", spec="", checks={
        "parts": {"LiDAR": "lidar", "ヒーター": "heat"}, "external": {}, "attributes": {"質量": "mass"},
        "ports": {}, "actions": {}, "states": {}, "calc": {"総質量": "total"},
        "counts": {"verification": 1, "requirement": 1}})
    folder = folder_of(tmp_path, {"M.sysml": """package M {
    private import ScalarValues::*;
    part def LidarUnit { attribute mass : Real; attribute other : Real; attribute totalMass : Real = mass + other; }
    requirement def R;
}
"""})
    cov = measure.coverage(task, measure.all_nodes(measure.parse_folder(folder)))
    got = {i["item"]: i["ok"] for i in cov["items"]}
    assert got == {"LiDAR": True, "ヒーター": False, "質量": True, "総質量": True,
                   "verification >= 1": False, "requirement >= 1": True}
    assert cov["ok"] == 4 and cov["total"] == 6


def test_parse_folder_keeps_recovered_parts(tmp_path):
    folder = folder_of(tmp_path, {"M.sysml": "package M {\n    part def Lidar;\n    state machine S { }\n}\n"})
    names = [n.get("name") for n in measure.all_nodes(measure.parse_folder(folder))]
    assert "Lidar" in names


@pytest.mark.parametrize("task", ["agv", "ricecooker"])
def test_prompt_contains_spec(task):
    text = run.prompt_for(measure.load_tasks(ids=[task])[0])
    assert "=== file:" in text and "課題:" in text
