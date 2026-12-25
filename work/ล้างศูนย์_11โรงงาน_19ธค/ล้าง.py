"""คุณTop 19 ธ.ค. 2569: "set zero db" โรงงานอัพขึ้นเว็บ WCB + เฝ้า 1–5 v2 (กลุ่ม old) + เฝ้า 1–5 Dev · "ล้างถังจำด้วย"
ลบ: รอบ งาน ชิ้นงาน (รวมที่คา) ของที่เกตถือ รายชื่อค้าง ใบรับส่ง ผังรุ่นเก่า และรายการในถังจำของ v2/Dev (ตัวถังยังอยู่)
ไม่แตะ: ผัง Agent Note 💾 วาล์ว · ไม่ใส่ --do = นับอย่างเดียว · รันจากโฟลเดอร์ server"""
import collections, json, sys, time, urllib.parse, urllib.request
from pathlib import Path
from pymongo import MongoClient
DO = "--do" in sys.argv
ROOT = Path(__file__).parent.parent.parent
K = {"f54679a7": "โรงงานอัพขึ้นเว็บ WCB", "da093f01": "เฝ้า 1 เฝ้าคู่แข่ง v2", "1af28754": "เฝ้า 2 ตั้งประเด็น v2", "e9daadbf": "เฝ้า 3 เจาะข้อมูล v2",
     "8371ccf2": "เฝ้า 4 เขียน v2", "e9d4b416": "เฝ้า 5 รูป-แปล v2", "3a9475c3": "เฝ้า 1 เฝ้าคู่แข่ง Dev", "a398c36c": "เฝ้า 2 ตั้งประเด็น Dev",
     "d2c11874": "เฝ้า 3 เจาะข้อมูล Dev", "260dadf5": "เฝ้า 4 เขียน Dev", "1f158fea": "เฝ้า 5 รูป-แปล Dev"}
RUN = ["gate_held", "gate_timers", "join_buffers", "claim_lists", "packets", "jobs", "runs", "receipts", "gate_seen", "memory_hits", "series_done", "series_locks", "box_counters"]
SAFE = ["agents", "notes", "note_hist", "edit_points", "box_past", "stock_log", "about"]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True); a = c.anvil
def stop(m): sys.exit("หยุด: " + m)
def call(p): return json.load(urllib.request.urlopen("http://127.0.0.1:8790" + p, timeout=60))
regs = list(a.factory_dbs.find({"deleted_at": {"$exists": False}}))
mine = [r for r in regs if r["_id"] in K]; rest = [r for r in regs if r["_id"] not in K]
if len(mine) != 11 or any(r["name"] != K[r["_id"]] or r["db"] != "anvil_f_" + r["_id"] for r in mine): stop("ทะเบียนไม่ตรง")
def idle():
    if [w["name"] for w in call("/api/workers")["workers"] if w.get("busy")]: stop("มีเครื่องทำงานอยู่")
    for r in mine:
        f = c[r["db"]]
        if f.jobs.count_documents({"status": {"$in": ["READY", "CLAIMED"]}}): stop("มีงานรอหรือทำอยู่ใน " + r["name"])
        if f.change_requests.count_documents({"state": {"$nin": ["done", "failed", "stopped"]}}): stop("เครื่องมือทีมแก้ค้างใน " + r["name"])
age = min((time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data/backups").glob("*.zip"))
if age > 24: stop("ไฟล์สำรองเก่าเกิน 24 ชม.")
idle()
flows = {r["name"]: call("/api/flows/" + urllib.parse.quote(r["name"])) for r in regs}
def buckets_of(f): return {g["bucket"] for x in f["nodes"] if (g := x.get("gate") or {}).get("bucket")}
B = sorted(set().union(*(buckets_of(flows[n]) for n in K.values())))
if any(not b.startswith(("DEV · ", "โรงงาน v2 · ")) for b in B): stop("มีถังชื่อแปลก")
other = json.dumps([flows[r["name"]] for r in rest], ensure_ascii=False)
if [b for b in B if json.dumps(b, ensure_ascii=False) in other]: stop("มีโรงงานอื่นใช้ถังร่วม")
IN = {"$or": [{"flow": {"$in": list(K.values())}}, {"from.flow": {"$in": list(K.values())}}]}
def same():
    o = {r["name"]: c[r["db"]].command("dbHash")["md5"] for r in rest}
    for r in mine:
        h = c[r["db"]].command("dbHash", collections=SAFE)["collections"]; o[r["name"]] = {k: h.get(k) for k in SAFE}
    h = a.command("dbHash", collections=["gate_controls", "memory_buckets", "settings", "team_made", "read_links"])["collections"]
    return o | {"กลาง": h, "ความจำอื่น": a.memory_entries.count_documents({"bucket": {"$nin": B}}), "ใบส่งอื่น": a.factory_inbox.count_documents({"$nor": [IN]}),
                "ผังล่าสุด": {r["name"]: (c[r["db"]].flow_versions.find_one({}, {"_id": 1}, sort=[("created_at", -1)]) or {}).get("_id") for r in mine}}
was = same(); T = collections.Counter(); print(f"สำรองอายุ {age:.1f} ชม. · ถัง {len(B)} · โรงงานอื่น {len(rest)}"); idle()
def cut(coll, q): return coll.delete_many(q).deleted_count if DO else coll.count_documents(q)
T["ใบรับส่ง"] = cut(a.factory_inbox, IN)
for r in mine:
    f = c[r["db"]]; S = collections.Counter(); top = f.flow_versions.find_one({}, {"_id": 1}, sort=[("created_at", -1)])
    for k in RUN: S[k] = cut(f[k], {})
    if top: S["ผังรุ่นเก่า"] = cut(f.flow_versions, {"_id": {"$ne": top["_id"]}})
    T += S; print(r["name"], "· รอบ", S["runs"], "งาน", S["jobs"], "ชิ้น", S["packets"], "ผังรุ่นเก่า", S["ผังรุ่นเก่า"], flush=True)
T["ความจำ"] = cut(a.memory_entries, {"bucket": {"$in": B}}); T["กุญแจความจำ"] = cut(a.memory_keys, {"bucket": {"$in": B}})
print("ลบแล้ว" if DO else "จะลบ", dict(T))
now = same(); print("ของที่ไม่แตะเหมือนเดิม", now == was, [k for k in was if now[k] != was[k]])
if DO:
    left = {r["name"]: n for r in mine if (n := {k: v for k in RUN if (v := c[r["db"]][k].count_documents({}))})}
    print("ยังเหลือ", left, "ใบส่ง", a.factory_inbox.count_documents(IN), "ความจำ", a.memory_entries.count_documents({"bucket": {"$in": B}}))
