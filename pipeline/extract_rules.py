#!/usr/bin/env python3
"""無 LLM 規則式抽取器：靠法條句型，不靠模型。

台灣法條句型高度固定：
  「X者，Y」 條件 X、效果 Y
  「但…」    但書例外
  不得/禁止 -> prohibition，得 -> permission/power，
  應/須/負責任 -> obligation，無效/視為/推定 -> constitutive
確定性、免費、本機秒跑，格式永遠合法。
代價：條件切分粗糙、kind 判讀約八成、複雜句型會切錯，
一樣要人工審查，但不用等 Colab、不用 GPU。

用法：
  python3 extract_rules.py --articles lawdb/articles.jsonl --law 民法 --limit 1225
"""
import argparse
import json
import re
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
KINDS = {"obligation", "prohibition", "permission", "power", "constitutive"}


def validate_expr(e):
    if not isinstance(e, dict) or "type" not in e:
        return "condition 格式錯誤"
    if e["type"] in ("fact", "param"):
        return None if e.get("id") else "fact/param 缺 id"
    if e["type"] == "always":
        return None
    if e["type"] == "not":
        return validate_expr(e.get("a"))
    if e["type"] in ("and", "or"):
        return validate_expr(e.get("a")) or validate_expr(e.get("b"))
    return f"未知 condition type：{e['type']}"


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

POWER_WORDS = ["請求", "解除", "宣告", "撤銷", "選任", "聲請", "訴請", "召集", "終止", "辭任", "解任", "指定", "承認", "追認", "撤回", "讓與", "主張", "行使", "拍賣", "提存", "減輕", "免除", "申請", "催告", "除去", "解散", "變更", "求償", "抗辯", "禁止", "處分", "限制", "否認", "提起", "回贖", "拋棄", "扣減", "選定", "調整", "設定"]


def classify(text):
    if re.search(r"無效|視為|推定|即為|構成|為成年|無行為能力|有限制行為能力", text):
        return "constitutive"
    if re.search(r"喪失其.*權|應繼分歸屬|特留分|比例定之$|分配之$|互為代理人$", text):
        return "constitutive"
    if re.search(r"負.*義務$|歸.*保存之$", text):
        return "obligation"
    if re.search(r"準用之$|亦同$|從其約定$|依本章之規定$|依.*之規定$", text):
        return "constitutive"
    if re.search(r"應以.*(同意|過半數|決之)|應有.*(出席|同意)", text):
        return "constitutive"
    if "不得" in text or "禁止" in text:
        return "prohibition"
    if re.search(r"無須|不負.*責任|僅就.*負", text):
        return "permission"
    if "有求償權" in text or "有.*請求權" in text:
        return "power"
    if re.search(r"得", text) and "應得" not in text and "所得" not in text:
        return "power" if any(w in text for w in POWER_WORDS) else "permission"
    if "應" in text or "須" in text or "負" in text and "責任" in text:
        return "obligation"
    if re.search(r"依.{1,20}之規定$|準用之$|適用之$", text):
        return "obligation" if "準用" not in text and "適用" not in text else "constitutive"
    return "constitutive"


def split_condition_effect(sentence):
    """法條句型切分：條件者/時/後、因/於/若、主詞+應得不得。"""
    m = re.match(r"^(.{2,120}?)者，((?:應|得|不得|須|負|由|以|視為|推定).+)$", sentence)
    if m:
        return m.group(1).strip("，"), m.group(2).strip("。")
    m = re.match(r"^(.{2,120}?)(?:者|時|後|前)，(.+)$", sentence)
    if m:
        return m.group(1).strip("，"), m.group(2).strip("。")
    m = re.match(r"^(?:因|於|若|在)(.{2,120}?)[，](.+)$", sentence)
    if m:
        return m.group(1).strip("，"), m.group(2).strip("。")
    m = re.match(r"^(.{2,40}?)(應|得|不得|須|負)(.+)$", sentence)
    if m:
        return m.group(1).strip("，"), (m.group(2) + m.group(3)).strip("。")
    return None, sentence.strip("。")


def list_items(text):
    """款列舉：一、二、三、… 轉 or 條件。"""
    items = re.findall(r"^[一二三四五六七八九十百]+、(.+)$", text, re.M)
    items = [i.strip("。； ")[:40] for i in items if i.strip()]
    if len(items) < 2:
        return None
    cond = {"type": "fact", "id": items[0]}
    for it in items[1:]:
        cond = {"type": "or", "a": cond, "b": {"type": "fact", "id": it}}
    return cond


