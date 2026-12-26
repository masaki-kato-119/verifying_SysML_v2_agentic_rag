"""標準ライブラリの関数・振る舞いの引数の表（library_parameters.json）を作る。

チェッカーは、ライブラリの関数の呼び出し（`xs->size(1)`・`size(foo = xs)`）の引数の数と名前をこの表で
確かめる（sysml_v2_checker_advanced/library_index.py の parameters）。引数の名前はライブラリの宣言から読み、
数と名前を参照実装（Pilot）に 1 つずつ問い合わせて確かめる。確かめられなかった名前は null にし、`out` の引数を
持つものは表に載せない（どちらもチェッカーは何も言わない）。

    set SYSML_PILOT_MCP=C:/path/to/sysml-mcp.exe
    .venv/Scripts/python.exe scripts/build_library_parameters.py

ライブラリの版を上げたら、build_library_index.py の後に作り直すこと。
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from sysml_v2_checker_advanced import library_index, pilot_client  # noqa: E402

LIBRARY = REPO_ROOT / "eval" / "sysml_reference" / "sysml.library"
OUT = REPO_ROOT / "sysml_v2_checker_advanced" / "library_parameters.json"
MANY = 20  # どの関数の引数より多い数
PER_FILE = 150

_TOKEN = re.compile(r"'(?:[^'\\]|\\.)*'|[A-Za-z_]\w*|:>>|::>|:>|::|[^\s\w]")
_NOISE = re.compile(r'/\*.*?\*/|//[^\n]*|"(?:[^"\\]|\\.)*"', re.S)
_HEAD = re.compile(r"\b(?:function|predicate|behavior|step|expr|bool|interaction|(?:calc|action|constraint|state)(?:\s+def)?)"
                   r"\s+(?:<[^>]*>\s*)?('[^']+'|[A-Za-z_]\w*)([^;{}]*)\{")
_PARAMETER_WORDS = {"in", "inout", "ref", "expr", "bool", "feature", "step", "attribute", "item", "part", "calc", "action",
                    "occurrence", "var", "constant", "composite", "abstract", "derived", "end"}
_ARGUMENT = "Must correspond to one input parameter of the invoked type"


def _body(text: str, start: int) -> str:
    """`{` の直後から対応する `}` まで。"""
    depth, i = 1, start
    while i < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[start:i - 1]


def _own_parameters(body: str) -> List[Optional[str]]:
    """本体の直下の `in` の引数の名前（名前の無い再定義はその先の名前）。"""
    flat = body
    while re.search(r"\{[^{}]*\}", flat):
        flat = re.sub(r"\{[^{}]*\}", ";", flat)
    names: List[Optional[str]] = []
    for statement in flat.split(";"):
        tokens = _TOKEN.findall(statement)
        if not tokens or tokens[0] not in ("in", "inout"):
            continue
        rest = [t for t in tokens if t not in _PARAMETER_WORDS]
        if rest and rest[0] in (":>>", "redefines"):
            rest = rest[1:]
        names.append(rest[0].strip("'") if rest and re.match(r"['A-Za-z_]", rest[0]) else None)
    return names


def _declared() -> Dict[str, List[Tuple[List[Optional[str]], Optional[str]]]]:
    """名前 → [(自分の引数, 特化の先の名前)]。"""
    out = defaultdict(list)
    for path in sorted(LIBRARY.rglob("*")):
        if path.suffix not in (".kerml", ".sysml"):
            continue
        text = _NOISE.sub(" ", path.read_text(encoding="utf-8"))
        for match in _HEAD.finditer(text):
            base = re.search(r"(?:specializes|:>|:)\s*((?:'[^']+'|[\w:])+)", match.group(2))
            out[match.group(1).strip("'")].append(
                (_own_parameters(_body(text, match.end())), base.group(1).split("::")[-1].strip("'") if base else None))
    return out


def _candidates(declared, name: str, depth: int = 0) -> List[Tuple[Optional[str], ...]]:
    """あり得る引数の並び。自分の引数は継承した引数を順番に再定義し、残りを引き継ぐ。"""
    out = []
    for own, base in declared.get(name, []):
        inherited = _candidates(declared, base, depth + 1) if base and depth < 6 else []
        out += [tuple(own) + parameters[len(own):] for parameters in inherited] + [tuple(own)]
    return list(dict.fromkeys(out))


def _quoted(qualified: str) -> str:
    return "::".join(f"'{part}'" for part in qualified.split("::"))


def _ask(pilot, expressions: List[str]) -> List[Counter]:
    """式ごとの、参照実装のエラーの文言の数。"""
    out = [Counter() for _ in expressions]
    with tempfile.TemporaryDirectory() as folder:
        for i in range(0, len(expressions), PER_FILE):
            lines = "".join(f"attribute a{j} = {e};\n" for j, e in enumerate(expressions[i:i + PER_FILE]))
            (Path(folder) / f"calls{i}.sysml").write_text(f"package P{i} {{\n{lines}}}\n", encoding="utf-8")
        for file in pilot.validate_folder(folder)["files"]:
            start = int(re.search(r"calls(\d+)\.sysml$", file["file"]).group(1))
            for issue in file["issues"]:
                index = start + issue["line"] - 2
                if issue.get("severity") == "error" and index < len(out):
                    out[index][issue["message"]] += 1
    return out


def main() -> int:
    pilot = pilot_client.shared_client()
    if pilot is None:
        print(f"環境変数 {pilot_client.ENV} に参照実装の MCP サーバーの起動のコマンドを書いてください")
        return 2
    names = [f"{package}::{name}" for package, entry in library_index._packages().items()
             for name in entry["members"] if library_index.is_invocable(f"{package}::{name}")]
    counts: Dict[str, int] = {}
    for name, errors in zip(names, _ask(pilot, [f"{_quoted(n)}({', '.join('1' * MANY)})" for n in names])):
        other = {m for m in errors if m != _ARGUMENT and not m.startswith("An attribute must be typed")}
        if not other:
            counts[name] = MANY - errors[_ARGUMENT]
        else:
            print("載せない:", name, sorted(other))
    declared = _declared()
    wanted = {name: [c for c in _candidates(declared, name.split("::")[-1]) if len(c) == count]
              for name, count in counts.items()}
    pairs = [(name, p) for name, options in wanted.items() for p in dict.fromkeys(p for c in options for p in c if p)]
    known = {pair for pair, errors in zip(pairs, _ask(pilot, [f"{_quoted(n)}('{p}' = 1)" for n, p in pairs]))
             if not errors[_ARGUMENT] and not any("resolve" in m or "viable" in m for m in errors)}
    table = {}
    for name, count in counts.items():
        best = max(wanted[name] or [(None,) * count], key=lambda c: sum((name, p) in known for p in c))
        table[name] = [p if (name, p) in known else None for p in best]
    OUT.write_text(json.dumps(table, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8",
                   newline="\n")
    unnamed = sorted(n for n, p in table.items() if None in p)
    print(f"{len(table)} 件 -> {OUT}\n名前を確かめられなかったもの {len(unnamed)} 件: {unnamed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
