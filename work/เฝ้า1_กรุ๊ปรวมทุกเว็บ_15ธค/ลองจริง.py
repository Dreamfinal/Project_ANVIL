"""ลองกล่องรวมกับเว็บจริง นอกโรงงาน · python ลองจริง.py <โฟลเดอร์ผล> <ใบข่าวต่อเว็บ>
1 รายการเต็ม เทียบกับสคริปต์รายเว็บ · 2 รันซ้ำ = พักงาน · 3 แก้ Note · 4 Note ผิด = พัง · 5 ใบข่าวรวมเทียบรายเว็บทีละไบต์"""
import json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from สร้างไฟล์ import NOTE_PICK, NUM, build
build(); R, N = Path(sys.argv[1]).resolve(), int(sys.argv[2]); shutil.rmtree(R, ignore_errors=True); (R / "L").mkdir(parents=True)


def run(script, job, **env):
    t = time.time()
    r = subprocess.run([sys.executable, str(script)], cwd=job, capture_output=True, text=True, encoding="utf-8", timeout=600,
                       env={**os.environ, "ANVIL_IN": str(job / "in"), "ANVIL_OUT": str(job / "out"), "PYTHONIOENCODING": "utf-8"})
    return r.returncode, (r.stdout + r.stderr).strip(), round(time.time() - t, 1)


L = R / "L"; P, S = L / "pick.md", L / "sent.md"; S.write_text("", encoding="utf-8")
(L / "ports.json").write_text(json.dumps({"notes": {"เว็บที่เปิด": {"file": "pick.md", "editable": False}, "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว": {"file": "sent.md", "editable": True}}}, ensure_ascii=False), encoding="utf-8")


def lst(title, pick):
    shutil.rmtree(L / "out", ignore_errors=True); P.write_text(pick, encoding="utf-8")
    c, o, t = run(H / "กล่อง/รายชื่อ/ดูรายชื่อรวม.py", L)
    v = list((L / "out").rglob("*.values.json")); news = json.loads(v[0].read_text(encoding="utf-8"))["ข่าว"] if v else None
    print(f"\n## {title} · รหัส {c} · {t} วิ · รายการ {len(news) if news else news} · พักงาน {[p.name for p in (L / 'out').rglob('พักงาน/*')]}\n{o[-1800:]}")
    return news


full = lst("รายการเต็ม", NOTE_PICK); shutil.copytree(L / "out", R / "full")
print("10 ข่าวแรก:", [n["เว็บ"] for n in full[:20]]); assert len({n["หัวข้อกับวัน"] for n in full}) == len(full) == len({n["url"] for n in full})
print("ขนาด Note จำ", S.stat().st_size, "ไบต์ · values", next((R / "full").rglob("*.values.json")).stat().st_size)
lst("รันซ้ำทันที (ต้องพักงาน หรือมีแต่ข่าวที่เพิ่งออก)", NOTE_PICK)
few = lst("ryt9 3 · BBC 2 · CNA ปิด", "# x\n> บอก: 1\nryt9: 3\n- bbc : 2\nCNA: ปิด\n"); assert [n["เว็บ"] for n in few] == ["ryt9", "BBC", "ryt9", "BBC", "ryt9"]
for bad in ("BCC: 2\n", "BBC: สอง\n", "BBC: 2\nBBC: 3\n", "BBC 2\n", "BBC: 0\n", "BBC: ปิด\n"):
    assert lst(f"Note ผิด {bad!r}", bad) is None

jobs = [(s, k, n) for s in NUM for k, n in enumerate([x for x in full if x["เว็บ"] == s][:: max(1, sum(x["เว็บ"] == s for x in full) // N)][:N])]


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
        t = tally.setdefault(s, [0, 0, 0]); t[0] += 1; t[1] += a == b; t[2] += any(k.startswith("ข่าว/") for k in a[1])
        if a != b: print("ต่าง", s, u, list(a[1]), list(b[1]), a[0], b[0])
for s, t in tally.items(): print(f"{s}: ลอง {t[0]} · เหมือนทุกไบต์ {t[1]} · ได้ใบข่าว {t[2]}")
j = R / "C/แปลก"; (j / "in/ข่าว").mkdir(parents=True); (j / "in/ข่าว/_data-1.json").write_text('{"values":{"url":"https://example.com/a","title":"x"}}', encoding="utf-8")
print("ลิงก์แปลก:", run(H / "กล่อง/ใบข่าว/ทำใบข่าวรวม.py", j)[:2], [p.name for p in (j / "out").rglob("*.md")])
