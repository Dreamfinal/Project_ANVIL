"""ทุกครั้งที่ 6.2 เคยพังและเครื่องรับงานเก็บโฟลเดอร์ไว้ (160 ครั้ง ทุกรุ่นกติกา): ใส่กติกาเดิมกับใหม่ เทียบผล"""
import collections, sys
from pathlib import Path
sys.argv = [sys.argv[0], "ใหม่/บก.คัดหลักฐาน.rules.py", "ไม่มี"]
exec(open("ทดสอบ.py", encoding="utf-8").read().split("if WHICH in")[0])
tally = collections.Counter(); rows = []
for d in [d for d in WORK.glob("*/job_*") if (d / "เครื่องมือ/บก.คัดหลักฐาน.rules.py").exists() and (d / "_form_answer.json").exists()]:
    new, _, so = run(d); old, _, _ = run(d, OLD)
    k = ("พัง" if old.get("error") else "ผ่าน") + "→" + ("พัง" if new.get("error") else "ผ่าน")
    tally[k] += 1
    if k == "พัง→ผ่าน": rows.append(f"{d.name}: เดิม {old['error'][:150]} || ใหม่ {so[-260:]}")
    if k == "พัง→พัง" and old["error"] != new["error"]: rows.append(f"{d.name}: ข้อความเปลี่ยน เดิม {old['error'][:120]} || ใหม่ {new['error'][:120]}")
    if k == "ผ่าน→พัง" or (k == "ผ่าน→ผ่าน" and old != new): rows.append(f"!! {d.name} {k} {new.get('error', '')[:200]}")
print(dict(tally)); print("\n".join(rows))
