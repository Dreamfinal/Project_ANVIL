"""ต่อจาก ล้าง.py: สคริปต์ 6.3 ของ docs/handoff (ไฟล์ในคลังที่ไม่มีอะไรชี้และไม่ได้ใช้เกิน 2 ชั่วโมง) · หยุดถ้ามีเครื่องทำงานหรือมีงานค้าง"""
import json, sys, time, urllib.request
from pathlib import Path
from pymongo import MongoClient
sys.path.insert(0, ".")
from anvil import blobs
ROOT = Path(__file__).parent.parent.parent
w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)
live = list(c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}}))
running = sum(c[r["db"]].jobs.count_documents({"status": {"$nin": ["DONE", "CANCELLED", "FAILED", "HELD", "DEAD"]}}) for r in live)
age = min((time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data/backups").glob("*.zip"))
if [x for x in w if x.get("busy")] or running or age > 24: sys.exit(f"หยุด: มีเครื่องทำงานหรืองานค้าง {running} สำรองอายุ {age:.1f}")
reg = json.loads((ROOT / "data/projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data/flows"] + [Path(e["path"]) for e in reg["projects"].values() if e.get("path")]
print(json.dumps(blobs.sweep(c["anvil"], places, grace=blobs.DROP_IDLE), ensure_ascii=False))
