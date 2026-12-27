"""参照実装（SysMLValidator）の個別の検証ルール（段階 D、eval/pilot_parity/ROADMAP.md）。

名前解決（scope_resolver）の結果を使うものと、構造だけで決まるものがある。どれも参照実装の
xpect テスト（org.omg.sysml.xpect.tests の validation/invalid）と、Pilot 0.62.0 で確かめた形。
メッセージは参照実装と同じ英文（compare.py は同じ文言の指摘を同じ種類として数える）。
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import library_index
from .antlr_transformer import extra_of
from .scope_resolver import (
    ARROW_CALLS,
    FOUND,
    NOT_FOUND,
    FeatureTypes,
    Scope,
    ScopeResolver,
    _normalized_text,
    _path_segments,
    _segments_text,
    _unquote,
    directed_parameters,
)

Violation = Tuple[dict, str]

# 多重度の境界に使える整数の型（ScalarValues）
_INTEGER_TYPES = frozenset({"Integer", "Natural", "Positive", "UnlimitedNatural"})

_CASE_TYPES = frozenset({
    "case_def", "case_usage", "analysis_case_def", "analysis_case_usage", "verification_case_def",
    "verification_case_usage", "use_case_def", "use_case_usage",
})
# モデルの水準で評価できない式（メタデータの値・filter の条件に書けない）。参照実装の
# MetadataUsage_Invalid で確かめた形: 関数の呼び出し、`~`、`->` の呼び出し。
# `new Image(location = ...)`（インスタンスの生成）は通る（verified/structure の @Icon）
# メタデータがライブラリの Metaobject から継承する feature
_METAOBJECT_FEATURES = frozenset({"annotatedElement", "self", "that"})
_NOT_MODEL_LEVEL = frozenset({"function_call", "arrow_call", "arrow_lambda", "quantity_literal", "all_selection"})
# 結果がいつも Boolean の演算と、決して Boolean にならない式（Pilot 0.63.1 で確認、2026-12-27）。
# `if c ? true else false`・`a ?? true` の結果は Anything
_BOOLEAN_OPERATORS = frozenset({
    "==", "!=", "===", "!==", "<", ">", "<=", ">=", "and", "&", "or", "|", "xor", "implies",
})
_NOT_BOOLEAN = frozenset({
    "conditional_expr", "range_expr", "sequence", "quantity_literal", "metadata_access", "meta_expr",
})


def _is_name(text: str) -> bool:
    """多重度の境界に書いたものが名前か（`n`・`P::n`・`$::P::n`・`'n m'`）。"""
    return text not in ("true", "false") and not text.startswith('"') and not text[0].isdigit() and text[0] != "."


def _not_model_level(expression) -> bool:
    if isinstance(expression, list):
        return any(_not_model_level(item) for item in expression)
    if not isinstance(expression, dict):
        return False
    kind = expression.get("type")
    if kind in _NOT_MODEL_LEVEL:
        return True
    if kind == "unary_expr" and expression.get("op") == "~":
        return True
    if kind == "body_expr" and (expression.get("param") or expression.get("children")):
        return True  # `{1}` は評価できる。引数や宣言のある `{in x; x}` はできない
    return any(_not_model_level(value) for key, value in expression.items()
               if key != "type" and isinstance(value, (dict, list)))


def validation_violations(ast: dict, external_names: Optional[Iterable[str]] = None,
                          other_asts: Sequence[dict] = ()) -> List[Violation]:
    resolver = ScopeResolver(ast, external_names, other_asts)
    feature_types = FeatureTypes(resolver)
    out: List[Violation] = []

    def resolved_definitions(type_names: List[str], owner: Scope) -> Optional[List[Scope]]:
        found_all: List[Scope] = []
        for name in type_names:
            status, found = resolver.resolve(name.lstrip("~"), owner)
            if status != FOUND:
                return None
            found_all.extend(resolver._dealias(f) for f in found)
        return found_all

    def explicit_types(node: dict) -> List[str]:
        return list(dict.fromkeys(t for t in [node.get("type_name")] + list(node.get("type_names") or [])
                                  if isinstance(t, str) and t))

    def own_ends(node: dict) -> List[dict]:
        return [c for c in node.get("children") or [] if isinstance(c, dict) and c.get("type") == "connection_end_member"]

    def own_objectives(node: dict) -> List[dict]:
        return [c for c in node.get("children") or [] if isinstance(c, dict) and c.get("type") == "objective_usage"]

    # 同じ名前の再定義が何十もあると、同じ要素に何度も来る（覚えておかないと終わらない）
    objective_counts: Dict[Tuple[int, int], int] = {}
    end_counts: Dict[Tuple[int, int], Optional[int]] = {}

    def inherited_objectives(element: Scope, depth: int = 0) -> int:
        """型・特化の先（このファイルの定義と usage）が持つ objective の数。分からなければ 0。"""
        key = (id(element), depth)
        if key not in objective_counts:
            objective_counts[key] = count_inherited_objectives(element, depth)
        return objective_counts[key]

    def count_inherited_objectives(element: Scope, depth: int) -> int:
        total = 0
        for reference in element.supertypes:
            status, found = resolver.resolve(reference, element.parent or resolver.root, exclude=element)
            if status != FOUND or depth > 5:
                continue
            for sup in (resolver._dealias(f) for f in found):
                if sup.library is None and sup.node is not None:
                    total += len(own_objectives(sup.node)) + inherited_objectives(sup, depth + 1)
        return total

    def inherited_end_count(element: Scope, depth: int = 0) -> Optional[int]:
        """特化した flow def から継承する端の数（このファイルの定義だけ。分からなければ None）。"""
        key = (id(element), depth)
        if key not in end_counts:
            end_counts[key] = count_inherited_ends(element, depth)
        return end_counts[key]

    def count_inherited_ends(element: Scope, depth: int) -> Optional[int]:
        total = 0
        for reference in element.supertypes:
            status, found = resolver.resolve(reference, element.parent or resolver.root, exclude=element)
            if status != FOUND or depth > 5:
                return None
            for sup in (resolver._dealias(f) for f in found):
                if sup.library is not None or sup.node is None:
                    return None
                deeper = inherited_end_count(sup, depth + 1)
                if deeper is None:
                    return None
                total += len(own_ends(sup.node)) + deeper
        return total

    def visit(node, owner: Scope):
        if isinstance(node, list):
            for item in node:
                visit(item, owner)
            return
        if not isinstance(node, dict):
            return
        node_type = node.get("type") or ""
        element = resolver.element_of.get(id(node))

        # 「Only one objective is allowed.」: case の本体の 2 つ目以降の objective
        if node_type in _CASE_TYPES:
            objectives = own_objectives(node)
            # 型・特化の先の case が objective を持てば、自分の objective はすべて 2 つ目以降
            # （`case c : C { objective o3; }` で C に objective がある。CaseSubjectObjective_Invalid）
            # 自分の objective は継承した objective を 1 つ暗黙に再定義する。継承した objective が
            # 2 つ以上なら、自分の objective はすべて余分（validation_09 は継承 1・自分 1 で通る）
            inherited = inherited_objectives(element) if element is not None else 0
            first_allowed = 0 if inherited >= 2 else 1
            for extra in objectives[first_allowed:]:
                if not (extra.get("redefines") or []):
                    out.append((extra, "Only one objective is allowed."))

        # 「An enumeration attribute cannot have more than one type.」
        if node_type == "attribute_usage" and len(explicit_types(node)) > 1:
            definitions = resolved_definitions(explicit_types(node), owner)
            if definitions and any((d.node or {}).get("type") == "enum_def" for d in definitions):
                out.append((node, "An enumeration attribute cannot have more than one type."))

        # 「A flow definition can have at most two ends.」（0.62.0 は `A flow connection definition ...`。0.63.0 で文言が変わった）
        if node_type == "flow_def" and element is not None:
            ends = own_ends(node)
            inherited = inherited_end_count(element)
            if len(ends) > 2:
                out.extend((end, "A flow definition can have at most two ends.") for end in ends[2:])
            elif inherited is not None and inherited + len(ends) > 2:  # `flow def J :> I;` も
                out.append((node, "A flow definition can have at most two ends."))

        # 「A connection definition end must be a usage.」「A flow definition end must be a usage.」
        # 自分で端を宣言していれば、継承した KerML の端を再定義する（`connection def Causation :>
        # Occurrences::HappensBefore { end [*] ref cause : Situation; ... }`。Pilot は通す）
        if node_type in _KERML_END_MESSAGES and element is not None and not own_ends(node)                 and inherits_kerml_ends(element):
            out.append((node, _KERML_END_MESSAGES[node_type]))

        # 「Must be model-level evaluable」「Must have a Boolean result」: filter の条件とメタデータの値
        if node_type == "filter" and isinstance(node.get("expression"), dict):
            expression = node["expression"]
            if boolean_result(expression, owner) is False:
                out.append((node, "Must have a Boolean result"))
            elif _not_model_level(expression):
                out.append((node, "Must be model-level evaluable"))
        if node_type == "import" and isinstance(node.get("filter"), dict) and boolean_result(node["filter"], owner) is False:
            out.append((node, "Must have a Boolean result"))  # `import P::*[...];` の条件
        if node_type == "metadata_usage":
            for child in node.get("children") or []:
                if isinstance(child, dict) and _not_model_level(child.get("value")):
                    out.append((child, "Must be model-level evaluable"))
            check_metadata_body(node, owner, element)
        # 「Must have a Natural value」: 多重度の名前（`attribute t : Real [s];` の単位など）
        check_multiplicity_names(node, owner)
        # 「Must correspond to one feature of the instantiated type」: `new T(...)` の引数
        if node_type == "new_instance" and isinstance(node.get("name"), str) and node["name"]:
            check_constructor(node, owner)

        # 「Redefining feature must have a compatible direction」
        check_directions(node, owner, element)
        # 「Cannot override a binding feature value」「Subsetting/redefining feature must be constant ...」
        check_overrides(node, owner, element)
        # 「Referent must be time varying.」
        if node_type == "assignment_stmt" and extra_of(node, "assignKeyword"):
            check_assignment(node, owner)
        # 「Must correspond to one input parameter of the invoked type」
        if node_type in ("function_call", *ARROW_CALLS) and isinstance(node.get("name"), str) and node["name"]:
            check_invocation(node, owner)
            check_invoked_kind(node, owner)
        # 「Cannot annotate <メタクラス>」
        check_annotations(node, owner)
        # 「Must be a valid feature」: variation の usage の variant を `.` でたどる連鎖
        for text, at in _chain_references(node):
            check_variant_chain(text, at, owner)

        inner = element or owner
        for key, value in node.items():
            if key != "type" and isinstance(value, (dict, list)):
                visit(value, inner)

    reported_direction: set = set()

    def boolean_result(expression, owner: Scope, depth: int = 0) -> Optional[bool]:
        """filter の条件の結果が Boolean か（分からなければ None）。Pilot 0.63.1 で確認、2026-12-27。"""
        kind = expression.get("type") if isinstance(expression, dict) else None
        if kind == "literal":
            return expression.get("literal_type") == "boolean"
        if kind in ("classification_expr", "metadata_ref"):
            return True
        if kind == "binary_expr":
            return expression.get("op") in _BOOLEAN_OPERATORS
        if kind == "unary_expr":
            if expression.get("op") == "~":
                return None  # `~true` は「評価できない」と指摘する
            return boolean_result(expression.get("operand"), owner, depth) if expression.get("op") == "not" else False
        if kind == "body_expr" and not expression.get("param") and not expression.get("children"):
            return False
        if kind in _NOT_BOOLEAN or (kind == "name_ref" and expression.get("reference") == "null"):
            return False
        if kind == "index_access":
            return boolean_result(expression.get("base"), owner, depth)
        if kind == "select_filter":
            return None if extra_of(expression, "collect") else boolean_result(expression.get("receiver"), owner, depth)
        if kind in ("as_cast", "new_instance"):
            type_name = expression.get("type_name" if kind == "as_cast" else "name")
            if not isinstance(type_name, str) or not type_name:
                return None
            status, found = resolver.resolve(type_name, owner)
            return is_boolean([resolver._dealias(found[0])]) if status == FOUND and len(found) == 1 else None
        if kind == "member_access":
            status, found = resolver.expression_results(expression, owner)
        elif kind == "name_ref" and isinstance(expression.get("reference"), str):
            text = _segments_text(expression.get("segments")) or expression["reference"]
            status, found = feature_types.resolve_path(text, owner, None)
        else:
            return None
        if status != FOUND or len(found) != 1:
            return None
        verdict = is_boolean(feature_types.of_feature(found[0]))
        feature = resolver._dealias(found[0])
        node = feature.node or {}
        value = node.get("value") or node.get("defaultValue")
        if verdict is False and value is not None and not node.get("type_name") and depth < 8:
            # `attribute pt = true;` のように、型を書かずに値だけ書いた feature は、値の型になる
            return boolean_result(value, feature.parent or resolver.root, depth + 1)
        return verdict

    def is_boolean(types) -> Optional[bool]:
        """型のどれかが Boolean かその特化か。"""
        if types is None:
            return None
        seen: set = set()

        def conforms(found) -> Optional[bool]:
            if not isinstance(found, Scope):
                return None if getattr(found, "approximate", False) else False  # 型を書いていない宣言の、暗黙の型
            if found.library is not None:
                return found.library == "ScalarValues::Boolean"
            if id(found) in seen:
                return False
            seen.add(id(found))
            unknown = False
            for reference in found.supertypes:
                status, supers = resolver.resolve(reference, found.parent or resolver.root, exclude=found)
                verdicts = [conforms(resolver._dealias(s)) for s in supers] if status == FOUND else [None]
                if True in verdicts:
                    return True
                unknown = unknown or None in verdicts
            return None if unknown else False

        verdicts = [conforms(t) for t in types]
        return True if True in verdicts else None if None in verdicts else False

    def check_multiplicity_names(node: dict, owner: Scope) -> None:
        """多重度の境界に書いた名前（Pilot 0.63.0 で確かめた規則、2026-11-05）。

        参照実装の checkMultiplicityRange: 境界がモデルの水準で評価でき、その値が自然数でなければ
        `Must have a Natural value`。名前は、自然数のリテラルの値を持つ feature（`attribute n : Natural = 3;`
        の n）だけが通る。単位（`[s]`・`['°C']`。LLM が `attribute t : Real [s];` と書く）、値の無い Integer、
        Real の値、解決できない名前（未解決の指摘も重ねる）はエラー。
        """
        multiplicity = node.get("multiplicity")
        size = multiplicity.get("size") if isinstance(multiplicity, dict) else None
        if not isinstance(size, dict):
            return
        names = [b for b in dict.fromkeys((size.get("min"), size.get("max")))
                 if isinstance(b, str) and b and b != "*"]
        for name in names:
            if not _is_name(name):  # `[1.5]`・`["a"]`・`[true]`
                out.append((node, "Must have a Natural value"))
                continue
            status, found = resolver.resolve(_unquote(name), owner, feature=True)
            if status == NOT_FOUND:
                out.append((node, f"Couldn't resolve reference to Element '{_unquote(name)}'."))
                out.append((node, "Must have a Natural value"))
                continue
            if status != FOUND:
                continue
            natural = False
            for target in found:
                target = resolver._dealias(target)
                owner_type = ((target.parent.node or {}).get("type") if target.parent is not None else None) or "root"
                if target.library is None and owner_type not in ("package", "root"):
                    # 型の中の feature（`attribute def A { attribute i : Integer; attribute x : A[i]; }`）は
                    # モデルの水準で評価できない。参照実装は型が整数かだけを見る（MultiplicityTest.sysml で実測）
                    type_name = (target.node or {}).get("type_name")
                    if isinstance(type_name, str) and type_name.split("::")[-1] in _INTEGER_TYPES:
                        natural = True
                    continue
                value = (target.node or {}).get("value") if target.library is None else None
                if isinstance(value, dict) and value.get("type") == "literal" and value.get("literal_type") == "int"                         and isinstance(value.get("value"), int) and value["value"] >= 0:
                    natural = True
            if not natural:
                out.append((node, "Must have a Natural value"))

    def check_constructor(node: dict, owner: Scope) -> None:
        """`new T(a, b)` の引数（Pilot 0.63.0 で確かめた規則、2026-11-05）。

        参照実装の checkConstructionExpression: 引数は T の feature に対応する。T が解決できなければ
        引数ごとにエラー（未解決は _check_scoped_references が出す）。名前付きの引数（`new T(x = v)`）は、
        T に x が無ければ未解決とこのエラー。位置の引数の数が多すぎても、private の feature でもエラーには
        ならない（実測）ので確かめない。
        """
        arguments = [a for a in node.get("arguments") or [] if isinstance(a, dict)]
        if not arguments or mixes_arguments(arguments):
            return
        bound: set = set()
        for argument in arguments:
            name = argument.get("name") if argument.get("type") == "named_argument" else None
            if isinstance(name, str) and name in bound:
                out.append((argument, "Feature already bound"))
            bound.add(name)
        status, found = resolver.resolve(node["name"], owner)
        if status == NOT_FOUND:
            for argument in arguments:
                out.append((argument, "Must correspond to one feature of the instantiated type"))
            return
        if status != FOUND:
            return
        definitions = [resolver._dealias(f) for f in found]
        if any(d.library is not None or d.node is None or d.supertypes for d in definitions):
            return
        for argument in arguments:
            name = argument.get("name") if argument.get("type") == "named_argument" else None
            if isinstance(name, str) and name and not any(
                    any(_unquote(name) in m.names() for m in d.members) for d in definitions):
                out.append((argument, f"Couldn't resolve reference to Feature '{_unquote(name)}'."))
                out.append((argument, "Must correspond to one feature of the instantiated type"))

    def check_metadata_body(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        """メタデータの本体の値（`x = v;`・`:>> x = v;`・`ref x : T = v;`・`f { g = v; }` の g）は、持ち主の型の
        feature を再定義する（Pilot 0.63.1 で確かめた規則、2026-12-28）。無ければ `Must redefine an owning-type
        feature`。同じ名前の外側の feature も無ければ、未解決の指摘も重ねて出る。"""
        type_name = node.get("type_name") or node.get("name")
        if not isinstance(type_name, str) or not type_name:
            return
        status, found = resolver.resolve(type_name, owner)
        if status in (FOUND, NOT_FOUND):
            check_metadata_values(node, [resolver._dealias(found[0])] if status == FOUND else [], element or owner)

    def members_named(definitions: List[Scope], name: str, depth: int = 0) -> Optional[List[Scope]]:
        """definitions（継承元も含む）の、name という名前のメンバー。分からなければ None。"""
        out_members: List[Scope] = []
        for definition in definitions:
            if definition.library is not None or definition.node is None or definition.super_scopes or depth > 6:
                return None
            own = [m for m in definition.members if name in m.names()]
            if own:
                out_members.extend(own)
                continue
            for reference in definition.supertypes:
                status, found = resolver.resolve(reference, definition.parent or resolver.root, exclude=definition)
                if status != FOUND:
                    return None
                inherited = members_named([resolver._dealias(f) for f in found], name, depth + 1)
                if inherited is None:
                    return None
                out_members.extend(inherited)
        return out_members

    def check_metadata_values(node: dict, definitions: List[Scope], scope: Scope) -> None:
        for child in node.get("children") or []:
            if not isinstance(child, dict):
                continue
            redefined = next((entry.get("target") for entry in child.get("redefines") or []
                              if isinstance(entry, dict) and entry.get("kind") == "redefines"), None)
            if child.get("type") == "value_binding" and child.get("kind") == "redefines":
                redefined = child.get("target")
            name = redefined or child.get("name")
            if child.get("type") not in ("feature_usage", "value_binding") or not isinstance(name, str) or not name \
                    or "::" in name or "." in name or _unquote(name) in _METAOBJECT_FEATURES:
                continue
            members = members_named(definitions, _unquote(name))
            if members is None:
                continue
            if members:
                check_metadata_values(child, members, scope)
                continue
            status = resolver.resolve(name, scope, feature=True, exclude=resolver.element_of.get(id(child)))[0]
            if not redefined and (status == NOT_FOUND or not definitions and status != FOUND):
                out.append((child, f"Couldn't resolve reference to Feature '{_unquote(name)}'."))
            out.append((child, "Must redefine an owning-type feature"))

    def check_directions(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        """再定義の方向（Pilot 0.63.0 で確かめた規則、2026-10-23）。

        - 型付きの usage の方向のある引数は、`:>>` の有無にかかわらず、型の引数を**順番どおりに**再定義する
          （`action s : Shoot { out item picture; }` の picture は Shoot の最初の引数 image を再定義する）。
        - 明示的な再定義（`:>> x`・`redefines x`）は、その先の方向と比べる（`calc c : C { :>> x = 1.0; }` の
          方向の無い再定義は、`in x` に対して食い違い）。
        - 順番の再定義は振る舞い（action・calc・state・case・constraint・requirement）の usage だけ。ポート・part の
          中の方向のある feature は順番では再定義しない（sysmod の `port p : PositionPort { out item _position; }`）。
        - 共役のポート（`port q : ~P`）の中では、P の feature の方向が反転する（`in` ↔ `out`）。
        型の引数の並びが分からないとき（型が特化を持つ・ライブラリの型）、共役か分からないときは判定しない。
        """
        node_type = node.get("type") or ""
        if node_type in _BEHAVIOR_USAGE_TYPES:
            type_names = explicit_types(node)
            own = directed_parameters(node)
            if len(type_names) == 1 and own:
                definitions = resolved_definitions(type_names, owner)
                if definitions and len(definitions) == 1 and definitions[0].node is not None \
                        and definitions[0].library is None and not definitions[0].supertypes:
                    for redefined, redefining in zip(directed_parameters(definitions[0].node), own):
                        if not _direction_compatible(redefined.get("direction"), redefining.get("direction")):
                            report_direction(redefining)
        targets = []
        if node_type == "value_binding" and node.get("kind") == "redefines" and isinstance(node.get("target"), str):
            targets.append(node["target"])
        for entry in node.get("redefines") or []:
            if isinstance(entry, dict) and entry.get("kind") == "redefines" and isinstance(entry.get("target"), str):
                targets.append(entry["target"])
        if not targets or id(node) in reported_direction:
            return
        own_direction = node.get("direction") if node_type in ("param", "calc_parameter") else None
        if own_direction == "return":
            return
        conjugated = port_conjugation(owner)
        if conjugated is None:
            return  # ポートの中だが、共役か分からない
        for target in targets:
            status, found = resolver.resolve(target, owner, feature=True, exclude=element)
            if status != FOUND or len(found) != 1 or found_lexically(found[0], owner):
                continue
            redefined = resolver._dealias(found[0]).node or {}
            direction = redefined.get("direction")
            if conjugated:
                direction = {"in": "out", "out": "in"}.get(direction, direction)
            if redefined.get("type") in ("param", "calc_parameter") \
                    and not _direction_compatible(direction, own_direction):
                report_direction(node)
                return

    def port_conjugation(owner: Scope, depth: int = 0) -> Optional[bool]:
        """owner がポートの usage なら、その型が共役（`~P`）か。ポートでなければ False、分からなければ None。"""
        node = owner.node or {}
        is_port = node.get("type") == "port_usage" or (node.get("type") in ("param",) and node.get("kind") == "port")
        if not is_port:
            return False
        type_name = node.get("type_name")
        if isinstance(type_name, str) and type_name:
            return type_name.startswith("~")
        # `port :>> fuelInPort { ... }`（型の無い再定義）: 再定義の先のポートの型から
        if depth > 5:
            return None
        for reference in owner.supertypes:
            status, found = resolver.resolve(reference, owner.parent or resolver.root, feature=True, exclude=owner)
            if status == FOUND and len(found) == 1 and found[0].node is not None:
                return port_conjugation(resolver._dealias(found[0]), depth + 1)
        return None

    def check_overrides(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        """値の上書きと constant（Pilot 0.63.0 で確かめた規則、2026-10-23）。

        - 再定義の先が `=` / `:=` の値を持つ（default ではない）とき、値を持つ再定義（`=`・`:=`・`default`）は
          `Cannot override a binding feature value`。先が default の値なら上書きできる。再定義の先は、継承の途中の
          再定義（`x1 : Base { :>> a = 20; }` を `x1sub :> x1 { :>> a = 25; }` が上書き）も含む。
        - constant の feature の再定義・部分集合は constant でなければならない（値の無い `:>> w { }` も）。
        """
        node_type = node.get("type") or ""
        targets = []  # (種類, 先)
        if node_type == "value_binding" and isinstance(node.get("target"), str):
            targets.append((node.get("kind") or "redefines", node["target"]))
        for entry in node.get("redefines") or []:
            if isinstance(entry, dict) and entry.get("kind") in ("redefines", "subsets") \
                    and isinstance(entry.get("target"), str):
                targets.append((entry["kind"], entry["target"]))
        if not targets:
            return
        has_value = node.get("value") is not None or node.get("defaultValue") is not None
        is_constant = bool(node.get("isConstant"))
        for kind, target in targets:
            status, found = resolver.resolve(target, owner, feature=True, exclude=element)
            if status != FOUND or len(found) != 1 or (kind == "redefines" and found_lexically(found[0], owner)):
                continue
            redefined = resolver._dealias(found[0])
            if redefined.library is not None or redefined.node is None:
                continue
            target_node = redefined.node
            if kind == "redefines" and has_value and (
                    target_node.get("value") is not None
                    or bound_in_supertypes(owner, split_last(target), redefined)):
                out.append((node, "Cannot override a binding feature value"))
            if target_node.get("isConstant") and not is_constant:
                out.append((node, "Subsetting/redefining feature must be constant if subsetted/redefined feature is"
                                  " constant"))

    def check_assignment(node: dict, owner: Scope) -> None:
        """`assign x := v;` の代入先が時間とともに変わる feature か（Pilot 0.63.0 で確かめた規則、2026-10-23）。

        - 合成の action・calc・state・case の usage（`action d;`）は変わらない。`ref action`・`perform`・
          `exhibit state`・constraint・requirement は代入できる。
        - occurrence（part・item・action・port・connection など）の定義・usage が持つ feature は変わる
          （constant・derived・end も通る）。属性の定義・usage、列挙、パッケージが持つもの（`ad.k`・`E::e1`・
          パッケージの直下の `pp`）は変わらない。
        """
        target = _normalized_text(node, "name")
        if not target:
            return
        status, found = resolver.resolve(target, owner, feature=True)
        if status != FOUND or len(found) != 1:
            return
        referent = resolver._dealias(found[0])
        if referent.library is not None or referent.node is None or referent.parent is None:
            return
        referent_type = referent.node.get("type") or ""
        holder = referent.parent
        if holder.library is not None:
            return
        holder_type = (holder.node or {}).get("type") or ""
        # 名前の無い要素（`action { attribute i; ... }`）は名前解決では透過なので、持ち主は本体を見て確かめる
        owned_directly = any(child is referent.node for key in ("children", "params")
                             for child in (holder.node or {}).get(key) or [])
        if (referent_type in _COMPOSITE_BEHAVIOR_USAGES and not referent.node.get("isRef"))                 or (holder_type in _NOT_OCCURRENCE_OWNERS and owned_directly):
            out.append((node, "Referent must be time varying."))

    def invoked_parameters(name: str, owner: Scope) -> Optional[Tuple[List[dict], set]]:
        """呼び出した型の引数の並び（subject と方向のある引数、宣言の順）と、型のメンバーの名前。分からなければ None。

        呼び出せるのは、このファイルの振る舞いの定義と、その定義で型付けした、自分では引数を書いていない usage。
        特化した定義の引数の並びは effective_parameters。
        """
        status, found = resolver.resolve(name, owner)
        if status == FOUND and len(found) > 1:
            # `verify r;` は参照先 r の名前を持つ。宣言の r のほうを呼ぶ
            found = [f for f in found if not f.referenced]
        if status != FOUND or len(found) != 1:
            return None
        invoked = resolver._dealias(found[0])
        if invoked.library is not None or invoked.node is None:
            return None
        node = invoked.node
        if node.get("type") not in _INVOCABLE_DEFINITIONS:
            if node.get("type") not in _BEHAVIOR_USAGE_TYPES or _invocation_parameters(node)                     or len(explicit_types(node)) != 1 or invoked.supertypes != explicit_types(node):
                return None
            definitions = resolved_definitions(explicit_types(node), invoked.parent or resolver.root)
            if not definitions or len(definitions) != 1 or definitions[0].node is None                     or definitions[0].library is not None:
                return None
            invoked = definitions[0]
            node = invoked.node
            if node.get("type") not in _INVOCABLE_DEFINITIONS:
                return None
        return effective_parameters(invoked)

    def effective_parameters(definition: Scope, depth: int = 0) -> Optional[Tuple[List[dict], set]]:
        """定義の引数の並びと、名前で引けるメンバーの名前（Pilot 0.63.0 で確かめた規則、2026-10-23）。

        特化した定義（`calc def H :> F { in z; }`）の自分の方向のある引数は、継承した引数を順番に再定義する
        （H の引数は z・y。z に再定義された x は名前で引けない）。自分の引数より後ろの継承した引数は残るが、
        自分の引数が `:>>` で明示的に再定義したもの（`calc def H5 :> F { in :>> y; }` の y）は除く。
        特化の先が 1 つのこのファイルの振る舞いの定義でなければ None。
        """
        node = definition.node or {}
        if node.get("type") not in _INVOCABLE_DEFINITIONS or depth > 6:
            return None
        own = _invocation_parameters(node)
        members = {name for member in definition.members for name in member.names()}
        if not definition.supertypes:
            if node.get("type") in _SUBJECT_DEFINITIONS and not any(p.get("type") == "subject_usage" for p in own):
                # 自分で subject を書いていない要件・case は、ライブラリの subject を継承する（引数が 1 つある）
                return None
            return own, members
        if len(definition.supertypes) != 1 or any(p.get("type") == "subject_usage" for p in own):
            return None
        status, found = resolver.resolve(definition.supertypes[0], definition.parent or resolver.root,
                                          exclude=definition)
        if status != FOUND or len(found) != 1:
            return None
        base_definition = resolver._dealias(found[0])
        if base_definition.library is not None or base_definition.node is None:
            return None
        base = effective_parameters(base_definition, depth + 1)
        if base is None:
            return None
        base_parameters, base_members = base
        if any(p.get("type") == "subject_usage" for p in base_parameters):
            return None
        explicit = {entry["target"].split("::")[-1].split(".")[-1] for p in own for entry in p.get("redefines") or []
                    if isinstance(entry, dict) and entry.get("kind") == "redefines" and isinstance(entry.get("target"), str)}
        replaced = {p.get("name") for p in base_parameters[:len(own)]}
        rest = [p for p in base_parameters[len(own):] if p.get("name") not in explicit]
        return own + rest, members | (base_members - replaced - explicit) | explicit

    def check_invoked_kind(node: dict, owner: Scope) -> None:
        """呼び出す先がこのファイルの振る舞いでなければ `Must invoke a behavior or a behavioral feature`
        （`AD(1)` の attribute def・`PD(1)` の part def・`pp(1)` の part。Pilot 0.63.0 で確認、2026-10-29）。

        呼び出す名前が無いときは、未解決と一緒に linter が出す。ライブラリの要素は宣言の種別で決める
        （`Real(1)`・`ISQ::mass(1)` は誤り。2026-12-26）。
        """
        status, found = resolver.resolve(node["name"], owner)
        found = [resolver._dealias(f) for f in found]
        if status == FOUND and all(f.library is not None for f in found):
            # 再公開で同じ要素が複数のパッケージから見えることがある（`Real`）
            if all(library_index.is_invocable(f.library) is False for f in found):
                out.append((node, "Must invoke a behavior or a behavioral feature"))
            return
        if status != FOUND or len(found) != 1:
            return
        invoked = found[0]
        if invoked.library is not None or invoked.node is None:
            return
        invoked_type = invoked.node.get("type") or ""
        if invoked_type in _NOT_INVOCABLE:
            out.append((node, "Must invoke a behavior or a behavioral feature"))

    def check_invocation(node: dict, owner: Scope) -> None:
        """呼び出しの引数と、呼び出した型の引数の対応（Pilot 0.63.0 で確かめた規則、2026-10-23）。

        - 位置の引数は、型の subject と方向のある引数（`in`・`out`・`inout`。return と方向の無い属性は除く）に
          宣言の順に対応する。対応する引数が無い位置の引数は 1 つごとに誤り（`F(1.0, 2.0, 3.0)`、
          `r(s, 60.0)` で RateReq の入力が subject だけ）。
        - `out` の引数に対応した位置の引数は、誤りに加えて方向の食い違い（`G(1.0, 2.0)` の 2 つ目が `out o`）。
        - 名前付きの引数（`F(w = 2.0)`）は、型にその名前の引数が無ければ誤り。型にその名前の feature も
          無ければ、未解決も出す（方向の無い属性 `RR(m = 1.0)` は未解決にならない）。
        - 同じ引数に 2 回値を渡せない（`F(x = 1.0, x = 2.0)`、`xs->f(a = 1)` の a が 1 つ目の引数。2026-12-26）。
        """
        arguments = list(node.get("arguments") or [])
        if mixes_arguments(arguments):
            return  # 構文エラー（linter が出す）
        invoked = invoked_parameters(node["name"], owner)
        if invoked is None:
            invoked = library_parameters(node["name"], owner)
        if invoked is None:
            return
        parameters, members = invoked
        position = 0
        names = {p.get("name") for p in parameters}
        bound: set = set()
        if node.get("type") in ARROW_CALLS:
            # `xs->f(1)` の xs は 1 つ目の引数。`xs->f g`・`xs->f {...}` は 2 つ目の引数を渡す（2026-12-26 に確認）
            arguments.insert(0, node.get("receiver"))
            if node.get("type") == "arrow_lambda" or node.get("function") is not None:
                arguments.append(node)
        for argument in arguments:
            if not isinstance(argument, dict):
                continue
            if argument.get("type") == "named_argument" and argument is not node:
                if None in names:
                    continue  # 名前の分からない引数がある（ライブラリ）
                if argument.get("name") in names:
                    if argument["name"] in bound:
                        out.append((argument, "Parameter already bound"))
                    bound.add(argument["name"])
                elif isinstance(argument.get("name"), str):
                    if argument["name"] not in members:
                        out.append((argument, f"Couldn't resolve reference to Feature '{argument['name']}'."))
                    out.append((argument, "Must correspond to one input parameter of the invoked type"))
                continue
            if position >= len(parameters):
                out.append((argument, "Must correspond to one input parameter of the invoked type"))
                position += 1
                continue
            bound.add(parameters[position].get("name"))
            if parameters[position].get("direction") == "out":
                out.append((argument, "Must correspond to one input parameter of the invoked type"))
                out.append((argument, "Redefining feature must have a compatible direction"))
            position += 1

    def library_parameters(name: str, owner: Scope) -> Optional[Tuple[List[dict], set]]:
        """ライブラリの関数・振る舞いの引数の並び（library_parameters.json）。分からなければ None。"""
        status, found = resolver.resolve(name, owner)
        libraries = [resolver._dealias(f).library for f in found]
        if status != FOUND or None in libraries:
            return None
        parameters = library_index.parameters(libraries[0])
        if parameters is None or any(library_index.parameters(library) != parameters for library in libraries[1:]):
            return None
        return [{"name": parameter, "direction": "in"} for parameter in parameters], set()

    def annotation_restrictions(name: str, owner: Scope, depth: int = 0) -> Optional[frozenset]:
        """メタデータの定義が注釈できる要素のメタクラス（`:> annotatedElement : SysML::PartUsage;`）。

        制約が無ければ空集合。特化の先のメタデータの定義の制約も足す（どれかに当たればよい）。
        ライブラリの Metadata 以外を特化している、メタクラスの名前が分からないなどで確かめられなければ None。
        """
        status, found = resolver.resolve(name, owner)
        if status != FOUND or len(found) != 1 or depth > 6:
            return None
        definition = resolver._dealias(found[0])
        if definition.library is not None:
            return frozenset() if definition.library.split("::")[-1] in ("Metadata", "MetadataItem") else None
        node = definition.node or {}
        if node.get("type") != "metadata_def":
            return None
        restrictions = set()
        for child in node.get("children") or []:
            if not isinstance(child, dict) or not any(
                    isinstance(e, dict) and e.get("kind") in ("subsets", "redefines")
                    and isinstance(e.get("target"), str) and e["target"].split("::")[-1] == "annotatedElement"
                    for e in child.get("redefines") or []):
                continue
            metaclass = (child.get("type_name") or "").split("::")[-1]
            if metaclass not in _metaclass_supertypes():
                return None
            restrictions.add(metaclass)
        for reference in definition.supertypes:
            inherited = annotation_restrictions(reference, definition.parent or resolver.root, depth + 1)
            if inherited is None:
                return None
            restrictions |= inherited
        return frozenset(restrictions)

    def check_annotations(node: dict, owner: Scope) -> None:
        """注釈する要素のメタクラスが、メタデータの定義の annotatedElement の制約に当たるか（Pilot 0.63.0 で
        確かめた規則、2026-10-23）。

        `@M;`・`metadata m : M;` は囲む要素（パッケージも）を、`metadata m : M about x;` は x を、`#M part p;` は
        p を注釈する。制約が複数あれば、どれかに当たればよい。
        """
        uses: List[Tuple[dict, str, List[dict]]] = []  # (出す位置, メタデータの定義, 注釈する要素)
        if node.get("type") == "metadata_usage":
            metadata = node.get("type_name") or node.get("name")
            if isinstance(metadata, str) and metadata:
                targets = []
                for target in node.get("about") or []:
                    status, found = resolver.resolve(target, owner) if isinstance(target, str) else (None, [])
                    if status != FOUND or len(found) != 1:
                        return
                    targets.append(resolver._dealias(found[0]).node)
                uses.append((node, metadata, targets or [owner.node]))
        for metadata in node.get("prefixMetadata") or []:
            if isinstance(metadata, str) and metadata:
                uses.append((node, metadata, [node]))
        for at, metadata, targets in uses:
            restrictions = annotation_restrictions(metadata, owner)
            if not restrictions:
                continue
            for target in targets:
                metaclass = _METACLASS_OF.get((target or {}).get("type") or "")
                if metaclass and not (_metaclass_ancestors(metaclass) & restrictions):
                    out.append((at, f"Cannot annotate {metaclass}"))

    def inherits_kerml_ends(definition: Scope, depth: int = 0) -> bool:
        """特化の先をたどって、KerML の意味ライブラリの端を持つ型（`Links::BinaryLink`・`Transfers::Transfer` など。
        scripts/build_kerml_end_types.py）に届くか（Pilot 0.63.0 で確かめた規則、2026-10-29）。

        その端は usage ではないので、connection・interface・flow の定義の端にならない。`Links::Link`（端が無い）と
        SysML のライブラリ（`Connections::BinaryConnection`）は通る。allocation の定義は Pilot も出さない。
        """
        if depth > 6:
            return False
        for reference in definition.supertypes:
            status, found = resolver.resolve(reference, definition.parent or resolver.root, exclude=definition)
            if status != FOUND:
                continue
            for base in (resolver._dealias(f) for f in found):
                if base.library is not None:
                    if base.library in _kerml_end_types():
                        return True
                elif base.node is not None and inherits_kerml_ends(base, depth + 1):
                    return True
        return False

    def check_variant_chain(text: str, at: dict, owner: Scope) -> None:
        """`w.w1` の w が variation の usage で、w1 がその variant なら `Must be a valid feature`（Pilot 0.63.0 で
        確かめた規則、2026-10-23）。

        w が型・usage の中にあるときだけ（パッケージの直下の `variation part top { variant part t1; }` の
        `top.t1` は通る）。値・制約の式・部分集合の先・succession の端のどれでも、継承した w でも同じ。
        variation の定義の variant（`part e : EngineChoices;` の `e.ev4`）は通る。
        """
        segments = _path_segments(text)
        if len(segments) < 2 or any(sep == "::" for sep, _name in segments):
            return
        status, current = resolver.resolve(segments[0][1], owner, feature=True)
        for _sep, name in segments[1:]:
            if status != FOUND or len(current) != 1:
                return
            scope = resolver._dealias(current[0])
            status, current = resolver._chain_member(scope, name)
            if status != FOUND:
                return
            node = scope.node or {}
            holder = (scope.parent.node or {}).get("type") if scope.parent is not None else None
            if node.get("variability") == "variation" and not str(node.get("type") or "").endswith("_def") \
                    and scope.library is None and holder not in (None, "root", "package", "library_package") \
                    and any((resolver._dealias(f).node or {}).get("variability") == "variant" for f in current):
                out.append((at, "Must be a valid feature"))
                return

    def found_lexically(found: Scope, owner: Scope) -> bool:
        """再定義の先が、継承ではなく、再定義を囲む名前空間（owner かその外側）の要素として見つかったか。

        再定義の先は継承した feature のはず。型が解決できないとき（import の誤記など）や、構文エラーの回復で
        要素が別の本体に入ったとき、名前解決は外側の同じ名前に届いてしまう。そのときは判定しない
        （フォルダ単位のコーパスの誤検出、2026-10-23）。
        """
        scope: Optional[Scope] = owner
        while scope is not None:
            if found.parent is scope:
                return True
            scope = scope.parent
        return False

    def split_last(reference: str) -> str:
        return reference.split("::")[-1].split(".")[-1].strip("'")

    def bound_in_supertypes(scope: Scope, name: str, stop: Scope, depth: int = 0) -> bool:
        """継承の途中で、キーワードの無い束縛（`p1 : P { :>> d = 2.0; }`）が name に値を付けているか。

        キーワードの無い `:>> d = 2.0;` は名前解決のメンバーにならないので、特化・型付けの先の本体を見る。
        stop（解決した再定義の先）まで来たらやめる。
        """
        if depth > 6:
            return False
        for reference in scope.supertypes:
            status, found = resolver.resolve(reference, scope.parent or resolver.root, exclude=scope)
            if status != FOUND:
                continue
            for sup in (resolver._dealias(f) for f in found):
                if sup is stop or sup.node is None or sup.library is not None:
                    continue
                for child in sup.node.get("children") or []:
                    if isinstance(child, dict) and child.get("type") == "value_binding" \
                            and child.get("kind") == "redefines" and child.get("value") is not None \
                            and isinstance(child.get("target"), str) and split_last(child["target"]) == name:
                        return True
                if bound_in_supertypes(sup, name, stop, depth + 1):
                    return True
        return False

    def report_direction(node: dict) -> None:
        if id(node) not in reported_direction:
            reported_direction.add(id(node))
            out.append((node, "Redefining feature must have a compatible direction"))

    visit(ast, resolver.root)
    return out


# 代入先にならない合成の振る舞いの usage（`assign d := null;` の `action d;`）
_COMPOSITE_BEHAVIOR_USAGES = frozenset({
    "action_usage", "calculation_usage", "calc_usage", "state_usage", "case_usage", "analysis_case_usage",
    "verification_case_usage", "use_case_usage",
})
# AST の種類 → SysML のメタクラス（注釈できる要素の制約を確かめるもの。無いものは確かめない）
_METACLASS_OF: Dict[str, str] = {
    "package": "Package", "library_package": "LibraryPackage",
    "part_def": "PartDefinition", "part_instance": "PartUsage", "item_def": "ItemDefinition", "item_usage": "ItemUsage",
    "attribute_def": "AttributeDefinition", "attribute_usage": "AttributeUsage", "port_def": "PortDefinition",
    "port_usage": "PortUsage", "action_def": "ActionDefinition", "action_usage": "ActionUsage",
    "state_def": "StateDefinition", "state_usage": "StateUsage", "calculation_def": "CalculationDefinition",
    "calculation_usage": "CalculationUsage", "constraint_def": "ConstraintDefinition",
    "constraint_usage": "ConstraintUsage", "assert_constraint_usage": "AssertConstraintUsage",
    "requirement_def": "RequirementDefinition", "requirement_usage": "RequirementUsage",
    "concern_def": "ConcernDefinition", "concern_usage": "ConcernUsage", "case_def": "CaseDefinition",
    "case_usage": "CaseUsage", "analysis_case_def": "AnalysisCaseDefinition", "analysis_case_usage": "AnalysisCaseUsage",
    "verification_case_def": "VerificationCaseDefinition", "verification_case_usage": "VerificationCaseUsage",
    "use_case_def": "UseCaseDefinition", "use_case_usage": "UseCaseUsage", "connection_def": "ConnectionDefinition",
    "connection_usage": "ConnectionUsage", "interface_def": "InterfaceDefinition", "interface_usage": "InterfaceUsage",
    "allocation_def": "AllocationDefinition", "allocation_usage": "AllocationUsage", "flow_def": "FlowDefinition",
    "flow_usage": "FlowUsage", "occurrence_def": "OccurrenceDefinition", "occurrence_usage": "OccurrenceUsage",
    "enum_def": "EnumerationDefinition", "view_def": "ViewDefinition", "view_usage": "ViewUsage",
    "viewpoint_def": "ViewpointDefinition", "viewpoint_usage": "ViewpointUsage",
    "rendering_def": "RenderingDefinition", "rendering_usage": "RenderingUsage", "metadata_def": "MetadataDefinition",
    "exhibit_state_usage": "ExhibitStateUsage", "perform_action": "PerformActionUsage",
    "satisfy_requirement_usage": "SatisfyRequirementUsage", "include_use_case_usage": "IncludeUseCaseUsage",
    "event_occurrence_usage": "EventOccurrenceUsage",
}


# 端が usage でなければならない定義と、そのメッセージ
_KERML_END_MESSAGES = {
    "connection_def": "A connection definition end must be a usage.",
    "interface_def": "A connection definition end must be a usage.",
    "flow_def": "A flow definition end must be a usage.",
}


@lru_cache(maxsize=1)
def _kerml_end_types() -> frozenset:
    """scripts/build_kerml_end_types.py が作る、端を持つ KerML のライブラリの型の修飾名。"""
    try:
        return frozenset(json.loads(Path(__file__).with_name("kerml_end_types.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return frozenset()


@lru_cache(maxsize=1)
def _metaclass_supertypes() -> Dict[str, List[str]]:
    """scripts/build_metaclass_supertypes.py が作る、メタクラス → 直接の特化の先。"""
    try:
        return json.loads(Path(__file__).with_name("metaclass_supertypes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=None)
def _metaclass_ancestors(metaclass: str) -> frozenset:
    seen = {metaclass}
    pending = [metaclass]
    while pending:
        for base in _metaclass_supertypes().get(pending.pop(), []):
            if base not in seen:
                seen.add(base)
                pending.append(base)
    return frozenset(seen)


# 振る舞いでない定義・usage（呼び出すと `Must invoke a behavior or a behavioral feature`）
_NOT_INVOCABLE = frozenset({
    "part_def", "part_instance", "item_def", "item_usage", "attribute_def", "attribute_usage", "port_def",
    "port_usage", "enum_def", "occurrence_def", "occurrence_usage", "connection_def", "connection_usage",
    "interface_def", "interface_usage", "package",
})
# 呼び出せる振る舞いの定義
_INVOCABLE_DEFINITIONS = frozenset({
    "calculation_def", "calc_def", "action_def", "constraint_def", "requirement_def", "concern_def", "case_def",
    "analysis_case_def", "verification_case_def", "use_case_def", "state_def",
})
# ライブラリから subject を継承する定義
_SUBJECT_DEFINITIONS = frozenset({
    "requirement_def", "concern_def", "viewpoint_def", "case_def", "analysis_case_def", "verification_case_def",
    "use_case_def",
})
# 時間とともに変わる feature を持たない名前空間
_NOT_OCCURRENCE_OWNERS = frozenset({"root", "package", "library_package", "attribute_def", "attribute_usage", "enum_def"})

# 型の引数を順番に再定義する usage（振る舞い）
_BEHAVIOR_USAGE_TYPES = frozenset({
    "action_usage", "perform_action", "calculation_usage", "calc_usage", "state_usage", "exhibit_state_usage",
    "case_usage", "analysis_case_usage", "verification_case_usage", "use_case_usage", "constraint_usage",
    "assert_constraint_usage", "requirement_usage",
})


def _chain_references(node: dict) -> List[Tuple[str, dict]]:
    """`.` の連鎖になりうる参照（元の区切りの文字列、出す位置）: 式の名前・接続や succession の端・部分集合と
    再定義の先。"""
    out = []
    if isinstance(node.get("reference"), str) and node["reference"]:
        text = _normalized_text(node, "reference") if node.get("type") != "name_ref" else node["reference"]
        if text:
            out.append((text, node))
    for entry in node.get("redefines") or []:
        if isinstance(entry, dict) and isinstance(entry.get("target"), str) and entry["target"]:
            text = _normalized_text(entry, "target")
            if text:
                out.append((text, node))
    return out


def _invocation_parameters(node: dict) -> List[dict]:
    """呼び出しの引数が対応する引数: subject と方向のある引数（宣言の順。return は除く）。"""
    out = []
    for key in ("params", "children"):
        for child in node.get(key) or []:
            if not isinstance(child, dict):
                continue
            if child.get("type") == "subject_usage" or (
                    child.get("type") in ("param", "calc_parameter") and child.get("direction") in ("in", "out", "inout")):
                out.append(child)
    return out


def mixes_arguments(arguments: Sequence[dict]) -> bool:
    """位置の引数と名前付きの引数を混ぜた呼び出し（`f(xs, b = 1)`。構文エラー）。"""
    named = {isinstance(a, dict) and a.get("type") == "named_argument" for a in arguments}
    return len(named) > 1


def _direction_compatible(redefined: Optional[str], redefining: Optional[str]) -> bool:
    """Pilot 0.63.0 で確かめた表: in ← in、out ← out、inout ← in / out / inout。方向の無い feature はどれでも
    再定義できるが、方向のある feature を方向の無い feature で再定義すると食い違い。"""
    if redefined not in ("in", "out", "inout"):
        return True
    if redefining is None:
        return False
    if redefined == "inout":
        return redefining in ("in", "out", "inout")
    return redefining == redefined

