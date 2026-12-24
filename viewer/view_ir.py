"""View IR構築とレイアウト（SysMLv2_Viewer_実装仕様書.md 4章）。

Graph IRから、決定的（乱数・現在時刻を一切使わない）な入れ子ボックス
レイアウトを持つView IRを作る。Phase Aでは「構造ビュー」1種類のみ。
"""

from typing import Dict, List, Optional, Tuple

from viewer.notation import CONTROL_NODES, compartment_rank

# レイアウト定数（実装仕様書4.2節：力学モデル等の非決定的手法を避け、
# 固定パラメータによる決定的な再帰配置にする）。
_PADDING = 8
# 表現力強化 h1: 種別キーワード（«package»等）と名前を2行に分けて表示する
# ようになったため（旧: 同じ行に並べていた）、ヘッダー用の高さを24→30へ
# 拡げて2行分の見た目が窮屈にならないようにする。
_LABEL_HEIGHT = 30
_MIN_WIDTH = 90
_MIN_HEIGHT = 40
_CHAR_WIDTH = 8  # ラベル長からの概算幅（フォントメトリクスは使わない簡易推定）
_WIDE_CHAR_WIDTH = 13  # 全角の文字
_EXTRA_LINE_HEIGHT = 12  # キーワードの 2 行目から（«variation» など）
_ROW_CHAR_WIDTH = 7  # 区画の行（文字が小さい）
_ROW_HEIGHT = 14
_COMPARTMENT_TITLE_HEIGHT = 13
_ICON_WIDTH = 18
_BAR_SIZE = (60, 6)  # fork・join
_DIAMOND_SIZE = (24, 24)  # decide・merge
_SYMBOL_SIZE = 16  # 開始・終了の丸
_CHILD_GAP = 28  # 上から順に積む箱の間隔（線の印が、隣の箱の文字に重ならない広さ）
_PARALLEL_EDGE_GAP = 14  # 同じ 2 つの箱を結ぶ線の間隔

# 中の並びを順序の線（transition・succession・flow）で決める枠。ほかは上から順に積む
_FLOW_FRAME_TYPES = {
    "action_def", "action_usage", "perform_action", "if_stmt", "loop_stmt", "for_loop_stmt",
    "state_def", "state_usage", "exhibit_state_usage",
}
_FLOW_EDGE_KINDS = {"transition", "succession", "flow"}

# 表現力強化h5: ポート(port_usage/port_def)は、通常の子要素のように親の
# 中に入れ子矩形として並べるのではなく、SysML標準のポート表記に合わせ、
# 親矩形の左辺に境界線をまたぐ小さな正方形として配置する。自身の子要素を
# 持つポート（flow property等がbodyに書かれている場合）は、この特別扱いを
# せず通常の子要素として扱う（ネストした内容を消さないための安全策）。
_PORT_NODE_TYPES = {"port_usage", "port_def"}
_PORT_SIZE = 14
_PORT_GAP = 6

# ポートを親のどちら側の辺に置くかを決めるとき、票を持つエッジ種別
# （`semantic_model.py`の`build_relation_edges`が出す10種のうち）。
# **ポートに物理的に刺さる線だけ**を数える。`connect`/`bind`は`connection`、
# アイテムフローは`flow`。型付け（`feature_typing`）・継承系・要求トレース
# （`satisfy`/`verify`）・振る舞いの順序（`transition`/`succession`）は
# モデル上の関係であって配線ではないので数えない（詳しい経緯は
# `port_edge_partners`を組み立てている箇所のコメント）。
_PORT_SIDE_EDGE_KINDS = frozenset({"connection", "flow", "binding", "allocation"})


def _text_width(text: str, char_width: int = _CHAR_WIDTH) -> int:
    return sum(_WIDE_CHAR_WIDTH if ord(c) >= 0x2E80 else char_width for c in text)


def _compartments(notes: List[Dict], rows: List[Dict]) -> List[Tuple[str, List[Dict]]]:
    """区画の名前 → 行。名前の順は Pilot と同じ。中は名前順で、名前の無いもの（上書き）が先。enum は書かれた順。"""
    groups: Dict[str, List[Dict]] = {}
    for line in notes:
        groups.setdefault(line["compartment"], []).append({"text": line["text"]})
    for row in sorted(rows, key=lambda r: "" if r["compartment"] == "enums" else r["text"]):
        groups.setdefault(row["compartment"], []).append({"text": row["text"], "id": row["id"]})
    return [(title, groups[title]) for title in sorted(groups, key=lambda t: (compartment_rank(t), t))]


