"""複数ファイルのモデル（model_files.py、ScopeResolver の other_asts、MCP の lint_sysml_file）。

どの例も、参照実装（Pilot 0.62.0）がフォルダごと検証したときに同じ判定をすることを確かめた形
（2026-10-22、sysml_models/eval/linter_gen の AGV モデルと probe）。
"""

from pathlib import Path

import pytest

from sysml_v2_checker_advanced.model_files import load_other_files, model_files
from sysml_v2_checker_advanced.semantic_model import lint_text_with_locations

DEFS = """package Defs {
    private import ScalarValues::*;
    item def Order { attribute id : String; }
    port def CmdPort { in item order : Order; }
    part def Vehicle {
        attribute maxSpeed : Real;
        port cmd : CmdPort;
    }
    private part def Hidden;
}
part def Top;
private part def TopPrivate;
private import ScalarValues::*;
"""

BEHAVIOR = """package Behavior {
    private import Defs::*;
    action def Plan { in order : Order; }
    action mission {
        action plan : Plan;
        action drive;
    }
    item def Go;
    state def Modes {
        entry; then idle;
        state idle;
        state moving;
        transition first idle accept Go then moving;
    }
}
"""


def _errors(text: str, *others: str) -> list:
    from sysml_v2_checker_advanced.parser import parse_sysml

    ast, issues, dicts = lint_text_with_locations(text, other_asts=[parse_sysml(o) for o in others])
    assert ast.get("type") != "error"
    return sorted((d["line"], d["message"]) for d in dicts if d["severity"] == "error")


def _structure(body: str) -> str:
    return "package Structure {\n    private import Defs::*;\n    private import Behavior::*;\n" + body + "\n}\n"


def test_correct_cross_file_references_are_clean():
    text = _structure("""    part v : Vehicle {
        attribute redefines maxSpeed = 1.5;
        perform mission.plan;
        exhibit state modes : Modes;
    }
    part t : Top;
    part tp : TopPrivate;""")
    assert _errors(text, DEFS, BEHAVIOR) == []


@pytest.mark.parametrize("body, reference", [
    ("    part v : Vehicl;", "Vehicl"),  # ほかのファイルの型の名前の誤記
    ("    part v : Vehicle { attribute redefines maxSped = 1.5; }", "maxSped"),  # 継承した feature
    ("    part v : Vehicle { perform mission.plann; }", "plann"),  # ほかのファイルの action の中
    ("    part v : Vehicle;\n    part w : Vehicle;\n    connect v.cmd to w.cmmd;", "cmmd"),  # 連鎖の先
    ("    part h : Hidden;", "Hidden"),  # private なメンバーは import で見えない
    ("    part y : Defs::Nope;", "Defs::Nope"),
    # ほかのファイルの最上位の import は、そのファイルの中だけに効く
    ("    attribute s : String;", "String"),
])
def test_mistakes_against_other_files_are_found(body, reference):
    messages = [message for _line, message in _errors(_structure(body), DEFS, BEHAVIOR)]
    assert any(f"'{reference}'" in m for m in messages), messages


def test_same_file_mistakes_are_found_when_importing_other_files():
    # 以前は、中身を知らないパッケージの import があると、解決できない名前をすべて「不明」にしていた
    text = BEHAVIOR.replace("then moving;", "then movng;").replace("accept Go", "accept Goo")
    messages = [message for _line, message in _errors(text, DEFS)]
    assert any("'movng'" in m for m in messages), messages
    assert any("'Goo'" in m for m in messages), messages


def test_interface_end_with_end_name_is_resolved():
    text = """package P {
    port def PD;
    part def A { port p : PD; }
    interface def I { end x : PD; end y : PD; }
    part s {
        part a : A;
        part b : A;
        interface i : I connect x ::> a.nosuch to y ::> b.p;
    }
}
"""
    assert [message for _line, message in _errors(text)] == ["Couldn't resolve reference to Feature 'nosuch'."]


