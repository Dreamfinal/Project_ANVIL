"""ลองสคริปต์ 1.4 ใหม่กับหน้าเว็บจริงที่เก็บไว้ 119 หน้า (ไม่ออกเน็ต ไม่แตะโรงงาน)
python ทดสอบ.py <โฟลเดอร์ที่มี pages/ md/ stock14.json> <โฟลเดอร์ผล>"""
import html, importlib.util, json, os, re, subprocess, sys, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H, S, R = Path(__file__).resolve().parent, Path(sys.argv[1]), Path(sys.argv[2])
P = json.loads((S / "stock14.json").read_text(encoding="utf-8"))["pieces"]


def run(script, out):
    """the script as the box runs it, the network replaced by the saved pages"""
    inn = R / "in" / "ข่าว"; inn.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    for k, p in enumerate(P):
        (inn / f"_data-{k:03}.json").write_text(json.dumps(p["data"], ensure_ascii=False), encoding="utf-8")
    boot = ("import sys,urllib.request,pathlib,runpy\nP=pathlib.Path(sys.argv[1])\n"
            "urllib.request.urlopen=lambda r,timeout=0:open(P/(r.full_url.rsplit('/',1)[1]+'.html'),'rb')\nrunpy.run_path(sys.argv[2],run_name='__main__')\n")
    subprocess.run([sys.executable, "-c", boot, str(S / "pages"), str(script)], check=True,
                   env={**os.environ, "ANVIL_IN": str(R / "in"), "ANVIL_OUT": str(out), "PYTHONUTF8": "1"})


run(H / "เดิม" / "ทำใบข่าว.py", R / "old"); run(H / "ใหม่" / "ทำใบข่าว.py", R / "new")
flat = lambda s: re.sub(r"[\s|/]+", "", s)  # noqa: E731
body = lambda p: [x.strip("\n") for x in p.read_text(encoding="utf-8").split("## เนื้อข่าว", 1)[1].split("\n\n") if x.strip()][1:]  # noqa: E731
bare = lambda x: re.sub(r"^(• |\d+\. )", "", x)  # noqa: E731
bad = same = grew = 0
oldc = newc = 0
for f in sorted((R / "old" / "ข่าว").glob("*.md")):
    i = f.stem.split("-")[1]
    o, n = body(f), body(R / "new" / "ข่าว" / f.name)
    page = (S / "pages" / f"{i}.html").read_text(encoding="utf-8", errors="replace")
    b = re.search(r'<div class="content"><!-- body text -->(.*?)<hr\s*/?>', page, re.S).group(1)
    allt = flat(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<(script|style|noscript)\b.*?</\1>|<!--.*?-->", "", b, flags=re.S))))
    mine = ""  # the lines joined again; a mark (• or 1.) the script put in front is left out, one the page itself has is kept
    for x in n:
        if not x.startswith("(ตาราง "):
            x = re.sub(r"^\(คำบรรยายภาพ: (.*)\)$", r"\1", x)
            mine += flat(x) if allt.startswith(flat(x), len(mine)) else flat(bare(x))
    kept = iter(n); order = all(any(x in (y, bare(y)) for y in kept) for x in o)  # every old line is still there, same order
    head = f.read_text(encoding="utf-8").split("## เนื้อข่าว")[0] == (R / "new" / "ข่าว" / f.name).read_text(encoding="utf-8").split("## เนื้อข่าว")[0]
    vals = (R / "old" / "ข่าว" / (f.name + ".values.json")).read_bytes() == (R / "new" / "ข่าว" / (f.name + ".values.json")).read_bytes()
    multi = [x for x in n if "\n" in x or x.startswith(("- ", "#"))]
    ok = allt == mine and order and head and vals and not multi
    if not ok:
        bad += 1
        k = next((k for k, (a, c) in enumerate(zip(allt, mine)) if a != c), min(len(allt), len(mine)))
        print("ไม่ผ่าน", i, dict(ครบ=allt == mine, ลำดับเดิม=order, หัว=head, ค่า=vals, บรรทัด=multi[:2]), allt[k - 20:k + 40], "<>", mine[k - 20:k + 40])
    same += o == n; grew += o != n
    oldc += sum(map(len, o)); newc += sum(map(len, n))
print(f"ใบข่าว {same + grew} · ไม่ผ่าน {bad} · เนื้อเท่าเดิมทุกบรรทัด {same} · เนื้อเพิ่ม {grew} · ตัวอักษรรวม {oldc:,} → {newc:,}"
      f" · พักงาน เดิม {len(list((R / 'old' / 'พักงาน').glob('*')))} ใหม่ {len(list((R / 'new' / 'พักงาน').glob('*')))}")
