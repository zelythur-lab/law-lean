#!/usr/bin/env python3
"""組訓練資料：種子金標 + 人工確認過的草稿 -> chat JSONL。

自己的模型路線：
  教師模型（Qwen2.5-7B / NIM）抽草稿 -> 人工確認 + 差別測試
  -> 確認過的草稿進訓練集 -> LoRA 微調小模型（3B）
  -> 自己的模型推論又快又穩，格式內建，不用長 prompt

用法：
  python3 make_dataset.py --drafts drafts.jsonl --out train.jsonl
  （只收 valid 且 humanConfirmed 的草稿；種子金標永遠全收）
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import build_prompt  # noqa: E402


def to_chat(row, draft):
    return {"messages": [
        {"role": "user", "content": build_prompt(row)},
        {"role": "assistant",
         "content": json.dumps(draft, ensure_ascii=False)},
    ]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafts", default=None)
    ap.add_argument("--seed", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "seed_gold.jsonl"))
    ap.add_argument("--out", default="train.jsonl")
    args = ap.parse_args()

    rows = []
    with open(args.seed, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            rows.append(to_chat(
                {"law_name": r["law"], "article_no": r["article"],
                 "content": r["sourceText"]}, r["draft"]))
    seed_n = len(rows)

    confirmed = 0
    if args.drafts and os.path.exists(args.drafts):
        with open(args.drafts, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r.get("valid") and r.get("humanConfirmed"):
                    rows.append(to_chat(
                        {"law_name": r["law"], "article_no": r["article"],
                         "content": r["sourceText"]}, r["draft"]))
                    confirmed += 1

    with open(args.out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"訓練資料 {len(rows)} 筆（種子金標 {seed_n}、確認草稿 {confirmed}）"
          f" -> {args.out}")
    if len(rows) < 200:
        print("提醒：200 筆以下只能驗證管線，模型學不到東西；"
              "先用教師模型抽一批、確認後再回來組資料。")


if __name__ == "__main__":
    main()
