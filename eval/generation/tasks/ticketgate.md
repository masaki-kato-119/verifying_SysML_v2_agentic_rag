# ticketgate: 駅の IC カード自動改札機

- 規模: small
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 改札機（IC カードリーダー、制御器、扉、通過センサー、表示器）と、外部の乗客と駅のサーバ。属性は通過時間（s）と扉の閉じる速さ（s）。IC カードリーダー→制御器のカード情報、制御器⇔駅のサーバの運賃・残高の照会、制御器→扉の開閉指令のポートを、インタフェース定義で接続する。
2. 状態: 扉の状態機械（開（通過待ち）、閉（遮断）、警告）。残高不足・無効なカードで閉、通過センサーで人の通過を確かめたら開へ戻る。カード無しでの侵入は警告へ。
3. 要求: 「カードをかざしてから判定まで 0.2 s 以内」と「1 分に 60 人以上通せる」を ID 付きで書き、制約で形式化し、satisfy を書く。verification で 1 件を検証する。

## 網羅のチェック

```json
{
 "parts": {
  "IC カードリーダー": "card|reader|ic",
  "制御器": "control",
  "扉": "door|flap|gate|barrier",
  "通過センサー": "pass|sensor|detect",
  "表示器": "display|screen|indicat",
  "乗客": "passenger|rider|user",
  "駅のサーバ": "server|station|backend"
 },
 "external": {},
 "attributes": {
  "通過時間": "time|duration",
  "扉の閉じる速さ": "close|speed|time"
 },
 "ports": {
  "カード情報": "card|ic|data|read",
  "照会": "fare|balance|query|auth|inquiry",
  "開閉指令": "door|flap|open|close|command"
 },
 "actions": {},
 "states": {
  "開": "open",
  "閉": "closed|block|shut",
  "警告": "warn|alarm|alert"
 },
 "calc": {},
 "counts": {
  "interface_def": 1,
  "transition": 3,
  "requirement": 2,
  "requirement_id": 2,
  "constraint": 2,
  "satisfy": 2,
  "verification": 1
 }
}
```
