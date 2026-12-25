"""ลองกติกา 6.2 กับโฟลเดอร์งานจริงที่เครื่องรับงานทิ้งไว้ (นอกโรงงาน ไม่แตะอะไรใน ANVIL)
python ทดสอบ.py <ไฟล์กติกา> [พัง|ผ่าน|ทั้งหมด]  · พัง = 12 ครั้งที่พังของ 4 ข่าวใน 6.3 · ผ่าน = งาน 6.2 ที่เคยผ่าน (ผลต้องเหมือนเดิมทุกไบต์)"""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
RULES = Path(sys.argv[1]).resolve(); WHICH = (sys.argv[2:] or ["พัง"])[0]
WORK = Path(r"C:/Users/win11/AppData/Local/Temp/anvil-work")
BAD = ("6f49075d", "dce82963", "96afa152", "4e2b7cfc")
dirs = sorted(d for d in WORK.glob("*/job_*") if (d / "เครื่องมือ/บก.คัดหลักฐาน.rules.py").exists() and (d / "_form_answer.json").exists())
bad = [d for d in dirs if any(b in d.name for b in BAD)]
good = [d for d in dirs if d not in bad and (d / "_form_result.json").exists() and '"error"' not in (d / "_form_result.json").read_text(encoding="utf-8")] if (WHICH != "พัง") else []
OLD = Path(__file__).resolve().parent / "เดิม/บก.คัดหลักฐาน.rules.py"
PY = sys.executable


def run(d: Path, rules: Path = RULES):
    t = Path(tempfile.mkdtemp(prefix="t62_"))
    for p in d.iterdir():
        if p.name in ("out", "_form_result.json", "log.txt"): continue
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, t / p.name)
    (t / "out").mkdir()
    pr = subprocess.run([PY, str(rules), "after", str(t)], capture_output=True, text=True, encoding="utf-8")
    res = json.loads((t / "_form_result.json").read_text(encoding="utf-8")) if (t / "_form_result.json").exists() else {"error": "ไม่มีผล " + pr.stderr[-600:]}
    outs = {str(p.relative_to(t / "out")): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((t / "out").rglob("*")) if p.is_file()}
    shutil.rmtree(t, ignore_errors=True)
    return res, outs, pr.stdout.strip()


if WHICH in ("พัง", "ทั้งหมด"):
    for d in bad:
        res, outs, so = run(d)
        print("==", d.name[-14:], "·", ("พัง: " + res["error"][:400]) if res.get("error") else f"ผ่าน ทาง {res.get('port') or res}"[:200], "· ไฟล์ออก", len(outs))
        if so: print("   พิมพ์:", so[:600])
if WHICH in ("ผ่าน", "ทั้งหมด"):
    same = diff = 0
    for d in good:
        res, _, so = run(d); old, _, so0 = run(d, OLD)
        if res == old and not res.get("error"): same += 1
        else:
            diff += 1; print("ต่าง", d.name, (res.get("error") or so)[:300], "| เดิม", (old.get("error") or so0)[:200])
    print(f"งานที่เคยผ่าน {len(good)}: เหมือนเดิม {same} ต่าง {diff}")
