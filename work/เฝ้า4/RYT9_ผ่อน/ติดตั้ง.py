"""ใส่ "ไม่เอ่ยถึงสำนักข่าว แต่ใช้ข่าวของสำนักข่าวได้" ในเฝ้า 4 จริง (คุณTop 1 ธ.ค. 2569 เย็น: "สำนักข่าวต่างๆ เราจะไม่เอ่ยถึงเลย")
เปลี่ยนแค่คู่มือและไฟล์กติกา (ใหม่/ จาก ทำไฟล์.py · ลองด้วย lab.py · ทดสอบ ทดสอบ_กรรมการ.py) ไม่แตะผัง ท่อ หรือกล่องอื่น:
- คู่มือ   1.2 นักเขียนข่าวไทย · 3.2 นักข่าวเขียน · 3.3 นักข่าวเกลา
- กติกา   main/w4_desk.py → 1.2 1.3 1.4 3.5 (ไฟล์เดียวกัน) · intern/intern_desk_w4.py → 3.2 3.3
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
# box → (manual folder or None, rules file under เดิม/ ใหม่/ or None)
BOXES = {"b_1fvi330e4": ("1.2", "main/w4_desk.py"), "b_0czvf90e4": (None, "main/w4_desk.py"),
         "b_q4ump70e4": (None, "main/w4_desk.py"), "b_w4judge2": (None, "main/w4_desk.py"),
         "s5_1": ("3.2", "intern/intern_desk_w4.py"), "s5_2": ("3.3", "intern/intern_desk_w4.py")}
FROM, TO = ("ใหม่", "เดิม") if BACK else ("เดิม", "ใหม่")
md_of = lambda side, tag: (H / side / tag / "AGENTS.md").read_bytes().decode("utf-8")  # noqa: E731
rules_of = lambda side, rel: (H / side / rel).read_bytes()  # noqa: E731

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
for b, (tag, rel) in BOXES.items():
    n = N[b]
    aid = n["executor"]["agent"]["id"]
    ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
    df = ag["def"]
    checks = {f"กติกาเหมือน {FROM}/": df["form"]["rules"]["sha256"] == sha(rules_of(FROM, rel)),
              "กล่องใช้ Agent ฉบับล่าสุด": n["executor"]["agent"]["rev"] == ag["rev"],
              "ในผังเหมือนคลัง": n["executor"]["form"]["rules"]["sha256"] == df["form"]["rules"]["sha256"]
              and n["executor"]["agents_md"] == df["agents_md"]}
    if tag:
        checks[f"คู่มือเหมือน {FROM}/"] = df["agents_md"] == md_of(FROM, tag)
    print(n["label"], "·", checks)
    if not all(checks.values()):
        bad.append(n["label"])
    data = rules_of(TO, rel)
    new = {**df, "form": {**df["form"], "rules": {**df["form"]["rules"], "sha256": sha(data), "size": len(data)}}}
    if tag:
        new["agents_md"] = md_of(TO, tag)
    plan.append((b, aid, ag, new, data))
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
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-no-outlet", "epoch": r0["epoch"], "since": r0["rev"], "ops": sync,
                                          "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

GN = {n["id"]: n for n in doc()["doc"]["nodes"]}
for b, (tag, rel) in BOXES.items():
    ex = GN[b]["executor"]
    lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
    ok = (ex["form"]["rules"]["sha256"] == sha(rules_of(TO, rel)) == lib["def"]["form"]["rules"]["sha256"]
          and ex["agent"]["rev"] == lib["rev"] and (not tag or ex["agents_md"] == md_of(TO, tag) == lib["def"]["agents_md"]))
    print(GN[b]["label"], f"ใส่ {TO}/ แล้ว" if ok else "ไม่ตรง!")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
