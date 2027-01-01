/-
  LawLean.Ledger.Seeds — 憲判/釋字/大法庭種子條目

  資料來源：憲法法庭 cons.judicial.gov.tw（釋字 813 + 憲判字）、
  司法院法學資料檢索 legal.judicial.gov.tw（大法庭/決議/判例）。
  全量抓取管線在 pipeline/，這裡先放人工確認的種子。
-/

import LawLean.Ledger.Ledger

namespace LawLean.Ledger

open LawLean.Core

/-- 釋字第 748 號（2017-05-24）：民法親屬編未保障同性婚姻違憲，
    2 年內修法，逾期準用婚姻章。定期失效 + 準用轉換的代表例。 -/
def j748 : LedgerEntry where
  id := "釋字第748號"
  authority := .constitutionalCourt
  targetRule := ⟨"民法", "972", none⟩
  effect := some (.deferredInvalid ⟨2019, 5, 24⟩ "準用民法婚姻章規定")
  decidedOn := ⟨2017, 5, 24⟩

def seedLedger : Ledger where
  entries := [j748]

example : (seedLedger.activeFor ⟨"民法", "972", none⟩ ⟨2020, 1, 1⟩).length = 1 := rfl
example : (seedLedger.activeFor ⟨"民法", "972", none⟩ ⟨2016, 1, 1⟩).length = 0 := rfl

end LawLean.Ledger
