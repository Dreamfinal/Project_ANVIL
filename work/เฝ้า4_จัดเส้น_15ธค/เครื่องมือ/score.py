"""score: ยาวรวม · ท่ออ้อม · ช่วงท่อทับท่อ (คนละพอร์ต) · จุดตัด · ท่อผ่านกล่อง"""
import json, itertools
def segs(pts):
    return [(pts[k], pts[k+1], pts[k+2], pts[k+3]) for k in range(0, len(pts) - 2, 2)]
def score(L, routes, detail=False, only=None):
    if only is not None: routes = {k: v for k, v in routes.items() if k in only}
    E = {e["id"]: e for e in L["edges"]}
    NB = {n["id"]: n for n in L["nodes"]}
    tot = 0; detours = []; S = []
    for k, r in routes.items():
        if not r: continue
        p = r["pts"]; ln = sum(abs(a - c) + abs(b - d) for a, b, c, d in segs(p)); tot += ln
        e = E[k]; pos = e["pos"]
        if pos:
            direct = abs(pos["tx"] - pos["sx"]) + abs(pos["ty"] - pos["sy"])
            if ln > 1.4 * direct + 500: detours.append((k, round(ln), round(direct)))
        for s in segs(p): S.append((k, e["source"] + e["sourceHandle"], e["target"] + e["targetHandle"], s))
    over = 0; cross = 0
    H = [(k, a, b, s) for k, a, b, s in S if abs(s[1] - s[3]) < .5 and abs(s[0] - s[2]) > .5]
    V = [(k, a, b, s) for k, a, b, s in S if abs(s[0] - s[2]) < .5 and abs(s[1] - s[3]) > .5]
    def ov(lst, ax, bx):
        nonlocal over
        lst = sorted(lst, key=lambda t: t[3][ax])
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                k1, a1, b1, s1 = lst[i]; k2, a2, b2, s2 = lst[j]
                if abs(s1[ax] - s2[ax]) > .5: break
                if a1 == a2 or b1 == b2: continue
                lo1, hi1 = sorted((s1[bx], s1[bx + 2])); lo2, hi2 = sorted((s2[bx], s2[bx + 2]))
                if min(hi1, hi2) - max(lo1, lo2) > 5: over += min(hi1, hi2) - max(lo1, lo2)
    ov(H, 1, 0); ov(V, 0, 1)
    for k1, a1, b1, h in H:
        y = h[1]; x0, x1 = sorted((h[0], h[2]))
        for k2, a2, b2, v in V:
            if k1 == k2 or a1 == a2 or b1 == b2: continue
            x = v[0]; y0, y1 = sorted((v[1], v[3]))
            if x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1: cross += 1
    thru = 0
    boxes = [n for n in L["nodes"] if n["type"] != "group"]
    for k, a, b, s in S:
        e = E[k]
        for n in boxes:
            if n["id"] in (e["source"], e["target"]): continue
            x0, x1 = sorted((s[0], s[2])); y0, y1 = sorted((s[1], s[3]))
            if x0 < n["x"] + n["w"] - 2 and x1 > n["x"] + 2 and y0 < n["y"] + n["h"] - 2 and y1 > n["y"] + 2: thru += 1
    out = {"ยาวรวม": round(tot), "ท่ออ้อม": len(detours), "ท่อทับท่อ(px)": round(over), "จุดตัด": cross, "ท่อผ่านกล่อง": thru, "วางไม่ได้": sum(1 for r in routes.values() if not r)}
    if detail: out["อ้อม"] = sorted(detours, key=lambda t: -t[1])[:12]
    return out
