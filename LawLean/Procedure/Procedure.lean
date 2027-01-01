/-
  LawLean.Procedure — 程序前置環境

  程序不是壓在實體上面的一層，是實體求值的前置環境：
  - 管轄、期間、當事人適格直接阻斷實體審查（程序駁回）
  - 既判力、失權效、一事不再理凍結事實邊界
  - 流程是充滿迴圈與回溯的狀態圖（言詞辯論再開、發回更審、
    送達瑕疵期間重算），不是直線箭頭
  實體層只能在通過門檻、拿到事實凍結表之後求值。
-/

import LawLean.Core.Eval
import LawLean.Laws.CivilCodePeriod

namespace LawLean.Procedure

open LawLean.Core

/-- 程序門檻檢查結果。任一項不過，進不到實體審查。 -/
structure GateCheck where
  jurisdiction : Bool       -- 管轄
  standing : Bool           -- 當事人適格
  timely : Bool             -- 期間內（用民法期間計算判定）
  noResJudicata : Bool      -- 無既判力阻擋（一事不再理）
  deriving Repr

def GateCheck.passed (g : GateCheck) : Bool :=
  g.jurisdiction && g.standing && g.timely && g.noResJudicata

/-- 期間判定：始日 + 期間規格算出末日（含休息日順延），
    行為日在末日（含）之前才算及時。 -/
def isTimely (start : Date) (spec : Laws.CivilCodePeriod.PeriodSpec)
    (isRest : Date → Bool) (actionDate : Date) : Bool :=
  match Laws.CivilCodePeriod.periodEnd start spec with
  | some endDate =>
    actionDate.le (Laws.CivilCodePeriod.applyRestDayShift isRest endDate)
  | none => false

/-- 事實凍結表：既判力/失權效決定哪些事實不准再爭執。
    凍結的事實在實體求值時直接以確定狀態進入環境。 -/
structure FrozenFacts where
  frozen : List FactClaim
  deriving Repr

/-- 把凍結事實併入環境，覆寫同 ID 的未定事實。 -/
def FrozenFacts.applyToEnv (ff : FrozenFacts) (env : Env) : Env :=
  let frozenIds := ff.frozen.map (·.id)
  { env with facts := ff.frozen ++
      env.facts.filter (fun f => !frozenIds.contains f.id) }

/-- 程序狀態圖節點。 -/
inductive Stage where
  | filed          -- 起訴/聲請
  | gateCheck      -- 程序審查
  | merits         -- 實體審理
  | judgment       -- 判決
  | appeal         -- 上訴
  | remand         -- 發回更審（迴圈回實體審理）
  | final          -- 確定
  | dismissed      -- 程序駁回
  deriving DecidableEq, Repr

/-- 合法狀態轉移（含迴圈與回溯）。 -/
def canTransition : Stage → Stage → Bool
  | .filed, .gateCheck => true
  | .gateCheck, .merits => true
  | .gateCheck, .dismissed => true
  | .merits, .judgment => true
  | .judgment, .appeal => true
  | .judgment, .final => true
  | .appeal, .remand => true
  | .appeal, .final => true
  | .remand, .merits => true
  | _, _ => false

/-- 完整求值入口：先過程序門檻，過了才在凍結事實環境裡
    做實體可廢止求值。門檻沒過回 none（程序駁回，不進實體）。 -/
def evaluateWithProcedure (reg : Registry) (env : Env)
    (gate : GateCheck) (frozen : FrozenFacts) : Option EvalResult :=
  if gate.passed then
    some (evaluate reg (frozen.applyToEnv env))
  else
    none

theorem gate_blocks_merits {reg : Registry} {env : Env}
    {gate : GateCheck} {frozen : FrozenFacts}
    (h : gate.passed = false) :
    evaluateWithProcedure reg env gate frozen = none := by
  simp [evaluateWithProcedure, h]

end LawLean.Procedure
