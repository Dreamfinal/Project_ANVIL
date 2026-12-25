"""คุณTop 19 ธ.ค. 2569: ลบโรงงานที่ไม่มีกลุ่ม 10 แห่งออกจากฐานข้อมูลถาวร (ยืนยันรายชื่อแล้ว รวม "ทดลอง competitor")
ไม่ใส่ --do = นับอย่างเดียว · รันจากโฟลเดอร์ server · เทียบชื่อเต็มเท่านั้น · เก็บรายชื่อไฟล์ไว้ให้ กวาดไฟล์.py"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient
sys.path.insert(0, ".")
from anvil import blobs
DO = "--do" in sys.argv
HERE = Path(__file__).parent; ROOT = HERE.parent.parent
T = {"10938f3c": "แล็บซ่อมกิ่ง เฝ้า 3", "486d2e1c": "แล็บไม้บรรทัด เฝ้า 3", "fd3bef96": "แล็บไม้บรรทัด เฝ้า 2", "c71d17f4": "แล็บผัง เฝ้า 1",
     "23853562": "แล็บดึงข่าว ryt9", "b797da30": "แล็บ 4.1ข รุ่น 2.8", "e53e192c": "ทดสอบย้าย เฝ้า 3", "1a280f1b": "ทดสอบย้าย เฝ้า 2",
     "87f202e9": "ทดสอบย้าย เฝ้า 1", "4f9df618": "ทดลอง competitor"}
NAMES = list(T.values())
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000); db = c.anvil
def stop(m): sys.exit("หยุด: " + m)
def call(path, body=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e: stop(f"{urllib.parse.unquote(path)} → {e.code} {e.read().decode()[:500]}")
def idle():
    for k, n in T.items():
        if c["anvil_f_" + k].jobs.count_documents({"status": {"$in": ["READY", "CLAIMED", "HELD"]}}): stop("มีงานใน " + n)
def groups(): return [(g["name"], g["projects"]) for g in call("/api/projects/overview")["groups"]]
def buckets_of(f): return {g["bucket"] for x in f["nodes"] if (g := x.get("gate") or {}).get("bucket")}
age = min((time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data/backups").glob("*.zip"))
print(f"สำรองล่าสุดอายุ {age:.1f} ชม.")
if DO and age > 24: stop("ไฟล์สำรองเก่าเกิน 24 ชม.")
idle()
for r in (regs := list(db.factory_dbs.find({"_id": {"$in": list(T)}}))):
    if r["name"] != T[r["_id"]] or r["db"] != "anvil_f_" + r["_id"] or "deleted_at" in r: stop(f"ทะเบียนไม่ตรง {r}")
g0 = groups(); every = [p["name"] for p in call("/api/projects")["projects"]]; grouped = {n for _, ps in g0 for n in ps}
if len(regs) != 10 or sorted(n for n in every if n not in grouped) != sorted(NAMES): stop("รายชื่อที่ไม่มีกลุ่มไม่ตรงกับที่ยืนยัน")
flows = {n: call("/api/flows/" + urllib.parse.quote(n)) for n in every}
rest = json.dumps([flows[n] for n in every if n not in NAMES], ensure_ascii=False)
B = sorted(b for b in set().union(*(buckets_of(flows[n]) for n in NAMES)) if json.dumps(b, ensure_ascii=False) not in rest)
Q = {"bucket": {"$in": B}}; n = db.memory_entries.count_documents(Q); print("ถัง", len(B), "รายการ", n)
if len(B) != 12 or n != 658: stop("จำนวนถังไม่ตรงกับที่ยืนยัน")
KEEP = list(db.factory_dbs.find({"deleted_at": {"$exists": False}, "_id": {"$nin": list(T)}}))
def others(): return {"ฐานโรงงานอื่น": sum(1 for r in KEEP if r["db"] in c.list_database_names()), "Agent": sum(c[r["db"]].agents.count_documents({}) for r in KEEP),
    "Note": sum(c[r["db"]].notes.count_documents({}) for r in KEEP), "💾": sum(c[r["db"]].edit_points.count_documents({"slot": {"$exists": True}}) for r in KEEP),
    "ความจำ": db.memory_entries.count_documents({"bucket": {"$nin": B}}), "วาล์ว": db.gate_controls.estimated_document_count(), "ใบส่ง": db.factory_inbox.estimated_document_count()}
o0 = others(); print(o0)
known = {d["filename"] for d in db[blobs.FILES].find({}, {"filename": 1})}; cand = set()
for k in T:
    f = c["anvil_f_" + k]
    for coll in f.list_collection_names():
        if not coll.startswith("system."):
            for doc in f.get_collection(coll, codec_options=CodecOptions(document_class=RawBSONDocument)).find({}, batch_size=500): blobs._shas_in(doc.raw, known, cand)
blobs._named_in_files(db, cand, known); print("ไฟล์ที่ 10 แห่งนี้พูดถึง", len(cand))
if not DO: sys.exit("นับอย่างเดียว ยังไม่ได้ลบอะไร")
(HERE / "ไฟล์.json").write_text(json.dumps(sorted(cand)), encoding="utf-8"); idle()
for k, n in T.items():
    r = call("/api/projects/" + urllib.parse.quote(n) + "/delete", {"dry": False})
    reg = db.factory_dbs.find_one({"_id": k}); about = c[reg["db"]].about.find_one({"_id": "factory"})
    if not (reg.get("deleted_at") and reg["name"] == about["name"] == f"{n} · ลบแล้ว {k}"): stop(f"ทะเบียนหลังลบไม่ตรง {reg} {about}")
    c.drop_database(reg["db"]); print("ลบ", n, "·", r["trash"], flush=True)
print("ความจำ", db.memory_entries.delete_many(Q).deleted_count, "กุญแจ", db.memory_keys.delete_many(Q).deleted_count, "ถัง", db.memory_buckets.delete_many({"_id": {"$in": B}}).deleted_count)
print("ฐานที่ยังเหลือ", [d for d in c.list_database_names() if d[8:] in T], "· กลุ่มเหมือนเดิม", groups() == g0, "· ไม่มีกลุ่มเหลือ", [p["name"] for p in call("/api/projects")["projects"] if p["name"] not in grouped])
print("เศษชื่อในฐานกลาง", {k: n for k in ("gate_controls", "team_made", "run_presets", "flow_renames", "read_links", "memory_buckets", "settings") if (n := sum(1 for d in db[k].find() if any(json.dumps(x, ensure_ascii=False) in json.dumps(d, ensure_ascii=False, default=str) for x in NAMES)))})
print("ของอื่นก่อน", o0, "\nของอื่นหลัง", others())
