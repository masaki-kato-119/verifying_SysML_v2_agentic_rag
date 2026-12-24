# SysML v2 Checker MCP Server 使用方法

## 概要

SysML v2 Advanced CheckerをfastmcpでラップしたMCPサーバーです。OpenAI GPTなどのLLMから呼び出して、SysMLファイルの解析、構文チェック、AST生成を行うことができます。

## セットアップ

### 1. 依存関係のインストール

```bash
pip install fastmcp
```

### 2. MCP サーバー設定

`mcp_servers.json` に以下を追加：

```json
{
  "mcpServers": {
    "SysML v2 Checker": {
      "command": "python",
      "args": ["sysml_v2_checker_advanced/mcp_server.py"],
      "cwd": ".",
      "env": {}
    }
  }
}
```

### 3. 起動

```bash
python openai_call_mcp.py --servers-file mcp_servers.json
```

## 利用可能なツール

### 1. `parse_sysml_file`
SysMLファイルをパースしてASTを返します。

**パラメータ:**
- `file_path`: SysMLファイルのパス

**戻り値:**
- `success`: パース成功/失敗
- `error`: エラーメッセージ（失敗時）
- `ast`: 抽象構文木
- `file_path`: ファイルの絶対パス
- `file_size`: ファイルサイズ（バイト）

### 2. `parse_sysml_text`
SysMLテキストを直接パースしてASTを返します。

**パラメータ:**
- `sysml_text`: SysMLのテキスト内容

**戻り値:**
- `success`: パース成功/失敗
- `error`: エラーメッセージ（失敗時）
- `ast`: 抽象構文木
- `text_length`: テキスト長（文字数）

### 3. `lint_sysml_file`
SysMLファイルをリント（構文チェック）して問題を報告します。

**パラメータ:**
- `file_path`: SysMLファイルのパス

**戻り値:**
- `success`: リント成功/失敗（構文エラーがあっても、ツールが動けば true）
- `error`: エラーメッセージ（失敗時）
- `issues`: 検出された問題のリスト（各要素に行番号 `line`）
- `summary`: 問題の集計（total, errors, warnings, info, syntax_errors）
- `note`: 結果を読むときの注意

**構文エラーがあるとき（2026-11-05 から）:** 以前は `success: false` とパースエラーの文字列だけを返した。今は、
行ごとの構文エラー（`syntax_error: true`。rule は `parse`、または可視性の無い import など自作の文法は読めるが
参照実装では構文エラーになる書き方の `_check_official_syntax_constraints`）と、エラー回復で読めた部分の指摘を
返す。最初の構文エラーより後ろの行の指摘には `after_syntax_error: true` が付く。これは暫定の指摘で、構文エラーを
直すと変わることがある（参照実装とはエラー回復の仕方が違う）。**先に構文エラーを直す**のが使い方の基本。
SysML v2 に無い書き方（`calculation def`・`state machine def`・`let`・`literal`・`reference`・`transition t { from A; to B; }` など）や、予約語（`frame`・`decide`・`message`・`flow` など）を名前に使った構文エラーには、正しい書き方の案内 `hint` が付く（`syntax_hints.py`。案内の書き方は参照実装で構文エラーにならないことを確かめてある）。
参照実装との一致は、LLM の初稿では構文エラーより後ろでも 92〜96%、要素をまとめて落とす書き方では 53%
（`eval/pilot_parity/RESULTS.md` の「構文エラーのあと」）。

### 4. `lint_sysml_text`
SysMLテキストを直接リント（構文チェック）して問題を報告します。

**パラメータ:**
- `sysml_text`: SysMLのテキスト内容

**戻り値:**
- `success`: リント成功/失敗
- `error`: エラーメッセージ（失敗時）
- `issues`: 検出された問題のリスト
- `summary`: 問題の集計
- 構文エラーがあるときの返し方は `lint_sysml_file` と同じ

### 5. `get_ast_json`
SysMLファイルのASTをJSON形式で取得します（RAG用）。

**パラメータ:**
- `file_path`: SysMLファイルのパス
- `pretty`: JSON整形するかどうか（デフォルト: true）

