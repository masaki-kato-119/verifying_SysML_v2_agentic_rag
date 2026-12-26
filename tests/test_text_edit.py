"""コメントと書式を保った編集（F5: text_edit.py）。"""

import pytest

from sysml_v2_checker_advanced.text_edit import (
    EditError,
    apply_changes,
    format_element,
    merge_text,
    tokenize,
)

MODEL = """// ポンプのモデル
package Plant {
    private import ScalarValues::*;

    // ---- 部品 ----

    // 水をくみ上げる
    part def Pump {
        attribute  level : Real = 1.0;   // 目盛り
        attribute rate : Real;

        port outlet;
    }
    part def Tank;

    part plant {
        part pump : Pump;
        part tank : Tank;
        connect pump.outlet to tank;
        attribute total : Real = pump.level + pump.rate;
    }
}
"""


def edit(text, *changes):
    return apply_changes({"M.sysml": text}, list(changes)).files["M.sysml"]


def diff(old, new):
    """(消えた行, 足された行)"""
    import difflib
    lines = [x for x in difflib.ndiff(old.split("\n"), new.split("\n")) if x[0] in "+-"]
    return [x[2:] for x in lines if x[0] == "-"], [x[2:] for x in lines if x[0] == "+"]


# ---------------------------------------------------------------- 書き直しの取り込み

def test_same_tokens_keep_the_text():
    squashed = "\n".join(line.split("//")[0].strip() for line in MODEL.split("\n") if line.split("//")[0].strip())
    assert merge_text(MODEL, squashed) == MODEL
    assert merge_text(MODEL, MODEL) == MODEL


def test_only_the_changed_statement_changes():
    new = MODEL.replace("  level : Real = 1.0;   // 目盛り", " level : Real = 2.5;").replace("    ", "  ")
    assert diff(MODEL, merge_text(MODEL, new)) == (
        ["        attribute  level : Real = 1.0;   // 目盛り"],
        ["        attribute  level : Real = 2.5;   // 目盛り"])


def test_added_statement_uses_the_indentation_of_the_file():
    new = MODEL.replace("    ", "  ").replace("  part def Tank;", "  part def Tank {\n    // 容量\n    attribute size : Real;\n  }")
    assert diff(MODEL, merge_text(MODEL, new)) == (
        ["    part def Tank;"],
        ["    part def Tank {", "        // 容量", "        attribute size : Real;", "    }"])


def test_removed_statement_takes_its_comment_but_not_the_heading():
    new = "package Plant { private import ScalarValues::*; part def Tank; part plant; }"
    merged = merge_text(MODEL, new)
    assert "---- 部品 ----" in merged and "くみ上げる" not in merged and "目盛り" not in merged


def test_new_comment_is_taken():
    new = MODEL.replace("    part def Tank;", "    part def Tank; // 上のタンク")
    assert merge_text(MODEL, new) == new


def test_text_with_syntax_errors_and_crlf():
    broken = "package P {\r\n  import A::*;\r\n  part x : X;\r\n}\r\n"
    assert merge_text(broken, "package P {\n private import A::*;\n part x : X;\n}") == \
        "package P {\r\n  private import A::*;\r\n  part x : X;\r\n}\r\n"


def test_indentation_inside_a_doc_comment_is_format():
    old = "package P {\r\n\tdoc\r\n\t/*\r\n\t * a\r\n\t */\r\n\tpart x;\r\n}\r\n"
    assert merge_text(old, "package P {\n  doc /*\n   * a\n   */\n  part x;\n}\n") == old
    changed = merge_text(old, "package P {\n  doc /*\n   * b\n   */\n  part x;\n}\n")
    assert "* b" in changed and "\tpart x;" in changed


def test_line_comment_never_swallows_code():
    old = "package P {\n    part a; // c\n    part b;\n}\n"
    merged = merge_text(old, "package P { part a; part z; part b; }")
    assert [t.text for t in tokenize(merged)] == "package P { part a ; part z ; part b ; }".split()


# ---------------------------------------------------------------- 足す・消す

def test_insert_at_the_end_after_and_before():
    new = edit(MODEL, {"op": "insert", "parent": "Plant::Pump", "text": "attribute power : Real;"})
    assert diff(MODEL, new) == ([], ["", "        attribute power : Real;"])  # 直前の 2 つが空行で区切られている
    new = edit(MODEL, {"op": "insert", "parent": "Plant::Pump", "text": "attribute power : Real;",
                       "after": "Plant::Pump::level"})
    assert diff(MODEL, new) == ([], ["        attribute power : Real;"])
    assert new.index("level") < new.index("power") < new.index("rate")
    new = edit(MODEL, {"op": "insert", "parent": "Plant", "text": "part def Valve;", "before": "Plant::Pump"})
    assert "    part def Valve;\n\n    // 水をくみ上げる\n    part def Pump" in new


