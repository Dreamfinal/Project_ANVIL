"""0 token · python เพิ่มชิ้น.py <packet> <ชื่อข่าว> · เอาชิ้นที่ 5.2 ส่งในแล็บไม้บรรทัด (อ่านอย่างเดียว) ลอง before ของ 5.3 แล็บ แล้วเพิ่มเข้า ชิ้น.json"""
import json, subprocess, sys, gridfs, shutil  # noqa: E401
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
pid, what = sys.argv[1], sys.argv[2]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
b, db = gridfs.GridFSBucket(c["anvil"], bucket_name="blobs"), c["anvil_f_486d2e1c"]
info0 = json.loads((H.parent / "แล็บ2/งาน/r2_7bfb5e196c-1/_form_job.json").read_text(encoding="utf-8-sig"))
p = db.packets.find_one({"_id": pid})
nid = p["data"]["folder"]
d = H / "ออฟไลน์/before" / nid
shutil.rmtree(d, ignore_errors=True)
for i in p["items"]:
    t = d / "in/รับ" / i["name"]
    t.parent.mkdir(parents=True, exist_ok=True)
    t.write_bytes(b.open_download_stream_by_name(i["sha256"]).read())
(d / "in/รับ/_data-1.json").write_text(json.dumps({"folder": nid}), encoding="utf-8")
info = {**info0, "inputs": [x.relative_to(d).as_posix() for x in sorted((d / "in").rglob("*")) if x.is_file()]}
(d / "_form_job.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
r = subprocess.run([sys.executable, "-X", "utf8", str(H / "ใหม่/53แล็บ.rules.py"), "before", str(d)], cwd=d, capture_output=True)
a = json.loads((d / "_form_before.json").read_text(encoding="utf-8")) if (d / "_form_before.json").exists() else {"error": r.stderr.decode("utf-8", "replace")[-600:]}
print(nid, what, a.get("error") or f"ผ่าน · คำสั่ง {len(a['prompt']):,} ตัวอักษร", r.stdout.decode("utf-8", "replace").strip()[:300])
if not a.get("error"):
    P = json.loads((H / "ชิ้น.json").read_text(encoding="utf-8"))
    P[nid] = {"ข่าว": what, "packet": pid, "items": [{k: i[k] for k in ("name", "sha256", "size")} for i in p["items"]], "data": p["data"]}
    (H / "ชิ้น.json").write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
    print("เพิ่มเข้า ชิ้น.json แล้ว")
