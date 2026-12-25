"""จัดตำแหน่งของสาย v2 บนผังจริงให้เป็นระเบียบ (คุณTop 4 ธ.ค. 2569: "เส้นยุ่งเหยิงไปหมด แทบคับแคบอีก ไปจัดระเบียบก่อน")

ขยับเฉพาะของที่สาย v2 เพิ่ม (รหัสใน เฝ้าN/เพิ่ม.json) · ของทีมไม่ขยับ ท่อไม่เปลี่ยน งานไม่เปลี่ยน (แก้แค่ x y และขนาดกรุ๊ป)
วิธีจัด: ในแต่ละกรุ๊ป (และชั้นนอกสุดของสาย v2) เรียงเป็นคอลัมน์ซ้ายไปขวาตามทางที่งานไหล · กล่องพักงาน/แบ็กอัปไปอยู่ล่างสุดของคอลัมน์
ช่องไฟกว้าง · กรุ๊ปขยายให้พอดีของข้างใน · สาย v2 ทั้งสายวางเป็นแถบเดียวแยกจากของทีม (เหนือหรือใต้ของทีม ด้านเดิม)

  จัดระเบียบ.py            ดูอย่างเดียว: เขียนผังที่จัดแล้วไว้ใน จัดระเบียบ/เฝ้าN/ (ใช้ทำภาพผังได้)
  จัดระเบียบ.py --go 4     ใส่ตำแหน่งใหม่ลงผังจริงของเฝ้า 4 (ผ่านห้องแก้ผัง · สำรองตำแหน่งเดิมก่อน)
  จัดระเบียบ.py --คืน 4    คืนตำแหน่งเดิมจากไฟล์สำรอง
"""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8790"
HERE = Path(__file__).resolve().parent
OUT = HERE / "จัดระเบียบ"
F = {1: "เฝ้า 1 เฝ้าคู่แข่ง", 2: "เฝ้า 2 ตั้งประเด็น", 3: "เฝ้า 3 เจาะข้อมูล", 4: "เฝ้า 4 เขียน"}
CID = "claude-v2-tidy"

# ขนาดบนจอ (ตาม editor: BoxNode / GateNode / GroupNode เหมือนที่ ทำภาพผัง.py ใช้)
BOX_W, BOX_HEAD, ROW, PORT_HEAD, NOTE_ROW = 231, 46, 24, 20, 26
GATE_W, GATE_HEAD, GROUP_HEAD = 165, 52, 56
HGAP, VGAP = 170, 60            # ช่องไฟระหว่างคอลัมน์ / ระหว่างของในคอลัมน์
PAD_SIDE, PAD_BOTTOM = 290, 80  # ขอบซ้ายขวาของกรุ๊ป (มีชื่อพอร์ตของกรุ๊ปอยู่ด้านใน) · ขอบล่าง
BAND_GAP, TOP_HGAP = 600, 260   # ระยะห่างแถบ v2 จากของทีม · ช่องไฟคอลัมน์ชั้นนอกสุด


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def size(n, sizes):
    # ⚠ 15 ธ.ค. 2569: ความสูงนี้ต่ำไป · บนจอกล่องมีแถบ Agent + แถบสถานะอีกราว 63 จุด และเกตพักงานมีแถบของที่คาอีกราว 32
    #   นักค้น 11 กล่องของเฝ้า 3 จึงทับกัน · ใช้ สูง() ใน work/เฝ้า3_จัดผังสายล่าง_15ธค/จัดผัง.py แทน ถ้าจะจัดใหม่
    if n["id"] in sizes:
        return sizes[n["id"]]
    ins, outs = n.get("inputs") or [], n.get("outputs") or []
    rows = max(len(ins), len(outs), 1)
    if n["kind"] == "box":
        return BOX_W, BOX_HEAD + (NOTE_ROW if n.get("notes") else 0) + PORT_HEAD + rows * ROW + 10
    if n["kind"] == "gate":
        t = (n.get("gate") or {}).get("type")
        sw = 30 if t in ("valve", "store") else 0
        return GATE_W, GATE_HEAD + sw + rows * ROW + 6
    return n.get("w") or 420, n.get("h") or 260


