# สคริปต์ 6.3 ของ docs/handoff-ลบและคอมแพคฐานข้อมูล.md (เว้นไฟล์ที่ใช้ใน 2 ชั่วโมงล่าสุด)
import json, sys, time, urllib.request
from pathlib import Path
from pymongo import MongoClient
from anvil import blobs
ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
busy = [x["name"] for x in w if x.get("busy")]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
there = set(c.list_database_names())
live = [r for r in c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}}) if r["db"] in there]
running = sum(c[r["db"]].jobs.count_documents({"status": {"$nin": ["DONE", "CANCELLED", "FAILED", "HELD", "DEAD"]}}) for r in live)
ages = [(time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data" / "backups").glob("*.zip")]
print(f"busy {busy} · jobs unfinished {running} · newest backup {min(ages, default=999):.1f} h")
if busy or running or not ages or min(ages) > 24:
    sys.exit("ABORT")
reg = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg.get("projects", {}).values() if isinstance(e, dict) and e.get("path")]
print(json.dumps(blobs.sweep(c["anvil"], places, grace=blobs.DROP_IDLE), ensure_ascii=False))
