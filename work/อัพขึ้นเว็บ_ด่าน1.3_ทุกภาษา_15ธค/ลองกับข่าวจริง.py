"""ลองด่าน 1.3 เดิมกับใหม่ นอกโรงงาน ด้วยข่าวจริงที่เคยเข้ากล่อง 1.2 (อ่านอย่างเดียวจากฐานข้อมูล) · ไม่แตะเว็บ ไม่แตะผัง"""
import collections, json, shutil, subprocess, sys, tempfile
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); d = m["anvil_f_f54679a7"]; b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
T = Path(tempfile.mkdtemp())


def check(script, files, lane="ข่าว"):
    w = T / "w"; shutil.rmtree(w, ignore_errors=True); (w / "in/x/p").mkdir(parents=True)
    for n, c in files.items(): (w / "in/x/p" / n).write_bytes(c)
    (w / "ports.json").write_text(json.dumps({"inputs": {f"รับไฟล์ · {lane}": "in/x"}, "outputs": {"พร้อมยิง": "out/ok", "ไฟล์ไม่ครบ": "out/bad"}}), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(H / script)], cwd=w, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    if r.stdout.strip() == "READY":
        assert all((w / "out/ok/ชิ้นงาน" / n).read_bytes() == c for n, c in files.items())
        return "READY"
    return (w / "out/bad/ชิ้นงาน/เหตุที่พัก.txt").read_text(encoding="utf-8").replace("\n", " | ")


news = {}
for j in d.jobs.find({"box": "stamp_news"}).sort("created_at", 1):
    p = d.packets.find_one({"_id": list(j["inputs"].values())[0][0]})
    if p: news[[i["name"] for i in p["items"] if i["name"].endswith(".md")][0]] = {i["name"]: b.open_download_stream_by_name(i["sha256"]).read() for i in p["items"]}
mdname = lambda f: next(n for n in f if n.endswith(".md"))  # noqa: E731
with_md = lambda f, fn, name=None: {**{n: c for n, c in f.items() if not n.endswith(".md")}, (name or mdname(f)): fn(f[mdname(f)].decode("utf-8-sig")).encode()}  # noqa: E731
stamp = lambda t: t.replace("\ntitle: ", "\ntitle: (เฝ้าคู่แข่ง) ", 1)  # noqa: E731
for script in ("เดิม/web_check_formula1.py", "web_check_formula1.py"):
    for say, fn in (("ไม่มีคำนำหน้า", lambda t: t), ("มีคำนำหน้า", stamp)):
        c = collections.Counter((n.split("--")[0], check(script, with_md(f, fn)) == "READY") for n, f in news.items())
        print(script, say, "ผ่าน", sum(v for k, v in c.items() if k[1]), "จาก", len(news), dict(c))
gl = next(f for n, f in news.items() if n.startswith("gl--")); th = next(f for n, f in news.items() if n.startswith("th--"))
sub = lambda a, z: lambda t: t.replace(a, z, 1)  # noqa: E731
fails = 0
for say, f, want in [
    ("ชื่อไฟล์ gl แต่ประเทศเป็นไทย", with_md(gl, sub("country: global", "country: thailand")), "ไม่ตรงกับทะเบียน"),
    ("ชื่อไฟล์ gl แต่ภาษาไทย", with_md(gl, sub("language: en", "language: th")), "ไม่ตรงกับทะเบียน"),
    ("ชื่อไฟล์ th แต่ประเทศ global", with_md(th, sub("country: thailand", "country: global")), "ไม่ตรงกับทะเบียน"),
    ("จีน cn (เว็บยังไม่เปิด)", with_md(gl, sub("country: global", "country: china"), "cn--x.md"), "ไม่ตรงกับทะเบียน"),
    ("ญี่ปุ่น jp (เว็บยังไม่เปิด)", with_md(gl, sub("country: global", "country: japan"), "jp--x.md"), "ไม่ตรงกับทะเบียน"),
    ("ไฟล์อังกฤษไม่มีรหัสหน้าชื่อ", with_md(gl, lambda t: t, "x.md"), "ต้องเป็น thailand"),
    ("ไฟล์ไทยไม่มีรหัสหน้าชื่อ", with_md(th, lambda t: t, "x.md"), "READY"),
    ("gl ที่รูปหาย", {mdname(gl): gl[mdname(gl)]}, "ไม่มีไฟล์นี้มาในชิ้นงาน"),
    ("gl ที่หัวข้อว่าง", with_md(gl, lambda t: "\n".join("title:" if l.startswith("title:") else l for l in t.split("\n"))), "title: ว่าง"),
]:
    got = check("web_check_formula1.py", f); ok = want in got; fails += not ok
    print("ผ่าน  " if ok else "ไม่ผ่าน", say, "→", got[:110])
print("ไม่ผ่าน", fails, "ข้อ"); shutil.rmtree(T, ignore_errors=True); sys.exit(bool(fails))
