"""เทสต์กล่อง 4.1 บก.คัดข่าว แบบไม่เรียก AI: คำตอบปลอม → กติกา (คัดข่าว.rules.py) → ไฟล์ที่ได้ ตรงสัญญาไฟล์ v2 ไหม

ทำโฟลเดอร์งานแบบที่เครื่องรับงานทำจริง (server/anvil/worker.py _prepare / _run_form): in/ข่าว/ryt9-<id>.md + _data-1.json,
_note/ลำดับเทรนด์.md, ports.json, _form_job.json, เครื่องมือ/คัดข่าว.rules.py แล้วรันกติกาด้วย `python -X utf8 ... before|after`
หลัง after เขียนไฟล์ลง out/<พอร์ต>/ แบบเดียวกับ worker (from = คัดลอกตรงทุกไบต์ · text · json · values) แล้วเช็ก:
ไฟล์ขาเข้าตรงทุกไบต์ · _คัดข่าว ตรงสัญญาทุกช่อง · ใบคะแนนมีครบ · ตู้เอกสารอ่านหัวข่าว (title) ได้ด้วย memory.Piece ตัวจริง
คำตอบปลอมผ่าน schema_errors ตัวจริงของ worker ก่อน เหมือนของจริง และป้อนกติกาตรงๆ ด้วย (กติกาต้องปฏิเสธเองได้)

รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/v2/A_คัดข่าว/ทดสอบ/ทดสอบ_คัดข่าว.py"
"""
import copy
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOX = HERE.parent / "เดิม" / "4.1_ก่อนแบ่ง2โต๊ะ"  # 4 ธ.ค.: รุ่นก่อนแบ่ง 2 โต๊ะ ใช้เป็นตัวเทียบ · 2 โต๊ะเทสต์ที่ ทดสอบ_2โต๊ะ.py
RULES = BOX / "คัดข่าว.rules.py"
SCHEMA = json.loads((BOX / "คัดข่าว.schema.json").read_text(encoding="utf-8"))
DATA = HERE / "ข้อมูล"
ANVIL = HERE.parents[3]
sys.path.insert(0, str(ANVIL / "server"))
from anvil.worker import schema_errors  # noqa: E402  ตัวตรวจ schema ตัวเดียวกับเครื่องรับงาน
from anvil.memory import Piece  # noqa: E402  ตัวที่ 🗂 ตู้เอกสารใช้อ่านช่อง title ของชิ้นงาน
from anvil import cabinet_rules  # noqa: E402  ตัวอ่าน Note ของตู้เอกสาร (กติกาต้องอ่านเหมือนกันทุกตัวอักษร)

SRC = RULES.read_text(encoding="utf-8")
PASS = int(re.search(r"^PASS_SCORE = (\d+)", SRC, re.M).group(1))
READER = re.search(r'^TARGET_READER = "([^"]+)"', SRC, re.M).group(1)
CRIT = ["กระทบเงิน", "ขนาดตัวเลข", "ความสด", "ความโดดเด่น", "ความขัดแย้ง", "ความแปลก", "ใกล้ตัว", "ตรงเทรนด์"]
PORTS = ["ผ่าน", "ตกรอบ", "ซ้ำ", "พักงาน"]
SENT_HEAD = "# ข่าวที่ส่งต่อแล้ว v2\n\nกล่อง 4.1 บก.คัดข่าว เขียนเอง ใช้เช็กข่าวซ้ำ ห้ามแก้มือ\n\n"
FULL_CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True,
             "form_result_from": True, "form_web_pages": True, "form_ways": True}
# Note ตั้งต้นที่ติดตั้งจริง (work/เฝ้า1_ตู้เอกสาร/ติดตั้ง.py) · บรรทัดตัวอย่างขึ้นต้นด้วยคำ ไม่ใช่เลข จึงยังไม่มีเรื่อง
NOTE_EMPTY = """# ลำดับเทรนด์

Note นี้ 🗂 ตู้เอกสาร ใน เฝ้า 1 อ่านทุกครั้งก่อนส่งข่าวไป เฝ้า 2

ตัวอย่าง 1 ทอง: ทอง, ทองคำ, gold, XAU
ตัวอย่าง 2 ฟุตบอล: ฟุตบอล, football, พรีเมียร์ลีก
ตัวอย่าง 3 มันไก่

เรื่องที่ใช้จริง (เขียนต่อจากบรรทัดนี้)
"""
NOTE_TOPICS = NOTE_EMPTY + "1 ทอง: ทอง, ทองคำ, gold\n2 น้ำมัน: น้ำมัน, oil, ฮอร์มุซ\n3) ธปท.\n"


def card(code: str) -> Path:
    """ใบข่าวของข่าวทดสอบ (ไฟล์ .md ที่ไม่ขึ้นต้นด้วย _ · ชื่อตามเว็บต้นทาง)"""
    [f] = [f for f in (DATA / code).iterdir() if f.suffix == ".md" and not f.name.startswith("_")]
    return f


def news_id(code: str) -> str:
    """รหัสข่าวตามสัญญาไฟล์ข้อ 1: 10 ตัวแรกของ sha256 ของลิงก์ข่าว"""
    url = json.loads((DATA / code / "_data-1.json").read_text(encoding="utf-8"))["values"]["url"]
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]


