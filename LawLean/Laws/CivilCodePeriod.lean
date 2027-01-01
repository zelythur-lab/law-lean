/-
  LawLean.Laws.CivilCodePeriod

  第一個垂直切片：民法第一編第五章「期日及期間」第 119–124 條。
  條文原文以全國法規資料庫為準（2027-01-01 查證）。

  這裡的形狀就是計畫書定的深層嵌入：
  期間規格是資料（PeriodSpec），求值器是函數（periodEnd），
  kernel 驗的是求值器的性質和每個具體案件的計算結果。
  例外優先（第 119 條「除有特別訂定外」）用可廢止語意建模：
  特別訂定存在時，一般規則的結論被撤銷。
-/

import LawLean.Core.Date

namespace LawLean.Laws.CivilCodePeriod

open LawLean.Core

/-- 型別化 RuleID：引用不存在的條文在編譯期就失敗，不用裸字串。 -/
inductive RuleId where
  | civil119  -- 適用範圍：除有特別訂定外，依本章計算
  | civil120  -- 起算：以時即時起算；以日/星期/月/年始日不算入
  | civil121  -- 終止：末日終止；相當日前一日；無相當日以月末日
  | civil122  -- 末日為休息日時，以次日代之
  | civil123  -- 月/年依曆計算；非連續每月 30 日、每年 365 日
  | civil124  -- 年齡自出生之日起算；出生月日不明之推定
  deriving DecidableEq, Repr

inductive PeriodUnit where
  | hours | days | weeks | months | years
  deriving DecidableEq, Repr

/-- 期間規格（規則資料）。`continuous = false` 是第 123 條第 2 項
    的非連續計算：每月固定 30 日、每年固定 365 日。 -/
structure PeriodSpec where
  amount : Nat
  unit : PeriodUnit
  continuous : Bool := true
  deriving DecidableEq, Repr

/-- 以月定期間的末日（第 120 條第 2 項 + 第 121 條第 2 項）。

    起算日 = 始日的次日（始日不算入）。
    末日 = 最後之月與起算日相當日的前一日；
    最後之月無相當日者，以該月末日為末日。

    例：1/15 始、1 個月 → 起算 1/16、相當日 2/16、末日 2/15。
        1/31 始、1 個月 → 起算 2/1、相當日 3/1、末日 2/28。
        2/28 始、1 個月 → 起算 3/1、相當日 4/1、末日 3/31。
        1/30 始、1 個月 → 起算 1/31、2 月無 31 日、末日 2/28。 -/
def periodEndMonths (start : Date) (n : Nat) : Date :=
  let s := nextDay start
  let (y, m) := addMonthsYM s.year s.month n
  if s.day ≤ daysInMonth y m then
    prevDay { year := y, month := m, day := s.day }
  else
    { year := y, month := m, day := daysInMonth y m }

/-- 一般規則求值：給始日和期間規格，算出期間末日。
    以時定期間（第 120 條第 1 項）需要時刻而非日期，
    回傳 none，時刻版求值器之後再接。 -/
def periodEnd (start : Date) (spec : PeriodSpec) : Option Date :=
  match spec.unit with
  | .hours => none
  | .days => some (addDays start spec.amount)
  | .weeks => some (addDays start (7 * spec.amount))
  | .months =>
    if spec.continuous then some (periodEndMonths start spec.amount)
    else some (addDays start (30 * spec.amount))
  | .years =>
    if spec.continuous then some (periodEndMonths start (12 * spec.amount))
    else some (addDays start (365 * spec.amount))

/-- 第 119 條的可廢止語意：有特別訂定時，特別訂定撤銷一般規則；
    沒有特別訂定，才用本章的一般計算。
    這是整個核心「例外優先於原則」的最小種子。 -/
def periodEndWithSpecial (start : Date) (spec : PeriodSpec)
    (special : Option Date) : Option Date :=
  match special with
  | some d => some d
  | none => periodEnd start spec

/-- 例外必優先：特別訂定存在時，結果就是它，跟一般規則算出什麼無關。 -/
theorem special_overrides_general (start : Date) (spec : PeriodSpec) (d : Date) :
    periodEndWithSpecial start spec (some d) = some d := rfl

/-- 無特別訂定時，退回一般規則。 -/
theorem no_special_uses_general (start : Date) (spec : PeriodSpec) :
    periodEndWithSpecial start spec none = periodEnd start spec := rfl

/-- 第 122 條：應為意思表示或給付的末日若為休息日，以次日代之
    （連續休息日就一直順延）。休息日集合是外部參數，
    預設只認星期日，紀念日由呼叫端補進 `isRest`。 -/
def applyRestDayShift (isRest : Date → Bool) (d : Date) : Date :=
  shiftPastRest isRest 31 d

