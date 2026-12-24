"""viewer.graph_ir の新規ユニットテスト（SysMLv2_Viewer_実装仕様書.md 3章）。"""

from __future__ import annotations

from sysml_v2_checker_advanced.semantic_model import build_semantic_model
from viewer.graph_ir import (
    VIEW_TYPE_ACTIVITY,
    VIEW_TYPE_REQUIREMENT_TRACEABILITY,
    VIEW_TYPE_STATE_MACHINE,
    VIEW_TYPE_VERIFICATION,
    build_graph_ir,
)

_SAMPLE = """
package Vehicle {
    part def Machine {
        attribute mass : Real;
    }
    part def Engine :> Machine {
        attribute power : Real;
    }
    part myEngine : Engine;
}
"""


def _build(text: str):
    _, model = build_semantic_model(text.strip())
    return build_graph_ir(model)


def test_definitions_usages_and_package_are_included():
    gir = _build(_SAMPLE)
    ids = {n["id"] for n in gir["nodes"]}
    assert ids == {
        "$root",
        "$root::Machine",
        "$root::Machine::mass",
        "$root::Engine",
        "$root::Engine::power",
        "$root::myEngine",
    }


def test_node_group_id_matches_parent_for_containment_layout():
    gir = _build(_SAMPLE)
    by_id = {n["id"]: n for n in gir["nodes"]}
    assert by_id["$root::Machine::mass"]["group_id"] == "$root::Machine"
    assert by_id["$root::Machine"]["group_id"] == "$root"
    assert by_id["$root"]["group_id"] is None


def test_resolved_edges_are_included_with_correct_kind():
    gir = _build(_SAMPLE)
    kinds_by_pair = {(e["from"], e["to"]): e["kind"] for e in gir["edges"]}
    assert kinds_by_pair[("$root::Engine", "$root::Machine")] == "subsetting"
    assert kinds_by_pair[("$root::myEngine", "$root::Engine")] == "feature_typing"


def test_unresolved_edges_are_excluded():
    """組み込み型(Real)への参照はunresolvedなので、Graph IRのエッジに現れない
    （実装仕様書3.3節：宙に浮いた矢印を避ける設計判断）。"""
    gir = _build(_SAMPLE)
    node_ids = {n["id"] for n in gir["nodes"]}
    assert "Real" not in node_ids
    for edge in gir["edges"]:
        assert edge["to"] in node_ids
        assert edge["from"] in node_ids


def test_expressions_and_statements_are_excluded():
    """式(binary_expr等)は"_def"/"_usage"/"_instance"のいずれの接尾辞も持たない
    ため対象外になる。動作の文（if・代入）は、Pilot と同じく箱で描く（F7）。
    assert_constraint_usageは"_usage"接尾辞を持つ正当なSysML要素のため
    対象に含まれる（除外対象は生の式・文のみ）。"""
    text = """
    action def A {
        assert constraint : C1;
        if true { assign x := 1; }
    }
    """
    gir = _build(text)
    types = {n["type"] for n in gir["nodes"]}
    assert "assert_constraint_usage" in types
    assert "if_stmt" in types
    assert "assignment_stmt" in types
    assert "binary_expr" not in types


def test_binding_connector_with_body_is_included_as_explicit_exception():
    """本体（`{ ... }`）を持つbinding_connectorは、中の要素を消さないよう
    従来通り自身をボックスとして描画対象に含める。"""
    text = """
    package P {
        part a;
        part b;
        bind a = b {
            doc /* note */
        }
    }
    """
    gir = _build(text)
    types = {n["type"] for n in gir["nodes"]}
    assert "binding_connector" in types


def test_simple_binary_connector_collapses_into_a_single_edge_instead_of_a_box():
    """2項かつ本体を持たないconnectorは、箱ではなく、両端を直接結ぶ1本の線で描く。"""
    text = """
    package P {
        part a;
        part b;
        bind a = b;
    }
    """
    gir = _build(text)
    connector = next(n for n in gir["nodes"] if n["type"] == "binding_connector")
    assert connector["drawn"] == "edge"
    connection_edges = [e for e in gir["edges"] if e["kind"] == "binding"]
    assert connection_edges[0]["element"] == connector["id"]
    assert len(connection_edges) == 1
    assert connection_edges[0]["from"] == "$root::a"
    assert connection_edges[0]["to"] == "$root::b"


