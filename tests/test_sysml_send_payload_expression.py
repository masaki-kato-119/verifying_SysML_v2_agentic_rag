"""`send new X(...)`（payload が式）で lint が落ちないことのテスト（sysml_v2_checker_advanced の C-H1）。

action def の中の send アクションで、payload が `new X(...)` の式（AST では type が
"new_instance" の dict）だと、`_check_send_action_structure` が dict を名前として
`_find_element_in_symbols` に渡し、`AttributeError: 'dict' object has no attribute 'split'`
で lint 全体が落ちていた（Rust 移植の一致確認で見つかった。コーパスの 6 件）。
"""

from sysml_v2_checker_advanced.parser import lint_sysml, parse_sysml


def _issues(src: str):
    return [(i.severity, i.message, i.rule) for i in lint_sysml(parse_sysml(src))]


def test_send_new_expression_in_action_def_does_not_crash():
    issues = _issues(
        "package P { attribute def Publish; port p; action def A { action publish send new Publish() via p; } }"
    )
    assert not any("ペイロード" in message for _, message, _ in issues)


def test_unknown_type_in_new_expression_is_reported_once_by_scope_check():
    issues = _issues(
        "package P { port p; action def A { action publish send new Missing() via p; } }"
    )
    assert ("error", "Couldn't resolve reference to Element 'Missing'.", "_check_scoped_references") in issues
    # 名前で書いたときの warning（ペイロードが見つかりません）は、式のときは重ねて出さない
    assert not any("ペイロード" in message for _, message, _ in issues)


def test_named_payload_is_still_checked():
    issues = _issues("package P { port p; action def A { action publish send Missing via p; } }")
    # 名前解決の error になる（以前は別の規則の warning。2026-12-25 に参照実装へ合わせた）
    assert ("error", "Couldn't resolve reference to Element 'Missing'.", "_check_scoped_references") in issues


def test_embedded_pipeline_input_lints():
    """tests/test_sysml_antlr_pipeline.py の send new の入力（以前は lint で落ちた）。"""
    src = (
        "action def A {\n"
        "    action publish send new Publish(someTopic, somePublication) via publicationPort;\n"
        "}\n"
    )
    lint_sysml(parse_sysml(src))  # 例外にならない
