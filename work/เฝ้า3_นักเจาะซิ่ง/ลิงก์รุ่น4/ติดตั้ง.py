"""ใส่ด่านลิงก์รุ่น 4 ในเฝ้า 3 เจาะข้อมูล (ทีมแจ้งผ่านคุณTop 1 ธ.ค. 2569 · คุณTop "ทำตามแผน")
รุ่น 4: ลิงก์ที่ต่างกันแค่ตัวคั่นคำ (+ · %2B · %20 · %C2%A0) ซ่อมเป็นที่อยู่ของเครื่องมือ/ไฟล์เมื่อตรงเส้นเดียว · ข้อความตีกลับบอกจุดที่ต่าง
1.1–1.11 นักเจาะ.rules.py · 2.1 นักตรวจตัวเลข.rules.py · 2.2 บก.คัดหลักฐาน.rules.py (ส่วนลิงก์เหมือนกันทั้งสามไฟล์)
ทดสอบ: เล่นงานจริงสองข่าว.py (6/6) · ทดสอบสองเส้นกำกวม.py · test_dig2_รุ่น2.py (21/21) · replay.py (งานที่เครื่องยังเก็บไว้ 6 งาน)
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่องเหล่านี้ หรือกติกาในกล่องไม่ใช่ เดิม/ · สำรองก่อน · ไม่ใส่ --go = ดูอย่างเดียว"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))  # a.py: ตัวช่วยเรียก Server (คัดมาจากรุ่น 3)
from a import call, q, doc, API  # noqa: E402

F = "เฝ้า 3 เจาะข้อมูล"
QF = q(F)
FILES = ("นักเจาะ.rules.py", "นักตรวจตัวเลข.rules.py", "บก.คัดหลักฐาน.rules.py")
GO = "--go" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731

if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs")
for x in (rs if isinstance(rs, list) else rs["runs"])[:20]:
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
r0 = doc(F)
boxes = [n for n in r0["doc"]["nodes"] if ((n.get("executor") or {}).get("form") or {}).get("rules", {}).get("name") in FILES]
if len(boxes) != 13:
    sys.exit(f"กล่องที่ใช้กติกาสามไฟล์นี้ไม่ใช่ 13 กล่อง ({len(boxes)})")
locked = [b["label"] for b in boxes if any(b["id"] in json.dumps(lk) for lk in r0["locks"])]
if locked:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่: {locked}")
refs, plan, bad = {}, [], []
for name in FILES:
    data = (H / "ใหม่" / name).read_bytes()
    if GO:
        urllib.request.urlopen(urllib.request.Request(f"{API}/api/blobs/{sha(data)}", data=data, method="PUT",
                                                      headers={"Content-Type": "application/octet-stream"})).read()
    refs[name] = {"name": name, "sha256": sha(data), "size": len(data)}
for b in boxes:
    name = b["executor"]["form"]["rules"]["name"]
    ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [b["executor"]["agent"]["id"]]})["agents"][0]
    ok = (ag["def"]["form"]["rules"]["sha256"] == sha((H / "เดิม" / name).read_bytes())
          and b["executor"]["agent"]["rev"] == ag["rev"])
    print(b["label"], "·", name, "·", "ฉบับเดิมตรง" if ok else "ไม่ใช่ฉบับเดิม!")
    if not ok:
        bad.append(b["label"])
    plan.append((b, ag, name))
if bad:
    sys.exit(f"ไม่แก้ เพราะกล่องเหล่านี้ไม่ใช่ฉบับเดิม: {bad}")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อแก้)")
(H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps({b["id"]: {"node": b, "agent": ag} for b, ag, _ in plan},
                                                     ensure_ascii=False, indent=1), encoding="utf-8")
ops = []
for b, ag, name in plan:
    r = call("PUT", f"/api/flows/{QF}/agents/{ag['id']}",
             {"def": {**ag["def"], "form": {**ag["def"]["form"], "rules": refs[name]}}, "base": ag["rev"]})
    r = r.get("agent", r)
    ops.append({"k": "node", "id": b["id"], "set": {"executor": {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}}})
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-link4", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops,
                                           "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
got = {n["id"]: n for n in doc(F)["doc"]["nodes"]}
miss = []
for b, _, name in plan:
    ex = got[b["id"]]["executor"]
    lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [ex["agent"]["id"]]})["agents"][0]
    if not (ex["form"]["rules"] == refs[name] == lib["def"]["form"]["rules"] and ex["agent"]["rev"] == lib["rev"]
            and got[b["id"]].get("on_fail")):
        miss.append(b["label"])
print("ใส่ครบ 13 กล่อง" if not miss else f"ไม่ครบ: {miss}", "· ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