def natural(s):
    """3.2 มาก่อน 3.10 (เรียงเลขแบบคน)"""
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def parked(n):
    """กล่องเก็บปลายทาง (พักงาน แบ็กอัป ตกรอบ) = ไปล่างสุดของคอลัมน์ ไม่ขวางทางหลัก"""
    lab = n.get("label") or ""
    return n["kind"] == "gate" and (n.get("gate") or {}).get("type") in ("store", "backup") and any(
        w in lab for w in ("พักงาน", "แบ็กอัป", "ตกรอบ", "Backup"))


def layout(children, edges, nodes, parent, sizes, hgap, centre=True):
    """เรียงลูกของ parent เป็นคอลัมน์ · คืน {id: (x, y)} นับจากมุมของพื้นที่วาง และขนาดรวม (w, h)"""
    ids = [c["id"] for c in children]
    idset = set(ids)

    def up(nid):  # ปลายท่อ → ลูกของ parent ที่ครอบมันอยู่ (หรือ None = นอก parent / พอร์ตของ parent เอง)
        while nid and nid not in idset:
            nid = (nodes.get(nid) or {}).get("parent")
            if nid == parent:
                return None
        return nid

    succ = {i: set() for i in ids}
    pred = {i: set() for i in ids}
    ext_in = {i: False for i in ids}
    for e in edges:
        a, b = up(e["from"]["node"]), up(e["to"]["node"])
        if b and not a:
            ext_in[b] = True
        if a and b and a != b:
            succ[a].add(b)
            pred[b].add(a)
    # อันดับ = ทางที่ยาวที่สุดจากต้นทาง (ตัดวงวนด้วยลำดับที่เจอ)
    rank, order, seen, stack = {}, [], set(), set()

    def visit(i):
        if i in seen:
            return
        if i in stack:
            return
        stack.add(i)
        for p in sorted(pred[i]):
            visit(p)
        stack.discard(i)
        seen.add(i)
        order.append(i)
    for i in sorted(ids, key=lambda i: (nodes[i].get("x") or 0, nodes[i].get("y") or 0)):
        visit(i)
    pos_in_order = {i: k for k, i in enumerate(order)}
    for i in order:
        ps = [p for p in pred[i] if pos_in_order[p] < pos_in_order[i]]
        rank[i] = max((rank[p] + 1 for p in ps), default=0)
    # ของที่รับจากนอกอย่างเดียว (วาล์วที่ต่อจากของทีม) ไปอยู่ชิดของที่มันส่งให้
    for i in ids:
        if not pred[i] and succ[i]:
            rank[i] = max(min(rank[s] for s in succ[i]) - 1, 0)
    # กล่องเก็บปลายทาง: คอลัมน์ของตัวที่ส่งมาให้ไกลที่สุด + 1 (ไม่ดันทางหลักออกไป)
    for i in ids:
        if parked(nodes[i]) and not succ[i]:
            rank[i] = max((rank[p] for p in pred[i]), default=0) + (1 if pred[i] else 0)
    ncol = max(rank.values(), default=0) + 1
    cols = [[i for i in ids if rank[i] == c] for c in range(ncol)]
    # เรียงในคอลัมน์ตามตำแหน่งของตัวที่ส่งมา (ลดเส้นตัดกัน) · กล่องเก็บปลายทางไว้ล่าง
    where = {}
    for c, col in enumerate(cols):
        def key(i):
            ps = [where[p] for p in pred[i] if p in where]
            return (parked(nodes[i]), sum(ps) / len(ps) if ps else (nodes[i].get("y") or 0) / 10000, natural(nodes[i].get("label") or ""))
        col.sort(key=key)
        for k, i in enumerate(col):
            where[i] = c * 1000 + k
    colw = [max((size(nodes[i], sizes)[0] for i in col), default=0) for col in cols]
    colh = [sum(size(nodes[i], sizes)[1] for i in col) + VGAP * max(len(col) - 1, 0) for col in cols]
    H = max(colh, default=0)
    out, x = {}, 0
    for c, col in enumerate(cols):
        main = [i for i in col if not parked(nodes[i])]
        mh = sum(size(nodes[i], sizes)[1] for i in main) + VGAP * max(len(main) - 1, 0)
        y = ((H - colh[c]) / 2 if centre else 0) if main else H - colh[c]
        for i in col:
            w, h = size(nodes[i], sizes)
            out[i] = (round(x + (colw[c] - w) / 2), round(y))
            y += h + VGAP
        x += colw[c] + (hgap if c < ncol - 1 else 0)
    return out, (x, H)


