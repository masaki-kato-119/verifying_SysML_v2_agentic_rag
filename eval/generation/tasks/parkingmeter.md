# parkingmeter: コインパーキングの精算機

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 精算機（制御器、硬貨投入口、紙幣投入口、表示部、領収書プリンター）と、外部の利用者・車室のロック板・管理サーバ。属性は料金単価（円/30 分）と最大料金（円）。精算機→ロック板の解除指令と、精算機→管理サーバの売上の送信のポートを、インタフェース定義で接続する。
2. 振る舞い: 「料金を精算する」アクション（車室番号を受け付ける → 料金を計算する → 支払いを受け取る → ロック板を下げる → 領収書を出す）。入出力パラメータとフローを持たせ、perform で精算機に割り当てる。
3. 計算: 駐車料金（駐車時間・単価・最大料金から）の計算を 1 つ書く。

## 網羅のチェック

```json
{
 "parts": {
  "制御器": "control",
  "硬貨投入口": "coin",
  "紙幣投入口": "bill|note|banknote",
  "表示部": "display|screen",
  "領収書プリンター": "printer|receipt",
  "利用者": "user|customer|driver",
  "ロック板": "lock|flap|plate|barrier",
  "管理サーバ": "server|manag|backend"
 },
 "external": {},
 "attributes": {
  "料金単価": "rate|unit|price",
  "最大料金": "max|cap|ceiling"
 },
 "ports": {
  "解除指令": "release|unlock|lower|command",
  "売上の送信": "sales|report|transact|revenue|payment"
 },
 "actions": {
  "車室番号を受け付ける": "space|bay|select|receiv|input|enter",
  "料金を計算する": "calc|comput|fee|price",
  "支払いを受け取る": "pay|collect|accept|receiv",
  "ロック板を下げる": "release|unlock|lower",
  "領収書を出す": "receipt|print"
 },
 "states": {},
 "calc": {
  "駐車料金": "fee|charge|price|amount"
 },
 "counts": {
  "interface_def": 1,
  "flow": 1,
  "perform": 1
 }
}
```
