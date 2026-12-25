"""เฝ้า 2 ตั้งประเด็น · ย้อน ติดตั้ง.py: เอากรุ๊ป "2 · ตั้งประเด็น v3" กับเกตรับ/ส่ง v2 ออก แล้วลบ Agent 2 ตัวที่สร้าง

เอาออกเฉพาะรหัสใน เพิ่ม.json (โหนด 6 · ท่อ 7) + ท่ออื่นที่มีคนต่อเข้าของพวกนี้ทีหลัง (ไม่งั้นค้างลอย บอกชื่อก่อนลบ)
คืนของทีมที่แตะตาม สำรอง_ก่อนติดตั้ง.json (เพิ่ม.json "แตะของทีม" ว่าง = ไม่มีอะไรต้องคืน)
Agent: ลบด้วย agents/delete หลังเอากล่องออกแล้ว (Server ไม่ลบตัวที่ยังมีกล่องใช้) · เลิกทำได้ 1 วัน (รหัส undo จดใน ย้อนแล้ว.json)
ของที่ค้างในกล่อง/2.3 พักงาน: บอกจำนวนก่อน ไม่ได้ย้ายไปไหน (ดู 📦 ก่อนรันจริง)
หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดกล่องที่จะเอาออก
ไม่ใส่ --go = ดูอย่างเดียว (มีแค่ GET กับ sync ที่ ops ว่าง)
รัน: PYTHONIOENCODING=utf-8 server/.venv/Scripts/python.exe "work/v2/ติดตั้ง/เฝ้า2/ย้อนกลับ.py" [--go]
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
# ค่าเดียวกับ ติดตั้ง.py (คัดมา เพราะ import ไฟล์นั้นจะรันการติดตั้ง)
API, F = "http://127.0.0.1:8790", "เฝ้า 2 ตั้งประเด็น"
QF = urllib.parse.quote(F)
H = Path(__file__).resolve().parent
GO = "--go" in sys.argv
CID = "claude-v2-w2" if GO else "claude-v2-read-B"


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


add = json.loads((H / "เพิ่ม.json").read_text(encoding="utf-8"))
OURS = add["nodes"]
backup_p = H / "สำรอง_ก่อนติดตั้ง.json"
backup = json.loads(backup_p.read_text(encoding="utf-8")) if backup_p.exists() else None
made_p = H / "สร้างแล้ว.json"

# 1) ไม่มีรอบค้าง
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("ไม่ย้อน: มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st.get("state") not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"ไม่ย้อน: รอบ {x['run_id']} ยัง {st.get('state')}")

# 2) ผังตอนนี้
r0 = doc()
cur = r0["doc"]
CN = {n["id"]: n for n in cur["nodes"]}
CE = {e["id"]: e for e in cur["edges"]}
busy = [lk for lk in r0.get("locks") or [] if lk.get("key") in OURS]
if busy:
    sys.exit(f"ไม่ย้อน: มีคนเปิดกล่องที่จะเอาออก {busy}")
here = [i for i in OURS if i in CN]
extra = [e["id"] for e in cur["edges"] if e["id"] not in add["edges"] and {e["from"]["node"], e["to"]["node"]} & set(OURS)]
print("โหนดที่จะเอาออก:", [CN[i].get("label") for i in here] or "ไม่มี (ยังไม่ได้ติดตั้ง หรือเอาออกไปแล้ว)")
print("ท่อที่จะเอาออก:", [i for i in add["edges"] if i in CE] or "ไม่มี", "· ท่อที่คนอื่นต่อเพิ่มทีหลัง:", extra or "ไม่มี")
stock = call("GET", f"/api/flows/{QF}/stock").get("boxes") or {}
held = {CN[i].get("label"): stock[i] for i in here if stock.get(i)}
print("ของที่ค้างอยู่ (จะไม่ย้ายไปไหน):", json.dumps(held, ensure_ascii=False)[:400] if held else "ไม่มี")

# 3) ของทีมที่แตะ (คืนตามสำรอง)
back_ops = []
for t in add["แตะของทีม"]:
    if backup is None:
        sys.exit("ไม่ย้อน: มีของทีมต้องคืน แต่ไม่มี สำรอง_ก่อนติดตั้ง.json")
    ON = {n["id"]: n for n in backup["doc"]["nodes"]}
    OE = {e["id"]: e for e in backup["doc"]["edges"]}
    rid = t["รหัส"]
    if rid in ON:
        back_ops.append({"k": "node", "id": rid, "set": {k: v for k, v in ON[rid].items() if k != "id"}, **({} if rid in CN else {"new": True})})
    elif rid in OE:
        back_ops.append({"k": "edge", "id": rid, "v": {"from": OE[rid]["from"], "to": OE[rid]["to"]}})
    else:
        back_ops.append({"k": "edge" if rid.startswith("e") else "node", "id": rid, **({"v": None} if rid.startswith("e") else {"del": True})})
print("ของทีมที่คืน:", [t["รหัส"] for t in add["แตะของทีม"]] or "ไม่มี (ติดตั้งไม่ได้แตะของทีม)")

# 4) Agent ที่สร้าง
lib = call("GET", f"/api/flows/{QF}/agents")
if made_p.exists():
    agents = [a["id"] for a in json.loads(made_p.read_text(encoding="utf-8"))["agents"]]
else:  # ติดตั้งค้างกลางทางก่อนจด: หาตามชื่อ
    want = {a["ชื่อ"] for a in add["Agent ที่จะสร้าง"]}
    agents = [a["id"] for a in lib["agents"] if a["name"] in want]
names = {a["id"]: a["name"] for a in lib["agents"]}
print("Agent ที่จะลบ:", [f"{names.get(a, '(ไม่มีในคลังแล้ว)')} {a}" for a in agents] or "ไม่มี")
if not GO:
    sys.exit("ดูอย่างเดียว ไม่ได้แก้อะไร (ใส่ --go เพื่อย้อนกลับ)")

# ================================================================= --go
order = sorted(here, key=lambda i: CN[i].get("kind") == "group")  # ลูกก่อน กรุ๊ปทีหลัง
ops = [{"k": "edge", "id": i, "v": None} for i in [*add["edges"], *extra] if i in CE]
ops += [{"k": "node", "id": i, "del": True} for i in order]
ops += back_ops
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
left = [i for i in OURS if i in {n["id"] for n in doc()["doc"]["nodes"]}]
if left:
    sys.exit(f"ยังเหลือ {left} · ยังไม่ลบ Agent")
out = {}
if agents:
    out = call("POST", f"/api/flows/{QF}/agents/delete", {"ids": agents})
    print("ลบ Agent", out)
(H / "ย้อนแล้ว.json").write_text(json.dumps({"agents_delete": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
print("หมายเหตุ: สวิตช์ช่องออกของ 2.3 พักงาน ยังจดอยู่ใน Server (ไม่มีผลเมื่อไม่มีเกตนี้)")
