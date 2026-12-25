"""เฝ้า 1 · ต่อ 🗂 ตู้เอกสาร (ข้อ 256) แทน 3.2 คัดข่าว ติดเทรนด์ กับ Delay หน่วงเวลา
คุณTop 3 ธ.ค. 2569 "นายทำเองเลย" (ตามแผนที่อนุมัติ: ต่อท่อ 1.4 กับ 2.20 → 🗂 ตู้ → ส่งไป เฝ้า 2 · เอา 3.2 กับ Delay ออก
· สร้าง Note "ลำดับเทรนด์")

ก่อน:  กลุ่ม 1 (1.4) ┐                     ┌ ติดเทรนด์ ──────────────┐
       กลุ่ม 2 (2.20) ┴→ Google Trends: 3.2 ┤                          ├→ ส่งไป เฝ้า 2
                                            └ ไม่ติด → Delay 300 วิ ──┘   (+ ช่องพักงานของ 3.2)
หลัง:  กลุ่ม 1 (1.4) ┐
       กลุ่ม 2 (2.20) ┴→ 🗂 ตู้เอกสาร (Note "ลำดับเทรนด์", หัวข่าว, รอเริ่มไม่เกิน 10, เก็บ 7 วัน) → ส่งไป เฝ้า 2
       3.1 ดึงเทรนด์ Google กับ Timer อยู่ที่เดิม (ยังเขียน Note ของคุณBig ต่อ)

หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดตั้งค่ากล่องที่จะแตะ · ผังไม่ใช่แบบที่คาดไว้ (ท่อหรือกล่องถูกแก้ไปแล้ว) · มีงานค้างใน 3.2 / Delay / พักงาน
สำรองก่อน: สำรอง_ก่อนติดตั้ง.json (ทั้งผัง) + 3.2/ (สคริปต์และ Agent ของ 3.2)
ไม่ใส่ --go = ดูอย่างเดียว · ย้อนกลับ: ย้อนกลับ.py
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
H = Path(__file__).resolve().parent
GO = "--go" in sys.argv
CID = "claude-cabinet256"

B32, DELAY, PARK32, SEND, GT = "b_5gwpk0396", "t_7ie7lwfye", "t_hboaulv59", "t_6o4hp1a71", "g_vab3q7v7d"
G1_OUT, G2_OUT = ("g_337ha563d", "tp_5sp6te398"), ("g_0mno6mt3h", "tp_caoxds398")
CAB = "t_cab256w1"
OLD_EDGES = {  # id: (from node, from port, to node, to port) — ต้องตรงทุกเส้น ไม่งั้นไม่แก้
    "e_37bgy0398": (G1_OUT[0], G1_OUT[1], GT, "tp_lre3oh398"),
    "e_lq3jv6398": (G2_OUT[0], G2_OUT[1], GT, "tp_lre3oh398"),
    "e_m2pcdk6kz": (GT, "tp_lre3oh398", B32, "p_2ceo5k396"),
    "e_ozkjwp8u6": (B32, "p_vprb5y396", GT, "tp_7raa2e398"),
    "e_5fdxsok1z": (B32, "p_80royx396", DELAY, "in"),
    "e_6mfr79m0f": (DELAY, "out", GT, "tp_alsi99398"),
    "e_xz1m35335": (B32, "p_z81sos396", PARK32, "in"),
    "e_mr56ee398": (GT, "tp_7raa2e398", SEND, "in"),
    "e_wft56q399": (GT, "tp_alsi99398", SEND, "in"),
}
NOTE_NAME = "ลำดับเทรนด์"
NOTE_TEXT = """# ลำดับเทรนด์

Note นี้ 🗂 ตู้เอกสาร ใน เฝ้า 1 อ่านทุกครั้งก่อนส่งข่าวไป เฝ้า 2 · คนหาเทรนด์แก้ได้ตลอด แก้แล้วคิวในตู้เปลี่ยนทันที

