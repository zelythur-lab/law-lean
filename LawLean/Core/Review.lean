/-
  LawLean.Core.Review — 價值取捨與審查管線

  比例原則四步驟做成強制管線：沒交出前一步的判斷，
  不准進下一步。權重不偽量化——憲法權利沒有全域固定權重，
  系統只驗流程走完、宣告與結論一致，不驗加減法。
  必要性（最小侵害）無法在開放集合上證明，
  改成相對於有限替代方案集合做比較。
  多套審查管線並存：比例原則、平等權、明確性、信賴保護、法律保留。
-/

namespace LawLean.Core

/-- 審查管線種類。 -/
inductive ReviewPipeline where
  | proportionality   -- 比例原則
  | equality          -- 平等權審查
  | clarity           -- 法律明確性
  | legitimateExpectation  -- 信賴保護
  | legalReservation  -- 層級化法律保留
  deriving DecidableEq, Repr

/-- 比例原則每一步的判斷（人的輸入）與理由。
    理由必填：沒有理由的判斷在管線裡不算完成。 -/
structure ReviewStep where
  passed : Bool
  reason : String
  deriving Repr

/-- 比例原則四步驟，型別上強制齊全：
    目的正當 → 適合性 → 必要性 → 衡平性。 -/
structure ProportionalityReview where
  legitimateAim : ReviewStep
  suitability : ReviewStep
  necessity : ReviewStep
  balancing : ReviewStep
  deriving Repr

/-- 管線結論：四步全過且每步有理由才算通過。
    任一步沒過，後面步驟的判斷不採計（跳步無效）。 -/
def ProportionalityReview.passed (r : ProportionalityReview) : Bool :=
  let steps := [r.legitimateAim, r.suitability, r.necessity, r.balancing]
  steps.all (fun s => s.passed && !s.reason.isEmpty)

/-- 第一個沒過的步驟（0 起算），全過回 none。
    告訴使用者審查死在哪一步。 -/
def ProportionalityReview.firstFailure (r : ProportionalityReview) : Option Nat :=
  let steps := [r.legitimateAim, r.suitability, r.necessity, r.balancing]
  steps.findIdx? (fun s => !(s.passed && !s.reason.isEmpty))

/-- 必要性對有限替代集合：被審查手段的侵害程度，
    不得高於任一同樣能達成目的的替代方案。
    侵害程度是人的宣告輸入，系統驗比較關係。 -/
structure Alternative where
  name : String
  achievesAim : Bool
  intrusion : Nat   -- 侵害程度（宣告值，非全域權重）
  deriving Repr

def necessityHolds (chosen : Alternative) (alternatives : List Alternative) : Bool :=
  alternatives.all (fun a =>
    !a.achievesAim || chosen.intrusion ≤ a.intrusion)

/-- 平等權審查：差別待遇要有正當理由，且分類與目的有合理關聯。
    審查密度（寬鬆/中度/嚴格）是參數，由裁判見解帳本填入。 -/
inductive ScrutinyLevel where
  | rationalBasis | intermediate | strict
  deriving DecidableEq, Repr

structure EqualityReview where
  classification : String
  justification : ReviewStep
  scrutiny : ScrutinyLevel
  deriving Repr

end LawLean.Core
