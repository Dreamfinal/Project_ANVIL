"""1.1 ใหม่กับเว็บจริง 2 รอบติดกัน: รอบแรกส่งรายการ รอบสองไม่มีข่าวใหม่ต้องพักเอง (เปิดหน้ารายชื่ออย่างเดียว ไม่ใช้ AI)"""
import json, os, subprocess, sys, tempfile; from pathlib import Path
H = Path(__file__).resolve().parent; t = Path(tempfile.mkdtemp()); (t / "_note").mkdir(); S = ["ryt9", "BBC", "CNA", "Guardian", "DW", "OilPrice.com"]
(t / "_note/a.md").write_text("\n".join(f"{s}: ทั้งหมด" for s in S), encoding="utf8"); (t / "_note/b.md").write_text("2026-12-18 | BBC | https://www.bbc.co.uk/news/old\n", encoding="utf8")
(t / "ports.json").write_text(json.dumps({"notes": {"เว็บที่เปิด": {"file": "_note/a.md"}, "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว": {"file": "_note/b.md", "editable": True}}}), encoding="utf8")
for k in (1, 2):
    r = subprocess.run([sys.executable, "-X", "utf8", str(H / "จบ/1.1/ดูรายชื่อรวม.py")], env={**os.environ, "ANVIL_OUT": str(t / f"out")}, capture_output=True, timeout=100); n = (t / "_note/b.md").read_text(encoding="utf8"); print("รอบ", k, r.returncode, r.stdout.decode("utf8").strip().splitlines()[-1], "| Note", len(n), "ตัวอักษร", n.count("\n20"), "ข่าว"); print(r.stderr.decode("utf8")[-300:])
print(n.splitlines()[:2], n.splitlines()[-1])
