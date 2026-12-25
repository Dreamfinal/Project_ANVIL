"""เฝ้า 1 · ติดตั้งกรุ๊ป "4 · คัดข่าว v2" (ชุด A · 4 ธ.ค. 2569 · เตรียมไว้ให้ Claude หลักตรวจแล้วติดตั้งเอง)

แบบ "เพิ่มอย่างเดียว" (ไม่ลบ ไม่แก้ท่อหรือกล่องของทีม):
  กรุ๊ป 1 (1.4 ทำใบข่าว ryt9) ─┬─ e_cab256a (ของทีม เดิม ไม่แตะ) ──→ 🗂 ตู้ของทีม → ส่งไป เฝ้า 2 · ข้อเสนอข่าว
                               └─ e_v2w1_fan (ใหม่) → กรุ๊ป 4 · คัดข่าว v2:
                                    ⊘ ไปสาย v2 (ปิด) → 4.1 บก.คัดข่าว ─ ผ่าน → 4.2 🗂 ตู้เอกสาร v2 (ช่องออกปิด) → ส่งไป เฝ้า 2 · ข่าวคัดแล้ว v2
                                                                     ├ ตกรอบ → 4.3 ข่าวตกรอบ
                                                                     └ พักงาน (งานพัง) → 4.4 พักงาน
  ชุด A เดิมเสนอให้ลบท่อ e_cab256a แล้วอ้อมผ่านวาล์วสายทีมในกรุ๊ป 4 · ที่นี่ใช้ท่อแยกสองทางจากช่องเดิมแทน
  (ผลเหมือนกันตอนวาล์วสายทีมเปิด และสายทีมไม่ต้องพึ่งของใหม่เลย) เหตุผลอยู่ใน รายการเปลี่ยน.md

ใช้:
  python ติดตั้ง.py --ทำไฟล์   ทำ ผังหลัง.json + เพิ่ม.json จากผังที่ดึงไว้ (ไม่ต่อ Server)
  python ติดตั้ง.py            ดูอย่างเดียว: เช็กทุกข้อกับ Server (GET และ sync ที่ไม่มีการแก้) แล้วพิมพ์แผน
  python ติดตั้ง.py --go       ติดตั้งจริง: สำรอง → อัปไฟล์ → สร้าง Agent → แก้ผังในห้อง → flush → ตรวจผัง → ปิดวาล์ว/ตู้ให้ชัด
หยุดเองถ้า: มีรอบรันค้าง · ของทีมที่จะต่อเข้า (กรุ๊ป 1 ช่องออก, ท่อ e_cab256a, ตู้ของทีม, Note) ต่างจาก _ของจริง_20261204_ก่อนติดตั้ง
· มีคนเปิดตั้งค่ากรุ๊ป 1 หรือตู้ของทีม · รหัสหรือชื่อ Agent ที่จะสร้างมีอยู่แล้ว · ที่วางกรุ๊ปไม่ว่าง · ผังใหม่มี error ใหม่
· เฝ้า 2 ยังไม่มีช่องรับ t_v2_in_w2 (ลำดับติดตั้ง 4 → 3 → 2 → 1: เฝ้า 2 ต้องติดตั้งก่อน)
ย้อนกลับ: ย้อนกลับ.py (ใช้ เพิ่ม.json + สำรอง_ก่อนติดตั้ง.json + ติดตั้งแล้ว.json ที่ไฟล์นี้เขียน)
"""
import copy
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

H = Path(__file__).resolve().parent              # work/v2/ติดตั้ง/เฝ้า1
ROOT = H.parents[3]                              # ANVIL
SRC = ROOT / "work" / "v2" / "A_คัดข่าว" / "ใหม่" / "4.1 บก.คัดข่าว"
SNAP = ROOT / "work" / "v2" / "_ของจริง_20261204_ก่อนติดตั้ง" / "เฝ้า 1 เฝ้าคู่แข่ง" / "ผัง.json"
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-install-w1"
GO = "--go" in sys.argv
MAKE = "--ทำไฟล์" in sys.argv

