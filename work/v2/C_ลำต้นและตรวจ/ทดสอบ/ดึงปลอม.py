"""รันกติกาของกล่องแบบไม่ออกเน็ต: แทนตัวดึงหน้าเว็บด้วยไฟล์ใน ทดสอบ/หน้าเว็บ/ (ข้อความจริงที่ดึงเก็บไว้ 4 ธ.ค. 2569)

    python -I -X utf8 ดึงปลอม.py <กติกา.rules.py> before|after <โฟลเดอร์งาน>

- หน้าเว็บ/<ชื่อ>.txt บรรทัดแรกคือ URL ที่เหลือคือข้อความของหน้า · ส่งให้กติกาเป็นหน้า HTML ที่มีกรอบ <article>
- URL ที่ไม่มีไฟล์ = ตอบ 403 (เหมือนเว็บที่ปฏิเสธโปรแกรม)
- ไม่แตะเน็ตจริงเลย: ทุก urlopen ผ่านตัวนี้ และ curl ของ Windows ถูกปิด (shutil.which คืน None, ไม่มีไฟล์ระบบ)
"""
import html
import io
import os
import runpy
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = {}
for f in sorted((HERE / "หน้าเว็บ").glob("*.txt")):
    url, _, body = f.read_text(encoding="utf-8").partition("\n")
    PAGES[url.strip()] = body.strip()


class Page(io.BytesIO):
    def __init__(self, raw: bytes):
        super().__init__(raw)
        self.headers = {"Content-Type": "text/html; charset=utf-8"}


def fake_urlopen(req, timeout=None, **_):
    url = req.full_url if isinstance(req, urllib.request.Request) else str(req)
    if url not in PAGES:
        raise urllib.error.HTTPError(url, 403, "Forbidden (ทดสอบ)", {}, None)
    paras = "".join(f"<p>{html.escape(p)}</p>\n" for p in PAGES[url].split("\n") if p.strip())
    return Page(f"<html><head><title>หน้าทดสอบ</title></head><body><article>\n{paras}</article></body></html>".encode("utf-8"))


urllib.request.urlopen = fake_urlopen
os.environ["SystemRoot"] = str(HERE / "ไม่มีระบบ")
import shutil  # noqa: E402
shutil.which = lambda *a, **k: None
rules, stage, job = sys.argv[1:4]
sys.argv = [rules, stage, job]
runpy.run_path(rules, run_name="__main__")
