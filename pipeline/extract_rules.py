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

POWER_WORDS = ["請求", "解除", "宣告", "撤銷", "選任", "聲請", "訴請", "召集", "終止", "辭任", "解任", "指定", "承認", "追認", "撤回", "讓與", "主張", "行使", "拍賣", "提存", "減輕", "免除", "申請", "催告", "除去", "解散", "變更", "求償", "抗辯", "禁止", "處分", "限制", "否認", "提起", "回贖", "拋棄", "扣減", "選定", "調整", "設定", "代表"]

_ITEM_RE = re.compile(r"^[一二三四五六七八九十百千]+、")
_EXCEPT_RE = re.compile(r"除([^。；]{1,80}?)外(?=[，。])")
_PROVISO_SPLIT_RE = re.compile(r"(?<!於)但(?!書|見)")


def classify(text):
    if re.search(r"無效|視為|推定|即為|構成|為成年|無行為能力|有限制行為能力", text):
        return "constitutive"
    if re.search(r"喪失其.*權|應繼分歸屬|特留分|比例定之$|分配之$|互為代理人$", text):
        return "constitutive"
    if re.search(r"負.*義務$|歸.*保存之$", text):
        return "obligation"
    if re.search(r"準用之$|亦同$|從其約定$|依本章之規定$|依.{1,20}之規定$|準用.{0,30}之規定$", text):
        return "constitutive"
    if re.search(r"應以.*(同意|過半數|決之)|應有.*(出席|同意)", text):
        return "constitutive"
    if "不得" in text or "禁止" in text:
        return "prohibition"
    if re.search(r"無須|不負.*責任|僅就.*負", text):
        return "permission"
    if re.search(r"有求償權|有(?:前項之|直接|損害賠償|賠償|償還|求償)?請求權", text):
        return "power"
    # 遮蔽非許可語意之複合詞「得」（如：得標、得繼承、拾得、賣得、分得、取得、得受、得永續、始得）
    modal_text = re.sub(r"不得|應得|所得|取得|得標|得繼承|得永續|賣得|分得|拾得|始得|得受|得之|已得|未得", "", text)
    if re.search(r"^應|，應(?!得)", text) and "並得" not in text and not any(w in modal_text for w in POWER_WORDS):
        return "obligation"
    if "得" in modal_text:
        return "power" if any(w in text for w in POWER_WORDS) else "permission"
    if "應" in text or "須" in text or ("負" in text and "責任" in text):
        return "obligation"
    if re.search(r"依.{1,20}之規定$|準用之$|適用之$", text):
        return "obligation" if "準用" not in text and "適用" not in text else "constitutive"
    return "constitutive"


def split_condition_effect(sentence):
    """法條句型切分：準用/適用、條件者/時/後/前、因/於/若、主詞+應得不得。"""
    s = sentence.strip("，。；： ")
    # 1. 「X，於Y（不）準用之/適用之/亦同」避免貪婪誤切「得...情形」
    m = re.match(r"^(.{2,140}?)，於(.{2,120}?)((?:不)?(?:準用|適用)之|亦同)$", s)
    if m and m.group(1).endswith("規定") and m.group(2) in ("本條", "本法", "前項"):
        return None, s
    if m:
        cond = m.group(2).strip("， ")
        eff = (m.group(1).strip("， ") + "，" + m.group(3)).strip("。")
        return cond, eff
    # 2. 「X，均?因Y而Z」（例：消滅時效、除斥期間、因滅失而消滅）
    m = re.match(r"^(.{2,140}?)，(均?因.{2,80}?而.{2,40})$", s)
    if m:
        cond = m.group(2).split("而", 1)[0].lstrip("均因").strip("， ")
        eff_tail = m.group(2).split("而", 1)[1].strip("，。 ")
        return cond, f"{m.group(1).strip('， ')}，{eff_tail}"
    # 3. 「X者，應/得/不得/須/負/由/以/視為/推定Y」
    m = re.match(r"^(.{2,120}?)者，((?:應|得|不得|須|負|由|以|視為|推定).+)$", s)
    if m:
        return re.sub(r"^(若|如|倘)", "", m.group(1).strip("， ")), m.group(2).strip("。：:")
    # 4. 「X者/時/後/前，Y」
    m = re.match(r"^(.{2,120}?)(?:者|時|後|前)，(.+)$", s)
    if m:
        return re.sub(r"^(若|如|倘)", "", m.group(1).strip("， ")), m.group(2).strip("。：:")
    # 5. 「X，無效/不生效力/視為/推定Y」整段前文是條件（未得…所為之行為，無效）
    m = re.match(r"^(.{2,160}?)[，](無效|不生效力|失其效力|視為.+|推定.+|不罰|免罰)$", s)
    if m:
        return re.sub(r"^(若|如|倘)", "", m.group(1).strip("， ")), m.group(2).strip("。：:")
    # 6. 「因/於/若/如/倘/在X，Y」
    m = re.match(r"^(?:因|於|若|如|倘|在)(.{2,120}?)[，](.+)$", s)
    if m:
        return m.group(1).strip("， "), m.group(2).strip("。：:")
    # 7. 主詞 + modal：逐個找，跳過條件裡的假 modal
    #    未得/非經/不得已/取得/獲得/應得/所得 的「得」不是效果（民法79條曾切成「…人未」）
    for mm in re.finditer(r"應|不得|得|須|負", s):
        i = mm.start()
        if i < 2 or i > 60:
            continue
        prev, word = s[i - 1], mm.group(0)
        if word == "得" and prev in "未非不取獲應所值記懂":
            continue
        if word == "應" and s[i:i + 2] in ("應繼", "應有", "應付", "應收", "應納"):
            continue
        cond = s[:i].strip("， ")
        if cond.endswith(("未", "非", "不", "於", "而", "以", "所")) or "，" in cond[-6:]:
            continue
        return re.sub(r"^(若|如|倘)", "", cond), s[i:].strip("。：:")
    # 8. 無冒號句尾
    return None, s.strip("。：:")


