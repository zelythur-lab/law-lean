#!/usr/bin/env python3
"""AI 抽取管線：條文 -> 草稿規則 JSON。

輸入 build_db.py 產出的 articles.jsonl，逐條餵模型，
輸出 drafts.jsonl，每筆對應 Lean 端 LawLean.Pipeline.RuleDraft：
規則 + 原文 + 反向翻譯，humanConfirmed 永遠 false，
要過人工確認與差別測試才能進註冊表（見 Pipeline/Draft.lean）。

後端：
  --backend mock   不跑模型，產出空殼草稿（驗證管線形狀用）
  --backend hf     HuggingFace transformers 本地模型（Colab T4）
                   預設 Qwen/Qwen2.5-7B-Instruct，--model 可換

用法（Colab）：
  !pip install -q transformers accelerate bitsandbytes
  !python3 extract.py --articles lawdb/articles.jsonl --law 民法 --limit 20
"""
import argparse
import json
import re
import sys

KINDS = {"obligation", "prohibition", "permission", "power", "constitutive"}

SCHEMA = """{
  "kind": "obligation|prohibition|permission|power|constitutive",
  "condition": {"type": "always|never|fact|param|not|and|or",
                "id": "fact/param 時填識別名",
                "a": {}, "b": {}},
  "effect": "法律效果識別（短）",
  "effectText": "效果的自然語言",
  "exceptions": [{"law": "刑法", "article": "23"}],
  "backTranslation": "把抽出的規則回翻成一句受控自然語言"
}"""

EXAMPLE = """條文：刑法第 23 條「對於現在不法之侵害，而出於防衛自己或他人權利之行為，不罰。」
輸出：{"kind": "permission", "condition": {"type": "and",
  "a": {"type": "fact", "id": "現在不法之侵害"},
  "b": {"type": "fact", "id": "出於防衛自己或他人權利"}},
  "effect": "不罰", "effectText": "正當防衛行為不罰", "exceptions": [],
  "backTranslation": "若有現在不法之侵害且行為出於防衛自己或他人權利，則不罰。"}"""


def build_prompt(row):
    return f"""你是法律形式化抽取器。把下面條文抽成一條規則，只輸出 JSON，不要其他文字。JSON 壓成一行，不要換行、不要縮排。
注意「得」是 permission、「應」是 obligation、「不得」是 prohibition，不要混淆；
但書（「但…」）通常是例外，填進 exceptions 或 condition 的 not。
開放結構詞彙（如「情節重大」）填 param，不要自己定義。
全部用繁體中文，不要出現簡體字。
condition 只能有 type、id、a、b 四種欄位；not 的內容放 a 裡面，
not 的 a 裡面放完整的 fact 物件，不要把 id 直接放在 not 上。
and/or 只有 a、b 兩個子條件，三個以上就巢狀包，不要加 c 欄位。

JSON 格式：
{SCHEMA}

範例：
{EXAMPLE}

條文：{row['law_name']}{row['article_no']}「{row['content']}」
輸出："""


def validate_expr(e, path="condition"):
    if not isinstance(e, dict) or "type" not in e:
        return f"{path} 不是合法表達式"
    extra = set(e) - {"type", "id", "a", "b"}
    if extra:
        return f"{path} 有多餘欄位 {sorted(extra)}"
    t = e["type"]
    if t in ("always", "never"):
        return None
    if t in ("fact", "param"):
        return None if e.get("id") else f"{path}.{t} 缺 id"
    if t == "not":
        return validate_expr(e.get("a"), path + ".a")
    if t in ("and", "or"):
        return validate_expr(e.get("a"), path + ".a") or \
            validate_expr(e.get("b"), path + ".b")
    return f"{path} 未知 type {t}"


def validate_draft(d):
    if d.get("kind") not in KINDS:
        return f"kind 不合法：{d.get('kind')}"
    err = validate_expr(d.get("condition"))
    if err:
        return err
    if not d.get("effect"):
        return "缺 effect"
    if not d.get("backTranslation"):
        return "缺 backTranslation（反向翻譯是必填緩衝層）"
    return None


