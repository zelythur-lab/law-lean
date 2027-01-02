# law-lean 補充說明與技術手冊（GUIDE）

本檔補齊 [README.md](README.md)、[PLAN.md](PLAN.md)、[SYNTAX.md](SYNTAX.md) 與 [FLOW.md](FLOW.md) 裡「有寫到名字或實作在程式裡，但還沒講清楚」的概念、資料結構、腳本職責與誠實邊界。

所有敘述皆對照 2027-01-02 的實際程式碼與資料檔案；尚未接線或僅建置骨架的部分會明確標註。

---

## 目錄

1. [為什麼不能直接把法條寫成 Lean 命題？](#1-為什麼不能直接把法條寫成-lean-命題)
2. [可廢止求值器 `evaluate` 到底怎麼跑](#2-可廢止求值器-evaluate-到底怎麼跑)
3. [依賴反轉、`Registry` 與「兩套 `RuleId`」](#3-依賴反轉registry-與兩套-ruleid)
4. [事實維度拆分（為什麼不是只有 true / false）](#4-事實維度拆分為什麼不是只有-true--false)
5. [曆法地基與雙時間軸](#5-曆法地基與雙時間軸)
6. [開放結構詞彙、解釋參數與審查管線](#6-開放結構詞彙解釋參數與審查管線)
7. [程序前置環境（不是壓在實體法上面的一層）](#7-程序前置環境不是壓在實體法上面的一層)
8. [效力帳本：憲判字、釋字、大法庭與修法狀態](#8-效力帳本憲判字釋字大法庭與修法狀態)
9. [最重要的誤區：`exceptionText` 不等於 `exceptions`](#9-最重要的誤區exceptiontext-不等於-exceptions)
10. [信任分級、`LawLean/Expert/` 四檔差別與非人工初篩](#10-信任分級lawleanexpert-四檔差別與非人工初篩)
11. [資料管線全腳本、`shards` 新舊差別與自動化](#11-資料管線全腳本shards-新舊差別與自動化)
12. [網站 7 頁各自做什麼](#12-網站-7-頁各自做什麼)
13. [已實作、已建模未接線、刻意不做](#13-已實作已建模未接線刻意不做)
14. [本機重現指令與環境注意事項](#14-本機重現指令與環境注意事項)

---

## 1. 為什麼不能直接把法條寫成 Lean 命題？

一般數學邏輯是**單調（monotonic）**的：如果你證出 `P → Q`，之後再多加一個前提 `R`，`P ∧ R → Q` 仍然必然成立。

法律不是這樣：
- 原則（民法第 184 條第 1 項）：「故意或過失不法侵害他人權利 → 負損害賠償責任」。
- 新增事實（刑法第 23 條）：「出於正當防衛」。
- 結果不是「賠償責任＋不罰同時成立」，而是**原本的賠償結論被撤銷**。

如果用「淺層嵌入（shallow embedding）」把法條直接寫成一般 Lean 定理，補上但書或阻卻違法事由就會推出矛盾。所以 law-lean 採用**深層嵌入（deep embedding）**：
- 法條是**純資料**（`Rule`：條件 AST、效果字串、優先序、例外清單、版本）。
- 推論是**統一的可廢止求值函數**（`evaluate : Registry → Env → EvalResult`）。
- Lean kernel 驗證的是「求值器的性質」與「具體案件的求值結果」，而不是把全法典硬證成一個巨大命題集。

---

## 2. 可廢止求值器 `evaluate` 到底怎麼跑

對應實作：`LawLean/Core/Eval.lean`（Lean）、`docs/trial.html`（JS 鏡像，差別測試腳本在 `pipeline/differential.py`）。

步驟依序為：

1. **版本過濾**：只保留 `rule.version.activeOn env.snapshot.conductDate` 為 `true` 的規則（看的是**行為時**）。
2. **觸發檢查**：對每條規則計算 `evalExpr env rule.condition`。
   - `fact id`：在 `env.facts` 找得到且 `status == .proved` 才為真（**`unknown` 與 `disproved` 都是 `false`**）。
   - `param id`：在 `env.params` 找對應布林值，未宣告預設 `false`。
   - `always` 恆真、`never` 恆假；`not` / `and` / `or` 依布林運算。
   - 註：網頁版 `trial.html` 為了避免所有無條件定義條文洗版，試算觸發時會額外跳過 `condition.type === "always"` 的草稿規則。
3. **例外撤銷（defeated）**：若某已觸發規則 `r` 的 `r.exceptions` 中有任何一個 `RuleId` **同時也在已觸發清單裡**，`r` 就被標記為 `defeated`（撤銷），不參與後續結論競爭。
4. **優先序競合**：
   - 在未被撤銷的 `applied`（surviving）規則中取最大 `priority`（初始值 `0`）。
   - 只看等於 `maxPriority` 的最高優先序規則，對其 `effect` 去重（`dedup`）。
   - 若唯一效果只有 **1 個**：`conclusion = some effect`，`conflicts = []`。
   - 若有 **2 個以上不同效果**：系統**不硬選**，`conclusion = none`，並把全部效果放進 `conflicts`。
5. **爭點回報**：
   - `unknownFacts`：從存活規則條件依賴的 `factDeps` 中，找出狀態為 `.unknown` 的事實。
   - `decidingParams`：存活規則條件依賴的所有 `paramDeps`（去重）。

---

## 3. 依賴反轉、`Registry` 與「兩套 `RuleId`」

- **為什麼法條模組不互相 `import`**：法律條文充滿互引與準用（例如 A 準用 B、B 的例外指向 A）。如果在 Lean 裡讓法條模組彼此 `import`，會形成循環依賴導致編譯卡死。
- **解法（依賴反轉）**：所有法條只存成純規則資料放進 `Registry`，用 `RuleId` 字串座標指向彼此，求值時由統一的 `evaluate` 查表組裝。
- **`Registry.valid` 檢查兩件事**：
  1. `danglingRefs`：有沒有任何 `exceptions` 指向註冊表裡不存在的 `RuleId`。
  2. `duplicateIds`：有沒有重複的 `RuleId`。
  - 注意：`Registry.valid` 只保證引用與索引結構乾淨，**不保證**條件切分與原文語意忠實（那是 `Pipeline/Draft.lean` 與人工審查的工作）。
- **容易混淆的兩套 `RuleId`**：
  - `LawLean.Core.Norm.RuleId`：通用結構 `{ law : String, article : String, paragraph : Option Nat }`，可表達任意部法典。
  - `LawLean.Laws.CivilCodePeriod.RuleId`：最早做的垂直切片閉集合列舉（`civil119`–`civil124`），只在民法期間計算模組內使用，讓編譯期就能擋掉不存在的條號。

---

## 4. 事實維度拆分（為什麼不是只有 true / false）

定義在 `LawLean/Core/Fact.lean`。實務訴訟裡「沒證明」不等於「已證明不存在」，所以把不同維度拆開：

| 維度 | 型別 / 欄位 | 說明 |
|---|---|---|
| 認定結果 | `FactStatus`: `proved` / `disproved` / `unknown` | **只有 `unknown`（真偽不明 / non liquet）**會觸發客觀舉證責任 `burdenDecides` 分配敗訴風險；`disproved` 是已確定不存在，不觸發舉證責任 |
| 證明標準 | `ProofStandard`: `preponderance` / `clearAndConvincing` / `beyondReasonableDoubt` | 分別對應民事優勢證據、部分民事或行政中間標準、刑事超越合理懷疑 |
| 舉證歸屬 | `BurdenBearer`: `claimant` / `respondent` / `court` | 主張者、相對人、法院職權 |
| 推定與擬制 | `Presumption`: `none` / `rebuttable` / `irrebuttable` / `fiction` | **推定**是舉證規則（可反駁／不可反駁）；**擬制**（「視為」）是直接改寫事實的實體規則 |
| 自認 vs 自白 | `admitted : Bool` / `confessed : Bool` | 民事自認（註記家事或職權探知事件排除效力）與刑事自白（受補強法則拘束，不能單獨證明）分開標記 |
| 證據能力閘門 | `Evidence.admissible` + `usableEvidence` | 違法取證排除、傳聞法則等前置閘門；未過閘門的證據不進事實認定 |
| 主體動態屬性 | `Subject` / `SubjectState` | 行為能力、監護宣告、法人解散帶生效日 `asOf`，不當成寫死不變的型別 |

> **目前實作邊界**：`LawLean/Core/Eval.lean` 的 `evaluate` 目前只讀取 `FactStatus.proved` 與 `unknownDependencies`；`usableEvidence`、`presumption`、`admitted`、`confessed`、`SubjectState` 與 `ProofStandard` 的自動運算閘門**尚未接入 `evaluate`**。

---

## 5. 曆法地基與雙時間軸

### 曆法地基（`LawLean/Core/Date.lean` 與 `Laws/CivilCodePeriod.lean`）
- 實作民法第 119–124 條期間計算（國曆，含閏年規則）。
- `addDays` 刻意用逐日遞迴而非序號公式，目的是讓 `addDays_add` 等性質能直接用歸納法證明。
- `daysFromCivil`（Howard Hinnant 演算法）**只用來算星期**，不參與期間計算本體。
- 休息日順延 `shiftPastRest`（民法第 122 條）：因為「哪天算國定假日／紀念日」是外部公告資料，所以用參數 `isRest : Date → Bool` 傳入（預設範例只認星期日），並設 `fuel` 遞迴上限（`applyRestDayShift` 設 `31`）確保 Lean 終止性檢查通過。
- **待查證爭點（程式註解已標明）**：民法第 124 條年齡計算中，**2 月 29 日出生者在非閏年何時滿歲**（2/28 或 3/1）？目前 `ageOn` 實作採 **3/1** 滿歲，日後接裁判見解再定。
- **未實作**：`PeriodUnit.hours`（民法第 120 條第 1 項以時定期間）在 `CivilCodePeriod.periodEnd` 回傳 `none`；時刻版加減函數 `addHours` 已寫在 `Core/Time.lean`，尚未串進 `periodEnd`。

### 雙時間軸（`LawLean/Core/Time.lean`）
- `Snapshot` 包含兩個獨立日期：
  - `conductDate`（**行為時**）：決定當時哪一版法規有效（`Version.activeOn`）。
  - `judgmentDate`（**裁判時**）：決定裁判時法院已知哪些判決見解（`Ledger.activeFor`）。
- 刑法第 2 條「從舊從輕」抽象為 `mostFavorable better conductResult judgmentResult`：「哪種結果對行為人更有利」由呼叫端傳入比較函數 `better`，不寫死。

---

## 6. 開放結構詞彙、解釋參數與審查管線

### 文字解釋參數（`LawLean/Core/Interpretation.lean`）
法律條文常見「情節重大」「合理期限」等開放結構詞彙，系統不假裝能自動判定，而是抽成 `InterpretationParam`（帶 `value`、`withinLiteralBounds`、`methods`、`factors`）：
- **解釋方法不是線性通關**：`literal`（文義）、`systematic`（體系）、`historical`（歷史）、`purposive`（目的）是平行互參清單；文義的角色是**外圍界線**，不是第一關。
- `literalBoundViolations`：刑法罪刑法定下，不利被告的解釋不得越過可能文義界線（禁止類推）。
- `inconsistentTerms`：同一案件裡同一個詞彙不能一下填 `true`、一下填 `false`。
- `outcomeDependsOn`：把某個參數 `true ↔ false` 翻面重跑 `evaluate`，若結論改變，代表這個詞就是決定勝負的關鍵爭點。

### 價值取捨與審查管線（`LawLean/Core/Review.lean`）
- 定義五種審查管線名稱：`proportionality`（比例原則）、`equality`（平等權）、`clarity`（法律明確性）、`legitimateExpectation`（信賴保護）、`legalReservation`（層級化法律保留）。
- **目前有結構實作的是比例原則與平等權**；其餘三套只有列舉名稱，尚待補齊結構。
- **不偽量化權重**：憲法權利沒有全域固定分數。`ProportionalityReview` 只驗證「四步齊全、每步 `passed = true`、且每步都有非空理由 `reason`」；`firstFailure` 會回報第一個沒過的步驟索引（0 起算）。
- **必要性（最小侵害）只在有限替代集合比較**：`necessityHolds` 檢查所選手段的宣告侵害程度 `intrusion` 是否不大於集合中任一同樣能達成目的（`achievesAim = true`）的替代方案。

---

## 7. 程序前置環境（不是壓在實體法上面的一層）

定義在 `LawLean/Procedure/Procedure.lean`。

- `GateCheck` 四項門檻：`jurisdiction`（管轄）、`standing`（當事人適格）、`timely`（期間內，呼叫 `CivilCodePeriod` 含休息日順延）、`noResJudicata`（無既判力阻擋）。
- `evaluateWithProcedure`：任一門檻沒過直接回 `none`（程序駁回，不進實體求值）。
- `FrozenFacts`：既判力／失權效凍結的事實會**覆寫**環境中同 ID 的未定事實。
- `Stage` 狀態轉移表 `canTransition` 包含迴圈：`appeal → remand → merits`（發回更審會跳回實體審理，不是直線箭頭）。

---

## 8. 效力帳本：憲判字、釋字、大法庭與修法狀態

定義在 `LawLean/Ledger/Ledger.lean`，資料存於 `pipeline/data/` 與 `docs/`。

- **DAG 而非單線鏈**：`LedgerEntry.supersedes` 記錄變更／推翻哪些舊見解 ID，因此見解演變是有向無環圖（DAG）。`Ledger.activeFor` 會排除尚未作成（`decidedOn > judgmentDate`）及已被推翻的條目。
- **2019 大法庭後無舊制判例**：一般裁判（`supremeCourt`、`lowerCourt`）靠 `distinguishingFacts`（事實區辨）標註適用範圍，不會直接改寫全域規則。
- **憲法宣告四種效力**（`ConstitutionalEffect`）：立即失效（`immediateInvalid`）、定期失效＋逾期轉換（`deferredInvalid deadline fallback`，例如釋字 748 逾期未立法時「準用民法婚姻章規定」）、警告性宣告（`warning`）、合憲性解釋（`conformingInterpretation`）。
- **資料檔案與明確邊界**：
  - `pipeline/data/cons_all.json`（同步至 `docs/cons_all.json`）：憲判字 **60 筆**主文結構化。
  - `pipeline/data/grand_chamber_list.json`（同步至 `docs/grand_chamber_list.json`）：最高法院大法庭統一見解裁判 **65 筆**。
  - `pipeline/data/shizi_list.json`：大法官解釋舊制釋字 **1–813 號**（共 813 筆），由 `pipeline/fetch_shizi.py` 自全國法規資料庫司法解釋清單抓取。**注意：只有解釋文（主文）與日期，不含理由書**（理由書不在清單頁）。
- **定期失效修法追蹤（`pipeline/amendment_status.py`）**：
  - 解析 `.lawdb/law.db` 的法規沿革欄位 `history`，逐條比對判決日後該條是否修正，直接寫回 `docs/ledger.html` 與 `docs/index.html`。
  - 期限日依民法第 120、121 條計算（始日不算入，以相當日前一日為末日；2/29 宣告遇平年無相當日照但書處理）。
  - 無條號標的（例如辦法附表）會保留人工核對狀態，不會被自動腳本覆蓋。
- **接線現況**：`Ledger.applyToEnv` 在 Lean 端已完成並編譯通過，但網站 `trial.html` 的「比對憲判效力帳本」目前只做 `cons_all.json` 的 `targets` 條號文字提醒，**尚未自動覆寫 JS 求值器環境參數**。

---

## 9. 最重要的誤區：`exceptionText` 不等於 `exceptions`

在規則 JSON（`docs/rules.json`、`docs/shards-full/`）裡有兩個名稱很像的欄位，意義完全不同：

| 欄位 | 型別 | 求值器會不會自動撤銷主規則？ | 現況（2027-01-02） |
|---|---|---|---|
| `exceptionText` / `exceptionFacts` | 字串／字串陣列 | **不會**（只是抽取器切出來的但書／「除…外」原文文字，用來提醒人與防止條件翻反） | `docs/rules.json` 有 **455 條** |
| `exceptions` | `RuleId` 陣列（例如 `[{"law":"刑法","article":"23"}]`） | **會**（觸發時優先撤銷主規則，產生 `defeated`） | `docs/rules.json` 僅 **1 條種子規則**（民法第 184 條第 1 項 → 刑法第 23 條） |

所以在 `trial.html` 裡看到「文字但書（待結構化為例外規則 ID）」時，意思是該條文的但書文字已保存下來，但尚未轉成可供求值器自動計算的 `RuleId` 連線。

---

## 10. 信任分級、`LawLean/Expert/` 四檔差別與非人工初篩

### `LawLean/Expert/` 的四個檔案
| 檔案 | 內容 | 是否人工確認 | 是否被 `LawLean.lean` `import` |
|---|---|---|---|
| `Expert.lean` | 9 條核心種子規則＋解釋報告 `report` | 是（人工確認種子） | **是** |
| `CivilGeneral.lean` | 民法第 1–48 條規則庫 | 是（人工逐條修正） | **是** |
| `CivilAll.lean` | 民法全量生成檔 | **否（未人工審查）** | 否 |
| `Generated.lean` | 前 50 條草稿生成檔 | **否（未人工審查）** | 否 |

### 規則式抽取 vs 已停用 LLM 路線
- 早期曾測試 Colab T4 跑 Qwen2.5-7B 抽取（與 LoRA 微調路線），但速度太慢（約 4–5 條/分鐘）且常有簡體字混入、多項漏抽與種類誤判。
- 2027-01-01 起定案為**專家系統＋確定性規則式抽取器**（`pipeline/extract_rules.py`），舊 LLM/LoRA 腳本封存於 `pipeline/archive/` 不再使用。
- 緩衝層設計定義在 `LawLean/Pipeline/Draft.lean`：草稿必須通過「反向翻譯 → 差別測試 → 人工確認（`humanConfirmed = true`）」三關才進正式註冊表（`admitDrafts`）。

### 人工審查 vs AI 批次初篩
- `docs/review.html` 記錄並匯出的結果標記 `humanConfirmed: true`，這是校準資料，**不可自動化替代**。
- `pipeline/data/antigravity_batch_review.json`（對 789 筆候選的機械初篩）明確標記 `humanConfirmed: false`，只用來幫忙抓抽取器系統性 bug，不能冒充人工審查。
- 三色徽章定義（詳見 `design/features.md`）：綠＝數學驗證＋人工覆核、黃＝機器測試未人工覆核、灰＝未審查規則式草稿。

---

## 11. 資料管線全腳本、`shards` 新舊差別與自動化

### `pipeline/` 現役腳本一覽
| 腳本 | 功用 | 讀／寫重點 |
|---|---|---|
| `build_db.py` | 抓全國法規資料庫開放資料（法律＋命令 zip JSON） | 預設寫入 `./lawdb/`（`law.db`, `articles.jsonl`, `stats.json`） |
| `extract_rules.py` | 無 LLM 規則式抽取器（逐項逐句拆分、款列舉分離、多重但書／除…外、五種類判斷） | 被多個腳本 `import` |
| `test_extract_rules.py` | `extract_rules.py` 條件切分與例外回歸測試（目前 10 案） | CLI 直接跑 |
| `export_web.py` | 合併 4 條種子規則＋民法全量抽取規則 | 讀 `.lawdb/articles.jsonl` → 寫 `docs/rules.json` |
| `export_shards.py` | 串流式匯出全量完整格式分片（低記憶體） | 讀 `.lawdb/law.db` → 寫 `docs/shards-full/` |
| `audit_all.py` | L1 精簡版全量驗證（準用鏈斷裂候選、結構異常、種類分布） | 讀 `.lawdb/law.db` 與 `docs/rules.json` → 寫 `pipeline/L1_REPORT.md` |
| `find_conflicts.py` | 衝突候選掃描（過濾純主詞假碰撞，標記 `humanConfirmed: false`） | 讀 `docs/rules.json` → 寫 `docs/conflicts.json` |
| `differential.py` | 500 隨機案件差別測試（比對 Lean `Core.Eval` 與鏡像 JS 的結論／適用／撤銷／競合四項） | 呼叫 `lake env lean` 與 `node` |
| `drafts_to_lean.py` | 把合法草稿 `drafts.jsonl` 轉成 Lean `Registry` 原始碼（每 100 條切 chunk 防遞迴上限） | 輸出檔頭標示未審查 |
| `amendment_status.py` | 比對法規沿革與憲判定期失效狀態（含民法 120–121 期限日計算） | 讀 `.lawdb/law.db` → 更新 `docs/ledger.html` 與 `docs/index.html` |
| `fetch_shizi.py` | 抓取釋字 1–813 號解釋文清單（限速 0.5 秒/頁、快取可續跑） | 寫 `pipeline/data/shizi_list.json`（快取於 `pipeline/data/.shizi_cache/`） |

### 兩套分片目錄差別
| 目錄 | 片數 | 總規則數 | 格式 | 欄位完整度 | 網頁使用 |
|---|---|---|---|---|---|
| `docs/shards/`（舊版保留） | 118 片 | 601,904 | 未壓縮 `.json` | 精簡陣列（缺 `condition` 與 `exceptionText`） | 已停用 |
| `docs/shards-full/`（現行） | 194 片 | **601,911** | gzip 壓縮 `.json.gz` | 完整物件（含 `condition`、`effectText`、`exceptionText`、`sourceText`、`kind`） | **`docs/search.html`**（用瀏覽器 `DecompressionStream('gzip')` 解壓＋IndexedDB 快取） |

### `lawdb/` 與 `.lawdb/` 路徑差異
- `pipeline/build_db.py` 預設 `--out lawdb`，但 `export_web.py`、`export_shards.py`、`audit_all.py`、`amendment_status.py` 讀取的是 **`.lawdb/`**（`.gitignore` 也只忽略 `.lawdb/`）。
- 若在本機重跑 `build_db.py`，建議直接下 `--out .lawdb`，避免不小心產生未忽略的 `lawdb/` 目錄或讓其他腳本讀到舊檔。

### GitHub Actions（`.github/workflows/conflicts.yml`）
- 每週一 UTC 02:00（台灣時間週一 10:00）自動執行 `python3 pipeline/find_conflicts.py`，若有變動就 commit 更新 `docs/conflicts.json`。
- **為什麼 CI 不自動抓全國法規資料庫**：台灣官方端點會擋國外雲端 IP，因此全量抓取與分片匯出在本機執行，CI 只跑不需要抓台灣站的衝突掃描。

---

## 12. 網站 7 頁各自做什麼

全部都是零後端靜態 HTML（GitHub Pages 直接託管），沒有登入、會員或後端資料庫；狀態保存一律靠網址參數（`#facts=`）與瀏覽器 `localStorage` / IndexedDB。

| 頁面 | 職責 | 資料來源 | 目前邊界 |
|---|---|---|---|
| `docs/index.html` | 首頁、迷你互動示範卡、定期失效摘要 | 內嵌 JSON（`amendment_status.py` 同步修法狀態） | 示範卡為教學情境展示，非共用 `evaluate()` |
| `docs/trial.html` | 可廢止求值器試算、翻盤分析、引註與分享連結 | `fetch('rules.json')` + `fetch('cons_all.json')` | 文字但書尚未自動撤銷；憲判開關僅做標的提醒 |
| `docs/search.html` | 法典查詢、五類規範篩選、草稿隔離 | `fetch('rules.json')` + `shards-full/*.json.gz` + IndexedDB | 須透過 HTTP（或線上站）開啟；`file://` 會觸發 CORS 阻擋 `fetch` |
| `docs/holes.html` | 邏輯衝突驗證候選清單（中性報告） | 內嵌同步自 `docs/conflicts.json`（9 組候選） | 目前全是未人工確認候選，非已確認漏洞 |
| `docs/ledger.html` | 憲判字 60 筆、大法庭 65 筆、定期失效倒數牆與沙盒 | 內嵌 JSON（與 `pipeline/data/` 案號一致） | 釋字 813 筆清單尚未併入網頁顯示 |
| `docs/learn.html` | 白話學習指南（五類規範、信任分級、競合例） | 內嵌教學 JSON | 純說明頁 |
| `docs/review.html` | 人工審查介面（逐句核對、快速標籤、匯出 JSON/CSV/TXT） | `fetch('candidates.json')` | `localStorage` 存於本機瀏覽器，換裝置須自行匯出；`candidates.json` 待依新版抽取器重產 |

---

## 13. 已實作、已建模未接線、刻意不做

| 狀態 | 項目 |
|---|---|
| **已實作並驗證** | Lean 核心全層 `lake build`（33 jobs 通過、零外部依賴）；民法 119–124 期間計算；可廢止求值器 `evaluate`＋JS 差別測試 500 案件不一致 0；全量法規 237,107 條 L1 結構驗證（601,911 草稿、結構異常 0）；`extract_rules.py` 10 案回歸測試；憲判 60 筆／大法庭 65 筆／釋字 813 筆主文存檔；`shards-full` 194 片 gzip 分片與 `search.html` IndexedDB 快取 |
| **已建模／資料就緒，尚未接線** | `Fact.lean` 證據能力閘門、推定／擬制、自認／自白、主體動態屬性未進 `evaluate`；`Review.lean` 平等權外其餘三套管線未寫結構；`Ledger.applyToEnv` 與 `Procedure` 尚未接上網頁試算；`rules.json` 455 條 `exceptionText` 尚未結構化為 `exceptions` `RuleId`；`shizi_list.json` 尚未進網頁帳本；`candidates.json` 待依新版抽取器重產；獨立 `.lean` 衝突反例匯出與 SAT/SMT 掃描尚未實作 |
| **刻意不做**（詳見 `design/avoid.md`） | 登入／會員／收藏夾；勝率預測／判幾年／賠多少；公開留言板或法律諮詢；把未覆核草稿預設混入一般查詢；全法典 3D 網狀圖；契約／訴狀產生器；把本工具定位為正式法律意見 |

---

## 14. 本機重現指令與環境注意事項

- **Lean 版本**：`leanprover/lean4:v4.37.1`（見 `lean-toolchain`），`lake-manifest.json` 的 `packages` 為空（零外部依賴）。
- **常用驗證指令**：
  ```bash
  # Lean 核心編譯與 kernel 驗算（含 Seed / CivilCodePeriod 範例）
  lake build

  # 抽取器回歸測試（只用 Python 標準函式庫）
  python3 pipeline/test_extract_rules.py

  # JS vs Lean 500 案件差別測試（需要本機裝有 lake/lean 與 node）
  # 注意：pipeline/differential.py 內寫死了作者環境的 Lean PATH，
  # 在自己機器上跑之前需先確認該行 PATH 或改用系統 PATH。
  python3 pipeline/differential.py

  # 全量 L1 驗證（需要 .lawdb/law.db 與 docs/rules.json）
  python3 pipeline/audit_all.py

  # 衝突候選掃描
  python3 pipeline/find_conflicts.py

  # 本機預覽網站（避免 file:// 擋 fetch 與 gzip 分片）
  python3 -m http.server -d docs 8000
  ```
- **授權與公開邊界**：程式與文件採 MIT（暫定）；法條原文與釋字清單依政府資料開放授權條款第 1 版；憲判／大法庭主文屬公文書。本專案定位為可驗證的開源研究資料庫，**非正式法律意見**。
