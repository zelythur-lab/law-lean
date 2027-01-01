#!/usr/bin/env python3
"""草稿 -> Lean 規則庫轉換器。

把 extract.py 的 drafts.jsonl 轉成 Lean Registry 原始碼，
人工審查改的是生成檔，不用手刻每一條。
只轉 valid 草稿；kind 分錯、語意翻反這類問題轉換器抓不到，
生成檔頭會標明未審查，審完再改標記並 import 進 LawLean.lean。

用法：
  python3 drafts_to_lean.py --drafts drafts.jsonl \
      --out LawLean/Expert/Generated.lean --name generatedRegistry
"""
import argparse
import json
import re

KINDS = {"obligation", "prohibition", "permission", "power", "constitutive"}


def esc(s):
    return (s or "").replace("\\", "\\\\").replace('"', '\\"') \
                    .replace("\n", " ").replace("\r", " ")


def expr(e):
    t = e.get("type")
    if t == "always":
        return ".always"
    if t == "never":
        return ".never"
    if t in ("fact", "param"):
        return f'(.{t} "{esc(e.get("id", ""))}")'
    if t == "not":
        return f"(.not {expr(e['a'])})"
    if t in ("and", "or"):
        return f"(.{t} {expr(e['a'])} {expr(e['b'])})"
    raise ValueError(f"未知表達式 {t}")


def article_num(article):
    m = re.search(r"第\s*([\d\-]+)\s*條", article or "")
    return m.group(1) if m else (article or "").strip()


def rule_lean(row):
    d = row["draft"]
    kind = d.get("kind") if d.get("kind") in KINDS else "constitutive"
    exc = ", ".join(
        f'⟨"{esc(x.get("law", ""))}", "{esc(str(x.get("article", "")))}", none⟩'
        for x in d.get("exceptions", []) if isinstance(x, dict))
    return f'''    {{ id := ⟨"{esc(row["law"])}", "{article_num(row["article"])}", none⟩,
      kind := .{kind},
      condition := {expr(d["condition"])},
      effect := "{esc(d.get("effect", ""))}",
      effectText := "{esc(d.get("effectText", ""))}",
      sourceText := "{esc(row.get("sourceText", ""))}"{f", exceptions := [{exc}]" if exc else ""} }}'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="generatedRegistry")
    ap.add_argument("--module", default="LawLean.Expert.Generated")
    ap.add_argument("--per-file", type=int, default=0,
                    help="每檔最多幾條，0=單檔；全量轉換用 1000 分檔")
    args = ap.parse_args()

    if args.per_file:
        import os, subprocess, sys
        rows_all = [json.loads(l) for l in open(args.drafts, encoding="utf-8")]
        valid = [r for r in rows_all if r.get("valid")]
        os.makedirs(args.out, exist_ok=True)
        n = 0
        for i in range(0, len(valid), args.per_file):
            part = f"{args.out}/part{i // args.per_file:04d}.jsonl"
            with open(part, "w", encoding="utf-8") as f:
                for r in valid[i:i + args.per_file]:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            subprocess.run([sys.executable, __file__, "--drafts", part,
                            "--out", part.replace(".jsonl", ".lean"),
                            "--name", f"{args.name}{i // args.per_file}",
                            "--module", f"{args.module}.Part{i // args.per_file}"],
                           check=True, capture_output=True)
            os.remove(part)
            n += 1
        print(f"{len(valid)} 條 -> {args.out}/ 共 {n} 檔")
        return

    rows, skipped = [], 0
    with open(args.drafts, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("valid"):
                rows.append(r)
            else:
                skipped += 1

    # 分塊避免 Lean 遞迴深度上限（1225 條單一 list 會爆）
    chunks = [rows[i:i + 100] for i in range(0, len(rows), 100)]
    chunk_defs = ""
    for i, chunk in enumerate(chunks):
        body = ",\n".join(rule_lean(r) for r in chunk)
        chunk_defs += f"def {args.name}Chunk{i} : List Rule := [\n{body}\n]\n\n"
    joiner = " ++ ".join(f"{args.name}Chunk{i}" for i in range(len(chunks)))
    src = f'''/-
  {args.module} — 草稿轉換生成，未人工審查
  來源 {args.drafts}：{len(rows)} 條入庫、{skipped} 條不合格跳過。
  審查重點：kind 分類、多項條文只抽第一項、雙重否定翻反、簡體字。
-/

import LawLean.Expert.Expert

namespace LawLean.Expert

open LawLean.Core

{chunk_defs}def {args.name} : Registry where
  rules := {joiner}

end LawLean.Expert
'''
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(src)
    print(f"{len(rows)} 條 -> {args.out}（跳過不合格 {skipped}）")


if __name__ == "__main__":
    main()
