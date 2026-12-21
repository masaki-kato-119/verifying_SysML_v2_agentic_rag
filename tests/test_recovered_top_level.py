"""ほかのファイルのエラー回復で最上位に出てきた要素を除く（model_files._drop_recovered_top_level、2026-12-21）。

ANTLR は可視性の無い import などの構文エラーでパッケージを早く閉じ、後ろの定義を最上位の要素として読み続けることがある。
参照実装（Pilot 0.63.1）は早く閉じたあとの残りを捨てるので、ほかのファイルからその名前は解決できない
（4 つ目の held-out の crossing。下の B / D は Pilot で `Couldn't resolve reference to Type 'CloseX'.` になる）。
"""

from sysml_v2_checker_advanced.model_files import _top_level_names, parse_other_file
from sysml_v2_checker_advanced.semantic_model import lint_text_with_locations

D_EARLY_CLOSE = """package D {
    import ScalarValues::*;

    enum definition E {
        item a;
        item b;
    }

    part def P {
        attribute x : Real;
    }

    action def CloseX;
}
"""

B = """package B {
    private import D::*;
    action c : CloseX;
}
"""

# 回復でパッケージそのものが消え、中身が最上位に並ぶ形（2 つ目の held-out の coffee）。Pilot はこの中身を読めていた
C_LOST_WRAPPER = """package C {
    private import ScalarValues::*;
    item def W;
    port def P {
        in item message : W;
    }
    part def M;
}
"""


def _names(ast):
    return [(c.get("type"), c.get("name")) for c in ast["children"]]


def test_elements_after_early_close_are_dropped():
    ast, errors = parse_other_file(D_EARLY_CLOSE)
    assert errors
    assert _names(ast) == [("package", "D")]
    _, _, issues = lint_text_with_locations(B, recover=True, other_asts=[ast])
    assert any("Couldn't resolve reference to Type 'CloseX'" in i["message"] for i in issues)


def test_lost_package_wrapper_is_kept():
    ast, errors = parse_other_file(C_LOST_WRAPPER)
    assert errors
    assert ("part_def", "M") in _names(ast) and ("item_def", "W") in _names(ast)


def test_file_without_errors_is_unchanged():
    text = "package A { part def X; }\npart def Top;\n"
    ast, errors = parse_other_file(text)
    assert not errors
    assert _names(ast) == [("package", "A"), ("part_def", "Top")]


def test_top_level_names():
    text = (
        "// comment\n"
        "/* block\n"
        "   comment */\n"
        "package 'My Pkg' {\n"
        "    part def X;\n"
        "}\n"
        "\n"
        "private import ScalarValues::*;\n"
        "part def <'R1'> Top;\n"
        "library package Lib {\n"
        "}\n"
    )
    assert _top_level_names(text) == ["My Pkg", "ScalarValues", "Top", "Lib"]
