/-
  LawLean.Core.Date

  曆法地基：日期、閏年、逐日加減、星期。
  民法第 123 條第 1 項「稱月或年者，依曆計算」，
  所以這層只做國曆（Gregorian）曆法，不含任何法律判斷。
-/

namespace LawLean.Core

/-- 國曆日期。合法性另外用 `Date.Valid` 表示，不塞進型別，
    讓規則資料保持單純（深層嵌入：資料是資料，驗證是驗證）。 -/
structure Date where
  year : Nat
  month : Nat
  day : Nat
  deriving DecidableEq, Repr, Inhabited

/-- 閏年：能被 4 整除，且（不能被 100 整除或能被 400 整除）。 -/
def isLeapYear (y : Nat) : Bool :=
  (y % 4 == 0 && y % 100 != 0) || y % 400 == 0

/-- 每月天數。month 不在 1..12 時回 0，合法日期不會走到。 -/
def daysInMonth (y m : Nat) : Nat :=
  match m with
  | 1 => 31 | 2 => if isLeapYear y then 29 else 28 | 3 => 31 | 4 => 30
  | 5 => 31 | 6 => 30 | 7 => 31 | 8 => 31 | 9 => 30 | 10 => 31
  | 11 => 30 | 12 => 31
  | _ => 0

/-- 日期合法：月在 1..12、日在該月天數內。 -/
def Date.Valid (d : Date) : Prop :=
  1 ≤ d.month ∧ d.month ≤ 12 ∧ 1 ≤ d.day ∧ d.day ≤ daysInMonth d.year d.month

/-- 次日。 -/
def nextDay (d : Date) : Date :=
  if d.day < daysInMonth d.year d.month then
    { d with day := d.day + 1 }
  else if d.month < 12 then
    { year := d.year, month := d.month + 1, day := 1 }
  else
    { year := d.year + 1, month := 1, day := 1 }

/-- 前一日。 -/
def prevDay (d : Date) : Date :=
  if 1 < d.day then
    { d with day := d.day - 1 }
  else if 1 < d.month then
    { year := d.year, month := d.month - 1,
      day := daysInMonth d.year (d.month - 1) }
  else
    { year := d.year - 1, month := 12, day := 31 }

/-- 加 n 日，逐日遞迴。定義故意不用序號公式，
    這樣 `addDays_add` 這類性質用歸納法就證得出來。 -/
def addDays : Date → Nat → Date
  | d, 0 => d
  | d, n + 1 => addDays (nextDay d) n

theorem addDays_zero (d : Date) : addDays d 0 = d := rfl

/-- 先加 m 日再加 n 日，等於一次加 m+n 日。 -/
theorem addDays_add (d : Date) (m n : Nat) :
    addDays (addDays d m) n = addDays d (m + n) := by
  induction m generalizing d with
  | zero => simp [addDays]
  | succ m ih =>
    rw [show m + 1 + n = (m + n) + 1 from by omega]
    simp only [addDays]
    exact ih (nextDay d)

/-- 年月加 n 個月，回傳 (年, 月)，月保證落在 1..12（輸入合法時）。 -/
def addMonthsYM (y m n : Nat) : Nat × Nat :=
  let total := (m - 1) + n
  (y + total / 12, total % 12 + 1)

/-- 自 1970-01-01 起算的天數（Howard Hinnant 的 days_from_civil）。
    只用來算星期，不參與期間計算本身。 -/
def daysFromCivil (d : Date) : Int :=
  let y : Int := d.year
  let m : Int := d.month
  let y' := if m ≤ 2 then y - 1 else y
  let era := (if y' ≥ 0 then y' else y' - 399) / 400
  let yoe := y' - era * 400
  let mp := (m + 9) % 12
  let doy := (153 * mp + 2) / 5 + (d.day : Int) - 1
  let doe := yoe * 365 + yoe / 4 - yoe / 100 + doy
  era * 146097 + doe - 719468

/-- 星期：0 = 星期日，1 = 星期一，…，6 = 星期六。
    1970-01-01 是星期四，所以序號加 4 再取餘。 -/
def weekday (d : Date) : Int :=
  (daysFromCivil d + 4) % 7

def isSunday (d : Date) : Bool :=
  weekday d == 0

/-- 休息日順延（民法第 122 條的機械部分）：
    末日是休息日就往後推，直到不是休息日為止。
    「哪天算休息日」是外部資料（紀念日、政府公告），
    用參數 `isRest` 傳入，不寫死在核心裡。
    `fuel` 是遞迴上限，實務上連續休息日不會超過它。 -/
def shiftPastRest (isRest : Date → Bool) : Nat → Date → Date
  | 0, d => d
  | fuel + 1, d => if isRest d then shiftPastRest isRest fuel (nextDay d) else d

/-- 末日不是休息日，順延不改變它。 -/
theorem shiftPastRest_of_not_rest {isRest : Date → Bool} {fuel : Nat} {d : Date}
    (h : isRest d = false) :
    shiftPastRest isRest (fuel + 1) d = d := by
  simp [shiftPastRest, h]

end LawLean.Core
