"""ไล่หาจุดที่มองจากคนไทยในกลุ่ม v2 (และเทียบ Dev) · อ่านอย่างเดียว · เก็บไฟล์ของทุกกล่องไว้ใน เดิม/<โรงงาน>/<กล่อง>/"""
import json, re, sys, gridfs, collections
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs")
reg = json.loads((H.parents[1] / "data/projects.json").read_text(encoding="utf8"))["projects"]
dbs = {d["name"]: c[d["db"]] for d in c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}})}
LENS = re.compile(r"คนไทย|นักลงทุนไทย|ผู้อ่านไทย|คนอ่านไทย|ชาวไทย|ผู้บริโภคไทย|ครัวเรือนไทย|ผู้ถือหุ้นไทย|กองทุนไทย|บริษัทไทย|บริษัทจดทะเบียนไทย|ตลาดหุ้นไทย|หุ้นไทย|เงินบาท|ค่าเงินบาท|ในไทย|ของไทย|ประเทศไทย|ไทยได้|ถึงไทย|มุมไทย|Thai (?:reader|investor)")
side = sys.argv[1] if len(sys.argv) > 1 else "v2"
tot = collections.Counter()
for base in ("เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"):
    n = f"{base} {side}"; p = Path(reg[n]["path"]); f = json.loads((p / "ผัง.anvil.json").read_text(encoding="utf8"))
    for x in f["nodes"]:
        ex = x.get("executor") or {}
        if ex.get("type") not in ("agent", "python"): continue
        texts = {}
        if x.get("folder") and (p / x["folder"] / "AGENTS.md").exists(): texts["AGENTS.md"] = (p / x["folder"] / "AGENTS.md").read_text(encoding="utf8")
        fm = ex.get("form") or {}
        for k in ("schema", "rules"):
            if fm.get(k): texts[fm[k]["name"]] = g.open_download_stream_by_name(fm[k]["sha256"]).read().decode("utf-8", "replace")
        for i in ex.get("files") or []:
            if str(i.get("name", "")).endswith((".py", ".md", ".json", ".txt")): texts[i["name"]] = g.open_download_stream_by_name(i["sha256"]).read().decode("utf-8", "replace")
        for i in ex.get("examples") or []:
            if str(i.get("name", "")).endswith((".md", ".json", ".txt")) and i.get("sha256"): texts["ตัวอย่าง/" + i["name"]] = g.open_download_stream_by_name(i["sha256"]).read().decode("utf-8", "replace")
        hit = {k: len(LENS.findall(t)) for k, t in texts.items() if LENS.search(t)}
        if hit:
            print(f"{base[:6]} | {x['label'][:34]} | " + " · ".join(f"{k}:{v}" for k, v in hit.items())); tot[base[:6]] += sum(hit.values())
    for nt in dbs[n].notes.find():
        k = len(LENS.findall(nt.get("text") or ""))
        if k: print(f"{base[:6]} | Note {nt['name'][:40]} | {k}"); tot[base[:6]] += k
print(dict(tot))
