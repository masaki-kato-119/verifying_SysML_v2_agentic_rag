"""本体に書ける文（Pilot 0.63.1 で、本体 123 種類 × 文 80 種類を 1 つずつ確かめた、2026-12-27）。

このチェッカーの文法は、どの本体にもほとんどの文を受け付ける（壊れたモデルからも要素を取り出すため）。参照実装の
文法は本体の種類ごとに書ける文を決めているので、書けないものをここで指摘する。参照実装ではどれも構文エラー。
actor・verify の置き場所と、結果の式の末尾の `;` は、既存の規則（linter.py・case_and_view_rules.py）が見る。
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .antlr_transformer import extra_of

Violation = Tuple[dict, str]

_SYNTAX = "（公式文法では構文エラー）"

# --- 本体の種類 ---------------------------------------------------------------------------
_ACTION, _STATE, _CALC, _REQUIREMENT, _CASE = "action", "state", "calc", "requirement", "case"
_VIEW, _VIEW_DEF, _INTERFACE, _METADATA, _PACKAGE, _ENUM, _OTHER = (
    "view", "view_def", "interface", "metadata", "package", "enum", "other")

_BODY_OF: Dict[str, str] = {
    **dict.fromkeys(("action_def", "action_usage", "perform_action", "if_stmt", "loop_stmt", "for_loop_stmt",
                     "accept_action", "send_action", "assignment_stmt", "fork_node", "join_node", "merge_node",
                     "decide_node", "entry_action", "do_action", "exit_action", "transition"), _ACTION),
    **dict.fromkeys(("state_def", "state_usage", "exhibit_state_usage"), _STATE),
    **dict.fromkeys(("calculation_def", "calculation_usage", "constraint_def", "constraint_usage",
                     "assert_constraint_usage", "require_usage"), _CALC),
    **dict.fromkeys(("requirement_def", "requirement_usage", "concern_def", "concern_usage", "viewpoint_def",
                     "viewpoint_usage", "satisfy_requirement_usage", "frame_statement", "objective_usage",
                     "verify_requirement_usage"), _REQUIREMENT),
    **dict.fromkeys(("case_def", "case_usage", "analysis_case_def", "analysis_case_usage", "verification_case_def",
                     "verification_case_usage", "use_case_def", "use_case_usage", "include_use_case_usage"), _CASE),
    "view_usage": _VIEW, "view_def": _VIEW_DEF, "interface_def": _INTERFACE, "interface_usage": _INTERFACE,
    "metadata_usage": _METADATA, "package": _PACKAGE, "root": _PACKAGE, "enum_def": _ENUM,
}
# `in action x { ... }`・`snapshot state x { ... }` の、宣言のキーワード → 本体の種類
_BODY_OF_KEYWORD = {
    "action": _ACTION, "state": _STATE, "calc": _CALC, "constraint": _CALC, "requirement": _REQUIREMENT,
    "concern": _REQUIREMENT, "viewpoint": _REQUIREMENT, "case": _CASE, "analysis": _CASE, "verification": _CASE,
    "use case": _CASE, "view": _VIEW, "interface": _INTERFACE,
}
_LABELS = {
    _STATE: "state の本体", _CALC: "calc・constraint の本体", _REQUIREMENT: "requirement の本体", _CASE: "case の本体",
    _VIEW: "view の本体", _VIEW_DEF: "view def の本体", _INTERFACE: "interface の本体",
    _METADATA: "メタデータの本体", _PACKAGE: "パッケージ", _ENUM: "enum def の本体", _ACTION: "action の本体",
    _OTHER: "この本体",
}

# --- 文の種類 → (書ける本体, 説明) ----------------------------------------------------------
_STEPS = frozenset({_ACTION, _CALC, _CASE})
_RULES: Dict[str, Tuple[frozenset, str, str]] = {
    "then": (_STEPS, "then", "action・calc・case の本体（ほかでは `first a then b;` と書く）"),
    "guarded": (_STEPS, "if … then", "action・calc・case の本体"),
    "else": (_STEPS, "else", "action・calc・case の本体"),
    "first": (_STEPS, "続きの無い first", "action・calc・case の本体（ほかでは `first a then b;` と書く）"),
    "if": (_STEPS, "if", "action・calc・case の本体"),
    "loop": (_STEPS, "while・loop・for", "action・calc・case の本体"),
    "step": (_STEPS, "", "action・calc・case の本体（ほかの場所では action の中に書く）"),
    "accept": (_STEPS, "accept", "action・calc・case の本体（state では `accept T then s;` と続きを書く）"),
    "transition": (frozenset({_STATE}), "transition", "state の本体"),
    "state_action": (frozenset({_STATE}), "entry・do・exit", "state の本体"),
    "result": (frozenset({_CALC, _CASE}), "結果の式", "calc・constraint・case の本体の最後"),
    "return": (frozenset({_CALC, _CASE}), "return", "calc・constraint・case の本体"),
    "expose": (frozenset({_VIEW}), "expose", "view の usage の本体（view def には書けない）"),
    "render": (frozenset({_VIEW, _VIEW_DEF}), "render", "view の本体"),
    "filter": (frozenset({_VIEW, _VIEW_DEF, _PACKAGE}), "filter", "パッケージと view の本体"),
    "subject": (frozenset({_REQUIREMENT, _CASE}), "subject", "requirement・case の本体"),
    "stakeholder": (frozenset({_REQUIREMENT}), "stakeholder", "requirement・concern・viewpoint の本体"),
    "objective": (frozenset({_CASE}), "objective", "case の本体"),
    "frame": (frozenset({_REQUIREMENT}), "frame", "requirement・viewpoint の本体"),
    "require": (frozenset({_REQUIREMENT}), "require・assume", "requirement の本体（ほかでは `assert constraint { … }`）"),
}
_STATEMENTS = {
    "then_stmt": "then", "guarded_then_stmt": "guarded", "else_stmt": "else", "if_stmt": "if", "loop_stmt": "loop",
    "for_loop_stmt": "loop", "accept_action": "accept", "send_action": "step", "assignment_stmt": "step",
    "terminate_stmt": "step", "fork_node": "step", "join_node": "step", "merge_node": "step", "decide_node": "step",
    "transition": "transition", "entry_action": "state_action", "do_action": "state_action",
    "exit_action": "state_action", "result_expression_member": "result", "expose": "expose", "render_stmt": "render",
    "filter": "filter", "subject_usage": "subject", "stakeholder_usage": "stakeholder",
    "objective_usage": "objective", "frame_statement": "frame", "require_usage": "require",
}
_STEP_WORDS = {
    "send_action": "send", "assignment_stmt": "assign", "terminate_stmt": "terminate", "fork_node": "fork",
    "join_node": "join", "merge_node": "merge", "decide_node": "decide",
}
# 直前の要素からの続き（`then x;`・`if g then x;`・`else x;`、state の `accept T then x;`）
_CONTINUATIONS = frozenset({"then", "guarded", "else"})
# 続きの元になる要素。doc・部品・属性・`first a then b;` などが間に入ると、続きを書けない
_BEHAVIORS = frozenset({
    "action_usage", "perform_action", "state_usage", "exhibit_state_usage", "calculation_usage", "constraint_usage",
    "assert_constraint_usage", "requirement_usage", "concern_usage", "viewpoint_usage", "case_usage",
    "analysis_case_usage", "verification_case_usage", "use_case_usage", "include_use_case_usage",
    "satisfy_requirement_usage",
})
_BEHAVIOR_KEYWORDS = frozenset(_BODY_OF_KEYWORD) - {"view", "interface"}
_STEP_TYPES = frozenset({
    "accept_action", "send_action", "assignment_stmt", "terminate_stmt", "fork_node", "join_node", "merge_node",
    "decide_node", "if_stmt", "loop_stmt", "for_loop_stmt", "then_stmt", "guarded_then_stmt", "else_stmt",
})
_WRAPPERS = frozenset({"special_stmt", "flow_stmt", "constraint_stmt"})  # 中の文を包むだけのノード
# メタデータの本体に書けない宣言（書けるのは `x = 1;`・`:>> x = 1;`・`ref x;`・定義・doc など）
_METADATA_MODIFIERS = ("isAbstract", "isConstant", "isDerived", "prefixMetadata", "visibility", "variability", "shortName")


def body_kind(node: dict) -> str:
    """node の本体の種類。"""
    node_type = node.get("type")
    if node_type is None and node.get("kind") == "effect":
        return _ACTION  # `transition … do action { … }`
    if node_type in ("param", "calc_parameter"):
        return _BODY_OF_KEYWORD.get(node.get("kind"), _OTHER)
    if node_type == "portion_usage":
        return _BODY_OF_KEYWORD.get(node.get("subKind"), _OTHER)
    return _BODY_OF.get(node_type, _OTHER)


def statement_kind(node: dict) -> Optional[str]:
    """本体の種類で書けるかどうかが決まる文なら、その種類。"""
    node_type = node.get("type")
    if node_type == "first_stmt":
        return None if node.get("thenTarget") else "first"
    if node_type in ("param", "calc_parameter"):
        return "return" if node.get("direction") == "return" else None
    if node_type == "transition" and extra_of(node, "continues"):
        return None  # 続きの元があるかを、本体の並びで確かめる
    if node_type == "assert_constraint_usage":
        return "require" if node.get("kind") in ("require", "assume") else None
    if node_type == "assignment_stmt" and not extra_of(node, "assignKeyword") and not extra_of(node, "declaresAction"):
        return None  # `x = 3;`（assign の無い形）は宣言
    return _STATEMENTS.get(node_type)


def _is_bare(node: dict) -> bool:
    """名前も何も無い宣言（`;`・`= 3;`・`{ }`）。"""
    return node.get("type") in ("feature_usage", "enum_literal") and not any(
        node.get(key) for key in ("name", "shortName", "type_name", "multiplicity", "redefines", "prefixMetadata",
                                  "isRef", "isEnd", "direction"))


def _continues_from(previous: Optional[dict], body: str) -> bool:
    """previous の直後に、続き（`then x;` など）を書けるか。"""
    if previous is None or previous.get("variability") == "variant":
        return False
    node_type = previous.get("type")
    if node_type in _BEHAVIORS:
        return True
    if node_type in ("param", "calc_parameter", "connection_end_member"):
        return previous.get("kind") in _BEHAVIOR_KEYWORDS
    if node_type == "portion_usage":
        return previous.get("subKind") in _BEHAVIOR_KEYWORDS
    if body == _STATE:
        return node_type == "entry_action" or node_type == "transition" and bool(extra_of(previous, "continues")) \
            or node_type in ("then_stmt", "guarded_then_stmt")
    return node_type in _STEP_TYPES or node_type == "first_stmt" and not previous.get("thenTarget")


def member_violations(ast: dict) -> List[Violation]:
    """参照実装の文法が、その本体には認めない文と、認めない書き方。"""
    out: List[Violation] = []

    def report(node: dict, message: str) -> None:
        out.append((node, message + _SYNTAX))

    def check(node: dict, body: str) -> None:
        kind = statement_kind(node)
        if body == _STATE and kind in _CONTINUATIONS:
            return  # check_continuation が見る
        if node.get("type") == "succession_usage" and node.get("guard") and (body not in _STEPS or not node.get("name")):
            report(node, "条件の付いた succession（`succession s first a if g then b;`）は、名前を付けて、"
                         "action・calc・case の本体にだけ書けます")
        if kind is not None:
            allowed, word, place = _RULES[kind]
            if body not in allowed:
                word = _STEP_WORDS.get(node.get("type"), word)
                report(node, f"{_LABELS[body]}に {word} は書けません。書けるのは {place}")
        elif node.get("type") == "attribute_usage" and node.get("isIndividual") or (
                node.get("type") == "portion_usage" and node.get("subKind") == "attribute") or (
                node.get("type") == "param" and node.get("kind") in ("attribute", "enum")
                and (node.get("isIndividual") or node.get("portionKind"))):
            report(node, "attribute に individual・snapshot・timeslice は付けられません（occurrence の仲間だけに付く）")
        elif node.get("type") in ("param", "connection_end_member") and node.get("kind") == "allocation" and node.get("value") is not None:
            report(node, "allocation に値は書けません")
        elif _is_bare(node):
            has_value = node.get("value") is not None or node.get("defaultValue") is not None
            if has_value and body != _ENUM or not has_value and body not in (_ENUM, _CALC, _CASE):
                report(node, f"{_LABELS[body]}に、名前もキーワードも無い宣言は書けません（余分な `;` なら消す）")
        elif body == _INTERFACE and (
                node.get("type") == "value_binding"
                or node.get("type") == "feature_usage" and not node.get("isRef") and node.get("variability") != "variant"
                or node.get("type") == "param" and not node.get("kind") and node.get("direction") != "return"):
            report(node, "interface の本体の宣言には、キーワード（`end`・`ref`・`attribute`・`port` など）が要る")
        elif body == _METADATA:
            check_metadata_member(node)

    def check_metadata_member(node: dict) -> None:
        node_type = node.get("type")
        if node_type == "feature_usage":
            redefines = [entry for entry in node.get("redefines") or [] if isinstance(entry, dict)]
            wrong = any(node.get(key) for key in _METADATA_MODIFIERS) or node.get("isEnd") or not node.get("name") and not (
                redefines and redefines[0].get("kind") == "redefines" and len(redefines[0].get("targets") or [1]) == 1)
        else:
            wrong = node_type.endswith("_usage") and node_type != "metadata_usage" or node_type in (
                "param", "part_instance", "perform_action", "connection_end_member", "first_stmt", "binding_connector", "succession")
        if wrong:
            report(node, "メタデータの本体に書けるのは、値（`x = 1;`・`:>> x = 1;`）と `ref x;`、定義、doc などだけ")

    def check_continuation(node: dict, previous: Optional[dict], entered: bool, body: str) -> None:
        """続き（`then x;` など）の直前に、続きの元があるか。"""
        if body == _STATE:
            if not extra_of(node, "continues") and statement_kind(node) not in _CONTINUATIONS:
                return
            if not _continues_from(previous, body) or entered and node.get("trigger"):
                report(node, "`transition` の無い遷移は、state・action などの宣言（accept の無い形は entry も）の"
                             "すぐ後ろにだけ書けます。`transition first a accept T then b;` と書く")
        elif body in _STEPS and statement_kind(node) in _CONTINUATIONS and not _continues_from(previous, body):
            report(node, "`then`・`if … then`・`else` の続きは、action や `first a;` などのすぐ後ろにだけ書けます"
                         "（doc や部品が間に入ってもいけない）。`first a then b;` と書く")

    def visit_members(members: list, body: str) -> None:
        previous = None
        entered = False  # 続きの元が entry か
        for member in members:
            if isinstance(member, dict) and member.get("type") in _WRAPPERS:
                visit_members(member.get("children") or [], body)
                previous = next((c for c in member.get("children") or [] if isinstance(c, dict)), None)
                continue
            visit(member, body)
            if not isinstance(member, dict):
                continue
            check(member, body)
            if extra_of(member, "afterParameter") is not None:  # 引数は本体の並びから分けてある
                previous = {"type": "param", "kind": extra_of(member, "afterParameter")}
            check_continuation(member, previous, entered, body)
            entered = member.get("type") == "entry_action" or entered and bool(extra_of(member, "continues"))
            previous = member

    def visit(node, around: Optional[str] = None) -> None:
        """around は、node を直接のメンバーとして持つ本体の種類。"""
        if isinstance(node, list):
            for item in node:
                visit(item)
            return
        if not isinstance(node, dict):
            return
        misuse = extra_of(node, "misuse")
        if misuse:
            report(node, misuse)
        # メタデータの値の本体（`@M { x { y = 1; } }`）も、メタデータの本体
        body = around if around == _METADATA and node.get("type") == "feature_usage" else body_kind(node)
        for key, value in node.items():
            if key in ("children", "params", "then", "else") and isinstance(value, list):
                visit_members(value, body)
            elif key != "type" and isinstance(value, (dict, list)):
                visit(value)

    visit(ast)
    return out
