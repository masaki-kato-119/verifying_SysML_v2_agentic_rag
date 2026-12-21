# garagedoor: 電動ガレージシャッター

- 規模: small
- 区分: dev
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の内容を含む小規模モデルを書く。
ファイルは 2 つに分け（例: 構造と、振る舞い・要求）、どちらも 1 つのフォルダに置く。

1. 構造: シャッター装置（シャッター、モーター、制御器、障害物センサー、リモコン受信機、上限・下限スイッチ）と、外部のリモコン。属性は開閉時間（s）とシャッターの高さ（m）。リモコン→リモコン受信機の操作信号と、制御器→モーターの駆動指令のポートを、インタフェース定義で接続する。
2. 状態: シャッターの状態機械（閉、上昇中、開、下降中）。下降中に障害物を検知したら上昇中へ戻る。上限・下限スイッチで停止する。
3. 要求: 「障害物を検知したら 0.5 s 以内に反転する」を ID 付きで書き、制約で形式化し、satisfy を書く。verification で検証する。

## 網羅のチェック

```json
{
 "parts": {
  "シャッター": "shutter|door|curtain",
  "モーター": "motor",
  "制御器": "control",
  "障害物センサー": "obstacle|safety|photo|beam",
  "リモコン受信機": "receiv",
  "上限・下限スイッチ": "limit|switch",
  "リモコン": "remote|transmit"
 },
 "external": {},
 "attributes": {
  "開閉時間": "time|duration",
  "高さ": "height"
 },
 "ports": {
  "操作信号": "remote|signal|command|button|rf",
  "駆動指令": "drive|motor|command|cmd"
 },
 "actions": {},
 "states": {
  "閉": "closed",
  "上昇中": "opening|rising|up",
  "開": "open",
  "下降中": "closing|lowering|down"
 },
 "calc": {},
 "counts": {
  "interface_def": 1,
  "transition": 4,
  "requirement": 1,
  "requirement_id": 1,
  "constraint": 1,
  "satisfy": 1,
  "verification": 1
 }
}
```