def tidy(doc, new):
    nodes = {n["id"]: n for n in doc["nodes"]}
    edges = doc["edges"]
    kids = {}
    for n in doc["nodes"]:
        kids.setdefault(n.get("parent"), []).append(n)
    sizes, place = {}, {}

    def do_group(gid):  # จากข้างในออกมา: กรุ๊ปลูกจัดก่อน แล้วขนาดของมันใช้จัดชั้นนี้
        for c in kids.get(gid, []):
            if c["kind"] == "group" and c["id"] in new:
                do_group(c["id"])
        ch = [c for c in kids.get(gid, []) if c["kind"] != "sticker"]
        g = nodes[gid]
        ports = max(len(g.get("inputs") or []), len(g.get("outputs") or []), 1)
        top = GROUP_HEAD + PORT_HEAD + ports * ROW + 50
        pos, (w, h) = layout(ch, edges, nodes, gid, sizes, HGAP)
        for i, (x, y) in pos.items():
            place[i] = (x + PAD_SIDE, y + top)
        sizes[gid] = (max(w + 2 * PAD_SIDE, 700), max(h + top + PAD_BOTTOM, 360))

    tops = [n for n in kids.get(None, []) if n["id"] in new]
    for n in tops:
        if n["kind"] == "group":
            do_group(n["id"])

    def top_of(nid):  # ปลายท่อ → ของชั้นนอกสุดที่ครอบมัน
        while nid and (nodes.get(nid) or {}).get("parent"):
            nid = nodes[nid]["parent"]
        return nid
    srcs = {}
    for e in edges:
        a, b = top_of(e["from"]["node"]), top_of(e["to"]["node"])
        if b in new and a != b:
            srcs.setdefault(b, set()).add(a)
    # สะพาน = วาล์วชั้นนอกที่รับจากของทีมอย่างเดียว (เช่น ⊘ ส่ง QC ของแต่ละสายทีม): วางเป็นแถวชิดของทีม ใต้/เหนือตัวที่ส่งมา
    # ท่อจากของทีมจะสั้น และไม่พาดผ่านกรุ๊ป v2
    bridges = [n for n in tops if n["kind"] != "group" and srcs.get(n["id"]) and not (srcs[n["id"]] & new)]
    tops = [n for n in tops if n not in bridges]
    pos, (W, H) = layout(tops, edges, nodes, None, sizes, TOP_HGAP, centre=False)
    # แถบของสาย v2: ด้านเดิม (เหนือหรือใต้ของทีม) ชิดซ้ายเท่าของทีม
    team = [n for n in kids.get(None, []) if n["id"] not in new and n["kind"] != "sticker"]
    tx0 = min(n.get("x") or 0 for n in team)
    ty0 = min(n.get("y") or 0 for n in team)
    ty1 = max((n.get("y") or 0) + size(n, {})[1] for n in team)
    cy = sum(n.get("y") or 0 for n in tops) / max(len(tops), 1)
    above = cy < (ty0 + ty1) / 2
    y0 = ty0 - BAND_GAP - H if above else ty1 + BAND_GAP
    for i, (x, y) in pos.items():
        place[i] = (x + tx0, y + y0)
    # แถวสะพาน: กลางช่องระหว่างของทีมกับแถบ v2 · x ตามตัวที่ส่งมา (ชิดขวาของมัน) ไม่ซ้อนกัน
    tops_team = {n["id"]: n for n in team}
    want = []
    for n in bridges:
        xs = [(tops_team[s].get("x") or 0) + size(tops_team[s], {})[0] for s in srcs[n["id"]] if s in tops_team]
        want.append((min(xs) if xs else tx0, n))
    want.sort(key=lambda p: (p[0], natural(p[1].get("label") or "")))
    sy = (ty0 - BAND_GAP / 2 - GATE_HEAD - 60) if above else (ty1 + BAND_GAP / 2 - 60)
    last = -10 ** 9
    for x, n in want:
        x = max(x - GATE_W / 2, last + GATE_W + 50)
        place[n["id"]] = (round(x), round(sy))
        last = x
    sets = {}
    for i, (x, y) in place.items():
        if i in new:
            s = {"x": x, "y": y}
            if nodes[i]["kind"] == "group":
                s["w"], s["h"] = sizes[i]
            sets[i] = s
    return sets, {"แถบ": "เหนือของทีม" if above else "ใต้ของทีม", "x": tx0, "y": y0, "กว้าง": W, "สูง": H}


