"""if の枝ごとの flow の端点の検査が、前の枝の結果を使い回さないことのテスト（sysml_v2_checker_advanced の C-H2）。

`_build_feature_member_resolver` は要素の feature の表を `id(node)` でキャッシュしていた。
`_walk_with_owners` が if の枝ごとに作る一時的な dict は、使い終わると解放され、次の if の枝の
dict が同じ番地になる（CPython の dict の freelist）。そのため後の if の枝が前の枝の表を引き、
枝の中の action を「見つからない」と誤って判定していた（Rust 移植の一致確認で見つかった）。
"""

from sysml_v2_checker_advanced.parser import lint_sysml, parse_sysml


def _errors(src: str):
    return [i.message for i in lint_sysml(parse_sysml(src)) if i.severity == "error"]


def _model(second_flow: str, outer: str = "") -> str:
    return (
        "package P {\n"
        "  attribute def T;\n"
        "  action def A {\n"
        "    in x : T;\n"
        f"{outer}"
        "    if x != null {\n"
        "      action a1 { out p : T; }\n"
        "      action b1 { in q : T; }\n"
        "      flow a1.p to b1.q;\n"
        "    }\n"
        "    if x != null {\n"
        "      action a2 { out r : T; }\n"
        "      action b2 { in s : T; }\n"
        f"      {second_flow}\n"
        "    }\n"
        "  }\n"
        "}\n"
    )


def test_flow_in_second_if_resolves_its_own_branch():
    # 直す前は 2 つ目の if の枝が 1 つ目の枝の表（a1・b1）を引き、a2・b2 が見つからなかった
    assert _errors(_model("flow a2.r to b2.s;")) == []


def test_unknown_feature_in_second_if_is_still_reported():
    errors = _errors(_model("flow a2.r to b2.missing;"))
    assert any(m.startswith("Couldn't resolve reference to Feature 'missing'.") for m in errors)
    assert not any(m.startswith(("Couldn't resolve reference to Feature 'a2'", "Couldn't resolve reference to Feature 'b2'")) for m in errors)


def test_outer_sibling_in_second_if_is_reported_as_not_accessible():
    errors = _errors(_model("flow c.r to b2.s;", outer="    action c { out r : T; }\n"))
    assert any(m.startswith("Must be an accessible feature (use dot notation for nesting): 'c'") for m in errors)
    assert not any(m.startswith("Couldn't resolve reference to Feature 'b2'") for m in errors)
