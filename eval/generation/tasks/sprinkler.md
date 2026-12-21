# sprinkler: 庭の自動散水装置

- 規模: small
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 散水装置（制御器、電磁弁×2、土壌水分センサー、雨センサー、配管）と、外部の水道と天気予報サービス。属性は散水量（L/min）、散水時間（min）、土壌水分のしきい値（%）。センサー→制御器の計測値、制御器→電磁弁の開閉指令、天気予報サービス→制御器の降水予報のポートを、インタフェース定義で接続する。
2. 振る舞い: 「朝の散水をする」アクション（土壌水分と予報を確かめる → 散水が要るかを決める → 区画 1 に散水する → 区画 2 に散水する）。順序（succession）と入出力パラメータを持たせ、perform で制御器に割り当てる。
3. 計算: 1 回に使う水量（散水量・時間・区画数から）の計算を 1 つ書く。

## 網羅のチェック

```json
{
 "parts": {
  "制御器": "control",
  "電磁弁": "valve|solenoid",
  "土壌水分センサー": "soil|moisture",
  "雨センサー": "rain",
  "配管": "pipe|line|hose",
  "水道": "water|supply|main|tap",
  "天気予報サービス": "forecast|weather"
 },
 "external": {},
 "attributes": {
  "散水量": "flow|rate",
  "散水時間": "time|duration",
  "土壌水分のしきい値": "threshold|moisture|limit"
 },
 "ports": {
  "計測値": "measur|moisture|reading|sens|rain",
  "開閉指令": "valve|command|cmd|open",
  "降水予報": "forecast|weather|rain"
 },
 "actions": {
  "確かめる": "check|measur|read|sens",
  "散水が要るかを決める": "decid|determin|need|evaluat",
  "区画 1 に散水する": "zone ?1|zone1|zonea|first|water",
  "区画 2 に散水する": "zone ?2|zone2|zoneb|second|water"
 },
 "states": {},
 "calc": {
  "1 回に使う水量": "water|volume|usage|consum|amount"
 },
 "counts": {
  "interface_def": 1,
  "perform": 1,
  "succession": 1
 }
}
```
