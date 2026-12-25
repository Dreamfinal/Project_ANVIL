"""ทดสอบสคริปต์ 1.1 ฉบับ "ไม่มีข่าวใหม่ = พักงาน" ในโฟลเดอร์งานจำลองแบบเครื่องรับงาน (ports.json + _note/ + out/) · เปิดเว็บจริง
1 Note ว่าง → ส่งรายการเต็ม จดลิงก์ทุกข่าว · 2 รันซ้ำทันที → พักงาน ไม่มีรายการ · 3 ลบลิงก์ 1 บรรทัด → ส่งรายการเต็ม ข่าวใหม่ 1
4 ไม่ได้แปะ Note → งานพัง ไม่เปิดเว็บ · 5 Note แปะแบบอ่านอย่างเดียว → งานพัง"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SCRIPT = H / "ใหม่" / "ดูหน้ารวมข่าว.py"
NOTE = "ข่าว ryt9 ที่ส่งในรายการแล้ว"
ok = bad = 0


def check(c, what, more=""):
    global ok, bad
    ok, bad = (ok + 1, bad) if c else (ok, bad + 1)
    print(("✓ " if c else "✗ ") + what + ("" if c else f" · {more}"))


def job(note_text=None, editable=True):
    d = Path(tempfile.mkdtemp(prefix="t11_"))
    (d / "out").mkdir()
    pj = {"inputs": {}, "outputs": {"รายการข่าว": "out/รายการข่าว", "พักงาน": "out/พักงาน"}}
    if note_text is not None:
        (d / "_note").mkdir()
        (d / "_note" / "n.md").write_text(note_text, encoding="utf-8")
        pj["notes"] = {NOTE: {"file": "_note/n.md", "editable": editable}}
    (d / "ports.json").write_text(json.dumps(pj, ensure_ascii=False), encoding="utf-8")
    return d


def run(d):
    p = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)], cwd=d, capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "ANVIL_OUT": str(d / "out"), "PYTHONIOENCODING": "utf-8"}, timeout=600)
    files = sorted(str(x.relative_to(d / "out")).replace("\\", "/") for x in (d / "out").rglob("*") if x.is_file())
    return p, files


d = job("")
p, files = run(d)
check(p.returncode == 0 and "รายการข่าว/ryt9-รายการข่าว.md" in files and not any(f.startswith("พักงาน") for f in files),
      "1 Note ว่าง → ส่งรายการเต็ม", f"{p.returncode} {files} {p.stderr[-500:]}")
news = json.loads((d / "out/รายการข่าว/ryt9-รายการข่าว.md.values.json").read_text(encoding="utf-8"))["ข่าว"]
note = (d / "_note/n.md").read_text(encoding="utf-8")
lines = [x for x in note.splitlines() if x.startswith(("20", "ไม่พบ"))]
check(note.startswith("# ข่าว ryt9 ที่ส่งในรายการแล้ว") and {x.split(" ", 1)[1] for x in lines} == {n["url"] for n in news},
      f"1 Note จดลิงก์ครบ {len(news)} ข่าว บรรทัดละข่าว", f"{len(lines)} vs {len(news)}")
check(f"ข่าวใหม่ (ไม่เคยอยู่ในรายการที่ส่งไปก่อนนี้): {len(news)}" in (d / "out/รายการข่าว/ryt9-รายการข่าว.md").read_text(encoding="utf-8"),
      "1 ใบรายการบอกจำนวนข่าวใหม่")

d2 = job(note)
p, files = run(d2)
check(p.returncode == 0 and files == ["พักงาน/ryt9-ไม่มีข่าวใหม่.md"], "2 รันซ้ำ ไม่มีข่าวใหม่ → พักงานอย่างเดียว",
      f"{p.returncode} {files} {p.stderr[-500:]}")
if files == ["พักงาน/ryt9-ไม่มีข่าวใหม่.md"]:
    print("   ", (d2 / "out" / files[0]).read_text(encoding="utf-8").splitlines()[3][:160])
# the site may put out a new story between run 1 and 2: then run 2 sends a list with a few new · say so, not a failure of the rule
if files and files[0].startswith("รายการข่าว"):
    print("    (ระหว่างรอบ 1 กับ 2 เว็บลงข่าวใหม่:", p.stdout.strip(), ")")

drop = lines[0]
d3 = job(note.replace(drop + "\n", ""))
p, files = run(d3)
txt = (d3 / "out/รายการข่าว/ryt9-รายการข่าว.md").read_text(encoding="utf-8") if "รายการข่าว/ryt9-รายการข่าว.md" in files else ""
check(p.returncode == 0 and "ข่าวใหม่ (ไม่เคยอยู่ในรายการที่ส่งไปก่อนนี้): " in txt and drop.split(" ", 1)[1] in (d3 / "_note/n.md").read_text(encoding="utf-8"),
      "3 ลิงก์ที่ไม่เคยจด 1 ข่าว → ส่งรายการเต็ม แล้วจดลิงก์นั้นเพิ่ม", f"{p.returncode} {files} {p.stdout[-200:]}")
print("   ", p.stdout.strip())

d4 = job(None)
p, files = run(d4)
check(p.returncode != 0 and not files and "ต้องแปะ Note" in p.stderr, "4 ไม่ได้แปะ Note → งานพัง ไม่ทำอะไร", f"{p.returncode} {files} {p.stderr[-300:]}")
d5 = job(note, editable=False)
p, files = run(d5)
check(p.returncode != 0 and not files, "5 Note อ่านอย่างเดียว → งานพัง", f"{p.returncode} {files}")

old = [x for x in note.splitlines()]
d6 = job(note + "2020-01-01 https://www.ryt9.com/s/iq/1\nไม่พบข้อมูล https://www.ryt9.com/s/iq/2\n")
p, files = run(d6)
n6 = (d6 / "_note/n.md").read_text(encoding="utf-8")
check("s/iq/1\n" not in n6 and "s/iq/2\n" not in n6, "6 Note ลบบรรทัดเก่ากว่าเมื่อวาน และลิงก์ไม่มีวันที่ที่หน้าเว็บไม่มีแล้ว", n6[-300:])
for x in (d, d2, d3, d4, d5, d6):
    shutil.rmtree(x, ignore_errors=True)
print(f"\nผ่าน {ok} / {ok + bad}")
