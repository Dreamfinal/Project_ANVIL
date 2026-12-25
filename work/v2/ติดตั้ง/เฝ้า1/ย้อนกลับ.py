"""เฝ้า 1 · ย้อน ติดตั้ง.py (กรุ๊ป "4 · คัดข่าว v2")

ลบเฉพาะของที่เพิ่ม: โหนดและท่อใน เพิ่ม.json + Agent "4.1 บก.คัดข่าว v2" (รหัสจาก ติดตั้งแล้ว.json · ไม่มีไฟล์ = หาจากชื่อในคลัง)
ของทีม: ติดตั้ง.py ไม่ได้แก้ของทีมเลย (แค่ต่อท่อใหม่ออกจากช่องเดิมของกรุ๊ป 1) · สคริปต์นี้เทียบของทีมที่แตะ (กรุ๊ป 1 ช่องออก ·
ท่อ e_cab256a · ตู้ของทีม) กับ สำรอง_ก่อนติดตั้ง.json แล้วพิมพ์ที่ต่าง · ใส่ --คืนของทีม ถึงจะเขียนทับกลับเป็นแบบในสำรอง
(ค่าเริ่มต้นไม่เขียนทับ เพราะที่ต่างน่าจะเป็นทีมแก้เองหลังติดตั้ง)
หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดตั้งค่าของที่จะลบ · ยังมีงานค้างในกล่อง/ตู้/ที่เก็บของกรุ๊ป 4 (ไปปล่อยหรือลบที่ 📦 ก่อน)
สวิตช์ของวาล์วกับตู้ v2 ถูกตั้งเป็นปิดก่อนลบ (บันทึกสวิตช์ค้างใน Server ได้ ไม่มีผลเพราะไม่มีเกตรหัสนั้นแล้ว)
Note "ลำดับเทรนด์" ไม่แตะ · ไม่ใส่ --go = ดูอย่างเดียว
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# ค่าเดียวกับ ติดตั้ง.py (คัดมา เพราะ import ไฟล์นั้นจะรันการเช็กของมัน)
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-install-w1"
AGENT_NAME = "4.1 บก.คัดข่าว v2"
G1, G1_OUT, TEAM_CAB, TEAM_EDGE = "g_337ha563d", "tp_5sp6te398", "t_cab256w1", "e_cab256a"
H = Path(__file__).resolve().parent
GO = "--go" in sys.argv
GIVE_BACK = "--คืนของทีม" in sys.argv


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


added = json.loads((H / "เพิ่ม.json").read_text(encoding="utf-8"))
NODES, EDGES = added["nodes"], added["edges"]
SWITCHES = [v["รหัส"] for v in added["วาล์ว"] if v["รหัส"] in ("t_v2w1_valve", "t_v2w1_cab")]
backup = json.loads((H / "สำรอง_ก่อนติดตั้ง.json").read_text(encoding="utf-8")) if (H / "สำรอง_ก่อนติดตั้ง.json").exists() else None
done = json.loads((H / "ติดตั้งแล้ว.json").read_text(encoding="utf-8")) if (H / "ติดตั้งแล้ว.json").exists() else None

# 1) ไม่มีรอบค้าง (ดูอย่างเดียว: บอกแล้วดูต่อ · --go: หยุด)
busy = "มีรอบที่ Server เริ่มเองกำลังรัน" if call("GET", f"/api/flows/{QF}/server-run").get("run") else None
for x in [] if busy else call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        busy = f"รอบ {x['run_id']} ยัง {st['state']}"
        break
print("รอบรันค้าง:", busy or "ไม่มี")
if busy and GO:
    sys.exit(f"ไม่ย้อน: {busy} · รอให้จบก่อน")

# 2) ของที่จะลบ
r0 = doc()
cur = r0["doc"]
CN, CE = {n["id"]: n for n in cur["nodes"]}, {e["id"]: e for e in cur["edges"]}
here_n, here_e = [i for i in NODES if i in CN], [i for i in EDGES if i in CE]
print(f"ของที่เพิ่มที่ยังอยู่: โหนด {len(here_n)}/{len(NODES)} · ท่อ {len(here_e)}/{len(EDGES)}")
other = [e["id"] for e in cur["edges"] if e["id"] not in EDGES and ({e["from"]["node"], e["to"]["node"]} & set(NODES))]
if other:
    print("  ท่อที่คนอื่นต่อเข้าของที่เพิ่มภายหลัง (จะลบไปด้วย เพราะปลายหายแล้ว):", other)
locks = [lk for lk in r0["locks"] if lk.get("key") in set(NODES)]
if locks:
    sys.exit(f"มีคนเปิดตั้งค่าของที่จะลบ {locks}")
stock = call("GET", f"/api/flows/{QF}/stock")["boxes"]
held = {i: stock[i] for i in NODES if any(v for k, v in (stock.get(i) or {}).items() if isinstance(v, int) and k != "files")
        or ((stock.get(i) or {}).get("cabinet") or {}).get("kept")}
print("งานค้างในของที่เพิ่ม:", json.dumps(held, ensure_ascii=False)[:600] if held else "ไม่มี")

lib = call("GET", f"/api/flows/{QF}/agents")["agents"]
aid = (done or {}).get("agent", {}).get("id") or next((a["id"] for a in lib if a["name"] == AGENT_NAME), None)
print("Agent ที่จะลบ:", aid or "ไม่มีในคลัง")

# 3) ของทีมที่แตะ เทียบกับสำรอง
ops_team = []
if backup:
    BN, BE = {n["id"]: n for n in backup["doc"]["nodes"]}, {e["id"]: e for e in backup["doc"]["edges"]}
    if (CN.get(G1) or {}).get("outputs") != BN[G1].get("outputs"):
        print("  ต่าง: ช่องออกของกรุ๊ป 1")
        ops_team.append({"k": "node", "id": G1, "set": {"outputs": BN[G1]["outputs"]}})
    if CN.get(TEAM_CAB) != BN.get(TEAM_CAB):
        print("  ต่าง: 🗂 ตู้ของทีม")
        ops_team.append({"k": "node", "id": TEAM_CAB, "set": {k: v for k, v in BN[TEAM_CAB].items() if k != "id"},
                         **({} if TEAM_CAB in CN else {"new": True})})
    if {k: (CE.get(TEAM_EDGE) or {}).get(k) for k in ("from", "to")} != {k: BE[TEAM_EDGE].get(k) for k in ("from", "to")}:
        print("  ต่าง: ท่อ e_cab256a")
        ops_team.append({"k": "edge", "id": TEAM_EDGE, "v": {k: v for k, v in BE[TEAM_EDGE].items() if k != "id"}})
    print("ของทีมที่แตะ:", "เหมือนสำรองทุกอย่าง" if not ops_team else
          ("จะคืนเป็นแบบในสำรอง" if GIVE_BACK else "ต่างจากสำรอง (ไม่คืน · ใส่ --คืนของทีม ถ้าจะคืน)"))
else:
    print("ไม่มี สำรอง_ก่อนติดตั้ง.json (ยังไม่เคยติดตั้งด้วย --go) · เทียบของทีมไม่ได้")

if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อนกลับ)")
if held:
    sys.exit("ไม่ย้อน: ยังมีงานค้างในของที่เพิ่ม · ปล่อยหรือลบที่ 📦 ก่อน (ข่าวในตู้/ที่เก็บจะหายไปกับเกต)")

# 4) ปิดสวิตช์ → ลบท่อ → ลบโหนด (ในกรุ๊ปก่อน แล้วกรุ๊ป) → คืนของทีมถ้าสั่ง
for gid in SWITCHES:
    if gid in CN:
        print("ปิด", gid, call("POST", "/api/valves", {"flow": F, "gate": gid, "open": False}))
ops = [{"k": "edge", "id": i, "v": None} for i in [*here_e, *other]]
kids = [i for i in here_n if CN[i].get("parent")]
ops += [{"k": "node", "id": i, "del": True} for i in [*kids, *[i for i in here_n if i not in kids]]]
ops += ops_team if GIVE_BACK else []
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
if aid:
    print("ลบ Agent", call("POST", f"/api/flows/{QF}/agents/delete", {"ids": [aid]}))
g = doc()["doc"]
left = [i for i in NODES if i in {n["id"] for n in g["nodes"]}] + [i for i in EDGES if i in {e["id"] for e in g["edges"]}]
print("ยังเหลือ:", left or "ไม่มี")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
