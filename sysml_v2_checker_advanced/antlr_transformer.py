"""SysMLMin.g4（ANTLR4）のパース木を、AST dict へ変換するアダプタ。

package / part def / attribute、part usage、connect、flow（part本体内）、
action の item パラメータ、requirement の doc、state の entry、
port def / port usage、import など、生成するAST形状は本ファイルが正
（single source of truth）である。

linter.py は素の dict しか見ないため、ここで正しい形の dict を返せば
linter.py 側は無修正でパーサーの出力にも使える。
"""

from typing import Dict, List, Optional, Tuple

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

from .antlr.generated.SysMLMinLexer import SysMLMinLexer
from .antlr.generated.SysMLMinParser import SysMLMinParser
from .antlr.generated.SysMLMinVisitor import SysMLMinVisitor


class _CollectingErrorListener(ErrorListener):
    """構文エラーを例外にせず蓄積する（parse_sysml()のエラー辞書形式に合わせるため）。"""

    def __init__(self):
        super().__init__()
        self.errors = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        self.errors.append(f"{msg} (line {line}, column {column})")


def _qualified_name_text(ctx) -> str:
    """QualifiedNameContext（式の中では DottedNameContext）を、書いたままの区切りの文字列（'a.b.c'・'Q::a.b'）にする。
    各セグメントはIDまたはQUOTED_NAME（`'Boil Water'.w`のように単一引用符名も
    パスの一部に使える。引用符を外しエスケープを解除する）。"""
    parts = []
    for child in ctx.getChildren():
        text = child.getText()
        if text.startswith("'") and text.endswith("'"):
            parts.append(text[1:-1].replace("\\'", "'").replace("\\\\", "\\"))
        else:
            parts.append(text)
    return "".join(parts)


def _namespace_path_text(ctx) -> str:
    """NamespacePathContext を 'a::b::c' 形式の文字列にする（KerMLの名前空間パス、`::`区切り）。

    各セグメントはIDだけでなくQUOTED_NAME（`DataFunctions::'*'`のような演算子名の
    引用形）も取りうる。`_qualified_name_text`と同じロジックで引用符を外し
    エスケープを解除する。`.`区切り（`interfacingPorts.incomingTransfersToSelf`）
    も受理するが、出力文字列表現は常に`::`区切りへ正規化する（区切り文字の違いに
    意味上の差は無いため）。"""
    parts = []
    for child in ctx.getChildren():
        text = child.getText()
        if text in ("::", "."):
            continue
        if text.startswith("'") and text.endswith("'"):
            parts.append(text[1:-1].replace("\\'", "'").replace("\\\\", "\\"))
        else:
            parts.append(text)
    return "::".join(parts)


_BODY_RULES = {  # 要素の規則 -> それを並べる本体の規則
    "partBodyElement": ("partBody",),
    "memberBodyElement": ("memberBody",),
    "metadataBodyElement": ("metadataBody",),
    "actionBodyElement": ("actionBody", "useCaseBody"),
    "stateBodyElement": ("stateBody",),
    "enumBodyElement": ("enumBody",),
    "caseBodyElement": ("caseBody",),
}


def _members(ctx, element: str) -> list:
    """`ctx` の本体に並ぶ要素。本体の規則（partBody など）を通して書かれたものも、直接書かれたものも返す。"""
    direct = getattr(ctx, element, None)
    if direct is not None:
        return direct()
    for name in _BODY_RULES[element]:
        method = getattr(ctx, name, None)
        found = method() if method is not None else None
        for body in found if isinstance(found, list) else [found]:
            if body is not None:
                return getattr(body, element)()
    return []


def _elements_and_result(ctx, element: str) -> list:
    """本体（calcBody・caseBody・memberBody）の要素と、最後の結果の式。本体が無い（`;` で終わる）ときは空。"""
    body = getattr(ctx, element.replace("Element", ""))()
    if body is None:
        return []
    result = body.resultExpressionMember()
    return getattr(body, element)() + ([result] if result is not None else [])


def _calc_elements(ctx) -> list:
    return _elements_and_result(ctx, "calcBodyElement")


def _misuse(wrong, message: str) -> Dict:
    """参照実装が受け付けない書き方の印（付帯情報になる）。"""
    return {"misuse": message} if wrong else {}


def _lambda_param(ctx) -> Optional[Dict]:
    """`{in x : T; ...}` の引数の宣言（LambdaParamContext。無ければ None）。"""
    if ctx is None:
        return None
    type_ctx = ctx.namespacePath()
    extra = {"line": ctx.start.line}
    if type_ctx is not None:
        extra.update(typeRelation=ctx.relation.text, typeName_source=_path_text(type_ctx))
    return _with_extra({
        "name": _simple_name_text(ctx.simpleName()),
        "isRef": ctx.isRef is not None,
        "typeName": _namespace_path_text(type_ctx) if type_ctx is not None else None,
    }, extra)


def _path_text(ctx) -> str:
    """NamespacePathContext を、`.` だけなら 'a.b'、`::` があれば 'a::b' の形にする。"""
    return ("::" if "::" in ctx.getText() else ".").join(name for name, _sep in _namespace_path_segments(ctx))


def _namespace_path_segments(ctx) -> list:
    """namespacePathの各セグメントを`(セグメント名, 直前の区切り文字)`の
    リストにする（先頭セグメントの区切りは`None`）。`_namespace_path_text`は
    区切り文字の違いを意味の差とみなさず出力を常に`::`へ正規化して
    捨ててしまうため、`B0::p0.myDefIn`（`B0`→`p0`はfeatureアクセスに
    `::`を誤用、`p0`→`myDefIn`は正しく`.`）のように、パス中のどの区切りが
    実際に`::`だったかをセグメント単位で保持する必要がある。
    accessible feature path制約（2026-08-28、発見。KerMLの`::`は型/
    パッケージ限定の名前空間解決専用で、feature（usage）へのネストした
    アクセスには`.`を使うべきという制約）の判定専用のヘルパー。"""
    segments = []
    pending_separator = None
    for child in ctx.getChildren():
        text = child.getText()
        if text in ("::", "."):
            pending_separator = text
            continue
        if text.startswith("'") and text.endswith("'"):
            seg_text = text[1:-1].replace("\\'", "'").replace("\\\\", "\\")
        else:
            seg_text = text
        segments.append((seg_text, pending_separator))
        pending_separator = None
    return segments


def _optional_qualified_name_text(ctx):
    """QualifiedNameContext が省略可能な箇所用（entry;/do;/exit;のように名前無しもある）。"""
    return _qualified_name_text(ctx) if ctx is not None else None


def _optional_simple_name_text(ctx):
    """SimpleNameContext が省略可能な箇所用
    （`attribute :>> num: Real;`のようにローカル名を省略できるusageがある）。"""
    return _simple_name_text(ctx) if ctx is not None else None


def _simple_name_text(ctx) -> str:
    """SimpleNameContext(ID|QUOTED_NAME) をPythonの文字列にする。

    QUOTED_NAME（'Coffee Brewing Sequence' のような単一引用符名）は
    引用符を外し、`\\'` `\\\\` のエスケープを解除する
    （参照: KerMLExpressions.xtext の terminal UNRESTRICTED_NAME）。
    """
    # `<S> 'spoofing'` のように短い名前が前に付くことがある（KerML の Identification）。名前は
    # 最後の終端記号。短い名前だけの宣言（`part <p1>;`）は短い名前を名前として扱う
    short = getattr(ctx, "shortName", None)
    if short is not None:
        names = [c for c in ctx.getChildren()
                 if getattr(c, "symbol", None) is not None and c.symbol is not short and c.getText() not in ("<", ">")]
        text = names[-1].getText() if names else short.text
    else:
        text = ctx.getText()
    return _unquote_text(text)


def _unquote_text(text: str) -> str:
    """`'Provide Power'`のような単一引用符名から引用符を外し、
    `\\'` `\\\\` のエスケープを解除する（_simple_name_textと同じロジック。
    typeRef=(ID | QUOTED_NAME)のような生Tokenの`.text`/`.getText()`は
    QUOTED_NAMEでも引用符付きのまま返るため、型解決（self.types/
    self.symbolsはいずれも_simple_name_text経由の引用符無しキー）に使う
    type_name等では別途この関数で剥がす必要がある。2026-08-28、730件
    パース失敗の要因分析で発見）。"""
    if text.startswith("'") and text.endswith("'"):
        inner = text[1:-1]
        return inner.replace("\\'", "'").replace("\\\\", "\\")
    return text


class AnnotatedNode(dict):
    """AST の値としては持たない付帯情報（`extra`）を属性で持つ dict。

    `==` は普通の dict と同じに比べるので、AST を完全一致で比べる既存のテストに影響しない。
    付帯情報は名前解決（scope_resolver）だけが `extra_of()` で読む。dict(...) でコピーすると失われ、
    そのときは付帯情報を使う判定が働かないだけになる。
    """

    extra: Dict


# 付帯情報として属性へ移すキー（visit() の上書きで、ノードの dict から取り除く）
_EXTRA_KEY_SUFFIX = "_source"
# 端の行（flow・message の `from a.x to b.y` は先頭と違う行にありうる。参照実装は端の行に出す）
_EXTRA_LINE_SUFFIX = "_line"
# declaresAction: `entry action x;`・`do action x : T;`・`exit action x;` の action キーワード（宣言。キーワードの
# 無い `entry x;` は既存の action への参照。Pilot 0.63.0 で確認、2026-10-23）
# continues: state の本体の `then x;`・`accept T then x;`（直前の要素からの遷移。`transition` の無い形）
# misuse: 文法では受け付けるが、参照実装では構文エラーになる書き方の説明（member_rules が指摘する。2026-12-27）
_EXTRA_KEYS = frozenset({"referenceForm", "declaresAction", "assignKeyword", "messageTyped", "isInitial", "misuse", "continues",
                         "afterParameter"})


# 宣言の規則が共通に持つラベル（_fill_declaration）
_MODIFIERS = frozenset({"isDerived", "isAbstract", "isConstant", "isRef", "isIndividual", "isThen"})
_DECLARATION_LABEL_NAMES = (
    "isDerived", "isAbstract", "isConstant", "isRef", "isIndividual", "isThen", "variability", "portion",
    "value", "defaultValue", "conjugated", "preMult", "midMult", "postMult", "lateMult",
)
_TAIL_LISTS = frozenset({"preKind", "preTarget", "postKind", "postTarget", "extraTypeRefs"})
_TAIL_LABELS = (
    "preMult", "preKind", "preTarget", "midMult", "conjugated", "typeRef", "extraTypeRefs", "postMult",
    "postKind", "postTarget", "lateMult", "value", "defaultValue",
)
_TAIL_METHODS: Dict[type, Tuple[str, ...]] = {}  # 規則の文脈の型 -> 後半の規則（`frame c;` と `frame concern c;` は違う規則）
_DECLARATION_LABELS: Dict[type, tuple] = {}  # 規則の文脈の型 -> その規則にあるラベル
# 値を _fill_declaration で読む宣言（ほかの宣言は自分で読む）
_VALUE_FILLED = frozenset({
    "state_usage", "calculation_usage", "constraint_usage", "case_usage", "analysis_case_usage",
    "verification_case_usage", "use_case_usage", "include_use_case_usage", "view_usage", "viewpoint_usage",
    "rendering_usage", "concern_usage", "connection_usage", "interface_usage", "individual_usage",
    "exhibit_state_usage", "assert_constraint_usage", "flow_usage", "action_usage", "enum_usage",
    "message_usage", "perform_action", "portion_usage", "port_usage", "requirement_usage",
    "satisfy_requirement_usage", "entry_action", "do_action", "exit_action", "frame_statement", "render_stmt",
    "verify_requirement_usage", "enum_literal",
})
# `:=`（初期値）を書ける宣言。代入文（`assign x := v;`）は宣言ではない
_NO_INITIAL_VALUE = frozenset({"assignment_stmt"})


def _tail_of(tree):
    """宣言の後半（featureTail など）の文脈。無ければ None。"""
    return next((tail for tail in (getattr(tree, name)() for name in _TAIL_METHODS.get(type(tree)) or ())
                 if tail is not None), None)


_NO_ASSIGN_KEYWORD = "代入には `assign` が要る（`entry assign x := v;`）"
_UNARY_CONTEXTS = (SysMLMinParser.UnaryMinusExprContext, SysMLMinParser.UnaryPlusExprContext,
                   SysMLMinParser.NotExprContext, SysMLMinParser.BitwiseNotExprContext)


def _word_texts(ctx) -> list:
    """文脈の字句の並び（入れ子も含む）。"""
    if ctx.getChildCount() == 0:
        return [ctx.getText()]
    return [text for child in ctx.getChildren() for text in _word_texts(child)]


def _with_extra(node: Dict, extra: Dict) -> Dict:
    if not extra:
        return node
    annotated = AnnotatedNode(node)
    annotated.extra = dict(extra)
    return annotated


def extra_of(node, key: str):
    """AnnotatedNode の付帯情報（無ければ None）。"""
    return (getattr(node, "extra", None) or {}).get(key)


def _move_extra(node: Dict) -> Dict:
    keys = [k for k in node if k in _EXTRA_KEYS or k.endswith(_EXTRA_KEY_SUFFIX) or k.endswith(_EXTRA_LINE_SUFFIX)]
    if not keys:
        return node
    extra = {k: node[k] for k in keys}
    return _with_extra({k: v for k, v in node.items() if k not in extra}, extra)


def _colon_source(key: str, ctx) -> Dict:
    """端の参照を `::` で書いていたときだけ、元の文字列を `<key>_source` に残す。

    端の参照は `.` と `::` を区別せず `::` に正規化して持つ（_namespace_path_text）。
    参照実装は feature の中を `::` でたどると `Must be an accessible feature` を返すので、
    区別が要る（段階 B、scope_resolver）。キーが無ければ元は `.` 区切りだったと分かる。
    既存の AST の完全一致のテストを壊さないよう、`::` が無いときはキーを足さない。
    """
    text = ctx.getText() if ctx is not None else ""
    return {f"{key}_source": text} if "::" in text else {}


def _path_source(key: str, ctx) -> Dict:
    """`_colon_source` と同じ。引用符のある名前（`via 'a.b'.c`）も、区切りを取り違えないよう元の文字列を残す。"""
    text = ctx.getText() if ctx is not None else ""
    return {f"{key}_source": text} if "::" in text or "'" in text else {}


def _end_line(key: str, ctx) -> Dict:
    """端の行を `<key>_line` に残す（visit() が付帯情報へ移すので、AST の完全一致のテストは変わらない）。"""
    return {f"{key}_line": ctx.start.line} if ctx is not None else {}


