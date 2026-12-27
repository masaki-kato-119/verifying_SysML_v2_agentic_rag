"""宣言の書き方に関する、参照実装（SysMLValidator / KerMLValidator）の検証ルール（2026-12-27）。

どの規則も、宣言の種類と持ち主の組み合わせ（約 12,000 行）を Pilot 0.63.1 と 1 行ずつ比べて確かめた。
メッセージは参照実装と同じ英文。解決できない名前や中身の分からないライブラリの要素が絡むときは判定しない。
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple

from .antlr_transformer import extra_of
from .scope_resolver import (
    ARROW_CALLS,
    FOUND,
    KEYWORD_DECLARATIONS,
    DefaultType,
    FeatureTypes,
    Scope,
    ScopeResolver,
    _chain_head,
    _classes_of,
    _is_definition,
    _is_package,
    _path_segments,
    classes_of_type,
    explicit_type_names,
    referenced_usage,
    references_of,
    specialization_targets,
    usage_kind,
)

Violation = Tuple[dict, str]

RELATED_ELEMENTS = "[8.2.2.12]"  # 要素を 2 つ以上結ばない接続の指摘の頭
_RELATED = "は2つ以上の要素を結ばなければなりません"
# 合成（ref でない）なら時間とともに変わらない、アクションの一種の usage
_COMPOSITE_ACTIONS = frozenset({
    "action_usage", "state_usage", "calculation_usage", "case_usage", "analysis_case_usage",
    "verification_case_usage", "use_case_usage", "flow_usage", "message_usage", "accept_action", "send_action",
})
# ポートの中に ref なしで書けない usage（port・attribute・enum と、もともと参照の perform などは書ける）
_NOT_IN_PORTS = _COMPOSITE_ACTIONS | {
    "part_instance", "item_usage", "occurrence_usage", "individual_usage", "portion_usage", "connection_usage",
    "connect_usage", "interface_usage", "allocation_usage", "constraint_usage", "assert_constraint_usage",
    "requirement_usage", "concern_usage", "viewpoint_usage", "satisfy_requirement_usage", "view_usage",
    "rendering_usage",
}
_CONTROL_NODES = frozenset({"fork_node", "join_node", "merge_node", "decide_node"})
_CONSTRAINTS = frozenset({"constraint_def", "constraint_usage", "assert_constraint_usage"})
_CONNECTIONS = {"connection_usage": "Connection", "interface_usage": "Interface", "allocation_usage": "Allocation",
                "connection_def": "Connection", "interface_def": "Interface", "flow_def": "Flow"}
# 端を持たないと分かっている、ライブラリの要素
_NO_ENDS = frozenset({
    "Connections::Connection", "Interfaces::Interface", "Links::Link", "Objects::LinkObject", "Flows::Message",
    "Connections::connections", "Interfaces::interfaces", "Allocations::allocations",
})
_COMPARISONS = frozenset({"==", "!=", "===", "!==", "<", ">", "<=", ">=", "and", "or", "xor", "implies", "&", "|"})
_WAITS = {  # トリガーの種類 → (求める型, メッセージ)
    "at": ("TimeInstantValue", "An at expression must be a TimeInstantValue."),
    "after": ("DurationValue", "An after expression must be a DurationValue."),
    "when": ("Boolean", "A when expression must be Boolean."),
}
# 列挙の値に書いたリテラル → ScalarValues の型
_LITERAL_TYPES = {"int": "ScalarValues::Integer", "real": "ScalarValues::Real", "float": "ScalarValues::Real",
                  "string": "ScalarValues::String", "boolean": "ScalarValues::Boolean"}
_TIME_TYPES = frozenset({"TimeInstantValue", "DurationValue"})


def _is_variation(scope: Scope) -> bool:
    if scope.library is not None:
        return "Enumeration" in (_classes_of(scope) or ())
    node = scope.node or {}
    return node.get("type") == "enum_def" or node.get("variability") == "variation"


def declaration_violations(ast: dict, external_names: Optional[Iterable[str]] = None,
                           other_asts: Sequence[dict] = ()) -> List[Violation]:
    resolver = ScopeResolver(ast, external_names, other_asts)
    features = FeatureTypes(resolver)
    out: List[Violation] = []

    def bases_of(node: dict) -> List[str]:
        inheritance = node.get("inheritance")
        if not isinstance(inheritance, dict):
            return []
        return [b for b in inheritance.get("bases") or [inheritance.get("base")] if isinstance(b, str) and b]

    def generals(node: dict, owner: Scope, element: Optional[Scope]) -> List[Scope]:
        """直接の特化の先（型・部分集合・再定義・参照。連鎖の先は除く）。解決できないものは含まない。"""
        found_all: List[Scope] = []
        for reference in [*bases_of(node), *explicit_type_names(node)]:
            status, found = resolver.resolve(reference.lstrip("~"), owner, exclude=element)
            found_all.extend(resolver._dealias(f) for f in found if status == FOUND)
        targets = specialization_targets(node)
        referenced = referenced_usage(node)
        if referenced:
            targets.append(("references", referenced))
        for kind, target in targets:
            if any(separator == "." for separator, _name in _path_segments(target)):
                continue
            status, found = features.resolve_path(target, owner, element, node if kind == "redefines" else None)
            found_all.extend(found if status == FOUND else [])
        return found_all

    # --- 特化 ---------------------------------------------------------------------------

    def check_specialization(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        """定義の特化の先の種類と、variation の特化。"""
        node_type = node.get("type") or ""
        if (node_type == "enum_def" or node.get("variability") == "variation") \
                and any(_is_variation(g) for g in generals(node, owner, element)):
            out.append((node, "A variation must not specialize another variation."))
        if not node_type.endswith("_def") or not bases_of(node):
            return
        own = _classes_of(Scope(node=node)) or frozenset()
        messages = []
        for general in generals(node, owner, element):
            classes = _classes_of(general) or frozenset()
            if "DataType" in own:
                if classes & {"Class", "Association"}:
                    messages.append("Cannot specialize item definition")
                continue
            if "DataType" in classes or ("Association" in classes and "Association" not in own):
                messages.append("Cannot specialize attribute definition")
            if "Structure" in own and "Behavior" in classes:
                messages.append("Cannot specialize behavior")
            if "Behavior" in own and "Structure" in classes:
                messages.append("Cannot specialize structure")
        out.extend((node, message) for message in dict.fromkeys(messages))

    def check_redefinition(node: dict, owner: Scope, element: Optional[Scope], container: dict) -> None:
        """パッケージの直下どうしの再定義・自分の本体の feature の再定義・端の再定義。

        同じパッケージの名前での再定義（`part y :>> x;`）は _check_package_level_feature_redefinition が出す。
        """
        targets = [target for kind, target in specialization_targets(node) if kind == "redefines"]
        if node.get("type") == "value_binding" and node.get("kind") == "redefines" and isinstance(node.get("target"), str):
            targets.append(node["target"])
        for target in targets:
            segments = _path_segments(target)
            if any(separator == "." for separator, _name in segments):
                continue
            status, found = features.resolve_path(target, owner, element, node)
            if status != FOUND or len(found) != 1 or found[0].node is None or found[0].node is node:
                continue
            redefined = found[0]
            holder = redefined.parent
            if holder is None:
                continue
            in_package = (container.get("type") or "root") in ("package", "root")
            if in_package and holder.is_package and (len(segments) > 1 or holder is not owner
                                                     or node.get("type") == "assert_constraint_usage"):
                out.append((node, "A package-level feature cannot be redefined"))
            elif len(segments) > 1 and holder is owner and not in_package and container is owner.node:
                out.append((node, "Featuring types of redefining feature and redefined feature cannot be the same"))
            elif (redefined.node or {}).get("type") == "connection_end_member" \
                    and node.get("type") != "connection_end_member" and not extra_of(node, "endFeature"):
                out.append((node, "Redefining feature must be an end feature"))

    # --- 接続の端の数 -------------------------------------------------------------------

    def own_related(node: dict) -> int:
        """接続の usage が自分で結ぶ要素の数（`connect a to b`、`end x ::> a;`）。"""
        count = sum(1 for key in ("firstEnd", "thenEnd", "from_end", "to_end") if node.get(key))
        for key in ("interface_part", "connector_part"):
            part = node.get(key)
            if isinstance(part, dict):
                count += sum(1 for end in ("from_end", "to_end") if part.get(end))
        if isinstance(node.get("ends"), list):
            count += len(node["ends"])
        return count + sum(
            1 for child in node.get("children") or []
            if isinstance(child, dict) and child.get("type") == "connection_end_member"
            and any(kind == "references" for kind, _target in specialization_targets(child)))

    def related_of(scope: Scope, depth: int) -> Optional[int]:
        """接続（定義か usage）が結ぶ要素の数。分からなければ None。"""
        if scope.library is not None:
            return 0 if _is_definition(scope) or scope.library in _NO_ENDS else None
        if scope.node is None or depth > 6:
            return None
        return related_count(scope.node, scope.parent or resolver.root, scope, depth + 1)

    def related_count(node: dict, owner: Scope, element: Optional[Scope], depth: int = 0) -> Optional[int]:
        count = own_related(node)
        if count >= 2:
            return count
        if element is not None and "$opaque" in element.supertypes:
            return None  # 前置のメタデータが端を足すかもしれない
        general: List[Scope] = []
        for reference in [*bases_of(node), *explicit_type_names(node)]:
            status, found = resolver.resolve(reference.lstrip("~"), owner, exclude=element)
            if status != FOUND:
                return None
            general.extend(resolver._dealias(f) for f in found)
        targets = specialization_targets(node)
        for kind, target in targets:
            status, found = features.resolve_path(target, owner, element, node if kind == "redefines" else None)
            if status != FOUND:
                return None
            general.extend(found)
        value = node.get("value")
        if isinstance(value, dict) and not general and node.get("type") not in KEYWORD_DECLARATIONS:
            status, found = resolver.expression_results(value, owner, exclude=element)
            if status != FOUND:
                return None
            general.extend(found)
        for scope in general:
            inherited = related_of(scope, depth)
            if inherited is None:
                return None
            count += inherited
        return count

    def definition_ends(scope: Scope, ports: bool, depth: int = 0) -> Optional[int]:
        """接続の定義の端の数。自分の端は、継承した端を順番に再定義する。分からなければ None。"""
        if scope.library is not None:
            return 0 if scope.library in _NO_ENDS else None
        if scope.node is None or depth > 6 or "$opaque" in scope.supertypes:
            return None
        # interface の端はポートだけを数える（`end part a;` は端に数えない。継承した端も）
        count = sum(1 for child in scope.node.get("children") or []
                    if isinstance(child, dict) and child.get("type") == "connection_end_member"
                    and (not ports or is_port_end(child)))
        for reference in scope.supertypes:
            status, found = resolver.resolve(reference, scope.parent or resolver.root, exclude=scope)
            if status != FOUND:
                return None
            for general in found:
                inherited = definition_ends(resolver._dealias(general), ports, depth + 1)
                if inherited is None:
                    return None
                count = max(count, inherited)
        return count

    def check_crossing(node: dict) -> None:
        """「Cross subsetting must be owned by one of two or more end features」: `crosses` は端だけに書ける。"""
        if node.get("type") != "connection_end_member" and not node.get("isEnd") and any(
                isinstance(entry, dict) and entry.get("kind") == "crosses" for entry in node.get("redefines") or []):
            out.append((node, "Cross subsetting must be owned by one of two or more end features. "
                              "`crosses`（`=>`）は、2 つ以上ある端（`end`）にだけ書ける"))

    def check_related_elements(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        """「Must have at least two related elements」: abstract でない接続は 2 つ以上の要素を結ぶ。

        定義は端の数（継承したものも）、usage は要素を参照する端の数を数える。`connection c : D;`（D に端が
        2 つ）は何も結んでいないので誤り。値（`end a = x;`）は参照に数えない。allocation def は、ライブラリの
        2 つの端を継承するので常によい。
        """
        kind = usage_kind(node)
        label = _CONNECTIONS.get(kind)
        if label is None or node.get("isAbstract") or node.get("variability") == "variation":
            return
        if kind.endswith("_def"):
            count = definition_ends(element or Scope(node=node, parent=owner), kind == "interface_def")
        else:
            count = related_count(node, owner, element)
        if count is not None and count < 2:
            out.append((node, f"{RELATED_ELEMENTS} {label} '{node.get('name') or '(無名)'}' {_RELATED}（endが{count}個）"))

    # --- 時間とともに変わる feature ------------------------------------------------------

    def is_variable(node: dict, container: dict, container_owner: Scope) -> bool:
        """時間とともに変わる feature か（occurrence が持つもの。合成のアクションと snapshot は除く）。"""
        kind = usage_kind(node)
        if kind == "portion_usage" or node.get("portionKind"):
            return False
        if kind in _COMPOSITE_ACTIONS and not node.get("isRef") and node.get("type") not in KEYWORD_DECLARATIONS:
            return False
        container_type = container.get("type") or "root"
        if container_type in ("root", "package"):
            return False
        if container_type == "metadata_usage":
            return True
        if container_type.endswith("_def"):
            return "Class" in (_classes_of(Scope(node=container)) or {"Class"})
        types = features.of(container, container_owner)
        if types is None or any(isinstance(t, str) for t in types):
            return True  # 解決できない型は、未解決の指摘だけを出す
        classes = [classes_of_type(t) for t in types]
        return any(c is None or "Class" in c for c in classes)

    def check_variable(node: dict, container: dict, container_owner: Scope) -> None:
        constant, initial = node.get("isConstant"), extra_of(node, "isInitial") or (
            node.get("type") == "assignment_stmt" and extra_of(node, "declaresAction") and node.get("operator") == ":=")
        if not (constant or initial) or (node.get("type") or "").endswith("_def") \
                or is_variable(node, container, container_owner):
            return
        if constant:
            out.append((node, "Only a variable feature can be constant"))
        if initial:
            out.append((node, "Initialized feature must be variable"))

    def is_port_end(node: dict) -> bool:
        """interface の端がポートか。キーワードの無い端（`end a;`）はポート、`end ref a;` はポートではない。"""
        return node.get("kind") == "port" or (node.get("kind") is None and not node.get("isRef"))

    def check_interface_end(node: dict, container: dict, owner: Scope) -> None:
        """interface のキーワードの無い端はポートなので、port def で型付けする。"""
        if node.get("type") != "connection_end_member" or node.get("kind") is not None or not is_port_end(node) \
                or container.get("type") not in ("interface_def", "interface_usage"):
            return
        for reference in explicit_type_names(node):
            status, found = resolver.resolve(reference.lstrip("~"), owner)
            if status == FOUND and found and all("PortDef" not in (_classes_of(resolver._dealias(f)) or {"PortDef"})
                                                 for f in found):
                out.append((node, "A port must be typed by port definitions."))
                return

    def check_enumeration_value(node: dict, owner: Scope) -> None:
        """列挙の値の型は、その列挙 1 つ。値や書いた型が、列挙の特化する型でなければ誤り。

        `enum def X :> Real { a = 4.0; }` はよく、`enum def X { a = 4.0; }`・`enum def X :> Real { a = 3; }`
        （整数）は誤り。`1 + 2`・`3 [mm]`・`null` は型が決まらないのでよい。
        """
        value = node.get("value")
        explicit = explicit_type_names(node)
        types: Optional[list] = []
        if explicit:
            for reference in explicit:
                status, found = resolver.resolve(reference, owner)
                if status != FOUND:
                    return
                types.extend(resolver._dealias(f) for f in found[:1])
        elif isinstance(value, dict) and value.get("type") == "literal":
            types = [Scope(node=None, library=name) for name in [_LITERAL_TYPES.get(value.get("literal_type") or "")] if name]
        elif isinstance(value, dict):
            types = features.of_expression(value, owner)
        general = features.ancestors(owner) | {features.key(owner)}
        # 標準ライブラリの型どうしの特化は、ScalarValues のものしか分からない
        opaque = any(isinstance(name, str) and not name.startswith("ScalarValues::") for name in general)
        wrong = [t for t in types or [] if features.key(t) not in general
                 and features.key(owner) not in features.ancestors(t)
                 and not (opaque and isinstance(t, Scope) and t.library is not None
                          and not t.library.startswith("ScalarValues::"))
                 and not (isinstance(t, DefaultType) and (t.approximate or t.name == "Anything")) and classes_of_type(t)]
        if wrong:
            out.append((node, "An enumeration must be typed by one enumeration definition."))
            if any("DataType" not in classes_of_type(t) for t in wrong):
                out.append((node, "An attribute must be typed by attribute definitions."))

    # --- 置き場所 ------------------------------------------------------------------------

    def check_placement(node: dict, container: dict) -> None:
        node_type, container_type = node.get("type") or "", container.get("type") or "root"
        if node_type in _CONTROL_NODES and container_type in _CONSTRAINTS:
            out.append((node, "A control node must be owned by an action definition or usage."))
        if node_type == "portion_usage" or node.get("portionKind"):
            # パッケージ・attribute def の直下の snapshot は _check_portion_usage_owner が出す
            covered = node_type == "portion_usage" and container_type in ("root", "package", "attribute_def")
            if not covered and (container_type in ("root", "package", "attribute_def")
                                or usage_kind(container) in ("attribute_usage", "enum_usage", "feature_usage")):
                out.append((node, "Must be owned by an occurrence definition or usage."))
        if container_type in ("port_def", "port_usage") and node_type in _NOT_IN_PORTS \
                and not node.get("isRef") and node.get("variability") != "variant" and node.get("subKind") != "port" \
                and not (node_type == "assert_constraint_usage" and node.get("kind") != "assert"):
            out.append((node, "Owned usages of a port definition (other than ports) must be referential."
                        if container_type == "port_def" else
                        "Nested usages in a port usage (other than ports) must be referential."))
        if node_type == "connection_end_member":
            in_interface = container_type in ("interface_def", "interface_usage")
            if node.get("kind") in ("flow", "message"):
                out.append((node, "End feature cannot be derived, abstract, composite or portion"))
            if in_interface and not is_port_end(node):
                out.append((node, "An interface definition end must be a port." if container_type == "interface_def"
                            else "An interface end must be a port."))
        references = [target for kind, target in specialization_targets(node) if kind == "references"]
        if len(references) + (1 if referenced_usage(node) else 0) > 1:
            out.append((node, "At most one reference subsetting is allowed"))

    # --- トリガー ------------------------------------------------------------------------

    def is_value_of(expression, wanted: str, owner: Scope) -> Optional[bool]:
        """式の値が wanted（ライブラリの型の名前）か。分からなければ None。"""
        kind = expression.get("type") if isinstance(expression, dict) else None
        if kind == "literal":
            return wanted == "Boolean" and expression.get("literal_type") == "boolean"
        if kind == "binary_expr":
            if expression.get("op") in ("+", "-"):
                sides = [is_value_of(expression.get(side), wanted, owner) for side in ("left", "right")]
                return True if True in sides else None if None in sides else False
            return wanted == "Boolean" and expression.get("op") in _COMPARISONS
        if kind == "classification_expr":
            return wanted == "Boolean"
        if kind == "unary_expr":
            return is_value_of(expression.get("operand"), wanted, owner)
        if kind == "sequence" and len(expression.get("elements") or []) == 1:
            return is_value_of(expression["elements"][0], wanted, owner)
        if kind in ("conditional_expr", "range_expr"):
            return False
        if kind == "name_ref" and expression.get("reference") in ("true", "false"):
            return wanted == "Boolean"
        types = features.of_expression(expression, owner)
        if types is None or kind == "quantity_literal":
            return None
        verdicts = [is_type(found, wanted) for found in types]
        if kind in ("function_call", *ARROW_CALLS) and types == [DefaultType("DataValue")]:
            return True if wanted == "Boolean" else False  # constraint の呼び出しは真偽値
        return True if True in verdicts else None if None in verdicts else False

    def is_type(found, wanted: str) -> Optional[bool]:
        if isinstance(found, DefaultType):
            return None if found.approximate else False
        if isinstance(found, str):
            return None  # 解決できない型（原因の未解決だけを出す）
        names = {n for n in (features.ancestors(found) | {features.key(found)}) if isinstance(n, str)}
        if any(name.split("::")[-1] == wanted for name in names):
            return True
        if found.library is None and not all(resolver.resolve(reference, found.parent or resolver.root,
                                                              exclude=found)[0] == FOUND for reference in found.supertypes):
            return None
        others = {name for name in names if not name.startswith("ScalarValues::") and name.split("::")[-1] not in _TIME_TYPES}
        return None if others else False

    def check_trigger(node: dict, owner: Scope, inner: Scope) -> None:
        """`accept at t`・`accept after d`・`accept when c` の式の型と、受け取るものの型。"""
        trigger = node.get("trigger")
        if isinstance(trigger, dict) and trigger.get("trigger_kind") in _WAITS:
            wanted, message = _WAITS[trigger["trigger_kind"]]
            if is_value_of(trigger.get("expression"), wanted, inner) is False:
                out.append((trigger if extra_of(trigger, "line") else node, message))
        after = node.get("after")
        if isinstance(after, dict) and is_value_of(after, _WAITS["after"][0], inner) is False:  # `accept s after d`
            out.append((node, _WAITS["after"][1]))
        payloads = [(text, at) for text, kind, at, _feature in references_of(node) if kind == "Type"]
        if isinstance(trigger, dict) and isinstance(trigger.get("type_name"), str):
            payloads.append((trigger["type_name"], trigger))  # `transition ... accept s : Sig` の Sig
        accepted = node.get("message_type") or node.get("message")
        if isinstance(accepted, str) and _chain_head(accepted) != accepted and not node.get("after") and not trigger:
            payloads.append((accepted, node))  # `accept f.g;`
        for text, at in payloads:
            if any(separator == "." for separator, _name in _path_segments(text)):
                status, found = features.resolve_path(text, owner, None)
            else:
                status, found = resolver.resolve(text, owner)
            found = [resolver._dealias(f) for f in found]
            if status == FOUND and found and not any(_is_package(f) or _is_definition(f) or _classes_of(f)
                                                     or (f.library is not None and _classes_of(f) is None) for f in found):
                out.append((at, "A usage must be typed by definitions."))

    def visit(node, owner: Scope, container: dict, container_owner: Scope) -> None:
        if isinstance(node, list):
            for item in node:
                visit(item, owner, container, container_owner)
            return
        if not isinstance(node, dict):
            return
        node_type = node.get("type") or ""
        element = resolver.element_of.get(id(node))
        if node_type:
            check_specialization(node, owner, element)
            check_redefinition(node, owner, element, container)
            check_crossing(node)
            check_related_elements(node, owner, element)
            check_variable(node, container, container_owner)
            check_placement(node, container)
            check_interface_end(node, container, owner)
            if node_type == "enum_literal" and owner.node is container:
                check_enumeration_value(node, owner)
            if node_type in ("accept_action", "transition"):
                check_trigger(node, owner, element or owner)
        inner = element or owner
        # 包みの文（constraint_stmt など）は、中の要素の持ち主ではない
        holds = bool(node_type) and not node_type.endswith("_stmt")
        for key, value in node.items():
            if key != "type" and isinstance(value, (dict, list)):
                if holds and key in ("children", "params"):
                    visit(value, inner, node, owner)
                else:
                    visit(value, inner, container, container_owner)

    visit(ast, resolver.root, {"type": "root"}, resolver.root)
    return out
