"""เทสต์ลำต้นย่อย (ขั้น 3.5 · 7 ธ.ค. 2569) แบบไม่เรียก AI: นักค้น → คนยกคำ → คนเขียนลำต้น ต่อกันแบบที่เครื่องรับงานทำจริง

ใช้คำตอบจริงของนักเจาะข่าวเบนซิน (a3d0f8a69d ครั้งที่ 1 จากเล่นซ้ำ.py) แบ่งเป็น 3 คำตอบ:
  ก. แหล่ง + subcat + สมุดคิด (ใช้ตอบหัวข้อ = หัวข้อของข้อเท็จจริงที่อ้างแหล่งนั้น) · ข. ข้อเท็จจริง · ค. 6 ส่วน + ช่องว่าง
ลิงก์ของทุกแหล่งเปลี่ยนเป็นหน้าเว็บในเครื่อง (127.0.0.1) ให้ตัวดึงหน้าของกติกาดึงได้จริง (หน้าที่อยู่ใน BLOCKED ตอบ 403)
คำตอบปลอมทุกอันผ่านตัวตรวจ schema ตัวจริงของ worker ก่อน · ผลแต่ละขั้นวางเป็นขาเข้าของขั้นถัดไปแบบ worker
(ชื่อไฟล์ตัดโฟลเดอร์บนสุด <id>/ ออก + _data-1.json {"folder": <id>} · ไฟล์ text เขียนด้วย write_text แบบ worker)
เทียบชิ้นสุดท้ายกับผลของนักเจาะเดิม (ใหม่/นักเจาะ/) บนหน้าเว็บชุดเดียวกัน: ชื่อไฟล์ หัวข้อผลเจาะ และช่อง JSON ต้องเหมือนกัน
แล้วให้ before ของแก่นข่าว (ใหม่/แก่นข่าว/) อ่านชิ้นสุดท้าย ต้องได้คำสั่ง ไม่ใช่ "ชิ้นงานขาด"
ต้องรัน เล่นซ้ำ.py ก่อนหนึ่งครั้ง (ใช้โฟลเดอร์งานที่มันสร้าง)
รัน: cd work/เฝ้า3_ลำต้น_6ธค/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ทดสอบ_ลำต้นย่อย.py
"""
import copy
import datetime
import html
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

H = Path(__file__).resolve().parent
LAB = H.parent / "ใหม่"
RULES = LAB / "ลำต้นย่อย" / "ลำต้นย่อย.rules.py"
SCHEMA = {m: json.loads((LAB / "ลำต้นย่อย" / f"{m}.schema.json").read_text(encoding="utf-8"))
          for m in ("นักค้น", "คนยกคำ", "คนเขียนลำต้น", "ด่านยืนยันเหตุการณ์")}
OLD_DIGGER = LAB / "นักเจาะ" / "นักเจาะ.rules.py"
CORE = LAB / "แก่นข่าว" / "แก่นข่าว.rules.py"
CASE = next((H / "ผลเล่นซ้ำ" / "a3d0f8a69d").glob("*-ครั้ง1-ใหม่"))
CODE = "a3d0f8a69d"
sys.path.insert(0, str(H.parents[2] / "server"))
from anvil.worker import schema_errors  # noqa: E402  ตัวตรวจ schema ตัวเดียวกับเครื่องรับงาน

CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True, "form_before_result": True}
LABELS = {"นักค้น": "3.7 นักค้น · stocks", "คนยกคำ": "3.20 คนยกคำ", "คนเขียนลำต้น": "3.21 คนเขียนลำต้น",
          "ด่านยืนยันเหตุการณ์": "3.22 ด่านยืนยันเหตุการณ์"}
PORTS = {"นักค้น": ["ผลค้น", "ยืนยันไม่ได้", "พักงาน"], "คนยกคำ": ["ยกคำแล้ว", "ยืนยันไม่ได้", "พักงาน"],
         "คนเขียนลำต้น": ["ผลเจาะ", "พักงาน"], "ด่านยืนยันเหตุการณ์": ["ไปเขียน", "ค้นเพิ่ม", "พักงาน"]}
IN_PORT = {"นักค้น": "ใบงาน", "คนยกคำ": "ผลค้น", "คนเขียนลำต้น": "ยกคำแล้ว", "ด่านยืนยันเหตุการณ์": "ยกคำแล้ว"}
FILLER = "เอกสารนี้เป็นหน้าทดสอบของเทสต์ลำต้นย่อย ไม่เกี่ยวกับข่าวใดเลย " * 20
PAGES: dict[str, str] = {}
BLOCKED: set[str] = set()


