"""เก็บไฟล์ปัจจุบันของกล่องที่จะแก้ (v2 และ Dev) ไว้ที่ เดิม/<v2|Dev>/<โรงงาน>/<กล่อง>/ · อ่านอย่างเดียว"""
import json, gridfs, hashlib
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs")
reg = json.loads((H.parents[1] / "data/projects.json").read_text(encoding="utf8"))["projects"]
BOXES = (("เฝ้า 1 เฝ้าคู่แข่ง", ("4.1ข", "5.1 บก")), ("เฝ้า 2 ตั้งประเด็น", ("2.0ก", "2.0ข", "2.0ค", "2.2", "บก กลุ่ม")),
         ("เฝ้า 3 เจาะข้อมูล", ("5.1 แตก", "5.2 ตัด", "5.3ง", "5.3ฉ")), ("เฝ้า 4 เขียน", ("1.4 กรรม", "พี่อรรถ B", "พี่อรรถ C", "10 นักเขียน · ค่าเงิน")))
out = {}
for side in ("v2", "Dev"):
    for fac, labs in BOXES:
        n = f"{fac} {side}"; p = Path(reg[n]["path"]); f = json.loads((p / "ผัง.anvil.json").read_text(encoding="utf8"))
        for x in f["nodes"]:
            ex = x.get("executor")
            if not ex or not str(x.get("label", "")).startswith(labs): continue
            d = H / "เดิม" / side / fac[:6] / x["label"].replace("/", "_"); d.mkdir(parents=True, exist_ok=True)
            if x.get("folder") and (p / x["folder"] / "AGENTS.md").exists(): (d / "AGENTS.md").write_bytes((p / x["folder"] / "AGENTS.md").read_bytes())
            fm = ex.get("form") or {}
            for k in ("schema", "rules"):
                if fm.get(k): (d / fm[k]["name"]).write_bytes(g.open_download_stream_by_name(fm[k]["sha256"]).read())
            (d / "_กล่อง.json").write_text(json.dumps({"id": x["id"], "label": x["label"], "agent": ex.get("agent") or {}}, ensure_ascii=False), encoding="utf8")
    db = c[c.anvil.factory_dbs.find_one({"name": f"เฝ้า 2 ตั้งประเด็น {side}", "deleted_at": {"$exists": False}})["db"]]
    (H / "เดิม" / side / "Note_ทะเบียนผู้อ่าน.md").write_text(db.notes.find_one({"name": "ทะเบียนผู้อ่าน"})["text"], encoding="utf8")
fp = lambda q: hashlib.sha256(q.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]
for a in sorted((H / "เดิม/v2").rglob("*")):
    if a.is_file() and a.name != "_กล่อง.json":
        b = H / "เดิม/Dev" / a.relative_to(H / "เดิม/v2")
        print("เหมือน" if b.exists() and fp(a) == fp(b) else "ต่าง " if b.exists() else "ไม่มีใน Dev", a.relative_to(H / "เดิม/v2"))
