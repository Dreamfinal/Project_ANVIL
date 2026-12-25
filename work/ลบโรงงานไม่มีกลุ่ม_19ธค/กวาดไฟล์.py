"""ต่อจาก ลบ.py: ลบไฟล์ในคลังที่มีแต่ 10 โรงงานนั้นใช้ (ขั้นสุดท้ายของสคริปต์ 6.4 ใน handoff) · อ่านทั้งคลัง ใช้ราว 20 นาที"""
import json, sys
from datetime import timedelta
from pathlib import Path
from pymongo import MongoClient
sys.path.insert(0, ".")
from anvil import blobs
HERE = Path(__file__).parent; ROOT = HERE.parent.parent
db = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True).anvil
cand = json.loads((HERE / "ไฟล์.json").read_text(encoding="utf-8"))
reg = json.loads((ROOT / "data/projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data/flows"] + [Path(e["path"]) for e in reg["projects"].values() if e.get("path")]
_, doomed, _ = blobs._look(db, places, timedelta(0))
files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": cand}}, {"length": 1})}
cut = blobs._now() - blobs.DROP_IDLE
done = [x for x in doomed if x in files and blobs._delete_if_idle(db, x, cut)]
print(f"ไฟล์ในคลังที่ลบ {len(done)} ({sum(files[x].get('length') or 0 for x in done)/1048576:.1f} MB)")
