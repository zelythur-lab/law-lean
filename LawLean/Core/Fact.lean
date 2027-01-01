/-
  LawLean.Core.Fact — 主體與事實

  事實不是真假值，也不是互斥四態，不同維度分開建模：
  - 認定結果：已證明存在／已證偽／真偽不明（只有真偽不明
    觸發客觀舉證責任的敗訴分配）
  - 舉證規則：責任歸屬、證明標準、推定（可反駁/不可反駁）、擬制
  - 自認（民事）與自白（刑事，補強法則）分開
  - 證據能力是前置閘門，未過閘門的證據不進事實認定
  - 主體屬性隨時間變動（年齡、行為能力、監護宣告、法人解散）
-/

import LawLean.Core.Date

namespace LawLean.Core

/-- 主體：自然人、法人、機關。 -/
inductive SubjectKind where
  | naturalPerson | legalPerson | agency
  deriving DecidableEq, Repr

structure Subject where
  id : String
  kind : SubjectKind
  deriving DecidableEq, Repr

/-- 主體動態屬性：帶生效日的狀態，不是靜態型別。 -/
structure SubjectState where
  subject : Subject
  capacity : Bool        -- 有無行為能力（簡化；之後分完全/限制/無）
  underGuardianship : Bool := false
  dissolved : Bool := false  -- 法人解散
  asOf : Date
  deriving Repr

/-- 事實認定結果。只有 `unknown`（真偽不明）觸發舉證責任分配；
    `disproved`（已證偽）是確定結論，不觸發。 -/
inductive FactStatus where
  | proved      -- 已證明存在
  | disproved   -- 已證偽（認定不存在）
  | unknown     -- 真偽不明 non liquet
  deriving DecidableEq, Repr

/-- 證明標準。 -/
inductive ProofStandard where
  | preponderance      -- 民事：優勢證據
  | beyondReasonableDoubt  -- 刑事：超越合理懷疑
  | clearAndConvincing -- 中間標準（部分民事/行政）
  deriving DecidableEq, Repr

/-- 舉證責任歸屬。 -/
inductive BurdenBearer where
  | claimant | respondent | court  -- 主張者／相對人／法院職權
  deriving DecidableEq, Repr

/-- 推定與擬制：推定是舉證規則，擬制是改寫事實的實體規則。 -/
inductive Presumption where
  | none
  | rebuttable    -- 法律推定，可反駁
  | irrebuttable  -- 不可反駁推定
  | fiction       -- 擬制（視為）
  deriving DecidableEq, Repr

/-- 一個事實主張的完整維度。 -/
structure FactClaim where
  id : String
  statement : String
  status : FactStatus := .unknown
  burden : BurdenBearer := .claimant
  standard : ProofStandard := .preponderance
  presumption : Presumption := .none
  admitted : Bool := false    -- 民事自認（家事/職權探知事件排除效力，另行標記）
  confessed : Bool := false   -- 刑事自白（受補強法則拘束，不能單獨證明）
  deriving Repr

/-- 證據能力閘門：違法取證排除、傳聞法則。
    未過閘門的證據不進事實認定。 -/
structure Evidence where
  id : String
  supportsFact : String
  admissible : Bool
  exclusionReason : Option String := none
  deriving Repr

/-- 只有通過閘門的證據能用來認定事實。 -/
def usableEvidence (evs : List Evidence) (factId : String) : List Evidence :=
  evs.filter (fun e => e.admissible && e.supportsFact == factId)

/-- 真偽不明時，舉證責任決定誰敗訴：負舉證責任者承擔不利。
    這是「人的判斷變參數」在事實層的形狀：
    法官認定不了，系統照規則分配後果並標明爭點。 -/
def burdenDecides (f : FactClaim) : Option BurdenBearer :=
  match f.status with
  | .unknown => some f.burden
  | _ => none

theorem burden_only_on_unknown {f : FactClaim}
    (h : f.status = .proved) : burdenDecides f = none := by
  simp [burdenDecides, h]

/-- 判決不得偷用真偽不明的事實：檢查結論依賴的事實清單，
    回傳其中真偽不明的（爭點清單的一部分）。 -/
def unknownDependencies (facts : List FactClaim) (usedIds : List String) :
    List FactClaim :=
  facts.filter (fun f => usedIds.contains f.id && f.status == .unknown)

end LawLean.Core
