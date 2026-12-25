"""เฝ้า 3 เจาะข้อมูล · ย้อนการติดตั้งสาย v2 (ของ ติดตั้ง.py)
ลบเฉพาะของที่เพิ่ม: node และท่อที่อยู่ใน เพิ่ม.json + Agent ที่ ติดตั้ง.py สร้าง (ติดตั้งแล้ว.json · ไม่มีไฟล์นี้ = หาในคลังด้วยชื่อใน เพิ่ม.json)
ของทีม: ติดตั้ง.py ไม่ได้แตะ (เพิ่ม.json "แตะของทีม" ว่าง) · ตัวนี้เทียบของทีมตอนนี้กับ สำรอง_ก่อนติดตั้ง.json แล้วบอกว่าต่างไหม
  และคืนเฉพาะรายการใน "แตะของทีม" (ถ้ามี) ไม่เขียนทับสิ่งที่ทีมแก้เองหลังติดตั้ง
หยุดเองถ้า: มีรอบรันค้าง · มีงานค้างในกล่อง/พักงานของสาย v2 (ปล่อยหรือลบงานพวกนั้นก่อน) · มีคนเปิดกล่องของสาย v2
ไม่ใส่ --go = ดูอย่างเดียว · ไฟล์ตัวอัปโหลด (blobs) ไม่ต้องลบ: ตัวกวาดของ Server ลบไฟล์ที่ไม่มีใครใช้เอง
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# ค่าเดียวกับ ติดตั้ง.py (คัดมา เพราะ import ไฟล์นั้นจะรันการเช็ก)
API, F = "http://127.0.0.1:8790", "เฝ้า 3 เจาะข้อมูล"
QF = urllib.parse.quote(F)
CID_READ, CID = "claude-v2-read-w3", "claude-v2-w3"
H = Path(__file__).resolve().parent
ADDED, BACKUP, DONE = H / "เพิ่ม.json", H / "สำรอง_ก่อนติดตั้ง.json", H / "ติดตั้งแล้ว.json"
GO = "--go" in sys.argv


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc(cid=CID_READ):
    return call("POST", f"/api/live/{QF}/sync", {"cid": cid, "ops": [], "selected": [], "want": []})


added = json.loads(ADDED.read_text(encoding="utf-8"))
mine_n, mine_e = list(added["nodes"]), list(added["edges"])
backup = json.loads(BACKUP.read_text(encoding="utf-8")) if BACKUP.exists() else None
done = json.loads(DONE.read_text(encoding="utf-8")) if DONE.exists() else None

# 1) ไม่มีรอบค้าง
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน · รอให้จบก่อน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")

# 2) ตอนนี้มีอะไรของสาย v2 อยู่บ้าง
r0 = doc()
now_n = {n["id"]: n for n in r0["doc"]["nodes"]}
now_e = {e["id"]: e for e in r0["doc"]["edges"]}
here_n = [i for i in mine_n if i in now_n]
here_e = [i for i in mine_e if i in now_e]
print(f"node ของสาย v2 ที่ยังอยู่ {len(here_n)}/{len(mine_n)} · ท่อ {len(here_e)}/{len(mine_e)}")
# ท่อของคนอื่นที่ต่อเข้าของเรา (ลบ node แล้วท่อพวกนี้จะค้าง): ลบด้วย แต่บอกก่อน
stray = [e["id"] for e in r0["doc"]["edges"] if e["id"] not in mine_e
         and ({e["from"]["node"], e["to"]["node"]} & set(mine_n))]
print("ท่ออื่นที่ต่อกับของสาย v2 (จะลบด้วย):", stray or "ไม่มี")
stock = call("GET", f"/api/flows/{QF}/stock").get("boxes") or {}
waiting = {i: stock[i] for i in mine_n if stock.get(i) and any(stock[i].get(k) for k in ("here", "held", "ready"))}
print("งานค้างในสาย v2:", json.dumps(waiting, ensure_ascii=False) if waiting else "ไม่มี")
locks = [lk for lk in r0["locks"] if lk.get("key") in mine_n]
print("คนเปิดกล่องของสาย v2:", locks or "ไม่มี")

# 3) Agent ที่จะลบ: เฉพาะที่ ติดตั้ง.py สร้าง
lib = {a["id"]: a for a in call("GET", f"/api/flows/{QF}/agents")["agents"]}
if done:
    ag = [v["id"] for v in done["agents"].values() if v["id"] in lib]
else:  # ติดตั้งพังก่อนเขียนไฟล์ หรือไฟล์หาย: หาด้วยชื่อที่ ติดตั้ง.py ตั้ง (ขึ้นต้น "v2 · " ทุกตัว)
    names = set(added["Agent"].values())
    ag = [a["id"] for a in lib.values() if a["name"] in names]
print(f"Agent ที่จะลบ {len(ag)} ตัว:", [lib[i]["name"] for i in ag])

# 4) ของทีมเทียบกับสำรอง
if backup:
    bn = {n["id"]: n for n in backup["doc"]["nodes"]}
    be = {e["id"]: e for e in backup["doc"]["edges"]}
    diff = [k for k in bn if now_n.get(k) != bn[k]] + [k for k in be if now_e.get(k) != be[k]]
    extra = [k for k in now_n if k not in bn and k not in mine_n] + [k for k in now_e if k not in be and k not in mine_e]
    print("ของทีมที่ต่างจากสำรอง:", diff or "ไม่มี", "· ของใหม่ที่ไม่ใช่ของสาย v2:", extra or "ไม่มี")
    print("(ต่าง = ทีมแก้หลังติดตั้ง · ตัวนี้ไม่เขียนทับ ยกเว้นรายการใน แตะของทีม)")
else:
    bn, be = {}, {}
    print("ไม่มี สำรอง_ก่อนติดตั้ง.json (ยังไม่เคยติดตั้งด้วย --go)")
touched = added.get("แตะของทีม") or []
print("แตะของทีมที่ต้องคืน:", [t["รหัส"] for t in touched] or "ไม่มี")

if not here_n and not here_e and not ag:
    sys.exit("ไม่มีของสาย v2 ในโรงงาน · ไม่ต้องย้อน")
if waiting:
    sys.exit("หยุด: มีงานค้างในสาย v2 · ปล่อยออกหรือลบงานพวกนั้นก่อน แล้วรันใหม่")
if locks:
    sys.exit("หยุด: มีคนเปิดกล่องของสาย v2 อยู่")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อน)")

# 5) ลบท่อก่อน แล้วค่อยลบ node (ลูกก่อนกรุ๊ป) · คืนของทีมเฉพาะที่อยู่ใน แตะของทีม
ops = [{"k": "edge", "id": k, "v": None} for k in here_e + stray]
kids = [i for i in here_n if now_n[i].get("kind") != "group"]
groups = [i for i in here_n if now_n[i].get("kind") == "group"]
ops += [{"k": "node", "id": i, "del": True} for i in kids + groups]
for t in touched:
    k = t["รหัส"]
    if k in bn:
        ops.append({"k": "node", "id": k, "set": {kk: vv for kk, vv in bn[k].items() if kk != "id"}})
    elif k in be:
        ops.append({"k": "edge", "id": k, "v": {kk: vv for kk, vv in be[k].items() if kk != "id"}})
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

# 6) Agent: ลบหลังกล่องหายแล้ว (Agent ที่ยังมีกล่องถืออยู่ Server ข้ามให้เอง)
if ag:
    r = call("POST", f"/api/flows/{QF}/agents/delete", {"ids": ag})
    print("ลบ Agent:", len(r.get("deleted") or []), "ตัว · ข้าม:", r.get("skipped") or "ไม่มี", "· เลิกทำได้ด้วยรหัส", r.get("undo"))

g = doc(CID)["doc"]
left = [n["id"] for n in g["nodes"] if n["id"] in mine_n] + [e["id"] for e in g["edges"] if e["id"] in mine_e]
print("ของสาย v2 ที่ยังเหลือ:", left or "ไม่มี")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