**戻り値:**
- `success`: 成功/失敗
- `error`: エラーメッセージ（失敗時）
- `ast_json`: AST JSON文字列

### 6. `analyze_sysml_complete`
SysMLファイルの完全解析（パース + リント + AST JSON）を行います。

**パラメータ:**
- `file_path`: SysMLファイルのパス

**戻り値:**
- `success`: 成功/失敗
- `error`: エラーメッセージ（失敗時）
- `ast`: 抽象構文木
- `issues`: 検出された問題のリスト
- `summary`: 問題の集計
- `ast_json`: AST JSON文字列

### 7. `get_semantic_model_file`
SysMLファイルのSemantic Model（安定ID・元テキスト上の位置・参照エッジ）を取得します。

AST（パース木そのもの）とは別に、再解析に依存しない安定した要素ID
（`stable_id`）、元テキスト上の範囲（`source_range`）、および
specialization/feature_typing/connection/satisfy/verify等の参照関係
（`edges`）を提供します。詳細は `SysMLv2_SemanticModel_拡張仕様書.md`
（内部文書、非公開）を参照してください。

**パラメータ:**
- `file_path`: SysMLファイルのパス

**戻り値:**
- `success`: 成功/失敗
- `error`: エラーメッセージ（失敗時）
- `semantic_model`: `{"root_id", "nodes": {stable_id: {type, name, parent_id, source_range, children_ids}}, "edges": [{from_id, to_id, kind, resolved, resolution_status, reference_text}]}`
- `file_path`: ファイルの絶対パス
- `file_size`: ファイルサイズ（バイト）

### 8. `get_semantic_model_text`
SysMLテキストを直接指定してSemantic Modelを取得します（`get_semantic_model_file`のテキスト版）。

**パラメータ:**
- `sysml_text`: SysMLのテキスト内容

**戻り値:**
- `success`: 成功/失敗
- `error`: エラーメッセージ（失敗時）
- `semantic_model`: `get_semantic_model_file`と同じ形
- `text_length`: テキスト長（文字数）

### 9. `trace_requirements_file`
要求と、それを満たす要素（`satisfy`）・検証（`verify`）の対応表を返します。参照実装（Pilot）の MCP の
`trace_sysml` と同じ表を、このチェッカーのパーサーで作ります（構文エラーのあるファイルはエラー回復で読めた部分から）。

**パラメータ:**
- `file_path`: 要求を書いた .sysml ファイル（このファイルの要求と、このファイルが satisfy / verify しているほかのファイルの要求が行になる）。省略すると `directory` の全ファイル
- `directory`: モデルのフォルダ（satisfy・verify はフォルダ内の全ファイルから探す）。省略すると `file_path` のフォルダ、`""` ならそのファイルだけ

**戻り値:**
- `requirements`: `[{name, qname, shortName, kind（definition / usage）, definition, doc, file, line, satisfiedBy: [{text, file, line}], verifiedBy: [{text, file, line}]}]`。要求の使用への satisfy・verify は、その型の要求の定義の行にも付く
- `allocations`: 対象のファイルの allocation（`{text, file, line}`）
- `summary`: `{requirements, notSatisfied, notVerified}`
- `loaded`: 読んだファイル

`lint_sysml_file` も、この表から、満たす要素の無い要求・検証の無い要求を `info`（`_check_requirement_trace`）で、
検証ケースの判定が数を直接比べている（要求の属性を使っていない）ものを `warning`（`_check_verification_verdict_literal`）で返す。

### 10. `review_sysml_model`
モデルのフォルダ全体を検証し、直すべき指摘を直す順にまとめて返します（書く → 検証 → 直すの流れ）。ファイルは直しません。
LLM も呼びません（直すのは呼び出し側の LLM）。

**パラメータ:**
- `directory`: モデルのフォルダ（サブフォルダも含む `.sysml` をすべて検証する）
- `start`: 新しく書き始めるとき `true`（往復の記録を消して 1 回目から数える）
- `max_rounds`: 往復の上限（デフォルト: 6）