# ---- ของทีมที่ต่อเข้า (ไม่แก้) -----------------------------------------------------------------------------------
G1, G1_OUT = "g_337ha563d", "tp_5sp6te398"       # กรุ๊ป 1 · เฝ้าคู่แข่ง v2 ryt9 · ช่องออก "1.4 ทำใบข่าว ryt9 · ข่าว"
TEAM_CAB, TEAM_EDGE = "t_cab256w1", "e_cab256a"  # 🗂 ตู้ของทีม · ท่อ กรุ๊ป 1 → ตู้ของทีม
NOTE_ID, NOTE_NAME = "nt_d43335ecc3254f3a", "ลำดับเทรนด์"
W2, W2_INBOX = "เฝ้า 2 ตั้งประเด็น", "t_v2_in_w2"  # รหัสตายตัวจาก กติกาเตรียมติดตั้ง.md

# ---- รหัสใหม่ทั้งหมด (ขึ้นต้น v2w1 · เกตส่งใช้รหัสตายตัว) ----------------------------------------------------------
G4, G4_IN = "g_v2w1_cut", "tp_v2w1_in"
VALVE, BOX, CAB, CUT, PARK, SEND = "t_v2w1_valve", "b_v2w1_41", "t_v2w1_cab", "t_v2w1_cut", "t_v2w1_park", "t_v2_send_w1"
P_IN, P_PASS, P_CUT, P_PARK = "p_v2w1_41_in", "p_v2w1_41_pass", "p_v2w1_41_cut", "p_v2w1_41_park"
AGENT_NAME, AGENT_CAT = "4.1 บก.คัดข่าว v2", "4 · คัดข่าว v2"
FRAME = {"x": 1000, "y": 3125, "w": 1750, "h": 640}  # ข้างขวากรุ๊ป 1 (กรุ๊ป 1 กินถึง x 837) แถวเดียวกัน
PLACEHOLDER = {"id": "(สร้างตอนติดตั้ง)", "name": AGENT_NAME}
TEAM_IDS = {G1, TEAM_CAB}


# ---- ของที่จะใส่ ------------------------------------------------------------------------------------------------
def box_files() -> tuple[str, dict[str, bytes]]:
    md = (SRC / "AGENTS.md").read_text(encoding="utf-8")
    return md, {n: (SRC / n).read_bytes() for n in ("คัดข่าว.schema.json", "คัดข่าว.rules.py")}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def agent_def() -> dict:
    md, blobs = box_files()
    ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in blobs.items()}
    # ไม่มี model/effort: ANVIL ให้เลือกโมเดลตอนกดรัน (queue.py ตัดสองช่องนี้ทิ้ง) · ใช้ gpt-6-luna high ตอนรัน
    return {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False,
            "form": {"schema": ref["คัดข่าว.schema.json"], "rules": ref["คัดข่าว.rules.py"]}}


