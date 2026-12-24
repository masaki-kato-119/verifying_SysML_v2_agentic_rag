"""SVGレンダラー（SysMLv2_Viewer_実装仕様書.md 5章）。

View IRを純粋に走査してSVG文字列を生成する。乱数・現在時刻等の非決定要素は
一切使わない（同じView IR入力 → 常に同じSVGバイト列。5.1節）。
"""

import re
from html import escape
from typing import Dict, List, Optional

_MARGIN = 8
_NODE_FILL = "#f5f5f5"
_NODE_STROKE = "#333333"
_EDGE_STROKE = "#666666"
_TEXT_COLOR = "#111111"

# 関連の線は Pilot（SysML v2 の図記法）に合わせる。種別 → (終わりの印, 太さ, 破線)
_MARKER_ARROW = "sysml-arrow"  # 塗りの矢印（遷移・順序・フロー・satisfy など）
_MARKER_SPECIALIZATION = "sysml-specialization"  # 白抜きの三角
_MARKER_TYPING = "sysml-typing"  # 白抜きの三角と 2 つの点（型付け）
_MARKER_REDEFINITION = "sysml-redefinition"  # 白抜きの三角と縦棒（上書き）
_MARKER_OPEN = "sysml-open"  # 開いた矢印（依存）


def _marker(marker_id: str, width: int, ref_x: int, shapes: str) -> str:
    # 線の太さに引きずられないよう、大きさは図の座標で決める
    return (
        f'<marker id="{marker_id}" viewBox="0 0 {width} 12" refX="{ref_x}" refY="6" markerUnits="userSpaceOnUse"'
        f' markerWidth="{width}" markerHeight="12" orient="auto-start-reverse">{shapes}</marker>'
    )


_TRIANGLE = f'fill="#ffffff" stroke="{_EDGE_STROKE}" stroke-width="1"'
_MARKER_DEFS = (
    "<defs>"
    + _marker(_MARKER_ARROW, 10, 9, f'<path d="M 0 2 L 10 6 L 0 10 L 3 6 z" fill="{_EDGE_STROKE}" />')
    + _marker(_MARKER_SPECIALIZATION, 14, 13, f'<path d="M 1 1 L 13 6 L 1 11 z" {_TRIANGLE} />')
    + _marker(
        _MARKER_TYPING, 20, 19,
        f'<path d="M 7 1 L 19 6 L 7 11 z" {_TRIANGLE} />'
        f'<circle cx="3" cy="2.5" r="1.7" fill="{_EDGE_STROKE}" /><circle cx="3" cy="9.5" r="1.7" fill="{_EDGE_STROKE}" />')
    + _marker(
        _MARKER_REDEFINITION, 20, 19,
        f'<path d="M 7 1 L 19 6 L 7 11 z" {_TRIANGLE} />'
        f'<path d="M 3 1 L 3 11" stroke="{_EDGE_STROKE}" stroke-width="1.5" />')
    + _marker(_MARKER_OPEN, 10, 9, f'<path d="M 1 1 L 9 6 L 1 11" fill="none" stroke="{_EDGE_STROKE}" stroke-width="1.2" />')
    + "</defs>"
)

_EDGE_STYLES = {
    "specialization": (_MARKER_SPECIALIZATION, 1, None),
    "subsetting": (_MARKER_SPECIALIZATION, 1, None),
    "redefinition": (_MARKER_REDEFINITION, 1, None),
    "feature_typing": (_MARKER_TYPING, 1, None),
    "connection": (None, 3, None),
    "binding": (None, 5, None),
    "allocation": (_MARKER_ARROW, 5, "2 6"),
    "dependency": (_MARKER_OPEN, 1, "7 5"),
}
# transition・succession・flow・satisfy・verify・perform・exhibit・include と、知らない種別
_DEFAULT_EDGE_STYLE = (_MARKER_ARROW, 1, None)

