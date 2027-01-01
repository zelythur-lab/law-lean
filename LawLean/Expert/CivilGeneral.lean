/-
  LawLean.Expert.CivilGeneral — 民法總則規則庫（第 1–48 條人工確認版）

  來源：教師模型草稿（Colab Qwen2.5-7B，50 條合法 49）
  經人工逐條審查修正後入庫。草稿常見錯：kind 分錯
  （構成性誤判 prohibition）、簡體字混入、多項條文只抽第一項、
  雙重否定翻反。入庫版以條文原文為準逐條改寫。
-/

import LawLean.Expert.Expert

namespace LawLean.Expert

open LawLean.Core

def civilGeneralRegistry : Registry where
  rules := [
    { id := ⟨"民法", "1", none⟩, kind := .constitutive,
      condition := .fact "法律所未規定",
      effect := "依習慣；無習慣者依法理",
      effectText := "民事法律未規定者依習慣，無習慣者依法理",
      sourceText := "民事，法律所未規定者，依習慣；無習慣者，依法理。" },
    { id := ⟨"民法", "2", none⟩, kind := .constitutive,
      condition := .not (.or (.fact "背於公共秩序") (.fact "背於善良風俗")),
      effect := "習慣得適用",
      effectText := "民事所適用之習慣，以不背於公序良俗者為限",
      sourceText := "民事所適用之習慣，以不背於公共秩序或善良風俗者為限。" },
    { id := ⟨"民法", "6", none⟩, kind := .constitutive,
      condition := .fact "出生", effect := "有權利能力",
      effectText := "人之權利能力始於出生、終於死亡",
      sourceText := "人之權利能力，始於出生，終於死亡。" },
    { id := ⟨"民法", "7", none⟩, kind := .constitutive,
      condition := .and (.fact "胎兒") (.fact "將來非死產"),
      effect := "視為既已出生",
      effectText := "胎兒以將來非死產者為限，關於其個人利益之保護，視為既已出生",
      sourceText := "胎兒以將來非死產者為限，關於其個人利益之保護，視為既已出生。" },
    { id := ⟨"民法", "8", some 1⟩, kind := .power,
      condition := .and (.fact "失蹤滿七年")
                       (.fact "利害關係人或檢察官聲請"),
      effect := "法院得為死亡之宣告",
      effectText := "失蹤人失蹤滿七年，法院得因聲請為死亡之宣告",
      sourceText := "失蹤人失蹤滿七年後，法院得因利害關係人或檢察官之聲請，為死亡之宣告。" },
    { id := ⟨"民法", "11", none⟩, kind := .constitutive,
      condition := .and (.fact "二人以上同時遇難")
                       (.fact "不能證明死亡先後"),
      effect := "推定同時死亡",
      effectText := "二人以上同時遇難不能證明死亡先後，推定同時死亡",
      sourceText := "二人以上同時遇難，不能證明其死亡之先後時，推定其為同時死亡。" },
    { id := ⟨"民法", "13", some 1⟩, kind := .constitutive,
      condition := .fact "未滿七歲", effect := "無行為能力",
      effectText := "未滿七歲之未成年人無行為能力",
      sourceText := "未滿七歲之未成年人，無行為能力。" },
    { id := ⟨"民法", "13", some 2⟩, kind := .constitutive,
      condition := .and (.fact "滿七歲以上") (.fact "未成年"),
      effect := "有限制行為能力",
      effectText := "滿七歲以上之未成年人有限制行為能力",
      sourceText := "滿七歲以上之未成年人，有限制行為能力。" },
    { id := ⟨"民法", "16", none⟩, kind := .prohibition,
      condition := .always, effect := "權利能力及行為能力不得拋棄",
      effectText := "權利能力及行為能力不得拋棄",
      sourceText := "權利能力及行為能力，不得拋棄。" },
    { id := ⟨"民法", "20", some 1⟩, kind := .constitutive,
      condition := .and (.fact "以久住之意思") (.fact "住於一定地域"),
      effect := "設定住所於該地",
      effectText := "以久住之意思住於一定地域，即為設定住所",
      sourceText := "依一定事實，足認以久住之意思，住於一定之地域者，即為設定其住所於該地。" },
    { id := ⟨"民法", "25", none⟩, kind := .prohibition,
      condition := .not (.fact "依本法或其他法律規定"),
      effect := "法人不得成立",
      effectText := "法人非依本法或其他法律之規定不得成立",
      sourceText := "法人非依本法或其他法律之規定，不得成立。" },
    { id := ⟨"民法", "26", none⟩, kind := .constitutive,
      condition := .and (.fact "法人") (.not (.fact "專屬於自然人之權利義務")),
      effect := "有享受權利負擔義務之能力",
      effectText := "法人於法令限制內有權利能力，專屬於自然人者除外",
      sourceText := "法人於法令限制內，有享受權利負擔義務之能力。但專屬於自然人之權利義務，不在此限。" },
    { id := ⟨"民法", "30", none⟩, kind := .prohibition,
      condition := .not (.fact "向主管機關登記"),
      effect := "法人不得成立",
      effectText := "法人非經向主管機關登記不得成立",
      sourceText := "法人非經向主管機關登記，不得成立。" },
    { id := ⟨"民法", "35", some 1⟩, kind := .obligation,
      condition := .fact "法人財產不能清償債務",
      effect := "董事應即向法院聲請破產",
      effectText := "法人財產不能清償債務，董事應即聲請破產",
      sourceText := "法人之財產不能清償債務時，董事應即向法院聲請破產。" },
    { id := ⟨"民法", "40", some 2⟩, kind := .constitutive,
      condition := .and (.fact "法人解散") (.fact "清算未終結"),
      effect := "在清算必要範圍內視為存續",
      effectText := "法人至清算終結止，在清算之必要範圍內視為存續",
      sourceText := "法人至清算終結止，在清算之必要範圍內，視為存續。" },
    { id := ⟨"民法", "44", some 1⟩, kind := .prohibition,
      condition := .and (.fact "以公益為目的之法人解散")
                       (.fact "賸餘財產歸屬自然人或營利團體"),
      effect := "不得歸屬",
      effectText := "公益法人解散時賸餘財產不得歸屬於自然人或營利團體",
      sourceText := "但以公益為目的之法人解散時，其賸餘財產不得歸屬於自然人或以營利為目的之團體。" }
  ]

/-- 合併規則庫：種子 + 民法總則。 -/
def fullRegistry : Registry where
  rules := seedRegistry.rules ++ civilGeneralRegistry.rules

-- 多條同時觸發時結論為 none、效果進 conflicts，不硬選；
-- 專家系統的正確輸出是適用條文清單加爭點，不是單一結論。
example : (evaluate fullRegistry
    (caseEnv ["未滿七歲"])).applied.contains ⟨"民法", "13", some 1⟩
    = true := rfl

example : (evaluate fullRegistry
    (caseEnv ["失蹤滿七年", "利害關係人或檢察官聲請"])).applied.contains
    ⟨"民法", "8", some 1⟩ = true := rfl

end LawLean.Expert