**戻り値:**
- `status`: `continue`（直して呼び直す）/ `done`（エラーと設計の指摘が無い）/ `stop`（止めて利用者に伝える）
- `stop_reason`: `clean` / `max_rounds` / `stalled`（同じ指摘が減らない）/ `design_only`（設計の指摘だけが残る）
- `next_action`: 次にすること
- `problems`: 同じ直し方ごとにまとめた指摘（`kind`・`message`・`hint`・`found_by`・`count`・`places`）。`kind` は直す順に
  `syntax`・`model`・`design`（検証器がエラーにしない設計の誤り。`design_checks.py`）・`checker_only`（参照実装がエラーにしていない。参考）
- `requirements`: 満たす要素・検証の無い要求、`history`: 往復ごとの件数、`pilot`: 参照実装を使ったか

往復の記録は、モデルのフォルダの `.sysml_review.json` に残ります。

**参照実装（Pilot）の検証も使う（任意）:** 環境変数 `SYSML_PILOT_MCP` に、`validate_sysml` を持つ MCP サーバー
（sysml-mcp-server）の起動のコマンドを書きます。JSON の配列か、実行ファイルのパス 1 つです。無ければチェッカーだけで検証します。

```json
"env": {"SYSML_PILOT_MCP": "[\"C:/path/to/python.exe\", \"-m\", \"sysml_mcp.server\"]"}
```

### 11. `lookup_sysml_name`
型・単位・要素の名前が、標準ライブラリ（と `directory` のモデル）にあるかを確かめます。あれば書くべき import を、
無ければ近い名前を返します。

### 12. `get_sysml_writing_guide`
書き方の手引き（`writing_guide.md`。多い誤りと正しい書き方、参照実装で確かめた見本）を返します。

### プロンプト `write_sysml_model`
仕様（`spec`）とフォルダ（`directory`）から、手引きを読む → 書く → `review_sysml_model` → 直す、の手順を LLM に渡します。

### 13. `get_server_info`
MCPサーバーの情報を取得します。

**戻り値:**
- `name`: サーバー名
- `version`: バージョン
- `description`: 説明
- `capabilities`: 機能一覧
- `tools`: 利用可能なツール一覧

## 使用例

### LLMからの呼び出し例

```
>> test_sysml.sysmlファイルを解析して、構文エラーがあるかチェックしてください

>> 以下のSysMLコードに問題がないか確認してください：
package TestPackage {
    part def Vehicle {
        attribute mass : Real;
    }
}

>> SysMLファイルのASTをJSON形式で取得して、RAG用のデータとして使いたいです

>> このSysMLモデルのSemantic Model（要素の安定IDと参照関係）を取得してください
```

### プログラムからの直接呼び出し例

```python
from fastmcp import Client

async def analyze_sysml():
    client = Client("sysml_v2_checker_advanced/mcp_server.py")
    async with client:
        # ファイル解析
        result = await client.call_tool("analyze_sysml_complete", {
            "file_path": "my_model.sysml"
        })
        print(result)

asyncio.run(analyze_sysml())
```

## トラブルシューティング

### よくある問題

1. **ImportError**: `sysml_v2_checker_advanced`モジュールが見つからない
   - 作業ディレクトリが正しいか確認
   - Pythonパスに必要なディレクトリが含まれているか確認

2. **ファイルが見つからない**: 指定したSysMLファイルが存在しない
   - ファイルパスが正しいか確認
   - 相対パスの場合は作業ディレクトリからの相対パスを指定

3. **パースエラー**: SysML構文に問題がある
   - SysML v2の構文に準拠しているか確認
   - `syntax_error: true` の指摘（行番号付き）から直す。`after_syntax_error: true` の指摘は、構文エラーを直してから
     もう一度確かめる

## 技術仕様

- **フレームワーク**: FastMCP 2.14.1
- **トランスポート**: STDIO
- **対応言語**: SysML v2
- **出力形式**: JSON

## 関連ファイル

- `sysml_v2_checker_advanced/mcp_server.py`: MCPサーバー本体
- `mcp_servers.json`: MCPサーバー設定
- `openai_call_mcp.py`: LLM呼び出しクライアント
- `test_sysml.sysml`: テスト用SysMLファイル