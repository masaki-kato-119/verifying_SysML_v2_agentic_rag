# solarlamp: ソーラー式の街路灯

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 街路灯（太陽電池パネル、充電制御器、蓄電池、LED 灯具、照度センサー、人感センサー）。属性はパネルの出力（W）、蓄電池容量（Wh）、LED の消費電力（W）。パネル→充電制御器の発電電力と、照度センサー・人感センサー→充電制御器の検知のポートを、インタフェース定義で接続する。
2. 状態: 灯具の状態機械（消灯（昼間）、減光点灯、全点灯）。暗くなったら減光点灯、人を検知したら全点灯、一定時間で減光点灯に戻り、明るくなったら消灯へ遷移する。
3. 計算: 無日照で点灯できる日数（蓄電池容量・消費電力・点灯時間から）の計算を 1 つ書く。

## 網羅のチェック

```json
{
 "parts": {
  "太陽電池パネル": "solar|panel|pv",
  "充電制御器": "control|charg",
  "蓄電池": "batter",
  "LED 灯具": "led|lamp|light|luminaire",
  "照度センサー": "light|lux|ambient|photo|daylight",
  "人感センサー": "motion|pir|presence|occupan"
 },
 "external": {},
 "attributes": {
  "パネルの出力": "power|panel|output",
  "蓄電池容量": "capacity|energy",
  "LED の消費電力": "power|consumption|led"
 },
 "ports": {
  "発電電力": "power|energy|solar|charg",
  "検知": "detect|sens|motion|light|lux"
 },
 "actions": {},
 "states": {
  "消灯": "off|day",
  "減光点灯": "dim|low",
  "全点灯": "full|bright|high"
 },
 "calc": {
  "点灯できる日数": "day|autonomy|backup|runtime"
 },
 "counts": {
  "interface_def": 1,
  "transition": 4
 }
}
```
