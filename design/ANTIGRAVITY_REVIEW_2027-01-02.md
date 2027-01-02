# Antigravity（Gemini）架構批評、假資料清單、文案建議與 Stitch Prompt

日期：2027-01-02｜身分：Antigravity（Gemini）｜狀態：待 Muse 重置後驗收

> 本文件彙整 2027-01-02 全站與管線稽核之**實際檢出結果**。未經人工確認之批次初篩均標明 `humanConfirmed: false`；推論處明確標示為推論。

---

## 一、架構批評（給 Muse 照修）

### 1. 前端資料層與 Lean `Core.Eval` 語意脫鉤（已於本次在 `trial.html` / `search.html` 修正，待驗收）
- **原問題**：`docs/trial.html` 先前並未實作可廢止求值器（`evaluate`），而是用 `r.requires.every(...)` 搭配靜態 `r.outcomeState`；且 `db.conflictPair.requires` 為空陣列 `[]`，導致 `[].every(...)` 恆為 `true`，永遠誤報 1 筆衝突並在 `cp.ruleA` 噴 `TypeError`。
- **原問題**：`docs/search.html` 內嵌 721 KB 民法 JSON（總檔 1.2 MB），且抓的是舊版未壓縮 `docs/shards/`（缺 `condition` 與 `exceptionText`），未接 `docs/shards-full/*.json.gz`，也缺乏 IndexedDB 版本化快取。
- **建議**：後續把 JS `evaluate()` 抽成共用模組 `docs/eval.js`，讓 `trial.html`、`index.html` 互動卡與 `pipeline/differential.py` 測試**同一份 JS 檔**，避免鏡像邏輯漂移。

### 2. 例外文字（`exceptionText`）與例外規則 ID（`exceptions`）尚未接通
- 目前 `docs/rules.json` 中僅 4 條種子規則有結構化的 `exceptions: [{law, article}]`；其餘 455 條民法例外只有純文字 `exceptionText`。
- **風險**：若使用者以為有寫 `exceptionText` 就會自動在 `evaluate()` 裡撤銷主規則，會產生錯誤預期。本次已在 `trial.html` 誠實標註「文字但書（待結構化為例外規則 ID）」。
- **建議**：下一階段（2027-02 排程）設計 `exceptionText` → 子規則 `RuleId` 的確定性轉換或人工確認介面，未結構化前維持提示不偽裝。

### 3. `docs/shards-full/` 尚未反映新版 `extract_rules.py`
- 本次已更新 `pipeline/extract_rules.py` 並重跑 `export_web.py`（`docs/rules.json`）、`find_conflicts.py`（`docs/conflicts.json`）、`audit_all.py`（`pipeline/L1_REPORT.md`，全量 601,911 條、結構異常 0）。
- 為避免在未驗收前產生 194 個二進位 `.json.gz` 大檔 diff，本次**尚未重匯** `docs/shards-full/`（仍為舊版 601,904 條）。
- **驗收後動作**：執行 `python3 pipeline/export_shards.py && gzip -f docs/shards-full/shard_*.json`（並確認 `manifest.json` 雜湊/版本號與 IndexedDB cache key 同步更新）。

### 4. `pipeline/find_conflicts.py` 假陽性來源
- 舊版僅用 `condition.id` 做完全字串群組，導致 `法院`、`債權人`、`承租人`、`法人` 等被 `主詞+應得不得` 誤切進 `condition` 的單名詞全撞在一起，產生 20 組假衝突候選。
- 本次已加入純主詞過濾與長度門檻（`>= 5` 字），候選數從 20 組降至 9 組（且 `obligation vs prohibition: 0`）。
- **進一步建議**：未來 `find_conflicts.py` 應比對規範方向與受詞，不要只看字串完全相同；且所有輸出維持中性命名：**邏輯衝突驗證報告（Conflict Report）** 與 **體系矛盾與反例對照表（Diff & Counterexample Sheet）**。

### 5. `docs/review.html` 與 `docs/candidates.json` 版本同步問題
- `docs/candidates.json` 仍含舊版抽取結果（例如 `民法1066`、`民法1174`、`民法1225` 在新版 `rules.json` 已修正為 `power`，但 `candidates.json` 仍為舊的 `permission`）。
- 且 `docs/candidates.json` 中 418 筆標記「效果疑似截斷」裡有 389 筆只是正常以 `之/者/定/處分/責任/賠償` 結尾的篩選假陽性（非真正 40 字截斷）。
- **建議**：Muse 驗收後重產 `candidates.json`（用新版抽取器＋調整截斷啟發式規則），避免用戶重複審查已修掉的舊 bug。

### 6. `AGENTS.md` 未納版控與工作區髒檔
- 目前本地 `.gitignore` 有未暫存變更（新增 `AGENTS.md`），且有未追蹤目錄 `pipeline/__pycache__/`。建議確認是否要將 `__pycache__/` 加入 `.gitignore`。

---

## 二、假資料、過時數據與違規項目清單

