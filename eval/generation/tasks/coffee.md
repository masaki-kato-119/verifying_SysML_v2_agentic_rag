# coffee: 家庭用全自動コーヒーマシン

- 規模: medium
- 区分: dev
- 出どころ: sysml_models/eval/heldout2/SPECS.md

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: マシン（水タンク、ポンプ、ヒーター、グラインダー、抽出ユニット、制御基板、操作パネル）と、外部の利用者・給電コンセント。
   - 属性: 質量（kg）、水タンク容量（L）、ヒーター出力（W）、抽出圧力（bar）、抽出温度（°C）。
   - ポート: 操作パネル⇔制御基板の指令・表示、制御基板→ポンプ・ヒーター・グラインダーの駆動指令、コンセント→マシンの給電、タンク→ポンプの給水。インタフェース定義で接続する。
2. 振る舞い: 「コーヒーを淹れる」アクション（豆を挽く → 湯を沸かす → 抽出する → 抽出完了を通知する）。入出力パラメータとフローを持たせ、各機能を構造に割り当てる（perform）。
3. 状態: マシンの状態機械（待機、予熱中、抽出中、洗浄中、エラー）。水切れでエラー、抽出完了で待機へ遷移。
4. 要求: 3 件以上（例: 抽出温度 90〜96 °C、1 杯の抽出時間 ≤ 60 s、待機電力 ≤ 1 W）。ID を付け、制約で形式化し、satisfy を書く。1 件は verification で検証する。
5. 計算: 予熱時間（ヒーター出力と水量から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "水タンク": "tank|reservoir",
  "ポンプ": "pump",
  "ヒーター": "heat|boiler",
  "グラインダー": "grind|mill",
  "抽出ユニット": "brew|extract",
  "制御基板": "control|board|ecu",
  "操作パネル": "panel|ui|interface|display"
 },
 "external": {
  "利用者": "user|person|operator|customer",
  "給電コンセント": "outlet|socket|mains|supply|grid"
 },
 "attributes": {
  "質量": "mass",
  "水タンク容量": "capacity|volume",
  "ヒーター出力": "power",
  "抽出圧力": "pressure",
  "抽出温度": "temp"
 },
 "ports": {
  "指令・表示": "command|cmd|display|ui|panel|select",
  "駆動指令": "drive|control|actuat|motor",
  "給電": "power|supply|energy",
  "給水": "water|fluid|flow"
 },
 "actions": {
  "豆を挽く": "grind",
  "湯を沸かす": "heat|boil",
  "抽出する": "brew|extract",
  "抽出完了を通知する": "notif|report|complet|signal"
 },
 "states": {
  "待機": "idle|standby|ready",
  "予熱中": "preheat|heat|warm",
  "抽出中": "brew|extract",
  "洗浄中": "clean|rins|wash",
  "エラー": "error|fault"
 },
 "calc": {
  "予熱時間": "heat|warm|time"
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