def live(k):
    return call("POST", f"/api/live/{urllib.parse.quote(F[k])}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def main():
    args = sys.argv[1:]
    which = [int(a) for a in args if a.isdigit()] or [1, 2, 3, 4]
    go, back = "--go" in args, "--คืน" in args
    for k in which:
        add = json.loads((HERE / f"เฝ้า{k}" / "เพิ่ม.json").read_text(encoding="utf-8"))
        new = set(add["nodes"])
        r = live(k)
        doc = r["doc"]
        cur = {n["id"]: n for n in doc["nodes"]}
        d = OUT / f"เฝ้า{k}"
        d.mkdir(parents=True, exist_ok=True)
        if back:
            old = json.loads((d / "ตำแหน่งเดิม.json").read_text(encoding="utf-8"))
            ops = [{"k": "node", "id": i, "set": s} for i, s in old.items() if i in cur]
            s = call("POST", f"/api/live/{urllib.parse.quote(F[k])}/sync",
                     {"cid": CID, "epoch": r["epoch"], "since": r["rev"], "selected": [], "want": [], "ops": ops})
            print(F[k], "คืนตำแหน่งเดิม", len(ops), "ชิ้น · ห้องไม่รับ:", s.get("fix") or "ไม่มี")
            call("POST", f"/api/live/{urllib.parse.quote(F[k])}/flush", {})
            continue
        missing = sorted(new - set(cur))
        if missing:
            sys.exit(f"{F[k]}: ของ v2 หายจากผัง {missing[:5]} · ไม่จัด")
        sets, band = tidy(doc, new)
        after = json.loads(json.dumps(doc))
        for n in after["nodes"]:
            if n["id"] in sets:
                n.update(sets[n["id"]])
        (d / "ผังหลัง.json").write_text(json.dumps(after, ensure_ascii=False, indent=1), encoding="utf-8")
        (d / "เพิ่ม.json").write_text(json.dumps(add, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{F[k]}: จัด {len(sets)} ชิ้น · แถบ v2 {band['แถบ']} ที่ x {band['x']} y {round(band['y'])} กว้าง {round(band['กว้าง'])} สูง {round(band['สูง'])}")
        if not go:
            continue
        locks = [lk for lk in r.get("locks") or [] if lk.get("key") in sets]
        if locks:
            sys.exit(f"{F[k]}: มีคนเปิดกล่องของ v2 อยู่ {locks} · ไม่จัด")
        old = {i: {k2: cur[i].get(k2) for k2 in ("x", "y", "w", "h") if k2 in sets[i]} for i in sets}
        (d / "ตำแหน่งเดิม.json").write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
        ops = [{"k": "node", "id": i, "set": s} for i, s in sets.items()]
        s = call("POST", f"/api/live/{urllib.parse.quote(F[k])}/sync",
                 {"cid": CID, "epoch": r["epoch"], "since": r["rev"], "selected": [], "want": [], "ops": ops})
        print("   ห้องไม่รับ:", s.get("fix") or "ไม่มี")
        print("   flush", call("POST", f"/api/live/{urllib.parse.quote(F[k])}/flush", {}))
        back_doc = live(k)["doc"]
        bn = {n["id"]: n for n in back_doc["nodes"]}
        bad = [i for i, s2 in sets.items() if any(bn[i].get(k2) != v for k2, v in s2.items())]
        team_moved = [i for i in cur if i not in new and i in bn and
                      (cur[i].get("x"), cur[i].get("y"), cur[i].get("w"), cur[i].get("h")) !=
                      (bn[i].get("x"), bn[i].get("y"), bn[i].get("w"), bn[i].get("h"))]
        print("   ไม่ตรงที่จัด:", bad or "ไม่มี", "· ของทีมที่ขยับ:", team_moved or "ไม่มี")


if __name__ == "__main__":
    main()
