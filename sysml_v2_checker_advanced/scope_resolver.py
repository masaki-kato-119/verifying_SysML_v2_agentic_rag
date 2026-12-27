"""スコープつき名前解決（段階 B、eval/pilot_parity/ROADMAP.md）。

平らな名前表（linter.py の `_find_type_in_symbols`）は「どこかに同じ名前があれば解決できた」と
見なすため、import 漏れ・可視性・入れ子の誤りを見逃す。ここでは KerML の名前解決を、
AST から作った名前空間の木の上で行う。

- 名前空間の木: 名前を持つ宣言は、それを囲む宣言のメンバー。名前の無い入れ物（`then` の文、
  名前の無い usage など）は透過させ、中の宣言を外側のメンバーとする（メンバーを多めに見る
  ＝ 見逃す側に倒す）。
- 内側から見える名前: 所有メンバー（可視性を問わない）、import したメンバー、継承したメンバー
  （特化・型付け・再定義の先の、private 以外）。見つからなければ外側の名前空間へ。最後に
  ルート（全ファイルの最上位の要素）と標準ライブラリの最上位パッケージ。
- 外から `A::B` で見える名前: A の public なメンバー、public import したメンバー、
  継承した public なメンバー。
- 標準ライブラリ: パッケージ直下の名前は索引（library_index）で引く。ライブラリの要素の中身
  （型のメンバー）は持たないので「不明」。

結果は 3 値（FOUND / NOT_FOUND / UNKNOWN）。**確かめられない形は UNKNOWN にしてエラーを
出さない**（他の意味ルールと同じく、誤検出より見逃しに倒す）。
"""

from __future__ import annotations

import itertools
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple, Union

from . import library_index
from .antlr_transformer import _with_extra, extra_of

FOUND = "found"
NOT_FOUND = "not_found"
UNKNOWN = "unknown"

# name が宣言ではなく参照を表すノード
_REFERENCE_TYPES = {
    "import", "function_call", "then_stmt", "first_stmt", "else_stmt", "guarded_then_stmt",
    "new_instance", "named_argument", "identification", "arrow_lambda", "arrow_call",
    "value_binding", "render_stmt",
}
# 結果（`return`）を持つ関数
_RESULT_OWNERS = {
    "calculation_def", "calc_def", "calculation_usage", "calc_usage", "constraint_def", "constraint_usage",
    "requirement_def", "requirement_usage", "concern_def", "concern_usage", "viewpoint_def", "viewpoint_usage",
    "case_def", "case_usage", "analysis_case_def", "analysis_case_usage", "verification_case_def",
    "verification_case_usage", "use_case_def", "use_case_usage", "assert_constraint_usage",
}
# すべてのものが持つ feature（Base::Anything。Pilot 0.63.0 で確認、2026-12-26）
_ANYTHING_MEMBERS = frozenset({"self", "that"})
# 結果が Anything の式（`a + b`・`(a, b)`・`if c ? a else b`・`5 [kg]`。Pilot 0.63.0 で確認、2026-12-26）
_ANYTHING_EXPRESSIONS = frozenset({
    "literal", "binary_expr", "conditional_expr", "classification_expr", "quantity_literal", "range_expr",
})
# 値の型を引き継がない宣言
_VALUE_TYPE_NOT_INHERITED = frozenset({"param", "calc_parameter", "subject_usage", "actor_usage", "stakeholder_usage"})
# `->` の呼び出し
ARROW_CALLS = ("arrow_call", "arrow_lambda")
# 引数を宣言する本体（`xs->select {in x : T; ...}`・`xs.?{in x : T; ...}`・`xs.{in x : T; ...}`）を持つ式
LAMBDA_TYPES = ("arrow_lambda", "select_filter", "body_expr")
# 本体が、名前の無い action の usage になる文（`while c { ... }` など）
_CONTROL_BODIES = frozenset({"loop_stmt", "if_stmt"})
# frame は `frame concern c;` が宣言、`frame c;` が参照（_referenced_feature。2026-10-23）
# 子要素を持ちうるが、メンバーの宣言ではない値のキー（参照の列・式）
_NON_MEMBER_KEYS = {
    "redefines", "inheritance", "bases", "type_names", "type_spec", "multiplicity", "value",
    "defaultValue", "expression", "guard", "untilGuard", "arguments", "receiver", "body",
    "result_expression", "prefixMetadata", "filter", "about", "segments", "extra_types", "extraTypeRefs",
    "payload_spec",
}
_DEFAULT_VISIBILITY = "public"
# 中身を確かめられない継承元の印（意味的メタデータ `#g1` は基底型を加える）
_OPAQUE_SUPERTYPE = "$opaque"


@lru_cache(maxsize=1)
def _library_feature_names() -> Dict[str, Optional[frozenset]]:
    path = Path(__file__).with_name("library_feature_names.json")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return {key: frozenset(payload[key]) for key in ("inherited", "implicit")}
    except (OSError, ValueError, KeyError, TypeError):
        return {"inherited": None, "implicit": None}  # 無ければ、どの名前も継承されうる扱い


def may_be_inherited_from_library(name: str, *, implicit: bool) -> bool:
    """`name` がライブラリの型から継承されうるか（scripts/build_library_feature_names.py）。

    implicit=True は、部品・動作などが暗黙に特化する型（Part・Action など）の本体の名前だけ。
    """
    names = _library_feature_names()["implicit" if implicit else "inherited"]
    return names is None or name in names


def _unquote(name: str) -> str:
    name = name.strip()
    if len(name) >= 2 and name[0] == name[-1] == "'":
        return name[1:-1]
    return name


def split_qualified(reference: str) -> List[str]:
    """`A::'B c'::D` → ['A', 'B c', 'D']（引用符の中の :: は区切らない）。"""
    parts, buf, quoted = [], [], False
    i = 0
    while i < len(reference):
        ch = reference[i]
        if ch == "'":
            quoted = not quoted
            buf.append(ch)
        elif not quoted and reference.startswith("::", i):
            parts.append(_unquote("".join(buf)))
            buf = []
            i += 2
            continue
        else:
            buf.append(ch)
        i += 1
    parts.append(_unquote("".join(buf)))
    return [p for p in parts if p]


@dataclass
class Import:
    target: str
    wildcard: bool
    recursive: bool
    all: bool
    visibility: str
    filter: Optional[dict] = None  # `import P::**[@Safety];` の条件
    node: Optional[dict] = None


@dataclass(eq=False)
class Scope:
    """名前空間の木の 1 要素（AST の宣言、ルート、または標準ライブラリの要素）。"""
    node: Optional[dict]
    name: Optional[str] = None
    short_name: Optional[str] = None
    visibility: str = _DEFAULT_VISIBILITY
    parent: Optional["Scope"] = None
    members: List["Scope"] = field(default_factory=list)
    imports: List[Import] = field(default_factory=list)
    supertypes: List[str] = field(default_factory=list)
    alias_target: Optional[str] = None
    library: Optional[str] = None  # 標準ライブラリの要素なら修飾名
    referenced: Optional[str] = None  # 参照する usage（`perform x;`）の参照先
    # 名前を介さない継承元（variation の中の variant は、外側の variation を暗黙に特化する）
    super_scopes: List["Scope"] = field(default_factory=list)
    filters: List[dict] = field(default_factory=list)  # パッケージの `filter @Safety;`（import に効く）
    metadata: List[str] = field(default_factory=list)  # 付いているメタデータの型（`@Safety;`、`#g1`）
    # メタデータの値（`@Safety { isMandatory = true; }` → {"Safety": {"isMandatory": True}}）
    metadata_values: Dict[str, Dict[str, object]] = field(default_factory=dict)

    def names(self) -> Tuple[str, ...]:
        return tuple(n for n in (self.name, self.short_name) if n)

    @property
    def is_package(self) -> bool:
        if self.library is not None:
            return library_index.is_library_package(self.library)
        return (self.node or {}).get("type") in ("package", "root", None)


Result = Tuple[str, List[Scope]]
# 式の中で宣言した名前 → その (型か部分集合の先, 部分集合の先か) の並び。空なら型が無い（Anything）
LocalTypes = Dict[str, Tuple[Tuple[str, bool], ...]]


def _merge(results: Iterable[Result]) -> Result:
    found: List[Scope] = []
    unknown = False
    for status, scopes in results:
        if status == FOUND:
            found.extend(s for s in scopes if s not in found)
        elif status == UNKNOWN:
            unknown = True
    if found:
        return FOUND, found
    return (UNKNOWN, []) if unknown else (NOT_FOUND, [])


