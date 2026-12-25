"""ก๊อปความจำ "ข่าวที่จองแล้ว" และ "หัวข้อข่าว" ของ 10 กรุ๊ปรายเว็บ ไปใส่ถังของกรุ๊ปรวม (ถังเดิมไม่แตะ) จะได้ไม่หยิบข่าวที่ทำไปแล้ว
ANVIL ไม่มีคำสั่งเติมถัง จึงเขียนฐานข้อมูลตรงๆ ด้วยตัวคิดรหัสของ ANVIL เอง (anvil.memory) · เวลาเดิมคงไว้ (จำ 30 วันนับจากวันที่ทำจริง)
python ก๊อปถัง.py = ดูอย่างเดียว · --go = ก๊อป (รันซ้ำได้ เติมเฉพาะที่ยังไม่มี เช่นหลังรันกรุ๊ปรายเว็บไปอีก) · --คืน = เอาเฉพาะที่สคริปต์นี้ใส่ออก"""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H.parents[1] / "server")]
from pymongo import MongoClient  # noqa: E402
from anvil.memory import BUCKETS, ENTRIES, KEYS, _kdoc_id, normalise  # noqa: E402
from สร้างไฟล์ import NUM  # noqa: E402

NEW = {"ข่าว": "v2 · ข่าวรวมทุกเว็บ ที่จองแล้ว", "หัวข้อ": "v2 · หัวข้อข่าวรวมทุกเว็บ"}
OLD = {"ข่าว": "v2 · ข่าว {} ที่จองแล้ว", "หัวข้อ": "v2 · หัวข้อข่าว {}"}
KID = {"ข่าว": "value:url", "หัวข้อ": "value:หัวข้อกับวัน"}


def copy(c, go):
    total = {}
    for kind, bucket in NEW.items():
        for site in NUM:
            for e in c[ENTRIES].find({"bucket": OLD[kind].format(site)}).sort("at", 1):
                shown = e["fields"][KID[kind]]
                shown = f"{site} · {shown}" if kind == "หัวข้อ" else shown  # ช่องหัวข้อของกรุ๊ปรวมขึ้นต้นด้วยชื่อเว็บ
                norm, t = normalise(shown), total.setdefault(kind, [0, 0])
                key = _kdoc_id(bucket, KID[kind], norm)
                if c[KEYS].find_one({"_id": key}):
                    t[1] += 1
                    continue
                t[0] += 1
                if go:
                    eid = f"me_all_{e['_id'][3:]}"
                    c[ENTRIES].insert_one({**e, "_id": eid, "bucket": bucket, "label": shown[:200] if kind == "หัวข้อ" else e["label"],
                                           "fields": {KID[kind]: shown}, "text": shown[:3000], "sims": {KID[kind]: norm[:2000]}})
                    c[KEYS].insert_one({"_id": key, "bucket": bucket, "entry": eid, "at": e["at"]})
        if go:
            c[BUCKETS].update_one({"_id": bucket}, {"$setOnInsert": {"created_at": datetime.now(timezone.utc), "by": "เฝ้า 1 เฝ้าคู่แข่ง"}}, upsert=True)
    return total


if __name__ == "__main__":
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True).anvil
    if "--คืน" in sys.argv:
        for b in NEW.values():
            ids = [e["_id"] for e in c[ENTRIES].find({"bucket": b, "_id": {"$regex": "^me_all_"}}, {"_id": 1})]
            print(b, "เอาออก", c[KEYS].delete_many({"bucket": b, "entry": {"$in": ids}}).deleted_count, c[ENTRIES].delete_many({"_id": {"$in": ids}}).deleted_count)
    else:
        go = "--go" in sys.argv
        for kind, (n, had) in copy(c, go).items():
            print(f"{NEW[kind]}: {'ใส่' if go else 'จะใส่'} {n} · มีอยู่แล้ว {had} · ตอนนี้ในถัง {c[ENTRIES].count_documents({'bucket': NEW[kind]})}")
