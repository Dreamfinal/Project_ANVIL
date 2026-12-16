"""ลองกล่อง 4.3 ประกอบ ของเฝ้า 5 นอกโรงงาน ด้วยชุดงานจริงที่เคยเข้ากล่องนี้ (อ่านอย่างเดียวจากฐานข้อมูล): โค้ดเดิมเทียบโค้ดใหม่
ต้องต่างกันแค่บรรทัด title: (กับ time: ที่เป็นเวลาตอนประกอบ) แล้วส่งผลต่อเข้าด่าน 1.3 ตัวที่ใช้อยู่ · ไม่แตะเว็บ ไม่แตะผัง"""
import collections, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import gridfs
import yaml
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
GATE = H.parents[1] / "อัพขึ้นเว็บ_ด่าน1.3_ทุกภาษา_15ธค" / "web_check_formula1.py"
m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
db = next(m[n] for n in m.list_database_names() if n.startswith("anvil_f_") and m[n].jobs.find_one({"box": "b_74ltn289e"})
          and (m[n].about.find_one() or {}).get("name") == "เฝ้า 5 รูป-แปล")
T = Path(tempfile.mkdtemp())


def run(box, files, ports):
    w = T / "w"; shutil.rmtree(w, ignore_errors=True); (w / "tools").mkdir(parents=True)
    for p in box: shutil.copy2(p, w / "tools" / p.name)
    for n, c in files.items(): (w / "in/x" / n).parent.mkdir(parents=True, exist_ok=True); (w / "in/x" / n).write_bytes(c)
    (w / "ports.json").write_text(json.dumps(ports), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(w / "tools" / box[0].name)], cwd=w, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return {str(p.relative_to(w / "out")).replace("\\", "/"): p.read_bytes() for p in (w / "out").rglob("*") if p.is_file()}


def pack(folder, files):
    return run([folder / "w5_desk.py", H / "เดิม/web_check_formula1.py"], files,
               {"inputs": {"ชุดงาน": "in/x"}, "outputs": {"output": "out/output", "web-news": "out/web", "พักงาน": "out/hold"}})


no_time = lambda t: re.sub(r"(?m)^(- )?time: \d\d:\d\d", "time", t)  # noqa: E731
seen, c, bad = set(), collections.Counter(), []
for j in db.jobs.find({"box": "b_74ltn289e"}).sort("created_at", -1):
    ids = [x for v in j["inputs"].values() for x in v]; ps = list(db.packets.find({"_id": {"$in": ids}}))
    try:
        files = {(f"{(p.get('data') or {}).get('folder') or ''}/" if (p.get("data") or {}).get("folder") else "") + i["name"]: b.open_download_stream_by_name(i["sha256"]).read() for p in ps for i in p["items"]}
    except gridfs.errors.NoFile:
        c["ไฟล์เก่าถูกลบแล้ว ข้าม"] += 1; continue
    k = tuple(sorted((n, hash(v)) for n, v in files.items()))
    if not files or k in seen: continue
    seen.add(k); old, new = pack(H / "เดิม", files), pack(H, files)
    if set(old) != set(new): bad.append((j["_id"], "ไฟล์ออกไม่เท่ากัน", set(old) ^ set(new))); continue
    if not any(n.startswith("web/") for n in new): c["พักงานเหมือนกันทั้งสองรุ่น"] += 1; continue
    for n in new:
        if not n.endswith(".md"):
            if old[n] != new[n]: bad.append((n, "รูปต่าง"))
            continue
        a, z = [no_time(x[n].decode("utf-8")).split("\n") for x in (old, new)]
        diff = [(p, q) for p, q in zip(a, z) if p != q]
        if len(a) != len(z) or any(not p.startswith("title: ") or p.replace("**", "") != q for p, q in diff): bad.append((n, "ต่างเกินบรรทัดหัวข้อ", diff[:2]))
        if not n.startswith("web/"): continue
        t = new[n].decode("utf-8"); line = next(l for l in t.split("\n") if l.startswith("title: "))
        c["ประกอบแล้ว"] += 1; c["หัวข้อเดิมมี **"] += bool(diff); c["หัวข้อใหม่ยังมี *"] += "*" in line
        def y(x):
            try: return bool(yaml.safe_load(x))
            except yaml.YAMLError: return False
        c["บรรทัดหัวข้ออ่านออกตามมาตรฐาน · เดิม"] += y(next(l for l in old[n].decode("utf-8").split("\n") if l.startswith("title: "))); c["บรรทัดหัวข้ออ่านออกตามมาตรฐาน · ใหม่"] += y(line)
        if not y(line): print("  อ่านไม่ออก:", line[:120])
        piece = {Path(x).name: v for x, v in new.items() if x.rsplit("/", 1)[0] == n.rsplit("/", 1)[0]}
        got = run([GATE], piece, {"inputs": {"รับไฟล์ · ข่าว": "in/x"}, "outputs": {"พร้อมยิง": "out/ok", "ไฟล์ไม่ครบ": "out/bad"}})
        ok = any(x.startswith("ok/") for x in got); c["ผ่านด่าน 1.3"] += ok
        if not ok: bad.append((n, next(v for x, v in got.items() if x.endswith("เหตุที่พัก.txt")).decode("utf-8")[:200]))
        if c["ประกอบแล้ว"] <= 3: print("  ตัวอย่าง:", line[:110])
for k, v in c.items(): print(k, v)
print("ผิดปกติ", len(bad)); [print("  ", x) for x in bad[:8]]
shutil.rmtree(T, ignore_errors=True); sys.exit(bool(bad))
