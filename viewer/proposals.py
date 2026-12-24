"""変更の提案（構想書§11 Phase E、MODELING_FEATURE_PLAN.md F6）。

提案は、要素ごとの変更の一覧（`sysml_v2_checker_advanced.text_edit.apply_changes` の変更に、理由 `reason` を
付けたもの）。ここは、選んだ変更を当てたときに何が変わるか（テキスト・指摘の増減・図の差分）を求めるところまでを
持つ。提案の保存と、採る・捨てるの判断は呼び出し側（ブラウザ）に残す（§12-5 Human authority）。

- `read_proposals(answer)`: LLM の答え（JSON。前後の文や ``` があってもよい）から提案を読む。
- `build_request(...)`: 提案を頼む文面。viewer が API に送るものと、外の LLM に貼り付けるものは同じ。
- `preview(...)`: 選んだ変更を当てた結果。
"""

from __future__ import annotations

import copy
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import sysml_v2_checker_advanced
from sysml_v2_checker_advanced.parser import lint_sysml
from sysml_v2_checker_advanced.semantic_model import build_element_index, build_semantic_model
from sysml_v2_checker_advanced.text_edit import (
    Edit,
    EditError,
    ModelText,
    _plain,
    apply_changes,
    tokenize,
)
from viewer.graph_ir import (
    build_graph_ir,
)
from viewer.notation import CONNECTOR_TYPES, Notation
from viewer.svg_renderer import render_svg
from viewer.view_ir import build_view_ir

_FILE = "model.sysml"
_WRITING_GUIDE = Path(sysml_v2_checker_advanced.__file__).parent / "writing_guide.md"
# 差分の図で、消えた要素・関連の id の前に付ける（変更後の同じ id と区別する）
REMOVED_PREFIX = "-"
# 図に線で出るので、変わっても「囲む要素が変わった」とは数えないもの
_LINE_TYPES = CONNECTOR_TYPES | {"transition", "succession", "flow_stmt", "flow_usage", "message"}


class ProposalError(Exception):
    """提案として読めない。"""


# ---------------------------------------------------------------- 提案を読む

def _json_of(answer: str):
    """答えの中の JSON。全体、``` の中、最初の括弧から最後の括弧まで、の順に試す。"""
    candidates = [answer] + re.findall(r"```(?:json)?[ \t]*\r?\n(.*?)```", answer, re.DOTALL)
    starts = [i for i in (answer.find("{"), answer.find("[")) if i >= 0]
    if starts:
        candidates.append(answer[min(starts):max(answer.rfind("}"), answer.rfind("]")) + 1])
    for text in candidates:
        try:
            value = json.loads(text)
        except (ValueError, RecursionError):
            continue
        if isinstance(value, (dict, list)):
            return value
    raise ProposalError("答えの中に JSON が見つかりません")


def read_proposals(answer: str) -> List[Dict]:
    """提案の一覧 [{title, summary, changes: [{reason, change}]}]。

    `{"proposals": [提案, ...]}`・提案 1 つ・変更の一覧だけ、のどれでも読む。変更の中身（対象があるか、など）は
    当てるとき（`preview`）に確かめる。
    """
    value = _json_of(answer)
    if isinstance(value, dict) and isinstance(value.get("proposals"), list):
        items = value["proposals"]
    elif isinstance(value, list) and not any(isinstance(v, dict) and "changes" in v for v in value):
        items = [{"changes": value}]
    else:
        items = value if isinstance(value, list) else [value]
    if not items:
        raise ProposalError("提案がありません")
    out = []
    for n, item in enumerate(items, 1):
        changes = item.get("changes") if isinstance(item, dict) else None
        if not isinstance(changes, list) or not changes:
            raise ProposalError(f"提案 {n}: changes（変更の一覧）がありません")
        read = []
        for k, change in enumerate(changes, 1):
            if not isinstance(change, dict):
                raise ProposalError(f"提案 {n} の変更 {k}: オブジェクトにしてください")
            reason = change.get("reason")
            read.append({"reason": reason if isinstance(reason, str) else "",
                         "change": {key: v for key, v in change.items() if key not in ("reason", "file")}})
        title, summary = item.get("title"), item.get("summary")
        out.append({"title": title if isinstance(title, str) and title.strip() else f"提案 {n}",
                    "summary": summary if isinstance(summary, str) else "", "changes": read})
    return out


# ---------------------------------------------------------------- 提案を頼む

