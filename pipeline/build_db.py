#!/usr/bin/env python3
"""法規資料庫建置：全國法規資料庫開放資料 -> SQLite + JSONL。

在 Colab 或本機都能跑，只用 Python 標準函式庫。
資料來源（政府資料開放授權條款第 1 版，每週更新）：
  法律：https://law.moj.gov.tw/api/ch/law/json
  命令：https://law.moj.gov.tw/api/ch/order/json

產出（預設 ./lawdb/）：
  law.db          SQLite：laws（法規）、articles（條文）
  articles.jsonl  每行一條條文，給 AI 抽取管線吃
  stats.json      筆數統計

用法：
  python3 build_db.py              # 法律 + 命令全抓
  python3 build_db.py --law-only   # 只抓法律（快，先驗證用）
  python3 build_db.py --out /content/drive/MyDrive/lawdb
"""
import argparse
import io
import json
import os
import re
import sqlite3
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone

SOURCES = {
    "law": "https://law.moj.gov.tw/api/ch/law/json",
    "order": "https://law.moj.gov.tw/api/ch/order/json",
}


def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "law-lean/0.1"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def parse_bundle(raw):
    """官方回傳是 zip 包 JSON；也容忍直接 JSON。"""
    if raw[:2] == b"PK":
        zf = zipfile.ZipFile(io.BytesIO(raw))
        names = [n for n in zf.namelist() if n.lower().endswith(".json")]
        if not names:
            raise ValueError(f"zip 裡沒有 JSON：{zf.namelist()}")
        raw = zf.read(names[0])
    data = json.loads(raw.decode("utf-8-sig"))
    if isinstance(data, dict):
        for key in ("Laws", "laws", "Data", "data"):
            if key in data:
                return data[key]
        return [data]
    return data


def pcode_of(law):
    for key in ("LawPCode", "PCode", "pcode"):
        if law.get(key):
            return law[key]
    m = re.search(r"pcode=([A-Za-z0-9]+)", law.get("LawURL", "") or "")
    return m.group(1) if m else ""


def article_rows(law, kind):
    pcode = pcode_of(law)
    name = law.get("LawName", "")
    for art in law.get("LawArticles", []) or []:
        content = (art.get("ArticleContent") or "").strip()
        if not content:
            continue
        yield {
            "pcode": pcode,
            "law_name": name,
            "kind": kind,
            "article_no": (art.get("ArticleNo") or "").strip(),
            "article_type": (art.get("ArticleType") or "").strip(),
            "content": content,
        }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--law-only", action="store_true")
    ap.add_argument("--out", default="lawdb")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    kinds = ["law"] if args.law_only else ["law", "order"]

    db_path = os.path.join(args.out, "law.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    db = sqlite3.connect(db_path)
    db.executescript(
        """
        CREATE TABLE laws (
            pcode TEXT, name TEXT, kind TEXT,
            category TEXT, modified_date TEXT, effective_date TEXT,
            history TEXT, url TEXT
        );
        CREATE TABLE articles (
            pcode TEXT, law_name TEXT, kind TEXT,
            article_no TEXT, article_type TEXT, content TEXT
        );
        CREATE INDEX idx_articles_pcode ON articles(pcode);
        CREATE INDEX idx_articles_law ON articles(law_name);
        """
    )

    stats = {"built_at": datetime.now(timezone.utc).isoformat(), "sources": {}}
    jsonl_path = os.path.join(args.out, "articles.jsonl")
    with open(jsonl_path, "w", encoding="utf-8") as jf:
        for kind in kinds:
            print(f"下載 {kind}：{SOURCES[kind]}", flush=True)
            laws = parse_bundle(download(SOURCES[kind]))
            n_articles = 0
            for law in laws:
                db.execute(
                    "INSERT INTO laws VALUES (?,?,?,?,?,?,?,?)",
                    (
                        pcode_of(law),
                        law.get("LawName", ""),
                        kind,
                        law.get("LawCategory", ""),
                        law.get("LawModifiedDate", ""),
                        law.get("LawEffectiveDate", ""),
                        law.get("LawHistories", ""),
                        law.get("LawURL", ""),
                    ),
                )
                for row in article_rows(law, kind):
                    db.execute(
                        "INSERT INTO articles VALUES (?,?,?,?,?,?)",
                        (row["pcode"], row["law_name"], row["kind"],
                         row["article_no"], row["article_type"], row["content"]),
                    )
                    jf.write(json.dumps(row, ensure_ascii=False) + "\n")
                    n_articles += 1
            stats["sources"][kind] = {"laws": len(laws), "articles": n_articles}
            print(f"  {kind}：{len(laws)} 部法規、{n_articles} 條條文", flush=True)
    db.commit()
    db.close()

    with open(os.path.join(args.out, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print(f"完成：{db_path}、{jsonl_path}")


if __name__ == "__main__":
    sys.exit(main())
