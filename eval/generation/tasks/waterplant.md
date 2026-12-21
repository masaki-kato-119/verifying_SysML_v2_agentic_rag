# waterplant: 小規模浄水場のろ過設備

- 規模: medium
- 区分: heldout
- 出どころ: F2 で新しく書いた

## 課題

SysML v2 テキスト記法（.sysml）で、次の 5 項目を含む中規模モデルを書く。
ファイルは 4 つ以上に分け（例: 定義、構成、振る舞い、要求）、すべて 1 つのフォルダに置く。

1. 構造: 浄水設備（取水ポンプ、凝集沈殿槽、急速ろ過池、塩素注入装置、浄水池、濁度計、残留塩素計、中央監視盤）と、外部の河川（原水）・配水網・運転員。
   - 属性: 処理能力（m³/日）、ろ過速度（m/日）、塩素注入率（mg/L）、浄水池の容量（m³）、濁度の上限（度）。
   - ポート: 河川→取水ポンプの原水、各計器→中央監視盤の計測値、中央監視盤→ポンプ・注入装置の運転指令、浄水池→配水網の送水、運転員⇔中央監視盤の操作・警報。インタフェース定義で接続する。
2. 振る舞い: 「原水を浄化する」アクション（取水する → 凝集・沈殿させる → ろ過する → 消毒する → 水質を確認して送水する）。入出力パラメータとフローを持たせ、perform で割り当てる。
3. 状態: 設備の運転の状態機械（通常運転、逆洗中、高濁度運転、停止、異常）。ろ過池の損失水頭が上限に達したら逆洗中、原水の濁度が上限を超えたら高濁度運転へ遷移。
4. 要求: 3 件以上（例: 浄水の濁度 ≤ 0.1 度、残留塩素 0.1〜1.0 mg/L、処理能力 ≥ 5000 m³/日）。ID・制約・satisfy、1 件は verification。
5. 計算: 必要なろ過面積（処理能力とろ過速度から）の計算を 1 つ。

## 網羅のチェック

```json
{
 "parts": {
  "取水ポンプ": "intake|pump",
  "凝集沈殿槽": "coagul|sediment|settl|floc|clarif",
  "急速ろ過池": "filter",
  "塩素注入装置": "chlor|dos|disinfect",
  "浄水池": "clear ?well|reservoir|storage|tank",
  "濁度計": "turbid",
  "残留塩素計": "residual|chlor.*(meter|sensor|analy)",
  "中央監視盤": "scada|monitor|control"
 },
 "external": {
  "河川": "river|raw|source",
  "配水網": "distribut|network|supply",
  "運転員": "operator"
 },
 "attributes": {
  "処理能力": "capacity|throughput|flow",
  "ろ過速度": "rate|speed|velocity",
  "塩素注入率": "chlor|dos",
  "浄水池の容量": "volume|capacity",
  "濁度の上限": "turbid"
 },
 "ports": {
  "原水": "raw|water|intake",
  "計測値": "measur|sens|reading|data",
  "運転指令": "command|cmd|control|drive",
  "送水": "supply|distribut|treated|water|deliver",
  "操作・警報": "alarm|alert|operat|ui|hmi"
 },
 "actions": {
  "取水する": "intake|draw|pump",
  "凝集・沈殿させる": "coagul|sediment|settl|floc|clarif",
  "ろ過する": "filter",
  "消毒する": "disinfect|chlor",
  "水質を確認して送水する": "check|verif|quality|supply|deliver|send"
 },
 "states": {
  "通常運転": "normal|operat|running",
  "逆洗中": "backwash|wash",
  "高濁度運転": "turbid|high",
  "停止": "stop|idle|shutdown",
  "異常": "fault|error|abnormal|alarm"
 },
 "calc": {
  "必要なろ過面積": "area"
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
