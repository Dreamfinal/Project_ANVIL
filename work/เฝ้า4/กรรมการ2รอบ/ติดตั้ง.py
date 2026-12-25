"""ใส่กรรมการตัดสิน 2 ครั้งในเฝ้า 4 จริง (คุณTop 1 ธ.ค. 2569 บ่าย: "1 รอบ" = ส่งกลับให้เขียนใหม่ 1 ครั้ง แล้วเลือกฉบับดีสุด)
เปลี่ยนแค่ไฟล์กติกา (ใหม่/<ชุด>/ จาก ทำไฟล์.py · ทดสอบ ทดสอบ.py) ไม่แตะผัง คู่มือ ท่อ หรือกล่องอื่น:
- main   w4_desk.py         → 1.2 1.3 1.4 3.5 (ไฟล์เดียวกัน ใส่ทั้ง 4 กล่องให้ยังเหมือนกัน · 0.1 ตอนนี้ใช้ฉบับอื่นแล้ว ไม่แตะ)
- big    w4_desk.py         → Big 1.4 กรรมการข่าว
- nu     w4_desk.py         → Nu กรรมการข่าว
- intern intern_desk_w4.py  → 3.2 3.3 (3.4 ใช้ฉบับอื่น ไม่แตะ)
- nudesk nu_desk.py         → 10 บก.เขียน + นักเขียน Nu 11 โต๊ะ
- bigdesk w4_desk.py        → Big 1.2 Big 1.3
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
NU12 = ["b_ez0l1m9f0", "b_2tneb19f1", "b_pwgdv19f1", "b_tv80da9f1", "b_w8ys688b5", "b_vqgkyv8b6", "b_i3i00h8b6", "b_qcu1jl8b6",
        "b_743gsraa5", "b_8vimiiaa5", "b_7w2n9saa5", "b_nc8yx4aa5"]
LANE = {"b_1fvi330e4": "main", "b_0czvf90e4": "main", "b_q4ump70e4": "main", "b_w4judge2": "main",
        "b_wkp89cgqf": "big", "b_nujudge": "nu", "s5_1": "intern", "s5_2": "intern",
        "b_8ylhmdgqf": "bigdesk", "b_ieigvzgqf": "bigdesk", **{b: "nudesk" for b in NU12}}
FILE = {"main": "w4_desk.py", "big": "w4_desk.py", "nu": "w4_desk.py", "intern": "intern_desk_w4.py", "nudesk": "nu_desk.py",
        "bigdesk": "w4_desk.py"}
FROM, TO = ("ใหม่", "เดิม") if BACK else ("เดิม", "ใหม่")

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
    checks = {f"กติกาเหมือน {FROM}/": df["form"]["rules"]["sha256"] == sha(src) and df["form"]["rules"]["name"] == FILE[lane],
              "กล่องใช้ Agent ฉบับล่าสุด": n["executor"]["agent"]["rev"] == ag["rev"],
              "ในผังเหมือนคลัง": n["executor"]["form"]["rules"]["sha256"] == df["form"]["rules"]["sha256"]}
    print(n["label"], "·", checks)
    if not all(checks.values()):
        bad.append(n["label"])
    rules = {**df["form"]["rules"], "sha256": sha(dst), "size": len(dst)}
    plan.append((b, aid, ag, {**df, "form": {**df["form"], "rules": rules}}, dst))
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
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-judge2", "epoch": r0["epoch"], "since": r0["rev"], "ops": sync, "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

GN = {n["id"]: n for n in doc()["doc"]["nodes"]}
for b, lane in LANE.items():
    ex = GN[b]["executor"]
    lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
    want = sha((H / TO / lane / FILE[lane]).read_bytes())
    ok = ex["form"]["rules"]["sha256"] == want == lib["def"]["form"]["rules"]["sha256"] and ex["agent"]["rev"] == lib["rev"]
    print(GN[b]["label"], f"ใส่ {TO}/ แล้ว" if ok else "ไม่ตรง!")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
