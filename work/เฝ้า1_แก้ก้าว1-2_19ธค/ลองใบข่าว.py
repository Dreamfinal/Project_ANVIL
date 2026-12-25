"""1.5 เก่าเทียบใหม่กับหน้าเว็บจริงที่เคยโดนพักเพราะไม่ถึง 3 บรรทัด (เปิดเว็บอย่างเดียว ไม่เรียก AI)"""
import json, os, re, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = sys.argv[1]; z = zipfile.ZipFile(H.parents[1] / "data/backups/anvil-auto-20261219-002133.zip"); U = {}
for l in open(B + "/da093f01_packets.jsonl", encoding="utf8"):
    if "p_all_wbulxt63d" not in l: continue
    for it in json.loads(l).get("items", []):
        t = z.read("blobs/" + it["sha256"]).decode("utf8", "replace"); m = re.search(r"แค่ (\d) บรรทัด ([\d,]+) ตัวอักษร", t)
        if m and int(m[1]) < 3 and int(m[2].replace(",", "")) >= 400: U[re.search(r"https?://[^\s<>]+", t)[0]] = (m[1], m[2])
def go(a):
    u, ed = a
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "in/ข่าว").mkdir(parents=True); (Path(t) / "in/ข่าว/_data-1.json").write_text(json.dumps({"values": {"url": u, "title": "x", "วันที่": "2026-12-18", "เวลา": "10:00"}}), encoding="utf8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(H / ed / "1.5/ทำใบข่าวรวม.py")], env={**os.environ, "ANVIL_IN": t + "/in", "ANVIL_OUT": t + "/out"}, capture_output=True, timeout=60)
        f = [p for p in Path(t, "out").rglob("*.md")]; x = f[0].read_text(encoding="utf8") if f else r.stderr.decode("utf8", "replace")[-200:]
        return u, ed, (f[0].parent.name if f else "พัง"), x.split("## เนื้อข่าว")[-1].strip()
with ThreadPoolExecutor(4) as ex: R = list(ex.map(go, [(u, e) for u in U for e in ("เดิม", "ใหม่")]))
for u, e, port, x in R: print(e, port, len(x), U[u], u[-60:], "| ท้าย:", " ".join(x[-110:].split()) if e == "ใหม่" else "")
