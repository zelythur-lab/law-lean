/-
  LawLean.Pipeline.Draft — AI 抽取管線的緩衝層

  法條與裁判文字由 AI（Colab 上跑的模型）抽成草稿規則，
  但 kernel 驗不到忠實度落差：「得」抽成「應」、但書範圍括錯，
  型別對齊、內部不矛盾時 kernel 全部放行。
  所以管線必須含緩衝層，草稿要過三關才能進註冊表：
  1. 反向翻譯：規則回翻成受控自然語言，人核對與原文一致
  2. 差別測試：真實判決事實跑求值器，比對實際判決
  3. 人工確認：未確認的草稿永遠不進正式註冊表
-/

import LawLean.Core.Eval

namespace LawLean.Pipeline

open LawLean.Core

/-- AI 抽取的草稿規則，附原文與回翻文字供核對。 -/
structure RuleDraft where
  rule : Rule
  sourceText : String        -- 法條原文
  backTranslation : String   -- 規則回翻的受控自然語言
  extractedBy : String       -- 模型名稱/版本（可追溯）
  humanConfirmed : Bool := false
  deriving Repr

/-- 差別測試案件：真實判決的事實清單 + 實際結論。 -/
structure DifferentialCase where
  id : String                -- 裁判字號
  env : Env
  expectedConclusion : String
  deriving Repr

/-- 差別測試結果：不一致亮紅燈，回查抽取錯誤。 -/
structure DifferentialResult where
  caseId : String
  actual : Option String
  expected : String
  passed : Bool
  deriving Repr

def runDifferential (reg : Registry) (c : DifferentialCase) :
    DifferentialResult :=
  let actual := (evaluate reg c.env).conclusion
  { caseId := c.id, actual := actual, expected := c.expectedConclusion,
    passed := actual == some c.expectedConclusion }

/-- 草稿進註冊表的門檻：人工確認過、且差別測試全過。
    沒過門檻的草稿留在管線裡，不污染正式規則庫。 -/
def RuleDraft.admissible (d : RuleDraft)
    (results : List DifferentialResult) : Bool :=
  d.humanConfirmed && results.all (·.passed)

/-- 把通過門檻的草稿併入註冊表，其餘丟棄並回報數量。 -/
def admitDrafts (reg : Registry) (drafts : List RuleDraft)
    (results : List DifferentialResult) : Registry × Nat :=
  let ok := drafts.filter (·.admissible results)
  (⟨reg.rules ++ ok.map (·.rule)⟩, drafts.length - ok.length)

end LawLean.Pipeline
