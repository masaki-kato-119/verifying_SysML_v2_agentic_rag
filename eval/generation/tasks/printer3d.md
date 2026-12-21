# printer3d: 熱溶解積層方式の 3D プリンター

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout4/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: プリンター（フレーム、X/Y/Z 軸ステージ、押出機、ホットエンド、ヒートベッド、フィラメントセンサー、制御基板、操作画面）と、外部の利用者・スライサーソフト・電源。
   - 属性: 造形サイズ（mm）、ノズル温度（°C）、ベッド温度（°C）、印刷速度（mm/s）、ノズル径（mm）。
   - ポート: スライサー→制御基板の G コード、制御基板→各軸・押出機の駆動指令、センサー→制御基板の計測値、操作画面⇔制御基板の操作・表示。インタフェース定義で接続する。
2. 振る舞い: 「部品を造形する」アクション（G コードを読み込む → ノズルとベッドを加熱する → 層ごとに積層する → 冷却して通知する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: プリンターの状態機械（待機、加熱中、印刷中、一時停止、エラー）。フィラメント切れで一時停止、加熱完了で印刷中へ遷移。
4. 要求: 3 件以上（例: ノズル温度を設定値 ±3 °C に保つ、加熱完了まで 5 分以内、積層ピッチ 0.1〜0.3 mm）。ID・制約・satisfy、1 件は verification。
5. 計算: 印刷時間（造形体積と押出量から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "フレーム": "frame",
  "軸ステージ": "axis|stage|gantry|carriage",
  "押出機": "extruder",
  "ホットエンド": "hotend|hot ?end|nozzle",
  "ヒートベッド": "bed|heatbed",
  "フィラメントセンサー": "filament|runout",
  "制御基板": "control|board|mainboard",
  "操作画面": "display|screen|ui|panel|lcd"
 },
 "external": {
  "利用者": "user|operator|person",
  "スライサーソフト": "slicer",
  "電源": "power|supply|psu|mains"
 },
 "attributes": {
  "造形サイズ": "size|volume|build",
  "ノズル温度": "nozzle|hotend|temp",
  "ベッド温度": "bed|temp",
  "印刷速度": "speed",
  "ノズル径": "diameter|nozzle"
 },
 "ports": {
  "G コード": "gcode|g_code|job|file",
  "駆動指令": "drive|step|command|cmd|motion|motor",
  "計測値": "measur|sens|temp|reading|filament",
  "操作・表示": "display|ui|operat|screen|status"
 },
 "actions": {
  "G コードを読み込む": "load|read|gcode|receiv|parse",
  "加熱する": "heat|warm",
  "層ごとに積層する": "layer|print|deposit|build|extrud",
  "冷却して通知する": "cool|notif|finish|complet"
 },
 "states": {
  "待機": "idle|standby|ready",
  "加熱中": "heat",
  "印刷中": "print",
  "一時停止": "pause|suspend",
  "エラー": "error|fault"
 },
 "calc": {
  "印刷時間": "time|duration"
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
