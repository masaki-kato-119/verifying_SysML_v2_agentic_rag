"""検証器がエラーにしない、設計の誤りの検査（2026-12-24、MODELING_FEATURE_PLAN.md の F4）。

LLM が書いたモデルに、検証を通っても残りやすい 4 つの誤り（前の評価の R23〜R26）。文法と型は正しいので
lint の指摘にはせず、MCP の review_sysml_model が「直すか、意図どおりかを確かめる」指摘として返す。
生成の評価（eval/generation/measure.py）も同じ検査で数える。

- verify_literal: 検証ケースの判定が、比べる片方がリテラル（`agv.mass <= 250 [kg]`）。要求の属性か
  要求の呼び出しで判定していない。検証ケース 1 つにつき 1 件。
- exhibit_unbound: `exhibit state` の型の状態定義で、遷移のガードが使う入力（`in` の属性・項目と、値も
  既定値も無い属性）を、exhibit で結んでいない（`in attribute :>> x = 部品.属性;` が無い）。
  結ばれていない入力 1 つにつき 1 件。
- boundary_bypass: 接続の端の深さが違い、深いほうが 3 段以上（`server.link` と `agv.controller.link`）。
  外部と内部の部品を直接つないでいて、システムの境界のポートを経ていない。接続 1 つにつき 1 件。
- inherited_name: 継承した名前（`done`・`start`・`result` など）を、属性・パラメータ・部品などの名前に使った。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterator, List, Optional, Sequence, Tuple

RULES = ("verify_literal", "exhibit_unbound", "boundary_bypass", "inherited_name")

COMPARISONS = {"<", "<=", ">", ">=", "==", "!=", "==="}
LITERALS = {"literal", "quantity_literal"}
INHERITED_NAMES = {"start", "done", "result", "self", "that", "startShot", "endShot", "snapshots", "timeSlices"}
# 名前を宣言する節点（`first start; then done;` の start・done や satisfy の名前は参照なので数えない）
DECLARING = {"param", "calc_parameter", "part_instance", "perform_action"}
REFERRING = {"satisfy_requirement_usage", "verify_requirement_usage"}


@dataclass
class DesignFinding:
    rule: str  # RULES のどれか
    where: str  # 要素の名前（検証ケース、`exhibit.入力`、接続の両端、`種類 名前`）
    file: str
    node: dict  # 指摘の付く節点（行番号は呼び出し側が範囲の表から引く）


def _nodes(tree: Any) -> Iterator[dict]:
    """AST の型付きの節点をすべて（深さ優先）。"""
    if isinstance(tree, dict):
        if isinstance(tree.get("type"), str):
            yield tree
        for value in tree.values():
            yield from _nodes(value)
    elif isinstance(tree, list):
        for value in tree:
            yield from _nodes(value)


def _path(end: Any) -> Optional[List[str]]:
    """接続の端の参照を名前の列にする（`a.b.c`・`a::b`）。"""
    if isinstance(end, dict):
        if end.get("segments"):
            return [s[0] for s in end["segments"]]
        for key in ("reference", "referenced_feature"):
            if isinstance(end.get(key), str):
                return _path(end[key])
        if isinstance(end.get("reference_subsetting"), dict):
            return _path(end["reference_subsetting"])
        return None
    if isinstance(end, str) and end:
        return [s for s in re.split(r"\.|::", end) if s]
    return None


def _connection_ends(node: dict) -> List[List[str]]:
    kind = node["type"]
    if kind == "interface_usage":
        part = node.get("interface_part") or {}
        raw = [part.get("from_end"), part.get("to_end")] + list(part.get("ends") or [])
    elif kind == "connect_usage":
        raw = [node.get("from_end"), node.get("to_end")] + list(node.get("ends") or [])
    elif kind == "connection_usage":
        raw = [node.get("firstEnd"), node.get("thenEnd")] + list(node.get("ends") or [])
    elif kind == "flow_usage":
        raw = [node.get("from_end"), node.get("to_end")]
    else:
        return []
    return [p for p in (_path(e) for e in raw) if p]


def _is_literal(expr: Any) -> bool:
    if not isinstance(expr, dict):
        return False
    if expr.get("type") in LITERALS:
        return True
    if expr.get("type") == "unary_expr":  # -5 [kg]
        return _is_literal(expr.get("operand") or expr.get("expression"))
    return False


def _declares(node: dict) -> bool:
    kind = node["type"]
    return kind in DECLARING or (kind.endswith("_usage") and kind not in REFERRING)


def _children(node: dict) -> List[dict]:
    """子要素。構文エラーから復旧した本体には None が残るので除く。"""
    return [c for c in node.get("children") or [] if isinstance(c, dict)]


def _unbound_inputs(exhibit: dict, target: dict) -> List[str]:
    # ガードが使う、状態定義の入力と、値も既定値も無い属性（`= 式`・`default 値` の属性はしきい値などの
    # 定数として除く）
    used = {ref.get("reference", "").replace("::", ".").split(".")[0]
            for tr in _nodes(target.get("children", [])) if tr["type"] == "transition" and tr.get("guard")
            for ref in _nodes(tr["guard"]) if ref["type"] == "name_ref"}
    inputs = [c.get("name") for c in _children(target)
              if c.get("type") in ("param", "attribute_usage") and c.get("name") in used
              and (c.get("type") == "param" or (c.get("value") is None and c.get("defaultValue") is None))]
    bound = set()
    for c in _children(exhibit):
        if c.get("value") is None and c.get("defaultValue") is None:
            continue
        bound.update(r.get("target") for r in c.get("redefines") or [])
        bound.add(c.get("name"))
    return [name for name in inputs if name not in bound]


def design_findings(asts: Sequence[Tuple[str, dict]]) -> List[DesignFinding]:
    """モデル（(ファイル, AST) の列）の設計の指摘。規則の順（RULES）、その中はファイルと出てくる順。"""
    found = [(file, node) for file, ast in asts for node in _nodes(ast)]
    out: List[DesignFinding] = []

    for file, case in found:
        if case["type"] not in ("verification_case_def", "verification_case_usage"):
            continue
        for expr in _nodes(case.get("children", [])):
            if expr["type"] == "binary_expr" and expr.get("op") in COMPARISONS and (
                    _is_literal(expr.get("left")) or _is_literal(expr.get("right"))):
                out.append(DesignFinding("verify_literal", case.get("name"), file, case))
                break

    state_defs = {x.get("name"): x for _, x in found if x["type"] == "state_def" and x.get("name")}
    for file, exhibit in found:
        if exhibit["type"] != "exhibit_state_usage":
            continue
        target = state_defs.get(exhibit.get("type_name"))
        if target is not None:
            out.extend(DesignFinding("exhibit_unbound", f"{exhibit.get('name')}.{name}", file, exhibit)
                       for name in _unbound_inputs(exhibit, target))

    for file, conn in found:
        ends = _connection_ends(conn)
        if len(ends) >= 2:
            depths = [len(p) for p in ends]
            if max(depths) >= 3 and max(depths) > min(depths):
                out.append(DesignFinding("boundary_bypass", " / ".join(".".join(p) for p in ends), file, conn))

    out.extend(DesignFinding("inherited_name", f"{x['type']} {x['name']}", file, x)
               for file, x in found if x.get("name") in INHERITED_NAMES and _declares(x))
    return out
