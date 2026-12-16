"""นับผลยิงขึ้นเว็บจากโรงงานจริง (อ่านอย่างเดียว) · python สรุปผลยิง.py [ตั้งแต่วันเวลาไทย เช่น 2026-12-15T12:00]
ไว้ส่งเจ้าของเว็บ: จำนวนที่ได้ 200 / 422 / 401 / 429 · เข้าสู่ระบบกี่ครั้ง · คำตอบของชิ้นที่ไม่ผ่าน"""
import collections, json, sys
from datetime import datetime, timedelta, timezone
import gridfs
from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
TH = timezone(timedelta(hours=7))
since = datetime.fromisoformat(sys.argv[1]).replace(tzinfo=TH) if len(sys.argv) > 1 else datetime.now(TH).replace(hour=0, minute=0, second=0, microsecond=0)
m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)
d, files = m["anvil_f_f54679a7"], gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
sends, logins, bad, n = collections.Counter(), collections.Counter(), [], 0
seen = set()  # งานหนึ่งมีสำเนาหลายใบ (ตู้เก็บของเก็บของตัวเอง) นับงานละครั้ง
for p in d.packets.find({"origin.box": {"$regex": "^post_"}, "created_at": {"$gte": since}}).sort("created_at", 1):
    it = [i for i in p["items"] if i["name"] == "ผลจากเว็บ.json"]
    if not it or p["origin"]["job"] in seen: continue
    seen.add(p["origin"]["job"])
    r = json.loads(files.open_download_stream_by_name(it[0]["sha256"]).read()); n += 1
    old = r.get("login")  # โค้ดก่อน 15 ธ.ค. จดการเข้าสู่ระบบครั้งเดียวไว้ช่องนี้
    sends.update(r["sends"] if "sends" in r else [r["status"]] if r.get("status") else [])
    logins.update([x["status"] for x in r["logins"]] if "logins" in r else [old["status"]] if old else [])
    if not (r.get("status") and 200 <= r["status"] < 300):
        bad.append((p["created_at"].astimezone(TH).strftime("%H:%M:%S"), [f for f in r["files"] if f.endswith(".md")], r.get("status"), (r.get("answer") or "")[:400]))
print(f"ตั้งแต่ {since:%d/%m/%Y %H:%M} · {n} ชิ้น · ขึ้นเว็บ {n - len(bad)} · ไม่ผ่าน {len(bad)}")
print("เว็บตอบตอนส่งข่าว:", dict(sends), "· เข้าสู่ระบบ:", sum(logins.values()), "ครั้ง", dict(logins))
for b in bad: print(" ", *b)
