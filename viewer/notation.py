"""図の表記（キーワード・名前の書き方・区画・関連）を意味モデルから決める。

OMG の参照実装（Pilot 0.63.1）の図の表記に合わせる。何を合わせ、何を合わせていないかは
eval/viewer_notation/README.md にある。描く場所と大きさは view_ir.py が決める。

元のテキスト（`text`）は、式をモデルに書かれたとおりに出すのに使う。無ければ式は出さない。
"""

import re
from typing import Dict, List, Optional, Tuple

from sysml_v2_checker_advanced.semantic_model import _multiplicity_label

# 名前を持つが、要素の宣言ではないもの（名前の解決で相手にしない）
_NOT_DECLARATIONS = {
    "import", "alias", "first_stmt", "then_stmt", "guarded_then_stmt", "else_stmt", "assignment_stmt",
    "new_instance", "metadata_usage", "frame_statement", "verify_requirement_usage",
}
CONNECTOR_TYPES = {"connect_usage", "connection_usage", "binding_connector"}
_ACTION_NODES = {
    "action_usage", "perform_action", "accept_action", "send_action", "if_stmt", "loop_stmt", "for_loop_stmt",
    "assignment_stmt", "fork_node", "join_node", "decide_node", "merge_node", "terminate_stmt",
}
CONTROL_NODES = {"fork_node": "bar", "join_node": "bar", "decide_node": "diamond", "merge_node": "diamond"}
_TYPING_KINDS = {"feature_typing", "specialization", "subsetting", "redefinition"}
# 名前だけを出す（型は線で示す）
_NAME_ONLY = _ACTION_NODES | {"state_usage", "exhibit_state_usage", "subject_usage", "objective_usage"}

_KEYWORDS = {
    "part_instance": "part",
    "enum_literal": "enum",
    "param": "reference",
    "calc_parameter": "reference",
    "feature_usage": "reference",
    "actor_usage": "part",
    "stakeholder_usage": "part",
    "objective_usage": "objective",
    "verification_case_def": "verification def",
    "verification_case_usage": "verification",
    "analysis_case_def": "analysis def",
    "analysis_case_usage": "analysis",
    "perform_action": "perform action",
    "accept_action": "accept action",
    "send_action": "send action",
    "if_stmt": "if action",
    "for_loop_stmt": "for loop action",
    "assignment_stmt": "assignment action",
    "terminate_stmt": "terminate action",
    "connect_usage": "connection",
    "binding_connector": "binding",
}

# 区画の並び（Pilot の CompartmentEntry の順）
_COMPARTMENTS = (
    "doc", "", "parameters", "attributes", "allocations", "bindings", "connections", "constraints", "enums", "interfaces",
    "metadata", "references", "requirements", "values",
)
_EXPRESSION_COMPARTMENT = {
    "binary_expr": "operator expressions",
    "unary_expr": "operator expressions",
    "name_ref": "feature reference expressions",
    "invocation": "invocation expressions",
}


def compartment_rank(title: str) -> int:
    return _COMPARTMENTS.index(title) if title in _COMPARTMENTS else len(_COMPARTMENTS)


def _unquote(name: str) -> str:
    return name[1:-1] if len(name) > 1 and name[0] == name[-1] == "'" else name


def _segments(reference: str) -> List[str]:
    """`a.b::'c.d'` → [a, b, c.d]"""
    return [_unquote(s) for s in re.findall(r"'(?:[^'\\]|\\.)*'|[^.:\s]+", reference)]


