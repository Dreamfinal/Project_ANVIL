"""เทสต์ด่านกลางของนักเจาะ (ขั้น 3 · 6 ธ.ค. 2569) แบบไม่เรียก AI

ใช้คำตอบจริงของนักเจาะข่าวเบนซิน (a3d0f8a69d ครั้งที่ 1 จากเล่นซ้ำ.py) เปลี่ยนลิงก์ของทุกแหล่งเป็นหน้าเว็บในเครื่อง (127.0.0.1)
ให้ตัวดึงหน้าของกติกาดึงได้จริง แล้วดูว่าด่านกลางเลือกทางถูก:
- หน้ามีคำยกของทุกข้อ → ผลเจาะ · โน้ตบอก ทาง ก ผ่าน ทาง ข ผ่าน
- หน้ามีคำยกเฉพาะข้อที่ไม่ใช่ "เกิดอะไรขึ้น" → ผลเจาะ · ทาง ข จอด (จดไว้ ไม่ใช้ตัดสิน)
- หน้าไม่มีคำยกข้อไหนเลย (ครั้งที่ 3 ไม่ตีกลับ) → ยืนยันไม่ได้ · ไม่มีไฟล์ข้อเท็จจริงลำต้น · มีใบจอดบอกเหตุผล
ต้องรัน เล่นซ้ำ.py ก่อนหนึ่งครั้ง (ใช้โฟลเดอร์งานที่มันสร้าง)
รัน: cd work/เฝ้า3_ลำต้น_6ธค/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ทดสอบ_ด่านกลาง.py
"""
import html
import http.server
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

H = Path(__file__).resolve().parent
RULES = H.parent / "ใหม่" / "นักเจาะ" / "นักเจาะ.rules.py"
CASE = next((H / "ผลเล่นซ้ำ" / "a3d0f8a69d").glob("*-ครั้ง1-ใหม่"))
FILLER = "เอกสารนี้เป็นหน้าทดสอบของเทสต์ด่านกลาง ไม่เกี่ยวกับข่าวใดเลย " * 20
PAGES: dict[str, str] = {}


class Pages(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        body = PAGES.get(self.path.lstrip("/"))
        if body is None:
            self.send_error(404)
            return
        b = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


SRV = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages)
threading.Thread(target=SRV.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{SRV.server_address[1]}"


def page(parts: list[str]) -> str:
    paras = "".join(f"<p>{html.escape(p)}</p>" for p in parts)
    return f"<html><head><title>หน้าทดสอบ</title></head><body><main><p>{FILLER}</p>{paras}</main></body></html>"


def run(quoted: set[str], attempt: int) -> tuple[dict, str]:
    """quoted = รหัสข้อเท็จจริงที่หน้าเว็บมีคำยกให้ · ข้ออื่นหน้าไม่มี"""
    ans = json.loads((CASE / "_form_answer.json").read_text(encoding="utf-8"))
    r = ans["record"]
    for x in r["แหล่ง"]:
        x["url"] = f"{BASE}/{x['รหัส']}.html"
        parts = [q for f in r["ข้อเท็จจริง"] if f["แหล่ง"] == x["รหัส"] and f["รหัส"] in quoted
                 for q in re.split(r"\s*(?:…|\.{3,})\s*", f["คำยก"]) if q.strip()]
        PAGES[f"{x['รหัส']}.html"] = page(parts)
    d = Path(tempfile.mkdtemp(prefix="ด่านกลาง-"))
    shutil.copytree(CASE / "in", d / "in")
    shutil.copytree(CASE / "เครื่องมือ", d / "เครื่องมือ")
    shutil.copyfile(RULES, d / "เครื่องมือ" / "นักเจาะ.rules.py")
    shutil.copyfile(CASE / "ports.json", d / "ports.json")
    job = json.loads((CASE / "_form_job.json").read_text(encoding="utf-8"))
    job["attempt"] = attempt
    (d / "_form_job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
    (d / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run([sys.executable, "-X", "utf8", "เครื่องมือ/นักเจาะ.rules.py", "after", str(d)], cwd=d, capture_output=True, timeout=300)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
    shutil.rmtree(d, ignore_errors=True)
    return res, out


FACTS = json.loads((CASE / "_form_answer.json").read_text(encoding="utf-8"))["record"]["ข้อเท็จจริง"]
ALL = {f["รหัส"] for f in FACTS}
EVENT = {f["รหัส"] for f in FACTS if f["หัวข้อ"] == "เกิดอะไรขึ้น"}


class T(unittest.TestCase):
    def test_all_quotes_found_pass(self):
        res, out = run(ALL, 1)
        self.assertEqual(res.get("port"), "ผลเจาะ", (res.get("error"), out[-800:]))
        self.assertIn("ทาง ก ผ่าน", res["note"])
        self.assertIn("ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) ผ่าน", res["note"])
        self.assertTrue(any("_ข้อเท็จจริงลำต้น-" in f["name"] for f in res["files"]))

    def test_no_event_quote_still_passes_but_noted(self):
        self.assertTrue(EVENT and ALL - EVENT, "คำตอบตัวอย่างต้องมีทั้งข้อเกิดอะไรขึ้นและข้ออื่น")
        res, out = run(ALL - EVENT, 3)
        self.assertEqual(res.get("port"), "ผลเจาะ", (res.get("error"), out[-800:]))
        self.assertIn("ทาง ก ผ่าน", res["note"])
        self.assertIn("ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) จอด", res["note"])

    def test_nothing_confirmed_parks(self):
        res, out = run(set(), 3)
        self.assertEqual(res.get("port"), "ยืนยันไม่ได้", (res.get("error"), out[-800:]))
        self.assertIn("ทาง ก จอด", res["note"])
        names = [f["name"] for f in res["files"]]
        self.assertFalse(any("_ข้อเท็จจริงลำต้น-" in n for n in names), names)
        sheet = next(f["text"] for f in res["files"] if f["name"].endswith("ยืนยันไม่ได้-a3d0f8a69d.md"))
        self.assertIn("# จอด · ยืนยันไม่ได้", sheet)
        self.assertIn("ด่านกลาง:", sheet)
        self.assertTrue(any(n.endswith("ข่าวต้นทาง-a3d0f8a69d.md") for n in names), "ส่งไฟล์ขาเข้าต่อไปที่จอดด้วย")

    def test_nothing_confirmed_first_try_is_retried_not_parked(self):
        """ครั้งแรก คำยกหาไม่พบเป็นส่วนใหญ่ = ให้ AI ตอบใหม่ก่อน (กติกาเดิม) ด่านกลางไม่ตัดสินแทน"""
        res, _ = run(set(), 1)
        self.assertIs(res.get("retry"), True, res)


if __name__ == "__main__":
    unittest.main(verbosity=2)