# --- perform_action/accept_actionのネスト（ユーザー報告バグの修正） --------
# `perform action 'X' { ... }`の中身（accept_action/flow_usage/入れ子の
# perform等）が、以前はperform_action自身がグラフノード対象外だったために
# 外側のpartの直接の子として平坦化されてしまっていた
# （「要素を移動しても高さが縮まらない」報告の一因）。

_ACTION_NEST_SAMPLE = """
action def Helper {
    action step;
}
part def Controller {
    port p;
    perform action outer {
        action inner accept sig : Real via p;
        perform Helper::step;
    }
}
"""


def test_perform_action_is_included_as_its_own_box():
    gir = _build(_ACTION_NEST_SAMPLE)
    types_by_label = {n["label"]: n["type"] for n in gir["nodes"]}
    assert types_by_label.get("outer") == "perform_action"


def test_perform_action_body_nests_under_the_action_not_the_outer_part():
    """accept_action・入れ子のperform_actionは、outerアクション自身の直接の
    子になる（以前は外側のControllerパートまで平坦化されていた）。"""
    gir = _build(_ACTION_NEST_SAMPLE)
    by_label = {n["label"]: n for n in gir["nodes"]}
    outer = by_label["outer"]
    controller = by_label["Controller"]
    assert by_label["inner"]["group_id"] == outer["id"]
    assert by_label["Helper::step"]["group_id"] == outer["id"]
    # Controllerの直接の子は、outerアクション自身とport pのみ。
    controller_children = {n["type"] for n in gir["nodes"] if n["group_id"] == controller["id"]}
    assert controller_children == {"perform_action", "port_usage"}


def test_accept_action_uses_its_action_name_as_label_not_the_generic_type():
    """accept_actionは`_assign_semantic_ids`が見る"name"フィールドを持たず
    （実際の名前は"actionName"フィールド）、素の`entry["name"]`だけでは
    ラベルが常に無意味な"accept_action"になってしまう。"""
    gir = _build(_ACTION_NEST_SAMPLE)
    labels = {n["label"] for n in gir["nodes"]}
    assert "inner" in labels
    assert "accept_action" not in labels


def test_referenced_perform_action_uses_reference_text_as_label():
    """`perform Helper::step;`（既存アクションの参照実行、名前を宣言しない
    形）は、entry["name"]がNoneのままだと無意味な"perform_action"という
    ラベルになってしまうため、参照文字列をラベルに使う。"""
    gir = _build(_ACTION_NEST_SAMPLE)
    labels = {n["label"] for n in gir["nodes"]}
    assert "Helper::step" in labels
    assert "perform_action" not in labels


def test_edge_ids_are_unique_even_for_duplicate_from_kind_to():
    text = """
    package P {
        part a;
        part b;
        connect a to b;
        connect a to b;
    }
    """
    gir = _build(text)
    connection_edges = [e for e in gir["edges"] if e["kind"] == "connection"]
    ids = [e["id"] for e in connection_edges]
    assert len(ids) == len(set(ids))


# --- view_type（Group2 b6, V1-1） ---------------------------------------


def test_default_view_type_is_unchanged_structure_view():
    """既存呼び出し（view_type省略時）が無変更で動作することを確認する
    （実装仕様書のバックエンド拡張全般で維持している後方互換方針）。"""
    _, model = build_semantic_model(_SAMPLE.strip())
    assert build_graph_ir(model) == build_graph_ir(model, view_type="structure")


_REQUIREMENT_SAMPLE = """
package P {
    part def System;
    part system;
    requirement def Req1;
    requirement req1 : Req1;
    satisfy requirement req1 : Req1 by system;
    verify req1 by system;
}
"""


