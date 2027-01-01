# law-lean 架構

## 核心想法

法律不是抄進電腦查頁碼，是變成可以驗證的程式。
五塊都要形式化：事實認定、文字解釋、價值取捨、程序、判例。
人的判斷變參數，參數外全部驗證。輸出是推論樹加爭點清單，
不是假裝單一答案。

## 設計決定

### 深層嵌入，不淺層抄寫

法條是餵給求值器的資料（法律 IR/AST），不是 Lean 命題。
Lean 邏輯是單調的，法律補例外會撤銷結論，淺層嵌入會推出矛盾。
求值器是可廢止（defeasible）語意：

```
if 例外成立 then 不適用
elseif 條件成立 then 結果
```

但書和例外是優先的 if，先檢查，成立就撤銷主規則。

### 依賴反轉，不互相 import

法條模組不互相 import（Lean DAG 會循環依賴卡死）。
純規則資料加型別化 RuleID 註冊表驗證，憲判/判例做覆寫效力帳本，
統一求值器組裝，產出證明項給 kernel 驗。

### 程序是前置環境

程序層不是單向壓在實體法上面。程序門檻、事實凍結表是
實體求值的前置環境，發回更審是迴圈。

### 雙時間軸

效力適用時間 vs 裁判認知時間，多快照比較。
刑法第 2 條從舊從輕就是兩個快照比結果。

### 事實維度拆分

已證偽 vs 真偽不明、推定 vs 擬制、自認 vs 自白、
證據能力閘門、主體動態屬性。事實不是只有真假兩態。

### 規範五種類

| 種類 | 中文 | 意思 |
|---|---|---|
| obligation | 義務 | 應該做 |
| prohibition | 禁止 | 不得做 |
| permission | 許可 | 可以做、不違法 |
| power | 權能 | 一個動作改變法律關係 |
| constitutive | 構成性 | 定義身分或狀態 |

競合不是全序，有同時觸發；衝突偵測是 SAT/SMT 有限域搜尋。

### 解釋與審查

解釋方法不是線性通關，文義是外圍界線。
比例原則權重不偽量化，必要性只對有限替代集合，多套審查管線。

### 判例

台灣 2019 大法庭後無舊制判例，裁判靠事實區辨，變更關係是 DAG。
定期失效逾期效果不只刪除（釋字 748 準用轉換）。

### 抽取忠實度

AI/規則抽取的忠實度落差 kernel 驗不到。
草稿三關：反向翻譯、差別測試、人工確認，才進註冊表。

## 目錄結構

```
law-lean/
├── README.md                  專案介紹、現況、授權
├── PLAN.md                    架構設計（本檔）
├── FLOW.md                    資料流與抽取規則
├── VERIFY_PLAN.md             漏洞驗證分級與月份排程
├── LawLean.lean               Lean 模組總入口
├── lakefile.toml              Lean 建置設定
├── lean-toolchain             Lean 版本
├── lake-manifest.json         Lean 依賴清單（零外部依賴）
├── .gitignore                 本地資料庫不進 repo
│
├── LawLean/                   Lean 核心
│   ├── Core/
│   │   ├── Date.lean          曆法地基、期間計算
│   │   ├── Time.lean          雙時間軸、從舊從輕
│   │   ├── Fact.lean          事實狀態、舉證、推定
│   │   ├── Norm.lean          規則型別、五種類、註冊表
│   │   ├── Eval.lean          可廢止求值器（優先 if）
│   │   ├── Interpretation.lean 解釋方法
│   │   └── Review.lean        比例原則審查管線
│   ├── Ledger/
│   │   ├── Ledger.lean        憲判/判例效力帳本結構
│   │   └── Seeds.lean         釋字 748 種子條目
│   ├── Procedure/
│   │   └── Procedure.lean     程序門檻、事實凍結
│   ├── Expert/
│   │   ├── Expert.lean        種子規則庫、解釋報告
│   │   ├── CivilGeneral.lean  民法總則人工確認版
│   │   ├── CivilAll.lean      民法全量生成版（未審）
│   │   └── Generated.lean     前 50 條生成版（未審）
│   ├── Laws/
│   │   └── CivilCodePeriod.lean 民法 119-124 期間計算切片
│   └── Pipeline/
│       └── Draft.lean         草稿三關
│
├── pipeline/                  資料管線（Python）
│   ├── build_db.py            抓全國法規資料庫全量
│   ├── extract_rules.py       規則式抽取器（逐項逐句）
│   ├── export_web.py          匯出網站規則 JSON
│   ├── drafts_to_lean.py      草稿轉 Lean 註冊表
│   ├── differential.py        JS vs Lean 差別測試
│   ├── AUDIT.md               抽取器驗證報告
│   ├── data/
│   │   ├── cons_all.json      憲判字 60 筆
│   │   ├── cons_list.json     憲判字清單
│   │   └── grand_chamber_list.json 大法庭 65 筆
│   └── archive/               停用路線封存
│       ├── extract.py         LLM 抽取（Colab 備援）
│       ├── train_lora.py      自己的模型訓練（停用）
│       ├── make_dataset.py    訓練資料組裝（停用）
│       ├── seed_gold.jsonl    金標種子（停用）
│       └── drafts-civil-1-50.jsonl LLM 草稿審查紀錄
│
├── docs/                      網站（GitHub Pages）
│   ├── index.html             查詢介面
│   ├── review.html            人工審查介面
│   ├── rules.json             民法 2,500 條規則
│   └── candidates.json        審查候選
│
├── design/                    網站設計（Gemini 產出整理）
│   ├── README.md              總覽
│   ├── features.md            P0-P2 功能清單
│   ├── loading.md             全量載入策略
│   ├── homepage.md            首頁與手機規格
│   └── avoid.md               不要做的功能
│
└── colab/
    └── law_db.ipynb           Colab 全量抓取筆記本
```

## 建造順序

1. 極薄垂直切片先通整條鏈（民法 119-124 期間計算，已完成）
2. 核心全層（已完成，lake build 通過）
3. 資料管線與抽取器校準（進行中，人工審查候選）
4. 漏洞掃描與 HOLES.md（10 天計畫）
5. 帳本接通求值、核心法審完（三個月完整版）

## 既有專案與空缺

台灣已有兩個 Lean 法律專案（madeyexz/taiwan-law-lean、
yu2001-s/lean-tw-law），都是結構稽核路線，查文字層引用錯誤。
本專案空缺在：可廢止實體求值、事實舉證、解釋參數、審查管線、
程序門檻、2022 後憲判、大法庭與事實區辨、真實案件差別測試。
不重做引用掃描。