class ScopeResolver:
    def __init__(self, ast: dict, external_names: Optional[Iterable[str]] = None,
                 other_asts: Sequence[dict] = ()):
        """external_names: 他のファイルにあると分かっている名前（linter の known_external_types）。
        ルートで見つからない名前がこの中にあれば「不明」とする（1 ファイル単位の検証）。

        other_asts: 同じモデルのほかのファイルの AST（複数ファイルのモデル）。参照実装と同じく、
        各ファイルの最上位の要素をグローバルな名前空間に置き、どのファイルからも
        修飾なしの名前（`private import AGV_Definitions::*;` の AGV_Definitions）で引ける。
        ファイルの最上位の import はそのファイルの中だけに効く。判定するのは ast の参照だけ。
        """
        self.external_names = frozenset(_unquote(n) for n in external_names or ())
        self.asts: List[dict] = [ast, *other_asts]
        self.root = Scope(node={"type": "root"}, name=None)
        self.file_roots: List[Scope] = [self.root]
        self.scope_of: Dict[int, Scope] = {}  # id(AST ノード) → それを所有する（参照を解決する）名前空間
        self.element_of: Dict[int, Scope] = {}  # id(宣言ノード) → その Scope
        self._library_cache: Dict[str, Scope] = {}
        self._owned_ids: Dict[int, frozenset] = {}
        self._active: set = set()
        self._memo_cache: Dict[tuple, Result] = {}
        self._cycle_cuts = 0  # 循環で打ち切った回数（打ち切りを含む結果は記憶しない）
        self._build(ast, self.root)
        if other_asts:
            global_scope = Scope(node={"type": "root"}, name=None)
            self.root.parent = global_scope
            for other in other_asts:
                file_root = Scope(node={"type": "root"}, name=None, parent=global_scope)
                self._build(other, file_root)
                self.file_roots.append(file_root)
            # 最上位の private な要素もほかのファイルから見える（参照実装で確認、2026-10-22）
            global_scope.members = [m for file_root in self.file_roots for m in file_root.members]
        self._name_referencing_usages()
        self._drop_plain_metadata_opaque()

    def _drop_plain_metadata_opaque(self) -> None:
        """前置のメタデータ（`#idd port p { ... }`）が足す基底の型を、分かる範囲で確かめる。

        前置のメタデータは基底の型を足しうる（SemanticMetadata の `:>> baseType = X meta ...`）ので、
        型を不明（opaque）にしていた。metadata def の特化の連鎖をたどり、baseType が書いてあれば X を
        継承元にし、SemanticMetadata まで baseType が無ければ何も足さない。それ以外（ほかのライブラリの
        metadata、解決できない名前）は不明のまま（フォルダ単位のコーパスの Arrowhead_Framework_Example、
        2026-10-22。参照実装は `x.APIS_MQTT.retal` の retal を確かめる）。
        """
        changed = False

        def base_of(definition: Scope) -> Optional[str]:
            """metadata def 自身に書いた `:>> baseType = X meta T` / `default X meta T` の X。"""
            for child in (definition.node or {}).get("children") or []:
                if not isinstance(child, dict):
                    continue
                targets = [e.get("target") for e in child.get("redefines") or [] if isinstance(e, dict)]
                if child.get("type") == "value_binding":
                    targets.append(child.get("target"))
                if "baseType" not in targets:
                    continue
                for key in ("value", "defaultValue"):
                    expr = child.get(key)
                    base = expr.get("base") if isinstance(expr, dict) and expr.get("type") == "meta_expr" else None
                    if isinstance(base, dict) and isinstance(base.get("reference"), str):
                        return base["reference"]
                return ""  # baseType を書いているが形が分からない
            return None

        def added(name: str, context: Scope, depth: int = 0):
            """("none", []) 何も足さない / ("base", 継承元) / ("unknown", [])。"""
            if depth > 8:
                return "unknown", []
            status, found = self.resolve(name, context)
            if status == NOT_FOUND:
                # 解決できないメタデータ（`#feature`。import 先の PLEML がフォルダに無い）は何も足さない。
                # 参照実装は名前を未解決にし、中の名前もそのまま確かめる（3 つ目の held-out の
                # de4sdv・MBSE4U、2026-11-05）
                return "none", []
            if status != FOUND or not found:
                return "unknown", []
            bases: List[Scope] = []
            for definition in (self._dealias(f) for f in found):
                if definition.library is not None:
                    if definition.library.split("::")[-1] == "SemanticMetadata":
                        continue
                    return "unknown", []
                if (definition.node or {}).get("type") != "metadata_def":
                    return "unknown", []
                base = base_of(definition)
                if base == "":
                    return "unknown", []
                if base is not None:
                    status, targets = self.resolve(base, definition, feature=True)
                    if status != FOUND:
                        return "unknown", []
                    bases.extend(targets)
                    continue
                for supertype in definition.supertypes:
                    kind, more = added(supertype, definition.parent or self.root, depth + 1)
                    if kind == "unknown":
                        return kind, []
                    bases.extend(more)
            return ("base" if bases else "none"), bases

        def walk(scope: Scope) -> None:
            nonlocal changed
            for member in scope.members:
                names = [m for m in (member.node or {}).get("prefixMetadata") or [] if isinstance(m, str)]
                if names and _OPAQUE_SUPERTYPE in member.supertypes:
                    results = [added(n, member.parent or self.root) for n in names]
                    if all(kind != "unknown" for kind, _ in results):
                        # 前置のメタデータで足したもの（最後に足した 1 つ）だけを外し、baseType を継承元にする
                        last = len(member.supertypes) - 1 - member.supertypes[::-1].index(_OPAQUE_SUPERTYPE)
                        del member.supertypes[last]
                        member.super_scopes.extend(b for _kind, bases in results for b in bases)
                        changed = True
                walk(member)

        for file_root in self.file_roots:
            walk(file_root)
        if changed:
            self._memo_cache.clear()  # 外す前の探索結果は古い

    @property
    def global_members(self) -> List[Scope]:
        """グローバルな名前空間の要素（`$::A` の A の候補）。1 ファイルならこのファイルのルートの要素。"""
        return self.root.parent.members if self.root.parent is not None else self.root.members

    def _name_referencing_usages(self) -> None:
        """参照する usage（`perform generateTorque;`）は、参照先の宣言名を自分の名前として持つ
        （`torqueGenerator.generateTorque` で引ける。参照実装の effective name）。短い名前は持たない
        （`satisfy P::'R-010' by s;` のあとの `satisfy 'R-010' by s;` は解決しない）。"""
        pending = []

        def walk(scope: Scope) -> None:
            for member in scope.members:
                if member.referenced and not member.name:
                    pending.append(member)
                walk(member)

        for file_root in self.file_roots:
            walk(file_root)
        for scope in pending:
            status, found = self.resolve(scope.referenced, scope.parent or self.root, feature=True, exclude=scope)
            names = {self._dealias(f).name for f in found} if status == FOUND else set()
            if len(names) == 1 and None not in names:
                scope.name = names.pop()
        if pending:
            self._memo_cache.clear()  # 名前を付ける前の探索結果は古い

    # --- 木を作る -----------------------------------------------------------------------

    def _build(self, node, owner: Scope) -> None:
        if isinstance(node, list):
            for item in node:
                self._build(item, owner)
            return
        if not isinstance(node, dict):
            return
        node_type = node.get("type")
        self.scope_of[id(node)] = owner
        if node_type == "root" or (node_type is None and "children" in node):
            self._build_children(node, owner)
            return
        if node_type == "import":
            target = node.get("name") or ""
            # 可視性の無い import は参照実装 0.62.0 では構文エラーで、import として効かない
            # （`import ScalarValues::*;` のあとの `String` が未解決になる。llm-sonnet-A2 で実測）
            if target and node.get("visibility"):
                owner.imports.append(Import(
                    target=target, wildcard=bool(node.get("wildcard")), recursive=bool(node.get("recursive")),
                    all=bool(node.get("isAll")), visibility=node.get("visibility") or _DEFAULT_VISIBILITY,
                    filter=node.get("filter") if isinstance(node.get("filter"), dict) else None, node=node))
            return
        if node_type == "filter":
            if isinstance(node.get("expression"), dict):
                owner.filters.append(node["expression"])
            return
        if node_type == "metadata_usage" and not node.get("type_name") and isinstance(node.get("name"), str) \
                and split_qualified(node["name"]):  # エラー回復で名前が空になったものは除く
            # `@Safety;` / `metadata Tag about x;` の名前はメタデータの型への参照
            meta_name = split_qualified(node["name"])[-1]
            owner.metadata.append(meta_name)
            values = owner.metadata_values.setdefault(meta_name, {})
            for child in node.get("children") or []:
                value = child.get("value") if isinstance(child, dict) else None
                if isinstance(child.get("name") if isinstance(child, dict) else None, str) \
                        and isinstance(value, dict) and value.get("type") == "literal":
                    values[child["name"]] = value.get("value")
            element = Scope(node=node, parent=owner, supertypes=[node["name"]])
            owner.members.append(element)
            self.element_of[id(node)] = element
            self._build_children(node, element)
            return
        if node_type == "expose":
            # expose は view の中の import（すべての可視性を取り込む、外へは見せない）
            target = node.get("qualified_name") or ""
            if target:
                owner.imports.append(Import(target=target, wildcard=bool(node.get("wildcard")),
                                            recursive=bool(node.get("recursive")), all=True, visibility="private",
                                            node=node))
            return
        name = node.get("name") if isinstance(node.get("name"), str) else None
        if node_type in ("do_action", "entry_action", "exit_action") and extra_of(node, "declaresAction") \
                and isinstance(node.get("action_reference"), str):
            name = node["action_reference"]  # `entry action initial;` は initial という action を宣言する
        if node_type == "accept_action" and isinstance(node.get("actionName"), str):
            name = node["actionName"]  # `action triggerResponse accept incomingInquiry : M;`
        if node_type == "assignment_stmt" and extra_of(node, "assignKeyword"):
            # `assign x := v;` の name は代入先への参照。宣言するのは `action a assign x := v;` の a だけ
            # （キーワードの無い `measurement = testVehicle.mass;` は measurement の宣言）
            name = node["actionName"] if isinstance(node.get("actionName"), str) else None
        identification = node.get("identification")
        if node_type in ("comment", "documentation", "doc") and isinstance(identification, dict):
            # `comment cmt /* ... */` の名前は identification の中（`comment c2 about cmt` で参照される）
            name = identification.get("name") if isinstance(identification.get("name"), str) else None
        referenced = _referenced_feature(node)
        if referenced:
            # `satisfy r by d;` / `perform x;` などは r・x を参照する usage。参照先から中身を
            # 継承するが、参照先の名前では引けない（同じファイルの `satisfy 'R-010' by s;` が
            # 前の行の `satisfy P::'R-010' by s;` に解決したりしない。参照実装で確認）
            name = None
        if node_type in _REFERENCE_TYPES or node.get("isReference") or (name and ("::" in name or "." in name)):
            name = None
        short = node.get("shortName") if isinstance(node.get("shortName"), str) else None
        if not name and not short:
            # 名前の無い再定義（`:>> x`）は、再定義した名前の feature として持つ
            for entry in node.get("redefines") or []:
                if isinstance(entry, dict) and entry.get("kind") == "redefines" and isinstance(entry.get("target"), str):
                    name = split_qualified(entry["target"])[-1]
                    break
        supertypes = list(_supertype_references(node))
        if referenced and referenced not in supertypes:
            supertypes.append(referenced)
        # 名前の無い send の本体で宣言した名前（`do send x { item x : Sig; }`）は、その send の中だけで見える
        holds_body = bool(node.get("children")) and (node_type == "send_action" or isinstance(node.get("send"), dict))
        if not name and not short and not supertypes and not holds_body \
                and node_type != "objective_usage" and node_type not in _CONTROL_BODIES:
            # 名前の無い objective（`objective { verify requirement r : R; }`）は透過しない。中の r は case の本体から
            # 見えない（参照実装で確認、P12_ObjectiveLocalReq）
            self._build_children(node, owner)  # 透過
            return
        # 名前が無くても型付け・特化があれば名前空間（`require constraint : ML { in :>> limit; }`）。
        # 名前の無い要素は外からは名前で引けない
        element = Scope(node=node, name=_unquote(name) if name else None, short_name=_unquote(short) if short else None,
                        visibility=node.get("visibility") or _DEFAULT_VISIBILITY, parent=owner)
        if node_type == "alias":
            element.alias_target = node.get("target")
        if node_type == "param" and name and not node.get("type_name") and not node.get("redefines")                 and owner.supertypes and node.get("direction"):
            # 型付きの usage の本体の型なしの引数（`action focus : Focus { out item image; }`）は、
            # 型の同名の引数を暗黙に再定義し、その型を持つ（`focus.image.isWellFocused`）
            supertypes.append(name)
        if node_type == "feature_usage" and name and _in_metadata(owner):
            supertypes.append(name)  # `@M { f { :>> g = 3; } }` の f は、M の f の再定義で、中身を引き継ぐ
        element.supertypes = supertypes
        element.referenced = referenced
        if node.get("variability") == "variant" and (owner.node or {}).get("variability") == "variation":
            element.super_scopes.append(owner)  # `variation part def EC :> Engine { variant 'v6' { ... } }`
        if node_type == "message_usage" and isinstance(node.get("payload_name"), str):
            # `message m of fc : F` の fc は message のメンバー（`m.fc`）
            element.members.append(Scope(node=node, name=_unquote(node["payload_name"]), parent=element,
                                         supertypes=[node["type_name"]] if isinstance(node.get("type_name"), str) else []))
        accept = node if node_type == "accept_action" else node.get("accept")
        if isinstance(accept, dict) and isinstance(accept.get("message"), str):
            # 受け取るもの（`accept incomingInquiry : M`）は accept のメンバー（`triggerResponse.incomingInquiry`、
            # `do action q accept x : Sig;` の `q.x`）
            payload = Scope(node=accept, name=_unquote(accept["message"]), parent=element,
                            supertypes=_payload_supertypes(accept.get("message_type"), accept.get("payload_spec")))
            element.members.append(payload)
        if node_type == "objective_usage" and owner.supertypes:
            # 自分の objective は継承した objective を暗黙に再定義する（中で継承した objective の
            # メンバーを再定義できる。validation_09 の `verify x :>> massRequirement;`）
            element.supertypes.append(_OPAQUE_SUPERTYPE)
        if node.get("prefixMetadata"):
            element.supertypes.append(_OPAQUE_SUPERTYPE)
            element.metadata.extend(split_qualified(m)[-1] for m in node["prefixMetadata"] if isinstance(m, str))
        owner.members.append(element)
        self.element_of[id(node)] = element
        trigger = node.get("trigger")
        if _names_payload(trigger):
            # `transition T ... accept s : Sig` の s は遷移のメンバー（`T.s.x` で参照される）
            element.members.append(Scope(node=trigger, name=_unquote(trigger["reference"]), parent=element,
                                         supertypes=_payload_supertypes(trigger.get("type_name"),
                                                                        trigger.get("payload_spec"))))
        for end_name, path in _named_ends(node):
            # `interface i : I connect x ::> a.p to ...` の x は接続のメンバー。型の端 x を再定義し、
            # a.p を部分集合にする（中の `connect y ::> x.q` の x.q は a.p のメンバー。held-out の
            # Vehicle_Example、2026-10-22）
            supertypes = [path]
            if isinstance(node.get("type_name"), str) and node["type_name"]:
                supertypes.append(f"{node['type_name'].lstrip('~')}::{end_name}")
            element.members.append(Scope(node={"type": "connection_end", "name": end_name}, name=end_name,
                                         parent=element, supertypes=supertypes))
        self._build_children(node, element)

    def _build_children(self, node: dict, owner: Scope) -> None:
        for key, value in node.items():
            if key in _NON_MEMBER_KEYS or key == "type":
                continue
            if isinstance(value, (list, dict)):
                self._build(value, owner)

    # --- 標準ライブラリ ------------------------------------------------------------------

    def _library_scope(self, qualified: str) -> Scope:
        scope = self._library_cache.get(qualified)
        if scope is None:
            scope = Scope(node=None, name=qualified.split("::")[-1], library=qualified)
            self._library_cache[qualified] = scope
        return scope

    def _library_member(self, scope: Scope, name: str, recursive: bool = False) -> Result:
        qualified = scope.library or ""
        if not library_index.is_library_package(qualified):
            return UNKNOWN, []  # 型など、パッケージでない要素の中身は持たない
        if library_index.is_library_package(f"{qualified}::{name}"):
            return FOUND, [self._library_scope(f"{qualified}::{name}")]
        members = library_index.package_members(qualified)
        if members is None:
            return UNKNOWN, []
        if name in members:
            return FOUND, [self._library_scope(f"{qualified}::{name}")]
        short = library_index.membership_names(f"{qualified}::{name}")
        if len(short) > 1:
            return FOUND, [self._library_scope(f"{qualified}::{name}")]
        if recursive:
            return UNKNOWN, []  # 入れ子のパッケージの中身まではたどらない
        return NOT_FOUND, []

    def _library_root(self, name: str) -> Result:
        if library_index.is_library_package(name):
            return FOUND, [self._library_scope(name)]
        if name in self.external_names:
            return UNKNOWN, []
        return NOT_FOUND, []

    # --- 参照を解決する ------------------------------------------------------------------

    def resolve(self, reference: str, context: Scope, *, feature: bool = False,
                exclude: Optional[Scope] = None) -> Result:
        """`reference`（`A`、`A::B`）を `context` の内側から解決する。

        feature=True は、feature の位置の参照（再定義の先など）。見つからない名前が
        ライブラリの型から暗黙に継承されうるときは UNKNOWN にする。
        exclude は、参照を持つ宣言自身（名前の無い `:>> x` は x として登録されている）。
        """
        if reference == _OPAQUE_SUPERTYPE:
            return UNKNOWN, []
        head = _chain_head(reference)
        if head != reference:
            # `a.b.c`（feature の連鎖）: 先頭を解決し、残りは型から外に見えるメンバーとしてたどる
            status, scopes = self.resolve(head, context, feature=feature, exclude=exclude)
            for name in _chain_tail(reference):
                if status != FOUND:
                    return status, []
                status, scopes = _merge(self._chain_member(self._dealias(s), name) for s in scopes)
            return status, scopes
        segments = split_qualified(reference.lstrip("~"))
        if not segments:
            return UNKNOWN, []
        if segments[0] == "$":  # `$::A` はルート（グローバルな名前空間）から
            segments = segments[1:]
            if not segments:
                return UNKNOWN, []
            context, exclude = self.root, None
            owned = [m for m in self.global_members if segments[0] in m.names()]
            status, scopes = (FOUND, owned) if owned else self._library_root(segments[0])
        else:
            status, scopes = self._resolve_first(segments[0], context, exclude)
        if status == NOT_FOUND and feature and len(segments) == 1 and may_be_inherited_from_library(
                segments[0], implicit=True):
            return UNKNOWN, []
        for segment in segments[1:]:
            if status != FOUND:
                return status, []
            status, scopes = _merge(self._visible_from_outside(self._dealias(s), segment) for s in scopes)
        return status, scopes

    def _resolve_first(self, name: str, context: Scope, exclude: Optional[Scope] = None) -> Result:
        scope: Optional[Scope] = context
        unknown = False
        while scope is not None:
            status, found = self._visible_inside(scope, name, exclude)
            # 自分自身は import の経路からも見つかりうる（参照する usage に参照先の名前を付けたため）
            found = [f for f in found if f is not exclude]
            if status == FOUND and found:
                return status, found
            unknown = unknown or status == UNKNOWN
            scope = scope.parent
        status, found = self._library_root(name)
        if status != NOT_FOUND:
            return status, found  # ライブラリのパッケージ、または他のファイルにある名前（不明）
        return (UNKNOWN, []) if unknown else (NOT_FOUND, [])

    def missing_chain_member(self, start: List[Scope], tail: List[str]) -> Optional[str]:
        """`a.b.c` の b・c を順にたどり、無いと言い切れる名前を返す（無ければ None）。

        連鎖の先は、型から外に見えるメンバー（public）。protected は見えない
        （KerML のテスト VisibilityTests_Protected_FeatureChain）。
        """
        current = start
        for name in tail:
            status, found = _merge(self._chain_member(self._dealias(s), name) for s in current)
            if status == NOT_FOUND:
                return name
            if status != FOUND:
                return None
            current = found
        return None

    def call_results(self, called: str, context: Scope) -> Result:
        """呼び出し（`xs->f()`・`f(xs)`）の結果のメンバーを探す先（expression_results と同じ形）。

        関数の結果の型は `return` の宣言（継承したものも）で決まる。アクション・状態の呼び出しの結果はその動作、
        関数でない型を呼んだ結果はその型。ライブラリの関数（`select`・`head` など）の結果は Anything や数で、
        引数の型は引き継がない（Pilot 0.63.0 で確認、2026-12-26）。
        """
        status, found = self.resolve(called, context)
        if len(found) > 1:
            found = [f for f in found if not f.referenced]
        found = [self._dealias(f) for f in found]
        if len(found) > 1 and all(f.library is not None for f in found):
            found = found[:1]  # 再公開で同じ要素が複数のパッケージから見える（`Real`）
        if status == NOT_FOUND:
            return FOUND, []  # 無い関数の結果は Anything
        results = self._results_of(found[0]) if status == FOUND and len(found) == 1 else None
        return (UNKNOWN, []) if results is None else (FOUND, results)

    def missing_member_of(self, result: Result, names: List[str]) -> Optional[str]:
        """式の結果のメンバー（`(xs).b.c`・`xs->f().b.c` の b・c）のうち、無いと言い切れる最初の名前。

        result は expression_results の結果。分からない式と、解決できない名前を含む式では何も返さない。
        """
        status, results = result
        if status != FOUND:
            return None
        if not results:
            return next((name for name in names if name not in _ANYTHING_MEMBERS), None)
        declared = [r for r in results if r.library is None]
        status, members = _merge(self._chain_member(r, names[0]) for r in declared)
        if status == FOUND:
            return self.missing_chain_member(members, names[1:])
        if status == UNKNOWN or (len(declared) < len(results)
                                 and may_be_inherited_from_library(names[0], implicit=False)):
            return None  # ライブラリの型の中身は持たない
        return names[0]

    def local_results(self, references: Tuple[Tuple[str, bool], ...], owner: Scope) -> Result:
        """式の中で宣言した名前（`{in w : W; ...}` の w）のメンバーを探す先。references は (型か部分集合の先, 後者か)。"""
        results: List[Scope] = []
        for reference, feature in references:
            status, found = self.resolve(reference, owner, feature=feature)
            if status == UNKNOWN:
                return UNKNOWN, []
            results.extend(self._dealias(f) for f in found)
        return FOUND, results

    def expression_results(self, node, owner: Scope, local_names: frozenset = frozenset(),
                           local_types: Optional[LocalTypes] = None, exclude: Optional[Scope] = None) -> Result:
        """式の結果のメンバーを探す先（Pilot 0.63.0 で確認、2026-12-26）。

        (FOUND, 並び) の並びが空なら Anything。解決できない名前を含む式は NOT_FOUND（原因の未解決だけを出す）、
        分からない式は UNKNOWN。local_names・local_types は式の中で宣言した名前とその型、
        exclude は式を値に持つ宣言自身。
        """
        def of(inner) -> Result:
            return self.expression_results(inner, owner, local_names, local_types, exclude)

        kind = node.get("type") if isinstance(node, dict) else None
        if kind in _ANYTHING_EXPRESSIONS or (kind == "name_ref" and node.get("reference") in _EXPRESSION_KEYWORDS):
            return FOUND, []
        if kind == "metadata_access":
            return FOUND, [self._library_scope("Metaobjects::Metaobject")]
        if kind == "unary_expr":  # `-(xs).b` は `(-(xs)).b` の形の木になるので、中の式で決める
            return of(node.get("operand"))
        if kind == "sequence":  # `(xs, )` は xs と同じ
            elements = node.get("elements") or []
            return of(elements[0]) if len(elements) == 1 else (FOUND, [])
        if kind == "index_access":  # `xs#(1)` は xs の要素
            return of(node.get("base"))
        if kind == "select_filter":  # `xs.?{...}` は xs の要素、`xs.{...}` は Anything
            return (FOUND, []) if extra_of(node, "collect") else of(node.get("receiver"))
        if kind in ("as_cast", "meta_expr", "new_instance", "all_selection"):
            type_name = node.get("name" if kind == "new_instance" else "type_name")
            if not isinstance(type_name, str) or not type_name:
                return UNKNOWN, []
            status, found = self.resolve(type_name, owner)
            found = [self._dealias(f) for f in found]
            return (NOT_FOUND, []) if any(_is_package(f) for f in found) else (status, found)
        if kind in ("function_call", *ARROW_CALLS):
            called = node.get("name")
            if not isinstance(called, str) or not called or _chain_head(called) != called \
                    or split_qualified(called)[0] in local_names or called in _OPERATOR_NAMES:
                return UNKNOWN, []
            return self.call_results(called, owner)
        head, path = "", []
        if kind == "member_access" and isinstance(node.get("member"), str):
            path = [node["member"]]
            status, current = of(node.get("base"))
            if status == FOUND and not current:
                return NOT_FOUND, []  # Anything のメンバー
        elif kind == "name_ref" and isinstance(node.get("reference"), str):
            head, path = _split_chain(node)
            if local_types and head in local_types:
                status, current = self.local_results(local_types[head], owner)
                if status == FOUND and (not path or not current):
                    return (NOT_FOUND if path else FOUND), current  # 式の中で宣言した名前は、その型から探す
            elif not head or split_qualified(head)[0] in local_names | _EXPRESSION_KEYWORDS:
                return UNKNOWN, []
            else:
                status, current = self.resolve(head, owner, feature=True, exclude=exclude)
        else:
            return UNKNOWN, []
        for name in path:
            if status != FOUND:
                break
            status, current = _merge(self._chain_member(self._dealias(s), name) for s in current)
        if status != FOUND:
            return status, []
        current = [self._dealias(s) for s in current]
        return (UNKNOWN, []) if any(_is_definition(s) or _is_package(s) for s in current) else (FOUND, current)

    def _results_of(self, function: Scope, depth: int = 0) -> Optional[List[Scope]]:
        """呼び出しの結果のメンバーを探す先: 関数の結果の宣言（自分のものと、継承したもの）。ライブラリの要素と、
        関数でないものはそれ自身。分からなければ None。

        型の無い `return x = v;` の結果は Anything で、v の型は引き継がない（Pilot 0.63.0 で確認、2026-12-26）。
        """
        if function.library is not None:
            return [function]
        node = function.node or {}
        if function.super_scopes or depth > 8:
            return None
        if node.get("type") not in _RESULT_OWNERS:
            return None if _is_package(function) else [function]
        results: List[Scope] = []
        for child in [*(node.get("params") or []), *(node.get("children") or [])]:
            if not isinstance(child, dict) or child.get("direction") != "return":
                continue
            element = self.element_of.get(id(child))
            if element is None:
                return None
            results.append(element)
        for reference in function.supertypes:
            status, supers = self.resolve(reference, function.parent or self.root, exclude=function)
            if status == UNKNOWN:
                return None
            for sup in supers:
                inherited = self._results_of(self._dealias(sup), depth + 1)
                if inherited is None:
                    return None
                results.extend(inherited)
        return results

    def _owns_directly(self, owner: Scope, node: dict) -> bool:
        """node が owner の本体に直接書かれているか（名前の無い要素は名前解決では透過なので、確かめる）。"""
        owned = self._owned_ids.get(id(owner))
        if owned is None:
            children = [child for key in ("children", "params") for child in (owner.node or {}).get(key) or []]
            wrapped = [inner for child in children if isinstance(child, dict) and child.get("type") == "constraint_stmt"
                       for inner in child.get("children") or []]
            owned = self._owned_ids[id(owner)] = frozenset(id(child) for child in children + wrapped)
        return id(node) in owned

    def resolve_redefined(self, reference: str, owner: Scope, node: dict, exclude: Optional[Scope] = None) -> Result:
        """再定義の先（`:>> x` の x）を解決する。node は再定義する宣言。

        同じ本体の要素と、本体の import で見える要素は再定義できない（`part def H { part g; part c :>> g; }` は
        未解決。継承した g か、外側の g を探す。Pilot 0.63.1 で確認、2026-12-27）。パッケージの直下は
        ふつうに解決する（`A package-level feature cannot be redefined` になる）。
        """
        names = split_qualified(reference)
        if len(names) != 1 or owner.is_package or owner.parent is None or not self._owns_directly(owner, node):
            return self.resolve(reference, owner, feature=True, exclude=exclude)
        inherited = self._inherited(owner, names[0], outside=False)
        if inherited[0] != NOT_FOUND:
            return inherited
        return self.resolve(reference, owner.parent, feature=True, exclude=exclude)

    def _chain_member(self, scope: Scope, name: str) -> Result:
        result = self._visible_from_outside(scope, name)
        if result[0] == NOT_FOUND and may_be_inherited_from_library(name, implicit=True):
            return UNKNOWN, []
        return result

    def _dealias(self, scope: Scope, depth: int = 0) -> Scope:
        if scope.alias_target and depth < 8 and scope.parent is not None:
            status, found = self.resolve(scope.alias_target, scope.parent)
            if status == FOUND and len(found) == 1:
                return self._dealias(found[0], depth + 1)
        return scope

    def _memo(self, key: tuple, compute) -> Result:
        """循環を止めつつ結果を記憶する。import どうしが互いの対象を解決し合うと、
        記憶しなければ指数的に遅くなる。

        循環で打ち切ったところは「不明」を返す（誤ったエラーを出さない）。途中に打ち切りを
        含む結果も記憶する。打ち切りを含む結果を記憶しない作りでは、大きなモデル
        （held-out の sysml-v2-lsp/examples、146 KB）で指数的に遅くなった（2026-10-16）。
        """
        cached = self._memo_cache.get(key)
        if cached is not None:
            return cached
        if key in self._active:
            self._cycle_cuts += 1
            return UNKNOWN, []
        self._active.add(key)
        try:
            result = compute()
        finally:
            self._active.discard(key)
        self._memo_cache[key] = result
        return result

    def _visible_inside(self, scope: Scope, name: str, exclude: Optional[Scope] = None,
                        import_limit: Optional[int] = None) -> Result:
        """`scope` の内側から、修飾なしの `name` で見えるもの（exclude は除く）。

        import_limit は、使う import を先頭からその数までに限る（import の対象の解決用）。
        """
        def compute() -> Result:
            # 同じものを参照する usage（`entry a; exit a;`）は、互いの参照先にならない
            same = exclude.referenced if exclude is not None else None
            owned = [m for m in scope.members if name in m.names() and m is not exclude
                     and not (same and m.referenced == same)]
            if owned:
                return FOUND, owned
            return _merge([self._imported(scope, name, outside=False, limit=import_limit),
                           self._inherited(scope, name, outside=False)])
        return self._memo(("inside", id(scope), name, id(exclude), import_limit), compute)

    def _visible_from_outside(self, scope: Scope, name: str) -> Result:
        """`scope::name` で見えるもの（public なメンバー）。"""
        if scope.library is not None:
            return self._library_member(scope, name)

        def compute() -> Result:
            owned = [m for m in scope.members if name in m.names() and m.visibility == "public"]
            if owned:
                return FOUND, owned
            if any(name in m.names() for m in scope.members):
                return NOT_FOUND, []  # private / protected のメンバーは修飾名では見えない
            return _merge([self._imported(scope, name, outside=True), self._inherited(scope, name, outside=True)])
        return self._memo(("outside", id(scope), name), compute)

    def _imported(self, scope: Scope, name: str, *, outside: bool, limit: Optional[int] = None) -> Result:
        results: List[Result] = []
        for index, imp in enumerate(scope.imports[:limit]):
            if outside and imp.visibility != "public":
                continue
            conditions = ([imp.filter] if imp.filter else []) + scope.filters
            result = self._imported_one(scope, name, imp, index)
            results.append(_apply_filters(result, conditions) if conditions else result)
        return _merge(results)

    def _imported_one(self, scope: Scope, name: str, imp: Import, index: int) -> Result:
        if imp.wildcard:
            status, namespaces = self._resolve_import_target(imp.target, scope, index)
            if status != FOUND:
                return (UNKNOWN, []) if status == UNKNOWN else (NOT_FOUND, [])
            return _merge(self._members_for_import(self._dealias(ns), name, imp) for ns in namespaces)
        segments = split_qualified(imp.target)
        if not segments:
            return NOT_FOUND, []
        if name in self._import_names(imp, segments):
            return self._resolve_import_target(imp.target, scope, index)
        # 名指しの import は membership を持ち込むので、相手の短い名前・名前でも見える
        status, targets = self._resolve_import_target(imp.target, scope, index)
        if status != FOUND:
            return NOT_FOUND, []
        results: List[Result] = []
        matched = [t for t in targets if name in t.names()]
        if matched:
            results.append((FOUND, matched))
        if imp.recursive:
            results.extend(self._members_for_import(self._dealias(t), name, imp) for t in targets)
        return _merge(results)

    def _import_names(self, imp: Import, segments: List[str]) -> Tuple[str, ...]:
        qualified = "::".join(segments)
        names = set(library_index.membership_names(qualified)) if library_index.is_library_package(
            "::".join(segments[:-1])) else {segments[-1]}
        return tuple(names)

    def _resolve_import_target(self, target: str, scope: Scope, index: Optional[int] = None) -> Result:
        """import の対象を、import を持つ名前空間から解決する。

        同じ名前空間の、それより前に書かれた import も使う（`private import RiskMetadata::*;`
        のあとの `private import RiskLevelEnum::*;`）。後ろの import は使わない（Xtext の
        参照実装と同じく書いた順に解決する。互いを使い合う循環も起きない）。
        index は、この import が scope.imports の何番目か（None は全部の後ろ）。
        """
        segments = split_qualified(target)
        if not segments:
            return UNKNOWN, []
        if segments[0] == "$":
            return self.resolve(target, self.root)
        status, found = self._visible_inside(scope, segments[0], import_limit=index)
        if status != FOUND:
            outer_status, outer = self._resolve_first(segments[0], scope.parent) if scope.parent else                 self._library_root(segments[0])
            if outer_status == FOUND:
                status, found = outer_status, outer
            elif status != UNKNOWN:
                status, found = outer_status, outer
        for segment in segments[1:]:
            if status != FOUND:
                return status, []
            status, found = _merge(self._visible_from_outside(self._dealias(s), segment) for s in found)
        return status, found

    def _members_for_import(self, ns: Scope, name: str, imp: Import) -> Result:
        if ns.library is not None:
            return self._library_member(ns, name, recursive=imp.recursive)
        if imp.all:
            direct = [m for m in ns.members if name in m.names()]
            result = (FOUND, direct) if direct else _merge([self._imported(ns, name, outside=False),
                                                            self._inherited(ns, name, outside=False)])
        else:
            result = self._visible_from_outside(ns, name)
        if result[0] == FOUND or not imp.recursive:
            return result
        if name in ns.names():  # `::**` は名前空間そのものも取り込む
            return FOUND, [ns]
        # `::**`: 入れ子の要素の中へも（public なものだけ）
        nested: List[Result] = [result]
        for member in ns.members:
            if member.visibility == "public" or imp.all:
                nested.append(self._members_for_import(self._dealias(member), name, imp))
        return _merge(nested)

    def _inherited(self, scope: Scope, name: str, *, outside: bool) -> Result:
        if scope.super_scopes:
            direct = [self._visible_to_subtype(sup, name) for sup in scope.super_scopes]
            rest = self._inherited_by_name(scope, name, outside=outside)
            return _merge(direct + [rest])
        return self._inherited_by_name(scope, name, outside=outside)

    def _inherited_by_name(self, scope: Scope, name: str, *, outside: bool) -> Result:
        if not scope.supertypes:
            status, values = self._value_results(scope)
            if status == UNKNOWN:
                return UNKNOWN, []
            # 値の式の名前が解決できないときは、無い継承元と同じく何も引き継がない
            result = _merge(self._inherited_from(value, name, outside=outside) for value in values)
            if result[0] != NOT_FOUND:
                return result
            # 型（定義・usage）は暗黙にライブラリの型を特化する（Part・Action・Calculation など）。
            # その直接のメンバー（`result`・`start` など）は修飾名の先でも見えうる
            node_type = (scope.node or {}).get("type") or ""
            if scope.node is not None and node_type not in ("package", "root") \
                    and may_be_inherited_from_library(name, implicit=True):
                return UNKNOWN, []
            return NOT_FOUND, []
        context = scope.parent or self.root
        results: List[Result] = []
        library_status = UNKNOWN if may_be_inherited_from_library(name, implicit=False) else NOT_FOUND
        for reference in scope.supertypes:
            status, supers = self.resolve(reference, context, exclude=scope)
            if status == UNKNOWN:
                # 継承元が分からなければ中身も分からない。ただし、ライブラリの型から継承した
                # feature（`item b : Box { :>> length = 80 [cm]; }` の length）なら、その中身も
                # ライブラリの型の本体の名前に限られる
                head = split_qualified(reference)[0] if reference != _OPAQUE_SUPERTYPE else ""
                from_library = bool(head) and head not in self.external_names and not scope.metadata
                results.append((library_status, []) if from_library else (UNKNOWN, []))
                continue
            if status == NOT_FOUND:
                # 継承元が無い（それ自体がエラー）。参照実装も中の名前を解決できない
                continue
            for sup in supers:
                sup = self._dealias(sup)
                if sup is scope:
                    continue
                if sup.library is not None:
                    # ライブラリの型の中身は持たない。本体で宣言されうる名前なら「不明」
                    results.append((library_status, []))
                    continue
                if outside:
                    result = self._visible_from_outside(sup, name)
                else:
                    result = self._visible_to_subtype(sup, name)
                results.append(_without_enum_literals(result))
        return _merge(results)

    def _inherited_from(self, sup: Scope, name: str, *, outside: bool) -> Result:
        if sup.library is not None:
            return (UNKNOWN if may_be_inherited_from_library(name, implicit=False) else NOT_FOUND), []
        return _without_enum_literals(self._visible_from_outside(sup, name) if outside
                                      else self._visible_to_subtype(sup, name))

    def _value_results(self, scope: Scope) -> Result:
        """型を書かず値だけを書いた feature（`part x = f.a;`）が引き継ぐ、値の式の結果（NOT_FOUND は引き継がない）。

        引数・subject・actor と `default` の値は引き継がない（Pilot 0.63.0 で確認、2026-12-26）。
        """
        node = scope.node or {}
        value = node.get("expression") if node.get("type") == "part_instance" else node.get("value")
        if not isinstance(value, dict) or node.get("type") in _VALUE_TYPE_NOT_INHERITED:
            return NOT_FOUND, []

        def compute() -> Result:
            return self.expression_results(value, scope.parent or self.root, exclude=scope)
        return self._memo(("value", id(scope)), compute)

    def _visible_to_subtype(self, scope: Scope, name: str) -> Result:
        def compute() -> Result:
            owned = [m for m in scope.members if name in m.names() and m.visibility != "private"]
            if owned:
                return FOUND, owned
            if any(name in m.names() for m in scope.members):
                return NOT_FOUND, []
            return _merge([self._imported(scope, name, outside=True), self._inherited(scope, name, outside=False)])
        return self._memo(("subtype", id(scope), name), compute)