class Pages(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        name = self.path.lstrip("/")
        if name in BLOCKED:
            self.send_error(403)
            return
        body = PAGES.get(name)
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
FULL = json.loads((CASE / "_form_answer.json").read_text(encoding="utf-8"))["record"]
for _x in FULL["แหล่ง"]:
    _x["url"] = f"{BASE}/{_x['รหัส']}.html"
FACTS = FULL["ข้อเท็จจริง"]
ALL = {f["รหัส"] for f in FACTS}
TICKET = {f.relative_to(CASE / "in" / "ใบงาน").as_posix(): f.read_bytes() for f in sorted((CASE / "in" / "ใบงาน").rglob("*")) if f.is_file()}
# ผู้อ่านหลัก (ไฟล์ของด่านขนาด เฝ้า 2) ที่แก่นข่าวต้องใช้ · ใบงานรอบเล่นซ้ำเก่ากว่าด่านขนาด จึงใส่ให้เองแบบที่ด่านขนาดเขียน
TICKET[f"_ผู้อ่าน-{CODE}.json"] = json.dumps({"ข่าว": CODE, "ผู้อ่านเป้าหมาย": "นักลงทุนที่ถือหุ้นสายการบินและผู้ใช้รถที่เติม E10"},
                                           ensure_ascii=False).encode("utf-8")


def serve(quoted: set[str], blocked: set[str] = frozenset()) -> None:
    """หน้าของแหล่ง S<n> มีคำยกของข้อใน quoted · แหล่งใน blocked ตอบ 403"""
    PAGES.clear()
    BLOCKED.clear()
    for x in FULL["แหล่ง"]:
        parts = [q for f in FACTS if f["แหล่ง"] == x["รหัส"] and f["รหัส"] in quoted
                 for q in re.split(r"\s*(?:…|\.{3,})\s*", f["คำยก"]) if q.strip()]
        paras = "".join(f"<p>{html.escape(p)}</p>" for p in parts)
        PAGES[f"{x['รหัส']}.html"] = f"<html><head><title>หน้าทดสอบ</title></head><body><main><p>{FILLER}</p>{paras}</main></body></html>"
    BLOCKED.update(f"{k}.html" for k in blocked)


def ans_search() -> dict:
    topics = lambda k: list(dict.fromkeys(f["หัวข้อ"] for f in FACTS if f["แหล่ง"] == k))  # noqa: E731
    return {"port": "ผลค้น", "record": {
        "subcat": FULL["subcat"], "สมุดคิด": copy.deepcopy(FULL["สมุดคิด"]),
        "แหล่ง": [{**{k: x[k] for k in ("รหัส", "url", "ผู้ออกเอกสาร", "ชื่อเอกสาร", "วันที่เผยแพร่", "ชนิดแหล่ง")},
                   "ใช้ตอบหัวข้อ": topics(x["รหัส"])} for x in FULL["แหล่ง"]]}}


def ans_quote() -> dict:
    return {"port": "ยกคำแล้ว", "record": {"ข้อเท็จจริง": copy.deepcopy(FACTS)}}


def ans_write() -> dict:
    """แบบฟอร์มคนเขียนตั้งแต่แผนแก้ลำต้น 2: คำตอบสั้นเดิมของนักเจาะใส่เป็น "ตอบได้เพิ่ม" ข้อเดียว (มี [T..] ครบ)"""
    keys = ("เกิดอะไรขึ้น", "ทำไม", "ตัวเลขเทียบ", "ใครได้ใครเสีย", "ต่อไปต้องจับตา", "ช่องว่างและข้อขัดกัน")
    return {"port": "ผลเจาะ", "record": {"ตัวเลขคู่เทียบ": [], "ตอบได้เพิ่ม": [FULL["คำตอบสั้น"]], "ยังตอบไม่ได้": [],
                                       **{k: copy.deepcopy(FULL[k]) for k in keys}}}


def pair(what, unit, a, b) -> dict:
    """คู่ตัวเลข: a, b = (รหัส, ค่า, เมื่อ)"""
    side = lambda x: {"รหัส": x[0], "ค่า": x[1], "เมื่อ": x[2]}  # noqa: E731
    return {"วัดอะไร": what, "หน่วย": unit, "ก่อน": side(a), "หลัง": side(b)}


class Job:
    """โฟลเดอร์งานหนึ่งงานแบบที่ worker ทำ (server/anvil/worker.py _prepare · _run_form)"""

    def __init__(self, rules: Path, label: str, in_port: str, ports: list[str], files: dict[str, bytes], attempt: int = 1,
                 data: dict | None = None, web: list[str] | None = None):
        self.dir = Path(tempfile.mkdtemp(prefix="ลำต้นย่อย-"))
        base = self.dir / "in" / in_port
        for name, b in files.items():
            p = base / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
        if data is not None:
            (base / "_data-1.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        (self.dir / "ports.json").write_text(json.dumps({"inputs": {in_port: f"in/{in_port}"},
                                                         "outputs": {p: f"out/{p}" for p in ports}}, ensure_ascii=False), encoding="utf-8")
        for p in ports:
            (self.dir / "out" / p).mkdir(parents=True)
        if web is not None:  # _form_web.json ของ worker ข้อ 224 (หน้าที่เครื่องมือค้นเว็บให้มา)
            (self.dir / "_form_web.json").write_text(json.dumps({"pages": [{"url": u, "seen": "เปิดอ่าน"} for u in web]}), encoding="utf-8")
        (self.dir / "เครื่องมือ").mkdir()
        shutil.copyfile(rules, self.dir / "เครื่องมือ" / rules.name)
        self.rules, self.ports = rules, ports
        self.inputs = [f.relative_to(self.dir).as_posix() for f in sorted((self.dir / "in").rglob("*")) if f.is_file()]
        (self.dir / "_form_job.json").write_text(json.dumps({
            "box_id": "b_test", "box_label": label, "ports_out": ports, "inputs": self.inputs, "ways": {},
            "agents_md_sha256": "-", "attempt": attempt, "capabilities": CAPS}, ensure_ascii=False), encoding="utf-8")
        self.printed = ""

    def run(self, stage: str, ans: dict | None = None, schema: dict | None = None) -> dict:
        if ans is not None:
            if schema is not None:
                bad = schema_errors(ans, schema)
                assert not bad, bad
            (self.dir / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
        out = self.dir / ("_form_before.json" if stage == "before" else "_form_result.json")
        out.unlink(missing_ok=True)
        p = subprocess.run([sys.executable, "-X", "utf8", f"เครื่องมือ/{self.rules.name}", stage, str(self.dir)],
                           cwd=self.dir, capture_output=True, timeout=150)
        self.printed = (p.stdout + p.stderr).decode("utf-8", "replace")
        assert p.returncode == 0, self.printed[-2000:]
        res = json.loads(out.read_text(encoding="utf-8"))
        if stage == "before" and isinstance(res.get("attach"), list):  # worker: ทุกไฟล์ที่ขอแนบต้องเป็นไฟล์ขาเข้า
            assert all(a in self.inputs for a in res["attach"]), res["attach"]
        return res

    def deliver(self, res: dict) -> tuple[str, dict[str, bytes], dict]:
        """ผลลง out/<พอร์ต>/ แบบ worker._form_write แล้วเก็บเป็นชิ้นแบบ worker._collect
        → (พอร์ต, {ชื่อไฟล์ในชิ้น: bytes}, data ของชิ้น)"""
        port = res["port"]
        assert port in self.ports, port
        d = self.dir / "out" / port
        tops = set()
        for item in res["files"]:
            parts = item["name"].split("/")
            tops.add(parts[0])
            [kind] = [k for k in ("json", "text", "from") if k in item]
            target = d.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            assert not target.exists(), item["name"]
            if kind == "json":
                target.write_text(json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            elif kind == "text":
                target.write_text(item["text"], encoding="utf-8")  # แบบ worker: Windows ได้ \r\n
            else:
                assert item["from"] in self.inputs, item["from"]
                shutil.copyfile(self.dir / item["from"], target)
        [top] = tops
        made = {f.relative_to(d / top).as_posix(): f.read_bytes() for f in sorted((d / top).rglob("*")) if f.is_file()}
        return port, made, {"folder": top}

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def step(mode: str, files: dict[str, bytes], ans: dict | None, data: dict | None = None, attempt: int = 1,
         web: list[str] | None = None) -> tuple[dict, dict, Job]:
    """(ผล before, ผล after หรือ {} ถ้า before จบงานเอง, งาน) ของขั้นหนึ่ง"""
    j = Job(RULES, LABELS[mode], IN_PORT[mode], PORTS[mode], files, attempt, data, web)
    before = j.run("before")
    if "result" in before or "error" in before:
        return before, {}, j
    return before, j.run("after", ans, SCHEMA[mode]), j


def chain(quoted=ALL, blocked=frozenset(), write_ans=None, quote_ans=None, search_attempt=1) -> dict:
    """ก → ข → ค · คืนผลทุกขั้น"""
    serve(set(quoted), set(blocked))
    out = {}
    b1, r1, j1 = step("นักค้น", TICKET, ans_search(), attempt=search_attempt)
    out["ก"] = (b1, r1, j1)
    if r1.get("port") != "ผลค้น":
        return out
    _, piece, data = j1.deliver(r1)
    b2, r2, j2 = step("คนยกคำ", piece, quote_ans or ans_quote(), data)
    out["ข"] = (b2, r2, j2)
    if r2.get("port") != "ยกคำแล้ว":
        return out
    _, piece, data = j2.deliver(r2)
    b3, r3, j3 = step("คนเขียนลำต้น", piece, write_ans or ans_write(), data)
    out["ค"] = (b3, r3, j3)
    return out


def text_of(res: dict, end: str) -> str:
    return next(f["text"] for f in res["files"] if f["name"].endswith(end))


def old_digger() -> tuple[dict, dict]:
    """ผลของนักเจาะเดิมบนหน้าชุดเดียวกัน (คำตอบเต็ม ครั้งที่ 1) → (ผล, ชิ้นงาน)"""
    full = {"port": "ผลเจาะ", "record": copy.deepcopy(FULL)}
    j = Job(OLD_DIGGER, "3.7 นักเจาะ · stocks", "ใบงาน", ["ผลเจาะ", "พักงาน", "ยืนยันไม่ได้"], TICKET)
    res = j.run("after", full)
    _, piece, _ = j.deliver(res)
    j.close()
    return res, piece


def headings(md: str) -> list[str]:
    return [ln for ln in md.splitlines() if ln.startswith("#")]


# บัญชีเว็บดึงไม่ได้ (แผนแก้ลำต้น 1 ฉบับ 2 · 8 ธ.ค. 2569): ทุกเทสต์ใช้ไฟล์บัญชีของตัวเอง ห้ามแตะไฟล์จริงใน ~/.anvil
# (หน้าทดสอบทุกหน้าอยู่บนเว็บเดียวกัน 127.0.0.1: เทสต์ที่ทำให้ 127.0.0.1 เข้าบัญชี จะทำให้เทสต์ต่อไปถูกตัดแหล่งหมด)
BOOKS = Path(tempfile.mkdtemp(prefix="บัญชีเว็บ-"))
os.environ["ANVIL_BLOCKED_SITES"] = str(BOOKS / "ยังไม่ตั้ง.json")
_SRC = RULES.read_text(encoding="utf-8")
BLOCK_SRC = _SRC[_SRC.index("# ---- บัญชีเว็บดึงไม่ได้"):_SRC.index('\nif stage == "before" and MODE == SEARCH:')]


def block_ns(book: Path) -> dict:
    """ส่วนบัญชีเว็บของกติกาตัวจริง (ตัดจากไฟล์ ไม่ลอก) รันแยก · book = ไฟล์บัญชี"""
    os.environ["ANVIL_BLOCKED_SITES"] = str(book)
    ns = {"re": re, "json": json, "Path": Path, "datetime": datetime,
          "host": lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""}
    exec(compile(BLOCK_SRC, "บัญชีเว็บ", "exec"), ns)
    return ns


def book_of(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))["เว็บ"]


class T(unittest.TestCase):
    def setUp(self):
        self.book = BOOKS / f"{self._testMethodName}.json"
        self.book.unlink(missing_ok=True)
        os.environ["ANVIL_BLOCKED_SITES"] = str(self.book)

    def tearDown(self):
        for v in getattr(self, "out", {}).values():
            v[2].close()

    def test_happy_path_same_files_as_old_digger(self):
        self.out = out = chain()
        b1, r1, j1 = out["ก"]
        self.assertEqual(r1.get("port"), "ผลค้น", (r1.get("error"), j1.printed[-800:]))
        reg = json.loads(text_of(r1, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertEqual(sorted(reg["แหล่ง"]), sorted(x["รหัส"] for x in FULL["แหล่ง"]))
        self.assertEqual(reg["subcat"], FULL["subcat"])
        b2, r2, j2 = out["ข"]
        self.assertEqual(r2.get("port"), "ยกคำแล้ว", (r2.get("error"), j2.printed[-800:]))
        self.assertIn("ทาง ก ผ่าน", r2["note"])
        self.assertIn("ทาง ข (ข้อเกิดอะไรขึ้นที่คำยกตรง) ผ่าน", r2["note"])
        self.assertTrue(all("ต้นฉบับ/" in a or "ใบงาน-" in a or "ข่าวต้นทาง-" in a for a in b2["attach"]), b2["attach"])
        self.assertNotIn("_คัดข่าว", " ".join(b2["attach"]))
        cut = json.loads(text_of(r2, f"_ข้อเท็จจริงคัด-{CODE}.json"))
        self.assertEqual(len(cut["ข้อเท็จจริง"]), len(FACTS), cut["ตัดทิ้ง"])
        b3, r3, j3 = out["ค"]
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        self.assertEqual(b3["attach"], [a for a in b3["attach"] if "ใบงาน-" in a or "ข่าวต้นทาง-" in a])
        self.assertIn("T8", b3["prompt"])
        # ---- ชิ้นสุดท้ายเทียบกับนักเจาะเดิม
        old, old_piece = old_digger()
        self.assertEqual(old.get("port"), "ผลเจาะ", old.get("error"))
        _, piece, data = j3.deliver(r3)
        self.assertEqual(sorted(piece), sorted(old_piece))  # ชื่อไฟล์ชุดเดียวกันทุกไฟล์ (ไม่มีไฟล์ระหว่างขั้น)
        new_md, old_md = (p[f"ผลเจาะ-{CODE}.md"].decode("utf-8") for p in (piece, old_piece))
        self.assertEqual(headings(new_md), headings(old_md))
        new_j, old_j = (json.loads(p[f"_ข้อเท็จจริงลำต้น-{CODE}.json"]) for p in (piece, old_piece))
        self.assertEqual(list(new_j), list(old_j))
        self.assertEqual(sorted(new_j["แหล่ง"]), sorted(old_j["แหล่ง"]))
        for k in new_j["แหล่ง"]:
            self.assertEqual(list(new_j["แหล่ง"][k]), list(old_j["แหล่ง"][k]))
            self.assertEqual(new_j["แหล่ง"][k]["ไฟล์ต้นฉบับ"], old_j["แหล่ง"][k]["ไฟล์ต้นฉบับ"])
        self.assertEqual([list(f) for f in new_j["ข้อเท็จจริง"]], [list(f) for f in old_j["ข้อเท็จจริง"]])
        self.assertEqual([(f["รหัส"], f["คำยก"], f["ตรวจคำยก"]) for f in new_j["ข้อเท็จจริง"]],
                         [(f["รหัส"], f["คำยก"], f["ตรวจคำยก"]) for f in old_j["ข้อเท็จจริง"]])
        # ---- แก่นข่าว (ใหม่/แก่นข่าว/) อ่านชิ้นสุดท้ายได้
        jc = Job(CORE, "4.1 นักข่าวบอกแก่นข่าว", "ผลเจาะ", ["ส่งต่อ", "พักงาน"], piece, 1, data)
        try:
            core = jc.run("before")
        finally:
            jc.close()
        self.assertNotIn("error", core, core.get("error"))
        self.assertIn("T1", core["prompt"])
        self.assertIn("ต้นฉบับเต็ม", core["prompt"])

    def test_blocked_page_cut_and_never_shown_to_quote_step(self):
        self.out = out = chain(blocked={"S2"})
        _, r1, j1 = out["ก"]
        self.assertEqual(r1.get("port"), "ผลค้น", (r1.get("error"), j1.printed[-800:]))
        reg = json.loads(text_of(r1, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertNotIn("S2", reg["แหล่ง"])
        self.assertIn("403", reg["ดึงไม่ได้"]["S2"]["เหตุ"])
        self.assertFalse(any(re.search(r"/ต้นฉบับ-2-", f["name"]) for f in r1["files"]))
        b2, r2, j2 = out["ข"]
        self.assertNotIn(f"{BASE}/S2.html", b2["prompt"])
        self.assertNotIn("- S2 ·", b2["prompt"])
        self.assertFalse(any("ต้นฉบับ-2-" in a for a in b2["attach"]), b2["attach"])
        self.assertEqual(r2.get("port"), "ยกคำแล้ว", (r2.get("error"), j2.printed[-800:]))
        cut = json.loads(text_of(r2, f"_ข้อเท็จจริงคัด-{CODE}.json"))
        self.assertEqual([c["รหัสที่ตอบ"] for c in cut["ตัดทิ้ง"]], ["T2"])
        self.assertIn("ไม่ได้แนบ", cut["ตัดทิ้ง"][0]["เหตุ"])
        self.assertEqual([f["รหัส"] for f in cut["ข้อเท็จจริง"]], [f"T{n}" for n in range(1, len(FACTS))])  # เรียงรหัสใหม่

    def test_quote_not_in_page_is_cut_not_retried(self):
        self.out = out = chain(quoted=ALL - {"T6"})
        _, r2, j2 = out["ข"]
        self.assertNotIn("retry", r2)
        self.assertEqual(r2.get("port"), "ยกคำแล้ว", (r2.get("error"), j2.printed[-800:]))
        cut = json.loads(text_of(r2, f"_ข้อเท็จจริงคัด-{CODE}.json"))
        self.assertEqual([c["รหัสที่ตอบ"] for c in cut["ตัดทิ้ง"]], ["T6"])
        self.assertIn("คำยกไม่พบในหน้าที่แนบ", cut["ตัดทิ้ง"][0]["เหตุ"])
        self.assertNotIn(FACTS[5]["คำยก"], [f["คำยก"] for f in cut["ข้อเท็จจริง"]])
        _, r3, j3 = out["ค"]
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        final = json.loads(text_of(r3, f"_ข้อเท็จจริงลำต้น-{CODE}.json"))
        self.assertNotIn("S6", final["แหล่ง"])  # แหล่งที่ไม่มีข้อเท็จจริงเหลือไม่ส่งต่อ (เหมือนนักเจาะเดิม)
        self.assertFalse(any("ต้นฉบับ-6-" in f["name"] for f in r3["files"]))
        self.assertIn("แหล่งที่ไม่มีข้อเท็จจริงเหลือไม่ส่งต่อ S6", text_of(r3, f"ผลเจาะ-{CODE}.md"))

    def test_zero_fetched_retry_first_then_unconfirmed(self):
        every = {x["รหัส"] for x in FULL["แหล่ง"]}
        serve(ALL, every)
        _, r, j = step("นักค้น", TICKET, ans_search(), attempt=1)
        j.close()
        self.assertIs(r.get("retry"), True, r)
        self.assertIn("ดึงหน้าของแหล่งไม่ได้เลยสักหน้า", r["error"])
        self.assertIn(f"{BASE}/S1.html", r["error"])
        self.assertIn("403", r["error"])
        for n in (2, 3):
            _, r, j = step("นักค้น", TICKET, ans_search(), attempt=n)
            j.close()
            self.assertEqual(r.get("port"), "ยืนยันไม่ได้", r)
            sheet = text_of(r, f"ยืนยันไม่ได้-{CODE}.md")
            self.assertIn("# จอด · ยืนยันไม่ได้", sheet)
            self.assertIn("ด่านกลาง:", sheet)
            names = [f["name"] for f in r["files"]]
            self.assertTrue(any(x.endswith(f"ข่าวต้นทาง-{CODE}.md") for x in names), "ส่งไฟล์ขาเข้าต่อไปที่จอดด้วย")
            self.assertFalse(any("_ข้อเท็จจริง" in x for x in names), names)

    def test_quote_step_zero_verified_is_unconfirmed(self):
        self.out = out = chain(quoted=set())
        _, r2, j2 = out["ข"]
        self.assertEqual(r2.get("port"), "ยืนยันไม่ได้", (r2.get("error"), j2.printed[-800:]))
        self.assertIn("ทาง ก จอด", r2["note"])
        names = [f["name"] for f in r2["files"]]
        self.assertFalse(any("_ข้อเท็จจริงคัด-" in x for x in names), names)
        self.assertTrue(any("/ต้นฉบับ/" in x for x in names), "ต้นฉบับที่ดึงมาไปที่จอดด้วย ให้คนดูได้")
        self.assertIn("# จอด · ยืนยันไม่ได้", text_of(r2, f"ยืนยันไม่ได้-{CODE}.md"))
        self.assertNotIn("ค", out)

    def test_quote_step_repairs_records_and_long_limit(self):
        """ทั้งขั้นคนยกคำ: T7 ตกวงเล็บ · T8 ข้ามคำ = ซ่อมแล้วเก็บ จดเดิม/ใหม่ · คำยกตรงยาว 401–800 เก็บ · เกิน 800 ตัด"""
        q = ans_quote()
        fx = q["record"]["ข้อเท็จจริง"]
        fx[6]["คำยก"] = fx[6]["คำยก"].replace("one-time items)", "one-time items", 1)
        fx[7]["คำยก"] = fx[7]["คำยก"].replace("Average domestic and international", "Average international", 1)
        fx[2]["คำยก"] = FILLER[:500].strip()  # ตรงกับหน้า (FILLER อยู่ทุกหน้า)
        fx[3]["คำยก"] = FILLER.strip()[:900].strip()
        self.assertTrue(400 < len(fx[2]["คำยก"]) <= 800 and len(fx[3]["คำยก"]) > 800)
        self.out = out = chain(quote_ans=q)
        _, r2, j2 = out["ข"]
        self.assertEqual(r2.get("port"), "ยกคำแล้ว", (r2.get("error"), j2.printed[-800:]))
        cut = json.loads(text_of(r2, f"_ข้อเท็จจริงคัด-{CODE}.json"))
        self.assertEqual([(c["รหัสที่ตอบ"], c["เหตุ"]) for c in cut["ตัดทิ้ง"]], [("T4", "คำยกยาวเกิน 800 ตัวอักษร")])
        self.assertEqual([m["รหัสที่ตอบ"] for m in cut["ซ่อมคำยก"]], ["T7", "T8"])
        by = {f["รหัส"]: f for f in cut["ข้อเท็จจริง"]}
        for m, orig in zip(cut["ซ่อมคำยก"], (FACTS[6]["คำยก"], FACTS[7]["คำยก"])):
            self.assertNotEqual(m["คำยกเดิม"], m["คำยกใหม่"])
            self.assertEqual(by[m["รหัส"]]["คำยก"], m["คำยกใหม่"])
            self.assertEqual(MEND["flat"](m["คำยกใหม่"]), MEND["flat"](orig).rstrip("."))  # ข้อความจริงจากหน้าเว็บ (ไม่รวมจุดท้าย)
        self.assertIn("โปรแกรมซ่อมคำยก: ", j2.printed)
        _, r3, j3 = out["ค"]
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        self.assertIn("(โปรแกรมซ่อมคำยก 2 ข้อ)", text_of(r3, f"ผลเจาะ-{CODE}.md"))


    def test_main_event_page_lost_recorded_no_retry(self):
        """แผนแก้ลำต้น 4 ถอดการถามใหม่ของ 3ข: แหล่งแรกที่ติดป้าย เกิดอะไรขึ้น ดึงไม่ได้ = ไปต่อ จดไว้ในทะเบียน (ด่านยืนยันเหตุการณ์ตัดสินแทน)"""
        self.assertIn("เกิดอะไรขึ้น", ans_search()["record"]["แหล่ง"][0]["ใช้ตอบหัวข้อ"])
        serve(ALL, {"S1"})
        _, r, j = step("นักค้น", TICKET, ans_search(), attempt=1)
        j.close()
        self.assertNotIn("retry", r)
        self.assertEqual(r.get("port"), "ผลค้น", r.get("error"))
        reg = json.loads(text_of(r, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertEqual((reg["หน้าเรื่องหลัก"]["แหล่ง"], reg["หน้าเรื่องหลัก"]["ดึง"]), ("S1", "ไม่ได้"))
        self.assertIn("หน้าเรื่องหลัก S1 ดึงไม่ได้", r["note"])

    def test_other_page_lost_no_retry_main_recorded(self):
        serve(ALL, {"S3"})
        _, r, j = step("นักค้น", TICKET, ans_search(), attempt=1)
        j.close()
        self.assertEqual(r.get("port"), "ผลค้น", r.get("error"))
        reg = json.loads(text_of(r, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertEqual((reg["หน้าเรื่องหลัก"]["แหล่ง"], reg["หน้าเรื่องหลัก"]["ดึง"]), ("S1", "ได้"))
        self.assertNotIn("หน้าเรื่องหลัก", r["note"])

    def test_writer_unknown_code_dropped_not_retried(self):
        w = ans_write()
        w["record"]["ทำไม"] += " ราคาน้ำมันดิบโลกขึ้นอีก 5% ในสัปดาห์เดียวกัน [T42]"
        w["record"]["ตอบได้เพิ่ม"][0] = w["record"]["ตอบได้เพิ่ม"][0].replace("[T3]", "[T3, T99]")
        self.out = out = chain(write_ans=w)
        _, r3, j3 = out["ค"]
        self.assertNotIn("retry", r3)
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        md = text_of(r3, f"ผลเจาะ-{CODE}.md")
        self.assertNotIn("T42", md)
        self.assertNotIn("T99", md)
        self.assertNotIn("ขึ้นอีก 5%", md)
        self.assertIn("[T3]", md)  # วงเล็บที่มีรหัสดีปน เอาแค่รหัสเสียออก
        self.assertIn("ไม่ได้ลดลง [T3]", md)
        self.assertIn("ตัดข้ออ้างที่พิงรหัสที่ไม่มี", j3.printed)

    def test_outlet_names_cut(self):
        q = ans_quote()
        q["record"]["ข้อเท็จจริง"][2]["ข้อความ"] = "รอยเตอร์รายงานว่า " + q["record"]["ข้อเท็จจริง"][2]["ข้อความ"]
        w = ans_write()
        w["record"]["ทำไม"] = w["record"]["ทำไม"] + "\nบลูมเบิร์กรายงานว่าตลาดคาดสต็อกลดลง [T4]"
        w["record"]["ช่องว่างและข้อขัดกัน"].append("Reuters ไม่ได้ระบุแหล่งข้อมูล")
        self.out = out = chain(quote_ans=q, write_ans=w)
        _, r2, _ = out["ข"]
        cut = json.loads(text_of(r2, f"_ข้อเท็จจริงคัด-{CODE}.json"))
        self.assertEqual([c["รหัสที่ตอบ"] for c in cut["ตัดทิ้ง"]], ["T3"])
        self.assertIn("ชื่อสำนักข่าว", cut["ตัดทิ้ง"][0]["เหตุ"])
        _, r3, j3 = out["ค"]
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        md = text_of(r3, f"ผลเจาะ-{CODE}.md")
        for name in ("รอยเตอร์", "บลูมเบิร์ก", "Reuters"):
            self.assertNotIn(name, md)

    def test_short_section_gets_note_not_retry(self):
        w = ans_write()
        w["record"]["ตัวเลขเทียบ"] = ""
        self.out = out = chain(write_ans=w)
        _, r3, j3 = out["ค"]
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        self.assertIn("นักเขียนลำต้นไม่ได้เขียนส่วนนี้", text_of(r3, f"ผลเจาะ-{CODE}.md"))

    def test_link_not_from_search_tool_cut_not_retried(self):
        """มี _form_web.json (worker ข้อ 224): ลิงก์ที่เครื่องมือไม่ได้ให้ = ตัดแหล่งนั้น ไม่ตีกลับทั้งงาน"""
        serve(ALL)
        web = [x["url"] for x in FULL["แหล่ง"] if x["รหัส"] != "S8"]
        _, r, j = step("นักค้น", TICKET, ans_search(), web=web)
        j.close()
        self.assertEqual(r.get("port"), "ผลค้น", r.get("error"))
        reg = json.loads(text_of(r, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertEqual(len(reg["แหล่ง"]), 7)
        self.assertIn("ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา", reg["ตัดก่อนดึง"][0]["เหตุ"])

    def test_news_itself_and_duplicate_sources_cut(self):
        serve(ALL)
        a = ans_search()
        news = json.loads(TICKET[f"ข้อมูลดิบ/_คัดข่าว-{CODE}.json"])["ลิงก์ข่าว"]
        a["record"]["แหล่ง"].insert(0, {**a["record"]["แหล่ง"][0], "url": news})
        a["record"]["แหล่ง"].append(dict(a["record"]["แหล่ง"][3]))
        _, r, j = step("นักค้น", TICKET, a)
        j.close()
        self.assertEqual(r.get("port"), "ผลค้น", r.get("error"))
        reg = json.loads(text_of(r, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertEqual(len(reg["แหล่ง"]), 8)
        whys = [c["เหตุ"] for c in reg["ตัดก่อนดึง"]]
        self.assertTrue(any("ข่าวต้นทางเอง" in w for w in whys), whys)
        self.assertTrue(any("ซ้ำ" in w for w in whys), whys)

    def test_missing_news_and_sheet_parks_without_ai(self):
        only = {k: v for k, v in TICKET.items() if Path(k).name.startswith("_คัดข่าว-")}
        for mode in ("นักค้น", "คนยกคำ", "คนเขียนลำต้น"):
            j = Job(RULES, LABELS[mode], IN_PORT[mode], PORTS[mode], only)
            try:
                b = j.run("before")
            finally:
                j.close()
            self.assertEqual(b.get("result", {}).get("port"), "พักงาน", (mode, b))

    # ---- คำตอบสั้นที่โปรแกรมประกอบ (แผนแก้ลำต้น 2) ---------------------------------------------------------------
    def test_writer_short_answer_built_from_checked_pairs(self):
        w = ans_write()
        w["record"]["ตัวเลขคู่เทียบ"] = [
            pair("สต็อกน้ำมันดิบเชิงพาณิชย์สหรัฐฯ", "ล้านบาร์เรล", ("T3", "418.9", "สัปดาห์ก่อน"), ("T3", "422.2", "สัปดาห์สิ้นสุด 27 พ.ย.")),
            pair("อัตราส่งเข้ากองทุนเบนซิน", "บาทต่อลิตร", ("T1", "10.89", "ฉบับ 203"), ("T2", "10.87", "ฉบับ 205")),
            pair("รหัสที่ไม่มี", "บาท", ("T99", "1", "ก่อน"), ("T3", "422.2", "หลัง"))]
        w["record"]["ตอบได้เพิ่ม"] = ["ข้อนี้ไม่อ้างรหัสข้อเท็จจริงเลย", "OPEC ประชุมครั้งถัดไป 6 มิ.ย. 2027 [T5]"]
        w["record"]["ยังตอบไม่ได้"] = ["ผลต่อราคาหน้าปั๊ม: ยังไม่มีเอกสารราคาขายปลีก"]
        self.out = out = chain(write_ans=w)
        _, r3, j3 = out["ค"]
        self.assertNotIn("retry", r3)
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        md = text_of(r3, f"ผลเจาะ-{CODE}.md")
        short = md.split("## คำตอบสั้น", 1)[1].split("\n## ", 1)[0].strip().splitlines()
        self.assertEqual(short[0], "สต็อกน้ำมันดิบเชิงพาณิชย์สหรัฐฯ: 418.9 → 422.2 ล้านบาร์เรล (สัปดาห์ก่อน → สัปดาห์สิ้นสุด 27 พ.ย.) "
                                   "เพิ่มขึ้น 3.3 ล้านบาร์เรล หรือ 0.79% (โปรแกรมคำนวณ) [T3]")
        self.assertEqual(short[1], "อัตราส่งเข้ากองทุนเบนซิน: 10.89 → 10.87 บาทต่อลิตร (ฉบับ 203 → ฉบับ 205) "
                                   "ลดลง 0.02 บาทต่อลิตร หรือ 0.18% (โปรแกรมคำนวณ) [T1] [T2]")
        self.assertEqual(short[2], "OPEC ประชุมครั้งถัดไป 6 มิ.ย. 2027 [T5]")
        self.assertEqual(short[3], "ยังตอบไม่ได้: ผลต่อราคาหน้าปั๊ม: ยังไม่มีเอกสารราคาขายปลีก")
        self.assertEqual(len(short), 4)
        self.assertIn("ตัดคู่ตัวเลขที่ 3 (รหัสที่ไม่มีในรายการ)", j3.printed)
        self.assertIn("ไม่อ้างรหัสข้อเท็จจริง", j3.printed)
        self.assertIn("ตัวเลขคู่ผ่าน 2 จาก 3", r3["note"])

    def test_writer_short_answer_units_and_formats(self):
        src = RULES.read_text(encoding="utf-8")
        part = src[src.index("# ---- คำตอบสั้นที่โปรแกรมประกอบ"):src.index("\nif MODE == WRITE:")]
        ns = {"re": re, "s": lambda x: " ".join(str(x or "").split()),
              "IDREF": re.compile(r"(?<![A-Za-z0-9])([TS]\d+)(?!\d)")}
        exec(compile(part, "คำตอบสั้น", "exec"), ns)
        facts = {"T1": {"ข้อความ": "เงินเฟ้อ พ.ย. 3.13% ต.ค. 3.41%", "คำยก": ""},
                 "T2": {"ข้อความ": "ราคาขายออก 58,850.00 บาท", "คำยก": ""}, "T3": {"ข้อความ": "ราคาขายออก 59,000 บาท", "คำยก": ""}}
        notes = []
        text, note = ns["short_answer"]({"ตัวเลขคู่เทียบ": [
            pair("เงินเฟ้อทั่วไป", "%", ("T1", "3.41%", "ต.ค."), ("T1", "3.13%", "พ.ย.")),
            pair("ราคาทองแท่งขายออก", "บาทต่อบาททองคำ", ("T3", "59,000", "3 ธ.ค."), ("T2", "58,850", "4 ธ.ค.")),
            pair("เท่าเดิม", "บาท", ("T2", "58850", "เช้า"), ("T2", "58,850.00", "บ่าย"))]}, facts, notes)
        lines = text.splitlines()
        self.assertEqual(lines[0], "เงินเฟ้อทั่วไป: 3.41 → 3.13 % (ต.ค. → พ.ย.) ลดลง 0.28 จุด (โปรแกรมคำนวณ) [T1]")
        self.assertEqual(lines[1], "ราคาทองแท่งขายออก: 59,000 → 58,850 บาทต่อบาททองคำ (3 ธ.ค. → 4 ธ.ค.) "
                                   "ลดลง 150 บาทต่อบาททองคำ หรือ 0.25% (โปรแกรมคำนวณ) [T3] [T2]")
        self.assertIn("เท่าเดิม", lines[2])
        self.assertEqual((note, notes), ("ตัวเลขคู่ผ่าน 3 จาก 3", []))
        text, note = ns["short_answer"]({"ตัวเลขคู่เทียบ": [pair("สองตัวเลข", "บาท", ("T2", "1 ถึง 2", "ก"), ("T2", "58,850", "ข")),
                                                          pair("ค่าที่ไม่มีจริง", "บาท", ("T3", "999", "ก"), ("T3", "59,000", "ข"))],
                                         "ยังตอบไม่ได้": []}, facts, notes)
        self.assertEqual((text, note), ("", "ตัวเลขคู่ผ่าน 0 จาก 2"))
        self.assertIn("ค่าไม่ใช่ตัวเลขเดียว", notes[0])
        self.assertIn("ค่า 999 ไม่อยู่ในข้อความของ T3", notes[1])

    def test_writer_nothing_answered_gets_note(self):
        w = ans_write()
        w["record"]["ตอบได้เพิ่ม"] = []
        self.out = out = chain(write_ans=w)
        _, r3, j3 = out["ค"]
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        md = text_of(r3, f"ผลเจาะ-{CODE}.md")
        self.assertIn("นักเขียนลำต้นไม่ได้เขียนส่วนนี้", md.split("## คำตอบสั้น", 1)[1].split("\n## ", 1)[0])

    # ---- บัญชีเว็บดึงไม่ได้ ---------------------------------------------------------------------------------------
    def test_block_rules_enter_and_leave(self):
        ns = block_ns(self.book)
        now = datetime.datetime(2026, 12, 9, 10, tzinfo=ns["ICT"])
        mark = ns["block_mark"]
        e = {}
        self.assertTrue(mark(e, "ดึงไม่ได้ (http=403)", "u", now), "ปฏิเสธตรง 1 ครั้ง เข้าบัญชีทันที")
        e = {}
        self.assertFalse(mark(e, "ดึงไม่เสร็จใน 80 วินาที", "u", now), "ล้มชั่วคราวครั้งแรกยังไม่เข้า")
        self.assertTrue(mark(e, "หน้านี้ไม่มีข้อความ (อาจต้องรัน JavaScript หรือต้องล็อกอิน)", "u", now), "ชั่วคราวติดกัน 2 งาน เข้า")
        e = {}
        mark(e, "ดึงไม่ได้ (http=404)", "u", now)
        mark(e, None, "u", now)
        self.assertFalse(mark(e, "ดึงไม่ได้ (http=404)", "u", now), "ได้คั่นกลาง นับติดกันใหม่")
        e = {"เข้าได้ล่าสุด": (now - datetime.timedelta(days=2)).isoformat()}
        self.assertFalse(mark(e, "ดึงไม่ได้ (http=403)", "u", now), "เพิ่งเข้าได้ใน 7 วัน: ปฏิเสธครั้งเดียวยังไม่เข้า (ได้บ้างไม่ได้บ้าง)")
        self.assertFalse(mark(e, "ดึงไม่ได้ (http=403)", "u", now))
        self.assertTrue(mark(e, "ดึงไม่ได้ (http=403)", "u", now), "ล้มติดกัน 3 งาน เข้าแม้เคยเข้าได้")
        listed = ns["block_listed"]
        book = {"a.com": {"เข้าบัญชี": (now - datetime.timedelta(days=6)).isoformat()},
                "b.com": {"เข้าบัญชี": (now - datetime.timedelta(days=8)).isoformat()}, "c.com": {"เข้าบัญชี": None}}
        self.assertEqual(sorted(listed(book, now)), ["a.com"], "ครบ 7 วัน ออกให้ลองใหม่")
        e = {"เข้าบัญชี": (now - datetime.timedelta(days=8)).isoformat(), "ล้มติดกัน": 3}
        mark(e, None, "u", now)
        self.assertIsNone(e["เข้าบัญชี"], "ลองใหม่แล้วเข้าได้ = ออก")
        e = {"เข้าบัญชี": (now - datetime.timedelta(days=8)).isoformat(), "ล้มติดกัน": 1}
        self.assertTrue(mark(e, "ดึงไม่เสร็จใน 80 วินาที", "u", now), "ลองใหม่แล้วยังล้ม = เข้าบัญชีใหม่")
        self.assertEqual(e["เข้าบัญชี"], now.isoformat(timespec="seconds"))
        self.assertEqual(ns["site_of"]("https://WWW.SEC.gov:443/x"), "sec.gov")
        seeded = ns["block_read"]()
        self.assertEqual(sorted(k for k in seeded if seeded[k].get("ที่มา")), sorted(ns["SEED"]), "ไม่มีไฟล์ = บัญชีตั้งต้น")

    def test_block_file_many_jobs_at_once(self):
        """24 งานเขียนบัญชีพร้อมกัน (เท่าช่องเครื่องรับงานตอนวัด): ไฟล์ไม่พัง ไม่มีผลหาย"""
        code = ("import json, sys, datetime\n"
                "ns = {'re': __import__('re'), 'json': json, 'Path': __import__('pathlib').Path, 'datetime': datetime,\n"
                "      'host': lambda u: u.split('/')[2].lower() if u.count('/') >= 2 else ''}\n"
                "exec(open(sys.argv[1], encoding='utf-8').read(), ns)\n"
                "n = int(sys.argv[2])\n"
                "ns['block_write']({f'site{n}.com': ('ดึงไม่ได้ (http=403)', 'u'), 'shared.com': (None, 'u')},"
                " datetime.datetime.now(ns['ICT']))\n")
        part = BOOKS / "ส่วนบัญชี.py"
        part.write_text(BLOCK_SRC, encoding="utf-8")
        env = {**os.environ, "ANVIL_BLOCKED_SITES": str(self.book)}
        ps = [subprocess.Popen([sys.executable, "-X", "utf8", "-c", code, str(part), str(n)], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for n in range(24)]
        outs = [p.communicate(timeout=120)[0].decode("utf-8", "replace") for p in ps]
        self.assertTrue(all(p.returncode == 0 for p in ps), [o[-500:] for o in outs if o])
        book = book_of(self.book)
        self.assertEqual(sorted(k for k in book if k.startswith("site")), sorted(f"site{n}.com" for n in range(24)))
        self.assertEqual(book["shared.com"]["ได้รวม"], 24)
        self.assertTrue(all(book[f"site{n}.com"]["เข้าบัญชี"] for n in range(24)))
        self.assertFalse(list(BOOKS.glob("*.lock")) + list(BOOKS.glob("*.tmp")), "ไม่เหลือล็อกหรือไฟล์ชั่วคราว")

    def test_block_learned_then_told_and_cut_before_fetch(self):
        every = {x["รหัส"] for x in FULL["แหล่ง"]}
        serve(ALL, every)  # ทุกหน้าบน 127.0.0.1 ตอบ 403
        _, r, j = step("นักค้น", TICKET, ans_search(), attempt=1)
        j.close()
        self.assertIs(r.get("retry"), True, r)
        entry = book_of(self.book)["127.0.0.1"]
        self.assertTrue(entry["เข้าบัญชี"], entry)
        self.assertEqual(entry["ล้มรวม"], 1, "หลายหน้าของเว็บเดียวในงานเดียว = 1 ผล")
        serve(ALL)  # หน้าเปิดได้แล้ว แต่เว็บอยู่ในบัญชี: งานต่อไปไม่เข้าซ้ำ
        b, r, j = step("นักค้น", TICKET, ans_search(), attempt=1)
        j.close()
        self.assertIn("เว็บที่ตัวดึงหน้าของเครื่องนี้เข้าไม่ได้", b.get("prompt", ""))
        self.assertIn("127.0.0.1", b["prompt"])
        self.assertIn("sec.gov", b["prompt"], "บัญชีตั้งต้นแนบด้วย")
        self.assertIs(r.get("retry"), True, r)
        self.assertIn("อยู่ในบัญชีเว็บดึงไม่ได้", r["error"])
        self.assertEqual(book_of(self.book)["127.0.0.1"]["ล้มรวม"], 1, "ไม่ได้เข้าไปดึงซ้ำ จึงไม่มีผลใหม่")

    def test_block_seed_site_cut_others_fetched_and_logged(self):
        serve(ALL, {"S2"})
        ans = ans_search()
        ans["record"]["แหล่ง"][0]["url"] = "https://www.sec.gov/newsroom/press-releases/2026-1"
        _, r, j = step("นักค้น", TICKET, ans)
        j.close()
        self.assertEqual(r.get("port"), "ผลค้น", (r.get("error"), j.printed[-800:]))
        reg = json.loads(text_of(r, f"_แหล่งลำต้น-{CODE}.json"))
        self.assertEqual(reg["บัญชีเว็บ"]["ตัดเพราะอยู่ในบัญชี"], ["sec.gov"])
        self.assertTrue(any("อยู่ในบัญชีเว็บดึงไม่ได้" in x["เหตุ"] for x in reg["ตัดก่อนดึง"]))
        self.assertEqual(reg["บัญชีเว็บ"]["จดผล"], {"127.0.0.1": "ได้"}, "S2 ล้มแต่หน้าอื่นของเว็บเดียวกันได้ = ได้")
        self.assertEqual(reg["บัญชีเว็บ"]["เข้าบัญชีใหม่"], [])
        self.assertIn("อยู่ในบัญชีเว็บดึงไม่ได้ 1", r["note"])
        self.assertIsNone(book_of(self.book)["127.0.0.1"]["เข้าบัญชี"])

    def test_block_expired_site_is_tried_again(self):
        old = (datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))) - datetime.timedelta(days=8)).isoformat()
        self.book.write_text(json.dumps({"รุ่น": 1, "เว็บ": {"127.0.0.1": {"เข้าบัญชี": old, "ล้มติดกัน": 3, "ล้มรวม": 3}}}),
                             encoding="utf-8")
        serve(ALL)
        b, r, j = step("นักค้น", TICKET, ans_search())
        j.close()
        self.assertNotIn("127.0.0.1", b.get("prompt", ""))
        self.assertEqual(r.get("port"), "ผลค้น", (r.get("error"), j.printed[-800:]))
        e = book_of(self.book)["127.0.0.1"]
        self.assertIsNone(e["เข้าบัญชี"])
        self.assertEqual((e["ได้รวม"], e["ล้มติดกัน"]), (1, 0))


# ซ่อมคำยก (แผนแก้ลำต้น 3 ส่วน 3ก · 8 ธ.ค. 2569): ส่วนซ่อมของกติกาตัวจริง (ตัดจากไฟล์ ไม่ลอก) รันแยก
def ans_gate(said: str, ids=(), lack: str = "") -> dict:
    return {"port": "ไปเขียน", "record": {"คำตอบ": said, "รหัสข้อ": list(ids), "ขาดอะไร": lack}}


NEW_QUOTE = "The ministry confirmed that the retail price of gasohol E10 rises by 0.75 baht per litre from this morning"
NEW_PAGE = f"<html><body><main><p>{FILLER}</p><p>{NEW_QUOTE}</p></main></body></html>"


def ans_search_more(*urls) -> dict:
    return {"port": "ผลค้น", "record": {
        "subcat": FULL["subcat"],
        "สมุดคิด": [{"ขั้น": "เกิดอะไรขึ้น", "รู้แล้ว": "ยังไม่มีประกาศ", "จะถามต่อ": "มีประกาศของกระทรวงไหม", "เพราะ": "ด่านบอกว่าขาด",
                     "ไปดู": "เว็บกระทรวง", "เจอ": "ประกาศราคา"}],
        "แหล่ง": [{"รหัส": f"S{n}", "url": u, "ผู้ออกเอกสาร": "กระทรวงทดสอบ", "ชื่อเอกสาร": f"ประกาศราคา {n}", "วันที่เผยแพร่": "4 ธันวาคม 2569",
                   "ชนิดแหล่ง": "ปฐมภูมิ", "ใช้ตอบหัวข้อ": ["เกิดอะไรขึ้น"]} for n, u in enumerate(urls, 1)]}}


class Gate(unittest.TestCase):
    """แผนแก้ลำต้น 4: ด่านยืนยันเหตุการณ์ (3.22) และรอบค้นเพิ่ม · คนยกคำ → ด่าน → (ค้นเพิ่ม: นักค้น → คนยกคำ → ด่าน) → คนเขียน"""

    def setUp(self):
        self.book = BOOKS / f"{self._testMethodName}.json"
        self.book.unlink(missing_ok=True)
        os.environ["ANVIL_BLOCKED_SITES"] = str(self.book)
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def go(self, mode, files, ans, data, **kw):
        b, r, j = step(mode, files, ans, data, **kw)
        self.jobs.append(j)
        return b, r, j

    def quoted(self):
        """ชิ้นที่คนยกคำส่งออก (ขาเข้าของด่าน) รอบแรก"""
        serve(ALL)
        _, r1, j1 = self.go("นักค้น", TICKET, ans_search(), None)
        _, piece, data = j1.deliver(r1)
        _, r2, j2 = self.go("คนยกคำ", piece, ans_quote(), data)
        self.assertEqual(r2.get("port"), "ยกคำแล้ว", r2.get("error"))
        return j2.deliver(r2)[1:]

    def writer(self, piece, data):
        _, r3, j3 = self.go("คนเขียนลำต้น", piece, ans_write(), data)
        self.assertEqual(r3.get("port"), "ผลเจาะ", (r3.get("error"), j3.printed[-800:]))
        names = [f["name"] for f in r3["files"]]
        self.assertFalse(any(x.endswith((f"_ด่านเหตุการณ์-{CODE}.json", f"_ค้นเพิ่ม-{CODE}.json", f"_แหล่งลำต้น-{CODE}.json",
                                         f"_ข้อเท็จจริงคัด-{CODE}.json")) for x in names), names)
        return r3

    def to_more(self):
        """ด่านตอบ ไม่มี ครั้งแรก → ชิ้นที่ส่งไปค้นเพิ่ม"""
        piece, data = self.quoted()
        b, r, j = self.go("ด่านยืนยันเหตุการณ์", piece, ans_gate("ไม่มี", lack="ยังไม่มีประกาศราคาของกระทรวง"), data)
        self.assertIn("มติปรับราคาและวันที่มีผล", b["prompt"])  # ข้อ 1 ของ สิ่งที่ต้องยืนยันจากต้นทาง
        self.assertIn("หัวข่าว: น้ำมันขึ้น", b["prompt"])
        self.assertIn("T8", b["prompt"])
        self.assertTrue(all("ข่าวต้นทาง-" in a for a in b["attach"]) and b["attach"], b["attach"])
        self.assertEqual(r.get("port"), "ค้นเพิ่ม", (r.get("error"), j.printed[-800:]))
        order = json.loads(text_of(r, f"_ค้นเพิ่ม-{CODE}.json"))
        self.assertEqual(order["ด่านบอกว่ายังขาด"], "ยังไม่มีประกาศราคาของกระทรวง")
        self.assertEqual(len(order["หน้าที่มีแล้ว"]), len(FULL["แหล่ง"]))
        gate = json.loads(text_of(r, f"_ด่านเหตุการณ์-{CODE}.json"))
        self.assertEqual((gate["ผล"], gate["ส่งไปค้นเพิ่ม"]), ("ยังไม่มีข้อยืนยัน", True))
        return j.deliver(r)[1:]

    def test_confirmed_goes_to_writer(self):
        piece, data = self.quoted()
        _, r, j = self.go("ด่านยืนยันเหตุการณ์", piece, ans_gate("มี", ["T1", "T1", "T99"]), data)
        self.assertEqual(r.get("port"), "ไปเขียน", (r.get("error"), j.printed[-800:]))
        gate = json.loads(text_of(r, f"_ด่านเหตุการณ์-{CODE}.json"))
        self.assertEqual((gate["ผล"], gate["ข้อที่ยืนยัน"], gate["ส่งไปค้นเพิ่ม"]), ("ยืนยันแล้ว", ["T1"], False))
        self.assertFalse(any(f["name"].endswith(f"_ค้นเพิ่ม-{CODE}.json") for f in r["files"]))
        piece, data = j.deliver(r)[1:]
        r3 = self.writer(piece, data)
        self.assertIn("ด่านยืนยันเหตุการณ์: ยืนยันแล้ว (T1)", text_of(r3, f"ผลเจาะ-{CODE}.md"))

    def test_have_without_real_id_is_asked_again(self):
        piece, data = self.quoted()
        for ids in ([], ["T99"]):
            _, r, _ = self.go("ด่านยืนยันเหตุการณ์", piece, ans_gate("มี", ids), data)
            self.assertIs(r.get("retry"), True, r)
            self.assertIn("ไม่ได้ชี้รหัสข้อที่มีจริง", r["error"])

    def test_more_round_keeps_old_and_adds_new_then_writer(self):
        piece, data = self.to_more()
        serve(ALL)
        PAGES["N1.html"] = NEW_PAGE
        # นักค้นรอบค้นเพิ่ม: ใส่หน้าเดิมซ้ำ 1 (ตัด) + หน้าใหม่ 1 + เกินเพดาน
        b1, r1, j1 = self.go("นักค้น", piece, ans_search_more(f"{BASE}/S2.html", f"{BASE}/N1.html", f"{BASE}/N2.html", f"{BASE}/N3.html",
                                                              f"{BASE}/N4.html"), data)
        self.assertIn("รอบค้นเพิ่ม", b1["prompt"])
        self.assertIn("ยังไม่มีประกาศราคาของกระทรวง", b1["prompt"])
        self.assertIn(f"{BASE}/S2.html", b1["prompt"])
        self.assertFalse(any("ต้นฉบับ/" in a or "_แหล่งลำต้น" in a or "_ข้อเท็จจริงคัด" in a for a in b1["attach"]), b1["attach"])
        self.assertEqual(r1.get("port"), "ผลค้น", (r1.get("error"), j1.printed[-800:]))
        self.assertIn("รอบค้นเพิ่ม", r1["note"])
        reg = json.loads(text_of(r1, f"_แหล่งลำต้น-{CODE}.json"))
        old_ids = [x["รหัส"] for x in FULL["แหล่ง"]]
        self.assertEqual(list(reg["แหล่ง"])[:len(old_ids)], old_ids)  # ของเดิมอยู่ครบ (โปรแกรมเก็บเอง)
        new = [k for k, x in reg["แหล่ง"].items() if x.get("รอบ") == 2]
        self.assertEqual(new, ["S9"])  # เลขต่อจากของเดิม · N2 N3 ไม่มีหน้า (404) · N4 เกินเพดาน 3 แหล่ง
        self.assertEqual(reg["แหล่ง"]["S9"]["url"], f"{BASE}/N1.html")
        self.assertEqual(sorted(k for k, x in reg["ดึงไม่ได้"].items() if x.get("รอบ") == 2), ["S10", "S11"])
        whys = [c["เหตุ"] for c in reg["ตัดก่อนดึง"] if c.get("รอบ") == 2]
        self.assertTrue(any("มีแล้วจากรอบแรก" in w for w in whys) and any("เกิน 3 แหล่ง" in w for w in whys), whys)
        self.assertEqual(reg["ค้นเพิ่ม"]["แหล่งใหม่"], ["S9"])
        self.assertEqual(sum(1 for f in r1["files"] if f["name"].endswith(f"_แหล่งลำต้น-{CODE}.json")), 1)
        piece, data = j1.deliver(r1)[1:]
        self.assertTrue(any(n.startswith("ต้นฉบับ/ต้นฉบับ-1-") for n in piece) and any(n.startswith("ต้นฉบับ/ต้นฉบับ-9-") for n in piece))
        # คนยกคำรอบค้นเพิ่ม: อ่านเฉพาะแหล่งใหม่ · ข้อเดิมคงรหัส ข้อใหม่ต่อเลข · อ้างแหล่งเดิม = ตัด
        q = {"port": "ยกคำแล้ว", "record": {"ข้อเท็จจริง": [
            {"รหัส": "T1", "หัวข้อ": "เกิดอะไรขึ้น", "ข้อความ": "กระทรวงยืนยันว่าแก๊สโซฮอล์ E10 ขึ้นราคา 0.75 บาทต่อลิตร ตั้งแต่เช้าวันนี้",
             "แหล่ง": "S9", "คำยก": NEW_QUOTE, "ชนิด": "ข้อเท็จจริง"},
            {**copy.deepcopy(FACTS[0]), "รหัส": "T2"}]}}
        b2, r2, j2 = self.go("คนยกคำ", piece, q, data)
        self.assertTrue(any("ต้นฉบับ-9-" in a for a in b2["attach"]), b2["attach"])
        self.assertFalse(any("ต้นฉบับ-1-" in a for a in b2["attach"]), b2["attach"])
        self.assertIn("## รอบค้นเพิ่ม", b2["prompt"])
        self.assertEqual(r2.get("port"), "ยกคำแล้ว", (r2.get("error"), j2.printed[-800:]))
        cut = json.loads(text_of(r2, f"_ข้อเท็จจริงคัด-{CODE}.json"))
        n_old = len(FACTS)
        self.assertEqual([f["รหัส"] for f in cut["ข้อเท็จจริง"]], [f"T{n}" for n in range(1, n_old + 2)])
        self.assertEqual([f["คำยก"] for f in cut["ข้อเท็จจริง"][:n_old]], [f["คำยก"] for f in FACTS])
        self.assertEqual(cut["ข้อเท็จจริง"][-1]["แหล่ง"], "S9")
        self.assertEqual(cut["ค้นเพิ่ม"]["ข้อใหม่"], [f"T{n_old + 1}"])
        self.assertEqual([(c["รหัสที่ตอบ"], c.get("รอบ")) for c in cut["ตัดทิ้ง"]], [("T2", 2)])
        self.assertIn("ไม่ได้แนบ", cut["ตัดทิ้ง"][0]["เหตุ"])
        self.assertEqual(sum(1 for f in r2["files"] if f["name"].endswith(f"_ข้อเท็จจริงคัด-{CODE}.json")), 1)
        piece, data = j2.deliver(r2)[1:]
        # ด่านครั้งที่สอง: ยืนยันด้วยข้อใหม่ → ไปเขียน (จดครั้งก่อนไว้)
        b3, r3, j3 = self.go("ด่านยืนยันเหตุการณ์", piece, ans_gate("มี", [f"T{n_old + 1}"]), data)
        self.assertIn("ค้นเพิ่มมาแล้ว 1 รอบ", b3["prompt"])
        self.assertEqual(r3.get("port"), "ไปเขียน", (r3.get("error"), j3.printed[-800:]))
        gate = json.loads(text_of(r3, f"_ด่านเหตุการณ์-{CODE}.json"))
        self.assertEqual((gate["ผล"], gate["ค้นเพิ่มมาแล้ว"], gate["ตรวจครั้งก่อน"]["ผล"]), ("ยืนยันแล้ว", True, "ยังไม่มีข้อยืนยัน"))
        self.assertEqual(sum(1 for f in r3["files"] if f["name"].endswith(f"_ด่านเหตุการณ์-{CODE}.json")), 1)
        piece, data = j3.deliver(r3)[1:]
        r4 = self.writer(piece, data)
        md = text_of(r4, f"ผลเจาะ-{CODE}.md")
        self.assertIn("ค้นเพิ่ม 1 รอบ ได้แหล่งใหม่ 1 แหล่ง (S9)", md)
        self.assertIn(f"ด่านยืนยันเหตุการณ์: ยืนยันแล้ว (T{n_old + 1})", md)
        final = json.loads(text_of(r4, f"_ข้อเท็จจริงลำต้น-{CODE}.json"))
        self.assertIn("S9", final["แหล่ง"])
        self.assertTrue(any("/ต้นฉบับ/ต้นฉบับ-9-" in f["name"] for f in r4["files"]), [f["name"] for f in r4["files"]][-6:])

    def test_still_none_after_more_goes_to_writer_once(self):
        piece, data = self.to_more()
        serve(ALL)
        PAGES["N1.html"] = NEW_PAGE
        _, r1, j1 = self.go("นักค้น", piece, ans_search_more(f"{BASE}/N1.html"), data)
        piece, data = j1.deliver(r1)[1:]
        q = {"port": "ยกคำแล้ว", "record": {"ข้อเท็จจริง": [
            {"รหัส": "T1", "หัวข้อ": "ทำไม", "ข้อความ": "กระทรวงระบุว่าราคา E10 ขึ้น 0.75 บาทต่อลิตร ตั้งแต่เช้าวันนี้",
             "แหล่ง": "S9", "คำยก": NEW_QUOTE, "ชนิด": "ข้อเท็จจริง"}]}}
        _, r2, j2 = self.go("คนยกคำ", piece, q, data)
        piece, data = j2.deliver(r2)[1:]
        _, r3, j3 = self.go("ด่านยืนยันเหตุการณ์", piece, ans_gate("ไม่มี", lack="ยังขาดอีก"), data)
        self.assertEqual(r3.get("port"), "ไปเขียน", (r3.get("error"), j3.printed[-800:]))  # ไม่ส่งกลับครั้งที่สอง
        gate = json.loads(text_of(r3, f"_ด่านเหตุการณ์-{CODE}.json"))
        self.assertEqual((gate["ผล"], gate["ส่งไปค้นเพิ่ม"]), ("ยังไม่มีข้อยืนยัน", False))
        self.assertFalse(any(f["name"].endswith(f"_ค้นเพิ่ม-{CODE}.json") and "text" in f for f in r3["files"]))
        piece, data = j3.deliver(r3)[1:]
        r4 = self.writer(piece, data)
        self.assertIn("ยังไม่มีข้อที่ยืนยันเหตุการณ์หลักของข่าว", text_of(r4, f"ผลเจาะ-{CODE}.md"))

    def test_more_round_no_new_page_goes_on_without_ai(self):
        piece, data = self.to_more()
        serve(ALL)  # N1 ไม่มีหน้า (404)
        _, r1, j1 = self.go("นักค้น", piece, ans_search_more(f"{BASE}/N1.html"), data, attempt=1)
        self.assertNotIn("retry", r1)
        self.assertEqual(r1.get("port"), "ผลค้น", (r1.get("error"), j1.printed[-800:]))  # ไม่จอด ไม่ถามซ้ำ ไปต่อด้วยของเดิม
        self.assertIn("ไปต่อด้วยของเดิม", r1["note"])
        piece, data = j1.deliver(r1)[1:]
        b2, r2, _ = self.go("คนยกคำ", piece, None, data)
        self.assertIn("result", b2, b2)  # ไม่เรียก AI
        self.assertEqual(b2["result"]["port"], "ยกคำแล้ว")
        cut = json.loads(text_of(b2["result"], f"_ข้อเท็จจริงคัด-{CODE}.json"))
        self.assertEqual(len(cut["ข้อเท็จจริง"]), len(FACTS))
        self.assertEqual(cut["ค้นเพิ่ม"]["ข้อใหม่"], [])
        j = Job(RULES, LABELS["ด่านยืนยันเหตุการณ์"], "ยกคำแล้ว", PORTS["ด่านยืนยันเหตุการณ์"], {}, 1, None)
        j.close()
        # ชิ้นจากคนยกคำ (before จบเอง) เข้าด่าน: ด่านไม่เรียก AI ไปเขียนพร้อมบันทึก
        jq = Job(RULES, LABELS["คนยกคำ"], "ผลค้น", PORTS["คนยกคำ"], piece, 1, data)
        self.jobs.append(jq)
        piece, data = jq.deliver(b2["result"])[1:]
        b3, _, _ = self.go("ด่านยืนยันเหตุการณ์", piece, None, data)
        self.assertEqual(b3["result"]["port"], "ไปเขียน", b3)
        gate = json.loads(text_of(b3["result"], f"_ด่านเหตุการณ์-{CODE}.json"))
        self.assertEqual(gate["ผล"], "ยังไม่มีข้อยืนยัน")
        self.assertIn("ไม่ได้ข้อเท็จจริงใหม่", gate["เหตุ"])

    def test_no_event_target_skips_ai(self):
        piece, data = self.quoted()
        piece = dict(piece)
        for n in list(piece):
            if n.endswith(f"ใบงาน-{CODE}.md"):
                piece[n] = re.sub(r"(?ms)^## สิ่งที่ต้องยืนยันจากต้นทาง.*?(?=^## )", "", piece[n].decode("utf-8")).encode("utf-8")
                piece[n] = re.sub(r"(?m)^1\. เกิดอะไรขึ้น:.*$", "", piece[n].decode("utf-8")).encode("utf-8")
            if n.endswith(f"ข่าวต้นทาง-{CODE}.md"):
                piece[n] = re.sub(r"(?m)^- หัวข้อข่าว:.*$", "", piece[n].decode("utf-8")).encode("utf-8")
        b, _, _ = self.go("ด่านยืนยันเหตุการณ์", piece, None, data)
        self.assertEqual(b["result"]["port"], "ไปเขียน", b)
        self.assertEqual(json.loads(text_of(b["result"], f"_ด่านเหตุการณ์-{CODE}.json"))["ผล"], "ไม่ได้ถาม")


MEND_SRC = _SRC[_SRC.index("import unicodedata"):_SRC.index("# ชื่อสำนักข่าวที่ห้ามไปถึงนักเขียน")]
MEND = {"re": re}
exec(compile(MEND_SRC, "ซ่อมคำยก", "exec"), MEND)
PAGE = ("สำนักงาน ก.ล.ต. แจ้งให้บริษัท เอ็มวีพี จำกัด (มหาชน) (MVP) เร่งนำส่งงบการเงินไตรมาส 3/2569 ภายในวันที่ 15 ธันวาคม 2569 "
        "หากไม่นำส่งจะถูกขึ้นเครื่องหมาย SP\n\nThe regulator said it will not extend the deadline beyond December 15, "
        "and trading may be suspended.")


class Mend(unittest.TestCase):
    def mend(self, q, texts=(PAGE,)):
        self.assertTrue(MEND["quote_gap"](q, list(texts)), "คำยกของเทสต์ต้องไม่ตรงตั้งแต่แรก")
        return MEND["mend_quote"](q, list(texts))

    def test_missing_bracket_becomes_page_text(self):
        fixed, how = self.mend("บริษัท เอ็มวีพี จำกัด (มหาชน (MVP) เร่งนำส่งงบการเงินไตรมาส 3/2569")
        self.assertEqual(fixed, "บริษัท เอ็มวีพี จำกัด (มหาชน) (MVP) เร่งนำส่งงบการเงินไตรมาส 3/2569")
        self.assertEqual(how, "ต่างแค่เครื่องหมาย")

    def test_skipped_short_words_take_whole_real_span(self):
        fixed, how = self.mend("เร่งนำส่งงบการเงินไตรมาส 3/2569 ภายใน 15 ธันวาคม 2569")
        self.assertEqual(fixed, "เร่งนำส่งงบการเงินไตรมาส 3/2569 ภายในวันที่ 15 ธันวาคม 2569")
        self.assertIn("AI ข้ามคำ", how)
        self.assertFalse(MEND["quote_gap"](fixed, [PAGE]))

    def test_skipped_negation_is_cut(self):
        fixed, how = self.mend("The regulator said it will extend the deadline beyond December 15")
        self.assertEqual(fixed, "")
        self.assertEqual(how, "ส่วนที่ AI ข้ามมีคำปฏิเสธ")

    def test_wrong_number_is_cut(self):
        fixed, how = self.mend("เร่งนำส่งงบการเงินไตรมาส 2/2569 ภายในวันที่ 15 ธันวาคม 2569")
        self.assertEqual(fixed, "")
        self.assertEqual(how, "ตัวเลขในคำยกไม่ตรงกับหน้าเว็บ")

    def test_short_part_without_number_dropped_with_number_cut(self):
        fixed, how = self.mend("ก.ล.ต. … บริษัท เอ็มวีพี จำกัด (มหาชน) (MVP) เร่งนำส่งงบ")
        self.assertEqual(fixed, "บริษัท เอ็มวีพี จำกัด (มหาชน) (MVP) เร่งนำส่งงบ")
        self.assertIn("ทิ้งท่อนสั้น", how)
        fixed, how = self.mend("ไตรมาส 3 … บริษัท เอ็มวีพี จำกัด (มหาชน) (MVP) เร่งนำส่งงบ")
        self.assertEqual((fixed, how), ("", "ท่อนสั้นเกินไปและมีตัวเลข"))

    def test_paraphrase_is_cut(self):
        fixed, how = self.mend("ก.ล.ต. สั่งให้บริษัทส่งงบโดยด่วนไม่อย่างนั้นจะถูกพักการซื้อขาย")
        self.assertEqual(fixed, "")
        self.assertTrue(how.startswith("ตรงกับหน้าเว็บแค่") or how == "ไม่มีในหน้าเว็บ", how)

    def test_parts_from_two_pages_are_cut(self):
        a, b = PAGE.split("\n\n")
        q = "บริษัท เอ็มวีพี จำกัด (มหาชน (MVP) เร่งนำส่งงบ … The regulator said it will not extend the deadline"
        self.assertEqual(self.mend(q, (a, b))[0], "")
        self.assertTrue(self.mend(q, (PAGE,))[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
