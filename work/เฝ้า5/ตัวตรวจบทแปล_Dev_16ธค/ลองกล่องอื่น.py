"""กล่องที่ใช้ไฟล์เดียวกันแต่ไม่ใช่นักแปล AI ต้องได้ผลเท่าเดิม: 3.1 แจกใบมอบหมาย · 3.4 ไทย (งานจริงใน Dev) · และ slug ของ 1.1 (คำตอบจริงในโปรดักชัน)"""
import collections, importlib.util, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
DB = lambda name: next(m[n] for n in m.list_database_names() if n.startswith("anvil_f_") and (m[n].about.find_one() or {}).get("name") == name)  # noqa: E731
rd = lambda i: b.open_download_stream_by_name(i["sha256"]).read()  # noqa: E731
flow = {n["id"]: n for n in json.loads((H / "เดิม/ผัง Dev ก่อนแก้.json").read_text(encoding="utf-8"))["nodes"]}
T = Path(tempfile.mkdtemp()); dev = DB("เฝ้า 5 รูป-แปล Dev"); c = collections.Counter()


def run(code, box, files):
    w = T / "w"; shutil.rmtree(w, ignore_errors=True); (w / "t").mkdir(parents=True)
    shutil.copy2(code, w / "t/w5_desk.py"); shutil.copy2(H.parent / "ประกอบซ่อม_15ธค/web_check_formula1.py", w / "t")
    ports = {"inputs": {}, "outputs": {p["name"]: f"out/{k}" for k, p in enumerate(flow[box]["outputs"])}}
    for k, p in enumerate(flow[box]["inputs"]):
        ports["inputs"][p["name"]] = f"in/{k}"; (w / f"in/{k}").mkdir(parents=True)
        for n, v in files.get(p["id"], {}).items(): (w / f"in/{k}" / n).parent.mkdir(parents=True, exist_ok=True); (w / f"in/{k}" / n).write_bytes(v)
    (w / "ports.json").write_text(json.dumps(ports), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", "t/w5_desk.py"], cwd=w, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, {p.relative_to(w / "out").as_posix(): p.read_bytes() for p in (w / "out").rglob("*") if p.is_file()}


for label in ("3.1 แจกใบมอบหมาย", "3.4 นักแปล · ไทย"):
    box = next(i for i, n in flow.items() if n.get("label") == label)
    for j in dev.jobs.find({"box": box, "status": "DONE"}).sort("created_at", -1).limit(12):
        files = {}
        try:
            for port, ids in j["inputs"].items():
                for p in dev.packets.find({"_id": {"$in": ids}}):
                    f = (p.get("data") or {}).get("folder")
                    for i in p["items"]: files.setdefault(port, {})[(f + "/" if f else "") + i["name"]] = rd(i)
        except gridfs.errors.NoFile: c[label, "ไฟล์หาย"] += 1; continue
        o, n = run(H / "เดิม/dev_e864e147.py", box, files), run(H / "w5_desk_แปล.py", box, files)
        c[label, "เหมือนเดิม" if o == n and o[0] == 0 and o[1] else f"ต่าง {o[0]} {n[0]} {len(o[1])}"] += 1
sp = importlib.util.spec_from_file_location("d", H / "w5_desk_บกแปล.py"); d = importlib.util.module_from_spec(sp); sp.loader.exec_module(d)
prod = DB("เฝ้า 5 รูป-แปล"); slugs = {}
for p in prod.packets.find({"items.name": {"$regex": "ใบสั่งแปล.json$"}}):
    i = next(i for i in p["items"] if i["name"].endswith("ใบสั่งแปล.json"))
    try: s = json.loads(rd(i))
    except gridfs.errors.NoFile: continue
    slugs[s["รหัสข่าว"]] = s["หัวเว็บ"]["slug"]


def new(slug, sid):
    if len(slug) > d.SLUG_MAX: slug = d.short_slug(slug, d.SLUG_MAX - 5) + f"-{sid[-4:]}"
    return slug


out = {k: new(v, k) for k, v in slugs.items()}
print(dict(c)); print("slug", len(slugs), "ยาวเกิน 60:", sum(len(v) > 60 for v in slugs.values()), "→", sum(len(v) > 60 for v in out.values()), "รูปผิด", sum(not d.SLUG.match(v) for v in out.values()),
      "ซ้ำ", len(slugs.values()) - len(set(slugs.values())), "→", len(out) - len(set(out.values())))
for k, v in list((k, v) for k, v in slugs.items() if len(v) > 60)[:6]: print("  ", v, "→", out[k])
shutil.rmtree(T, ignore_errors=True)