/-- 第 124 條：年齡自出生之日起算（注意：這條是第 120 條
    「始日不算入」的例外，出生當日就起算）。
    回傳在 `on` 這天已滿的歲數。
    待查證爭點：2/29 出生者在非閏年何時滿歲（2/28 或 3/1），
    目前實作是 3/1 才滿，之後接裁判見解再定。 -/
def ageOn (birth on : Date) : Nat :=
  let years := on.year - birth.year
  if on.month < birth.month ∨ (on.month = birth.month ∧ on.day < birth.day) then
    years - 1
  else
    years

/-- 第 124 條第 2 項推定：出生月日無從確定，推定 7 月 1 日出生；
    知月不知日，推定該月 15 日出生。
    這是「擬制/推定改寫事實」的最小例子：輸入不完整，
    法律直接給一個確定值讓後續計算能跑。 -/
def presumedBirthDate (year : Nat) (month : Option Nat) : Date :=
  match month with
  | none => { year := year, month := 7, day := 1 }
  | some m => { year := year, month := m, day := 15 }

/-! ## 差別測試種子：具體案件，kernel 逐一驗算

    之後接真實判決時，這裡換成判決的事實清單與實際結論，
    系統輸出不一致就亮紅燈回查抽取錯誤。 -/

-- 第 120 條第 2 項：1/1 始、3 日，始日不算入，末日 1/4
example : periodEnd ⟨2027, 1, 1⟩ ⟨3, .days, true⟩ = some ⟨2027, 1, 4⟩ := rfl

-- 2 星期：1/1 始，末日 1/15
example : periodEnd ⟨2027, 1, 1⟩ ⟨2, .weeks, true⟩ = some ⟨2027, 1, 15⟩ := rfl

-- 第 121 條第 2 項本文：1/15 始、1 個月，末日 2/15
example : periodEnd ⟨2027, 1, 15⟩ ⟨1, .months, true⟩ = some ⟨2027, 2, 15⟩ := rfl

-- 月末始日：1/31 始、1 個月，末日 2/28（2027 非閏年）
example : periodEnd ⟨2027, 1, 31⟩ ⟨1, .months, true⟩ = some ⟨2027, 2, 28⟩ := rfl

-- 閏年：2024/1/31 始、1 個月，末日 2/29
example : periodEnd ⟨2024, 1, 31⟩ ⟨1, .months, true⟩ = some ⟨2024, 2, 29⟩ := rfl

-- 2/28 始、1 個月：起算 3/1 是月之始日，末日 3/31
example : periodEnd ⟨2027, 2, 28⟩ ⟨1, .months, true⟩ = some ⟨2027, 3, 31⟩ := rfl

-- 第 121 條第 2 項但書：1/30 始、1 個月，2 月無相當日，末日 2/28
example : periodEnd ⟨2027, 1, 30⟩ ⟨1, .months, true⟩ = some ⟨2027, 2, 28⟩ := rfl

-- 跨年：12/31 始、1 個月，末日次年 1/31
example : periodEnd ⟨2026, 12, 31⟩ ⟨1, .months, true⟩ = some ⟨2027, 1, 31⟩ := rfl

-- 1 年：2024/2/29 始，末日 2025/2/28
example : periodEnd ⟨2024, 2, 29⟩ ⟨1, .years, true⟩ = some ⟨2025, 2, 28⟩ := rfl

-- 第 123 條第 2 項非連續：1 個月固定 30 日，1/1 始末日 1/31
example : periodEnd ⟨2027, 1, 1⟩ ⟨1, .months, false⟩ = some ⟨2027, 1, 31⟩ := rfl

-- 第 122 條：2027/1/3 是星期日，末日順延到 1/4
example : isSunday ⟨2027, 1, 3⟩ = true := rfl
example : applyRestDayShift isSunday ⟨2027, 1, 3⟩ = ⟨2027, 1, 4⟩ := rfl
-- 末日不是休息日就不動
example : applyRestDayShift isSunday ⟨2027, 1, 4⟩ = ⟨2027, 1, 4⟩ := rfl

-- 第 124 條：2010/1/1 出生，2027/1/1 滿 17 歲，前一天還 16
example : ageOn ⟨2010, 1, 1⟩ ⟨2027, 1, 1⟩ = 17 := rfl
example : ageOn ⟨2010, 1, 1⟩ ⟨2026, 12, 31⟩ = 16 := rfl

-- 第 124 條第 2 項推定
example : presumedBirthDate 2010 none = ⟨2010, 7, 1⟩ := rfl
example : presumedBirthDate 2010 (some 3) = ⟨2010, 3, 15⟩ := rfl

end LawLean.Laws.CivilCodePeriod
