"""จัดตำแหน่งสายล่าง (v2) ของเฝ้า 3 (คุณTop 15 ธ.ค. 2569: "แต่ละกล่องมันชิดติดกันจนไม่มีช่องว่างเลย และก็จัดเรียงไม่ค่อยสวย")
แก้แค่ x y และขนาดกรุ๊ปของสายล่าง · ท่อ ชื่อ การตั้งค่า และของทีม (สายบน) ไม่แตะ · แบบเดียวกับ work/เฝ้า2_จัดผังสายล่าง_14ธค/จัดผัง.py

ทำไมเดิมชิด: ตัวจัดวันที่ 4 ธ.ค. (work/v2/ติดตั้ง/จัดระเบียบ.py) นับความสูงกล่องแค่หัวกับพอร์ต (model.ts boxHeight)
แต่บนจอกล่องยังมีแถบ Agent กับแถบสถานะอีกราว 60 จุด และเกตพักงานมีแถบของที่คาอยู่ · ที่นี่บวกส่วนนั้นเข้าไปแล้ว (สูง())

  python จัดผัง.py              ดูอย่างเดียว + ตรวจว่าไม่มีชิ้นไหนทับ/ชิดกัน + เขียนภาพ ภาพผัง.svg
  python จัดผัง.py --go         ใส่ของจริง (สำรองตำแหน่งเดิมไว้ใน ตำแหน่งเดิม.json ก่อน)
  python จัดผัง.py --back --go  คืนตำแหน่งเดิม"""
import json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; F = "เฝ้า 3 เจาะข้อมูล"; SAVE = H / "ตำแหน่งเดิม.json"; CID = "claude-tidy"
REAL = "http://127.0.0.1:8790"

# ขนาดบนจอ (editor/src/model.ts + BoxNode.tsx + GateNode.tsx + styles.css)
BOX_W, GATE_W = 231, 165
AGENT_ROW, LIVE_ROW, STOCK_ROW = 36, 25, 32      # แถบ Agent · แถบสถานะใต้กล่อง · แถบของที่คาอยู่ (เกตพักงาน/แบ็กอัป)
def สูง(n):
    rows = max(len(n.get("inputs") or []), len(n.get("outputs") or []), 1)
    if n["kind"] == "box":
        return 46 + (26 if n.get("notes") else 0) + 20 + rows * 24 + 10 + AGENT_ROW + LIVE_ROW + 2
    t = (n.get("gate") or {}).get("type")
    return 52 + rows * 24 + 6 + (30 if t in ("store", "valve") else 0) + (STOCK_ROW if t in ("store", "backup") else 0)
กว้าง = lambda n: BOX_W if n["kind"] == "box" else GATE_W

PAD, TOP, BOTTOM = 290, 150, 90      # ขอบซ้ายขวาในกรุ๊ป (มีชื่อพอร์ตกรุ๊ป) · แถวแรกในกรุ๊ป · ขอบล่าง
HG, VG, GG = 170, 70, 300            # ช่องไฟ ซ้าย-ขวา · บน-ล่าง · ระหว่างกรุ๊ป
GY = 3596                            # แถวกรุ๊ปสายล่าง (เดิม)


