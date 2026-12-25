"""รอรอบของแล็บไม้บรรทัด เฝ้า 2 จบ (อ่านฐานข้อมูลอย่างเดียว · ลอกจาก เฝ้า1_ด่านประตู_6ธค/แล็บ/รอจบ.py) · python รอจบ.py <run_id>
จบ = ไม่มีงานที่ยังไม่เสร็จ ติดกัน 3 ครั้ง (ตรวจทุก 60 วินาที) · พิมพ์ความคืบหน้าทุก 5 นาที · เกิน 3 ชั่วโมง = เลิกรอ"""
import sys
import time
from collections import Counter

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 2"})["db"]]
rid, END = sys.argv[1], {"DONE", "DEAD", "FAILED", "CANCELLED"}
quiet, t0 = 0, time.time()
while time.time() - t0 < 3 * 3600:
    jobs = list(db.jobs.find({"run_id": rid}, {"box": 1, "status": 1}))
    left = [j for j in jobs if j["status"] not in END]
    quiet = quiet + 1 if jobs and not left else 0
    if quiet >= 3:
        print(f"จบ · {len(jobs)} งาน · {dict(Counter(j['status'] for j in jobs))} · {round((time.time() - t0) / 60)} นาที", flush=True)
        sys.exit(0)
    if int(time.time() - t0) % 300 < 60:
        print(f"{round((time.time() - t0) / 60)} นาที · ค้าง {dict(Counter(j['box'] for j in left))} · เสร็จ {len(jobs) - len(left)}", flush=True)
    time.sleep(60)
sys.exit("เกิน 3 ชั่วโมง ยังไม่จบ")
