"""0 token · 4 ชิ้นที่จะใช้ (จากแล็บไม้บรรทัด เฝ้า 3 · อ่านอย่างเดียว) ผ่าน before ของ 5.3 ตัวที่จะติดตั้งไหม"""
import json, subprocess, sys, gridfs, shutil  # noqa: E401
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
b, db = gridfs.GridFSBucket(c["anvil"], bucket_name="blobs"), c["anvil_f_486d2e1c"]
info0 = json.loads((H.parent / "แล็บ2/งาน/r2_7bfb5e196c-1/_form_job.json").read_text(encoding="utf-8-sig"))
pieces = {}
for nid, what in {"a3d0f8a69d": "น้ำมัน", "fd3bc9c100": "ไข่และอาหาร", "7b46369d8f": "OpenAI", "7596b36dd5": "โซลาร์"}.items():
    p = db.packets.find_one({"origin.box": "b_v2w3_52", "data.folder": nid}, sort=[("created_at", -1)])
    pieces[nid] = {"ข่าว": what, "packet": str(p["_id"]), "items": [{k: i[k] for k in ("name", "sha256", "size")} for i in p["items"]], "data": p["data"]}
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
    print(nid, what, a.get("error") or f"ผ่าน · คำสั่ง {len(a['prompt']):,} ตัวอักษร", r.stdout.decode("utf-8", "replace").strip()[:200])
(H / "ชิ้น.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