# **定義（`_def`）は直角、使用（`_usage`/`_instance`）は角丸。**
#
# SysML v2の図記法が定義と使用を角の形で区別しているので、それに合わせている
# （仕様書の Table 4 "Definition and Usage – Representative Notation"）。
# つまりこれは独自の工夫ではなく、規格への追従である。
#
# **2026-09-18にStage 3の実装を訂正した。** それまで角丸は「状態・アクション」を
# 表しており（`state_def`/`state_usage`/`action_def`/`action_usage`の4種類）、
# これはUMLで状態・アクションを角丸で描く慣習を持ち込んだものだった。SysML v2で
# 角の形が意味するのはdef/usageなので、この流用は規格と衝突していた――
# 「`state def`が角丸」は、SysML v2の記法で読めば「これはusageである」と
# 言っているに等しい。定義側を直角へ直したのはその訂正であって、
# 記法忠実度を下げる判断ではない。
#
# 境界上のポート（`_render_port_node`）はこの規則の対象外。ポートは矩形では
# なく境界上の小さな正方形で描いており、そこに角丸を入れても形が潰れて
# 読み取れないうえ、「ポートである」ことは既に形で分かっている。
_ROUNDED_CORNER_RADIUS = 10

# 表現力強化 h2: 状態遷移のtrigger/guard/effectラベル。UML/SysML標準記法の
# 慣習である「trigger [guard] / effect」文字列を、Semantic Model側
# （_format_transition_label）で組み立て済みの状態でedge["label"]として
# 受け取り、エッジの中点付近にテキストとして描画するだけの薄い対応とする。
_EDGE_LABEL_COLOR = "#444444"
_EDGE_LABEL_FONT_SIZE = 10

# 要素の種別は「«part def»」のようにギユメで囲んだ斜体で、名前の上の行に出す（Pilot と同じ）。
# `_usage`と`_instance`のどちらも「使用」側として扱う。
_USAGE_TYPE_SUFFIX_RE = re.compile(r"(_usage|_instance)$")
# 接尾辞では使用と分からないもの（動作の文・引数・端など）
_OTHER_USAGE_TYPES = {
    "perform_action", "accept_action", "send_action", "if_stmt", "loop_stmt", "for_loop_stmt", "assignment_stmt",
    "terminate_stmt", "param", "calc_parameter", "connection_end_member", "binding_connector",
}
_TYPE_KEYWORD_COLOR = "#666666"
_TYPE_KEYWORD_FONT_SIZE = 9
_ROW_FONT_SIZE = 11


def _type_keyword(node_type: str) -> str:
    """SysML v2の慣習に合わせ、定義（`_def`）は"part def"のように"def"を
    残し、使用（`_usage`/`_instance`）は接尾辞を落として"part"のように
    キーワードのみ表示する（定義・使用を区別する記法上意味のある差のため、
    単純な接尾辞除去ではなく`_def`だけ扱いを変える）。"""
    if node_type.endswith("_def"):
        return node_type[: -len("_def")].replace("_", " ") + " def"
    return _USAGE_TYPE_SUFFIX_RE.sub("", node_type).replace("_", " ")


def _is_usage_type(node_type: str) -> bool:
    """使用側（`_usage`/`_instance`）なら真。定義（`_def`）と、どちらでもない
    もの（`package`等）は偽。角の形をこれで決める（上の`_ROUNDED_CORNER_RADIUS`
    のコメント参照）。"""
    return bool(_USAGE_TYPE_SUFFIX_RE.search(node_type)) or node_type in _OTHER_USAGE_TYPES


def _source_range_attrs(source_range: Optional[Dict]) -> str:
    """source_rangeをdata-*属性の文字列へ変換する（実装仕様書5.2節）。

    source_rangeがNone（ヘルパー関数経由で生成されctxが無いノード等。
    拡張仕様書5.2章）の場合は空文字列を返し、data-*属性自体を省略する。
    """
    if source_range is None:
        return ""
    return (
        f' data-start-offset="{source_range["start_offset"]}"'
        f' data-end-offset="{source_range["end_offset"]}"'
        f' data-start-line="{source_range["start_line"]}"'
        f' data-start-column="{source_range["start_column"]}"'
        f' data-end-line="{source_range["end_line"]}"'
        f' data-end-column="{source_range["end_column"]}"'
    )


def _keywords(node: Dict) -> List[str]:
    return node["keywords"] if "keywords" in node else [_type_keyword(node["type"])]


def _open_group(node: Dict, extra_class: str = "") -> str:
    element_id = escape(node["id"], quote=True)
    return (
        f'<g class="sysml-node{extra_class}" data-element-id="{element_id}"'
        f' data-type="{escape(node["type"], quote=True)}"{_source_range_attrs(node["source_range"])}>'
    )


