# 生成の評価: loop_claude_sonnet

- 書き手: claude-subagent claude-sonnet-5-6
- Pilot: フォルダごとに検証（validate_sysml に directory を渡したときと同じ）。エラーは構文エラーを含む数
- 網羅: 課題の「網羅のチェック」の項目のうち、モデルにあるものの割合
- 意味の誤り: verify_literal（検証の判定がリテラル）、exhibit_unbound（状態機械の入力が未接続）、boundary_bypass（境界ポートを経ない接続）、inherited_name（継承名の再宣言）

## まとめ

| 区分 | 課題 | Pilot エラー 0 | 構文エラー 0 | Pilot エラー計 | 網羅 | 検証リテラル | 入力未接続 | 境界の迂回 | 継承名 | トークン |
|---|---|---|---|---|---|---|---|---|---|---|
| dev | 3 | 3 / 3 | 3 / 3 | 0 | 99% | 0 | 0 | 0 | 0 | 204043 |
| held-out | 10 | 10 / 10 | 10 / 10 | 0 | 98% | 0 | 0 | 0 | 0 | 653037 |
| 全体 | 13 | 13 / 13 | 13 / 13 | 0 | 98% | 0 | 0 | 0 | 0 | 857080 |

## 課題ごと

| 課題 | 規模 | 区分 | ファイル | Pilot エラー（構文） | チェッカー エラー / 警告 | 網羅 | 検証リテラル | 入力未接続 | 境界の迂回 | 継承名 | 往復 | トークン | 秒 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| agv | medium | dev | 4 | 0（0） | 0 / 5 | 97% | 0 | 0 | 0 | 0 | 2（done） | 68831 | 157.4 |
| coffee | medium | dev | 4 | 0（0） | 0 / 0 | 100% | 0 | 0 | 0 | 0 | 1（done） | 69140 | 152.2 |
| evcharger | medium | heldout | 4 | 0（0） | 0 / 0 | 100% | 0 | 0 | 0 | 0 | 2（done） | 66544 | 180.3 |
| hairdryer | small | heldout | 2 | 0（0） | 0 / 3 | 100% | 0 | 0 | 0 | 0 | 1（done） | 63145 | 115.4 |
| incubator | medium | heldout | 4 | 0（0） | 0 / 0 | 98% | 0 | 0 | 0 | 0 | 2（done） | 70055 | 193.4 |
| kettle | small | dev | 2 | 0（0） | 0 / 3 | 100% | 0 | 0 | 0 | 0 | 1（done） | 66072 | 134.9 |
| parkingtower | medium | heldout | 4 | 0（0） | 0 / 0 | 95% | 0 | 0 | 0 | 0 | 1（done） | 66273 | 132.0 |
| petfeeder | small | heldout | 2 | 0（0） | 0 / 2 | 95% | 0 | 0 | 0 | 0 | 1（done） | 60749 | 60.3 |
| ricecooker | small | heldout | 2 | 0（0） | 0 / 4 | 95% | 0 | 0 | 0 | 0 | 1（done） | 61765 | 76.5 |
| sprinkler | small | heldout | 2 | 0（0） | 0 / 8 | 100% | 0 | 0 | 0 | 0 | 3（done） | 65997 | 146.2 |
| ticketgate | small | heldout | 2 | 0（0） | 0 / 7 | 100% | 0 | 0 | 0 | 0 | 1（done） | 62394 | 90.1 |
| tramdoor | medium | heldout | 4 | 0（0） | 0 / 0 | 100% | 0 | 0 | 0 | 0 | 1（done） | 66734 | 140.2 |
| waterplant | medium | heldout | 4 | 0（0） | 0 / 0 | 95% | 0 | 0 | 0 | 0 | 2（done） | 69381 | 162.9 |
