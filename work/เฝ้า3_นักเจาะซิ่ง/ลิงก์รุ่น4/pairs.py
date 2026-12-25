"""ดูคู่ลิงก์ที่กติกาใหม่ซ่อม (ลิงก์ที่ AI เขียน → ที่อยู่ของเครื่องมือ) ในงานที่ตีกลับจริงแต่ใหม่ผ่าน · ใช้ตรวจด้วยตาว่าหน้าเดียวกันจริง"""
import json, re, shutil, subprocess, sys, tempfile, urllib.parse
from pathlib import Path
H = Path(__file__).resolve().parent
LINK = re.compile(r"https?://[^\s)\]>\"'|<\\]+")
site = lambda u: urllib.parse.urlsplit(u).netloc.lower().removeprefix("www.")
for job in sorted(Path(sys.argv[1]).glob("job_04a15f7a_*")):
    if not (job / "เครื่องมือ" / "นักเจาะ.rules.py").exists():
        continue
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "j"; shutil.copytree(job, d, ignore=shutil.ignore_patterns("_form_result.json", "out"))
        subprocess.run([sys.executable, str(H / "ใหม่" / "นักเจาะ.rules.py"), "after", str(d)], check=True, capture_output=True)
        res = (d / "_form_result.json").read_text(encoding="utf-8")
    if '"error"' in res[:20]:
        continue
    ans = (job / "_form_answer.json").read_text(encoding="utf-8")
    web = {p["url"] for p in json.loads((job / "_form_web.json").read_text(encoding="utf-8"))["pages"]}
    a_links = {u.rstrip(".,;:") for u in LINK.findall(ans)}
    r_links = {u.rstrip(".,;:") for u in LINK.findall(res)}
    for u in sorted(a_links - r_links):
        to = [g for g in r_links - a_links if site(g) == site(u)]
        print(f"{job.name[-15:]}  {urllib.parse.unquote(u)[:95]}\n{'':17}→ {[urllib.parse.unquote(g)[:95] for g in to]}")
