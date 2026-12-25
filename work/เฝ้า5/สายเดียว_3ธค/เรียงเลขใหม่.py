"""เฝ้า 5: รื้อผังให้อ่านตามลำดับงาน + เขียนเลขกล่องใหม่ (3 ธ.ค. 2569 · คุณTop "รื้อไปเลย และเขียนตัวเลขใหม่ด้วย
เอาให้มันเรียบร้อย ทำทั้งทีอะ")

การทำงานเหมือนเดิมทุกอย่าง (บก.แปลเขียนใบสั่งแปล → ทำรูปจนเสร็จ → แปล → ประกอบ) เปลี่ยนแค่ที่วางและชื่อ:
  1 · บก.แปล สั่งงาน (กลุ่มใหม่)  1.1 บก.แปล · 1.2 พักงาน · บก.แปล (เดิม 1.26) · กล่อง Backup บก แปล
  2 · ทำรูป                       2.1 … 2.5 · 2.6 หยิบใบสั่งแปล (เดิม 2.5ข) · 2.7 คำบรรยายรูป (เดิม 2.6) · 2.8 พักงาน (เดิม 2.7)
  3 · แปล (กลุ่มเดิม "1 · แปล")    3.1 แจกใบมอบหมาย (เดิม 1.1ข) · 3.2 … 3.27 นักแปล ตามลำดับพอร์ตของ 3.1 · 3.28 พักงาน (เดิม 1.27)
  4 · ประกอบ (เดิม "3 · ประกอบ")  4.1 … 4.5 (เดิม 3.1 … 3.5)
  ท่อที่เปลี่ยนที่เดียว: พักงานของ 3.1 แจกใบมอบหมาย ไป 3.28 พักงาน · แปล (เดิมไป 1.26 ซึ่งตอนนี้อยู่กลุ่มก่อนหน้า)
Agent: ชื่อตามกล่อง · หมวดตามกลุ่ม · ไฟล์ใหม่ (ข้อความพักงานใช้เลขใหม่) · คู่มือ 1.1 ใช้เลขใหม่
หยุดเองถ้า: มีรอบรัน · มีคนเปิดตั้งค่ากล่อง · ผังใหม่มีข้อผิดพลาด หรือทางเดินของงานเปลี่ยนเกินที่ตั้งใจ
ไม่ใส่ --go = ดูอย่างเดียว · --go สำรอง สำรอง_ก่อนเรียงเลข.json ก่อน · ย้อนกลับ: ย้อนเรียงเลข.py --go"""
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import F, QF, call, doc  # noqa: E402

H = Path(__file__).resolve().parent
NEW = H / "ใหม่"
GO = "--go" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
FILES = {n: (NEW / n).read_bytes() for n in ("w5_desk.py", "หยิบใบสั่งแปล.py", "pair.py")}

