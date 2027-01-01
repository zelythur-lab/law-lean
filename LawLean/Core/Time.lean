/-
  LawLean.Core.Time — 雙時間軸與時刻期間

  法律全部是時間問題，而且是兩個時間：
  - 效力適用時間：這條法在行為時是否有效
  - 裁判認知時間：裁判時法院知道什麼見解
  每個結論都帶快照標記，舊案件能用舊版規則重跑；
  刑法第 2 條從舊從輕需要多快照平行比較。
-/

import LawLean.Core.Date

namespace LawLean.Core

/-- 時刻：日期 + 當日時分。民法第 120 條第 1 項以時定期間即時起算。 -/
structure DateTime where
  date : Date
  hour : Nat
  minute : Nat
  deriving DecidableEq, Repr, Inhabited

/-- 加 n 小時（即時起算，滿 n 小時為終止）。 -/
def addHours (t : DateTime) (n : Nat) : DateTime :=
  let total := t.hour + n
  { date := addDays t.date (total / 24), hour := total % 24, minute := t.minute }

example : addHours ⟨⟨2027, 1, 1⟩, 23, 30⟩ 3 = ⟨⟨2027, 1, 2⟩, 2, 30⟩ := rfl
example : addHours ⟨⟨2027, 1, 1⟩, 10, 0⟩ 24 = ⟨⟨2027, 1, 2⟩, 10, 0⟩ := rfl

/-- 日期序比較（年月日字典序）。 -/
def Date.le (a b : Date) : Bool :=
  a.year < b.year || (a.year == b.year &&
    (a.month < b.month || (a.month == b.month && a.day ≤ b.day)))

def Date.lt (a b : Date) : Bool := a.le b && !(a == b)

/-- 規則版本：生效日、失效日（none = 仍有效）、版本號。 -/
structure Version where
  effectiveFrom : Date
  effectiveUntil : Option Date := none
  number : Nat := 1
  deriving DecidableEq, Repr

/-- 某版本在某日是否有效。 -/
def Version.activeOn (v : Version) (d : Date) : Bool :=
  v.effectiveFrom.le d &&
    match v.effectiveUntil with
    | none => true
    | some u => d.lt u

/-- 雙時間軸快照：行為時（效力適用）× 裁判時（認知）。
    同一案件可以開多個快照平行求值再比較。 -/
structure Snapshot where
  conductDate : Date    -- 行為時：用哪一版的法
  judgmentDate : Date   -- 裁判時：法院知道哪些見解
  deriving DecidableEq, Repr

/-- 從版本清單挑出在行為時有效的那一版（第一個符合的）。
    找不到回 none：行為時這條法還不存在或已失效，
    這本身就是一個要報告的結論，不是錯誤。 -/
def versionAt (versions : List Version) (snap : Snapshot) : Option Version :=
  versions.find? (·.activeOn snap.conductDate)

/-- 從舊從輕的形狀（刑法第 2 條）：行為時法與裁判時法平行求值，
    取對行為人最有利者。「有利」怎麼比是參數，不寫死。 -/
def mostFavorable {α : Type} (better : α → α → Bool)
    (conductResult judgmentResult : α) : α :=
  if better judgmentResult conductResult then judgmentResult else conductResult

theorem mostFavorable_keeps_conduct_when_not_better {α : Type}
    {better : α → α → Bool} {a b : α} (h : better b a = false) :
    mostFavorable better a b = a := by
  simp [mostFavorable, h]

end LawLean.Core