def _rect_boundary_point(
    cx: float, cy: float, half_w: float, half_h: float, dx: float, dy: float
) -> Tuple[float, float]:
    """矩形の中心(cx, cy)から方向(dx, dy)へ進んだときに矩形の縁と交わる点を
    返す（表現力強化 Stage 0）。中心同士を直線で結ぶと矩形の内部を必ず貫通し、
    ノードを後から重ねて描く限りその区間が隠れて見えなくなるため、エッジの
    両端をあらかじめ矩形の縁で止める。"""
    if dx == 0 and dy == 0:
        return cx, cy
    candidates = []
    if dx != 0:
        candidates.append(half_w / abs(dx))
    if dy != 0:
        candidates.append(half_h / abs(dy))
    t = min(candidates)
    return cx + t * dx, cy + t * dy


def build_view_ir(graph_ir: Dict, collapsed_ids=None, pinned_positions=None) -> Dict:
    """Graph IRからView IR（構造ビュー）を構築する。

    Args:
        graph_ir: {"nodes": [{"id","type","label","group_id"}, ...],
            "edges": [{"id","from","to","kind"}, ...]}（viewer.graph_ir参照）
        collapsed_ids: 折りたたむノードidの集合（Group2 b10, V4）。指定した
            ノードの子孫（孫以降を含む）をレイアウト計算・出力の両方から
            除外し、指定ノード自身は子を持たない葉として最小サイズで描画する。
            省略時は従来どおり全ノードを描画する（後方互換）。
        pinned_positions: 手動配置を尊重するノードid→{"x","y"}の辞書
            （Group3 b11/b12。表現力強化「手動レイアウトの階層整合性」案Bで
            座標の意味を変更した）。**親を持つノードについては、値は親の
            内容領域の起点（親の描画位置 + パディング + ラベル高さ。非ピン留め
            の子が通常並ぶのと同じ基準点）からの相対オフセットとして解釈する。
            親要素はこの相対オフセットも包含するよう自身のサイズを拡張する**
            （子が親の矩形からはみ出して見える不整合を解消するため）。
            親を持たない（ルート直下の）ノードは、相対化の基準となる親が
            存在しないため従来どおり絶対座標のまま扱う。
            兄弟の通常配置（フロー配置）はピン留めの有無に関わらず必ず計算し
            続ける――ピン留めされた子も自身の「通常時のスロット」の高さ分は
            引き続きcursorを進めるため、ピン留めしても他の兄弟の位置はずれない
            （b11時点で確立した「兄弟は影響を受けない」という保証を維持する）。
            重なり自体を解消する制約解法までは行わない――既存コードの
            「手動調整はPhase D以降の課題」という割り切り（4.2節）を踏襲した
            設計判断。省略時は従来どおり（後方互換）。

    Returns:
        {"view_type": graph_irのview_type（省略時は"structure"を既定とする）,
         "nodes": [{"id","x","y","width","height"}, ...]（絶対座標）,
         "edges": [{"id","kind","points": [[x,y],[x,y]]}, ...]}
        （"kind"は表現力強化Stage 1でSVGレンダラーが矢印・線種を描き分けるために
        Graph IRからそのまま引き継ぐ）
    """
    collapsed_ids = collapsed_ids or set()
    pinned_positions = pinned_positions or {}
    nodes_by_id = {n["id"]: n for n in graph_ir["nodes"]}

    children_by_parent: Dict[Optional[str], List[str]] = {}
    rows_by_parent: Dict[str, List[Dict]] = {}
    inline_ids: set = set()  # 箱を持たないもの（区画の行、線・キーワードで描くもの）
    for node in graph_ir["nodes"]:
        drawn = node.get("drawn", "box")
        if drawn == "row" and node["group_id"] is not None:
            rows_by_parent.setdefault(node["group_id"], []).append(node)
        if drawn != "box":
            inline_ids.add(node["id"])
            continue
        children_by_parent.setdefault(node["group_id"], []).append(node["id"])
    # 同一入力に対し常に同じ配置になるよう、子の並びをstable_idの辞書順に固定する。
    for parent_id in children_by_parent:
        children_by_parent[parent_id].sort()

    # collapsed_idsで指定されたノードの子孫（孫以降を含む）を、レイアウト・
    # 出力の両方から除外する集合として先に確定させる。
    excluded_ids: set = set()

    def _collect_descendants(node_id: str) -> None:
        for child_id in children_by_parent.get(node_id, []):
            if child_id not in excluded_ids:
                excluded_ids.add(child_id)
                _collect_descendants(child_id)

    for collapsed_id in collapsed_ids:
        if collapsed_id in nodes_by_id:
            _collect_descendants(collapsed_id)

    def _children_of(node_id) -> List[str]:
        if node_id in collapsed_ids:
            return []  # 折りたたみ対象自身は子を持たない葉として扱う。
        return [c for c in children_by_parent.get(node_id, []) if c not in excluded_ids]

    def _is_boundary_port(node_id) -> bool:
        """表現力強化h5: 自身の子を持たない単純なポートだけを境界表示の
        対象にする（flow property等のbodyを持つポートは、内容を消さない
        よう通常の入れ子矩形のまま扱う）。動作の引数（`direction`を持つ）も境界に描く。"""
        node = nodes_by_id[node_id]
        if node["group_id"] is None and node["type"] not in _PORT_NODE_TYPES:
            return False
        return (node["type"] in _PORT_NODE_TYPES or bool(node.get("direction"))) \
            and not _children_of(node_id) and not rows_by_parent.get(node_id)

    def _header(node_id) -> Tuple[int, int, List[Dict], int]:
        """枠の上の部分: (幅, 名前までの高さ, 区画, 中身が始まるまでの高さ)。区画の y は枠の上からの位置。"""
        node = nodes_by_id[node_id]
        lines = max(1, len(node.get("keywords", ())))
        title_height = _LABEL_HEIGHT + (lines - 1) * _EXTRA_LINE_HEIGHT
        width = _text_width(node.get("title", node["label"])) + (_ICON_WIDTH if node.get("icon") else 0)
        width = max([width, *(_text_width(k, 6) + 12 for k in node.get("keywords", ()))])
        y = title_height
        blocks = []
        if node_id not in collapsed_ids:
            for title, entries in _compartments(node.get("notes", ()), rows_by_parent.get(node_id, ())):
                block = {"title": title, "y": y, "rows": []}
                y += _COMPARTMENT_TITLE_HEIGHT if title else 4
                width = max(width, _text_width(title, _ROW_CHAR_WIDTH))
                for entry in entries:
                    text_lines = entry["text"].split("\n")
                    height = _ROW_HEIGHT * len(text_lines)
                    block["rows"].append({**entry, "y": y, "height": height})
                    width = max([width, *(_text_width(t, _ROW_CHAR_WIDTH) for t in text_lines)])
                    y += height
                y += 4
                blocks.append(block)
        return width + 2 * _PADDING, title_height, blocks, y

    def _control_shape(node_id) -> Optional[str]:
        """fork・join は棒、decide・merge はひし形。引数などを持つものは、描く場所が要るので普通の箱。"""
        if _children_of(node_id) or rows_by_parent.get(node_id):
            return None
        return CONTROL_NODES.get(nodes_by_id[node_id]["type"])

    headers = {n["id"]: _header(n["id"]) for n in graph_ir["nodes"] if n["id"] not in inline_ids}

    # 枠ごとの、中の順序の線（子から子へ。None は開始・終了の記号）。枠の None は、親が図に無い要素の並び
    frame_links: Dict[Optional[str], List[Tuple[Optional[str], Optional[str]]]] = {}
    flow_links: Dict[Optional[str], List[Tuple[Optional[str], Optional[str]]]] = {}  # 物の流れ。順序の線が無い枠でだけ使う
    is_flow_view = graph_ir.get("view_type") in ("state_machine", "activity")
    declared_at = {n["id"]: i for i, n in enumerate(graph_ir["nodes"])}

    def _child_in(frame: Optional[str], node_id: Optional[str]) -> Optional[str]:
        while node_id is not None and nodes_by_id[node_id]["group_id"] != frame:
            node_id = nodes_by_id[node_id]["group_id"]
        return node_id

    for edge in graph_ir["edges"]:
        if edge.get("kind") not in _FLOW_EDGE_KINDS or edge["from"] not in nodes_by_id or edge["to"] not in nodes_by_id:
            continue
        if edge.get("start") and edge.get("end"):
            continue
        if edge.get("start"):
            frame_links.setdefault(edge["from"], []).append((None, _child_in(edge["from"], edge["to"])))
        elif edge.get("end"):
            frame_links.setdefault(edge["to"], []).append((_child_in(edge["to"], edge["from"]), None))
        else:
            frame = nodes_by_id[edge["from"]]["group_id"]
            while True:
                a, b = _child_in(frame, edge["from"]), _child_in(frame, edge["to"])
                if a is not None and b is not None:
                    if a != b:
                        (flow_links if edge["kind"] == "flow" else frame_links).setdefault(frame, []).append((a, b))
                    break
                if frame is None:
                    break
                frame = nodes_by_id[frame]["group_id"]

    def _slots(node_id: Optional[str], children: List[str]) -> Tuple[Dict[str, Tuple[int, int]], Dict[str, Tuple[int, int]]]:
        """枠の中の並び（中身の起点からの位置）と、開始・終了の記号の位置。大きさは決まっていること。"""
        slots: Dict[str, Tuple[int, int]] = {}
        symbols: Dict[str, Tuple[int, int]] = {}
        links = frame_links.get(node_id) or flow_links.get(node_id, [])
        in_order = is_flow_view if node_id is None else (
            nodes_by_id[node_id]["type"] in _FLOW_FRAME_TYPES or node_id in frame_links)
        if not in_order or not (links or len(children) > 1):
            y = 0
            for child_id in children:
                slots[child_id] = (0, y)
                y += sizes[child_id][1] + _CHILD_GAP
            return slots, symbols
        ordered = sorted(children, key=declared_at.__getitem__)
        linked = {i for link in links for i in link if i is not None}
        layer_of = _assign_layers([c for c in ordered if c in linked], [(a, b) for a, b in links if b is not None])
        layers: Dict[int, List[str]] = {}
        for child_id in ordered:
            if child_id in linked:
                layers.setdefault(layer_of[child_id], []).append(child_id)
        rows = [layers[k] for k in sorted(layers)]
        alone = [c for c in ordered if c not in linked]  # 順序の線が無いものは、一番下に並べる

        def row_width(row: List[str]) -> int:
            return sum(sizes[c][0] for c in row) + _FLOW_NODE_GAP * (len(row) - 1)

        full = max([_SYMBOL_SIZE, *(row_width(row) for row in rows)])
        y = 0

        def put(row: List[str], x: int) -> None:
            for child_id in row:
                slots[child_id] = (x, y)
                x += sizes[child_id][0] + _FLOW_NODE_GAP

        if any(a is None for a, _ in links):
            symbols["start"] = ((full - _SYMBOL_SIZE) // 2, y)
            y += _SYMBOL_SIZE + _FLOW_SYMBOL_GAP
        for i, row in enumerate(rows):
            put(row, (full - row_width(row)) // 2)
            y += max(sizes[c][1] for c in row) + (_FLOW_LAYER_GAP if i + 1 < len(rows) else _FLOW_SYMBOL_GAP)
        if any(b is None for _, b in links):
            symbols["end"] = ((full - _SYMBOL_SIZE) // 2, y)
            y += _SYMBOL_SIZE + _FLOW_SYMBOL_GAP
        if alone:
            put(alone, 0)
        return slots, symbols

    symbols_of: Dict[str, Dict[str, Tuple[int, int]]] = {}
    slots_of: Dict[str, Dict[str, Tuple[int, int]]] = {}

    def _split_children(node_id) -> Tuple[List[str], List[str]]:
        children = _children_of(node_id)
        ports = [c for c in children if _is_boundary_port(c)]
        regular = [c for c in children if c not in ports]
        return regular, ports

    sizes: Dict[str, Tuple[int, int]] = {}
    positions: Dict[str, Tuple[int, int]] = {}
    # ノードごとの「フロー原点からのずれ」。ピン留めされた子が通常のフロー
    # 領域より左・上にはみ出す場合、親の矩形自体をその分だけ左・上に広げる
    # 必要がある。この値がその「広げ幅」（0以下の値）を保持する。
    content_offset: Dict[str, Tuple[int, int]] = {}
    # 表現力強化: ポートは「どちらの辺（左/右）に置けば接続先までの線が
    # 短くなるか」を、接続先の確定済み座標を見て決める必要がある。しかし
    # 接続先ノードは兄弟や別の subtree のこともあり、place()の再帰中には
    # まだ座標が確定していない場合がある。そのため place() ではポートの
    # 最終配置を行わず、(親id, ポートid一覧)だけを記録しておき、全ノードの
    # 配置が確定した後（全rootのplace()完了後）にまとめて解決する。
    pending_ports: List[Tuple[str, List[str]]] = []
    # 中身（子・開始と終了の記号）の位置の起点。ピン留めの座標もここから測る
    content_origin: Dict[str, Tuple[int, int]] = {}

    def compute_size(node_id: str) -> Tuple[int, int]:
        children = _children_of(node_id)
        header_width, _, _, header_height = headers[node_id]
        control = _control_shape(node_id)
        if control is not None:
            sizes[node_id] = _BAR_SIZE if control == "bar" else _DIAMOND_SIZE
            content_offset[node_id] = (0, 0)
            return sizes[node_id]
        if not children:
            size = (max(_MIN_WIDTH, header_width), max(_MIN_HEIGHT, header_height))
            sizes[node_id] = size
            content_offset[node_id] = (0, 0)
            return size

        regular_children, port_children = _split_children(node_id)
        # ポートは正方形固定サイズとし、通常のcompute_size再帰（テキスト幅
        # ベースの_leaf_size）は適用しない（境界線をまたぐ小さな記号として
        # 描くだけで、名前の長さに応じて矩形を広げる必要が無いため）。
        for port_id in port_children:
            sizes[port_id] = (_PORT_SIZE, _PORT_SIZE)
            content_offset[port_id] = (0, 0)

        # 通常のフロー上の「スロット」割り当て（cursorの進み方）自体は、
        # ピン留めの有無に関わらず全ての子について計算する（後述のplace()でも
        # 同様。兄弟の位置をピン留めの影響から独立させるため、これは変更しない）。
        # 一方、親の矩形サイズの下限（flow_width/flow_height）は、ピン留めされた
        # 子の「使われなくなった通常スロット」まで含めてしまうと、子をどれだけ
        # コンパクトに動かしても親が縮まらなくなる（ユーザー報告のバグ）。
        # 未ピン留めの子だけを対象に「実際に描画される位置」の外接を取ることで、
        # 全ての子をピン留めして詰めれば親も縮むようにする。
        for child_id in regular_children:
            compute_size(child_id)
        slots, symbols = _slots(node_id, regular_children)
        slots_of[node_id], symbols_of[node_id] = slots, symbols
        flow_width, flow_height = 0, 0
        for child_id, (slot_x, slot_y) in slots.items():
            if pinned_positions.get(child_id) is None:
                flow_width = max(flow_width, slot_x + sizes[child_id][0])
                flow_height = max(flow_height, slot_y + sizes[child_id][1])
        for symbol_x, symbol_y in symbols.values():
            flow_width = max(flow_width, symbol_x + _SYMBOL_SIZE)
            flow_height = max(flow_height, symbol_y + _SYMBOL_SIZE)

        # ポートは親の左辺に均等間隔で並ぶため、その縦方向の必要量
        # （境界表示の対象がポートしか無い場合など）で高さの下限を確保する。
        if port_children:
            port_strip_height = len(port_children) * _PORT_SIZE + (len(port_children) - 1) * _PORT_GAP
            flow_height = max(flow_height, port_strip_height)

        # 親の内容領域は「通常のフロー領域」と「各ピン留め子の相対矩形」の
        # 和集合の外接矩形にする。ピン留め子がフロー領域より左・上にはみ出す
        # 場合はcontent_left/topが負になり、後述のplace()で親の矩形自体を
        # その分だけ左・上にずらして広げる。
        content_left, content_top = 0, 0
        content_right, content_bottom = flow_width, flow_height
        for child_id in regular_children:
            pinned = pinned_positions.get(child_id)
            if pinned is None:
                continue
            child_w, child_h = sizes[child_id]
            content_left = min(content_left, pinned["x"])
            content_top = min(content_top, pinned["y"])
            content_right = max(content_right, pinned["x"] + child_w)
            content_bottom = max(content_bottom, pinned["y"] + child_h)

        width = max(_MIN_WIDTH, header_width, (content_right - content_left) + 2 * _PADDING)
        height = header_height + (content_bottom - content_top) + 2 * _PADDING
        size = (width, height)
        sizes[node_id] = size
        content_offset[node_id] = (content_left, content_top)
        return size

    def place(node_id: str, anchor_x: int, anchor_y: int) -> None:
        """anchor_x/yは「親から見た通常のフロー配置上の位置」。実際の矩形は
        content_offset分だけずらして配置する（ピン留め子を包含するための
        拡張分。ピン留めが無ければcontent_offsetは(0, 0)で従来と同じ）。"""
        offset_x, offset_y = content_offset.get(node_id, (0, 0))
        x, y = anchor_x + offset_x, anchor_y + offset_y
        positions[node_id] = (x, y)
        children = _children_of(node_id)
        if not children:
            return
        regular_children, port_children = _split_children(node_id)
        origin_x = anchor_x + _PADDING
        origin_y = anchor_y + headers[node_id][3] + _PADDING
        content_origin[node_id] = (origin_x, origin_y)
        for child_id in regular_children:
            slot_x, slot_y = slots_of[node_id][child_id]
            pinned = pinned_positions.get(child_id)
            if pinned is not None:
                place(child_id, origin_x + pinned["x"], origin_y + pinned["y"])
            else:
                place(child_id, origin_x + slot_x, origin_y + slot_y)

        if port_children:
            # ポート自身の最終座標は、全ノードの配置が確定した後の
            # _place_pending_ports()でまとめて決める（下記コメント参照）。
            pending_ports.append((node_id, list(port_children)))

    # group_id が None のノード（ルートのみのはず。Semantic Modelのルートは
    # 常に1個。$root自身のparent_id=Noneであるため）を最上位として配置する。
    # ルート直下のノードには相対化の基準となる親が無いため、ピン留めされて
    # いれば従来どおり絶対座標として扱う。
    roots = sorted(c for c in children_by_parent.get(None, []) if c not in excluded_ids)
    cursor_x = _PADDING
    for root_id in roots:
        compute_size(root_id)
    root_slots = _slots(None, roots)[0] if is_flow_view else {}
    for root_id in roots:
        flow_x, flow_y = cursor_x, _PADDING
        if root_id in root_slots:
            flow_x, flow_y = (_PADDING + v for v in root_slots[root_id])
        cursor_x += sizes[root_id][0] + _PADDING
        pinned = pinned_positions.get(root_id)
        if pinned is not None:
            offset_x, offset_y = content_offset[root_id]
            place(root_id, pinned["x"] - offset_x, pinned["y"] - offset_y)
        else:
            place(root_id, flow_x, flow_y)

    # 表現力強化: ポートの左右配置は、接続先ノードの確定済み座標との
    # 距離で個々のポートごとに決める（辺の中央付近を基準に、接続線が
    # 短くなる側へ）。全rootのplace()が完了し、全ノードの座標が
    # 確定した後でなければ接続先の位置が分からないため、ここでまとめて
    # 処理する。
    # **配線されるエッジだけを数える。** 当初は全エッジを見ていたが、そうすると
    # ポートの**型**（`port po : Pw;` の `feature_typing` エッジ）が左右の判定に
    # 票を投じてしまう。`port def` は普通パッケージ直下に置かれるので、その
    # ボックスは深く入れ子になったポートから見て常に同じ方向にあり、本物の接続の
    # 判定を押し切ることがある（2026-09-18のユーザー報告「階層をまたぐポートが
    # 右へ動かないことがある」の原因）。実測した例では、本物の接続は左を
    # 52対54で選んでいたのに、型エッジが右を60対46で選び、合計112対100で
    # 右に決まっていた。
    #
    # 型・継承・要求トレースはモデル上の関係であって、ポートに刺さる線ではない。
    # 配線が無いポートはどちらの辺に置いても線は短くならないので、既定の左でよい。
    #
    # 既存テストがこれを捕まえられなかったのは、どれも型無しのポート
    # （`port leftish;`）を使っていたため。実モデルのポートはほぼ必ず型を持つ。
    port_edge_partners: Dict[str, List[str]] = {}
    for edge in graph_ir["edges"]:
        if edge.get("kind") not in _PORT_SIDE_EDGE_KINDS:
            continue
        port_edge_partners.setdefault(edge["from"], []).append(edge["to"])
        port_edge_partners.setdefault(edge["to"], []).append(edge["from"])

    # ポート同士が直接繋がる（例: 出力ポート→入力ポート）ことも多く、その
    # 場合は接続先もこの時点ではまだ最終座標が無い（このブロックでこれから
    # 決める側のため）。処理順によって「まだ決まっていない側」を除外して
    # しまうと片方だけ判定が狂うため、ポートの相手を直接参照する代わりに
    # 「そのポートの親ボックス」の確定済み座標で代用する（親は必ずこの
    # 時点までに配置済み。ポート自身の位置は親のすぐ縁なので、左右判定の
    # 目的には十分な近似になる）。
    port_parent: Dict[str, str] = {
        port_id: parent_id for parent_id, port_children in pending_ports for port_id in port_children
    }

    def _approx_rect(node_id: str) -> Optional[Tuple[float, float, float, float]]:
        anchor_id = port_parent.get(node_id, node_id)
        if anchor_id not in positions:
            return None
        x, y = positions[anchor_id]
        w, h = sizes[anchor_id]
        return x, y, w, h

    # **各ポートを独立に決める。** 相手ポートの仮配置を見て測り直す2巡目を
    # 試したが（2026-09-18）、互いに繋がった2つのポートが相手の1巡目の位置を
    # 見て揃って反対側へ移り、結果として線が伸びた（実測: 68 → 116）。
    # 相互に繋がるポート対の最短化は「両方を同じ側へ」という**連立した**判断で
    # あって、片方ずつ貪欲に決める形では表現できない。ここは独立判断のままにし、
    # 限界はCOVERAGE.md §6に記録してある。
    def _preferred_side(port_id: str, parent_x: float, parent_width: float) -> str:
        direction = nodes_by_id[port_id].get("direction")
        if direction:  # 動作の引数は、入力が左、出力が右
            return "right" if direction in ("out", "return") else "left"
        partner_rects = [
            rect
            for rect in (_approx_rect(pid) for pid in port_edge_partners.get(port_id, []))
            if rect is not None
        ]
        if not partner_rects:
            return "left"  # 接続が無い（または相手の位置が分からない）ポートは、従来通り左辺を既定とする。
        left_x = parent_x - _PORT_SIZE / 2
        right_x = parent_x + parent_width - _PORT_SIZE / 2
        left_total = right_total = 0.0
        for px, py, pw, ph in partner_rects:
            partner_cx = px + pw / 2
            left_total += abs(left_x - partner_cx)
            right_total += abs(right_x - partner_cx)
        return "left" if left_total <= right_total else "right"

    port_sides: Dict[str, str] = {}
    for parent_id, port_children in pending_ports:
        parent_x, parent_y = positions[parent_id]
        parent_width, parent_height = sizes[parent_id]
        left_ports = []
        right_ports = []
        for port_id in port_children:
            side = _preferred_side(port_id, parent_x, parent_width)
            port_sides[port_id] = side
            (left_ports if side == "left" else right_ports).append(port_id)

        for side, group in (("left", left_ports), ("right", right_ports)):
            if not group:
                continue
            total_height = len(group) * _PORT_SIZE + (len(group) - 1) * _PORT_GAP
            port_y = parent_y + (parent_height - total_height) / 2
            port_x = (
                parent_x - _PORT_SIZE / 2
                if side == "left"
                else parent_x + parent_width - _PORT_SIZE / 2
            )
            for port_id in group:
                positions[port_id] = (port_x, port_y)
                port_y += _PORT_SIZE + _PORT_GAP

    # type/label/source_rangeはGraph IRからそのまま引き継ぐ（5章のSVG
    # レンダラーがレイアウト結果に加えてこれらを必要とするため。View IRは
    # 「幾何情報だけ」ではなく、レンダラーへの唯一の入力として自己完結させる）。
    nodes_out = []
    for nid in sorted(headers):
        if nid in excluded_ids:
            continue
        node = nodes_by_id[nid]
        x, y = positions[nid]
        out = {
            "id": nid,
            "type": node["type"],
            "label": node["label"],
            "source_range": node["source_range"],
            "x": x, "y": y,
            "width": sizes[nid][0], "height": sizes[nid][1],
            # 表現力強化h5: SVGレンダラーが「境界線をまたぐ小さな正方形」として
            # 描くべきポートかどうかを、幅・高さの偶然の一致に頼らず明示的に
            # 伝える（自身の子を持つポートはNoneやフラグ無しではなく明示的に
            # Falseになり、通常の入れ子矩形として描かれる）。
            "is_boundary_port": _is_boundary_port(nid),
            # 表現力強化: ポートがどちら側の辺に配置されたか（"left"/"right"）を
            # 明示的に伝える。SVGレンダラーは親の矩形情報を持たないため、
            # ラベルテキストを正方形のどちら側に置くかをこのフラグだけで
            # 判断できるようにする（幾何情報からの再推測を避ける）。
            "port_side": port_sides.get(nid),
            **{k: node[k] for k in ("keywords", "title", "abstract", "icon") if k in node},
        }
        if _control_shape(nid) is not None:
            out["control"] = _control_shape(nid)
        elif nid not in port_sides:
            out["title_height"] = headers[nid][1]
            blocks = [{**b, "y": y + b["y"], "rows": [{**r, "y": y + r["y"]} for r in b["rows"]]}
                      for b in headers[nid][2]]
            if blocks:
                out["compartments"] = blocks
        if nid in content_origin:
            origin = content_origin[nid]
            out["content_origin"] = list(origin)
            symbols = {k: [origin[0] + sx, origin[1] + sy] for k, (sx, sy) in symbols_of[nid].items()}
            if symbols:
                out["symbols"] = symbols
        nodes_out.append(out)
        # 区画の行も、選択・指摘・差分の対象になる要素なので、1 つのノードとして出す
        for block in out.get("compartments", ()):
            for row in block["rows"]:
                if "id" in row:
                    rect = (x, row["y"], sizes[nid][0], row["height"])
                    positions[row["id"]], sizes[row["id"]] = rect[:2], rect[2:]
                    source = nodes_by_id[row["id"]]
                    nodes_out.append({
                        "id": row["id"], "type": source["type"], "label": source["label"],
                        "source_range": source["source_range"],
                        "x": rect[0], "y": rect[1], "width": rect[2], "height": rect[3],
                        "is_boundary_port": False, "port_side": None, "row": row["text"],
                    })

    def _symbol_or_center(node_id: str, symbol: Optional[str]) -> Tuple[float, float, float, float]:
        """線の端の (中心 x, 中心 y, 幅の半分, 高さの半分)。"""
        if symbol is not None:
            ox, oy = content_origin[node_id]
            sx, sy = symbols_of[node_id][symbol]
            half = _SYMBOL_SIZE / 2
            return ox + sx + half, oy + sy + half, half, half
        (x, y), (w, h) = positions[node_id], sizes[node_id]
        return x + w / 2, y + h / 2, w / 2, h / 2

    # 非包含エッジ（specialization/feature_typing/connection等）は、ボックス
    # 配置が確定した後に両端を結ぶ直線として後処理する（実装仕様書4.2節：
    # 交差は許容し、手動調整はPhase D以降の課題とする）。両端は中心同士では
    # なく矩形の縁（Stage 0）とすることで、ノードの矩形に隠れる区間を無くす。
    # 折りたたみで除外された子孫を指すエッジは、両端の位置が存在しないため
    # 描画対象から除く（3.3節の「宙に浮いた矢印を避ける」設計と同じ考え方）。
    edges_out = []
    drawn_pairs: Dict[Tuple, int] = {}
    pair_total: Dict[Tuple, int] = {}
    drawable = []
    for edge in graph_ir["edges"]:
        if edge.get("hidden"):
            continue
        start, to = edge.get("draw_from", edge["from"]), edge.get("draw_to", edge["to"])
        if start not in positions or to not in positions:
            continue  # 折りたたんだ枠の中
        first, last = ("start" if edge.get("start") else None), ("end" if edge.get("end") else None)
        if (first and first not in symbols_of.get(start, ())) or (last and last not in symbols_of.get(to, ())):
            continue
        pair = tuple(sorted(((start, first or ""), (to, last or ""))))
        pair_total[pair] = pair_total.get(pair, 0) + 1
        drawable.append((edge, start, first, to, last, pair))
    for edge, start, first, to, last, pair in drawable:
        from_x, from_y, from_w, from_h = _symbol_or_center(start, first)
        to_x, to_y, to_w, to_h = _symbol_or_center(to, last)
        dx, dy = to_x - from_x, to_y - from_y
        from_point = _rect_boundary_point(from_x, from_y, from_w, from_h, dx, dy)
        to_point = _rect_boundary_point(to_x, to_y, to_w, to_h, -dx, -dy)
        # 同じ 2 つを結ぶ線（行きと帰りの遷移など）は、重ならないよう横にずらす
        index = drawn_pairs.get(pair, 0)
        drawn_pairs[pair] = index + 1
        total = pair_total[pair]
        # 小さな箱（ポートなど）では、箱からはみ出さない間隔にする
        gap = min(_PARALLEL_EDGE_GAP, 2 * min(from_w, from_h, to_w, to_h) / total)
        shift = (index - (total - 1) / 2) * gap
        length = (dx * dx + dy * dy) ** 0.5
        if shift and length:
            sign = 1 if (start, first or "") == pair[0] else -1  # 向きによらず同じ側へ数える
            ox, oy = -dy / length * shift * sign, dx / length * shift * sign
            from_point = (from_point[0] + ox, from_point[1] + oy)
            to_point = (to_point[0] + ox, to_point[1] + oy)
        edge_out = {
            "id": edge["id"],
            "kind": edge.get("kind"),  # 表現力強化Stage 1: SVGレンダラーが種別ごとに矢印・線種を描き分けるために保持する。
            "from": start, "to": to,
            "points": [list(from_point), list(to_point)],
        }
        if total > 1 and edge.get("label"):  # 並んだ線の文字が重ならないよう、線の上でずらす
            t = (index + 1) / (total + 1)
            t = t if (start, first or "") == pair[0] else 1 - t
            edge_out["label_at"] = [from_point[0] + (to_point[0] - from_point[0]) * t,
                                    from_point[1] + (to_point[1] - from_point[1]) * t]
        for field in ("label", "element", "start", "end"):
            if edge.get(field):
                edge_out[field] = edge[field]
        edges_out.append(edge_out)

    # 線で描く要素（connect・satisfy など）。線を選べるようにするために渡す
    edge_elements = {e["element"]: {k: nodes_by_id[e["element"]][k] for k in ("id", "type", "source_range")}
                     for e in edges_out
                     if "element" in e and nodes_by_id[e["element"]].get("drawn") == "edge"}
    return {"view_type": graph_ir.get("view_type", "structure"), "nodes": nodes_out, "edges": edges_out,
            "edge_elements": edge_elements}


# --- 動作・状態の枠の中の並び ------------------------------------------------
# 有向グラフの順序（transition・succession・flow）だけを見て、上から下へ層に並べる。

_FLOW_LAYER_GAP = 44  # 層と層の間の縦方向の間隔
_FLOW_SYMBOL_GAP = 28  # 開始・終了の記号との間隔
_FLOW_NODE_GAP = 24  # 同じ層内でのノード間の横方向の間隔


def _assign_layers(node_ids: List[str], links: List[Tuple[Optional[str], str]]) -> Dict[str, int]:
    """順序の線（前, 後）から層の番号（0 が一番上）を決める。前が None なら、後は開始の記号の次。

    深さ優先でたどって、たどっている途中の要素へ戻る線（ループ）を除き、残りの線で最長の道のりを層にする。
    開始の次の要素、それ以外は node_ids の順にたどるので、同じ入力なら同じ結果になる。
    """
    after: Dict[str, List[str]] = {i: [] for i in node_ids}
    before: Dict[str, List[str]] = {i: [] for i in node_ids}
    firsts = [b for a, b in links if a is None and b in after]
    order: List[str] = []  # 後から着くものが先に入る（帰りがけ順）
    state: Dict[str, int] = {}  # 1 = たどっている途中、2 = 済み
    for a, b in links:
        if a in after and b in after and b not in after[a]:
            after[a].append(b)
    has_before = {b for bs in after.values() for b in bs}
    for root in [*firsts, *(i for i in node_ids if i not in has_before), *node_ids]:
        if root in state:
            continue
        state[root] = 1
        stack = [(root, iter(after[root]))]
        while stack:
            node, rest = stack[-1]
            child = next(rest, None)
            if child is None:
                state[node] = 2
                order.append(node)
                stack.pop()
            elif state.get(child) != 1:
                before[child].append(node)
                if child not in state:
                    state[child] = 1
                    stack.append((child, iter(after[child])))
    layer: Dict[str, int] = {}
    for node in reversed(order):
        layer[node] = max((layer[p] + 1 for p in before[node]), default=0)
    return layer
