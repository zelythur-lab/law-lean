/-
  LawLean.Ledger — 覆寫／效力狀態帳本

  憲法判決、大法庭裁定、裁判見解不 import 法條模組，
  全部做成獨立帳本，求值時查表組裝（依賴反轉，避免循環）。
  - 台灣 2019 大法庭制度後無舊制判例，一般裁判靠事實區辨運作，
    不是直接改寫全域參數
  - 變更/限縮/推翻關係是 DAG，不是單線版本鏈
  - 憲法效力種類分開建模，定期失效的逾期效果不一定是刪除
    （釋字 748 逾期準用婚姻章）
-/

import LawLean.Core.Eval

namespace LawLean.Ledger

open LawLean.Core

/-- 見解來源層級與拘束力。 -/
inductive AuthorityKind where
  | constitutionalCourt  -- 憲法法庭判決／大法官解釋（拘束力）
  | grandChamber         -- 大法庭裁定（統一見解）
  | supremeCourt         -- 最高法院裁判（參考價值）
  | lowerCourt           -- 下級審裁判（個案）
  deriving DecidableEq, Repr

/-- 憲法宣告效力種類。 -/
inductive ConstitutionalEffect where
  | immediateInvalid          -- 立即失效
  | deferredInvalid (deadline : Date) (fallback : String)
    -- 定期失效：期限內舊法繼續用，逾期依 fallback 轉換/填補
  | warning                   -- 警告性宣告（尚未違憲）
  | conformingInterpretation  -- 合憲性解釋（這樣解才合憲）
  deriving Repr

/-- 一則見解進帳本的形狀：解釋哪條法、填哪個參數、
    生效時間、效力等級。不是整份判決書。 -/
structure LedgerEntry where
  id : String                 -- 例：「111年憲判字第1號」「釋字第748號」
  authority : AuthorityKind
  targetRule : RuleId
  fillsParam : Option (String × Bool) := none
  effect : Option ConstitutionalEffect := none
  decidedOn : Date
  supersedes : List String := []  -- 變更/推翻的舊見解 ID（DAG 邊）
  distinguishingFacts : List String := []  -- 事實區辨：本見解只適用於這些事實型態
  deriving Repr

/-- 帳本：全部見解條目。 -/
structure Ledger where
  entries : List LedgerEntry
  deriving Repr

/-- 在裁判認知時間點，某條法有哪些有效見解
    （已作成、且未被後來見解推翻）。 -/
def Ledger.activeFor (ledger : Ledger) (rule : RuleId) (judgmentDate : Date) :
    List LedgerEntry :=
  let superseded := ledger.entries.flatMap (·.supersedes)
  ledger.entries.filter (fun e =>
    e.targetRule == rule &&
    e.decidedOn.le judgmentDate &&
    !superseded.contains e.id)

/-- 把帳本套進求值環境：有效見解填的參數覆寫環境參數。
    這是「判例改變法條實際意思」的機械形狀。 -/
def Ledger.applyToEnv (ledger : Ledger) (rule : RuleId) (env : Env) : Env :=
  let active := ledger.activeFor rule env.snapshot.judgmentDate
  let fills := active.filterMap (·.fillsParam)
  { env with params := fills ++ env.params }

/-- 定期失效追蹤：期限到了、立法院沒修好，
    效果依判決宣告轉換。回傳目前應適用的狀態說明。 -/
def deferredStatus (deadline : Date) (fallback : String)
    (today : Date) (legislatureFixed : Bool) : String :=
  if legislatureFixed then "已修法，依新法"
  else if deadline.lt today then fallback
  else "期限內，舊法繼續適用"

-- 釋字 748 形狀的種子：逾期未立法，準用婚姻章
example : deferredStatus ⟨2019, 5, 24⟩ "準用民法婚姻章規定"
    ⟨2019, 5, 25⟩ false = "準用民法婚姻章規定" := rfl
example : deferredStatus ⟨2019, 5, 24⟩ "準用民法婚姻章規定"
    ⟨2019, 1, 1⟩ false = "期限內，舊法繼續適用" := rfl

end LawLean.Ledger
