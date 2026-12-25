"""อ่านอย่างเดียว: งาน 5.1 5.2 ทุกงานที่เคยรัน (Dev · ตัวจริง) เก็บคำตอบดิบทุกครั้ง + ชิ้นขาเข้า"""
import gzip, json, re, sys  # noqa: E401
from pathlib import Path
import gridfs, pymongo  # noqa: E401
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
M = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
fs = gridfs.GridFSBucket(M.anvil, bucket_name="blobs")
rd = lambda s: fs.open_download_stream_by_name(s).read()  # noqa: E731
n = {}
for name in ("เฝ้า 3 เจาะข้อมูล Dev", "เฝ้า 3 เจาะข้อมูล"):
    D = M[M.anvil.factory_dbs.find_one({"name": name})["db"]]
    for j in D.jobs.find({"box": {"$in": ["b_v2w3_51", "b_v2w3_52"]}, "status": "DONE"}).sort("created_at", 1):
        box = j["box"][-2:]
        for i, l in enumerate(j.get("logs") or [], 1):
            try:
                raw = rd(l["sha256"])
            except gridfs.errors.NoFile:
                continue
            t = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
            a = [x for x in t.splitlines() if x.startswith('{"port"')]
            err = re.findall(r"คำตอบไม่ผ่านการตรวจ: [^\n]+", t)
            k = (name[-3:], box, bool(err))
            n[k] = n.get(k, 0) + 1
            o = H / "งาน" / f"{box}-{j['_id'][-8:]}-{i}"
            if a:
                o.mkdir(parents=True, exist_ok=True)
                (o / "ans.json").write_text(a[-1], encoding="utf-8")
                (o / "err.txt").write_text(err[0] if err else "", encoding="utf-8")
                if not (o / "in").exists():
                    for pid in [p for v in j["inputs"].values() for p in v]:
                        p = D.packets.find_one({"_id": pid})
                        for it in (p or {}).get("items") or []:
                            f = o / "in" / it["name"]
                            f.parent.mkdir(parents=True, exist_ok=True)
                            try:
                                f.write_bytes(rd(it["sha256"]))
                            except gridfs.errors.NoFile:
                                pass
            if err:
                print(box, i, err[0][:1500], "\n")
print(n)