def plan(N):
    """คืน {id: {x, y[, w, h]}} · ในกรุ๊ปนับจากมุมกรุ๊ป"""
    P = {}
    put = lambda i, x, y: P.__setitem__(i, {"x": round(x), "y": round(y)})
    cx = lambda c0, w_col, n: c0 + (w_col - กว้าง(N[n])) / 2  # กลางคอลัมน์

    # 3 ลำต้น: ⑂แยกหมวด | นักค้น 11 หมวด (คอลัมน์เดียว เรียงตามเลข) | 3.20 คนยกคำ → 3.21 คนเขียนลำต้น · ที่จอดอยู่ใต้สองกล่องนั้น
    digs = sorted([i for i in N if i.startswith("b_v2w3_dig_")], key=lambda i: int(N[i]["label"].split()[0].split(".")[1]))
    dh = สูง(N[digs[0]]); step = dh + VG
    colh = step * (len(digs) - 1) + dh
    c0 = PAD; c1 = c0 + GATE_W + 220; c2 = c1 + BOX_W + 220; c3 = c2 + BOX_W + HG
    put("t_v2w3_cat", c0, TOP + (colh - สูง(N["t_v2w3_cat"])) / 2)
    for k, i in enumerate(digs):
        put(i, c1, TOP + k * step)
    mid = TOP + (colh - dh) / 2 - 120
    put("b_v2w3_quote", c2, mid); put("b_v2w3_write", c3, mid)
    low = TOP + colh - สูง(N["t_v2w3_hold3"])                                   # ที่จอดชิดล่าง: ท่อไปที่จอดไม่ปนกับท่อทางหลัก
    put("t_v2w3_unconf", cx(c2, BOX_W, "t_v2w3_unconf"), low); put("t_v2w3_hold3", cx(c3, BOX_W, "t_v2w3_hold3"), low)
    tw, th = c3 + BOX_W + PAD, TOP + colh + BOTTOM

    # 4 แก่นข่าว: 4.1 → 4.2 → 4.3 · พักงานใต้กล่องกลาง
    xs = [PAD + k * (BOX_W + HG) for k in range(3)]
    for x, i in zip(xs, ("b_v2w3_41", "b_v2w3_42", "b_v2w3_43")):
        put(i, x, TOP)
    bh = สูง(N["b_v2w3_41"])
    put("t_v2w3_hold4", cx(xs[1], BOX_W, "t_v2w3_hold4"), TOP + bh + VG + 40)
    cw, ch = xs[2] + BOX_W + PAD, TOP + bh + VG + 40 + สูง(N["t_v2w3_hold4"]) + BOTTOM

    # 5 กิ่ง: ทางหลักแถวบน (⑂ สองตัว และ 5.6) · งานที่แวะทำลงแถวล่าง แล้วกลับขึ้นมา · ทาง "ข้าม" วิ่งตรงบนแถวบนที่ว่าง
    #   5.1 → 5.2 → ⑂ค้นเอกสาร ─────────→ ⑂วัดราคา ─────────────────→ 5.6
    #                    └→ 5.3 ┘                └→ 5.4 → 5.5 ┘
    cols = [("b_v2w3_51", 0), ("b_v2w3_52", 0), ("t_v2w3_docway", 0), ("b_v2w3_53", 1), ("t_v2w3_priceway", 0),
            ("b_v2w3_54", 1), ("b_v2w3_55", 1), ("b_v2w3_56", 0)]
    row = {0: TOP, 1: TOP + bh + VG + 60}
    x, colx = PAD, {}
    for i, r in cols:
        colx[i] = x; put(i, x, row[r]); x += กว้าง(N[i]) + HG
    put("t_u4c5zcy30", cx(colx["b_v2w3_56"], BOX_W, "t_u4c5zcy30"), row[1])          # แบ็กอัปของ 5.6 อยู่ใต้ 5.6
    park5 = row[1] + bh + VG + 40
    put("t_v2w3_hold5", cx(colx["t_v2w3_priceway"], GATE_W, "t_v2w3_hold5"), park5)
    bw, bh5 = x - HG + PAD, park5 + สูง(N["t_v2w3_hold5"]) + BOTTOM

    # 6 ตรวจ: 6.1 → 6.2 · พักงานใต้ 6.2
    put("b_v2w3_61", PAD, TOP); put("b_v2w3_62", PAD + BOX_W + HG, TOP)
    put("t_v2w3_hold6", cx(PAD + BOX_W + HG, BOX_W, "t_v2w3_hold6"), TOP + bh + VG + 40)
    kw, kh = PAD + 2 * BOX_W + HG + PAD, TOP + bh + VG + 40 + สูง(N["t_v2w3_hold6"]) + BOTTOM

    # กรุ๊ปเรียงซ้ายไปขวาแถวเดียว ชิดบน (พอร์ตกรุ๊ปอยู่บน ท่อระหว่างกรุ๊ปจึงตรง) · ประตูรับอยู่ซ้าย ประตูส่งอยู่ขวา
    gx = N["g_v2w3_trunk"]["x"]
    for g, w, h in (("g_v2w3_trunk", tw, th), ("g_v2w3_core", cw, ch), ("g_v2w3_branch", bw, bh5), ("g_v2w3_check", kw, kh)):
        P[g] = {"x": round(gx), "y": GY, "w": round(w), "h": round(h)}; gx += w + GG
    gy = GY + 32                     # ขาออกของประตู ตรงกับพอร์ตเข้ากรุ๊ป
    tx = N["g_v2w3_trunk"]["x"] - GG - GATE_W
    put("t_v2_in_w3", tx, gy); put("t_pb9rhi56k", tx, gy + สูง(N["t_v2_in_w3"]) + VG + 40)   # แบ็กอัปของประตูรับ อยู่ใต้มัน
    put("t_v2_send_w3", gx - GG + 260, gy)
    return P