def answer(scores: list[int], port: str = "ผ่าน", trends=None, summary="เหตุการณ์ในข่าวนี้สรุปได้ในประโยคเดียวสำหรับเทสต์",
           same: str = "", new: str = "", events=("บริษัทตัวอย่างประกาศผลงานไตรมาสสามวันนี้ กำไร 120 ล้านบาท",)) -> dict:
    return {"record": {"เรื่องโดยย่อ": summary, "เหตุการณ์ในข่าว": list(events),
                       "คะแนน": {c: {"คะแนน": s, "เหตุผล": f"เหตุผลข้อ{c}จากเนื้อข่าว"} for c, s in zip(CRIT, scores)},
                       "เทรนด์ที่ตรง": list(trends or []), "เรื่องเดียวกับ": same, "มีอะไรใหม่": new},
            "port": port}


def sent_line(nid: str, title: str, hours_ago: float = 1, events=None) -> str:
    """บรรทัดใน Note ข่าวที่ส่งต่อแล้ว · events=None = บรรทัดรุ่นแรก (ก่อน 4 ธ.ค. บ่าย) ที่ยังไม่มีรายการเหตุการณ์"""
    from datetime import datetime, timedelta, timezone
    at = datetime.now(timezone(timedelta(hours=7))) - timedelta(hours=hours_ago)
    tail = f" :: เหตุการณ์: {' ; '.join(events)}" if events else ""
    return f"- {at:%Y-%m-%d %H:%M} [{nid}] {title} :: เรื่องย่อของ {title}{tail}\n"


def with_total(total: int) -> list[int]:
    """คะแนน 7 ข้อแรกที่รวมได้ total พอดี (ตรงเทรนด์ 0)"""
    out = []
    for _ in range(7):
        out.append(min(5, total))
        total -= out[-1]
    assert total == 0
    return out + [0]