| 檔案 | 位置／項目 | 狀態／問題 | 處置建議 |
|---|---|---|---|
| `docs/search.html` | 舊內嵌 2,500 條草稿、`shards/` 舊路徑、假綠色 `verified` 圖示、「只看已覆核」無事件監聽、空狀態切換器容器 | 已於本次修正 | 待 Muse 驗收 |
| `docs/trial.html` | 靜態 `requires` 假推論、`conflictPair: { requires: [] }` 永遠誤報衝突、假「已複製」按鈕、硬寫憲判橫幅、空狀態切換器容器 | 已於本次修正 | 待 Muse 驗收 |
| `docs/review.html` | `judge()` 死碼、`ArrowRight` 跳句不跳組、缺篩選/跳號/自動狀態 | 已於本次修正 | 待 Muse 驗收 |
| `docs/holes.html` | `expandedGraphIds = new Set(['GAP-2026-002'])` 殘留假 ID；20 筆 `CAND-*` 來自舊版 `conflicts.json`（含 `法院`/`債權人`/`承租人` 假碰撞） | **待清理** | 移除 `GAP-2026-002`、改接新版 `conflicts.json`（9 組候選）並明確標示「候選・未經人工確認」，空狀態標示建置中 |
| `docs/index.html` | 保留空 `.state-btn` JS 殘留；`demoRules`（未成年網購示範卡）為寫死文案而非呼叫共用 `evaluate()` | **待清理** | 移除 `.state-btn` 殘留 JS；讓迷你示範卡改由共用 `evaluate()` 計算 |
| `docs/ledger.html` | 保留空 `.state-btn` JS 殘留；需逐筆確認 `sandboxComparison` 與 `proportionalitySteps` 來源註記（125 筆判決 ID 與 `pipeline/data/` 一致，缺漏 0） | **待清理** | 移除 `.state-btn` 殘留 JS；標明 `112年憲判字第4號` 沙盒與比例原則說明為人工整理教學範例 |
| `docs/learn.html` | 保留空 `.state-btn` JS 殘留 | **待清理** | 移除 `.state-btn` 殘留 JS |
| `README.md` | 第 12 行寫「送交立法院與法學界檢視」 | **違反 AGENTS.md 定位** | 改為中性開源研究定位（不寫送立法院遊說） |
| `design/README.md`、`design/loading.md`、`pipeline/AUDIT.md` | 仍寫舊全量草稿數 `345,479` | **數字過時** | 統一更新為最新 L1 報告數字 `601,911`（`docs/shards-full/` 重匯後同步） |

> 說明：`docs/ledger.html` 內 125 筆判決 ID 經腳本核對與 `pipeline/data/cons_all.json`（60 筆）＋ `grand_chamber_list.json`（65 筆）完全一致（缺漏 0、多出 0），非編造數字。

---

## 三、視覺與文案建議

1. **信任徽章層級清楚區隔**：目前一般用戶易把「種子規則」「規則式草稿」「人工確認」混淆，建議全站統一三色標籤：
   - 綠：`數學驗證＋人工覆核`（僅限經用戶確認且進 Lean Registry 之規則）
   - 黃：`機器測試・未人工覆核`（種子規則／通過 L1 結構與差別測試）
   - 灰：`規則式草稿・未審查`（自動抽取草稿）
2. **中性技術向報告命名**：漏洞頁匯出與按鈕文字建議統一用：
   - `邏輯衝突驗證報告（Conflict Report）`
   - `體系矛盾與反例對照表（Diff & Counterexample Sheet）`
3. **手機端細節**：
   - `search.html` 列表已改 `line-clamp-2` 搭配底部抽屜；建議後續把 `載入來源：IndexedDB 快取 / gzip` 用更小字放在狀態列，避免搶主標視覺重心。
   - `trial.html` 結果區先顯示「最高優先序結論卡」，再列「競合 → 適用 → 被推翻」，符合 3 秒讀懂需求。
4. **移除介面中的英文術語**：一般介面中如 `defeated`、`Core.Eval`、`deontic_clash` 建議放進進階 `<details>` 折疊區，主畫面保留「被例外推翻」「可廢止推論」「義務與禁止對立」等白話中文（依 `design/avoid.md`）。

---

## 四、Stitch Prompt（供產出後續改版稿）

### Prompt A：`holes.html`（中性衝突驗證候選儀表板）
> Design a Traditional Chinese (zh-Hant) desktop and mobile static dashboard page for **law-lean** titled「邏輯衝突驗證儀表板」. Maintain the existing Material 3 inspired palette (navy primary `#001F40`, crisp light/dark surfaces, semantic conflict/applicable/defeated colors, `Noto Sans TC` + `Source Code Pro`).
> Include:
> 1. Clean disclaimer banner:「以下為自動掃描產生之邏輯衝突候選（非人工確認），已確認項目才列入正式清單。」
> 2. Filter bar: All / 義務與禁止對立 / 同條件多效果 / 準用鏈斷裂候選 + keyword search.
> 3. Expandable neutral technical report cards showing: condition phrase, involved statute IDs with paragraph numbers, norm-kind badges (義務/禁止/許可/權能/構成性), plain-language comparison stack (no horizontal table on mobile), trust badge「候選・未覆核」, and buttons:「匯出邏輯衝突驗證報告 (Conflict Report)」「匯出反例對照表 (Diff & Counterexample Sheet)」「匯出獨立 .lean 測試檔（建置中）」.
> 4. Real empty state when 0 confirmed holes exist:「目前尚無已確認之體系矛盾，人工審查進行中。」Do NOT include any manual view-state switcher buttons, login controls, 3D graphs, or fabricated statistics.

### Prompt B：`search.html` 跨法一跳依賴面板（未來 P1）
> Design a minimal right-side panel section inside the **law-lean** statute detail drawer (desktop side rail and mobile bottom sheet) titled「一跳引用條文（預打包）」. Show clickable chips for statutes referenced by「準用第 X 條」「依第 X 條規定」with norm-kind dot, status label (現行／已廢止／憲判影響), and inline preview toggle without leaving the current page. No hover-only interactions, 44px touch targets, strictly zh-Hant.