def _render_port_node(node: Dict) -> str:
    """表現力強化h5: ポートを、親の内部構成要素と同じ入れ子矩形ではなく、
    境界線をまたぐ小さな正方形（SysML標準のポート表記）として描く。
    正方形自体は小さく2行の種別＋名前を収める余地が無いため、名前は
    正方形の外側（配置された辺の外側）に1行の小さいテキストとして添え、
    種別キーワードはホバー用の<title>にのみ残す（クリックでのInspector連携は
    data-element-idが担うため、視覚情報を削っても要素の追跡性は失われない）。
    ラベルの左右は、View IR側が接続線の短さで決めた`port_side`
    （表現力強化: ポートの左右個別配置）にそのまま従う。左辺なら左に、
    右辺なら右にラベルを置き、ポートの箱を挟んでラベルが接続線と反対側に
    来るようにする。"""
    label = escape(node.get("title", node["label"]))
    keyword = escape(" ".join(_keywords(node)))
    x, y, width, height = node["x"], node["y"], node["width"], node["height"]
    if node.get("port_side") == "right":
        label_x, text_anchor = x + width + 4, "start"
    else:
        label_x, text_anchor = x - 4, "end"
    return (
        f"{_open_group(node, ' sysml-port-node')}"
        f"<title>«{keyword}» {label}</title>"
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}"'
        f' fill="{_NODE_FILL}" stroke="{_NODE_STROKE}" />'
        f'<text class="sysml-title" x="{label_x}" y="{y + height / 2 + 4}" fill="{_TEXT_COLOR}" font-size="10"'
        f' text-anchor="{text_anchor}">{label}</text>'
        f"</g>"
    )


def _lines(text: str, x: float, y: float) -> str:
    """改行を含む文字を 1 行ずつの tspan にする。y は 1 行目の基線。"""
    return "".join(
        f'<tspan x="{x}"' + (' dy="14">' if i else f' y="{y}">') + f"{escape(line)}</tspan>"
        for i, line in enumerate(text.split("\n"))
    )


def _render_row(node: Dict) -> str:
    """区画の 1 行。選んだとき・指摘があるときに枠が出るよう、見えない矩形を敷いておく。"""
    x, y, width, height = node["x"], node["y"], node["width"], node["height"]
    return (
        f"{_open_group(node, ' sysml-row')}"
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="transparent" />'
        f'<text class="sysml-row-text" fill="{_TEXT_COLOR}" font-size="{_ROW_FONT_SIZE}">'
        f'{_lines(node["row"], x + 6, y + 11)}</text></g>'
    )


def _render_control_node(node: Dict) -> str:
    """fork・join は太い棒、decide・merge はひし形。名前は横に小さく出す。"""
    x, y, width, height = node["x"], node["y"], node["width"], node["height"]
    if node["control"] == "bar":
        shape = f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{_NODE_STROKE}" />'
    else:
        points = f"{x + width / 2},{y} {x + width},{y + height / 2} {x + width / 2},{y + height} {x},{y + height / 2}"
        shape = (
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="transparent" />'
            f'<polygon points="{points}" fill="{_NODE_FILL}" stroke="{_NODE_STROKE}" />'
        )
    return (
        f"{_open_group(node, ' sysml-control-node')}{shape}"
        f'<text class="sysml-title" x="{x + width + 4}" y="{y + height / 2 + 4}" fill="{_TEXT_COLOR}"'
        f' font-size="10">{escape(node.get("title", node["label"]))}</text></g>'
    )


def _render_icon(kind: str, x: float, y: float) -> str:
    """アクター（人）とステークホルダー（2 人）の印。"""
    def person(px: float) -> str:
        return (f'<circle cx="{px + 5}" cy="{y + 3}" r="3" fill="{_NODE_STROKE}" />'
                f'<path d="M {px} {y + 13} a 5 6 0 0 1 10 0 z" fill="{_NODE_STROKE}" />')
    return person(x) if kind == "person" else person(x - 1) + person(x + 5)


