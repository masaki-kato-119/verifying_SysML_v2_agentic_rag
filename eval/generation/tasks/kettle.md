# kettle: 電気ケトル

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: ケトル（本体、ヒーター、温度センサー、制御器、スイッチ）と、外部の電源ベース。属性は容量（L）、ヒーター出力（W）、沸騰の判定温度（°C）。電源ベース→本体の給電と、温度センサー→制御器の計測値のポートを、インタフェース定義で接続する。
2. 状態: ケトルの状態機械（オフ、加熱中、保温）。スイッチで加熱中、判定温度に達したらオフ、空焚きを検知したらオフへ遷移する。
3. 計算: 沸騰までの時間（水量・温度差・ヒーター出力・効率から）の計算を 1 つ書く。
4. 要求: 「1 L の水を 5 分以内に沸かす」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "本体": "body|kettle|jug|vessel",
  "ヒーター": "heat",
  "温度センサー": "temp|sensor|thermostat",
  "制御器": "control",
  "スイッチ": "switch|button",
  "電源ベース": "base|power"
 },
 "external": {},
 "attributes": {
  "容量": "capacity|volume",
  "ヒーター出力": "power",
  "判定温度": "boil|temp|threshold"
 },
 "ports": {
  "給電": "power|supply|mains",
  "計測値": "measur|temp|reading|sens"
 },
 "actions": {},
 "states": {
  "オフ": "off|idle",
  "加熱中": "heat|boil",
  "保温": "warm|keep"
 },
 "calc": {
  "沸騰までの時間": "time|duration"
 },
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
