# windturbine: 風力発電機のピッチ制御

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout4/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 風力発電機（ロータ、ブレード 3 枚、ピッチ駆動装置、ナセル、発電機、風速計、ピッチ制御器、ブレーキ）と、外部の送電網・遠隔監視センター。
   - 属性: 定格出力（MW）、ロータ直径（m）、定格風速（m/s）、カットアウト風速（m/s）、ピッチ角の範囲（°）。
   - ポート: 風速計→ピッチ制御器の計測値、ピッチ制御器→ピッチ駆動装置の角度指令、発電機→送電網の電力、制御器⇔遠隔監視センターの状態・指令。インタフェース定義で接続する。
2. 振る舞い: 「出力を調整する」アクション（風速を計測する → 目標出力を決める → ピッチ角を計算する → ブレードを駆動する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 運転の状態機械（停止、起動中、部分負荷運転、定格運転、強風停止）。風速がカットアウトを超えたら強風停止、定格風速で定格運転へ遷移。
4. 要求: 3 件以上（例: カットアウト風速 25 m/s で 10 s 以内にフェザリング、定格出力の ±5 % に保つ、ピッチ角速度 ≤ 10 °/s）。ID・制約・satisfy、1 件は verification。
5. 計算: 風車の出力（空気密度・受風面積・風速・出力係数から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "ロータ": "rotor|hub",
  "ブレード": "blade",
  "ピッチ駆動装置": "pitch.*(drive|actuat)|actuat|drive",
  "ナセル": "nacelle",
  "発電機": "generator",
  "風速計": "anemometer|wind.*sens|sensor",
  "ピッチ制御器": "control",
  "ブレーキ": "brake"
 },
 "external": {
  "送電網": "grid",
  "遠隔監視センター": "monitor|scada|center|centre|remote"
 },
 "attributes": {
  "定格出力": "power|rated",
  "ロータ直径": "diameter|radius",
  "定格風速": "speed|wind",
  "カットアウト風速": "cut",
  "ピッチ角の範囲": "angle|pitch"
 },
 "ports": {
  "計測値": "measur|wind|speed|sens|reading",
  "角度指令": "pitch|angle|command|cmd",
  "電力": "power|electric|energy",
  "状態・指令": "status|command|monitor|scada|remote"
 },
 "actions": {
  "風速を計測する": "measur|wind|sens",
  "目標出力を決める": "target|power|determin|decid|setpoint",
  "ピッチ角を計算する": "pitch|angle|comput|calc",
  "ブレードを駆動する": "drive|blade|actuat|apply"
 },
 "states": {
  "停止": "stop|idle|parked|off",
  "起動中": "start",
  "部分負荷運転": "partial|below|load",
  "定格運転": "rated|full",
  "強風停止": "storm|high|cut|feather|shutdown|wind"
 },
 "calc": {
  "風車の出力": "power|output"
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
