/-
  LawLean.Core.Interpretation — 文字解釋參數

  「情節重大」「合理期限」這種開放結構詞彙不假裝能驗，
  把它變成明確參數，然後驗：
  - 同案同一用語解釋前後一致
  - 刑法解釋不越過可能文義界線（文義是外圍界線，不是第一關；
    體系、歷史、目的在框內平行互參，沒有硬性先後）
  - 敏感度：結論是否完全取決於某個參數怎麼填——
    是的話，爭點就在那個詞，系統直接標出來
-/

import LawLean.Core.Eval

namespace LawLean.Core

/-- 解釋方法。不是線性通關順序，是平行互參的視角清單。 -/
inductive InterpretationMethod where
  | literal     -- 文義（外圍界線）
  | systematic  -- 體系
  | historical  -- 歷史（老條文常無可用立法歷史）
  | purposive   -- 目的
  deriving DecidableEq, Repr

/-- 一個開放結構詞彙的解釋參數，附可能文義界線。
    `withinLiteralBounds` 是人的判斷輸入：
    這個填法有沒有越過可能文義，系統驗的是它有沒有被宣告。 -/
structure InterpretationParam where
  id : String
  term : String                 -- 例：「情節重大」
  sourceRule : RuleId
  value : Bool
  withinLiteralBounds : Bool    -- 是否在可能文義界線內
  methods : List InterpretationMethod := [.literal]
  factors : List String := []   -- 列入權衡的事實因子（爭點常在這裡）
  deriving Repr

/-- 刑法罪刑法定：不利被告的解釋不得越過可能文義界線（禁止類推）。
    回傳違規的參數清單。 -/
def literalBoundViolations (params : List InterpretationParam)
    (criminal : Bool) : List InterpretationParam :=
  if criminal then params.filter (fun p => !p.withinLiteralBounds) else []

/-- 同案同一用語一致性：同一詞彙在同一案件被填成不同值 = 不一致。 -/
def inconsistentTerms (params : List InterpretationParam) : List String :=
  let terms := dedup (params.map (·.term))
  terms.filter (fun t =>
    let values := (params.filter (·.term == t)).map (·.value)
    values.contains true && values.contains false)

/-- 敏感度分析：把某參數翻面，結論會不會變。
    會變 = 這個案子的勝負完全取決於這個詞怎麼解釋，
    這是最有用的爭點資訊。 -/
def outcomeDependsOn (reg : Registry) (env : Env) (paramId : String) : Bool :=
  let flipped : Env := { env with
    params := env.params.map (fun (k, v) => if k == paramId then (k, !v) else (k, v)) }
  (evaluate reg env).conclusion != (evaluate reg flipped).conclusion

end LawLean.Core
