# law-lean 語法清單

給參考用：法條怎麼寫成規則、Lean 核心有什麼。

## 規則 JSON 格式

```json
{
  "law": "民法", "article": "184", "para": 1, "sent": 1,
  "kind": "obligation",
  "condition": {"type": "and", "a": {"type": "fact", "id": "故意"}, "b": {"type": "fact", "id": "不法侵害他人權利"}},
  "effect": "負損害賠償責任",
  "effectText": "故意或過失不法侵害他人權利者，負損害賠償責任",
  "exceptionText": "但有反證者，不在此限",
  "exceptionFacts": ["但有反證者，不在此限"],
  "priority": 0
}
```

條件樹 type：`always` 無條件、`fact` 事實、`and` 且、`or` 或、`not` 非。

## 五種類 kind

| kind | 中文 | 判斷 |
|---|---|---|
| obligation | 義務 | 應、須、負責任 |
| prohibition | 禁止 | 不得、禁止、僅得上限 |
| permission | 許可 | 得＋事實行為、無須、不負責任 |
| power | 權能 | 得＋法律行為：請求、解除、聲請、召集、解散、撤回、讓與、主張、行使、拍賣、提存、減輕、免除、申請、催告、除去、終止、辭任、解任、指定、承認、追認、禁止、處分、限制、否認、提起、回贖、拋棄、扣減、選定、調整、設定 |
| constitutive | 構成性 | 定義、門檻、無效、視為、推定、準用之、亦同、應以同意/過半數、喪失權利、應繼分歸屬、特留分 |

## 但書與例外（優先 if）

但書「但……」和例外「除……外」先檢查，成立就撤銷主規則。
抽取器存進 `exceptionText` 和 `exceptionFacts`，求值器優先處理。

## Lean 核心模組

- `LawLean/Core/Date.lean`：曆法、期間計算（民法 119-124）
- `LawLean/Core/Time.lean`：雙時間軸、從舊從輕
- `LawLean/Core/Fact.lean`：事實狀態、舉證責任、推定/擬制
- `LawLean/Core/Norm.lean`：RuleId、NormKind 五種、Expr AST、Registry
- `LawLean/Core/Eval.lean`：可廢止求值 evaluate，輸出結論/適用/撤銷/競合
- `LawLean/Core/Interpretation.lean`：解釋方法
- `LawLean/Core/Review.lean`：比例原則四步驟
- `LawLean/Ledger/`：憲判效力帳本
- `LawLean/Procedure/`：程序門檻、事實凍結
- `LawLean/Expert/`：種子規則庫、民法總則確認版

## 求值語意

觸發 → 例外撤銷 → 優先序 → 同優先序多效果回報 conflicts，結論為 none。
JS 求值器與 Lean 一致，差別測試 500 案件四項不一致 0（pipeline/differential.py）。

## 資料

- 民法規則：docs/rules.json（2,500 條）
- 全量分片：docs/shards/（118 片，601,904 條，manifest.json 索引）
- 憲判：pipeline/data/cons_all.json（60 筆）
- 大法庭：pipeline/data/grand_chamber_list.json（65 筆）