def new_nodes(agent_ref: dict) -> list[dict]:
    io = lambda o="ออก": ([{"id": "in", "name": "เข้า"}], [{"id": "out", "name": o}])  # noqa: E731
    gate = lambda i, label, x, y, g, detail, outs=True, oname="ออก": {  # noqa: E731
        "id": i, "kind": "gate", "parent": G4, "label": label, "detail": detail, "x": x, "y": y,
        "inputs": io()[0], "outputs": io(oname)[1] if outs else [], "gate": g}
    return [
        {"id": G4, "kind": "group", "parent": None, "label": "4 · คัดข่าว v2", **FRAME, "collapsed": False,
         "detail": "สาย v2: บก.คัดข่าวให้คะแนนคุณค่าข่าว 8 ข้อ ข่าวที่ผ่านรอในตู้เอกสาร v2 แล้วส่งเฝ้า 2 · ข่าวตกรอบเก็บไว้ดู "
                   "· ข่าวจาก 1.4 ยังไปตู้ของทีมตามเดิม (ท่อเดิมไม่แตะ) · วาล์วปิดไว้ก่อน",
         "inputs": [{"id": G4_IN, "name": "ข่าวจาก 1.4"}], "outputs": []},
        gate(VALVE, "⊘ ไปสาย v2 (คัดข่าว)", 60, 140, {"type": "valve", "open": False},
             "ปิดไว้ก่อน: เปิดเมื่อจะลองสาย v2 · เปิดแล้วข่าวทุกข่าวจาก 1.4 ได้สำเนาเข้า บก.คัดข่าวด้วย สายทีมยังได้ข่าวเหมือนเดิม"),
        {"id": BOX, "kind": "box", "parent": G4, "label": "4.1 บก.คัดข่าว", "x": 400, "y": 120,
         "detail": "AI อ่านข่าวแล้วให้คะแนนคุณค่าข่าว 8 ข้อ ข้อละ 0–5 พร้อมเหตุผล · กติการวมคะแนนแล้วตัดสินผ่าน/ตกรอบ "
                   "(เกณฑ์อยู่บนสุดของไฟล์กติกา) · AI คิดอย่างเดียว ไม่ออกเน็ต",
         "inputs": [{"id": P_IN, "name": "ข่าว", "required": True}],
         "outputs": [{"id": P_PASS, "name": "ผ่าน"}, {"id": P_CUT, "name": "ตกรอบ"}, {"id": P_PARK, "name": "พักงาน"}],
         "trigger": "each", "concurrency": None, "requires": [], "on_fail": P_PARK,
         "notes": [{"id": NOTE_ID, "mode": "code"}], "executor": {**agent_def(), "agent": agent_ref}},
        gate(CAB, "4.2 🗂 ตู้เอกสาร v2", 900, 60,
             {"type": "store", "mode": "cabinet", "note": NOTE_ID, "field": "title", "room": 10, "keep_days": 7, "open": False},
             "ข่าวที่ผ่านการคัดรอที่นี่ ส่งข่าวติดเทรนด์ตาม Note ลำดับเทรนด์ก่อน ส่งเมื่อเฝ้า 2 มีของสาย v2 ที่ยังไม่เริ่มน้อยกว่า 10 ชิ้น "
             "· เก็บไม่เกิน 7 วัน · ช่องออกปิดไว้ก่อน", oname="ส่งออก"),
        gate(SEND, "ส่งไป เฝ้า 2 · ข่าวคัดแล้ว v2", 1380, 60, {"type": "send", "factory": W2, "inbox": W2_INBOX},
             "ส่งข่าวที่คัดแล้วเข้าช่องรับ \"รับ · ข่าวคัดแล้ว v2\" ของเฝ้า 2 ตั้งประเด็น (ช่องนั้นไม่เริ่มเอง รอคนกด ▶)", outs=False),
        gate(CUT, "4.3 ข่าวตกรอบ", 900, 280, {"type": "store", "color": "#3d3b36", "open": False},
             "📥 ข่าวที่คะแนนรวมไม่ถึงเกณฑ์ พร้อมใบคะแนน ไว้เปิดดูว่าคัดทิ้งถูกไหม (ใช้จูนเกณฑ์) · ไม่ไปไหนต่อ"),
        gate(PARK, "4.4 พักงาน", 900, 460, {"type": "store", "color": "#3d3b36", "open": False},
             "📥 งานที่ บก.คัดข่าว ทำไม่ได้ (ไม่มีไฟล์ข่าว ไม่มีเนื้อข่าว ยังไม่ติด Note หรือ AI ตอบผิดครบ 3 ครั้ง) พร้อมเหตุผลภาษาไทย"),
    ]


