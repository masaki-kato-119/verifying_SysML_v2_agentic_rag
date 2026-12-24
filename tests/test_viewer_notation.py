"""図の表記（viewer.notation）のテスト。正解は Pilot の図で、eval/viewer_notation/ に記録してある。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from sysml_v2_checker_advanced.semantic_model import build_semantic_model
from viewer.graph_ir import build_graph_ir
from viewer.svg_renderer import render_svg
from viewer.view_ir import build_view_ir

_EVAL = Path(__file__).resolve().parents[1] / "eval" / "viewer_notation"
sys.path.insert(0, str(_EVAL))
import compare  # noqa: E402

_SAMPLES = sorted(p.stem for p in (_EVAL / "samples").glob("*.sysml"))


def _graph(text, view_type="structure"):
    _, model = build_semantic_model(text)
    return build_graph_ir(model, view_type, text=text)


def _nodes(text, **options):
    return {n["id"]: n for n in _graph(text, **options)["nodes"]}


def _lines(text, kind, **options):
    """図に出る線の (元, 先, ラベル)。"""
    return [(e.get("draw_from", e["from"]), e.get("draw_to", e["to"]), e.get("label"))
            for e in _graph(text, **options)["edges"] if e["kind"] == kind and not e.get("hidden")]


# --- Pilot の図との比較 ---------------------------------------------------


@pytest.mark.parametrize("name", _SAMPLES)
def test_notation_matches_the_recorded_pilot_diagram(name):
    assert compare.compare(name) == []


def test_every_sample_has_a_recorded_diagram():
    assert _SAMPLES == sorted(p.stem for p in (_EVAL / "pilot").glob("*.puml")) != []


@pytest.mark.parametrize("old, new", [
    ('"Engine" as', '"Motor" as'),  # 名前
    ("(T,blue) requirement  def", "(T,blue) concern  def"),  # キーワード
    ("max: Real", "max: Integer"),  # 区画の行
    ("E18 --> E27 : <<satisfy>>", "E27 --> E18 : <<satisfy>>"),  # 線の向き
    ("E12 --|> E11", "E12 --:|> E11"),  # 線の種類
    (": Mode [true]/drive", ": Mode"),  # ラベル
    ("E38 --> [*] \n", ""),  # 終了
    ("E15 o-- E17", "E12 o-- E17"),  # 親子
])
def test_comparison_finds_a_difference(old, new):
    """比べる側が、違いを見落とさないこと。"""
    puml = (_EVAL / "pilot" / "overview.puml").read_text(encoding="utf-8")
    assert old in puml
    assert compare.read_pilot(puml.replace(old, new, 1)).facts() != compare.read_pilot(puml).facts()


# --- 名前の解決 -----------------------------------------------------------


def test_connector_ends_are_resolved_within_their_own_parts():
    text = "package P { part l { port p; } part r { port p; } connect l.p to r.p; }"
    assert _lines(text, "connection") == [("$root::l::p", "$root::r::p", None)]


def test_end_inherited_from_the_type_attaches_to_the_part():
    text = "package P { port def Q; part def T { port q : Q; } part a : T; part b : T; connect a.q to b.q; }"
    assert _lines(text, "connection") == [("$root::a", "$root::b", None)]


def test_unnamed_redefinition_goes_by_the_redefined_name():
    text = "package P { part def A { part w; } part def B :> A { part :>> w; part m :> w; } }"
    nodes = _nodes(text)
    redefining = next(i for i, n in nodes.items() if n["group_id"] == "$root::B" and n["title"] == "w")
    assert _lines(text, "redefinition") == [(redefining, "$root::A::w", None)]
    assert ("$root::B::m", redefining, None) in _lines(text, "subsetting")


def test_cyclic_specialization_terminates():
    text = "package P { part def A :> B; part def B :> A; part a : A; part b : B; connect a.x to b.y; }"
    assert _lines(text, "connection") == []


# --- 箱・区画 -------------------------------------------------------------


def test_attributes_are_rows_with_type_value_and_redefinition():
    text = ("package P { part def A { attribute m : Real = 1.0; attribute k : Real default = 2.0; }"
            " part def B :> A { attribute :>> m = 3.0; } }")
    nodes = _nodes(text)
    rows = sorted((n["compartment"], n["text"]) for n in nodes.values() if n["drawn"] == "row")
    assert rows == [("attributes", "k: Real default = 2.0"), ("attributes", "m = 3.0\n:>>A::m"),
                    ("attributes", "m: Real = 1.0")]


def test_without_the_text_only_the_expressions_are_missing():
    text = "part def A { attribute m : Real = 1.0; }"
    _, model = build_semantic_model(text)
    nodes = {n["id"]: n for n in build_graph_ir(model)["nodes"]}
    assert nodes["$root::A::m"]["text"] == "m: Real"


def test_enum_literals_keep_the_source_order_and_others_are_sorted():
    text = "package P { enum def E { enum z; enum a; } part def A { attribute z; attribute a; } }"
    boxes = {n["id"]: n for n in build_view_ir(_graph(text))["nodes"]}
    order = {i: [r["text"] for c in boxes[i]["compartments"] for r in c["rows"]] for i in ("$root::E", "$root::A")}
    assert order == {"$root::E": ["z", "a"], "$root::A": ["a", "z"]}


def test_attribute_with_a_body_stays_a_box():
    text = "package P { part def A { attribute m : Real { attribute inner : Real; } } }"
    nodes = _nodes(text)
    assert nodes["$root::A::m"]["drawn"] == "box" and nodes["$root::A::m::inner"]["drawn"] == "row"


def test_metadata_is_a_keyword_or_a_row():
    text = ("package P { metadata def T { attribute w : Integer; } metadata def S;"
            " part a { @S; } part b { @T { w = 3; } } }")
    nodes = _nodes(text)
    assert nodes["$root::a"]["keywords"] == ["#S"]
    assert nodes["$root::b"]["keywords"] == ["part"]
    row = next(n for n in nodes.values() if n["drawn"] == "row" and n["group_id"] == "$root::b")
    assert (row["compartment"], row["text"]) == ("metadata", "T\n\u00a0\u00a0w = 3")


def test_binding_of_attributes_is_a_row_not_a_line_to_the_part():
    text = "package P { part e { attribute m; } part v { attribute t; bind t = e.m; } }"
    assert _lines(text, "binding") == []
    assert ("bindings", "t = e.m") in [(n.get("compartment"), n.get("text")) for n in _nodes(text).values()]


def test_new_expression_is_not_an_element_of_the_diagram():
    text = "package P { item def M; part s { port p; } action def F { action a send new M() via s.p; } }"
    assert "new_instance" not in {n["type"] for n in _nodes(text).values()}


def test_perform_of_something_drawn_as_a_line_becomes_a_box():
    text = ("package P { action act { action a { out x; } action b { in x; } flow f from a.x to b.x; }"
            " part p { perform act.f; } }")
    performed = next(n for n in _nodes(text).values() if n["type"] == "perform_action")
    assert performed["drawn"] == "box"


def test_control_node_with_parameters_is_a_box():
    text = "action def A { first start; then fork f { in a; } then b; action b; }"
    fork = next(n for n in build_view_ir(_graph(text, view_type="activity"))["nodes"] if n["type"] == "fork_node")
    assert "control" not in fork and fork["keywords"] == ["fork"]


# --- 線 -------------------------------------------------------------------


def test_satisfy_goes_from_the_satisfier_to_the_requirement():
    text = "package P { requirement r; part v; satisfy r by v; }"
    assert _lines(text, "satisfy") == [("$root::v", "$root::r", "«satisfy»")]


def test_satisfy_box_stands_in_for_a_requirement_outside_the_view():
    text = "package P { requirement r; part v; satisfy r by v; }"
    (start, end, _), = _lines(text, "satisfy", view_type="requirement_traceability")
    nodes = _nodes(text, view_type="requirement_traceability")
    assert start == "$root::v" and nodes[end]["type"] in ("satisfy_requirement_usage", "requirement_usage")


def test_then_chain_makes_the_sequence():
    text = "action def A { first start; then action a; then action b; then done; }"
    edges = [(e["from"], e["to"], e.get("start", False), e.get("end", False))
             for e in _graph(text)["edges"] if e["kind"] == "succession"]
    assert edges == [("$root::A", "$root::A::a", True, False), ("$root::A::a", "$root::A::b", False, False),
                     ("$root::A::b", "$root::A", False, True)]


def test_transition_label_is_written_as_in_the_text():
    text = ("package P { attribute def Go; action eff; state def S { state a; state b;"
            " transition first a accept g : Go if true do eff then b; } }")
    assert [label for _, _, label in _lines(text, "transition")] == ["g: Go [true]/eff"]


def test_symbols_are_drawn_once_in_their_frame():
    text = "state def S { entry; then a; state a; transition first a then done; }"
    svg = render_svg(build_view_ir(_graph(text, view_type="state_machine")))
    assert svg.count('class="sysml-start"') == 1 and svg.count('class="sysml-end"') == 1


def test_line_drawn_elements_can_be_selected():
    text = "package P { requirement r; part v; satisfy r by v; }"
    svg = render_svg(build_view_ir(_graph(text)))
    assert '<g class="sysml-node sysml-edge-node"' in svg
    assert svg.count('data-type="satisfy_requirement_usage"') == 1
