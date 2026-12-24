"""状態遷移図・アクティビティ図の層状の並び（viewer.view_ir.build_view_ir）のテスト。

表現力強化 Stage 3, Group B f1 で作り、F7 で、枠（動作・状態）の入れ子と、開始・終了の記号に広げた。
"""

from __future__ import annotations

from viewer.view_ir import build_view_ir


def _layout(graph_ir, **options):
    return build_view_ir({"view_type": "state_machine", **graph_ir}, **options)


def _node(nid, label=None, group=None, kind="state_usage"):
    return {
        "id": nid, "type": kind, "label": label or nid,
        "group_id": group, "source_range": None,
    }


def _edge(edge_id, from_id, to_id, kind="transition"):
    return {"id": edge_id, "from": from_id, "to": to_id, "kind": kind}


def test_simple_chain_is_layered_in_order():
    """A→B→Cの単純な鎖では、A=層0, B=層1, C=層2になる（yが単調に増える）。"""
    graph_ir = {
        "nodes": [_node("A"), _node("B"), _node("C")],
        "edges": [_edge("e1", "A", "B"), _edge("e2", "B", "C")],
    }
    vir = _layout(graph_ir)
    by_id = {n["id"]: n for n in vir["nodes"]}
    assert by_id["A"]["y"] < by_id["B"]["y"] < by_id["C"]["y"]


def test_nodes_with_same_layer_share_the_same_y():
    """共通の先行ノードを持つ2つのノード(B, C)は同じ層(同じy)に並ぶ。"""
    graph_ir = {
        "nodes": [_node("A"), _node("B"), _node("C")],
        "edges": [_edge("e1", "A", "B"), _edge("e2", "A", "C")],
    }
    vir = _layout(graph_ir)
    by_id = {n["id"]: n for n in vir["nodes"]}
    assert by_id["B"]["y"] == by_id["C"]["y"]
    assert by_id["B"]["x"] != by_id["C"]["x"]  # 同じ層内では横に並ぶ


def test_output_is_deterministic():
    graph_ir = {
        "nodes": [_node("A"), _node("B"), _node("C")],
        "edges": [_edge("e1", "A", "B"), _edge("e2", "B", "C")],
    }
    assert _layout(graph_ir) == _layout(graph_ir)


def test_cyclic_graph_does_not_crash_and_still_places_all_nodes():
    """A→B→A(循環)があっても例外を投げず、安全にフォールバックする
    （作業計画書のリスク欄で明示した要件）。"""
    graph_ir = {
        "nodes": [_node("A"), _node("B")],
        "edges": [_edge("e1", "A", "B"), _edge("e2", "B", "A")],
    }
    vir = _layout(graph_ir)
    ids = {n["id"] for n in vir["nodes"]}
    assert ids == {"A", "B"}
    for node in vir["nodes"]:
        assert node["x"] >= 0
        assert node["y"] >= 0


def test_disconnected_node_is_placed_at_layer_zero():
    """他のどのノードからも参照されないノードは層0(先頭)に置かれる。"""
    graph_ir = {
        "nodes": [_node("A"), _node("Isolated")],
        "edges": [],
    }
    vir = _layout(graph_ir)
    by_id = {n["id"]: n for n in vir["nodes"]}
    assert by_id["A"]["y"] == by_id["Isolated"]["y"]


def test_edges_terminate_at_node_boundaries():
    """Stage 0と同じ設計：エッジの両端は矩形の中心ではなく縁で止まる。"""
    graph_ir = {
        "nodes": [_node("A"), _node("B")],
        "edges": [_edge("e1", "A", "B")],
    }
    vir = _layout(graph_ir)
    by_id = {n["id"]: n for n in vir["nodes"]}
    a, b = by_id["A"], by_id["B"]
    edge = vir["edges"][0]
    from_point, to_point = edge["points"]
    a_center = [a["x"] + a["width"] / 2, a["y"] + a["height"] / 2]
    b_center = [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2]
    assert from_point != a_center
    assert to_point != b_center


def test_edge_kind_is_carried_through():
    graph_ir = {
        "nodes": [_node("A"), _node("B")],
        "edges": [_edge("e1", "A", "B", kind="succession")],
    }
    vir = _layout(graph_ir)
    assert vir["edges"][0]["kind"] == "succession"


