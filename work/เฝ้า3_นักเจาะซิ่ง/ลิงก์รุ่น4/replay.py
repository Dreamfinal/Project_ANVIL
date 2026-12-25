"""ทดสอบด่านลิงก์รุ่น 3 กับงานจริงทุกครั้งที่เครื่องรับงานเก็บโฟลเดอร์ไว้ (เฝ้า 3 · คำตอบ AI จริง + _form_web.json จริง)
รัน after ของกติกา เดิม/ กับ ใหม่/ บนสำเนาโฟลเดอร์ · ไม่เรียก AI ไม่แตะโรงงาน
ต้องได้: ครั้งที่เดิมผ่าน ใหม่ผ่านเหมือนเดิมทุกไบต์ · ครั้งที่เดิมตีกลับเพราะลิงก์ ใหม่ซ่อมได้เฉพาะลิงก์ที่ตรงหน้าเดียวของเครื่องมือ
ใช้: python replay.py <โฟลเดอร์ anvil-work ของเครื่อง>"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
WORK = Path(sys.argv[1])
RULES = {"นักเจาะ.rules.py", "นักตรวจตัวเลข.rules.py", "บก.คัดหลักฐาน.rules.py"}
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")


def after(rules: Path, src: Path) -> dict:
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "j"
        shutil.copytree(src, d, ignore=shutil.ignore_patterns(rules.name, "_form_result.json", "out"))
        subprocess.run([sys.executable, str(rules), "after", str(d)], check=True, capture_output=True)
        res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
        return {"res": res, "files": {"result": json.dumps(res, ensure_ascii=False).encode()}}


tally, shown = Counter(), 0
for job in sorted(WORK.glob("job_04a15f7a_*")):
    rules = [p.name for p in job.glob("เครื่องมือ/*.rules.py") if p.name in RULES]
    if not rules or not (job / "_form_answer.json").exists():
        continue
    name = rules[0]
    a, b = after(H / "เดิม" / name, job), after(H / "ใหม่" / name, job)
    ea, eb = a["res"].get("error"), b["res"].get("error")
    key = ("ผ่าน" if not ea else "ตีกลับ") + " → " + ("ผ่าน" if not eb else "ตีกลับ")
    if not ea and not eb:
        same = a["res"] == b["res"] and a["files"] == b["files"]
        key += " (เหมือนเดิมทุกไบต์)" if same else " (ต่าง!)"
    tally[(name, key)] += 1
    if ea and not eb or (ea and eb and "ลิงก์" in ea) or (not ea and eb) or key.endswith("(ต่าง!)"):
        shown += 1
        print(f"== {name.split('.')[0]} {job.name[-15:]} {key}")
        if ea:
            print("   เดิม:", ea[:200])
        if eb:
            print("   ใหม่:", eb[:420])
        if ea and not eb:
            mended = sorted({u for f in b["files"].values() for u in LINK.findall(f.decode("utf-8", "replace"))}
                            - {u for f in a["files"].values() for u in LINK.findall(f.decode("utf-8", "replace"))})
            print("   ลิงก์ที่ซ่อมแล้วในผลงาน:", [u[:120] for u in mended][:4])
print()
for (name, key), n in sorted(tally.items()):
    print(f"{name:24} {key:32} {n}")
