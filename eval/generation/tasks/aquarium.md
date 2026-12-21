# aquarium: 観賞魚水槽の自動管理装置

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 管理装置（制御器、水温センサー、ヒーター、照明、自動給餌器、ろ過ポンプ）と、外部の飼育者。属性は設定水温（°C）、照明の点灯時間（h）、給餌量（g）。センサー→制御器の計測値と、制御器→ヒーター・照明・給餌器の指令のポートを、インタフェース定義で接続する。
2. 振る舞い: 「1 日の世話をする」アクション（水温を測る → ヒーターを制御する → 照明を点ける → 餌を与える → 照明を消す）。順序（succession）と入出力パラメータを持たせ、perform で制御器に割り当てる。
3. 要求: 「水温を設定値 ±1 °C に保つ」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "制御器": "control",
  "水温センサー": "temp|sensor",
  "ヒーター": "heat",
  "照明": "light|lamp|led",
  "自動給餌器": "feed",
  "ろ過ポンプ": "filter|pump",
  "飼育者": "owner|keeper|user|hobbyist"
 },
 "external": {},
 "attributes": {
  "設定水温": "temp",
  "照明の点灯時間": "light|hour|duration|photoperiod",
  "給餌量": "amount|feed|portion|mass"
 },
 "ports": {
  "計測値": "measur|temp|reading|sens",
  "指令": "command|cmd|control|drive"
 },
 "actions": {
  "水温を測る": "measur|temp|sens",
  "ヒーターを制御する": "heat|regulat",
  "照明を点ける": "on|light|illumin",
  "餌を与える": "feed",
  "照明を消す": "off|dark"
 },
 "states": {},
 "calc": {},
 "counts": {
  "interface_def": 1,
  "perform": 1,
  "succession": 1,
  "requirement": 1,
  "requirement_id": 1,
  "constraint": 1,
  "satisfy": 1
 }
}
```
