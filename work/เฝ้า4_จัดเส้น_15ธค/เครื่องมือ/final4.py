import json, sys
sys.stdout.reconfigure(encoding="utf-8"); S = "C:/Users/win11/AppData/Local/Temp/claude/s/914434643056/scratchpad"; sys.path.insert(0, S)
import cand4 as c, score, run, nu, pic
top = json.load(open(S + "/pick4.json", encoding="utf-8"))
P = dict(top)
for k, v in nu.inner("top", "bottom", 60).items(): P[k] = {**P.get(k, {}), **v}
P = {k: {kk: round(vv) for kk, vv in v.items()} for k, v in P.items()}
lanes = [e for e in c.d["edges"] if e.get("lane") is not None]
toplevel = [e["id"] for e in lanes if not c.N[e["from"]["node"]].get("parent") or not c.N[e["to"]["node"]].get("parent")]
toplevel = [i for i in toplevel if not any(e["id"] == i and c.N[e["from"]["node"]].get("parent") == e["to"]["node"] or c.N[e["to"]["node"]].get("parent") == e["from"]["node"] for e in lanes if e["id"] == i)]
for name, nl in (("ล้างเฉพาะชั้นนอก", tuple(toplevel)), ("ล้างทั้งหมด", tuple(e["id"] for e in lanes))):
    L, R = run.lay(c.d, c.laid, P, nl, "fin")
    print(name, [c.lab[e["from"]["node"]][:15] + ">" + c.lab[e["to"]["node"]][:15] for e in lanes if e["id"] in nl])
    print("   ทั้งผัง", score.score(L, R, True))
json.dump({"pos": P, "clear": list(toplevel)}, open(S + "/final4.json", "w", encoding="utf-8"), ensure_ascii=False)
L, R = run.lay(c.d, c.laid, P, tuple(toplevel), "fin")
pic.pic(L, R, c.lab, "work/เฝ้า4_จัดเส้น_15ธค/หลัง.svg", 5)
# กล่องทับ/ชิด (ขนาดจริง) หลังจัด
B = {n["id"]: n for n in L["nodes"]}
kids = {}
for n in L["nodes"]: kids.setdefault(n["parentId"], []).append(n)
bad = []
for p, Ls in kids.items():
    for a in range(len(Ls)):
        for b in range(a + 1, len(Ls)):
            A, Bb = Ls[a], Ls[b]
            gx = max(Bb["x"] - (A["x"] + A["w"]), A["x"] - (Bb["x"] + Bb["w"])); gy = max(Bb["y"] - (A["y"] + A["h"]), A["y"] - (Bb["y"] + Bb["h"]))
            if gx < 40 and gy < 40: bad.append((c.lab[A["id"]][:20], c.lab[Bb["id"]][:20], round(gx), round(gy)))
    if p:
        g = B[p]
        for n in Ls:
            if n["x"] < g["x"] + 20 or n["y"] < g["y"] + 60 or n["x"] + n["w"] > g["x"] + g["w"] - 20 or n["y"] + n["h"] > g["y"] + g["h"] - 10: bad.append(("ล้นกรอบ", c.lab[p][:15], c.lab[n["id"]][:20]))
print("ชิด/ทับ/ล้น:", bad)
