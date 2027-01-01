#!/usr/bin/env python3
"""全量完整格式分片匯出，串流版：一次只留一片，1GB 機器也跑得動。"""
import sqlite3, sys, json, re, os
sys.path.insert(0, 'pipeline')
from extract_rules import extract_all

os.makedirs('docs/shards-full', exist_ok=True)
db = sqlite3.connect('.lawdb/law.db')
rows = db.execute(
    "select law_name,article_no,content from articles "
    "where article_no like '%條%' order by law_name")

manifest = []; cur = []; cur_laws = []; cur_count = 0; idx = 0; total = 0

def flush():
    global cur, cur_laws, cur_count, idx
    if not cur:
        return
    fn = f'shard_{idx}.json'; idx += 1
    with open(f'docs/shards-full/{fn}', 'w', encoding='utf-8') as f:
        json.dump(cur, f, ensure_ascii=False, separators=(',', ':'))
    manifest.append({'file': fn, 'laws': cur_laws, 'count': cur_count})
    cur = []; cur_laws = []; cur_count = 0

cur_law = None; items = []
for law, no, content in rows:
    if law != cur_law:
        if cur_law is not None and items:
            cur.append([cur_law, items]); cur_laws.append(cur_law)
            cur_count += len(items); total += len(items)
            if cur_count >= 3000:
                flush()
        cur_law = law; items = []
    m = re.search(r'第\s*([\d\-]+)\s*條', no)
    if not m:
        continue
    for para, sent, d, para_text in extract_all({'law_name': law, 'article_no': no, 'content': content}):
        items.append({
            'law': law, 'article': m.group(1), 'para': para, 'sent': sent,
            'kind': d['kind'], 'condition': d['condition'],
            'effect': d['effect'], 'effectText': d.get('effectText', ''),
            'sourceText': para_text, 'exceptionText': d.get('exceptionText', ''),
            'exceptionFacts': [x.strip() for x in d.get('exceptionText', '').split('；') if x.strip()],
            'exceptions': [], 'priority': 0})
if cur_law is not None and items:
    cur.append([cur_law, items]); cur_laws.append(cur_law)
    cur_count += len(items); total += len(items)
flush()
with open('docs/shards-full/manifest.json', 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False)
print('shards', len(manifest), 'total', total)