def _without_enum_literals(result: Result) -> Result:
    """列挙の値は型付けで継承されない（`attribute mode : ModeKind = idle;` の idle は
    参照実装で未解決。`ModeKind::idle` と書く）。"""
    status, scopes = result
    if status != FOUND:
        return result
    kept = [s for s in scopes if (s.node or {}).get("type") != "enum_literal"]
    return (FOUND, kept) if kept else (NOT_FOUND, [])


_ABSENT = object()  # メタデータが無い、または値が書かれていない


def _metadata_value(scope: Scope, expression: dict):
    """`(as Safety).isMandatory` の値。メタデータか値が無ければ _ABSENT、判定できなければ None。"""
    base = expression.get("base") or {}
    if expression.get("type") != "member_access" or base.get("type") != "as_cast" or base.get("base") is not None \
            or not isinstance(base.get("type_name"), str) or not isinstance(expression.get("member"), str):
        return None
    if scope.library is not None:
        return None
    values = scope.metadata_values.get(split_qualified(base["type_name"])[-1])
    if values is None:
        return _ABSENT
    return values.get(expression["member"], _ABSENT)


def _filter_verdict(scope: Scope, expression: dict) -> Optional[bool]:
    """import の条件（`@Safety`、`@A and not @B`、`(as Safety).isMandatory == true`）を要素に当てる。

    判定できなければ None。メタデータの値の条件は、参照実装の Import_Filtered のラベルで確かめた
    意味だけを扱う: `(as M).f` は値が true のときだけ真、`(as M).f == v` は値が v と書かれている
    ときだけ真（メタデータや値が無ければ偽）。
    """
    kind = expression.get("type")
    value = _metadata_value(scope, expression)
    if value is not None:
        return value is True
    if kind == "binary_expr" and expression.get("op") == "==" and (expression.get("right") or {}).get("type") == "literal":
        left = _metadata_value(scope, expression.get("left") or {})
        if left is not None:
            return left is not _ABSENT and left == expression["right"].get("value")
    if kind == "metadata_ref" and isinstance(expression.get("reference"), str):
        if scope.library is not None:
            return None
        return split_qualified(expression["reference"])[-1] in scope.metadata
    if kind == "literal" and isinstance(expression.get("value"), bool):
        return expression["value"]
    if kind == "binary_expr" and expression.get("op") in ("and", "or"):
        left = _filter_verdict(scope, expression.get("left") or {})
        right = _filter_verdict(scope, expression.get("right") or {})
        if expression["op"] == "and":
            if left is False or right is False:
                return False
            return None if None in (left, right) else True
        if left is True or right is True:
            return True
        return None if None in (left, right) else False
    if kind == "unary_expr" and expression.get("op") == "not":
        inner = _filter_verdict(scope, expression.get("operand") or {})
        return None if inner is None else not inner
    return None


def _apply_filters(result: Result, conditions: List[dict]) -> Result:
    status, scopes = result
    if status != FOUND:
        return result
    kept: List[Scope] = []
    unknown = False
    for scope in scopes:
        verdicts = [_filter_verdict(scope, c) for c in conditions]
        if all(v is True for v in verdicts):
            kept.append(scope)
        elif None in verdicts and False not in verdicts:
            unknown = True
    if kept:
        return FOUND, kept
    return (UNKNOWN, []) if unknown else (NOT_FOUND, [])


_REFERENCING_USAGE_TYPES = {"satisfy_requirement_usage", "verify_requirement_usage", "perform_action",
                            "exhibit_state_usage", "include_use_case_usage", "require_usage", "assert_constraint_usage"}


def _in_metadata(scope: Scope) -> bool:
    """メタデータの本体（`@M { ... }` と、その中の `f { ... }`）か。"""
    current: Optional[Scope] = scope
    while current is not None and (current.node or {}).get("type") == "feature_usage":
        current = current.parent
    return current is not None and (current.node or {}).get("type") == "metadata_usage"


def is_effect(node: dict) -> bool:
    """遷移の `do action a ...`・`do f ...`（ノードに type が無い）。"""
    return node.get("type") is None and node.get("kind") == "effect"


def _referenced_feature(node: dict) -> Optional[str]:
    """`satisfy r by d;`・`verify r;`・`perform x;`・`exhibit s;`・`include u;` が参照する先。"""
    node_type = node.get("type")
    if node_type == "feature_usage" and node.get("variability") == "variant" and isinstance(node.get("name"), str) \
            and not node.get("isRef") and not node.get("prefixMetadata"):
        # variation の中の `variant '6cylEngine';`・`variant x : T;`（キーワードの無い形）は既存の usage を参照する
        return _normalized_text(node, "name") or node["name"]
    if node_type == "render_stmt" and not node.get("isRendering") and isinstance(node.get("name"), str) and node["name"]:
        return _normalized_text(node, "name") or node["name"]  # `render asTreeDiagram;`・`render r : T;`
    if is_effect(node) and isinstance(node.get("action_reference"), str) and node["action_reference"] \
            and not extra_of(node, "declaresAction") and not any(key in node for key in ("send", "accept", "assign")):
        return _normalized_text(node, "action_reference")  # 遷移の `do f`
    if node_type in ("do_action", "entry_action", "exit_action") and isinstance(node.get("action_reference"), str) \
            and node["action_reference"] and not node.get("type_name") and not extra_of(node, "declaresAction"):
        # state の `do senseTemperature { out temp; }` は既存の action を参照する（`senseTemperature.temp`）
        return node["action_reference"]
    if node_type == "frame_statement" and not node.get("isConcern") and isinstance(node.get("name"), str) \
            and node["name"]:
        # `frame c;`・`frame c : T;`・`frame p :>> A::b;`（`concern` の無い形）は既存の concern を参照する。
        # `frame concern c;` は宣言（参照実装で確認、2026-10-23）
        return _normalized_text(node, "name") or node["name"]
    if node_type not in _REFERENCING_USAGE_TYPES:
        return None
    if isinstance(node.get("reference"), str) and node["reference"]:
        return _normalized_text(node, "reference")
    name = node.get("name")
    if not isinstance(name, str) or not name:
        return None
    # `exhibit a.b;`・`satisfy a.b by c;` の `.` は正規化で `::` になっている。元の区切りに戻す
    name = _normalized_text(node, "name") or name
    if node_type == "satisfy_requirement_usage" and node.get("declaresRequirement"):
        return None
    if extra_of(node, "referenceForm") or node_type == "require_usage":
        return name  # `verify r;`・`exhibit s;`・`require c;`（キーワード無しの形）は必ず参照
    if node.get("redefines"):
        return None  # `exhibit state s2 ::> s0;` の s2 は自分の名前
    # ほかは参照形かどうかが AST に残る（referenceForm。include・assert は 2026-12-27 から）
    if node_type == "satisfy_requirement_usage":
        return name
    return None


def _supertype_references(node: dict) -> Iterable[str]:
    """宣言が特化・型付け・再定義する先の参照（メンバーを継承する元）。"""
    seen = []
    type_name = node.get("type_name")
    if isinstance(type_name, str) and type_name:
        seen.append(type_name)
    for extra in node.get("type_names") or []:
        if isinstance(extra, str) and extra:
            seen.append(extra)
    inheritance = node.get("inheritance")
    if isinstance(inheritance, dict):
        for base in inheritance.get("bases") or [inheritance.get("base")]:
            if isinstance(base, str) and base:
                seen.append(base)
    for entry in node.get("redefines") or []:
        if isinstance(entry, dict) and isinstance(entry.get("target"), str):
            seen.append(_normalized_text(entry, "target") or entry["target"])
            # `part c :> a, b;` の 2 つ目以降（targets）
            seen.extend(t for t in entry.get("targets") or [] if isinstance(t, str) and t)
    out: List[str] = []
    for ref in seen:
        ref = ref.lstrip("~").strip()
        if ref and ref not in out:
            out.append(ref)
    return out


Reference = Tuple[str, str, dict, bool]  # (参照, 種類の名前, ノード, feature の位置か)


_KERML_CLASSIFIER_KINDS = ("datatype", "class", "struct", "classifier", "behavior", "function", "predicate",
                           "interaction", "assoc", "metaclass")


def _is_definition(scope: Scope) -> bool:
    if scope.library is not None:
        kind = library_index.member_kind(scope.library) or ""
        return "def" in kind.split() or any(k in kind.split() for k in _KERML_CLASSIFIER_KINDS)
    return ((scope.node or {}).get("type") or "").endswith("_def")


def _is_package(scope: Scope) -> bool:
    if scope.library is not None:
        return library_index.is_library_package(scope.library)
    return (scope.node or {}).get("type") == "package"


def kind_matches(scope: Scope, kind: str) -> Optional[bool]:
    """解決できた要素が、参照の位置で求められる種類か（分からなければ None）。

    参照実装は、種類の合わない要素を候補にしない（`part def b :> seatBelt;` で seatBelt が
    usage なら `Couldn't resolve reference to Classifier 'seatBelt'.`）。
    """
    if scope.library is not None and (library_index.member_kind(scope.library) or "alias") == "alias" \
            and not _is_package(scope):
        return None  # ライブラリの入れ子の要素・alias など、種類が分からない
    if kind == "Classifier":
        return _is_definition(scope)
    if kind == "Type":
        return not _is_package(scope)
    if kind == "Feature":
        return not _is_definition(scope) and not _is_package(scope)
    return True


def _waits_for_event(accept_action: dict) -> bool:
    """`accept after 5 [SI::s];`・`accept s : Sig when x > 1;` のように、時間や条件を待つ accept か。"""
    return bool(accept_action.get("trigger") or accept_action.get("after"))


def _names_payload(trigger: object) -> bool:
    """遷移の accept が受け取るものに名前を付けているか（`accept s : Sig`、`accept s when x > 1`）。

    `accept Sig` の Sig は名前ではなく型。
    """
    return isinstance(trigger, dict) and isinstance(trigger.get("reference"), str) \
        and bool(trigger.get("type_name") or trigger.get("trigger_kind") or _spec_names_payload(trigger))


