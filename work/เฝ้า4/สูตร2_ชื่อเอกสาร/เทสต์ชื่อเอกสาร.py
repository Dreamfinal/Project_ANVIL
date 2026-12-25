"""ทดสอบ 3.1 เดิม/ใหม่ กับแพ็กจริง 10 ข่าว (ขาเข้าของ 3.1 วันที่ 29 พ.ย. · ไม่เรียก AI ไม่แตะโรงงาน)
ต้องได้: ทุกอย่างในแฟ้มเหมือนเดิม ยกเว้นชื่อเอกสาร D4… · ชื่อใหม่มาจากทะเบียนแหล่งของผลเจาะ หรือชื่อเว็บ"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent
PACKS = Path(sys.argv[1])
def run(script, pack):
    with tempfile.TemporaryDirectory() as t:
        job = Path(t) / "job"; shutil.copytree(pack, job)
        subprocess.run([sys.executable, str(script)], cwd=job, check=True, capture_output=True)
        out = next((job / "out" / "แฟ้ม").glob("*.json"))
        return json.loads(out.read_text(encoding="utf-8"))
bad = 0
for pack in sorted(PACKS.iterdir()):
    a, b = run(H / "เดิม" / "w4_to_s2.py", pack), run(H / "ใหม่" / "w4_to_s2.py", pack)
    strip = lambda d: {**d, "sources": {k: {**v, "title": None} for k, v in d["sources"].items()},
                       "full_text": {k: {**v, "ชื่อ": None} for k, v in d["full_text"].items()}}
    same = json.dumps(strip(a), sort_keys=True, ensure_ascii=False) == json.dumps(strip(b), sort_keys=True, ensure_ascii=False)
    bad += not same
    print(f"== {pack.name} · ส่วนอื่นเหมือนเดิม: {same}")
    for k in b["sources"]:
        if a["sources"][k]["title"] != b["sources"][k]["title"]:
            print(f"   {k} {a['sources'][k]['title'][:60]!r} → {b['sources'][k]['title'][:90]!r}")
print("ไม่ผ่าน", bad)
