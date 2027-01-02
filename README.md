# law-lean

把台灣法律變成可以驗證的程式。

一般法律資料庫是把法條抄進電腦查頁碼。law-lean 不一樣：
每一條法條拆成條件、結果、種類、例外，變成求值器吃的資料。
輸入案件事實，系統推出適用哪些條文、哪些被例外推翻、
哪些互相打架，每一步可追溯，推論邏輯用 Lean 證明語言驗證。

目標是找法條漏洞：條文互相打架、該管的沒人管、例外鏈繞圈，
整理成清單，附推論過程與驗算，送交立法院與法學界檢視。

## 線上

- 查詢介面：https://www.zelythur.me/law-lean/
- 推論試算：https://www.zelythur.me/law-lean/trial.html
- 條文查詢：https://www.zelythur.me/law-lean/search.html
- 效力帳本：https://www.zelythur.me/law-lean/ledger.html
- 學習指南：https://www.zelythur.me/law-lean/learn.html
- 人工審查：https://www.zelythur.me/law-lean/review.html

## 文件

- [SYNTAX.md](SYNTAX.md)：規則格式、五種類判斷、求值語意
- [EXAMPLES.md](EXAMPLES.md)：範例案件推論過程
- [SOURCES.md](SOURCES.md)：資料來源與授權
- [CONTRIBUTING.md](CONTRIBUTING.md)：怎麼審規則、回報錯誤
- [PLAN.md](PLAN.md)：架構設計與目錄結構
- [FLOW.md](FLOW.md)：資料流與抽取規則
- [VERIFY_PLAN.md](VERIFY_PLAN.md)：漏洞驗證分級與月份排程
- [pipeline/L1_REPORT.md](pipeline/L1_REPORT.md)：全量驗證報告
- [design/](design/README.md)：網站設計

## 現況（2027-01-01）

- 全國法規資料庫全量：11,814 部、237,107 條
- 規則式抽取（不靠 LLM）：全量 601,904 條草稿分片存檔（docs/shards/，118 片），民法 2,500 條規則逐項逐句拆分
- 例外結構化：民法 466 條但書例外轉成優先 if
- 憲判字 60 筆、大法庭統一見解 65 筆，結構化存檔；效力帳本自動追蹤修法狀態
- Lean 核心全層編譯通過；JS 求值器與 Lean 差別測試 500 案件一致
- L1 全量驗證：草稿結構異常 0，準用鏈斷裂候選 73 處
- 人工審查：只審有衝突或錯誤的候選，結果回頭修抽取規則

## 核心想法

- 深層嵌入：法條是餵給求值器的資料，不是淺層 Lean 命題。Lean 邏輯單調，法律補例外會撤銷結論，所以求值器是可廢止語意。
- 但書和例外是優先 if：先檢查，成立就撤銷主規則。
- 人的判斷變參數：事實認定、文字解釋、價值取捨、程序、判例五塊形式化，參數外全部驗證。
- 輸出推論樹加爭點清單，不假裝單一答案。

供教學、研究與立法檢視，非正式法律意見。

授權：MIT（暫定）。法條原文依政府資料開放授權條款第1版，見 SOURCES.md。

## 資料格式

四種格式同源一條管線：法規原文 → 抽取器完整格式 → 分片/精簡 → Lean。

1. 完整格式 JSON：民法 2,500 條，條件樹、效果、但書例外、原文（docs/rules.json）
2. 精簡分片：601,904 條四欄（條號、項、種類、效果），docs/shards/
3. 完整分片 gzip：601,904 條完整欄位，docs/shards-full/
4. Lean 格式：種子與總則人工確認版在 LawLean/Expert/，生成版審完才 import

衝突掃描目前用完整格式民法。公開宣傳前全部轉 Lean 格式並編譯驗證。

管線順序定案：全部先轉 JSON，再由 JSON 轉 Lean，不直接從原文生成 Lean。
