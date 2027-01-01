/-
  LawLean.Core.Norm — 規範本體與規則 IR

  深層嵌入的核心資料結構：法條不是 Lean 命題，是餵給求值器的資料。
  - 規範分一階行為規範（義務/禁止/許可）與權能/構成性規則
    （Hohfeld：形成權、代理權、契約成立這類「滿足條件構成 X」）
  - 跨條文引用用型別化 RuleID，註冊表在建置時驗證引用存在，
    不直接 import 其他法條模組（避免循環依賴）
  - 競合不是全序：優先序是欄位，例外關係是顯式清單，
    同時觸發（請求權併存）由求值器回報而非硬選一個
-/

import LawLean.Core.Fact
import LawLean.Core.Time

namespace LawLean.Core

/-- 型別化規則識別：哪部法、哪一條、哪一項。
    例：⟨"民法", "120", some 2⟩。 -/
structure RuleId where
  law : String
  article : String
  paragraph : Option Nat := none
  deriving DecidableEq, Repr, Inhabited

/-- 規範種類。權能與構成性規則是民法總則與憲法審查的地基，
    沒有這層，代理授與、契約成立、違憲宣告都寫不出來。 -/
inductive NormKind where
  | obligation    -- 義務（應）
  | prohibition   -- 禁止（不得）
  | permission    -- 許可（得）
  | power         -- 權能（形成權、代理權、審查權）
  | constitutive  -- 構成性規則（滿足條件即構成某法律狀態）
  deriving DecidableEq, Repr

/-- 構成要件表達式（法律 IR/AST）。
    `fact` 引用事實主張，`param` 是解釋參數（開放結構詞彙的填值），
    兩者都是求值時的輸入，不是寫死的真假。 -/
inductive Expr where
  | always
  | never
  | fact (id : String)
  | param (id : String)
  | not (e : Expr)
  | and (a b : Expr)
  | or (a b : Expr)
  deriving Repr, Inhabited

/-- 一條規則：構成要件 → 法律效果，加例外與優先序。
    例外以可廢止語意撤銷原則效果（見 Eval）。 -/
structure Rule where
  id : RuleId
  kind : NormKind
  condition : Expr
  effect : String              -- 法律效果識別（結論）
  effectText : String := ""    -- 效果的自然語言（反向翻譯核對用）
  sourceText : String := ""    -- 法條原文（忠實度核對用）
  priority : Nat := 0          -- 競合優先序（特別法、後法、位階）
  exceptions : List RuleId := []  -- 能撤銷本條的例外規則
  version : Version := ⟨⟨1912, 1, 1⟩, none, 1⟩
  deriving Repr

/-- 規則註冊表：全部規則資料的集合。模組之間不互相 import，
    求值時查表組裝，依賴方向只有一個。 -/
structure Registry where
  rules : List Rule
  deriving Repr

def Registry.find (reg : Registry) (id : RuleId) : Option Rule :=
  reg.rules.find? (·.id == id)

/-- 註冊表驗證：所有例外引用都指得到真實規則。
    引用不存在的 ID 在這裡被抓出來，不等到求值時才爆。 -/
def Registry.danglingRefs (reg : Registry) : List RuleId :=
  reg.rules.flatMap (fun r =>
    r.exceptions.filter (fun e => (reg.find e).isNone))

/-- 重複 RuleID 檢查。 -/
def Registry.duplicateIds (reg : Registry) : List RuleId :=
  let ids := reg.rules.map (·.id)
  ids.filter (fun id => (ids.filter (· == id)).length > 1)

/-- 註冊表是否乾淨：無懸空引用、無重複 ID。 -/
def Registry.valid (reg : Registry) : Bool :=
  reg.danglingRefs.isEmpty && reg.duplicateIds.isEmpty

end LawLean.Core
