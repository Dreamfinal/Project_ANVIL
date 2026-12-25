"""คุณTop 18 ธ.ค. 2569: ลบกลุ่ม "โรงงานเฝ้าคู่แข่ง old" (6 โรงงาน) ออกจากฐานข้อมูลถาวร แล้วเปลี่ยนชื่อกลุ่ม v2 เป็น old
ไม่ใส่ --do = นับอย่างเดียว · รันจากโฟลเดอร์ server · ชื่อเก่าเป็นต้นคำของชื่อ Dev/v2 จึงเทียบชื่อเต็มเท่านั้น"""
import json, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import timedelta
from pathlib import Path
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient
sys.path.insert(0, ".")
from anvil import blobs
DO = "--do" in sys.argv
ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
OLD = {"06852e59": "เฝ้า 1 เฝ้าคู่แข่ง", "7a5db1ac": "เฝ้า 2 ตั้งประเด็น", "04a15f7a": "เฝ้า 3 เจาะข้อมูล",
       "2b9e62c4": "เฝ้า 4 เขียน", "285147eb": "เฝ้า 5 รูป-แปล", "782c5ce1": "เฝ้า 5 ประกอบซ่อม"}
NAMES = list(OLD.values())
G_OLD, G_V2 = "โรงงานเฝ้าคู่แข่ง old", "โรงงานเฝ้าคู่แข่ง v2"
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
db = c.anvil
def stop(m): sys.exit("หยุด: " + m)
def call(path, body=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    try: return json.load(urllib.request.urlopen(r, timeout=300))
    except urllib.error.HTTPError as e: stop(f"{urllib.parse.unquote(path)} → {e.code} {e.read().decode()[:500]}")
def P(n): return "/api/projects/" + urllib.parse.quote(n)
def buckets_of(f): return {g["bucket"] for x in f["nodes"] if (g := x.get("gate") or {}).get("bucket")}
def idle():
    if [x["name"] for x in call("/api/workers")["workers"] if x.get("busy")]: stop("มีเครื่องทำงานอยู่")
    for k in OLD:
        if c["anvil_f_" + k].jobs.count_documents({"status": {"$in": ["READY", "CLAIMED", "HELD"]}}): stop("มีงานค้างใน " + OLD[k])
def groups(): return [{"name": g["name"], "projects": g["projects"]} for g in call("/api/projects/overview")["groups"]]

# --- ตรวจก่อน
t = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -match 'unittest' }).Count"], capture_output=True, text=True).stdout.strip()
age = min((time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data/backups").glob("*.zip"))
if t != "0" or age > 24: stop(f"เทสต์ {t!r} · สำรองอายุ {age:.1f} ชม.")
print(f"สำรองล่าสุดอายุ {age:.1f} ชม."); idle()
regs = {r["_id"]: r for r in db.factory_dbs.find({"_id": {"$in": list(OLD)}})}
for k, n in OLD.items():
    if regs[k]["name"] != n or regs[k]["db"] != "anvil_f_" + k or "deleted_at" in regs[k]: stop(f"ทะเบียนไม่ตรง {regs[k]}")
before = groups(); G = {g["name"]: g["projects"] for g in before}
if sorted(G[G_OLD]) != sorted(NAMES) or len(G[G_V2]) != 5: stop("กลุ่มไม่ตรง")
every = [p["name"] for p in call("/api/projects")["projects"]]; keep = [n for n in every if n not in NAMES]
flows = {n: call("/api/flows/" + urllib.parse.quote(n)) for n in every}
mine = set().union(*(buckets_of(flows[n]) for n in NAMES))
rest = json.dumps([flows[n] for n in keep], ensure_ascii=False)
B = sorted(b for b in mine if json.dumps(b, ensure_ascii=False) not in rest)
print("ถังที่จะลบ", len(B), "· เก็บไว้เพราะโรงงานอื่นใช้", sorted(mine - set(B)))
if len(B) != 20: stop("จำนวนถังไม่ตรงกับที่คุณTopยืนยัน (20)")
for coll in db.list_collection_names():  # ร่องรอยเลขโรงงานในฐานกลาง
    if coll.startswith("blobs") or coll == "factory_dbs": continue
    n = sum(1 for d in db[coll].find() if re.search("|".join(OLD), json.dumps(d, default=str)))
    if n: print("  ฐานกลางมีเลขโรงงานใน", coll, n)
TWINS = [r for r in db.factory_dbs.find({"name": {"$regex": r"^เฝ้า [1-5] .* (Dev|v2)$"}, "deleted_at": {"$exists": False}})]
if len(TWINS) != 10: stop(f"Dev/v2 ควรมี 10 เจอ {len(TWINS)}")
tn = [r["name"] for r in TWINS]
def twins(): return {r["name"]: (c[r["db"]].command("dbHash")["md5"], db.gate_controls.count_documents({"_id": {"$regex": "^" + re.escape(r["name"]) + ":"}}), db.factory_inbox.count_documents({"flow": r["name"]})) for r in TWINS}
def others(): return {"ถังอื่น": db.memory_entries.count_documents({"bucket": {"$nin": B}}), "วาล์วอื่น": db.gate_controls.count_documents({"_id": {"$not": re.compile("^(" + "|".join(map(re.escape, NAMES)) + "):")}}), "ใบส่ง": db.factory_inbox.estimated_document_count()}
was, owas = twins(), others(); print(owas)
known = {d["filename"] for d in db[blobs.FILES].find({}, {"filename": 1})}; cand = set()
for k in OLD:
    f = c["anvil_f_" + k]
    for coll in f.list_collection_names():
        if not coll.startswith("system."):
            for doc in f.get_collection(coll, codec_options=CodecOptions(document_class=RawBSONDocument)).find({}, batch_size=500):
                blobs._shas_in(doc.raw, known, cand)
blobs._named_in_files(db, cand, known)
print("ไฟล์ที่ฐานเก่าพูดถึง", len(cand), "(ลบเฉพาะที่ไม่มีใครอื่นใช้)")
if not DO: sys.exit("นับอย่างเดียว ยังไม่ได้ลบอะไร")

# --- ลบ
idle()
for k, n in OLD.items():
    r = call(P(n) + "/delete", {"dry": False})
    reg = db.factory_dbs.find_one({"_id": k}); about = c[reg["db"]].about.find_one({"_id": "factory"})
    if not (reg.get("deleted_at") and reg["name"] == about["name"] == f"{n} · ลบแล้ว {k}"): stop(f"ทะเบียนหลังลบไม่ตรง {reg} {about}")
    c.drop_database(reg["db"]); print("ลบ", n, r, flush=True)
print("ลิงก์อ่าน", db.read_links.delete_many({"key": {"$in": list(OLD)}}).deleted_count,
      "· ชื่อเก่าที่ชี้มา", db.flow_renames.delete_many({"$or": [{"_id": {"$in": NAMES}}, {"to": {"$in": NAMES}}]}).deleted_count,
      "· ความจำ", db.memory_entries.delete_many({"bucket": {"$in": B}}).deleted_count, db.memory_keys.delete_many({"bucket": {"$in": B}}).deleted_count,
      "· ถัง", db.memory_buckets.delete_many({"_id": {"$in": B}}).deleted_count, flush=True)

# --- เปลี่ยนชื่อกลุ่ม
new = groups()
if next(g for g in new if g["name"] == G_OLD)["projects"]: stop("กลุ่ม old ยังไม่ว่าง")
new = [{**g, "name": G_OLD if g["name"] == G_V2 else g["name"]} for g in new if g["name"] != G_OLD]
call("/api/projects/groups", {"groups": new}); print("กลุ่ม", json.dumps(groups(), ensure_ascii=False), flush=True)

# --- ไฟล์ในคลังที่มีแต่ 6 โรงงานนี้ใช้ (สคริปต์ 6.4 ของ handoff)
try:
    reg_file = json.loads((ROOT / "data/projects.json").read_text(encoding="utf-8"))
    places = [ROOT / "data/flows"] + [Path(e["path"]) for e in reg_file["projects"].values() if e.get("path")]
    _, doomed, _ = blobs._look(db, places, timedelta(0))
    files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": list(cand)}}, {"length": 1})}
    cut = blobs._now() - blobs.DROP_IDLE
    done = [x for x in doomed if x in files and blobs._delete_if_idle(db, x, cut)]
    print(f"ไฟล์ในคลังที่ลบ {len(done)} ({sum(files[x].get('length') or 0 for x in done)/1048576:.1f} MB)")
except blobs.SweepError as e: print("กวาดไฟล์ไม่จบ", e)

# --- ตรวจหลัง
now = twins(); print("Dev/v2 เหมือนเดิม", [n for n in tn if now[n] != was[n]] or "ทุกแห่ง"); print("ก่อน/หลัง", owas, others())
