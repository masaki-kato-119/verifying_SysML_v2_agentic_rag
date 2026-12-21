# satpower: 小型人工衛星の電源サブシステム

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout2/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 電源サブシステム（太陽電池パドル×2、バッテリー、電力制御器（PCU）、配電器（PDU）、電源監視装置）と、外部の搭載機器・地上局（テレメトリ）。
   - 属性: 発電電力（W）、バッテリー容量（Wh）、バス電圧（V）、質量（kg）、放電深度（%）。
   - ポート: パドル→PCU の発電電力、PCU⇔バッテリーの充放電、PDU→搭載機器の給電、電源監視装置→地上局のテレメトリ。インタフェース定義で接続する。
2. 振る舞い: 「電力を管理する」アクション（発電量を計測 → 充放電を決める → 負荷へ配電 → テレメトリを送る）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 電源の状態機械（日照・充電中、日陰・放電中、省電力モード、異常）。バッテリー低電圧で省電力モード、日照で充電中へ遷移。
4. 要求: 3 件以上（例: 放電深度 ≤ 30 %、バス電圧 28 V ± 2 V、日照時の発電電力 ≥ 100 W）。ID・制約・satisfy、1 件は verification。
5. 計算: 日陰時間に必要なバッテリー容量の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "太陽電池パドル": "solar|panel|array|paddle",
  "バッテリー": "batter",
  "PCU": "pcu|power ?control|regulat",
  "PDU": "pdu|distribut",
  "電源監視装置": "monitor|telemetr|sensor"
 },
 "external": {
  "搭載機器": "payload|load|equipment|instrument|subsystem",
  "地上局": "ground|station"
 },
 "attributes": {
  "発電電力": "power|generat",
  "バッテリー容量": "capacity|energy",
  "バス電圧": "voltage|bus",
  "質量": "mass",
  "放電深度": "dod|depth|discharge"
 },
 "ports": {
  "発電電力": "solar|power|generat|energy",
  "充放電": "charg|batter|energy|power",
  "給電": "power|supply|load|distribut",
  "テレメトリ": "telemetr|tlm|status|downlink"
 },
 "actions": {
  "発電量を計測": "measur|sens|monitor",
  "充放電を決める": "charg|decid|determin|manag|regulat",
  "負荷へ配電": "distribut|supply|deliver|load",
  "テレメトリを送る": "telemetr|send|report|downlink"
 },
 "states": {
  "日照・充電中": "sun|charg|daylight|insol",
  "日陰・放電中": "eclipse|discharg|shadow|shade",
  "省電力モード": "safe|low|sav|conserv",
  "異常": "fault|error|anomal|fail"
 },
 "calc": {
  "必要バッテリー容量": "capacity|energy|batter|eclipse"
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
