"""構文エラーの行に「SysML v2 ではこう書く」という案内を付ける（2026-12-21、MODELING_FEATURE_PLAN.md の F1）。

LLM の初稿（eval/pilot_parity の 2 つ目・4 つ目の held-out）の構文エラーの多くは、SysML v2 に無い書き方
（`calculation def`・`state machine def`・`let`・`literal`・`reference` など）か、予約語を名前に使ったもの。
ANTLR のメッセージ（`no viable alternative at input 'calculationdef'`）だけでは、LLM はどう直すかが分からない。

ここでは構文エラーの行（とその前の行）のソースを見て、よくある誤りの表に当たれば正しい書き方を返す。
各項目の「正しい書き方」は、参照実装（Pilot 0.63.1）で構文エラーにならないことを確かめた。
表に当たらなければ何も返さない（推測の案内は出さない）。
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

# SysML v2 の予約語（名前に使うと構文エラーになる。使うなら '...' で囲む）。LLM が名前に使いがちなものを含む
RESERVED_WORDS = frozenset("""
about abstract accept action actor after alias all allocate allocation analysis and as assert assign assume at
attribute bind binding by calc case comment concern connect connection constant constraint crosses decide def
default defined dependency derived do doc else end entry enum event exhibit exit expose false filter first flow
for fork frame from hastype if implies import in include individual inout interface istype item join language
library locale loop merge message meta metadata new nonunique not null objective occurrence of or ordered out
package parallel part perform port private protected public readonly redefines ref references render rendering
rep require requirement return satisfy send snapshot specializes stakeholder standard state subject subsets
succession terminate then timeslice to transition true until use variant variation verification verify via view
viewpoint when while xor
""".split())

_KW = "|".join(sorted(RESERVED_WORDS, key=len, reverse=True))
# 宣言の名前の位置に予約語（`part frame : X;`、`in item message : M;`）
_RESERVED_DECL = re.compile(
    r"^\s*(?:(?:abstract|ref|in|out|inout|private|public|protected|then)\s+)*"
    r"(?:part|attribute|item|port|action|occurrence|state|connection|interface|ref|in|out|inout|calc|constraint|requirement)\s+"
    # `in attribute :>> x = 1.0;`（名前の無い再定義）の attribute は名前ではない
    r"(?:(?:item|part|attribute|port|action)\s+)?(?!(?:item|part|attribute|port|action)\s*:>)"
    r"(?P<word>" + _KW + r")\s*(?:[:;{=\[]|:>|$)")
# 参照の中に予約語（`perform x.decide;`、`flow decide.y to z;`、`then decide;`）
_RESERVED_REF = re.compile(r"(?:\.(?P<a>" + _KW + r")\b(?!\s*\()|\b(?P<b>" + _KW + r")\.\w)")
_RESERVED_THEN = re.compile(r"^\s*then\s+(?P<word>decide|merge|fork|join|frame|message|flow)\s*;")

# (正規表現, 案内)。上から順に最初に当たったもの。正規表現はコメントを除いた 1 行に当てる
HINTS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"^\s*(?:standard\s+)?(?:library\s+)?package\s+[\w']+\s*::"),
     "パッケージ名に `::` は使えない。`package A { package B { ... } }` と入れ子にするか、1 つの名前にする"),
    (re.compile(r"\bcalculation\s+def\b"),
     "`calculation def` は無い。`calc def C { in attribute a : Real; return attribute r : Real = a * 2.0; }` と書く"),
    (re.compile(r"\bstate\s+machine\b"),
     "`state machine` は無い。定義は `state def S { entry; then A; state A; state B; transition t first A then B; }`、"
     "使うときは `state s : S;`（part の振る舞いなら `exhibit state s : S;`）と書く"),
    (re.compile(r"\bevent\s+def\b"),
     "`event def` は無い。送受信する信号は `item def E;`（`send` / `accept` で使う）、出来事は `occurrence def E;` と書く"),
    (re.compile(r"\benum\s+definition\b"),
     "`enum definition` は無い。`enum def E { enum a; b; }` と書く"),
    (re.compile(r"^\s*literal\s+[\w']"),
     "`literal` は無い。列挙の値は `enum def E { enum a; b; }` のように `enum a;` か `a;` と書く"),
    (re.compile(r"^\s*let\s+[\w']"),
     "`let` は無い。`attribute x : Real;`（入力なら `in attribute x : Real;`）と書く"),
    (re.compile(r"^\s*reference\s+[\w']"),
     "`reference` は無い。参照は `ref x : T;`（`ref part x : T;`）と書く"),
    (re.compile(r"^\s*(?:input|output)\s+[\w']"),
     "`input` / `output` は無い。`in attribute x : Real;`・`out attribute y : Real = 1.0;`（物なら `in item x : T;`）と書く"),
    (re.compile(r"^\s*flow\s+(?:in|out|inout)\b"),
     "`flow in` / `flow out` は無い。ポートや action の入出力は `in item x : T;` / `out item y : T;` と書く"
     "（`flow` は 2 つの feature をつなぐ `flow a.x to b.y;`）"),
    (re.compile(r"^\s*expression\s+[\w']"),
     "`expression` は無い。値は `attribute e = a * 2.0;`、計算は `calc def` で書く"),
    (re.compile(r"^\s*(?:initial|entry)\s+state\b"),
     "`initial state` / `entry state` は無い。最初の状態は `entry; then A;` と書き、状態は `state A;` と宣言する"),
    (re.compile(r"^\s*transition\s+[\w']+\s*\{"),
     "`transition t { from A; to B; }` は無い。`transition t first A accept e then B;` のように 1 文で書く"),
    (re.compile(r"^\s*(?:from|to)\s+[\w']+\s*;?\s*$|^\s*(?:when|guard)\s+[^;]*;\s*$|^\s*transition\s+(?:[\w']+\s+)?(?:from\b|[\w']+\s+to\b|[\w']+\s*->)"),
     "遷移は `transition t first A accept e if cond then B;` のように 1 文で書く（`transition A to B`・`from`/`to`/`when`/`guard` の行は無い。条件は `if`、イベントは `accept`）"),
    (re.compile(r"^\s*initial\s+transition\b"),
     "`initial transition` は無い。最初の状態は `entry; then A;` と書く"),
    (re.compile(r"\bsuccession\s+[\w.']+\s+then\s+[\w.']+\s+then\b"),
     "`succession` がつなぐのは 2 つだけ。`first a then b;` `first b then c;` と分けるか、"
     "action の本体で `first start; then action a; then action b;` と書く"),
    (re.compile(r"^\s*connection\b[^;]*\bvia\b"),
     "`connection a.p to b.q via L;` は無い。`connection c : L connect a.p to b.q;` と書く"),
    (re.compile(r"^\s*connection\s+[\w']+\.[\w.']+\s+to\b"),
     "`connection a.p to b.q;` は無い。`connection c connect a.p to b.q;`（型があれば `connection c : L connect ...`）と書く"),
    (re.compile(r"^\s*end\s+[\w']+\s*:\s*(?:in|out|inout)\s*;"),
     "end の型の位置に方向は書けない。`end a : P;` と型を書き、方向はポート定義の中の `in` / `out` で書く"),
    (re.compile(r"^\s*end\s+[\w']+(?:\.|::)[\w']"),
     "end には名前と型を書く（`end a : P;`）。どの部品のポートをつなぐかは、使う側で `connect x.p to y.q` と書く"),
    (re.compile(r"^\s*perform\s+[\w.']+\s+by\b"),
     "`perform a by b;` は無い。行う部品の中に `perform a;`（外の action なら `part m { perform s.g; }`）と書くか、"
     "`allocate s.g to s.m;` と書く"),
    (re.compile(r"^\s*verify\s+(?:requirement\s+)?[\w.:']+\s+by\b"),
     "`verify r by v;` は無い。検証ケースの objective に書く: `verification def V { subject s : T; objective { verify r; } }`"),
    (re.compile(r"^\s*binding\s+connector\b"),
     "`binding connector` の本体は書けない。束縛は `bind a = b;` と書く"),
    (re.compile(r"^\s*(?:action|state)\s+[\w']+::[\w']+\s*[{;]"),
     "宣言の名前に `::` は使えない。定義の中の action・state を詳しく書くなら、その定義の中に書くか、"
     "`action :>> parseGCode { ... }` と再定義する"),
    (re.compile(r"^\s*doc\s*="),
     "`doc = \"...\";` は無い。説明は `doc /* 説明 */` と書く"),
    (re.compile(r"^\s*assigned\s+[\w']"),
     "`assigned` は無い。既存の feature に値を与えるなら `attribute :>> speed = 12.0;` と再定義する"),
    (re.compile(r"^\s*assert\s+(?!constraint\b|satisfy\b|not\b)[\w'(]"),
     "式だけの `assert ...;` は無い。要求の中では `require constraint { x <= 10.0 }`（または `assert constraint { ... }`）と書き、"
     "式の末尾に `;` を付けない"),
    (re.compile(r"^\s*exhibit\s+(?!state\b)[\w']+\s*:"),
     "`exhibit x : S;` は `exhibit state x : S;` と書く"),
    (re.compile(r"^\s*first\s+action\b"),
     "`first` の後ろには既にある action の名前だけを書く。順序の最初の action は `first start; then action a : A;` と書く"),
    (re.compile(r"^\s*satisfy\s+[\w.']+\s+satisfies\b"),
     "`satisfy x satisfies r;` は無い。`satisfy r by x;` と書く"),
    (re.compile(r"^\s*expose\s+[\w.']+\s*="),
     "`expose` は view でモデルを見せる文。値の束縛は `bind a.b = c;` と書く"),
    (re.compile(r"^\s*succession\s+[\w.']+\s+then\b"),
     "`succession` は `succession first a then b;`（名前を付けるなら `succession s first a then b;`）と書く。"
     "action の本体なら `first a then b;` でもよい"),
    (re.compile(r"^\s*(?:attribute|part|port|item|ref)\s+[\w']+(?:::|\.)[\w'.:]+\s*(?:=|:=|:)"),
     "宣言の名前に `::` や `.` は使えない。既存の feature に値を与えるなら、持ち主の中で再定義する"
     "（`part :>> gate { attribute :>> length = 6.0[m]; }`）"),
    (re.compile(r"^\s*return\s*[(\d]"),
     "`return 式;` は無い。calc の結果は `return : Real = 式;` と書く"),
]

# 文（`;`・`{`・`}` の間。複数行でもよい）に当てる案内
_STATEMENT_HINTS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"^\s*transition\b.*\bthen\s+[\w.']+\s+(?:accept|if|do)\b", re.S),
     "遷移の句の順は `transition t first A accept e if cond do effect then B;`。`then` は最後に書く"),
]


def _statement(lines: List[str], line_no: int) -> str:
    """line_no の行を含む文（前の `;`・`{`・`}` の後ろから、次の `;`・`{`・`}` まで）。"""
    first = line_no - 1
    while first > 0 and not _strip_comment(lines[first - 1]).rstrip().endswith((";", "{", "}")):
        first -= 1
    last = line_no - 1
    while last < len(lines) - 1 and not _strip_comment(lines[last]).rstrip().endswith((";", "{", "}")):
        last += 1
    return "\n".join(_strip_comment(x) for x in lines[first:last + 1])


def _strip_comment(line: str) -> str:
    line = re.sub(r"/\*.*?\*/", " ", line)
    return line.split("//", 1)[0]


def hint_for_line(line: str) -> Optional[str]:
    """1 行のソースに当たる案内（無ければ None）。"""
    text = _strip_comment(line)
    if not text.strip():
        return None
    for pattern, hint in HINTS:
        if pattern.search(text):
            return hint
    m = _RESERVED_DECL.match(text) or _RESERVED_THEN.match(text)
    word = m.group("word") if m else None
    if not word:
        m = _RESERVED_REF.search(text)
        word = (m.group("a") or m.group("b")) if m else None
    if word:
        return (f"`{word}` は予約語なので名前に使えない。別の名前にする（例: `{word}1`、`my{word.capitalize()}`）か、"
                f"`'{word}'` と引用符で囲む（参照する側も同じ）")
    return None


def hint_for_error(lines: List[str], line_no: Optional[int]) -> Optional[str]:
    """構文エラーの行（1 始まり）の案内。その行に無ければ、すぐ前の空でない行も見る
    （`transition t` のように文が次の行へ続くと、エラーは次の行に出る）。"""
    if not line_no or line_no < 1 or line_no > len(lines):
        return None
    hint = hint_for_line(lines[line_no - 1])
    if hint:
        return hint
    for i in range(line_no - 2, max(line_no - 4, -1), -1):
        if lines[i].strip():
            hint = hint_for_line(lines[i]) if not lines[i].rstrip().endswith((";", "{", "}")) else None
            break
    if hint is None:
        statement = _statement(lines, line_no)
        hint = next((h for pattern, h in _STATEMENT_HINTS if pattern.search(statement)), None)
    return hint