_FORMAT = """答えは JSON だけにしてください。形:

{"title": "案の短い名前", "summary": "何をどう変えるか、1〜2 文", "changes": [変更, ...]}

変更は次のどれか。どれにも "reason"（なぜ要るか、1 文）を付けます。要素は下の一覧の id で指します。

- {"op": "insert", "parent": id, "text": "足す要素の SysML", "after": id または "before": id（省くと最後）}
- {"op": "delete", "target": id}
- {"op": "replace", "target": id, "text": "書き直した要素の全体"}
- {"op": "rename", "target": id, "name": "新しい名前"}（参照もいっしょに直る）
- {"op": "move", "target": id, "parent": id, "after": id または "before": id（省ける）}

決まり:
- 人が 1 つずつ採るか捨てるかを決めます。1 つの変更に 1 つの意図だけを入れ、小さく分けます。
- どの変更も、下のテキスト（変更前）に対するものです。ほかの変更で足す要素を target や parent にはできません。
  足す要素どうしを入れ子にするときは、1 つの insert にまとめます。
- 頼まれていない所は変えません。名前だけの変更には replace でなく rename を使います。"""


def scope_ids(nodes: Dict[str, Dict], element_ids: Sequence[str]) -> set:
    """選んだ要素と、その中の要素。"""
    chosen = set(element_ids)

    def inside(node_id: Optional[str]) -> bool:
        while node_id is not None:
            if node_id in chosen:
                return True
            node_id = nodes[node_id]["parent_id"]
        return False

    return {node_id for node_id in nodes if inside(node_id)}


def build_request(text: str, intent: str, element_ids: Sequence[str] = (), avoid: Sequence[str] = ()) -> str:
    """提案を 1 つ頼む文面。element_ids が空なら、モデル全体が対象。"""
    model = _analyze(text)
    if model.error is not None:
        raise ProposalError(f"テキストに構文エラーがあります: {model.error}")
    scope = scope_ids(model.nodes, element_ids)
    if element_ids and not scope:
        raise ProposalError("選んだ要素が、今のテキストにありません")
    listed = [f"- {i}（{e['type']}{' ' + e['name'] if e['name'] else ''}）" for i, e in model.nodes.items()
              if e["source_range"] and (i in scope or not element_ids) and (e["name"] or i in element_ids)]
    findings = [f"- [{f['severity']}] {f['message']}" for f in model.findings]
    parts = [
        "SysML v2 のモデルに対する変更を 1 案、提案してください。",
        f"## 頼みたいこと\n\n{intent.strip()}",
        f"## 変えてよい範囲\n\n{'次の要素とその中だけ。' if element_ids else 'モデル全体。'}\n\n" + "\n".join(listed),
        f"## 今のテキスト\n\n```sysml\n{text}\n```",
        "## 今の検証の指摘\n\n" + ("\n".join(findings) if findings else "なし"),
    ]
    if avoid:
        parts.append("## すでにある案\n\n次とは考え方の違う案にしてください。\n\n" + "\n".join(f"- {a}" for a in avoid))
    parts += [f"## 答え方\n\n{_FORMAT}", "# 参考: SysML v2 の書き方\n\n" + _WRITING_GUIDE.read_text(encoding="utf-8").strip()]
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------- 解析

class _Model:
    """1 つのテキストの解析結果。覚えておいて使い回すので、中身を書き換えないこと。"""

    def __init__(self, text: str):
        self.text = text
        ast, self.semantic = build_semantic_model(text)
        self.error = ast.get("message") if ast.get("type") == "error" else None
        self.nodes: Dict[str, Dict] = {} if self.error is not None else self.semantic["nodes"]
        self.notation = None if self.error is not None else Notation(self.semantic, text)
        self.findings: List[Dict] = []
        if self.error is None:
            index = build_element_index(self.nodes)
            self.findings = [issue.to_dict(index) for issue in lint_sysml(ast)]

    def graph(self, view_type: str) -> Dict:
        return build_graph_ir(self.semantic, view_type=view_type, notation=self.notation,
                              finding_element_ids={f["element_id"] for f in self.findings if f["element_id"]})


# 変更ごとの増減を見せるのに、同じ元のテキストを何度も見る
_analyze = lru_cache(maxsize=32)(_Model)


# ---------------------------------------------------------------- 前後の要素の対応

def _moved_position(edits: Sequence[Edit]) -> Callable[[int], Optional[int]]:
    """元のテキストの位置 → 変更後の位置（書き換わった所の中なら None）。"""
    def position(p: int) -> Optional[int]:
        shift = 0
        for e in edits:
            if e.end <= p:
                shift += len(e.new) - (e.end - e.start)
            elif e.start <= p:
                return None
        return p + shift
    return position