INBOX, SEND = "t_5d593289e", "t_qg2wba7ed"
G0, G1, G2, G3 = "g_w5order", "g_rn8zl1oy1", "g_8zhy8lv78", "g_0vjbud09q"   # G0 ใหม่ · G1 = กลุ่มแปล
DESK, HOLD1, BAK1, HAND, HOLD3 = "b_fnssc089e", "t_rk4m59fc5", "t_8utook6oy", "b_w5hand", "t_675rjc89e"
G0_IN, G0_OUT = "tp_w5g0_in", "tp_w5g0_sheet"
G1_NEWS, G1_SHEET, G1_PICIN, G1_PIC, G1_ALL = "p_l2ocm4oy2", "tp_w5g1_sheet", "tp_w5g1_picin", "tp_w5g1_pic", "tp_w5g1_all"
G2_ROW = ["b_irzehbwok", "b_gyqwo326b", "b_l69bj826b", "b_05bq8826b", "b_tfuw2726b", "b_w5pick", "b_w5alt"]
G2_BAK = {"t_weyx9dlw6": "b_irzehbwok", "t_6t1gwdfdr": "b_gyqwo326b", "t_hqxz112gq": "b_05bq8826b", "t_wzh91qyct": "b_tfuw2726b"}
G2_HOLD = "t_p83zns26b"
GROUP_NAME = {G0: "1 · บก.แปล สั่งงาน", G2: "2 · ทำรูป", G1: "3 · แปล", G3: "4 · ประกอบ"}
DETAIL = {
    G0: "1.1 บก.แปล อ่านบทความ เลือกฉบับที่จะแปล และเขียนใบสั่งแปล (ไม่ได้แปลเอง ราว 1 นาที) แล้วส่งไปทำรูปก่อน",
    G2: "ทำรูปปกให้เสร็จก่อนแปล · 2.1 บรีฟจากใบสั่งแปลของ 1.1 → 2.2 เจาะภาพ → 2.3 ดาวน์โหลด → 2.4 วาด → 2.5 WebP → "
        "2.6 หยิบใบสั่งแปลจาก 🧭 เส้นทาง → 2.7 คำบรรยายรูป → ส่งไป 3.1 แจกใบมอบหมาย · ทุกข่าวต้องมีรูป ภาพจริงไม่ได้ใช้ภาพแนวคิด",
    G1: "3.1 แจกใบมอบหมายให้นักแปลของฉบับที่ บก.แปล เลือก พร้อมส่งรูปไปกลุ่มประกอบ · นักแปล 3.2 … 3.27 · วาล์วปิด = ฉบับนั้นพักไว้",
}
PORT_NAME = {
    (G0, G0_IN): "บทความ (จาก เฝ้า 4)", (G0, G0_OUT): "ใบสั่งแปล → 2 · ทำรูป",
    (G2, "tp_w5g2_sheet"): "ใบสั่งแปล (จาก 1.1 บก.แปล)",
    (G1, G1_PICIN): "รูป + ใบสั่งแปล (จาก 2 · ทำรูป)", (G1, G1_PIC): "รูปพร้อมคำบรรยาย → 4 · ประกอบ",
    (G1, G1_ALL): "บทแปลทุกภาษา → 4 · ประกอบ",
}
NODE_DETAIL = {"b_w5pick": "Python ไม่ใช้ AI · หยิบใบสั่งแปลกับบทความที่ 1.1 บก.แปล ทำไว้ จาก 🧭 เส้นทางของรูป มาใส่ชิ้นเดียวกับรูปให้ 2.7 · "
                           "ไม่มีประตูรอคู่ จึงไม่ค้างและรูปไปผิดข่าวไม่ได้ · ต้องใช้เครื่องรับงานที่มี piece-path"}
MANUAL_SWAP = {DESK: [("กล่อง 1.1ข แจกใบมอบหมาย", "กล่อง 3.1 แจกใบมอบหมาย", 1),
                      ("(กล่อง 1.1ข ", "(กล่อง 3.1 แจกใบมอบหมาย ", 1),
                      ("กล่อง 1.1ข ทำใบมอบหมาย", "กล่อง 3.1 แจกใบมอบหมาย ทำใบมอบหมาย", 1),
                      ("กล่อง 2.6 คำบรรยายรูป", "กล่อง 2.7 คำบรรยายรูป", 2),
                      ("cover_alt กล่อง 2.6 เขียน", "cover_alt กล่อง 2.7 เขียน", 1),
                      ("รูปทำอีกทางพร้อมกับการแปล (กลุ่ม 2 ทำรูป)", "รูปทำต่อจากคุณในกลุ่ม 2 ทำรูป ก่อนการแปล", 1)]}
# ขนาดตามหน้าจอ (editor/src/model.ts)
BOX_W, GATE_W, TOP, GAP_G, ZL, ZR, PAD = 231, 165, 96, 132, 290, 290, 30


def box_h(n):
    if n["kind"] == "gate":
        return 52 + max(len(n.get("inputs", [])), len(n.get("outputs", [])), 1) * 24 + 6
    i, o = n.get("inputs", []), n.get("outputs", [])
    room = BOX_W - 34
    pairs = [(i[k] if k < len(i) else None, o[k] if k < len(o) else None) for k in range(max(len(i), len(o)))]
    fits = all(not (a and b) or (len(a["name"]) + len(b["name"])) * 7.2 <= room for a, b in pairs)
    rows = max(len(i), len(o), 1) if fits else len(i) + len(o)
    return 46 + (26 if n.get("notes") else 0) + 20 + rows * 24 + 10


