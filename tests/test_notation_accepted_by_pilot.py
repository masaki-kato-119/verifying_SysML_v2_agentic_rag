"""参照実装（Pilot 0.63.1）が受け付ける書き方を構文エラーにしないこと（2026-12-27）。

宣言の種類 × 修飾子 × 名前・多重度・型・`:>`・値の書き方と、本体に置ける要素、式の演算子を総当たりで Pilot と比べ
（約 1 万 5 千通り）、こちらだけが構文エラーにしていた形を直した。ここには形ごとの代表を置く。
"""

import pytest

from sysml_v2_checker_advanced.antlr_transformer import parse_sysml_antlr
from sysml_v2_checker_advanced.semantic_model import lint_text_with_locations

_HEAD = "package P { metadata def M; part def T; part def T2; package Q { part def T; }\npart f; part g; part h;\n"

_KINDS = ["part", "item", "attribute", "port", "action", "state", "calc", "constraint", "requirement", "concern",
          "case", "analysis", "verification", "use case", "view", "viewpoint", "rendering", "occurrence", "individual",
          "connection", "interface", "flow", "message", "enum", "allocation"]
_TAILS = ["c[1] : T", "c : T[1]", "c :> g[1]", "c : T :> g", "c :> g : T", "c : Q::T", "c : T, T2", "c defined by T",
          "c references g", ":>> g", "c = f", "c := f", "c default f", "c default = f", "c : T = f", "c[1] = f"]


def _syntax_errors(text):
    ast = parse_sysml_antlr(text)
    return ast.get("message") if ast.get("type") == "error" else None


@pytest.mark.parametrize("kind", _KINDS)
def test_every_kind_takes_the_same_declaration(kind):
    tails = [t for t in _TAILS if not (kind == "allocation" and ("=" in t or "default" in t))]
    body = "\n".join(f"part def H{i} {{ {kind} {t}; }}" for i, t in enumerate(tails))
    assert _syntax_errors(_HEAD + body + "\n}") is None


@pytest.mark.parametrize("kind", [k for k in _KINDS if k not in ("individual", "enum")])
def test_every_kind_takes_the_same_modifiers(kind):
    prefixes = ["ref", "derived", "abstract", "variation", "constant", "derived ref", "abstract ref", "private", "#M",
                "derived abstract constant ref", "in", "out", "end"]
    body = "\n".join(f"part def H{i} {{ {p} {kind} c; }}" for i, p in enumerate(prefixes))
    assert _syntax_errors(_HEAD + body + "\n}") is None


@pytest.mark.parametrize("text", [
    "attribute r = +x;", "attribute r = x % 2;", "attribute r = x === x;", "attribute r = x !== x;",
    "attribute r = b xor b;", "attribute r = x @ T;", "attribute r = x @@ M;",
    "part def :> T;", "calc def :> C;", "metadata def :> M;", "variation part def V;", "private individual part def I;",
    "case def K { part f; 1 > 0 }", "use case def K { part f; 1 > 0 }", "event occurrence <s> c;",
    "state def S { part f; attribute a; port p; action a2; }", "enum e { part f; }",
])
def test_other_forms(text):
    assert _syntax_errors(_HEAD + "attribute x; attribute b; calc def C;\n" + text + "\n}") is None


@pytest.mark.parametrize("text", [
    "allocation c = f;", "state def S { subject c; }", "state def S { filter true; }", "individual ref item c : T;",
    "calc def C { 1 + 1 in x; }", "#M abstract part c;",
])
def test_forms_pilot_rejects_are_still_syntax_errors(text):
    assert _syntax_errors(_HEAD + text + "\n}")


def _last(text):
    return parse_sysml_antlr("part def T; part f;\n" + text)["children"][-1]


def test_the_declaration_is_recorded_for_every_kind():
    node = _last("abstract constant ref state c[2] : T = f;")
    assert (node["type"], node["name"], node["type_name"]) == ("state_usage", "c", "T")
    assert node["isAbstract"] and node["isConstant"] and node["isRef"]
    assert node["multiplicity"] == _last("part c[2] : T;")["multiplicity"] is not None
    assert node["value"]["reference"] == "f"
    assert _last("derived requirement c default f;")["defaultValue"]["reference"] == "f"
    assert _last("variation use case c;")["variability"] == "variation"
    assert _last("view c : ~T;")["type_name"] == "~T"


def test_new_operators_are_recorded():
    value = _last("attribute r = f xor f;")["value"]
    assert (value["type"], value["op"]) == ("binary_expr", "xor")
    value = _last("attribute r = f @@ T;")["value"]
    assert (value["type"], value["op"], value["type_name"]) == ("classification_expr", "@@", "T")


def test_result_expression_of_a_case():
    node = _last("case def K { attribute x = 1; x > 0 }")
    assert [c["type"] for c in node["children"]] == ["attribute_usage", "result_expression_member"]


def _errors(text):
    _, _, issues = lint_text_with_locations(text)
    return [i["message"] for i in issues if i["severity"] == "error"]


def test_no_false_errors_on_the_new_forms():
    # 名前の無い定義と、end を持たない variation は、参照実装では正しい
    assert _errors("package P { calc def E; calc def :> E; metadata def M; metadata def :> M; use case def U;"
                   " use case def :> U; }") == []
    assert _errors("package P { part def H { variation connection c; variation interface i; } }") == []
    # `x @@ M` の x は値でなく要素を指すので、届くかどうかの規則の対象でない
    assert _errors("package P { metadata def M; part def H { attribute x; calc def C { x @@ M } } }") == []
