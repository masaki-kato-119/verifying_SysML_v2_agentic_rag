# thermostat: 住宅用のスマートサーモスタット

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: サーモスタット（温度センサー、制御器、表示部）と、外部の暖房機。属性は設定温度（°C）と現在温度（°C）。温度センサー→制御器の計測値と、制御器→暖房機の運転指令のポートを、インタフェース定義で接続する。
2. 状態: 運転の状態機械（停止、待機、暖房中）。現在温度が設定温度 −1 °C を下回ったら暖房中、設定温度 +1 °C を上回ったら待機へ遷移する。電源オフで停止へ。
3. 要求: 「室温を設定温度 ±1 °C に保つ」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "温度センサー": "temp|sensor",
  "制御器": "control",
  "表示部": "display|screen|ui",
  "暖房機": "heat|boiler|furnace"
 },
 "external": {},
 "attributes": {
  "設定温度": "set|target",
  "現在温度": "current|measured|actual|room|temp"
 },
 "ports": {
  "計測値": "measur|temp|reading|sens",
  "運転指令": "command|cmd|heat|control"
 },
 "actions": {},
 "states": {
  "停止": "off|stop",
  "待機": "idle|standby|wait",
  "暖房中": "heat"
 },
 "calc": {},
 "counts": {
  "interface_def": 1,
  "transition": 3,
  "requirement": 1,
  "requirement_id": 1,
  "constraint": 1,
  "satisfy": 1
 }
}
```