def test_edge_referencing_missing_node_is_excluded():
    """フィルタ等で片端のノードが対象外になったエッジは、KeyErrorにならず
    単純に除外される（build_view_irの折りたたみ由来エッジ除外と同じ考え方）。"""
    graph_ir = {
        "nodes": [_node("A")],
        "edges": [_edge("e1", "A", "NotInGraph")],
    }
    vir = _layout(graph_ir)
    assert vir["edges"] == []


def test_empty_graph_produces_empty_view_ir():
    vir = _layout({"nodes": [], "edges": []})
    assert vir["nodes"] == []
    assert vir["edges"] == []


def test_view_type_is_carried_through_from_graph_ir():
    graph_ir = {"view_type": "state_machine", "nodes": [_node("A")], "edges": []}
    vir = _layout(graph_ir)
    assert vir["view_type"] == "state_machine"


# --- 手動配置（pinned_positions、2026-09-18追加） -------------------------
#
# それまで状態遷移図・アクティビティ図だけがドラッグしても位置を覚えなかった
# 親を持たない要素の座標は絶対値、枠の中の要素の座標は、枠の中身の起点から測る（構造ビューと同じ）。


def test_pinned_node_moves_to_the_given_absolute_position():
    graph_ir = {
        "nodes": [_node("A"), _node("B")],
        "edges": [_edge("e1", "A", "B")],
    }
    vir = _layout(graph_ir, pinned_positions={"B": {"x": 400, "y": 300}})
    by_id = {n["id"]: n for n in vir["nodes"]}
    assert (by_id["B"]["x"], by_id["B"]["y"]) == (400, 300)


def test_pinning_one_node_does_not_move_the_others():
    """build_view_ir が b11 で確立した「兄弟は影響を受けない」保証を、
    フロー側でも守る（層配置を計算し終えてから上書きする順序による）。"""
    graph_ir = {
        "nodes": [_node("A"), _node("B"), _node("C")],
        "edges": [_edge("e1", "A", "B"), _edge("e2", "B", "C")],
    }
    before = {n["id"]: (n["x"], n["y"]) for n in _layout(graph_ir)["nodes"]}
    after = {
        n["id"]: (n["x"], n["y"])
        for n in _layout(graph_ir, pinned_positions={"B": {"x": 400, "y": 300}})["nodes"]
    }
    assert after["A"] == before["A"]
    assert after["C"] == before["C"]
    assert after["B"] != before["B"]


def test_edges_follow_a_pinned_node():
    """ピン留めしたノードに繋がる線が元の位置に取り残されないこと。"""
    graph_ir = {
        "nodes": [_node("A"), _node("B")],
        "edges": [_edge("e1", "A", "B")],
    }
    before = _layout(graph_ir)
    after = _layout(graph_ir, pinned_positions={"B": {"x": 400, "y": 300}})
    assert after["edges"][0]["points"] != before["edges"][0]["points"]
    # 終点はピン留めしたBの矩形の境界上にあること（元の位置に取り残されて
    # いれば、この範囲から外れる）。
    b = next(n for n in after["nodes"] if n["id"] == "B")
    end_x, end_y = after["edges"][0]["points"][1]
    assert b["x"] <= end_x <= b["x"] + b["width"]
    assert b["y"] <= end_y <= b["y"] + b["height"]


def test_pinned_id_not_in_this_view_is_ignored():
    """ビューを跨いだ保存値や古いモデル由来のidが混じってもKeyErrorにしない
    （pinned_positionsはview_typeごとに分けて保存しているが、同じビュー内でも
    テキスト編集でノードが消えることがある）。"""
    graph_ir = {"nodes": [_node("A")], "edges": []}
    vir = _layout(graph_ir, pinned_positions={"GoneFromTheModel": {"x": 9, "y": 9}})
    assert [n["id"] for n in vir["nodes"]] == ["A"]


def test_pinned_positions_default_to_no_pinning():
    """引数を渡さない既存の呼び出しが従来どおり動く（後方互換）。"""
    graph_ir = {"nodes": [_node("A"), _node("B")], "edges": [_edge("e1", "A", "B")]}
    assert _layout(graph_ir) == _layout(graph_ir, pinned_positions=None)