def _spec_names_payload(node: dict) -> bool:
    """`accept x :> f`・`accept x = v`・`accept <s> x` の x は名前。`accept Sig[1]` の Sig は型（2026-12-26）。"""
    spec = node.get("payload_spec")
    return isinstance(spec, dict) and any(spec.get(key) for key in ("redefines", "value", "shortName"))


def _payload_supertypes(type_name: object, spec: object) -> List[str]:
    """accept が受け取るものの型と、部分集合・再定義の先（`accept x : Sig :> f`）。"""
    types = [type_name] if isinstance(type_name, str) else []
    return types + (list(_supertype_references(spec)) if isinstance(spec, dict) else [])


def _payload_type(type_name: object, spec: object) -> Optional[str]:
    """受け取るものの中身を探す先。型が無ければ部分集合の先（`accept x :> f if x.on` の f）。連鎖は確かめない。"""
    first = next(iter(_payload_supertypes(type_name, spec)), None)
    return first if first is not None and _chain_head(first) == first else None


def _received_names(node: dict) -> Dict[str, Optional[str]]:
    """accept が受け取るものの {名前: 型}。遷移の accept なら guard・effect から、state の本体の
    `accept cl : T via p do action { ... cl.itms ... }` なら do の action（AST では accept の子）から見える。
    参照実装では遷移のメンバー（Arrowhead_Framework_Example の AHFNorwayTopics）。"""
    trigger = node.get("trigger")
    if node.get("type") == "accept_action" and isinstance(node.get("message"), str) \
            and (node.get("message_type") or _waits_for_event(node) or _spec_names_payload(node)):
        return {node["message"]: _payload_type(node.get("message_type"), node.get("payload_spec"))}
    if _names_payload(trigger):
        return {trigger["reference"]: _payload_type(trigger.get("type_name"), trigger.get("payload_spec"))}  # `accept sig : Sig if sig.on` の sig
    return {}


def _signal_paths(node: dict) -> List[Tuple[str, dict]]:
    """accept のポートと、send の送るもの・`via`・`to` の (キー, そのキーを持ち指摘を付けるノード)。

    entry・do・exit・遷移の effect に直接書いた send の送るものは式なので、式の検査に任せる。
    """
    node_type = node.get("type")
    if node_type == "accept_action":
        return [("port", node)]
    if node_type == "send_action":
        return [("payload", node), ("via", node), ("receiver", node), ("target", node)]
    out: List[Tuple[str, dict]] = []
    if node_type == "transition" and isinstance(node.get("trigger"), dict):
        out.append(("via", node["trigger"]))
    if isinstance(node.get("send"), dict):
        out += [("via", node["send"]), ("to", node["send"])]
    return out


def references_of(node: dict) -> List[Reference]:
    """宣言ノードが持つ、名前空間で解決する参照（型付け・特化・再定義・alias）。"""
    refs: List[Reference] = []
    node_type = node.get("type") or ""
    is_def = node_type.endswith("_def")
    type_name = node.get("type_name")
    if isinstance(type_name, str) and type_name and not is_def:
        refs.append((type_name, "Type", node, False))
    for extra in node.get("type_names") or []:
        if isinstance(extra, str) and extra and extra != type_name:
            refs.append((extra, "Type", node, False))
    inheritance = node.get("inheritance")
    if isinstance(inheritance, dict):
        for base in inheritance.get("bases") or [inheritance.get("base")]:
            if isinstance(base, str) and base:
                refs.append((base, "Classifier" if is_def else "Feature", node, not is_def))
    for entry in node.get("redefines") or []:
        if isinstance(entry, dict) and isinstance(entry.get("target"), str) and entry["target"]:
            refs.append((_normalized_text(entry, "target") or entry["target"], "Feature", node, True))
            refs.extend((target, "Feature", node, True) for target in (entry.get("targets") or [])[1:]
                        if isinstance(target, str) and target)
    if node_type == "value_binding" and isinstance(node.get("target"), str) and node["target"]:
        refs.append((node["target"], "Feature", node, True))  # `:>> x = v;`
    referenced = _referenced_feature(node)
    if referenced and (node_type in ("satisfy_requirement_usage", "require_usage", "frame_statement", "entry_action", "do_action", "exit_action", "render_stmt")
                       or node.get("reference") or extra_of(node, "referenceForm") or is_effect(node)
                       or node.get("variability") == "variant"):
        refs.append((referenced, "Feature", node, True))
    for metadata in node.get("prefixMetadata") or []:
        if isinstance(metadata, str) and metadata:
            refs.append((metadata, "Type", node, False))  # `#refinement dependency ...` の refinement
    if node_type in ("requirement_usage", "concern_usage") and isinstance(node.get("reference"), str) and node["reference"]:
        refs.append((_normalized_text(node, "reference") or node["reference"], "Feature", node, True))  # `requirement c references f;`
    if node_type == "connection_end_member" and isinstance(node.get("crosses"), str):
        refs.append((node["crosses"], "Feature", node, True))  # `end a : T crosses b.x;`
    if node_type == "metadata_usage" and not node.get("type_name") and isinstance(node.get("name"), str):
        refs.append((node["name"], "Type", node, False))  # `@Rationale { ... }` の Rationale
    if node_type == "dependency":
        # `dependency a to Pkg::'SHN-N003';` の両端（参照実装は未解決を Element で報告する。3 つ目の
        # held-out の murillosva、2026-11-05）。`.` で書いた端は feature の連鎖なので確かめない
        for key in ("clients", "suppliers"):
            sources = node.get(f"{key}_source") or []
            for index, target in enumerate(node.get(key) or []):
                source = sources[index] if index < len(sources) else target
                if isinstance(target, str) and target and "." not in source:
                    refs.append((target, "Element", node, False))
    for target in node.get("about") or []:
        if isinstance(target, str) and target:
            refs.append((target, "Element", node, False))
    if node_type == "transition":
        for key in ("source", "target"):
            if isinstance(node.get(key), str) and node[key]:
                refs.append((node[key], "Element", node, True))
        trigger = node.get("trigger")
        if isinstance(trigger, dict) and not trigger.get("trigger_kind") and not trigger.get("type_name") \
                and not _spec_names_payload(trigger):
            # `accept TaskAssigned` の型（after / when / at は型を持たない。`accept s : Sig` の Sig は
            # trigger のノードの type_name として確かめる）
            accepted = trigger.get("reference")
            if isinstance(accepted, str) and accepted and _chain_head(accepted) == accepted:
                refs.append((accepted, "Type", trigger, False))
    if node_type == "accept_action":
        # `action r accept Sig via p;` の Sig、`accept s : Sig via p` の Sig（受け取るものの型）。
        # 時間や条件を待つ `accept s after 5 [SI::s];` の s は型ではなく名前
        named = _waits_for_event(node) or _spec_names_payload(node)
        accepted = node.get("message_type") or (None if named else node.get("message"))
        if isinstance(accepted, str) and accepted and _chain_head(accepted) == accepted:
            refs.append((accepted, "Type", node, False))
    if node_type == "flow_usage" and isinstance(node.get("item_type"), str) and node["item_type"]:
        refs.append((node["item_type"], "Type", node, False))  # `flow f of Msg from ... to ...` の Msg
    if node_type == "alias" and isinstance(node.get("target"), str):
        refs.append((node["target"], "Element", node, False))
    return refs


def _expression_chain_kind(reference: str) -> str:
    """式の中の連鎖の先が無いときの、参照実装のメッセージの種類の語（2026-10-23 に確認）。

    `a.bx`（2 つ）は `Element`、3 つ以上（`a.b.nx`、`a.bx.c.m`）は `Feature`。値の式でも制約の式でも同じ。
    """
    return "Element" if len(_chain_tail(reference)) == 1 else "Feature"


def _chain_tail(reference: str) -> List[str]:
    """`a.b.c` → ['b', 'c']。"""
    head = _chain_head(reference)
    rest = reference[len(head) + 1:] if len(reference) > len(head) else ""
    parts: List[str] = []
    while rest:
        part = _chain_head(rest)
        parts.append(_unquote(part))
        rest = rest[len(part) + 1:]
    return parts


# 式の中で name_ref になるが名前ではないもの
_EXPRESSION_KEYWORDS = frozenset({"null", "true", "false"})
# 式の木で呼び出しの形になる演算子（`(a and b) xor (c and d)` は function_call の xor になる）
_OPERATOR_NAMES = frozenset({"xor", "and", "or", "not", "implies", "if", "as", "meta", "hastype", "istype", "all"})


_IDENTIFIER_END = re.compile(r"[A-Za-z_]\w*$")
_IDENTIFIER_START = re.compile(r"[A-Za-z_]")


def _declared_names(tree) -> frozenset:
    """式の木の中で宣言されている名前（ラムダの本体の feature など）。"""
    names = set()

    def walk(node):
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            if node.get("type") not in _REFERENCE_TYPES and node.get("type") != "name_ref" \
                    and isinstance(node.get("name"), str):
                names.add(node["name"])
            for value in node.values():
                if isinstance(value, (dict, list)):
                    walk(value)

    walk(tree)
    return frozenset(names)


def _chain_head(reference: str) -> str:
    """`a.b.c` → `a`、`A::B.c` → `A::B`（引用符の中の . は区切らない）。

    AST は引用符を外した名前を持つことがある（`DroneSpecification::'1.1'` →
    `DroneSpecification::1.1`）。そこで . の前後が識別子のときだけ連鎖の区切りとみなす。
    """
    quoted = False
    for i, ch in enumerate(reference):
        if ch == "'":
            quoted = not quoted
        elif (ch == "." and not quoted and _IDENTIFIER_END.search(reference[:i])
              and _IDENTIFIER_START.match(reference[i + 1:])):
            return reference[:i]
    return reference


def _path_segments(text: str) -> List[Tuple[Optional[str], str]]:
    """`A::b.c` → [(None, 'A'), ('::', 'b'), ('.', 'c')]（引用符の中の区切りは区切らない）。"""
    out: List[Tuple[Optional[str], str]] = []
    buf: List[str] = []
    sep: Optional[str] = None
    quoted = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "'":
            quoted = not quoted
            buf.append(ch)
        elif not quoted and (text.startswith("::", i) or ch == "."):
            out.append((sep, _unquote("".join(buf))))
            sep = "::" if ch == ":" else "."
            buf = []
            i += 2 if ch == ":" else 1
            continue
        else:
            buf.append(ch)
        i += 1
    out.append((sep, _unquote("".join(buf))))
    return [(s, n) for s, n in out if n]


def path_head(text: str) -> List[Tuple[Optional[str], str]]:
    """連鎖の先頭: `A::b.c` → [(None, 'A'), ('::', 'b')]。"""
    return list(itertools.takewhile(lambda segment: segment[0] != ".", _path_segments(text)))


def _segments_text(segments) -> Optional[str]:
    """connector_end の segments（[[名前, 直前の区切り], ...]）を元の書き方の文字列に戻す。"""
    parts = []
    for item in segments or []:
        if not isinstance(item, (list, tuple)) or len(item) != 2 or not isinstance(item[0], str):
            return None
        name = item[0] if re.fullmatch(r"[A-Za-z_]\w*", item[0]) else f"'{item[0]}'"
        parts.append((item[1] or "") + name)
    return "".join(parts) or None


def _normalized_text(node: dict, key: str) -> Optional[str]:
    """`::` に正規化された端の文字列から、元の区切りを取り戻す（`<key>_source` が無ければ元は `.`）。"""
    source = extra_of(node, f"{key}_source")
    if isinstance(source, str) and source:
        return source
    value = node.get(key)
    return value.replace("::", ".") if isinstance(value, str) and value else None


def _end_paths(node: dict, named_ends: bool = True) -> List[str]:
    """接続・束縛・flow・allocate・succession・message・satisfy の by の端（元の書き方の文字列）。

    named_ends=False は、端の名前の付いた端（`connect x ::> a.p to ...`）を除く。
    """
    return [text for text, _end in _end_entries(node, named_ends)]


def _end_entries(node: dict, named_ends: bool = True) -> List[Tuple[str, Optional[dict]]]:
    """_end_paths の端と、その端のノード（行を持つ `x ::> a.p` の端だけ。ほかは None）。"""
    out: List[Tuple[str, Optional[dict]]] = []
    end_nodes: Dict[int, dict] = {}

    def connector_end(end):
        if not isinstance(end, dict):
            return
        if "reference_subsetting" in end:
            text = _normalized_text(end["reference_subsetting"], "referenced_feature")
            if text:
                # 元の書き方は端の名前と演算子を含む（`x ::> a.nosuch` → `x::>a.nosuch`）
                stripped = _END_NAME_PREFIX.sub("", text)
                if stripped != text and not named_ends:
                    return
                text = stripped
                if extra_of(end["reference_subsetting"], "line") is not None:
                    end_nodes[len(out)] = end["reference_subsetting"]
        elif end.get("segments"):
            text = _segments_text(end["segments"])
        else:
            text = end.get("reference") if isinstance(end.get("reference"), str) else None
        if text:
            out.append((text, None))

    node_type = node.get("type")
    if node_type in _SUCCESSION_STATEMENTS:
        name = node.get("name")
        if node_type in ("guarded_then_stmt", "else_stmt"):
            name = _normalized_text(node, "name")
        return [(text, None) for text in (name, node.get("thenTarget")) if isinstance(text, str) and text]
    if node_type in ("flow_from_stmt", "flow_short_stmt"):  # action の中の `flow from a.x to b.y;`（区切りはそのまま）
        return [(node[key], None) for key in ("from_port", "to_port") if isinstance(node.get(key), str) and node[key]]
    if node_type in ("flow_usage", "message_usage"):
        for key in ("from_end", "to_end"):
            text = _normalized_text(node, key)
            if text:
                line = extra_of(node, f"{key}_line")
                if line is not None:
                    # 端の行を持つ、指摘の置き場所（flow の先頭と端が違う行のとき、参照実装は端の行に出す）
                    end_nodes[len(out)] = _with_extra({"type": "flow_end", "end": text}, {"line": line})
                out.append((text, None))
        return [(text, end_nodes.get(i)) for i, (text, _none) in enumerate(out)]
    if node_type == "succession_usage" and node.get("isFlow"):  # `succession flow a.x to b.y;`
        return [(text, None) for text in (_normalized_text(node, "fromEnd"), _normalized_text(node, "toEnd")) if text]
    if node_type in ("satisfy_requirement_usage", "verify_requirement_usage"):
        text = _normalized_text(node, "by")
        return [(text, None)] if text else []
    for key in ("from_end", "to_end", "firstEnd", "thenEnd", "leftEnd", "rightEnd"):
        connector_end(node.get(key))
    for end in node.get("ends") or []:
        connector_end(end)
    for key in ("interface_part", "connector_part"):
        part = node.get(key)
        if isinstance(part, dict):
            connector_end(part.get("from_end"))
            connector_end(part.get("to_end"))
    return [(text, end_nodes.get(i)) for i, (text, _none) in enumerate(out)]


_END_NAME_PREFIX = re.compile(r"^\s*(?P<name>[A-Za-z_]\w*|'(?:[^'\\]|\\.)*')\s*(?:::>|references)\s*")


def _named_ends(node: dict) -> List[Tuple[str, str]]:
    """接続の端の名前と、その端が部分集合にする feature（`connect x ::> a.p to y ::> b.q` → (x, a.p), (y, b.q)）。"""
    out: List[Tuple[str, str]] = []
    for key in ("interface_part", "connector_part"):
        part = node.get(key)
        if not isinstance(part, dict):
            continue
        for side in ("from_end", "to_end"):
            end = part.get(side)
            subsetting = end.get("reference_subsetting") if isinstance(end, dict) else None
            text = _normalized_text(subsetting, "referenced_feature") if isinstance(subsetting, dict) else None
            match = _END_NAME_PREFIX.match(text) if text else None
            if match and text[match.end():]:
                out.append((_unquote(match.group("name")), text[match.end():]))
    for end in node.get("ends") or []:
        # n 項の接続（`connect (x ::> a.p, y ::> b.q)`。held-out の Arrowhead_Framework_Example）
        if isinstance(end, dict) and isinstance(end.get("declared_name"), str) and end["declared_name"]:
            path = _segments_text(end.get("segments")) or end.get("reference")
            if isinstance(path, str) and path:
                out.append((_unquote(end["declared_name"]), path))
    return out

# `then b;`・`if g then b;`・`else b;` の参照先（端と同じ）と、`first a;` の参照先
_SUCCESSION_STATEMENTS = frozenset({"then_stmt", "guarded_then_stmt", "else_stmt", "first_stmt"})
# 持ち主がパッケージのとき、両端の共通の型の中にあるとみなされる接続（bind・flow・succession・message は違う）
_CONTEXT_FREE_CONNECTORS = frozenset({"connection_usage", "connect_usage", "interface_usage", "allocation_usage"})
# 端が、外側の usage の feature も指せる（ほかの接続の端は、接続を持つ要素の feature だけ）
_ENDS_SEE_OUTER_USAGES = frozenset({"message_usage", "satisfy_requirement_usage", "verify_requirement_usage"})


