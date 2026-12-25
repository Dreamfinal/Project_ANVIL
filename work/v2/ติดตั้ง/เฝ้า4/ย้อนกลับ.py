"""เฝ้า 4 · ย้อนการติดตั้งสาย v2 (ของ ติดตั้ง.py): เอาออกเฉพาะของที่เพิ่ม แล้วคืนกรุ๊ป ChatGPT ของทีมให้เหมือน สำรอง_ก่อนติดตั้ง.json
- ลบท่อและชิ้นทุกตัวใน เพิ่ม.json (กรุ๊ป 6 · 7 · 8 · เกตรับ v2 · วาล์ว) · คืนพอร์ตออกของ นักเขียน/นักเกลา ChatGPT เป็นแบบเดิม
- ลบ Agent ที่ ติดตั้ง.py สร้าง (จดใน ที่ติดตั้ง.json) ด้วย agents/delete (เลิกทำได้หนึ่งวันจากหน้าคลัง)
- ไม่แตะท่อหรือกล่องเดิมของทีม · ไฟล์ที่อัปโหลดไม่ต้องลบ (ตัวกวาดของ Server เก็บเองเมื่อไม่มีใครใช้)
หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดตั้งค่ากล่องที่จะเอาออก · มีท่ออื่น (ที่ไม่ได้อยู่ใน เพิ่ม.json) ต่อกับของที่จะเอาออก
ชิ้นงานที่ค้างในกล่องเก็บของใหม่ (📥) จะหายไปกับกล่อง: สคริปต์บอกจำนวนก่อน ถ้ามีให้คุณTop ตัดสินก่อน
ไม่ใส่ --go = ดูอย่างเดียว"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
# ค่าเดียวกับ ติดตั้ง.py (คัดมา เพราะ import ไฟล์นั้นจะรันการติดตั้ง)
API, F = "http://127.0.0.1:8790", "เฝ้า 4 เขียน"
QF = urllib.parse.quote(F)
H = Path(__file__).resolve().parent
CID_READ, CID = "claude-v2-read-w4", "claude-v2-install-w4"
GO = "--go" in sys.argv
ADD = json.loads((H / "เพิ่ม.json").read_text(encoding="utf-8"))
NEW_N, NEW_E = set(ADD["nodes"]), set(ADD["edges"])
TEAM_GROUPS = {t["รหัส"]: t for t in ADD["แตะของทีม"] if t["ชนิด"] == "พอร์ตออกของกรุ๊ปทีม"}
NEW_PORTS = {g: {p["id"] for p in t["หลัง"]["outputs"]} - {p["id"] for p in t["ก่อน"]["outputs"]} for g, t in TEAM_GROUPS.items()}


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")
    except urllib.error.URLError as e:
        sys.exit(f"ต่อ Server ไม่ได้ ({API}): {e}")


def doc(cid=CID_READ):
    return call("POST", f"/api/live/{QF}/sync", {"cid": cid, "ops": [], "selected": [], "want": []})


bk_path, done_path = H / "สำรอง_ก่อนติดตั้ง.json", H / "ที่ติดตั้ง.json"
if not bk_path.exists():
    sys.exit("ไม่มี สำรอง_ก่อนติดตั้ง.json: ยังไม่เคยติดตั้ง (ไม่มีอะไรต้องย้อน)")
old = json.loads(bk_path.read_text(encoding="utf-8"))
on = {n["id"]: n for n in old["doc"]["nodes"]}
made = json.loads(done_path.read_text(encoding="utf-8"))["agents"] if done_path.exists() else []

# 1) ไม่มีรอบค้าง (ดูอย่างเดียว: บอกแล้วดูข้ออื่นต่อ · --go: หยุด)
running = ["รอบที่ Server เริ่มเอง"] if call("GET", f"/api/flows/{QF}/server-run").get("run") else []
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        running.append(f"{x['run_id']} ({st['state']})")
if running:
    print("รอบที่ยังรัน:", ", ".join(running), "· ต้องรอให้จบก่อนย้อนจริง")
    if GO:
        sys.exit("หยุด: มีรอบค้าง")

# 2) สิ่งที่จะเอาออก · ท่ออื่นที่ต่อกับของใหม่ · คนเปิด
r0 = doc()
LN = {n["id"]: n for n in r0["doc"]["nodes"]}
LE = {e["id"]: e for e in r0["doc"]["edges"]}
gone_n = sorted(i for i in NEW_N if i in LN)
gone_e = sorted(i for i in NEW_E if i in LE)
foreign = [i for i, e in LE.items() if i not in NEW_E and any(
    e[k]["node"] in NEW_N or (e[k]["node"] in NEW_PORTS and e[k]["port"] in NEW_PORTS[e[k]["node"]]) for k in ("from", "to"))]
busy = [lk for lk in r0["locks"] if lk.get("key") in NEW_N | set(TEAM_GROUPS)]
stock = call("GET", f"/api/flows/{QF}/stock").get("boxes", {})
held = {i: stock[i] for i in NEW_N if stock.get(i)}
print("จะเอาออก:", len(gone_n), "ชิ้น ·", len(gone_e), "ท่อ (จาก", len(NEW_N), "/", len(NEW_E), "ที่ติดตั้ง)")
print("คืนพอร์ตออกของ:", ", ".join(t["ป้าย"] for t in TEAM_GROUPS.values()))
print("Agent ที่จะลบ:", ", ".join(f"{a['name']} ({a['id']})" for a in made) or "ไม่มี")
print("ของค้างในกล่องของใหม่:", json.dumps(held, ensure_ascii=False)[:600] if held else "ไม่มี")
if foreign:
    sys.exit(f"หยุด: มีท่ออื่นต่อกับของที่จะเอาออก {foreign} · ดูก่อนว่าใครต่อ")
if busy:
    sys.exit(f"หยุด: มีคนเปิดตั้งค่ากล่องที่จะแตะ {busy}")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อน)")
if held and "--ทิ้งของค้าง" not in sys.argv:
    sys.exit("หยุด: มีของค้างในกล่องของใหม่ · ถามคุณTop ก่อน แล้วใส่ --ทิ้งของค้าง ถ้าให้ทิ้ง")

# 3) ปิดวาล์วของใหม่ก่อน (ไม่ให้มีงานไหลเข้าระหว่างเอาออก)
for v in ADD["วาล์ว"]:
    if v["รหัส"] in LN:
        call("POST", "/api/valves", {"flow": F, "gate": v["รหัส"], "open": False})

# 4) เอาออกในห้อง: ท่อก่อน แล้วชิ้นในกรุ๊ป แล้วกรุ๊ป · คืนพอร์ตออกของกรุ๊ปทีม
ops = [{"k": "edge", "id": i, "v": None} for i in gone_e]
ops += [{"k": "node", "id": i, "del": True} for i in sorted(gone_n, key=lambda i: LN[i]["kind"] == "group")]
ops += [{"k": "node", "id": g, "set": {"outputs": on[g]["outputs"]}} for g in TEAM_GROUPS if g in LN]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

# 5) ตรวจว่ากลับเหมือนเดิมตรงที่แตะ
g = doc(CID)["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
left = [i for i in NEW_N if i in GN] + [i for i in NEW_E if i in GE]
left += [t["ป้าย"] for gid, t in TEAM_GROUPS.items() if GN.get(gid, {}).get("outputs") != on[gid]["outputs"]]
print("ยังไม่กลับ:", left or "ไม่มี")

# 6) ลบ Agent ที่สร้าง (หลังไม่มีกล่องถือแล้ว)
if made:
    r = call("POST", f"/api/flows/{QF}/agents/delete", {"ids": [a["id"] for a in made]})
    print("ลบ Agent:", r.get("deleted"), "· ข้าม:", r.get("skipped"), "· ไม่พบ:", r.get("missing"), "· เลิกทำ:", r.get("undo"))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
