"""1) outlet_in ของทุกไฟล์ใหม่กับประโยคทดสอบ  2) ทุกโฟลเดอร์งานจริงที่เครื่องรับงานเก็บไว้ ซึ่งใช้ไฟล์รุ่นเดิมตัวใดตัวหนึ่ง: after ด้วยรุ่นเดิมกับรุ่นใหม่ ผลต้องเหมือนกัน
ยกเว้นข้อความที่มีชื่อดัชนี"""
import hashlib, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; WORK = Path(r"C:/Users/win11/AppData/Local/Temp/anvil-work")
CASES = {"ดัชนี Straits Times ปิดลดลง 1.29%": "", "The Straits Times Index closed lower": "", "STI fell 1%": "",
         "the Straits Times reported": "Straits Times", "Reuters said": "Reuters", "รอยเตอร์รายงาน": "รอยเตอร์", "Straits Times Index, Reuters said": "Reuters"}
bad = 0
for f in sorted((H / "ใหม่").glob("*.py")):
    t = f.read_text(encoding="utf-8"); a = t.index("OUTLETS = ["); b = t.index("    return m.group(0) if m else", a)
    g = {"re": re, "NEWS_BANNED": []}; exec(t[a:b] + "    return m.group(0) if m else \"\"\n", g)
    got = {c: g["outlet_in"](c) for c in CASES}
    wrong = {c: (got[c], w) for c, w in CASES.items() if got[c].lower() != w.lower()}
    bad += bool(wrong); print("ประโยคทดสอบ", f.name, "ผ่าน" if not wrong else f"ผิด {wrong}")
old_by = {f.name.split("_", 1)[0]: f for f in (H / "เดิม").glob("*.py")}
same = changed = 0; rows = []
for d in sorted(WORK.glob("*/job_*")):
    if not (d / "_form_answer.json").exists() or not (d / "เครื่องมือ").exists(): continue
    for r in (d / "เครื่องมือ").glob("*.rules.py"):
        k = hashlib.sha256(r.read_bytes()).hexdigest()[:8]
        if k not in old_by: continue
        res = []
        for rules in (old_by[k], H / "ใหม่" / old_by[k].name):
            t = Path(tempfile.mkdtemp(prefix="tidx_"))
            for p in d.iterdir():
                if p.name in ("out", "_form_result.json", "log.txt"): continue
                (shutil.copytree if p.is_dir() else shutil.copy2)(p, t / p.name)
            (t / "out").mkdir()
            subprocess.run([sys.executable, str(rules), "after", str(t)], capture_output=True, text=True, encoding="utf-8")
            res.append((t / "_form_result.json").read_text(encoding="utf-8") if (t / "_form_result.json").exists() else "ไม่มีผล")
            shutil.rmtree(t, ignore_errors=True)
        if res[0] == res[1]: same += 1
        else:
            changed += 1; o, n = (json.loads(x) if x.startswith("{") else {"error": x} for x in res)
            rows.append(f"{d.name} {old_by[k].name[9:]}: เดิม {(o.get('error') or 'ผ่าน')[:160]} || ใหม่ {(n.get('error') or 'ผ่าน')[:160]}")
print(f"งานจริงที่เก็บไว้: ผลเหมือนเดิม {same} · เปลี่ยน {changed}"); print("\n".join(rows)); sys.exit(1 if bad else 0)
