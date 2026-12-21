# trafficlight: 交差点の歩行者用押しボタン信号

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: 信号機システム（制御器、車両用信号灯、歩行者用信号灯、押しボタン）。属性は青の時間（s）と黄の時間（s）。押しボタン→制御器の要求と、制御器→各信号灯の点灯指令のポートを、インタフェース定義で接続する。
2. 状態: 制御器の状態機械（車両青、車両黄、車両赤・歩行者青、歩行者青点滅）。押しボタンの要求で車両黄へ、時間の経過で順に遷移し、歩行者青点滅の後は車両青へ戻る。
3. 要求: 「車両黄は 3 s 以上」と「歩行者青は 10 s 以上」を ID 付きで書き、制約で形式化し、satisfy を書く。

## 網羅のチェック

```json
{
 "parts": {
  "制御器": "control",
  "車両用信号灯": "vehicle|car|traffic",
  "歩行者用信号灯": "pedestrian|walk",
  "押しボタン": "button"
 },
 "external": {},
 "attributes": {
  "青の時間": "green",
  "黄の時間": "yellow|amber"
 },
 "ports": {
  "要求": "request|button|press|call",
  "点灯指令": "command|cmd|light|lamp|signal|aspect"
 },
 "actions": {},
 "states": {
  "車両青": "green|vehiclego|carsgo",
  "車両黄": "yellow|amber",
  "歩行者青": "walk|pedestrian",
  "歩行者青点滅": "flash|blink"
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
