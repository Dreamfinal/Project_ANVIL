"""ใส่ไฟล์กติกากรรมการไฟล์เดียวให้ทุกสายของเฝ้า 4 (คุณTop 1 ธ.ค. 2569 เย็น: "กรรมการต้องเหมือนกันทุกคนสิ")
ใหม่/w4_desk.py (จาก ทำไฟล์.py · ทดสอบ ทดสอบ.py) → 1.2 1.3 1.4 3.5 (ไฟล์นี้อยู่แล้ว ต่างแค่รายชื่อกล่อง) · Big 1.4 · Nu กรรมการข่าว
เปลี่ยนแค่ไฟล์กติกา ไม่แตะคู่มือ แบบฟอร์ม ผัง หรือท่อ (คู่มือ แบบฟอร์ม โมเดลของกรรมการทั้ง 4 เหมือนกันอยู่แล้ว)
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่อง หรือกล่องถูกแก้ไปจากฉบับเดิม · สำรองก่อน · ไม่ใส่ --go = ดูอย่างเดียว · ย้อนกลับ: ย้อนกลับ.py"""
import hashlib
import json
import sys
from pathlib import Path

from api import QF, call, doc

H = Path(__file__).resolve().parent
GO = "--go" in sys.argv
BACK = "--back" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
ONE = H / "ใหม่" / "w4_desk.py"
MAIN = H / "เดิม" / "b_q4ump70e4" / "rules.py"  # 1.2 1.3 1.4 3.5 shared it before
OLD = {"b_1fvi330e4": MAIN, "b_0czvf90e4": MAIN, "b_q4ump70e4": MAIN, "b_w4judge2": MAIN,
       "b_wkp89cgqf": H / "เดิม" / "b_wkp89cgqf" / "rules.py", "b_nujudge": H / "เดิม" / "b_nujudge" / "rules.py"}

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
for b, old in OLD.items():
    src, dst = (ONE, old) if BACK else (old, ONE)
    n = N[b]
    aid = n["executor"]["agent"]["id"]
    ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
    df = ag["def"]
    checks = {f"กติกาเหมือน {src.relative_to(H).as_posix()}": df["form"]["rules"]["sha256"] == sha(src.read_bytes()),
              "กล่องใช้ Agent ฉบับล่าสุด": n["executor"]["agent"]["rev"] == ag["rev"],
              "ในผังเหมือนคลัง": n["executor"]["form"]["rules"]["sha256"] == df["form"]["rules"]["sha256"]}
    print(n["label"], "·", checks)
    if not all(checks.values()):
        bad.append(n["label"])
    data = dst.read_bytes()
    plan.append((b, aid, ag, {**df, "form": {**df["form"], "rules": {**df["form"]["rules"], "sha256": sha(data), "size": len(data)}}}, data))
if bad:
    sys.exit(f"ไม่แก้ เพราะถูกแก้ไปจากฉบับเดิม: {bad}")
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
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-one-judge", "epoch": r0["epoch"], "since": r0["rev"], "ops": sync,
                                          "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

GN = {n["id"]: n for n in doc()["doc"]["nodes"]}
for b, old in OLD.items():
    want = sha((old if BACK else ONE).read_bytes())
    ex = GN[b]["executor"]
    lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
    ok = ex["form"]["rules"]["sha256"] == want == lib["def"]["form"]["rules"]["sha256"] and ex["agent"]["rev"] == lib["rev"]
    print(GN[b]["label"], "ใส่แล้ว" if ok else "ไม่ตรง!")
J = [GN[b]["executor"] for b in ("b_q4ump70e4", "b_w4judge2", "b_wkp89cgqf", "b_nujudge")]
same = {k: len({json.dumps(e.get(k) if k != "rules" else e["form"]["rules"]["sha256"], ensure_ascii=False, sort_keys=True) for e in J}) == 1
        for k in ("agents_md", "rules", "model", "effort", "provider", "internet", "attach_kb", "examples")}
same["schema"] = len({e["form"]["schema"]["sha256"] for e in J}) == 1
print("กรรมการ 4 คนเหมือนกัน:", same)
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
