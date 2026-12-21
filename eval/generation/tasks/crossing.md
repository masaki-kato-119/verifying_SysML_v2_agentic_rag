# crossing: 鉄道の踏切制御装置

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout4/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 踏切制御装置（制御器、列車検知器（接近・通過）、遮断機、警報灯、警報音発生器、障害物検知装置、蓄電池）と、外部の列車・道路利用者・運行管理センター。
   - 属性: 遮断桿の長さ（m）、警報開始から遮断完了までの時間（s）、警報音量（dB）、検知距離（m）、蓄電池容量（Ah）。
   - ポート: 列車検知器→制御器の検知信号、制御器→遮断機・警報灯・警報音の駆動指令、障害物検知装置→制御器の検知信号、制御器→運行管理センターの状態通知。インタフェース定義で接続する。
2. 振る舞い: 「踏切を閉じる」アクション（接近を検知する → 警報を開始する → 遮断機を下ろす → 障害物を確認する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 踏切の状態機械（開放、警報中、遮断中、開放中（上昇）、故障）。接近検知で警報中、通過検知で開放中、検知器の故障で故障へ遷移。
4. 要求: 3 件以上（例: 列車到達の 30 s 以上前に遮断完了、警報音 ≥ 70 dB、停電時も 1 時間動作）。ID・制約・satisfy、1 件は verification。
5. 計算: 必要な検知距離（列車の最高速度と遮断完了までの時間から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "制御器": "control",
  "列車検知器": "detect|sensor|train",
  "遮断機": "barrier|gate|boom",
  "警報灯": "light|lamp|flash",
  "警報音発生器": "sound|bell|buzzer|horn|audio|alarm",
  "障害物検知装置": "obstacle",
  "蓄電池": "batter"
 },
 "external": {
  "列車": "train",
  "道路利用者": "road|vehicle|pedestrian|user",
  "運行管理センター": "center|centre|control|traffic|operation"
 },
 "attributes": {
  "遮断桿の長さ": "length|arm|boom",
  "遮断完了までの時間": "time|duration|delay",
  "警報音量": "volume|sound|db|loud|level",
  "検知距離": "distance|range",
  "蓄電池容量": "capacity|ah|charge"
 },
 "ports": {
  "検知信号": "detect|sens|signal|approach",
  "駆動指令": "command|cmd|drive|control|actuat",
  "障害物": "obstacle|detect",
  "状態通知": "status|notif|report|state"
 },
 "actions": {
  "接近を検知する": "detect|approach|sens",
  "警報を開始する": "alarm|warn|alert|signal",
  "遮断機を下ろす": "lower|barrier|gate|close",
  "障害物を確認する": "obstacle|check|confirm|verif"
 },
 "states": {
  "開放": "open|idle",
  "警報中": "warn|alarm|alert",
  "遮断中": "closed|lowered|down|block",
  "開放中（上昇）": "rais|lift|up|open",
  "故障": "fault|error|fail"
 },
 "calc": {
  "必要な検知距離": "distance|range"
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
