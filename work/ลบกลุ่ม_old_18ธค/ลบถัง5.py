"""คุณTop 18 ธ.ค. 2569: "ลบ 5 ถังด้วย" · ถังจำเก่าของเฝ้า 1 เดิมที่ไม่มีโรงงานไหนใช้ · หยุดถ้ามีผังไหนพูดถึงหรือจำนวนไม่ตรง 1,090"""
import json, sys, urllib.parse, urllib.request
from pymongo import MongoClient
db = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true").anvil
B = ["5 New Value · ข่าวเข้าประเมิน", "v2 · ข่าวคู่แข่ง 7 เว็บ ที่จองแล้ว", "v2 · หัวข้อข่าวคู่แข่ง 7 เว็บ",
     "v3 · ข่าวคู่แข่ง 7 เว็บ ที่จองแล้ว", "v3 · หัวข้อข่าวคู่แข่ง 7 เว็บ"]
Q = {"bucket": {"$in": B}}; REST = {"bucket": {"$nin": B}}
def call(p): return json.load(urllib.request.urlopen("http://127.0.0.1:8790" + p, timeout=60))
for p in call("/api/projects")["projects"]:
    s = json.dumps(call("/api/flows/" + urllib.parse.quote(p["name"])), ensure_ascii=False)
    hit = [b for b in B if json.dumps(b, ensure_ascii=False) in s]
    if hit: sys.exit(f"หยุด: {p['name']} ใช้ {hit}")
n = db.memory_entries.count_documents(Q)
if n != 1090 or db.memory_buckets.count_documents({"_id": {"$in": B}}) != 5: sys.exit(f"หยุด: จำนวนไม่ตรง {n}")
def rest(): return db.memory_entries.count_documents(REST), db.memory_keys.count_documents(REST), db.memory_buckets.count_documents({"_id": {"$nin": B}})
was = rest()
print("ลบ รายการ", db.memory_entries.delete_many(Q).deleted_count, "กุญแจ", db.memory_keys.delete_many(Q).deleted_count, "ถัง", db.memory_buckets.delete_many({"_id": {"$in": B}}).deleted_count)
print("เหลือ", db.memory_entries.count_documents(Q), db.memory_keys.count_documents(Q), db.memory_buckets.count_documents({"_id": {"$in": B}}), "· ถังอื่น ก่อน/หลัง", was, rest())
print("หน้าจอยังเห็น", [b["name"] for b in call("/api/memory")["buckets"] if b["name"] in B])
