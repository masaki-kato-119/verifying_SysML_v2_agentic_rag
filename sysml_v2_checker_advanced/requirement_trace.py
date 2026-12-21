"""要求の追跡: 要求ごとの充足（satisfy）と検証（verify）の対応表（F3、2026-12-22）。

Pilot 実装の MCP の `trace_sysml`（sysml-mcp-server の SysMLDaemon.trace）と同じ表を、自作の AST から作る。

- 行: 名前のある要求の定義・使用（requirement・concern・viewpoint）。`satisfy` の文自身と、検証の
  objective（`objective { verify r; }`）の中のものは行にしない。対象のファイルの要求と、対象のファイルが
  satisfy / verify しているほかのファイルの要求が行になる。
- `satisfy r by x;` は、r（要求の使用）の行と、その型の要求の定義の行に付く。`satisfy requirement r : R by x;`
  （satisfy が要求を宣言する形）と `verify requirement r : R;` は、型の R の行に付く。`verify requirement r;` は
  r という新しい要求の宣言で、既存の r を指さない。
- 検証の objective の `verify r;` も同じ。検証ケースの名前を前に付ける（`MassTest: verify massReq`）。
- 参照は名前で解決する。見えるのは、参照する場所を囲む名前空間のメンバーと、囲む名前空間の import
  （`P::*`・`P::**`・`P::x`。import した名前空間の public import もたどる）で入るもの、最上位の名前から
  修飾した名前（`P::r`）。見えない名前（import の誤記など）は Pilot と同じく解決しない（関係を付けない）。
  `a.b.r` の形（フィーチャーの連鎖）は、最後の名前と、修飾の名前が後ろで合うもので選ぶ。
- 行の line は名前の行。関係の text は文のソース（`{ ... }` の本体を含む）の空白を 1 つにまとめ、末尾の `;` を除き、
  120 文字を超えたら 117 文字と `...`。qname の名前は、識別子でなければ引用符で囲む（`P::'R-1'`）。
  doc は、2 行目からの行頭の空白と `*` を除く（KerML のコメントの本文）。

lint（linter._check_requirement_trace）は、この表で満たされていない・検証されていない要求を info で返す。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

ROW_DEF = ("requirement_def", "concern_def", "viewpoint_def")
ROW_USAGE = ("requirement_usage", "concern_usage", "viewpoint_usage")
# この中の要求は行にしない（Pilot の ObjectiveMembership・RequirementVerificationMembership）
EXCLUDED_OWNERS = ("objective_usage", "verify_requirement_usage", "satisfy_requirement_usage")
CASES = ("verification_case_def", "verification_case_usage")
# 型の無い要求の使用の型（標準ライブラリの既定の型）
DEFAULT_DEFINITION = {"requirement_usage": "Requirements::RequirementCheck",
                      "concern_usage": "Requirements::ConcernCheck",
                      "viewpoint_usage": "Views::ViewpointCheck"}
_ID = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass
class Unit:
    """1 つのファイル。text と ranges は、行番号と関係の text に使う（無ければ 0 と空）。"""

    path: str
    ast: Dict
    text: str = ""
    ranges: Dict[int, Dict] = field(default_factory=dict)  # id(AST の節点) -> source_range


@dataclass
class Row:
    node: Dict
    unit: Unit
    qname: str  # 引用符を外した名前を :: でつないだもの（比べる用）
    ancestors: Tuple[Dict, ...]
    kind: str  # "definition" / "usage"
    satisfied_by: List[Dict] = field(default_factory=list)
    verified_by: List[Dict] = field(default_factory=list)


def _bare(name: str) -> str:
    return str(name).strip().strip("'")


_TOKEN = re.compile(r"'(?:[^'\\]|\\.)*'|::|\.|[^:.\s']+")


def _split(reference: str) -> Tuple[List[str], bool]:
    """名前の並びと、フィーチャーの連鎖（`.`）を含むか。引用符の中の `.`・`::` は区切りにしない（`'1.1'`）。"""
    names: List[str] = []
    dotted = False
    for token in _TOKEN.findall(reference or ""):
        if token == ".":
            dotted = True
        elif token != "::":
            names.append(_bare(token))
    return names, dotted


def _segments(reference: str) -> List[str]:
    return _split(reference)[0]


def _display_qname(qname: str) -> str:
    return "::".join(s if _ID.match(s) else f"'{s}'" for s in qname.split("::"))


def _walk(node: Any, path: Tuple[Dict, ...] = ()):
    """(節点, 祖先の節点の列) を深さ優先で。"""
    if isinstance(node, dict):
        if isinstance(node.get("type"), str):
            yield node, path
            path = path + (node,)
        for value in node.values():
            if isinstance(value, (dict, list)):
                yield from _walk(value, path)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item, path)


def _is_row(node: Dict) -> bool:
    """行になる要素: 名前のある要求・関心事・観点の定義と使用。要求のパラメータ（`in requirement r : R;`）と、
    観点・要求の `frame c;`（関心事の使用。名前は参照した名前）も使用。"""
    t = node.get("type")
    if not node.get("name") or not str(node["name"]).strip():
        return False
    if t in ROW_DEF + ROW_USAGE or t == "frame_statement":
        return True
    return t in ("param", "calc_parameter") and node.get("kind") == "requirement"


def _row_type(node: Dict) -> str:
    """既定の型を選ぶための種類（frame は関心事、要求のパラメータは要求）。"""
    t = node.get("type")
    if t == "frame_statement":
        return "concern_usage"
    if t in ("param", "calc_parameter"):
        return "requirement_usage"
    return t


def row_name(node: Dict) -> str:
    """行の名前。`frame P::c;` は参照した名前の最後（Pilot の名前は参照先から継ぐ）。"""
    name = str(node["name"])
    if node.get("type") == "frame_statement":
        # AST の名前は引用符が外れていることがある（`P::'Data Schema Concern'` → `P::Data Schema Concern`）
        return _bare(name.split("::")[-1])
    return _bare(name)


def _named(ancestors: Sequence[Dict]) -> List[str]:
    return [_bare(a["name"]) for a in ancestors if a.get("name") and a.get("type") not in ("root", "import")]


def _qname(node: Dict, ancestors: Sequence[Dict]) -> str:
    return "::".join(_named(ancestors) + [_bare(node["name"])])


def _line_of_name(unit: Unit, node: Dict) -> int:
    """名前の行（Pilot は名前の節点の行）。名前が見つからなければ要素の先頭の行。"""
    r = unit.ranges.get(id(node))
    if not r:
        return 0
    name = node.get("name")
    if unit.text and name:
        quoted = str(name).strip()
        pattern = re.escape(quoted) if quoted.startswith("'") else r"(?<![\w'])" + re.escape(quoted) + r"(?![\w'])"
        m = re.compile(pattern).search(unit.text, r["start_offset"], r["end_offset"] + 1)
        if m:
            return unit.text.count("\n", 0, m.start()) + 1
    return r["start_line"]


def _statement_end(text: str, start: int) -> int:
    """start から始まる文の終わり（深さ 0 の `;` の後、または本体の `}` の後）。コメントと文字列は飛ばす。"""
    depth = 0
    i = start
    n = len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "\"'":
            j = text.find(c, i + 1)
            i = n if j < 0 else j + 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth <= 0:
                return i + 1
        elif c == ";" and depth == 0:
            return i + 1
        i += 1
    return n


def _text(unit: Unit, node: Dict) -> str:
    r = unit.ranges.get(id(node))
    if not r or not unit.text:
        return ""
    start = r["start_offset"]
    end = max(r["end_offset"], _statement_end(unit.text, start))
    text = re.sub(r"\s+", " ", unit.text[start:end]).strip()
    if text.endswith(";"):
        text = text[:-1].strip()
    return text[:117] + "..." if len(text) > 120 else text


def _doc(body: str) -> str:
    lines = body.replace("\r\n", "\n").split("\n")
    out = [lines[0]]
    for line in lines[1:]:
        line = line.lstrip(" \t")
        if line.startswith("*"):
            line = line[1:]
            if line.startswith(" "):
                line = line[1:]
        out.append(line)
    return "\n".join(out).strip()


class Trace:
    def __init__(self, units: Sequence[Unit], targets: Optional[Iterable[str]] = None):
        self.units = list(units)
        self.targets = set(targets) if targets is not None else {u.path for u in self.units}
        self.rows: Dict[int, Row] = {}  # id(節点) -> 行（対象のファイルの行と、参照されたほかのファイルの行）
        self.usages: Dict[str, List[Row]] = {}
        self.defs: Dict[str, List[Row]] = {}
        self.allocations: List[Dict] = []
        self.relations: List[Tuple[str, Dict, Unit, str, Tuple[Dict, ...]]] = []  # (種類, 節点, ファイル, 前置き, 祖先)
        # 名前空間（qname）ごとの import: (import した名前, wildcard, recursive, public)
        self.imports: Dict[str, List[Tuple[str, bool, bool, bool]]] = {}
        self.namespaces: Set[str] = set()
        self._collect()
        self._link()

    # ---------------------------------------------------------------- 集める

    def _collect(self) -> None:
        candidates: List[Row] = []
        for unit in self.units:
            for node, ancestors in _walk(unit.ast):
                t = node["type"]
                if t == "import" and node.get("name"):
                    owner = "::".join(_named(ancestors))
                    self.imports.setdefault(owner, []).append(
                        # import の名前は AST で引用符が外れていることがある（`'Requirement Groups'` →
                        # `Requirement Groups`）ので、`::` だけで区切る
                        ("::".join(_bare(x) for x in str(node["name"]).split("::")), bool(node.get("wildcard")),
                         bool(node.get("recursive")), node.get("visibility") == "public"))
                    continue
                if node.get("name") and t not in ("import",):
                    self.namespaces.add(_qname(node, ancestors))
                if _is_row(node) and not any(a.get("type") in EXCLUDED_OWNERS for a in ancestors):
                    candidates.append(Row(node, unit, "::".join(_named(ancestors) + [row_name(node)]), ancestors,
                                          "definition" if t in ROW_DEF else "usage"))
                elif t == "satisfy_requirement_usage":
                    self.relations.append(("satisfy", node, unit, "", ancestors))
                elif t == "verify_requirement_usage":
                    case = next((a for a in reversed(ancestors) if a.get("type") in CASES), None)
                    prefix = f"{_bare(case['name'])}: " if case and case.get("name") else ""
                    self.relations.append(("verify", node, unit, prefix, ancestors))
                elif t == "allocation_usage" and unit.path in self.targets:
                    self.allocations.append({"text": _text(unit, node), "path": unit.path,
                                             "line": unit.ranges.get(id(node), {}).get("start_line", 0)})
        for row in candidates:
            table = self.defs if row.kind == "definition" else self.usages
            table.setdefault(row_name(row.node), []).append(row)
            if row.node.get("shortName"):
                # 短い名前でも参照できる（`requirement def <'R1'> MassReq;` を `: 'R1'` で）
                table.setdefault(_bare(row.node["shortName"]), []).append(row)
            if row.unit.path in self.targets:
                self.rows[id(row.node)] = row

    # ---------------------------------------------------------------- 名前で解決する

    def _imported(self, enclosing: List[str]) -> Tuple[Set[str], Set[str], Set[str]]:
        """囲む名前空間の import で見える (メンバーが見える名前空間, 子孫まで見える名前空間, 名前そのもの)。
        import した名前空間の public import もたどる。"""
        members: Set[str] = set()
        recursive: Set[str] = set()
        exact: Set[str] = set()
        todo = []
        for ns in enclosing:
            for path, wildcard, rec, _public in self.imports.get(ns, []):
                todo.append((ns, path, wildcard, rec))
        seen = set()
        while todo:
            ns, path, wildcard, rec = todo.pop()
            # import の名前は、最上位からの名前か、import を書いた名前空間（とその外側）からの相対
            parts = ns.split("::") if ns else []
            resolved = next((p for p in ["::".join(parts[:i] + [path]) if i else path
                                          for i in range(len(parts), -1, -1)] if p in self.namespaces), path)
            key = (resolved, wildcard, rec)
            if key in seen:
                continue
            seen.add(key)
            if not wildcard:
                exact.add(resolved)
                continue
            (recursive if rec else members).add(resolved)
            for sub_path, sub_wild, sub_rec, public in self.imports.get(resolved, []):
                if public:
                    todo.append((resolved, sub_path, sub_wild, sub_rec))
        return members, recursive, exact

    def _split_known(self, reference: str) -> Tuple[List[str], bool]:
        """_split と同じ。ただし AST で引用符の外れた名前（`'1.1'` → `1.1`）は、要求の名前・短い名前に
        あれば 1 つの名前として扱う。"""
        if "'" in reference:
            return _split(reference)
        names: List[str] = []
        dotted = False
        for part in reference.split("::"):
            part = part.strip()
            if part in self.usages or part in self.defs or "." not in part:
                names.append(_bare(part))
            else:
                sub = [x for x in part.split(".") if x]
                names += [_bare(x) for x in sub]
                dotted = dotted or len(sub) > 1
        return [n for n in names if n], dotted

    def _visible(self, row: Row, reference: str, ancestors: Sequence[Dict]) -> bool:
        if row.node.get("shortName") and self._split_known(reference)[0][-1:] == [_bare(row.node["shortName"])]:
            # 短い名前の参照は、名前の代わりに短い名前の qname で見る
            short = Row(row.node, row.unit, "::".join(row.qname.split("::")[:-1] + [_bare(row.node["shortName"])]),
                        row.ancestors, row.kind)
            short.node = {"name": short.qname.split("::")[-1]}
            return self._visible(short, reference, ancestors)
        segs, dotted = self._split_known(reference)
        enclosing_names = _named(ancestors)
        enclosing = ["::".join(enclosing_names[:i]) for i in range(len(enclosing_names), -1, -1)]
        if dotted:
            # フィーチャーの連鎖（`spec.massReq`）: 名前の並びが後ろで合えばよい
            return row.qname.split("::")[-len(segs):] == segs
        target = row.qname
        if len(segs) > 1:
            # 修飾した名前: 最上位からの名前か、囲む名前空間・import で見える名前空間からの名前
            if target == "::".join(segs):
                return True
            head = segs[0]
            members, recursive, exact = self._imported(enclosing)
            starts = [ns for ns in enclosing if ns] + list(members) + list(recursive)
            if any(target == f"{ns}::{'::'.join(segs)}" for ns in starts):
                return True
            return any(e.split("::")[-1] == head and target == e + "::" + "::".join(segs[1:]) for e in exact)
        owner = target.rsplit("::", 1)[0] if "::" in target else ""
        if owner in enclosing:
            return True
        members, recursive, exact = self._imported(enclosing)
        return owner in members or target in exact or any(target.startswith(r + "::") for r in recursive)

    def _resolve(self, table: Dict[str, List[Row]], reference: Optional[str], unit: Unit,
                 ancestors: Sequence[Dict]) -> Optional[Row]:
        segs = self._split_known(reference or "")[0]
        if not segs:
            return None
        found = [r for r in table.get(segs[-1], []) if self._visible(r, reference or "", ancestors)]
        if not found:
            return None
        same_file = [r for r in found if r.unit is unit]
        return (same_file or found)[0]

    def _rows_for(self, usage: Optional[Row], definition: Optional[Row]) -> List[Row]:
        """関係が付く行: 要求の使用そのものと、その型の定義（Pilot の rowsFor）。"""
        out = []
        for r in (usage, definition):
            if r is not None and r not in out:
                out.append(r)
        return out

    def definition_of(self, usage: Row, depth: int = 0) -> Optional[Row]:
        """要求の使用の型の定義。型を書いていなければ、subsets・redefines した要求の使用の型（継ぐ）。"""
        if usage.node.get("type_name"):
            return self._resolve(self.defs, usage.node.get("type_name"), usage.unit, usage.ancestors)
        if depth > 8:
            return None
        for r in usage.node.get("redefines") or []:
            base = self._resolve(self.usages, r.get("target"), usage.unit, usage.ancestors)
            if base is not None and base is not usage:
                return self.definition_of(base, depth + 1)
        return None

    def inherited_definition_name(self, usage: Row, depth: int = 0) -> Optional[str]:
        """表の definition の値: モデルの定義の qname、標準ライブラリの名前、どちらでもなければ既定の型
        （型を書いていない・型が見つからないとき。Pilot は解決できない型も既定の型にする）。"""
        d = self.definition_of(usage)
        if d is not None:
            return _display_qname(d.qname)
        if usage.node.get("type_name"):
            library = self.library_definition(usage)
            if library:
                return library
        elif depth <= 8:
            for r in usage.node.get("redefines") or []:
                base = self._resolve(self.usages, r.get("target"), usage.unit, usage.ancestors)
                if base is not None and base is not usage:
                    return self.inherited_definition_name(base, depth + 1)
        return DEFAULT_DEFINITION.get(_row_type(usage.node))

    def library_definition(self, usage: Row) -> Optional[str]:
        """モデルに無い型の名前を、標準ライブラリの名前として解決する（`Requirements::PerformanceRequirementCheck`）。"""
        from . import library_index

        reference = str(usage.node.get("type_name") or "")
        segs = _segments(reference)
        if not segs:
            return None
        if len(segs) > 1:
            return reference if library_index.resolve_qualified_name("::".join(segs)) else None
        names = _named(usage.ancestors)
        members, recursive, _ = self._imported(["::".join(names[:i]) for i in range(len(names), -1, -1)])
        for package in library_index.packages_defining(segs[0], limit=10):
            if package in members or any(package == r or package.startswith(r + "::") for r in recursive):
                return f"{package}::{segs[0]}"
        return None

    def _link(self) -> None:
        for kind, node, unit, prefix, ancestors in self.relations:
            name = node.get("name") or ""
            if kind == "satisfy":
                declares = bool(node.get("declaresRequirement"))
            else:
                # `verify r;`・`verify r : R;` は既存の要求の参照。`verify requirement r ...;` は要求の宣言
                # （名前が同じでも、既存の要求を指さない。Pilot も同じ）
                from .antlr_transformer import extra_of

                declares = not extra_of(node, "referenceForm")
            if declares:
                usage = None
                definition = self._resolve(self.defs, node.get("type_name"), unit, ancestors)
                if definition is None and not node.get("type_name"):
                    for r in node.get("redefines") or []:
                        base = self._resolve(self.usages, r.get("target"), unit, ancestors)
                        if base is not None:
                            definition = self.definition_of(base)
                            break
            else:
                usage = self._resolve(self.usages, name, unit, ancestors) if name else None
                if node.get("type_name"):
                    # `verify massCheck : MassLimitRequirement;`: 型を書いた参照は、その型の定義の行に付く
                    definition = self._resolve(self.defs, node.get("type_name"), unit, ancestors)
                else:
                    definition = self.definition_of(usage) if usage else None
            rows = self._rows_for(usage, definition)
            if not rows:
                continue
            # 対象のファイルの関係が、ほかのファイルの要求を指すとき、その要求も行にする（Pilot と同じく、
            # 使用の型の定義があれば定義を、無ければ使用を）
            if unit.path in self.targets and not any(id(r.node) in self.rows for r in rows):
                extra = definition if definition is not None else usage
                if extra is not None:
                    self.rows[id(extra.node)] = extra
            relation = {"text": prefix + _text(unit, node), "path": unit.path,
                        "line": unit.ranges.get(id(node), {}).get("start_line", 0)}
            for r in rows:
                if id(r.node) in self.rows:
                    (r.satisfied_by if kind == "satisfy" else r.verified_by).append(relation)

    @staticmethod
    def _is_doc(unit: Unit, node: Dict) -> bool:
        """`doc /* ... */` か（AST はただのコメント `/* ... */` も documentation にする。Pilot の doc は前者だけ）。"""
        r = unit.ranges.get(id(node))
        if not r or not unit.text:
            return True
        return unit.text[r["start_offset"]:r["start_offset"] + 3] == "doc"

    # ---------------------------------------------------------------- 結果

    def requirement_rows(self) -> List[Row]:
        """行。ファイルの順（units の順）、ファイルの中は出てくる順。"""
        order = {id(u): i for i, u in enumerate(self.units)}
        position: Dict[int, int] = {}
        for unit in self.units:
            for i, (node, _) in enumerate(_walk(unit.ast)):
                position[id(node)] = i
        return sorted(self.rows.values(), key=lambda r: (order[id(r.unit)], position.get(id(r.node), 0)))

    def to_dict(self) -> Dict[str, Any]:
        rows = []
        for r in self.requirement_rows():
            entry: Dict[str, Any] = {"name": row_name(r.node), "qname": _display_qname(r.qname)}
            if r.node.get("shortName"):
                entry["shortName"] = _bare(r.node["shortName"])
            entry["kind"] = r.kind
            if r.kind == "usage":
                definition = self.inherited_definition_name(r)
                if definition:
                    entry["definition"] = definition
            doc = next((c.get("body") for c in r.node.get("children") or []
                        if isinstance(c, dict) and c.get("type") == "documentation" and (c.get("body") or "").strip()
                        and self._is_doc(r.unit, c)), None)
            if doc:
                entry["doc"] = _doc(doc)
            entry.update({"path": r.unit.path, "line": _line_of_name(r.unit, r.node),
                          "satisfiedBy": r.satisfied_by, "verifiedBy": r.verified_by})
            rows.append(entry)
        return {"requirements": rows, "allocations": self.allocations,
                "summary": {"requirements": len(rows),
                            "notSatisfied": [q["name"] for q in rows if not q["satisfiedBy"]],
                            "notVerified": [q["name"] for q in rows if not q["verifiedBy"]]}}


def unit_from_text(path: str, text: str) -> Unit:
    """テキストをエラー回復つきでパースして Unit にする（MCP の lint と同じ木）。"""
    from .antlr_transformer import parse_sysml_with_semantic_model_recovering

    ast, model, _ = parse_sysml_with_semantic_model_recovering(text)
    ranges = {id(entry["node"]): entry["source_range"] for entry in model.get("nodes", {}).values()
              if entry.get("node") is not None and entry.get("source_range")} if model else {}
    return Unit(path=path, ast=ast, text=text, ranges=ranges)