def test_insert_opens_a_body():
    new = edit(MODEL, {"op": "insert", "parent": "Plant::Tank", "text": "part a {\npart b;\n}"})
    assert diff(MODEL, new) == (["    part def Tank;"], [
        "    part def Tank {", "        part a {", "            part b;", "        }", "    }"])


def test_insert_into_one_line_body_and_empty_file():
    assert edit("part def A { part x; }\n", {"op": "insert", "parent": "A", "text": "part y;"}) == \
        "part def A { part x; part y; }\n"
    assert edit("part def A {}\n", {"op": "insert", "parent": "A", "text": "part y;"}) == \
        "part def A {\n    part y;\n}\n"
    assert edit("", {"op": "insert", "parent": "$root", "text": "part def A;"}) == "part def A;\n"


def test_delete_takes_the_comments_of_the_element():
    new = edit(MODEL, {"op": "delete", "target": "Plant::Pump::level"})
    assert diff(MODEL, new) == (["        attribute  level : Real = 1.0;   // 目盛り"], [])
    new = edit(MODEL, {"op": "delete", "target": "Plant::Pump"})
    assert "---- 部品 ----\n\n    part def Tank;" in new and "くみ上げる" not in new
    new = edit(MODEL, {"op": "delete", "target": "Plant::Tank"})
    assert "    }\n\n    part plant {" in new


def test_delete_the_last_element_of_a_file_without_a_final_newline():
    assert edit("part a;\npart b;", {"op": "delete", "target": "b"}) == "part a;"
    assert edit("part a;\r\npart b;", {"op": "delete", "target": "b"}) == "part a;"
    # 改行の種類が混ざっていても、改行だけを消す
    assert edit("part c;\r\npart a; // 日本\npart b;", {"op": "delete", "target": "b"}) == "part c;\r\npart a; // 日本"


def test_delete_includes_the_prefix():
    text = "action def A {\n    action a;\n    then action b;\n    then action c;\n}\n"
    assert edit(text, {"op": "delete", "target": "A::b"}) == "action def A {\n    action a;\n    then action c;\n}\n"


# ---------------------------------------------------------------- 置き換え・動かす

def test_replace_changes_only_what_differs():
    new = edit(MODEL, {"op": "replace", "target": "Plant::Pump", "text":
                       "part def Pump {\n  attribute level : Real = 1.0;\n  attribute rate : Integer;\n  port outlet;\n}"})
    assert diff(MODEL, new) == (["        attribute rate : Real;"], ["        attribute rate : Integer;"])


def test_move_reindents_and_keeps_comments():
    new = edit(MODEL, {"op": "move", "target": "Plant::Pump", "parent": "Plant::Tank"})
    assert "    part def Tank {\n        // 水をくみ上げる\n        part def Pump {\n" \
           "            attribute  level : Real = 1.0;   // 目盛り\n" in new
    assert new.count("part def Pump") == 1
    with pytest.raises(EditError, match="自分の中"):
        edit(MODEL, {"op": "move", "target": "Plant", "parent": "Plant::Pump"})


# ---------------------------------------------------------------- 名前の変更

def test_rename_follows_references_and_leaves_other_names():
    text = MODEL.replace("part def Tank;", "part def Tank { attribute level : Real; }")
    new = edit(text, {"op": "rename", "target": "Plant::Pump::level", "name": "height"})
    assert diff(text, new) == (
        ["        attribute  level : Real = 1.0;   // 目盛り",
         "        attribute total : Real = pump.level + pump.rate;"],
        ["        attribute  height : Real = 1.0;   // 目盛り",
         "        attribute total : Real = pump.height + pump.rate;"])


def test_rename_across_files_and_redefinitions():
    files = {"A.sysml": "package A {\n    part def Base { part engine; }\n}\n",
             "B.sysml": "package B {\n    private import A::*;\n    part car : Base { part :>> engine { part p; } }\n"
                        "    part q = car.engine.p;\n    part engine;\n    part r = engine;\n}\n"}
    r = apply_changes(files, [{"op": "rename", "file": "A.sysml", "target": "A::Base::engine", "name": "motor"}])
    assert "part motor;" in r.files["A.sysml"]
    assert "part :>> motor {" in r.files["B.sysml"] and "car.motor.p" in r.files["B.sysml"]
    assert "part engine;\n    part r = engine;" in r.files["B.sysml"]
    assert r.unverified == []


def test_rename_finds_types_followed_by_other_clauses():
    text = "package P {\n    part def V;\n    part def W;\n    part def C :> V;\n    part q;\n" \
           "    part a : V :> q;\n    part b : W, V :> q;\n    part c :> q : V;\n    part def L :> L;\n" \
           "    connection def D { end part x : V crosses y.x; end part y : V; }\n}\n"
    new = edit(text, {"op": "rename", "target": "P::V", "name": "Vehicle"})
    assert new == text.replace(" V", " Vehicle")
    assert "part def M :> M;" in edit(text, {"op": "rename", "target": "P::L", "name": "M"})


