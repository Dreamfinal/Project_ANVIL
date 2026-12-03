"""ข้อ 255: บันทึกเส้นทางย้อนหลังให้สำเนาใน 🗄 Backup / 📥 กล่องเก็บของ ที่ประวัติยังอยู่ (ครั้งเดียว)

สำเนาที่ไม่มีรอบ (run_id None) รอดจากการเคลียร์ฐานข้อมูล แต่เส้นทางของมันอยู่ในงานของรอบ ตัวนี้ไล่เส้นทางตอนนี้
(lineage.save_path ตัวเดียวกับที่ Server ใช้ตอนแบ็กอัป / ดูด) แล้วเขียน path_saved ให้ชิ้นที่ยังไม่มี
ชิ้นที่ประวัติหายไปแล้วไล่ไม่ได้ (save_path ได้ None) ข้ามไป

    cd server
    $env:PYTHONPATH="."; $env:PYTHONIOENCODING="utf-8"
    .venv/Scripts/python.exe "../work/เส้นทางรอด/บันทึกย้อนหลัง.py"          # ดูตัวเลขอย่างเดียว ไม่เขียน
    .venv/Scripts/python.exe "../work/เส้นทางรอด/บันทึกย้อนหลัง.py" --write  # เขียนจริง
"""

from __future__ import annotations

import json
import sys
import time

from pymongo import MongoClient

from anvil import lineage, store
from anvil.db import DB_NAME, MONGO_URI
from anvil.factories import INBOX

WRITE = "--write" in sys.argv


def labels_of(fdb) -> dict[str, str]:
    """box / gate id → its name, as the factory's newest version names it"""
    v = fdb.flow_versions.find_one({}, {"compiled": 1}, sort=[("created_at", -1)]) or {}
    c = v.get("compiled") or {}
    return {**{b: s.get("label") or b for b, s in (c.get("boxes") or {}).items()},
            **{g: s.get("label") or g for g, s in (c.get("gates") or {}).items()}}


def main() -> None:
    client = MongoClient(MONGO_URI, tz_aware=True)
    db = store.guarded(client[DB_NAME])
    central = client[DB_NAME]
    total = {"saved": 0, "lost": 0, "bytes": 0}
    t0 = time.time()
    for reg in central[store.REGISTRY].find({}, {"name": 1}).sort("name", 1):
        f = store.for_flow(db, reg["name"], create=False)
        if f is None:
            continue
        names = labels_of(f)
        saved = lost = size = 0
        for p in f.packets.find({"run_id": None, "deleted": {"$ne": True}, "path_saved": {"$exists": False}}):
            at = (p.get("sink_port") or "").split(":", 1)[0] or (p.get("route") or "").split(">", 1)[-1].split(":", 1)[0]
            path = lineage.save_path(db, f, p, names.get(at, at))
            if path is None:
                lost += 1
                continue
            saved += 1
            size += len(json.dumps(path, default=str, ensure_ascii=False).encode("utf-8"))
            if WRITE:
                f.packets.update_one({"_id": p["_id"], "path_saved": {"$exists": False}}, {"$set": {"path_saved": path}})
        # what was put back into a 📥 ช่องรับ from a Backup and still waits there
        for d in central[INBOX].find({"flow": f.flow, "status": "waiting", "restored_from": {"$exists": True},
                                      "path_saved": {"$exists": False}}):
            p = {"_id": d["_id"], "run_id": None, "from_run": (d.get("from") or {}).get("run"),
                 "origin": {"box": d["inbox"], "port": "out", "from": d.get("from")}, "items": d.get("items") or [], "data": d.get("data")}
            path = lineage.save_path(db, f, p, names.get(d["inbox"], d["inbox"]))
            if path is None:
                lost += 1
                continue
            saved += 1
            size += len(json.dumps(path, default=str, ensure_ascii=False).encode("utf-8"))
            if WRITE:
                central[INBOX].update_one({"_id": d["_id"], "path_saved": {"$exists": False}}, {"$set": {"path_saved": path}})
        if saved or lost:
            print(f"{reg['name']}: บันทึก {saved} · ประวัติหายแล้ว {lost} · ขนาดรวม {size / 1024:.0f} KB")
        total["saved"] += saved
        total["lost"] += lost
        total["bytes"] += size
    print(f"รวม: บันทึก {total['saved']} · หายแล้ว {total['lost']} · {total['bytes'] / 1024 / 1024:.1f} MB · "
          f"{time.time() - t0:.0f} วินาที · {'เขียนแล้ว' if WRITE else 'ยังไม่ได้เขียน (ใส่ --write เพื่อเขียนจริง)'}")


if __name__ == "__main__":
    main()