def test_requirement_traceability_view_includes_only_requirement_nodes_and_satisfy_targets():
    _, model = build_semantic_model(_REQUIREMENT_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_REQUIREMENT_TRACEABILITY)
    types_by_id = {n["id"]: n["type"] for n in gir["nodes"]}
    assert types_by_id == {
        "$root::Req1": "requirement_def",
        "$root::system": "part_instance",
        "$root::req1#2": "satisfy_requirement_usage",
        "$root::req1#3": "verify_requirement_usage",
    }
    kinds = {e["kind"] for e in gir["edges"]}
    assert kinds == {"satisfy", "verify"}
    # 非包含ビューのため全ノードがトップレベル(group_id=None)になる。
    assert all(n["group_id"] is None for n in gir["nodes"])


def test_requirement_traceability_view_excludes_unrelated_structure_nodes():
    """構造図では出るはずのMachine/Engine等の一般的な定義・使用は、
    要求トレーサビリティビューには含まれない。"""
    _, model = build_semantic_model(_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_REQUIREMENT_TRACEABILITY)
    assert gir["nodes"] == []
    assert gir["edges"] == []


def test_unknown_view_type_raises_value_error():
    _, model = build_semantic_model(_SAMPLE.strip())
    try:
        build_graph_ir(model, view_type="no_such_view")
        assert False, "ValueErrorが送出されるべき"
    except ValueError:
        pass


# --- view_type="verification"（Group2 b8, V2） ---------------------------


def test_verification_view_includes_seed_and_resolved_neighbors():
    """viewer/frontend/app.jsのfindImpactedElementIds(既定2次)と同じBFSを
    バックエンドで再現する。myEngineを起点にすると、feature_typing経由で
    Engine(1次)・subsetting経由でMachine(2次)まで含まれる。"""
    _, model = build_semantic_model(_SAMPLE.strip())
    gir = build_graph_ir(
        model, view_type=VIEW_TYPE_VERIFICATION, finding_element_ids={"$root::myEngine"}
    )
    ids = {n["id"] for n in gir["nodes"]}
    assert ids == {"$root::myEngine", "$root::Engine", "$root::Machine"}
    kinds_by_pair = {(e["from"], e["to"]): e["kind"] for e in gir["edges"]}
    assert kinds_by_pair == {
        ("$root::myEngine", "$root::Engine"): "feature_typing",
        ("$root::Engine", "$root::Machine"): "subsetting",
    }


_CHAIN_SAMPLE = """
package P {
    part def A;
    part def B :> A;
    part def C :> B;
    part def D :> C;
}
"""


def test_verification_view_respects_default_depth_limit():
    """既定2次までしか辿らないため、Dを起点にするとC・Bは含まれるが、
    3次先のAは含まれない。"""
    _, model = build_semantic_model(_CHAIN_SAMPLE.strip())
    gir = build_graph_ir(
        model, view_type=VIEW_TYPE_VERIFICATION, finding_element_ids={"$root::D"}
    )
    ids = {n["id"] for n in gir["nodes"]}
    assert ids == {"$root::D", "$root::C", "$root::B"}


def test_verification_view_with_no_finding_element_ids_is_empty():
    _, model = build_semantic_model(_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_VERIFICATION, finding_element_ids=set())
    assert gir["nodes"] == []
    assert gir["edges"] == []


# --- state_machine（表現力強化Stage 3, Group B f2） -----------------------

_STATE_MACHINE_SAMPLE = """
state def AdvancedSwitch {
    entry; then Off;

    state Off;
    state On;

    transition first Off
        accept TurnOn
        then On;

    transition OnToOff
        first On
        accept TurnOff
        then Off;
}
"""


