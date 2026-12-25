"""ย้อน ติดตั้ง.py: Agent ที่แก้กลับเป็นฉบับใน สำรอง_ก่อนติดตั้ง.json · ผังกลับเป็นแบบเดิมเฉพาะส่วนที่สายเดียวแตะ
(กลุ่ม 1 2 3 · 2.1 · 2.6 · 1.1ข · ประตู 2.6ก กลับมา · 2.5ข ออก · ท่อที่ตัด/เพิ่ม) · ส่วนอื่นของผังที่คนอื่นแก้หลังติดตั้งไม่แตะ
Agent "2.5ข หยิบใบสั่งแปล" ค้างอยู่ในคลัง (ไม่มีกล่องใช้) · ไม่ใส่ --go = ดูอย่างเดียว"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import QF, call, doc  # noqa: E402
import line_layout as T  # noqa: E402

H = Path(__file__).resolve().parent
b = json.loads((H / "สำรอง_ก่อนติดตั้ง.json").read_text(encoding="utf-8"))
old = b["doc"]
ON = {n["id"]: n for n in old["nodes"]}
OE = {e["id"]: e for e in old["edges"]}
r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
cur = r0["doc"]
CN = {n["id"]: n for n in cur["nodes"]}
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": list(b["agents"])})["agents"]}
ops = []
for aid, was in b["agents"].items():
    print("Agent", was["name"], "→ ฉบับก่อนติดตั้ง")
    if "--go" in sys.argv:
        r = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": was["def"], "base": lib[aid]["rev"]})
        r = r.get("agent", r)
        lib[aid] = r
for nid, n in CN.items():
    ag = (n.get("executor") or {}).get("agent")
    if ag and ag["id"] in b["agents"]:
        r = lib[ag["id"]]
        ops.append({"k": "node", "id": nid, "set": {"executor": {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}}})
for nid in (T.G1, T.G2, T.G3, T.BRIEF, T.ALT, T.HAND):
    ops.append({"k": "node", "id": nid, "set": {k: ON[nid].get(k) for k in ("inputs", "outputs", "detail") if k in ON[nid]}})
ops.append({"k": "node", "id": T.WAIT, "new": True, "set": ON[T.WAIT]})
ops.append({"k": "node", "id": T.PICKBOX, "del": True})
added = [e["id"] for e in cur["edges"] if e["id"].startswith("e_w5l_")]
ops += [{"k": "edge", "id": x, "v": None} for x in added]
for eid, e in OE.items():
    if T.WAIT in (e["from"]["node"], e["to"]["node"]) or eid in ("e_w5in_g2", "e_rbxrezz2w", "e_w5sheet", "e_dkxlgsme9"):
        ops.append({"k": "edge", "id": eid, "v": {"from": e["from"], "to": e["to"]}})
print(f"การแก้ผัง {len(ops)} ข้อ · ท่อที่ติดตั้งเพิ่ม {added}")
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อนกลับ)")
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5line", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops, "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
