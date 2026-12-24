"""Graph IR構築（SysMLv2_Viewer_実装仕様書.md 3章）。

semantic_model（sysml_v2_checker_advanced.semantic_model.build_semantic_model()
またはantlr_transformer.parse_sysml_with_semantic_model()が返すもの）から、
構造図の描画に必要なノード・エッジだけを選別した投影（Graph IR）を作る。

新たな解析は一切行わない純粋関数。sysml_v2_checker_advancedパッケージには
一切手を入れない（実装仕様書3.4節、構想書§12原則3「View is a projection」）。
"""

from typing import Dict, List, Optional, Set

from viewer.notation import CONNECTOR_TYPES, CONTROL_NODES, Notation, is_typing

# 実装時に判明した設計変更（当初案からの訂正）:
# 実装仕様書3.2節の当初案は「constants.pyのELEMENT_REFERENCE_ONLY_USAGE_TYPES
# 活用」としていたが、実装着手時にlinter.pyの実際の分類を確認したところ、
# ELEMENT_REFERENCE_ONLY_USAGE_TYPES（linter.py:151）と、_collect_symbolsの
# "definition的に扱う"型リスト（linter.py:244）のいずれにも、
# connection_def・connection_usage・binding_connector・
# verify_requirement_usage・message_usage 等が含まれていないことが分かった
# （linter.py側はlintルールの実装上の都合で積み上げられた分類であり、
# 「モデル要素として図に出すべきものの網羅的なリスト」ではない）。
# そのため、既存分類の流用ではなく、型名の接尾辞パターン
# （"_def"/"_usage"/"_instance"、および"package"）による判定を主とし、
# パターンに乗らない既知の例外だけを明示的な集合で補う設計に変更した。
_EXPLICIT_GRAPH_NODE_TYPES = {
    "binding_connector",  # bind文。"_def"/"_usage"/"_instance"のいずれの接尾辞も持たない
    # 表現力強化: `perform action 'X' { ... }`（新規アクションの宣言＋実行）と
    # `perform Y::'X';`（既存アクションの参照実行）はいずれも"perform_action"
    # 型だが、"_def"/"_usage"/"_instance"のいずれの接尾辞も持たない。これが
    # グラフノード対象外だったため、本体内のflow/attribute等がアクションの
    # 箱を飛び越して外側のpartの直接の子として平坦化されてしまっていた
    # （ユーザー報告：「要素を移動しても高さが縮まらない」の一因。'perform
    # action'のbody内要素が全て外側のpartに合流し、直接の子の数が不自然に
    # 多くなっていたため）。
    "perform_action",
    # `action 'X' accept 'Y' : Type via 'port';`のような、シグナル受信で
    # 始まる名前付きアクション。flow文の参照先（from/to）になりうるため、
    # ボックスとして含めないとそのflowエッジ自体が描画対象外になる。
    "accept_action",
    # F7: Pilot が図に出すもの。区画の行（enum・引数）、端、動作の制御の記号など
    "enum_literal", "param", "calc_parameter", "connection_end_member",
    "send_action", "if_stmt", "loop_stmt", "for_loop_stmt", "assignment_stmt", "terminate_stmt",
    *CONTROL_NODES,
}

_GRAPH_NODE_SUFFIXES = ("_def", "_usage", "_instance")

# Group2 b6(V1-1): 要求トレーサビリティビュー。requirement系ノード自身に加え、
# satisfy/verifyエッジの相手側（要求を満たす部品等）も対象に含めないと、
# エッジの片端が図に存在せず描画できない（3.3節の「両端が対象ノードで
# なければエッジを描画しない」設計と整合させるため）。
_REQUIREMENT_VIEW_NODE_TYPES = {
    "requirement_def", "satisfy_requirement_usage", "verify_requirement_usage",
}
_REQUIREMENT_VIEW_EDGE_KINDS = {"satisfy", "verify"}

VIEW_TYPE_STRUCTURE = "structure"
VIEW_TYPE_REQUIREMENT_TRACEABILITY = "requirement_traceability"
VIEW_TYPE_VERIFICATION = "verification"
VIEW_TYPE_STATE_MACHINE = "state_machine"
VIEW_TYPE_ACTIVITY = "activity"

# 表現力強化Stage 3, Group B f2: 状態遷移図。state_def/state_usage系ノードと
# transitionエッジのみに絞る。transitionは常に2つの状態を結ぶ（暗黙遷移の
# 遷移元＝囲むstate自身もstate_def/state_usageであるため）、要求トレーサビリ
# ティビューのような「相手側を追加で含める」処理は不要。
_STATE_MACHINE_NODE_TYPES = {"state_def", "state_usage"}
_STATE_MACHINE_EDGE_KINDS = {"transition"}

