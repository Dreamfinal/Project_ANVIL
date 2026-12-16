"""อ่านชิ้นที่รออยู่ในช่องรับของโรงงานซ่อม → ประกอบด้วยโค้ดชุดเดียวกับในกล่อง → ส่งเข้าด่าน 1.3 · นอกโรงงาน ไม่แตะเว็บ"""
import collections, json, re, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
GATE = H.parents[1] / "อัพขึ้นเว็บ_ด่าน1.3_ทุกภาษา_15ธค" / "web_check_formula1.py"
m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
T = Path(tempfile.mkdtemp())


def run(box, files, ins, outs):
    w = Path(tempfile.mkdtemp(dir=T)); (w / "tools").mkdir()
    for p in box: shutil.copy2(p, w / "tools" / p.name)
    for n, c in files.items(): (w / "in" / n).parent.mkdir(parents=True, exist_ok=True); (w / "in" / n).write_bytes(c)
    (w / "ports.json").write_text(json.dumps({"inputs": {ins: "in"}, "outputs": {o: f"out/{k}" for k, o in enumerate(outs)}}), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(w / "tools" / box[0].name)], cwd=w, capture_output=True, text=True, encoding="utf-8")
    got = [{f.relative_to(w / f"out/{k}").as_posix(): f.read_bytes() for f in (w / f"out/{k}").rglob("*") if f.is_file()} for k in range(len(outs))]
    shutil.rmtree(w, ignore_errors=True)
    return got if r.returncode == 0 else [{}, {}, {"error": r.stderr.encode()}][:max(2, len(outs))]


def one(d):
    folder = d["data"]["folder"]
    files = {f"{folder}/{i['name']}": b.open_download_stream_by_name(i["sha256"]).read() for i in d["items"]}
    _, web, hold = run([H / "w5_desk.py", H / "web_check_formula1.py"], files, "ชุดงาน", ["output", "web-news", "พักงาน"])
    md = next((n for n in web if n.endswith(".md")), None)
    if not md: return d["inbox"], folder, None, False, str(hold)[:300]
    ok, bad = run([GATE], {Path(n).name: c for n, c in web.items()}, "รับไฟล์ · ข่าว", ["พร้อมยิง", "ไฟล์ไม่ครบ"])
    t = web[md].decode("utf-8")
    return d["inbox"], folder, Path(md).name, bool(ok), "" if ok and "**" not in re.search(r"(?m)^title: .*", t)[0] else str(bad)[:300] or "หัวข้อมี **"


docs = list(m["anvil"].factory_inbox.find({"flow": "เฝ้า 5 ประกอบซ่อม", "status": "waiting"}))  # ช่องรับทุกโรงงานอยู่ฐานกลาง
with ThreadPoolExecutor(8) as x: rows = list(x.map(one, docs))
print("รออยู่", collections.Counter(r[0] for r in rows), "· ประกอบได้", sum(bool(r[2]) for r in rows), "· ผ่านด่าน 1.3", sum(r[3] for r in rows))
print("ชื่อชุดซ้ำ", [k for k, n in collections.Counter(r[1] for r in rows).items() if n > 1], "· ชื่อไฟล์เว็บซ้ำ", [k for k, n in collections.Counter(r[2] for r in rows).items() if n > 1])
for r in rows:
    if not r[3] or r[4]: print("  ปัญหา", r)
shutil.rmtree(T, ignore_errors=True)