def list_items(text):
    """款列舉：一、二、三、… 轉 or 條件，並把款內但書獨立抽出。"""
    items = []
    item_exceptions = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not _ITEM_RE.match(line):
            continue
        body = _ITEM_RE.sub("", line, count=1).strip("。； ")
        parts = _PROVISO_SPLIT_RE.split(body)
        head = parts[0].strip("。；， ")
        for exc in parts[1:]:
            exc_clean = exc.strip("。；， ")
            if exc_clean:
                item_exceptions.append("但" + exc_clean)
        if head:
            items.append(head[:60])
    if len(items) < 2:
        return None, item_exceptions
    cond = {"type": "fact", "id": items[0]}
    for it in items[1:]:
        cond = {"type": "or", "a": cond, "b": {"type": "fact", "id": it}}
    return cond, item_exceptions


def _dedup_join(parts):
    seen = set()
    out = []
    for p in parts:
        p = p.strip("。；， ：:")
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    return "；".join(out)


def extract(row):
    text = row["content"].replace("\r", "\n")
    if text.strip().startswith("（刪除）") or text.strip() == "刪除":
        return {"kind": "constitutive", "condition": {"type": "always"},
                "effect": "本條刪除", "effectText": "本條刪除",
                "exceptions": [], "exceptionText": "", "backTranslation": "本條刪除。"}
    # 先把引言（head）與款列舉（一、二、…）分開，避免款列舉污染 effect 與 exceptionText
    head_lines = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if _ITEM_RE.match(s):
            break
        head_lines.append(s)
    head_text = "".join(head_lines) if head_lines else text
    # 取第一個含規範詞的句子（僅從 head_text 拆，不含款列舉行）
    sentences = [s.strip() for s in re.split(r"。", head_text) if s.strip()]
    main = next((s for s in sentences
                 if not s.startswith("但")
                 and re.search(r"應|得|不得|須|無效|視為|推定|準用|亦同|者，", s)),
                sentences[0] if sentences else head_text)
    main = re.sub(r"\s+", "", main)
    exception_parts = []
    # 多重「除…外」：全部抽進 exceptionText，從主句移除避免條件翻反
    for exc_m in _EXCEPT_RE.finditer(main):
        exception_parts.append(f"除{exc_m.group(1).strip('，。； ')}外")
    main = _EXCEPT_RE.sub("", main)
    # 多重但書切出：同句「但…」＋後續「但…」句子（排除「但書」「但見」且去重）
    proviso_parts = _PROVISO_SPLIT_RE.split(main)
    main = proviso_parts[0].strip("，。；： ")
    for p_exc in proviso_parts[1:]:
        p_clean = p_exc.strip("，。； ")
        if p_clean:
            exception_parts.append("但" + p_clean)
    for s2 in sentences:
        if s2.startswith("但") and not s2.startswith(("但書", "但見")):
            exception_parts.append(s2.strip("。； "))

    cond_text, effect = split_condition_effect(main)
    if not effect:
        effect = main.strip("，。：:") or "依本條規定"
    items_cond, item_exceptions = list_items(text)
    exception_parts.extend(item_exceptions)
    exception_text = _dedup_join(exception_parts)

    if items_cond is not None and re.search(r"如下|左列|下列|情形", main):
        condition = items_cond
        effect = re.sub(r"(如下|左列事項|下列事項)?[:：]?$", "", main).strip("，。：:") or "依下列事項辦理"
        cond_text = "符合下列情形之一"
    elif items_cond is not None and cond_text is None:
        condition = items_cond
        cond_text = "符合下列情形之一"
    else:
        condition = ({"type": "fact", "id": cond_text} if cond_text
                     else {"type": "always"})
    kind = classify(effect)
    back = (f"若{cond_text}，則{effect}。" if cond_text
            else f"{effect}。")
    if exception_text:
        back += f"{exception_text}。"
    return {
        "kind": kind,
        "condition": condition,
        "effect": effect,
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
        if _ITEM_RE.match(p) and paras:
            paras[-1] += "\n" + p
        else:
            paras.append(p)
    # 不過濾：每一項都保留，項號才是真的
    out = []
    for i, para in enumerate(paras, 1):
        # 款列舉行不拆句，併到引導下列/左列/如下的句子（否則第一句）
        lines = para.split("\n")
        head = lines[0]
        rest = "\n".join(lines[1:])
        sents = [x.strip() for x in re.split(r"[。；]", head) if x.strip()]
        # 但書不拆句：但開頭的句子併回前一句當例外
        merged = []
        for x in sents:
            if x.startswith("但") and not x.startswith(("但書", "但見")) and merged:
                merged[-1] += "。" + x
            else:
                merged.append(x)
        sents = merged
        if len(sents) <= 1:
            out.append((i if len(paras) > 1 else None, 1,
                        extract(dict(row, content=para)), para))
        else:
            attach_idx = next((idx for idx, s in enumerate(sents)
                               if re.search(r"如下|左列|下列", s)), 0)
            for j, sent in enumerate(sents, 1):
                if rest and (j - 1) == attach_idx:
                    content = sent + "\n" + rest
                    src_text = sent + "。\n" + rest
                else:
                    content = sent
                    src_text = sent + "。"
                out.append((i if len(paras) > 1 else None, j,
                            extract(dict(row, content=content)), src_text))
    return out
