#!/usr/bin/env python3
"""憲判定期失效修法狀態：解析法規沿革，逐條核對判決後是否修正，寫回 docs 兩頁。

期限日算法：民法第120條始日不算入、第121條以相當日之前一日為末日，
例：111年憲判字第1號 2022-02-25 宣告、屆滿2年 -> 2024-02-24（非02-25）。
"""
import json, sqlite3, re, pathlib
from datetime import date, timedelta
ROOT = pathlib.Path(__file__).resolve().parent.parent
ALIAS = {'刑法': '中華民國刑法'}
CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'零':0}
def num(x):
    x = x.strip()
    if x.isdigit(): return int(x)
    v = last = 0
    for ch in x:
        if ch == '百': v += (last or 1) * 100; last = 0
        elif ch == '十': v += (last or 1) * 10; last = 0
        elif ch in CN: last = CN[ch]
    return v + last
def roc_date(s):
    m = re.search(r'中華民國\s*(.+?)\s*年\s*(.+?)\s*月\s*(.+?)\s*日', s)
    return f"{num(m.group(1))+1911:04d}-{num(m.group(2)):02d}-{num(m.group(3)):02d}" if m else None
def expiration_date(ruling, years):
    y, m, d = map(int, ruling.split('-'))
    try:
        same = date(y + years, m, d)
    except ValueError:  # 2/29 宣告、末年無相當日 -> 該月末日（民法121但書）再減一日
        same = date(y + years, m + 1, 1) - timedelta(days=1) + timedelta(days=1)
    return (same - timedelta(days=1)).isoformat()
def amended(hist, law, art, ruling):
    law = ALIAS.get(law, law)
    if law not in hist: return None, '未追蹤'
    h = re.sub(r'\s+', '', hist[law])
    for entry in re.split(r'(?=\d+\.中華民國)', h):
        d = roc_date(entry)
        if not d or d <= ruling: continue
        if '修正公布全文' in entry or '制定公布全文' in entry:
            return d, '全文修正'
        for seg in re.findall(r'第([\d\-、，～~]+)條', entry):
            for tok in re.split(r'[、，]', seg):
                if '～' in tok or '~' in tok:
                    a, b = re.split(r'[～~]', tok)
                    try:
                        if int(a.split('-')[0]) <= int(art) <= int(b.split('-')[0]):
                            return d, f'第{art}條修正'
                    except ValueError: pass
                elif tok.split('-')[0] == art:
                    return d, f'第{art}條修正'
    return None, '判決後未修正'
def main():
    con = sqlite3.connect(ROOT / '.lawdb/law.db')
    hist = {r[0]: (r[1] or '') for r in con.execute("select name,history from laws")}
    for p in [ROOT/'docs/ledger.html', ROOT/'docs/index.html']:
        s = p.read_text(encoding='utf-8')
        m = re.search(r'(id="law-lean-json"[^>]*>)(.*?)(</script>)', s, re.S)
        d = json.loads(m.group(2))
        for e in d.get('constitutionalExpirations', []):
            stats = []
            for t in e.get('affectedStatutes', []):
                mm = re.match(r'(.+?)(\d+)(?:-\d+)*$', t)
                if not mm: stats.append(f"{t}：未追蹤"); continue
                date, how = amended(hist, mm.group(1), mm.group(2), e.get('date',''))
                stats.append(f"{t}：{date} {how}" if date else f"{t}：{how}")
            # 無條號 target（如聘任辦法附表）保留人工核對狀態，不被自動結果覆蓋
            if any(re.search(r'\d+$', t) for t in e.get('affectedStatutes', [])):
                e['amendmentStatus'] = '；'.join(stats) if stats else '未追蹤'
        p.write_text(s[:m.start(2)] + json.dumps(d, ensure_ascii=False) + s[m.end(2):], encoding='utf-8')
        print(p.name, 'updated')
if __name__ == '__main__': main()