class Job:
    """โฟลเดอร์งานหนึ่งงานแบบที่ worker ทำ"""

    def __init__(self, code: str, note: str | None = NOTE_EMPTY, caps=FULL_CAPS, extra: dict | None = None,
                 drop: tuple = (), edit_raw=None, sent: str | None = SENT_HEAD, sent_editable: bool = True,
                 result: str | None = None):
        self.code = code
        self.dir = Path(tempfile.mkdtemp(prefix="kad_"))
        port_in = self.dir / "in" / "ข่าว"
        port_in.mkdir(parents=True)
        for f in (DATA / code).iterdir():
            if f.name not in drop:
                shutil.copyfile(f, port_in / f.name)
        if edit_raw:
            p = port_in / card(code).name
            p.write_text(edit_raw(p.read_text(encoding="utf-8")), encoding="utf-8")
        for name, text in (extra or {}).items():
            (port_in / name).write_text(text, encoding="utf-8")
        notes = {}
        if note is not None:
            (self.dir / "_note").mkdir()
            (self.dir / "_note" / "ลำดับเทรนด์.md").write_bytes(note.encode("utf-8"))
            notes = {"notes": {"ลำดับเทรนด์": {"file": "_note/ลำดับเทรนด์.md", "editable": False}}}
        if sent is not None:
            (self.dir / "_note").mkdir(exist_ok=True)
            (self.dir / "_note" / "ข่าวที่ส่งต่อแล้ว v2.md").write_bytes(sent.encode("utf-8"))
            notes.setdefault("notes", {})["ข่าวที่ส่งต่อแล้ว v2"] = {"file": "_note/ข่าวที่ส่งต่อแล้ว v2.md",
                                                                     "editable": sent_editable}
        if result is not None:  # Note "ผลคัดข่าว v2" ตารางผลให้คนอ่าน (ไม่บังคับ · None = ไม่ได้แปะ)
            (self.dir / "_note").mkdir(exist_ok=True)
            (self.dir / "_note" / "ผลคัดข่าว v2.md").write_bytes(result.encode("utf-8"))
            notes.setdefault("notes", {})["ผลคัดข่าว v2"] = {"file": "_note/ผลคัดข่าว v2.md", "editable": True}
        (self.dir / "ports.json").write_text(json.dumps({**notes, "inputs": {"ข่าว": "in/ข่าว"},
                                                         "outputs": {p: f"out/{p}" for p in PORTS}}, ensure_ascii=False),
                                             encoding="utf-8")
        for p in PORTS:
            (self.dir / "out" / p).mkdir(parents=True)
        (self.dir / "เครื่องมือ").mkdir()
        shutil.copyfile(RULES, self.dir / "เครื่องมือ" / RULES.name)
        files = [f for f in sorted(port_in.rglob("*")) if f.is_file()]
        self.inputs = [f.relative_to(self.dir).as_posix() for f in files]
        (self.dir / "_form_job.json").write_text(json.dumps({
            "box_id": "b_test", "box_label": "4.1 บก.คัดข่าว", "ports_out": PORTS, "inputs": self.inputs, "ways": {},
            "agents_md_sha256": "-", "attempt": 1, "capabilities": caps}, ensure_ascii=False), encoding="utf-8")

    def run(self, stage: str, ans: dict | None = None) -> dict:
        if ans is not None:
            (self.dir / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
        out = self.dir / ("_form_before.json" if stage == "before" else "_form_result.json")
        out.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "-X", "utf8", f"เครื่องมือ/{RULES.name}", stage, str(self.dir)],
                           cwd=self.dir, capture_output=True, timeout=60)
        assert r.returncode == 0, (r.stdout + r.stderr).decode("utf-8", "replace")
        return json.loads(out.read_text(encoding="utf-8"))

    def deliver(self, result: dict) -> tuple[Path, dict]:
        """เขียนผลลง out/<พอร์ต>/ แบบ worker._run_form แล้วอ่านกลับแบบ worker._collect (โฟลเดอร์บนสุด = 1 ชิ้นงาน)"""
        d = self.dir / "out" / result["port"]
        names = []
        for item in result["files"]:
            parts = item["name"].split("/")
            assert all(parts) and item["name"] not in names, item["name"]
            target = d.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            kinds = [k for k in ("json", "text", "from") if k in item]
            assert len(kinds) == 1, item
            if kinds == ["json"]:
                target.write_text(json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            elif kinds == ["text"]:
                target.write_text(item["text"], encoding="utf-8")
            else:
                src = (self.dir / item["from"]).resolve()
                assert src in {(self.dir / p).resolve() for p in self.inputs}, item["from"]
                shutil.copyfile(src, target)
            names.append(item["name"])
        nid = news_id(self.code)
        tops = {n.split("/")[0] for n in names}
        assert tops == {nid}, tops  # ชิ้นงานเดียว = โฟลเดอร์ <รหัสข่าว>/ เดียว
        if result.get("values"):
            (d / f"{nid}.values.json").write_text(json.dumps(result["values"], ensure_ascii=False), encoding="utf-8")
        entries = [e for e in d.iterdir() if not e.name.endswith(".values.json")]
        assert [e.name for e in entries] == [nid]
        vals = json.loads((d / f"{nid}.values.json").read_text(encoding="utf-8"))
        return d / nid, {"folder": nid, "values": vals}

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class T(unittest.TestCase):
    def setUp(self):
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def job(self, code="12860210", **kw) -> Job:
        j = Job(code, **kw)
        self.jobs.append(j)
        return j

    def worker_says(self, ans) -> list[str]:
        return schema_errors(ans, SCHEMA)

    def refused(self, res: dict, retry: bool, *words: str):
        self.assertIn("error", res, res)
        self.assertIs(res.get("retry"), retry, res)
        for w in words:
            self.assertIn(w, res["error"])

    # ---------------------------------------------------------------- ขาเข้าและ before
    def test_before_attaches_news_and_tells_reader(self):
        j = self.job(note=NOTE_TOPICS)
        b = j.run("before")
        self.assertEqual(b["attach"], ["in/ข่าว/ryt9-12860210.md"])
        self.assertIn(READER, b["prompt"])
        self.assertIn("Monday November 30, 2026 12:04", b["prompt"])
        self.assertIn("1. ทอง: ทอง, ทองคำ, gold", b["prompt"])
        self.assertIn("3. ธปท.: ธปท.", b["prompt"])

    def test_before_empty_note(self):
        b = self.job().run("before")
        self.assertIn("ยังไม่มีเรื่อง", b["prompt"])

    def test_note_read_like_the_cabinet(self):
        """กติกาอ่าน Note แบบเดียวกับ server/anvil/cabinet_rules.read_note (ตู้เอกสาร) ทุกตัวอักษร"""
        for text in (NOTE_EMPTY, NOTE_TOPICS, "2 b\n1 a: x, y\n1. c：z;w\n  7) d :\n0 e"):
            j = self.job(note=text)
            want = [t["name"] for t in cabinet_rules.read_note(text)[0]]
            b = j.run("before")
            got = re.findall(r"^  \d+\. (.+?): ", b["prompt"], re.M)
            self.assertEqual(got, want, text)

    def test_input_problems_stop_before_ai(self):
        cases = [
            (dict(drop=("ryt9-12860210.md",)), "ต้องมีใบข่าว"),
            (dict(extra={"อีกข่าว.md": "# x"}), "ต้องมีใบข่าว"),
            (dict(edit_raw=lambda t: t[:t.index("## เนื้อข่าว")]), "ไม่มีเนื้อข่าว"),
            (dict(edit_raw=lambda t: t.split("ไม่ย่อ ไม่เรียบเรียงใหม่")[0] + "ไม่ย่อ ไม่เรียบเรียงใหม่\n"), "ไม่มีเนื้อข่าว"),
            (dict(drop=("_data-1.json",), edit_raw=lambda t: t.replace("<https://www.ryt9.com/s/iq/12860210>", "ไม่มี")),
             "หาลิงก์ข่าวไม่เจอ"),
            (dict(extra={"ข่าวต้นทาง-0123456789.md": "# x"}), "ผ่านการคัดมาแล้ว"),
            (dict(extra={"_คัดข่าว-12860210.json": "{}"}), "ผ่านการคัดมาแล้ว"),
            (dict(note=None), "ยังไม่ได้ติด Note"),
            (dict(caps={"form_result_folders": True}), "ANVIL รุ่นก่อน"),
            (dict(sent=None), "ข่าวที่ส่งต่อแล้ว v2"),
            (dict(sent_editable=False), "อ่านและเขียน"),
            (dict(sent=SENT_HEAD + sent_line(news_id("12860210"), "ข่าวเดิมลิงก์เดียวกัน")), "ส่งต่อไปแล้ว"),
        ]
        for kw, word in cases:
            with self.subTest(word=word):
                self.refused(self.job(**kw).run("before"), False, word)

    # ---------------------------------------------------------------- คำตอบดี → ไฟล์ตรงสัญญา
    def sent_note(self, j: Job) -> str:
        return (j.dir / "_note" / "ข่าวที่ส่งต่อแล้ว v2.md").read_text(encoding="utf-8")

    def check_piece(self, j: Job, res: dict, total: int, passed: bool, trends=(), port=None):
        self.assertNotIn("error", res, res)
        self.assertEqual(res["port"], port or ("ผ่าน" if passed else "ตกรอบ"))
        folder, data = j.deliver(res)
        src = j.code
        code = news_id(src)
        # ใบข่าวไปต่อในชื่อกลาง ตรงทุกไบต์ · ไฟล์ขาเข้าอื่นตรงทุกไบต์ชื่อเดิม · ไม่มีไฟล์ชื่อเดิมของใบข่าว
        self.assertEqual((folder / f"ข่าวต้นทาง-{code}.md").read_bytes(), card(src).read_bytes())
        self.assertEqual((folder / "_data-1.json").read_bytes(), (DATA / src / "_data-1.json").read_bytes())
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         sorted([f"ข่าวต้นทาง-{code}.md", "_data-1.json", f"ใบคะแนนข่าว-{code}.md", f"_คัดข่าว-{code}.json"]))
        # _คัดข่าว ตรงสัญญา: ช่องและลำดับ ชนิด ค่า
        raw = (folder / f"_คัดข่าว-{code}.json").read_bytes()
        self.assertLess(len(raw), 64 * 1024)
        doc = json.loads(raw)
        self.assertEqual(list(doc), ["ข่าว", "ลิงก์ข่าว", "เว็บต้นทาง", "ไฟล์เดิม", "ชื่อที่ห้ามเอ่ย", "ผ่าน", "คะแนนรวม",
                                     "เกณฑ์ผ่าน", "ผู้อ่านเป้าหมาย", "คะแนน", "เทรนด์ที่ตรง", "title", "เรื่องเดียวกับ",
                                     "มีอะไรใหม่"])
        self.assertRegex(doc["ข่าว"], r"^[0-9a-f]{10}$")
        self.assertEqual(doc["ข่าว"], code)
        orig_url = json.loads((DATA / src / "_data-1.json").read_text(encoding="utf-8"))["values"]["url"]
        self.assertEqual(doc["ลิงก์ข่าว"], orig_url)
        self.assertEqual(doc["ไฟล์เดิม"], card(src).name)
        self.assertNotIn("www.", doc["เว็บต้นทาง"])
        self.assertIs(doc["ผ่าน"], passed)
        self.assertEqual(doc["คะแนนรวม"], total)
        self.assertEqual(doc["คะแนนรวม"], sum(v["คะแนน"] for v in doc["คะแนน"].values()))
        self.assertEqual(doc["เกณฑ์ผ่าน"], PASS)
        self.assertEqual(doc["ผู้อ่านเป้าหมาย"], READER)
        self.assertEqual(list(doc["คะแนน"]), CRIT)
        for v in doc["คะแนน"].values():
            self.assertEqual(list(v), ["คะแนน", "เหตุผล"])
            self.assertIsInstance(v["คะแนน"], int)
            self.assertNotIn("\n", v["เหตุผล"])
        self.assertEqual(doc["เทรนด์ที่ตรง"], list(trends))
        orig = json.loads((DATA / src / "_data-1.json").read_text(encoding="utf-8"))["values"]
        self.assertEqual(doc["title"], orig["title"])
        # ค่าติดชิ้นงานคือค่าที่ 1.4 ติดมาเดิม และตู้เอกสารอ่านหัวข่าวได้ (memory.Piece ตัวจริง ช่อง values ไม่ต้องเปิดไฟล์)
        self.assertEqual(data["values"], orig)
        self.assertEqual(Piece(None, {"data": data, "items": []}).values.get("title"), orig["title"])
        # ใบคะแนนสำหรับคนอ่าน
        md = (folder / f"ใบคะแนนข่าว-{code}.md").read_text(encoding="utf-8")
        self.assertTrue(md.startswith(f"# ใบคะแนนข่าว — {code}\n"))
        for c in CRIT:
            self.assertRegex(md, rf"(?m)^- {c}: [0-5] — \S")
        self.assertIn(f"รวม {total} คะแนน → {res['port']}", md)
        self.assertIn(f"เกณฑ์ผ่าน {PASS}", md)
        self.assertNotRegex(md.lower(), r"ryt9|อินโฟเควสท์|infoquest")
        return doc, md

    def test_good_clear_pass(self):
        j = self.job("12860210")
        j.run("before")
        ans = answer([4, 1, 4, 5, 1, 2, 5, 0], "ผ่าน")
        self.assertEqual(self.worker_says(ans), [])
        self.check_piece(j, j.run("after", ans), 22, True)

    def test_good_clear_cut_and_ai_opinion_kept(self):
        j = self.job("12860189")
        ans = answer([2, 4, 3, 2, 0, 2, 2, 0], "ผ่าน")  # AI เห็นว่าผ่าน แต่รวม 15 < เกณฑ์
        self.assertEqual(self.worker_says(ans), [])
        res = j.run("after", ans)
        self.assertIn("note", res)
        doc, md = self.check_piece(j, res, 15, 15 >= PASS)
        self.assertIn("บก.คัดข่าวเห็นว่า: ผ่าน (ไม่ตรงกับผลจากคะแนน", md)

    def test_all_real_news_files(self):
        for d in sorted(DATA.iterdir()):
            with self.subTest(news=d.name):
                j = self.job(d.name)
                self.assertIn("attach", j.run("before"))
                self.check_piece(j, j.run("after", answer([3, 3, 3, 3, 1, 1, 3, 0], "ผ่าน")), 17, 17 >= PASS)

    def test_borderline_threshold(self):
        for total, passed in ((PASS, True), (PASS - 1, False), (PASS + 1, True), (0, False), (35, True)):
            with self.subTest(total=total):
                j = self.job("12860144")
                self.check_piece(j, j.run("after", answer(with_total(total), "ตกรอบ")), total, passed)

    def test_trend_names(self):
        j = self.job("12860148", note=NOTE_TOPICS)
        self.check_piece(j, j.run("after", answer([5, 3, 5, 4, 4, 4, 3, 4], "ผ่าน", ["น้ำมัน", "ทอง", "น้ำมัน"])),
                         32, True, trends=["ทอง", "น้ำมัน"])  # ตามลำดับใน Note ไม่ซ้ำ
        for trends, score, word in ((["ราคาน้ำมัน"], 4, "ไม่อยู่ใน Note"), (["น้ำมัน"], 0, "อย่างน้อย 1"),
                                    ([], 3, "เทรนด์ที่ตรง ว่าง")):
            with self.subTest(trends=trends, score=score):
                r = self.job("12860148", note=NOTE_TOPICS).run("after", answer([5, 3, 5, 4, 4, 4, 3, score], "ผ่าน", trends))
                self.refused(r, True, word)
        r = self.job("12860148").run("after", answer([5, 3, 5, 4, 4, 4, 3, 2], "ผ่าน", ["ทอง"]))
        self.refused(r, True, "Note ยังไม่มีเรื่อง")

    # ---------------------------------------------------------------- คำตอบผิด → ตีกลับ ให้ AI ตอบใหม่
    def test_missing_field(self):
        base = answer([3, 3, 3, 3, 1, 1, 3, 0])
        cases = []  # (คำตอบ, คำที่ต้องอยู่ในเหตุผล, schema ของ worker จับได้ก่อนไหม)
        a = copy.deepcopy(base); del a["record"]["คะแนน"]["ความแปลก"]; cases.append((a, "ขาดข้อ ความแปลก", True))
        a = copy.deepcopy(base); del a["record"]["คะแนน"]["ใกล้ตัว"]["เหตุผล"]; cases.append((a, "ใกล้ตัว: เหตุผล", True))
        a = copy.deepcopy(base); a["record"]["คะแนน"]["ความสด"]["เหตุผล"] = " "; cases.append((a, "ความสด: เหตุผล", False))
        a = copy.deepcopy(base); del a["record"]["เทรนด์ที่ตรง"]; cases.append((a, "เทรนด์ที่ตรง ต้องเป็นรายการ", True))
        a = copy.deepcopy(base); a["record"]["เรื่องโดยย่อ"] = ""; cases.append((a, "เรื่องโดยย่อ", False))
        a = copy.deepcopy(base); del a["record"]["เหตุการณ์ในข่าว"]; cases.append((a, "เหตุการณ์ในข่าว ต้องเป็นรายการ", True))
        a = copy.deepcopy(base); a["record"]["คะแนน"]["ความเร็ว"] = {"คะแนน": 5, "เหตุผล": "ไม่มีข้อนี้"}
        cases.append((a, "ข้อที่ไม่รู้จัก", True))
        a = copy.deepcopy(base); del a["record"]; cases.append((a, "record", True))
        for a, word, schema_catches in cases:
            with self.subTest(word=word):
                self.assertEqual(self.worker_says(a) != [], schema_catches)  # worker ตีกลับก่อนถึงกติกา (ถ้าจับได้)
                self.refused(self.job().run("after", a), True, word)  # และกติกาก็ตีกลับเองได้ทุกกรณี

    def test_score_out_of_range(self):
        for bad in (6, -1, 3.5, True, "4", None):
            with self.subTest(bad=bad):
                a = answer([3, 3, 3, 3, 1, 1, 3, 0])
                a["record"]["คะแนน"]["ขนาดตัวเลข"]["คะแนน"] = bad
                self.assertNotEqual(self.worker_says(a), [])
                self.refused(self.job().run("after", a), True, "ขนาดตัวเลข: คะแนนต้องเป็นจำนวนเต็ม 0 ถึง 5")

    def test_bad_port(self):
        for bad in ("พักงาน", "ส่งต่อ", "", None):
            with self.subTest(bad=bad):
                a = answer([5, 5, 5, 5, 5, 5, 5, 0], bad)
                self.assertNotEqual(self.worker_says(a), [])
                self.refused(self.job().run("after", a), True, "port ต้องเป็น")

    def test_no_outlet_name_no_link(self):
        for text, word in (("ข่าวจาก RYT9 รายงานว่าตลาดขึ้น", "ชื่อสำนักข่าว"), ("สำนักข่าวอินโฟเควสท์รายงาน", "ชื่อสำนักข่าว"),
                           ("ดูได้ที่ https://www.bot.or.th/x", "ลิงก์")):
            with self.subTest(text=text):
                a = answer([3, 3, 3, 3, 1, 1, 3, 0])
                a["record"]["คะแนน"]["ความสด"]["เหตุผล"] = text
                self.assertEqual(self.worker_says(a), [])  # schema ไม่รู้เรื่องนี้ กติกาต้องจับเอง
                self.refused(self.job().run("after", a), True, word)

    def test_second_site(self):
        """ข่าวจากเว็บที่สอง (ข้อมูลปลอม เว็บอื่น-01): ชื่อไฟล์ ลิงก์ และรูปเวลาต่างจากเว็บแรก ต้องผ่านได้เหมือนกัน"""
        j = self.job("เว็บอื่น-01")
        b = j.run("before")
        self.assertEqual(b["attach"], ["in/ข่าว/ข่าวทอง-0412.md"])
        self.assertIn("ห่างจากตอนนี้ ", b["prompt"])
        self.assertNotIn("คำนวณไม่ได้", b["prompt"])  # เวลาแบบ 2026-12-04 09:20 อ่านออก
        doc, md = self.check_piece(j, j.run("after", answer([4, 3, 5, 3, 0, 1, 5, 0], "ผ่าน")), 21, 21 >= PASS)
        self.assertEqual(doc["เว็บต้นทาง"], "news.example.co.th")
        for w in ("example", "สำนักข่าวตัวอย่างไทย", "ตัวอย่างไทย", "ryt9"):
            self.assertIn(w, doc["ชื่อที่ห้ามเอ่ย"])
        for text in ("Example News รายงานว่าราคาทองขึ้น", "ตามที่ตัวอย่างไทยรายงาน"):
            with self.subTest(text=text):
                a = answer([4, 3, 5, 3, 0, 1, 5, 0])
                a["record"]["คะแนน"]["ความสด"]["เหตุผล"] = text
                self.refused(self.job("เว็บอื่น-01").run("after", a), True, "ชื่อสำนักข่าว")

    def test_short_ordinary_words_not_banned(self):
        """ชื่อสั้นที่เป็นคำธรรมดาไม่เข้ารายการห้าม (ไม่งั้น "นักลงทุนไทย" โดนตีกลับ) · ชื่อเต็มยังห้าม"""
        def edit(t):
            return (t.replace("สำนักข่าวตัวอย่างไทย", "สำนักข่าวไทย")
                    .replace("https://news.example.co.th/economy/gold-price-today", "https://www.bot.or.th/th/news/gold"))
        j = self.job("เว็บอื่น-01", drop=("_data-1.json",), edit_raw=edit)
        res = j.run("after", answer([4, 3, 5, 3, 0, 1, 5, 0]))
        self.assertNotIn("error", res, res)
        doc = next(f["json"] for f in res["files"] if "json" in f)
        self.assertIn("สำนักข่าวไทย", doc["ชื่อที่ห้ามเอ่ย"])
        self.assertIn("bot.or.th", doc["ชื่อที่ห้ามเอ่ย"])
        self.assertNotIn("ไทย", doc["ชื่อที่ห้ามเอ่ย"])
        self.assertNotIn("bot", doc["ชื่อที่ห้ามเอ่ย"])

    def test_same_link_same_id(self):
        """รหัสข่าวมาจากลิงก์อย่างเดียว: ข่าวเดียวกันได้รหัสเดิมทุกครั้ง · คนละลิงก์คนละรหัส"""
        ids = {d.name: news_id(d.name) for d in DATA.iterdir()}
        self.assertEqual(len(set(ids.values())), len(ids))
        a = self.job("12860210").run("after", answer([4, 1, 4, 5, 1, 2, 5, 0]))
        b = self.job("12860210").run("after", answer([1, 1, 1, 1, 1, 1, 1, 0]))
        self.assertEqual({f["name"].split("/")[0] for f in a["files"]}, {f["name"].split("/")[0] for f in b["files"]})

    # ---------------------------------------------------------------- ข่าวซ้ำ (ชั้นที่ 2)
    def test_pass_is_written_to_sent_note_and_old_lines_dropped(self):
        old, keep = sent_line("aaaaaaaaaa", "ข่าวเก่าเกินสองวัน", 60), sent_line("bbbbbbbbbb", "ข่าวเมื่อชั่วโมงก่อน", 1)
        j = self.job("12860210", sent=SENT_HEAD + old + keep)
        self.check_piece(j, j.run("after", answer([4, 1, 4, 5, 1, 2, 5, 0])), 22, True)
        text = self.sent_note(j)
        self.assertTrue(text.startswith(SENT_HEAD))
        self.assertNotIn("aaaaaaaaaa", text)
        self.assertIn(keep, text)
        self.assertRegex(text, rf"(?m)^- \d{{4}}-\d\d-\d\d \d\d:\d\d \[{news_id('12860210')}\] .+ :: เหตุการณ์ในข่าวนี้.+"
                               r" :: เหตุการณ์: บริษัทตัวอย่างประกาศผลงานไตรมาสสามวันนี้ กำไร 120 ล้านบาท$")

    def test_every_event_is_written_and_shown_to_later_news(self):
        """ข่าวรวมจดทุกเหตุการณ์ ข่าวเดี่ยวที่มาทีหลังจึงเห็นเรื่องรองของข่าวรวม (4 ธ.ค.: ข่าว EIA หลุดเพราะบรรทัด WTI มีแค่ฮอร์มุซ)"""
        evs = ["ราคาน้ำมันดิบสหรัฐปิดบวก 58 เซนต์ หลังเรือบรรทุกน้ำมันถูกโจมตีในช่องแคบฮอร์มุซ",
               "หน่วยงานพลังงานสหรัฐรายงานสต็อกน้ำมันดิบสัปดาห์ก่อนเพิ่ม 3.3 ล้านบาร์เรล มากกว่าคาด"]
        j = self.job("12860210")
        j.run("after", answer([4, 1, 4, 5, 1, 2, 5, 0], events=evs))
        line = [ln for ln in self.sent_note(j).splitlines() if news_id("12860210") in ln][0]
        self.assertTrue(line.endswith(" :: เหตุการณ์: " + " ; ".join(evs)))
        b = self.job("12860189", sent=self.sent_note(j)).run("before")
        self.assertIn(f"  {news_id('12860210')}: ", b["prompt"])
        self.assertIn("สต็อกน้ำมันดิบสัปดาห์ก่อนเพิ่ม 3.3 ล้านบาร์เรล", b["prompt"])
        self.assertIn("เทียบเหตุการณ์หลักของข่าวนี้กับทุกเหตุการณ์", b["prompt"])
        # ข่าวเดี่ยวเรื่อง EIA ตอบว่าเรื่องเดียวกับข่าวรวม ไม่มีอะไรใหม่ → ซ้ำ
        j2 = self.job("12860189", sent=self.sent_note(j))
        doc, md = self.check_piece(j2, j2.run("after", answer([3, 3, 3, 3, 0, 2, 3, 0], same=news_id("12860210"),
                                                            events=evs[1:])), 17, False, port="ซ้ำ")
        self.assertIn("1. หน่วยงานพลังงานสหรัฐรายงานสต็อก", md)

    def test_old_lines_without_events_still_read(self):
        sent = SENT_HEAD + sent_line("bbbbbbbbbb", "ราคาทองขึ้น 300")
        self.assertIn("  bbbbbbbbbb: ราคาทองขึ้น 300 :: เรื่องย่อของ ราคาทองขึ้น 300\n", self.job(sent=sent).run("before")["prompt"] + "\n")
        j = self.job(sent=sent)
        self.check_piece(j, j.run("after", answer([4, 1, 4, 5, 1, 2, 5, 0])), 22, True)
        self.assertTrue(self.sent_note(j).startswith(sent))

    def test_bad_events_go_back_to_ai(self):
        for evs, word in (([], "1–6 ข้อ"), (["เหตุการณ์ยาวพอสมควรข้อที่ %d" % k for k in range(7)], "1–6 ข้อ"),
                          (["สั้น"], "ข้อ 1 ต้องยาว 8–160"), (["ก" * 161], "ข้อ 1 ต้องยาว 8–160"),
                          (["ราคาทองขึ้น 300 ; ราคาน้ำมันลง"], "ห้ามมี ; หรือ ::"),
                          (["ตาม RYT9 ราคาทองวันนี้ขึ้น 300 บาท"], "ชื่อสำนักข่าว"), ([3], "ต้องเป็นรายการข้อความ")):
            with self.subTest(word=word, evs=evs):
                self.refused(self.job().run("after", answer([3, 3, 3, 3, 1, 1, 3, 0], events=evs)), True, word)

    def test_result_table_for_people(self):
        """Note ผลคัดข่าว v2: ทุกข่าว (ผ่าน ตก ซ้ำ) ข่าวใหม่อยู่บน คะแนนรายข้อ สรุปนับ ตัดบรรทัดเก่ากว่า 48 ชม. · ไม่แปะก็คัดได้"""
        from datetime import datetime, timedelta, timezone
        old = datetime.now(timezone(timedelta(hours=7))) - timedelta(hours=60)
        j = self.job("12860210", result=f"# ผลคัดข่าว v2\n\n- {old:%Y-%m-%d %H:%M} ✅ ผ่าน 30 | ข่าวเก่าเกินสองวัน | - | aaaaaaaaaa\n")
        j.run("after", answer([4, 1, 4, 5, 1, 2, 5, 0]))
        text = (j.dir / "_note" / "ผลคัดข่าว v2.md").read_text(encoding="utf-8")
        self.assertNotIn("aaaaaaaaaa", text)
        self.assertIn("สรุป 48 ชั่วโมงล่าสุด: ✅ ผ่าน 1 · ❌ ตก 0 · 🔁 ซ้ำ 0", text)
        self.assertRegex(text, r"(?m)^- \d{4}-\d\d-\d\d \d\d:\d\d ✅ ผ่าน 22 \| .+ \| เงิน 4 ตัวเลข 1 สด 4 เด่น 5 ขัดแย้ง 1 "
                               rf"แปลก 2 ใกล้ตัว 5 เทรนด์ 0 \| {news_id('12860210')}$")
        sent = SENT_HEAD + sent_line("bbbbbbbbbb", "ราคาทองขึ้น 300")
        j2 = self.job("12860189", result=text, sent=sent)
        j2.run("after", answer([1, 1, 1, 1, 1, 1, 1, 0], "ตกรอบ"))
        j3 = self.job("เว็บอื่น-01", result=(j2.dir / "_note" / "ผลคัดข่าว v2.md").read_text(encoding="utf-8"), sent=sent)
        j3.run("after", answer([5, 5, 5, 5, 5, 5, 5, 0], same="bbbbbbbbbb"))
        rows = [ln for ln in (j3.dir / "_note" / "ผลคัดข่าว v2.md").read_text(encoding="utf-8").splitlines() if ln.startswith("- ")]
        self.assertEqual([r.split(" ")[3:5] for r in rows], [["🔁", "ซ้ำ"], ["❌", "ตก"], ["✅", "ผ่าน"]])
        self.assertTrue(rows[0].endswith(f"{news_id('เว็บอื่น-01')} | เรื่องเดียวกับ bbbbbbbbbb ไม่มีอะไรใหม่"))
        self.assertIn("สรุป 48 ชั่วโมงล่าสุด: ✅ ผ่าน 1 · ❌ ตก 1 · 🔁 ซ้ำ 1",
                      (j3.dir / "_note" / "ผลคัดข่าว v2.md").read_text(encoding="utf-8"))
        j4 = self.job("12860210")  # ไม่ได้แปะ Note ตาราง → คัดได้ตามเดิม บอกใน log
        res = j4.run("after", answer([4, 1, 4, 5, 1, 2, 5, 0]))
        self.check_piece(j4, res, 22, True)

    def test_cut_is_not_written(self):
        j = self.job("12860189")
        self.check_piece(j, j.run("after", answer([1, 1, 1, 1, 1, 1, 1, 0], "ตกรอบ")), 7, False)
        self.assertEqual(self.sent_note(j), SENT_HEAD)

    def test_before_lists_sent_news(self):
        b = self.job(sent=SENT_HEAD + sent_line("bbbbbbbbbb", "ราคาทองขึ้น 300")).run("before")
        self.assertIn("  bbbbbbbbbb: ราคาทองขึ้น 300 :: เรื่องย่อของ ราคาทองขึ้น 300", b["prompt"])
        self.assertIn("ยังไม่มี", self.job().run("before")["prompt"])

    def test_same_story_nothing_new_goes_dup_even_with_high_score(self):
        sent = SENT_HEAD + sent_line("bbbbbbbbbb", "ราคาทองขึ้น 300")
        j = self.job("เว็บอื่น-01", sent=sent)
        ans = answer([5, 5, 5, 5, 5, 5, 5, 0], "ผ่าน", same="bbbbbbbbbb")
        self.assertEqual(self.worker_says(ans), [])
        res = j.run("after", ans)
        doc, md = self.check_piece(j, res, 35, False, port="ซ้ำ")
        self.assertEqual((doc["เรื่องเดียวกับ"], doc["มีอะไรใหม่"]), ("bbbbbbbbbb", ""))
        self.assertIn("เรื่องเดียวกับข่าว bbbbbbbbbb (ราคาทองขึ้น 300)", md)
        self.assertIn("ซ้ำ", res["note"])
        self.assertEqual(self.sent_note(j), sent)  # ข่าวซ้ำไม่ถูกจดเพิ่ม

    def test_follow_up_with_new_fact_is_judged_by_score(self):
        sent = SENT_HEAD + sent_line("bbbbbbbbbb", "ราคาทองขึ้น 300")
        j = self.job("เว็บอื่น-01", sent=sent)
        doc, md = self.check_piece(j, j.run("after", answer([4, 3, 5, 3, 0, 1, 5, 0], same="bbbbbbbbbb",
                                                            new="ราคาประกาศรอบสองปรับขึ้นอีก 150 บาท")), 21, True)
        self.assertEqual(doc["มีอะไรใหม่"], "ราคาประกาศรอบสองปรับขึ้นอีก 150 บาท")
        self.assertIn("ข่าวต่อเนื่อง", md)
        self.assertIn(news_id("เว็บอื่น-01"), self.sent_note(j))
        j2 = self.job("เว็บอื่น-01", sent=sent)
        self.check_piece(j2, j2.run("after", answer([1, 1, 1, 1, 1, 1, 1, 0], same="bbbbbbbbbb", new="มีตัวเลขใหม่นิดหน่อย")),
                         7, False)

    def test_bad_same_answers_go_back_to_ai(self):
        sent = SENT_HEAD + sent_line("bbbbbbbbbb", "ราคาทองขึ้น 300")
        for kw, word in ((dict(same="cccccccccc"), "รหัสข่าวจากรายการ"), (dict(new="มีตัวเลขใหม่"), "ไม่ได้บอกว่าเรื่องเดียวกับ"),
                         (dict(same="bbbbbbbbbb", new="ตาม RYT9 ราคาขึ้นอีก"), "ชื่อสำนักข่าว")):
            with self.subTest(word=word):
                self.refused(self.job(sent=sent).run("after", answer([3, 3, 3, 3, 1, 1, 3, 0], **kw)), True, word)
        self.refused(self.job().run("after", answer([3, 3, 3, 3, 1, 1, 3, 0], same="bbbbbbbbbb")), True, "รายการยังว่าง")
        a = answer([3, 3, 3, 3, 1, 1, 3, 0])
        del a["record"]["มีอะไรใหม่"]
        self.assertNotEqual(self.worker_says(a), [])
        self.refused(self.job().run("after", a), True, "ต้องเป็นข้อความ")

    def test_reason_newlines_become_one_line(self):
        j = self.job()
        a = answer([4, 1, 4, 5, 1, 2, 5, 0])
        a["record"]["คะแนน"]["กระทบเงิน"]["เหตุผล"] = "บรรทัดแรก\nบรรทัดสอง"
        doc, md = self.check_piece(j, j.run("after", a), 22, True)
        self.assertEqual(doc["คะแนน"]["กระทบเงิน"]["เหตุผล"], "บรรทัดแรก บรรทัดสอง")


if __name__ == "__main__":
    unittest.main(verbosity=2)