def _frame_shape(node: Dict) -> str:
    x, y, width, height = node["x"], node["y"], node["width"], node["height"]
    rect = f'<rect x="{x}" y="{y}" width="{width}" height="{height}"'
    paint = f' fill="{_NODE_FILL}" stroke="{_NODE_STROKE}"'
    node_type = node["type"]
    if node_type == "package":  # 見出しのつまみが付いたフォルダーの形
        top = y + node.get("title_height", 30) - 8
        tab = min(width, max(60, len(node.get("title", node["label"])) * 9 + 16))
        return (
            f"{rect}{paint} />"
            f'<path class="sysml-package-tab" d="M {x} {top} L {x + tab} {top} L {x + tab} {y}" fill="none"'
            f' stroke="{_NODE_STROKE}" />'
        )
    if node_type in ("send_action", "accept_action"):  # 送信は右へ尖った形、受信は左がへこんだ形
        middle, tip = y + height / 2, 12
        points = (
            [(x, y), (x + width - tip, y), (x + width, middle), (x + width - tip, y + height), (x, y + height)]
            if node_type == "send_action"
            else [(x, y), (x + width, y), (x + width, y + height), (x, y + height), (x + tip, middle)]
        )
        path = " ".join(f"{px},{py}" for px, py in points)
        return f'{rect} fill="transparent" /><polygon points="{path}"{paint} />'
    corner = f' rx="{_ROUNDED_CORNER_RADIUS}" ry="{_ROUNDED_CORNER_RADIUS}"' if _is_usage_type(node_type) else ""
    return f"{rect}{paint}{corner} />"