def inaccessible_features(ast: dict, external_names: Optional[Iterable[str]] = None,
                          other_asts: Sequence[dict] = ()) -> List[Tuple[dict, str, str]]:
    """参照実装の `Must be an accessible feature (use dot notation for nesting)`（"accessible"）と、
    `Must be a valid feature`（"valid"）に当たる参照。"nested" は "accessible" のうち、`usage::feature` と書いたもの
    （`.` に変えれば直る）。

    規則は 1 つ（参照実装の Feature::canAccess。Pilot 0.63.1 で約 250 のモデルを 1 件ずつ確かめた、2026-12-27）:
    参照する宣言の持ち主が、参照先の feature の持ち主（またはその特化）でなければならない。持ち主が usage なら、
    それを囲む要素へ、定義に当たるまでたどってよい。名前の見つけ方（単純名・`A::b`・import・alias）にはよらない。
    パッケージの直下の feature は、どこからでも指せる。連鎖（`a.b.c`）は先頭だけを見る。

    - 対象: 特化・再定義・参照の先、名前だけの参照（`perform x;` など）、式の中の名前、accept・send の先。
    - 接続の端（connect・bind・flow・allocate・interface・succession・遷移の先）は、接続の持ち主だけを見て、
      外側へたどらない（message と、satisfy の by はたどる）。
    - パッケージの直下の connect・allocate・interface は、両端に共通の型があればその中にあるとみなされる
      （`allocate Car::tank to Car::engine;` は通り、`bind` では通らない）。
    - accept・send・値の式の名前（連鎖なら先頭）が、定義かパッケージ（`send Sig via p;`・`attribute a = Sig;`）は
      "valid"。`x istype Sig`・`Sig meta ...`・`Sig.metadata` の Sig は通る（2026-12-26）。

    戻り値: (ノード, 問題の参照, 種類)。解決できない参照は扱わない（unresolved_references が出す）。
    """
    resolver = ScopeResolver(ast, external_names, other_asts)
    out: List[Tuple[dict, str, str]] = []
    checked_ends: Set[int] = set()  # 接続の本体の `end a ::> x;`（接続の端として確かめた）

    def is_type(scope: Scope) -> bool:
        return scope.library is None and not _is_package(scope) and (scope.node or {}).get("type") != "root"

    def head_of(text: str) -> List[str]:
        """連鎖の先頭（`A::b.c` の A・b）。`.` を含む名前（`port 'a.b'`）は、要素の表に名前が入らないので扱わない。"""
        head = [name for _sep, name in path_head(text)]
        return [] if any("." in name for name in head) else head

    def conforms(scope: Scope, holder: Scope, seen: Set[int]) -> bool:
        """scope が holder 自身か、その特化か。継承元が分からないときも True（指摘しない）。"""
        if scope is holder or any(base is not scope.parent for base in scope.super_scopes):
            return True
        if id(scope) in seen or scope.library is not None:
            return False
        seen.add(id(scope))
        if any(conforms(base, holder, seen) for base in scope.super_scopes):
            return True  # variant は variation の一種
        for reference in scope.supertypes:
            if reference == _OPAQUE_SUPERTYPE:
                return True
            status, found = resolver.resolve(reference, scope.parent or resolver.root, exclude=scope)
            if status == UNKNOWN or any(conforms(resolver._dealias(f), holder, seen) for f in found):
                return True
        if scope.supertypes:
            return False
        status, found = resolver._value_results(scope)  # `part k = f { ... }` は f の型を引き継ぐ
        return status == UNKNOWN or any(conforms(resolver._dealias(f), holder, seen) for f in found)

    def accessible(context: Optional[Scope], holder: Scope, outward: bool = True) -> bool:
        """context の中の宣言から、holder の feature を指せるか。outward は、外側の usage へたどるか。"""
        while context is not None and is_type(context):
            if conforms(context, holder, set()):
                return True
            if not outward or _is_definition(context) or (context.node or {}).get("type") == "metadata_usage":
                return False  # メタデータの値から指せるのは、メタデータの型の feature とパッケージの直下の feature だけ
            context = context.parent
        return False

    def target_of(text: str, context: Scope, exclude: Optional[Scope] = None,
                  redefining: Optional[dict] = None) -> Optional[Scope]:
        """参照の先頭の要素。1 つに決まらなければ None。"""
        head = head_of(text)
        if not head or head[0] in _FLOW_CONTEXT_NAMES:
            return None
        reference = "::".join(name if name == "$" else f"'{name}'" for name in head)
        status, found = resolver.resolve_redefined(reference, context, redefining, exclude) if redefining is not None \
            else resolver.resolve(reference, context, feature=True, exclude=exclude)
        target = resolver._dealias(found[0]) if status == FOUND and len(found) == 1 else None
        if target is not None and len(head) > 1:
            # `b::x` の b が本体で `:>> x = 1;` と書いていれば、その x は b のもの（定義の x ではない）
            qualifier = target_of(reference.rsplit("::", 1)[0], context, exclude)
            for child in (qualifier.node or {}).get("children") or [] if is_usage(qualifier) else []:
                if isinstance(child, dict) and child.get("type") == "value_binding" and child.get("kind") == "redefines" \
                        and isinstance(child.get("target"), str) and split_qualified(child["target"])[-1:] == head[-1:]:
                    return Scope(node=child, name=head[-1], parent=qualifier)
        return target

    def holder_of(target: Optional[Scope]) -> Optional[Scope]:
        """参照先の feature の持ち主。どこからでも指せる（パッケージの直下など）か、分からなければ None。"""
        if target is None or target.library is not None or _is_package(target) or _is_definition(target) \
                or (target.node or {}).get("type") in ("root", "enum_literal"):
            return None
        holder = target.parent
        # variation の中の variant は、variation の名前でたどれる
        return None if holder is None or not is_type(holder) or (holder.node or {}).get("variability") else holder

    def is_usage(target: Optional[Scope]) -> bool:
        return target is not None and is_type(target) and not _is_definition(target)

    def report(node: dict, text: str, context: Scope) -> None:
        """`f::a` の f が、その場所から指せる usage なら "nested"（`f.a` と書けば直る）。"""
        head = ["$" if name == "$" else f"'{name}'" for name in head_of(text)]
        qualifier = target_of("::".join(head[:-1]), context) if len(head) > 1 else None
        holder = holder_of(qualifier)
        nested = is_usage(qualifier) and (holder is None or accessible(context, holder)) \
            and not (len(head) > 2 and is_usage(target_of("::".join(head[:-2]), context)))
        out.append((node, text, "nested" if nested else "accessible"))

    def check(node: dict, text: Optional[str], context: Scope, exclude: Optional[Scope] = None,
              redefining: Optional[dict] = None) -> None:
        holder = holder_of(target_of(text, context, exclude, redefining)) if text else None
        if holder is not None and not accessible(context, holder):
            report(node, text, context)

    def check_value(node: dict, text: str, context: Scope) -> None:
        """accept・send・値の式の参照の先頭が、feature でないか（"valid"）、届かない型の feature か（"accessible"）。"""
        text = _chain_head(text)
        target = target_of(text, context)
        if target is not None and (_is_package(target) or _is_definition(target)):
            out.append((node, "::".join(head_of(text)), "valid"))
        else:
            check(node, text, context)

    def common_context(holders: List[Scope]) -> Optional[Scope]:
        """接続のすべての端に共通の型。"""
        def around(scope: Optional[Scope]) -> Iterable[Scope]:
            while scope is not None and is_type(scope):
                yield scope
                if _is_definition(scope):
                    return
                scope = scope.parent
        for candidate in (scope for holder in holders for scope in around(holder)):
            if all(conforms(candidate, holder, set()) or any(scope is candidate for scope in around(holder))
                   for holder in holders):
                return candidate
        return None

    def is_misplaced_source(owner: Scope, holder: Scope) -> bool:
        """`first a;`・`transition first a then b;` の a が誤りか。外側の usage の feature のときだけ誤りになる。"""
        return not accessible(owner, holder, outward=False) and accessible(owner, holder)

    def check_ends(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        # interface_part / connector_part の端は、それを持つ interface / allocation（の所有者の文脈）で扱う
        if node.get("type") in ("binary_interface_part", "binary_connector_part") or node.get("variability") == "variant":
            return  # variant の接続（`variation part v { variant connect f to g; }`）は確かめない（参照実装と同じ）
        texts = _end_paths(node)
        if node.get("type") in _FLOW_NODES or node.get("isFlow"):
            texts = [text for text in texts if _chain_head(text) != text or "::" in text]  # `flow x to y;` は flow の規則が指摘する
        ends = [(text, target_of(text, owner, element)) for text in texts]
        if node.get("type") in _CONTEXT_FREE_CONNECTORS:
            # 本体の中の `end a ::> x;` も端
            for child in node.get("children") or []:
                if isinstance(child, dict) and child.get("type") == "connection_end_member":
                    ends += [(text, target_of(text, element or owner)) for kind, text in specialization_targets(child)
                             if kind == "references"]
                    checked_ends.add(id(child))
        holders = [holder_of(target) for _text, target in ends]
        context: Optional[Scope] = owner
        if not is_type(owner) and node.get("type") in _CONTEXT_FREE_CONNECTORS:
            if any(target is None for _text, target in ends):
                return
            context = common_context([h for h in holders if h is not None]) if None not in holders else None
        outward = node.get("type") in _ENDS_SEE_OUTER_USAGES
        for index, ((text, target), holder) in enumerate(zip(ends, holders)):
            if node.get("type") == "satisfy_requirement_usage" and target is not None \
                    and (_is_package(target) or _is_definition(target)):
                out.append((node, "::".join(head_of(text)), "valid"))  # `satisfy r by 定義;`（by の先は式）
                continue
            if holder is None or accessible(context, holder, outward):
                continue
            if node.get("type") != "first_stmt" or index > 0 or (len(ends) > 1 and is_misplaced_source(owner, holder)):
                report(node, text, owner)  # 続きの無い `first a;` だけでは誤りにならない

    def check_continued_source(node, following, owner: Scope) -> None:
        """`first a; then b;`・`first a; if g then b;` の a。`first a then b;` の a と同じ。"""
        if not isinstance(node, dict) or node.get("type") != "first_stmt" or node.get("thenTarget") \
                or not isinstance(following, dict) \
                or not (following.get("type") in _SUCCESSION_STATEMENTS - {"first_stmt"} or following.get("isThen")):
            return
        for text in _end_paths(node):
            holder = holder_of(target_of(text, owner))
            if holder is not None and is_misplaced_source(owner, holder):
                report(node, text, owner)

    def visit(node, owner: Scope, received: frozenset = frozenset()):
        if isinstance(node, list):
            for index, item in enumerate(node):
                visit(item, owner, received)
                check_continued_source(item, node[index + 1] if index + 1 < len(node) else None, owner)
            return
        if not isinstance(node, dict):
            return
        element = resolver.element_of.get(id(node))
        node_type = node.get("type")
        if node_type == "name_ref" and isinstance(node.get("reference"), str):
            # reference は区切りがすべて `::` なので、`A::b.c` の `.` は segments から
            written = _segments_text(node.get("segments")) or node["reference"]
            head = _path_segments(_chain_head(written))
            if head and head[0][1] not in _EXPRESSION_KEYWORDS | received:
                check_value(node, written, owner)
        for key, at in _signal_paths(node):
            text = _normalized_text(at, key) or ""
            segments = _path_segments(text)
            if segments and segments[0][1] not in _SEND_MEMBERS | received:
                check_value(at, text, element or owner)
        check_ends(node, owner, element)
        for kind, target in specialization_targets(node):
            if not (id(node) in checked_ends and kind == "references"):
                check(node, target, owner, element, node if kind == "redefines" else None)
        # 名前だけの参照（`perform x;`・`event A::b;`・`satisfy r;`・`render r;`・遷移の `do x` など）
        check(node, referenced_usage(node), owner, element)
        if node_type == "transition":
            source = _normalized_text(node, "source")
            holder = holder_of(target_of(source, owner)) if source else None
            if holder is not None and is_misplaced_source(owner, holder):
                report(node, source, owner)
            holder = holder_of(target_of(_normalized_text(node, "target") or "", owner))
            if holder is not None and not accessible(owner, holder, outward=False):
                report(node, _normalized_text(node, "target"), owner)
        inner = element or owner
        received = received | _received_names(node).keys()  # 遷移のメンバーなので、外側の同名の feature ではない
        # `Sig meta SysML::Usage`・`Sig.metadata` の Sig は、値ではなく要素そのものを指す
        # `x meta M`・`x.metadata`・`x @@ M` の `x` は値でなく要素そのものを指す
        element_reference = node.get("base") if node_type in ("meta_expr", "metadata_access") \
            or node.get("op") == "@@" else None
        for key, value in node.items():
            if key != "type" and isinstance(value, (dict, list)) \
                    and not (value is element_reference and value.get("type") == "name_ref"):
                visit(value, inner, received)

    visit(ast, resolver.root)
    return out


# 端の先頭に来うる文脈の名前（`this.x`）。どこを指すかを確かめない
_FLOW_CONTEXT_NAMES = frozenset({"this", "that", "self"})
_FLOW_NODES = frozenset({"flow_usage", "flow_from_stmt", "flow_short_stmt"})
# send の中から見える、ライブラリの SendAction の引数（`action s send payload via p;`）
_SEND_MEMBERS = frozenset({"payload", "sender", "receiver"})


# --- 段階 C: 解決結果を使う種類の判定 ---------------------------------------------------
#
# 参照実装の SysMLValidator.checkAllTypes / checkOneType を写す。usage の「すべての型」
# （明示の型付けと、部分集合・再定義の先から継承した型）が、usage の種類ごとに決まった
# メタクラスのインスタンスであること。解決できない型は代理（proxy）として残り、どの
# メタクラスにも当たらないので、型が未解決なら種類のエラーも連鎖して出る（実測どおり）。

# 定義の種類 → その定義が当たるメタクラス（参照実装の型階層のうち、判定に使うもの）。
# KerML の階層: Behavior は Class、Function は Behavior、Predicate は Function。
# action def は Behavior、calc def は Function、constraint def・requirement def は Predicate。
_CLASS = frozenset({"Classifier", "Class"})
_BEHAVIOR = _CLASS | {"Behavior", "ActionDef"}
_FUNCTION = _BEHAVIOR | {"Function", "CalcDef"}
_PREDICATE = _FUNCTION | {"Predicate", "ConstraintDef"}
_PART = _CLASS | {"Structure", "ItemDef", "PartDef"}
_CONNECTION = _PART | {"Association", "ConnectionDef"}
_CASE = _FUNCTION | {"CaseDef"}
_DEF_CLASSES: Dict[str, frozenset] = {
    "attribute_def": frozenset({"Classifier", "DataType"}),
    "enum_def": frozenset({"Classifier", "DataType", "Enumeration"}),
    "occurrence_def": _CLASS,
    "individual_def": _CLASS | {"IndividualDef"},
    "item_def": _CLASS | {"Structure", "ItemDef"},
    "part_def": _PART,
    "port_def": _CLASS | {"Structure", "PortDef"},
    "metadata_def": _CLASS | {"Structure", "ItemDef", "Metaclass"},
    "connection_def": _CONNECTION,
    "interface_def": _CONNECTION | {"InterfaceDef"},
    "allocation_def": _CONNECTION | {"AllocationDef"},
    "flow_def": _BEHAVIOR | {"Association", "Interaction"},
    "action_def": _BEHAVIOR,
    "activity_def": _BEHAVIOR,
    "state_def": _BEHAVIOR | {"StateDef"},
    "calculation_def": _FUNCTION,
    "constraint_def": _PREDICATE,
    "requirement_def": _PREDICATE | {"RequirementDef"},
    "concern_def": _PREDICATE | {"RequirementDef"},
    "viewpoint_def": _PREDICATE | {"RequirementDef", "ViewpointDef"},
    "case_def": _CASE,
    "analysis_case_def": _CASE | {"AnalysisCaseDef"},
    "verification_case_def": _CASE | {"VerificationCaseDef"},
    "use_case_def": _CASE | {"UseCaseDef"},
    "view_def": _PART | {"ViewDef"},
    "rendering_def": _PART | {"RenderingDef"},
}

# 標準ライブラリの宣言の種類（索引の `attribute def` など）→ 上の定義の種類。KerML の
# 宣言は分かるものだけ（datatype・struct・metaclass）。それ以外（function・behavior・
# assoc・alias など）は種類が分からないので判定しない
_LIBRARY_DEF_KINDS = {
    "attribute": "attribute_def", "enum": "enum_def", "occurrence": "occurrence_def", "item": "item_def",
    "part": "part_def", "port": "port_def", "metadata": "metadata_def", "connection": "connection_def",
    "interface": "interface_def", "allocation": "allocation_def", "flow": "flow_def", "action": "action_def",
    "state": "state_def", "calc": "calculation_def", "constraint": "constraint_def",
    "requirement": "requirement_def", "concern": "concern_def", "case": "case_def",
    "analysis": "analysis_case_def", "verification": "verification_case_def", "use": "use_case_def",
    "view": "view_def", "viewpoint": "viewpoint_def", "rendering": "rendering_def",
}
# KerML の宣言（索引の種類の最後の語）→ メタクラス
_LIBRARY_KERML_CLASSES: Dict[str, frozenset] = {
    "datatype": _DEF_CLASSES["attribute_def"],
    "classifier": frozenset({"Classifier"}),
    "class": _CLASS,
    "struct": _CLASS | {"Structure"},
    "behavior": _CLASS | {"Behavior"},
    "function": _CLASS | {"Behavior", "Function"},
    "predicate": _CLASS | {"Behavior", "Function", "Predicate"},
    "interaction": _CLASS | {"Behavior", "Association", "Interaction"},
    "assoc": frozenset({"Classifier", "Association"}),
    "metaclass": _CLASS | {"Structure", "Metaclass"},
}
_LIBRARY_USAGE_WORDS = frozenset({
    "attribute", "part", "item", "port", "action", "occurrence", "calc", "constraint", "requirement",
    "connection", "interface", "allocation", "flow", "state", "view", "rendering", "feature", "step", "expr",
})

# ライブラリの既定の型（種類ごとの宣言が暗黙に持つ型）→ その特化の先（Pilot 0.63.1 で確認、2026-12-27）
_DEFAULT_TYPE_PARENTS: Dict[str, Tuple[str, ...]] = {
    "Anything": (), "DataValue": ("Anything",), "Occurrence": ("Anything",),
    "Item": ("Occurrence",), "Part": ("Item",), "Port": ("Occurrence",), "Metaobject": ("Occurrence",),
    "View": ("Part",), "Rendering": ("Part",),
    "Connection": ("Part",), "Interface": ("Connection",), "Allocation": ("Connection",),
    "Performance": ("Occurrence",), "Action": ("Performance",), "StateAction": ("Action",),
    "Message": ("Action",), "Calculation": ("Action",),
    "ConstraintCheck": ("Performance",), "RequirementCheck": ("ConstraintCheck",),
    "ConcernCheck": ("RequirementCheck",), "ViewpointCheck": ("RequirementCheck",),
    "Case": ("Calculation",), "AnalysisCase": ("Case",), "VerificationCase": ("Case",), "UseCase": ("Case",),
}
# 定義の種類 → 暗黙に特化する既定の型
_DEFAULT_OF_DEF: Dict[str, str] = {
    "attribute_def": "DataValue", "enum_def": "DataValue", "occurrence_def": "Occurrence",
    "individual_def": "Occurrence", "item_def": "Item", "part_def": "Part", "port_def": "Port",
    "metadata_def": "Metaobject", "connection_def": "Connection", "interface_def": "Interface",
    "allocation_def": "Allocation", "flow_def": "Message", "action_def": "Action", "activity_def": "Action",
    "state_def": "StateAction", "calculation_def": "Calculation", "constraint_def": "ConstraintCheck",
    "requirement_def": "RequirementCheck", "concern_def": "ConcernCheck", "viewpoint_def": "ViewpointCheck",
    "case_def": "Case", "analysis_case_def": "AnalysisCase", "verification_case_def": "VerificationCase",
    "use_case_def": "UseCase", "view_def": "View", "rendering_def": "Rendering",
}
_DEFAULT_TYPE_CLASSES: Dict[str, frozenset] = {
    "Anything": frozenset({"Classifier"}), "Performance": _CLASS | {"Behavior"}, "Occurrence": _CLASS,
    **{default: _DEF_CLASSES[definition] for definition, default in _DEFAULT_OF_DEF.items()
       if definition not in ("enum_def", "individual_def", "occurrence_def")},
}
_LIBRARY_DEFAULT_TYPES: Dict[str, str] = {
    "Base::Anything": "Anything", "Base::DataValue": "DataValue", "Occurrences::Occurrence": "Occurrence",
    "Items::Item": "Item", "Parts::Part": "Part", "Ports::Port": "Port", "Metaobjects::Metaobject": "Metaobject",
    "Views::View": "View", "Views::Rendering": "Rendering", "Connections::Connection": "Connection",
    "Interfaces::Interface": "Interface", "Allocations::Allocation": "Allocation",
    "Performances::Performance": "Performance", "Actions::Action": "Action", "States::StateAction": "StateAction",
    "Flows::Message": "Message", "Calculations::Calculation": "Calculation",
    "Constraints::ConstraintCheck": "ConstraintCheck", "Requirements::RequirementCheck": "RequirementCheck",
    "Requirements::ConcernCheck": "ConcernCheck", "Views::ViewpointCheck": "ViewpointCheck", "Cases::Case": "Case",
    "AnalysisCases::AnalysisCase": "AnalysisCase", "VerificationCases::VerificationCase": "VerificationCase",
    "UseCases::UseCase": "UseCase",
}
# KerML の宣言（ライブラリ）が暗黙に特化する既定の型
_LIBRARY_KERML_DEFAULTS = {
    "datatype": "DataValue", "class": "Occurrence", "struct": "Occurrence", "assoc": "Anything",
    "behavior": "Performance", "function": "Performance", "predicate": "Performance", "interaction": "Performance",
    "metaclass": "Metaobject", "classifier": "Anything",
}
# usage の種類 → 既定の型
_DEFAULT_OF_USAGE: Dict[str, str] = {
    "attribute_usage": "DataValue", "enum_usage": "DataValue", "part_instance": "Part", "item_usage": "Item",
    "occurrence_usage": "Occurrence", "portion_usage": "Occurrence", "event_occurrence_usage": "Occurrence",
    "individual_usage": "Occurrence", "port_usage": "Port", "connection_usage": "Connection",
    "interface_usage": "Interface", "allocation_usage": "Allocation", "flow_usage": "Message",
    "message_usage": "Message", "action_usage": "Action", "perform_action": "Action", "accept_action": "Action",
    "send_action": "Action", "fork_node": "Action", "join_node": "Action", "merge_node": "Action",
    "decide_node": "Action", "do_action": "Action", "entry_action": "Action", "exit_action": "Action",
    "state_usage": "StateAction", "exhibit_state_usage": "StateAction", "calculation_usage": "Calculation",
    "constraint_usage": "ConstraintCheck", "assert_constraint_usage": "ConstraintCheck",
    "requirement_usage": "RequirementCheck", "satisfy_requirement_usage": "RequirementCheck",
    "verify_requirement_usage": "RequirementCheck", "objective_usage": "RequirementCheck",
    "concern_usage": "ConcernCheck", "frame_statement": "ConcernCheck", "viewpoint_usage": "ViewpointCheck",
    "case_usage": "Case", "analysis_case_usage": "AnalysisCase", "verification_case_usage": "VerificationCase",
    "use_case_usage": "UseCase", "include_use_case_usage": "UseCase", "view_usage": "View",
    "rendering_usage": "Rendering", "render_stmt": "Rendering", "actor_usage": "Part", "stakeholder_usage": "Part",
    "subject_usage": "Anything", "feature_usage": "Anything",
}
# ライブラリの usage（索引の種類の最後の語）→ 既定の型
_LIBRARY_USAGE_DEFAULTS = {
    "attribute": "DataValue", "part": "Part", "item": "Item", "port": "Port", "action": "Action",
    "occurrence": "Occurrence", "calc": "Calculation", "constraint": "ConstraintCheck",
    "requirement": "RequirementCheck", "connection": "Connection", "interface": "Interface",
    "allocation": "Allocation", "flow": "Message", "state": "StateAction", "view": "View", "rendering": "Rendering",
}

# usage の種類 → (求めるメタクラス, 参照実装のメッセージ, 型はちょうど 1 つか) の並び
_USAGE_TYPE_RULES: Dict[str, List[Tuple[str, str, bool]]] = {}


def _usage_rule(types: Iterable[str], required: str, message: str, one: bool = False) -> None:
    for usage_type in types:
        _USAGE_TYPE_RULES.setdefault(usage_type, []).append((required, message, one))


# 列挙の usage は attribute でもある。rendering・view・individual は part・occurrence でもある
_usage_rule(["attribute_usage", "enum_usage"], "DataType", "An attribute must be typed by attribute definitions.")
_usage_rule(["enum_usage"], "Enumeration", "An enumeration must be typed by one enumeration definition.", True)
_usage_rule(["part_instance", "item_usage", "occurrence_usage", "portion_usage",
             "event_occurrence_usage", "individual_usage", "view_usage", "rendering_usage", "render_stmt"], "Class",
            "An occurrence, item or part must be typed by occurrence definitions.")
_usage_rule(["port_usage"], "PortDef", "A port must be typed by port definitions.")
_usage_rule(["connection_usage"], "Association", "A connection must be typed by connection definitions.")
_usage_rule(["interface_usage"], "InterfaceDef", "An interface must be typed by interface definitions.")
_usage_rule(["allocation_usage"], "AllocationDef", "An allocation must be typed by allocation definitions.")
# message の `of E` は運ぶものの型（AST では type_name）で、message 自身の型ではないので見ない
# 0.63.0 で文言が変わった（0.62.0 は `A flow connection must be typed by flow connection definitions.`。段階 E）
_usage_rule(["flow_usage", "message_usage"], "Interaction",
            "A flow usage must be typed by flow definitions.")
_usage_rule(["do_action", "entry_action", "exit_action", "action_usage", "perform_action", "accept_action",
             "send_action", "fork_node", "join_node", "merge_node", "decide_node"], "Behavior",
            "An action must be typed by action definitions.")
_usage_rule(["state_usage", "exhibit_state_usage"], "Behavior", "A state must be typed by state definitions.")
_usage_rule(["calculation_usage"], "Function", "A calculation must be typed by one calculation definition.", True)
_usage_rule(["constraint_usage", "assert_constraint_usage"], "Predicate",
            "A constraint must be typed by one constraint definition.", True)
# frame（`frame c;` は既存の concern を参照し、その型を持つ。型が解決できなければ参照実装はこの文言を
# frame の行に出す。3 つ目の held-out の de4sdv、2026-11-05）。viewpoint も requirement の一種
_usage_rule(["requirement_usage", "concern_usage", "satisfy_requirement_usage", "verify_requirement_usage",
             "frame_statement", "viewpoint_usage", "objective_usage"],
            "RequirementDef",
            "A requirement must be typed by one requirement definition.", True)
_usage_rule(["case_usage"], "CaseDef", "A case must be typed by one case definition.", True)
_usage_rule(["analysis_case_usage"], "AnalysisCaseDef",
            "An analysis case must be typed by one analysis case definition.", True)
_usage_rule(["verification_case_usage"], "VerificationCaseDef",
            "A verification case must be typed by one verification case definition.", True)
_usage_rule(["use_case_usage", "include_use_case_usage"], "UseCaseDef",
            "A use case must be typed by one use case definition.", True)
_usage_rule(["view_usage"], "ViewDef", "A view must be typed by one view definition.", True)
_usage_rule(["viewpoint_usage"], "ViewpointDef", "A viewpoint must be typed by one viewpoint definition.", True)
_usage_rule(["rendering_usage", "render_stmt"], "RenderingDef", "A rendering must be typed by one rendering definition.", True)
_usage_rule(["metadata_usage"], "Metaclass", "A metadata usage must be typed by one metadata definition.", True)
_usage_rule(["feature_usage", "subject_usage", "actor_usage", "stakeholder_usage"], "Classifier",
            "A usage must be typed by definitions.")
_INDIVIDUAL_RULE = ("IndividualDef", "An individual must be typed by one individual definition.", True)
# 引数（`in item x : T`）と端（`end port p : T`）は書いたキーワードで決まる
_KEYWORD_USAGE_TYPES = {
    "attribute": "attribute_usage", "enum": "enum_usage", "item": "item_usage", "part": "part_instance",
    "port": "port_usage", "occurrence": "occurrence_usage", "action": "action_usage", "state": "state_usage",
    "calc": "calculation_usage", "constraint": "constraint_usage", "requirement": "requirement_usage",
    "concern": "concern_usage", "case": "case_usage", "analysis": "analysis_case_usage",
    "verification": "verification_case_usage", "use case": "use_case_usage", "view": "view_usage",
    "viewpoint": "viewpoint_usage", "rendering": "rendering_usage", "connection": "connection_usage",
    "interface": "interface_usage", "allocation": "allocation_usage", "flow": "flow_usage", "message": "message_usage",
}
KEYWORD_DECLARATIONS = ("param", "calc_parameter", "connection_end_member")


def usage_kind(node: dict) -> str:
    """宣言の種類（引数・端は、書いたキーワードの種類の usage）。"""
    node_type = node.get("type") or ""
    if node_type == "require_usage":
        return "constraint_usage"  # `require c;`・`assume c;`
    if node_type == "assignment_stmt" and (extra_of(node, "declaresAction") or node.get("type_name") or node.get("redefines")):
        return "action_usage"  # `action a = v;`・`action a : A assign x := v;`
    if is_effect(node):
        return "do_action"  # 遷移の `do action a : A`
    if node_type not in KEYWORD_DECLARATIONS:
        return node_type
    if node.get("portionKind"):
        return "portion_usage"
    kind = node.get("kind")
    found = _KEYWORD_USAGE_TYPES.get(kind) if isinstance(kind, str) else None
    if found is None:
        return "individual_usage" if node.get("isIndividual") else "feature_usage"
    return found


_PROXY = "proxy"  # 解決できない型（参照実装では代理のまま残り、どのメタクラスにも当たらない）


def _classes_of(scope: Scope) -> Optional[frozenset]:
    """定義が当たるメタクラスの集合。usage なら空集合、分からなければ None。"""
    if scope.library is not None:
        if library_index.is_library_package(scope.library):
            return frozenset()
        kind = library_index.member_kind(scope.library)
        if not kind:
            return None
        words = kind.split()
        if "def" in words:
            index = words.index("def")
            return _DEF_CLASSES.get(_LIBRARY_DEF_KINDS.get(words[index - 1] if index else "", ""))
        kerml = [w for w in words if w in _LIBRARY_KERML_CLASSES]
        if kerml:  # `assoc struct` は両方
            return frozenset().union(*(_LIBRARY_KERML_CLASSES[w] for w in kerml))
        last = words[-1] if words else ""
        if last in _LIBRARY_USAGE_WORDS:
            return frozenset()
        return None
    node_type = (scope.node or {}).get("type") or ""
    if node_type.endswith("_def"):
        classes = _DEF_CLASSES.get(node_type)
        if classes is not None and (scope.node or {}).get("isIndividual"):
            classes = classes | {"IndividualDef"}  # `individual part def Thing;`
        return classes
    return frozenset()  # usage・パッケージは定義ではない


def _usage_rules_of(node: dict, kind: str) -> List[Tuple[str, str, bool]]:
    rules = _USAGE_TYPE_RULES.get(kind, [])
    if rules and (kind == "individual_usage" or node.get("isIndividual")):
        return [*rules, _INDIVIDUAL_RULE]
    return rules


class DefaultType(NamedTuple):
    """ライブラリの既定の型（`part x;` の Parts::Part など）。approximate は、ライブラリの usage の型の代わり
    （`ISQ::mass` は DataValue の一種。実際の型は索引に無い）。"""
    name: str
    approximate: bool = False


FeatureType = Union[Scope, DefaultType, str]  # 定義・既定の型・_PROXY


def classes_of_type(found: FeatureType) -> Optional[frozenset]:
    """型が当たるメタクラスの集合。解決できない型なら空集合、分からなければ None。"""
    if isinstance(found, DefaultType):
        return _DEFAULT_TYPE_CLASSES[found.name]
    return frozenset() if isinstance(found, str) else _classes_of(found)


def explicit_type_names(node: dict) -> List[str]:
    """宣言に書いた型の名前。message の `of E` は運ぶものの型で、message 自身の型ではない（`:` の型節
    `message : A from b to c;` だけが自身の型。Pilot 0.63.0 の xpect FlowUsage_Invalid、2026-10-29）。"""
    if node.get("type") == "message_usage" and not extra_of(node, "messageTyped"):
        return []
    return list(dict.fromkeys(t for t in [node.get("type_name")] + list(node.get("type_names") or [])
                              if isinstance(t, str) and t))


def specialization_targets(node: dict) -> List[Tuple[str, str]]:
    """部分集合・再定義・参照の先: (種類, 先)。`part c :> a, b;` は 2 つ。"""
    out: List[Tuple[str, str]] = []
    for entry in node.get("redefines") or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("target"), str):
            continue
        kind = entry.get("kind") or "subsets"
        out.append((kind, _normalized_text(entry, "target") or entry["target"]))
        out.extend((kind, target) for target in (entry.get("targets") or [])[1:] if isinstance(target, str) and target)
    if node.get("type") == "connection_end_member" and isinstance(node.get("reference"), str) and node["reference"]:
        out.append(("references", _normalized_text(node, "reference") or node["reference"]))  # `end x ::> a;`
    if node.get("type") in ("requirement_usage", "concern_usage") and isinstance(node.get("reference"), str) \
            and node["reference"]:
        out.append(("references", _normalized_text(node, "reference") or node["reference"]))  # `requirement c references f;`
    return out