def check(N, P):
    """ไม่มีชิ้นไหนทับหรือชิดกันเกิน 40 จุด (ในกรุ๊ปเดียวกัน) · ของในกรุ๊ปอยู่ในกรอบกรุ๊ป"""
    bad, items = [], {}
    for i, p in P.items():
        n = N[i]
        if n["kind"] == "group":
            continue
        items.setdefault(n.get("parent"), []).append((i, p["x"], p["y"], กว้าง(n), สูง(n)))
    for par, L in items.items():
        for a in range(len(L)):
            i, x, y, w, h = L[a]
            if par:
                g = P[par]
                if x < 200 or y < 120 or x + w > g["w"] - 200 or y + h > g["h"] - 40:
                    bad.append(f"{N[i]['label']} ล้นกรอบกรุ๊ป")
            for b in range(a + 1, len(L)):
                j, x2, y2, w2, h2 = L[b]
                if x < x2 + w2 + 40 and x2 < x + w + 40 and y < y2 + h2 + 40 and y2 < y + h + 40:
                    bad.append(f"{N[i]['label']} ชิด {N[j]['label']}")
    gs = sorted((p["x"], p["x"] + p["w"]) for i, p in P.items() if N[i]["kind"] == "group")
    bad += [f"กรุ๊ปชิดกัน {a} {b}" for a, b in zip(gs, gs[1:]) if b[0] - a[1] < 200]
    return bad


