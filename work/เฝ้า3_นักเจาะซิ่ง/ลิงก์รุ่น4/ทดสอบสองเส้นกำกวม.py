"""ด่านลิงก์รุ่น 4: ถ้าเครื่องมือให้ที่อยู่สองเส้นที่ต่างกันแค่ตัวคั่นคำ (+ กับ %20) ห้ามเดา ต้องตีกลับและบอกจุดที่ต่าง
ใช้ข่าว 12860076 ครั้งที่ 2 ที่สร้างจาก เล่นงานจริงสองข่าว.py แล้วเติมที่อยู่อีกเส้นเข้ารายชื่อของเครื่องมือ"""
import json, re, subprocess, sys, tempfile, shutil
from pathlib import Path
H = Path(__file__).resolve().parent
src = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as t:
    d = Path(t) / "j"; shutil.copytree(src, d)
    w = json.loads((d / "_form_web.json").read_text(encoding="utf-8"))
    # the real address is in the ผลเจาะ file (and maybe in the tool's list)
    good = next(m.group(0) for f in (d / "in").rglob("ผลเจาะ-*.md")
                for m in re.finditer(r"https?://[^\s)\]>\"'|<]+27409686\.html", f.read_text(encoding="utf-8")))
    w["pages"].append({"url": good.replace("%2Bemerge", "%20emerge"), "seen": "ผลค้นหา"})
    (d / "_form_web.json").write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")
    (d / "_form_result.json").unlink(missing_ok=True)
    subprocess.run([sys.executable, "-I", "-X", "utf8", str(H / "ใหม่" / "นักตรวจตัวเลข.rules.py"), "after", str(d)], check=True)
    res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
    ok = res.get("retry") is True and "ต่างกันตั้งแต่ตัวที่" in res.get("error", "")
    print("ผ่าน" if ok else "ไม่ผ่าน", "·", res.get("error", "ไม่ตีกลับ (ผิด)")[:700])
    sys.exit(0 if ok else 1)