# --- 枠の中の並び（F7） ---------------------------------------------------


def _framed(edges, *names):
    return {"nodes": [_node("S", kind="state_def"), *(_node(n, group="S") for n in names)], "edges": edges}


def _inside(inner, outer):
    return outer["x"] <= inner["x"] and outer["y"] <= inner["y"] \
        and inner["x"] + inner["width"] <= outer["x"] + outer["width"] \
        and inner["y"] + inner["height"] <= outer["y"] + outer["height"]


def test_children_are_layered_inside_their_frame():
    by_id = {n["id"]: n for n in _layout(_framed([_edge("e1", "A", "B"), _edge("e2", "B", "C")], "A", "B", "C"))["nodes"]}
    assert by_id["A"]["y"] < by_id["B"]["y"] < by_id["C"]["y"]
    assert all(_inside(by_id[n], by_id["S"]) for n in "ABC")


def test_start_and_end_symbols():
    """開始は最初の状態の上、終了は最後の状態の下で、枠の中。線は記号の縁で止まる。"""
    edges = [{**_edge("s", "S", "A"), "start": True}, _edge("e1", "A", "B"), {**_edge("t", "B", "S"), "end": True}]
    vir = _layout(_framed(edges, "A", "B"))
    by_id = {n["id"]: n for n in vir["nodes"]}
    symbols = by_id["S"]["symbols"]
    assert by_id["S"]["y"] < symbols["start"][1] < by_id["A"]["y"]
    assert by_id["B"]["y"] + by_id["B"]["height"] < symbols["end"][1]
    assert symbols["end"][1] + 16 <= by_id["S"]["y"] + by_id["S"]["height"]
    lines = {e["id"]: e["points"] for e in vir["edges"]}
    assert lines["s"][0] == [symbols["start"][0] + 8, symbols["start"][1] + 16]
    assert lines["t"][1] == [symbols["end"][0] + 8, symbols["end"][1]]


def test_loop_back_does_not_push_the_first_state_down():
    """開始から着く状態が一番上。戻る線（C → A）は、並びを変えない。"""
    edges = [_edge("e3", "C", "A"), {**_edge("s", "S", "A"), "start": True}, _edge("e1", "A", "B"), _edge("e2", "B", "C")]
    by_id = {n["id"]: n for n in _layout(_framed(edges, "C", "B", "A"))["nodes"]}
    assert by_id["A"]["y"] < by_id["B"]["y"] < by_id["C"]["y"]


def test_edge_between_nested_nodes_orders_the_enclosing_frames():
    graph_ir = {"nodes": [_node("B"), _node("A"), _node("a", group="A"), _node("b", group="B")],
                "edges": [_edge("e", "a", "b")]}
    by_id = {n["id"]: n for n in _layout(graph_ir)["nodes"]}
    assert by_id["A"]["y"] + by_id["A"]["height"] < by_id["B"]["y"]


def test_going_and_returning_lines_do_not_overlap():
    vir = _layout(_framed([{**_edge("e1", "A", "B"), "label": "go"}, {**_edge("e2", "B", "A"), "label": "back"}], "A", "B"))
    a, b = vir["edges"]
    assert a["points"][0][0] != b["points"][1][0]
    assert a["label_at"] != b["label_at"]


def test_pinned_child_is_relative_to_the_content_of_its_frame():
    vir = _layout(_framed([_edge("e1", "A", "B")], "A", "B"), pinned_positions={"B": {"x": 200, "y": 90}})
    by_id = {n["id"]: n for n in vir["nodes"]}
    origin = by_id["S"]["content_origin"]
    assert (by_id["B"]["x"], by_id["B"]["y"]) == (origin[0] + 200, origin[1] + 90)
    assert _inside(by_id["B"], by_id["S"])


def test_long_chain_does_not_hit_the_recursion_limit():
    names = [f"n{i:04}" for i in range(3000)]
    vir = _layout(_framed([_edge(f"e{i}", a, b) for i, (a, b) in enumerate(zip(names, names[1:]))], *names))
    ys = {n["id"]: n["y"] for n in vir["nodes"]}
    assert ys[names[0]] < ys[names[1500]] < ys[names[-1]]
