# ebike: 電動アシスト自転車

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout2/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 自転車（フレーム、モーター、バッテリー、コントローラ、トルクセンサー、速度センサー、表示器）と、外部の乗り手・充電器。
   - 属性: 質量（kg）、モーター定格出力（W）、バッテリー容量（Wh）、定格電圧（V）、最高アシスト速度（km/h）。
   - ポート: センサー→コントローラの計測値、コントローラ→モーターの出力指令、充電器→バッテリーの給電、表示器⇔コントローラの表示・操作。インタフェース定義で接続する。
2. 振る舞い: 「走行をアシストする」アクション（踏力と速度を計測 → アシスト比を決める → モーター出力を制御 → 残量を表示）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: アシストの状態機械（停止、アシスト中、アシスト停止（速度超過）、充電中、故障）。速度超過でアシスト停止、電池切れで停止へ遷移。
4. 要求: 3 件以上（例: 24 km/h を超えたらアシストしない、総質量 ≤ 25 kg、航続距離 ≥ 60 km）。ID・制約・satisfy、1 件は verification。
5. 計算: 航続距離（容量と消費率から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "フレーム": "frame",
  "モーター": "motor",
  "バッテリー": "batter",
  "コントローラ": "control",
  "トルクセンサー": "torque",
  "速度センサー": "speed",
  "表示器": "display|hmi|panel"
 },
 "external": {
  "乗り手": "rider|cyclist|user",
  "充電器": "charger"
 },
 "attributes": {
  "質量": "mass",
  "モーター定格出力": "power",
  "バッテリー容量": "capacity|energy",
  "定格電圧": "voltage",
  "最高アシスト速度": "speed"
 },
 "ports": {
  "計測値": "measur|sens|torque|speed|reading",
  "出力指令": "command|cmd|drive|motor|assist",
  "給電": "power|charg|energy",
  "表示・操作": "display|hmi|ui|operat|status"
 },
 "actions": {
  "踏力と速度を計測": "measur|sens",
  "アシスト比を決める": "ratio|assist|determin|decide|comput",
  "モーター出力を制御": "control|drive|motor",
  "残量を表示": "display|show|report|indicat"
 },
 "states": {
  "停止": "stop|off|idle",
  "アシスト中": "assist",
  "アシスト停止": "overspeed|cutoff|suspend|limit|speed",
  "充電中": "charg",
  "故障": "fault|error|fail"
 },
 "calc": {
  "航続距離": "range|distance"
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