วิธีเขียน
- บรรทัดละ 1 เรื่อง ขึ้นต้นด้วยเลขลำดับ เลขน้อยได้ทำก่อน (ข่าวเรื่องที่ 1 ออกหมดก่อน แล้วค่อยเรื่องที่ 2)
- หลังเครื่องหมาย : ใส่คำที่หาในหัวข่าว คั่นด้วย , · ไม่ใส่ = ใช้ชื่อเรื่องเป็นคำค้น
- คำภาษาอังกฤษต้องตรงทั้งคำ (gold ไม่นับ golden) · คำภาษาไทยอยู่ตรงไหนของหัวข่าวก็นับ
- บรรทัดที่ไม่ขึ้นต้นด้วยเลข ตู้ไม่อ่าน (เช่นบรรทัดนี้) จึงเขียนหมายเหตุได้
- ข่าวที่ไม่ตรงเรื่องไหน ยังได้ทำ แต่ไปท้ายคิว · ยังไม่มีเรื่องเลย = ทุกข่าวเรียงใหม่สุดก่อน

ตัวอย่าง (ยังไม่ถูกอ่าน เพราะขึ้นต้นด้วยคำว่า ตัวอย่าง · ลบคำนี้ออกเพื่อใช้จริง)
ตัวอย่าง 1 ทอง: ทอง, ทองคำ, gold, XAU
ตัวอย่าง 2 ฟุตบอล: ฟุตบอล, football, พรีเมียร์ลีก
ตัวอย่าง 3 มันไก่

