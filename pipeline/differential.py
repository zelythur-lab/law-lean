#!/usr/bin/env python3
"""差別測試：JS 求值器 vs Lean Core.Eval，隨機案件逐一比對。

隨機產生規則庫（條件樹、例外、優先序）與案件事實，
同一份資料餵 Lean evaluate 和 JS evaluate，
結論、適用、撤銷、競合四項全比。任何不一致就報錯。
"""
import json
import random
import subprocess
import sys

FACTS = [f"f{i}" for i in range(8)]


def rand_expr(rng, depth=0):
    if depth > 2 or rng.random() < 0.45:
        return {"type": "fact", "id": rng.choice(FACTS)}
    t = rng.choice(["and", "or", "not", "always"])
    if t == "always":
        return {"type": "always"}
    if t == "not":
        return {"type": "not", "a": rand_expr(rng, depth + 1)}
    return {"type": t, "a": rand_expr(rng, depth + 1),
            "b": rand_expr(rng, depth + 1)}


def lean_expr(e):
    t = e["type"]
    if t == "always":
        return ".always"
    if t == "fact":
        return f'(.fact "{e["id"]}")'
    if t == "not":
        return f"(.not {lean_expr(e['a'])})"
    return f"(.{t} {lean_expr(e['a'])} {lean_expr(e['b'])})"


def main():
    rng = random.Random(20270101)
    cases = []
    for _ in range(500):
        n = rng.randint(1, 8)
        rules = []
        for i in range(n):
            rules.append({
                "article": str(i), "condition": rand_expr(rng),
                "effect": f"e{rng.randint(0, 3)}",
                "priority": rng.choice([0, 0, 0, 5, 10]),
                "exceptions": [str(j) for j in range(n)
                               if j != i and rng.random() < 0.15],
            })
        facts = [f for f in FACTS if rng.random() < 0.4]
        cases.append({"rules": rules, "facts": facts})

    # Lean 側
    lean = ["import LawLean.Core.Eval", "open LawLean.Core", ""]
    for ci, c in enumerate(cases):
        rules = ",\n".join(
            f'{{ id := ⟨"L", "{r["article"]}", none⟩, kind := .obligation,'
            f' condition := {lean_expr(r["condition"])},'
            f' effect := "{r["effect"]}", priority := {r["priority"]},'
            f' exceptions := [{", ".join(chr(10216) + chr(34) + "L" + chr(34) + ", " + chr(34) + e + chr(34) + ", none" + chr(10217) for e in r["exceptions"])}] }}'
            for r in c["rules"])
        facts = ", ".join(
            f'{{ id := "{f}", statement := "{f}", status := .proved }}'
            for f in c["facts"])
        lean.append(f"def reg{ci} : Registry := ⟨[{rules}]⟩")
        lean.append(f"def env{ci} : Env := {{ facts := [{facts}] }}")
        lean.append(
            f'#eval let r := evaluate reg{ci} env{ci}; '
            f'IO.println (toString r.conclusion ++ "|" ++ '
            f'toString (r.applied.map (·.article)) ++ "|" ++ '
            f'toString (r.defeated.map (·.article)) ++ "|" ++ '
            f'toString r.conflicts)')
    open("/tmp/diff.lean", "w", encoding="utf-8").write("\n".join(lean))
    out = subprocess.run(
        ["lake", "env", "lean", "/tmp/diff.lean"],
        capture_output=True, text=True,
        env={"PATH": "/home/hatch/workspace/.tools/lean-4.37.1-linux/bin:"
                     "/usr/bin:/bin", "HOME": "/home/hatch"})
    if out.returncode != 0:
        print(out.stderr[:2000]); sys.exit(1)
    lean_lines = out.stdout.strip().splitlines()

    # JS 側（鏡像 docs/index.html 的 evaluate）
    js = """
const cases = JSON.parse(require('fs').readFileSync(0,'utf8'));
function ev(e,sel){switch(e.type){case 'always':return true;case 'never':return false;
case 'fact':case 'param':return sel.has(e.id);case 'not':return !ev(e.a,sel);
case 'and':return ev(e.a,sel)&&ev(e.b,sel);case 'or':return ev(e.a,sel)||ev(e.b,sel);}return false;}
for(const c of cases){
  const sel=new Set(c.facts);
  const trig=c.rules.filter(r=>ev(r.condition,sel));
  const tids=new Set(trig.map(r=>r.article));
  const defeated=trig.filter(r=>r.exceptions.some(x=>tids.has(x)));
  const surviving=trig.filter(r=>!defeated.includes(r));
  const maxP=Math.max(0,...surviving.map(r=>r.priority||0));
  const top=surviving.filter(r=>(r.priority||0)===maxP);
  const effects=[...new Set(top.map(r=>r.effect))];
  const conclusion=effects.length===1?effects[0]:null;
  const conflicts=effects.length>1?effects:[];
  console.log(JSON.stringify({conclusion,
    applied:surviving.map(r=>r.article),
    defeated:defeated.map(r=>r.article),conflicts}));
}
"""
    out = subprocess.run(["node", "-e", js], input=json.dumps(cases),
                         capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stderr[:2000]); sys.exit(1)
    js_lines = out.stdout.strip().splitlines()

    bad = 0
    for i, (ll, jl) in enumerate(zip(lean_lines, js_lines)):
        j = json.loads(jl)
        parts = ll.split("|")
        lean_conc = None if parts[0] == "none" else parts[0].strip("()").split()[1]
        parse_list = lambda t: [x.strip() for x in t.strip("[]").split(",") if x.strip()]
        lean_applied = parse_list(parts[1])
        lean_defeated = parse_list(parts[2])
        lean_conflicts = parse_list(parts[3])
        if (lean_conc != j["conclusion"] or lean_applied != j["applied"]
                or lean_defeated != j["defeated"]
                or lean_conflicts != j["conflicts"]):
            bad += 1
            print(f"case {i} 不一致 Lean={ll} JS={jl}")
    print(f"差別測試 {len(cases)} 案件，四項不一致 {bad}")
    print("Lean 範例輸出:", lean_lines[0])
    print("JS 範例輸出:", js_lines[0])


if __name__ == "__main__":
    main()