def match_nodes(before: Dict[str, Dict], after: Dict[str, Dict], edits: Sequence[Edit]) -> Dict[str, str]:
    """前の id → 後の id。位置で対応を取る（名前の変更では、中の要素の id も変わる）。残りは同じ id どうし。"""
    position = _moved_position(edits)
    at = {(e["source_range"]["start_offset"], e["type"], e["source_range"]["end_offset"]): i
          for i, e in after.items() if e["source_range"]}
    out: Dict[str, str] = {}
    for i, e in before.items():
        if e["source_range"]:
            # 終わりは、最後の文字（`;` か `}`）の位置で比べる
            start, end = position(e["source_range"]["start_offset"]), position(e["source_range"]["end_offset"])
            found = at.get((start, e["type"], end))
            if found is not None:
                out[i] = found
    used = set(out.values())
    for i in before:
        if i not in out and i in after and i not in used:
            out[i] = i
    return out


def _own_tokens(text: str, nodes: Dict[str, Dict], shown: set) -> Dict[str, List[str]]:
    """図に出る要素 → その要素の字句（中の要素と、線で描くものは除く。書式とコメントも除く）。"""
    ranges = sorted(((e["source_range"]["start_offset"], -e["source_range"]["end_offset"], n, i)
                     for n, (i, e) in enumerate(nodes.items())
                     if e["source_range"] and (i in shown or e["type"] in _LINE_TYPES)))
    out: Dict[str, List[str]] = {i: [] for i in shown}
    stack: List[Tuple[int, str]] = []
    k = 0
    for t in tokenize(text):
        while k < len(ranges) and ranges[k][0] <= t.start:
            stack.append((-ranges[k][1], ranges[k][3]))
            k += 1
        while stack and stack[-1][0] < t.start:
            stack.pop()
        if stack and stack[-1][1] in shown and t.text not in ("{", "}", ";"):
            out[stack[-1][1]].append(_plain(t))
    return out


# ---------------------------------------------------------------- 図の差分

def _diagram(before: _Model, after: _Model, pairs: Dict[str, str], view_type: str,
             pinned_positions: Dict[str, Dict]) -> Dict:
    """変更後の図に、変更前の図にだけある要素・関連も加えたもの。nodes・edges は、変わったものだけの id → 状態。

    足した・消したは、図に出ているかでなく、モデルにあるかで決める（検証ビューは指摘のある要素の周りだけを
    出すので、前からある要素が、指摘が増えただけで図に入ることがある）。
    """
    old, new = before.graph(view_type), after.graph(view_type)
    back = {v: k for k, v in pairs.items()}

    def union_id(i: Optional[str]) -> Optional[str]:
        return None if i is None else pairs.get(i, REMOVED_PREFIX + i)

    nodes = list(new["nodes"])
    seen = {n["id"] for n in nodes}
    nodes += [{**n, "id": union_id(n["id"]), "group_id": union_id(n["group_id"])}
              for n in old["nodes"] if union_id(n["id"]) not in seen]
    shown = {n["id"] for n in nodes if not n["id"].startswith(REMOVED_PREFIX)}
    old_tokens = _own_tokens(before.text, before.nodes,
                             {back[i] for i in shown if i in back} | {n["id"] for n in old["nodes"]})
    new_tokens = _own_tokens(after.text, after.nodes, shown)
    status = {}
    for node in nodes:
        i = node["id"]
        if i not in shown:
            status[i] = "removed"
        elif i not in back:
            status[i] = "added"
        elif old_tokens[back[i]] != new_tokens[i] or before.nodes[back[i]]["type"] != after.nodes[i]["type"]:
            status[i] = "changed"

    # 同じ相手への同じ種類の線は区別が付かないので、数で比べる
    def key(start: str, end: str, e: Dict) -> Tuple:
        return (start, e["kind"], end, e.get("label"))

    had = Counter(key(union_id(e["from_id"]), union_id(e["to_id"]), e) for e in before.notation.edges if e["resolved"])
    has = Counter(key(e["from_id"], e["to_id"], e) for e in after.notation.edges if e["resolved"])
    gone, kept = had - has, Counter(had)
    edges, edge_status = list(new["edges"]), {}
    drawn = {key(e["from"], e["to"], e) for e in edges}
    for e in new["edges"]:
        k = key(e["from"], e["to"], e)
        if kept[k] > 0:
            kept[k] -= 1
        else:
            edge_status[e["id"]] = "added"
    for e in old["edges"]:
        moved = {**e, "id": REMOVED_PREFIX + e["id"], "from": union_id(e["from"]), "to": union_id(e["to"]),
                 **{f: union_id(e[f]) for f in ("draw_from", "draw_to", "element") if f in e}}
        k = key(moved["from"], moved["to"], e)
        if gone[k] > 0:
            gone[k] -= 1
            edge_status[moved["id"]] = "removed"
        elif k in drawn:
            continue
        edges.append(moved)

    graph = {"view_type": view_type, "nodes": nodes, "edges": edges}
    ids = {n["id"] for n in nodes}
    pinned = {union_id(i): p for i, p in pinned_positions.items() if i in before.nodes and union_id(i) in ids}
    return {"svg": render_svg(build_view_ir(graph, pinned_positions=pinned)), "nodes": status, "edges": edge_status,
            "before_ids": {n["id"]: back[n["id"]] for n in nodes if n["id"] in back}}


