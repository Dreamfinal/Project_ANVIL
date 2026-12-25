"""ลองตัวรวมรายชื่อกับเว็บปลอม (ไม่ต่อเน็ต): รันซ้ำ · เว็บพัง · เว็บพักงาน · เว็บกลับมา · หัวข้อเดียวกันคนละเว็บ · พังหมด"""
import json, os, shutil, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; D = datetime.now(timezone(timedelta(hours=7))).date().isoformat()
with tempfile.TemporaryDirectory() as t:
    t = Path(t); T, J = t / "tools", t / "job"; T.mkdir(); J.mkdir(); main = T / "ดูรายชื่อรวม.py"
    shutil.copy(H / "กล่อง/รายชื่อ/ดูรายชื่อรวม.py", main); S = J / "s.md"; S.write_text("", encoding="utf-8")
    (J / "p.md").write_text("BBC: ทั้งหมด\nCNA: ทั้งหมด\n", encoding="utf-8")
    (J / "ports.json").write_text(json.dumps({"notes": {"เว็บที่เปิด": {"file": "p.md", "editable": False}, "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว": {"file": "s.md", "editable": True}}}), encoding="utf-8")

    def site(name, n, how=""):
        news = [{"url": f"https://{name}.x/{i}", "title": f"t{i}", "หมวด": "-", "วันที่": D, "เวลา": "01:00", "หัวข้อกับวัน": f"{D} · t{i}"} for i in range(n)]
        body = {"crash": "raise ValueError('boom')", "park": "p=o/'พักงาน';p.mkdir(parents=True);(p/'a.md').write_text('# x\\n\\n- ดูเมื่อ: 1\\n- เหตุผล: เปิดไม่ได้สักหน้า\\n- https://a: เว็บตอบรหัส HTTP 403\\n',encoding='utf-8')"}.get(
            how, f"p=o/'รายการข่าว';p.mkdir(parents=True);(p/'a.md').write_text('x',encoding='utf-8');(p/'a.md.values.json').write_text({json.dumps(dict(ข่าว=news))!r},encoding='utf-8')")
        (T / f"ดูรายชื่อ {name}.py").write_text(f"import os;from pathlib import Path\no=Path(os.environ['ANVIL_OUT'])\n{body}\n", encoding="utf-8")

    def go(want):
        shutil.rmtree(J / "out", ignore_errors=True)
        r = subprocess.run([sys.executable, str(main)], cwd=J, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "ANVIL_OUT": str(J / "out"), "PYTHONIOENCODING": "utf-8"})
        v = list((J / "out").rglob("*.values.json")); got = len(json.loads(v[0].read_text(encoding="utf-8"))["ข่าว"]) if v else [p.stem for p in (J / "out").rglob("*.md")]
        print("ผ่าน" if got == want and r.returncode == 0 else f"ไม่ผ่าน {got} {want} {r.stderr[-500:]}", "·", want, "·", r.stdout.strip().replace("\n", " / ")[:230])
    site("BBC", 3); site("CNA", 3); go(6)                       # หัวข้อเดียวกันสองเว็บ = อยู่ครบ
    go(["รวมทุกเว็บ-ไม่มีข่าวใหม่"])
    site("CNA", 3, "crash"); go(["รวมทุกเว็บ-ไม่มีข่าวใหม่"])        # เว็บพัง เว็บอื่นไม่มีใหม่: รายชื่อเดิมอยู่ต่อ
    site("BBC", 4); go(4)                                        # ส่งรายการใหม่ที่ไม่มี CNA
    site("CNA", 3); go(7)                                        # กลับมา = นับเป็นข่าวใหม่ ส่งให้ครบ
    site("CNA", 3, "park"); site("BBC", 3, "park"); go(["รวมทุกเว็บ-ไม่ได้ข่าวสักเว็บ"])
    (J / "p.md").write_text("BBC: 1\n", encoding="utf-8"); site("BBC", 4); go(1)