def _render_symbols(node: Dict) -> str:
    """枠の中の、開始（黒丸）と終了（二重丸）。"""
    out = ""
    for kind, (x, y) in node.get("symbols", {}).items():
        cx, cy = x + 8, y + 8
        if kind == "start":
            out += f'<circle class="sysml-start" cx="{cx}" cy="{cy}" r="8" fill="{_NODE_STROKE}" />'
        else:
            out += (f'<circle class="sysml-end" cx="{cx}" cy="{cy}" r="7.5" fill="#ffffff" stroke="{_NODE_STROKE}" />'
                    f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="{_NODE_STROKE}" />')
    return out


def _render_node(node: Dict) -> str:
    if node.get("is_boundary_port"):
        return _render_port_node(node)
    if "row" in node:
        return _render_row(node)
    if "control" in node:
        return _render_control_node(node)

    x, y, width = node["x"], node["y"], node["width"]
    left = x + (14 if node["type"] == "accept_action" else 6)
    title = node.get("title", node["label"])
    parts = [_open_group(node), _frame_shape(node)]
    keywords = _keywords(node)
    parts.append(f'<text x="{left}" y="{y + 10}" fill="{_TEXT_COLOR}" font-size="12">')
    for i, keyword in enumerate(keywords):
        parts.append(
            f'<tspan class="sysml-keyword" x="{left}"' + (' dy="12"' if i else "")
            + f' fill="{_TYPE_KEYWORD_COLOR}" font-size="{_TYPE_KEYWORD_FONT_SIZE}" font-style="italic">'
            f"«{escape(keyword)}»</tspan>")
    style = ""
    if node["type"] == "package":
        style += ' font-weight="bold"'
    if node.get("abstract"):
        style += ' font-style="italic"'
    if title.split(":")[0] == "noname":
        style += ' text-decoration="line-through"'
    title_x = left + (18 if node.get("icon") else 0)
    parts.append(
        f'<tspan class="sysml-title" x="{title_x}" dy="{14 if keywords else 4}"{style}>{escape(title)}</tspan></text>')
    if node.get("icon"):
        parts.append(_render_icon(node["icon"], left, y + node.get("title_height", 30) - 17))
    for block in node.get("compartments", ()):
        top = block["y"]
        parts.append(f'<line x1="{x}" y1="{top}" x2="{x + width}" y2="{top}" stroke="{_NODE_STROKE}" stroke-width="0.5" />')
        if block["title"]:
            parts.append(
                f'<text class="sysml-compartment" x="{x + width / 2}" y="{top + 11}" text-anchor="middle"'
                f' font-style="italic" fill="{_TYPE_KEYWORD_COLOR}" font-size="10">{escape(block["title"])}</text>')
        for row in block["rows"]:
            if "id" not in row:
                parts.append(
                    f'<text class="sysml-note" fill="{_TEXT_COLOR}" font-size="{_ROW_FONT_SIZE}">'
                    f'{_lines(row["text"], left, row["y"] + 11)}</text>')
    parts.append(_render_symbols(node))
    parts.append("</g>")
    return "".join(parts)


def _render_edge(edge: Dict, elements: Dict[str, Dict]) -> str:
    edge_id = escape(edge["id"], quote=True)
    (x1, y1), (x2, y2) = edge["points"]
    kind = edge.get("kind")
    marker_id, stroke_width, dash = _EDGE_STYLES.get(kind, _DEFAULT_EDGE_STYLE)
    marker_attr = f' marker-end="url(#{marker_id})"' if marker_id else ""
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    kind_attr = f' data-kind="{escape(kind, quote=True)}"' if kind else ""
    # 実際に線を引いた相手（開始・終了の記号なら、その枠と記号の名前）
    ends = "".join(
        f' data-{name}="{escape(edge[name], quote=True)}"' for name in ("from", "to") if name in edge
    ) + "".join(f' data-{name}="true"' for name in ("start", "end") if edge.get(name))
    out = (
        f'<line class="sysml-edge" data-edge-id="{edge_id}"{kind_attr}{ends}'
        f' x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"'
        f' stroke="{_EDGE_STROKE}" stroke-width="{stroke_width}"{dash_attr}{marker_attr} />'
    )
    label = edge.get("label")
    if label:
        mid_x, mid_y = edge.get("label_at") or ((x1 + x2) / 2, (y1 + y2) / 2)
        # ラベルにも`data-edge-id`を持たせる。フィルタで線を隠すとき（app.jsの
        # applyNodeFilters）に、線だけ消えてラベルが宙に浮いて残るのを防ぐため。
        out += (
            f'<text class="sysml-edge-label" data-edge-id="{edge_id}" x="{mid_x}" y="{mid_y - 4}"'
            f' fill="{_EDGE_LABEL_COLOR}" font-size="{_EDGE_LABEL_FONT_SIZE}"'
            f' text-anchor="middle">{escape(label)}</text>'
        )
    element = elements.get(edge.get("element"))
    if element is not None:  # 線で描く要素（connect・satisfy など）は、線を選べるようにする
        return f"{_open_group(element, ' sysml-edge-node')}{out}</g>"
    return out


def render_svg(view_ir: Dict) -> str:
    """View IRからSVG文字列を生成する。

    Args:
        view_ir: viewer.view_ir.build_view_ir() が返す
            {"view_type", "nodes": [...], "edges": [...]}

    Returns:
        SVG文字列（乱数・現在時刻を使わないため、同一入力なら常に同一出力）。
    """
    nodes = view_ir["nodes"]
    if nodes:
        # pinned_positions（手動ドラッグ配置、Group3 b11/b12）は既定の座標計算
        # （常に非負）と異なり負の座標にもなりうる。viewBoxの原点を0固定のまま
        # にすると、左・上方向へドラッグした要素がviewBox外に出て完全に不可視に
        # なってしまう（ドラッグできる範囲が不自然に狭く見える原因）。最小値も
        # 併せて計算し、viewBoxの原点をずらすことで負の座標も可視範囲に含める。
        min_x = min(n["x"] for n in nodes) - _MARGIN
        min_y = min(n["y"] for n in nodes) - _MARGIN
        max_x = max(n["x"] + n["width"] for n in nodes) + _MARGIN
        max_y = max(n["y"] + n["height"] for n in nodes) + _MARGIN
        # ポート・制御の記号の名前は箱の外に出る
        for n in nodes:
            outside = 4 + 7 * len(n.get("title", n["label"]))
            if n.get("is_boundary_port") and n.get("port_side") != "right":
                min_x = min(min_x, n["x"] - outside)
            elif n.get("is_boundary_port") or "control" in n:
                max_x = max(max_x, n["x"] + n["width"] + outside)
    else:
        min_x = min_y = 0
        max_x = max_y = _MARGIN * 2
    canvas_width = max_x - min_x
    canvas_height = max_y - min_y

    # 表現力強化 Stage 0: ノードを先に、エッジを後に描画する（旧実装は逆順
    # だった）。View IR側でエッジの両端が既にノードの矩形の縁で止まるよう
    # 計算されているため（view_ir.pyの_boundary_point）、この順序でもエッジが
    # ノードの矩形に隠れることはない。念のため後勝ちの描画順にしておくことで、
    # 座標計算の誤差やstroke-widthの分だけ縁にわずかに重なっても、エッジ側が
    # 上に来て見えなくなることを防ぐ。
    edges = view_ir["edges"]
    elements = view_ir.get("edge_elements", {})
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas_width}"'
        f' height="{canvas_height}" viewBox="{min_x} {min_y} {canvas_width} {canvas_height}">',
    ]
    if edges:
        parts.append(_MARKER_DEFS)
    parts.extend(_render_node(n) for n in nodes)
    parts.extend(_render_edge(e, elements) for e in edges)
    parts.append("</svg>")
    return "".join(parts)
