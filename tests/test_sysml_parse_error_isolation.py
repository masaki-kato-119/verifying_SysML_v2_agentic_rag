"""前にパースした入力で、後の入力の構文エラーのメッセージが変わらないことのテスト（sysml_v2_checker_advanced の C-M1）。

Python の ANTLR 実行系は、ATN の状態ごとに覚えている「次に来うるトークン」の集合をエラー回復の
ときにその場で広げ、その集合はプロセス内の全パースで共有される。そのため同じプロセスで前に
構文エラーのある入力をパースすると、後の入力のメッセージが変わっていた（新しいプロセスでは
`extraneous input '<EOF>' expecting {...}` のものが `missing '}' at '<EOF>'` になるなど）。
MCP のフォルダの lint と、動き続ける MCP サーバー・viewer に出ていた（Rust 移植の一致確認で見つかった）。
"""

from sysml_v2_checker_advanced.antlr_transformer import parse_sysml_antlr

# 閉じ括弧の無い Vehicle と、記号の誤りを含む本体（sysml-v2-lsp の test/fixtures/invalid/syntax-error.sysml）
_BROKEN = (
    "package BrokenModel {\n"
    "    part def Vehicle {\n"
    "        attribute mass : Real;\n"
    "    // Missing closing brace for Vehicle\n"
    "\n"
    "    part def Engine {\n"
    "        // Random invalid tokens\n"
    "        @@@ invalid syntax here %%%\n"
    "    }\n"
    "}\n"
)
# 最後の閉じ括弧の無いパッケージ
_UNCLOSED = "package Vehicle { private import ScalarValues::*;"


def _message(src: str) -> str:
    result = parse_sysml_antlr(src)
    assert result["type"] == "error"
    return result["message"]


def test_earlier_parse_error_does_not_change_later_message():
    _message(_BROKEN)
    message = _message(_UNCLOSED)
    # 新しいプロセスでのメッセージ（直す前は "missing '}' at '<EOF>'" に変わっていた）
    assert message.startswith("extraneous input '<EOF>' expecting {")


def test_same_input_gives_same_message_regardless_of_order():
    first = _message(_UNCLOSED)
    _message(_BROKEN)
    assert _message(_UNCLOSED) == first


_VALID = "package P { part def A; part a : A; }"
_VALID2 = "package Q { part def B { attribute m; } part b : B; }"


def _cached_sets():
    from sysml_v2_checker_advanced.antlr_transformer import SysMLMinParser

    return {
        state.stateNumber: state.nextTokenWithinRule
        for state in SysMLMinParser.atn.states
        if state.nextTokenWithinRule is not None
    }


def test_valid_parse_keeps_the_cache():
    # 正常な入力のパースは集合を書き換えないので、捨てずに使い続ける（毎回捨てると遅い）
    parse_sysml_antlr(_VALID)
    before = _cached_sets()
    assert before
    parse_sysml_antlr(_VALID2)
    after = _cached_sets()
    assert all(after.get(number) is cached for number, cached in before.items())


def test_error_then_valid_then_error_gives_fresh_message():
    _message(_BROKEN)
    parse_sysml_antlr(_VALID)
    assert _message(_UNCLOSED).startswith("extraneous input '<EOF>' expecting {")


def test_error_parse_is_followed_by_a_reset():
    _message(_BROKEN)
    before = _cached_sets()
    parse_sysml_antlr(_VALID)
    after = _cached_sets()
    # 構文エラーのあったパースの後は捨てて作り直す（同じ集合のオブジェクトは残らない）
    assert not any(after.get(number) is cached for number, cached in before.items())