# 表現力強化Stage 3, Group C g1: アクティビティ図。action_def/action_usage系
# ノードとsuccession/flowエッジのみに絞る。succession/flowも常に2つの
# アクション（またはそのポート、e3のフォールバックによりownerアクションへ
# 解決される）を結ぶため、state_machineと同様に相手側の追加取り込みは不要。
_ACTIVITY_NODE_TYPES = {
    "action_def", "action_usage", "perform_action", "accept_action", "send_action", "if_stmt", "loop_stmt",
    "for_loop_stmt", "assignment_stmt", "terminate_stmt", "param", *CONTROL_NODES,
}
_ACTIVITY_EDGE_KINDS = {"succession", "flow", "binding"}

# Group2 b8(V2): 検証ビュー。Findingが付いた要素を起点に、構造ビュー候補ノード
# 集合上をBFSで既定2次まで辿る。
#
# フロントエンドの`IMPACT_DEPTH`（viewer/frontend/app.js）とは**意図的に別の
# 定数**にしてある（2026-09-07、Phase C c3）。当初は「b2と同じ値」として
# 結び付けていたが、こちらは「図にどれだけ文脈を描くか」、あちらは「変更が
# 何を壊しうるか」の話で、揃える理由がない。片方を動かすともう片方の
# 絞り込みが黙って変わるのを避けるため、独立させて両方に注記した。
#
# 併せて、こちらは**無向のまま**にしてある。検証ビューの目的は指摘の周辺を
# 図として見せることなので、影響の伝播方向（c3でフロントエンドに入れた
# `IMPACT_DIRECTION`）で絞ると、指摘を読むための文脈が欠ける。
_VERIFICATION_VIEW_DEPTH = 2


def _is_collapsed_binary_connector(entry: Dict) -> bool:
    """2 つの端を直接結ぶ 1 本の線で描くコネクター（本体も 3 つ目の端も無い）。

    線が引けたときだけ、線（か、持ち主の区画の行）として図に出す（build_graph_ir）。
    """
    node = entry["node"]
    return node.get("type") in CONNECTOR_TYPES and not node.get("ends") and not node.get("children")


def _is_graph_node_type(entry: Dict) -> bool:
    """"structure"ビューでこのノードを描画対象に含めるか判定する。

    式（binary_expr等）・文（if_stmt等）・connector_end等の構造補助ノードは
    対象外（実装仕様書3.2節、拡張仕様書12章のPhase 1スコープと同じ考え方）。
    """
    node_type = entry["type"]
    if _is_collapsed_binary_connector(entry):
        return False
    if node_type == "package":
        return True
    if node_type in _EXPLICIT_GRAPH_NODE_TYPES:
        return True
    # `new Msg()` は式なので、図の要素ではない（名前が `_instance` で終わるだけ）
    return node_type.endswith(_GRAPH_NODE_SUFFIXES) and node_type != "new_instance"


def _structure_node_ids(semantic_model: Dict) -> Set[str]:
    """構造ビューに出す要素。1 本の線で描くコネクターは、線が引けるものだけ。"""
    nodes_in = semantic_model["nodes"]
    ids = {stable_id for stable_id, entry in nodes_in.items() if _is_graph_node_type(entry)}
    for edge in semantic_model["edges"]:
        element = edge.get("element")
        if element is not None and _is_collapsed_binary_connector(nodes_in[element]) \
                and edge["from_id"] in ids and edge["to_id"] in ids:
            ids.add(element)
    return ids


def _select_structure_view(semantic_model: Dict, finding_element_ids=None):
    return _structure_node_ids(semantic_model), semantic_model["edges"]


def _select_requirement_traceability_view(semantic_model: Dict, finding_element_ids=None):
    nodes_in = semantic_model["nodes"]
    requirement_ids = {
        sid for sid, entry in nodes_in.items() if entry["type"] in _REQUIREMENT_VIEW_NODE_TYPES
    }
    # dict（挿入順）にして、意味モデルに無い id があっても並びが決まるようにする（V-M1）
    node_ids = dict.fromkeys(sid for sid in nodes_in if sid in requirement_ids)
    selected_edges = []
    for edge in semantic_model["edges"]:
        if edge["kind"] not in _REQUIREMENT_VIEW_EDGE_KINDS:
            continue
        if edge["from_id"] in requirement_ids:
            selected_edges.append(edge)
            if edge["to_id"] is not None:
                node_ids[edge["to_id"]] = None
    return node_ids, selected_edges


