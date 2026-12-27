"""宣言・端・遷移・メタデータの指摘が、参照実装（Pilot 0.63.1）と一致すること（2026-12-28）。

fixtures/pilot_declarations.json は [モデル, エラーの先頭 60 文字（構文エラーなら null）] の並び。どのモデルも Pilot に 1 件ずつ聞き、
指摘の種類が一致することを確かめてから記録した。
"""

import json
from pathlib import Path

import pytest

from sysml_v2_checker_advanced.semantic_model import lint_text_with_locations

_ROWS = json.loads((Path(__file__).parent / "fixtures" / "pilot_declarations.json").read_text(encoding="utf-8"))
_GROUPS = 16


@pytest.mark.parametrize("group", range(_GROUPS))
def test_declarations_like_the_reference_implementation(group):
    wrong = []
    for model, expected in _ROWS[group::_GROUPS]:
        text = f"package P {{\n  private import ScalarValues::*;\n{model}\n}}\n"
        ast, _issues, found = lint_text_with_locations(text)
        errors = sorted(i["message"][:60] for i in found if i["severity"] == "error")
        if ast.get("type") == "error":
            errors = None
        if errors != expected:
            wrong.append((model, expected, errors))
    assert wrong == []


@pytest.mark.parametrize("body", ["while true { end x; }", "assign f := 3 { end part x; }", "if true { end x; }"])
def test_an_end_in_the_body_of_a_statement_is_not_an_end_of_the_definition(body):
    """定義の端の規則が、文の本体に書いた `end` で例外を出さないこと。"""
    text = f"package P {{ attribute f; action def Z {{ {body} }} }}"
    lint_text_with_locations(text)
