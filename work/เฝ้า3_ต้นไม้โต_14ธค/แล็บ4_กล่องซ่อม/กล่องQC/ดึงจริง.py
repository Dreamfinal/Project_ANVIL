"""0 token · อ่านอย่างเดียว · ขาเข้าจริงของ 6.1 และคำตอบจริงของ 6.2 10 ข่าว 14 ธ.ค. (เฝ้า 3) → งานจริง/<ข่าว>/"""
import json, sys  # noqa: E401
from pathlib import Path
import gridfs, pymongo  # noqa: E401
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
c = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
b, db = gridfs.GridFSBucket(c.anvil, bucket_name="blobs"), c["anvil_f_04a15f7a"]


def blob(sha):
    return b.open_download_stream(c.anvil["blobs.files"].find_one({"$or": [{"filename": sha}, {"metadata.sha256": sha}]})["_id"]).read()


for j in db.jobs.find({"box": "b_v2w3_61", "status": "DONE"}):
    p = db.packets.find_one({"_id": j["took"][0]})
    code = p["data"]["folder"]
    d = H / "งานจริง" / code
    for f in p["items"]:
        (d / "in" / f["name"]).parent.mkdir(parents=True, exist_ok=True)
        (d / "in" / f["name"]).write_bytes(blob(f["sha256"]))
    out = {p["_id"] for p in db.packets.find({"origin.job": j["_id"]}, {"_id": 1})}
    k = next(x for x in db.jobs.find({"box": "b_v2w3_62", "status": "DONE"}) if set(x["took"]) & out or x["trace"] == j["trace"])
    q = db.packets.find_one({"origin.job": k["_id"]})
    for f in q["items"]:
        if f["name"].startswith(("ผลคัดหลักฐาน", "_หลักฐาน", "_ข้อเท็จจริงข่าวต้นทาง")):
            (d / "ออก62").mkdir(exist_ok=True)
            (d / "ออก62" / f["name"]).write_bytes(blob(f["sha256"]))
    print(code, len(p["items"]), "ไฟล์ ·", k["_id"], [f["name"] for f in (k.get("files") or [])][:3])