class Notation:
    def __init__(self, semantic_model: Dict, text: Optional[str] = None):
        self.nodes: Dict[str, Dict] = semantic_model["nodes"]
        self.text = text
        self.children: Dict[Optional[str], List[str]] = {}
        for node_id, entry in self.nodes.items():
            self.children.setdefault(entry["parent_id"], []).append(node_id)
        self._declared: Dict[Optional[str], Dict[str, str]] = {}
        self._by_name: Dict[str, List[str]] = {}
        for node_id, entry in self.nodes.items():
            name = self.name(node_id)
            if name is None:  # `part :>> wheels;` は、上書きした相手の名前を引き継ぐ
                redefined = self._relations(entry["node"], "redefines")
                name = _segments(redefined[0])[-1] if redefined else None
            if name is None or not self._is_declaration(node_id):
                continue
            self._declared.setdefault(self._scope(node_id), {}).setdefault(name, node_id)
            self._by_name.setdefault(name, []).append(node_id)
        self._bases: Dict[str, List[str]] = {}
        self.edges = self._build_edges(semantic_model["edges"])

    # ------------------------------------------------------------ 要素の基本

    def source(self, node_id: str) -> str:
        r = self.nodes[node_id]["source_range"]
        return self.text[r["start_offset"]:r["end_offset"] + 1] if self.text is not None and r else ""

    def name(self, node_id: str) -> Optional[str]:
        entry = self.nodes[node_id]
        name = entry["name"] or entry["node"].get("actionName")
        return _unquote(name) if name else None

    def _is_declaration(self, node_id: str) -> bool:
        kind = self.nodes[node_id]["type"]
        return kind not in _NOT_DECLARATIONS and not self.is_reference_usage(node_id)

    def is_reference_usage(self, node_id: str) -> bool:
        """`satisfy r;`・`perform a;`・`exhibit s;`・`include u;`（既にある要素を指すだけのもの）か。"""
        entry = self.nodes[node_id]
        kind, node = entry["type"], entry["node"]
        if kind == "satisfy_requirement_usage":
            return not node.get("declaresRequirement")
        if kind == "perform_action":
            return bool(node.get("reference"))
        if kind == "exhibit_state_usage":
            return re.match(r"exhibit\s+(?!state\b)", self.source(node_id)) is not None
        if kind == "include_use_case_usage":
            return re.match(r"include\s+(?!use\s+case\b)", self.source(node_id)) is not None
        return False

    def _scope(self, node_id: str) -> Optional[str]:
        """名前を持つ直近の祖先（`constraint_stmt` などの入れ物は飛ばす）。"""
        parent = self.nodes[node_id]["parent_id"]
        while parent is not None and self.nodes[parent]["type"] in ("constraint_stmt", "special_stmt", "flow_stmt"):
            parent = self.nodes[parent]["parent_id"]
        return parent

    # ------------------------------------------------------------ 名前の解決

    def _member(self, owner: str, name: str, seen: Optional[set] = None, exclude: Optional[str] = None) -> Optional[str]:
        """owner の中の name。無ければ（exclude なら）、型・特化の元からたどる。"""
        found = self._declared.get(owner, {}).get(name)
        if found is not None and found != exclude:
            return found
        seen = seen if seen is not None else set()
        seen.add(owner)
        for base in self._bases.get(owner, ()):
            if base not in seen:
                found = self._member(base, name, seen, exclude)
                if found is not None:
                    return found
        return None

    def resolve(self, reference: str, scope: Optional[str], *, exclude: Optional[str] = None) -> List[str]:
        """参照 → たどった要素の並び（最後が指す要素）。解決できなければ空。"""
        segments = _segments(reference)
        if not segments:
            return []
        first, at = None, scope
        while at is not None and first is None:
            found = self._member(at, segments[0], exclude=exclude)
            if found is not None:
                first = found
            elif self.name(at) == segments[0] and at != exclude and self._is_declaration(at):
                first = at
            at = self.nodes[at]["parent_id"]
        if first is None:
            candidates = [c for c in self._by_name.get(segments[0], ()) if c != exclude]
            if len(candidates) != 1:
                return []
            first = candidates[0]
        path = [first]
        for segment in segments[1:]:
            found = self._member(path[-1], segment)
            if found is None:
                return []
            path.append(found)
        return path

    def _drawn_end(self, reference: str, scope: Optional[str]) -> Optional[str]:
        """線の端にする要素。継承した要素（`engine.fuelIn` の `fuelIn`）は図に無いので、手前の要素につなぐ。"""
        path = self.resolve(reference, scope)
        if not path:
            return None
        end = path[0]
        for step in path[1:]:
            if self._scope(step) != end:
                break
            end = step
        return end

    # ------------------------------------------------------------ 関連

    def _build_edges(self, semantic_edges: List[Dict]) -> List[Dict]:
        """意味モデルの関連を、図に描く関連に直したもの（形は意味モデルの edges と同じで、描き方の項目が増える）。

        - `element`: この線で描く要素（connect・interface・satisfy など）
        - `draw_from`・`draw_to`: 線の端が from_id・to_id と違うとき
        - `start`・`end`: from_id・to_id が枠で、線は枠の中の開始・終了の記号につながる
        """
        out: List[Dict] = []

        def add(kind: str, source: Optional[str], to: Optional[str], reference: str, **more) -> None:
            resolved = source is not None and to is not None
            out.append({"from_id": source, "to_id": to, "kind": kind, "resolved": resolved,
                        "resolution_status": "resolved" if resolved else "unresolved_error",
                        "reference_text": reference, **{k: v for k, v in more.items() if v}})

        seen_params = set()
        for passes in (("specialization", "subsetting", "redefinition"), ("feature_typing",)):
            for edge in semantic_edges:
                if edge["kind"] not in passes or edge["from_id"] is None:
                    continue
                start = edge["from_id"]
                path = self.resolve(edge["reference_text"], self._scope(start), exclude=start)
                to = path[-1] if path and edge["resolved"] else edge["to_id"]
                if to is not None:
                    self._bases.setdefault(start, []).append(to)
                if self.nodes[start]["type"] in ("param", "calc_parameter"):
                    if (start, to) in seen_params:  # params と children の両方に載るので 2 本できる
                        continue
                    seen_params.add((start, to))
                out.append({k: v for k, v in {**edge, "to_id": to}.items() if k != "label"})

        # 使用どうしの特化（`part a :> b;`・`part c :>> d;`）
        for node_id, entry in self.nodes.items():
            for relation in entry["node"].get("redefines") or ():
                kind = {"subsets": "subsetting", "redefines": "redefinition"}.get(relation.get("kind"))
                target = relation.get("target")
                if kind and isinstance(target, str) and target:
                    path = self.resolve(target, self._scope(node_id), exclude=node_id)
                    to = path[-1] if path else None
                    if to is not None:
                        self._bases.setdefault(node_id, []).append(to)
                        add(kind, node_id, to, target)

        for edge in semantic_edges:
            # 本体や 3 つ以上の端を持つコネクターは、箱から各端へ線を引く
            if edge["kind"] == "connection" and edge["from_id"] is not None \
                    and self.nodes[edge["from_id"]]["type"] in CONNECTOR_TYPES:
                to = self._drawn_end(edge["reference_text"], self._scope(edge["from_id"])) or edge["to_id"]
                out.append({**edge, "to_id": to, "resolved": to is not None})

        for node_id, entry in self.nodes.items():
            kind, node, scope = entry["type"], entry["node"], self._scope(node_id)
            ends = self.connector_ends(node_id)
            if ends is not None:
                a, b = (self._drawn_end(r, scope) for r in ends)
                if kind == "binding_connector":
                    add("binding", a, b, " -> ".join(ends), element=node_id, label="=")
                else:
                    add("allocation" if kind == "allocation_usage" else "connection", a, b, " -> ".join(ends),
                        element=node_id, label=self._connection_label(node))
            elif kind in ("flow_usage", "flow_from_stmt", "flow_short_stmt", "message_usage"):
                a, b = node.get("from_end") or node.get("from_port"), node.get("to_end") or node.get("to_port")
                if isinstance(a, str) and isinstance(b, str) and a and b:
                    label = node.get("item_type") or node.get("type_name")
                    add("flow", self._drawn_end(a, scope), self._drawn_end(b, scope),
                        f"{a} -> {b}", element=node_id, label=label if isinstance(label, str) else None)
            elif kind in ("satisfy_requirement_usage", "verify_requirement_usage"):
                self._add_requirement_edge(add, node_id)
            elif kind == "dependency":
                for client in node.get("clients") or ():
                    for supplier in node.get("suppliers") or ():
                        add("dependency", self._drawn_end(client, scope), self._drawn_end(supplier, scope),
                            f"{client} -> {supplier}", label="«depend»")
            elif self.is_reference_usage(node_id):
                target = node.get("reference") or entry["name"]
                verb = {"perform_action": "perform", "exhibit_state_usage": "exhibit"}.get(kind, "include")
                to = self._drawn_end(target, scope) if isinstance(target, str) else None
                add(verb, node_id, to, str(target), element=node_id, draw_from=entry["parent_id"], label=f"«{verb}»")
        for parent in list(self.children):
            if parent is not None:
                self._add_sequence_edges(add, parent)
        return out

    def connector_ends(self, node_id: str) -> Optional[Tuple[str, str]]:
        """1 本の線で描くコネクターの両端（描かないものは None）。"""
        entry = self.nodes[node_id]
        kind, node = entry["type"], entry["node"]
        if node.get("ends") or node.get("children"):
            return None
        if kind in CONNECTOR_TYPES:
            pairs = (("from_end", "to_end"), ("firstEnd", "thenEnd"), ("leftEnd", "rightEnd"))
            for a, b in pairs:
                left, right = node.get(a), node.get(b)
                if isinstance(left, dict) and isinstance(right, dict):
                    if left.get("reference") and right.get("reference"):
                        return left["reference"], right["reference"]
            return None
        part = node.get({"interface_usage": "interface_part", "allocation_usage": "connector_part"}.get(kind, ""))
        if not isinstance(part, dict):
            return None
        refs = []
        for field in ("from_end", "to_end"):
            end = part.get(field) or {}
            ref = (end.get("reference_subsetting") or {}).get("referenced_feature")
            if not isinstance(ref, str) or not ref:
                return None
            refs.append(ref)
        return refs[0], refs[1]

    @staticmethod
    def _connection_label(node: Dict) -> Optional[str]:
        """名前と、端の多重度（Pilot の図には無いが、図から消すと分からなくなるので残す）。"""
        def end(*fields: str) -> Optional[str]:
            return next((f"[{m}]" for m in (_multiplicity_label(node.get(f)) for f in fields) if m), None)
        parts = [end("from_multiplicity", "firstMultiplicity", "leftMultiplicity"), node.get("name"),
                 end("to_multiplicity", "thenMultiplicity", "rightMultiplicity")]
        return " ".join(p for p in parts if p) or None

    def _add_requirement_edge(self, add, node_id: str) -> None:
        """線は、満たす側 → 要求。要求が図に無ければ satisfy・verify の箱へ引く（graph_ir が決める）。"""
        entry = self.nodes[node_id]
        verb = "satisfy" if entry["type"] == "satisfy_requirement_usage" else "verify"
        by = entry["node"].get("by")
        if isinstance(by, str) and by:
            who, reference = self._drawn_end(by, self._scope(node_id)), by
        elif verb == "satisfy" and self.is_reference_usage(node_id):
            who, reference = entry["parent_id"], entry["name"] or ""
            if who is not None and self.nodes[who]["type"] == "package":
                return
        else:
            return
        requirement = None
        if self.is_reference_usage(node_id) and entry["name"]:
            requirement = self._drawn_end(entry["name"], self._scope(node_id))
        add(verb, node_id, who, reference, draw_from=who, draw_to=requirement or node_id,
            element=node_id if requirement else None, label=f"«{verb}»")

    # ------------------------------------------------------------ 動作・状態の順序

    def _add_sequence_edges(self, add, owner: str) -> None:
        """本体の並び（`first start; then a;`・`entry; then off;`）と `first a then b;`・transition を線にする。"""
        previous: Optional[str] = None  # 直前の要素。"start" は開始の記号

        def end_of(reference: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
            if reference in ("start", "done") and not self.resolve(reference, owner):
                return owner, reference
            return (self._drawn_end(reference, owner) if reference else None), None

        def link(kind: str, a: Tuple, b: Tuple, reference: str, label: Optional[str] = None, element=None) -> None:
            if a[1] == "done" or b[1] == "start":
                return
            add(kind, a[0], b[0], reference, start=a[1] == "start", end=b[1] == "done", label=label, element=element)

        for child in self.children[owner]:
            entry = self.nodes[child]
            kind, node = entry["type"], entry["node"]
            if kind == "first_stmt":
                previous = entry["name"]
                previous = previous if previous == "start" else (end_of(previous)[0] or None)
                continue
            before = (owner, "start") if previous == "start" else (previous, None)
            if kind in ("then_stmt", "guarded_then_stmt", "else_stmt"):
                label = f"[{self._expression(child)}]" if kind == "guarded_then_stmt" and self._expression(child) else None
                if previous is not None:
                    link("succession", before, end_of(entry["name"]), str(entry["name"]), label)
            elif kind in ("succession", "succession_usage"):
                first, then = (self._end_reference(node.get(f)) for f in (
                    ("fromEnd", "toEnd") if node.get("isFlow") else ("firstEnd", "thenEnd")))
                if first and then:
                    link("succession", end_of(first), end_of(then), f"{first} -> {then}", node.get("name"),
                         child if kind == "succession_usage" else None)
            elif kind == "transition":
                target = node.get("target")
                if isinstance(target, str) and target:
                    source = end_of(node["source"]) if node.get("source") else before
                    if source[0] is None:
                        source = (owner, None)
                    link("transition", source, end_of(target), target, self._transition_label(child))
            elif kind == "entry_action":
                previous = "start"
            elif kind in _ACTION_NODES or kind in ("state_usage", "exhibit_state_usage"):
                if previous is not None and self._is_then(child):
                    link("transition" if "state" in kind else "succession", before, (child, None), str(entry["name"]))
                previous = child

    def _is_then(self, node_id: str) -> bool:
        return bool(self.nodes[node_id]["node"].get("isThen")) or re.match(r"then\b", self.source(node_id)) is not None

    @staticmethod
    def _end_reference(value) -> Optional[str]:
        reference = value.get("reference") if isinstance(value, dict) else value
        return reference if isinstance(reference, str) and reference else None

    def _expression_node(self, node_id: str) -> Optional[str]:
        """要素が直接持つ式。"""
        node = self.nodes[node_id]["node"]
        held = [node.get(f) for f in ("value", "defaultValue", "result_expression", "expression", "guard")]
        for child in self.children.get(node_id, ()):
            if any(self.nodes[child]["node"] is h for h in held):
                return child
            if self.nodes[child]["type"] == "result_expression_member":
                return self._expression_node(child)
        return None

    def _expression(self, node_id: str) -> str:
        found = self._expression_node(node_id)
        return re.sub(r"\s+", " ", self.source(found)).strip() if found else ""

    def _transition_label(self, node_id: str) -> Optional[str]:
        """`きっかけ [条件]/動作`"""
        node = self.nodes[node_id]["node"]
        body = re.sub(r"\s+", " ", self.source(node_id))
        expressions = [re.sub(r"\s+", " ", self.source(c)) for c in self.children.get(node_id, ())]
        expressions = [e for e in expressions if e]
        parts = []
        trigger = node.get("trigger")
        if isinstance(trigger, dict):
            words = trigger.get("reference") or trigger.get("message") or ""
            if trigger.get("type_name"):
                words = f"{words}: {trigger['type_name']}" if words else trigger["type_name"]
            if trigger.get("trigger_kind"):
                words = trigger["trigger_kind"] + (f" {expressions.pop(0)}" if expressions else "")
            via = re.search(r"\bvia\s+(\S+)", body)
            if via:
                words += f" via {via.group(1).rstrip(';')}"
            parts.append(words.strip())
        guard = ""
        if isinstance(node.get("guard"), dict) and expressions:
            guard = f"[{expressions.pop(0)}]"
        effect = node.get("effect")
        if isinstance(effect, dict):
            what = effect.get("action_reference") or effect.get("name") or ""
            if what:
                declared = re.search(r"\bdo\s+action\b", body) is not None
                guard += f"/{'action ' if declared else ''}{what}"
        if guard:
            parts.append(guard)
        return " ".join(p for p in parts if p) or None

    # ------------------------------------------------------------ 箱の中の文字

    def keywords(self, node_id: str) -> List[str]:
        """«» の中。上から順に 1 行ずつ。"""
        entry = self.nodes[node_id]
        kind, node = entry["type"], entry["node"]
        if kind == "package":
            return []
        # 値を持つメタデータは、キーワードでなく区画に出す
        tags = [self.name(c) for c in self.children.get(node_id, ())
                if self.nodes[c]["type"] == "metadata_usage" and not self._metadata_lines(c, 1)]
        if tags:
            return [f"#{t}" for t in tags if t]
        if kind in _KEYWORDS:
            word = _KEYWORDS[kind]
            if kind == "param" and node.get("kind"):
                word = node["kind"]
        elif kind == "connection_end_member":
            owner = self.nodes[entry["parent_id"]]["type"] if entry["parent_id"] else ""
            word = node.get("kind") or ("port" if owner.startswith("interface") else "reference")
        elif kind == "loop_stmt":
            word = "while loop action"
        elif kind in CONTROL_NODES:
            word = kind[:-len("_node")]
        elif kind.endswith("_def"):
            word = kind[:-len("_def")].replace("_", " ") + " def"
        else:
            word = re.sub(r"_(usage|instance)$", "", kind).replace("_", " ")
        if self.is_reference_usage(node_id):
            word = word.split(" ")[0]
        if node.get("isIndividual"):
            word = f"individual {word}"
        variability = node.get("variability")
        return [variability, word] if variability in ("variation", "variant") else [word]

    def _type_names(self, node: Dict) -> List[str]:
        names = node.get("type_names") if isinstance(node.get("type_names"), list) else [node.get("type_name")]
        return [_unquote(n) for n in names if isinstance(n, str) and n]

    def _relations(self, node: Dict, kind: str) -> List[str]:
        return [r["target"] for r in node.get("redefines") or ()
                if r.get("kind") == kind and isinstance(r.get("target"), str)]

    def _own_name(self, node_id: str) -> Optional[str]:
        node = self.nodes[node_id]["node"]
        name = self.name(node_id)
        if name is None and isinstance(node.get("reference"), str):
            name = node["reference"]
        if name is None:
            redefined = self._relations(node, "redefines")
            name = _segments(redefined[0])[-1] if redefined else None
        return name

    def title(self, node_id: str) -> str:
        entry = self.nodes[node_id]
        kind, node = entry["type"], entry["node"]
        name = self._own_name(node_id) if kind != "for_loop_stmt" else None  # 名前は、繰り返しの変数のもの
        if name is None and kind == "objective_usage":
            return "obj"
        if name is None and node.get("direction") == "return":
            name = "result"
        name = name or "noname"
        if node.get("shortName"):
            name = f"<{_unquote(node['shortName'])}> {name}"
        if kind.endswith("_def") or kind == "package" or kind in _NAME_ONLY:
            return name
        types = self._type_names(node)
        if types:
            name += ": " + ", ".join(types)
        count = _multiplicity_label(node.get("multiplicity"))
        if count:
            name += f"[{count}]"
        subsets = self._relations(node, "subsets")
        if subsets:
            name += " :>" + ", ".join(subsets)
        return name

    def is_abstract(self, node_id: str) -> bool:
        node = self.nodes[node_id]["node"]
        return bool(node.get("isAbstract")) or node.get("variability") == "variation" \
            or self.nodes[node_id]["type"] == "enum_def"

    def value(self, node_id: str) -> str:
        """` = 3.0`・` default = 3`（無ければ空）"""
        found = self._expression_node(node_id)
        node = self.nodes[node_id]["node"]
        if found is None or not (node.get("value") or node.get("defaultValue")):
            return ""
        own, inner = (self.nodes[i]["source_range"] for i in (node_id, found))
        if self.text is None or not own or not inner:
            return ""
        m = re.search(r"(\bdefault\s*)?(:?=)?\s*$", self.text[own["start_offset"]:inner["start_offset"]])
        words = [w for w in ("default" if m.group(1) else "", m.group(2) or ("" if m.group(1) else "=")) if w]
        return " " + " ".join([*words, self._expression(node_id)])

    def _redefined_text(self, node_id: str) -> str:
        """`:>>Engine::power`（どこの要素を上書きしているか）"""
        redefined = self._relations(self.nodes[node_id]["node"], "redefines")
        if not redefined:
            return ""
        path = self.resolve(redefined[0], self._scope(node_id), exclude=node_id)
        if not path:
            return f":>>{redefined[0]}"
        owner = self._scope(path[-1])
        owner_name = self.name(owner) if owner is not None else None
        return f":>>{owner_name}::{self.name(path[-1])}" if owner_name else f":>>{self.name(path[-1])}"

    def is_boundary_parameter(self, node_id: str, owner: Optional[str]) -> bool:
        """動作・計算・ケースの引数か（Pilot は、枠の境界の小さな四角で描く）。"""
        return owner is not None and self.nodes[node_id]["type"] in ("param", "calc_parameter") \
            and self.nodes[owner]["type"].startswith(("action", "perform_action", "calculation", "analysis",
                                                      "verification", "use_case", "accept", "send",
                                                      "fork", "join", "decide", "merge"))

    def row(self, node_id: str, owner: str) -> Optional[Tuple[str, str]]:
        """owner の箱の区画の行にするなら (区画の名前, 文字)。箱や線で描くなら None。"""
        entry = self.nodes[node_id]
        kind, node = entry["type"], entry["node"]
        owner_kind = self.nodes[owner]["type"]
        if owner_kind == "package":
            return None
        if kind == "metadata_usage":
            lines = self._metadata_lines(node_id, 1)
            return ("metadata", "\n".join([self.name(node_id) or "noname", *lines])) if lines else None
        if kind == "enum_literal":
            return "enums", self.name(node_id) or "noname"
        if kind == "feature_usage":
            return "references", self._feature_text(node_id)
        if kind in ("attribute_usage", "enum_usage"):
            return ("enums" if kind == "enum_usage" else "attributes"), self._feature_text(node_id)
        if kind in ("param", "calc_parameter"):
            if node.get("kind") not in (None, "attribute", "enum") or self.is_boundary_parameter(node_id, owner):
                return None
            direction = node.get("direction") or ""
            return "parameters", f"{direction} {self._feature_text(node_id)}".strip()
        if kind == "assert_constraint_usage" and owner_kind.startswith(("requirement", "concern")):
            text = self._expression(node_id)
            return "constraints", f"{node.get('kind') or 'require'} {{ {text} }}" if text else (node.get("kind") or "require")
        if kind == "verify_requirement_usage" and owner_kind == "objective_usage":
            return "requirements", f"require {self.name(node_id)}"
        ends = self.connector_ends(node_id)
        if kind == "binding_connector":
            # 属性どうしの `bind a = b;` は、行どうしを線で結べないので、行にする
            paths = [self.resolve(e, self._scope(node_id)) for e in ends or ()]
            if any(p and self.nodes[p[-1]]["type"] == "attribute_usage" for p in paths):
                return "bindings", f"{ends[0].replace('::', '.')} = {ends[1].replace('::', '.')}"
        elif ends is not None:
            title = {"interface_usage": "interfaces", "allocation_usage": "allocations"}.get(kind, "connections")
            name = self.name(node_id) or "noname"
            types = self._type_names(node)
            shown = [e.replace("::", ".") for e in ends]
            return title, f"{name}{': ' + ', '.join(types) if types else ''} connect {shown[0]} to {shown[1]}"
        return None

    def _metadata_lines(self, node_id: str, depth: int) -> List[str]:
        """メタデータの中身（`w = 3`）を、1 行ずつ字下げしたもの。"""
        lines = []
        for child in self.children.get(node_id, ()):
            name = self._own_name(child)
            if name is not None and self.nodes[child]["type"].endswith("_usage"):
                lines.append("\u00a0" * 2 * depth + name + self.value(child))  # 空白は SVG で詰められる
                lines += self._metadata_lines(child, depth + 1)
        return lines

    def _feature_text(self, node_id: str) -> str:
        node = self.nodes[node_id]["node"]
        name = self._own_name(node_id)
        if name is None:
            name = "result" if node.get("direction") == "return" else ""
        types = self._type_names(node)
        text = name + (f"{': ' if name else ''}{', '.join(types)}" if types else "")
        count = _multiplicity_label(node.get("multiplicity"))
        if count:
            text += f"[{count}]"
        subsets = self._relations(node, "subsets")
        if subsets:
            text += ":>" + ", ".join(subsets)
        text += self.value(node_id)
        redefined = self._redefined_text(node_id)
        return f"{text}\n{redefined}" if redefined else text

    def notes(self, node_id: str) -> List[Dict]:
        """要素の行ではない区画の文字（doc・式・状態の entry/do/exit・送受信の中身）。"""
        entry = self.nodes[node_id]
        kind, node = entry["type"], entry["node"]
        out: List[Dict] = []
        for child in self.children.get(node_id, ()):
            other = self.nodes[child]
            if other["type"] == "documentation":
                for line in str(other["node"].get("body") or "").strip().splitlines():
                    line = re.sub(r"^\s*\*\s?", "", line).strip()
                    if line:
                        out.append({"compartment": "doc", "text": line})
            elif other["type"] in ("entry_action", "do_action", "exit_action"):
                what = other["node"].get("action_reference") or ""
                out.append({"compartment": "", "text": f"{other['node'].get('kind')} {what}".strip()})
        if node.get("isParallel"):
            out.append({"compartment": "", "text": "parallel"})
        if kind in ("constraint_def", "constraint_usage", "assert_constraint_usage"):
            found = self._expression_node(node_id)
            text = self._expression(node_id)
            if found and text:
                title = _EXPRESSION_COMPARTMENT.get(self.nodes[found]["type"], "expressions")
                out.append({"compartment": title, "text": f"{{ {text} }}"})
        elif kind == "attribute_usage" and self.value(node_id):
            out.append({"compartment": "values", "text": self.value(node_id).strip()})
        elif kind in ("send_action", "accept_action"):
            text = re.sub(r"\s+", " ", self.source(node_id)).rstrip("; ")
            m = re.search(r"\b(?:send|accept)\b\s*(.*)$", text)
            if m and m.group(1):
                out.append({"compartment": "", "text": re.sub(r"\s*:\s*(?=[\w'])", ": ", m.group(1), count=1)
                            if kind == "accept_action" else m.group(1)})
        elif kind == "for_loop_stmt":
            m = re.search(r"\bfor\b\s*([^{]*)", re.sub(r"\s+", " ", self.source(node_id)))
            if m:
                out.append({"compartment": "", "text": re.sub(r"\s*:\s*(?=[\w'])", ": ", m.group(1).strip(), count=1)})
        elif kind == "assignment_stmt":
            text = re.sub(r"^(then\s+)?assign\s+", "", re.sub(r"\s+", " ", self.source(node_id))).rstrip("; ")
            if text:
                out.append({"compartment": "", "text": text})
        return out

    def icon(self, node_id: str) -> Optional[str]:
        return {"actor_usage": "person", "stakeholder_usage": "people"}.get(self.nodes[node_id]["type"])


def is_typing(kind: str) -> bool:
    return kind in _TYPING_KINDS
