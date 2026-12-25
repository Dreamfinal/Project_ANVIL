"""เก็บผลของทุกงานในรอบลงโฟลเดอร์ ผล/ (อ่านอย่างเดียว)"""
import gridfs, pymongo, shutil, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
M = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
f = M.anvil.factory_dbs.find_one({"name": "เฝ้า 3 เจาะข้อมูล Dev"})
D, b, rid = M[f["db"]], gridfs.GridFSBucket(M.anvil, bucket_name="blobs"), (H / "run.txt").read_text(encoding="utf-8")
print("ปิดอยู่", f.get("off"))
n = {}
shutil.rmtree(H / "ผล", ignore_errors=True)
for p in D.packets.find({"run_id": rid, "origin.box": {"$exists": True}}).sort("created_at", 1):
    k = p["origin"]["box"].removeprefix("b_v2w3_")
    n[k] = n.get(k, 0) + 1
    o = H / "ผล" / f"{k}-{n[k]}-{p['origin'].get('port', '').rsplit('_', 1)[-1]}"
    for i in p["items"]:
        t = o / i["name"]
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b.open_download_stream_by_name(i["sha256"]).read())
    print(p["created_at"].strftime("%H:%M:%S"), o.name, len(p["items"]), "hops", {a.split(">")[0].split(":")[-1]: v for a, v in (p.get("hops") or {}).items() if "grow_more" in a}, "dropped" if p.get("dropped") else "")
