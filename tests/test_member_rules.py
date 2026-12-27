"""本体に書ける文（member_rules.py）が、参照実装（Pilot 0.63.1）と一致すること（2026-12-27）。

fixtures/pilot_statement_places.json は、本体と文の組み合わせごとに、Pilot が構文エラーにするかを確かめた表。
[本体（@@ に文を入れる）, 受け付ける文, 構文エラーになる文] の並び。
"""

import json
from pathlib import Path

import pytest

from sysml_v2_checker_advanced.antlr_transformer import parse_sysml_antlr
from sysml_v2_checker_advanced.member_rules import member_violations
from sysml_v2_checker_advanced.semantic_model import lint_text_with_locations

_TABLE = json.loads((Path(__file__).parent / "fixtures" / "pilot_statement_places.json").read_text(encoding="utf-8"))


def _violating_packages(context, lines):
    """1 行 = 1 パッケージに並べ、指摘のあったパッケージの番号を返す。"""
    text = context + "\n" + "\n".join(f"package C{i} {{ {line}\n}}" for i, line in enumerate(lines))
    ast = parse_sysml_antlr(text)
    assert ast["type"] != "error", ast.get("message")
    packages = [n for n in ast["children"] if n.get("type") == "package" and n["name"][0] == "C" and n["name"][1:].isdigit()]
    assert len(packages) == len(lines)
    return {i for i, package in enumerate(packages) if member_violations(package)}


@pytest.mark.parametrize("group", range(len(_TABLE)))
def test_statement_places_like_the_reference_implementation(group):
    context = _TABLE[group]["context"]
    wrong = []
    for body, accepted, rejected in _TABLE[group]["bodies"]:
        statements = accepted + rejected
        found = _violating_packages(context, [body.replace("@@", s) for s in statements])
        wrong += [(body, s, "受け付けるべき" if i < len(accepted) else "指摘するべき")
                  for i, s in enumerate(statements) if (i in found) != (i >= len(accepted))]
    assert wrong == []


def test_a_misplaced_statement_counts_as_a_syntax_error(tmp_path):
    from sysml_v2_checker_advanced.mcp_server import lint_sysml_file

    path = tmp_path / "m.sysml"
    path.write_text("part def P {\n  action a;\n  then a;\n}\n", encoding="utf-8")
    issues = [i for i in lint_sysml_file(str(path), directory="")["issues"] if i["severity"] == "error"]
    assert [(i["line"], i.get("syntax_error")) for i in issues] == [(3, True)]


@pytest.mark.parametrize("model, messages", [
    # `then` の先に無い名前・定義
    ("action def H { action z; then nob; }", ["Couldn't resolve reference to Feature 'nob'."]),
    ("action def H { action z; decide; if true then nob; else z; }", ["Couldn't resolve reference to Feature 'nob'."]),
    ("package Q { action w; } action def H { action z; then Q::nob; }", ["Couldn't resolve reference to Feature 'Q::nob'."]),
    ("part def H; action def K { action z; then H; }", ["Couldn't resolve reference to Feature 'H'."]),
    ("action def H { action z; then done; }", []),
    ("action def G { action k; } action def H :> G { action z; then k; }", []),
    ("package Q { action w; } action def H { private import Q::*; action z; then w; }", []),
    # 連鎖の先頭が定義
    ("part def D { part c; } part def H { ref z :>> D.c; }", ["Couldn't resolve reference to Feature 'D'."]),
    ("part def D { part c; } part p { part a; connect a to D.c; }", ["Couldn't resolve reference to Feature 'D'."]),
    # crosses は端だけ
    ("part def T; part f : T; part a : T crosses f;", ["Cross subsetting must be owned by one of two or more end features."]),
    ("part def T { part x : T; } connection def C { end a : T crosses b.x; end b : T crosses a.x; }", []),
    # `first a;` の後ろに続きがあれば、`first a then b;` と同じ
    ("action def A { action d; action n { action e2; first d; then e2; } }", ["Must be an accessible feature"]),
    ("action def A { action d; action n { action e2; first d; } }", []),
    # filter の条件は Boolean
    ("attribute pt = true; package Z { filter pt; }", []),
    ("attribute pt = 3 > 2; package Z { filter pt; }", []),
    ("attribute pt = 3; package Z { filter pt; }", ["Must have a Boolean result"]),
    ("part pt; package Z { filter pt; }", ["Must have a Boolean result"]),
    ("requirement r; part def T; part p { satisfy r by T; }", ["Must be a valid feature"]),
])
def test_references_and_values_like_the_reference_implementation(model, messages):
    _ast, _issues, found = lint_text_with_locations(model)
    errors = [i["message"] for i in found if i["severity"] == "error"]
    assert len(errors) == len(messages) and all(m in e for m, e in zip(messages, errors)), errors
