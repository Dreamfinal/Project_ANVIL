"""คุณTop 16 ธ.ค. 2569: "set zero ให้หมดเลย … ยกเว้นโรงงานเฝ้าคู่แข่ง Dev" · "ลบไปเลย" · "คอนเฟริมว่าขึ้นเว็บไปหมดแล้ว"
ลบ: รอบ งาน ชิ้นงาน (รวมของพักและ Backup) ของที่เกตถือ รายชื่อค้าง ใบรับส่งข้ามโรงงาน และผังรุ่นเก่า (เหลือรุ่นล่าสุด)
ไม่แตะ: โรงงาน Dev 5 แห่ง · ผัง Agent Note ถังจำ แบบการรัน 💾 ช่องบันทึก ของทุกโรงงาน · ไม่ใส่ --do = นับอย่างเดียว"""
import collections, json, subprocess, sys, time, urllib.request
from pathlib import Path
from pymongo import MongoClient
DO = "--do" in sys.argv
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True); a = c.anvil
DEV = ["เฝ้า 1 เฝ้าคู่แข่ง Dev", "เฝ้า 2 ตั้งประเด็น Dev", "เฝ้า 3 เจาะข้อมูล Dev", "เฝ้า 4 เขียน Dev", "เฝ้า 5 รูป-แปล Dev"]
RUN = ["gate_held", "gate_timers", "join_buffers", "claim_lists", "packets", "jobs", "runs", "receipts", "gate_seen", "memory_hits", "series_done", "series_locks", "box_counters"]
regs = list(a.factory_dbs.find({"deleted_at": {"$exists": False}}))
dev = [r for r in regs if r["name"] in DEV]; rest = [r for r in regs if r["name"] not in DEV]
assert len(dev) == 5 and not {r["db"] for r in dev} & {r["db"] for r in rest} and all(r["db"].startswith("anvil_f_") for r in rest)
def stop(m): sys.exit("ไม่ทำ: " + m)
def idle():
    w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
    if [x for x in w if x.get("busy")]: stop("มีเครื่องทำงานอยู่")
    n = sum(c[r["db"]].jobs.count_documents({"status": {"$in": ["READY", "CLAIMED"]}}) for r in regs)
    if n: stop(f"มีงานรอหรือทำอยู่ {n}")
    q = [r["name"] for r in regs if c[r["db"]].change_requests.count_documents({"state": {"$nin": ["done", "failed", "stopped"]}})]
    if q: stop(f"เครื่องมือทีมแก้ค้างอยู่ {q}")
t = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -match 'unittest' }).Count"], capture_output=True, text=True).stdout.strip()
age = min((time.time() - p.stat().st_mtime) / 3600 for p in Path("../data/backups").glob("*.zip"))
if t != "0" or age > 24: stop(f"เทสต์ {t!r} · สำรองอายุ {age:.1f} ชม.")
idle()
def devprint(): return {r["name"]: c[r["db"]].command("dbHash")["collections"] for r in dev} | {"inbox": a.factory_inbox.count_documents(KEEP)}
KEEP = {"$or": [{"flow": {"$in": DEV}}, {"from.flow": {"$in": DEV}}]}
was = devprint(); T = collections.Counter()
T["ใบรับส่ง"] = a.factory_inbox.count_documents({"$nor": [KEEP]})
if DO: a.factory_inbox.delete_many({"$nor": [KEEP]})
for r in rest:
    f = c[r["db"]]; S = collections.Counter()
    if DO and f.jobs.count_documents({"status": {"$in": ["READY", "CLAIMED"]}}): print("ข้าม มีงานใหม่เข้ามา", r["name"]); continue
    top = f.flow_versions.find_one({}, {"_id": 1}, sort=[("created_at", -1)])
    for k in RUN:
        S[k] = f[k].delete_many({}).deleted_count if DO else f[k].count_documents({})
    if top:
        q = {"_id": {"$ne": top["_id"]}}
        S["ผังรุ่นเก่า"] = f.flow_versions.delete_many(q).deleted_count if DO else f.flow_versions.count_documents(q)
    T += S
    if S: print(r["name"], "· รอบ", S["runs"], "งาน", S["jobs"], "ชิ้น", S["packets"], "ผังรุ่นเก่า", S["ผังรุ่นเก่า"])
print("ลบแล้ว" if DO else "จะลบ", dict(T)); print("Dev เหมือนเดิมทุกฐาน", devprint() == was)
