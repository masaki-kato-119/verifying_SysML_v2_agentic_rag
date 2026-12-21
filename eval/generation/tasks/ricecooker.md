# ricecooker: 家庭用の炊飯器

- 規模: small
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 炊飯器（内釜、IH ヒーター、温度センサー、制御器、操作パネル）と、外部の利用者。属性は炊飯容量（合）、ヒーター出力（W）、保温温度（°C）。操作パネル⇔制御器の設定・表示と、温度センサー→制御器の計測値のポートを、インタフェース定義で接続する。
2. 状態: 炊飯の状態機械（待機、浸水、加熱、蒸らし、保温）。スタートで浸水、時間の経過で加熱、沸騰を検知したら蒸らし、終了で保温へ遷移する。取消で待機へ。
3. 要求: 「保温温度を 70〜75 °C に保つ」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "内釜": "pot|pan|bowl|inner",
  "IH ヒーター": "heat|ih|coil",
  "温度センサー": "temp|sensor",
  "制御器": "control",
  "操作パネル": "panel|ui|display|button",
  "利用者": "user|person|cook"
 },
 "external": {},
 "attributes": {
  "炊飯容量": "capacity|volume|cup",
  "ヒーター出力": "power",
  "保温温度": "warm|keep|temp"
 },
 "ports": {
  "設定・表示": "setting|display|ui|command|menu",
  "計測値": "measur|temp|reading|sens"
 },
 "actions": {},
 "states": {
  "待機": "idle|standby|ready",
  "浸水": "soak",
  "加熱": "heat|cook|boil",
  "蒸らし": "steam|rest",
  "保温": "warm|keep"
 },
 "calc": {},
 "counts": {
  "interface_def": 1,
  "transition": 4,
  "requirement": 1,
  "requirement_id": 1,
  "constraint": 1,
  "satisfy": 1
 }
}
```