def extract(row):
    text = row["content"].replace("\r", "\n")
    if text.strip().startswith("（刪除）") or text.strip() == "刪除":
        return {"kind": "constitutive", "condition": {"type": "always"},
                "effect": "本條刪除", "effectText": "本條刪除",
                "exceptions": [], "backTranslation": "本條刪除。"}
    # 取第一個含規範詞的句子，跳過款列舉行
    sentences = [s.strip() for s in re.split(r"。", text)
                 if s.strip() and not re.match(r"^[一二三四五六七八九十]+、", s.strip())]
    main = next((s for s in sentences
                 if not s.startswith("但")
                 and re.search(r"應|得|不得|須|無效|視為|推定|者，", s)),
                sentences[0] if sentences else text)
    # 除…外是例外不是條件，先拿掉避免條件翻反
    main = re.sub(r"\s+", "", main)
    exc_m = re.search(r"除([^，。]{1,30})外，?", main)
    exception_text = f"除{exc_m.group(1)}外" if exc_m else ""
    main = re.sub(r"除[^，。]{1,30}外，?", "", main)
    # 但書切出：同句但＋後續但開頭句子
    exception_note = ""
    for s2 in sentences:
        if s2.startswith("但"):
            exception_text = (exception_text + "；" if exception_text else "") + s2.strip("。")
    if "但" in main:
        main, exception_note = main.split("但", 1)
        main = main.strip("，。")
        exception_text = (exception_text + "；" if exception_text else "") + "但" + exception_note.strip("。")
    cond_text, effect = split_condition_effect(main)
    if not effect:
        effect = main.strip("，。") or "依本條規定"
    items_cond = list_items(text)
    if items_cond is not None and re.search(r"如下|左列|下列|情形", main):
        condition = items_cond
        effect = re.sub(r"(如下|左列事項|下列事項)?[:：]?$", "", main).strip("，。：")
        cond_text = "符合下列情形之一"
    elif items_cond is not None and cond_text is None:
        condition = items_cond
        cond_text = cond_text or "符合下列情形之一"
    else:
        condition = ({"type": "fact", "id": cond_text} if cond_text
                     else {"type": "always"})
    kind = classify(effect)
    back = (f"若{cond_text}，則{effect}。" if cond_text
            else f"{effect}。")
    if exception_note:
        back += f"但{exception_note.strip('。')}。"
    return {
        "kind": kind,
        "condition": condition,
        "effect": effect[:40],
        "effectText": effect,
        "exceptions": [], "exceptionText": exception_text,
        "backTranslation": back,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--articles", default="lawdb/articles.jsonl")
    ap.add_argument("--out", default="drafts.jsonl")
    ap.add_argument("--law", default=None)
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--offset", type=int, default=0)
    args = ap.parse_args()

    rows, skip = [], args.offset
    with open(args.articles, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if args.law and row["law_name"] != args.law:
                continue
            if "條" not in row["article_no"]:
                continue
            if skip > 0:
                skip -= 1
                continue
            rows.append(row)
            if len(rows) >= args.limit:
                break

    ok = 0
    with open(args.out, "w", encoding="utf-8") as out:
        for row in rows:
            draft = extract(row)
            err = validate_draft(draft)
            ok += err is None
            out.write(json.dumps({
                "law": row["law_name"], "article": row["article_no"],
                "pcode": row["pcode"], "sourceText": row["content"],
                "draft": draft, "valid": err is None, "error": err,
                "extractedBy": "rule-based", "humanConfirmed": False,
            }, ensure_ascii=False) + "\n")
    print(f"抽取 {len(rows)} 條：合法草稿 {ok}、不合格 {len(rows) - ok}"
          f" -> {args.out}")


if __name__ == "__main__":
    main()


def extract_all(row):
    """多項條文逐項抽，每項一條草稿，附 paragraph 編號。"""
    # 逐項拆分：款列舉併回所屬項，每項原文分開
    paras = []
    for p in row["content"].replace("\r", "\n").split("\n"):
        p = p.strip()
        if not p:
            continue
        if re.match(r"^[一二三四五六七八九十]+、", p) and paras:
            paras[-1] += "\n" + p
        else:
            paras.append(p)
    # 不過濾：每一項都保留，項號才是真的
    out = []
    for i, para in enumerate(paras, 1):
        # 款列舉行不拆句，併在第一句
        lines = para.split("\n")
        head = lines[0]
        rest = "\n".join(lines[1:])
        sents = [x.strip() for x in re.split(r"[。；]", head) if x.strip()]
        # 但書不拆句：但開頭的句子併回前一句當例外
        merged = []
        for x in sents:
            if x.startswith("但") and merged:
                merged[-1] += "。" + x
            else:
                merged.append(x)
        sents = merged
        if len(sents) <= 1:
            out.append((i if len(paras) > 1 else None, 1,
                        extract(dict(row, content=para)), para))
        else:
            for j, sent in enumerate(sents, 1):
                content = sent + ("\n" + rest if j == 1 and rest else "")
                out.append((i if len(paras) > 1 else None, j,
                            extract(dict(row, content=content)), sent + "。"))
    return out
