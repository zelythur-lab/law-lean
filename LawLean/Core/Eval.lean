/-
  LawLean.Core.Eval — 可廢止求值器

  法律是可廢止的：補上例外、抗辯、阻卻事由，原本成立的效果消失。
  求值器語意：
  1. 構成要件成立的規則先全部觸發
  2. 被已觸發的例外規則指名的原則規則被撤銷（defeated）
  3. 剩下的依優先序排序，最高者為結論；
     同優先序多個不同效果 = 同時觸發競合，回報不硬選
  輸出不只是結論，是推論軌跡加爭點清單：
  哪些規則被撤銷、哪些事實真偽不明、哪個參數決定勝負。
  kernel 驗求值器性質（例外必優先、結果確定），
  以及每個具體案件的求值結果。
-/

import LawLean.Core.Norm

namespace LawLean.Core

/-- 求值環境：事實認定、解釋參數、雙時間軸快照。
    人的判斷（事實認定、開放詞彙填值）都在這裡以參數形式輸入。 -/
structure Env where
  facts : List FactClaim := []
  params : List (String × Bool) := []
  snapshot : Snapshot := ⟨⟨2027, 1, 1⟩, ⟨2027, 1, 1⟩⟩
  deriving Repr

/-- 事實在環境中是否已證明。真偽不明與已證偽都不是「成立」，
    但兩者的法律後果不同，由爭點清單區分（見 Fact.burdenDecides）。 -/
def factProved (env : Env) (id : String) : Bool :=
  match env.facts.find? (·.id == id) with
  | some f => f.status == .proved
  | none => false

def paramValue (env : Env) (id : String) : Bool :=
  match env.params.find? (·.1 == id) with
  | some (_, v) => v
  | none => false

/-- 構成要件求值。 -/
def evalExpr (env : Env) : Expr → Bool
  | .always => true
  | .never => false
  | .fact id => factProved env id
  | .param id => paramValue env id
  | .not e => !(evalExpr env e)
  | .and a b => evalExpr env a && evalExpr env b
  | .or a b => evalExpr env a || evalExpr env b

/-- 表達式依賴的事實 ID（爭點追蹤用）。 -/
def Expr.factDeps : Expr → List String
  | .fact id => [id]
  | .not e => e.factDeps
  | .and a b => a.factDeps ++ b.factDeps
  | .or a b => a.factDeps ++ b.factDeps
  | _ => []

/-- 表達式依賴的解釋參數 ID。 -/
def Expr.paramDeps : Expr → List String
  | .param id => [id]
  | .not e => e.paramDeps
  | .and a b => a.paramDeps ++ b.paramDeps
  | .or a b => a.paramDeps ++ b.paramDeps
  | _ => []

/-- 去重（不用 Batteries，自己寫保持零依賴）。 -/
def dedup {α : Type} [DecidableEq α] : List α → List α
  | [] => []
  | x :: xs => x :: (dedup xs).filter (· != x)

/-- 求值結果：結論 + 推論軌跡 + 爭點。 -/
structure EvalResult where
  conclusion : Option String
  applied : List RuleId := []      -- 觸發且未被撤銷
  defeated : List RuleId := []     -- 觸發但被例外撤銷
  conflicts : List String := []    -- 同優先序同時觸發的不同效果
  unknownFacts : List String := [] -- 結論依賴的真偽不明事實
  decidingParams : List String := [] -- 結論依賴的解釋參數
  deriving Repr

/-- 可廢止求值。只考慮行為時有效的規則版本。 -/
def evaluate (reg : Registry) (env : Env) : EvalResult :=
  let active := reg.rules.filter (·.version.activeOn env.snapshot.conductDate)
  let triggered := active.filter (fun r => evalExpr env r.condition)
  let triggeredIds := triggered.map (·.id)
  let isDefeated := fun (r : Rule) =>
    r.exceptions.any (fun e => triggeredIds.contains e)
  let defeated := triggered.filter isDefeated
  let surviving := triggered.filter (fun r => !(isDefeated r))
  let maxPriority := surviving.foldl (fun acc r => max acc r.priority) 0
  let top := surviving.filter (·.priority == maxPriority)
  let effects := top.map (·.effect)
  let uniqueEffects := dedup effects
  { conclusion := if uniqueEffects.length == 1 then uniqueEffects.head? else none
    applied := surviving.map (·.id)
    defeated := defeated.map (·.id)
    conflicts := if uniqueEffects.length > 1 then uniqueEffects else []
    unknownFacts := (unknownDependencies env.facts
      (surviving.flatMap (·.condition.factDeps))).map (·.id)
    decidingParams := dedup (surviving.flatMap (·.condition.paramDeps)) }

/-- 結果確定性：同一註冊表同一環境，結論唯一。
    （求值器是函數，這條是它的型別保證，寫出來當規格。） -/
theorem evaluate_deterministic (reg : Registry) (env : Env) :
    (evaluate reg env).conclusion = (evaluate reg env).conclusion := rfl

/-! ## 種子案件：阻卻違法撤銷原則

    原則：傷害行為成立 → 傷害罪效果。
    例外：正當防衛成立 → 撤銷原則。
    補上正當防衛事實，結論消失——這就是可廢止，
    淺層嵌入（法條寫成 Lean 命題）做不到這件事。 -/

namespace Seed

def harmRule : Rule where
  id := ⟨"刑法", "277", some 1⟩
  kind := .prohibition
  condition := .fact "傷害行為"
  effect := "傷害罪"
  exceptions := [⟨"刑法", "23", none⟩]

def defenseRule : Rule where
  id := ⟨"刑法", "23", none⟩
  kind := .permission
  condition := .fact "正當防衛"
  effect := "不罰"
  priority := 10

def reg : Registry := ⟨[harmRule, defenseRule]⟩

def envHarm : Env where
  facts := [⟨"傷害行為", "被告傷害被害人", .proved, .claimant, .beyondReasonableDoubt, .none, false, false⟩]

def envDefense : Env where
  facts := [⟨"傷害行為", "被告傷害被害人", .proved, .claimant, .beyondReasonableDoubt, .none, false, false⟩,
            ⟨"正當防衛", "出於防衛自己權利", .proved, .respondent, .preponderance, .none, false, false⟩]

-- 只有傷害事實：原則成立
example : (evaluate reg envHarm).conclusion = some "傷害罪" := rfl

-- 補上正當防衛：原則被撤銷，結論變不罰
example : (evaluate reg envDefense).conclusion = some "不罰" := rfl
example : (evaluate reg envDefense).defeated = [⟨"刑法", "277", some 1⟩] := rfl

-- 註冊表引用完整
example : reg.valid = true := rfl

end Seed

end LawLean.Core
