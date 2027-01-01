/-
  LawLean.Expert.Expert — 法律專家系統

  定案形狀（2027-01-01）：不做自己的模型，不靠 AI 抽取當核心。
  專家系統 = 人工確認的規則庫 + 可廢止推論引擎 + 解釋報告。
  AI 抽取只當草稿助手，草稿過人工確認才進規則庫；
  推論本身是確定性的，kernel 驗證，每一步都可追溯到法條。

  用法：給案件事實（已證明的填 proved），引擎回結論、
  適用了哪些條、哪些被例外撤銷、哪些事實還真偽不明。
-/

import LawLean.Core.Eval

namespace LawLean.Expert

open LawLean.Core

/-- 種子規則庫：人工確認過的核心條文，逐步擴充。
    每條附原文，忠實度隨時可核對。 -/
def seedRegistry : Registry where
  rules := [
    { id := ⟨"民法", "12", none⟩, kind := .constitutive,
      condition := .fact "滿十八歲", effect := "成年",
      effectText := "滿十八歲為成年", sourceText := "滿十八歲為成年。" },
    { id := ⟨"民法", "15", none⟩, kind := .constitutive,
      condition := .fact "無行為能力人為意思表示",
      effect := "意思表示無效",
      effectText := "無行為能力人之意思表示無效",
      sourceText := "無行為能力人之意思表示，無效。" },
    { id := ⟨"民法", "71", none⟩, kind := .constitutive,
      condition := .fact "法律行為違反強制或禁止規定",
      effect := "法律行為無效",
      effectText := "違反強制或禁止規定之法律行為無效",
      sourceText := "法律行為，違反強制或禁止之規定者，無效。但其規定並不以之為無效者，不在此限。" },
    { id := ⟨"民法", "72", none⟩, kind := .constitutive,
      condition := .or (.fact "背於公共秩序") (.fact "背於善良風俗"),
      effect := "法律行為無效",
      effectText := "背於公序良俗之法律行為無效",
      sourceText := "法律行為，有背於公共秩序或善良風俗者，無效。" },
    { id := ⟨"民法", "184", some 1⟩, kind := .obligation,
      condition := .and (.or (.fact "故意") (.fact "過失"))
                       (.fact "不法侵害他人權利"),
      effect := "負損害賠償責任",
      effectText := "故意或過失不法侵害他人權利者，負損害賠償責任",
      sourceText := "因故意或過失，不法侵害他人之權利者，負損害賠償責任。",
      exceptions := [⟨"刑法", "23", none⟩] },
    { id := ⟨"刑法", "23", none⟩, kind := .permission,
      condition := .and (.fact "現在不法之侵害")
                       (.fact "出於防衛自己或他人權利"),
      effect := "不罰", effectText := "正當防衛不罰", priority := 10,
      sourceText := "對於現在不法之侵害，而出於防衛自己或他人權利之行為，不罰。" },
    { id := ⟨"民法", "217", some 1⟩, kind := .power,
      condition := .fact "被害人與有過失",
      effect := "法院得減輕或免除賠償",
      effectText := "被害人與有過失，法院得減輕賠償金額或免除之",
      sourceText := "損害之發生或擴大，被害人與有過失者，法院得減輕賠償金額，或免除之。" },
    { id := ⟨"民法", "767", some 1⟩, kind := .power,
      condition := .or (.fact "無權占有所有物") (.fact "侵奪所有物"),
      effect := "所有人得請求返還",
      effectText := "所有人對於無權占有或侵奪其所有物者，得請求返還之",
      sourceText := "所有人對於無權占有或侵奪其所有物者，得請求返還之。" },
    { id := ⟨"消費者保護法", "19", some 1⟩, kind := .power,
      condition := .and (.fact "通訊或訪問交易")
                       (.fact "收受商品或服務後七日內"),
      effect := "消費者得解除契約",
      effectText := "消費者得於七日內解除契約，無須說明理由",
      sourceText := "通訊交易或訪問交易之消費者，得於收受商品或接受服務後七日內，以退回商品或書面通知方式解除契約，無須說明理由及負擔任何費用或對價。" }
  ]

/-- 條文顯示名。 -/
def displayId (id : RuleId) : String :=
  id.law ++ "第" ++ id.article ++ "條" ++
    match id.paragraph with
    | some n => "第" ++ toString n ++ "項"
    | none => ""

/-- 解釋報告：結論 + 推論軌跡 + 爭點，給人看的文字。 -/
def report (reg : Registry) (env : Env) : String :=
  let r := evaluate reg env
  let nameOf := fun (id : RuleId) =>
    match reg.rules.find? (·.id == id) with
    | some rule => displayId id ++ "：" ++ rule.effectText
    | none => displayId id
  let lines := fun (title : String) (items : List String) =>
    if items.isEmpty then ""
    else title ++ "\n" ++ String.intercalate "\n"
      (items.map ("  - " ++ ·)) ++ "\n"
  "結論：" ++ r.conclusion.getD "（無規則觸發）" ++ "\n" ++
  lines "適用條文：" (r.applied.map nameOf) ++
  lines "被例外撤銷：" (r.defeated.map nameOf) ++
  lines "同時觸發競合（需優先序或人工判斷）：" r.conflicts ++
  lines "真偽不明事實（舉證責任決定）：" r.unknownFacts ++
  lines "決定勝負的解釋參數：" r.decidingParams

/-- 案件輸入捷徑：給已證明的事實清單。 -/
def caseEnv (provedFacts : List String) : Env where
  facts := provedFacts.map fun id =>
    { id := id, statement := id, status := .proved }

/- 種子案件驗證（kernel 驗算）：
   故意侵害他人權利 → 賠償責任；補正當防衛 → 被撤銷。 -/
example : (evaluate seedRegistry
    (caseEnv ["故意", "不法侵害他人權利"])).conclusion
    = some "負損害賠償責任" := rfl

example : (evaluate seedRegistry
    (caseEnv ["故意", "不法侵害他人權利",
              "現在不法之侵害", "出於防衛自己或他人權利"])).defeated
    = [⟨"民法", "184", some 1⟩] := rfl

end LawLean.Expert
