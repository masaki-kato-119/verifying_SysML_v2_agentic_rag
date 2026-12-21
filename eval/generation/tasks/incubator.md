# incubator: 新生児用保育器

- 規模: medium
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 保育器（フード、ヒーター、加湿器、ファン、皮膚温センサー、器内温度センサー、湿度センサー、制御器、警報器、表示・操作部）と、外部の看護師・新生児・病院の監視システム。
   - 属性: 設定器内温度（°C）、設定皮膚温（°C）、相対湿度（%）、ヒーター出力（W）、警報音量（dB）。
   - ポート: 各センサー→制御器の計測値、制御器→ヒーター・加湿器・ファンの駆動指令、表示・操作部⇔制御器の設定・表示、制御器→警報器の警報、制御器→病院の監視システムの記録・警報の送信。インタフェース定義で接続する。
2. 振る舞い: 「器内環境を保つ」アクション（温度と湿度を計測する → 制御方式（器内温・皮膚温）に応じて目標を決める → ヒーターと加湿器を制御する → 異常を判定して警報する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 保育器の状態機械（準備中（予熱）、器内温制御、皮膚温制御、警報、停止）。皮膚温センサーが外れたら警報、予熱完了で器内温制御へ遷移。
4. 要求: 3 件以上（例: 器内温度を設定値 ±0.5 °C に保つ、器内温度が 38 °C を超えたら 10 s 以内に警報、警報音量 ≥ 65 dB）。ID・制約・satisfy、1 件は verification。
5. 計算: 予熱時間（器内の熱容量・温度差・ヒーター出力から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "フード": "hood|canopy|enclos",
  "ヒーター": "heat",
  "加湿器": "humidif",
  "ファン": "fan",
  "皮膚温センサー": "skin",
  "器内温度センサー": "air|temp",
  "湿度センサー": "humid",
  "制御器": "control",
  "警報器": "alarm|alert|buzzer",
  "表示・操作部": "display|ui|panel|hmi"
 },
 "external": {
  "看護師": "nurse|clinician|caregiver|operator",
  "新生児": "infant|neonat|baby|newborn|patient",
  "病院の監視システム": "monitor|hospital|central|network"
 },
 "attributes": {
  "設定器内温度": "air|temp|setpoint",
  "設定皮膚温": "skin",
  "相対湿度": "humid",
  "ヒーター出力": "power",
  "警報音量": "volume|sound|db|level"
 },
 "ports": {
  "計測値": "measur|sens|reading|data|temp",
  "駆動指令": "drive|command|cmd|control|actuat",
  "設定・表示": "setting|display|ui|config|operat",
  "警報": "alarm|alert",
  "記録・警報の送信": "record|log|report|network|monitor"
 },
 "actions": {
  "計測する": "measur|sens|monitor",
  "目標を決める": "target|setpoint|determin|decid|mode",
  "制御する": "control|regulat|drive|adjust",
  "警報する": "alarm|alert|warn"
 },
 "states": {
  "準備中（予熱）": "warm|preheat|prepar|init",
  "器内温制御": "air",
  "皮膚温制御": "skin|baby|servo",
  "警報": "alarm|alert",
  "停止": "stop|off|idle|standby"
 },
 "calc": {
  "予熱時間": "time|warm|duration"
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