def svg(N, P, path):
    """ภาพคร่าวๆ ไว้ดูเอง (กรอบกรุ๊ป · กล่อง · ท่อตรง)"""
    ab = {}
    def at(i):
        if i in ab: return ab[i]
        n, p = N[i], P.get(i, N[i])
        par = n.get("parent")
        ox, oy = at(par)[:2] if par else (0, 0)
        w, h = (p["w"], p["h"]) if n["kind"] == "group" else (กว้าง(n), สูง(n))
        ab[i] = (ox + p["x"], oy + p["y"], w, h); return ab[i]
    ids = [i for i in P]
    for i in ids: at(i)
    X0 = min(v[0] for v in ab.values()) - 50; Y0 = min(v[1] for v in ab.values()) - 50
    X1 = max(v[0] + v[2] for v in ab.values()) + 50; Y1 = max(v[1] + v[3] for v in ab.values()) + 50
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0} {X1-X0} {Y1-Y0}" width="{(X1-X0)//7}" height="{(Y1-Y0)//7}" font-family="Leelawadee UI,sans-serif">',
         f'<rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" fill="#f6f5f0"/>']
    for i in ids:
        x, y, w, h = ab[i]; n = N[i]
        if n["kind"] == "group":
            s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#fff" stroke="#999" stroke-width="3"/><text x="{x+20}" y="{y+45}" font-size="34" font-weight="700">{n["label"]}</text>')
    for e in DOC["edges"]:
        a, b = e["from"]["node"], e["to"]["node"]
        if a in ab and b in ab:
            ax, ay, aw, ah = ab[a]; bx, by, bw, bh = ab[b]
            x1 = ax + aw if N[a]["kind"] != "group" or not (ax <= bx <= ax + aw) else ax
            x2 = bx if N[b]["kind"] != "group" or not (bx <= ax <= bx + bw) else bx + bw
            s.append(f'<line x1="{x1}" y1="{ay+60}" x2="{x2}" y2="{by+60}" stroke="#c86" stroke-width="2" opacity=".6"/>')
    for i in ids:
        x, y, w, h = ab[i]; n = N[i]
        if n["kind"] != "group":
            c = "#fffaf0" if n["kind"] == "gate" else "#fff"
            s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{c}" stroke="#555" stroke-width="2"/><text x="{x+10}" y="{y+30}" font-size="20">{n["label"][:22]}</text>')
    path.write_text("\n".join(s + ["</svg>"]), encoding="utf-8")


def call(api, m, p, b=None):
    r = urllib.request.Request(api + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
q = urllib.parse.quote(F)
sync = lambda ops=(), r=None: call(REAL, "POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
KEYS = ("x", "y", "w", "h")
bare = lambda n: {k: v for k, v in n.items() if k not in KEYS}


def main():
    global DOC
    r = sync(); DOC = doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
    NEW = plan(cur)
    if set(NEW) - set(cur): sys.exit(f"ไม่จัด: ไม่พบ {set(NEW) - set(cur)}")
    extra = [n["label"] for n in doc["nodes"] if (n.get("parent") or "").startswith("g_v2w3") and n["id"] not in NEW]
    if extra: sys.exit(f"ไม่จัด: มีของในกรุ๊ปที่ยังไม่มีที่วาง {extra}")
    bad = check(cur, NEW)
    print("ตรวจทับ/ชิด:", bad or "ไม่มี")
    svg(cur, NEW, H / "ภาพผัง.svg")
    back = "--back" in sys.argv
    sets = json.loads(SAVE.read_text(encoding="utf-8")) if back else NEW
    for i, s in sets.items(): print(cur[i]["label"], {k: cur[i].get(k) for k in s}, "→", s)
    if "--go" not in sys.argv: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
    if bad and not back: sys.exit("ไม่ใส่: ยังมีชิ้นที่ทับ/ชิดกัน")
    if [k for k in r["locks"] if any(i in json.dumps(k) for i in sets)]: sys.exit("ไม่จัด: มีคนเปิดกล่องของสายล่างอยู่")
    if not back:
        if SAVE.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
        SAVE.write_text(json.dumps({i: {k: cur[i][k] for k in s} for i, s in NEW.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    s = sync([{"k": "node", "id": i, "set": v} for i, v in sets.items()], r)
    call(REAL, "POST", f"/api/live/{q}/flush", {}); a = sync()["doc"]; an = {n["id"]: n for n in a["nodes"]}
    print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("ตำแหน่งตรง:", all(an[i].get(k) == v for i, x in sets.items() for k, v in x.items()),
          "· ท่อเหมือนเดิม:", a["edges"] == doc["edges"], "· การตั้งค่าทุกกล่องเหมือนเดิม:", [bare(n) for n in a["nodes"]] == [bare(n) for n in doc["nodes"]],
          "· ของอื่นไม่ขยับ:", all(an[i] == n for i, n in cur.items() if i not in sets))
    print("ตรวจผัง", call(REAL, "GET", f"/api/flows/{q}/check")["counts"])


main()
