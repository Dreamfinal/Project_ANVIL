import json, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, "C:/Users/win11/AppData/Local/Temp/claude/s/914434643056/scratchpad")
import cand4 as c, score
TEAM, NU = "g_ljh21m8gn", "g_4v8ugp8gn"
order = ["b_02eeck8gn", "b_m4sc4d8gn", "b_3tobm58gn", "b_27jgq88gn", "b_fr12048gn", "b_b1h7ol8gn", "b_5awkux8gn", "b_n91ipm8gn", "b_1wz3o28gn", "b_jesohi8gn", "b_d3vxhr8gn"]
def inner(switch="top", park="bottom", gap=60):
    P = {}; y = 97
    for b in order:
        P[b] = {"x": 491, "y": y}; last = y; y += c.R[b][3] + gap
    bottom = y - gap
    P["t_4zzmq78gn"] = {"x": 147, "y": 164 if switch == "top" else round((97 + bottom) / 2 - 203)}
    P["b_0pzh59c63"] = {"x": 893, "y": 97}
    P["t_dv78c3vl2"] = {"x": 1180, "y": 97 + 159 + 60}
    P["t_eqgut18gn"] = {"x": 926, "y": (last + 183 - 146) if park == "bottom" else 350}
    P["t_cxtagxcry"] = {"x": 100, "y": bottom - 116}
    th = bottom + 90
    P[TEAM] = {"x": 489, "y": 92, "w": 1390, "h": th}
    P["t_m0erts2ny"] = {"x": 247, "y": 388}; P["t_7sw1cd8gn"] = {"x": 57, "y": 640}
    P[NU] = {"w": 2235, "h": 92 + th + 127}
    return P
if __name__ == "__main__":
    top = json.load(open("C:/Users/win11/AppData/Local/Temp/claude/s/914434643056/scratchpad/pick4.json", encoding="utf-8"))
    for sw in ("top", "mid"):
        for pk in ("bottom", "now"):
            for gap in (60, 80):
                P = dict(top); I = inner(sw, pk, gap)
                for k, v in I.items(): P[k] = {**P.get(k, {}), **v}
                s, L, R = c.ev(P, "nu")
                ids = {e["id"] for e in L["edges"] if e["home"] in (TEAM, NU)}
                print(sw, pk, gap, score.score(L, R, only=ids), "ชั้นนอก", s)
