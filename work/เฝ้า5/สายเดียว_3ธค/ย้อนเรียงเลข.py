"""ย้อน เรียงเลขใหม่.py: Agent กลับเป็นชื่อ หมวด และไฟล์เดิม (สำรอง_ก่อนเรียงเลข.json) · กล่องที่ต่างจากตอนสำรองกลับเป็นแบบเดิม
· กลุ่ม "1 · บก.แปล สั่งงาน" ออก · ท่อกลับเป็นแบบเดิม · ไม่ใส่ --go = ดูอย่างเดียว"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import QF, call, doc  # noqa: E402

H = Path(__file__).resolve().parent
b = json.loads((H / "สำรอง_ก่อนเรียงเลข.json").read_text(encoding="utf-8"))
old = b["doc"]
ON, OE = {n["id"]: n for n in old["nodes"]}, {e["id"]: e for e in old["edges"]}
r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
cur = r0["doc"]
CN, CE = {n["id"]: n for n in cur["nodes"]}, {e["id"]: e for e in cur["edges"]}
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": list(b["agents"])})["agents"]}
for aid, was in b["agents"].items():
    print("Agent", lib[aid]["name"], "→", was["name"])
    if "--go" in sys.argv:
        r = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"name": was["name"], "category": was["category"], "def": was["def"], "base": lib[aid]["rev"]})
        lib[aid] = r.get("agent", r)
ops = []
for nid, n in ON.items():
    if CN.get(nid) != n:
        s = {k: v for k, v in n.items() if k != "id"}
        ag = (n.get("executor") or {}).get("agent")
        if ag and ag["id"] in lib:
            r = lib[ag["id"]]
            s["executor"] = {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}
        ops.append({"k": "node", "id": nid, "set": s})
ops += [{"k": "node", "id": nid, "del": True} for nid in CN if nid not in ON]
for eid, e in OE.items():
    if CE.get(eid) != e:
        ops.append({"k": "edge", "id": eid, "v": {k: v for k, v in e.items() if k != "id"}})
ops += [{"k": "edge", "id": eid, "v": None} for eid in CE if eid not in OE]
print(f"การแก้ผัง {len(ops)} ข้อ")
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อนกลับ)")
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5renum", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops, "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
