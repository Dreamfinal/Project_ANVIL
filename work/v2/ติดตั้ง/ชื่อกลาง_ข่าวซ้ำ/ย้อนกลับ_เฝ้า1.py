"""ย้อน เฝ้า1.py: คืนผังกรุ๊ป "4 · คัดข่าว v2" + Agent 4.1 ให้เหมือน สำรอง_เฝ้า1.json · ไม่ใส่ --go = ดูอย่างเดียว
- ลบ: เกต 4.0 ถังจำ · ถัง 4.5 ข่าวซ้ำ · ท่อใหม่ 3 เส้น · คืน: กล่อง 4.1 (ช่องออก Note ทำพร้อมกัน ตำแหน่ง) ท่อวาล์ว ตำแหน่งในกรุ๊ป ขนาดกรุ๊ป
- คืน Agent 4.1 เป็น def เดิม · Note "ข่าวที่ส่งต่อแล้ว v2" กับถังจำ "สาย v2 · ข่าวเข้าคัด" เก็บไว้ (ไม่มีใครใช้แล้ว ลบมือได้ถ้าต้องการ)
- หยุดถ้ามีรอบค้างหรือมีคนเปิดของในกรุ๊ป · ไม่แตะของทีม
"""
import json
import sys
from pathlib import Path

sys.argv.append("--ดูเท่านั้น") if "--go" not in sys.argv else None
H = Path(__file__).resolve().parent
src = (H / "เฝ้า1.py").read_text(encoding="utf-8").split('print("== เช็ก ==")')[0]
ns = {"__file__": str(H / "เฝ้า1.py"), "__name__": "ย้อน"}
exec(compile(src, "เฝ้า1.py", "exec"), ns)  # ใช้ค่าคงที่และ call/doc/running ชุดเดียวกับ เฝ้า1.py
call, doc, running = ns["call"], ns["doc"], ns["running"]
QF, F, CID = ns["QF"], ns["F"], ns["CID"]
GO = "--go" in sys.argv
bak = json.loads((H / "สำรอง_เฝ้า1.json").read_text(encoding="utf-8"))
OLD = {n["id"]: n for n in bak["doc"]["nodes"]}
OLDE = {e["id"]: e for e in bak["doc"]["edges"]}
put_back = [ns["G4"], ns["VALVE"], ns["BOX"], ns["CAB"], ns["CUT"], ns["PARK"], ns["SEND"]]
ops = [{"k": "node", "id": i, "set": {k: v for k, v in OLD[i].items() if k not in ("id", "executor")}} for i in put_back]
ops += [{"k": "node", "id": i, "del": True} for i in (ns["MEM"], ns["DUP"])]
ops += [{"k": "edge", "id": i, "v": None} for i in ns["E_NEW"]]
ops.append({"k": "edge", "id": ns["E_VALVE"], "v": {k: v for k, v in OLDE[ns["E_VALVE"]].items() if k != "id"}})
r0 = doc()
busy = running()
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in set(put_back) | {ns["MEM"], ns["DUP"]}]
print("รอบค้าง:", busy or "ไม่มี", "· คนเปิด:", locks or "ไม่มี")
print("จะคืน", len(put_back), "โหนด · ลบ 2 เกต + 3 ท่อ · คืนท่อวาล์ว · คืน Agent 4.1 เป็น rev", bak["agent"]["rev"][:10])
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อน)")
if busy or locks:
    sys.exit("ไม่ย้อน: มีรอบค้างหรือมีคนเปิด")
lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ns["AGENT_ID"]]})["agents"][0]
a = call("PUT", f"/api/flows/{QF}/agents/{ns['AGENT_ID']}", {"def": bak["agent"]["def"], "base": lib["rev"]})
a = a.get("agent", a)
ops[2]["set"]["executor"] = {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
r1 = doc()
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r1["epoch"], "since": r1["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
