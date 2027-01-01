#!/usr/bin/env python3
"""L1 精簡版全量驗證：準用鏈、例外鏈、草稿結構。不做引用完整性。"""
import json, re, sqlite3, sys
from collections import defaultdict
sys.path.insert(0, 'pipeline')
from extract_rules import extract_all

db = sqlite3.connect('.lawdb/law.db')
rows = db.execute("select law_name, article_no, content from articles").fetchall()
print(f"條文 {len(rows)}")

# 準用鏈：準用第X條 / 準用前項 / 準用關於...之規定
zh = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
def zhnum(s):
    if s in zh: return zh[s]
    m = re.match(r'([一二三四五六七八九]?)十([一二三四五六七八九]?)', s)
    if m: return (zh.get(m.group(1),1)*10)+(zh.get(m.group(2),0))
    m = re.match(r'([一二三四五六七八九])百([一二三四五六七八九]?)十?([一二三四五六七八九]?)', s)
    if m: return zh[m.group(1)]*100+zh.get(m.group(2),0)*10+zh.get(m.group(3),0)
    return None

articles = {(r[0], re.sub(r'[^0-9-]','',r[1])) for r in rows}
zhuyong = []
for law, no, content in rows:
    for m in re.finditer(r'準用第([一二三四五六七八九十百千]+)條', content):
        n = zhnum(m.group(1))
        if n and (law, str(n)) not in articles and (law, f'{n}-1') not in articles:
            zhuyong.append((law, no, m.group(0)))
print(f"準用鏈斷裂候選 {len(zhuyong)}")
for z in zhuyong[:20]: print(' ', z)

# 草稿結構全量
bad = 0; total = 0; kinds = defaultdict(int)
for law, no, content in rows:
    if '條' not in no: continue
    try:
        drafts = extract_all({'law_name':law,'article_no':no,'content':content})
    except Exception as e:
        bad += 1; continue
    for d in drafts:
        total += 1; kinds[d[2]['kind']] += 1
        if d[2]['kind'] not in ('obligation','prohibition','permission','power','constitutive'): bad += 1
print(f"草稿 {total}，結構異常 {bad}")
print(dict(kinds))

# 例外鏈：exceptionText 有但主規則效果空
rules = json.load(open('docs/rules.json', encoding='utf-8'))
exc = [r for r in rules if r.get('exceptionText')]
empty = [r for r in exc if not (r.get('effectText') or r['effect'])]
print(f"民法例外 {len(exc)}，效果空 {len(empty)}")

report = f"""# L1 精簡版全量驗證報告

- 條文總數：{len(rows)}
- 準用鏈斷裂候選：{len(zhuyong)}（同法準用第X條查無該條，需人工確認跨法或已刪除）
- 草稿總數：{total}，結構異常：{bad}
- 種類分布：{dict(kinds)}
- 民法例外規則：{len(exc)}，效果空：{len(empty)}

引用完整性不做（既有專案已做）。
"""
open('pipeline/L1_REPORT.md','w',encoding='utf-8').write(report)
print('report written')
