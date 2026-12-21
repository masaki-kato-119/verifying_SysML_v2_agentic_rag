# infusion: 病院の輸液ポンプ

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout2/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: ポンプ（ポンプ機構、モーター、気泡センサー、閉塞センサー、制御器、表示・操作部、警報器）と、外部の看護師・病院のネットワーク。
   - 属性: 流量範囲（mL/h）、流量精度（%）、バッテリー駆動時間（h）、質量（kg）、警報音量（dB）。
   - ポート: 操作部⇔制御器の設定・表示、制御器→モーターの速度指令、センサー→制御器の検知、制御器→病院ネットワークの記録送信。インタフェース定義で接続する。
2. 振る舞い: 「輸液する」アクション（設定を受け取る → 流量を計算する → ポンプを駆動する → 投与量を記録する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: ポンプの状態機械（停止、設定中、投与中、一時停止、警報）。気泡・閉塞の検知で警報、投与完了で停止へ遷移。
4. 要求: 3 件以上（例: 流量精度 ±5 %、閉塞の検知 ≤ 30 s、警報音量 ≥ 65 dB）。ID・制約・satisfy、1 件は verification。
5. 計算: 投与完了までの時間（総量と流量から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "ポンプ機構": "pump|mechan",
  "モーター": "motor",
  "気泡センサー": "bubble|air",
  "閉塞センサー": "occlu|block|pressure",
  "制御器": "control",
  "表示・操作部": "display|ui|panel|keypad|hmi",
  "警報器": "alarm|buzzer|alert"
 },
 "external": {
  "看護師": "nurse|clinician|user|operator",
  "病院のネットワーク": "network|hospital|his|ehr"
 },
 "attributes": {
  "流量範囲": "rate|flow",
  "流量精度": "accura",
  "バッテリー駆動時間": "batter|runtime|time|endurance",
  "質量": "mass",
  "警報音量": "volume|sound|loud|db|level"
 },
 "ports": {
  "設定・表示": "setting|display|ui|config|operat|input",
  "速度指令": "speed|command|drive|motor|rate",
  "検知": "detect|sens|alarm|bubble|occlu",
  "記録送信": "record|log|report|network|data"
 },
 "actions": {
  "設定を受け取る": "receiv|setting|accept|input|config",
  "流量を計算する": "comput|calc|rate|flow",
  "ポンプを駆動する": "drive|pump|run|deliver|infus",
  "投与量を記録する": "record|log|report"
 },
 "states": {
  "停止": "stop|idle|off",
  "設定中": "setup|setting|config|program",
  "投与中": "infus|deliver|running|pump",
  "一時停止": "pause|hold|suspend",
  "警報": "alarm|alert"
 },
 "calc": {
  "投与完了までの時間": "time|duration|remain"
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