def new_edges() -> list[dict]:
    e = lambda i, a, ap, b, bp: {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
    return [e("e_v2w1_fan", G1, G1_OUT, G4, G4_IN),       # ชั้นบนสุด: แยกจากช่องเดิมของกรุ๊ป 1 (ท่อทีมเดิมยังอยู่)
            e("e_v2w1_in", G4, G4_IN, VALVE, "in"),
            e("e_v2w1_valve", VALVE, "out", BOX, P_IN),
            e("e_v2w1_pass", BOX, P_PASS, CAB, "in"),
            e("e_v2w1_cut", BOX, P_CUT, CUT, "in"),
            e("e_v2w1_park", BOX, P_PARK, PARK, "in"),
            e("e_v2w1_send", CAB, "out", SEND, "in")]


def added_doc() -> dict:
    """เพิ่ม.json: หน้าภาพผังใช้ทำสีของใหม่"""
    return {
        "nodes": [n["id"] for n in new_nodes(PLACEHOLDER)],
        "edges": [e["id"] for e in new_edges()],
        "แตะของทีม": [
            {"รหัส": f"{G1}:{G1_OUT}",
             "ก่อน": "ช่องออก \"1.4 ทำใบข่าว ryt9 · ข่าว\" ของกรุ๊ป 1 มีท่อออก 1 เส้น (e_cab256a → 🗂 ตู้เอกสาร · ข่าวรอส่ง เฝ้า 2)",
             "หลัง": "มีท่อออก 2 เส้น: e_cab256a เดิม (ไม่แก้) + e_v2w1_fan ใหม่ → กรุ๊ป 4 · คัดข่าว v2 · ตัวกรุ๊ป 1 ไม่ถูกแก้"},
            {"รหัส": NOTE_ID,
             "ก่อน": "Note ลำดับเทรนด์ มีตู้ของทีมอ่านตัวเดียว",
             "หลัง": "อ่านร่วม 3 ที่: ตู้ของทีม · 4.2 ตู้ v2 · 4.1 บก.คัดข่าว (แบบให้โปรแกรมอ่าน) · ไม่มีใครเขียน เนื้อ Note ไม่แก้"},
        ],
        "วาล์ว": [
            {"รหัส": VALVE, "ป้าย": "⊘ ไปสาย v2 (คัดข่าว)", "เปิด": False,
             "เหตุผล": "เปิดเมื่อจะลองสาย v2 · ปิดอยู่ = ข่าวไม่เข้า 4.1 เลย ไม่เสียโควตา AI · สายทีมได้ข่าวตามเดิมทั้งตอนเปิดและปิด"},
            {"รหัส": CAB, "ป้าย": "4.2 🗂 ตู้เอกสาร v2 (ช่องออก)", "เปิด": False,
             "เหตุผล": "ข่าวที่ผ่านรออยู่ในตู้ ไม่ส่งไปเฝ้า 2 จนกว่าจะเปิด (เปิดเมื่อสาย v2 ของเฝ้า 2 พร้อม)"},
            {"รหัส": CUT, "ป้าย": "4.3 ข่าวตกรอบ (ช่องออก)", "เปิด": False, "เหตุผล": "เก็บไว้ดูอย่างเดียว ไม่มีท่อออก"},
            {"รหัส": PARK, "ป้าย": "4.4 พักงาน (ช่องออก)", "เปิด": False, "เหตุผล": "เก็บไว้ดูอย่างเดียว ไม่มีท่อออก"},
        ],
        "ข้ามเฝ้า": [{"รหัส": SEND, "ชนิด": "ส่ง", "ปลาย": f"{W2} · {W2_INBOX} (รับ · ข่าวคัดแล้ว v2)"}],
    }


def with_added(doc: dict, agent_ref: dict) -> dict:
    out = copy.deepcopy({"schema": doc.get("schema", "anvil-flow/1"), "name": doc.get("name", F),
                         "nodes": doc["nodes"], "edges": doc["edges"]})
    out["nodes"] += new_nodes(agent_ref)
    out["edges"] += new_edges()
    return out


# ---- เช็กบนเครื่องนี้ (ไม่ต่อ Server) ------------------------------------------------------------------------------
def compile_issues(flow: dict) -> list[dict]:
    sys.path.insert(0, str(ROOT / "server"))
    from anvil.compile import compile_flow
    return compile_flow({"schema": "anvil-flow/1", "name": F, **flow})["issues"]


def new_issues(before: dict, after: dict) -> list[dict]:
    key = lambda i: (i["level"], i["code"], i["message"])  # noqa: E731
    old = {key(i) for i in compile_issues(before)}
    return [i for i in compile_issues(after) if key(i) not in old]


def blocked_area(doc: dict) -> list[str]:
    """โหนดระดับบนที่ทับกรอบกรุ๊ปใหม่ (กล่อง/เกต/สติ๊กเกอร์ไม่มีขนาดในผัง: ถือว่ากว้าง 320 สูง 200)"""
    fx, fy, fw, fh = FRAME["x"], FRAME["y"], FRAME["w"], FRAME["h"]
    hit = []
    for n in doc["nodes"]:
        if n.get("parent") or n["id"] == G4:
            continue
        x, y = n.get("x", 0), n.get("y", 0)
        w, h = n.get("w", 320), n.get("h", 200)
        if x < fx + fw and fx < x + w and y < fy + fh and fy < y + h:
            hit.append(f"{n.get('label')} ({n['id']})")
    return hit


def team_part(doc: dict) -> dict:
    """ของทีมที่จะต่อเข้า ตามที่ผังมีตอนนี้ (เทียบกับผังที่ดึงไว้)"""
    nodes = {n["id"]: n for n in doc["nodes"]}
    edges = {e["id"]: e for e in doc["edges"]}
    g1 = nodes.get(G1) or {}
    return {"กรุ๊ป 1 ช่องออก": [p for p in g1.get("outputs") or [] if p.get("id") == G1_OUT],
            "กรุ๊ป 1 อยู่ชั้นบนสุด": g1.get("parent"),
            "ท่อ e_cab256a": {k: (edges.get(TEAM_EDGE) or {}).get(k) for k in ("from", "to")},
            "ตู้ของทีม": {k: (nodes.get(TEAM_CAB) or {}).get(k) for k in ("gate", "inputs", "outputs", "parent")}}


if MAKE:
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    after = with_added(snap, PLACEHOLDER)
    (H / "ผังหลัง.json").write_text(json.dumps(after, ensure_ascii=False, indent=1), encoding="utf-8")
    (H / "เพิ่ม.json").write_text(json.dumps(added_doc(), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ทำ ผังหลัง.json ({len(after['nodes'])} โหนด {len(after['edges'])} ท่อ) + เพิ่ม.json แล้ว")
    sys.exit(0)


# ---- Server ------------------------------------------------------------------------------------------------------
def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running() -> str | None:
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            return f"รอบ {x['run_id']} ยัง {st['state']}"
    return None


def server_check() -> dict:
    return call("GET", f"/api/flows/{QF}/check")


print("== เช็ก ==")
busy_run = running()
r0 = doc()
d = r0["doc"]
snap = json.loads(SNAP.read_text(encoding="utf-8"))
ids_now = {n["id"] for n in d["nodes"]} | {e["id"] for e in d["edges"]}
mine = {n["id"] for n in new_nodes(PLACEHOLDER)} | {e["id"] for e in new_edges()}
valves = call("GET", f"/api/valves?flow={QF}")
library = call("GET", f"/api/flows/{QF}/agents")["agents"]
note = next((n for n in call("GET", f"/api/flows/{QF}/notes")["notes"] if n["id"] == NOTE_ID), None)
w2 = call("GET", f"/api/flows/{urllib.parse.quote(W2)}")
w2 = w2.get("doc", w2)
w2_inbox = next((n for n in w2.get("nodes", []) if n["id"] == W2_INBOX), None)
locks = [lk for lk in r0["locks"] if lk.get("key") in TEAM_IDS | mine]
trial = new_issues(d, with_added(d, PLACEHOLDER))
trial_err = [i for i in trial if i["level"] == "error"]
place = blocked_area(d)
checks = {
    "ไม่มีรอบรันค้าง": busy_run is None,
    "ของทีมที่จะต่อเข้า (กรุ๊ป 1 ช่องออก · ท่อ e_cab256a · ตู้ของทีม) ตรงกับที่ดึงไว้ 4 ธ.ค.": team_part(d) == team_part(snap),
    "ไม่มีคนเปิดตั้งค่ากรุ๊ป 1 / ตู้ของทีม": not locks,
    "รหัสใหม่ยังไม่มีในผัง": not (ids_now & mine),
    "รหัสใหม่ยังไม่มีสวิตช์ค้างจากก่อน": not (set(valves) & mine),
    f"คลัง Agent ยังไม่มีชื่อ \"{AGENT_NAME}\"": all(a["name"] != AGENT_NAME for a in library),
    f"Note \"{NOTE_NAME}\" ({NOTE_ID}) ยังอยู่": bool(note and note["name"] == NOTE_NAME),
    f"ที่วางกรุ๊ปใหม่ว่าง (x {FRAME['x']}–{FRAME['x'] + FRAME['w']}, y {FRAME['y']}–{FRAME['y'] + FRAME['h']})": not place,
    "ผังหลังติดตั้ง (ลองบนสำเนา) ไม่มี error ใหม่": not trial_err,
    f"เฝ้า 2 มีช่องรับ {W2_INBOX} แล้ว": bool(w2_inbox and (w2_inbox.get("gate") or {}).get("type") == "receive"),
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy_run:
    print("   ", busy_run)
if locks or place:
    print("    คนเปิด:", locks, "· ทับ:", place)
if trial:
    print("    ข้อใหม่ในผังที่ลอง:", [(i["level"], i["code"], i["message"][:120]) for i in trial])
before = server_check()
print("  ตรวจผังของ Server ตอนนี้:", before.get("counts"))

md, blobs = box_files()
print("\n== แผน ==")
for line in [
    f"อัปไฟล์ 2 ไฟล์: " + ", ".join(f"{n} ({sha(b)[:10]}…, {len(b):,} ไบต์)" for n, b in blobs.items()),
    f"สร้าง Agent \"{AGENT_NAME}\" หมวด \"{AGENT_CAT}\" (AI คิดอย่างเดียว · คู่มือ {len(md):,} ตัวอักษร · ไม่ออกเน็ต)",
    f"วางกรุ๊ป \"4 · คัดข่าว v2\" ที่ x {FRAME['x']} y {FRAME['y']} กว้าง {FRAME['w']} สูง {FRAME['h']} (ขวาของกรุ๊ป 1)",
    "ในกรุ๊ป: ⊘ ไปสาย v2 (ปิด) → 4.1 บก.คัดข่าว → ผ่าน: 4.2 🗂 ตู้เอกสาร v2 (ช่องออกปิด) → ส่งไป เฝ้า 2 · ข่าวคัดแล้ว v2"
    " · ตกรอบ: 4.3 ข่าวตกรอบ · งานพัง: 4.4 พักงาน",
    "ต่อท่อใหม่ e_v2w1_fan จากช่องออกเดิมของกรุ๊ป 1 เข้ากรุ๊ป 4 (ท่อทีม e_cab256a อยู่เหมือนเดิม ไม่ลบไม่แก้)",
    f"4.1 ติด Note \"{NOTE_NAME}\" แบบให้โปรแกรมอ่าน · ตู้ v2 ใช้ Note เดียวกัน (ไม่สร้าง Note ใหม่ ไม่แก้เนื้อ Note)",
    "หลังตรวจผัง: ตั้งสวิตช์ ⊘ ไปสาย v2 = ปิด และช่องออกตู้ v2 = ปิด ให้ชัด",
]:
    print("· " + line)
if not GO:
    stop = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อติดตั้ง)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(stop)}" if stop else ""))
if not all(checks.values()):
    sys.exit("ไม่ติดตั้ง: เช็กไม่ผ่านข้างบน")

# ---- ติดตั้งจริง -------------------------------------------------------------------------------------------------
(H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps(
    {"epoch": r0["epoch"], "rev": r0["rev"], "doc": {"nodes": d["nodes"], "edges": d["edges"]}, "valves": valves,
     "note": note, "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว: สำรอง_ก่อนติดตั้ง.json (ไม่มี Agent เดิมที่ถูกแก้ จึงไม่ต้องสำรองคลัง)")
for n, b in blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    print("อัปไฟล์", n)
a = call("POST", f"/api/flows/{QF}/agents", {"name": AGENT_NAME, "category": AGENT_CAT, "total": 1, "def": agent_def()})
a = a.get("agent", a)
ref = {"id": a["id"], "name": a["name"], "rev": a["rev"]}
(H / "ติดตั้งแล้ว.json").write_text(json.dumps({"agent": ref}, ensure_ascii=False, indent=1), encoding="utf-8")
print("Agent ใหม่", ref)
want_nodes = new_nodes({**ref})
for n in want_nodes:
    if n["id"] == BOX:
        n["executor"] = {**a["def"], "agent": ref}  # ตรงกับคลังทุกตัวอักษร ห้องจะรับโดยไม่แก้
ops = [{"k": "node", "id": n["id"], "set": {k: v for k, v in n.items() if k != "id"}, "new": True} for n in want_nodes]
ops += [{"k": "edge", "id": e["id"], "v": {k: v for k, v in e.items() if k != "id"}} for e in new_edges()]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

g = doc()["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
miss = [n["label"] for n in want_nodes if any((GN.get(n["id"]) or {}).get(k) != v for k, v in n.items())]
miss += [f"ท่อ {e['id']}" for e in new_edges() if (GE.get(e["id"]) or {}).get("from") != e["from"] or GE[e["id"]].get("to") != e["to"]]
miss += [] if team_part(g) == team_part(snap) else ["ของทีมเปลี่ยน"]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี")
after = server_check()
key = lambda i: (i.get("level"), i.get("code"), i.get("message"))  # noqa: E731
was = {key(i) for i in before.get("issues", [])}
fresh = [i for i in after.get("issues", []) if key(i) not in was]
print("ตรวจผัง", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in fresh):
    sys.exit("หยุด: ติดตั้งไม่ครบหรือมี error ใหม่ · วาล์วยังปิดตามค่าในผัง ไม่มีข่าวไหลเข้า · ดูแล้วรัน ย้อนกลับ.py --go")
for gid in (VALVE, CAB):
    print("ปิด", gid, call("POST", "/api/valves", {"flow": F, "gate": gid, "open": False}))
print("เสร็จ · เปิดใช้: เปิด ⊘ ไปสาย v2 (ลองคัด) · เปิดช่องออก 4.2 ตู้ v2 เมื่อเฝ้า 2 สาย v2 พร้อม")
