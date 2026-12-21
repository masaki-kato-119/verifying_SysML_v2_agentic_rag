# hairdryer: ヘアドライヤー

- 規模: small
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: ドライヤー（本体、ファンモーター、ヒーター、温度ヒューズ、温度センサー、切替スイッチ）と、外部のコンセント。属性はヒーター出力（W）、風量（m³/min）、吹き出し温度（°C）。コンセント→本体の給電と、温度センサー→ヒーターの過熱の検知のポートを、インタフェース定義で接続する。
2. 状態: ドライヤーの状態機械（オフ、送風（冷風）、温風、過熱停止）。スイッチで切り替え、吹き出し温度が 100 °C を超えたら過熱停止、温度が下がったらオフへ遷移する。
3. 要求: 「吹き出し温度は 100 °C 以下」と「消費電力は 1200 W 以下」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "本体": "body|housing|dryer",
  "ファンモーター": "fan|motor",
  "ヒーター": "heat",
  "温度ヒューズ": "fuse|thermal",
  "温度センサー": "temp|sensor|thermistor",
  "切替スイッチ": "switch|selector",
  "コンセント": "outlet|socket|mains|plug|power"
 },
 "external": {},
 "attributes": {
  "ヒーター出力": "power",
  "風量": "flow|air|volume",
  "吹き出し温度": "temp|outlet|exhaust"
 },
 "ports": {
  "給電": "power|supply|mains",
  "過熱の検知": "overheat|temp|detect|thermal|protect"
 },
 "actions": {},
 "states": {
  "オフ": "off",
  "送風（冷風）": "cool|cold|fan",
  "温風": "warm|hot|heat",
  "過熱停止": "overheat|protect|trip|cutoff"
 },
 "calc": {},
 "counts": {
  "interface_def": 1,
  "transition": 4,
  "requirement": 2,
  "requirement_id": 2,
  "constraint": 2,
  "satisfy": 2
 }
}
```
