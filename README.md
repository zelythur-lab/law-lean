# law-lean

把台灣法律形式化成一套可驗證的系統。不只驗邏輯推論，
事實認定、文字解釋、價值取捨、程序、裁判見解五塊都要形式化：
人的判斷變參數，參數外全驗證。

核心是深層嵌入：法條與裁判見解是餵給可廢止求值器的資料，
不是淺層的 Lean 命題；Lean kernel 不動，驗的是求值器的性質
（例外必優先、結果確定、程序門檻未過不得進入實體求值）
與每個具體案件的求值結果。完整架構見 [PLAN.md](PLAN.md)。

## 專案結構

```text
LawLean/
  Core/
    Date.lean            曆法地基：閏年、逐日加減、星期、休息日順延
    Time.lean            雙時間軸快照、版本、時刻期間、從舊從輕
    Fact.lean            事實維度、舉證責任、證明標準、推定/擬制、證據閘門
    Norm.lean            規則 IR：規範種類（義務/禁止/許可/權能/構成性）、
                         構成要件表達式、RuleID 註冊表驗證
    Eval.lean            可廢止求值器：例外撤銷原則、競合回報、爭點清單
    Interpretation.lean  解釋參數、可能文義界線、一致性、敏感度分析
    Review.lean          比例原則管線、必要性對有限替代集合、平等權審查
  Ledger/
    Ledger.lean          覆寫/效力帳本：憲判效力種類、定期失效、大法庭、
                         事實區辨、見解套進求值環境
  Procedure/
    Procedure.lean       程序前置環境：門檻、事實凍結表、狀態圖
  Pipeline/
    Draft.lean           AI 抽取緩衝層：草稿、反向翻譯、差別測試、准入門檻
  Laws/
    CivilCodePeriod.lean 民法第 119–124 條期間計算（第一部落地法條）
pipeline/
  build_db.py            全國法規資料庫開放資料 -> SQLite + articles.jsonl
colab/
  law_db.ipynb           Colab 筆記本：掛 Colab 跑資料庫建置
```

具體案件寫成 `example`，`lake build` 時由 kernel 逐一驗算，
包含阻卻違法撤銷傷害罪原則的可廢止種子案件。

## 建置

需要 Lean 4.37.1（見 `lean-toolchain`），無外部依賴（不用 Mathlib）。

```sh
lake build
```

## 法規資料庫（Colab）

開 `colab/law_db.ipynb` 依序執行，或本機直接跑：

```sh
python3 pipeline/build_db.py            # 法律 + 命令全抓
python3 pipeline/build_db.py --law-only # 只抓法律
```

資料來源是全國法規資料庫開放資料（政府資料開放授權條款第 1 版），
產出 SQLite（法規/條文表）與 `articles.jsonl`，
後者是 AI 抽取管線的輸入：條文抽成草稿規則後，
要過反向翻譯核對、差別測試、人工確認才能進註冊表。
