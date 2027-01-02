#!/usr/bin/env python3
"""衝突掃描第二版：過濾純主詞假碰撞，聚焦義務/禁止對立與同條件多效果。

輸出均為未經人工確認之候選（humanConfirmed: false），
不可直接當作已確認漏洞報告。
"""
import json
import re
from collections import defaultdict

# 純主詞/通稱名詞，單獨出現不是構成要件條件，易造成大量假衝突
GENERIC_SUBJECTS = {
    "法院", "法人", "債權人", "債務人", "承租人", "出租人", "買受人", "出賣人",
    "監護人", "輔助人", "清算人", "董事", "社員", "合夥人", "委任人", "受任人",
    "當事人", "第三人", "繼承人", "被繼承人", "夫妻", "父母", "未成年人", "本人",
    "代理人", "保證人", "質權人", "抵押權人", "典權人", "農育權人", "地上權人",
    "運送人", "承攬人", "定作人", "寄託人", "受寄人", "僱用人", "受僱人", "所有人",
    "占有人", "共有人", "持有人", "執票人", "發行人", "受益人", "管理人", "遺囑執行人",
    "前項情形", "前項規定", "前項請求權", "各該規定",
}


def is_substantive_condition(cond_id):
    c = cond_id.strip()
    if len(c) < 5:
        return False
    if c in GENERIC_SUBJECTS:
        return False
    if re.fullmatch(r"(前項|本條|第一項|第二項).{0,3}", c):
        return False
    return True


def main():
    rules = json.load(open('docs/rules.json', encoding='utf-8'))
    groups = defaultdict(list)
    for r in rules:
        if r['condition']['type'] == 'fact':
            cid = r['condition']['id'].strip()
            if is_substantive_condition(cid):
                groups[cid].append(r)

    conflicts = []
    for cond, rs in groups.items():
        effects = {r.get('effectText') or r['effect'] for r in rs}
        kinds = {r['kind'] for r in rs}
        # 義務 vs 禁止 為高優先衝突候選；或同實質條件 >= 3 種不同效果
        is_deontic_clash = ('obligation' in kinds and 'prohibition' in kinds)
        if len(rs) > 1 and len(effects) > 1 and (is_deontic_clash or len(effects) >= 3):
            conflicts.append({
                'condition': cond,
                'severity': 'deontic_clash' if is_deontic_clash else 'multi_effect',
                'humanConfirmed': False,
                'rules': [
                    {
                        'statute': f"{r['law']}第{r['article']}條" + (f"第{r['para']}項" if r.get('para') else ""),
                        'kind': r['kind'],
                        'effect': r.get('effectText') or r['effect'],
                        'exceptionText': r.get('exceptionText', ''),
                    }
                    for r in rs
                ],
            })

    conflicts.sort(key=lambda c: (0 if c['severity'] == 'deontic_clash' else 1, -len(c['rules'])))
    json.dump(conflicts, open('docs/conflicts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"實質條件衝突候選 {len(conflicts)} 組（obligation vs prohibition: {sum(1 for c in conflicts if c['severity']=='deontic_clash')}）")
    for c in conflicts[:10]:
        print(' ', c['severity'], c['condition'], [r['statute'] for r in c['rules']])


if __name__ == '__main__':
    main()