class SysMLMinASTVisitor(SysMLMinVisitor):
    """パース木の各ノードをAST dictに組み立てる。"""

    def __init__(self):
        super().__init__()
        # Semantic Model基盤（SysMLv2_SemanticModel_拡張仕様書.md 5.1章）。
        # visitXxx群が返すASTノードdict自体は一切書き換えず、id(node)をキーに
        # 元のctx（ParserRuleContext）を退避するだけの副作用。stable_id/
        # source_rangeの計算はparse_sysml_with_semantic_model()側の別パスで
        # このマップを使って行う（visit()はpost-orderで呼ばれるため、visit()の
        # 中では親のstable_idがまだ決まっておらずここでは計算できない）。
        self._ctx_by_node_id: Dict[int, object] = {}
        # 登録したノード。作り直して捨てたノードの id が別のノードに使い回されると、関係の無いctxが付くので、
        # 読み終わるまで捨てない（2026-12-28）
        self._registered: List[Dict] = []

    # エラー回復後の木を読むとき（parse_sysml_with_semantic_model_recovering）。True なら、形の崩れた
    # 部分木（子の無い文脈など）で例外になっても、その部分木だけを {"type": "recovered_error"} にして
    # 残りを読む（以前はファイル全体を読めなかったとみなし、ほかのファイルからも見えなかった。
    # 参照実装は回復で読めた部分の要素を見せる。2026-10-22、フォルダ単位のコーパス）
    recovering = False

    def visit(self, tree):
        self._adopt_tail(tree)
        if self.recovering:
            try:
                node = super().visit(tree)
            except Exception:  # noqa: BLE001 -- 回復後の木は形が崩れうる。その部分木だけを捨てる
                return {"type": "recovered_error"}
        else:
            node = super().visit(tree)
        if isinstance(node, dict):
            if "type" in node and self._writes_initial_value(tree) and node["type"] not in _NO_INITIAL_VALUE:
                if node["type"] == "constraint_stmt":
                    inner = _with_extra(node["children"][0], {
                        **(getattr(node["children"][0], "extra", None) or {}), "isInitial": True})
                    self._register(tree, inner)
                    node["children"][0] = inner
                else:
                    node["isInitial"] = True
            node = _move_extra(node)
        if isinstance(node, dict) and "type" in node:
            self._register(tree, node)
        # special_stmt は中身（dependency など）を包むだけ。前置メタデータ・短い名前は中身が持つ
        # （包みにも付けると `#refinement` の未解決を 2 回報告していた。2026-11-05）
        if isinstance(node, dict) and "type" in node and node["type"] != "special_stmt":
            # `#logical part def C;` の前置メタデータ。規則ごとの visitXxx で拾い漏れていたもの
            # （part def など）をここでまとめて補う（2026-10-16、段階 B の名前解決で発見）
            annotations = getattr(tree, "prefixMetadataAnnotation", None)
            if not node.get("prefixMetadata") and callable(annotations) and annotations():
                node["prefixMetadata"] = [_namespace_path_text(a.namespacePath()) for a in annotations()]
            self._fill_declaration(tree, node["children"][0] if node["type"] == "constraint_stmt" else node)
            # 宣言名の短い名前（`item <'DS-1'> credentials`。simpleName の中にある）。規則が自分で
            # 短い名前を持つもの（part def など）はそのまま
            if not node.get("shortName"):
                simple = getattr(tree, "simpleName", None)
                simple_ctx = simple() if callable(simple) else None
                if isinstance(simple_ctx, list):
                    simple_ctx = simple_ctx[0] if len(simple_ctx) == 1 else None
                short = getattr(simple_ctx, "shortName", None) if simple_ctx is not None else None
                if short is not None:
                    node["shortName"] = short.text
        return node

    @staticmethod
    def _adopt_tail(tree) -> None:
        """宣言の後半（featureTail・caseTail・allocationTail）のラベルを、宣言の文脈へ写す（visitXxx は宣言から読む）。"""
        cls = type(tree)
        methods = _TAIL_METHODS.get(cls)
        if methods is None:
            methods = _TAIL_METHODS[cls] = tuple(m for m in ("featureTail", "caseTail", "allocationTail") if hasattr(cls, m))
        if not methods:
            return
        tail = _tail_of(tree)
        for name in _TAIL_LABELS:
            if tail is not None:
                setattr(tree, name, getattr(tail, name, None))  # allocation には値が無い
            elif not hasattr(tree, name):  # 後半の無い選択肢（`exhibit s;` など）と、エラー回復後の木
                setattr(tree, name, [] if name in _TAIL_LISTS else None)

    @staticmethod
    def _writes_initial_value(tree) -> bool:
        """値を `:=` で書いた宣言か（`attribute x := 3;`・`attribute x default := 3;`）。"""
        if getattr(tree, "value", None) is None and getattr(tree, "defaultValue", None) is None:
            return False
        tail = _tail_of(tree)
        return any(child.getText() == ":=" for at in (tree, tail) if at is not None
                   for child in at.getChildren() if child.getChildCount() == 0)

    def _fill_declaration(self, tree, node: Dict) -> None:
        """宣言の修飾子・値・多重度のうち、規則ごとの visitXxx が読まなかったものを補う（2026-12-27）。

        参照実装の文法では、どの種類の宣言にも同じ修飾子（`derived`・`constant` など）・多重度の位置・値
        （`= x`・`default x`）を書ける。以前は種類ごとに一部しか受け付けず、正しい書き方を構文エラーに
        していた。書かれていないときはキーを足さない（既存の AST を変えない）。
        """
        labels = _DECLARATION_LABELS.get(type(tree))
        if labels is None:
            labels = _DECLARATION_LABELS[type(tree)] = tuple(n for n in _DECLARATION_LABEL_NAMES if hasattr(tree, n))
        for label in labels:
            written = getattr(tree, label)
            if written is None:
                continue
            if label in _MODIFIERS:
                # 引数の `ref`（`in ref x`）は kind が持つ
                if not node.get(label) and not (label == "isRef" and node["type"] == "param"):
                    node[label] = True
            elif label == "variability":
                node[label] = node.get(label) or written.text
                if written.text == "variation" and any(
                        child.getChildCount() == 0 and child.getText() == "variant" for child in tree.getChildren()):
                    node["isVariant"] = True  # `variant variation part x;`
                    if node["type"] == "feature_usage":
                        node["misuse"] = "`variant` の後ろに `variation` を書くなら、キーワード（`part` など）が要る"
            elif label == "portion":
                node["portionKind"] = written.text
            elif label in ("value", "defaultValue"):
                if node.get(label) is None and node["type"] in _VALUE_FILLED:
                    node[label] = self.visit(written)
            elif label == "conjugated":
                if node.get("type_name") and not node["type_name"].startswith("~"):
                    node["type_name"] = "~" + node["type_name"]
                    if node.get("type_names"):
                        node["type_names"] = [node["type_name"], *node["type_names"][1:]]
            elif node.get("multiplicity") is None:  # preMult・midMult・postMult・lateMult
                node["multiplicity"] = self._multiplicity_dict(written)
        visibility = getattr(tree, "visibilityIndicator", None)
        if labels and callable(visibility) and not node.get("visibility") and visibility() is not None:
            node["visibility"] = visibility().getText()

    def _register(self, ctx, node: Dict) -> None:
        """visit()ディスパッチを経由しない箇所からctxを明示的に紐付ける口。

        `*_stmt`ラッパー内で組み立てるinnerノード（flow_from_stmt等）や
        `_binary_part()`の結果（interface_part/connector_part）は、
        自身が`self.visit()`の戻り値そのものにならない（他ノードの
        入れ子フィールド値になる）ため、visit()のオーバーライドだけでは
        ctxが登録されない。拡張仕様書5.2章のカバレッジギャップへの対応。
        """
        self._ctx_by_node_id[id(node)] = ctx
        self._registered.append(node)

    # --- フェーズ1 ---------------------------------------------------------

    def visitModel(self, ctx: SysMLMinParser.ModelContext) -> Dict:
        # .sysml ファイルは暗黙のルート名前空間（package でくくらなくてよい）。
        # トップレベル要素が package 単体1個だけならそれをそのままルートにし、
        # それ以外（0個、複数、package以外の単体）は {"type": "root", ...} で包む。
        elements = [self.visit(el) for el in ctx.topLevelElement()]
        if len(elements) == 1 and elements[0].get("type") == "package":
            return elements[0]
        return {"type": "root", "children": elements}

    def visitTopLevelElement(self, ctx: SysMLMinParser.TopLevelElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitPackageDef(self, ctx: SysMLMinParser.PackageDefContext) -> Dict:
        # `standard library package <USCU> USCustomaryUnits { ... }`という
        # ShortName注釈。
        children = [self.visit(el) for el in ctx.topLevelElement()]
        visibility_ctx = ctx.visibilityIndicator()
        return {
            "type": "package",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "children": children,
            **({"visibility": visibility_ctx.getText()} if visibility_ctx is not None else {}),
        }

    def visitPackageBodyElement(self, ctx: SysMLMinParser.PackageBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitPartDef(self, ctx: SysMLMinParser.PartDefContext) -> Dict:
        # `public abstract part def Vehicle { ... }`（comprehensive_data_loss.sysml）・
        # `private part def Automobile;`（Package Example.sysml）のように
        # visibilityIndicatorを持ちうる（2026-08-29、235件パース失敗の
        # 要因分析で発見）。
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "part_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `part def <xx> Name { ... }`のようなShortName注釈。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "isIndividual": ctx.isIndividual is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            # `variation part def V { ... }`のようなVariability機能の先頭
            # 修飾子（2026-08-28、730件パース失敗の要因分析で発見）。
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "children": children,
        }

    def visitInheritanceClause(self, ctx: SysMLMinParser.InheritanceClauseContext) -> Dict:
        # "base"は先頭の基底1つだけを持たせる。理由: linter.pyの継承チェックの
        # 大半（_check_part_def/_check_interface_def等7箇所以上、linter.py:399等）
        # は`base`をそのまま`_find_type_in_symbols(base)`へ渡す単純な完全一致
        # 検索で、カンマ区切り文字列を分割する処理を持たない。カンマ+スペース
        # 区切り文字列（"A, B"）を渡すと、これらの箇所が実在する型の複数基底
        # 指定を「存在しない型 'A, B'」という誤検出にしてしまう。
        # `_check_subclassification_part`（linter.py:2302）だけがカンマ区切り
        # 文字列を分割する処理を持つが、多数派の単純な完全一致検索を壊してまで
        # 少数派に合わせる価値は無いと判断し、"base"は先頭の基底のみにする。
        # 複数基底の全リストは"bases"に別途持たせ、情報としては失わないようにする。
        #
        # 基底型リストは`::`区切りのnamespacePathList
        # （詳細はinheritanceClause規則のコメント参照）。
        bases = [_namespace_path_text(q) for q in ctx.base.namespacePath()]
        # ':>'はKerMLテキスト記法における'subsets'の略記（公式標準ライブラリは
        # attribute defのほぼ全てでこの略記を使う）。linter.py側は
        # kindの具体的な文字列値を分岐に使っていないが、AST上は正規のキーワード名に
        # 正規化しておく方が意味的に一貫する。
        kind_text = "subsets" if ctx.kind.text == ":>" else ctx.kind.text
        result = {"type": "inheritance", "kind": kind_text, "base": bases[0]}
        if len(bases) > 1:
            result["bases"] = bases
        return result

    def _inheritance_dict(self, ctx) -> Dict | None:
        """`inheritanceClause?`を持つ規則のctxから、あれば継承dictを、
        無ければNoneを返す共通ヘルパー。"""
        inheritance_ctx = ctx.inheritanceClause()
        return self.visit(inheritance_ctx) if inheritance_ctx is not None else None

    def visitPartBodyElement(self, ctx: SysMLMinParser.PartBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitItemDef(self, ctx: SysMLMinParser.ItemDefContext) -> Dict:
        # ItemDefinitionはPartDefinitionと完全に同型（公式文法確認済み）。
        # `public item def A { ... }`（ItemTest.sysml）のようにvisibility
        # Indicatorを持ちうる（2026-08-29、235件パース失敗の要因分析で
        # 発見）。
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "item_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `item def <xxx> Name { ... }`のようなShortName注釈。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "isIndividual": ctx.isIndividual is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            # `#fmea item def 'Glucose FMEA Item' { ... }`（14c-Language
            # Extensions.sysml）のような`#Type`前置メタデータ注釈
            # （2026-08-29、add_occurrenceusage_itemdef_prefix_metadata
            # 対応中に発見）。
            **(
                {"prefixMetadata": [_namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()]}
                if ctx.prefixMetadataAnnotation()
                else {}
            ),
            "children": children,
        }

    def visitItemUsage(self, ctx: SysMLMinParser.ItemUsageContext) -> Dict:
        # `ref item :>> localClock : Clock[1] default Time::universalClock
        # { ... }`。partUsageと同型のredefinition機能一式に加え、
        # attributeUsageと同じ既定値節（`default expression`）も持つ。
        # `item :>> vertices [*] = edges.vertices;`のように`=`値代入も
        # 持つ（`default`とは排他）。
        node = self._usage_keyword_node("item_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        # `derived ref item receiverArgument : Expression[0..1] ...`のように
        # `derived`修飾キーワードも持つ（SysML.sysml、177件）。
        node["isDerived"] = ctx.isDerived is not None
        # `individual item ii : II1;`のようなプレフィックス修飾子（2026-08-28、
        # 参照実装比較レポートP0-3で発見）。
        node["isIndividual"] = ctx.isIndividual is not None
        # `ref individual item :>> operator : Alice;`（Boeing.sysml）のように
        # `ref`が`individual`より前に来る語順もある（2026-08-28、730件回帰
        # チェックで発見）。`_usage_keyword_node`が読む`isRef`（ref最後尾）に
        # 加えてこちらも真であれば`isRef`とみなす。
        return node

    def visitRequirementUsage(self, ctx: SysMLMinParser.RequirementUsageContext) -> Dict:
        # `ref requirement :>> self: RequirementCheck;`・`requirement
        # originalRequirements[*] { ... }`のように、`requirement`キーワードの
        # usage形（defではない）。itemUsageと同型の設計に加え、subjectUsageと
        # 同じインライン`= expression`値代入も持つ（`ref requirement
        # requirementVerifications : RequirementCheck[0..*] = obj.
        # requirementVerifications { ... }`、VerificationCases.sysml）。
        node = self._usage_keyword_node("requirement_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        # `requirement references vehicleMass1 { ... }`（8-Requirements.sysml）
        # のように、名前無しの`requirement`直後に`references`キーワード
        # （connectionEndMemberのdirectKindと同じ記号的な同義語）+参照先が
        # 続くこともある（2026-08-29、
        # add_requirementusage_references_form対応中に発見）。
        if ctx.referenceTarget is not None:
            node["reference"] = _namespace_path_text(ctx.referenceTarget)
        return node

    def visitConcernUsage(self, ctx: SysMLMinParser.ConcernUsageContext) -> Dict:
        # `concern`は`requirement`と完全に同型の構造を持つ別キーワード
        # （Requirements.sysmlのみ）。
        node = self._usage_keyword_node("concern_usage", ctx, _members(ctx, "partBodyElement"))
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        return node

    def visitConcernDef(self, ctx: SysMLMinParser.ConcernDefContext) -> Dict:
        # requirementDefと同型。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "concern_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            **({"shortName": ctx.shortName.text} if ctx.shortName is not None else {}),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "children": children,
        }

    @staticmethod
    def _only_visibility_before(ctx, node: Dict) -> Dict:
        """subject・actor・stakeholder の前に書けるのは可視性だけ（注釈は後ろ。`actor #M d;`）。"""
        wrong = ctx.isAbstract is not None or ctx.isRef is not None \
            or len(ctx.prefixMetadataAnnotation()) > len(ctx.postAnnotations)
        return _with_extra(node, _misuse(
            wrong, "subject・actor・stakeholder の前に abstract・ref・注釈は書けない（注釈は `actor #M d;` と後ろに書く）"))

    def visitSubjectUsage(self, ctx: SysMLMinParser.SubjectUsageContext) -> Dict:
        # `subject subj :>> Case::subj;`・`subject studyAlternatives :
        # Anything[1..*] { ... }`・`subject subj default Case::result;`・
        # `subject subj = VerificationCase::subj;`のように、itemUsageと
        # 同型の設計に加え、attributeUsageと同じインライン`= expression`
        # 値代入も持つ。
        node = self._usage_keyword_node("subject_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        return self._only_visibility_before(ctx, node)

    def visitObjectiveUsage(self, ctx: SysMLMinParser.ObjectiveUsageContext) -> Dict:
        node = self._usage_keyword_node("objective_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        return node

    def visitActorUsage(self, ctx: SysMLMinParser.ActorUsageContext) -> Dict:
        # `actor driver : RoadUser;`（use case def本体内のactor宣言）。
        # subjectUsageと同型の設計。
        node = self._usage_keyword_node("actor_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        return self._only_visibility_before(ctx, node)

    def visitStakeholderUsage(self, ctx: SysMLMinParser.StakeholderUsageContext) -> Dict:
        # `stakeholder s : S;`（concern def本体内のstakeholder宣言）。
        # subjectUsageと同型の設計。
        node = self._usage_keyword_node("stakeholder_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        node["defaultValue"] = self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None
        return self._only_visibility_before(ctx, node)

    def visitEnumDef(self, ctx: SysMLMinParser.EnumDefContext) -> Dict:
        # `enum def X { ... }`。bodyは専用のenumBodyElement（enum-literal・doc）を持つ。
        children = [self.visit(el) for el in _members(ctx, "enumBodyElement")]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        return {
            "type": "enum_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "prefixMetadata": prefix_metadata,
            "children": children,
        }

    def visitEnumBodyElement(self, ctx: SysMLMinParser.EnumBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitEnumLiteral(self, ctx: SysMLMinParser.EnumLiteralContext) -> Dict:
        # `low = 0.25;`・`enum 'literal';`・`open { doc ... }`・`uncl : ClassificationLevel = 0;`・
        # `= 60.0;`（名前なし）・`#Security enum secret = 2;`・`enum d :> c;`
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "enum_literal",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_name,
            **type_names,
            **({"redefines": redefines} if redefines else {}),
            "prefixMetadata": [_namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()],
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def _tail_types(self, ctx) -> Tuple[Optional[str], Dict, list]:
        """宣言の後半の (型, 2 つ以上あるときの型の一覧, 特化)。"""
        names = [_namespace_path_text(t) for t in ([ctx.typeRef] if ctx.typeRef is not None else []) + list(ctx.extraTypeRefs)]
        return (names[0] if names else None, {"type_names": names} if len(names) > 1 else {},
                self._redefine_list_namespace(ctx.preKind, ctx.preTarget)
                + self._redefine_list_namespace(ctx.postKind, ctx.postTarget))

    def visitEnumUsage(self, ctx: SysMLMinParser.EnumUsageContext) -> Dict:
        # `enum color : ColorKind;`・`enum color1 = ColorKind::blue;`・
        # `enum size: SizeChoice = 60.0;`（EnumerationTest.sysml）のように、
        # package/part本体直下で`enum def`ではなく`enum`単体キーワードで
        # 既存のenum定義から値を導入するEnumerationUsage（2026-08-29、
        # 730件ベースライン154件エラー要因分析で発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `enum redColor redefines red { }`（DroneModelLogical.sysml）のように
        # redefine節を、`enum e3 : E, EE;`（EnumerationUsage_invalid.sysml）の
        # ように型節のカンマ区切り複数型を持ちうる（occurrenceUsage等と
        # 同じ設計。2026-09、参照実装比較レポートで発見）。
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(p) for p in ctx.extraTypeRefs
        ]
        return {
            "type": "enum_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "redefines": self._redefine_list_namespace(ctx.preKind, ctx.preTarget)
            + self._redefine_list_namespace(ctx.postKind, ctx.postTarget),
            "prefixMetadata": prefix_metadata,
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            "children": [self.visit(el) for el in _members(ctx, "enumBodyElement") or _members(ctx, "partBodyElement")],
        }

    def visitAttributeDef(self, ctx: SysMLMinParser.AttributeDefContext) -> Dict:
        # AttributeDefinitionはPartDefinition/ItemDefinitionと同型。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "attribute_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "children": children,
        }

    def visitAttributeUsage(self, ctx: SysMLMinParser.AttributeUsageContext) -> Dict:
        # 型節（`:` namespacePathList）は常に省略可能（bareのリデファイン宣言が
        # 型を持たないため）。型節はQUOTED_NAME形式（記号を含む型名、例:
        # `'HedströmNumberValue'`）も取りうる。また`attribute <K> kelvin :
        # ThermodynamicTemperatureUnit, TemperatureDifferenceUnit { ... }`の
        # ように、型節がカンマ区切りの複数型を取ることがある
        # （型はfeatureTailのラベルのため、shortNameのQUOTED_NAMEとの
        # 混同は起きない）。
        type_names = [_namespace_path_text(p) for p in ([ctx.typeRef, *ctx.extraTypeRefs] if ctx.typeRef is not None else [])]
        type_name = type_names[0] if type_names else None
        # 1宣言に複数のredefine/subsets節を連続して書ける形に対応するため、
        # redefinesは常にリスト（0件含む）。redefine対象は`::`修飾名にも
        # なり得るためnamespacePathList版を使う（part/port/featureUsageと
        # 同じ扱い）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        visibility_ctx = ctx.visibilityIndicator()
        # 専用のattributeBodyElementは持たず、part/portと共有するpartBodyElement
        # を使う（partBodyElementはvalueBindingStmtも含むため、この統一で
        # 表現力は失われない）。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        # `#mop attribute totalPower ...;`のような`#Type`プレフィックス注釈
        # （2026-08-28、730件回帰チェックで発見。dependencyStmtと同じ形）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `attribute occurs[0..1]: Real;`のように多重度が型節より前に来る
        # こともあるため、preMult/postMultの2ラベルを持つ（connectionUsageと
        # 同じ設計。2026-08-28）。
        return {
            "type": "attribute_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `attribute <isq> ...`のような短縮名注釈（KerMLのShortName、
            # 公式コーパスで5ファイル使用）。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "type_name": type_name,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "inheritance": None,
            "isAbstract": ctx.isAbstract is not None,
            "isConstant": ctx.isConstant is not None,
            # `derived attribute isReference : Boolean[1] ...`のように
            # `derived`修飾キーワードも持つ（SysML.sysml）。
            "isDerived": ctx.isDerived is not None,
            # `derived constant ref attribute y :> x;`（PartTest.sysml）
            # のような`ref`修飾子（2026-08-28、730件回帰チェックで発見）。
            "isRef": ctx.isRef is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "prefixMetadata": prefix_metadata,
            # `attribute x : T = expr;`というインライン値代入
            # （body内のvalueBindingStmtとは別）。
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            # `attribute x : T default expr;`という既定値節（`=`の固定値代入とは
            # 異なり、再定義や継承先で上書き可能な既定値という意味）。
            "defaultValue": self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None,
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "children": children,
        }

    def _redefine_dict(self, kind_token, targets: list[str] | None) -> Dict | None:
        """`:>'/':>>'`（記号形）または`subsets`/`redefines`（textual形）という
        redefine/subsets節1個分をASTへ変換する共通ヘルパー。`kind`は正規の
        キーワード名へ正規化する（inheritanceClauseと同じ考え方。linter.pyは
        kindの文字列値を分岐に使っていないが、AST上の意味を仕様に合わせて
        一貫させるため）。呼び出し側でqualifiedNameList/namespacePathList
        いずれからでもテキストのリストへ変換してから渡す（対象の書き方が
        usage種別によって異なるため）。"""
        if not targets:
            return None
        # case/analysis/verification/use case usageのみ`specializes`（bareの
        # 完全な分類、`case c specializes Case1;`）も取りうるため区別する。
        # 他の呼び出し元ではkind_token.textが"specializes"になることはない。
        if kind_token.text in (":>>", "redefines"):
            kind = "redefines"
        elif kind_token.text == "specializes":
            kind = "specializes"
        elif kind_token.text in ("crosses", "=>"):
            kind = "crosses"
        elif kind_token.text in ("::>", "references"):
            # `#cause causeA ::> a;`（CauseAndEffectExample.sysml）のように、
            # `::>`は`references`キーワードの記号形の同義語であり、
            # subsets/redefinesとは異なるKerMLの関係種別（References）。
            # featureUsageのみがpreKind/postKindの選択肢として持つ
            # （2026-08-28、発見）。`perform action takePhoto[*] ordered
            # references takePicture;`（Action Performance Example.sysml）
            # のように、performActionStmtは記号形`::>`ではなくtextual形
            # 'references'キーワード自体を使う（2026-09、参照実装比較
            # レポートで発見）。
            kind = "references"
        else:
            kind = "subsets"
        result = {"kind": kind, "target": targets[0]}
        if len(targets) > 1:
            result["targets"] = targets
        return result

    def _redefine_list_namespace(self, kind_tokens, target_ctxs) -> list:
        """`preKind+=.../preTarget+=...`のように`+=`で収集された複数の
        redefine/subsets節（namespacePathList、`::`区切り）を、出現順の
        リストへ変換する。1宣言に`:>>`/`:>`を複数連続して書ける形
        （`causes[1..*] :>> causes :> participant`）に対応するため、
        redefinesは「最大1個」ではなく「0個以上」のリストとして扱う。
        attributeUsageもこの版を使うよう統一している。"""
        result = []
        for kind_token, target_ctx in zip(kind_tokens, target_ctxs):
            paths = target_ctx.namespacePath()
            targets = [_namespace_path_text(q) for q in paths]
            redefine = self._redefine_dict(kind_token, targets)
            if redefine:
                if paths:
                    redefine = _with_extra(redefine, _colon_source("target", paths[0]))
                result.append(redefine)
        return result

    def visitMemberBodyElement(self, ctx: SysMLMinParser.MemberBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitMetadataBodyElement(self, ctx: SysMLMinParser.MetadataBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitQualifiedValueStmt(self, ctx: SysMLMinParser.QualifiedValueStmtContext) -> Dict:
        # `@M { P::M::f = 3; }` は `:>> P::M::f = 3;` と同じ
        return {
            "type": "value_binding",
            "kind": "redefines",
            "target": _qualified_name_text(ctx.target),
            "value": self.visit(ctx.value),
            "children": [],
        }

    def visitValueBindingStmt(self, ctx: SysMLMinParser.ValueBindingStmtContext) -> Dict:
        kind = "redefines" if ctx.kind.text == ":>>" else "subsets"
        return {
            "type": "value_binding",
            "kind": kind,
            "target": _qualified_name_text(ctx.target),
            "value": self.visit(ctx.value),
            "children": [],
        }

    # --- フェーズ2: part usage ----------------------------------------------

    def visitPartUsage(self, ctx: SysMLMinParser.PartUsageContext) -> Dict:
        # attributeUsageと同じredefinition機能一式（visibility・ref・
        # 名前省略・redefine節）を持つ。型節は`namespacePath`
        # （`Parts::'OnOffスイッチ'`のような`::`区切り型参照に対応。
        # 単一セグメントの場合はそのままの文字列を返す）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        # `ref part this : Part :>> Action::this, ownedPerformances::this =
        # that as Part { ... }`（Parts.sysml）という`=`値代入も持つ。既存の
        # `expression`プレースホルダーフィールドをそのまま使う。
        # `#system part bm1 : Batmobile { ... }`のような`#Type`プレフィックス
        # 注釈（2026-08-28、730件回帰チェックで発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `part crew[1..*] : Astronaut, LogicalComponentsPackage::Crew :>>
        # crew;`のように型節がカンマ区切りの複数型を取ることがある
        # （2026-08-28、730件パース失敗の要因分析で発見）。
        part_type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(p) for p in ctx.extraTypeRefs
        ]
        return {
            "type": "part_instance",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `part <'1'> b: B;`のようなShortName注釈（2026-08-28、
            # 参照実装比較レポートP1-1で発見）。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "type_name": part_type_names[0] if part_type_names else None,
            **({"type_names": part_type_names} if len(part_type_names) > 1 else {}),
            "role": None,
            # `part missions[1..*] : Mission;`（多重度が型節より先）・
            # `part subcomponents : MassedComponent [*] ...;`（通常順）の
            # 両方があるため、preMult/postMultのどちらか一方
            # （両方同時に現れる実例は無い）を読む。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "inheritance": None,
            "isAbstract": ctx.isAbstract is not None,
            "isConstant": ctx.isConstant is not None,
            "isRef": ctx.isRef is not None,
            # `individual part p : IP1;`のようなプレフィックス修飾子
            # （2026-08-28、参照実装比較レポートP0-3で発見）。
            "isIndividual": ctx.isIndividual is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "prefixMetadata": prefix_metadata,
            "expression": self.visit(ctx.value) if ctx.value is not None else None,
            # `part subcomponents : MassedComponent [*] default null;`の
            # ような既定値節（2026-08-28、730件回帰チェックで発見）。
            "defaultValue": self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None,
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "children": children,
        }

    # --- フェーズ2: connect --------------------------------------------------

    def visitConnectUsage(self, ctx: SysMLMinParser.ConnectUsageContext) -> Dict:
        # `#multicausation connect a to b;`のような`#Type`プレフィックス注釈
        # （2026-08-28、730件回帰チェックで発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `#multicausation connect ( cause1 ::> causer1, cause2 ::> causer2,
        # ... );`のような、括弧で囲んだ3項以上のend列（n元connect）も
        # 持ちうる（2026-08-28、730件回帰チェックで発見）。2項の`A to B`形とは
        # 別に`ends`フィールドを持たせる（`from_end`/`to_end`はn元形では
        # Noneのまま。既存の2項形の出力互換性は保つ）。
        # `#causation connect b to d { @CausationMetadata { ... } }`のような
        # body（2026-08-28、発見。以前は`;`終端のみだった）。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        if ctx.naryEnds:
            return {
                "type": "connect_usage",
                "from_end": None,
                "to_end": None,
                "ends": [self.visit(e) for e in ctx.naryEnds],
                "prefixMetadata": prefix_metadata,
                "children": children,
            }
        # `connect [0..1] lugBoltJoints to [1] wheel.w.mountingHoles;`の
        # ように、各エンドポイントの前に多重度が付くこともある
        # （2026-08-29、連鎖的に発見）。既存のexact-equality辞書テストを
        # 壊さないよう、無い場合はキー自体を省略する。
        from_mult = self._multiplicity_dict(ctx.fromMult) if ctx.fromMult is not None else None
        to_mult = self._multiplicity_dict(ctx.toMult) if ctx.toMult is not None else None
        return {
            "type": "connect_usage",
            "from_end": self.visit(ctx.fromEnd),
            "to_end": self.visit(ctx.toEnd),
            "ends": None,
            "prefixMetadata": prefix_metadata,
            **({"from_multiplicity": from_mult} if from_mult is not None else {}),
            **({"to_multiplicity": to_mult} if to_mult is not None else {}),
            "children": children,
        }

    def visitConnectionUsage(self, ctx: SysMLMinParser.ConnectionUsageContext) -> Dict:
        # `#derivation connection { ... }`のような`#Type`プレフィックス注釈
        # （2026-08-28、730件回帰チェックで発見。両方の代替形で共通）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `connection :MatesWith connect [1] be to [1] be;`（ShapeItems.sysml）
        # のように、`connectUsage`（キーワード無し型）とは別の、`connection`
        # キーワード+型節+connectorEnd側multiplicityを伴う形。
        if ctx.featureTail() is None:
            # `connect ( end1 ::> a, end2 ::> b, ... );`のような括弧付きn元
            # end列（2026-08-28、730件回帰チェックで発見。connectUsageと
            # 同じ設計）。
            if ctx.naryEnds:
                return {
                    "type": "connection_usage",
                    "type_name": _namespace_path_text(ctx.typeRef),
                    "firstMultiplicity": None,
                    "firstEnd": None,
                    "thenMultiplicity": None,
                    "thenEnd": None,
                    "ends": [self.visit(e) for e in ctx.naryEnds],
                    "prefixMetadata": prefix_metadata,
                    "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
                }
            return {
                "type": "connection_usage",
                "type_name": _namespace_path_text(ctx.typeRef),
                "firstMultiplicity": self._multiplicity_dict(ctx.firstMult),
                "firstEnd": self.visit(ctx.firstEnd),
                "thenMultiplicity": self._multiplicity_dict(ctx.thenMult),
                "thenEnd": self.visit(ctx.thenEnd),
                "ends": None,
                "prefixMetadata": prefix_metadata,
                "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
            }
        # `abstract connection connections: Connection[0..*] nonunique :>
        # linkObjects, parts { ... }`という、`connect`を伴わない裸の形
        # （itemUsage/partUsage等と同型）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget)
        # `preMult`/`postMult`のどちらか一方にのみ多重度が現れる（両方同時に
        # 現れる実例は無い）。`connect`節自体のfirstMult/thenMultとは別の
        # ラベルのため、生の`ctx.multiplicitySpec()`（両方合算したリストに
        # なる）ではなくラベル付きアクセサを使う（2026-08-29、
        # connect節追加に伴い区別が必要になったため修正）。
        redefine_mult = ctx.preMult if ctx.preMult is not None else ctx.postMult
        # `connection link : DataLink connect tx.txPort to rx.rxPort;`
        # （dfa-coverage-advanced.sysml）のように、名前+型節形にもインライン
        # `connect`節が続きうる（2026-08-29、235件パース失敗の要因分析で
        # 発見）。
        nary_ends = ctx.naryEnds
        # `connection de : DE, BC connect b to c;`（ConnectionUsage_Invalid.sysml）
        # のように、型節がカンマ区切りの複数型を取ることがある（従来
        # 単一IDのみだった。2026-09、参照実装比較レポートで発見）。
        named_type_names = (
            [_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []
        ) + [_namespace_path_text(t) for t in ctx.extraTypeRefs]
        return {
            "type": "connection_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": named_type_names[0] if named_type_names else None,
            **({"type_names": named_type_names} if len(named_type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(redefine_mult),
            "isAbstract": ctx.isAbstract is not None,
            "redefines": redefines,
            # `variant connection adoption_certificate_TypeB1 : Adoption_
            # Certificate connect (...);`（family.sysml）のように、
            # Variability機能の先頭修飾子を持つことがある（2026-08-29、
            # add_connectionusage_variant_prefix対応中に発見）。
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "firstMultiplicity": self._multiplicity_dict(ctx.firstMult) if not nary_ends else None,
            "firstEnd": self.visit(ctx.firstEnd) if ctx.firstEnd is not None else None,
            "thenMultiplicity": self._multiplicity_dict(ctx.thenMult) if not nary_ends else None,
            "thenEnd": self.visit(ctx.thenEnd) if ctx.thenEnd is not None else None,
            "ends": [self.visit(e) for e in nary_ends] if nary_ends else None,
            "prefixMetadata": prefix_metadata,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitConnectorEnd(self, ctx: SysMLMinParser.ConnectorEndContext) -> Dict:
        declared_name = ctx.ID().getText() if ctx.ID() is not None else None
        return {
            "type": "connector_end",
            "declared_name": declared_name,
            "reference": _qualified_name_text(ctx.qualifiedName()),
        }

    def visitConnectorEndPath(self, ctx: SysMLMinParser.ConnectorEndPathContext) -> Dict:
        # `connectorEnd`と同じ出力shapeだが、`connectUsage`専用に
        # `.`/`::`混在パスを受理する`namespacePath`を使う。
        declared_name = ctx.ID().getText() if ctx.ID() is not None else None
        # `segments`はaccessible feature path制約の判定用（2026-08-28、
        # 発見。visitNamespacePathRefExprと同じ理由）。
        return {
            "type": "connector_end",
            "declared_name": declared_name,
            "reference": _namespace_path_text(ctx.namespacePath()),
            "segments": _namespace_path_segments(ctx.namespacePath()),
        }

    def _binary_part(self, part_type: str, from_ctx, to_ctx, span_ctx=None) -> Dict:
        """interface_usage/allocation_usageの `interface_part`/`connector_part` を組み立てる。

        linter.pyの _check_interface_usage / _check_allocation_usage が読む
        `{"type": part_type, "from_end": {"reference_subsetting": {"referenced_feature": str}}, "to_end": {...}}`
        の形に合わせる（connect_usageのconnectorEndとは別の、より深い入れ子）。
        `from_ctx`/`to_ctx`はConnectorEndContext（qualifiedName、`.`区切りのみ）
        またはConnectorEndPathContext（namespacePath、`::`混在対応）のいずれか
        （2026-08-28、investigate_connectorend_coloncolonでinterfaceUsage/
        allocationUsageをconnectorEndPathへ切り替えたため両対応にした）。

        `span_ctx`（呼び出し元のinterfaceUsage/allocationUsage自体のctx）を
        渡すと、戻り値をSemantic Modelのソースレンジ収集対象として登録する
        （拡張仕様書5.2章。戻り値はvisit()ディスパッチの直接の戻り値には
        ならず入れ子フィールド値になるため、visit()のオーバーライドだけでは
        捕捉できない）。省略時（span_ctx=None）は従来通り登録しない。
        """

        def _end(ctx):
            qualified_ctx = getattr(ctx, "qualifiedName", None)
            if qualified_ctx is not None:
                reference = _qualified_name_text(qualified_ctx())
            else:
                reference = _namespace_path_text(ctx.namespacePath())
            # 端の行（`interface i : I connect` の次の行の端。参照実装は端の行に指摘を出す）
            return {"reference_subsetting": _with_extra({"referenced_feature": reference},
                                                        {**_colon_source("referenced_feature", ctx),
                                                         "line": ctx.start.line})}

        result = {"type": part_type, "from_end": _end(from_ctx), "to_end": _end(to_ctx)}
        if span_ctx is not None:
            self._register(span_ctx, result)
        return result

    # --- フェーズ2: flow -------------------------------------------------------

    def visitFlowUsage(self, ctx: SysMLMinParser.FlowUsageContext) -> Dict:
        # `abstract flow flows: Flow[0..*] nonunique :> messages,
        # flowTransfers { ... }`という、`of`/`from...to`を伴わない裸のflow
        # usage形（connection/allocation/message等と同型）。`typeRef`
        # ラベル（第2代替のみ）の有無で代替を判別する（`flow publish_request
        # from A to B;`のように第1代替にも名前が付くようになったため、
        # 従来の`simpleName`有無による判別が使えなくなった。両代替とも
        # bodyを持てるようになったため、`partBodyElement()`はもはや
        # 判別材料として使えない。2026-08-29、235件パース失敗の要因分析
        # で発見）。
        has_end_redefines = len(ctx.endKind) > 0
        multiplicity_ctx = next(
            (m for m in (ctx.preMult, ctx.midMult, ctx.postMult, ctx.lateMult) if m is not None), None)
        if ctx.typeRef is not None or multiplicity_ctx is not None or ctx.postKind or has_end_redefines \
                or ctx.isAbstract is not None:
            # `flow :>> publish_message: Transfers::MessageTransfer { ... }`
            # のように、preKind（名前の代わりに型節前に置くredefine）も
            # 持ちうる（2026-08-29、連鎖的に発見）。
            redefines = (self._redefine_list_namespace(ctx.preKind, ctx.preTarget)
                         + self._redefine_list_namespace(ctx.postKind, ctx.postTarget)
                         + self._redefine_list_namespace(ctx.endKind, ctx.endTarget))
            return {
                "type": "flow_usage",
                "name": _optional_simple_name_text(ctx.flowName),
                "type_name": _namespace_path_text(ctx.typeRef) if ctx.typeRef is not None else None,
                **({"type_names": [_namespace_path_text(p) for p in [ctx.typeRef, *ctx.extraTypeRefs]]}
                   if ctx.extraTypeRefs else {}),
                # `flow f [*] : T` の多重度は名前の後
                "multiplicity": self._multiplicity_dict(multiplicity_ctx),
                "isAbstract": ctx.isAbstract is not None,
                "redefines": redefines,
                # `flow : FuelFlow of Fuel from tankAssy... to eng...;`
                # （Flow Definition Example.sysml）のように、型節を持つこの
                # 代替も`of`ペイロード型節・`from...to`端点節を併用できる
                # （2026-09、参照実装比較レポートで発見）。既存の
                # `"item_type" not in def_node`という既存exact-equality
                # 前提（test_antlr_flowusage_of_type_multiplicity）を壊さ
                # ないよう、無い場合はキー自体を省略する。
                **({"item_type": ctx.ofType.text} if ctx.ofType is not None else {}),
                **({"from_end": _namespace_path_text(ctx.fromEnd)} if ctx.fromEnd is not None else {}),
                **({"to_end": _namespace_path_text(ctx.toEnd)} if ctx.toEnd is not None else {}),
                **_colon_source("from_end", ctx.fromEnd),
                **_colon_source("to_end", ctx.toEnd),
                **_end_line("from_end", ctx.fromEnd),
                **_end_line("to_end", ctx.toEnd),
                **({"item_multiplicity": self._multiplicity_dict(ctx.ofMult)} if ctx.ofMult is not None else {}),
                **({"item_name": _simple_name_text(ctx.ofName)} if ctx.ofName is not None else {}),
                "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
            }
        # fromEnd/toEndは`.`/`::`混在パスを受理する`namespacePath`
        # （`_namespace_path_text`は区切り文字を常に`::`へ正規化する）。
        from_end = _namespace_path_text(ctx.fromEnd) if ctx.fromEnd is not None else None
        to_end = _namespace_path_text(ctx.toEnd) if ctx.toEnd is not None else None
        # `flow :>> publish_message from producer... to server... { ... }`
        # のように、この代替（from/to形）もpreKind（redefine）を持ちうる
        # （従来この代替にredefine節自体が無かった。2026-08-29、
        # add_flow_end_member_triple_colon_gt_operator対応中に連鎖的に
        # 発見）。既存のexact-equality辞書テストを壊さないよう、preKindが
        # 無い場合はキー自体を省略する。
        bare_redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget)
        return {
            "type": "flow_usage",
            # `flowName`ラベルで規則自身の名前を明示的に読む
            # （`ofName=simpleName`と同じ代替内に存在するため、無ラベルの
            # 位置指定は名前省略時に`ofName`側を誤って拾ってしまう。
            # 2026-08-29、730件ベースライン154件エラー要因分析で発見）。
            "name": _optional_simple_name_text(ctx.flowName),
            "item_type": ctx.ofType.text if ctx.ofType is not None else None,
            "from_end": from_end,
            "to_end": to_end,
            **_colon_source("from_end", ctx.fromEnd),
            **_colon_source("to_end", ctx.toEnd),
            **_end_line("from_end", ctx.fromEnd),
            **_end_line("to_end", ctx.toEnd),
            **({"redefines": bare_redefines} if bare_redefines else {}),
            # `flow call_getItems of CallGiveItems[1] from tlu.cll to
            # apsph.cll;`（AHFSequences.sysml）のように、`of`型の直後に
            # 多重度が付くことがある（2026-08-29、連鎖的に発見）。既存の
            # exact-equality辞書テストを壊さないよう、無い場合はキー自体を
            # 省略する。
            **({"item_multiplicity": self._multiplicity_dict(ctx.ofMult)} if ctx.ofMult is not None else {}),
            # `flow of fuel : Fuel from ... to ...;`（3d-Function-based
            # Behavior-item.sysml）のように、`of`節が「名前:型」の
            # named payload形を取ることがある（2026-08-29、730件
            # ベースライン154件エラー要因分析で発見）。
            **({"item_name": _simple_name_text(ctx.ofName)} if ctx.ofName is not None else {}),
            # `flow NAME from A to B { attribute :>> isInstant = true; }`
            # （ServerSequenceOutsideRealization-3.sysml）のように、`;`
            # 終端の代わりに本体を持つこともある（2026-08-29、235件パース
            # 失敗の要因分析で発見）。
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitFlowDef(self, ctx: SysMLMinParser.FlowDefContext) -> Dict:
        # `abstract flow def MessageAction :> Action, Link { ... }`
        # （Flows.sysml）。partDefと同型。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "flow_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "children": children,
        }

    # --- フェーズ2: action の item パラメータ -----------------------------------

    def _split_params(self, elements) -> Tuple[list, list]:
        """本体の要素を、引数（param）とそれ以外に分ける。

        分けると並びが分からなくなるので、引数のすぐ後ろの要素には、その引数のキーワードを `afterParameter` に残す
        （`in action k; then s;` は書けて、`in k; then s;` は書けない。member_rules）。
        """
        params: list = []
        children: list = []
        previous = None  # すぐ前の要素が引数なら、その引数
        for element in elements:
            node = self.visit(element)
            if isinstance(node, dict) and node.get("type") == "param":
                params.append(node)
                previous = node
                continue
            if previous is not None and isinstance(node, dict):
                node = _with_extra(node, {**(getattr(node, "extra", None) or {}),
                                          "afterParameter": previous.get("kind") or ""})
                self._register(element, node)
            children.append(node)
            previous = None
        return params, children

    def visitActionDef(self, ctx: SysMLMinParser.ActionDefContext) -> Dict:
        # "param"型の子だけをparamsへ、それ以外(decide_node/send_action/
        # assignment_stmt等)はchildrenへ分離する。linter.pyの
        # _check_control_nodes_in_action等はaction_node["children"]しか
        # 見ないため、この分離を維持する必要がある。
        params, children = self._split_params(_members(ctx, "actionBodyElement"))
        return {
            "type": "action_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "isIndividual": ctx.isIndividual is not None,
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "params": params,
            "children": children,
        }

    def visitActionBodyElement(self, ctx: SysMLMinParser.ActionBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitCalcParameter(self, ctx: SysMLMinParser.CalcParameterContext) -> Dict:
        # `constraint def`/`calc def`本体内の`in`/`out`/`inout`パラメータ宣言
        # （`in x : T[*] ordered;`）と、名前付き制約参照時のパラメータ束縛
        # （`in x = value;`）の両方を1つのノードで表す。`return`キーワード
        # （`direction()`が無いため`dirReturn`ラベルから読む）と、値代入後の
        # `{ ... }`本体（`return result = ... { doc ... }`）にも対応する。
        # 型節・値節は`return : Boolean[1] = ...;`のように同時に持つ形もある
        # ため、それぞれ独立に任意（両方Noneも両方指定も可）。
        direction_ctx = ctx.direction()
        direction_text = direction_ctx.getText() if direction_ctx is not None else ctx.dirReturn.text
        # `in part : Engine;`・`return part : Engine;`（TradeStudyTest.sysml）
        # のように、actionParameterと同型のkind（item/attribute/ref/part/
        # calc/action）節を持つことがある（2026-08-29、235件パース失敗の
        # 要因分析で発見）。
        kind_text = ctx.kind.text if ctx.kind is not None else None
        type_ctx = ctx.namespacePath()
        value_ctx = ctx.expression()
        return {
            "type": "calc_parameter",
            "direction": direction_text,
            "kind": kind_text,
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": _namespace_path_text(type_ctx) if type_ctx is not None else None,
            "multiplicity": self._multiplicity_dict(ctx.multiplicitySpec()),
            "value": self.visit(value_ctx) if value_ctx is not None else None,
            "children": [self.visit(el) for el in _calc_elements(ctx)],
        }

    def visitActionParameter(self, ctx: SysMLMinParser.ActionParameterContext) -> Dict:
        # actionParameterは`attribute`/`ref`/`calc`/`action`という複数の型
        # キーワード・`::`修飾型・多重度・redefine節・値代入・doc本体を受理する。
        # `type_spec`/`is_item`は既存のlinter.py（_check_action_def/
        # _check_activity_def）がそのまま読むため後方互換のため残しつつ、
        # kind/type_name/multiplicity/redefines/value/childrenも提供する。
        direction_ctx = ctx.direction()
        direction_text = direction_ctx.getText() if direction_ctx is not None else ctx.dirReturn.text
        # `private in ref item y: A, B;`（ItemTest.sysml(xpect)）のように、
        # `ref`と種別キーワードが複合で現れることがある。`kind`は既存の
        # 後方互換（`ref`単独の場合は従来通り`"ref"`）を保ちつつ、`isRef`
        # で複合か否かを独立して判定できるようにする（2026-08-29、
        # add_actionparameter_compound_kind対応中に発見）。
        if ctx.kind is not None:
            kind_text = ctx.kind.text
        elif ctx.kindUse is not None:
            kind_text = "use case"  # `out use case u[*] : U;`
        elif ctx.isRef is not None:
            kind_text = "ref"
        else:
            kind_text = None
        # `private in ref y: A, B;`（ItemTest.sysml）のように、型節が
        # カンマ区切りの複数型を取ることがあるため、`typeRef`という専用
        # ラベル（`extraTypeRefs`と合わせて2箇所目のnamespacePathが増えた
        # ため、無ラベル`ctx.namespacePath()`はもはや使えない）を使う
        # （2026-08-29、235件パース失敗の要因分析で発見）。
        type_ctx = ctx.typeRef
        type_name = _namespace_path_text(type_ctx) if type_ctx is not None else None
        # `out xxx : ~xxxx;`のような共役ポート参照。portUsageと同じ
        # `~`合成規則（linter.pyのtype_name.startswith("~")前提）を適用する。
        if type_name is not None and ctx.conjugated is not None:
            type_name = "~" + type_name
        type_names = ([type_name] if type_name is not None else []) + [
            _namespace_path_text(t) for t in ctx.extraTypeRefs
        ]
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        # `private in ref y: A, B;`（ItemTest.sysml）のように、
        # visibilityIndicatorが方向修飾子の前に付くことがある（2026-08-29、
        # 235件パース失敗の要因分析で発見）。
        visibility_ctx = ctx.visibilityIndicator()
        return {
            "type": "param",
            "direction": direction_text,
            "is_item": kind_text == "item",
            "kind": kind_text,
            # `in individual :>> testVehicle : TestVehicle1 { ... }`
            # （Verification Case Usage Example.sysml）のように、
            # 'occurrence'キーワードを省略した暗黙occurrence usage形の
            # 先頭修飾子（occurrenceUsageと同じ設計。2026-09、参照実装
            # 比較レポートで発見）。
            "isIndividual": ctx.isIndividual is not None,
            # `private in ref item y: A, B;`（ItemTest.sysml(xpect)）のように
            # `ref`が種別キーワードと複合で現れる場合に備え、`kind`とは独立
            # に`isRef`を持たせる（`ref`単独の場合は`kind`が既に`"ref"`を
            # 表すため、このキー自体を省略する。2026-08-29、
            # add_actionparameter_compound_kind対応中に発見）。
            **({"isRef": True} if ctx.isRef is not None and ctx.kind is not None else {}),
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_spec": {"name": type_name} if type_name is not None else None,
            "type_name": type_name,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # 多重度は型節の前(`preMult`、逆順)・後(`postMult`、通常順)の
            # どちらか一方にのみ現れる（両方同時に現れる実例は無い）。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "redefines": redefines,
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            # `in clock : Clock[1] default enclosingItem.localClock;`のように、
            # `default`キーワードも受理する（`=`とは排他）。
            "defaultValue": self.visit(ctx.defaultValue or ctx.braceDefault)
            if ctx.defaultValue is not None or ctx.braceDefault is not None else None,
            # `in calc calculation { in x; }`のように、actionParameter自身が
            # body内にネストされることがある。`in dt : TimeValue {
            # @ToolVariable { name = "deltaT"; } }`のような`@Type { ... }`
            # インラインメタデータ注釈も同様に持ちうる。`private in ref y:
            # A, B { part B_b redefines B::b; }`（PartTest.sysml）のように、
            # 一般のpartBodyElement内容（part/port等）も持ちうるため、
            # 他の多くの規則と同じ`_members(ctx, "partBodyElement")`経由に統一する
            # （従来は4種のContext型を手動でフィルタしていたが、
            # partBodyElement自体がこの4種を含むため単純化できる。
            # 2026-08-29、add_nested_packagedef_in_partbody対応中に
            # 連鎖的に発見）。
            "children": [self.visit(el) for el in _elements_and_result(ctx, "memberBodyElement")],
        }

    # --- decision/fork/join/merge/assignment/send action ------------------------

    def visitFlowControlNode(self, ctx: SysMLMinParser.FlowControlNodeContext) -> Dict:
        node_type = f"{ctx.kind.text}_node"
        name_ctx = ctx.simpleName()
        type_name, type_names, redefines = self._tail_types(ctx)
        children = [self.visit(el) for el in _members(ctx, "actionBodyElement")]
        return {
            "type": node_type,
            "name": _simple_name_text(name_ctx) if name_ctx is not None else None,
            **({"type_name": type_name} if type_name else {}),
            **type_names,
            **({"redefines": redefines} if redefines else {}),
            "children": children,
            **({"isThen": True} if ctx.isThen is not None else {}),
            # `#Security fork;`（Metadata_valid.sysml(xpect)）のような
            # `#Type`前置メタデータ注釈（2026-08-29、
            # add_actionusagestmt_flowcontrolnode_prefix_metadata対応中に
            # 発見）。
            **(
                {"prefixMetadata": [_namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()]}
                if ctx.prefixMetadataAnnotation()
                else {}
            ),
        }

    def visitTerminateActionStmt(self, ctx: SysMLMinParser.TerminateActionStmtContext) -> Dict:
        # `then terminate;`・`terminate processor.workflowProcess;`
        # （ActionTest.sysml、Terminate Actions Example-2.sysml）。
        return {
            "type": "terminate_stmt",
            "target": _namespace_path_text(ctx.target) if ctx.target is not None else None,
            "children": [self.visit(el) for el in _members(ctx, "actionBodyElement")],
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def visitAssignmentStmt(self, ctx: SysMLMinParser.AssignmentStmtContext) -> Dict:
        return self._assignment(ctx, ctx.visibilityIndicator(), ctx.isThen)

    def visitEffectAssignment(self, ctx: SysMLMinParser.EffectAssignmentContext) -> Dict:
        return self._assignment(ctx)  # 遷移の `do assign x := v then s;`

    def _assignment(self, ctx, visibility_ctx=None, is_then=None) -> Dict:
        children = [self.visit(el) for el in _members(ctx, "actionBodyElement")]
        return {
            "type": "assignment_stmt",
            "name": _namespace_path_text(ctx.target),
            **_colon_source("name", ctx.target),
            "operator": ctx.op.text,
            "value": self.visit(ctx.value),
            **({"isThen": True} if is_then is not None else {}),
            **({"visibility": visibility_ctx.getText()} if visibility_ctx is not None else {}),
            **({"actionName": _simple_name_text(ctx.actionName)} if ctx.actionName is not None else {}),
            **self._node_specialization(ctx.nodeSpecialization(), ctx.shortName),
            # `assign x := v;`（代入の action）。キーワードの無い `x = v;` は feature x の宣言
            **({"assignKeyword": True} if ctx.isAssign is not None else
               # `action c = v;` は値を持つ action の宣言
               {"declaresAction": True} if ctx.isAction is not None else {}),
            **({"children": children} if children else {}),
            **_misuse(ctx.isAssign is not None and ctx.op.text != ":=" or ctx.isAssign is None
                      and (ctx.actionName is not None or ctx.shortName is not None
                           or ctx.nodeSpecialization() is not None or ctx.target.getChildCount() > 1),
                      "代入は `assign x := v;` と書く"),
        }

    def _send_action_payload(self, ctx) -> Dict | str | None:
        """送るもの。名前は文字列、`new Type(args)` は visitNewExpr と同じ形の辞書、省略なら None。

        名前を辞書の式にすると、文字列に依存する呼び出し元・テストが壊れるため、2 通りのままにする。"""
        if ctx is None:
            return None
        if ctx.payload is not None:
            return _namespace_path_text(ctx.payload)
        if ctx.payloadLiteral is not None:
            # `send "Command" via p;`（文字列を送る。3 つ目の held-out、Bruce Douglass の書籍の例）
            return self.visit(ctx.payloadLiteral)
        if ctx.payloadExpression is not None:
            return self.visit(ctx.payloadExpression)
        return {
            "type": "new_instance",
            "name": _namespace_path_text(ctx.newPayloadType),
            "arguments": [self.visit(a) for a in ctx.newPayloadArgs],
            "children": [],
        }

    def _send_action(self, ctx, name: str | None, key: str) -> Dict:
        """send アクションのノード。送り先は `to`、無ければ `via` を `key`（名前付きは "receiver"、匿名は
        "target"）に入れ、`<key>_type` で種別を示す。両方あれば `via` は "via" に入れる。"""
        payload_ctx = ctx.sendPayload()
        end = ctx.to if ctx.to is not None else ctx.via
        both = ctx.to is not None and ctx.via is not None
        params, children = self._split_send_action_body(ctx)
        return {
            "type": "send_action",
            "name": name,
            **self._node_specialization(ctx.nodeSpecialization(), getattr(ctx, "shortName", None)),
            "payload": self._send_action_payload(payload_ctx),
            **_path_source("payload", payload_ctx.payload if payload_ctx is not None else None),
            key: _path_text(end) if end is not None else None,
            f"{key}_type": ("to" if ctx.to is not None else "via") if end is not None else None,
            **_path_source(key, end),
            **({"via": _path_text(ctx.via), **_path_source("via", ctx.via)} if both else {}),
            "params": params,
            "children": children,
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def _node_specialization(self, ctx, short_name=None) -> Dict:
        """`action s : Act :> t [1] send ...` の型・特化・多重度。書いてあるものだけを入れる。"""
        types = [_namespace_path_text(t) for t in ctx.types] if ctx is not None else []
        redefines = self._redefine_list_namespace(ctx.kind, ctx.target) if ctx is not None else []
        return {
            **({"shortName": short_name.text} if short_name is not None else {}),
            **({"type_name": types[0]} if types else {}),
            **({"type_names": types} if len(types) > 1 else {}),
            **({"redefines": redefines} if redefines else {}),
            **({"multiplicity": self._multiplicity_dict(ctx.mult[0])} if ctx is not None and ctx.mult else {}),
        }

    def _accept_payload(self, ctx) -> tuple:
        """accept が受け取るものの (名前か型の節, 型の節, 残り)。

        残り（`:> f`・`[1]`・`= v`・`<x>`・2 つ目以降の型）は、書いてあるときだけ "payload_spec" に入れる。
        `accept [1] Sig` の Sig は型なので、`accept Sig[1]` と同じ形にする。"""
        if ctx is None:
            return None, None, {}
        spec = ctx.nodeSpecialization()
        types = list(spec.types) if spec is not None else []
        rest = self._node_specialization(spec, ctx.shortName)
        rest.pop("type_name", None)
        if len(types) > 1:
            rest["type_names"] = rest["type_names"][1:]
        if ctx.leadingMult is not None:
            rest["multiplicity"] = self._multiplicity_dict(ctx.leadingMult)
        if ctx.payloadValue() is not None:
            rest["value"] = self.visit(ctx.payloadValue().value)
        # 参照実装では、宣言（型・特化・値を書く形）の名前は単純名で、型も特化も値も無い `accept x` は型への参照
        declares = bool(types or rest.get("redefines") or "value" in rest)
        qualified = ctx.message is not None and len(ctx.message.getText()) != len(ctx.message.start.text)
        misuse = _misuse(
            qualified if declares else ctx.message is None or ctx.shortName is not None
            or spec is not None and any(text in ("ordered", "nonunique") for text in _word_texts(spec)),
            "accept に書けるのは、型への参照（`accept Sig`・`accept P::Sig`）か、受け取るものの宣言"
            "（`accept s : Sig`・`accept : Sig`。名前は単純名）",
        )
        return (ctx.message, types[0] if types else None,
                {"payload_spec": _with_extra(rest, {"line": ctx.start.line, **misuse})} if rest or misuse else {})

    def _accept_action(self, ctx) -> Dict:
        """acceptParameter（受け取るもの・時間や条件・ポート）を持つ accept_action のノード。"""
        message, message_type, spec = self._accept_payload(ctx.acceptPayload())
        return {
            "type": "accept_action",
            "message": _path_text(message) if message is not None else None,
            "message_type": _namespace_path_text(message_type) if message_type is not None else None,
            **spec,
            "port": _path_text(ctx.port) if ctx.port is not None else None,
            **_path_source("port", ctx.port),
            # `then accept at new Time::Iso8601DateTime(...);`・`then accept
            # when b.f;`（ActionTest.sysml）・`accept after 5 [SI::s];`のように、
            # `transitionTrigger`と同型の`at`/`when`/`after`トリガー節を
            # 持つこともある（`accept x : Sig when b.f;` のように`message`と
            # 両方のこともある。`message`の後の`after`は下の"after"に入る）。2026-08-29、
            # add_acceptactionstmt_trigger_clause対応中に発見。
            **(
                {
                    "trigger": {
                        "kind": "trigger",
                        "trigger_kind": ctx.triggerKind.text,
                        "expression": self.visit(ctx.triggerExpr),
                    }
                }
                if ctx.triggerKind is not None
                else {}
            ),
            # `then accept sig after 10[SI::s];`（ActionTest.sysml）のように、
            # `via`節の代わりに`after`継続時間節を持つことがある（従来`via`は
            # 必須だったが、`then accept S;`という両方とも無い裸形もあるため
            # 節全体を任意化した。2026-08-29、235件パース失敗の要因分析で
            # 発見）。
            "after": self.visit(ctx.afterDuration) if ctx.afterDuration is not None else None,
        }

    def visitSendActionNamed(self, ctx: SysMLMinParser.SendActionNamedContext) -> Dict:
        return self._send_action(ctx, _simple_name_text(ctx.name), "receiver")

    def visitSendActionAnonymous(self, ctx: SysMLMinParser.SendActionAnonymousContext) -> Dict:
        return self._send_action(ctx, None, "target")

    def _inline_send(self, ctx) -> Dict:
        """entry・do・exit・遷移の `do` に直接書いた send（`do send new Sig() via p to t;`）。"""
        return _with_extra(
            {
                "payload": self.visit(ctx.payload),
                "to": _namespace_path_text(ctx.sendTarget) if ctx.sendTarget is not None else None,
                "via": _namespace_path_text(ctx.sendVia) if ctx.sendVia is not None else None,
            },
            {"line": ctx.start.line, **_path_source("to", ctx.sendTarget), **_path_source("via", ctx.sendVia)},
        )

    def _inline_action(self, node_type: str, member_ctx) -> Dict:
        """`entry`・`do`・`exit` に直接書いた send・accept（`do action q : Act send x via p { ... }`）。"""
        ctx = member_ctx.inlineSendOrAccept()
        body = [self.visit(el) for el in _members(member_ctx, "actionBodyElement")]
        declared = self._node_specialization(ctx.nodeSpecialization(), ctx.shortName)
        accepts = ctx.acceptParameter() is not None
        return {
            "type": node_type,
            "kind": node_type.split("_")[0],
            "action_reference": _simple_name_text(ctx.name) if ctx.name is not None else None,
            **({"declaresAction": True} if ctx.name is not None else {}),
            "type_name": None,
            "redefines": [],
            **declared,
            **({"accept": self._inline_accept(ctx, body)} if accepts else {"send": self._inline_send(ctx)}),
            **({} if node_type == "exit_action" else {"assign": None}),
            "children": [] if accepts else body,
        }

    def _inline_accept(self, ctx, body: list) -> Dict:
        node = self._accept_action(ctx.acceptParameter())
        if body:
            node["children"] = body
        node = _move_extra(node)
        self._register(ctx.acceptParameter(), node)
        return node

    def _split_send_action_body(self, ctx) -> tuple:
        """send action本体の要素を、actionParameter形（`in :>> payload = s;`）と
        それ以外の子要素に振り分ける。本体が無い（`;`で終わる）代替でも
        `actionBodyElement()`は空リストを返すので、そのまま呼べる。"""
        params, children = self._split_params(_members(ctx, "actionBodyElement"))
        return params, children

    def visitAcceptActionStmt(self, ctx: SysMLMinParser.AcceptActionStmtContext) -> Dict:
        visibility_ctx = ctx.visibilityIndicator()
        return {
            **self._accept_action(ctx.acceptParameter()),
            **self._node_specialization(ctx.nodeSpecialization(), ctx.shortName),
            **({"isThen": True} if ctx.isThen is not None else {}),
            **({"visibility": visibility_ctx.getText()} if visibility_ctx is not None else {}),
            **({"actionName": _simple_name_text(ctx.actionName)} if ctx.actionName is not None else {}),
            # `accept cl:CallGiveItems via tellu.APIS_HTTP do action {
            # first start; ... }`（AHFNorwayTopics.sysml）のように、`;`
            # 終端の代わりに`do action { actionBodyElement* }`という明示的な
            # 振る舞い節を持つこともある（2026-08-29、
            # add_ahfnorwaytopics_composite_gaps対応中に発見）。
            **(
                {"children": [self.visit(el) for el in _members(ctx, "actionBodyElement")]}
                if ctx.hasDoAction is not None
                else {}
            ),
            # `action engineStarted accept engineStart: EngineStart { ... }`
            # （3a-Function-based Behavior-1.sysml）のように、`;`終端の
            # 代わりに`do`/`action`キーワード無しの裸の`{ ... }`本体を直接
            # 持つこともある（2026-08-29、add_acceptactionstmt_named_body
            # 対応中に発見）。
            **(
                {"children": [self.visit(el) for el in _members(ctx, "actionBodyElement")]}
                if ctx.hasBareBody is not None
                else {}
            ),
        }

    def visitPerformActionStmt(self, ctx: SysMLMinParser.PerformActionStmtContext) -> Dict:
        # 第2代替に`typeRef=namespacePath`（型節）を追加したことで、無ラベルの
        # `ctx.namespacePath()`（第1代替の裸参照）が両代替のoccurrenceを
        # 合算したリストを返すようになり、単なる有無では代替を判別できなく
        # なった。`hasActionKeyword`（`action`トークン専用ラベル、第2代替に
        # のみ存在）の有無で判別する（2026-08-28、730件パース失敗の要因
        # 分析で発見）。
        if ctx.hasActionKeyword is None:
            npath_ctx = ctx.namespacePath(0)  # 型節（bareTypeRef）があると namespacePath は 2 つになる
            # `perform X :>> Y;`というredefine節（2026-08-28、730件回帰
            # チェックで発見）。
            redefines = self._redefine_list_namespace(ctx.postKind, ctx.postTarget)
            # `perform illuminateRegion.sendOnOffCmd { out onOffCmd =
            # onOffCmdPort.onOffCmd; }`のような裸参照形のbody
            # （2026-08-28、730件パース失敗の要因分析で発見）。
            params, children = self._split_params(_members(ctx, "actionBodyElement"))
            return {
                "type": "perform_action",
                "reference": _namespace_path_text(npath_ctx),
                # `perform a.b;` の `.` は正規化で `::` になる。`::` と書いたときだけ元の文字列を残す
                **_colon_source("reference", npath_ctx),
                # `perform deliver : Deliver;`（参照に型を書く形）
                **({"type_name": _namespace_path_text(ctx.bareTypeRef or ctx.postTypes[0])}
                   if ctx.bareTypeRef is not None or ctx.postTypes else {}),
                # `perform generateThrust[1];`（3 つ目の held-out、ode4hera）
                **({"multiplicity": self._multiplicity_dict(ctx.bareMult or ctx.postMult)}
                   if ctx.bareMult is not None or ctx.postMult is not None else {}),
                "redefines": redefines,
                "params": params,
                "children": children,
                **({"isThen": True} if ctx.isThen is not None else {}),
                **({"variability": ctx.variability.text} if ctx.variability is not None else {}),
                # `perform action2:>> action2 = ActionTree::action0.action2;`
                # （VehicleModel_2_Simplified.sysml）のように、この裸参照形
                # にもredefine節の後に`= value`値代入が続くことがある
                # （2026-08-29、add_requireusage_feature_chain_target対応中
                # に連鎖的に発見）。
                **({"value": self.visit(ctx.value)} if ctx.value is not None else {}),
            }
        # `perform action <名前> redefines <対象> { ... }`という、
        # actionUsageStmtと同型の名前付き・redefines付き・body付き形。
        # `perform action performLunarMission : PerformLunarMission;`の
        # ような型節も持ちうる（2026-08-28、730件パース失敗の要因分析で
        # 発見）。
        params, children = self._split_params(_members(ctx, "actionBodyElement"))
        redefines = self._redefine_list_namespace(ctx.postKind, ctx.postTarget)
        return {
            "type": "perform_action",
            "name": _optional_simple_name_text(ctx.actionName),
            # `perform action g redefines g : T, U;`（型節が特化の後。3 つ目の held-out、ode4hera）
            "type_name": (_namespace_path_text(ctx.typeRef) if ctx.typeRef is not None
                          else _namespace_path_text(ctx.postTypes[0]) if ctx.postTypes else None),
            # `perform action takePicture[*] :> PictureTaking::takePicture;`
            # （camera.sysml）のように、名前直後に多重度が付くことがある
            # （2026-08-29、235件パース失敗の要因分析で発見）。`perform action :>> g[1];` のように特化の後にも付く
            "multiplicity": self._multiplicity_dict(ctx.mult if ctx.mult is not None else ctx.postMult),
            "redefines": redefines,
            "params": params,
            "children": children,
            **({"isThen": True} if ctx.isThen is not None else {}),
            **({"variability": ctx.variability.text} if ctx.variability is not None else {}),
            # `perform action :>> doXorY = doX;`（7a1-Variant Configuration...
            # -a.sysml）のように、redefine節の後に`= value`で値代入できる
            # （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
            **({"value": self.visit(ctx.value)} if ctx.value is not None else {}),
        }

    def visitMessageStmt(self, ctx: SysMLMinParser.MessageStmtContext) -> Dict:
        name_ctx = ctx.simpleName()
        return {
            "type": "message",
            "name": _simple_name_text(name_ctx) if name_ctx is not None else None,
            "from_end": _qualified_name_text(ctx.fromEnd),
            "to_end": _qualified_name_text(ctx.toEnd),
        }

    def visitIfActionStmt(self, ctx: SysMLMinParser.IfActionStmtContext) -> Dict:
        has_else = any(child.getText() == "else" for child in ctx.getChildren())
        # `else if ...`のelse-if連鎖の場合、`elseElement`は空でネストした
        # `elseIf`（ifActionStmt自体）が代わりに埋まる。単一要素の"else"
        # リストとして表現する（2026-08-29、連鎖的に発見）。
        if ctx.elseIf is not None:
            else_body = [self.visit(ctx.elseIf)]
        elif ctx.elseAction is not None:
            else_body = [self.visit(ctx.elseAction)]
        elif has_else:
            else_body = [self.visit(el) for el in ctx.elseElement]
        else:
            else_body = None
        return {
            "type": "if_stmt",
            "condition": self.visit(ctx.condition),
            "then": [self.visit(el) for el in ([ctx.thenAction] if ctx.thenAction is not None else ctx.thenElement)],
            "else": else_body,
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def _control_body(self, ctx) -> list:
        """`while c { ... }`・`while c action b { ... }` の本体（action の宣言なら、その action だけを持つ）。"""
        body = ctx.bodyAction()
        return [self.visit(body)] if body is not None else [self.visit(el) for el in _members(ctx, "actionBodyElement")]

    def visitBodyAction(self, ctx: SysMLMinParser.BodyActionContext) -> Dict:
        """制御の本体に書いた action（`if c action a : A { ... }`）。`action a : A { ... }` と同じ形にする。"""
        params, children = self._split_params(_members(ctx, "actionBodyElement"))
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "action_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "shortName": None,
            "type_name": type_name,
            **type_names,
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            "guard": None,
            "isAbstract": False,
            "isRef": False,
            "isIndividual": False,
            "visibility": None,
            "redefines": redefines,
            "params": params,
            "children": children,
        }

    def visitForLoopActionStmt(self, ctx: SysMLMinParser.ForLoopActionStmtContext) -> Dict:
        # `for n : ScalarValues::Integer in (1, 2, 3) { ... }`のように、
        # ループ変数名・任意の型節・反復対象式・bodyを持つfor-loop
        # アクション（2026-08-29、連鎖的に発見）。
        type_ctx = ctx.typeRef
        return {
            "type": "for_loop_stmt",
            "name": _simple_name_text(ctx.loopVar),
            "type_name": _namespace_path_text(type_ctx) if type_ctx is not None else None,
            "iterable": self.visit(ctx.iterable),
            "children": self._control_body(ctx),
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def visitLoopActionStmt(self, ctx: SysMLMinParser.LoopActionStmtContext) -> Dict:
        # `then while i > 0 { ... }`・`loop { ... } until b;`のように、
        # `action`キーワード・名前を伴わない匿名のwhile/loopアクション
        # （2026-08-29、連鎖的に発見）。
        is_while = ctx.guard is not None
        return {
            "type": "loop_stmt",
            "kind": "while" if is_while else "loop",
            "guard": self.visit(ctx.guard) if ctx.guard is not None else None,
            "untilGuard": self.visit(ctx.untilGuard) if ctx.untilGuard is not None else None,
            "children": self._control_body(ctx),
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def visitActionUsageStmt(self, ctx: SysMLMinParser.ActionUsageStmtContext) -> Dict:
        # actionDef同様、param型の子だけをparamsへ、それ以外はchildrenへ分離する。
        params, children = self._split_params(_members(ctx, "actionBodyElement"))
        # `action stop terminate;`（Terminate Actions Example-1.sysml）の
        # ように、本体が波括弧無しの`terminate;`単体であることもある。
        control = ctx.ifActionStmt() or ctx.forLoopActionStmt()  # `action x if c { ... }`・`action x for i in s { ... }`
        for single in (ctx.terminateActionStmt(), control, ctx.bodyAction()):
            if single is not None:
                children.append(self.visit(single))
        # `abstract ref action performedActions: Action[0..*] :> actions,
        # enactedPerformances { ... }`（Parts.sysml）のように、他のusage
        # キーワード規則と同型のredefinition機能一式を持つ。
        # `typeRef`はshortName（ID|QUOTED_NAME）とは別のラベルなので、
        # ctx.ID()（無ラベル参照が2箇所になり複数トークンのリストを返す
        # ようになった）ではなくこちらを使う。
        type_ref_ctx = ctx.typeRef
        # `action b: ABlock, AnActivity;`（ActionUsage_invalid.sysml）の
        # ように、型節がカンマ区切りの複数型を取ることがある（従来単一型
        # のみだった。2026-09、参照実装比較レポートで発見）。
        type_names = (
            [_namespace_path_text(type_ref_ctx)] if type_ref_ctx is not None else []
        ) + [_namespace_path_text(t) for t in ctx.extraTypeRefs]
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        visibility_ctx = ctx.visibilityIndicator()
        has_value = ctx.value is not None or ctx.defaultValue is not None
        return {
            **_misuse(has_value and (control or ctx.guard is not None or ctx.postLoop is not None),
                      "`if`・`for`・`while`・`loop` の action には値を書けない"),
            **_misuse(control is not None and control.isThen is not None, "`then` は `action` の前に書く"),
            **_misuse(ctx.bodyAction() is not None and ctx.guard is None and ctx.postLoop is None,
                      "`action` の後ろに、もう 1 つの `action` は書けない"),
            "type": "action_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `action <'xxx'> Name { ... }`のようなShortName注釈。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # `action subfunctions[*] : Function :>> subactions;`（多重度が
            # 型節より先）・通常順の両方があるため、preMult/postMultの
            # どちらか一方（両方同時に現れる実例は無い）を読む。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            # `private ref action thisConnection = self;`（Flows.sysml）
            # という`=`値代入。
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            "guard": self.visit(ctx.guard) if ctx.guard is not None else None,
            # `then action aLoop while i > 0 { ... } until b;`のように、
            # body直後に継続条件`until <cond>`を持つこともある
            # （2026-08-29、連鎖的に発見）。既存のexact-equality辞書
            # テストを壊さないよう、無い場合はキー自体を省略する。
            **({"untilGuard": self.visit(ctx.untilGuard)} if ctx.untilGuard is not None else {}),
            # `loop action charging { ... } until ...;`のように、named
            # action usage自体に`loop`前置修飾子が付くこともある
            # （2026-08-29、連鎖的に発見）。
            # `loop action x { ... }`（前置）と `action x loop { ... }`（名前の後）
            **({"isLoop": True} if ctx.isLoop is not None or ctx.postLoop is not None else {}),
            "isAbstract": ctx.isAbstract is not None,
            "isRef": ctx.isRef is not None,
            # `individual action a : AP1;`のようなプレフィックス修飾子
            # （2026-08-28、参照実装比較レポートP0-3で発見）。
            "isIndividual": ctx.isIndividual is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "params": params,
            "children": children,
            **({"isThen": True} if ctx.isThen is not None else {}),
            **({"variability": ctx.variability.text} if ctx.variability is not None else {}),
            # `#Security action a { ... }`（Metadata_valid.sysml(xpect)）
            # のような`#Type`前置メタデータ注釈（2026-08-29、
            # add_actionusagestmt_flowcontrolnode_prefix_metadata対応中に
            # 発見）。
            **(
                {"prefixMetadata": [_namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()]}
                if ctx.prefixMetadataAnnotation()
                else {}
            ),
        }

    # --- フェーズ2続き: calculation usage / constraint usage ------------------------

    def visitCalculationUsage(self, ctx: SysMLMinParser.CalculationUsageContext) -> Dict:
        # partUsage/featureUsageと同型のredefinition機能一式（visibility・
        # ref・名前省略・pre/post redefine節）を持つ（`ref calc self:
        # Calculation :>> Action::self, Evaluation::self;`等）。
        return self._usage_keyword_node("calculation_usage", ctx, _calc_elements(ctx))

    def visitConstraintUsage(self, ctx: SysMLMinParser.ConstraintUsageContext) -> Dict:
        # `constraint { DurationOf(maintenance) <= 48 [h] }`のように、名前も
        # キーワード修飾子も伴わない裸のconstraint usageが、括弧内に単一の
        # 真偽式のみを持つ形（`resultExpr`代替）を取ることがある。
        # `_usage_keyword_node`は`calcBodyElement`のみをchildrenとして
        # 読むため、この代替が選ばれた場合`resultExpr`が読み落とされて
        # いた（2026-08-29、730件ベースライン154件エラー要因分析で発見）。
        node = self._usage_keyword_node("constraint_usage", ctx, _calc_elements(ctx))
        if ctx.resultExpr is not None:
            node["result_expression"] = self.visit(ctx.resultExpr)
        return node

    def _usage_keyword_node(self, node_type: str, ctx, children_ctxs) -> Dict:
        """case/analysis/verification/use case/calc/constraint usageの6規則が
        共有する、partUsage/featureUsageと同型のAST組み立てロジック（型節は
        `: ID`単体、bodyのルールだけが規則ごとに異なるため引数で受け取る）。
        `typeRef`という専用ラベルを持つ規則（requirementUsage。shortNameの
        `ID|QUOTED_NAME`代替と合わせて無ラベル`ctx.ID()`がリストを返すように
        なるため）ではそちらを優先し、無い規則では従来通り`ctx.ID()`を使う。
        `hasattr`で判定する（値がNoneかどうかではなく属性自体の有無を見る）
        必要がある。値で判定すると、`typeRef`が実際に省略された（値がNone）
        requirementUsageインスタンスで`ctx.ID()`にフォールバックしてしまい、
        そちらもshortNameのID代替を含むリストを返すため同じ問題が再発する。"""
        if hasattr(ctx, "typeRef"):
            id_ctx = ctx.typeRef
        else:
            id_ctx = ctx.ID()
            # `case c1: C1, C2;`のような、無ラベルの最初の型に`extraTypeRefs`
            # （2件目以降の型）が続く規則（caseUsage/constraintUsage）では、
            # `ctx.ID()`は両方合わせたリストを返す。最初の1件だけを単一の
            # 型として扱う（残りは下のextra_type_refsで別途読む）。
            # 2026-08-28、730件パース失敗の要因分析で発見。
            if isinstance(id_ctx, list):
                id_ctx = id_ctx[0] if id_ctx else None
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        visibility_ctx = ctx.visibilityIndicator()
        # `requirement <C1> ...`のようなShortName注釈は一部の規則（例:
        # requirementUsage）にしか無いため、getattrで安全に読む（無い規則は
        # ctx.shortName属性自体が無い。_named_simple_nodeと同じ方針）。
        short_name_token = getattr(ctx, "shortName", None)
        # `typeRef`ラベルは規則によって`ID`単体（生のToken、`.text`で読む）と
        # `namespacePath`（`::`修飾型名を許可するルールコンテキスト、
        # `_namespace_path_text`でQUOTED_NAMEの引用符除去・区切り文字正規化
        # まで行う必要がある）の両方があり得る（itemUsage/subjectUsageが
        # `::`型名を必要としたため2026-08-28に追加。無ラベル`ctx.ID()`
        # 経由の場合は単なるTerminalNode、`.getText()`で読む）。
        if id_ctx is not None:
            if isinstance(id_ctx, SysMLMinParser.NamespacePathContext):
                type_name = _namespace_path_text(id_ctx)
            elif hasattr(id_ctx, "getText"):
                type_name = _unquote_text(id_ctx.getText())
            else:
                type_name = _unquote_text(id_ctx.text)
        else:
            type_name = None
        # `#goal requirement deliverPayload { ... }`のような`#Type`プレフィックス
        # 注釈はこのヘルパーを共有する規則の一部（今のところrequirementUsageの
        # み）にしか無いため、getattrで安全に読む（shortNameと同じ方針）。
        prefix_annotation_method = getattr(ctx, "prefixMetadataAnnotation", None)
        prefix_metadata = (
            [_namespace_path_text(a.namespacePath()) for a in prefix_annotation_method()]
            if prefix_annotation_method is not None
            else []
        )
        # `variation requirement r { ... }`/`variant requirement r1;`のような
        # Variability機能の先頭修飾子は、このヘルパーを共有する規則の一部
        # （requirement/case/analysis case/verification case/use case
        # usage）にしかないため、getattrで安全に読む（prefixMetadataと
        # 同じ方針。2026-08-28、730件パース失敗の要因分析で発見）。
        variability_token = getattr(ctx, "variability", None)
        # `requirement goals[1..*] : Goal;`のように、名前の直後に多重度、
        # その後に型節という順序（preMult/postMultという専用ラベル）を
        # 持つ規則が一部にしかない（今のところrequirementUsageのみ）ため、
        # hasattrで安全に読む（typeRef/prefixMetadataと同じ方針。
        # 2026-08-28、730件パース失敗の要因分析で発見）。
        if hasattr(ctx, "preMult"):
            multiplicity_ctx = ctx.preMult if ctx.preMult is not None else ctx.postMult
        else:
            multiplicity_ctx = ctx.multiplicitySpec()
        # `calc f1 : F1, F2;`のように型節がカンマ区切りの複数型を取る規則
        # （calculation/case/constraint/requirement usage）にしか
        # `extraTypeRefs`ラベルが無いため、getattrで安全に読む
        # （attributeUsageのtype_namesと同じ方針。2026-08-28、730件パース
        # 失敗の要因分析で発見）。
        extra_type_refs = getattr(ctx, "extraTypeRefs", None) or []
        # `requirement r : R1, R2::R3::R4;`のように、requirementUsageは
        # extraTypeRefsも`namespacePath`（`::`修飾名）を取りうる。他規則
        # （calc/case/constraint usage）は引き続き生の`ID`トークンのため、
        # 型で分岐する（typeRef本体と同じ方針。2026-08-29、
        # add_actorusage_namespacepath_type対応中に連鎖的に発見）。
        type_names = ([type_name] if type_name is not None else []) + [
            _namespace_path_text(t) if isinstance(t, SysMLMinParser.NamespacePathContext) else _unquote_text(t.text)
            for t in extra_type_refs
        ]
        # `then use case 'drive vehicle' { ... }`のように`then`前置を持つ
        # 規則が一部にしかない（今のところuseCaseUsageのみ）ため、
        # getattrで安全に読む（variability/prefixMetadataと同じ方針。
        # 2026-08-29、235件パース失敗の要因分析で発見）。
        is_then_token = getattr(ctx, "isThen", None)
        # `individual analysis fuelEconomyAnalysis_1 : FuelEconomyAnalysis_1
        # { ... }`（AnalysisIndividualExample.sysml）のように、`individual`
        # 先頭修飾子を持つ規則（今のところanalysisCaseUsageのみ）にしか
        # 無いため、variability/isThenと同じくgetattrで安全に読む。
        is_individual_token = getattr(ctx, "isIndividual", None)
        return {
            "type": node_type,
            "name": _optional_simple_name_text(ctx.simpleName()),
            "shortName": short_name_token.text if short_name_token is not None else None,
            "type_name": type_name,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(multiplicity_ctx),
            "isAbstract": ctx.isAbstract is not None,
            "isRef": ctx.isRef is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "prefixMetadata": prefix_metadata,
            "children": [self.visit(el) for el in children_ctxs],
            **({"variability": variability_token.text} if variability_token is not None else {}),
            **({"isThen": True} if is_then_token is not None else {}),
            **({"isIndividual": True} if is_individual_token is not None else {}),
        }

    def visitVerifyRequirementUsage(self, ctx: SysMLMinParser.VerifyRequirementUsageContext) -> Dict:
        # `verify requirement : R;`/`verify requirement massRequirement :
        # MassRequirement;`という`requirement`キーワード付き代替（無名/有名の
        # インラインrequirement usage宣言）と、`verify r;`/`verify vehicleSpec
        # by VehicleTest;`という既存requirement usageへの裸参照代替（`by`節・
        # redefine節任意）の2つを、`ctx.nameRef`（裸参照代替のみで設定される
        # `nameRef=namespacePath`ラベル）の有無で区別する
        # （2026-08-28、730件パース失敗の要因分析で発見）。
        type_name, type_names, redefines = self._tail_types(ctx)
        if ctx.nameRef is not None:
            by_ctx = ctx.by
            return {
                "type": "verify_requirement_usage",
                "name": _namespace_path_text(ctx.nameRef),
                "type_name": type_name,
                **type_names,
                # `requirement` の無い形。name は宣言ではなく既存の requirement への参照
                "referenceForm": True,
                "by": _namespace_path_text(by_ctx) if by_ctx is not None else None,
                **_misuse(ctx.preMult is not None, "`verify r` のすぐ後ろに多重度は書けない（`verify requirement x[1] : R;`）"),
                **_misuse(by_ctx is not None, "verify に `by` は書けない（`verify r;`）。検証するものは、verification case の"
                                              "subject で示す"),
                **_colon_source("name", ctx.nameRef),
                **_colon_source("by", by_ctx),
                "redefines": redefines,
                "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
            }
        return {
            "type": "verify_requirement_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_name,
            **type_names,
            "by": None,
            "redefines": redefines,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    # --- フェーズ2続き: satisfy requirement usage ------------------------------------

    def visitSatisfyRequirementUsage(self, ctx: SysMLMinParser.SatisfyRequirementUsageContext) -> Dict:
        # `satisfy requirement viewpointConformance by that { ... }`
        # （Views.sysml）というbodyありの代替がある。`ctx.nameRef`（この
        # 代替のみで設定される`nameRef=namespacePath`ラベル）の有無で2つの
        # 代替を区別する（`by`は`satisfy 'system structure perspective';`
        # （11a-View-Viewpoint.sysml）のように省略されることがあるため、
        # 判別には使えない。2026-08-29、730件ベースライン154件エラー
        # 要因分析で発見。従来は`ctx.by`の有無で判別していたが、`by`省略
        # 対応でこの判別が壊れるため`ctx.nameRef`に切り替えた）。
        is_negated = any(child.getText() == "not" for child in ctx.getChildren())
        if ctx.featureTail() is not None:
            # `satisfy Drone_StakeholderRequirements::longDistance by drone;`（参照）・
            # `satisfy requirement req1 : Req1 by system;`・`satisfy requirement : R by x;`（宣言）。
            # `satisfy requirement r by d;` は r を参照せず、新しい requirement usage を宣言する（参照実装は、
            # 束縛済みの subject を持つ r に対しても通す）。`satisfy r by d;` と区別できるよう印を残す
            # （2026-09-25）。書かれていないものはキー自体を省略する
            type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
                _namespace_path_text(t) for t in ctx.extraTypeRefs
            ]
            redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
                ctx.postKind, ctx.postTarget
            )
            return {
                "type": "satisfy_requirement_usage",
                "is_negated": is_negated,
                **({"shortName": ctx.shortName.text} if ctx.shortName is not None else {}),
                "name": (_namespace_path_text(ctx.nameRef) if ctx.nameRef is not None
                         else _optional_simple_name_text(ctx.simpleName())),
                "type_name": type_names[0] if type_names else None,
                **({"type_names": type_names} if len(type_names) > 1 else {}),
                "by": _namespace_path_text(ctx.by) if ctx.by is not None else None,
                **_colon_source("name", ctx.nameRef),
                **_colon_source("by", ctx.by),
                **({"redefines": redefines} if redefines else {}),
                "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
                **({"declaresRequirement": True} if ctx.isRequirement is not None else {}),
            }
        type_ctx = ctx.ID()
        return {
            "type": "satisfy_requirement_usage",
            "is_negated": is_negated,
            "name": _simple_name_text(ctx.simpleName()),
            "type_name": type_ctx.getText() if type_ctx is not None else None,
            "by": None,
            "children": [],
        }

    def visitRequireUsage(self, ctx: SysMLMinParser.RequireUsageContext) -> Dict:
        # `require viewpointSatisfactions { ... }`（`constraint`キーワードを
        # 伴わない、`satisfyRequirementUsage`のbody内にネストして使われる形、
        # Views.sysmlのみ1件）。`assume c1 [0..*];`のように`assume`
        # キーワード・多重度も取りうる（2026-08-28、730件回帰チェックで発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "require_usage",
            "kind": ctx.kind.text,
            # `require vehicleSpecification.vehicleFuelEconomyRequirements;`
            # のように、対象名が`.`/`::`区切りのfeature chainを取ることが
            # ある（2026-08-29、add_requireusage_feature_chain_target
            # 対応中に発見）。
            "name": _namespace_path_text(ctx.target),
            **_colon_source("name", ctx.target),
            **({"type_name": type_name} if type_name else {}),
            **type_names,
            "multiplicity": self._multiplicity_dict(ctx.preMult),
            **({"redefines": redefines} if redefines else {}),
            "prefixMetadata": prefix_metadata,
            "children": [self.visit(el) for el in _calc_elements(ctx)],
        }

    # --- フェーズ2: requirement の doc ------------------------------------------

    def visitRequirementDef(self, ctx: SysMLMinParser.RequirementDefContext) -> Dict:
        children = [self.visit(el) for el in ctx.requirementBodyElement()]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        return {
            "type": "requirement_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `requirement def <'FLR-R001'> Name { ... }`のようなShortName注釈。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "prefixMetadata": prefix_metadata,
            "children": children,
        }

    def visitRequirementBodyElement(self, ctx: SysMLMinParser.RequirementBodyElementContext) -> Dict:
        # requirementBodyElementはdocumentationStmtのみ。専用のvisitメソッドは
        # 不要。
        return self.visit(ctx.getChild(0))

    # --- フェーズ2: state の entry -----------------------------------------------

    def visitStateDef(self, ctx: SysMLMinParser.StateDefContext) -> Dict:
        children = [self.visit(el) for el in _members(ctx, "stateBodyElement")]
        return {
            "type": "state_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            # `state def S1 parallel { ... }`のような直交(orthogonal)状態
            # 修飾子（2026-08-28、StateTest.sysmlの調査で発見）。
            "isParallel": ctx.isParallel is not None,
            "children": children,
        }

    def visitStateBodyElement(self, ctx: SysMLMinParser.StateBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitStateUsage(self, ctx: SysMLMinParser.StateUsageContext) -> Dict:
        # bodyの中身（entry/do/exit等）はchildrenへそのまま反映する。
        # _find_state_in_symbolsはtype=="state_def"しか見ないため、
        # transitionからは参照できない。
        # `ref`修飾子・型節・redefine節も持つ（itemUsage/partUsage等と同型）。
        children = [self.visit(el) for el in _members(ctx, "stateBodyElement")]
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(t) for t in ctx.extraTypeRefs
        ]
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        return {
            "type": "state_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "inheritance": None,
            "isAbstract": ctx.isAbstract is not None,
            "isRef": ctx.isRef is not None,
            # `state s parallel { ... }`のような直交(orthogonal)状態修飾子
            # （2026-08-28、StateTest.sysmlの調査で発見）。
            "isParallel": ctx.isParallel is not None,
            "redefines": redefines,
            "children": children,
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    # --- binding connector / succession (8.2.2.13) ------------------------------

    def visitBindingConnector(self, ctx: SysMLMinParser.BindingConnectorContext) -> Dict:
        # `binding [1] bind [0..*] base.edges = [0..*] be;`のように、名前・
        # コネクタ自体の多重度・各end側の多重度・bodyを持つ。
        # `binding ab1 : AB bind a = b;`のように、`'binding'`キーワード付き
        # 名前の後に型節を伴うこともある（2026-08-29、連鎖的に発見）。
        type_ctx = ctx.typeRef
        return {
            "type": "binding_connector",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_ctx.text if type_ctx is not None else None,
            "multiplicity": self._multiplicity_dict(ctx.connMult),
            # `ref bind chargePort = battery.chargeInPort;`のような`ref`
            # 修飾子（2026-08-28、公式の書籍例で発見）。
            "isRef": ctx.isRef is not None,
            "leftMultiplicity": self._multiplicity_dict(ctx.leftMult),
            "leftEnd": self.visit(ctx.leftEnd),
            "rightMultiplicity": self._multiplicity_dict(ctx.rightMult),
            "rightEnd": self.visit(ctx.rightEnd),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitSuccessionStmt(self, ctx: SysMLMinParser.SuccessionStmtContext) -> Dict:
        # `first start then continue { doc /* ... */ }`（3a-Function-based
        # Behavior-1.sysml）のように、`;`終端の代わりにdocのみのbodyが
        # 付くことがある（transitionStmtと同型。2026-08-29、
        # add_successionstmt_body対応中に発見）。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "succession",
            "firstEnd": self.visit(ctx.firstEnd),
            "thenEnd": self.visit(ctx.thenEnd),
            # `first [0..1] a then [0..1] b;`（無ければキーを足さない）
            **({"firstMultiplicity": self._multiplicity_dict(ctx.firstMult)} if ctx.firstMult is not None else {}),
            **({"thenMultiplicity": self._multiplicity_dict(ctx.thenMult)} if ctx.thenMult is not None else {}),
            "children": children,
        }

    def visitSuccessionUsageFlow(self, ctx: SysMLMinParser.SuccessionUsageFlowContext) -> Dict:
        # `succession flow onOffCmdFlow from sendOnOffCmd.onOffCmd to
        # produceDirectedLight.onOffCmd;`という複合キーワード形
        # （2026-08-28、参照実装比較レポートP2-2で発見）。`first`/`then`形
        # （visitSuccessionUsageFirstThen）とはend側の形が違う
        # （namespacePath、connectorEndではない）ため別形状で返す。
        visibility_ctx = ctx.visibilityIndicator()
        return {
            "type": "succession_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "isFlow": True,
            # `succession flow of Command from receive to validate;`
            # （dfa-coverage-advanced.sysml）のように、flowUsageと同型の
            # ペイロード型節`of Type`を持つこともある（2026-08-31、
            # add_successionusageflow_of_type_clause対応中に発見）。
            **({"item_type": _namespace_path_text(ctx.itemType)} if ctx.itemType is not None else {}),
            "fromEnd": _namespace_path_text(ctx.fromEnd) if ctx.fromEnd is not None else None,
            "toEnd": _namespace_path_text(ctx.toEnd) if ctx.toEnd is not None else None,
            **_colon_source("fromEnd", ctx.fromEnd),
            **_colon_source("toEnd", ctx.toEnd),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitSuccessionUsageFirstThen(self, ctx: SysMLMinParser.SuccessionUsageFirstThenContext) -> Dict:
        # `succession causalOrdering first [nCauses] causes.startShot then
        # [nEffects] effects { ... }`のように、`succession`キーワード自体・
        # 名前・先頭多重度・connectorEnd側の多重度・bodyを持つ形。先頭多重度は
        # firstMult/thenMultのどちらでもない`multiplicitySpec()`要素として
        # 区別する（ANTLRはラベル無しの出現もctx.multiplicitySpec()の一覧に
        # 含める）。
        leading_mult_ctx = None
        for m in ctx.multiplicitySpec():
            if m is not ctx.firstMult and m is not ctx.thenMult:
                leading_mult_ctx = m
                break
        visibility_ctx = ctx.visibilityIndicator()
        return {
            "type": "succession_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "isFlow": False,
            # `succession s1 : AB first a then b;`のように、名前の後に型節
            # を置くこともある（2026-08-29、連鎖的に発見）。
            "type_name": ctx.typeRef.text if ctx.typeRef is not None else None,
            "multiplicity": self._multiplicity_dict(leading_mult_ctx),
            "firstMultiplicity": self._multiplicity_dict(ctx.firstMult),
            "firstEnd": self.visit(ctx.firstEnd),
            "thenMultiplicity": self._multiplicity_dict(ctx.thenMult),
            "thenEnd": self.visit(ctx.thenEnd),
            # `public succession S first A1 if x == 0 then A2;`のように、
            # first側とthen側の間にガード付き継続条件を挟むこともある
            # （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
            # 既存のexact-equality辞書テストを壊さないよう、無い場合は
            # キー自体を省略する。
            **({"guard": self.visit(ctx.guard)} if ctx.guard is not None else {}),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitBareFirstStmt(self, ctx: SysMLMinParser.BareFirstStmtContext) -> Dict:
        # `first focus if focus.image.isWellFocused then shoot;`のように、
        # `first <name>`直後にガード付き継続節`if <cond> then <target>`が
        # 直接続くこともある（2026-08-29、730件ベースライン154件エラー
        # 要因分析で発見）。既存のexact-equality辞書テストを壊さないよう、
        # 無い場合はキー自体を省略する。
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "first_stmt",
            "name": _namespace_path_text(ctx.target) if "$" in ctx.target.getText() else _path_text(ctx.target),
            **(
                {"guard": self.visit(ctx.guard), "thenTarget": _qualified_name_text(ctx.thenTarget)}
                if ctx.guard is not None
                else {}
            ),
            # `private first A3;`（DecisionTest.sysml）のように、
            # visibilityIndicatorを伴うこともある（2026-08-29、連鎖的に
            # 発見）。既存のexact-equality辞書テストを壊さないよう、無い
            # 場合はキー自体を省略する。
            **({"visibility": visibility_ctx.getText()} if visibility_ctx is not None else {}),
            **({"children": children} if children else {}),
            **_misuse(ctx.guard is None and any(child.getText() == "." for child in ctx.target.getChildren()),
                      "`first` だけの文には `.` の連鎖を書けない（`first a.b then c;` のように、続きと一緒に書く）"),
        }

    def visitBareThenStmt(self, ctx: SysMLMinParser.BareThenStmtContext) -> Dict:
        return {"type": "then_stmt", "name": _qualified_name_text(ctx.target)}

    def visitGuardedTargetSuccessionStmt(
        self, ctx: SysMLMinParser.GuardedTargetSuccessionStmtContext
    ) -> Dict:
        return {
            "type": "guarded_then_stmt",
            "guard": self.visit(ctx.guard),
            "name": _namespace_path_text(ctx.target),
            **_colon_source("name", ctx.target),
        }

    def visitDefaultTargetSuccessionStmt(
        self, ctx: SysMLMinParser.DefaultTargetSuccessionStmtContext
    ) -> Dict:
        return {"type": "else_stmt", "name": _namespace_path_text(ctx.target), **_colon_source("name", ctx.target)}

    def visitActionFlowFrom(self, ctx: SysMLMinParser.ActionFlowFromContext) -> Dict:
        flow_node = {
            "type": "flow_from_stmt",
            "from_port": _qualified_name_text(ctx.fromPath),
            "to_port": _qualified_name_text(ctx.toPath),
            "children": [],
        }
        self._register(ctx, flow_node)
        return {"type": "flow_stmt", "children": [flow_node]}

    def visitActionFlowShort(self, ctx: SysMLMinParser.ActionFlowShortContext) -> Dict:
        flow_node = {
            "type": "flow_short_stmt",
            "from_port": _qualified_name_text(ctx.fromPath),
            "to_port": _qualified_name_text(ctx.toPath),
            "children": [],
        }
        self._register(ctx, flow_node)
        return {"type": "flow_stmt", "children": [flow_node]}

    def visitEntryActionMember(self, ctx: SysMLMinParser.EntryActionMemberContext) -> Dict:
        # `entry assign counter.count := 0;`というインライン代入アクション
        # （doActionMemberの`do send ...`と同型、2026-08-29、235件パース
        # 失敗の要因分析で発見）。
        if ctx.assign is not None:
            return {
                "type": "entry_action",
                "kind": "entry",
                "action_reference": None,
                "type_name": None,
                "redefines": [],
                "assign": self.visit(ctx.assign),
                **_misuse(ctx.assign.isAssign is None, _NO_ASSIGN_KEYWORD),
                "children": [],
            }
        # `entry send new CallGiveItems("All the items") via apisp.APIS_HTTP;`
        # というインラインsendアクション（doActionMemberの`do send ...`と
        # 同型、2026-08-29、add_ahfnorwaytopics_composite_gaps対応中に発見）。
        if ctx.inlineSendOrAccept() is not None:
            return self._inline_action("entry_action", ctx)
        # `entry;`・`entry action a : A;`（宣言）・`entry a;`（既存の action への参照）。後ろには普通の宣言と同じものを書ける
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "entry_action",
            "kind": "entry",
            "action_reference": (_qualified_name_text(ctx.ref) if ctx.ref is not None
                                 else _optional_simple_name_text(ctx.simpleName())),
            **({"declaresAction": True} if ctx.isAction is not None else {}),
            "type_name": type_name,
            **type_names,
            "redefines": redefines,
            "assign": None,
            "children": [self.visit(el) for el in _members(ctx, "actionBodyElement")],
        }

    # --- フェーズ2続き: state の do / exit --------------------------------------
    # 参照: SysML.xtext の `DoActionMember`/`ExitActionMember`。
    # `_check_state_actions`（linter.py:3535）が読む `kind` フィールド
    # （"do"/"exit"）を持たせる。entryActionMemberと同様、'action'キーワードと
    # 参照先アクション名はどちらも省略可。

    def visitDoActionMember(self, ctx: SysMLMinParser.DoActionMemberContext) -> Dict:
        # `do send new Sig(...) to p;`というインラインsendアクション
        # （transitionStmtのdo節と同型、2026-08-28、730件回帰チェックで発見）。
        if ctx.inlineSendOrAccept() is not None:
            return self._inline_action("do_action", ctx)
        # `do assign counter.count := counter.count + 1;`という
        # インライン代入アクション（entryActionMemberと同型、2026-08-29、
        # 235件パース失敗の要因分析で発見）。
        if ctx.assign is not None:
            return {
                "type": "do_action",
                "kind": "do",
                "action_reference": None,
                "type_name": None,
                "redefines": [],
                "send": None,
                "assign": self.visit(ctx.assign),
                **_misuse(ctx.assign.isAssign is None, _NO_ASSIGN_KEYWORD),
                "children": [],
            }
        # `do;`・`do action a : A;`（宣言）・`do a;`（既存の action への参照）。後ろには普通の宣言と同じものを書ける
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "do_action",
            "kind": "do",
            "action_reference": (_qualified_name_text(ctx.ref) if ctx.ref is not None
                                 else _optional_simple_name_text(ctx.simpleName())),
            **({"declaresAction": True} if ctx.isAction is not None else {}),
            "type_name": type_name,
            **type_names,
            "redefines": redefines,
            "send": None,
            "assign": None,
            "children": [self.visit(el) for el in _members(ctx, "actionBodyElement")],
        }

    def visitExitActionMember(self, ctx: SysMLMinParser.ExitActionMemberContext) -> Dict:
        if ctx.inlineSendOrAccept() is not None:
            return self._inline_action("exit_action", ctx)
        if ctx.assign is not None:
            return {
                "type": "exit_action",
                "kind": "exit",
                "action_reference": None,
                "type_name": None,
                "redefines": [],
                "assign": self.visit(ctx.assign),
                **_misuse(ctx.assign.isAssign is None, _NO_ASSIGN_KEYWORD),
                "children": [],
            }
        # `exit;`・`exit action a : A;`（宣言）・`exit a;`（既存の action への参照）。後ろには普通の宣言と同じものを書ける
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "exit_action",
            "kind": "exit",
            "action_reference": (_qualified_name_text(ctx.ref) if ctx.ref is not None
                                 else _optional_simple_name_text(ctx.simpleName())),
            **({"declaresAction": True} if ctx.isAction is not None else {}),
            "type_name": type_name,
            **type_names,
            "redefines": redefines,
            "children": [self.visit(el) for el in _members(ctx, "actionBodyElement")],
        }

    # --- フェーズ2続き: transition ---------------------------------------------------
    # `_check_transition`（linter.py:1346）は`source`/`target` のみ必須。
    # `_check_transition_advanced`/
    # `_check_transition_advanced_structure`（linter.py:1694,3577）は
    # trigger/guard/effectそれぞれに正しい`kind`タグを要求するため付与する。

    def _transition_trigger_guard_effect(self, ctx):
        """transitionStmt/implicitTransitionStmtが共有する
        accept-trigger/if-guard/do-effect抽出ロジック。"""
        trigger = None
        trigger_ctx = ctx.transitionTrigger()
        if trigger_ctx is not None:
            message, message_type, spec = self._accept_payload(trigger_ctx.acceptPayload())
            trigger = {"kind": "trigger"}
            if trigger_ctx.triggerKind is not None:
                # `accept when EXPR`（変化トリガー）/`accept at EXPR`
                # （時刻トリガー）。2026-08-28、参照実装比較レポートP0-5で発見。
                trigger["trigger_kind"] = trigger_ctx.triggerKind.text
                trigger["expression"] = self.visit(trigger_ctx.triggerExpr)
            # `accept x : Sig when flag`のように、時間や条件と、受け取るものの名前の両方があることもある
            if message is not None:
                trigger["reference"] = _namespace_path_text(message)
            # `accept apayload: Anything via receiver`のように、型節・
            # via節を伴うことがある（Actions.sysml）。
            if message_type is not None:
                trigger["type_name"] = _namespace_path_text(message_type)
            trigger.update(spec)
            if trigger_ctx.via is not None:
                trigger["via"] = _namespace_path_text(trigger_ctx.via)
            # accept の行（参照実装は transition の先頭ではなく accept の行に指摘を出す）
            trigger = _with_extra(trigger, {"line": trigger_ctx.start.line, **_path_source("via", trigger_ctx.via)})

        guard = None
        if ctx.guard is not None:
            guard = {"kind": "guard", "expression": self.visit(ctx.guard)}

        effect = None
        effect_ctx = ctx.transitionEffect()
        if effect_ctx is not None:
            inline_ctx = effect_ctx.inlineSendOrAccept()
            if effect_ctx.effectAssignment() is not None:
                effect = {
                    "kind": "effect",
                    "action_reference": None,
                    "type_name": None,
                    "assign": self.visit(effect_ctx.effectAssignment()),
                    "children": [],
                }
            elif inline_ctx is not None:
                # `do send new 'Start Signal'() to vehicle1_c1.vehicleController`
                # というインラインsendアクション。2026-08-28、参照実装比較
                # レポートP0-5で発見。`do action q send x { ... }`・`do accept x : Sig` も
                # 書ける（参照実装で確認、2026-12-26）。
                body = [self.visit(el) for el in _members(effect_ctx, "actionBodyElement")]
                accepts = inline_ctx.acceptParameter() is not None
                effect = {
                    "kind": "effect",
                    **({"action_reference": _simple_name_text(inline_ctx.name)} if inline_ctx.name is not None else {}),
                    **self._node_specialization(inline_ctx.nodeSpecialization(), inline_ctx.shortName),
                    **({"accept": self._inline_accept(inline_ctx, body)} if accepts
                       else {"send": self._inline_send(inline_ctx)}),
                    **({"children": body} if body and not accepts else {}),
                }
            else:
                # `do x`（既存の action への参照）と、`do action undockFromStation : UndockFromStation
                # {in undockCommand = ...;}`（宣言。MiningFrigate.sysml）。後ろには普通の宣言と同じものを書ける
                self._adopt_tail(effect_ctx)
                type_name, type_names, redefines = self._tail_types(effect_ctx)
                multiplicity = effect_ctx.preMult or effect_ctx.midMult or effect_ctx.postMult or effect_ctx.lateMult
                value = effect_ctx.value or effect_ctx.defaultValue
                effect = _with_extra({
                    "kind": "effect",
                    "action_reference": (_namespace_path_text(effect_ctx.effect) if effect_ctx.effect is not None
                                         else _optional_simple_name_text(effect_ctx.simpleName())),
                    "type_name": type_name,
                    **type_names,
                    **({"redefines": redefines} if redefines else {}),
                    **({"multiplicity": self._multiplicity_dict(multiplicity)} if multiplicity is not None else {}),
                    **({"value": self.visit(value)} if value is not None else {}),
                    "children": [self.visit(el) for el in _members(effect_ctx, "actionBodyElement")],
                }, {**_colon_source("action_reference", effect_ctx.effect),
                    **({"declaresAction": True} if effect_ctx.isAction is not None else {})})
        return trigger, guard, effect

    def visitTransitionStmt(self, ctx: SysMLMinParser.TransitionStmtContext) -> Dict:
        trigger, guard, effect = self._transition_trigger_guard_effect(ctx)
        # `then launch { doc /* ... */ }`（MissionPackage.sysml）のように、
        # targetに`;`終端の代わりにbodyが付くことがある（2026-08-29、235件
        # パース失敗の要因分析で発見）。bodyは公式の ActionBody で、docに限らず
        # `accept t : Tick;` なども書ける（2026-09-24）。本体の accept は
        # トリガー（`trigger`）ではなく、本体に含まれるアクションとして
        # childrenに入れる。
        children = [self.visit(el) for el in _members(ctx, "actionBodyElement")]
        # `transition initial then off;`（5-State-based Behavior-1.sysml）
        # のように、名前はあるが`first source`節が完全に省略されることが
        # ある（`_check_transition`はsource=Noneならチェックをスキップする
        # 既存の仕様、initialTransitionMemberと同じ扱い。2026-08-29、235件
        # パース失敗の要因分析で発見）。
        return {
            "type": "transition",
            "name": _simple_name_text(ctx.simpleName()) if ctx.simpleName() is not None else None,
            # `first` の無い形（`transition initial then off;`）の名前に見えるものは始点
            "source": (_namespace_path_text(ctx.source) if ctx.source is not None
                       else _namespace_path_text(ctx.bareSource) if ctx.bareSource is not None else None),
            **_colon_source("source", ctx.source or ctx.bareSource),
            "target": _namespace_path_text(ctx.target),
            **_colon_source("target", ctx.target),
            "trigger": trigger,
            "guard": guard,
            "effect": effect,
            "children": children,
        }

    def visitImplicitTransitionStmt(self, ctx: SysMLMinParser.ImplicitTransitionStmtContext) -> Dict:
        # `accept s : Sig do action D then S2;`のような、`transition ...
        # first`を伴わない暗黙遷移形（StateTest.sysml、公式xpectテスト）。
        # 囲むstate自体が暗黙のsourceのため、initialTransitionMemberと同じく
        # source=None（_check_transitionはsource=Noneならチェックをスキップ
        # する既存の仕様、2026-08-28、730件回帰チェックで発見）。
        trigger, guard, effect = self._transition_trigger_guard_effect(ctx)
        return {
            "type": "transition",
            "continues": True,
            **_misuse(ctx.transitionTrigger() is None and ctx.guard is None,
                      "`do` だけの遷移は書けない（`transition first a do x then b;` と書く）"),
            "name": None,
            "source": None,
            "target": _namespace_path_text(ctx.target),
            **_colon_source("target", ctx.target),
            "trigger": trigger,
            "guard": guard,
            "effect": effect,
            "children": [],
        }

    def visitInitialTransitionMember(self, ctx: SysMLMinParser.InitialTransitionMemberContext) -> Dict:
        # `entry; then Off;`のうち`then Off;`側。sourceを持たない暗黙の
        # 初期遷移として、既存のtransitionノード形状を再利用する
        # （_check_transitionはsource=Noneの場合チェックをスキップする）。
        return {
            "type": "transition",
            "continues": True,
            "name": None,
            "source": None,
            "target": _qualified_name_text(ctx.target),
            **_colon_source("target", ctx.target),
            "trigger": None,
            "guard": None,
            "effect": None,
            "children": [],
        }

    # --- フェーズ2続き: port def / port usage ------------------------------------

    def visitPortDef(self, ctx: SysMLMinParser.PortDefContext) -> Dict:
        # `private port def C { ... }`（PartTest.sysml）のように
        # visibilityIndicatorを持ちうる（2026-08-29、235件パース失敗の
        # 要因分析で発見）。
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        return {
            "type": "port_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "prefixMetadata": prefix_metadata,
            "children": children,
        }

    def visitPortUsage(self, ctx: SysMLMinParser.PortUsageContext) -> Dict:
        # partUsageと同様のredefinition機能一式（visibility・ref・名前省略・
        # redefine節）とbodyを持つ。
        # `port two_port_def_types: pd1, pd2 { ... }`のように型節がカンマ
        # 区切りの複数型を取ることがある（`typeRefs`ラベルのリスト）。
        # `port controlPort : ~Domain::PodPort;`（MiningFrigate.sysml）の
        # ように`::`修飾名も取りうるため、ID単一segmentではなく
        # namespacePathを使う（2026-08-29、235件パース失敗の要因分析で
        # 発見。fix_p0_1のnamespacePath全面置換漏れ）。
        typeref_ctxs = [ctx.typeRef, *ctx.extraTypeRefs] if ctx.typeRef is not None else []
        # `port xxx : ~xxxx;`という共役ポート参照。linter.py
        # （_check_conjugated_port_typing）はtype_nameが`~`始まりであることを
        # 前提に意味チェックするため、ここで`~`を先頭に合成する
        # （最初の型のみ、複数型時の2件目以降には適用しない）。
        type_names = []
        if typeref_ctxs:
            type_names = [
                ("~" + _namespace_path_text(typeref_ctxs[0]))
                if ctx.conjugated is not None
                else _namespace_path_text(typeref_ctxs[0])
            ] + [_namespace_path_text(t) for t in typeref_ctxs[1:]]
        type_name = type_names[0] if type_names else None
        # redefinesは常にリスト（0件含む）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        return {
            "type": "port_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_name,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # `port xxx[xx] : xxxx;`（多重度が型節より先）・`port xxx : xxxx[xx];`
            # （通常順）の両方があるため、preMult/postMultという別ラベルの
            # どちらか一方（両方同時に現れる実例は無い）を読む。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "inheritance": None,
            "isAbstract": ctx.isAbstract is not None,
            "isConstant": ctx.isConstant is not None,
            "isRef": ctx.isRef is not None,
            "prefixMetadata": prefix_metadata,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "variability": ctx.variability.text if ctx.variability is not None else None,
            # `port leftWheelToRoadPort :> wheelToRoadPort = wheelToRoadPort#(1);`
            # （2a-Parts Interconnection.sysml）のように、redefine節の後に
            # `= value`で値代入できる（2026-08-29、730件ベースライン154件
            # エラー要因分析で発見）。既存のexact-equality辞書テストを
            # 壊さないよう、無い場合はキー自体を省略する。
            **({"value": self.visit(ctx.value)}
               if ctx.value is not None else {}),
            "children": children,
        }

    def visitFeatureUsage(self, ctx: SysMLMinParser.FeatureUsageContext) -> Dict:
        # part/port/attribute等の型種別キーワードを一切伴わない裸のfeature
        # 宣言(`ref self: Part :>> Item::self;`等)。attributeUsage/partUsageと
        # 同じ設計を再利用する。型節はattributeUsageと同様、`SysML::Usage`
        # のような修飾名を許すためnamespacePathを使う（part/portUsageの
        # `: ID`とは異なる）。`ref sentMessage :>> sentTransfer:
        # MessageTransfer, MessageAction { ... }`のように型節がカンマ区切りの
        # 複数型を取ることもある。
        type_names = [_namespace_path_text(p) for p in ([ctx.typeRef, *ctx.extraTypeRefs] if ctx.typeRef is not None else [])]
        # `#servicedd serviceDiscovery:~ServiceDiscoveryDD ;`（AHFNorwayTopics.sysml）
        # のように、共役（`~`）修飾型節を取ることがある（portUsageと同じく、
        # `~`をtype_nameの先頭に合成する。2026-08-29、
        # add_ahfnorwaytopics_composite_gaps対応中に発見）。
        if ctx.conjugated is not None and type_names:
            type_names = ["~" + type_names[0]] + type_names[1:]
        type_name = type_names[0] if type_names else None
        # redefinesは常にリスト（0件含む）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        # `private ref #Classified #Security z1;`のような`#Type`プレフィックス
        # 注釈（2026-08-28、730件回帰チェックで発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `default expression`値節（itemUsage/subjectUsage/requirementUsage
        # 等と同型）と、`ref :>> baseType = causes as SysML::Usage;`
        # （CauseAndEffect.sysml）という`=`値代入の両方を持つ。
        return {
            "type": "feature_usage",
            # `#systemObjective <'OBJ-B1'> 'Market Leader' { ... }`
            # （ForestFireDetectionSystemModel.sysml）のようなShortName注釈
            # （2026-09、参照実装比較レポートで発見）。
            "shortName": ctx.shortName.text if ctx.shortName is not None else None,
            "name": _namespace_path_text(ctx.ref) if ctx.ref is not None else _optional_simple_name_text(ctx.simpleName()),
            **_colon_source("name", ctx.ref),
            "type_name": type_name,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # `ref presidentOfCountry[0..1] : Person ...;`のように、型節の
            # 前(`preMult`)・後(`postMult`)のどちらか一方にのみ多重度が現れる
            # （両方同時に現れる実例は無い。2026-08-28、730件パース失敗の
            # 要因分析で発見）。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "inheritance": None,
            "isAbstract": ctx.isAbstract is not None,
            "isConstant": ctx.isConstant is not None,
            "isRef": ctx.isRef is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "prefixMetadata": prefix_metadata,
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            "defaultValue": self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None,
            "variability": ctx.variability.text if ctx.variability is not None else None,
            "children": children,
            **_misuse(ctx.variability is not None and ctx.variability.text == "variant" and self._is_bad_variant(ctx),
                      "`variant` の後ろには、既存の usage の名前（`variant x;`）か、キーワードのある宣言"
                      "（`variant part x = v;`）を書く"),
        }

    def _is_bad_variant(self, ctx) -> bool:
        """キーワードの無い `variant ...` のうち、参照でないもの（`variant x = v;`・`variant x[1];`・`variant;`）。"""
        if ctx.isRef is not None:
            return False
        if ctx.isAbstract is not None or ctx.isConstant is not None or ctx.isDerived is not None \
                or ctx.prefixMetadataAnnotation():
            return True
        name = ctx.ref or ctx.simpleName()
        return (name is None or ctx.shortName is not None or ctx.value is not None or ctx.defaultValue is not None
                or any(m is not None for m in (ctx.preMult, ctx.midMult, ctx.postMult, ctx.lateMult)))

    # --- フェーズ2続き: import -----------------------------------------------------

    # --- フェーズ2続き: interface def ------------------------------------------

    def visitInterfaceDef(self, ctx: SysMLMinParser.InterfaceDefContext) -> Dict:
        # 公式のInterfaceBody（'end'メンバーが第一級市民）は未対応。
        # part defと同じpartBodyElementを暫定的に流用する簡略形。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "interface_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "children": children,
        }

    def visitInterfaceUsage(self, ctx: SysMLMinParser.InterfaceUsageContext) -> Dict:
        # `abstract interface interfaces: Interface[0..*] nonunique :>
        # connections { ... }`という、`connect`を伴わない裸のinterface
        # usage形（connection/allocation/message/flow等と同型）。
        # 第1代替（名前付き+型付き）は専用ラベル`typeRef`（namespacePath、
        # 2026-08-29、235件パース失敗の要因分析で`::`修飾名対応のため
        # ID単体から差し替え）を持つため、その有無で代替を判別する
        # （無ラベル`ctx.ID()`は第2代替のみに残る）。
        # `interface APIS_transfer_interface : Interfaces::Interface connect
        # (tlu ::> ..., apsph ::> ..., apspm ::> ...);`のように、括弧で
        # 囲んだn元end列（`naryEnds`）も取りうる（connectUsage/
        # connectionUsageと同じ設計。interface_partは2項形のみのため
        # Noneのまま、別途"ends"フィールドに入れる。2026-08-29、
        # add_interfaceusage_named_type_namespacepath対応中に連鎖的に
        # 発見）。
        nary_ends = ctx.naryEnds
        if ctx.featureTail() is None:  # `interface c : T connect …;`（名前と型のある形）
            ends = ctx.connectorEndPath()
            interface_part = (
                self._binary_part("binary_interface_part", ends[0], ends[1], span_ctx=ctx)
                if len(ends) == 2 else None
            )
            # `interface original: FuelInterface, FuelInterface2 connect
            # tankAssy.fuelTankPort to eng.engineFuelPort;`
            # （InterfaceUsage_Invalid.sysml）のように、型節がカンマ区切りの
            # 複数型を取ることがある（従来単一型のみだった。2026-09、
            # 参照実装比較レポートで発見）。
            type_names = [_namespace_path_text(ctx.typeRef)] + [
                _namespace_path_text(t) for t in ctx.extraTypeRefs
            ]
            return {
                "type": "interface_usage",
                "name": _simple_name_text(ctx.simpleName()),
                **({"shortName": ctx.shortName.text} if ctx.shortName is not None else {}),
                **({"multiplicity": self._multiplicity_dict(ctx.namedMult)} if ctx.namedMult is not None else {}),
                "type_name": type_names[0],
                **({"type_names": type_names} if len(type_names) > 1 else {}),
                "interface_part": interface_part,
                **({"ends": [self.visit(e) for e in nary_ends]} if nary_ends else {}),
                # `connect [1] a.b to [1] c.d`のような端点ごとの多重度
                # （2026-09-04、レポートv2 §v2-6 G1。connectUsageと同じキー名。
                # 既存のexact-equality辞書テストを壊さないよう、無い場合は
                # キー自体を省略する）。
                **({"from_multiplicity": self._multiplicity_dict(ctx.fromMult)}
                   if ctx.fromMult is not None else {}),
                **({"to_multiplicity": self._multiplicity_dict(ctx.toMult)}
                   if ctx.toMult is not None else {}),
                "isAbstract": ctx.isAbstract is not None,
                # `interface X: Y connect a::b to c::d { ... }`（VehicleModel.sysml）
                # のように本体を持つこともある（2026-08-28、
                # investigate_connectorend_coloncolonで発見。以前は`;`終端のみ
                # だった）。
                "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
            }
        bare_type = _namespace_path_text(ctx.typeRef) if ctx.typeRef is not None else None
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget)
        bare_ends = ctx.connectorEndPath()
        bare_interface_part = (
            self._binary_part("binary_interface_part", bare_ends[0], bare_ends[1], span_ctx=ctx)
            if len(bare_ends) == 2 else None
        )
        has_connect = any(child.getText() == "connect" for child in ctx.getChildren())
        return {
            **_misuse((bare_ends or nary_ends) and not has_connect
                      and (ctx.simpleName() is not None or bare_type is not None or redefines),
                      "名前や型のある interface の端は `connect` の後ろに書く（`interface i connect a to b;`）"),
            "type": "interface_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": bare_type,
            **({"type_names": [bare_type] + [_namespace_path_text(t) for t in ctx.extraTypeRefs]}
               if ctx.extraTypeRefs else {}),
            # 2026-09-04(G1): connect節に端点多重度を追加した結果、この規則内の
            # multiplicitySpec参照が複数になった。無ラベルの
            # `ctx.multiplicitySpec()`は戻り値が単体からリストへ変わるため、
            # usage自身の多重度は`usageMult`ラベル経由で読む。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "isAbstract": ctx.isAbstract is not None,
            "redefines": redefines,
            # `interface : StagingInterface connect a.p to b.q;`のように、
            # 名前省略の型付きinterface usage（この裸形分岐）も`connect`節を
            # 持ちうる（2026-08-28、730件パース失敗の要因分析で発見）。
            "interface_part": bare_interface_part,
            **({"ends": [self.visit(e) for e in nary_ends]} if nary_ends else {}),
            **({"from_multiplicity": self._multiplicity_dict(ctx.bareFromMult)}
               if ctx.bareFromMult is not None else {}),
            **({"to_multiplicity": self._multiplicity_dict(ctx.bareToMult)}
               if ctx.bareToMult is not None else {}),
            # `abstract interface i = i1;`（InterfaceTest.sysml）のように、
            # `connect`節を伴わず`= value`で直接値代入することがある
            # （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
            # 既存のexact-equality辞書テストを壊さないよう、無い場合は
            # キー自体を省略する。
            **({"value": self.visit(ctx.value)} if ctx.value is not None else {}),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitExposeStmt(self, ctx: SysMLMinParser.ExposeStmtContext) -> Dict:
        # exposeノードは{"type": "special_stmt", "children": [{"type":
        # "expose", ...}]}という入れ子で返す。
        # `**`べき乗演算子の追加（2026-08-29）により`::**`は単一の`**`
        # トークンとしてレキシングされうるため、`*`単体だけでなく`**`も
        # ワイルドカードとして検出する。
        is_wildcard = any(child.getText() in ("*", "**") for child in ctx.getChildren())
        # `expose vehicle::**[@Safety and ...];`のように、ワイルドカード
        # 直後にブラケット付きインラインフィルタ式が続くこともある
        # （2026-08-29、連鎖的に発見）。既存のexact-equality辞書テストを
        # 壊さないよう、無い場合はキー自体を省略する。
        filter_expr = self.visit(ctx.filterExpr) if ctx.filterExpr is not None else None
        expose_node = {
            "type": "expose",
            "qualified_name": _namespace_path_text(ctx.namespacePath()),
            "wildcard": is_wildcard,
            **({"filter": filter_expr} if filter_expr is not None else {}),
            "children": [],
        }
        expose_node = _with_extra(expose_node, _misuse("." in _path_text(ctx.namespacePath()),
                                                       "expose には `.` の連鎖を書けない（`expose P::a::b;` のように `::` で書く）"))
        self._register(ctx, expose_node)
        return {"type": "special_stmt", "children": [expose_node]}

    def visitFilterStmt(self, ctx: SysMLMinParser.FilterStmtContext) -> Dict:
        # `filter @SysML::PartUsage or @SysML::PartDefinition;`（Views.sysml）
        # のように、view/viewpoint本体で表示対象を絞り込むfilter文。
        # exposeStmtと同じ入れ子形状（"filter"ノードを1つ子に持つ
        # special_stmt）で返す。
        filter_node = {
            "type": "filter",
            "expression": self.visit(ctx.expression()),
            "children": [],
        }
        self._register(ctx, filter_node)
        return {"type": "special_stmt", "children": [filter_node]}

    # --- フェーズ2続き: type def --------------------------------------------------

    def visitTypeDef(self, ctx: SysMLMinParser.TypeDefContext) -> Dict:
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "type_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "attributes": [],
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "children": children,
        }

    def visitFeatureDef(self, ctx: SysMLMinParser.FeatureDefContext) -> Dict:
        # `#service def APISService { ... }`（AHFNorwayTopics.sysml）のように、
        # メタデータ注釈付きで種別キーワードを一切伴わない汎用def宣言
        # （featureUsageのdef版。2026-08-29、
        # add_ahfnorwaytopics_composite_gaps対応中に発見）。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        return {
            "type": "feature_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "prefixMetadata": prefix_metadata,
            "children": children,
        }

    # --- フェーズ2続き: connection def / allocation def / activity def -------------

    def visitConnectionDef(self, ctx: SysMLMinParser.ConnectionDefContext) -> Dict:
        children = [self.visit(el) for el in ctx.connectionBodyElement()]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        return {
            "type": "connection_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "prefixMetadata": prefix_metadata,
            "children": children,
        }

    def visitConnectionBodyElement(self, ctx: SysMLMinParser.ConnectionBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitConnectionEndMember(self, ctx: SysMLMinParser.ConnectionEndMemberContext) -> Dict:
        redefines = self._redefine_list_namespace(ctx.postKind, ctx.postTarget)
        end_name = _optional_simple_name_text(ctx.endName)
        inner_name = _optional_simple_name_text(ctx.innerName)
        type_names = [_namespace_path_text(t) for t in ctx.typeRefs]
        if type_names and ctx.conjugated is not None:
            type_names[0] = "~" + type_names[0]
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        reference = cross_target = None  # `::> x` と `crosses b.x`（`=> b.x`）
        for written in ctx.endReference():
            if written.directTarget is None:
                continue  # エラー回復後の木
            crosses = written.directKind.text in ("crosses", "=>")
            if crosses and cross_target is None:
                cross_target = written
            elif not crosses and reference is None:
                reference = written
            else:  # 2 つ目からは特化の列に入れる
                redefines.append(_with_extra(
                    self._redefine_dict(written.directKind, [_namespace_path_text(written.directTarget)]),
                    _colon_source("target", written.directTarget)))
        multiplicities = [*ctx.tailMult, *(r.directMult for r in ctx.endReference() if r.directMult is not None)]
        reference_multiplicity = reference.directMult if reference is not None else None
        # 多重度は 1 つ。`::> x[1]` の [1] は参照の多重度として別に持つ
        own = next((m for m in multiplicities if m is not reference_multiplicity), None)
        return {
            **_misuse(bool(prefix_metadata) and ctx.isRef is not None, "`end` の後ろに、注釈（`#M`）と `ref` の両方は書けない"),
            **_misuse(len(multiplicities) > 1, "多重度は 1 つだけ書ける"),
            "type": "connection_end_member",
            "name": inner_name or end_name,
            "endName": end_name,
            "kind": ctx.kind.text if ctx.kind is not None else "use case" if ctx.kindUse is not None else None,
            "isRef": ctx.isRef is not None,
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(own),
            "endMultiplicity": self._multiplicity_dict(ctx.endMult),
            "redefines": redefines,
            "prefixMetadata": prefix_metadata,
            "reference": _namespace_path_text(reference.directTarget) if reference is not None else None,
            **(_colon_source("reference", reference.directTarget) if reference is not None else {}),
            **({"referenceMultiplicity": self._multiplicity_dict(reference_multiplicity)}
               if reference_multiplicity is not None else {}),
            **({"crosses": _path_text(cross_target.directTarget)} if cross_target is not None else {}),
            **({"value": self.visit(ctx.value)} if ctx.value is not None else {}),
            **({"defaultValue": self.visit(ctx.defaultValue)} if ctx.defaultValue is not None else {}),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitAllocationDef(self, ctx: SysMLMinParser.AllocationDefContext) -> Dict:
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "allocation_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "children": children,
        }

    def visitAllocationUsage(self, ctx: SysMLMinParser.AllocationUsageContext) -> Dict:
        # `abstract allocation allocations: Allocation[0..*] nonunique :>
        # binaryConnections { ... }`のように、`allocate`節を伴わない
        # multiplicity・redefine節・bodyの形も持つ。
        # `allocate ( logical ::> l, physical ::> p );`のような括弧付き
        # n元end列（`naryEnds`）を先に判定する。`getTypedRuleContext`は
        # ラベルを区別せず型だけで子ノードを検索するため、`naryEnds`が
        # 一致した場合は無ラベルの`ctx.connectorEndPath()`もそのnaryEnds
        # ノードを拾ってしまい、`len(ends) == 2`が誤って真になりうる
        # （flowUsageのofMult/typeMultで発見した衝突と同型。2026-08-29、
        # add_interfaceusage_nary_connect_form対応中に連鎖的に発見）。
        nary_ends = ctx.naryEnds
        if nary_ends:
            connector_part = None
            ends_field = [self.visit(e) for e in nary_ends]
        else:
            ends = ctx.connectorEndPath()
            connector_part = (
                self._binary_part("binary_connector_part", ends[0], ends[1], span_ctx=ctx)
                if len(ends) == 2 else None
            )
            ends_field = None
        name_ctx = ctx.simpleName()
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(t) for t in ctx.extraTypeRefs
        ]
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget)
        return {
            "type": "allocation_usage",
            "name": _simple_name_text(name_ctx) if name_ctx is not None else None,
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "redefines": redefines,
            "connector_part": connector_part,
            **({"ends": ends_field} if ends_field is not None else {}),
            "isAbstract": ctx.isAbstract is not None,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitMessageUsage(self, ctx: SysMLMinParser.MessageUsageContext) -> Dict:
        # `abstract message messages: Message[0..*] nonunique :> transfers,
        # actions { ... }`（Flows.sysml）という、`from`/`to`を伴わない
        # 裸の`message`usage形。
        redefines = self._redefine_list_namespace(ctx.postKind, ctx.postTarget)
        # `message heatExchange : Interfaces::HeatFlow of Interfaces::Heat
        # from ...;`（The-SysMLv2-Book-DroneSystemModel-Example.sysml）の
        # ように、先頭の`':' typeRef`型節と`'of' ...`ペイロード型節を
        # 併用できる（従来排他的代替だった。2026-09、参照実装比較レポート
        # で発見）。`': F, G'`のようにtypeRef側がカンマ区切り複数型を
        # 取ることもある。
        payload_type = _namespace_path_text(ctx.payloadType) if ctx.payloadType is not None else None
        if ctx.typeRef is not None:
            type_names = [_namespace_path_text(ctx.typeRef)] + [
                _namespace_path_text(t) for t in ctx.extraTypeRefs
            ]
            type_name = type_names[0]
        elif payload_type is not None:
            # `message publish_message of Publish[1];`（17b-Sequence-Modeling.sysml）
            # のように、先頭型節が無く`of`ペイロード型節のみの場合は、
            # 既存の後方互換のためtype_nameにpayload型を反映する
            # （2026-08-28、参照実装比較レポートP2-1で発見）。
            type_names = [payload_type]
            type_name = payload_type
        # `message :>> publish_message: Transfers::MessageTransfer { ... }`
        # （ServerSequenceRealization-2.sysml）のように、redefine節の
        # postTargetの直後に修飾名の型節が続くこともある（2026-08-31、
        # add_messageusage_redefine_qualified_type_clause対応中に発見）。
        elif ctx.postTypeRef is not None:
            type_names = [_namespace_path_text(ctx.postTypeRef)]
            type_name = type_names[0]
        else:
            type_names = []
            type_name = None
        # `message Statement1 of applicableLaw : ApplicableLaw from ...;`
        # のように、`of`節が「名前:型」のnamed payload形を取ることがある。
        # `messageName`という専用ラベルでこの規則自身の名前を読む
        # （`payloadName`と同じ規則へのラベル無し位置参照は、規則自身の
        # 名前が省略された場合に`payloadName`側を誤って拾ってしまう。
        # flowUsageの`flowName`/`ofName`と同型の衝突。2026-08-29、
        # 730件ベースライン154件エラー要因分析で発見）。
        return {
            "type": "message_usage",
            "name": _optional_simple_name_text(ctx.messageName),
            "type_name": type_name,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # `message heatExchange : Interfaces::HeatFlow of
            # Interfaces::Heat from ...;`のように、先頭型節と`of`ペイロード
            # 型節が両方現れる場合のみ、ペイロード型を`payload_type`として
            # 別途持たせる（`of`単独時は既存通り`type_name`がpayload型を
            # 兼ねるため、このキー自体を省略する）。
            **({"payload_type": payload_type} if payload_type is not None and ctx.typeRef is not None else {}),
            **({"payload_name": _simple_name_text(ctx.payloadName)} if ctx.payloadName is not None else {}),
            # `message : F from b to c;`（`:` の型節）。type_name が message 自身の型（`of E` だけなら運ぶものの型）
            **({"messageTyped": True} if ctx.typeRef is not None or ctx.postTypeRef is not None else {}),
            "multiplicity": self._multiplicity_dict(ctx.postMult),
            "isAbstract": ctx.isAbstract is not None,
            "redefines": redefines,
            # `then message agreementParent1 of agreement : Agreement from
            # ...;`（family.sysml）のように、直前のmessageに続く
            # succession-then接頭辞を取ることがある（2026-08-29、
            # add_messageflow_named_payload_of_clause対応中に連鎖的に
            # 発見。他の多くの規則と同じ`isThen`パターン）。
            **({"isThen": True} if ctx.isThen is not None else {}),
            # `message submitCheckout of CheckoutRequest from
            # storefront.submitSent to apiGateway.submitReceived;`
            # （WebShopArchitecture.sysml）のように、`of Type`と`from...to`が
            # 同時に現れることがある（2026-08-29、235件パース失敗の要因分析
            # で発見）。
            "from_end": _namespace_path_text(ctx.fromEnd) if ctx.fromEnd is not None else None,
            "to_end": _namespace_path_text(ctx.toEnd) if ctx.toEnd is not None else None,
            **_colon_source("from_end", ctx.fromEnd),
            **_colon_source("to_end", ctx.toEnd),
            **_end_line("from_end", ctx.fromEnd),
            **_end_line("to_end", ctx.toEnd),
            # `message :>> setSpeedMessage = driver_a.driverBehavior.
            # sendSetSpeed.sentMessage;`（Interaction Realization-1.sysml）
            # のように、redefine節の後に`= value`値代入を持つことがある
            # （attributeUsage/portUsage/connectionEndMemberと同型。
            # 2026-08-29、add_messageusage_redefine_equals_value対応中に
            # 発見）。
            **({"value": self.visit(ctx.value)} if ctx.value is not None else {}),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitActivityDef(self, ctx: SysMLMinParser.ActivityDefContext) -> Dict:
        params = [self.visit(el) for el in _members(ctx, "actionBodyElement")]
        return {
            "type": "activity_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "params": params,
            "children": [],
        }

    # --- フェーズ2続き: 式 ---------------------------------------------------------
    #
    # linter.py はcalculation_def/constraint_def/assert_constraint_usageの
    # 式の中身までは検証しない（name/inheritance/type_nameしか読まない）ため、
    # ここで定義する形は「新パーサーが構文的に式を受理できる」ことだけが目的で、
    # linter.pyとの契約は無い。

    def visitPowerExpr(self, ctx: SysMLMinParser.PowerExprContext) -> Dict:
        # `^`べき乗演算子（例: `s^-1`、`Triangle::length^2`）。
        return self._binary_expr(ctx)

    def visitMulDivExpr(self, ctx: SysMLMinParser.MulDivExprContext) -> Dict:
        return self._binary_expr(ctx)

    def visitAddSubExpr(self, ctx: SysMLMinParser.AddSubExprContext) -> Dict:
        return self._binary_expr(ctx)

    def visitQuantityLiteralExpr(self, ctx: SysMLMinParser.QuantityLiteralExprContext) -> Dict:
        # `0 [m]`・`273.15 [K]`・`229835/900 [K]`のように、数値リテラル
        # （または算術式）に単位を角括弧で付与するquantity literal記法。
        # `num#(1) [mRef.mRefs#(1)]`のように、単位節が`#()`インデックス
        # アクセスを伴う式のこともあるため単位節の型は`expression`。
        # `unit`ラベルの有無に関わらず`ctx.expression()`は両方（本体・単位）を
        # 含むリストを返すため、先頭（本体）を明示的に選ぶ。
        return {
            "type": "quantity_literal",
            "value": self.visit(ctx.expression(0)),
            "unit": self.visit(ctx.unit),
            "children": [],
        }

    def visitRelationalExpr(self, ctx: SysMLMinParser.RelationalExprContext) -> Dict:
        return self._binary_expr(ctx)

    def visitClassificationExpr(self, ctx: SysMLMinParser.ClassificationExprContext) -> Dict:
        # KerMLの分類判定式（`expr istype Type`/`expr hastype Type`）。
        # asCastExpr/metaExprと同型。
        return {
            "type": "classification_expr",
            "op": ctx.op.text,
            "base": self.visit(ctx.expression()),
            "type_name": _namespace_path_text(ctx.typeRef),
            "children": [],
        }

    def visitEqualityExpr(self, ctx: SysMLMinParser.EqualityExprContext) -> Dict:
        return self._binary_expr(ctx)

    def visitLogicalAndExpr(self, ctx: SysMLMinParser.LogicalAndExprContext) -> Dict:
        # `and`/`or`論理演算子。
        return self._binary_expr(ctx)

    def visitLogicalXorExpr(self, ctx: SysMLMinParser.LogicalXorExprContext) -> Dict:
        return self._binary_expr(ctx)

    def visitLogicalOrExpr(self, ctx: SysMLMinParser.LogicalOrExprContext) -> Dict:
        return self._binary_expr(ctx)

    def visitImpliesExpr(self, ctx: SysMLMinParser.ImpliesExprContext) -> Dict:
        # `implies`論理演算子。
        return self._binary_expr(ctx)

    def visitConditionalExpr(self, ctx: SysMLMinParser.ConditionalExprContext) -> Dict:
        # `if cond ? then else elseExpr`。elseExprが`expression`を再帰参照
        # するため、else-if連鎖
        # （elseExprに別のconditionalExprが入れ子になる形）は自動的に
        # 表現できる。
        return {
            "type": "conditional_expr",
            "condition": self.visit(ctx.cond),
            "then": self.visit(ctx.thenExpr),
            "else": self.visit(ctx.elseExpr),
            "children": [],
        }

    def _binary_expr(self, ctx) -> Dict:
        left, right = ctx.expression(0), ctx.expression(1)
        return {
            "type": "binary_expr",
            "op": ctx.op.text,
            "left": self.visit(left),
            "right": self.visit(right),
        }

    def _unary(self, ctx, op: str) -> Dict:
        operand = ctx.expression()
        return {"type": "unary_expr", "op": op, "operand": self.visit(operand),
                **_misuse(isinstance(operand, _UNARY_CONTEXTS),
                          f"単項演算子を続けて書けない（`{op}({operand.getText()})` のように括弧を付ける）")}

    def visitUnaryMinusExpr(self, ctx: SysMLMinParser.UnaryMinusExprContext) -> Dict:
        return self._unary(ctx, "-")

    def visitUnaryPlusExpr(self, ctx: SysMLMinParser.UnaryPlusExprContext) -> Dict:
        return self._unary(ctx, "+")

    def visitNotExpr(self, ctx: SysMLMinParser.NotExprContext) -> Dict:
        return self._unary(ctx, "not")

    def visitBitwiseNotExpr(self, ctx: SysMLMinParser.BitwiseNotExprContext) -> Dict:
        # `filter ~(as A).z;`・`x = ~3;`（MetadataUsage_Invalid.sysml）
        # というKerMLのビット否定/補数単項演算子（2026-09、参照実装比較
        # レポートで発見）。
        return self._unary(ctx, "~")

    def visitParenExpr(self, ctx: SysMLMinParser.ParenExprContext) -> Dict:
        # 括弧はグルーピングのみの意味なので、内側の式をそのまま返す。
        return self.visit(ctx.expression())

    def visitRangeExpr(self, ctx: SysMLMinParser.RangeExprContext) -> Dict:
        # `(1..size(seq))`という範囲式（KerMLのRangeExpression、
        # `multiplicityBracket`の`..`とは別）。
        return {
            "type": "range_expr",
            "lower": self.visit(ctx.lower),
            "upper": self.visit(ctx.upper),
            "children": [],
        }

    def visitBareRangeExpr(self, ctx: SysMLMinParser.BareRangeExprContext) -> Dict:
        # `for i in 1..powerProfile->size()-1 { ... }`のように、括弧無しの
        # 裸の範囲式もある。`rangeExpr`と同型（2026-08-29、連鎖的に発見）。
        return {
            "type": "range_expr",
            "lower": self.visit(ctx.lower),
            "upper": self.visit(ctx.upper),
            "children": [],
        }

    def visitSequenceExpr(self, ctx: SysMLMinParser.SequenceExprContext) -> Dict:
        # `(a, b, c)`という括弧+カンマ区切りの列挙式（例:
        # `:>> quantityPowerFactors = (lengthPF, massPF, durationPF);`。
        # 公式コーパスで11ファイルが使用）。
        return {
            "type": "sequence",
            "elements": [self.visit(e) for e in ctx.expression()],
            "children": [],
        }

    def visitEmptySequenceExpr(self, ctx: SysMLMinParser.EmptySequenceExprContext) -> Dict:
        # 空の列挙式`()`。
        return {"type": "sequence", "elements": [], "children": []}

    def visitIndexExpr(self, ctx: SysMLMinParser.IndexExprContext) -> Dict:
        # KerMLのインデックスアクセス式`base#(index)`（例: `mRefs#(1)`、
        # `mRef.mRefs#(1)`。公式コーパスで6ファイル・99件使用）。
        base_ctx, index_ctx = ctx.expression()
        return {
            "type": "index_access",
            "base": self.visit(base_ctx),
            "index": self.visit(index_ctx),
            "children": [],
        }

    def visitMetadataAccessExpr(self, ctx: SysMLMinParser.MetadataAccessExprContext) -> Dict:
        # `owner.metadata`（KerML の MetadataAccessExpression。2026-11-05）
        return {"type": "metadata_access", "base": self.visit(ctx.expression()), "children": []}

    def visitNullCoalesceExpr(self, ctx: SysMLMinParser.NullCoalesceExprContext) -> Dict:
        # `a ?? b`（2026-11-05）
        return self._binary_expr(ctx)

    def visitImplicitClassificationExpr(self, ctx: SysMLMinParser.ImplicitClassificationExprContext) -> Dict:
        # `istype T`（左辺の無い分類判定。filter・expose の条件。2026-11-05）
        return {"type": "classification_expr", "op": ctx.op.text, "base": None,
                "type_name": _namespace_path_text(ctx.typeRef), "children": []}

    def visitMemberAccessExpr(self, ctx: SysMLMinParser.MemberAccessExprContext) -> Dict:
        # 任意の式に対する後置`.member`アクセス（例: `(that as Action).this`、
        # `(edges#(i).vertices#(2) as Item).matingOccurrences`）。裸の名前
        # 参照（`a.b.c`）はqualifiedNameが貪欲に消費するためnameRefExprが
        # 担い、本規則はそれ以外の式（cast結果・関数呼び出し結果等）にのみ
        # 実際に使われる。
        return {
            "type": "member_access",
            "base": self.visit(ctx.expression()),
            "member": _simple_name_text(ctx.member),
            "children": [],
        }

    def visitAsCastExpr(self, ctx: SysMLMinParser.AsCastExprContext) -> Dict:
        # KerMLの型キャスト式（`expr as Type`。例: `that as Occurrence`、
        # `causes as SysML::Usage`）。
        return {
            "type": "as_cast",
            "base": self.visit(ctx.expression()),
            "type_name": _namespace_path_text(ctx.typeRef),
            "children": [],
        }

    def visitImplicitSubjectAsCastExpr(self, ctx: SysMLMinParser.ImplicitSubjectAsCastExprContext) -> Dict:
        # `(as Safety).isMandatory`（Filtering Example-1.sysml）のように、
        # `asCastExpr`の左辺（暗黙の対象）を省略した短縮形。`as_cast`と同型
        # だが`base`はNone（2026-08-29、連鎖的に発見）。
        return {
            "type": "as_cast",
            "base": None,
            "type_name": _namespace_path_text(ctx.typeRef),
            "children": [],
        }

    def visitMetaExpr(self, ctx: SysMLMinParser.MetaExprContext) -> Dict:
        # KerMLの`meta`式（`expr meta Type`。例: `multicausations meta
        # SysML::Usage`）。`asCastExpr`と同型。
        return {
            "type": "meta_expr",
            "base": self.visit(ctx.expression()),
            "type_name": _namespace_path_text(ctx.typeRef),
            "children": [],
        }

    def visitFunctionCallExpr(self, ctx: SysMLMinParser.FunctionCallExprContext) -> Dict:
        # `size(x)`、`getDifference(a, b)`のような関数呼び出し式（引数0個以上）。
        # 呼び出し先は`::`修飾名（`NumericalFunctions::isZero(x.num)`）も
        # 取りうる。`tradeStudyObjective(selectedAlternative = a)`のように
        # 名前付き引数も取れるよう`newArgument`（`new_instance`と同じ位置
        # 引数/名前付き引数の判別ロジック）を使う。そのため各引数要素は
        # 生の式ではなく`{"type": "positional_argument"/"named_argument", ...}`
        # でラップされる（`new_instance`と同型）。
        return {
            "type": "function_call",
            "name": _namespace_path_text(ctx.namespacePath()),
            "arguments": [self.visit(a) for a in ctx.newArgument()],
            "children": [],
        }

    def visitArrowCallExpr(self, ctx: SysMLMinParser.ArrowCallExprContext) -> Dict:
        # `->`演算子の丸括弧呼び出し形（例:
        # `derivedRequirements->excludes(originalRequirement)`、
        # `seq->excludingAt(position)`）。`ctx.expression()`は先頭がreceiver、
        # 残りが引数（indexExprと同様、2箇所以上での出現のためlistで返る）。
        exprs = ctx.expression()
        receiver_ctx, arg_ctxs = exprs[0], exprs[1:]
        return {
            "type": "arrow_call",
            "receiver": self.visit(receiver_ctx),
            # `->ControlFunctions::collect(...)`のように、演算子名が'::'
            # 修飾されることがある（従来simpleName単一セグメントのみ
            # だった。2026-09、参照実装比較レポートで発見）。
            "name": _namespace_path_text(ctx.opName),
            "arguments": [self.visit(e) for e in arg_ctxs or ctx.namedArgument()],
            "children": [],
        }

    def visitArrowReferenceExpr(self, ctx: SysMLMinParser.ArrowReferenceExprContext) -> Dict:
        # `nums->reduce '+'`・`nums->reduce P::f`。関数の名前を括弧無しで渡す形
        return {
            "type": "arrow_call",
            "receiver": self.visit(ctx.expression()),
            "name": _namespace_path_text(ctx.opName),
            "arguments": [],
            "function": _namespace_path_text(ctx.functionName()),
            "children": [],
        }

    def visitArrowLambdaExpr(self, ctx: SysMLMinParser.ArrowLambdaExprContext) -> Dict:
        # `->forAll { in x : T; expr }`のような波括弧ラムダ式風本体を持つ
        # 反復系collection operation。パラメータ宣言（`lambdaParam`）は
        # 省略可能（`->minimize { doc ... expr }`
        # のように無い場合もある）。doc comment（bareDocComment）は構文サポート
        # のみが目的のため出力には含めない。
        body_ctx = ctx.arrowLambdaBody()
        param = _lambda_param(body_ctx.lambdaParam())
        # `(1..numberOfBolts)->forAll { in i : Natural; private attribute
        # lbcf = ...; private attribute trs : Type { ... }; lbcf.transformation
        # == trs }`のように、最終結果式の前に複数のローカル宣言
        # （attributeUsage/featureUsage）を並べることがある（2026-08-29、
        # 730件ベースライン154件エラー要因分析で発見）。
        return {
            "type": "arrow_lambda",
            "receiver": self.visit(ctx.expression()),
            # `->ControlFunctions::collect {...}`のように、演算子名が'::'
            # 修飾されることがある（従来simpleName単一セグメントのみ
            # だった。2026-09、参照実装比較レポートで発見）。
            "name": _namespace_path_text(ctx.opName),
            "param": param,
            "body": self.visit(body_ctx.expression()),
            "children": [self.visit(el) for el in _members(body_ctx, "partBodyElement")],
        }

    def visitBodyExpr(self, ctx: SysMLMinParser.BodyExprContext) -> Dict:
        # `{1}`・`{in x; x}`・`{}`（式の本体そのものを値にする。公式文法の BodyExpression）
        body_ctx = ctx.arrowLambdaBody()
        return {
            "type": "body_expr",
            "param": _lambda_param(body_ctx.lambdaParam()) if body_ctx is not None else None,
            "body": self.visit(body_ctx.expression()) if body_ctx is not None else None,
            "children": [self.visit(el) for el in _members(body_ctx, "partBodyElement")] if body_ctx is not None else [],
        }

    def visitSelectFilterExpr(self, ctx: SysMLMinParser.SelectFilterExprContext) -> Dict:
        # `subcomponents.totalMass.?{in p:>ISQ::mass; p >= minMass}`
        # （MassRollup.sysml、MassRollup2.sysml）というOCL的selectフィルタ
        # 式。arrowLambdaExprと同型のbody（arrowLambdaBody）を共有する。
        body_ctx = ctx.arrowLambdaBody()
        param = _lambda_param(body_ctx.lambdaParam())
        return {
            "type": "select_filter",
            "receiver": self.visit(ctx.expression()),
            "param": param,
            "body": self.visit(body_ctx.expression()),
            "children": [self.visit(el) for el in _members(body_ctx, "partBodyElement")],
        }

    def visitDotBraceSelectExpr(self, ctx: SysMLMinParser.DotBraceSelectExprContext) -> Dict:
        # `(vehicle_1, vehicle_1a).{in ref v:Vehicle; v.cylinders == 4}`
        # （PathExpressions.sysml）のように、'?'を伴わず'.'の直後に'{'を
        # 直接続けるselectフィルタ式。selectFilterExprと同型のbody
        # （arrowLambdaBody）を共有する（2026-09、参照実装比較レポートで
        # 発見）。
        body_ctx = ctx.arrowLambdaBody()
        # `.?{...}`（受け手の要素を選ぶ）と違い、結果は本体の値なので印を付ける（2026-12-26）
        param = _lambda_param(body_ctx.lambdaParam())
        return _with_extra({
            "type": "select_filter",
            "receiver": self.visit(ctx.expression()),
            "param": param,
            "body": self.visit(body_ctx.expression()),
            "children": [self.visit(el) for el in _members(body_ctx, "partBodyElement")],
        }, {"collect": True})

    def visitNewExpr(self, ctx: SysMLMinParser.NewExprContext) -> Dict:
        # `new TypeName(name = expr, ...)`というKerMLのインスタンス生成式。
        # `new Time::Clock()`（Local Clock Example.sysml）のように、型参照は
        # `::`修飾名を取ることもある（2026-08-29、
        # add_newexpr_namespacepath_type対応中に発見）。
        return {
            "type": "new_instance",
            "name": _namespace_path_text(ctx.newType),
            "arguments": [self.visit(a) for a in ctx.newArgument()],
            "children": [],
        }

    def visitNewArgument(self, ctx: SysMLMinParser.NewArgumentContext) -> Dict:
        # `new SamplePair(x, calculation(x))`のように、名前無しの位置引数
        # （bare expression）も受理する。
        name_ctx = ctx.simpleName()
        if name_ctx is None:
            return {
                "type": "positional_argument",
                "value": self.visit(ctx.expression()),
                "children": [],
            }
        return {
            "type": "named_argument",
            "name": _simple_name_text(name_ctx),
            "value": self.visit(ctx.expression()),
            "children": [],
        }

    def visitNamedArgument(self, ctx: SysMLMinParser.NamedArgumentContext) -> Dict:
        # `xs->f(b = 1)` の `b = 1`
        return {
            "type": "named_argument",
            "name": _simple_name_text(ctx.simpleName()),
            "value": self.visit(ctx.expression()),
            "children": [],
        }

    def visitAllSelectionExpr(self, ctx: SysMLMinParser.AllSelectionExprContext) -> Dict:
        # `all engineChoice`というKerMLのコレクション選択式（指定した分類子
        # の全インスタンスを選択、2026-08-29、
        # add_expression_all_selection対応中に発見）。
        return {"type": "all_selection", "type_name": _namespace_path_text(ctx.target)}

    def visitNameRefExpr(self, ctx: SysMLMinParser.NameRefExprContext) -> Dict:
        return {"type": "name_ref", "reference": _qualified_name_text(ctx.dottedName())}

    def visitNamespacePathRefExpr(self, ctx: SysMLMinParser.NamespacePathRefExprContext) -> Dict:
        # `::`修飾名（`MeasurementUnit::unitPowerFactors`）による式。
        # nameRefExprと同形状のASTを返す（reference文字列は`::`区切りの
        # まま保持）。
        # `segments`は各セグメントの直前区切りを保持する（accessible
        # feature path制約の判定用、2026-08-28、発見。`_namespace_path_text`
        # は区切り文字を常に`::`へ正規化するため、素の`reference`文字列
        # だけでは元が`.`だったか`::`だったか区別できない）。
        return {
            "type": "name_ref",
            "reference": _namespace_path_text(ctx.namespacePath()),
            "segments": _namespace_path_segments(ctx.namespacePath()),
        }

    def visitMetadataRefExpr(self, ctx: SysMLMinParser.MetadataRefExprContext) -> Dict:
        # `filter @SysML::PartUsage or @SysML::PartDefinition;`（Views.sysml）
        # の`@Type`メタデータ参照式。
        return {"type": "metadata_ref", "reference": _namespace_path_text(ctx.typeRef)}

    def visitLiteralExpr(self, ctx: SysMLMinParser.LiteralExprContext) -> Dict:
        return self.visit(ctx.literal())

    def visitLiteral(self, ctx: SysMLMinParser.LiteralContext) -> Dict:
        if ctx.INT_LITERAL() is not None:
            # `1E-24`は仮数部に小数点が無くてもINT_LITERALとして字句解析
            # される（指数部は両トークンで任意扱い）が、負の指数を伴う場合は
            # 整数値ではなく実数値になるため、指数記号の有無でPythonの
            # int()/float()を使い分ける。
            text = ctx.INT_LITERAL().getText()
            if "e" in text or "E" in text:
                return {"type": "literal", "literal_type": "real", "value": float(text)}
            return {"type": "literal", "literal_type": "int", "value": int(text)}
        if ctx.REAL_LITERAL() is not None:
            return {"type": "literal", "literal_type": "real", "value": float(ctx.REAL_LITERAL().getText())}
        if ctx.STRING_LITERAL() is not None:
            raw = ctx.STRING_LITERAL().getText()
            return {"type": "literal", "literal_type": "string", "value": raw[1:-1]}
        # 'true' / 'false'
        return {"type": "literal", "literal_type": "boolean", "value": ctx.getText() == "true"}

    # --- フェーズ2続き: calculation def / constraint def / assert constraint usage --

    def visitCalculationDef(self, ctx: SysMLMinParser.CalculationDefContext) -> Dict:
        # `private calc def ...`のようにvisibilityIndicatorを持ちうる。
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _calc_elements(ctx)]
        return {
            "type": "calculation_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "children": children,
        }

    def visitConstraintDef(self, ctx: SysMLMinParser.ConstraintDefContext) -> Dict:
        # `private abstract constraint def ...`のようにvisibilityIndicatorを
        # 持ちうる。
        visibility_ctx = ctx.visibilityIndicator()
        children = [self.visit(el) for el in _calc_elements(ctx)]
        return {
            "type": "constraint_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "children": children,
        }

    def visitCalcBodyElement(self, ctx: SysMLMinParser.CalcBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitResultExpressionMember(self, ctx: SysMLMinParser.ResultExpressionMemberContext) -> Dict:
        # 文法は末尾の`;`を受理するが、公式文法の ResultExpressionMember は`;`で
        # 終わらない（参照実装は`extraneous input ';' expecting '}'`）。リンターが
        # 報告できるよう、`;`があったことを残す（2026-09-24）。既存の
        # exact-equality辞書テストを壊さないよう、無い場合はキー自体を省略する。
        terminated = any(child.getText() == ";" for child in ctx.getChildren())
        return {
            "type": "result_expression_member",
            "expression": self.visit(ctx.expression()),
            **({"terminated": True} if terminated else {}),
        }

    def visitAssertConstraintUsage(self, ctx: SysMLMinParser.AssertConstraintUsageContext) -> Dict:
        # `assert constraint c;`のようなbare形は
        # {"type":"constraint_stmt","children":[{"type":"assert_constraint_usage",...}]}
        # という入れ子で返す。simpleNameが省略された形（`assert constraint
        # { expr }`）・bodyが単一の真偽式のみの形（`resultExpr`）にも対応する。
        # 名前付きconstraint defを型として参照する形（`assert constraint 名前 :
        # 型参照 { in param = value; ... }`）ではtypeRefがあれば`type_name`へ
        # 反映する（`_check_assert_constraint_usage`が既存の存在チェックに
        # そのまま使う）。`private assert constraint ...`のように、
        # visibilityIndicatorを持つ形にも対応する（calculationDef/
        # constraintDefと同じ`visibility`フィールド）。
        is_negated = any(child.getText() == "not" for child in ctx.getChildren())
        # `resultExpr`代替の前には`documentationStmt*`が付きうるため、
        # `calcBodyElement`だけでなくそちらも`children`へ含める。
        children = [self.visit(el) for el in _calc_elements(ctx)] + [
            self.visit(el) for el in ctx.documentationStmt()
        ]
        result_expression = self.visit(ctx.resultExpr) if ctx.resultExpr is not None else None
        visibility_ctx = ctx.visibilityIndicator()
        # `require constraint c1 :>> c;`（RequirementTest.sysml）のような
        # redefine節（2026-08-28、730件回帰チェックで発見）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget)
        # `#goal requirement { assume #goal constraint ...; }`のような
        # `#Type`プレフィックス注釈（2026-08-28、730件回帰チェックで発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `assert constraint two_types : AConstraint, ABlock;`のように型節が
        # カンマ区切りの複数型を取ることがある（2026-08-28、730件パース
        # 失敗の要因分析で発見）。
        assert_type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(p) for p in ctx.extraTypeRefs
        ]
        inner = {
            "type": "assert_constraint_usage",
            "kind": ctx.assertKind.text,
            "is_negated": is_negated,
            "name": _namespace_path_text(ctx.ref) if ctx.ref is not None else _optional_simple_name_text(ctx.simpleName()),
            **_colon_source("name", ctx.ref),
            "type_name": assert_type_names[0] if assert_type_names else "",
            **({"type_names": assert_type_names} if len(assert_type_names) > 1 else {}),
            "result_expression": result_expression,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "redefines": redefines,
            "prefixMetadata": prefix_metadata,
            "children": children,
        }
        if not any(child.getText() == "constraint" for child in ctx.getChildren()):
            inner["referenceForm"] = True  # `assert c;` は既存の constraint への参照
            inner.update(_misuse(ctx.value is not None or ctx.defaultValue is not None,
                                 "`assert c` に値は書けない（値を持つ宣言は `assert constraint c = v;`）"))
        inner = _move_extra(inner)
        self._register(ctx, inner)
        return {"type": "constraint_stmt", "children": [inner]}

    # --- フェーズ2続き: case / analysis case / verification case / use case ---------
    # --- view / viewpoint / rendering / metadata (8.2.2.22-27) ---------------------
    #
    # 17構文すべてが `{"type": <node_type>, "name": str,
    # "inheritance": {...} | None, "children": [...]}` という同一の形
    # （part_defと同型）で、linter.pyの対応するチェック関数
    # （_check_case_def等、linter.py:1923-2101）もいずれもnameしか読まない
    # ため、共通ヘルパーでまとめて処理する（inheritanceは_check_
    # subclassification_part等の汎用チェック(linter.py:2302)向け）。

    @staticmethod
    def _result_ctx(ctx) -> list:
        """本体の最後に書いた結果の式（`case def C { x > 1 }`）。書ける規則（case・use case）だけが持つ。"""
        method = getattr(ctx, "caseBody", None) or getattr(ctx, "useCaseBody", None)
        body = method() if method is not None else None
        result = body.resultExpressionMember() if body is not None else None
        return [result] if result is not None else []

    def _result_member(self, ctx) -> list:
        return [self.visit(result) for result in self._result_ctx(ctx)]

    def _named_simple_node(self, node_type: str, ctx) -> Dict:
        # `metadata def <cause> ...`/`view def <gv> ...`のようにShortName
        # 注釈を取りうる規則(metadataDef/viewDef)と取らない規則(この共通
        # ヘルパーを使う残り15規則)が混在するため、`getattr`で安全に読む
        # （無い規則はctx.shortName属性自体が無い）。
        short_name_token = getattr(ctx, "shortName", None)
        # `#Security #Classified metadata Classified { ... }`のような
        # `#Type`プレフィックス注釈は、このヘルパーを共有する規則の一部
        # （今のところmetadataUsageKeywordのみ）にしか無いため、shortNameと
        # 同じくgetattrで安全に読む。
        prefix_annotation_method = getattr(ctx, "prefixMetadataAnnotation", None)
        prefix_metadata = (
            [_namespace_path_text(a.namespacePath()) for a in prefix_annotation_method()]
            if prefix_annotation_method is not None
            else []
        )
        # `individual analysis def FuelEconomyAnalysis_1 :> FuelEconomyAnalysis;`
        # （AnalysisIndividualExample.sysml）のように、`individual`先頭
        # 修飾子を持つ規則（今のところanalysisCaseDefのみ）と持たない規則が
        # 混在するため、shortName/prefixMetadataと同じくgetattrで安全に読む。
        # 既存のexact-equality辞書テストを壊さないよう、無い場合はキー
        # 自体を省略する（isThen/isLoopと同じ方針）。
        is_individual_attr = getattr(ctx, "isIndividual", None)
        # `analysis def MassAnalysisCase { ... vehicle.mass }`（10a-Analysis.
        # sysml）・`verification def VerificationCase { ...
        # VerificationCases::PassIf(v.m == 0) }`（VerificationTest.sysml）の
        # ように、analysisCaseDef/verificationCaseDefのみ本体末尾に裸の
        # 戻り値式（resultExpressionMember）を持ちうるため、body要素種別が
        # calcBodyElement（今のところこの2規則のみ）と、他13規則の
        # partBodyElementとで異なる。hasattrで判別する（2026-08-29、730件
        # ベースライン154件エラー要因分析で発見）。
        # 規則によって本体の要素種別が異なる（calc/analysis/verificationは
        # calcBodyElement、use caseは制御フローを持てるためactionBodyElement、
        # 残りはpartBodyElement）。2026-09-04、useCaseDefをactionBodyElementへ
        # 変更した際にこの分岐を追加した。
        if hasattr(ctx, "calcBody"):
            body_ctxs = _calc_elements(ctx)
        elif hasattr(ctx, "useCaseBody"):
            body_ctxs = _members(ctx, "actionBodyElement")
        elif hasattr(ctx, "caseBody"):
            body_ctxs = _members(ctx, "caseBodyElement")
        elif hasattr(ctx, "metadataBody"):
            body_ctxs = _members(ctx, "metadataBodyElement")
        else:
            body_ctxs = _members(ctx, "partBodyElement")
        # `metadata engineSelectionRationale : Rationale about engine4cyl
        # { ... }`（RationaleMetadataExample.sysml）のように、`: Type`型節・
        # `about <ref1>[, <ref2>...]`節を持つ規則（今のところ
        # metadataUsageKeywordのみ）と持たない規則が混在するため、
        # isIndividualと同じくgetattrで安全に読む。
        type_ref_attr = getattr(ctx, "typeRef", None)
        about_targets = getattr(ctx, "aboutTargets", None) or []
        return {
            "type": node_type,
            "name": _optional_simple_name_text(ctx.simpleName()),
            "shortName": short_name_token.text if short_name_token is not None else None,
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "prefixMetadata": prefix_metadata,
            **({"isIndividual": True} if is_individual_attr is not None else {}),
            **({"type_name": _namespace_path_text(type_ref_attr)} if type_ref_attr is not None else {}),
            **({"about": [_namespace_path_text(t) for t in about_targets]} if about_targets else {}),
            "children": [self.visit(el) for el in body_ctxs] + self._result_member(ctx),
        }

    def visitCaseDef(self, ctx: SysMLMinParser.CaseDefContext) -> Dict:
        return self._named_simple_node("case_def", ctx)

    def visitCaseUsage(self, ctx: SysMLMinParser.CaseUsageContext) -> Dict:
        # 公式コーパスでは`ref case ...`/`case :>> name ...`のように
        # partUsage/featureUsageと同型のredefinition機能一式が必要なため、
        # `_named_simple_node`（inheritanceClause前提）ではなく
        # `_usage_keyword_node`（redefine節前提）を使う。`_def`側は
        # inheritanceClause前提のままでよい。
        return self._usage_keyword_node("case_usage", ctx, _members(ctx, "caseBodyElement") + self._result_ctx(ctx))

    def visitCaseBodyElement(self, ctx: SysMLMinParser.CaseBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitAnalysisCaseDef(self, ctx: SysMLMinParser.AnalysisCaseDefContext) -> Dict:
        return self._named_simple_node("analysis_case_def", ctx)

    def visitAnalysisCaseUsage(self, ctx: SysMLMinParser.AnalysisCaseUsageContext) -> Dict:
        # `analysis analysisCase : AnalysisCase { ... vehicle.mass }`のように
        # 本体末尾に裸の戻り値式（resultExpressionMember）を持ちうるため、
        # body要素種別はcalcBodyElement（2026-08-29、730件ベースライン
        # 154件エラー要因分析で発見）。
        return self._usage_keyword_node("analysis_case_usage", ctx, _calc_elements(ctx))

    def visitVerificationCaseDef(self, ctx: SysMLMinParser.VerificationCaseDefContext) -> Dict:
        return self._named_simple_node("verification_case_def", ctx)

    def visitVerificationCaseUsage(self, ctx: SysMLMinParser.VerificationCaseUsageContext) -> Dict:
        # analysisCaseUsageと同じ理由でbody要素種別はcalcBodyElement
        # （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
        return self._usage_keyword_node("verification_case_usage", ctx, _calc_elements(ctx))

    def visitUseCaseDef(self, ctx: SysMLMinParser.UseCaseDefContext) -> Dict:
        return self._named_simple_node("use_case_def", ctx)

    def visitUseCaseUsage(self, ctx: SysMLMinParser.UseCaseUsageContext) -> Dict:
        return self._usage_keyword_node("use_case_usage", ctx, _members(ctx, "actionBodyElement") + self._result_ctx(ctx))

    def visitIncludeUseCaseUsage(self, ctx: SysMLMinParser.IncludeUseCaseUsageContext) -> Dict:
        # `then include use case detectThreat : DetectThreat { ... }`
        # （UseCasesHull.sysml）のように、`then`前置・型節・多重度・
        # redefine節・bodyを持ちうる（useCaseUsageと同型。2026-08-29、
        # 235件パース失敗の要因分析で発見）。
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(t) for t in ctx.extraTypeRefs
        ]
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        return {
            "type": "include_use_case_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "redefines": redefines,
            "inheritance": None,
            "children": [self.visit(el) for el in _members(ctx, "actionBodyElement")] + self._result_member(ctx),
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def visitViewDef(self, ctx: SysMLMinParser.ViewDefContext) -> Dict:
        return self._named_simple_node("view_def", ctx)

    def visitViewUsage(self, ctx: SysMLMinParser.ViewUsageContext) -> Dict:
        # `ref view :>> self : View;`等、他のusageキーワード規則と同型の
        # redefinition機能一式を持つ。
        return self._usage_keyword_node("view_usage", ctx, _members(ctx, "partBodyElement"))

    def visitViewpointDef(self, ctx: SysMLMinParser.ViewpointDefContext) -> Dict:
        return self._named_simple_node("viewpoint_def", ctx)

    def visitViewpointUsage(self, ctx: SysMLMinParser.ViewpointUsageContext) -> Dict:
        return self._usage_keyword_node("viewpoint_usage", ctx, _members(ctx, "partBodyElement"))

    def visitRenderingDef(self, ctx: SysMLMinParser.RenderingDefContext) -> Dict:
        return self._named_simple_node("rendering_def", ctx)

    def visitRenderingUsage(self, ctx: SysMLMinParser.RenderingUsageContext) -> Dict:
        # `rendering :>> subrenderings[0..*] = columnView.viewRendering;`
        # （Views.sysml）のように、redefine対象へ`=`で直接式を代入する形も
        # ある。requirementUsageと同じインライン`= expression`値代入を持つ。
        node = self._usage_keyword_node("rendering_usage", ctx, _members(ctx, "partBodyElement"))
        node["value"] = self.visit(ctx.value) if ctx.value is not None else None
        return node

    def visitRenderStmt(self, ctx: SysMLMinParser.RenderStmtContext) -> Dict:
        # `render rendering r1: R[0..1];`・`render r;`・`render
        # asElementTable { ... }`（ViewTest.sysml他）。`rendering`キーワードは
        # 新規rendering usageのインライン宣言か、既存/ライブラリ組み込み
        # renderingへの単純な参照かを区別するフラグとして残す。
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "render_stmt",
            # `render rendering :>> asTable;` のように名前が無いことがある（2026-11-05、3 つ目の held-out）
            "name": _namespace_path_text(ctx.ref) if ctx.ref is not None else _optional_simple_name_text(ctx.simpleName()),
            **_colon_source("name", ctx.ref),
            "isRendering": ctx.isRendering is not None,
            "type_name": type_name,
            **type_names,
            "multiplicity": self._multiplicity_dict(ctx.preMult),
            **({"redefines": redefines} if redefines else {}),
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitMetadataDef(self, ctx: SysMLMinParser.MetadataDefContext) -> Dict:
        return self._named_simple_node("metadata_def", ctx)

    def visitMetadataUsageKeyword(self, ctx: SysMLMinParser.MetadataUsageKeywordContext) -> Dict:
        return self._named_simple_node("metadata_usage", ctx)

    def visitMetadataUsageShorthand(self, ctx: SysMLMinParser.MetadataUsageShorthandContext) -> Dict:
        # `@Classified { ... }`/`@Security;`という`metadata`キーワード省略形。
        # `@Rationale about X::y { ... }`のようにabout節も持ちうる
        # （2026-09-04、レポートv2 §v2-6 G3）。キーワード形（_named_simple_node）
        # と同じく、空のときはキー自体を省略して既存の完全一致テストを壊さない。
        about_targets = ctx.aboutTargets or []
        return {
            "type": "metadata_usage",
            "name": _namespace_path_text(ctx.typeRef),
            "shortName": None,
            "inheritance": None,
            "isAbstract": False,
            **({"about": [_namespace_path_text(t) for t in about_targets]} if about_targets else {}),
            # `@tag1 : TwoColumnTag { }` の宣言名（2026-11-05、3 つ目の held-out）
            **({"declaredName": _simple_name_text(ctx.declaredName)} if ctx.declaredName is not None else {}),
            "children": [self.visit(el) for el in _members(ctx, "metadataBodyElement")],
        }

    # --- フェーズ2続き: comment / documentation / textual representation (8.2.2.4) --
    #
    # `_check_comment_stmt`/`_check_documentation_stmt`/`_check_textual_representation_stmt`
    # （linter.py。同名メソッドが2箇所あり後方の定義が有効）が読む
    # `identification`/`body`/`language` に合わせる。
    #
    # requirementBodyElement内のdocMember（`doc` DOC_COMMENT、名前無し）とは別の
    # 規則。docMemberは意図的にidentification無しのままにしてある。

    def _doc_comment_body_text(self, token) -> str:
        raw = token.getText()
        return raw[2:-2].strip()

    def _identification(self, simple_name_ctx):
        if simple_name_ctx is None:
            return None
        return {"type": "identification", "name": _simple_name_text(simple_name_ctx)}

    def visitCommentStmt(self, ctx: SysMLMinParser.CommentStmtContext) -> Dict:
        return {
            "type": "comment",
            "identification": self._identification(ctx.simpleName()),
            # `comment about C /* ... */`のようなコメント対象の明示
            # （2026-08-28、参照実装比較レポートP1-5で発見）。`comment about
            # Person, Container /* ... */`（dfa-coverage-advanced.sysml）の
            # ように、カンマ区切りの複数対象を取ることもある
            # （metadataUsageの`about`節と同型のリスト化。2026-08-31、
            # add_commentstmt_multitarget_about対応中に発見）。
            **({"about": [_namespace_path_text(a) for a in ctx.about]} if ctx.about else {}),
            "locale": ctx.locale.text[1:-1] if ctx.locale is not None else None,
            "body": self._doc_comment_body_text(ctx.DOC_COMMENT()),
            "children": [],
        }

    def visitDocumentationStmt(self, ctx: SysMLMinParser.DocumentationStmtContext) -> Dict:
        return {
            "type": "documentation",
            "identification": self._identification(ctx.simpleName()),
            # `doc locale "en_US" /* ... */`のようなロケール注釈
            # （2026-08-28、参照実装比較レポートP1-5で発見）。
            "locale": ctx.locale.text[1:-1] if ctx.locale is not None else None,
            "body": self._doc_comment_body_text(ctx.DOC_COMMENT()),
            "children": [],
            # `doc <B> /* */` の短い名前（`comment C about A::B` で参照される）
            **({"shortName": ctx.docShortName.text} if ctx.docShortName is not None else {}),
        }

    def visitBareDocComment(self, ctx: SysMLMinParser.BareDocCommentContext) -> Dict:
        # `doc`/`comment`キーワードを伴わない裸の`/* ... */`。
        # documentationStmtの名前無し形と同じAST形状で出力する
        # （_check_documentation_stmtはidentification=Noneを許容する）。
        return {
            "type": "documentation",
            "identification": None,
            "locale": ctx.locale.text[1:-1] if ctx.locale is not None else None,
            "body": self._doc_comment_body_text(ctx.DOC_COMMENT()),
            "children": [],
        }

    def visitAliasStmt(self, ctx: SysMLMinParser.AliasStmtContext) -> Dict:
        # KerMLの`alias`文（別名宣言）。`alias name for target;`のname/target
        # 双方ともQUOTED_NAME形式（記号を含む名前）を取りうるため、両方
        # simpleNameで受ける。`;`終端に加え、bodyを持つ形（`alias X for Y
        # { doc /* ... */ }`）も許容する。`public alias X for Y;`
        # （Package Example.sysml）のようにvisibilityIndicatorも持ちうる
        # （2026-08-29、235件パース失敗の要因分析で発見）。
        visibility_ctx = ctx.visibilityIndicator()
        return {
            "type": "alias",
            "name": _simple_name_text(ctx.simpleName()),
            "target": _namespace_path_text(ctx.target),
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    def visitTextualRepresentationStmt(self, ctx: SysMLMinParser.TextualRepresentationStmtContext) -> Dict:
        language_raw = ctx.language.text
        return {
            "type": "textual_representation",
            "identification": self._identification(ctx.simpleName()),
            "language": language_raw[1:-1],
            # `language "OCL" locale "en_US" /* ... */`のようなロケール注釈
            # （2026-08-28、参照実装比較レポートP1-5で発見）。
            "locale": ctx.locale.text[1:-1] if ctx.locale is not None else None,
            "body": self._doc_comment_body_text(ctx.DOC_COMMENT()),
            "children": [],
        }

    # --- フェーズ2続き: multiplicity (8.2.2.6.6) ------------------------------------
    #
    # `_check_rules`（linter.py:301）は `node["multiplicity"]` があれば
    # `_check_multiplicity` を呼ぶ。3種類ある対応形式のうち、最も単純な
    # レガシーsize辞書形式（{"size": {"min":..., "max":...}}）を使う
    # （owned_multiplicity等の深い入れ子は未対応）。

    def _multiplicity_bound_value(self, ctx):
        # `[nCauses]`のような、数値リテラルではなく同一body内のattributeを
        # 指す識別子（記号的多重度）の場合はテキストのまま返す。
        if ctx is None:
            return None
        text = ctx.getText()
        if text == "*":
            return "*"
        try:
            return int(text)
        except ValueError:
            return text  # 名前（`[n]`・`[P::n]`）か、自然数でないリテラル（`[1.5]`・`["a"]`）

    def _multiplicity_dict(self, spec_ctx):
        """MultiplicitySpecContext(bracket + 任意のordered/nonunique修飾子)から
        `node["multiplicity"]` の値を組み立てる。

        `ordered`/`nonunique`はpart_instance等の"multiplicity"型dictへ直接
        （8.2.2.6.6準拠の"multiplicity_part"という別の深い入れ子ではなく）
        is_ordered/is_uniqueとして埋め込む。ただし`_check_multiplicity`は
        is_ordered/is_uniqueを一切読まないため、装飾的なフィールドとして
        レガシーsize辞書に追加するだけになっている。
        """
        if spec_ctx is None:
            return None
        bracket_ctx = spec_ctx.multiplicityBracket()
        if bracket_ctx is None:
            # `nonunique`/`ordered`が`[...]`を伴わない裸の形（2026-08-28、
            # 730件回帰チェックで発見）。上下限の情報が無いのでsizeはNone。
            size = None
        elif bracket_ctx.bound is not None:
            value = self._multiplicity_bound_value(bracket_ctx.bound)
            size = {"min": value, "max": value}
        else:
            size = {
                "min": self._multiplicity_bound_value(bracket_ctx.lower),
                "max": self._multiplicity_bound_value(bracket_ctx.upper),
            }

        modifiers_ctx = spec_ctx.multiplicityModifiers()
        is_ordered = modifiers_ctx is not None and modifiers_ctx.ordered is not None
        is_unique = modifiers_ctx is None or modifiers_ctx.nonunique is None
        null = isinstance(size, dict) and "null" in (size["min"], size["max"])
        multiplicity = {"size": size, "is_ordered": is_ordered, "is_unique": is_unique}
        return _with_extra(multiplicity, {"line": spec_ctx.start.line, **_misuse(null, "多重度に null は書けない")}
                           if null else {})

    def visitImportStmt(self, ctx: SysMLMinParser.ImportStmtContext) -> Dict:
        # `**`べき乗演算子の追加（2026-08-29）により`::**`は単一の`**`
        # トークンとしてレキシングされうるため、`*`単体だけでなく`**`も
        # ワイルドカードとして検出する。
        child_texts = [child.getText() for child in ctx.getChildren()]
        is_wildcard = any(text in ("*", "**") for text in child_texts)
        # `::**`（再帰import）は`::*`と違い、定義のメンバーまで持ち込む。リンターは
        # 標準ライブラリの`::*`なら中身を索引で列挙できるが、`::**`は列挙できない
        # ので区別が要る（2026-09-24）。`**`トークンと`'*' '*'`の2通りでレキシング
        # されうる。
        is_recursive = "**" in child_texts or any(
            a == "*" and b == "*" for a, b in zip(child_texts, child_texts[1:])
        )
        visibility_ctx = ctx.visibilityIndicator()
        # `import vehicle::**[@Safety and ...];`のように、ワイルドカード
        # 直後にブラケット付きインラインフィルタ式が続くこともある
        # （2026-08-29、連鎖的に発見）。既存のexact-equality辞書テストを
        # 壊さないよう、無い場合はキー自体を省略する。
        filter_expr = self.visit(ctx.filterExpr) if ctx.filterExpr is not None else None
        return {
            "type": "import",
            "name": _namespace_path_text(ctx.namespacePath()),
            "wildcard": is_wildcard,
            "visibility": visibility_ctx.getText() if visibility_ctx is not None else None,
            **({"filter": filter_expr} if filter_expr is not None else {}),
            # `public import all P2::*;`のように、`private import`による
            # 可視性制限を上書きする`all`修飾子を伴うことがある（2026-08-29、
            # 730件ベースライン154件エラー要因分析で発見）。既存の
            # exact-equality辞書テストを壊さないよう、無い場合はキー自体を
            # 省略する。
            **({"isAll": True} if ctx.isAll is not None else {}),
            # 既存のexact-equality辞書テストを壊さないよう、再帰でなければ省略する
            **({"recursive": True} if is_recursive else {}),
            # `private import ScalarValues::Integer { doc /* ... */ }`の
            # ように、`;`終端だけでなくdocコメントのみのbody形も持ちうる
            # （2026-08-29、730件ベースライン154件エラー要因分析で発見）。
            "children": [self.visit(el) for el in ctx.documentationStmt()]
            + [self.visit(el) for el in ctx.bareDocComment()],
        }

    # --- dependency / event occurrence usage / exhibit state usage / portion usage --

    def visitDependencyStmt(self, ctx: SysMLMinParser.DependencyStmtContext) -> Dict:
        # {"type":"special_stmt","children":[{"type":"dependency",...}]}という
        # 入れ子で返す。identification（名前部分）は無視する。
        clients = [_namespace_path_text(q) for q in ctx.clients.namespacePath()]
        suppliers = [_namespace_path_text(q) for q in ctx.suppliers.namespacePath()]
        # `#refinement dependency X to Y;`のような#Typeプレフィックス注釈
        # （2026-08-28、参照実装比較レポートP0-4で発見）。
        prefix_metadata = [
            _namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()
        ]
        # `dependency DependsOnBaseArchitecture from DSRE to DSBA
        # { doc /* ... */ }`（The-SysMLv2-Book-DroneSystemModel-Example.sysml）
        # のように、`;`終端の代わりに`{ partBodyElement* }`本体を持つ
        # ことがある（2026-09、参照実装比較レポートで発見）。
        dependency_node = {
            "type": "dependency",
            "clients": clients,
            "suppliers": suppliers,
            # 元の書き方（`.` で書いた端は feature の連鎖。名前空間としては確かめない）。既存の完全一致の
            # テストを壊さないよう、`.` で書いた端があるときだけキーを足す
            **{f"{key}_source": texts for key, texts in (
                ("clients", [q.getText() for q in ctx.clients.namespacePath()]),
                ("suppliers", [q.getText() for q in ctx.suppliers.namespacePath()])) if any("." in t for t in texts)},
            "prefixMetadata": prefix_metadata,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }
        self._register(ctx, dependency_node)
        return {"type": "special_stmt", "children": [dependency_node]}

    def visitEventOccurrenceUsageStmt(self, ctx: SysMLMinParser.EventOccurrenceUsageStmtContext) -> Dict:
        direction_ctx = ctx.direction()
        # `event publish_source_event = publish_message.start;`
        # （ServerSequenceModelOutside.sysml）のように、`occurrence`
        # キーワードを省略した裸形、`event occurrence :>>
        # subscribe_target_event = subscribe_message.done;`という
        # redefine節+`=`値代入を持つ形も受理する（2026-08-29、235件パース
        # 失敗の要因分析で発見）。
        # `event driver::setSpeedSent;`（Interaction Realization-2.sysml）
        # のように、名前スロットが'::'区切りを取ることがある（従来
        # `qualifiedName`（'.'区切りのみ）だった。型節と衝突しないよう
        # `name`/`typeRef`という専用ラベルを使う。2026-09、参照実装比較
        # レポートで発見）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget)
        # `occurrence`キーワードの無い`event X;`は、公式文法（SysML.xtext の
        # EventOccurrenceUsage）では X という名前の宣言ではなく、既存の occurrence
        # X への参照（OwnedReferenceSubsetting）。`event occurrence x;`が宣言。
        # リンターが区別できるよう印を残す（2026-09-24）。既存の exact-equality
        # 辞書テストを壊さないよう、宣言形ではキー自体を省略する。
        return {
            "type": "event_occurrence_usage",
            **({"shortName": ctx.shortName.text} if ctx.shortName is not None else {}),
            "name": _namespace_path_text(ctx.name) if ctx.name is not None else _optional_simple_name_text(ctx.simpleName()),
            **_colon_source("name", ctx.name),
            "direction": direction_ctx.getText() if direction_ctx is not None else None,
            "type_name": _namespace_path_text(ctx.typeRef) if ctx.typeRef is not None else None,
            "defaultValue": self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None,
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            **({"type_names": [_namespace_path_text(t) for t in [ctx.typeRef, *ctx.extraTypeRefs]]}
               if ctx.extraTypeRefs else {}),
            "redefines": redefines,
            "ownedReferenceSubsetting": None,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
            **({"isThen": True} if ctx.isThen is not None else {}),
            **({"isReference": True} if ctx.isOccurrence is None else {}),
        }

    def visitExhibitStateUsageStmt(self, ctx: SysMLMinParser.ExhibitStateUsageStmtContext) -> Dict:
        # `exhibit vehicleStates { ... }`（State Exhibition Example.sysml）
        # のように、`state`キーワードを省略した裸形（`ref`ラベル）もある
        # （2026-08-29、235件パース失敗の要因分析で発見）。`state`付き代替
        # には無い`ref`の有無で代替を判別する。
        if ctx.ref is not None:
            type_name, type_names, redefines = self._tail_types(ctx)
            return {
                "type": "exhibit_state_usage",
                "name": _namespace_path_text(ctx.ref),
                **_colon_source("name", ctx.ref),
                "type_name": type_name,
                **type_names,
                # `state` の無い形。name は既存の state への参照
                "referenceForm": True,
                "redefines": redefines,
                "isParallel": ctx.isParallel is not None,
                "children": [self.visit(el) for el in _members(ctx, "stateBodyElement")],
            }
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(t) for t in ctx.extraTypeRefs
        ]
        return {
            "type": "exhibit_state_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            # `exhibit state 'vehicle states': 'Vehicle States';`のような型節
            # （2026-08-28、参照実装比較レポートP1-2で発見）。
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # `exhibit state vehicleStates redefines vehicleStates;`のような
            # redefine節。`state`付きの形にも付きうる（2026-09-04、比較レポート
            # v2 §v2-4 E1。postKind/postTargetのラベルは両代替で共有される）。
            "redefines": self._redefine_list_namespace(ctx.preKind, ctx.preTarget)
            + self._redefine_list_namespace(ctx.postKind, ctx.postTarget),
            # `exhibit state vehicleStates parallel { ... }`のような直交
            # (orthogonal)状態修飾子・本体（2026-08-28、state parallel
            # 修飾子の調査で発見）。
            "isParallel": ctx.isParallel is not None,
            "children": [self.visit(el) for el in _members(ctx, "stateBodyElement")],
        }

    def visitPortionUsageStmt(self, ctx: SysMLMinParser.PortionUsageStmtContext) -> Dict:
        if ctx.portionConnector() is not None:
            # `snapshot connection c connect a to b;`。中の宣言に portionKind を足す（_fill_declaration）
            inner = ctx.portionConnector().getChild(0)
            node = self.visit(inner)
            if any(getattr(inner, label, None) is not None for label in (*_MODIFIERS, "variability")) \
                    or getattr(inner, "visibilityIndicator", lambda: None)() is not None:
                node.setdefault("misuse", "修飾子は `snapshot`・`timeslice` の前に書く")
                node = _move_extra(node)
            return node
        # `snapshot leftFrontWheel_t0 : Wheel_1 :>> leftFrontWheel;`
        # （Individuals and Roles-1.sysml）のように、型節・多重度の後にも
        # redefine節を持ちうる（従来型節の前(preKind)にしか無かった。
        # 2026-09、参照実装比較レポートで発見）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        return {
            "type": "portion_usage",
            "kind": ctx.kind.text,
            # `timeslice item X[*] : Type { ... }`のような、`snapshot`/
            # `timeslice`直後のusage種別キーワード（2026-08-28、730件パース
            # 失敗の要因分析で発見）。
            "subKind": ctx.subKind.text if ctx.subKind is not None else "use case" if ctx.kindUse is not None else None,
            "name": _optional_simple_name_text(ctx.simpleName()),
            "isThen": ctx.isThen is not None,
            # `individual snapshot s : Ind;`・`individual timeslice t3 :>
            # ind;`（OccurrenceTest.sysml）のように、`individual`先頭修飾子も
            # 持ちうる（2026-08-29、730件ベースライン154件エラー要因分析で
            # 発見）。
            "isIndividual": ctx.isIndividual is not None,
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            # `timeslice asPresident : Person [0..*] { ... }`のように、型節の
            # 前(`preMult`)・後(`postMult`)のどちらか一方にのみ多重度が現れる
            # （両方同時に現れる実例は無い。2026-08-28、730件パース失敗の
            # 要因分析で発見）。
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            # `snapshot X :> Y { ... }`というredefine節、
            # `snapshot X :> Y : Type { ... }`という型節
            # （2026-08-28、730件回帰チェックで発見。P0-2対応時の見落とし）。
            "redefines": redefines,
            "type_name": _namespace_path_text(ctx.typeRef) if ctx.typeRef is not None else None,
            **({"type_names": [_namespace_path_text(t) for t in [ctx.typeRef, *ctx.extraTypeRefs]]}
               if ctx.extraTypeRefs else {}),
            "children": [self.visit(el) for el in _elements_and_result(ctx, "memberBodyElement")],
        }

    def visitFrameStatement(self, ctx: SysMLMinParser.FrameStatementContext) -> Dict:
        # `frame concern ProfitabilityConcern;`（BusinessCaseOpsCon.sysml）・
        # `frame 'Reduce the number of special parts';`
        # （DontPanic-SysMLv2-Batmobile.sysml）のように、requirement/
        # concern/viewpoint定義本体内でframed concern参照を宣言する
        # `frame`文（2026-08-29、235件パース失敗の要因分析で発見）。
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "frame_statement",
            "isConcern": ctx.isConcern is not None,
            # `frame StakeholderReqPkg::CommandValidation;`（修飾名で既存の concern を参照する。3 つ目の held-out）
            "name": _namespace_path_text(ctx.ref) if ctx.ref is not None else _optional_simple_name_text(ctx.simpleName()),
            **_colon_source("name", ctx.ref),
            "multiplicity": self._multiplicity_dict(ctx.preMult),
            "type_name": type_name,
            **type_names,
            # `frame WorkoutUsabilityNeed { ... }`（本体のある形）
            **({"children": [self.visit(el) for el in _members(ctx, "partBodyElement")]} if _members(ctx, "partBodyElement") else {}),
            # `frame p :>> A::b :> C::d;`（既存の完全一致のテストを壊さないよう、無ければキーを足さない）
            **({"redefines": redefines} if redefines else {}),
        }

    def visitBareIncludeStmt(self, ctx: SysMLMinParser.BareIncludeStmtContext) -> Dict:
        # `include uc2;`・`include system.uc1;`（UseCaseTest.sysml）・
        # `include 'add fuel'[0..*] { ... }`（Use Case Usage Example.sysml）
        # のように、`use case`キーワードを完全に省略した裸のinclude短縮形
        # （2026-08-29、235件パース失敗の要因分析で発見）。
        type_name, type_names, redefines = self._tail_types(ctx)
        return {
            "type": "include_use_case_usage",
            "name": _namespace_path_text(ctx.ref),
            "referenceForm": True,  # `include use case c;` は宣言、`include c;` は参照
            **_colon_source("name", ctx.ref),
            "type_name": type_name,
            **type_names,
            "multiplicity": self._multiplicity_dict(ctx.preMult),
            "redefines": redefines,
            "inheritance": None,
            "children": [self.visit(el) for el in _elements_and_result(ctx, "caseBodyElement")],
            **({"isThen": True} if ctx.isThen is not None else {}),
        }

    def visitOccurrenceDef(self, ctx: SysMLMinParser.OccurrenceDefContext) -> Dict:
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        return {
            "type": "occurrence_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            **({"shortName": ctx.shortName.text} if ctx.shortName is not None else {}),
            "isIndividual": ctx.isIndividual is not None,
            "isAbstract": ctx.isAbstract is not None,
            "inheritance": self._inheritance_dict(ctx),
            "children": children,
        }

    def visitOccurrenceUsage(self, ctx: SysMLMinParser.OccurrenceUsageContext) -> Dict:
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        direction_ctx = ctx.direction()
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget)
        # `occurrence twoTypes: PartDef, Real;`のように型節がカンマ区切りの
        # 複数型を取ることがある（2026-08-28、730件パース失敗の要因分析で
        # 発見）。
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(p) for p in ctx.extraTypeRefs
        ]
        return {
            "type": "occurrence_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "isPortion": False,
            "portionKind": None,
            # `individual occurrence ind : Ind, Occ { ... }`（OccurrenceTest.sysml）
            # のように、`individual`先頭修飾子も持ちうる（occurrenceDefと
            # 同じ設計。2026-08-29、730件ベースライン154件エラー要因分析で
            # 発見）。
            "isIndividual": ctx.isIndividual is not None,
            "isAbstract": ctx.isAbstract is not None,
            "isConstant": ctx.isConstant is not None,
            "isRef": ctx.isRef is not None,
            "direction": direction_ctx.getText() if direction_ctx is not None else None,
            "redefines": redefines,
            "value": self.visit(ctx.value) if ctx.value is not None else None,
            "defaultValue": self.visit(ctx.defaultValue) if ctx.defaultValue is not None else None,
            "multiplicity": self._multiplicity_dict(ctx.preMult if ctx.preMult is not None else ctx.postMult),
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            # `#cause occurrence 'battery depleted' { ... }`（14c-Language
            # Extensions.sysml）のような`#Type`前置メタデータ注釈
            # （2026-08-29、add_occurrenceusage_itemdef_prefix_metadata
            # 対応中に発見）。
            **(
                {"prefixMetadata": [_namespace_path_text(a.namespacePath()) for a in ctx.prefixMetadataAnnotation()]}
                if ctx.prefixMetadataAnnotation()
                else {}
            ),
            "children": children,
        }

    def visitIndividualDef(self, ctx: SysMLMinParser.IndividualDefContext) -> Dict:
        # `[]`（EmptyMultiplicityMember）は省略されることがある（`individual
        # def IO1;`、IndividualTest.sysml。2026-08-28、参照実装比較レポート
        # P0-3で発見）。省略時は"multiplicity": Noneとする。
        #
        # 2026-09-07: 省略を「空の多重度が必要」というLintIssueとして報告して
        # いた`_check_individual_definition`は削除した。参照実装は
        # `individual def X[];`も`individual def X[1];`も構文エラーにするので、
        # 多重度が無いのが唯一の合法な状態である（つまりこの文法はむしろ
        # 参照実装より緩い。`emptyMult`を受理するのは公式コーパス互換のため）。
        children = [self.visit(el) for el in _members(ctx, "partBodyElement")]
        multiplicity = {"size": None, "is_ordered": False, "is_unique": True} if ctx.emptyMult is not None else None
        return {
            **_misuse(bool(ctx.prefixMetadataAnnotation()) and not ctx.postAnnotations,
                      "注釈は `individual` の後ろに書く（`individual #M def D;`）"),
            "type": "individual_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "multiplicity": multiplicity,
            "isAbstract": ctx.isAbstract is not None,
            "inheritance": self._inheritance_dict(ctx),
            "children": children,
        }

    def visitIndividualUsage(self, ctx: SysMLMinParser.IndividualUsageContext) -> Dict:
        # `individual two_types : A_1, B_1;`のように型節がカンマ区切りの
        # 複数型を取ることがある。`individual reference :
        # 'Temporal-Spatial Reference_ID1' { ... }`のように型節が
        # QUOTED_NAMEを取ることと本体`{}`を持つことの両方にも対応する
        # （従来は`;`終端のみ、型はIDのみだった。2026-08-28、730件パース
        # 失敗の要因分析で発見）。
        type_names = ([_namespace_path_text(ctx.typeRef)] if ctx.typeRef is not None else []) + [
            _namespace_path_text(t) for t in ctx.extraTypeRefs
        ]
        # `individual testSystem : TestSystem :> massVerificationSystem
        # { ... }`・`ref individual :>> vehicleUnderTest : TestVehicle1
        # :> vehicle1_c2 { ... }`のように、`ref`修飾子・名前省略・
        # redefine節（pre/post両方）一式を持ちうる（2026-08-29、730件
        # ベースライン154件エラー要因分析で発見）。
        redefines = self._redefine_list_namespace(ctx.preKind, ctx.preTarget) + self._redefine_list_namespace(
            ctx.postKind, ctx.postTarget
        )
        return {
            "type": "individual_usage",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "type_name": type_names[0] if type_names else None,
            **({"type_names": type_names} if len(type_names) > 1 else {}),
            "isAbstract": ctx.isAbstract is not None,
            "isRef": ctx.isRef is not None,
            "redefines": redefines,
            "children": [self.visit(el) for el in _members(ctx, "partBodyElement")],
        }

    # --- interaction / sequence diagram notation --------------------------------

    def visitInteractionDef(self, ctx: SysMLMinParser.InteractionDefContext) -> Dict:
        # actionDef同様、param型の子だけをparamsへ、それ以外はchildrenへ分離する。
        params, children = self._split_params(ctx.interactionBodyElement())
        return {
            "type": "interaction_def",
            "name": _optional_simple_name_text(ctx.simpleName()),
            "inheritance": self._inheritance_dict(ctx),
            "isAbstract": ctx.isAbstract is not None,
            "params": params,
            "children": children,
        }

    def visitInteractionBodyElement(self, ctx: SysMLMinParser.InteractionBodyElementContext) -> Dict:
        return self.visit(ctx.getChild(0))

    def visitParticipantMember(self, ctx: SysMLMinParser.ParticipantMemberContext) -> Dict:
        return {
            "type": "participant",
            "name": _simple_name_text(ctx.simpleName()),
            "type_name": ctx.ID().getText(),
            "children": [],
        }

    def visitFragmentStmt(self, ctx: SysMLMinParser.FragmentStmtContext) -> Dict:
        name_ctx = ctx.simpleName()
        return {
            "type": "fragment",
            "kind": ctx.kind.text,
            "name": _simple_name_text(name_ctx) if name_ctx is not None else None,
            "operands": [self.visit(op) for op in ctx.operandBlock()],
        }

    def visitOperandBlock(self, ctx: SysMLMinParser.OperandBlockContext) -> Dict:
        is_else = any(child.getText() == "else" for child in ctx.getChildren())
        children = [self.visit(el) for el in ctx.interactionBodyElement()]
        return {
            "type": "operand",
            "guard": self.visit(ctx.guard) if ctx.guard is not None else None,
            "is_else": is_else,
            "children": children,
        }


def _reset_expected_tokens_cache() -> None:
    """ATN の状態ごとに覚えている「規則の中で次に来うるトークン」の集合を捨てる。

    Python の ANTLR 実行系（4.13.2）の `ATN.getExpectedTokens` は、この集合そのものを返し、
    エラー回復（`DefaultErrorStrategy.sync`）がそれをその場で広げる。集合はプロセス内の全パースで
    共有されるので、前の入力の構文エラーで、後の入力の構文エラーのメッセージ（expecting {...}）が
    変わっていた（MCP のフォルダの lint や、動き続ける MCP サーバー・viewer）。捨てて、新しい
    プロセスと同じ状態から始める（C-M1）。予測の DFA は結果に影響しないので残す。

    いつ捨てるかは `_parse_to_tree` が決める（構文エラーのあったパースの後だけ）。
    """
    for state in SysMLMinParser.atn.states:
        state.nextTokenWithinRule = None


# 前のパースが「次に来うるトークン」の集合を書き換えたかもしれないなら True。
# 集合を広げるのはエラー回復だけで、エラー回復をしたパースは必ず構文エラーを報告する。
# コーパスで確かめた（2026-12-12）: 正常な 5,833 件を 1 つのプロセスで続けてパースしても、
# 覚えている集合はすべて新しく計算したものと同じだった。構文エラーの 359 件では 33 件が書き換えた。
# 集合は正常な入力のパースでも毎回使うので、毎回捨てると、動き続けるプロセスで正常な入力の
# パースが中央値で約 5 割遅くなった（PYTHON_ISSUES の C-M1）。
# 最初は True（読み込む前に誰が何をパースしたか分からない。捨てても結果は変わらない）。
_expected_tokens_dirty = True


def _parse_to_tree(text: str):
    """字句・構文解析のみを行い、(tree, errors) を返す共通処理。

    parse_sysml_antlr()とparse_sysml_with_semantic_model()の両方から使う。
    ここを共有することで、両者の構文解析結果（成功/エラー判定）が
    食い違うことがないようにする。
    """
    global _expected_tokens_dirty
    if _expected_tokens_dirty:
        _reset_expected_tokens_cache()
    # 途中で例外になったときも、次のパースで捨てるようにしておく
    _expected_tokens_dirty = True
    input_stream = InputStream(text)
    error_listener = _CollectingErrorListener()

    lexer = SysMLMinLexer(input_stream)
    lexer.removeErrorListeners()
    lexer.addErrorListener(error_listener)

    token_stream = CommonTokenStream(lexer)
    parser = SysMLMinParser(token_stream)
    parser.removeErrorListeners()
    parser.addErrorListener(error_listener)

    tree = parser.model()
    _expected_tokens_dirty = bool(error_listener.errors)
    return tree, error_listener.errors


def parse_sysml_antlr(text: str) -> Dict:
    """ANTLR4（SysMLMin.g4）でパースする。

    範囲外の構文はparse_sysml()と同じ{"type": "error", "message": "..."}形式で
    失敗を報告する。
    """
    tree, errors = _parse_to_tree(text)

    if errors:
        return {"type": "error", "message": "; ".join(errors)}

    return SysMLMinASTVisitor().visit(tree)


def _extract_source_range(ctx) -> Dict:
    """ParserRuleContextからsource_rangeを取り出す（拡張仕様書7章）。

    ctx.stopはANTLRのエラー回復パスでNoneのままルールが確定することが
    あるため、その場合はctx.startで代用する（構想書12-6 Graceful incompleteness）。
    """
    start = ctx.start
    stop = ctx.stop if ctx.stop is not None else start
    return {
        "start_line": start.line,
        "start_column": start.column,
        "end_line": stop.line,
        "end_column": stop.column,
        "start_offset": start.start,
        "end_offset": stop.stop,
    }


def _assign_semantic_ids(
    value,
    ctx_by_node_id: Dict[int, object],
    parent_id,
    sibling_counters: Dict,
    nodes: Dict[str, Dict],
    is_root: bool = False,
) -> None:
    """astを走査し、元のノードdictを一切書き換えずに、並行するnodesテーブルへ
    stable_id・source_range・parent_idを積む（拡張仕様書4,6.1章）。

    命名規則:
    - ルート（is_root=True）は "$root" 固定
    - name（真値）を持つノードは "parent_id::name"。同一親内に同名ノードが
      複数存在する場合（SysML上合法なオーバーロード等）は、発見順に
      "parent_id::name#2", "#3", ... を付与する（2026-09-03、P2-0でユーザー
      確認の上確定。拡張仕様書6.2章）
    - name を持たないノードは "parent_id/type#同種同親内での出現順インデックス"
      （出現順は同一入力に対しては決定的だが、兄弟ノードの増減で
      ずれうる既知の制約。拡張仕様書6.2章参照）

    "type"キーを持たないdict（multiplicityのsize等、ノードでなく単なる
    値の入れ子）はノードとして登録せず、現在のparent_id/sibling_countersを
    引き継いだまま透過的に子孫を探索する。
    """
    if isinstance(value, dict):
        if "type" in value:
            node_type = value["type"]
            name = value.get("name")
            if is_root:
                stable_id = "$root"
            elif name:
                base_id = f"{parent_id}::{name}"
                if base_id not in nodes:
                    stable_id = base_id
                else:
                    suffix = 2
                    while f"{base_id}#{suffix}" in nodes:
                        suffix += 1
                    stable_id = f"{base_id}#{suffix}"
            else:
                key = (parent_id, node_type)
                index = sibling_counters.get(key, 0)
                sibling_counters[key] = index + 1
                stable_id = f"{parent_id}/{node_type}#{index}"

            ctx = ctx_by_node_id.get(id(value))
            nodes[stable_id] = {
                "type": node_type,
                "name": name,
                "parent_id": None if is_root else parent_id,
                "source_range": _extract_source_range(ctx) if ctx is not None else None,
                "node": value,
            }

            child_counters: Dict = {}
            for child_value in value.values():
                _assign_semantic_ids(child_value, ctx_by_node_id, stable_id, child_counters, nodes)
        else:
            for child_value in value.values():
                _assign_semantic_ids(child_value, ctx_by_node_id, parent_id, sibling_counters, nodes)
    elif isinstance(value, list):
        for item in value:
            _assign_semantic_ids(item, ctx_by_node_id, parent_id, sibling_counters, nodes)


def parse_sysml_with_semantic_model(text: str):
    """parse_sysml_antlr()に加えて、並行するSemantic Model（4章）を返す。

    戻り値は (ast, semantic_model) のタプル。ast は parse_sysml_antlr(text) と
    完全に同一の内容・オブジェクトであり（拡張仕様書3,4章の後方互換制約）、
    既存の parse_sysml()/parse_sysml_antlr() 呼び出し元・既存テストには
    一切影響しない。semantic_model は
    {"nodes": {stable_id: {type, name, parent_id, source_range, node}}, "root_id": "$root"}
    の形。ast がパースエラー（{"type": "error", ...}）の場合は
    semantic_model は空（{"nodes": {}, "root_id": None}）を返す。
    """
    tree, errors = _parse_to_tree(text)

    if errors:
        return {"type": "error", "message": "; ".join(errors)}, {"nodes": {}, "root_id": None}

    visitor = SysMLMinASTVisitor()
    ast = visitor.visit(tree)

    nodes: Dict[str, Dict] = {}
    _assign_semantic_ids(ast, visitor._ctx_by_node_id, None, {}, nodes, is_root=True)

    return ast, {"nodes": nodes, "root_id": "$root"}


def parse_sysml_with_semantic_model_recovering(text: str):
    """parse_sysml_with_semantic_model() と同じだが、パースエラーがあっても読めた部分の AST を返す。

    戻り値は (ast, semantic_model, errors)。errors はパースエラーのメッセージ一覧
    （無ければ空）。ANTLR はエラー回復で木を作り続けるので、その木を Visitor に
    通す。回復後の木が Visitor の想定から外れて例外になったときは、ast を
    {"type": "error", ...}、semantic_model を空にして返す（読めなかったとみなす）。

    構文エラーが 1 つあるだけでファイル全体の lint が止まると、ほかの規則の指摘が
    すべて消える（Pilot は構文エラーの後も検証を続ける）。lint を止めないための入口で、
    既存の parse_sysml_with_semantic_model() の挙動は変えない（2026-10-15、Pilot との
    差分評価 eval/pilot_parity の段階 A）。
    """
    tree, errors = _parse_to_tree(text)
    error_ast = {"type": "error", "message": "; ".join(errors)}
    visitor = SysMLMinASTVisitor()
    visitor.recovering = bool(errors)
    try:
        ast = visitor.visit(tree)
        if not isinstance(ast, dict):
            raise TypeError(f"recovered tree produced {type(ast).__name__}")
        nodes: Dict[str, Dict] = {}
        _assign_semantic_ids(ast, visitor._ctx_by_node_id, None, {}, nodes, is_root=True)
    except Exception:  # noqa: BLE001 -- 回復後の木は形が崩れうる。読めなかったとみなす
        if not errors:
            raise
        return error_ast, {"nodes": {}, "root_id": None}, errors
    return ast, {"nodes": nodes, "root_id": "$root"}, errors
