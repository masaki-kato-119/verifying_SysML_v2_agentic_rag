# smartlock: 玄関のスマートロック

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: スマートロック（錠前機構、モーター、制御器、指紋センサー、無線モジュール、電池）と、外部のスマートフォン。属性は電池容量（mAh）と施錠にかかる時間（s）。スマートフォン⇔無線モジュールの解錠要求と、制御器→モーターの駆動指令のポートを、インタフェース定義で接続する。
2. 振る舞い: 「解錠する」アクション（利用者を認証する → モーターを駆動する → 解錠を通知する）。入出力パラメータを持たせ、perform で制御器に割り当てる。
3. 要求: 「認証から解錠まで 2 s 以内」と「電池で 1 年以上動く」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "錠前機構": "lock|bolt|latch|mechan",
  "モーター": "motor",
  "制御器": "control",
  "指紋センサー": "finger|biometric",
  "無線モジュール": "radio|wireless|ble|bluetooth|wifi|module",
  "電池": "batter",
  "スマートフォン": "phone|app|mobile"
 },
 "external": {},
 "attributes": {
  "電池容量": "capacity",
  "施錠時間": "time|duration"
 },
 "ports": {
  "解錠要求": "unlock|request|command",
  "駆動指令": "drive|motor|command|actuat"
 },
 "actions": {
  "認証する": "auth|verif|identif",
  "モーターを駆動する": "drive|motor|actuat|unlock",
  "通知する": "notif|report|confirm"
 },
 "states": {},
 "calc": {},
 "counts": {
  "interface_def": 1,
  "perform": 1,
  "requirement": 2,
  "requirement_id": 2,
  "constraint": 2,
  "satisfy": 2
 }
}
```
