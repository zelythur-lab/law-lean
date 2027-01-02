#!/usr/bin/env python3
"""extract_rules 條件切分回歸測試：python3 pipeline/test_extract_rules.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_rules import extract, validate_draft

CASES = [
    # (原文, kind, 條件 id 或 None=always, 效果含, 例外含)
    ("限制行為能力人未得法定代理人之允許，所訂立之契約，須經法定代理人之承認，始生效力。",
     "obligation", "限制行為能力人未得法定代理人之允許，所訂立之契約", "須經法定代理人之承認", ""),
    ("前項但書規定，於本條準用之。", "constitutive", None, "前項但書規定", ""),
    ("未成年人，未得法定代理人允許，所為之單獨行為，無效。但純獲法律上利益者，不在此限。",
     "constitutive", "未成年人，未得法定代理人允許，所為之單獨行為", "無效", "不在此限"),
    ("除本法另有規定，或其他法律有特別規定外，應依本法辦理。",
     "obligation", None, "應依本法辦理", "除本法另有規定，或其他法律有特別規定外"),
    ("除經主管機關核准，並繳納費用外，不得營業。",
     "prohibition", None, "不得營業", "除經主管機關核准，並繳納費用外"),
    ("申請人應檢附文件。但文件不齊全者，應通知補正。但逾期未補正者，駁回之。",
     "obligation", "申請人", "應檢附文件", "但逾期未補正者"),
    ("行為人非經所有人同意，不得處分其物。", "prohibition", "行為人非經所有人同意", "不得處分其物", ""),
    ("取得許可者，應繳納規費。", "obligation", "取得許可", "應繳納規費", ""),
    ("如有違反前項規定者，主管機關得廢止許可。", "permission", "有違反前項規定", "主管機關得廢止許可", ""),
    ("因故意或過失，不法侵害他人之權利者，負損害賠償責任。",
     "obligation", "因故意或過失，不法侵害他人之權利", "負損害賠償責任", ""),
]


def main():
    failed = 0
    for text, kind, cond_id, effect_has, exc_has in CASES:
        d = extract({"content": text})
        err = validate_draft(d)
        got_cond = d["condition"].get("id") if d["condition"]["type"] == "fact" else None
        ok = (err is None and d["kind"] == kind and got_cond == cond_id
              and effect_has in d["effectText"] and exc_has in d["exceptionText"])
        if not ok:
            failed += 1
            print(f"FAIL {text}\n  got kind={d['kind']} cond={got_cond} "
                  f"effect={d['effectText']} exc={d['exceptionText']} err={err}")
    print(f"{len(CASES) - failed}/{len(CASES)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