def plan(d, lib):
    N = {n["id"]: n for n in d["nodes"]}
    E = {e["id"]: e for e in d["edges"]}
    for x in (INBOX, SEND, G1, G2, G3, DESK, HOLD1, BAK1, HAND, HOLD3, G2_HOLD, *G2_ROW, *G2_BAK):
        assert x in N, f"ไม่พบ {x} ในผัง"
    assert G0 not in N, "มีกลุ่ม 1 · บก.แปล สั่งงาน อยู่แล้ว (ติดตั้งไปแล้ว?)"
    label = {}
    # ---- กลุ่มแปล: นักแปลตามลำดับพอร์ตของ แจกใบมอบหมาย
    ports = [p["id"] for p in N[HAND]["outputs"]]
    feeds = {}
    for e in d["edges"]:
        if e["from"]["node"] != HAND:
            continue
        to = N[e["to"]["node"]]
        i = ports.index(e["from"]["port"])
        if to["kind"] == "gate" and (to.get("gate") or {}).get("type") == "valve":
            feeds[next(x for x in d["edges"] if x["from"]["node"] == to["id"])["to"]["node"]] = (i, to["id"])
        elif to["kind"] == "box":
            feeds[to["id"]] = (i, None)
    men = sorted(feeds, key=lambda t: feeds[t][0])
    assert len(men) == 26, len(men)
    for k, t in enumerate(men):
        lang = N[t]["label"].split("·", 1)[1].strip()
        label[t] = f"3.{k + 2} นักแปล · {lang}"
    label |= {HOLD1: "1.2 พักงาน · บก.แปล", "b_w5pick": "2.6 หยิบใบสั่งแปล", "b_w5alt": "2.7 คำบรรยายรูป",
              G2_HOLD: "2.8 พักงาน · ทำรูป", HAND: "3.1 แจกใบมอบหมาย", HOLD3: "3.28 พักงาน · แปล"}
    for n in d["nodes"]:
        if n.get("parent") == G3 and n["label"][:2] == "3." and n["label"][3] == " ":
            label[n["id"]] = "4." + n["label"][2:]
    assert sum(1 for x in label.values() if x.startswith("4.")) == 5, label
    for nid, want in label.items():
        if N[nid]["kind"] == "box":
            assert N[nid]["label"].split(" ", 1)[1] == want.split(" ", 1)[1], (N[nid]["label"], want)  # เปลี่ยนแค่เลข

    # ---- ที่วาง
    pos, parent = {}, {}
    # กลุ่ม 1 บก.แปล สั่งงาน
    for nid in (DESK, HOLD1, BAK1):
        parent[nid] = G0
    pos[DESK] = (ZL, TOP)
    pos[HOLD1] = (ZL, TOP + box_h(N[DESK]) + 50)
    pos[BAK1] = (ZL, pos[HOLD1][1] + box_h(N[HOLD1]) + 40)
    size = {G0: (ZL + BOX_W + ZR, max(pos[BAK1][1] + 82 + PAD, 56 + 20 + 24 + 12 + 40))}
    # กลุ่ม 2 ทำรูป: แถวเดียวซ้ายไปขวา · Backup ใต้กล่องของมัน · พักงานใต้กล่องสุดท้าย
    row_h = max(box_h(N[x]) for x in G2_ROW)
    for k, x in enumerate(G2_ROW):
        pos[x] = (ZL + k * (BOX_W + 110), TOP)
    low = TOP + row_h + 60
    for b, x in G2_BAK.items():
        pos[b] = (pos[x][0], low)
    pos[G2_HOLD] = (pos[G2_ROW[-1]][0], low)
    size[G2] = (pos[G2_ROW[-1]][0] + BOX_W + ZR, low + 82 + PAD)
    # กลุ่ม 3 แปล: แจกใบมอบหมาย · วาล์ว · นักแปล · พักงาน
    cx = {"hand": ZL, "valve": ZL + BOX_W + 110, "man": ZL + BOX_W + 110 + GATE_W + 95}
    cx["hold"] = cx["man"] + BOX_W + 120
    pos[HAND] = (cx["hand"], TOP)
    for k, t in enumerate(men):
        y = TOP + k * 180
        pos[t] = (cx["man"], y)
        v = feeds[t][1]
        if v:  # ช่องเข้าของวาล์วตรงช่องเข้าของนักแปล
            pos[v] = (cx["valve"], y + 46 + (26 if N[t].get("notes") else 0) + 20 - 52)
    bottom = max(pos[t][1] + box_h(N[t]) for t in men)
    pos[HOLD3] = (cx["hold"], (TOP + bottom) // 2 - 41)
    size[G1] = (max(cx["man"] + BOX_W + ZR, cx["hold"] + GATE_W + 20), bottom + PAD)
    inside = {n["id"] for n in d["nodes"] if n.get("parent") == G1} - {DESK, HOLD1, BAK1}
    assert inside <= set(pos), [N[x]["label"] for x in inside - set(pos)]
    # กลุ่มบนกระดาน ซ้ายไปขวา
    x = 0
    top = {}
    for g in (G0, G2, G1):
        top[g] = (x, 0)
        x += size[g][0] + GAP_G
    send_gap = N[SEND]["x"] - (N[G3]["x"] + N[G3]["w"])
    top[G3] = (x, N[G3]["y"])
    top[SEND] = (x + N[G3]["w"] + send_gap, N[SEND]["y"])

    # ---- ops
    ops = []
    g0 = {"kind": "group", "label": GROUP_NAME[G0], "detail": DETAIL[G0], "parent": None, "collapsed": False,
          "x": top[G0][0], "y": top[G0][1], "w": size[G0][0], "h": size[G0][1],
          "inputs": [{"id": G0_IN, "name": PORT_NAME[(G0, G0_IN)]}], "outputs": [{"id": G0_OUT, "name": PORT_NAME[(G0, G0_OUT)]}]}
    ops.append({"k": "node", "id": G0, "new": True, "set": g0})
    for g in (G2, G1, G3):
        s = {"label": GROUP_NAME[g], "x": top[g][0], "y": top[g][1]}
        if g in size:
            s |= {"w": size[g][0], "h": size[g][1]}
        if g in DETAIL:
            s["detail"] = DETAIL[g]
        keep = {G1: {"inputs": [G1_PICIN], "outputs": [G1_PIC, G1_ALL]}}.get(g)
        for side in ("inputs", "outputs"):
            ps = N[g][side]
            if keep:
                ps = [p for pid in keep[side] for p in ps if p["id"] == pid]
            s[side] = [dict(p, name=PORT_NAME.get((g, p["id"]), p["name"])) for p in ps]
        ops.append({"k": "node", "id": g, "set": s})
    g3in = {p["id"]: p for p in N[G3]["inputs"]}
    ops[-1]["set"]["inputs"] = [dict(p, name={"รูปพร้อมคำบรรยาย (จาก 1.1ข)": "รูปพร้อมคำบรรยาย (จาก 3.1 แจกใบมอบหมาย)",
                                              "บทแปลทุกภาษา (จากกรุ๊ป 1 · แปล)": "บทแปลทุกภาษา (จาก 3 · แปล)"}.get(p["name"], p["name"]))
                                for p in g3in.values()]
    ops[-1]["set"]["outputs"] = [dict(p, name=p["name"].replace("3.3 ประกอบ", "4.3 ประกอบ")) for p in N[G3]["outputs"]]
    g2out = ops[1]["set"]["outputs"]
    assert len(g2out) == 1
    g2out[0]["name"] = "รูป + คำบรรยาย + ใบสั่งแปล → 3.1 แจกใบมอบหมาย"
    ops.append({"k": "node", "id": SEND, "set": {"x": top[SEND][0], "y": top[SEND][1]}})
    for nid, (px, py) in pos.items():
        s = {"x": px, "y": py}
        if nid in parent:
            s["parent"] = parent[nid]
        if nid in label:
            s["label"] = label[nid]
        if nid in NODE_DETAIL:
            s["detail"] = NODE_DETAIL[nid]
        ops.append({"k": "node", "id": nid, "set": s})
    for nid, lb in label.items():
        if nid not in pos:
            ops.append({"k": "node", "id": nid, "set": {"label": lb}})
    # ท่อ
    def find(fn, fp, tn, tp):
        got = [i for i, e in E.items() if e["from"] == {"node": fn, "port": fp} and e["to"] == {"node": tn, "port": tp}]
        assert len(got) == 1, (fn, fp, tn, tp, got)
        return got[0]
    e_in = [i for i, e in E.items() if e["to"] == {"node": G1, "port": G1_NEWS} and e["from"]["node"] == INBOX]
    assert len(e_in) == 1, e_in
    sheet_port = next(e["from"]["port"] for e in E.values() if e["from"]["node"] == DESK and e["to"]["node"] == G1)
    desk_in = next(e["to"]["port"] for e in E.values() if e["to"]["node"] == DESK)
    hold_port = next(e["from"]["port"] for e in E.values() if e["from"]["node"] == HAND and e["to"]["node"] == HOLD1)
    ops += [
        {"k": "edge", "id": e_in[0], "v": {"from": E[e_in[0]]["from"], "to": {"node": G0, "port": G0_IN}}},
        {"k": "edge", "id": find(G1, G1_NEWS, DESK, desk_in), "v": {"from": {"node": G0, "port": G0_IN}, "to": {"node": DESK, "port": desk_in}}},
        {"k": "edge", "id": find(DESK, sheet_port, G1, G1_SHEET), "v": {"from": {"node": DESK, "port": sheet_port}, "to": {"node": G0, "port": G0_OUT}}},
        {"k": "edge", "id": find(G1, G1_SHEET, G2, "tp_w5g2_sheet"), "v": {"from": {"node": G0, "port": G0_OUT}, "to": {"node": G2, "port": "tp_w5g2_sheet"}}},
        {"k": "edge", "id": find(HAND, hold_port, HOLD1, "in"), "v": {"from": {"node": HAND, "port": hold_port}, "to": {"node": HOLD3, "port": "in"}}},
    ]
    left = [e for e in E.values() if e["to"]["node"] == G1 and e["to"]["port"] in (G1_NEWS, G1_SHEET)
            or e["from"]["node"] == G1 and e["from"]["port"] in (G1_NEWS, G1_SHEET)]
    assert len(left) == 4, left  # ทั้ง 4 เส้นถูกต่อใหม่ข้างบน
    for o in ops:  # สีท่อเดิมคงไว้ · lane (ทางที่ลากเอง) ไม่เอา เพราะที่วางเปลี่ยน ให้หน้าจอวางทางเอง
        if o["k"] == "edge" and o["v"] and E[o["id"]].get("color"):
            o["v"]["color"] = E[o["id"]]["color"]
    # Agent
    agents = []
    cat = {G0: "1 · บก.แปล สั่งงาน", G2: "2 · ทำรูป", G1: "3 · แปล", G3: "4 · ประกอบ"}
    for n in d["nodes"]:
        ag = (n.get("executor") or {}).get("agent")
        if not ag:
            continue
        a = lib[ag["id"]]
        name = label.get(n["id"], n["label"])
        g = parent.get(n["id"], n.get("parent"))
        df = copy.deepcopy(a["def"])
        rules = (df.get("form") or {}).get("rules")
        if rules and rules["name"] in FILES:
            df["form"]["rules"] = {"name": rules["name"], "sha256": sha(FILES[rules["name"]]), "size": len(FILES[rules["name"]])}
        if df.get("scripts"):
            df["scripts"] = [{"name": s["name"], "sha256": sha(FILES[s["name"]]), "size": len(FILES[s["name"]])} if s["name"] in FILES else s
                             for s in df["scripts"]]
        for a_, b_, k in MANUAL_SWAP.get(n["id"], []):
            assert df["agents_md"].count(a_) == k, (n["label"], a_, df["agents_md"].count(a_))
            df["agents_md"] = df["agents_md"].replace(a_, b_)
        ch = {}
        if a["name"] != name:
            ch["name"] = name
        if a["category"] != cat[g]:
            ch["category"] = cat[g]
        if df != a["def"]:
            ch["def"] = df
        if ch:
            agents.append((n["id"], a, ch))
    return ops, agents, label, men


def apply(d, ops):
    d = copy.deepcopy(d)
    N = {n["id"]: n for n in d["nodes"]}
    E = {e["id"]: e for e in d["edges"]}
    for o in ops:
        if o["k"] == "node":
            if o.get("new"):
                N[o["id"]] = {"id": o["id"], **o["set"]}
            else:
                N[o["id"]].update(o["set"])
        elif o["v"] is None:
            E.pop(o["id"])
        else:
            E[o["id"]] = {"id": o["id"], **E.get(o["id"], {}), **o["v"]}
    return {"nodes": list(N.values()), "edges": list(E.values())}


def inline(dd):
    return {"schema": "anvil-flow/1", "name": F, **dd,
            "nodes": [{**n, "executor": {k: v for k, v in n["executor"].items() if k != "agent"}} if n.get("executor") else n
                      for n in dd["nodes"]]}


if __name__ == "__main__":
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
    rs = call("GET", f"/api/flows/{QF}/runs")
    for x in (rs if isinstance(rs, list) else rs["runs"])[:20]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
    r0 = doc()
    if r0["locks"]:
        sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
    d = r0["doc"]
    ids = [n["executor"]["agent"]["id"] for n in d["nodes"] if (n.get("executor") or {}).get("agent")]
    lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": ids})["agents"]}
    stale = [n["label"] for n in d["nodes"] if (n.get("executor") or {}).get("agent") and n["executor"]["agent"]["rev"] != lib[n["executor"]["agent"]["id"]]["rev"]]
    if stale:
        sys.exit(f"กล่องไม่ได้ใช้ Agent ฉบับล่าสุด: {stale}")
    ops, agents, label, men = plan(d, lib)
    new = apply(d, ops)
    for nid, a, ch in agents:
        n = next(x for x in new["nodes"] if x["id"] == nid)
        n["executor"] = {**ch.get("def", a["def"]), "agent": n["executor"]["agent"]}
    was, c = call("POST", "/api/compile", inline(d)), call("POST", "/api/compile", inline(new))
    lv = lambda cc: sorted({(i["level"], i["code"], i["message"][:200]) for i in cc["issues"] if i["level"] != "info"})  # noqa: E731
    print("ตรวจผังเดิม", lv(was) or "ไม่มีปัญหา", "· ผังใหม่", lv(c) or "ไม่มีปัญหา")
    key = lambda cc: {k: {(x["box"], x["port"]) for x in v} for k, v in cc["routes"].items()}  # noqa: E731
    kw, kc = key(was), key(c)
    L = {n["id"]: n["label"] for n in new["nodes"]}
    diff = []
    for k in sorted(set(kw) | set(kc)):
        a, b = kw.get(k, set()), kc.get(k, set())
        if a != b:
            box, port = k.split(":", 1) if ":" in k else (k, "")
            diff.append((L.get(box, box), port, sorted((L.get(x, x), p) for x, p in a - b), sorted((L.get(x, x), p) for x, p in b - a)))
    print("ทางเดินงานที่เปลี่ยน:", diff or "ไม่มี")
    want_diff = [(label[HAND], d_[1], [(label[HOLD1], "in")], [(label[HOLD3], "in")]) for d_ in diff]
    ok = len(diff) == 1 and diff == want_diff[:1]
    print(f"Agent ที่จะแก้ {len(agents)} ตัว · การแก้ผัง {len(ops)} ข้อ")
    for nid, a, ch in agents:
        print(f"  {a['name']:<40} → {ch.get('name', '(ชื่อเดิม)'):<40} {'หมวด ' + ch['category'] if 'category' in ch else ''} {'ไฟล์/คู่มือ' if 'def' in ch else ''}")
    if lv(c) or not ok:
        sys.exit("ไม่แก้: ผังใหม่มีปัญหา หรือทางเดินงานเปลี่ยนเกินที่ตั้งใจ")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อแก้จริง)")

    (H / "สำรอง_ก่อนเรียงเลข.json").write_text(json.dumps({"rev": r0["rev"], "doc": d, "agents": {a["id"]: a for _, a, _ in agents}},
                                                         ensure_ascii=False, indent=1), encoding="utf-8")
    for data in FILES.values():
        call("PUT", f"/api/blobs/{sha(data)}", raw=data, ctype="application/octet-stream")
    for nid, a, ch in agents:
        r = call("PUT", f"/api/flows/{QF}/agents/{a['id']}", {**ch, "base": a["rev"]})
        r = r.get("agent", r)
        ops.append({"k": "node", "id": nid, "set": {"executor": {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}}})
    s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5renum", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops, "selected": [], "want": []})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("flush", call("POST", f"/api/live/{QF}/flush", {}))
    g = doc()["doc"]
    want = apply(d, ops)
    GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
    miss = [n.get("label") or n["id"] for n in want["nodes"] if GN.get(n["id"]) is None or any(GN[n["id"]].get(k) != v for k, v in n.items())]
    miss += [f"ท่อ {e['id']}" for e in want["edges"] if GE.get(e["id"], {}).get("from") != e["from"] or GE.get(e["id"], {}).get("to") != e["to"]]
    print("ไม่ตรง:", miss or "ไม่มี")
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
