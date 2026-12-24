# 生成の評価（F2）

自然言語の仕様から LLM に SysML v2 のモデルを書かせ、次を課題ごとに記録して表にする。

- Pilot 実装（`validate_sysml` にフォルダを渡したときと同じ）のエラーと警告
- 自作チェッカーの MCP の lint（同じフォルダのファイルも読む）のエラーと警告
- 仕様の網羅（課題ごとのチェック項目のうち、モデルにあるもの）
- 意味の誤りの数（下の 4 つ）
- トークンと時間

検証して直すループ（F3・F4）の効果を、この基準と比べて測る。

## 課題（`tasks/`）

30 題。1 題 1 ファイルで、「課題」（LLM に渡す文面）と「網羅のチェック」（JSON）を持つ。

| 区分 | 中規模（4 ファイル以上、5 項目） | 小規模（2 ファイル） |
|---|---|---|
| dev（規則やプロンプトを直すときに見てよい） | 11（AGV と、前の held-out の 10 題材） | 9 |
| held-out（直すときに見ない） | 5 | 5 |

- 中規模は AGV の課題（`sysml_models/eval/SPEC.md`）の形。前の 2 つ目・4 つ目の held-out の題材（`sysml_models/eval/heldout2`・`heldout4` の `SPECS.md`）は、すでに F1 で中身を見たので dev に入れた。held-out は F2 で新しく書いた題材だけ。
- 網羅のチェック: 名前の項目（`parts`・`external`・`attributes`・`ports`・`actions`・`states`・`calc`）は、正規表現（大文字小文字を区別しない）に合う名前の要素があるか。`counts` は要素の数（インタフェース定義、接続、フロー、perform、遷移、順序、要求、ID 付きの要求、制約付きの要求、satisfy、検証ケース）。計算の項目は、計算の定義・使用か、式で値を決める属性で満たす。
- 構文エラーのあるファイルも、自作チェッカーの ANTLR のエラー回復で読めた部分から数える（妥当性は Pilot の列で見る）。

## 意味の誤り（`measure.semantic_errors`）

前の評価（`sysml_models/eval/RESULT_sonnet.md` の R23〜R26）で、検証ツールでは見つからず、チェックリストが無いと残った誤り。AST から機械的に数える（検査は `sysml_v2_checker_advanced/design_checks.py`。MCP の `review_sysml_model` と同じ）。

| 列 | 数えるもの |
|---|---|
| 検証リテラル（verify_literal） | 検証ケースの判定の比較の片方がリテラル（`agv.mass <= 250 [kg]`）。要求の属性か要求の呼び出しで判定していない。検証ケース 1 つにつき 1 |
| 入力未接続（exhibit_unbound） | `exhibit state` の型の状態定義で、遷移のガードが使う入力（`in` の属性・項目と、値も既定値も無い属性）を exhibit で結んでいない。入力 1 つにつき 1 |
| 境界の迂回（boundary_bypass） | 接続（interface・connection・connect・flow）の端の深さが違い、深いほうが 3 段以上（`server.link` と `agv.controller.link`）。接続 1 つにつき 1 |
| 継承名（inherited_name） | `start`・`done`・`result`・`self`・`that` などの継承した名前を、属性・パラメータ・部品などの宣言に使った（`first start;` などの参照は数えない） |

前の評価の 9 回（`runs_sonnet` の A1〜C3）で、R23〜R25 の人の判定と数が合うことを確かめた（検証リテラルは × の 3 回だけ 1、入力未接続は × の B2・B3 だけ 1、境界の迂回は ○ の A2・C1〜C3 だけ 0）。継承名は R26 の一部（名前）だけを数える。

## 使い方

```
.venv\Scripts\python.exe -I eval\generation\run.py generate --run <名前> --model gpt-6-luna [--split dev] [--max-tokens 400000]
.venv\Scripts\python.exe -I eval\generation\run.py measure --run <名前>
.venv\Scripts\python.exe -I eval\generation\run.py table --run <名前>
```

- `generate` は OpenAI の Responses API で書かせる（`OPENAI_API_KEY`）。`--max-tokens`（全課題の入出力の合計）か `--price-in`・`--price-out`・`--max-usd` を超えたら、まだ始めていない課題を始めない。
- Claude で書かせるときは、`run.py prompt <課題>` の文面（同じもの）を `runs/<名前>/<課題>/prompt.txt` に置き、サブエージェントに「その 1 ファイルだけを読み、ツールを使わずに答え、`raw_response.txt` に書く」と頼む。そのあと `run.py split --run <名前>` でファイルに分ける。
- `measure` は Pilot（sysml-mcp-server の venv。`PILOT_PYTHON` で変えられる）を `pilot_validate.py` で動かし、自作チェッカーで数えて `measure.json` を書く。
- 置き場所: `runs/<名前>/<課題>/`（`prompt.txt`、`raw_response.txt`、`*.sysml`、`meta.json`、`pilot.json`、`measure.json`）と `runs/<名前>/SUMMARY.md`。

## Rust の MCP サーバーで測る

`measure --checker-mcp <コマンド>` は、チェッカーを stdio の MCP サーバー（`lint_sysml_file`）で動かす。Rust 版の
`sysml_v2_checker_mcp.exe` でも同じ評価が流せ、結果が Python と同じことを `compare` で確かめる。

```
.venv\Scripts\python.exe -I eval\generation\run.py measure --run <名前> --no-pilot --checker-mcp <sysml_v2_checker_mcp.exe> --out measure_rust.json
.venv\Scripts\python.exe -I eval\generation\run.py compare --run <名前> --b measure_rust.json
```

2026-12-22（F2 の Rust 側）: 2 つの基準の run の 60 フォルダ（206 ファイル）で、Rust の MCP サーバーの結果
（指摘の数・hint の数・エラーと警告の一覧、網羅、意味の誤り）は Python と全部同じだった。

## 要求の追跡を Pilot と比べる（F3）

`trace_compare.py` は、自作の要求の追跡（`sysml_v2_checker_advanced/requirement_trace.py`。MCP の
`trace_requirements_file`）を、Pilot の `trace_sysml` と同じフォルダで比べる。Pilot の側は `pilot_trace.py`
（Pilot の venv）。構文エラーのあるフォルダは分けて数える（Pilot は構文エラーの後ろを落とす）。

```
.venv\Scripts\python.exe -I eval\generation\trace_compare.py --run <名前かフォルダ> [--only <文字列>] [--out 結果.json]
```

## 書く → 検証 → 直すの流れで書かせる（F4）

`loop_client.py serve` でチェッカーの MCP サーバー（Pilot つき）を 127.0.0.1 に立て、書き手のサブエージェントには
`loop_client.py prompt <課題> <フォルダ>` の手順どおりに、`guide`・`lookup`・`review` のコマンドで進めさせる。
書き手は `.sysml` をフォルダに直接書く（`raw_response.txt` は無い）。往復の記録は `.sysml_review.json`。
測るのは同じ `measure`・`table`。2 つの run を同じ課題だけで比べるのは `versus`。

```
.venv\Scripts\python.exe -I eval\generation\loop_client.py serve
.venv\Scripts\python.exe -I eval\generation\run.py versus --run <基準の run> --b <流れの run>
```

## 結果

[RESULTS.md](RESULTS.md)。
