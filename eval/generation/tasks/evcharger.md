# evcharger: 電気自動車の急速充電スタンド

- 規模: medium
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 充電スタンド（充電制御器、電力変換器、充電ケーブルとコネクタ、冷却装置、絶縁監視装置、課金端末、表示器）と、外部の電気自動車・電力系統・利用者・課金サーバ。
   - 属性: 最大出力（kW）、出力電圧の範囲（V）、最大電流（A）、変換効率（%）、ケーブルの長さ（m）。
   - ポート: 電力系統→電力変換器の受電、電力変換器→電気自動車の直流給電、電気自動車⇔充電制御器の充電通信（要求電流・電池の状態）、課金端末⇔課金サーバの認証・課金。インタフェース定義で接続する。
2. 振る舞い: 「車両を充電する」アクション（利用者を認証する → 車両と通信を確立する → 絶縁を確認する → 電流を制御して給電する → 課金する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: スタンドの状態機械（待機、認証済み、充電準備、充電中、故障）。絶縁不良で故障、目標の充電率に達したら待機へ遷移。
4. 要求: 3 件以上（例: 最大出力 ≥ 90 kW、絶縁不良を 1 s 以内に検知して停止、変換効率 ≥ 94 %）。ID・制約・satisfy、1 件は verification。
5. 計算: 充電時間（電池容量・現在の充電率・目標の充電率・出力から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "充電制御器": "control",
  "電力変換器": "convert|rectif|power ?module|inverter",
  "充電ケーブル": "cable|connector|plug",
  "冷却装置": "cool",
  "絶縁監視装置": "insulat|imd|isolat",
  "課金端末": "payment|billing|terminal|rfid|auth",
  "表示器": "display|screen|hmi"
 },
 "external": {
  "電気自動車": "vehicle|ev|car",
  "電力系統": "grid|mains|utility",
  "利用者": "user|driver|customer",
  "課金サーバ": "server|backend|billing|cpms|ocpp"
 },
 "attributes": {
  "最大出力": "power",
  "出力電圧": "voltage",
  "最大電流": "current",
  "変換効率": "effic",
  "ケーブルの長さ": "length"
 },
 "ports": {
  "受電": "grid|ac|mains|input|power",
  "直流給電": "dc|power|output|charg",
  "充電通信": "comm|messag|request|status|soc|data",
  "認証・課金": "auth|payment|billing|session"
 },
 "actions": {
  "利用者を認証する": "auth|identif|login",
  "通信を確立する": "comm|connect|handshake|establish|link",
  "絶縁を確認する": "insulat|isolat|check",
  "給電する": "charg|deliver|supply|current|power",
  "課金する": "bill|charge ?fee|pay|invoice|settle"
 },
 "states": {
  "待機": "idle|standby|available",
  "認証済み": "auth",
  "充電準備": "prepar|ready|precharg|init",
  "充電中": "charging|deliver",
  "故障": "fault|error|fail"
 },
 "calc": {
  "充電時間": "time|duration"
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
