"""ลองสคริปต์ของทุกเว็บกับเว็บจริง นอกโรงงาน: ดูรายชื่อ → ดูซ้ำ (ต้องลงพักงาน) → ทำใบข่าว N ข่าวแรกและข่าวกระจายทั้งรายการ
python ลองจริง.py <โฟลเดอร์ผล> <N> [เว็บ …]"""
import json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from สร้างไฟล์ import build
R, N = Path(sys.argv[1]).resolve(), int(sys.argv[2])
ALL = build(); SITES = sys.argv[3:] or list(ALL)


def run(script, job):
    r = subprocess.run([sys.executable, str(script)], cwd=job, capture_output=True, text=True, encoding="utf-8", timeout=240,
                       env={**os.environ, "ANVIL_IN": str(job / "in"), "ANVIL_OUT": str(job / "out"), "PYTHONUTF8": "1"})
    return r.returncode, (r.stdout + r.stderr[-600:]).strip()


def site(s):
    x, src, d = ALL[s], H / "กล่อง" / s, R / s
    shutil.rmtree(d, ignore_errors=True); (d / "L").mkdir(parents=True); out = []
    (d / "L/note.md").write_text("", encoding="utf-8")
    (d / "L/ports.json").write_text(json.dumps({"notes": {x["note"]: {"file": "note.md", "editable": True}}}, ensure_ascii=False), encoding="utf-8")
    out.append(str(run(src / f"ดูรายชื่อ {x['name']}.py", d / "L")))
    vs = list((d / "L/out").rglob("*.values.json"))
    if not vs:
        return s, out + [p.read_text(encoding="utf-8") for p in (d / "L/out").rglob("*.md")]
    news = json.loads(vs[0].read_text(encoding="utf-8"))["ข่าว"]
    shutil.move(d / "L/out", d / "L/out1"); out.append("ซ้ำ: " + str(run(src / f"ดูรายชื่อ {x['name']}.py", d / "L")))
    pick = news if len(news) <= N else [news[int(i * len(news) / N)] for i in range(N)]
    ok = park = 0
    for k, n in enumerate(pick):
        j = d / f"A{k}"; (j / "in/ข่าว").mkdir(parents=True)
        (j / "in/ข่าว/_data-1.json").write_text(json.dumps({"values": n}, ensure_ascii=False), encoding="utf-8")
        c, o = run(src / f"ทำใบข่าว {x['name']}.py", j); good = any((j / "out/ข่าว").glob("*.md")) if (j / "out/ข่าว").exists() else False
        ok += good; park += not good; out.append(f"  {'✓' if good else '✗'} {c} {o[:230]}" + ("" if good else f" · {n['url'][:110]}")); time.sleep(2)
    return s, out + [f"  รายการ {len(news)} · ลอง {len(pick)} · ได้ใบข่าว {ok} · พักงาน {park}"]


with ThreadPoolExecutor(9) as ex:
    for s, o in ex.map(site, SITES):
        print("\n##", ALL[s]["name"]); print("\n".join(o))
