# elevator: 中層ビルのエレベーター

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout2/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: エレベーター（かご、巻上機、制御盤、ドア装置、かご内操作盤、各階の呼び出しボタン、非常止め装置）と、外部の利用者・建物の監視センター。
   - 属性: 定員（人）、積載量（kg）、定格速度（m/s）、モーター出力（kW）、階数。
   - ポート: 呼び出しボタン・かご内操作盤→制御盤の呼び出し、制御盤→巻上機の速度指令、制御盤→ドア装置の開閉指令、制御盤⇔監視センターの状態通報。インタフェース定義で接続する。
2. 振る舞い: 「呼び出しに応える」アクション（呼び出しを受ける → 行き先を決める → 移動する → ドアを開閉する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: かごの状態機械（停止中、上昇中、下降中、ドア開、非常停止）。過速度検知で非常停止、到着でドア開へ遷移。
4. 要求: 3 件以上（例: 積載量 ≤ 1000 kg、定格速度 ≤ 1.75 m/s、着床誤差 ≤ 10 mm）。ID・制約・satisfy、1 件は verification。
5. 計算: 階間の移動時間（距離と速度から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "かご": "car|cab|cage",
  "巻上機": "hoist|traction|machine|winch|motor",
  "制御盤": "control",
  "ドア装置": "door",
  "かご内操作盤": "cop|operat|panel|carpanel",
  "呼び出しボタン": "call|hall|button",
  "非常止め装置": "safety|gear|brake|emergency"
 },
 "external": {
  "利用者": "passenger|user|person",
  "監視センター": "monitor|center|centre|supervis"
 },
 "attributes": {
  "定員": "capacity|person|passenger|occup",
  "積載量": "load|payload|weight",
  "定格速度": "speed|velocity",
  "モーター出力": "power",
  "階数": "floor|stor|level"
 },
 "ports": {
  "呼び出し": "call|request|button",
  "速度指令": "speed|velocity|drive|motion",
  "開閉指令": "door|open|close",
  "状態通報": "status|report|alarm|monitor"
 },
 "actions": {
  "呼び出しを受ける": "receiv|call|accept|register",
  "行き先を決める": "destin|decide|select|dispatch|determin",
  "移動する": "move|travel|drive|run",
  "ドアを開閉する": "door|open|close"
 },
 "states": {
  "停止中": "idle|stop|parked|standstill",
  "上昇中": "up|ascend",
  "下降中": "down|descend",
  "ドア開": "door|open",
  "非常停止": "emergency|halt|estop"
 },
 "calc": {
  "移動時間": "time|travel|duration"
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