def test_rename_reaches_aliases_and_metadata_values():
    text = "package P {\n    metadata def M { attribute why : W; attribute how : W; }\n    attribute def W;\n" \
           "    alias w for W;\n    part p { @M { why = 1; how = 2; } }\n}\n"
    assert edit(text, {"op": "rename", "target": "P::M::why", "name": "reason"}) == text.replace("why", "reason")
    assert edit(text, {"op": "rename", "target": "P::W", "name": "Text"}) == text.replace("W;", "Text;")


def test_rename_reaches_the_right_side_of_a_comparison():
    text = "package P {\n    attribute low;\n    attribute <hi> high;\n    attribute ok = low < high + 1;\n}\n"
    assert "ok = low < top + 1;" in edit(text, {"op": "rename", "target": "P::high", "name": "top"})


def test_rename_reaches_a_function_passed_by_name():
    text = "package P { calc def f; attribute xs; attribute a = xs->reduce f; attribute b = xs->reduce P::f + 1; }"
    assert edit(text, {"op": "rename", "target": "P::f", "name": "sum2"}) == text.replace("def f", "def sum2").replace(
        "reduce f", "reduce sum2").replace("P::f", "P::sum2")


def test_rename_of_a_duplicated_name():
    text = "package P {\n    part a;\n    part a;\n}\n"
    assert edit(text, {"op": "rename", "target": "$root::a#2", "name": "b"}) == "package P {\n    part a;\n    part b;\n}\n"
    with pytest.raises(EditError, match="2 つ以上"):
        edit(text.replace("}", "    part c :> a;\n}"), {"op": "rename", "target": "$root::a#2", "name": "b"})


def test_rename_quotes_and_refuses_collisions():
    assert "part def 'state' " in edit(MODEL, {"op": "rename", "target": "Plant::Pump", "name": "state"})
    assert "part pump : 'My pump';" in edit(MODEL, {"op": "rename", "target": "Plant::Pump", "name": "My pump"})
    with pytest.raises(EditError, match="すでにあります"):
        edit(MODEL, {"op": "rename", "target": "Plant::Pump", "name": "Tank"})
    text = "package P {\n    part x;\n    part a {\n        part y;\n        part r = x;\n    }\n}\n"
    with pytest.raises(EditError, match="指す先が変わります"):  # y が x になると、r の x の先が変わる
        edit(text, {"op": "rename", "target": "P::a::y", "name": "x"})


# ---------------------------------------------------------------- まとめて当てる

def test_changes_are_against_the_original_text():
    changes = [{"op": "rename", "target": "Plant::Pump", "name": "WaterPump"},
               {"op": "delete", "target": "Plant::plant::total"},
               {"op": "insert", "parent": "Plant::Pump", "text": "attribute power : Real;", "after": "Plant::Pump::rate"},
               {"op": "move", "target": "Plant::Tank", "parent": "Plant", "before": "Plant::Pump"}]
    new = edit(MODEL, *changes)
    assert new == edit(MODEL, *reversed(changes))
    assert "part pump : WaterPump;" in new and "total" not in new and "power" in new
    assert new.index("part def Tank") < new.index("part def WaterPump")


def test_rename_inside_a_moved_or_deleted_element():
    new = edit(MODEL, {"op": "rename", "target": "Plant::Pump::level", "name": "height"},
               {"op": "move", "target": "Plant::Pump", "parent": "Plant"})
    assert "attribute  height : Real" in new and "pump.height" in new
    new = edit(MODEL, {"op": "rename", "target": "Plant::Tank", "name": "Vessel"},
               {"op": "delete", "target": "Plant::plant"})
    assert "part def Vessel;" in new and "part plant" not in new


@pytest.mark.parametrize("change, message", [
    ({"op": "delete", "target": "Plant::Nope"}, "ありません"),
    ({"op": "insert", "parent": "Plant", "text": "part def ;;"}, "構文エラー"),
    ({"op": "insert", "parent": "Plant"}, "text が要ります"),
    ({"op": "explode"}, "op は"),
    ({"op": ["delete"]}, "op は"),
    ({"op": "delete", "target": "Plant", "x": "1"}, "使えません"),
    ({"op": "delete", "target": 1}, "文字列"),
    ({"op": "delete", "target": "Plant", "file": "N.sysml"}, "N.sysml"),
])
def test_errors(change, message):
    with pytest.raises(EditError, match=message):
        edit(MODEL, change)


def test_overlapping_changes_and_broken_files():
    with pytest.raises(EditError, match="重なっています"):
        edit(MODEL, {"op": "delete", "target": "Plant::Pump"}, {"op": "delete", "target": "Plant::Pump::level"})
    with pytest.raises(EditError, match="構文エラーがある"):
        edit("package P { part def }", {"op": "delete", "target": "P"})


def test_format_element():
    text = "part a {\n  // note\n  attribute x : Real =\n  1.0;\n      part b { part c; }\n}"
    assert format_element(text, "  ") == \
        "  part a {\n      // note\n      attribute x : Real =\n          1.0;\n      part b { part c; }\n  }"