# ---------------------------------------------------------------- 指摘の増減

def _finding_changes(before: _Model, after: _Model, pairs: Dict[str, str]) -> Tuple[List[Dict], List[Dict]]:
    """(消える指摘, 増える指摘)。文面が同じもの、残りは同じ要素の同じルールのもの、を同じ指摘とみなす。"""
    gone, new = list(before.findings), list(after.findings)

    def element(f: Dict, renamed: Dict[str, str]) -> Optional[str]:
        owner = (f["element_id"] or "").split("/")[0]
        return renamed.get(owner, owner) or None

    for same in (
        lambda a, b: a["message"] == b["message"],
        lambda a, b: element(a, pairs) is not None and element(a, pairs) == element(b, {}),
    ):
        for a in list(gone):
            b = next((b for b in new if (a["severity"], a["rule"]) == (b["severity"], b["rule"]) and same(a, b)), None)
            if b is not None:
                gone = [f for f in gone if f is not a]
                new = [f for f in new if f is not b]
    return copy.deepcopy(gone), copy.deepcopy(new)


# ---------------------------------------------------------------- 当てた結果

def _outside(m: ModelText, changes: Sequence[Dict], element_ids: Sequence[str]) -> List[int]:
    """選んだ範囲の外を変える変更の番号。"""
    if not element_ids:
        return []
    scope = scope_ids(m.nodes, element_ids)
    out = []
    for n, change in enumerate(changes):
        places = [change.get("target")] + ([change["parent"]] if change.get("parent") else [])
        for place in places:
            try:
                if isinstance(place, str) and m.find(place) not in scope:
                    out.append(n)
                    break
            except EditError:
                pass  # 対象が無いことは、当てるときに知らせる
    return out


def _renumbered(message: str, selected: Sequence[int]) -> str:
    """apply_changes の「変更 N」は、選んだ中での番号。文面の先頭にだけ出る（後ろは、要素の名前などのことがある）。"""
    head = re.match(r"変更 \d+(?: と変更 \d+ の範囲|:)", message)
    if head is None:
        return message
    return re.sub(r"\d+", lambda m: str(selected[int(m[0]) - 1] + 1), head[0]) + message[head.end():]


def preview(text: str, changes: Sequence[Dict], selected: Sequence[int], view_type: Optional[str] = None,
            pinned_positions: Optional[Dict[str, Dict]] = None, element_ids: Sequence[str] = ()) -> Dict:
    """changes のうち selected（番号）を当てた結果。text は変えない（確定は呼び出し側）。

    view_type が None なら図は作らない（変更ごとの指摘の増減だけを見るとき）。
    当てられなければ `error` に理由（文面の「変更 N」は、changes の中の番号）。
    """
    before = _analyze(text)
    if before.error is not None:
        return {"error": f"テキストに構文エラーがあるので、変更を当てられません: {before.error}"}
    chosen = [changes[n] for n in selected]
    outside = _outside(ModelText("", text), changes, element_ids)
    try:
        result = apply_changes({_FILE: text}, chosen)
    except EditError as e:
        return {"error": _renumbered(str(e), selected), "outside_scope": outside}
    edits = result.edits.get(_FILE, [])
    after = _analyze(result.files[_FILE])
    pairs = match_nodes(before.nodes, after.nodes, edits)
    gone, new = _finding_changes(before, after, pairs)
    out = {
        "error": None,
        "text": after.text,
        "findings": {"before": len(before.findings), "after": len(after.findings), "removed": gone, "added": new},
        "unverified": [{"line": u["line"], "text": u["text"]} for u in result.unverified],
        "outside_scope": outside,
    }
    if view_type is not None:
        out["diagram"] = _diagram(before, after, pairs, view_type, pinned_positions or {})
    return out
