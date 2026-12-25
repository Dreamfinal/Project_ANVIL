"""เฝ้า 1 · กล่อง 4.1ก อ่านข่าว ติดป้าย ได้ Agent ผิดตัว → ใส่ Agent ติดป้ายคืน + ส่งข่าวที่พังกลับไปรอหน้า 4.1ก (5 ธ.ค. 2569)

เกิดอะไร (ดูจาก edit_log + คลัง Agent ของเฝ้า 1):
- 06:23 ติดตั้ง.py แปะ "4.1ก อ่านข่าว ติดป้าย v2" (ag_eabd4db41e9eac58) ที่กล่อง b_v2w1_41 ถูกต้อง
- 06:33:39 Agent "4.1 บก.คัดข่าว v2" (ag_fc82e8ae707d94f3 ที่คุณTop ลบไปตอน 03:19) เกิดใหม่ในคลัง หมวดว่าง
- 06:33:44 "หัวหน้า" แปะ Agent นั้นทับที่กล่อง 4.1ก · ทางเดียวในโค้ดที่สร้าง Agent รหัสเดิมแบบนี้ฝั่งเจ้าของ =
  หน้าผังตอนเปิดขึ้นมา "ย้าย Agent ของกล่องเดิมเข้าคลัง" (editor/src/agents/useLibrary.ts) จากสำเนาผังเก่าในเบราว์เซอร์
- 10:20 คุณTop กด ▶ 4.1ก → 29 งานพังทันที ("ต้องมีทางออกชื่อ ผ่าน ตกรอบ ซ้ำ" = กติกาของ Agent เก่า) · ข่าว 29 ชิ้นลง 4.4 พักงาน

สคริปต์นี้: เช็กว่าไม่มีรอบค้างที่แตะกรุ๊ป 4 และไม่มีใครเปิดกล่อง → ใส่ Agent ติดป้าย (รุ่นล่าสุดในคลัง) ที่กล่อง 4.1ก
→ publish ผังตอนนี้ → "↻ ทำใหม่" เฉพาะชิ้นใน 4.4 ที่พังที่ 4.1ก ด้วยข้อความ Agent เก่านี้ (กลับไปรอหน้า 4.1ก รอ ▶)
python แก้_Agentหลุด.py (ดูอย่างเดียว) · --go
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-41-agentfix"
GO = "--go" in sys.argv
G4, BOX, PARK = "g_v2w1_cut", "b_v2w1_41", "t_v2w1_park"
RIGHT, WRONG = "ag_eabd4db41e9eac58", "ag_fc82e8ae707d94f3"  # 4.1ก อ่านข่าว ติดป้าย v2 · 4.1 บก.คัดข่าว v2 (เก่า)
WRONG_ERROR = 'กล่องนี้ต้องมีทางออกชื่อ "ผ่าน" "ตกรอบ" และ "ซ้ำ"'


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running(doc) -> str | None:
    """รอบที่ยังวิ่งและแตะกรุ๊ป 4 (แบบเดียวกับ ติดตั้ง.py)"""
    parent = {n["id"]: n.get("parent") for n in doc["nodes"]}
    g4_label = next((n.get("label") for n in doc["nodes"] if n["id"] == G4), None)
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] in ("stopped", "finished", "cancelled", "failed"):
            continue
        rng = st.get("range") or {}
        ends = {i for i in (rng.get("from"), rng.get("to")) if i}
        if not rng or {parent.get(i) for i in ends} & {G4} or (rng.get("group") and rng["group"] == g4_label):
            return f"รอบ {x['run_id']} ยัง {st['state']} และแตะกรุ๊ป 4"
    return None


def box_agent(doc) -> dict:
    return next(n for n in doc["nodes"] if n["id"] == BOX)["executor"].get("agent") or {}


def bad_pieces() -> list[str]:
    s = call("GET", f"/api/flows/{QF}/stock/{PARK}")
    return [i for p in s["pieces"] if ((p.get("data") or {}).get("failed") or {}).get("box") == BOX
            and WRONG_ERROR in (p["data"]["failed"].get("error") or "")
            for i in p["ids"]]


r0 = room()
lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [RIGHT]})["agents"][0]
now = box_agent(r0["doc"])
busy = running(r0["doc"])
locks = [lk for lk in r0.get("locks", []) if lk.get("key") == BOX]
ids = bad_pieces()
print("กล่อง 4.1ก ตอนนี้ใช้:", now.get("name"), now.get("id"))
print("จะใส่:", lib["name"], lib["id"], lib["rev"][:10])
print("รอบค้าง:", busy or "ไม่มี", "· คนเปิดกล่อง:", locks or "ไม่มี", "· ชิ้นใน 4.4 ที่จะส่งกลับ:", len(ids))
if busy or locks:
    sys.exit("ไม่ทำ: มีรอบค้างที่แตะกรุ๊ป 4 หรือมีคนเปิดกล่อง")
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)")

if now.get("id") != RIGHT or now.get("rev") != lib["rev"]:
    ex = {**lib["def"], "agent": {"id": lib["id"], "name": lib["name"], "rev": lib["rev"]}}
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [],
                                              "ops": [{"k": "node", "id": BOX, "set": {"executor": ex}}]})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
for _ in range(10):
    call("POST", f"/api/live/{QF}/flush", {})
    now = box_agent(room()["doc"])
    if now.get("id") == RIGHT and now.get("rev") == lib["rev"]:
        break
    time.sleep(1.5)
print("กล่อง 4.1ก ใช้:", now.get("name"), now.get("id"))
if now.get("id") != RIGHT:
    sys.exit("หยุด: ห้องผังยังไม่รับ Agent ติดป้าย")
check = call("GET", f"/api/flows/{QF}/check")
print("ตรวจผัง:", check.get("counts"))

if ids:
    doc = {"schema": "anvil-flow/1", **room()["doc"]}
    v = call("POST", f"/api/flows/{QF}/publish", doc)
    r = call("POST", f"/api/flows/{QF}/stock/redo", {"version_id": v["version_id"], "store": PARK, "ids": ids})
    print("ส่งกลับ:", json.dumps({k: v for k, v in r.items() if k != "log"}, ensure_ascii=False)[:800])
print("ชิ้นใน 4.4 ที่ยังพังด้วย Agent เก่า:", len(bad_pieces()))
print("เสร็จ")