def referenced_usage(node: dict) -> Optional[str]:
    """キーワードの無い参照（`perform x;`・`event x;` など）の参照先。"""
    referenced = _referenced_feature(node)
    if referenced:
        return referenced
    if node.get("type") == "event_occurrence_usage" and node.get("isReference") and isinstance(node.get("name"), str):
        return _normalized_text(node, "name") or node["name"]
    return None


# ScalarValues の数の型（後ろのものほど一般）。索引にはライブラリの特化が無いので、ここに書く
_SCALAR_VALUES = tuple(f"ScalarValues::{name}" for name in (
    "Positive", "Natural", "Integer", "Rational", "Real", "Complex", "Number", "NumericalValue", "ScalarValue"))


class FeatureTypes:
    """宣言のすべての型（参照実装の getAllTypes。Pilot 0.63.1 で確認、2026-12-27）。

    型は、書いた型、部分集合・再定義・参照の先の型、値の型（特化も方向も書いていない `part x = v;`）、
    種類ごとの既定の型（part なら Parts::Part）で、ほかの型が特化しているものは除く。分からない型が
    混ざれば None（判定しない）。
    """

    def __init__(self, resolver: ScopeResolver):
        self.resolver = resolver
        self._port_ends: Set[int] = set()  # interface の、キーワードの無い端（ポートになる）
        self._positions: Dict[int, Tuple[dict, int]] = {}  # 方向のある引数 → (持ち主, 何番目か)
        for ast in resolver.asts:
            self._index(ast)
        self._cache: Dict[int, Optional[List[FeatureType]]] = {}
        self._ancestors: Dict[int, frozenset] = {}

    def _index(self, node) -> None:
        if isinstance(node, list):
            for item in node:
                self._index(item)
            return
        if not isinstance(node, dict):
            return
        for position, parameter in enumerate(directed_parameters(node)):
            self._positions[id(parameter)] = (node, position)
        if node.get("type") in ("interface_def", "interface_usage") or node.get("subKind") == "interface":
            self._port_ends.update(id(child) for child in node.get("children") or [] if isinstance(child, dict)
                                   and child.get("type") == "connection_end_member" and not child.get("kind")
                                   and not child.get("isRef"))
        for value in node.values():
            if isinstance(value, (dict, list)):
                self._index(value)

    def kind_of(self, node: dict) -> str:
        """宣言の種類。interface のキーワードの無い端（`end a;`）はポート。"""
        return "port_usage" if id(node) in self._port_ends else usage_kind(node)

    def _redefined_by_position(self, node: dict, owner: Scope, depth: int) -> Optional[List[FeatureType]]:
        """振る舞いの方向のある引数と objective が、`:>>` が無くても再定義するものの型（2026-12-28）。

        引数は、持ち主が特化するもの（型・部分集合の先など）それぞれの、同じ順番の引数を再定義する。objective は、
        それぞれの objective を再定義する。flow と message は、ライブラリの 2 つの引数（Occurrence）を持つ。
        """
        if node.get("type") == "objective_usage":
            return self._inherited_types(owner, None, depth)
        container, position = self._positions.get(id(node), (None, 0))
        kind = usage_kind(container) if container is not None else ""
        if container is None or not (kind in _BEHAVIOR_KINDS or (
                kind.endswith("_def") and "Behavior" in (_DEF_CLASSES.get(kind) or ()))):
            return []
        implied = 2 if kind in ("flow_usage", "message_usage") else 1 if kind in ("accept_action", "send_action") else 0
        types: List[FeatureType] = [DefaultType("Occurrence")] if position < implied else []
        element = self.resolver.element_of.get(id(container))
        inherited = self._inherited_types(element, position, depth) if element is not None else []
        return None if inherited is None else types + inherited

    def _inherited_types(self, scope: Scope, position: Optional[int], depth: int) -> Optional[List[FeatureType]]:
        """scope が特化するものの、position 番目の引数（None なら objective）の型。"""
        if depth > 6 or scope.super_scopes:
            return None
        types: List[FeatureType] = []
        for reference in scope.supertypes:
            if reference == _OPAQUE_SUPERTYPE:
                return None
            status, found = self.resolve_path(reference, scope.parent or self.resolver.root, scope, definitions=True)
            if status == UNKNOWN:
                return None
            for general in found:
                if general.library is not None or general.node is None:
                    return None
                own = directed_parameters(general.node) if position is not None else [
                    child for child in general.node.get("children") or []
                    if isinstance(child, dict) and child.get("type") == "objective_usage"]
                index = position or 0
                inherited = self.of(own[index], general, depth + 1) if index < len(own) \
                    else self._inherited_types(general, position, depth + 1)
                if inherited is None:
                    return None
                types.extend(inherited)
        return types

    def of(self, node: dict, owner: Scope, depth: int = 0) -> Optional[List[FeatureType]]:
        key = id(node)
        if key not in self._cache:
            self._cache[key] = None  # 循環への備え
            self._cache[key] = self._collect(node, owner, depth)
        return self._cache[key]

    def _collect(self, node: dict, owner: Scope, depth: int) -> Optional[List[FeatureType]]:
        if depth > 6:
            return None
        resolver = self.resolver
        if node.get("type") == "enum_literal":
            return [owner]
        if node.get("type") == "feature_usage" and (owner.node or {}).get("type") == "metadata_usage":
            return None  # `@M { x = v; }` の x は M の x の再定義
        types: List[FeatureType] = []
        explicit = explicit_type_names(node)
        for reference in explicit:
            status, found = resolver.resolve(reference.lstrip("~"), owner)
            if status == NOT_FOUND:
                types.append(_PROXY)
            elif status == FOUND:
                found = [resolver._dealias(f) for f in found]
                # 再公開で同じ要素が複数のパッケージから見える（`Real`）。同じ名前の宣言が並んでいれば最初のもの
                types.extend(found[:1] if all(f.library is not None or f.parent is found[0].parent for f in found) else found)
            else:
                return None
        element = resolver.element_of.get(id(node))
        targets = specialization_targets(node)
        referenced = referenced_usage(node)
        if referenced:
            targets.append(("references", referenced))  # 参照する usage は参照先の型を持つ
        for kind, target in targets:
            status, found = self.resolve_path(target, owner, element, node if kind == "redefines" else None)
            if status != FOUND:
                return None
            for feature in found:
                inherited = self.of_feature(feature, depth)
                if inherited is None:
                    return None
                types.extend(inherited)
        if element is not None and node.get("prefixMetadata"):
            if _OPAQUE_SUPERTYPE in element.supertypes:
                return None  # 前置のメタデータが足す型が分からない
            # 意味的メタデータの baseType がこのファイルの usage なら、その型も持つ（`#g3 attribute a3;` の g3 が
            # `:>> baseType = goals meta SysML::RequirementUsage;` なら a3 は goals の型 Goal を持ち、attribute の
            # 種類の誤り。参照実装で確認、2026-10-23）。ライブラリの baseType は確かめない
            for base in element.super_scopes:
                base = resolver._dealias(base)
                if base.library is None and base.node is not None and base is not element.parent \
                        and not str(base.node.get("type") or "").endswith("_def"):
                    inherited = self.of_feature(base, depth)
                    if inherited is None:
                        return None
                    types.extend(inherited)
        if not explicit and not targets:
            value = self._subset_value(node)
            if value is not None:
                inherited = self.of_expression(value, owner, element, depth)
                if inherited is None:
                    return None
                types.extend(inherited)
            elif owner.supertypes and node.get("type") in (*KEYWORD_DECLARATIONS, "subject_usage") \
                    and id(node) not in self._positions:
                return None  # 型付きの usage の端・subject は、型の端・subject を暗黙に再定義する
        if node.get("type") == "objective_usage" or id(node) in self._positions:
            inherited = self._redefined_by_position(node, owner, depth)
            if inherited is None:
                return None
            types.extend(inherited)
        if node.get("variability") == "variant" and (owner.node or {}).get("variability") == "variation":
            # variant は variation の一種（`variation part def V { variant item a; }` の a は V の型も持つ）
            inherited = [owner] if _is_definition(owner) else self.of(
                owner.node, owner.parent or resolver.root, depth + 1)
            if inherited is None:
                return None
            types.extend(inherited)
        default = _DEFAULT_OF_USAGE.get(self.kind_of(node))
        if default is not None:
            types.append(DefaultType(default))
        return self._most_specific(types)

    @staticmethod
    def _subset_value(node: dict) -> Optional[dict]:
        """型を引き継ぐ値（方向のある引数・subject など・`default` の値は引き継がない）。"""
        if node.get("type") in _VALUE_TYPE_NOT_INHERITED or extra_of(node, "assignKeyword"):
            return None
        value = node.get("expression") if node.get("type") == "part_instance" else node.get("value")
        return value if isinstance(value, dict) else None

    def of_feature(self, feature: Scope, depth: int = 0) -> Optional[List[FeatureType]]:
        """usage の型。定義なら、その定義。"""
        feature = self.resolver._dealias(feature)
        if feature.library is not None:
            if _classes_of(feature):
                return [self._library_type(feature)]
            words = (library_index.member_kind(feature.library) or "").split()
            default = _LIBRARY_USAGE_DEFAULTS.get(words[-1]) if words and "def" not in words else None
            return None if default is None else [DefaultType(default, approximate=True)]
        if feature.node is None or _is_package(feature):
            return None
        if _is_definition(feature):
            return [feature]
        if usage_kind(feature.node) not in _DEFAULT_OF_USAGE and feature.node.get("type") != "enum_literal":
            return None  # 接続の端の名前・受け取るものなど
        return self.of(feature.node, feature.parent or self.resolver.root, depth + 1)

    def resolve_path(self, text: str, owner: Scope, exclude: Optional[Scope], redefining: Optional[dict] = None,
                     definitions: bool = False) -> Result:
        """`a`・`a.b.c`・`P::a` を最後の要素まで解決する（feature の位置）。redefining は再定義する宣言。

        定義を指すものは、definitions のときだけ返す。
        """
        segments = _path_segments(text)
        if not segments:
            return UNKNOWN, []
        head = segments[0][1]
        index = 1
        while index < len(segments) and segments[index][0] == "::":
            head = f"{head}::{segments[index][1]}"
            index += 1
        if redefining is not None:
            status, found = self.resolver.resolve_redefined(head, owner, redefining, exclude)
        else:
            status, found = self.resolver.resolve(head, owner, feature=True, exclude=exclude)
        # 参照する usage は参照先の名前を持つ（_name_referencing_usages）ので、同じ要求を 2 回
        # satisfy すると `'r2'` がもう一方の satisfy にも解決し、互いをたどって型が分からなくなって
        # いた。宣言そのものがあればそちらだけを見る（3 つ目の held-out の murillosva、2026-11-05）
        found = [f for f in found if not self.resolver._dealias(f).referenced] or found
        if len(found) > 1:  # 要件の定義と usage が同じ ID を持つなら、usage
            found = [f for f in found if not _is_definition(self.resolver._dealias(f))] or found
        if len(found) > 1 and all(f.library is None and f.parent is found[0].parent for f in found):
            found = found[:1]  # 同じ場所に同じ名前の宣言が並んでいれば、最初のもの（参照実装と同じ）
        for _sep, name in segments[index:]:
            if status != FOUND:
                return status, []
            status, found = _merge(self.resolver._chain_member(self.resolver._dealias(f), name) for f in found)
        found = [self.resolver._dealias(f) for f in found]
        if status == FOUND and not definitions and any(_is_package(f) or _is_definition(f) or (f.library is not None and _classes_of(f))
                                   for f in found):
            return UNKNOWN, []  # 定義などを指す誤りは未解決参照・参照先の種類の規則が扱う
        return status, found

    def of_expression(self, node, owner: Scope, exclude: Optional[Scope] = None,
                      depth: int = 0) -> Optional[List[FeatureType]]:
        """式の結果の型（Pilot 0.63.1 で確認、2026-12-27）。解決できない名前を含むなど、分からなければ None。"""
        def of(inner) -> Optional[List[FeatureType]]:
            return self.of_expression(inner, owner, exclude, depth)

        data, anything = [DefaultType("DataValue")], [DefaultType("Anything")]
        kind = node.get("type") if isinstance(node, dict) else None
        if depth > 6 or kind is None:
            return None
        if kind in ("literal", "classification_expr", "range_expr"):
            return data
        if kind == "body_expr":  # `{1}`
            return [DefaultType("Performance")]
        if kind == "binary_expr":
            return anything if node.get("op") == "??" else data
        if kind == "unary_expr":
            return data if node.get("op") in ("-", "+", "not") else None
        if kind in ("quantity_literal", "conditional_expr"):  # `3 [SI::kg]`・`if c ? a else b`
            return anything
        if kind == "name_ref" and node.get("reference") in _EXPRESSION_KEYWORDS:
            return anything if node["reference"] == "null" else data
        if kind == "sequence":
            elements = node.get("elements") or []
            return of(elements[0]) if len(elements) == 1 else anything
        if kind == "index_access":
            return of(node.get("base"))
        if kind == "select_filter":
            return anything if extra_of(node, "collect") else of(node.get("receiver"))
        if kind in ("function_call", *ARROW_CALLS):
            called = node.get("name")
            if not isinstance(called, str) or not called or _chain_head(called) != called or called in _OPERATOR_NAMES:
                return None
            return self._call_types(called, owner, depth)
        status, results = self.resolver.expression_results(node, owner, exclude=exclude)
        if status != FOUND or not results:
            return None
        types: List[FeatureType] = []
        for result in results:
            inherited = self.of_feature(result, depth)
            if inherited is None:
                return None
            types.extend(inherited)
        return self._most_specific(types)

    def _call_types(self, called: str, owner: Scope, depth: int) -> Optional[List[FeatureType]]:
        """呼び出しの結果の型。constraint・requirement は真偽値、関数は `return` の型、そのほかは呼んだ型。"""
        status, found = self.resolver.resolve(called, owner)
        found = [self.resolver._dealias(f) for f in found]
        if len(found) > 1:
            found = [f for f in found if not f.referenced]
        if status != FOUND or len(found) != 1 or found[0].library is not None or found[0].node is None:
            return None
        function = found[0]
        types = self.of_feature(function, depth)
        if types is None:
            return None
        classes = [classes_of_type(t) for t in types]
        if any(c is None for c in classes):
            return None
        if all("Predicate" in c for c in classes):
            return [DefaultType("DataValue")]
        results = self.resolver._results_of(function)
        if results is None:
            return None
        if not results:
            return [DefaultType("Anything")]
        out: List[FeatureType] = []
        for result in results:
            inherited = types if result is function else self.of_feature(result, depth)
            if inherited is None:
                return None
            out.extend(inherited)
        return self._most_specific(out)

    def _library_type(self, scope: Scope) -> FeatureType:
        name = scope.library
        if name is None and scope.parent is not None and scope.parent.name and scope.parent.is_package:
            name = f"{scope.parent.name}::{scope.name}"  # 標準ライブラリそのものを調べているとき（Parts.sysml）
        default = _LIBRARY_DEFAULT_TYPES.get(name or "")
        return DefaultType(default) if default else scope

    @staticmethod
    def key(found: FeatureType) -> object:
        if isinstance(found, (DefaultType, str)):
            return found
        return found.library if found.library is not None else id(found)

    def ancestors(self, found: FeatureType, depth: int = 0) -> frozenset:
        """型が（間接にも）特化する型の key の集合（自分は含まない）。"""
        if isinstance(found, str):
            return frozenset()
        if isinstance(found, Scope) and found.library in _SCALAR_VALUES:
            return frozenset(_SCALAR_VALUES[_SCALAR_VALUES.index(found.library) + 1:]) | self.ancestors(DefaultType("DataValue")) | {DefaultType("DataValue")}
        if isinstance(found, DefaultType) and found.approximate:
            return self.ancestors(DefaultType(found.name)) | {DefaultType(found.name)}
        if isinstance(found, DefaultType):
            out: Set[object] = set()
            for parent in _DEFAULT_TYPE_PARENTS[found.name]:
                out |= {DefaultType(parent)} | self.ancestors(DefaultType(parent))
            return frozenset(out)
        if found.library is not None:
            words = (library_index.member_kind(found.library) or "").split()
            if "def" in words:
                index = words.index("def")
                default = _DEFAULT_OF_DEF.get(_LIBRARY_DEF_KINDS.get(words[index - 1] if index else "", ""))
            else:
                default = next((_LIBRARY_KERML_DEFAULTS[w] for w in reversed(words) if w in _LIBRARY_KERML_DEFAULTS), None)
            return frozenset() if default is None else self.ancestors(DefaultType(default)) | {DefaultType(default)}
        key = id(found)
        if key in self._ancestors:
            return self._ancestors[key]
        self._ancestors[key] = frozenset()  # 循環への備え
        out = set()
        default = _DEFAULT_OF_DEF.get((found.node or {}).get("type") or "")
        if default is not None:
            out |= {DefaultType(default)} | self.ancestors(DefaultType(default))
        if depth <= 8:
            for reference in found.supertypes:
                status, supers = self.resolver.resolve(reference, found.parent or self.resolver.root, exclude=found)
                for sup in supers if status == FOUND else []:
                    sup = self.resolver._dealias(sup)
                    general = self._library_type(sup)
                    out |= {self.key(general)} | self.ancestors(general, depth + 1)
        self._ancestors[key] = frozenset(out)
        return self._ancestors[key]

    def _most_specific(self, types: List[FeatureType]) -> List[FeatureType]:
        """重複と、ほかの型が特化している型を除く。"""
        unique: Dict[object, FeatureType] = {}
        for found in types:
            found = self._library_type(found) if isinstance(found, Scope) else found
            unique.setdefault(self.key(found), found)
        def is_general(found: FeatureType) -> bool:
            # ライブラリの usage の型の代わり（approximate）は、既定の型として比べる
            own = DefaultType(found.name) if isinstance(found, DefaultType) else self.key(found)
            return any(own in self.ancestors(other) for other in unique.values() if other is not found)

        return [found for found in unique.values() if not is_general(found)]


