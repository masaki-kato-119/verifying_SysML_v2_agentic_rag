"""コメントと書式を保った編集（F5、MODELING_FEATURE_PLAN.md §2）。

LLM や人の変更を、元のテキストの書式とコメントを保ったまま、最小の差分のテキストにする。全体を書き直さない。

- `merge_text(old, new)`: 書き直されたテキスト（LLM は書式を変えたり、コメントを落としたりする）から、元との違い
  だけを取り込む。文（`;`・`{`・`}` で終わるまとまり）ごとに対応を取り、トークンの変わらない文は元の文字の並びの
  まま残す。結果のトークンの列は、いつも `new` と同じ。字句だけを見るので、構文エラーのあるテキストでも使える。
- `apply_changes(files, changes)`: 要素ごとの変更（足す・消す・置き換える・名前を変える・動かす）を当てる。要素は
  意味モデルの id（`$root::Pump::level`）か修飾名（`Pkg::Pump::level`）で指す。変更はどれも元のテキストに対する
  もので、順番によらない。名前の変更は、その要素を指す参照を（ほかのファイルでも）名前解決で確かめて直す。

コメントの扱い: 要素のすぐ上（空行をはさまない）の `//` のコメントと、同じ行の後ろのコメントは、その要素のもの。
消す・動かすときは一緒に扱う。空行で離れたコメントは残す。新しく足す行だけ、元のファイルの字下げで書く。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from antlr4 import InputStream

from .antlr.generated.SysMLMinLexer import SysMLMinLexer
from .antlr_transformer import (
    parse_sysml_with_semantic_model,
    parse_sysml_with_semantic_model_recovering,
)
from .scope_resolver import (
    FOUND,
    LAMBDA_TYPES,
    UNKNOWN,
    Scope,
    ScopeResolver,
    _declared_names,
    _merge,
    _unquote,
)
from .syntax_hints import RESERVED_WORDS

DEFAULT_INDENT = "    "
# 対応を総当たりで探す大きさの上限（文の数の積）。超えたら、対応の無いまとまりとして置き換える
_MAX_TABLE = 250_000
_NAME = (SysMLMinLexer.ID, SysMLMinLexer.QUOTED_NAME)
# 名前の直後に来れば、その名前は参照ではなく宣言
_AFTER_DECLARED_NAME = {
    ":", ":>", ":>>", "::>", "=>", "defined", "typed", "specializes", "subsets", "redefines", "references", "crosses",
}
# 名前の直前に来れば、その名前は参照（`part x : Vehicle crosses y;` の Vehicle）
_BEFORE_REFERENCE = {
    ":", ":>", ":>>", "::>", "=>", "~", "=", ":=", "by", "specializes", "subsets", "redefines", "references", "crosses",
}


class EditError(Exception):
    """変更を当てられない（対象が無い・変更どうしが重なる・当てると構文エラーになる、など）。"""


# ---------------------------------------------------------------- 字句

@dataclass(frozen=True)
class Token:
    kind: int
    text: str
    start: int
    end: int  # 終わりの次の位置


def tokenize(text: str) -> List[Token]:
    """読み飛ばされるもの（空白・コメント）を除いたトークンの列。"""
    lexer = SysMLMinLexer(InputStream(text))
    lexer.removeErrorListeners()
    return [Token(t.type, t.text, t.start, t.stop + 1) for t in lexer.getAllTokens()]


def _matching_braces(tokens: Sequence[Token]) -> Dict[int, int]:
    """`{` と `}` の対応（トークンの番号。両方向）。"""
    pairs: Dict[int, int] = {}
    stack = []
    for i, t in enumerate(tokens):
        if t.text == "{":
            stack.append(i)
        elif t.text == "}" and stack:
            pairs[i] = stack.pop()
            pairs[pairs[i]] = i
    return pairs


def _newline_of(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def _with_newlines(text: str, newline: str) -> str:
    return text.replace("\r\n", "\n").replace("\n", newline)


def _plain(token: Token) -> str:
    """書式だけの違い（改行の種類、`/* ... */` の中の字下げ）を無視して比べるための形。"""
    text = token.text.replace("\r\n", "\n")
    if token.kind == SysMLMinLexer.DOC_COMMENT:
        text = "\n".join(line.strip() for line in text.split("\n"))
    return text


def _comments(trivia: str) -> List[str]:
    return [line.strip() for line in trivia.split("\n") if line.strip()]


# ---------------------------------------------------------------- 文の単位

@dataclass
class Unit:
    """文のまとまり。lead + body + tail を並べると元のテキストになる。"""
    tokens: List[Token]
    lead: str = ""  # 前の行の終わりからこの文まで（改行・上のコメント・字下げ）
    tail: str = ""  # 同じ行の後ろ（コメント）
    depth: int = 0  # 囲む `{` の数（`}` は、対になる `{` と同じ）

    @property
    def key(self) -> Tuple[str, ...]:
        return tuple(_plain(t) for t in self.tokens)

    @property
    def closes(self) -> bool:
        return self.tokens[0].text == "}"


def _units(text: str) -> Tuple[List[Unit], str]:
    """テキストを文に分ける。戻り値は (文, 最後の文の後ろ)。"""
    units: List[Unit] = []
    current: List[Token] = []
    depth = 0

    def finish():
        nonlocal current
        if current:
            units.append(Unit(current, depth=depth - (current[-1].text == "{")))
            current = []

    for t in tokenize(text):
        if t.text == "}":
            finish()
            depth = max(depth - 1, 0)
        elif t.text == "{":
            depth += 1
        current.append(t)
        if t.text in ("{", "}", ";") or t.kind == SysMLMinLexer.DOC_COMMENT:
            finish()
    finish()
    position = 0
    for i, u in enumerate(units):
        gap = text[position:u.tokens[0].start]
        # `\r\n` の `\r` も改行の側に入れる
        cut = re.search(r"\r?\n", gap)
        if i and cut:
            units[i - 1].tail, gap = gap[:cut.start()], gap[cut.start():]
        u.lead = gap
        position = u.tokens[-1].end
    rest = text[position:]
    cut = re.search(r"\r?\n", rest)
    if units and cut:
        units[-1].tail, rest = rest[:cut.start()], rest[cut.start():]
    return units, rest


class _Indent:
    """ファイルの字下げ（深さ → 行頭の空白）。"""

    def __init__(self, units: Sequence[Unit]):
        self.seen: Dict[int, str] = {}
        for i, u in enumerate(units):
            if "\n" in u.lead or i == 0:
                space = u.lead.rsplit("\n", 1)[-1]
                if not space.strip():
                    self.seen.setdefault(u.depth, space)
        self.unit = DEFAULT_INDENT
        for depth, space in sorted(self.seen.items()):
            outer = self.seen.get(depth - 1)
            if outer is not None and space.startswith(outer) and len(space) > len(outer):
                self.unit = space[len(outer):]
                break

    def of(self, depth: int) -> str:
        if depth in self.seen:
            return self.seen[depth]
        below = [d for d in self.seen if d < depth]
        base = max(below) if below else 0
        return self.seen.get(base, "") + self.unit * (depth - base)


def _reindented_lead(lead: str, indent: str) -> str:
    """改行のある lead の、コメントと空行を保って字下げをそろえる。"""
    if "\n" not in lead:
        return lead
    first, *middle, last = lead.split("\n")
    out = [first]
    for line in middle:
        end = "\r" if line.endswith("\r") else ""
        out.append((indent + line.strip() if line.strip() else "") + end)
    last = last.strip()  # `//* ... */ part a;` のように、同じ行の前にコメントがあるとき
    return "\n".join([*out, indent + (last + " " if last else "")])


def _reindented_body(body: str, tokens: Sequence[Token], old_indent: str, indent: str) -> str:
    """文の 2 行目からの字下げを、1 行目と同じだけずらす。複数行の文字列の中は変えない。"""
    if "\n" not in body or old_indent == indent:
        return body
    base = tokens[0].start
    strings = [(t.start - base, t.end - base) for t in tokens if t.kind == SysMLMinLexer.STRING_LITERAL]
    out, position = [], 0
    for line in body.split("\n"):
        inside = any(start < position < end for start, end in strings)
        moved = line
        if position and line.strip() and not inside:
            moved = indent + (line[len(old_indent):] if line.startswith(old_indent) else line.lstrip(" \t"))
        out.append(moved)
        position += len(line) + 1
    return "\n".join(out)


# ---------------------------------------------------------------- 書き直しの取り込み

def _matches(a: Sequence, b: Sequence) -> List[Tuple[int, int]]:
    """a と b の対応（番号の組の、どちらも増える列）。両方に 1 回だけ出るものを先に対応させる。"""
    out: List[Tuple[int, int]] = []
    work = [(0, len(a), 0, len(b))]
    while work:
        a0, a1, b0, b1 = work.pop()
        while a0 < a1 and b0 < b1 and a[a0] == b[b0]:
            out.append((a0, b0))
            a0, b0 = a0 + 1, b0 + 1
        while a0 < a1 and b0 < b1 and a[a1 - 1] == b[b1 - 1]:
            a1, b1 = a1 - 1, b1 - 1
            out.append((a1, b1))
        if a0 == a1 or b0 == b1:
            continue
        anchors = _anchors(a, a0, a1, b, b0, b1)
        if anchors:
            starts = [(a0, b0)] + [(i + 1, j + 1) for i, j in anchors]
            ends = anchors + [(a1, b1)]
            out.extend(anchors)
            work.extend((s[0], e[0], s[1], e[1]) for s, e in zip(starts, ends))
        elif (a1 - a0) * (b1 - b0) <= _MAX_TABLE:
            out.extend(_longest_common(a, a0, a1, b, b0, b1))
    return sorted(out)


def _anchors(a, a0, a1, b, b0, b1) -> List[Tuple[int, int]]:
    """どちらにも 1 回だけ出るものの、順の合う最長の列。"""
    def once(items, lo, hi):
        seen: Dict[object, Optional[int]] = {}
        for i in range(lo, hi):
            seen[items[i]] = None if items[i] in seen else i
        return seen

    in_b = once(b, b0, b1)
    pairs = [(i, in_b[k]) for k, i in once(a, a0, a1).items() if i is not None and in_b.get(k) is not None]
    pairs.sort()
    best: List[int] = []  # 長さ k+1 の列の最後の組の番号
    previous: List[Optional[int]] = []
    for n, (_, j) in enumerate(pairs):
        lo, hi = 0, len(best)
        while lo < hi:
            mid = (lo + hi) // 2
            if pairs[best[mid]][1] < j:
                lo = mid + 1
            else:
                hi = mid
        previous.append(best[lo - 1] if lo else None)
        best[lo:lo + 1] = [n]
    out = []
    at = best[-1] if best else None
    while at is not None:
        out.append(pairs[at])
        at = previous[at]
    return out[::-1]


def _longest_common(a, a0, a1, b, b0, b1) -> List[Tuple[int, int]]:
    n, m = a1 - a0, b1 - b0
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            same = a[a0 + i] == b[b0 + j]
            table[i][j] = table[i + 1][j + 1] + 1 if same else max(table[i + 1][j], table[i][j + 1])
    out = []
    i = j = 0
    while i < n and j < m:
        if a[a0 + i] == b[b0 + j]:
            out.append((a0 + i, b0 + j))
            i, j = i + 1, j + 1
        elif table[i + 1][j] >= table[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


_SIGNATURE_END = {":", ":>", ":>>", "::>", "=", ":=", "{", ";", "[", "("}


def _signature(u: Unit) -> Tuple[str, ...]:
    """書き換えた文の対応を取るための、文の前半（`attribute level`）。"""
    out = []
    for t in u.tokens:
        if t.text in _SIGNATURE_END and out:
            break
        out.append(t.text)
    return tuple(out)


def _slice(text: str, u: Unit) -> str:
    return text[u.tokens[0].start:u.tokens[-1].end]


def _inner_comments(text: str, u: Unit) -> List[str]:
    out = []
    for a, b in zip(u.tokens, u.tokens[1:]):
        out += _comments(text[a.end:b.start])
    return out


def _changed_body(old: str, a: Unit, new: str, b: Unit) -> str:
    """書き換えた文: 前と後ろの同じトークンは元の並びのまま、間だけ新しいものにする。"""
    x, y = a.tokens, b.tokens
    limit = min(len(x), len(y))
    head = 0
    while head < limit and x[head].text == y[head].text:
        head += 1
    back = 0
    while back < limit - head and x[-1 - back].text == y[-1 - back].text:
        back += 1
    if head + back == 0:
        return _slice(new, b)
    new_from = y[head - 1].end if head else y[0].start
    new_to = y[len(y) - back].start if back else y[-1].end
    middle = new[new_from:new_to]
    if head + back == len(y):  # 間のトークンを消しただけ
        old_gap = old[x[len(x) - back - 1].end:x[len(x) - back].start] if back else ""
        middle = old_gap if head and back else middle
    before = old[x[0].start:x[head - 1].end] if head else ""
    after = old[x[len(x) - back].start:x[-1].end] if back else ""
    return before + middle + after


def merge_text(old: str, new: str) -> str:
    """`new` のうち、`old` と違うところだけを取り込んだテキスト（書式とコメントは `old` のもの）。

    戻り値のトークンの列は `new` と同じ。トークンに違いが無く、`new` に新しいコメントも無ければ `old` のまま。
    `old` にだけあるコメントは、対応する文が残っていれば残す。
    """
    newline = _newline_of(old)
    new = _with_newlines(new, newline)
    a_units, a_rest = _units(old)
    b_units, b_rest = _units(new)
    if not a_units or not b_units:
        return new if [u.key for u in a_units] != [u.key for u in b_units] else old
    indent = _Indent(a_units)
    pairs = dict((j, i) for i, j in _matches([u.key for u in a_units], [u.key for u in b_units]))
    pairs.update(_pair_changed(a_units, b_units, pairs))

    out: List[str] = []
    before: Optional[int] = -1  # 直前に出した文の、元の番号（新しい文なら None）
    spaces_at: Dict[int, str] = {}  # 深さ → 近くの元の文の字下げ
    done = 0  # ここまでの元の文は、出したか消した
    for j, b in enumerate(b_units):
        i = pairs.get(j)
        b_indent = b.lead.rsplit("\n", 1)[-1]
        i_lead = a_units[i].lead if i is not None else ""
        if "\n" in i_lead and not i_lead.rsplit("\n", 1)[1].strip():
            spaces_at[b.depth] = i_lead.rsplit("\n", 1)[1]
        space = spaces_at.get(b.depth, indent.of(b.depth))
        new_lead = _reindented_lead(b.lead, space) if j or "\n" in b.lead else b.lead
        if i is None:
            if before is not None and before >= 0 and "\n" not in new_lead and "\n" in a_units[before].tail:
                new_lead = newline + space
            body = _slice(new, b)
            if "\n" in b.lead or j == 0:
                body = _reindented_body(body, b.tokens, b_indent if not b_indent.strip() else "", space)
            lead, tail = new_lead, b.tail
            if j == 0 and a_units[0].lead.strip():
                lead = a_units[0].lead + new_lead  # ファイルの先頭のコメントは残す
        else:
            a = a_units[i]
            same = a.key == b.key
            body = _slice(old, a) if same else _changed_body(old, a, new, b)
            if same and not set(_inner_comments(new, b)) <= set(_inner_comments(old, a)):
                body = _slice(new, b)
            lead = a.lead
            if i != done:  # 前にあった文を消した
                lead = _kept_comments(a_units[done:i], newline) + lead
                spaces = [u.lead for u in a_units[done:i] if not _comments(u.lead)]
                widest = max(spaces, key=lambda x: x.count("\n"), default="")
                if not _comments(lead) and widest.count("\n") > lead.count("\n") >= 1 and not b.closes \
                        and before != -1:
                    lead = widest.rsplit("\n", 1)[0] + "\n" + lead.rsplit("\n", 1)[1]  # 前の空行は残す
                if before == -1 and j == 0:
                    lead = a_units[0].lead if not _comments(a_units[0].lead) else lead.lstrip("\r\n")
            if before != i - 1 and "\n" not in lead and "\n" in new_lead:
                lead = new_lead
            if not set(_comments(b.lead)) <= set(_comments(lead)):
                lead = new_lead
            tail = b.tail if not set(_comments(b.tail)) <= set(_comments(a.tail)) else a.tail
            done = i + 1
        if out and "\n" not in lead and "//" in out[-1] and _ends_in_line_comment(out[-1]):
            lead = newline + space + lead.strip()
        out += [lead, body, tail]
        before = i
    if done < len(a_units):
        a_rest = _kept_comments(a_units[done:], newline) + a_rest
    extra = [c for c in _comments(b_rest) if c not in _comments(a_rest)]
    out.append(b_rest if extra else a_rest)
    merged = "".join(out)
    if [_plain(t) for t in tokenize(merged)] != [_plain(t) for t in tokenize(new)]:
        raise EditError("書き直しを取り込めませんでした（結果のトークンが合わない）")
    return merged


def _ends_in_line_comment(trivia: str) -> bool:
    last = trivia.rsplit("\n", 1)[-1].strip()
    return last.startswith("//") and not (last.startswith("//*") and last.endswith("*/"))


def _kept_comments(removed: Sequence[Unit], newline: str) -> str:
    """消した文の上のコメントのうち、空行で離れていたもの（節の見出しなど）は残す。"""
    out = ""
    for u in removed:
        lines = u.lead.split("\n")
        blank = [n for n, line in enumerate(lines[1:-1], 1) if not line.strip()]
        if blank and any(line.strip() for line in lines[1:blank[-1]]):
            out += "\n".join(lines[:blank[-1]]).rstrip("\r") + newline
    return out[:-len(newline)] if out else out


def _pair_changed(a_units: Sequence[Unit], b_units: Sequence[Unit], pairs: Dict[int, int]) -> Dict[int, int]:
    """対応の無いまとまりどうしで、書き換えた文（前半が同じ文）を対応させる。"""
    out: Dict[int, int] = {}
    anchors = [(-1, -1)] + sorted((i, j) for j, i in pairs.items()) + [(len(a_units), len(b_units))]
    for (i0, j0), (i1, j1) in zip(anchors, anchors[1:]):
        a_part, b_part = a_units[i0 + 1:i1], b_units[j0 + 1:j1]
        if not a_part or not b_part:
            continue
        found = _matches([_signature(u) for u in a_part], [_signature(u) for u in b_part])
        if not found and len(a_part) == len(b_part) == 1 and a_part[0].tokens[0].text == b_part[0].tokens[0].text:
            found = [(0, 0)]
        out.update((j0 + 1 + j, i0 + 1 + i) for i, j in found)
    return out


# ---------------------------------------------------------------- 要素の範囲

@dataclass
class Member:
    """本体の中の 1 つの宣言の範囲（`then` などの前置きと、終わりの `;` を含む）。"""
    first: int  # トークンの番号
    last: int


class ModelText:
    """1 つのファイルのテキスト・トークン・意味モデル。"""

    def __init__(self, name: str, text: str):
        self.name = name
        self.text = text
        self.newline = _newline_of(text)
        self.ast, self.model = parse_sysml_with_semantic_model(text)
        self.broken = self.ast.get("message") if self.ast.get("type") == "error" else None
        if self.broken is not None:
            self.ast, self.model, _ = parse_sysml_with_semantic_model_recovering(text)
        self.nodes: Dict[str, Dict] = self.model["nodes"]
        self.tokens = tokenize(text)
        self.braces = _matching_braces(self.tokens)
        self.at_start = {t.start: i for i, t in enumerate(self.tokens)}
        self.at_end = {t.end: i for i, t in enumerate(self.tokens)}
        self.indent = _Indent(_units(text)[0])

    def error(self, message: str) -> EditError:
        return EditError(f"{self.name}: {message}" if self.name else message)

    def find(self, target: str) -> str:
        """要素の id か修飾名から、意味モデルの id。"""
        names = [target, f"$root::{target}"]
        root = self.nodes.get("$root", {})
        if root.get("type") == "package" and root.get("name"):
            if target == root["name"]:
                names.append("$root")
            elif target.startswith(root["name"] + "::"):
                names.append("$root" + target[len(root["name"]):])
        for name in names:
            if name in self.nodes:
                return name
        raise self.error(f"要素 '{target}' がありません")

    def span(self, node_id: str) -> Tuple[int, int]:
        """要素のトークンの範囲（最初と最後の番号）。"""
        r = self.nodes[node_id]["source_range"]
        first = self.at_start.get(r["start_offset"]) if r else None
        last = self.at_end.get(r["end_offset"] + 1) if r else None
        if first is None or last is None or last < first:
            raise self.error(f"要素 '{node_id}' のテキストの範囲が分かりません")
        return first, last

    def member(self, node_id: str) -> Member:
        """消す・動かす・置き換えるときの範囲。"""
        if node_id == "$root" and self.nodes[node_id]["type"] != "package":
            raise self.error("ファイル全体は、要素として変更できません")
        first, last = self.span(node_id)
        while first > 0 and not self._ends_member(first - 1):
            first -= 1
        while not self._ends_member(last):
            last += 1
            if last >= len(self.tokens):
                raise self.error(f"要素 '{node_id}' の終わりが分かりません")
            if self.tokens[last].text == "{" and last in self.braces:
                last = self.braces[last]
        if last + 1 < len(self.tokens) and self.tokens[last].text == "}" and self.tokens[last + 1].text == ";":
            last += 1
        member = Member(first, last)
        self._check_alone(node_id, member)
        return member

    def _ends_member(self, i: int) -> bool:
        return self.tokens[i].text in ("{", "}", ";") or self.tokens[i].kind == SysMLMinLexer.DOC_COMMENT

    def _check_alone(self, node_id: str, member: Member) -> None:
        """範囲の中に、この要素の外の宣言（`first a then b` の片方など）が無いこと。"""
        start, end = self.tokens[member.first].start, self.tokens[member.last].end
        around = set()
        up: Optional[str] = node_id
        while up is not None:
            around.add(up)
            up = self.nodes[up]["parent_id"]
        inner = self.nodes[node_id]["source_range"]
        for other_id, other in self.nodes.items():
            r = other["source_range"]
            if not r or not other["name"] or other_id in around or not other["type"].endswith(("_def", "_usage")):
                continue
            inside_target = inner["start_offset"] <= r["start_offset"] and r["end_offset"] <= inner["end_offset"]
            if start <= r["start_offset"] and r["end_offset"] < end and not inside_target:
                raise self.error(f"要素 '{node_id}' は '{other_id}' と同じ文にあるので、単独では変更できません")

    def outer_range(self, member: Member) -> Tuple[int, int]:
        """要素と、その要素のコメント（すぐ上と、同じ行の後ろ）の範囲。行をまるごと占めるなら行頭から改行まで。"""
        start, end = self.tokens[member.first].start, self.tokens[member.last].end
        before = self.tokens[member.first - 1].end if member.first else 0
        after = self.tokens[member.last + 1].start if member.last + 1 < len(self.tokens) else len(self.text)
        lead, trail = self.text[before:start], self.text[end:after]
        own_line = ("\n" in lead or not member.first) and not lead.rsplit("\n", 1)[-1].strip()
        ends_line = "\n" in trail or member.last + 1 == len(self.tokens)
        if ends_line:
            end += len(trail.split("\n", 1)[0].rstrip("\r"))
        if not (own_line and ends_line):
            if ends_line and not own_line:
                start -= len(lead) - len(lead.rstrip(" \t"))
            elif "\n" not in trail and not own_line:
                start -= len(lead) if not lead.strip() else 0
            else:
                end += len(trail) if not trail.strip() else 0
            return start, end
        lines = lead.split("\n")
        start -= len(lines[-1])
        first_line = 1 if member.first else 0  # 0 行目は、前の要素と同じ行の残り
        for line in reversed(lines[first_line:-1]):
            if not line.strip():
                break
            start -= len(line) + 1
        newline = self.text.find("\n", end)
        if newline >= 0:
            return start, newline + 1
        # 改行で終わらないファイルの最後の要素（改行の種類が混ざったファイルもある）
        above = self.text[:start]
        for ending in ("\r\n", "\n"):
            if above.endswith(ending):
                start -= len(ending)
                break
        return start, len(self.text)

    def body(self, node_id: str) -> Tuple[Optional[int], int]:
        """本体の (`{` の番号, `}` の番号)。本体が無ければ (None, 終わりの `;` の番号)。"""
        first, last = self.span(node_id)
        while not self._ends_member(last):
            last += 1
            if last >= len(self.tokens):
                raise self.error(f"要素 '{node_id}' に本体を付けられません")
        if self.tokens[last].text == "}" and last in self.braces and self.braces[last] >= first \
                and not (last + 1 < len(self.tokens) and self.tokens[last + 1].text == ";"):
            return self.braces[last], last
        if self.tokens[last].text == "}" and last + 1 < len(self.tokens):
            last += 1
        if self.tokens[last].text != ";":
            raise self.error(f"要素 '{node_id}' に本体を付けられません")
        return None, last

    def members_between(self, first: int, stop: int) -> List[Member]:
        """トークンの範囲（本体の中、またはファイル全体）の宣言。"""
        out, start, i = [], first, first
        while i < stop:
            if self.tokens[i].text == "{" and i in self.braces:
                i = self.braces[i]
                if i + 1 < stop and self.tokens[i + 1].text == ";":
                    i += 1
            if self._ends_member(i):
                out.append(Member(start, i))
                start = i + 1
            i += 1
        return out

    def line_indent(self, i: int) -> Optional[str]:
        """トークンが行の最初にあれば、その行頭の空白。"""
        line = self.text[:self.tokens[i].start].rsplit("\n", 1)[-1]
        return line if not line.strip() else None


# ---------------------------------------------------------------- 足す要素の書式

def format_element(text: str, indent: str, unit: str = DEFAULT_INDENT, newline: str = "\n") -> str:
    """足す要素のテキストを、決まった字下げで書く（最初の行の字下げも付ける。最後の改行は付けない）。

    改行の位置は変えない。文の最初の行は `{` の深さで、文の続きの行は 1 段深く書く。
    """
    text = _with_newlines(text, "\n").strip("\n").rstrip()
    text = text.lstrip() if "\n" not in text else text
    tokens = tokenize(text)
    if not tokens:
        raise EditError("足す要素のテキストが空です")
    out: List[str] = []
    position = depth = 0
    k = 0
    fresh = True  # 次のトークンは文の始まり
    held = None  # 複数行のトークン（コメント・文字列）の途中なら、そのトークンと、字下げのずれ
    for line in text.split("\n"):
        end = position + len(line)
        if held is not None:
            token, shift = held
            if token.kind == SysMLMinLexer.STRING_LITERAL:
                out.append(line)
            else:
                stripped = line.lstrip(" \t")
                width = len(line) - len(stripped)
                out.append((" " * max(width + shift, 0) if "\t" not in unit else indent + unit * depth + " ") + stripped
                           if stripped else "")
        elif not line.strip():
            out.append("")
        else:
            first = tokens[k] if k < len(tokens) and tokens[k].start < end else None
            level = depth - 1 if first is not None and first.text == "}" else depth
            if not fresh and first is not None and first.text not in ("{", "}"):
                level += 1
            prefix = indent + unit * max(level, 0)
            out.append((prefix + line.strip()))
        shift = len(out[-1]) - len(line.rstrip()) if held is None else held[1]
        held = None
        while k < len(tokens) and tokens[k].start < end:
            t = tokens[k]
            depth += (t.text == "{") - (t.text == "}")
            fresh = t.text in ("{", "}", ";") or t.kind == SysMLMinLexer.DOC_COMMENT
            k += 1
        if k and tokens[k - 1].end > end:
            held = (tokens[k - 1], shift)
        position = end + 1
    return newline.join(out)


# ---------------------------------------------------------------- 変更

@dataclass
class Edit:
    """元のテキストの [start, end) を new にする。"""
    start: int
    end: int
    new: str
    change: int  # 変更の番号


@dataclass
class EditResult:
    files: Dict[str, str]
    edits: Dict[str, List[Edit]] = field(default_factory=dict)
    # 名前の変更で、変えた要素への参照か確かめられなかった所 [{file, line, text}]
    unverified: List[Dict] = field(default_factory=list)


def _insertion(m: ModelText, parent: str, text: str, after: Optional[str], before: Optional[str],
               change: int) -> Edit:
    """本体の中（before・after が無ければ最後）に要素を足す。"""
    parent_id = m.find(parent)
    whole_file = parent_id == "$root" and m.nodes[parent_id]["type"] != "package"
    if whole_file:
        opening, closing = None, len(m.tokens)
        members = m.members_between(0, closing)
        indent = ""
    else:
        opening, closing = m.body(parent_id)
        owner = m.line_indent(m.member(parent_id).first)
        if owner is None:
            owner = m.text[:m.tokens[m.span(parent_id)[0]].start].rsplit("\n", 1)[-1]
            owner = owner[:len(owner) - len(owner.lstrip())]
        members = m.members_between(opening + 1, closing) if opening is not None else []
        spaces = [m.line_indent(x.first) for x in members]
        indent = next((s for s in spaces if s is not None), owner + m.indent.unit)
    new = format_element(text, indent, m.indent.unit, m.newline)
    if after is not None or before is not None:
        sibling = m.member(m.find(after if after is not None else before))
        at = next((n for n, x in enumerate(members) if (x.first, x.last) == (sibling.first, sibling.last)), None)
        if at is None:
            raise m.error(f"'{after or before}' は '{parent}' の直下の要素ではありません")
        at += after is not None
    else:
        at = len(members)

    if opening is None and not whole_file:  # `part a;` → `part a { ... }`
        semicolon = m.tokens[closing]
        start = m.tokens[closing - 1].end if not m.text[m.tokens[closing - 1].end:semicolon.start].strip() \
            else semicolon.start
        return Edit(start, semicolon.end, f" {{{m.newline}{new}{m.newline}{owner}}}", change)

    blank = m.newline if _blank_between(m, members, at) else ""
    if at < len(members) and m.line_indent(members[at].first) is not None:  # 次の要素の行の上
        start, _ = m.outer_range(members[at])
        return Edit(start, start, new + m.newline + blank, change)
    if at < len(members):
        start = m.tokens[members[at].first].start
        return Edit(start, start, new.strip() + (" " if "\n" not in new else m.newline + indent), change)
    # 最後に足す
    if whole_file:
        end = len(m.text)
        separator = "" if not m.text or m.text.endswith("\n") else m.newline
        return Edit(end, end, separator + blank + new + m.newline, change)
    close = m.tokens[closing]
    previous_end = m.tokens[closing - 1].end
    gap = m.text[previous_end:close.start]
    if "\n" in gap:
        start = close.start - len(gap.rsplit("\n", 1)[-1])
        if gap.rsplit("\n", 1)[-1].strip():  # `}` の前に同じ行のコメント
            start = close.start
            return Edit(start, start, m.newline + new + m.newline + owner, change)
        return Edit(start, start, blank + new + m.newline, change)
    if members and "\n" not in new:  # 1 行に書いた本体
        return Edit(previous_end, previous_end, " " + new.strip(), change)
    return Edit(previous_end, close.start, m.newline + new + m.newline + owner, change)


def _blank_between(m: ModelText, members: Sequence[Member], at: int) -> bool:
    """足す所の近くの要素が、空行で区切られているか。"""
    def blank(n: int) -> bool:
        gap = m.text[m.tokens[members[n].last].end:m.tokens[members[n + 1].first].start]
        return any(not line.strip() for line in gap.split("\n")[1:-1])

    if 0 < at < len(members):
        return blank(at - 1)
    if len(members) < 2:
        return False
    return blank(0) if at == 0 else blank(len(members) - 2)


def _deletion(m: ModelText, member: Member, change: int) -> Edit:
    start, end = m.outer_range(member)
    text = m.text
    if (start == 0 or text[start - 1] == "\n") and end <= len(text) and text[end - 1:end] == "\n":
        # 前後とも空行か、本体の最初・最後なら、空行を 1 つ減らす
        above = text[:start].split("\n")[-2:-1]
        below = text[end:].split("\n", 1)[0]
        blank_above = bool(above) and not above[0].strip()
        opens = member.first == 0 or m.tokens[member.first - 1].text == "{"
        closes = member.last + 1 < len(m.tokens) and m.tokens[member.last + 1].text == "}"
        only_space_above = not text[m.tokens[member.first - 1].end if member.first else 0:start].strip()
        only_space_below = not text[end:m.tokens[member.last + 1].start].strip() if closes else True
        if not below.strip() and "\n" in text[end:] and (blank_above or opens and only_space_above):
            end = text.index("\n", end) + 1
        elif blank_above and (closes and only_space_below or member.last + 1 == len(m.tokens)):
            start = text.rindex("\n", 0, start - 1) + 1 if "\n" in text[:start - 1] else 0
    return Edit(start, end, "", change)


# ---------------------------------------------------------------- 名前の変更

def _quoted(name: str) -> str:
    """宣言や参照に書く形（識別子でない名前と予約語は引用符で囲む）。"""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) and name not in RESERVED_WORDS:
        return name
    return "'" + name + "'"


class _Names:
    """1 つのファイルの名前のトークンが、どの宣言を指すか。"""

    def __init__(self, m: ModelText, resolver: ScopeResolver):
        self.m = m
        self.resolver = resolver
        ranges = []
        for order, (node_id, entry) in enumerate(m.nodes.items()):
            r = entry["source_range"]
            if r:
                ranges.append((r["start_offset"], r["end_offset"], order, node_id))
        # 小さい範囲（同じなら深い節点）が先
        self.ranges = sorted(ranges, key=lambda x: (x[1] - x[0], -x[2]))
        self.declared = {i for i in (self.name_token(n) for n in m.nodes) if i is not None}

    def name_token(self, node_id: str) -> Optional[int]:
        """宣言の名前のトークン。名前が参照のもの（`perform x;` など）は None。"""
        entry = self.m.nodes[node_id]
        scope = self.resolver.element_of.get(id(entry["node"]))
        r = entry["source_range"]
        if scope is None or not r or not entry["name"] or scope.name != _unquote(entry["name"]) \
                or _borrowed_name(scope):
            return None
        first = self.m.at_start.get(r["start_offset"])
        for i in range(first if first is not None else len(self.m.tokens), len(self.m.tokens)):
            t = self.m.tokens[i]
            if t.start > r["end_offset"] or t.text in ("{", ";", "}"):
                break
            if t.kind in _NAME and _unquote(t.text) == scope.name and self._chain_start(i) == i \
                    and not (i and self.m.tokens[i - 1].text in ("<", "#", "@")):
                return i
        return None

    def _chain_start(self, i: int) -> int:
        tokens = self.m.tokens
        while i >= 2 and tokens[i - 1].text in ("::", ".") and (tokens[i - 2].kind in _NAME or tokens[i - 2].text == "$"):
            i -= 2
        return i

    def _is_declaration(self, i: int) -> bool:
        tokens = self.m.tokens
        if i in self.declared:
            return True
        after = tokens[i + 1].text if i + 1 < len(tokens) else ""
        before = tokens[i - 1].text if i else ""
        if self._chain_start(i) != i or before in _BEFORE_REFERENCE:
            return False
        if before == ",":  # `: A, B :> c` の B は参照、`connect (x ::> a, y ::> b)` の y は宣言
            return after in ("::>", "references")
        return after in _AFTER_DECLARED_NAME or (before, after) in (("<", ">"), ("for", "in"))

    def tokens_named(self, name: str) -> List[int]:
        """`name` と書かれた、宣言ではないトークン。"""
        return [i for i, t in enumerate(self.m.tokens)
                if t.kind in _NAME and _unquote(t.text) == name and not self._is_declaration(i)]

    def _context(self, i: int) -> Tuple[Scope, Optional[Scope], bool]:
        """(名前を探し始める名前空間, 除く宣言, 式の中だけの名前か)。"""
        token = self.m.tokens[i]
        name = _unquote(token.text)
        for start, end, _, node_id in self.ranges:
            if not start <= token.start <= end:
                continue
            node = self.m.nodes[node_id]["node"]
            if node.get("type") in LAMBDA_TYPES and name in _declared_names(node):
                return self.resolver.root, None, True
            owner = self.resolver.scope_of.get(id(node))
            if owner is None:
                continue
            element = self.resolver.element_of.get(id(node))
            if element is None:
                return owner, None, False
            first = self.m.at_start.get(start, i)
            for k in range(first, i):
                if self.m.tokens[k].text in ("{", "=", ":=", "(") and element.node is node:
                    return element, None, False  # 本体と値の式は、要素の内側から見る
            return owner, element, False
        return self.resolver.root, None, False

    def resolve(self, i: int) -> Tuple[str, List[Scope]]:
        """トークンの指す宣言（FOUND / NOT_FOUND / UNKNOWN と、その Scope）。"""
        tokens, resolver = self.m.tokens, self.resolver
        start = self._chain_start(i)
        context, exclude, local = self._context(start)
        if local:
            return "not_found", []
        if start and tokens[start - 1].text in ("(", ",") and i + 1 < len(tokens) and tokens[i + 1].text == "=":
            return UNKNOWN, []  # 名前付きの引数 `f(x = 1)`
        if start and tokens[start - 1].text in (".", "::", "->"):
            return UNKNOWN, []  # `f(x).y`、`a[1].b`
        if tokens[start].text == "$":
            status, scopes = FOUND, []
            name = _unquote(tokens[start + 2].text)
            scopes = [s for s in resolver.global_members if name in s.names()]
            status = FOUND if scopes else UNKNOWN
            start += 2
        else:
            name = _unquote(tokens[start].text)
            status, scopes = resolver._resolve_first(name, context, exclude)
            if status != FOUND and exclude is not None:  # 自分自身を指す `part def A :> A;`（循環の誤り）
                status, scopes = _merge([(status, scopes), resolver._resolve_first(name, context)])
        while start < i:
            if status != FOUND:
                return status, []
            separator, name = tokens[start + 1].text, _unquote(tokens[start + 2].text)
            step = resolver._chain_member if separator == "." else resolver._visible_from_outside
            status, scopes = _merge(step(resolver._dealias(s), name) for s in scopes)
            start += 2
        return status, scopes


def _name_tables(models: Sequence[ModelText]) -> List[_Names]:
    """各ファイルの名前の表。名前の解決は、判定するファイルごとに作る（最上位の import はファイルの中だけ）。"""
    return [_Names(m, ScopeResolver(m.ast, other_asts=[o.ast for o in models if o is not m])) for m in models]


def _borrowed_name(scope: Scope) -> Optional[str]:
    """名前がほかの要素のものなら、その要素への参照（`perform old;`・`:>> old`・メタデータの本体の `old = 1;`）。"""
    if scope.referenced:
        return scope.referenced
    node = scope.node or {}
    if not node.get("name"):
        redefined = [e.get("target") for e in node.get("redefines") or [] if isinstance(e, dict)]
        return redefined[0] if redefined and isinstance(redefined[0], str) else None
    owner = (scope.parent.node or {}) if scope.parent is not None else {}
    return node["name"] if owner.get("type") == "metadata_usage" and node.get("type") == "feature_usage" else None


def _follows(resolver: ScopeResolver, target_node: Dict, old: str) -> List[int]:
    """名前を変える要素と、その名前を引き継ぐ要素（名前の無い `:>> old` や `perform old;`）の節点の id。"""
    targets = {id(target_node)}
    pending: List[Scope] = []

    def walk(scope: Scope) -> None:
        for member in scope.members:
            node = member.node or {}
            if member.name == old and id(node) not in targets and _borrowed_name(member):
                pending.append(member)
            walk(member)

    for root in resolver.file_roots:
        walk(root)
    changed = True
    while changed:
        changed = False
        for scope in list(pending):
            status, found = resolver.resolve(_borrowed_name(scope), scope.parent or resolver.root, feature=True, exclude=scope)
            if status == FOUND and any(id(resolver._dealias(f).node) in targets for f in found):
                targets.add(id(scope.node))
                pending.remove(scope)
                changed = True
    return list(targets)


def _refers(scopes: Sequence[Scope], targets: Sequence[int]) -> bool:
    return any(s.node is not None and id(s.node) in targets for s in scopes)


def _rename(models: Sequence[ModelText], m: ModelText, target: str, new_name: str,
            change: int) -> Tuple[Dict[str, List[Edit]], List[Dict]]:
    node_id = m.find(target)
    node = m.nodes[node_id]["node"]
    tables = _name_tables(models)
    own = tables[[x is m for x in models].index(True)]
    at = own.name_token(node_id)
    if at is None:
        raise m.error(f"要素 '{target}' には、変えられる名前がありません")
    old = _unquote(m.tokens[at].text)
    new_name = _unquote(new_name)
    if not new_name or "'" in new_name or "\n" in new_name:
        raise m.error("新しい名前が正しくありません")
    if new_name == old:
        return {}, []
    scope = own.resolver.element_of[id(node)]
    siblings = [s for s in (scope.parent.members if scope.parent else []) if s is not scope]
    if any(new_name in s.names() for s in siblings):
        raise m.error(f"'{new_name}' は、同じ所にすでにあります")
    duplicated = any(s.name == old and not _borrowed_name(s) for s in siblings)

    written = _quoted(new_name)
    edits: Dict[str, List[Edit]] = {}
    unverified: List[Dict] = []

    def replace(x: ModelText, i: int) -> None:
        t = x.tokens[i]
        edits.setdefault(x.name, []).append(Edit(t.start, t.end, written, change))

    replace(m, at)
    for table in tables:
        x = table.m
        names = table.tokens_named(old)
        if not names:
            continue
        targets = _follows(table.resolver, node, old)
        for i in names:
            status, scopes = table.resolve(i)
            if status == FOUND and _refers(scopes, targets):
                if duplicated:  # どちらを指す参照か決まらない
                    raise m.error(f"'{old}' は同じ所に 2 つ以上あり、参照がどれを指すか決まりません")
                replace(x, i)
            elif status == UNKNOWN:
                line = x.text.count("\n", 0, x.tokens[i].start) + 1
                unverified.append({"file": x.name, "line": line, "text": x.text.split("\n")[line - 1].strip()[:200]})
    _check_capture(models, m, node_id, new_name, edits)
    return edits, unverified


def _check_capture(models: Sequence[ModelText], m: ModelText, node_id: str, new_name: str,
                   edits: Dict[str, List[Edit]]) -> None:
    """名前を変えたあと、変えた参照がすべて元の要素を指し、ほかの名前がこの要素を指すようにならないこと。"""
    changed = [ModelText(x.name, _apply(x.text, edits[x.name])) if x.name in edits else x for x in models]
    order = list(m.nodes).index(node_id)
    for x, y in zip(models, changed):
        if y.broken is not None and x.broken is None:
            raise m.error(f"'{new_name}' に変えると構文エラーになります: {y.broken}")
    own = changed[[x is m for x in models].index(True)]
    target = list(own.nodes.values())[order]["node"]
    for x, table in zip(models, _name_tables(changed)):
        shift, moved = 0, set()
        for e in sorted(edits.get(x.name, []), key=lambda e: e.start):
            moved.add(e.start + shift)
            shift += len(e.new) - (e.end - e.start)
        names = table.tokens_named(new_name)
        if not names:
            continue
        targets = _follows(table.resolver, target, new_name)
        for i in names:
            _, scopes = table.resolve(i)
            if _refers(scopes, targets) != (table.m.tokens[i].start in moved):
                line = table.m.text.count("\n", 0, table.m.tokens[i].start) + 1
                raise m.error(f"'{new_name}' に変えると、{x.name or 'テキスト'} の {line} 行目の名前の指す先が変わります")


# ---------------------------------------------------------------- まとめて当てる

def _apply(text: str, edits: Sequence[Edit]) -> str:
    out, position = [], 0
    for e in sorted(edits, key=lambda e: (e.start, e.end, e.change)):
        out += [text[position:e.start], e.new]
        position = e.end
    out.append(text[position:])
    return "".join(out)


def _check_overlap(m: ModelText, edits: Sequence[Edit]) -> None:
    ordered = sorted(edits, key=lambda e: (e.start, e.end, e.change))
    for a, b in zip(ordered, ordered[1:]):
        if b.start < a.end:
            raise m.error(f"変更 {a.change + 1} と変更 {b.change + 1} の範囲が重なっています")


def _inside(inner: Edit, start: int, end: int) -> bool:
    return start <= inner.start and inner.end <= end


def _dedent(text: str) -> str:
    """行頭の、すべての行に共通の空白を除く（動かす要素の、上のコメントを含むテキスト）。"""
    spaces = [line[:len(line) - len(line.lstrip(" \t"))] for line in text.split("\n") if line.strip()]
    common = min(spaces, key=len) if spaces else ""
    return "\n".join(line[len(common):] if line.startswith(common) else line.lstrip(" \t")
                     for line in text.split("\n"))


_OPS = {
    "insert": ({"parent", "text"}, {"after", "before"}),
    "delete": ({"target"}, set()),
    "replace": ({"target", "text"}, set()),
    "rename": ({"target", "name"}, set()),
    "move": ({"target", "parent"}, {"after", "before"}),
}


def _checked(change: Dict, number: int, files: Dict[str, str]) -> str:
    """変更の形を確かめ、対象のファイルの名前を返す。"""
    where = f"変更 {number + 1}"
    if not isinstance(change, dict) or not isinstance(change.get("op"), str) or change["op"] not in _OPS:
        raise EditError(f"{where}: op は {'・'.join(_OPS)} のどれかにしてください")
    required, optional = _OPS[change["op"]]
    for key, value in change.items():
        if key not in required | optional | {"op", "file"}:
            raise EditError(f"{where}: {change['op']} に '{key}' は使えません")
        if not isinstance(value, str) and not (value is None and key in optional | {"file"}):
            raise EditError(f"{where}: '{key}' は文字列にしてください")
    missing = [k for k in sorted(required) if change.get(k) is None]
    if missing:
        raise EditError(f"{where}: {change['op']} には {'・'.join(missing)} が要ります")
    if change.get("after") is not None and change.get("before") is not None:
        raise EditError(f"{where}: after と before は、どちらか 1 つにしてください")
    name = change.get("file")
    if name is None and len(files) == 1:
        name = next(iter(files))
    if name not in files:
        raise EditError(f"{where}: ファイル '{name}' がありません" if name is not None else f"{where}: file が要ります")
    return name


def apply_changes(files: Dict[str, str], changes: Sequence[Dict]) -> EditResult:
    """要素ごとの変更を当てる。当てられなければ EditError（何も変えない）。

    files はファイルの名前 → テキスト（同じモデルのファイルを全部渡すと、名前の変更がほかのファイルの参照にも及ぶ）。
    changes の 1 つは次の dict（`file` は、ファイルが 1 つなら省ける）:

    - `{"op": "insert", "parent", "text", "after" | "before"}`: parent の本体に足す（既定は最後。`$root` はファイルの
      最上位。最上位がパッケージ 1 つだけのファイルでは、そのパッケージ）
    - `{"op": "delete", "target"}`
    - `{"op": "replace", "target", "text"}`: 要素を書き直す（変わった文だけが変わる。merge_text）
    - `{"op": "rename", "target", "name"}`: 名前と、その要素への参照を変える
    - `{"op": "move", "target", "parent", "after" | "before"}`: 同じファイルの中で動かす（参照は変えない）
    """
    result = EditResult(dict(files))
    if not changes:
        return result
    names = [_checked(c, n, files) for n, c in enumerate(changes)]
    renames = any(c["op"] == "rename" for c in changes)
    models = {name: ModelText(name if len(files) > 1 else "", text)
              for name, text in files.items() if renames or name in names}
    by_label = {m.name: name for name, m in models.items()}
    for name in names:
        if models[name].broken is not None:
            raise models[name].error(f"構文エラーがあるので、要素ごとには変更できません: {models[name].broken}")

    edits: Dict[str, List[Edit]] = {name: [] for name in models}
    moves: List[Tuple[int, str, Dict]] = []
    for n, (name, c) in enumerate(zip(names, changes)):
        m, op = models[name], c["op"]
        if op == "insert":
            edits[name].append(_insertion(m, c["parent"], c["text"], c.get("after"), c.get("before"), n))
        elif op == "delete":
            edits[name].append(_deletion(m, m.member(m.find(c["target"])), n))
        elif op == "replace":
            edits[name] += _replacement(m, c["target"], c["text"], n)
        elif op == "rename":
            found, unverified = _rename(list(models.values()), m, c["target"], c["name"], n)
            for label, more in found.items():
                edits[by_label[label]] += more
            result.unverified += [{**u, "file": by_label[u["file"]]} for u in unverified]
        else:
            moves.append((n, name, c))
    for n, name, c in moves:
        edits[name] = _move(models[name], c, n, edits[name])

    for name, found in edits.items():
        m = models[name]
        # 消す要素の中の、ほかの変更による書き換え（名前の変更）は要らない
        removed = [e for e in found if not e.new and changes[e.change]["op"] == "delete"]
        found = [e for e in found if e in removed or changes[e.change]["op"] != "rename"
                 or not any(_inside(e, d.start, d.end) for d in removed)]
        _check_overlap(m, found)
        if not found:
            continue
        text = _apply(m.text, found)
        if text == m.text:
            continue
        after, _ = parse_sysml_with_semantic_model(text)
        if after.get("type") == "error" and m.broken is None:
            raise m.error(f"変更を当てると構文エラーになります: {after['message']}")
        result.files[name] = text
        result.edits[name] = sorted(found, key=lambda e: (e.start, e.end, e.change))
    return result


def _replacement(m: ModelText, target: str, text: str, change: int) -> List[Edit]:
    member = m.member(m.find(target))
    start, end = m.tokens[member.first].start, m.tokens[member.last].end
    old = m.text[start:end]
    if not tokenize(text):
        raise m.error("新しいテキストが空です（消すなら delete）")
    indent = m.line_indent(member.first)
    if indent is None:
        indent = m.text[:start].rsplit("\n", 1)[-1]
        indent = indent[:len(indent) - len(indent.lstrip())]
    # 元の要素と同じ字下げにそろえてから取り込む（old の 1 行目は字下げの後ろから始まる）
    new = format_element(text, indent, m.indent.unit, m.newline)
    merged = merge_text(indent + old, new)
    if not merged.startswith(indent):
        raise m.error("書き直しを取り込めませんでした")
    merged = merged[len(indent):].rstrip()
    return _small_edits(old, merged, start, change)


def _small_edits(old: str, new: str, offset: int, change: int) -> List[Edit]:
    """行ごとの違いだけの編集にする（ほかの変更と重なりにくいように）。"""
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    out = []
    i = j = position = 0
    for x, y in _matches(a, b) + [(len(a), len(b))]:
        if x > i or y > j:
            length = sum(len(line) for line in a[i:x])
            out.append(Edit(offset + position, offset + position + length, "".join(b[j:y]), change))
        position += sum(len(line) for line in a[i:x + 1])
        i, j = x + 1, y + 1
    return out


def _move(m: ModelText, c: Dict, change: int, edits: List[Edit]) -> List[Edit]:
    """動かす: 元の所から消し、新しい所に同じテキスト（ほかの変更を当てたもの）を足す。"""
    target_id, parent_id = m.find(c["target"]), m.find(c["parent"])
    up: Optional[str] = parent_id
    while up is not None:
        if up == target_id:
            raise m.error(f"'{c['target']}' を、自分の中へは動かせません")
        up = m.nodes[up]["parent_id"]
    member = m.member(target_id)
    start, end = m.outer_range(member)
    inner = [e for e in edits if _inside(e, start, end)]
    _check_overlap(m, inner)
    shifted = [Edit(e.start - start, e.end - start, e.new, e.change) for e in inner]
    text = _apply(m.text[start:end], shifted).strip("\r\n")
    insertion = _insertion(m, c["parent"], _dedent(text), c.get("after"), c.get("before"), change)
    if _touches(insertion, start, end):
        raise m.error(f"'{c['target']}' は、すでにその所にあります")
    return [e for e in edits if e not in inner] + [_deletion(m, member, change), insertion]


def _touches(e: Edit, start: int, end: int) -> bool:
    return start <= e.start <= end or start <= e.end <= end
