"""วางกรุ๊ปเช็กข่าวซ้ำ (คุณTop 18 ธ.ค. 2569 เลือก "ใส่ถังความจำ 🛢 จำหัวข้อข่าวกิ่งที่ส่งไปเขียนแล้ว แบบเดียวกับเฝ้า 1" · "ทำแผน3"
· "นายกำลังทำงานแบบ วัวหายล้อมคอก … ถ้าซ้ำก็ไม่ต้องเสียโทเคนไปแตกกิ่ง" → "ทำเลย")
สองที่ ใช้กล่องชุดเดียวกัน (กล่อง/):
  เฝ้า3  ทางเข้าเฝ้า 3 ก่อนเจาะลำต้น: รับ · ใบงาน v2 → เช็กข่าวซ้ำก่อนเจาะ → 3 · ลำต้น  (ด่านหลัก: ข่าวซ้ำไม่เสีย token เฝ้า 3 เลย)
  เฝ้า4  ก่อนเขียน: แตกข่าว → เช็กข่าวซ้ำก่อนเขียน → 0 · วางโครงข่าว  (ตาข่ายชั้นสุดท้าย: กิ่งที่ซ้ำกันข้ามต้นไม้)
  ติดป้ายหัวข้อข่าว (โปรแกรม) → 🛢 จำหัวข้อข่าว (ตรงกัน = ซ้ำ · แนบข่าวเก่าใกล้เคียง 10) → เทียบข่าวซ้ำ (AI คำถามปิด)
  → ไม่ซ้ำ: ไปต่อ · ซ้ำ: 📥 ข่าวซ้ำ (เก็บไว้) · งานพัง: 📥 พักงาน
  python ติดตั้ง.py เฝ้า3|เฝ้า4 Dev|v2            ดูอย่างเดียว (ลองผังใหม่บนสำเนา)
  python ติดตั้ง.py เฝ้า3|เฝ้า4 Dev|v2 --go       สำรองผัง → สร้าง Agent → วางกรุ๊ป → ต่อท่อใหม่ → ตรวจผัง
  python ติดตั้ง.py เฝ้า3|เฝ้า4 Dev|v2 --คืน --go ลบกรุ๊ป + Agent ต่อท่อเดิมกลับ ย้ายกล่องที่ขยับกลับที่เดิม (ความจำในถังไม่ลบ)
ไม่หยุดรอบของใคร: รอบที่วิ่งอยู่ใช้ผังเดิมจนเปิดรอบใหม่"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
TARGETS = {
    "เฝ้า4": {"flow": "เฝ้า 4 เขียน {side}", "bucket": "หัวข้อข่าวที่ส่งไปเขียน", "p": "w4dup", "at": (-2854, 1440), "move": {},
              "from": ("g_7ccnx29dn", "p_pta86a9dn"), "to": ("g_w4plan", "p_g0in"), "old_edge": "e_qdb9c3fcf",
              "group": "เช็กข่าวซ้ำก่อนเขียน", "dup": "📥 ข่าวซ้ำ · ไม่ส่งไปเขียน", "mem": "🛢 จำหัวข้อข่าวที่ส่งไปเขียน",
              "detail": "ข่าวทุกข่าวที่แตกข่าวส่งออกมา (ลำต้นและกิ่ง) เช็กกับถังความจำก่อนเขียน: ข่าวที่ส่งไปเขียนแล้วใน 7 วัน "
                        "หัวข้อตรงกัน = ซ้ำ · หัวข้อคล้ายกัน AI ดูว่าเรื่องเดียวกันไหม · ข่าวซ้ำเก็บไว้ใน 📥 ไม่ทิ้ง (คุณTop 18 ธ.ค. 2569)"},
    "เฝ้า3": {"flow": "เฝ้า 3 เจาะข้อมูล {side}", "bucket": "หัวข้อข่าวที่เข้าเจาะ", "p": "w3dup", "at": (-2850, 3596),
              "move": {"t_v2_in_w3": {"x": -3200}},  # ช่องรับขยับไปซ้าย ให้กรุ๊ปใหม่อยู่ระหว่างช่องรับกับกรุ๊ปลำต้น
              "from": ("t_v2_in_w3", "out"), "to": ("g_v2w3_trunk", "p_v2w3_g3_in"), "old_edge": "e_v2w3_034",
              "group": "เช็กข่าวซ้ำก่อนเจาะ", "dup": "📥 ข่าวซ้ำ · ไม่เจาะ", "mem": "🛢 จำหัวข้อข่าวที่เข้าเจาะ",
              "detail": "ทุกข่าวที่เข้าเฝ้า 3 เช็กคำถามลำต้นกับถังความจำก่อนเจาะ: ข่าวที่เข้าเจาะแล้วใน 7 วัน หัวข้อตรงกัน = ซ้ำ · "
                        "หัวข้อคล้ายกัน AI ดูว่าเรื่องเดียวกันไหม · ซ้ำ = ไม่เจาะลำต้น ไม่แตกกิ่ง (ไม่เสีย token) · ข่าวซ้ำเก็บไว้ใน 📥 "
                        "(คุณTop 18 ธ.ค. 2569: \"ถ้าซ้ำก็ไม่ต้องเสียโทเคนไปแตกกิ่ง\")"},
}
TARGET, SIDE = (sys.argv[1] if len(sys.argv) > 1 else ""), (sys.argv[2] if len(sys.argv) > 2 else "")
if TARGET not in TARGETS or SIDE not in ("Dev", "v2"):
    sys.exit("บอกที่วางและโรงงาน: เฝ้า3|เฝ้า4 Dev|v2")
T = TARGETS[TARGET]
F = T["flow"].format(side=SIDE)
BUCKET = ("DEV · v2 · " if SIDE == "Dev" else "โรงงาน v2 · v2 · ") + T["bucket"]
API, CID, QF = "http://127.0.0.1:8790", "claude-dup-check", urllib.parse.quote(F, safe="")
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
REC = H / f"สร้างแล้ว_{TARGET}_{SIDE}.json"
(SRC, SRC_OUT), (DST, DST_IN), OLD_EDGE = T["from"], T["to"], T["old_edge"]
P = T["p"]
G, AT = f"g_{P}", T["at"]
LBL, MEM, AI, DUP, PARK = f"b_{P}_label", f"t_{P}_mem", f"b_{P}_ai", f"t_{P}_dup", f"t_{P}_park"
LBL_PY = H / "กล่อง/ติดป้ายหัวข้อ/ติดป้ายหัวข้อข่าว.py"
AI_DIR = H / "กล่อง/เทียบข่าวซ้ำ"


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def blob(path: Path) -> dict:
    b = path.read_bytes().replace(b"\r\n", b"\n")
    s = hashlib.sha256(b).hexdigest()
    call("PUT", f"/api/blobs/{s}", raw=b)
    return {"name": path.name, "sha256": s, "size": len(b)}


def defs() -> dict:
    return {LBL: {"type": "python", "scripts": [blob(LBL_PY)], "main": LBL_PY.name, "packages": []},
            AI: {"type": "agent", "provider": "codex", "agents_md": (AI_DIR / "AGENTS.md").read_text(encoding="utf-8").replace("\r\n", "\n"),
                 "extras": [], "answer": "form", "internet": False,
                 "form": {"schema": blob(AI_DIR / "เทียบข่าวซ้ำ.schema.json"), "rules": blob(AI_DIR / "เทียบข่าวซ้ำ.rules.py")}}}


def plan(agents: dict, d: dict):
    port = lambda i, n, **k: {"id": i, "name": n, **k}  # noqa: E731
    nodes = [
        {"id": G, "kind": "group", "parent": None, "label": T["group"], "x": AT[0], "y": AT[1], "w": 1060, "h": 420, "collapsed": False,
         "detail": T["detail"],
         "inputs": [port(f"p_{P}_in", "รับ")], "outputs": [port(f"p_{P}_out", "ข่าว")]},
        {"id": LBL, "kind": "box", "parent": G, "label": "ติดป้ายหัวข้อข่าว", "x": 40, "y": 110,
         "detail": "อ่านคำถามของข่าว (กิ่ง: เรื่อง-<id>.md · ลำต้น: ใบงาน คำถามหลัก) เขียน _หัวข้อข่าว-<id>.json ให้เกต 🛢 · python ไม่ใช้ AI",
         "inputs": [port(f"p_{P}_lbl_in", "ข่าว", required=True)], "outputs": [port(f"p_{P}_lbl_out", "ข่าว"), port(f"p_{P}_lbl_park", "พักงาน")],
         "trigger": "each", "concurrency": None, "requires": [], "on_fail": f"p_{P}_lbl_park", "executor": {**d[LBL], "agent": agents[LBL]}},
        {"id": MEM, "kind": "gate", "parent": G, "label": T["mem"], "x": 330, "y": 118,
         "inputs": [port("in", "เข้า")], "outputs": [port("new", "ใหม่"), port("dup", "ซ้ำ")],
         "gate": {"type": "memory", "bucket": BUCKET, "keys": [{"from": "value", "field": "หัวข้อข่าว", "match": "exact"}],
                  "within_days": 7, "record": True, "near": 10}},
        {"id": AI, "kind": "box", "parent": G, "label": "เทียบข่าวซ้ำ", "x": 590, "y": 100,
         "detail": "AI ดูข่าวเก่าที่หัวข้อคล้ายที่สุด (มากสุด 10) ทีละข่าว ว่าเรื่องเดียว เหตุการณ์เดียว ถามสิ่งเดียวกันไหม · โปรแกรมตัดสิน · "
                   "ไม่มีข่าวเก่าใกล้เคียง = ผ่านเลย ไม่ถาม AI",
         "inputs": [port(f"p_{P}_ai_in", "ข่าว", required=True)],
         "outputs": [port(f"p_{P}_ai_new", "ไม่ซ้ำ"), port(f"p_{P}_ai_dup", "ซ้ำ"), port(f"p_{P}_ai_park", "พักงาน")],
         "trigger": "each", "concurrency": None, "requires": [], "on_fail": f"p_{P}_ai_park", "executor": {**d[AI], "agent": agents[AI]}},
        {"id": DUP, "kind": "gate", "parent": G, "label": T["dup"], "x": 830, "y": 80,
         "inputs": [port("in", "เข้า")], "outputs": [port("out", "ออก")], "gate": {"type": "store", "color": "#3d3b36"}},
        {"id": PARK, "kind": "gate", "parent": G, "label": "📥 พักงาน · เช็กข่าวซ้ำ", "x": 830, "y": 280,
         "inputs": [port("in", "เข้า")], "outputs": [port("out", "ออก")], "gate": {"type": "store", "color": "#3d3b36"}},
    ]
    e = lambda i, a, ap, b, bp: {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
    edges = [e(f"e_{P}_in", SRC, SRC_OUT, G, f"p_{P}_in"), e(f"e_{P}_g_lbl", G, f"p_{P}_in", LBL, f"p_{P}_lbl_in"),
             e(f"e_{P}_lbl_mem", LBL, f"p_{P}_lbl_out", MEM, "in"), e(f"e_{P}_lbl_park", LBL, f"p_{P}_lbl_park", PARK, "in"),
             e(f"e_{P}_mem_ai", MEM, "new", AI, f"p_{P}_ai_in"), e(f"e_{P}_mem_dup", MEM, "dup", DUP, "in"),
             e(f"e_{P}_ai_out", AI, f"p_{P}_ai_new", G, f"p_{P}_out"), e(f"e_{P}_ai_dup", AI, f"p_{P}_ai_dup", DUP, "in"),
             e(f"e_{P}_ai_park", AI, f"p_{P}_ai_park", PARK, "in"), e(f"e_{P}_out", G, f"p_{P}_out", DST, DST_IN)]
    return nodes, edges


body = lambda x: {k: v for k, v in x.items() if k != "id"}  # noqa: E731


def issues(d):
    return {(i["level"], i["code"], i["message"]) for i in call("POST", "/api/compile", d).get("issues", [])}


def main():
    r0 = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
    doc = r0["doc"]
    by, E = {n["id"]: n for n in doc["nodes"]}, {x["id"]: x for x in doc["edges"]}
    print(f"{F} · รอบที่วิ่งอยู่ {len(call('GET', f'/api/flows/{QF}/going')['runs'])} (ไม่หยุด)")
    if BACK:
        rec = json.loads(REC.read_text(encoding="utf-8"))
        old = rec["old_edge"]
        ops = [{"k": "edge", "id": k, "v": None} for k in rec["edges"] if k in E] + \
              [{"k": "node", "id": k, "del": True} for k in sorted([k for k in rec["nodes"] if k in by], key=lambda k: k == G)] + \
              [{"k": "edge", "id": old["id"], "v": body(old)}] + \
              [{"k": "node", "id": k, "set": v} for k, v in (rec.get("moved") or {}).items() if k in by]
        if not GO:
            return print("ดูอย่างเดียว: จะลบ", len(rec["nodes"]), "ชิ้น", len(rec["edges"]), "ท่อ และต่อท่อเดิมกลับ")
        s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
        call("POST", f"/api/live/{QF}/flush", {})
        print("ห้องไม่รับ:", s.get("fix") or "ไม่มี", "· ลบ Agent:", call("POST", f"/api/flows/{QF}/agents/delete", {"ids": [a["id"] for a in rec["agents"].values()]}))
        REC.rename(H / f"สร้างแล้ว_{TARGET}_{SIDE}_คืนแล้ว_{datetime.now():%Y%m%d-%H%M}.json")
        return print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
    if REC.exists():
        sys.exit(f"มี {REC.name} แล้ว (วางไปแล้ว) · จะวางใหม่ให้ --คืน --go ก่อน")
    old = E.get(OLD_EDGE)
    if not old or (old["from"], old["to"]) != ({"node": SRC, "port": SRC_OUT}, {"node": DST, "port": DST_IN}):
        sys.exit(f"ไม่วาง: ท่อ {by[SRC]['label']} → {by[DST]['label']} ไม่ใช่แบบที่คาด (มีคนแก้ผัง) · ดูก่อน")
    moved = {k: {**by[k], **v} for k, v in T["move"].items()}
    d = defs()
    fake = {k: {"id": f"ag_{'0' * 14}{i:02d}", "name": "ลอง", "rev": "0" * 64} for i, k in enumerate((LBL, AI))}
    nodes, edges = plan(fake, d)
    base = {k: v for k, v in call("GET", f"/api/flows/{QF}").items() if k not in ("nodes", "edges")}
    new = issues({**base, "nodes": [moved.get(n["id"], n) for n in doc["nodes"]] + nodes, "edges": [x for x in doc["edges"] if x["id"] != OLD_EDGE] + edges})
    fresh = new - issues({**base, "nodes": doc["nodes"], "edges": doc["edges"]})
    g = nodes[0]
    over = [n["label"] for n in (moved.get(x["id"], x) for x in doc["nodes"]) if n.get("parent") is None and n["x"] < g["x"] + g["w"] + 30 and g["x"] < n["x"] + (n.get("w") or 260) + 30
            and n["y"] < g["y"] + g["h"] + 30 and g["y"] < n["y"] + (n.get("h") or 120) + 30]
    from pymongo import MongoClient
    have_bucket = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true").anvil.memory_buckets.find_one({"_id": BUCKET})
    checks = {"รหัสใหม่ไม่ซ้ำ": not ({x["id"] for x in nodes + edges} & (set(by) | set(E))), "ที่วางว่าง": not over,
              "ถังความจำยังไม่มีใครใช้": have_bucket is None, "ผังใหม่ไม่มี error หรือ warning ใหม่": not [i for i in fresh if i[0] != "info"]}
    for k, v in checks.items():
        print("  ✓" if v else "  ✗", k)
    print("ข้อใหม่:", sorted(fresh) or "ไม่มี", "· ทับ:", over or "ไม่มี")
    if not GO:
        return print("ดูอย่างเดียว · ใส่ --go เพื่อวาง")
    if not all(checks.values()):
        sys.exit("ไม่วาง: เช็กไม่ผ่านข้างบน")
    (H / f"สำรอง_ผัง{TARGET}_{SIDE}_ก่อนวาง_{datetime.now():%Y%m%d-%H%M}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    rec = {"nodes": [n["id"] for n in nodes], "edges": [x["id"] for x in edges], "old_edge": old, "agents": {},
           "moved": {k: {f: by[k][f] for f in v} for k, v in T["move"].items()}}
    for k, name in ((LBL, "ติดป้ายหัวข้อข่าว"), (AI, "เทียบข่าวซ้ำ")):
        a = call("POST", f"/api/flows/{QF}/agents", {"name": name, "category": T["group"], "def": d[k]})
        a = a.get("agent", a)
        rec["agents"][k] = {"id": a["id"], "name": a["name"], "rev": a["rev"]}
        REC.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    nodes, edges = plan(rec["agents"], d)
    r0 = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
    order = sorted(nodes, key=lambda n: n["kind"] != "group")
    ops = [{"k": "edge", "id": OLD_EDGE, "v": None}] + [{"k": "node", "id": k, "set": v} for k, v in T["move"].items()] + [{"k": "node", "id": n["id"], "set": body(n), "new": True} for n in order] + \
          [{"k": "edge", "id": x["id"], "v": body(x)} for x in edges]
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    call("POST", f"/api/live/{QF}/flush", {})
    now = call("GET", f"/api/flows/{QF}")
    N, EE = {n["id"]: n for n in now["nodes"]}, {x["id"]: x for x in now["edges"]}
    print("ห้องไม่รับ:", s.get("fix") or "ไม่มี", "· ไม่ตรงที่ตั้งใจ:", [x["id"] for x in nodes if N.get(x["id"]) != x] + [x["id"] for x in edges if EE.get(x["id"]) != x] or "ไม่มี",
          "· ท่อเดิมออกแล้ว:", OLD_EDGE not in EE)
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])


if __name__ == "__main__":
    main()
