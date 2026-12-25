import json, sys, itertools
sys.stdout.reconfigure(encoding="utf-8")
S = "C:/Users/win11/AppData/Local/Temp/claude/s/914434643056/scratchpad"; sys.path.insert(0, S)
import run, score, pic
d = json.load(open(S + "/w4.json", encoding="utf-8"))["doc"]; laid = json.load(open(S + "/r4.json", encoding="utf-8"))["laid"]
N = {n["id"]: n for n in d["nodes"]}; R = {n["id"]: n["n"] for n in laid["nodes"]}
lab = {i: n.get("label") or "" for i, n in N.items()}
W = lambda i: R[i][2]; H = lambda i: R[i][3]
GPT, ATT, ONE, NU, PLAN, SPLIT = "g_gpt", "g_dvryti9ft", "g_m884yuohm", "g_4v8ugp8gn", "g_w4plan", "g_7ccnx29dn"
POL, VET, SEND, OLD = "g_bh8xdtilk", "g_xav68k68s", "t_nreud6561", "t_lane1_to5"
IN3, IN3B, INV2, INV2B = "t_819hwg0e4", "t_x2p96ls4j", "t_v2_in_w4", "t_5dy717eo5"
def layout(order, G=400, VG=260, plan_at=None, pol_at=None):
    P = {}
    x0 = -3197
    c1 = x0 + 165 + 300; c2 = c1 + W(SPLIT) + 300; c3 = c2 + W(PLAN) + G
    y = -1348
    for g in order:
        P[g] = {"x": c3, "y": y}; y += H(g) + VG
    c4 = c3 + max(W(g) for g in order) + G
    # plan: กลางของสามกลุ่มที่มันส่งให้
    tg = [P[g]["y"] + 90 for g in (ATT, ONE, NU)]
    py = P[ATT]["y"] if plan_at == "att" else (min(tg) + max(tg)) / 2 - 90
    P[PLAN] = {"x": c2, "y": round(py)}
    P[SPLIT] = {"x": c1, "y": round(py)}
    P[INV2] = {"x": x0, "y": round(py + 36)}; P[INV2B] = {"x": x0, "y": round(py + 36 + H(INV2) + 60)}
    P[IN3] = {"x": x0, "y": round(py - 420)}; P[IN3B] = {"x": x0, "y": round(py - 420 + H(IN3) + 60)}
    # polisher: ระดับเดียวกับกลุ่มที่ส่งให้ (กลาง)
    src = [P[g]["y"] for g in (GPT, ATT, NU)]
    qy = pol_at(P) if pol_at else (min(src) + max(src)) / 2
    P[POL] = {"x": c4, "y": round(qy)}; P[VET] = {"x": c4, "y": round(qy + H(POL) + VG)}
    c5 = c4 + W(POL) + G
    P[SEND] = {"x": c5, "y": round(qy + 60)}
    P[OLD] = {"x": c3 + W(ONE) + 150, "y": P[ONE]["y"] + 60}
    return P
def ev(P, tag):
    moved = set(P)
    nl = tuple(e["id"] for e in d["edges"] if e.get("lane") is not None)   # ล้างหมด
    L, Rt = run.lay(d, laid, P, nl, tag)
    top = {e["id"] for e in L["edges"] if e["home"] is None}
    return score.score(L, Rt, only=top), L, Rt
if __name__ == "__main__":
    Lb, Rb = run.lay(d, laid, {}, (), "base"); base = score.score(Lb, Rb, only={e["id"] for e in Lb["edges"] if e["home"] is None}); print("ตอนนี้", base)
    best = None
    for order in itertools.permutations([ATT, ONE, NU]):
        for first in (True, False):
            o = ([GPT] + list(order)) if first else (list(order) + [GPT])
            for pa in (None, "att"):
                for pq in (None, lambda P: P[ATT]["y"], lambda P: P[GPT]["y"]):
                    P = layout(o, plan_at=pa, pol_at=pq)
                    s, L, Rt = ev(P, "c")
                    key = s["จุดตัด"] * 300 + s["ท่อทับท่อ(px)"] + s["ยาวรวม"] / 10 + s["ท่อผ่านกล่อง"] * 2000 + s["ท่ออ้อม"] * 5000
                    print([lab[g][:6] for g in o], pa, pq and "q", s, round(key))
                    if not best or key < best[0]: best = (key, o, pa, pq, s, P)
    print("BEST", [lab[g] for g in best[1]], best[2], best[4])
    json.dump(best[5], open(S + "/best4.json", "w", encoding="utf-8"), ensure_ascii=False)
