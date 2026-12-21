# agv: 工場内自動搬送ロボット（AGV）

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/SPEC.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: AGV（車体、駆動モジュール×2、バッテリー、ナビゲーションコントローラ、LiDAR、安全スキャナ）と、外部の管制サーバ・充電ステーション。
   - 属性: 質量（kg）、最大積載量（kg）、最高速度（m/s）、バッテリー容量（エネルギー）、定格電圧（V）。
   - ポート: 管制サーバ⇔AGV の無線指令・状態報告、充電ステーション⇔バッテリーの給電、LiDAR→コントローラのスキャンデータ、コントローラ→駆動モジュールの速度指令。インタフェース定義で接続する。
2. 振る舞い: 「搬送タスクを実行する」アクション（指令受信 → 経路計画 → 走行 → 積み下ろし → 完了報告）。入出力パラメータとフローを持たせ、各機能を構造に割り当てる（perform）。
3. 状態: AGV の状態機械（待機、走行中、積み下ろし中、充電中、非常停止）。障害物検知で非常停止、バッテリー低下で充電中へ遷移。
4. 要求: 3 件以上（例: 総質量 ≤ 250 kg、最高速度 ≤ 2 m/s、連続稼働 ≥ 8 h）。ID を付け、制約で形式化し、設計で満たす（satisfy）関係を書く。1 件は検証ケース（verification）で検証する。
5. 計算: 総質量のロールアップか、走行可能時間の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "車体": "body|chassis|vehicle|frame",
  "駆動モジュール": "drive|wheel|motor",
  "バッテリー": "batter",
  "ナビゲーションコントローラ": "nav|controller",
  "LiDAR": "lidar",
  "安全スキャナ": "safety|scanner"
 },
 "external": {
  "管制サーバ": "server|fleet|dispatch|management",
  "充電ステーション": "charg|dock"
 },
 "attributes": {
  "質量": "mass",
  "最大積載量": "payload|load",
  "最高速度": "speed|velocity",
  "バッテリー容量": "capacity|energy",
  "定格電圧": "voltage"
 },
 "ports": {
  "無線指令・状態報告": "command|cmd|radio|wireless|order|status|report|telemetr|comm",
  "給電": "power|charg|energy",
  "スキャンデータ": "scan|lidar",
  "速度指令": "speed|velocity|drive|motion"
 },
 "actions": {
  "指令受信": "receiv|command|order|accept",
  "経路計画": "plan|route|path",
  "走行": "drive|travel|move|navigat",
  "積み下ろし": "load|cargo|handl|transfer",
  "完了報告": "report|complet|notif"
 },
 "states": {
  "待機": "idle|standby|wait",
  "走行中": "driv|moving|travel|transport|running",
  "積み下ろし中": "load|cargo|handl",
  "充電中": "charg",
  "非常停止": "emergency|estop|stop|halt"
 },
 "calc": {
  "総質量か走行可能時間": "mass|runtime|endurance|operat|time|duration"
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
