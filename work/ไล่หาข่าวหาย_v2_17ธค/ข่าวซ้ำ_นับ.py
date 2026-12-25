"""นับคำตอบของ 4.1ค ใน 24 ชม. (อ่านอย่างเดียว)"""
import json, re, gridfs, collections
from datetime import datetime, timezone
from pymongo import MongoClient
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)
g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs"); d = c.anvil_f_da093f01
since = datetime(2026, 12, 16, 12, 40, tzinfo=timezone.utc)
K = collections.Counter(); ex = collections.defaultdict(list)
for j in d.jobs.find({"box": "b_v2w1_41c", "status": "DONE", "created_at": {"$gte": since}}, {"logs": 1}):
    log = g.open_download_stream_by_name(j["logs"][-1]["sha256"]).read().decode("utf-8", "replace")
    a = re.findall(r'\{[^{}]*"เรื่องเดียวกับ"[^{}]*\}', log)
    if not a: K["อ่านคำตอบไม่ได้"] += 1; continue
    try: x = json.loads(a[-1])
    except Exception: K["อ่านคำตอบไม่ได้"] += 1; continue
    same, new, no = x.get("เรื่องเดียวกับ"), x.get("มีอะไรใหม่"), x.get("ตรงกับเหตุการณ์ข้อ")
    k = "ไม่ซ้ำ" if not same else ("ซ้ำ ไม่มีอะไรใหม่ ตรงข้อ 1 = ตัดทิ้ง" if not new and no == 1 else "ซ้ำ ไม่มีอะไรใหม่ แต่ตรงข้อ 2+ = ผ่าน" if not new else "ซ้ำ แต่มีอะไรใหม่ = ผ่าน")
    K[k] += 1
    if "ผ่าน" in k and "ซ้ำ" in k: ex[k].append(new or f"ข้อ {no}")
print(dict(K))
for k, v in ex.items(): print(k, len(v)); [print("   ", s[:150]) for s in v[:12]]
