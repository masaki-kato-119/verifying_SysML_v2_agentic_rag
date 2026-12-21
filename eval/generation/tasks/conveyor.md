# conveyor: 仕分けコンベア

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 仕分けライン（ベルトコンベア、駆動モーター、バーコードリーダー、振り分けゲート×2、制御器）と、外部の倉庫管理システム。属性はベルト速度（m/s）と処理能力（個/時）。バーコードリーダー→制御器の読み取り結果、制御器→振り分けゲートの切替指令、倉庫管理システム⇔制御器の行き先の問い合わせのポートを、インタフェース定義で接続する。
2. 振る舞い: 「荷物を仕分ける」アクション（バーコードを読む → 行き先を問い合わせる → ゲートを切り替える）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 要求: 「処理能力 1200 個/時以上」を ID 付きで書き、制約で形式化し、satisfy を書く。verification で検証する。

## 網羅のチェック

```json
{
 "parts": {
  "ベルトコンベア": "belt|conveyor",
  "駆動モーター": "motor|drive",
  "バーコードリーダー": "barcode|scanner|reader",
  "振り分けゲート": "gate|diverter|sorter",
  "制御器": "control",
  "倉庫管理システム": "wms|warehouse|manag"
 },
 "external": {},
 "attributes": {
  "ベルト速度": "speed|velocity",
  "処理能力": "throughput|capacity|rate"
 },
 "ports": {
  "読み取り結果": "scan|code|read|barcode",
  "切替指令": "switch|divert|gate|command",
  "行き先の問い合わせ": "destin|query|route|lookup"
 },
 "actions": {
  "バーコードを読む": "scan|read|barcode",
  "行き先を問い合わせる": "query|lookup|destin|route|ask",
  "ゲートを切り替える": "switch|divert|gate|sort|actuat"
 },
 "states": {},
 "calc": {},
 "counts": {
  "interface_def": 1,
  "flow": 1,
  "perform": 1,
  "requirement": 1,
  "requirement_id": 1,
  "constraint": 1,
  "satisfy": 1,
  "verification": 1
 }
}
```
