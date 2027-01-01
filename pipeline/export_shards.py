#!/usr/bin/env python3
"""全量完整格式分片匯出，給 GitHub workflow 跑。"""
import sqlite3, sys, json, re, os, collections
sys.path.insert(0, 'pipeline')
from extract_rules import extract_all

db = sqlite3.connect('.lawdb/law.db')
rows = db.execute("select law_name,article_no,content from articles where article_no like '%條%'").fetchall()
by = collections.defaultdict(list)
for law, no, content in rows:
    m = re.search(r'第\s*([\d\-]+)\s*條', no)
    if not m:
        continue
    for para, sent, d, para_text in extract_all({'law_name': law, 'article_no': no, 'content': content}):
        by[law].append({
            'law': law, 'article': m.group(1), 'para': para, 'sent': sent,
            'kind': d['kind'], 'condition': d['condition'],
            'effect': d['effect'], 'effectText': d.get('effectText', ''),
            'sourceText': para_text, 'exceptionText': d.get('exceptionText', ''),
            'exceptionFacts': [x.strip() for x in d.get('exceptionText', '').split('；') if x.strip()],
            'exceptions': [], 'priority': 0})
os.makedirs('docs/shards-full', exist_ok=True)
manifest = []; cur = []; cur_laws = []; idx = 0
for law, items in sorted(by.items()):
    cur.append([law, items]); cur_laws.append(law)
    if sum(len(x[1]) for x in cur) >= 3000:
        fn = f'shard_{idx}.json'; idx += 1
        json.dump(cur, open(f'docs/shards-full/{fn}', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        manifest.append({'file': fn, 'laws': cur_laws, 'count': sum(len(x[1]) for x in cur)})
        cur = []; cur_laws = []
if cur:
    fn = f'shard_{idx}.json'
    json.dump(cur, open(f'docs/shards-full/{fn}', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    manifest.append({'file': fn, 'laws': cur_laws, 'count': sum(len(x[1]) for x in cur)})
json.dump(manifest, open('docs/shards-full/manifest.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('shards', len(manifest), 'total', sum(m['count'] for m in manifest))
