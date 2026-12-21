# greenhouse: スマート温室の環境制御

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout4/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 温室制御システム（制御ユニット、温度センサー、湿度センサー、CO2 センサー、換気窓アクチュエータ、暖房機、灌水ポンプ、遮光カーテン）と、外部の栽培者・気象サービス・電源。
   - 属性: 設定温度（°C）、設定湿度（%）、CO2 濃度（ppm）、暖房出力（kW）、灌水量（L/min）。
   - ポート: センサー→制御ユニットの計測値、制御ユニット→各アクチュエータの指令、気象サービス→制御ユニットの予報、栽培者⇔制御ユニットの設定・警報。インタフェース定義で接続する。
2. 振る舞い: 「温室環境を保つ」アクション（環境を計測する → 予報を取り込む → 制御量を決める → アクチュエータを動かす）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 制御モードの状態機械（昼間制御、夜間制御、高温警戒、灌水中、保守）。気温が上限を超えたら高温警戒、日没で夜間制御へ遷移。
4. 要求: 3 件以上（例: 室温を設定値 ±2 °C に保つ、CO2 ≤ 1500 ppm、停電時に 10 分以内に警報）。ID・制約・satisfy、1 件は verification。
5. 計算: 必要暖房出力（外気温との差と熱貫流率と面積から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "制御ユニット": "control",
  "温度センサー": "temp",
  "湿度センサー": "humid",
  "CO2 センサー": "co2|carbon",
  "換気窓アクチュエータ": "vent|window",
  "暖房機": "heat",
  "灌水ポンプ": "irrigat|pump|water",
  "遮光カーテン": "shade|curtain|screen"
 },
 "external": {
  "栽培者": "grower|farmer|user|operator",
  "気象サービス": "weather|forecast|meteo",
  "電源": "power|grid|supply|mains"
 },
 "attributes": {
  "設定温度": "temp",
  "設定湿度": "humid",
  "CO2 濃度": "co2|carbon|ppm|concentr",
  "暖房出力": "power|output|heat",
  "灌水量": "flow|rate|irrigat|water"
 },
 "ports": {
  "計測値": "measur|sens|reading|data",
  "指令": "command|cmd|actuat|control",
  "予報": "forecast|weather",
  "設定・警報": "setting|alarm|alert|config|ui|operat"
 },
 "actions": {
  "環境を計測する": "measur|sens|monitor",
  "予報を取り込む": "forecast|weather",
  "制御量を決める": "decid|determin|comput|calc|plan|control",
  "アクチュエータを動かす": "actuat|drive|apply|command"
 },
 "states": {
  "昼間制御": "day",
  "夜間制御": "night",
  "高温警戒": "hot|high|overheat|alert|warn",
  "灌水中": "irrigat|water",
  "保守": "mainten|service"
 },
 "calc": {
  "必要暖房出力": "heat|power|load"
 },
 "counts": {
  "interface_def": 1,
  "interface_use": 2,
  "flow": 1,
  "perform": 1,
  "transition": 2,
  "requirement": 3,
  "requirement_id": 3,
  "constraint": 1,
  "satisfy": 3,
  "verification": 1
 }
}
```
