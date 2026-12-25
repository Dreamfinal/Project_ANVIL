"""ใส่ "กรรมการไม่ตีตกงานคะแนนต่ำ" ในเฝ้า 4 จริง (คุณTop 1 ธ.ค. 2569 เย็น: "ได้กี่คะแนนก็ตีผ่านหมด" แต่ยังส่งกลับให้แก้ 1 รอบ
แล้วเลือกรอบที่คะแนนสูงสุด) · เปลี่ยนแค่ไฟล์กติกา (ใหม่/ จาก ทำไฟล์.py · ทดสอบ ทดสอบ.py) ไม่แตะผัง คู่มือ ท่อ หรือกล่องอื่น:
- main  w4_desk.py       → 1.2 1.3 1.4 3.5 (ไฟล์เดียวกัน ใส่ทั้ง 4 กล่องให้ยังเหมือนกัน)
- big   w4_desk.py       → Big 1.4 กรรมการข่าว
- nu    w4_desk.py       → Nu กรรมการข่าว
- keep  คัดฉบับดีสุด.py   → 1.7 · 3.8 · Big 1.7 · Nu คัดฉบับดีสุดก่อนพัก (w4_desk.py ข้างกล่องไม่เปลี่ยน)
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่อง หรือกล่องถูกแก้ไปจากฉบับใน เดิม/ · สำรองก่อน · ไม่ใส่ --go = ดูอย่างเดียว · ย้อนกลับ: ย้อนกลับ.py"""
import hashlib
import json
import sys
from pathlib import Path

from api import QF, call, doc

H = Path(__file__).resolve().parent
GO = "--go" in sys.argv
BACK = "--back" in sys.argv  # ย้อนกลับ.py: เดิม/ ↔ ใหม่/
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
LANE = {"b_1fvi330e4": "main", "b_0czvf90e4": "main", "b_q4ump70e4": "main", "b_w4judge2": "main",
        "b_wkp89cgqf": "big", "b_nujudge": "nu",
        "b_w4keep1": "keep", "b_w4keep3": "keep", "b_w4keepB": "keep", "b_nukeep": "keep"}
FILE = {"main": "w4_desk.py", "big": "w4_desk.py", "nu": "w4_desk.py", "keep": "คัดฉบับดีสุด.py"}
FROM, TO = ("ใหม่", "เดิม") if BACK else ("เดิม", "ใหม่")


def entry(df: dict, lane: str) -> dict:
    """the file this lane changes, in the box's definition: form rules of an AI box, or one script of a python box"""
    if lane == "keep":
        return next(s for s in df["scripts"] if s["name"] == FILE[lane])
    return df["form"]["rules"]


def with_file(df: dict, lane: str, data: bytes) -> dict:
    if lane == "keep":
        return {**df, "scripts": [{**s, "sha256": sha(data), "size": len(data)} if s["name"] == FILE[lane] else s for s in df["scripts"]]}
    return {**df, "form": {**df["form"], "rules": {**df["form"]["rules"], "sha256": sha(data), "size": len(data)}}}


if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs")
for x in (rs if isinstance(rs, list) else rs["runs"])[:20]:
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
N = {n["id"]: n for n in r0["doc"]["nodes"]}

plan, bad = [], []
for b, lane in LANE.items():
    n = N[b]
    aid = n["executor"]["agent"]["id"]
    ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
    df = ag["def"]
    src, dst = (H / FROM / lane / FILE[lane]).read_bytes(), (H / TO / lane / FILE[lane]).read_bytes()
    checks = {f"ไฟล์เหมือน {FROM}/": entry(df, lane)["sha256"] == sha(src) and entry(df, lane)["name"] == FILE[lane],
              "กล่องใช้ Agent ฉบับล่าสุด": n["executor"]["agent"]["rev"] == ag["rev"],
              "ในผังเหมือนคลัง": entry(n["executor"], lane)["sha256"] == entry(df, lane)["sha256"]}
    print(n["label"], "·", checks)
    if not all(checks.values()):
        bad.append(n["label"])
    plan.append((b, aid, ag, with_file(df, lane, dst), dst))
if bad:
    sys.exit(f"ไม่แก้ เพราะถูกแก้ไปจากฉบับ {FROM}/: {bad}")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อแก้)")

if not BACK:
    (H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps({"agents": {b: ag for b, _, ag, _, _ in plan}}, ensure_ascii=False, indent=1),
                                                encoding="utf-8")
sync = []
for b, aid, ag, new, data in plan:
    call("PUT", f"/api/blobs/{sha(data)}", raw=data, ctype="application/octet-stream")
    r = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": new, "base": ag["rev"]})
    r = r.get("agent", r)
    sync.append({"k": "node", "id": b, "set": {"executor": {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}}})
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-judge-all-out", "epoch": r0["epoch"], "since": r0["rev"], "ops": sync,
                                          "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

GN = {n["id"]: n for n in doc()["doc"]["nodes"]}
for b, lane in LANE.items():
    ex = GN[b]["executor"]
    lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
    want = sha((H / TO / lane / FILE[lane]).read_bytes())
    ok = entry(ex, lane)["sha256"] == want == entry(lib["def"], lane)["sha256"] and ex["agent"]["rev"] == lib["rev"]
    print(GN[b]["label"], f"ใส่ {TO}/ แล้ว" if ok else "ไม่ตรง!")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
