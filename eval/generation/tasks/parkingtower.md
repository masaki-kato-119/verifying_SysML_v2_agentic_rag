# parkingtower: エレベーター方式の立体駐車場

- 規模: medium
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 立体駐車場（昇降装置、旋回装置、横行台車、パレット、入出庫口のゲート、車両検知センサー、制御盤、操作盤）と、外部の利用者・車両・管理事務所。
   - 属性: 収容台数（台）、昇降速度（m/min）、最大車両質量（kg）、パレットの寸法（mm）、入出庫の平均時間（s）。
   - ポート: 操作盤→制御盤の入庫・出庫の要求、車両検知センサー→制御盤の検知、制御盤→昇降装置・旋回装置・横行台車の駆動指令、制御盤⇔管理事務所の状態・警報。インタフェース定義で接続する。
2. 振る舞い: 「車両を出庫する」アクション（出庫の要求を受け付ける → パレットの位置を探す → パレットを搬送する → 車両を旋回させる → ゲートを開けて出庫を確認する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 駐車場の状態機械（待機、入庫中、出庫中、人の検知による一時停止、故障）。入出庫口で人を検知したら一時停止、満車なら入庫を受け付けない。
4. 要求: 3 件以上（例: 出庫の平均時間 ≤ 120 s、入出庫口に人がいるときは装置を動かさない、最大車両質量 2000 kg に耐える）。ID・制約・satisfy、1 件は verification。
5. 計算: 1 時間に出庫できる台数（入出庫の平均時間と同時に動かせる装置の数から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "昇降装置": "lift|elevat|hoist",
  "旋回装置": "turntable|rotat|turn",
  "横行台車": "traverse|shuttle|cart|trolley|carriage",
  "パレット": "pallet",
  "ゲート": "gate|door",
  "車両検知センサー": "detect|sensor",
  "制御盤": "control|plc",
  "操作盤": "panel|terminal|operat|ui|kiosk"
 },
 "external": {
  "利用者": "user|customer|driver|person",
  "車両": "vehicle|car",
  "管理事務所": "office|manag|admin|monitor"
 },
 "attributes": {
  "収容台数": "capacity|count|number|spaces|slots",
  "昇降速度": "speed|velocity",
  "最大車両質量": "mass|weight",
  "パレットの寸法": "dimension|size|length|width",
  "平均時間": "time|duration"
 },
 "ports": {
  "入庫・出庫の要求": "request|order|retriev|park|command",
  "検知": "detect|sens|presence",
  "駆動指令": "drive|command|cmd|motion|motor",
  "状態・警報": "status|alarm|alert|report"
 },
 "actions": {
  "要求を受け付ける": "receiv|accept|request",
  "パレットの位置を探す": "locat|find|search|lookup|identif",
  "パレットを搬送する": "transport|move|convey|retriev|lift",
  "車両を旋回させる": "turn|rotat",
  "出庫を確認する": "gate|open|confirm|exit|deliver|release"
 },
 "states": {
  "待機": "idle|standby|ready",
  "入庫中": "park|stor|entr|inbound",
  "出庫中": "retriev|exit|outbound|deliver",
  "一時停止": "pause|suspend|hold|person|human",
  "故障": "fault|error|fail"
 },
 "calc": {
  "1 時間の出庫台数": "throughput|capacity|rate|per ?hour|hourly"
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