def test_state_machine_view_includes_only_state_nodes_and_transition_edges():
    _, model = build_semantic_model(_STATE_MACHINE_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_STATE_MACHINE)
    types_by_id = {n["id"]: n["type"] for n in gir["nodes"]}
    assert types_by_id == {
        "$root::AdvancedSwitch": "state_def",
        "$root::AdvancedSwitch::Off": "state_usage",
        "$root::AdvancedSwitch::On": "state_usage",
    }
    kinds = {e["kind"] for e in gir["edges"]}
    assert kinds == {"transition"}
    assert len(gir["edges"]) == 3  # entry->Off(暗黙) + Off->On + On->Off


def test_state_machine_view_excludes_unrelated_structure_nodes():
    """構造図では出るはずのpart def等は、状態遷移図には含まれない。"""
    _, model = build_semantic_model(_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_STATE_MACHINE)
    assert gir["nodes"] == []
    assert gir["edges"] == []


def test_state_machine_view_edges_reference_only_state_machine_nodes():
    _, model = build_semantic_model(_STATE_MACHINE_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_STATE_MACHINE)
    node_ids = {n["id"] for n in gir["nodes"]}
    for edge in gir["edges"]:
        assert edge["from"] in node_ids
        assert edge["to"] in node_ids


# --- activity（表現力強化Stage 3, Group C g1） ----------------------------

_ACTIVITY_SAMPLE = """
action def Act {
    action step1;
    action step2;
    action step3;
    first step1 then step2;
    succession flow f1 from step2 to step3;
}
"""


def test_activity_view_includes_only_action_nodes_and_succession_flow_edges():
    _, model = build_semantic_model(_ACTIVITY_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_ACTIVITY)
    types_by_id = {n["id"]: n["type"] for n in gir["nodes"]}
    assert types_by_id == {
        "$root::Act": "action_def",
        "$root::Act::step1": "action_usage",
        "$root::Act::step2": "action_usage",
        "$root::Act::step3": "action_usage",
    }
    kinds = {e["kind"] for e in gir["edges"]}
    assert kinds == {"succession"}  # 表現力強化e3の"flow"kindも対象だが、
    # このサンプルは"succession flow"形(kind="succession")のみを使用している
    assert len(gir["edges"]) == 2  # step1->step2, step2->step3


def test_activity_view_excludes_unrelated_structure_nodes():
    _, model = build_semantic_model(_SAMPLE.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_ACTIVITY)
    assert gir["nodes"] == []
    assert gir["edges"] == []


def test_activity_view_includes_plain_flow_kind_edges():
    text = """
    action def Act {
        action step1 { out item x; }
        action step2 { in item y; }
        flow step1.x to step2.y;
    }
    """
    _, model = build_semantic_model(text.strip())
    gir = build_graph_ir(model, view_type=VIEW_TYPE_ACTIVITY)
    kinds = {e["kind"] for e in gir["edges"]}
    assert kinds == {"flow"}


def test_verification_view_seeds_from_the_owning_element_of_a_reference_finding():
    """Findingが要素内の参照（無名ノード）に付いていても検証ビューの起点になる。

    無名ノードは`_is_graph_node_type`が描画対象から外すため、素朴に積集合を
    取ると起点として丸ごと落ちる。2026-09-07(Phase C c3)まで、参照ノードに
    指摘が付くルール（accessible feature path、import解決など）では検証ビューが
    空になっていた。
    """
    from viewer.graph_ir import _owning_graph_node_ids

    candidates = {"$root", "$root::A", "$root::A::g"}

    # 参照ノードのidは`<所有者のid>/<型>#<連番>`。所有者へ寄せる。
    assert _owning_graph_node_ids({"$root::A::g/name_ref#0"}, candidates) == {"$root::A::g"}
    # 入れ子になっていても辿れる。
    assert _owning_graph_node_ids({"$root::A::g/expr#0/name_ref#1"}, candidates) == {"$root::A::g"}
    # 描画対象そのものを指すidはそのまま。
    assert _owning_graph_node_ids({"$root::A"}, candidates) == {"$root::A"}
    # 所有者まで辿っても描画対象に無いものは起点にしない（作らない）。
    assert _owning_graph_node_ids({"$root::Missing/name_ref#0"}, candidates) == set()
    assert _owning_graph_node_ids(None, candidates) == set()