def parse_model_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("模型輸出裡找不到 JSON")
    raw = re.sub(r",\s*([}\]])", r"\1", m.group(0))  # 修尾隨逗號
    return json.loads(raw)


def mock_extract(row):
    return {
        "kind": "obligation",
        "condition": {"type": "always"},
        "effect": "待抽取",
        "effectText": "",
        "exceptions": [],
        "backTranslation": "（mock 空殼，尚未抽取）",
    }


def hf_extract_factory(model_name, batch_size=8):
    """回傳批次抽取函數：輸入 rows 清單，輸出 draft 清單。
    左側 padding 批次生成，比逐條快數倍。"""
    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    tok = AutoTokenizer.from_pretrained(model_name)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_name, dtype=torch.float16, device_map="auto",
        quantization_config=BitsAndBytesConfig(load_in_4bit=True))

    def extract_batch(rows):
        drafts = []
        for i in range(0, len(rows), batch_size):
            chunk = rows[i:i + batch_size]
            texts = [tok.apply_chat_template(
                [{"role": "user", "content": build_prompt(r)}],
                tokenize=False, add_generation_prompt=True) for r in chunk]
            inputs = tok(texts, return_tensors="pt", padding=True).to(model.device)
            out = model.generate(**inputs, max_new_tokens=640,
                                 do_sample=False,
                                 pad_token_id=tok.pad_token_id)
            for j in range(len(chunk)):
                reply = tok.decode(
                    out[j][inputs["input_ids"].shape[1]:],
                    skip_special_tokens=True)
                try:
                    drafts.append(parse_model_json(reply))
                except Exception as e:
                    drafts.append({"_error": str(e)})
            print(f"  {min(i + batch_size, len(rows))}/{len(rows)}", flush=True)
        return drafts

    return extract_batch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--articles", default="lawdb/articles.jsonl")
    ap.add_argument("--out", default="drafts.jsonl")
    ap.add_argument("--law", default=None, help="只抽這部法，如 民法")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--offset", type=int, default=0,
                    help="跳過前 N 條，續跑用")
    ap.add_argument("--backend", choices=["mock", "hf"], default="mock")
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--batch", type=int, default=8,
                    help="批次大小，T4 顯存夠可拉到 16")
    args = ap.parse_args()

    extract_batch = None
    if args.backend == "hf":
        extract_batch = hf_extract_factory(args.model, args.batch)

    rows = []
    with open(args.articles, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if args.law and row["law_name"] != args.law:
                continue
            if "條" not in row["article_no"]:
                continue  # 跳過編/章/節標題，不是條文
            if args.offset > 0:
                args.offset -= 1
                continue
            rows.append(row)
            if len(rows) >= args.limit:
                break

    ok = bad = 0
    with open(args.out, "w", encoding="utf-8") as out:
        for start in range(0, len(rows), 100):
            chunk = rows[start:start + 100]
            if extract_batch is not None:
                drafts = extract_batch(chunk)
            else:
                drafts = [mock_extract(r) for r in chunk]
            for row, draft in zip(chunk, drafts):
                if "_error" in draft:
                    err = draft.pop("_error")
                else:
                    err = validate_draft(draft)
                if err is None:
                    ok += 1
                else:
                    bad += 1
                out.write(json.dumps({
                    "law": row["law_name"], "article": row["article_no"],
                    "pcode": row["pcode"], "sourceText": row["content"],
                    "draft": draft, "valid": err is None, "error": err,
                    "extractedBy": args.model if args.backend == "hf"
                                   else "mock",
                    "humanConfirmed": False,
                }, ensure_ascii=False) + "\n")
            out.flush()
            print(f"已落地 {min(start + 100, len(rows))}/{len(rows)}",
                  flush=True)

    print(f"抽取 {len(rows)} 條：合法草稿 {ok}、不合格 {bad} -> {args.out}")
    print("提醒：草稿還沒進註冊表，要人工確認 + 差別測試全過才行。")


if __name__ == "__main__":
    sys.exit(main())
