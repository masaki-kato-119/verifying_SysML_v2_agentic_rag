# vacuum: 家庭用ロボット掃除機

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout4/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 掃除機（本体、駆動輪モジュール、吸引ファン、メインブラシ、ダストボックス、バッテリー、LiDAR センサー、段差センサー、制御基板）と、外部の利用者・充電ドック・スマートフォンアプリ。
   - 属性: 質量（kg）、吸引力（Pa）、バッテリー容量（mAh）、走行速度（m/s）、ダストボックス容量（L）。
   - ポート: センサー→制御基板の計測値、制御基板→駆動輪・ファンの駆動指令、ドック→バッテリーの給電、アプリ⇔制御基板の操作・状態通知。インタフェース定義で接続する。
2. 振る舞い: 「部屋を掃除する」アクション（地図を作る → 経路を計画する → 走行しながら吸引する → ドックへ戻る）。入出力パラメータとフローを持たせ、各機能を構造に割り当てる（perform）。
3. 状態: 掃除機の状態機械（待機、掃除中、帰還中、充電中、エラー）。電池残量低下で帰還中、ドック到着で充電中、ブラシ詰まりでエラーへ遷移。
4. 要求: 3 件以上（例: 吸引力 ≥ 2000 Pa、1 回の充電で 90 分以上掃除、段差 50 mm 以上で停止）。ID を付け、制約で形式化し、satisfy を書く。1 件は verification で検証する。
5. 計算: 掃除可能時間（バッテリー容量と消費電流から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "本体": "body|chassis|robot|housing",
  "駆動輪モジュール": "wheel|drive",
  "吸引ファン": "fan|suction",
  "メインブラシ": "brush",
  "ダストボックス": "dust|bin",
  "バッテリー": "batter",
  "LiDAR": "lidar",
  "段差センサー": "cliff|drop|step",
  "制御基板": "control|board|mainboard"
 },
 "external": {
  "利用者": "user|owner|person",
  "充電ドック": "dock|charg",
  "スマートフォンアプリ": "app|phone|mobile"
 },
 "attributes": {
  "質量": "mass",
  "吸引力": "suction|pressure",
  "バッテリー容量": "capacity|charge",
  "走行速度": "speed|velocity",
  "ダストボックス容量": "volume|dust|bin"
 },
 "ports": {
  "計測値": "measur|sens|scan|reading|data",
  "駆動指令": "drive|command|cmd|motor",
  "給電": "power|charg|energy",
  "操作・状態通知": "app|status|command|notif|operat"
 },
 "actions": {
  "地図を作る": "map",
  "経路を計画する": "plan|route|path",
  "走行しながら吸引する": "clean|vacuum|suction|drive",
  "ドックへ戻る": "return|dock|home"
 },
 "states": {
  "待機": "idle|standby",
  "掃除中": "clean",
  "帰還中": "return|homing|dock",
  "充電中": "charg",
  "エラー": "error|fault"
 },
 "calc": {
  "掃除可能時間": "time|runtime|duration|endurance"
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
