"""เฝ้า 1 · ย้อน 🗂 ตู้เอกสาร กลับเป็น 3.2 คัดข่าว ติดเทรนด์ + Delay หน่วงเวลา (จาก สำรอง_ก่อนติดตั้ง.json ของ ติดตั้ง.py)
ปิดช่องออกของตู้ก่อน แล้วเอาตู้ออก · ข่าวที่ยังรออยู่ในตู้ไม่ได้ย้ายไปไหน: ดูที่ 📦 ของตู้ก่อนรัน (ถ้ามีให้ปล่อยออกหรือนำเข้าใหม่เอง)
Note "ลำดับเทรนด์" ไม่ลบ · ไม่ใส่ --go = ดูอย่างเดียว"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ค่าเดียวกับ ติดตั้ง.py (คัดมา เพราะ import ไฟล์นั้นจะรันการติดตั้ง)
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-cabinet256"
B32, DELAY, PARK32, SEND, GT, CAB = "b_5gwpk0396", "t_7ie7lwfye", "t_hboaulv59", "t_6o4hp1a71", "g_vab3q7v7d", "t_cab256w1"
OLD_EDGES = ("e_37bgy0398", "e_lq3jv6398", "e_m2pcdk6kz", "e_ozkjwp8u6", "e_5fdxsok1z", "e_6mfr79m0f", "e_xz1m35335",
             "e_mr56ee398", "e_wft56q399")


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


H = Path(__file__).resolve().parent
old = json.loads((H / "สำรอง_ก่อนติดตั้ง.json").read_text(encoding="utf-8"))
on = {n["id"]: n for n in old["nodes"]}
oe = {e["id"]: e for e in old["edges"]}
r0 = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
now = {n["id"] for n in r0["doc"]["nodes"]}
st = call("GET", f"/api/flows/{QF}/stock")["boxes"].get(CAB)
print("ในตู้ตอนนี้", json.dumps(st, ensure_ascii=False)[:300])
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อย้อน)")
call("POST", "/api/valves", {"flow": F, "gate": CAB, "open": False})
ops = [{"k": "edge", "id": k, "v": None} for k in ("e_cab256a", "e_cab256b", "e_cab256c")]
ops += [{"k": "node", "id": CAB, "del": True}] if CAB in now else []
for i in (B32, DELAY, PARK32):
    n = {k: v for k, v in on[i].items() if k != "id"}
    ops.append({"k": "node", "id": i, "set": n, "new": True})
ops += [{"k": "node", "id": GT, "set": {"inputs": on[GT]["inputs"], "outputs": on[GT]["outputs"]}},
        {"k": "node", "id": SEND, "set": {"x": on[SEND]["x"], "y": on[SEND]["y"]}}]
ops += [{"k": "edge", "id": k, "v": {kk: vv for kk, vv in oe[k].items() if kk != "id"}} for k in OLD_EDGES]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
