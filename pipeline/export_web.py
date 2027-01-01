#!/usr/bin/env python3
"""匯出查詢介面：規則庫 JSON 內嵌單一 HTML，瀏覽器直接開。

JS 求值器鏡像 Lean Core.Eval 語意：觸發 -> 例外撤銷 ->
優先序 -> 同優先序多效果回報競合不硬選。
資料：民法全部規則式草稿 + 種子人工規則（例外關係在種子裡）。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_rules import extract_all  # noqa: E402

SEED = [
    {"law": "民法", "article": "184", "para": 1, "kind": "obligation",
     "condition": {"type": "and",
                   "a": {"type": "or", "a": {"type": "fact", "id": "故意"},
                         "b": {"type": "fact", "id": "過失"}},
                   "b": {"type": "fact", "id": "不法侵害他人權利"}},
     "effect": "負損害賠償責任",
     "effectText": "故意或過失不法侵害他人權利者，負損害賠償責任",
     "sourceText": "因故意或過失，不法侵害他人之權利者，負損害賠償責任。",
     "exceptions": [{"law": "刑法", "article": "23"}], "priority": 0},
    {"law": "刑法", "article": "23", "para": None, "kind": "permission",
     "condition": {"type": "and", "a": {"type": "fact", "id": "現在不法之侵害"},
                   "b": {"type": "fact", "id": "出於防衛自己或他人權利"}},
     "effect": "不罰", "effectText": "正當防衛不罰",
     "sourceText": "對於現在不法之侵害，而出於防衛自己或他人權利之行為，不罰。",
     "exceptions": [], "priority": 10},
]


def main():
    rules = list(SEED)
    seen = {(r["law"], r["article"], r["para"]) for r in rules}
    with open(".lawdb/articles.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["law_name"] != "民法" or "條" not in row["article_no"]:
                continue
            import re
            art = re.search(r"第\s*([\d\-]+)\s*條", row["article_no"]).group(1)
            for para, d in extract_all(row):
                if (row["law_name"], art, para) in seen:
                    continue
                rules.append({
                    "law": row["law_name"], "article": art, "para": para,
                    "kind": d["kind"], "condition": d["condition"],
                    "effect": d["effect"], "effectText": d["effectText"],
                    "sourceText": row["content"], "exceptions": [],
                    "priority": 0})
    os.makedirs("web", exist_ok=True)
    with open("web/rules.json", "w", encoding="utf-8") as f:
        json.dump(rules, f, ensure_ascii=False)
    print(f"{len(rules)} 條規則 -> web/rules.json")


if __name__ == "__main__":
    main()
