"""ลองไฟล์ชุด 35 เว็บกับเว็บจริง นอกโรงงาน (ลอกจาก ../เฝ้า1_กรุ๊ปรวมทุกเว็บ_15ธค/ลองจริง.py) · ไม่ใช้ AI
python ลองจริง.py <โฟลเดอร์ผล> <ใบข่าวต่อเว็บ>
1 กล่อง 10.1 รายการเต็ม 35 เว็บ (Morningstar ปิดตาม Note) · ทุกลิงก์ต้องจับคู่เว็บได้ด้วยโดเมนของกล่อง 10.4
2 รันซ้ำทันที = พักงาน หรือมีแต่ข่าวที่เพิ่งออก
3 ใบข่าว: เว็บใหม่เว็บละ N ข่าว ผ่านตัวรวม (10.4) เทียบกับสคริปต์รายเว็บ (กรุ๊ป 20–44) ต้องเหมือนทุกไบต์"""
import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from สร้างไฟล์ import SITES, build, note_lines  # noqa: E402
build()
R, N = Path(sys.argv[1]).resolve(), int(sys.argv[2]); shutil.rmtree(R, ignore_errors=True); (R / "L").mkdir(parents=True)
HOSTS = eval(re.search(r"^HOSTS = (\{.*\})$", (H / "กล่อง/ใบข่าว/ทำใบข่าวรวม.py").read_text(encoding="utf-8"), re.M).group(1))
OLD = eval(re.search(r"^SITES = (\[.*\])$", (H / "เดิม/รายชื่อ/ดูรายชื่อรวม.py").read_text(encoding="utf-8"), re.M).group(1))
PICK = "# เว็บที่เปิด\n\n" + "".join(f"{s}: ทั้งหมด\n" for s in OLD) + note_lines()


def run(script, job):
    t = time.time()
    r = subprocess.run([sys.executable, str(script)], cwd=job, capture_output=True, text=True, encoding="utf-8", timeout=900,
                       env={**os.environ, "ANVIL_IN": str(job / "in"), "ANVIL_OUT": str(job / "out"), "PYTHONIOENCODING": "utf-8"})
    return r.returncode, (r.stdout + r.stderr).strip(), round(time.time() - t, 1)


L = R / "L"; P, S = L / "pick.md", L / "sent.md"; S.write_text("", encoding="utf-8")
(L / "ports.json").write_text(json.dumps({"notes": {"เว็บที่เปิด": {"file": "pick.md", "editable": False},
                                                   "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว": {"file": "sent.md", "editable": True}}}, ensure_ascii=False), encoding="utf-8")


def lst(title):
    shutil.rmtree(L / "out", ignore_errors=True); P.write_text(PICK, encoding="utf-8")
    c, o, t = run(H / "กล่อง/รายชื่อ/ดูรายชื่อรวม.py", L)
    v = list((L / "out").rglob("*.values.json")); news = json.loads(v[0].read_text(encoding="utf-8"))["ข่าว"] if v else None
    print(f"\n## {title} · รหัส {c} · {t} วิ · รายการ {len(news) if news else news} · พักงาน {[p.name for p in (L / 'out').rglob('พักงาน/*')]}\n{o[-3000:]}")
    return news


full = lst("รายการเต็ม 35 เว็บ"); shutil.copytree(L / "out", R / "full")
assert full and len({n["หัวข้อกับวัน"] for n in full}) == len(full) == len({n["url"] for n in full})
count = {}
for n in full:
    count[n["เว็บ"]] = count.get(n["เว็บ"], 0) + 1
print("ข่าวต่อเว็บ:", count)
miss = [(n["เว็บ"], n["url"]) for n in full if HOSTS.get(re.sub(r"^www\.", "", urlsplit(n["url"]).netloc.lower())) != n["เว็บ"]]
print("ลิงก์ที่กล่อง 10.4 จับคู่เว็บไม่ได้:", miss[:20] or "ไม่มี", f"({len(miss)})")
print("เว็บใหม่ที่ไม่ได้ข่าวเลย:", [s for s in SITES if s not in count])
lst("รันซ้ำทันที (ต้องพักงาน หรือมีแต่ข่าวที่เพิ่งออก)")

jobs = [(s, k, n) for s in SITES for k, n in enumerate([x for x in full if x["เว็บ"] == s][:N])]


def card(a):
    s, k, n = a; res = []
    for who, f in (("รวม", "ทำใบข่าวรวม.py"), ("ราย", f"ทำใบข่าว {s}.py")):
        j = R / "C" / f"{s}-{k}-{who}"; (j / "in/ข่าว").mkdir(parents=True)
        (j / "in/ข่าว/_data-1.json").write_text(json.dumps({"values": n}, ensure_ascii=False), encoding="utf-8")
        c, o, t = run(H / "กล่อง/ใบข่าว" / f, j); res.append((c, {p.relative_to(j / "out").as_posix(): p.read_bytes() for p in (j / "out").rglob("*") if p.is_file()}))
    return s, n["url"], res


print("\n## ใบข่าว รวม เทียบ รายเว็บ"); tally = {}
with ThreadPoolExecutor(8) as ex:
    for s, u, (a, b) in ex.map(card, jobs):
        t = tally.setdefault(s, [0, 0, 0, 0]); t[0] += 1; t[1] += a == b
        t[2] += any(k.startswith("ข่าว/") for k in a[1]); t[3] += any(k.startswith("พักงาน/") for k in a[1])
        if a != b:
            print("ต่าง", s, u, list(a[1]), list(b[1]), a[0], b[0])
for s, t in tally.items():
    print(f"{s}: ลอง {t[0]} · เหมือนทุกไบต์ {t[1]} · ได้ใบข่าว {t[2]} · พักงาน {t[3]}")
print("ไม่ได้ลองใบข่าว (ไม่มีข่าวในรายการ):", [s for s in SITES if s not in tally])
