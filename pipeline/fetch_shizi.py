#!/usr/bin/env python3
"""釋字（大法官解釋舊制 1-813 號）清單抓取：全國法規資料庫司法解釋清單。

來源：https://law.moj.gov.tw/Law/LawSearchJudge.aspx?ty=B1（政府資料開放授權條款第1版）
產出：pipeline/data/shizi_list.json，每筆 {no, date, text}，date 為西元 ISO。
只抓解釋文（主文），理由書不在清單頁，不在這支範圍。
限速 0.5 秒/頁；已抓到的頁面快取在 pipeline/data/.shizi_cache/，重跑不重抓。
用法：python3 pipeline/fetch_shizi.py [--psize 100]
"""
import argparse
import html
import json
import pathlib
import re
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "pipeline/data/shizi_list.json"
CACHE = ROOT / "pipeline/data/.shizi_cache"
BASE = "https://law.moj.gov.tw/Law/LawSearchJudge.aspx?ty=B1&set=0&page={page}&psize={psize}"


def fetch_page(page, psize):
    CACHE.mkdir(parents=True, exist_ok=True)
    cached = CACHE / f"page_{page}_{psize}.html"
    if cached.exists():
        return cached.read_text(encoding="utf-8", errors="replace")
    req = urllib.request.Request(BASE.format(page=page, psize=psize),
                                 headers={"User-Agent": "law-lean/0.1 (open-data fetch)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    if "解釋字號" not in raw:
        raise RuntimeError(f"page {page} 非清單頁（站方錯誤頁），不快取")
    cached.write_text(raw, encoding="utf-8")
    time.sleep(0.5)
    return raw


def parse_page(raw):
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text)
    out = []
    pat = re.compile(
        r"解釋字號：\s*釋字第\s*(\d+)\s*號\s*解釋日期：\s*民國\s*(\d+)\s*年\s*(\d+)\s*月\s*(\d+)\s*日\s*解釋文：\s*(.*?)(?=解釋字號：|$)")
    for m in pat.finditer(text):
        body = m.group(5).strip()
        # 去掉頁尾雜訊
        body = re.split(r"\s*(?:共\s*\d+\s*筆|上一頁|下一頁|回首頁)", body)[0].strip()
        out.append({
            "no": int(m.group(1)),
            "date": f"{int(m.group(2)) + 1911:04d}-{int(m.group(3)):02d}-{int(m.group(4)):02d}",
            "text": body,
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--psize", type=int, default=20)
    args = ap.parse_args()
    by_no = {}
    page = 1
    while True:
        items = parse_page(fetch_page(page, args.psize))
        print(f"page {page}: {len(items)}")
        if not items:
            break
        for it in items:
            by_no[it["no"]] = it
        if len(items) < args.psize:
            break
        page += 1
        if page > 60:
            break
    rows = [by_no[n] for n in sorted(by_no)]
    missing = [n for n in range(1, 814) if n not in by_no]
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"釋字 {len(rows)} 筆 -> {OUT}；缺號 {missing[:20]}{'...' if len(missing) > 20 else ''}（共 {len(missing)}）")


if __name__ == "__main__":
    main()
