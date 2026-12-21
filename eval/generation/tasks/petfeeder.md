# petfeeder: 自動給餌器

- 規模: small
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 給餌器（フードタンク、計量スクリュー、モーター、重量センサー、制御器、カメラ）と、外部の飼い主のスマートフォン。属性はタンク容量（kg）と 1 回の給餌量（g）。スマートフォン⇔制御器の給餌の指示・通知と、重量センサー→制御器の計測値のポートを、インタフェース定義で接続する。
2. 振る舞い: 「決まった時刻に給餌する」アクション（時刻を確かめる → 給餌量を計る → 餌を出す → 食べ残しを測る → 飼い主に通知する）。入出力パラメータとフローを持たせ、perform で制御器に割り当てる。
3. 計算: タンクが空になるまでの日数（タンク容量・1 回の量・1 日の回数から）の計算を 1 つ書く。

## 網羅のチェック

```json
{
 "parts": {
  "フードタンク": "tank|hopper|container|storage",
  "計量スクリュー": "screw|auger|dispens",
  "モーター": "motor",
  "重量センサー": "weight|scale|load",
  "制御器": "control",
  "カメラ": "camera",
  "スマートフォン": "phone|app|mobile|owner"
 },
 "external": {},
 "attributes": {
  "タンク容量": "capacity",
  "1 回の給餌量": "portion|amount|feed|meal"
 },
 "ports": {
  "指示・通知": "command|notif|schedule|app|request",
  "計測値": "measur|weight|reading|sens"
 },
 "actions": {
  "時刻を確かめる": "time|schedul|clock|check",
  "給餌量を計る": "measur|weigh|portion|meter",
  "餌を出す": "dispens|feed|deliver|release",
  "食べ残しを測る": "remain|leftover|residual|uneaten|weigh",
  "通知する": "notif|report|alert|send"
 },
 "states": {},
 "calc": {
  "空になるまでの日数": "day|remain|duration|empty"
 },
 "counts": {
  "interface_def": 1,
  "flow": 1,
  "perform": 1
 }
}
```