# 引数が、特化の先の引数を順番に再定義する usage
_BEHAVIOR_KINDS = frozenset({
    "action_usage", "perform_action", "accept_action", "send_action", "do_action", "entry_action", "exit_action",
    "state_usage", "exhibit_state_usage", "calculation_usage", "constraint_usage", "assert_constraint_usage",
    "requirement_usage", "concern_usage", "viewpoint_usage", "satisfy_requirement_usage", "verify_requirement_usage",
    "frame_statement", "objective_usage", "case_usage", "analysis_case_usage", "verification_case_usage",
    "use_case_usage", "include_use_case_usage", "flow_usage", "message_usage",
})


def directed_parameters(node: dict) -> List[dict]:
    """方向（in / out / inout）のある引数（宣言の順。return は除く）。"""
    return [child for key in ("params", "children") for child in node.get(key) or []
            if isinstance(child, dict) and child.get("type") in ("param", "calc_parameter")
            and child.get("direction") in ("in", "out", "inout")]


# 参照先の種類（`perform x;`・`perform action p ::> x;` の x）: 種類 → (許す種類, メッセージ) の並び
_ACTION_KINDS = frozenset({
    "action_usage", "perform_action", "accept_action", "send_action", "calculation_usage", "state_usage",
    "exhibit_state_usage", "case_usage", "analysis_case_usage", "verification_case_usage", "use_case_usage",
    "include_use_case_usage", "flow_usage", "message_usage", "do_action", "entry_action", "exit_action",
    "fork_node", "join_node", "merge_node", "decide_node",
})
_REQUIREMENT_KINDS = frozenset({
    "requirement_usage", "concern_usage", "satisfy_requirement_usage", "verify_requirement_usage", "viewpoint_usage",
    "objective_usage", "frame_statement",
})
_CONSTRAINT_KINDS = _REQUIREMENT_KINDS | {"constraint_usage", "assert_constraint_usage", "require_usage"}
_NOT_OCCURRENCE_KINDS = frozenset({"attribute_usage", "enum_usage", "feature_usage", "subject_usage"})
_REFERENCED_KINDS = frozenset(_DEFAULT_OF_USAGE) | {"require_usage"}  # 種類の分かる usage
_REFERENCE_RULES: Dict[str, List[Tuple[frozenset, str]]] = {
    **{kind: [(_ACTION_KINDS, "Must reference an action.")]
       for kind in ("perform_action", "entry_action", "do_action", "exit_action")},
    "exhibit_state_usage": [(frozenset({"state_usage", "exhibit_state_usage"}), "Must reference a state.")],
    "include_use_case_usage": [(frozenset({"use_case_usage", "include_use_case_usage"}), "Must reference a use case.")],
    "assert_constraint_usage": [(_CONSTRAINT_KINDS, "Must reference a constraint.")],
    "satisfy_requirement_usage": [(_CONSTRAINT_KINDS, "Must reference a constraint."),
                                  (_REQUIREMENT_KINDS, "Must reference a requirement.")],
    "event_occurrence_usage": [(_REFERENCED_KINDS - _NOT_OCCURRENCE_KINDS, "Must reference an occurrence.")],
}


def kind_violations(ast: dict, external_names: Optional[Iterable[str]] = None,
                    other_asts: Sequence[dict] = ()) -> List[Tuple[dict, str]]:
    """usage の型の種類と、perform / exhibit / satisfy などの参照先の種類の誤り: (ノード, 参照実装のメッセージ)。"""
    resolver = ScopeResolver(ast, external_names, other_asts)
    features = FeatureTypes(resolver)
    out: List[Tuple[dict, str]] = []

    def check_ends(node: dict, owner: Scope) -> None:
        """接続・束縛・flow の端の feature の型が解決できない（参照実装は端の行にも出す）。"""
        if node.get("type") in ("binary_interface_part", "binary_connector_part", "satisfy_requirement_usage",
                                "verify_requirement_usage"):
            return  # satisfy / verify の by は接続の端ではない
        if node.get("type") in ("connection_usage", "interface_usage", "allocation_usage") \
                and isinstance(node.get("type_name"), str):
            # 型付きの接続は型の定義の端（`end bead : TireBead;`）を暗黙に再定義する
            status, found = resolver.resolve(node["type_name"].lstrip("~"), owner)
            for definition in (resolver._dealias(f) for f in found) if status == FOUND else []:
                for end in definition.members:
                    if (end.node or {}).get("type") == "connection_end_member":
                        types = features.of(end.node, definition)
                        if types and any(t is _PROXY for t in types):
                            out.append((node, "A usage must be typed by definitions."))
                            return
        # 端の名前の付いた端（`connect x ::> a.p to ...`）は、参照実装は端の行に端の種類の
        # メッセージ（`A port must be typed by port definitions.`）を出す。AST に端の行が
        # 無いので出さない（行の違う指摘は、見逃しと誤検出の両方になる）
        for text in _end_paths(node, named_ends=False):
            status, found = features.resolve_path(text, owner, None)
            if status != FOUND:
                continue
            for feature in found:
                feature = resolver._dealias(feature)
                if feature.node is None:
                    continue  # ライブラリの feature（`connect Parts::parts to a;`）の型は解決できている
                types = features.of(feature.node, feature.parent or resolver.root)
                if types and any(t is _PROXY for t in types):
                    out.append((node, "A usage must be typed by definitions."))
                    return
        for text in _end_paths(node):
            status, found = features.resolve_path(text, owner, None)
            feature = found[0] if status == FOUND and found else None
            if feature is None or feature.library is not None or feature.node is None:
                continue
            kind = features.kind_of(feature.node)
            if node.get("type") == "message_usage" and (kind in _NOT_OCCURRENCE_KINDS or kind == "enum_literal"):
                out.append((node, "Must reference an occurrence."))
            elif node.get("type") == "interface_usage" and kind != "port_usage":
                # interface の端はポート。結ぶ feature の型も、すべて port def でなければならない（型の無い ref は通る）
                types = features.of(feature.node, feature.parent or resolver.root)
                classes = [classes_of_type(t) for t in features._most_specific([*types, DefaultType("Port")])] if types else []
                if classes and None not in classes and any("PortDef" not in c for c in classes):
                    out.append((node, "A port must be typed by port definitions."))

    def check_usage(node: dict, owner: Scope) -> None:
        rules = _usage_rules_of(node, features.kind_of(node))
        if not rules or node.get("type") == "metadata_usage" and not node.get("type_name"):
            return
        explicit = explicit_type_names(node)
        classes_of_explicit = []
        for reference in explicit:
            status, found = resolver.resolve(reference.lstrip("~"), owner)
            classes = [_classes_of(resolver._dealias(f)) for f in found] if status == FOUND else []
            if status == NOT_FOUND or (reference.startswith("~") and classes
                                       and all(c is not None and "PortDef" not in c for c in classes)):
                # 自分の型が解決できない。参照実装はここでも種類のエラーを重ねて出すが、原因は同じ
                # 要素の未解決参照（_check_scoped_references）なので重ねない（compare.py は連鎖として数える）
                return
            classes_of_explicit.append(classes)
        types = features.of(node, owner)
        if types is None:
            # 継承した型が分からなくても、明示の型が 1 つでも種類違いなら checkAllTypes は満たされない
            # （`attribute heat : Heat :>> payload;` の Heat が item def）
            for required, message, _one in rules:
                if required != "IndividualDef" and any(
                        classes and all(c is not None and required not in c for c in classes)
                        for classes in classes_of_explicit):
                    out.append((node, message))
            return
        classes_of_types = [classes_of_type(t) for t in types]
        if any(c is None for c in classes_of_types):
            return  # 種類の分からない型が混ざれば判定しない
        for required, message, one in rules:
            matching = sum(1 for c in classes_of_types if c is not None and required in c)
            if required == "IndividualDef":
                # individual は「型のうち individual def がちょうど 1 つ」（ほかの型が混ざってもよい）
                if matching != 1:
                    out.append((node, message if matching == 0 else "At most one individual definition is allowed."))
            elif matching != len(types) or (one and len(types) != 1 and not any(
                    isinstance(t, DefaultType) and t.approximate for t in types)):
                out.append((node, message))

    def check_metadata(node: dict, owner: Scope) -> None:
        if (node.get("type") or "").endswith("_stmt"):
            return  # 包みの文（special_stmt など）は中の要素と同じ前置メタデータを持つ
        names = [m for m in node.get("prefixMetadata") or [] if isinstance(m, str)]
        if node.get("type") == "metadata_usage" and not node.get("type_name") and isinstance(node.get("name"), str):
            names.append(node["name"])
        for name in names:
            status, found = resolver.resolve(name, owner)
            targets = [resolver._dealias(f) for f in found] if status == FOUND else []
            if targets and all(is_abstract(t) for t in targets):
                out.append((node, "Must have a concrete type"))
                return
            if (status == FOUND and all(
                    (_classes_of(resolver._dealias(f)) is not None
                     and "Metaclass" not in (_classes_of(resolver._dealias(f)) or ())) for f in found)):
                out.append((node, "A metadata usage must be typed by one metadata definition."))
                out.append((node, "Must have a concrete type"))
                return

    def check_reference(node: dict, owner: Scope, element: Optional[Scope]) -> None:
        node_type = "do_action" if is_effect(node) else node.get("type")
        rules = _REFERENCE_RULES.get(node_type or "")
        if not rules:
            return
        targets = [target for kind, target in specialization_targets(node) if kind == "references"]
        referenced = referenced_usage(node)
        if referenced and (node_type != "event_occurrence_usage" or _chain_head(referenced) != referenced):
            targets.append(referenced)  # `event x;` の x は _check_event_references が確かめる
        if len(targets) != 1 or (node_type == "assert_constraint_usage" and node.get("kind") != "assert"):
            return  # `require constraint ::> c;` の参照先は、型の種類だけを確かめる
        status, found = features.resolve_path(targets[0], owner, element, definitions=True)
        if status != FOUND:  # 解決できないものは未解決参照の指摘が出る（参照実装の連鎖は compare.py で数える）
            return
        kinds = {usage_kind(f.node or {}) if f.library is None else None for f in found}
        if not all(kind in _REFERENCED_KINDS or (kind or "").endswith("_def") for kind in kinds):
            return
        for allowed, message in rules:
            if not kinds & allowed:
                out.append((node, message))

    def check_expression_parameter(param, owner: Scope) -> None:
        """式の中の引数の型（`xs->select {in w : T; ...}` の T）が定義でない（Pilot 0.63.0 で確認、2026-12-26）。"""
        if not isinstance(param, dict) or not param.get("typeName") or extra_of(param, "typeRelation") == ":>":
            return
        status, found = resolver.resolve(param["typeName"], owner)
        found = [resolver._dealias(f) for f in found]
        if status == FOUND and found and all(_classes_of(f) == frozenset() and not _is_package(f) for f in found):
            out.append((param, "A usage must be typed by definitions."))

    def is_abstract(scope: Scope) -> bool:
        if scope.library is not None:
            return "abstract" in (library_index.member_kind(scope.library) or "").split()
        return bool((scope.node or {}).get("isAbstract"))

    def visit(node, owner: Scope):
        if isinstance(node, list):
            for item in node:
                visit(item, owner)
            return
        if not isinstance(node, dict):
            return
        element = resolver.element_of.get(id(node))
        check_usage(node, owner)
        if node.get("type") in LAMBDA_TYPES:
            check_expression_parameter(node.get("param"), owner)
        check_metadata(node, owner)
        check_reference(node, owner, element)
        check_ends(node, owner)
        inner = element or owner
        for key, value in node.items():
            if key != "type" and isinstance(value, (dict, list)):
                visit(value, inner)

    visit(ast, resolver.root)
    return out


