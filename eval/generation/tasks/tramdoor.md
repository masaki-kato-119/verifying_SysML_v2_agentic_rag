# tramdoor: 路面電車の乗降ドア制御

- 規模: medium
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: ドアシステム（ドア制御器、ドア駆動モータ、挟み込み検知センサー、開閉ボタン、ドア状態スイッチ、ステップ照明、車内放送装置）と、外部の運転士・乗客・車両の走行制御装置。
   - 属性: ドアの幅（mm）、開閉時間（s）、挟み込みの検知力（N）、モータ電圧（V）、ドアの数。
   - ポート: 運転士→ドア制御器の開扉・閉扉の許可、開閉ボタン→ドア制御器の要求、挟み込み検知センサー→ドア制御器の検知、ドア制御器→ドア駆動モータの駆動指令、ドア制御器→走行制御装置の戸閉の確認。インタフェース定義で接続する。
2. 振る舞い: 「停留所で乗降させる」アクション（停車を確認する → ドアを開く → 乗降を待つ → 閉扉を予告する → ドアを閉める → 戸閉を通知する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: ドアの状態機械（閉・施錠、開扉中、開、閉扉中、障害物検知による再開扉）。挟み込みを検知したら再開扉、走行中はドアを開かない。
4. 要求: 3 件以上（例: 挟み込みの検知力 ≤ 150 N、閉扉時間 ≤ 4 s、走行中（速度 > 3 km/h）は開扉しない）。ID・制約・satisfy、1 件は verification。
5. 計算: 停留所での停車時間（乗降の人数と 1 人あたりの時間とドアの数から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "ドア制御器": "control|dcu",
  "ドア駆動モータ": "motor|drive|actuat",
  "挟み込み検知センサー": "obstacle|pinch|entrap|edge|sensor",
  "開閉ボタン": "button|pushbutton",
  "ドア状態スイッチ": "switch|lock|position|status",
  "ステップ照明": "light|lamp|illumin",
  "車内放送装置": "announce|speaker|pa|audio|chime"
 },
 "external": {
  "運転士": "driver|operator",
  "乗客": "passenger",
  "走行制御装置": "traction|vehicle|tcms|train|propul"
 },
 "attributes": {
  "ドアの幅": "width",
  "開閉時間": "time|duration",
  "検知力": "force",
  "モータ電圧": "voltage",
  "ドアの数": "count|number|doors|num"
 },
 "ports": {
  "開扉・閉扉の許可": "enable|release|permi|authori|driver",
  "要求": "request|button|press",
  "検知": "detect|obstacle|sens",
  "駆動指令": "drive|command|cmd|motor",
  "戸閉の確認": "closed|interlock|confirm|status|proved"
 },
 "actions": {
  "停車を確認する": "stop|standstill|halt|confirm|check",
  "ドアを開く": "open",
  "乗降を待つ": "wait|board|dwell",
  "閉扉を予告する": "warn|announce|chime|notif",
  "ドアを閉める": "close",
  "戸閉を通知する": "report|notif|confirm|signal"
 },
 "states": {
  "閉・施錠": "closed|locked",
  "開扉中": "opening",
  "開": "open",
  "閉扉中": "closing",
  "再開扉": "reopen|obstacle|revers"
 },
 "calc": {
  "停車時間": "dwell|time|duration"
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
