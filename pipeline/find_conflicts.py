#!/usr/bin/env python3
"""衝突掃描第一版：同條件不同效果、同條件義務對禁止。候選未確認。"""
import json
from collections import defaultdict

rules = json.load(open('docs/rules.json', encoding='utf-8'))
groups = defaultdict(list)
for r in rules:
    if r['condition']['type'] == 'fact':
        groups[r['condition']['id']].append(r)

conflicts = []
for cond, rs in groups.items():
    effects = {r['effect'] for r in rs}
    kinds = {r['kind'] for r in rs}
    if cond.startswith(('前項','前二項')) or cond in ('土地所有人',): continue
    if len(rs) > 1 and len(effects) > 1 and ('obligation' in kinds and 'prohibition' in kinds):
        conflicts.append({'condition': cond, 'rules': [
            {'statute': f"{r['law']}第{r['article']}條", 'kind': r['kind'],
             'effect': r.get('effectText') or r['effect']} for r in rs]})

json.dump(conflicts, open('docs/conflicts.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(f"衝突候選 {len(conflicts)} 組")
for c in conflicts[:10]:
    print(c['condition'], [r['statute'] for r in c['rules']])
