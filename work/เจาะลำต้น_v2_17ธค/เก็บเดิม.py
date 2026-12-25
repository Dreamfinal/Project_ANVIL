"""เก็บไฟล์ปัจจุบันของกล่องที่จะแก้ (v2 และ Dev) ไว้ที่ เดิม/<v2|Dev>/<โรงงาน>/<กล่อง>/ · อ่านอย่างเดียว"""
import json, gridfs, hashlib
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs")
reg = json.loads((H.parents[1] / "data/projects.json").read_text(encoding="utf8"))["projects"]
BOXES = (("เฝ้า 2 ตั้งประเด็น", ("2.0ค",)), ("เฝ้า 3 เจาะข้อมูล", ("5.1 แตก", "5.2 ตัด", "5.4 เลือก")))
for side in ("v2", "Dev"):
    for fac, labs in BOXES:
        p = Path(reg[f"{fac} {side}"]["path"]); f = json.loads((p / "ผัง.anvil.json").read_text(encoding="utf8"))
        for x in f["nodes"]:
            ex = x.get("executor")
            if not ex or not str(x.get("label", "")).startswith(labs): continue
            d = H / "เดิม" / side / fac[:6] / x["label"]; d.mkdir(parents=True, exist_ok=True)
            (d / "AGENTS.md").write_bytes((p / x["folder"] / "AGENTS.md").read_bytes())
            for k in ("schema", "rules"):
                (d / ex["form"][k]["name"]).write_bytes(g.open_download_stream_by_name(ex["form"][k]["sha256"]).read())
            (d / "_กล่อง.json").write_text(json.dumps({"id": x["id"], "label": x["label"], "agent": ex.get("agent") or {}}, ensure_ascii=False), encoding="utf8")
            print(side, x["label"], ex["agent"]["id"], ex["form"]["rules"]["sha256"][:10])
fp = lambda q: hashlib.sha256(q.read_bytes()).hexdigest()[:10]
for a in sorted((H / "เดิม/v2").rglob("*")):
    if a.is_file() and a.name != "_กล่อง.json":
        b = H / "เดิม/Dev" / a.relative_to(H / "เดิม/v2"); print("เหมือน" if b.exists() and fp(a) == fp(b) else "ต่าง  ", a.relative_to(H / "เดิม/v2"))