def _owning_graph_node_ids(finding_element_ids, candidate_ids: Set[str]) -> Set[str]:
    """Findingのelement_idを、描画対象になっている所有要素のidへ寄せる。

    Findingは要素そのものではなく**その中の参照**（無名ノード）に付くことが
    ある。無名ノードは式・参照等の構造補助ノードとして`_is_graph_node_type`が
    描画対象から外すため、そのidは`candidate_ids`に入っていない。素朴に
    積集合を取ると、そういうFindingは起点として丸ごと落ちる。

    無名ノードのstable_idは`<所有者のid>/<型>#<連番>`という形
    （antlr_transformer.py）なので、末尾の`/...`を1段ずつ削れば所有者へ辿れる。
    2026-09-07にPhase C c3で追加。それまで検証ビューは、参照ノードに指摘が付く
    ルール（accessible feature path、import解決など）では起点を得られなかった。
    """
    seeds: Set[str] = set()
    for element_id in finding_element_ids or ():
        current = element_id
        while current:
            if current in candidate_ids:
                seeds.add(current)
                break
            separator = current.rfind("/")
            if separator == -1:
                break
            current = current[:separator]
    return seeds


def _select_verification_view(semantic_model: Dict, finding_element_ids):
    """Findingが付いた要素（の交差点）を起点に、resolvedエッジ上をBFSで
    既定2次まで辿った関連要素だけに絞る。

    起点は`_owning_graph_node_ids`で「描画対象の所有要素」へ寄せる。深さと
    向きの扱いはフロントエンドの影響範囲とは独立（`_VERIFICATION_VIEW_DEPTH`
    のコメント参照）。"""
    candidate_ids = _structure_node_ids(semantic_model)
    resolved_edges = [
        edge for edge in semantic_model["edges"]
        if edge["resolved"] and edge["from_id"] in candidate_ids and edge["to_id"] in candidate_ids
    ]
    adjacency: Dict[str, List[str]] = {}
    for edge in resolved_edges:
        adjacency.setdefault(edge["from_id"], []).append(edge["to_id"])
        adjacency.setdefault(edge["to_id"], []).append(edge["from_id"])

    seeds = _owning_graph_node_ids(finding_element_ids, candidate_ids)
    visited = set(seeds)
    frontier = set(seeds)
    for _ in range(_VERIFICATION_VIEW_DEPTH):
        next_frontier = set()
        for stable_id in frontier:
            for neighbor in adjacency.get(stable_id, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    next_frontier.add(neighbor)
        frontier = next_frontier
        if not frontier:
            break

    selected_edges = [
        edge for edge in resolved_edges if edge["from_id"] in visited and edge["to_id"] in visited
    ]
    # 線で描く要素（connect など）は、線と一緒に出す
    visited.update(e["element"] for e in selected_edges if e.get("element") in candidate_ids)
    return visited, selected_edges


def _select_state_machine_view(semantic_model: Dict, finding_element_ids=None):
    nodes_in = semantic_model["nodes"]
    node_ids = {
        sid for sid, entry in nodes_in.items() if entry["type"] in _STATE_MACHINE_NODE_TYPES
    }
    selected_edges = [
        edge for edge in semantic_model["edges"] if edge["kind"] in _STATE_MACHINE_EDGE_KINDS
    ]
    return node_ids, selected_edges


def _select_activity_view(semantic_model: Dict, finding_element_ids=None):
    nodes_in = semantic_model["nodes"]
    node_ids = {
        sid for sid, entry in nodes_in.items() if entry["type"] in _ACTIVITY_NODE_TYPES
    }
    selected_edges = [
        edge for edge in semantic_model["edges"] if edge["kind"] in _ACTIVITY_EDGE_KINDS
    ]
    return node_ids, selected_edges


_VIEW_SELECTORS = {
    VIEW_TYPE_STRUCTURE: _select_structure_view,
    VIEW_TYPE_REQUIREMENT_TRACEABILITY: _select_requirement_traceability_view,
    VIEW_TYPE_VERIFICATION: _select_verification_view,
    VIEW_TYPE_STATE_MACHINE: _select_state_machine_view,
    VIEW_TYPE_ACTIVITY: _select_activity_view,
}


def build_graph_ir(
    semantic_model: Dict,
    view_type: str = VIEW_TYPE_STRUCTURE,
    finding_element_ids=None,
    text: Optional[str] = None,
    notation: Optional[Notation] = None,
) -> Dict:
    """semantic_modelからGraph IRを構築する。

    Args:
        semantic_model: {"nodes": {stable_id: {type, name, parent_id, ...}},
            "edges": [{from_id, to_id, kind, resolved, ...}], "root_id": ...}
        view_type: "structure"（既定、実装仕様書3章）、
            "requirement_traceability"（Group2 b6、requirement_def/
            satisfy_requirement_usage/verify_requirement_usageとその
            satisfy/verify先を中心にしたビュー）、
            "verification"（Group2 b8、finding_element_idsを起点に
            resolvedエッジ上をBFSで既定2次まで辿った要素に絞ったビュー）、または
            "state_machine"（表現力強化Stage 3 Group B f2、state_def/
            state_usage系ノードとtransitionエッジのみに絞ったビュー）、または
            "activity"（表現力強化Stage 3 Group C g1、action_def/
            action_usage系ノードとsuccession/flowエッジのみに絞ったビュー）
        finding_element_ids: view_type="verification"の起点となる要素id集合
            （Findingが付いた要素のelement_id）。他のview_typeでは無視される。
        text: 元のテキスト。式を図に出すのに使う（無ければ式は出ない）。
        notation: 同じモデルから作った Notation（複数のビューを作るときの使い回し）。

    Returns:
        {"view_type", "nodes": [{"id", "type", "label", "group_id", "source_range", ...}, ...],
         "edges": [{"id", "from", "to", "kind", ...}, ...]}
        nodes には、図の表記（viewer/notation.py）も入る。`drawn` は描き方で、"box"（箱）、
        "row"（親の区画の行。`compartment`・`text`）、"edge"（関連の線）、"text"（親のキーワードや行の
        文字の一部。値の無いメタデータと、メタデータの中身）。
        edges の `element`・`draw_from`・`draw_to`・`start`・`end` は Notation._build_edges のとおり
        （実装仕様書3.3節。view_typeはview_ir.pyがView IRに引き継ぐために持たせる
        （b7デバッグで発覚: view_ir.py側が"structure"を決め打ちしていたバグの修正）。
        source_rangeは5章のSVGレンダラーがトレーサビリティ
        属性として埋め込むために持たせる）。エッジは resolved=True のものだけを
        含む（3.3節の設計判断：未解決参照は「宙に浮いた矢印」になるため描画しない）。

    Raises:
        ValueError: 未知のview_typeを渡した場合。
    """
    if view_type not in _VIEW_SELECTORS:
        raise ValueError(f"未知のview_typeです: {view_type!r}")

    nodes_in = semantic_model["nodes"]
    notation = notation or Notation(semantic_model, text)
    semantic_model = {**semantic_model, "edges": notation.edges}
    graph_node_ids, edges_source = _VIEW_SELECTORS[view_type](semantic_model, finding_element_ids)

    def _effective_parent(stable_id: str):
        """直接の親が対象外ノード種別（例: requirement_traceabilityビューでの
        part_def等）の場合、対象に含まれる直近の祖先まで遡る。"structure"
        ビューでは各ノードの直接の親は常に対象種別のため実質no-opだが、
        フィルタが狭いビューでは孤立ノード（親を辿れず未配置になる）を
        防ぐために必要。"""
        parent_id = nodes_in[stable_id]["parent_id"]
        while parent_id is not None and parent_id not in graph_node_ids:
            parent_id = nodes_in[parent_id]["parent_id"]
        return parent_id

    # ノードは意味モデルの nodes の順に並べる（V-M1）。選んだ id は set なので、そのまま
    # 回すと並びが文字列のハッシュの種で変わり、サーバーを起動するたびに Graph IR の
    # nodes と impact のキーの並びが変わっていた。意味モデルに無い id（あれば下で
    # KeyError）は、選んだ順で後ろに置く
    ordered_ids = [sid for sid in nodes_in if sid in graph_node_ids]
    ordered_ids += [sid for sid in graph_node_ids if sid not in nodes_in]

    nodes_out: List[Dict] = []
    for stable_id in ordered_ids:
        entry = nodes_in[stable_id]
        # 表現力強化: 一部のノード種別は、`_assign_semantic_ids`が使う
        # "name"キーとは別のフィールドに人間可読な名前を持つ。entry["name"]が
        # Noneのまま既定の種別名という無意味なラベルに落ちるのを防ぐため、
        # 既知のフィールドを優先度順にフォールバックとして試す：
        # - "reference"：`perform Y::'X';`（既存アクションの参照実行）
        # - "actionName"：`action 'X' accept ... via ...;`（accept_actionだが
        #   `_assign_semantic_ids`は"name"だけを見るため匿名IDになる）
        node = entry["node"]
        label = entry["name"] or node.get("reference") or node.get("actionName") or entry["type"]
        nodes_out.append({
            "id": stable_id,
            "type": entry["type"],
            "label": label,
            "group_id": _effective_parent(stable_id),
            "source_range": entry["source_range"],
        })

    has_children = {n["group_id"] for n in nodes_out}
    # 線で描く要素: その線が、このビューに実際に出るもの
    on_edges = {
        e["element"] for e in edges_source
        if e.get("element") in graph_node_ids and e["resolved"]
        and e["from_id"] in graph_node_ids and e["to_id"] in graph_node_ids
        and e.get("draw_from", e["from_id"]) in graph_node_ids and e.get("draw_to", e["to_id"]) in graph_node_ids
    }
    on_edges -= has_children
    for node_id in [n["id"] for n in nodes_out if n["id"] in on_edges]:
        # 端が、線で描く要素（`perform s.someFlow;` の someFlow）なら線を引けないので、箱にする
        ends = [(e.get("draw_from", e["from_id"]), e.get("draw_to", e["to_id"]))
                for e in edges_source if e.get("element") == node_id]
        if all(a in on_edges or b in on_edges for a, b in ends):
            on_edges.discard(node_id)
    drawn_as: Dict[str, str] = {}
    for item in nodes_out:
        node_id, owner = item["id"], item["group_id"]
        is_metadata = item["type"] == "metadata_usage" and owner is not None and nodes_in[owner]["type"] != "package"
        row = notation.row(node_id, owner) if owner is not None and (is_metadata or node_id not in has_children) else None
        if drawn_as.get(owner) in ("row", "text") or is_metadata and row is None:
            item["drawn"] = "text"
        elif row is not None:
            item.update(drawn="row", compartment=row[0], text=row[1])
        elif node_id in on_edges:
            item["drawn"] = "edge"
        else:
            item["drawn"] = "box"
            item["keywords"] = notation.keywords(node_id)
            item["title"] = notation.title(node_id)
            item["notes"] = notation.notes(node_id)
            if notation.is_abstract(node_id):
                item["abstract"] = True
            if notation.icon(node_id):
                item["icon"] = notation.icon(node_id)
            if notation.is_boundary_parameter(node_id, owner):
                item["direction"] = nodes_in[node_id]["node"].get("direction") or "in"
                item["title"] = notation.name(node_id) or "result"
        drawn_as[node_id] = item["drawn"]

    edges_out: List[Dict] = []
    for index, edge in enumerate(edges_source):
        if not edge["resolved"]:
            continue
        if edge["from_id"] not in graph_node_ids or edge["to_id"] not in graph_node_ids:
            # from/toの一方が対象外ノード種別（式・文等）を指す場合は描画対象外。
            continue
        # 同じfrom/kind/toの組が複数回起きうる（例: 同じ相手への複数connect）ため、
        # SVG要素idとしての一意性を保証するためインデックスを含める。
        edge_out = {
            "id": f"{edge['from_id']}->{edge['kind']}->{edge['to_id']}#{index}",
            "from": edge["from_id"],
            "to": edge["to_id"],
            "kind": edge["kind"],
        }
        for field in ("label", "start", "end"):
            if edge.get(field):
                edge_out[field] = edge[field]
        if edge.get("element") in graph_node_ids:
            edge_out["element"] = edge["element"]
        for field, own in (("draw_from", "from_id"), ("draw_to", "to_id")):
            # 端を付け替える先が図に無ければ、付け替えない
            target = edge.get(field)
            if target is not None and target != edge[own] and drawn_as.get(target) in ("box", "row"):
                edge_out[field] = target
        # satisfy・verify は「満たす側 → 要求」の向きに描く。要求が図に無ければ、satisfy の箱を要求の代わりにする
        if edge["kind"] in ("satisfy", "verify"):
            edge_out["draw_from"] = edge["to_id"]
            edge_out.setdefault("draw_to", edge["from_id"])
        ends = [edge_out.get("draw_from", edge["from_id"]), edge_out.get("draw_to", edge["to_id"])]
        if any(drawn_as[i] not in ("box", "row") for i in ends) or (
            edge["kind"] == "binding" and drawn_as.get(edge.get("element")) == "row"
        ) or (
            is_typing(edge["kind"])
            and (any(drawn_as[i] == "row" for i in ends)
                 or notation.is_boundary_parameter(edge["from_id"], _effective_parent(edge["from_id"])))
        ):
            edge_out["hidden"] = True  # 関連はあるが、図には線を引かない（行の型などは、文字で示している）
        edges_out.append(edge_out)

    return {"view_type": view_type, "nodes": nodes_out, "edges": edges_out}
