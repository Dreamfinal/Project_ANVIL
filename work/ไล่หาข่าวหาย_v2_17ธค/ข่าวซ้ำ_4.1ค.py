"""ข่าวเรื่องเดียวกันที่ผ่าน 4.1ค เทียบเรื่องซ้ำ ของเฝ้า 1 v2 (17 ธ.ค. 2569): ตอนตัดสินข่าวหลัง ข่าวแรกอยู่ในรายการที่ให้ AI ไหม และ AI ตอบอะไร · อ่านอย่างเดียว"""
import json, re, gridfs
from pymongo import MongoClient
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)
g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs"); d = c.anvil_f_da093f01
blob = lambda s: g.open_download_stream_by_name(s).read().decode("utf-8", "replace")
PAIRS = [("f50b73f75c", "a560ceb6ac", "Micron-Apple"), ("25254c6888", "45f16bc93b", "AI ทำเนียบขาว"), ("45f16bc93b", "726a31fcbd", "AI ทำเนียบขาว"),
         ("45f16bc93b", "5fa57e0215", "AI ทำเนียบขาว"), ("e7d1c7be37", "5d6958c43d", "ชิป Nvidia ถูกขโมย"), ("5d6958c43d", "b1d5f26ade", "ชิป Nvidia ถูกขโมย"),
         ("9f63febc8d", "01750613db", "อัยการ NY สอบ Nvidia"), ("af7ce87a9a", "d5ee78fe4f", "Woolworths"), ("d5ee78fe4f", "dd91565c5a", "Woolworths"),
         ("d9dd47172e", "1ef46fc0cf", "TSMC เท็กซัส"), ("0c07b5647c", "e7fbbdb039", "Tesla แคลิฟอร์เนีย"), ("5e132c9b69", "99485b4731", "Meta วัยรุ่น"),
         ("7746410a4d", "43b22afba1", "Huang"), ("7746410a4d", "f9fde1cb89", "Huang"), ("c21aca2eb2", "1a91184bb6", "น้ำมัน")]
jobs = {}
for j in d.jobs.find({"box": "b_v2w1_41c", "status": "DONE"}, {"took": 1, "logs": 1, "created_at": 1, "finished_at": 1}):
    for pid in j.get("took") or []:
        p = d.packets.find_one({"_id": pid}, {"items.name": 1})
        for i in (p or {}).get("items", []):
            m = re.search(r"-([0-9a-f]{10})\.", i["name"])
            if m: jobs.setdefault(m.group(1), j)
print("งาน 4.1ค ที่รู้รหัสข่าว", len(jobs))
for a, b, t in PAIRS:
    jb = jobs.get(b); ja = jobs.get(a)
    if not jb: print("ไม่เจองานของ", b, t); continue
    log = blob(jb["logs"][-1]["sha256"])
    ans = re.findall(r'\{[^{}]*"เรื่องเดียวกับ"[^{}]*\}', log)
    seen = a in log.split("รายการข่าวที่ผ่าน")[-1][:60000] if "รายการข่าวที่ผ่าน" in log else a in log
    print(f"\n[{t}] {a} → {b} · ข่าวแรกเสร็จ {ja['finished_at']:%d %H:%M:%S}" if ja else f"\n[{t}] {a} → {b}", f"· ข่าวหลังเริ่ม {jb['created_at']:%d %H:%M:%S}",
          "· ข่าวแรกอยู่ในรายการ" if a in log else "· ข่าวแรกไม่อยู่ในรายการ", "· ตอบ", (ans[-1][:260] if ans else "?"))