เรื่องที่ใช้จริง (เขียนต่อจากบรรทัดนี้)
"""


def call(m, p, b=None, raw=False):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return t if raw else (json.loads(t) if t else {})
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc(cid=CID):
    return call("POST", f"/api/live/{QF}/sync", {"cid": cid, "ops": [], "selected": [], "want": []})


# 1) ไม่มีรอบค้าง
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน · รอให้จบก่อน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")

# 2) ผังเป็นแบบที่คาดไว้
r0 = doc()
nodes = {n["id"]: n for n in r0["doc"]["nodes"]}
edges = {e["id"]: e for e in r0["doc"]["edges"]}
busy = [lk for lk in r0["locks"] if lk.get("key") in {B32, DELAY, PARK32, SEND, GT}]
if busy:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องที่จะแตะ {busy}")
bad = [k for k, (a, ap, b, bp) in OLD_EDGES.items()
       if k not in edges or (edges[k]["from"]["node"], edges[k]["from"]["port"], edges[k]["to"]["node"], edges[k]["to"]["port"]) != (a, ap, b, bp)]
touch = {B32, DELAY, PARK32, GT, SEND}
others = [e["id"] for e in r0["doc"]["edges"] if e["id"] not in OLD_EDGES and ({e["from"]["node"], e["to"]["node"]} & {B32, DELAY, PARK32, SEND}
                                                                              or {e["from"]["port"], e["to"]["port"]} & {"tp_lre3oh398", "tp_7raa2e398", "tp_alsi99398"})]
checks = {"ท่อเดิมครบ 9 เส้นตรงตามคาด": not bad, "ไม่มีท่ออื่นแตะของที่จะเอาออก": not others,
          "กล่อง 3.2 / Delay / พักงาน ยังอยู่": all(i in nodes for i in (B32, DELAY, PARK32)),
          "ยังไม่มีตู้": CAB not in nodes, "ส่งไป เฝ้า 2 ยังเป็นเกตส่ง": nodes[SEND]["gate"].get("factory") == "เฝ้า 2 ตั้งประเด็น"}
st = call("GET", f"/api/flows/{QF}/stock")["boxes"]
checks["ไม่มีงานค้างใน 3.2 / Delay / พักงาน"] = not any(st.get(g) for g in (B32, DELAY, PARK32))
print(json.dumps(checks, ensure_ascii=False, indent=1))
if bad or others:
    print("ท่อที่ไม่ตรง", bad, others)
if not all(checks.values()):
    sys.exit("ไม่แก้: ผังถูกแก้ไปจากที่คาดไว้")

notes = call("GET", f"/api/flows/{QF}/notes")["notes"]
note = next((n for n in notes if n["name"] == NOTE_NAME), None)
sx, sy = nodes[SEND]["x"], nodes[SEND]["y"]
gt = nodes[GT]
cab = {"kind": "gate", "parent": None, "label": "🗂 ตู้เอกสาร · ข่าวรอส่ง เฝ้า 2", "x": sx, "y": sy,
       "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ส่งออก"}],
       "gate": {"type": "store", "mode": "cabinet", "note": "", "field": "title", "room": 10, "keep_days": 7}}
plan = [f"สร้าง Note '{NOTE_NAME}'" if note is None else f"ใช้ Note '{NOTE_NAME}' ที่มีอยู่ ({note['id']})",
        f"วาง 🗂 ตู้ที่ ({sx}, {sy}) · เลื่อน 'ส่งไป เฝ้า 2' ไปขวา 380",
        "ลบท่อ 9 เส้น · ลบ 3.2 คัดข่าว, Delay หน่วงเวลา, พักงาน (ของ 3.2) · ลบช่องเข้า-ออกของกลุ่ม Google Trends",
        "ต่อท่อ กลุ่ม 1 (1.4) → ตู้ · กลุ่ม 2 (2.20) → ตู้ · ตู้ → ส่งไป เฝ้า 2",
        "เปิดช่องออกของตู้ (ส่งเอง)"]
print("\n".join("· " + p for p in plan))
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อแก้)")

# 3) สำรอง
(H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps({"nodes": r0["doc"]["nodes"], "edges": r0["doc"]["edges"]}, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
ex = nodes[B32].get("executor") or {}
(H / "3.2").mkdir(exist_ok=True)
if isinstance(ex.get("agent"), dict):
    ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
    (H / "3.2" / "agent.json").write_text(json.dumps(ag, ensure_ascii=False, indent=1), encoding="utf-8")
for s in ex.get("scripts") or []:
    (H / "3.2" / s["name"]).write_bytes(call("GET", f"/api/blobs/{s['sha256']}", raw=True))
print("สำรองแล้ว", [p.name for p in (H / "3.2").iterdir()])

# 4) Note
if note is None:
    note = call("POST", f"/api/flows/{QF}/notes", {"name": NOTE_NAME, "text": NOTE_TEXT})
    note = note.get("note", note)
cab["gate"]["note"] = note["id"]

# 5) แก้ผังในห้อง (คนที่เปิดอยู่เห็นทันที)
ops = [{"k": "edge", "id": k, "v": None} for k in OLD_EDGES]
ops += [{"k": "node", "id": i, "del": True} for i in (B32, DELAY, PARK32)]
ops += [{"k": "node", "id": GT, "set": {"inputs": [], "outputs": []}},
        {"k": "node", "id": SEND, "set": {"x": sx + 380}},
        {"k": "node", "id": CAB, "set": cab, "new": True}]
ops += [{"k": "edge", "id": "e_cab256a", "v": {"from": {"node": G1_OUT[0], "port": G1_OUT[1]}, "to": {"node": CAB, "port": "in"}}},
        {"k": "edge", "id": "e_cab256b", "v": {"from": {"node": G2_OUT[0], "port": G2_OUT[1]}, "to": {"node": CAB, "port": "in"}}},
        {"k": "edge", "id": "e_cab256c", "v": {"from": {"node": CAB, "port": "out"}, "to": {"node": SEND, "port": "in"}}}]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
chk = call("GET", f"/api/flows/{QF}/check")
mine = [i for i in chk.get("issues", []) if i.get("level") in ("error", "warning") and
        (CAB in json.dumps(i) or SEND in json.dumps(i) or "CABINET" in (i.get("code") or ""))]
print("ตรวจผัง", chk.get("counts"), mine)
if any(i.get("level") == "error" for i in mine):
    sys.exit("ตู้มี error · ยังไม่เปิดช่องออก (ข่าวรอในตู้ ไม่หาย)")

# 6) เปิดช่องออก: ข่าวไหลไป เฝ้า 2 เหมือนก่อน แต่ผ่านคิวของตู้
print("ช่องออก", call("POST", "/api/valves", {"flow": F, "gate": CAB, "open": True}))