def test_connection_end_heads_are_checked_on_the_end_line():
    # 参照実装は端の先頭の名前を出し、`x ::> a.p` の端は端の行に出す
    text = """package P {
    port def PD;
    part def A { port p : PD; }
    interface def I { end x : PD; end y : PD; }
    part s {
        part a : A;
        part b : A;
        connect a.p to nob.p;
        connect a to nob2;
        interface i : I
            connect x ::> a.p to y ::> nob3.p;
        bind a.p = nob4.p;
    }
}
"""
    assert _errors(text) == [
        (8, "Couldn't resolve reference to Feature 'nob'."),
        (9, "Couldn't resolve reference to Feature 'nob2'."),
        (11, "Couldn't resolve reference to Feature 'nob3'."),
        (12, "Couldn't resolve reference to Feature 'nob4'."),
    ]


def test_accept_type_is_reported_on_the_accept_line():
    text = """package P {
    item def Go;
    state def S {
        entry; then idle;
        state idle;
        state moving;
        transition t
            first idle
            accept Goo
            then moving;
    }
}
"""
    errors = _errors(text)
    assert [(line, message.split(" accept ")[0]) for line, message in errors] == [
        (9, "Couldn't resolve reference to Type 'Goo'.")]
    assert "item def Goo;" in errors[0][1]  # 古い規則のヒントを引き継ぐ


def test_named_end_has_the_members_of_its_subsetted_feature():
    # `connect lugNut ::> wheel.lugNut` の端 lugNut は wheel.lugNut のメンバーを持つ
    # （held-out の SysML-v2-Release Vehicle_Example）
    text = """package P {
    port def LP;
    port def CP { port p1 : LP; }
    part def Wheel { port lugNut : CP; }
    part def Hub { port shank : CP; }
    interface def WH { end lugNut : CP; end shank : CP; }
    interface def F { end a : LP; end b : LP; }
    part s {
        part wheel : Wheel;
        part hub : Hub;
        interface wh : WH connect lugNut ::> wheel.lugNut to shank ::> hub.shank {
            interface f : F connect a ::> lugNut.p1 to b ::> shank.p1;
            interface g : F connect a ::> lugNut.p2 to b ::> shank.p1;
        }
    }
}
"""
    assert _errors(text) == [(13, "Couldn't resolve reference to Feature 'p2'.")]


def test_named_ends_of_nary_connection_are_members():
    # `connect (x ::> a.p, y ::> b.p)` の x・y（held-out の Arrowhead_Framework_Example）
    text = """package P {
    item def M;
    port def MP { out item m : M; }
    part def A { port p : MP; }
    part a : A;
    part b : A;
    connection c connect (x ::> a.p, y ::> b.p) {
        flow of M from x.m to y.m;
        flow of M from x.m to z.m;
    }
}
"""
    assert _errors(text) == [(9, "Couldn't resolve reference to Feature 'z'.")]


