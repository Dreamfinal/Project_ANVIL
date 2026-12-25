"""ย้อน จัดกลุ่ม3.py: ตำแหน่งและขนาดกลับเป็นแบบใน สำรอง_ก่อนจัดกลุ่ม3.json (แตะแค่ x y w h) · ไม่ใส่ --go = ดูอย่างเดียว"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import QF, call, doc  # noqa: E402

H = Path(__file__).resolve().parent
old = {n["id"]: n for n in json.loads((H / "สำรอง_ก่อนจัดกลุ่ม3.json").read_text(encoding="utf-8"))["doc"]["nodes"]}
r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
ops = []
for n in r0["doc"]["nodes"]:
    o = old.get(n["id"])
    if not o:
        continue
    s = {k: o[k] for k in ("x", "y", "w", "h") if k in o and o[k] != n.get(k)}
    if s:
        ops.append({"k": "node", "id": n["id"], "set": s})
        print(" ", n.get("label"), s)
print(f"การแก้ {len(ops)} ข้อ")
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อนกลับ)")
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5tidy3", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops, "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
