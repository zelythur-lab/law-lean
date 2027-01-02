# law-lean

把台灣法律變成可以驗證的程式。

一般法律資料庫是把法條抄進電腦查頁碼。law-lean 不一樣：
每一條法條拆成條件、結果、種類、例外，變成求值器吃的資料。
輸入案件事實，系統推出適用哪些條文、哪些被例外推翻、
哪些互相打架，每一步可追溯，推論邏輯用 Lean 證明語言驗證。

目標是找法條漏洞：條文互相打架、該管的沒人管、例外鏈繞圈，
整理成可驗證的清單，附推論過程與驗算，供開源研究與法學界檢視。

## 線上

- 查詢介面：https://www.zelythur.me/law-lean/
- 推論試算：https://www.zelythur.me/law-lean/trial.html
- 條文查詢：https://www.zelythur.me/law-lean/search.html
- 衝突候選：https://www.zelythur.me/law-lean/holes.html
- 效力帳本：https://www.zelythur.me/law-lean/ledger.html
- 學習指南：https://www.zelythur.me/law-lean/learn.html
- 人工審查：https://www.zelythur.me/law-lean/review.html

## 文件

- [GUIDE.md](GUIDE.md)：核心概念、管線腳本、資料邊界與本機重現補充手冊（第一次深入看這個）
- [SYNTAX.md](SYNTAX.md)：規則格式、五種類判斷、求值語意
- [EXAMPLES.md](EXAMPLES.md)：範例案件推論過程
- [SOURCES.md](SOURCES.md)：資料來源與授權
- [CONTRIBUTING.md](CONTRIBUTING.md)：怎麼審規則、回報錯誤
- [PLAN.md](PLAN.md)：架構設計與目錄結構
- [FLOW.md](FLOW.md)：資料流與抽取規則
- [VERIFY_PLAN.md](VERIFY_PLAN.md)：漏洞驗證分級與月份排程
- [pipeline/L1_REPORT.md](pipeline/L1_REPORT.md)：全量驗證報告
- [design/](design/README.md)：網站設計

## 現況（2027-01-02）

- 全國法規資料庫全量：11,814 部、237,107 條
- 規則式抽取（不靠 LLM）：全量 **601,911** 條草稿完整分片（`docs/shards-full/`，194 片 `.json.gz`，查詢頁支援瀏覽器解壓與 IndexedDB 快取）；民法 2,500 條規則（`docs/rules.json`）
- 例外與但書：民法 455 條已抽出 `exceptionText` 文字但書（已去重、款列舉分離）；其中 1 條種子規則（民法 184 → 刑法 23）已結構化為可自動撤銷的 `exceptions` 規則連線（差異見 [GUIDE.md](GUIDE.md#9-最重要的誤區exceptiontext-不等於-exceptions)）
- 效力帳本資料：憲判字 60 筆、大法庭統一見解 65 筆、釋字第 1–813 號解釋文（不含理由書）；定期失效修法狀態由 `pipeline/amendment_status.py` 追蹤
- 衝突掃描：`docs/conflicts.json` 實質條件候選 9 組（皆標註未人工確認，非已確認漏洞）
- 驗證：Lean 核心零外部依賴（`leanprover/lean4:v4.37.1`），`lake build` 33 jobs 通過；JS 求值器與 Lean 差別測試 500 案件不一致 0；抽取器回歸測試 `10/10 passed`；L1 全量草稿結構異常 0、準用鏈斷裂候選 73 處
- 人工審查：只審候選（[review.html](https://www.zelythur.me/law-lean/review.html)），結果回頭修抽取規則；AI 批次初篩另存且明確標記 `humanConfirmed: false`

## 核心想法

- 深層嵌入：法條是餵給求值器的資料，不是淺層 Lean 命題。Lean 邏輯單調，法律補例外會撤銷結論，所以求值器是可廢止語意。
- 但書和例外是優先 if：先檢查，成立就撤銷主規則。
- 人的判斷變參數：事實認定、文字解釋、價值取捨、程序、判例五塊形式化，參數外全部驗證。
- 輸出推論樹加爭點清單，不假裝單一答案。

供教學、研究與立法檢視，非正式法律意見。

授權：MIT（暫定）。法條原文依政府資料開放授權條款第1版，見 [SOURCES.md](SOURCES.md)。