def _split_chain(name_ref: dict) -> Tuple[str, List[str]]:
    """式の中の名前の先頭と、連鎖の 2 番目以降（`a.b.c` → a・[b, c]、`P::a.b` → P::a・[b]）。"""
    segments = name_ref.get("segments") or []
    dots = [i for i, (_name, separator) in enumerate(segments) if separator == "."]
    if dots and all(separator == "." for _name, separator in segments[dots[0]:]) \
            and not any("::" in name or "." in name for name, _separator in segments):
        return "::".join(name for name, _separator in segments[:dots[0]]), [name for name, _ in segments[dots[0]:]]
    return _chain_head(name_ref["reference"]), _chain_tail(name_ref["reference"])


def _local_types_of(node, local_types: LocalTypes) -> Optional[Tuple[Tuple[str, bool], ...]]:
    """式の本体で宣言した引数・usage（`{in part w : W; ref part k :> w; ...}` の w・k）の型。分からなければ None。"""
    if not isinstance(node, dict) or not isinstance(node.get("name"), str) or node.get("children") \
            or node.get("prefixMetadata"):
        return None
    types = [t for t in dict.fromkeys([node.get("type_name"), *(node.get("type_names") or [])]) if isinstance(t, str) and t]
    if any(t.startswith("~") for t in types):
        return None
    references = [(t, False) for t in types]
    for entry in node.get("redefines") or []:
        if not isinstance(entry, dict) or entry.get("kind") != "subsets" or not isinstance(entry.get("target"), str) \
                or _chain_head(entry["target"]) != entry["target"]:
            return None
        target = entry["target"]
        references += local_types[_unquote(target)] if _unquote(target) in local_types else [(target, True)]
    if references:
        return tuple(references)
    # 型の無い引数は Anything（値の型は引き継がない）。型の無い usage は種類や値による
    return () if node.get("type") == "param" and node.get("kind") in (None, "ref") else None


def unresolved_references(ast: dict, external_names: Optional[Iterable[str]] = None,
                          other_asts: Sequence[dict] = ()) -> List[Tuple[dict, str, str]]:
    """解決できないと言い切れる参照: (ノード, 参照, 種類の名前)。"""
    resolver = ScopeResolver(ast, external_names, other_asts)
    out: List[Tuple[dict, str, str]] = []

    inner_accesses: Set[int] = set()  # `f().b.c` の `f().b`（外側の `.c` と一緒に確かめる）

    def missing_type(reference: str, feature: bool, owner: Scope) -> Optional[str]:
        """式の中の引数の型（`{in w : T; ...}` の T）・部分集合の先（`{in w :> a.b; ...}`）の、見つからない名前。"""
        if feature:
            status, found = resolver.resolve(_chain_head(reference), owner, feature=True)
            if status == NOT_FOUND:
                return _chain_head(reference)
            return resolver.missing_chain_member(found, _chain_tail(reference)) if status == FOUND else None
        status, found = resolver.resolve(reference, owner)
        missing = status == NOT_FOUND or (
            status == FOUND and all(kind_matches(resolver._dealias(f), "Type") is False for f in found))
        return reference if missing else None

    def chain_head(head: str, owner: Scope, **how) -> Result:
        """feature の連鎖（`a.b.c`）の先頭。定義やパッケージから `.` ではたどれないので、それらは「無い」とする
        （`connect z to D.c;`・`perform Q.c;`。Pilot 0.63.1 で確認、2026-12-27）。"""
        return features_only(*resolver.resolve(head, owner, feature=True, **how))

    def features_only(status: str, found: List[Scope]) -> Result:
        if status == FOUND and found and all(kind_matches(resolver._dealias(f), "Feature") is False for f in found):
            return NOT_FOUND, []
        return status, found

    def visit(node, owner: Scope, local_names: frozenset, local_types: Optional[LocalTypes] = None):
        local_types = local_types or {}
        if isinstance(node, list):
            for item in node:
                visit(item, owner, local_names, local_types)
            return
        if not isinstance(node, dict):
            return
        element = resolver.element_of.get(id(node))
        param = node.get("param")
        if node.get("type") in LAMBDA_TYPES and isinstance(param, dict) and isinstance(param.get("name"), str):
            local_names = local_names | {param["name"]}  # `{in p; p.m}` の p
            # `{in ref w : WheelAssy; w.wheel.outerDiameter ...}` の連鎖は、型から確かめる。型が無ければ
            # Anything で、受け手の型は引き継がない（参照実装で確認、2026-12-26）
            type_name = param.get("typeName") or None
            feature = extra_of(param, "typeRelation") == ":>"  # `{in p :> ISQ::mass; ...}`
            reference = _normalized_text(param, "typeName") if feature else type_name
            local_types = {**local_types, param["name"]: ((reference, feature),) if reference else ()}
            missing = missing_type(reference, feature, owner) if reference else None
            if missing:
                out.append((param, missing, "Feature" if feature else "Type"))
        if node.get("type") in LAMBDA_TYPES:
            # 本体の中で宣言した名前（`{in i; private thisSample : T = ...; ... thisSample.t ...}`）
            local_names = local_names | _declared_names([node.get("body"), node.get("children")])
            for child in node.get("children") or []:
                references = _local_types_of(child, local_types)
                if references is not None:
                    local_types = {**local_types, child["name"]: references}
                elif isinstance(child, dict) and isinstance(child.get("name"), str):
                    local_types = {name: types for name, types in local_types.items() if name != child["name"]}
        if node.get("type") in ("function_call", "new_instance", "arrow_call", "arrow_lambda") \
                and isinstance(node.get("name"), str):
            # 式の中の呼び出し・インスタンス生成の名前（`Velocity(dt, v)`、`new Publish(t, p)`、
            # `xs->forAll {...}`・`xs->size()`）。参照実装は import していないライブラリの関数
            # （`sqrt(2.0)`、`->forAll` の ControlFunctions::forAll）も未解決にする（2026-10-23 に確認）
            called = node["name"]
            if called and _chain_head(called) == called and split_qualified(called)[0] not in local_names \
                    and called not in _OPERATOR_NAMES:
                status, _found = resolver.resolve(called, owner)
                if status == NOT_FOUND:
                    out.append((node, called, "Element"))
        if node.get("type") == "arrow_call" and isinstance(node.get("function"), str):
            # `xs->reduce f` の f。参照実装は型への参照として調べる（定義でも usage でもよい。2026-12-26 に確認）
            function = node["function"]
            if split_qualified(function)[0] not in local_names:
                status, _found = resolver.resolve(function, owner)
                if status == NOT_FOUND:
                    out.append((node, function, "Type"))
        if node.get("type") == "name_ref" and isinstance(node.get("reference"), str):
            # 式の中の名前（`[kg]`、`noSuch == true`、`d.m` の d）。連鎖は先頭だけ確かめる
            first, tail = _split_chain(node)
            kind = "Element" if len(tail) == 1 else "Feature"
            if first in local_types:
                missing = resolver.missing_member_of(resolver.local_results(local_types[first], owner), tail) if tail else None
                if missing:
                    out.append((node, missing, kind))
            elif first and split_qualified(first)[0] not in local_names | _EXPRESSION_KEYWORDS:
                status, found = resolver.resolve(first, owner, feature=True)
                if status == NOT_FOUND:
                    out.append((node, first, "Element"))
                elif status == FOUND:
                    missing = resolver.missing_chain_member(found, tail)
                    if missing:
                        out.append((node, missing, kind))
        if node.get("type") == "member_access" and id(node) not in inner_accesses:
            # `xs->f().b`・`(xs).b.c`・`xs#(1).b`: 式の結果のメンバー
            names, base = [], node
            while isinstance(base, dict) and base.get("type") == "member_access" and isinstance(base.get("member"), str):
                names.insert(0, base["member"])
                inner_accesses.add(id(base))
                base = base.get("base")
            missing = resolver.missing_member_of(resolver.expression_results(base, owner, local_names, local_types), names) if names else None
            if missing:
                out.append((node, missing, "Element" if len(names) == 1 else "Feature"))
        if node.get("type") == "assignment_stmt" and extra_of(node, "assignKeyword")                 and isinstance(node.get("name"), str) and node["name"]:
            # `assign i.b := null;` の代入先。式の名前と同じく、先頭が無ければ `Element`、連鎖の先は 2 つで
            # `Element`・3 つ以上で `Feature`。protected・private のメンバーは見えない（参照実装で確認、2026-10-23）
            target = _normalized_text(node, "name")
            first = _chain_head(target)
            if first and split_qualified(first)[0] not in local_names | _EXPRESSION_KEYWORDS:
                status, found = resolver.resolve(first, owner, feature=True)
                if status == NOT_FOUND:
                    out.append((node, first, "Element"))
                elif status == FOUND:
                    missing = resolver.missing_chain_member(found, _chain_tail(target))
                    if missing:
                        out.append((node, missing, _expression_chain_kind(target)))
        for key, at in _signal_paths(node):
            # `accept s : Sig via pt.p` のポート、`send x via p to t` の x・p・t。式の中の名前と同じく、先頭が
            # 無ければ `Element`、連鎖の先は 2 つで `Element`・3 つ以上で `Feature`（参照実装で確認、2026-12-25）
            segments = _path_segments(_normalized_text(at, key) or "")
            head = [name for _sep, name in itertools.takewhile(lambda s: s[0] != ".", segments)]
            tail = [name for _sep, name in segments[len(head):]]
            if not head or head[0] in _FLOW_CONTEXT_NAMES | _SEND_MEMBERS or any("." in name for name in head):
                continue  # `.` を含む名前（`port 'a.b'`）は、要素の表に名前が入らない
            if local_types.get(head[0]):
                status, results = resolver.local_results(local_types[head[0]], owner)
                status, found = (FOUND, results) if results else (UNKNOWN, [])
            elif head[0] in local_names:
                continue
            else:
                status, found = resolver.resolve("::".join(f"'{name}'" for name in head), element or owner,
                                                 feature=True)
                if status == NOT_FOUND:
                    out.append((at, "::".join(head), "Element"))
            missing = resolver.missing_chain_member(found, tail) if status == FOUND else None
            if missing:
                out.append((at, missing, "Element" if len(tail) == 1 else "Feature"))
        if node.get("type") not in ("binary_interface_part", "binary_connector_part"):
            # 接続・allocate・satisfy の by などの端の連鎖（`a.b.c`）。`::` を含む端はアクセス範囲の
            # 判定（inaccessible_features）に任せ、ここでは `.` だけの連鎖を確かめる
            for text, end_node in _end_entries(node):
                segments = _path_segments(text)
                if not segments or segments[0][1] in _FLOW_CONTEXT_NAMES:
                    continue
                at = end_node if end_node is not None else node  # 端の行に出す（`x ::> a.p` の端）
                if any(sep == "::" for sep, _ in segments):
                    head = _chain_head(text)
                    if chain_head(head, owner)[0] == NOT_FOUND:
                        out.append((at, head, "Feature"))  # `connect z to Q::D.c;`・`then Q::nob;`
                    continue
                by_name = len(segments) == 1 and node.get("type") == "satisfy_requirement_usage"  # 式
                status, found = resolver.resolve(segments[0][1], owner, feature=True) if by_name \
                    else chain_head(segments[0][1], owner)
                if status == NOT_FOUND:
                    # 端の先頭の名前が無い（`connect a.p to nob.p;` の nob、`connect a to nob2;`）。
                    # 参照実装は先頭を出す（先の `.p` も重ねて出すが、同じ行・同じ種類）
                    # satisfy の `by x` は式なので、名前 1 つなら `Element`（Pilot 0.63.0 で確認、2026-12-26）
                    out.append((at, segments[0][1], "Element" if by_name else "Feature"))
                elif status == FOUND and len(segments) > 1:
                    missing = resolver.missing_chain_member(found, [name for _sep, name in segments[1:]])
                    if missing:
                        out.append((at, missing, "Feature"))
        referenced = referenced_usage(node)
        if referenced and _chain_head(referenced) != referenced and (
                node.get("type") in ("event_occurrence_usage", "satisfy_requirement_usage", "require_usage", "frame_statement", "entry_action", "do_action", "exit_action", "render_stmt") or node.get("reference")
                or extra_of(node, "referenceForm") or node.get("variability") == "variant" or is_effect(node)):
            # 参照の連鎖（`perform transportTask.receiveCommand;`）: 先頭と 2 番目以降を確かめる
            head = _chain_head(referenced)
            status, found = chain_head(head, owner, exclude=element)
            if status == NOT_FOUND:
                out.append((node, head, "Feature"))
            elif status == FOUND:
                missing = resolver.missing_chain_member(found, _chain_tail(referenced))
                if missing:
                    out.append((node, missing, "Feature"))
        if node.get("type") in ("import", "expose") and (node.get("name") or node.get("qualified_name")):
            target = node.get("name") or node.get("qualified_name")
            index = next((i for i, imp in enumerate(owner.imports) if imp.node is node), None)
            status, _ = resolver._resolve_import_target(target, owner, index)
            if status == NOT_FOUND:
                out.append((node, target, "Namespace" if node.get("wildcard") else "Membership"))
        else:
            redefined = {target for how, target in specialization_targets(node) if how == "redefines"}
            if node.get("type") == "value_binding" and node.get("kind") == "redefines":
                redefined.add(node.get("target"))
            for reference, kind, ref_node, feature in references_of(node):
                if _chain_head(reference) != reference:
                    # feature の連鎖（引用符の中の . は区切りではない）。部分集合・再定義の先
                    # （`ref part sub :> c.noo;`）は先頭と 2 番目以降を確かめる。参照する usage の
                    # 連鎖（`perform a.b`）は上で確かめた
                    if kind == "Feature" and reference != _referenced_feature(node):
                        head = _chain_head(reference)
                        if _unquote(head) in local_types:
                            continue  # 式の中で宣言した名前（`{in w : W; ref part k :> w.r; ...}`）
                        # 先頭が自分の名前（`ref p : Person :> p.asPresident;`）なら自分自身に解決する
                        own = isinstance(node.get("name"), str) and _unquote(node["name"]) == _unquote(head)
                        if reference in redefined:
                            status, found = features_only(*resolver.resolve_redefined(head, owner, node, element))
                        else:
                            status, found = chain_head(head, owner, exclude=None if own else element)
                        if status == NOT_FOUND:
                            out.append((ref_node, head, "Feature"))
                        elif status == FOUND:
                            missing = resolver.missing_chain_member(found, _chain_tail(reference))
                            if missing:
                                out.append((ref_node, missing, "Feature"))
                    continue
                if kind == "Feature" and _unquote(reference) in local_types:
                    continue  # 式の中で宣言した名前（`{in w : W; ref part k :> w; ...}`）
                # 名前の無い再定義（`:>> x`）は x として登録されているので自分を除く。
                # 名前のある `part p4 :> p4;` は、参照実装でも自分自身に解決する
                own_name = isinstance(node.get("name"), str) and node.get("name") and not _referenced_feature(node)
                if reference in redefined and kind == "Feature":
                    status, found = resolver.resolve_redefined(reference, owner, node, None if own_name else element)
                else:
                    status, found = resolver.resolve(reference, owner, feature=feature,
                                                     exclude=None if own_name else element)
                if status == FOUND:
                    verdicts = [kind_matches(resolver._dealias(f), kind) for f in found]
                    if reference.startswith("~") and kind == "Type":  # `~T` は port def の共役だけ
                        verdicts = [None if classes is None else "PortDef" in classes
                                    for classes in (_classes_of(resolver._dealias(f)) for f in found)]
                    if verdicts and all(v is False for v in verdicts):
                        status = NOT_FOUND
                if status == NOT_FOUND:
                    out.append((ref_node, reference, kind))
        inner = element or owner
        received = _received_names(node)
        local_names = local_names | received.keys()
        local_types = {**local_types, **{name: ((type_name, False),) for name, type_name in received.items() if type_name}}
        for key, value in node.items():
            if key not in ("type",) and isinstance(value, (dict, list)):
                visit(value, inner, local_names, local_types)

    visit(ast, resolver.root, frozenset())
    return out