def test_model_files_follow_validate_sysml_rules(tmp_path: Path):
    (tmp_path / "a.sysml").write_text(DEFS, encoding="utf-8")
    (tmp_path / "b.sysml").write_text(BEHAVIOR, encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.sysml").write_text("package C;", encoding="utf-8")
    (tmp_path / "broken.sysml").write_text("package Broken { part x }", encoding="utf-8")
    target = str(tmp_path / "b.sysml")
    # file_path だけ: 同じフォルダ（サブフォルダは含めない）
    assert [p.name for p in model_files(target)] == ["a.sysml", "broken.sysml"]
    # directory: サブフォルダも含める
    assert [p.name for p in model_files(target, str(tmp_path))] == ["a.sysml", "broken.sysml", "c.sysml"]
    # "" は 1 ファイルだけ
    assert model_files(target, "") == []
    others = load_other_files(model_files(target), base=tmp_path)
    # 構文エラーのファイルは、エラー回復で読めた部分を使う（参照実装と同じく、ほかのファイルに見せる）
    assert others.loaded == ["a.sysml", "broken.sysml"] and others.partial == ["broken.sysml"]
    assert others.unparsable == []


def test_definitions_before_a_syntax_error_in_another_file_are_visible():
    # 参照実装は、構文エラーのあるファイルの回復で読めた部分の要素をほかのファイルに見せる
    # （AGV の probe m02: 別のファイルの action の中のセミコロン抜けのあとも、その前の定義は解決する）
    broken = """package Behavior {
    action def Plan;
    action mission {
        action plan : Plan;
        first start;
        then plan
        then done;
    }
}
"""
    from sysml_v2_checker_advanced.model_files import parse_other_file

    other, errors = parse_other_file(broken)
    assert errors and other is not None
    text = "package S {\n    private import Behavior::*;\n    part p { perform mission.plan; perform mission.plann; }\n}\n"
    ast, _issues, dicts = lint_text_with_locations(text, other_asts=[other])
    assert [d["message"] for d in dicts if d["severity"] == "error"] == [
        "Couldn't resolve reference to Feature 'plann'."]


def test_mcp_lint_sysml_file_reads_the_folder(tmp_path: Path):
    # MCP サーバ（fastmcp）を読めない環境では、この 1 件だけ飛ばす（名前解決の試験は fastmcp に依らない）
    try:
        from sysml_v2_checker_advanced import mcp_server
    except ImportError as exc:
        pytest.skip(f"MCP サーバを読み込めない: {exc}")
    lint = getattr(mcp_server.lint_sysml_file, "fn", mcp_server.lint_sysml_file)
    (tmp_path / "Defs.sysml").write_text(DEFS, encoding="utf-8")
    (tmp_path / "Behavior.sysml").write_text(BEHAVIOR, encoding="utf-8")
    target = tmp_path / "Structure.sysml"
    target.write_text(_structure("    part v : Vehicle { perform mission.plan; }"), encoding="utf-8")

    result = lint(str(target))
    assert result["success"] and result["summary"]["errors"] == 0, result["issues"]
    assert result["scope"] == "directory" and result["loaded"] == ["Behavior.sysml", "Defs.sysml"]

    single = lint(str(target), directory="")
    assert single["scope"] == "file" and single["summary"]["errors"] > 0

    text_lint = getattr(mcp_server.lint_sysml_text, "fn", mcp_server.lint_sysml_text)
    replaced = text_lint(_structure("    part v : Vehicl;"), file_path=str(target))
    assert any("'Vehicl'" in i["message"] for i in replaced["issues"]), replaced["issues"]


def test_flow_end_may_name_the_enclosing_interface():
    # interface の本体の flow の端が、その interface 自身の名前から始まる形は参照実装で通る
    # （フォルダ単位のコーパスの SysML-v2-Release ServerSequenceRealization-3）
    text = """package P {
    item def Msg;
    port def PP { in ref m : Msg; }
    interface def PI { end source : ~PP; end target : PP; }
    part a { port p : ~PP; }
    part b { port p : PP; }
    interface pi : PI connect a.p to b.p {
        flow f from pi.source.m to pi.target.m;
    }
}
"""
    assert _errors(text) == []


def test_reference_positions_found_by_the_folder_corpus():
    # フォルダ単位のコーパスでファイルをまたぐ誤記を見逃した位置（2026-10-22）。どれも参照実装と同じ指摘
    text = """package G {
    private import ScalarValues::*;
    item def Sig;
    item def Msg { attribute x : Real; }
    port def MP { out item m : Msg; }
    part def Eng { port fp : MP; attribute d : Real; }
    calc def Vel { in a : Real; return : Real; }
    part car {
        part e : Eng;
        part c : Eng;
        flow f1 of Msgg from c.fp.m to e.fp.m;
        attribute v : Real = Vell(1.0);
        attribute w : Real = Vel(1.0);
        item s : Msg = new Msgx();
        ref part sub :> c.noo;
        action act {
            action r1 accept Sigg via c.fp;
            action r2 accept Sig via c.fp;
        }
        flow f3 of Msg
            from c.fp.m to e.fp.mx;
    }
}
"""
    assert _errors(text) == [
        (11, "Couldn't resolve reference to Type 'Msgg'."),        # flow の `of T`
        (12, "Couldn't resolve reference to Element 'Vell'."),      # 式の中の呼び出し
        (12, "Must invoke a behavior or a behavioral feature"),     # 呼び出す名前が無い（Pilot 0.63.0 も重ねる）
        (14, "Couldn't resolve reference to Element 'Msgx'."),      # new T(...)
        (15, "Couldn't resolve reference to Feature 'noo'."),       # 部分集合の先の連鎖
        (17, "Couldn't resolve reference to Type 'Sigg'."),         # action の中の accept
        (21, "Couldn't resolve reference to Feature 'mx'."),        # flow の端は端の行に出す
    ]


def test_library_functions_need_an_import():
    # 参照実装は import していないライブラリの関数の呼び出しを未解決にする
    text = """package H {
    private import ScalarValues::*;
    package Inner { calc def Acc { in a : Real; return : Real; } }
    part p {
        attribute a1 : Real = sqrt(2.0);
        attribute a3 : Real = Inner::Acc(1.0);
        attribute a4 : Real = Inner::Accx(1.0);
    }
}
"""
    assert _errors(text) == [(5, "Couldn't resolve reference to Element 'sqrt'."),
                             (5, "Must invoke a behavior or a behavioral feature"),
                             (7, "Couldn't resolve reference to Element 'Inner::Accx'."),
                             (7, "Must invoke a behavior or a behavioral feature")]


def test_prefix_metadata_base_type_and_lambda_parameter_chains():
    # `#service port p1` は baseType（global_sd）のメンバーを持つ。特化の無い metadata は何も足さない。
    # ラムダの型のある引数の連鎖は、その型から確かめる
    text = """package M {
    private import Metaobjects::SemanticMetadata;
    private import ControlFunctions::forAll;
    port def SD { out item retall; }
    port global_sd : SD;
    metadata def <service> SDM :> SemanticMetadata { :>> baseType = global_sd meta SysML::PortUsage; }
    metadata def <tag> Tag;
    part a {
        #service port p1;
        #tag port p2 { out item q; }
    }
    part b {
        attribute y = a.p1.retal;
        attribute z = a.p2.qq;
    }
    part def W { attribute r; }
    part def A { part wheel : W; }
    constraint def C { in xs : A[4]; xs->forAll {in ref w: A; w.wheel.rr > 0} }
}
"""
    assert [(line, message) for line, message in _errors(text) if "resolve" in message] == [
        (13, "Couldn't resolve reference to Feature 'retal'."),
        (14, "Couldn't resolve reference to Feature 'qq'."),
        (18, "Couldn't resolve reference to Feature 'rr'."),
    ]


def test_expression_chain_kind_word_and_arrow_calls():
    # 式の中の連鎖の先: 2 つ（`a.bx`）は Element、3 つ以上は Feature（参照実装、2026-10-23 に確認）。
    # `->` の呼び出しの名前も、import していなければ未解決
    text = """package K {
    private import ScalarValues::*;
    private import SequenceFunctions::size;
    part def C { attribute m : Real; }
    part def B { part c : C; attribute n : Real; }
    part def A { part b : B; }
    part a : A;
    attribute v1 = a.bx;
    attribute v2 = a.b.nx;
    attribute v4 = a.bx.c.m;
    constraint k1 { a.bx == a.b.c.m }
    attribute u = a->size();
    attribute w = a->isEmpty();
}
"""
    assert _errors(text) == [
        (8, "Couldn't resolve reference to Element 'bx'."),
        (9, "Couldn't resolve reference to Feature 'nx'."),
        (10, "Couldn't resolve reference to Feature 'bx'."),
        (11, "Couldn't resolve reference to Element 'bx'."),
        (13, "Couldn't resolve reference to Element 'isEmpty'."),
        (13, "Must invoke a behavior or a behavioral feature"),
    ]


def test_arrow_function_names_are_resolved():
    # `->reduce f` の f は型への参照として調べる。定義でも usage でもよい（参照実装、2026-12-26 に確認）
    text = """package K {
    private import ScalarValues::*;
    private import NumericalFunctions::*;
    private import ControlFunctions::reduce;
    attribute xs : Real[*];
    calc def f { in a : Real; in b : Real; return : Real = a + b; }
    calc g : f;
    attribute v1 = xs->reduce max;
    attribute v2 = xs->reduce '+';
    attribute v3 = xs->reduce K::f;
    attribute v4 = xs->reduce g;
    attribute v5 = xs->reduce nope;
    attribute v6 = xs->reduce K::nope;
}
"""
    assert _errors(text) == [
        (12, "Couldn't resolve reference to Type 'nope'."),
        (13, "Couldn't resolve reference to Type 'K::nope'."),
    ]


_ARROW_MODEL = """package K {
    private import ScalarValues::*;
    private import NumericalFunctions::*;
    private import ControlFunctions::*;
    private import SequenceFunctions::*;
    part def R { attribute d : Real; }
    part def W { attribute m : Real; part r : R; }
    part def W2 :> W { part q; }
    part ws : W[*];
    part p1;
    attribute one : Real;
    calc def f { in a : W[*]; return : Real = 1; }
    calc def f2 { in a : W[*]; in b : Real; return : Real = 1; }
    calc def mk { in a : W[*]; return x : W; }
    calc def mk2 :> mk;
    calc def mk3 { in a : W[*]; return x :> ws; }
    calc def mk4 :> mk { return y : W2; }
    calc def mk5 { in a : W[*]; ws }
    calc def mk6 { in a : W[*]; return x = ws; }
    calc g : mk;
    action def act { in a : W[*]; out o : W; }
    requirement def rq { subject a : W[*]; ref part k : W; }
    ref v = %s;
}
"""
_NOT_A_BEHAVIOR = "Must invoke a behavior or a behavioral feature"
_NO_PARAMETER = "Must correspond to one input parameter of the invoked type"


def _missing(name, kind="Element"):
    return f"Couldn't resolve reference to {kind} '{name}'."


@pytest.mark.parametrize("value, messages", [
    # 呼び出せないもの
    ("ws->nope()", [_missing("nope"), _NOT_A_BEHAVIOR]),
    ("ws->nope {in w : W; w.m > 1}", [_missing("nope"), _NOT_A_BEHAVIOR]),
    ("ws->nope max", [_missing("nope"), _NOT_A_BEHAVIOR]),
    ("ws->reduce nope", [_missing("nope", "Type")]),
    ("ws->one()", [_NOT_A_BEHAVIOR]),
    ("ws->W()", [_NOT_A_BEHAVIOR]),
    # 引数（受け手が 1 つ目）
    ("ws->f()", []),
    ("ws->f(1)", [_NO_PARAMETER]),
    ("ws->f max", [_NO_PARAMETER]),
    ("ws->f2(1)", []),
    ("ws->f2 max", []),
    ("ws->f2(1, 2)", [_NO_PARAMETER]),
    ("ws->f2(b = 1)", []),
    ("ws->f2(c = 1)", [_missing("c", "Feature"), _NO_PARAMETER]),
    # 結果のメンバー
    ("ws->mk().r.d", []),
    ("ws->mk().zz", [_missing("zz")]),
    ("ws->mk().r.zz", [_missing("zz", "Feature")]),
    ("(ws->mk()).r.zz", [_missing("zz", "Feature")]),
    ("mk(ws).r", []),
    ("mk(ws).zz", [_missing("zz")]),
    ("ws->mk2().r", []),
    ("ws->mk2().zz", [_missing("zz")]),
    ("ws->mk3().m", []),
    ("ws->mk3().zz", [_missing("zz")]),
    ("ws->mk4().r", []),
    ("ws->mk4().q", []),
    ("ws->mk5().r", [_missing("r")]),
    ("ws->mk6().r", [_missing("r")]),  # 型の無い `return x = v;` は、v の型を引き継がない
    ("ws->g().r", []),
    ("ws->g().zz", [_missing("zz")]),
    ("ws->select {in w : W; w.m > 1}.m", [_missing("m")]),  # 結果は Anything
    ("ws->head().m", [_missing("m")]),
    ("ws->reduce max.zz", [_missing("zz")]),
    ("ws->nope().zz", [_missing("nope"), _missing("zz"), _NOT_A_BEHAVIOR]),
    # 本体の引数
    ("ws->select {in w; w.m > 1}", [_missing("m")]),
    ("ws->select {in w : Nope; w.m > 1}", [_missing("m"), _missing("Nope", "Type")]),
    ("ws.?{in w : W; w.m > 1}", []),
    ("ws.?{in w : W; attribute k = w.m; k > 1}.m", []),
    ("ws.?{in w : W; w.zz > 1}", [_missing("zz")]),
    ("ws.{in w : W; w.m}", []),
])
def test_arrow_calls_like_the_reference_implementation(value, messages):
    assert sorted(m for _line, m in _errors(_ARROW_MODEL % value)) == sorted(messages)


@pytest.mark.parametrize("value, messages", [
    # 括弧・添字・型の変換・生成の結果のメンバー
    ("(ws).m", []),
    ("(ws).zz", [_missing("zz")]),
    ("(ws).r.zz", [_missing("zz", "Feature")]),
    ("(ws,).m", []),
    ("(ws,).zz", [_missing("zz")]),
    ("ws#(1).m", []),
    ("ws#(1).zz", [_missing("zz")]),
    ("(ws as W2).q", []),
    ("(ws as W2).zz", [_missing("zz")]),
    ("(ws as Nope).zz", [_missing("Nope", "Type")]),  # 原因だけ
    ("(as W).zz", [_missing("zz")]),
    ("new W().r.d", []),
    ("new W().zz", [_missing("zz")]),
    ("(all W).zz", [_missing("zz")]),
    ("(ws meta SysML::PartUsage).name", []),
    ("(ws meta SysML::PartUsage).zz", [_missing("zz")]),
    ("(nope).zz", [_missing("nope")]),
    # 値を選ぶ・集める
    ("ws.?{in w : W; true}.m", []),
    ("ws.?{in w : W; true}.zz", [_missing("zz")]),
    ("ws.{in w : W; w.r}.d", [_missing("d")]),
    # 結果が Anything の式
    ("(ws, p1).m", [_missing("m")]),
    ("(if true ? ws else p1).m", [_missing("m")]),
    ("(1 + 2).num", [_missing("num")]),
    ("(1 + 2).self", []),
    ("(null).zz", [_missing("zz")]),
    ("K::ws.zz.yy", [_missing("zz", "Feature")]),
    # 振る舞い・型を呼んだ結果
    ("ws->act().o", []),
    ("ws->act().zz", [_missing("zz")]),
    ("ws->rq().k", [_missing("k")]),
    ("ws->W().m", [_NOT_A_BEHAVIOR]),
    ("ws->W().zz", [_NOT_A_BEHAVIOR, _missing("zz")]),
    # 標準ライブラリの関数
    ("ws->size()", []),
    ("ws->size(1)", [_NO_PARAMETER]),
    ("size(ws, 1)", [_NO_PARAMETER]),
    ("max(1, 2)", []),
    ("max(1, 2, 3)", [_NO_PARAMETER]),
    ("ws->select {in w : W; true}", []),
    ("ws->size {in w : W; true}", [_NO_PARAMETER]),
    ("size(seq = ws)", []),
    ("size(foo = ws)", [_missing("foo", "Feature"), _NO_PARAMETER]),
    ("Real(1)", [_NOT_A_BEHAVIOR]),
    ("ISQ::mass(1)", [_NOT_A_BEHAVIOR]),
    # 同じ引数に 2 回
    ("f2(b = 1, b = 2)", ["Parameter already bound"]),
    ("ws->f2(a = ws)", ["Parameter already bound"]),
    ("new W(m = 1, m = 2)", ["Feature already bound"]),
    # 式の本体で宣言した名前
    ("ws->select {in w : W; (w as W2).zz > 1}", [_missing("zz")]),
    ("ws->select {in w; w#(1).zz > 1}", [_missing("zz")]),
    ("ws->select {in part w : W; w.m > 1}", []),
    ("ws->select {in part w : W; w.zz > 1}", [_missing("zz")]),
    ("ws->select {in w : W, W2; w.q == 1}", []),
    ("ws->select {in w :> ws; w.m > 1}", []),
    ("ws->select {in w :> nope; true}", [_missing("nope", "Feature")]),
    ("ws->select {in w :> ws.zz; true}", [_missing("zz", "Feature")]),
    ("ws->select {in w = ws; w.m > 1}", [_missing("m")]),
    ("ws->select {in w : W; ref part k :> w; k.m > 1}", []),
    ("ws->select {in w : W; ref part k :> w; k.zz > 1}", [_missing("zz")]),
    ("ws->reduce {in w : W; in x : W; x.zz}", [_missing("zz")]),
    ("ws->select {in w : K; true}", [_missing("K", "Type")]),
])
def test_results_of_expressions_like_the_reference_implementation(value, messages):
    assert sorted(m for _line, m in _errors(_ARROW_MODEL % value)) == sorted(messages)


_PART_TYPE = "An occurrence, item or part must be typed by occurrence definitions."
_VALUE_MODEL = """package K {
    part def A { attribute m; }
    part def F { part a : A; part g = a; }
    part def F2 :> F { part b; }
    part f : F;
    part f2 : F2;
%s
}
"""


@pytest.mark.parametrize("members, messages", [
    # 型を書かず値だけを書いた feature は、値の式の結果からメンバーを引き継ぐ
    ("part k = f; part l = k.a;", []),
    ("part k = f; part l = k.zz;", [_missing("zz")]),
    ("part k = f.a; attribute l = k.m;", []),
    ("part k = f.a; attribute l = k.zz;", [_missing("zz")]),
    ("part l = f.g.m;", [_PART_TYPE]),  # 型の無い attribute は DataValue
    ("part l = f.g.zz;", [_missing("zz", "Feature")]),
    ("part l = new F().g.m;", [_PART_TYPE]),
    ("part k = new F2(); part l = k.b;", []),
    ("part k = f as F2; part l = k.b;", []),
    ("part k = f as F2; part l = k.zz;", [_missing("zz")]),
    ("item k = f; part l = k.a;", []),
    ("ref k = f; part l = k.a;", []),
    ("k = f; part l = k.a;", []),
    ("attribute k = f->ControlFunctions::select {in x; true}; part l = k.zz;", [_missing("zz")]),
    ("part k = (f, f2); part l = k.a;", [_missing("a")]),
    ("part k = f { part own; } part l = k.a; part n = k.own;", []),
    ("part k = f { ref part u = a; }", []),
    ("part k = f; part j :> k; part l = j.a;", []),
    ("part k = f; connect k.a.m to f.a.m;", []),
    ("part def H { part h = f; } part def H2 :> H { part l = h.a; }", []),
    # 型を書けば、値の型は引き継がない
    ("part k : F = f2; part l = k.b;", [_missing("b")]),
    ("part k :> f = f2; part l = k.b;", [_missing("b")]),
    # `default` の値と、引数・subject・actor の値も引き継がない
    ("part k default f; part l = k.a;", [_missing("a")]),
    ("action def G { in i = f; part l = i.a; }", [_missing("a")]),
    ("requirement def R { subject s = f; part l = s.a; }", [_missing("a")]),
    # 値の名前が解決できなければ、何も引き継がない
    ("part k = nope; part l = k.a;", [_missing("nope"), _missing("a")]),
    ("part l = (nope).a;", [_missing("nope")]),
    # 互いを値に持つものは分からない
    ("part x1 = x2; part x2 = x1; part l = x1.a;", []),
])
def test_a_feature_takes_the_type_of_its_value_like_the_reference_implementation(members, messages):
    assert sorted(m.split(" 型の種類")[0] for _line, m in _errors(_VALUE_MODEL % members)) == sorted(messages)


def test_a_parameter_in_an_expression_typed_by_a_usage():
    assert [(line, m.split(". ")[0]) for line, m in _errors(_ARROW_MODEL % "ws->select {in w : ws; true}")] == [
        (_ARROW_MODEL.count("\n", 0, _ARROW_MODEL.index("ref v")) + 1, "A usage must be typed by definitions")]


@pytest.mark.parametrize("member, wrong", [
    ("calc c { return = 1; }", "`return`"),
    ("calc c { return; }", "`return`"),
    ("calc c { in default = 1; }", "`in`"),
    ("action c { out := 1; }", "`out`"),
    ("part c { in = 1; }", "`in`"),
    ("calc c { return : Real = 1; }", None),
    ("calc c { return x = 1; }", None),
    ("calc c { return attribute = 1; }", None),
    ("calc c { return ref = 1; }", None),
    ("calc c { return [1] = 1; }", None),
    ("calc c { return ordered = 1; }", None),
    ("calc c { in :>> x = 1; }", None),
    ("attribute c = f(1, b = 1);", "'f'"),
    ("attribute c = f(a = 1, 1);", "'f'"),
    ("attribute c = new T(1, b = 1);", "'T'"),
    ("attribute c = f(a = 1, b = 1);", None),
])
def test_forms_that_are_syntax_errors_in_the_reference_implementation(member, wrong):
    found = [m for _line, m in _errors("package K {\n    private import ScalarValues::*;\n    " + member + "\n}\n")
             if "構文エラー" in m]
    assert (len(found) == 1 and wrong in found[0]) if wrong else not found
