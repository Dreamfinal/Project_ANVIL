"""เทสต์ 4.1 แบบ 2 โต๊ะ (4.1ก เช็กเรื่องซ้ำ → 4.1ข ให้คะแนน) แบบไม่เรียก AI · 4 ธ.ค. 2569
(5 ธ.ค. แผนป้ายข่าว: โต๊ะเช็กซ้ำตัวจริงเป็น 4.1ค · 4.1ก เช็กเรื่องซ้ำ เหลือไว้ให้คืนผังได้ · สัญญาไฟล์ระหว่างสองโต๊ะยังเหมือนเดิม)

ทำโฟลเดอร์งานแบบที่เครื่องรับงานทำจริง (server/anvil/worker.py _prepare / _run_form) แล้วรันกติกาด้วย `python -X utf8 ...`
- 4.1ก: ขาเข้า in/ข่าว/<ใบข่าว>.md + _data-1.json แบบที่ 4.0 ส่งมา
- 4.1ข: ขาเข้า = ชิ้นงานโฟลเดอร์ที่ 4.1ก ส่ง วางแบบ worker: in/ข่าว/<รหัส>/<ไฟล์> + in/ข่าว/_data-1.json ({"folder", "values"})
เช็กว่า: ข่าวที่ไม่ซ้ำถูกจดทันที · ข่าวซ้ำไม่ไปต่อ · ชิ้นงานที่ 4.1ข ส่งออก ตรงกับที่ 4.1 เดิม (ก่อนแบ่ง) ส่งออกทุกไฟล์
(ใบข่าว ไฟล์ขาเข้า _คัดข่าว ค่าติดชิ้นงาน · ใบคะแนนต่างแค่บรรทัดข่าวซ้ำ) · ตารางผลที่หลายงานเขียนพร้อมกันรวมกันได้ไม่ชน
คำตอบปลอมผ่าน schema_errors ตัวจริงของ worker ก่อน · Note รวมด้วย notes.merge ตัวจริงของ Server

รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/v2/A_คัดข่าว/ทดสอบ/ทดสอบ_2โต๊ะ.py"
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE.parent
DESK1 = A / "ใหม่" / "4.1ก เช็กเรื่องซ้ำ"
DESK2 = A / "ใหม่" / "4.1 บก.คัดข่าว"
OLD = A / "เดิม" / "4.1_ก่อนแบ่ง2โต๊ะ"
R1, R2, R_OLD = DESK1 / "เช็กซ้ำ.rules.py", DESK2 / "คัดข่าว.rules.py", OLD / "คัดข่าว.rules.py"
S1 = json.loads((DESK1 / "เช็กซ้ำ.schema.json").read_text(encoding="utf-8"))
S2 = json.loads((DESK2 / "คัดข่าว.schema.json").read_text(encoding="utf-8"))
S_OLD = json.loads((OLD / "คัดข่าว.schema.json").read_text(encoding="utf-8"))
DATA = HERE / "ข้อมูล"
sys.path.insert(0, str(A.parents[2] / "server"))
from anvil.worker import schema_errors  # noqa: E402  ตัวตรวจ schema ตัวเดียวกับเครื่องรับงาน
from anvil.notes import merge  # noqa: E402  ตัวรวม Note ที่ Server ใช้เมื่อหลายงานแก้ Note เดียวกัน
from anvil.memory import Piece  # noqa: E402  ตัวที่ 🗂 ตู้เอกสารใช้อ่านช่อง title

TH = timezone(timedelta(hours=7))
CRIT = ["กระทบเงิน", "ขนาดตัวเลข", "ความสด", "ความโดดเด่น", "ความขัดแย้ง", "ความแปลก", "ใกล้ตัว", "ตรงเทรนด์"]
P1, P2, P_OLD = ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"], ["ผ่าน", "ตกรอบ", "พักงาน"], ["ผ่าน", "ตกรอบ", "ซ้ำ", "พักงาน"]
SENT = "ข่าวที่ส่งต่อแล้ว v2"
SENT_HEAD = "# ข่าวที่ส่งต่อแล้ว v2\n\nกล่องเขียนเอง ใช้เช็กข่าวซ้ำ ห้ามแก้มือ\n\n"
RESULT = "ผลคัดข่าว v2"
TREND = "ลำดับเทรนด์"
NOTE_TOPICS = "# ลำดับเทรนด์\n\n1 ทอง: ทอง, ทองคำ, gold\n2 น้ำมัน: น้ำมัน, oil\n3) ธปท.\n"
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True,
        "form_result_from": True, "form_web_pages": True, "form_ways": True, "form_before_result": True}
OLD_CAPS = {k: v for k, v in CAPS.items() if k != "form_before_result"}  # เครื่องรับงานก่อน ANVIL ข้อ 267
EVENTS = ["ผู้ว่าการธนาคารกลางแถลงแผนงานปีหน้า 11 ข้อ วันนี้", "ธนาคารกลางยกเครื่องการกำกับผู้ให้บริการสินเชื่อนอกธนาคาร"]


def news_id(src: str) -> str:
    url = json.loads((DATA / src / "_data-1.json").read_text(encoding="utf-8"))["values"]["url"]
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]


def card(src: str) -> Path:
    [f] = [f for f in (DATA / src).iterdir() if f.suffix == ".md" and not f.name.startswith("_")]
    return f


def sent_line(nid: str, title: str, hours_ago: float = 1) -> str:
    at = datetime.now(TH) - timedelta(hours=hours_ago)
    return f"- {at:%Y-%m-%d %H:%M} [{nid}] {title} :: เรื่องย่อของ {title} :: เหตุการณ์: เหตุการณ์ของ {title} วันนี้\n"


def ans1(same="", new="", port=None, summary="ธนาคารกลางแถลงแผนงานปีหน้าและยกเครื่องการกำกับสินเชื่อ", events=EVENTS) -> dict:
    return {"record": {"เรื่องโดยย่อ": summary, "เหตุการณ์ในข่าว": list(events), "เรื่องเดียวกับ": same, "มีอะไรใหม่": new},
            "port": port or ("ซ้ำ" if same and not new else "ไม่ซ้ำ")}


def ans2(scores, port="ผ่าน", trends=()) -> dict:
    return {"record": {"คะแนน": {c: {"คะแนน": s, "เหตุผล": f"เหตุผลข้อ{c}จากเนื้อข่าว"} for c, s in zip(CRIT, scores)},
                       "เทรนด์ที่ตรง": list(trends)}, "port": port}


class Job:
    """โฟลเดอร์งานหนึ่งงานแบบที่ worker ทำ · pieces = {ทางเข้า/path: bytes}"""

    def __init__(self, rules: Path, ports: list[str], files: dict[str, bytes], notes: dict[str, tuple[str, bool]],
                 caps: dict | None = None):
        self.rules, self.dir = rules, Path(tempfile.mkdtemp(prefix="k2_"))
        for rel, b in files.items():
            p = self.dir / "in" / "ข่าว" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
        (self.dir / "_note").mkdir()
        pn = {}
        for name, (text, rw) in notes.items():
            (self.dir / "_note" / f"{name}.md").write_bytes(text.encode("utf-8"))
            pn[name] = {"file": f"_note/{name}.md", "editable": rw}
        (self.dir / "ports.json").write_text(json.dumps({"notes": pn, "inputs": {"ข่าว": "in/ข่าว"},
                                                         "outputs": {p: f"out/{p}" for p in ports}}, ensure_ascii=False), "utf-8")
        for p in ports:
            (self.dir / "out" / p).mkdir(parents=True)
        (self.dir / "เครื่องมือ").mkdir()
        shutil.copyfile(rules, self.dir / "เครื่องมือ" / rules.name)
        self.inputs = [f.relative_to(self.dir).as_posix() for f in sorted((self.dir / "in").rglob("*")) if f.is_file()]
        (self.dir / "_form_job.json").write_text(json.dumps({
            "box_id": "b_test", "box_label": "test", "ports_out": ports, "inputs": self.inputs, "ways": {},
            "agents_md_sha256": "-", "attempt": 1, "capabilities": caps or CAPS}, ensure_ascii=False), encoding="utf-8")

    def note(self, name: str) -> str:
        return (self.dir / "_note" / f"{name}.md").read_text(encoding="utf-8")

    def run(self, stage: str, ans: dict | None = None) -> dict:
        if ans is not None:
            (self.dir / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
        out = self.dir / ("_form_before.json" if stage == "before" else "_form_result.json")
        out.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "-X", "utf8", f"เครื่องมือ/{self.rules.name}", stage, str(self.dir)],
                           cwd=self.dir, capture_output=True, timeout=60)
        assert r.returncode == 0, (r.stdout + r.stderr).decode("utf-8", "replace")
        return json.loads(out.read_text(encoding="utf-8"))

    def deliver(self, res: dict) -> tuple[dict[str, bytes], dict]:
        """ผลลง out/<พอร์ต>/ แบบ worker._run_form → (ไฟล์ในโฟลเดอร์ชิ้นงาน {ชื่อ: bytes}, ค่าติดชิ้นงาน data)"""
        made: dict[str, bytes] = {}
        tops = set()
        for item in res["files"]:
            parts = item["name"].split("/")
            assert all(parts) and len(parts) == 2 and parts[1] not in made, item["name"]
            tops.add(parts[0])
            [kind] = [k for k in ("json", "text", "from") if k in item]
            if kind == "json":
                made[parts[1]] = (json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            elif kind == "text":
                made[parts[1]] = item["text"].encode("utf-8")
            else:
                assert item["from"] in self.inputs, item["from"]
                made[parts[1]] = (self.dir / item["from"]).read_bytes()
        [top] = tops
        return made, {"folder": top, "values": res["values"]}

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def raw_files(src: str) -> dict[str, bytes]:
    return {f.name: f.read_bytes() for f in (DATA / src).iterdir()}


def as_folder_piece(made: dict[str, bytes], data: dict) -> dict[str, bytes]:
    """ชิ้นงานโฟลเดอร์ที่ไปถึงกล่องถัดไป แบบ worker จริง: ชื่อไฟล์ในชิ้น = ชื่อใต้โฟลเดอร์ (worker._collect) วางใน in/ข่าว/ ตรงๆ
    + ค่าติดชิ้น {"folder", "values"} เป็น _data-1.json หรือ _data-1b.json ถ้าชิ้นมีไฟล์ชื่อนั้นแล้ว (worker._prepare)"""
    side = "_data-1b.json" if "_data-1.json" in made else "_data-1.json"
    return {**made, side: json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")}


class T(unittest.TestCase):
    def setUp(self):
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def j1(self, src="12860210", sent=SENT_HEAD, rw=True, result=None, files=None, caps=None) -> Job:
        notes = {SENT: (sent, rw)} if sent is not None else {}
        if result is not None:
            notes[RESULT] = (result, True)
        j = Job(R1, P1, files or raw_files(src), notes, caps)
        self.jobs.append(j)
        return j

    def j2(self, files, result=None, rules=R2, ports=P2, extra=None) -> Job:
        notes = {TREND: (NOTE_TOPICS, False), **(extra or {})}
        if result is not None:
            notes[RESULT] = (result, True)
        j = Job(rules, ports, files, notes)
        self.jobs.append(j)
        return j

    def ok(self, ans, schema):
        self.assertEqual(schema_errors(ans, schema), [], ans)

    def refused(self, res, retry, *words):
        self.assertIn("error", res, res)
        self.assertIs(res.get("retry"), retry, res)
        for w in words:
            self.assertIn(w, res["error"])

    def desk1(self, src="12860210", ans=None, **kw):
        j = self.j1(src, **kw)
        j.run("before")
        a = ans or ans1()
        self.ok(a, S1)
        return j, j.run("after", a)

    # ---------------------------------------------------------------- 4.1ก
    def test_desk1_before_lists_what_passed_and_needs_the_rw_note(self):
        other = sent_line("abcdef0123", "ข่าวทองเช้านี้") + sent_line("1111111111", "ข่าวเมื่อวานยังนับ", hours_ago=23)
        b = self.j1(sent=SENT_HEAD + other + sent_line("0000000000", "ข่าวเก่ามาก", hours_ago=25)).run("before")
        self.assertEqual(b["attach"], ["in/ข่าว/ryt9-12860210.md"])
        self.assertIn("abcdef0123: ข่าวทองเช้านี้", b["prompt"])
        self.assertIn("1111111111: ข่าวเมื่อวานยังนับ", b["prompt"], "ไม่เกิน 24 ชม. ยังนับ")
        self.assertNotIn("ข่าวเก่ามาก", b["prompt"], "เก่ากว่า 24 ชม. ไม่นับ")
        self.assertNotIn("คะแนน", b["prompt"], "โต๊ะนี้ไม่ให้คะแนน")
        self.refused(self.j1(sent=None).run("before"), False, SENT)
        self.refused(self.j1(rw=False).run("before"), False, "อ่านและเขียน")
        self.refused(self.j1(sent=SENT_HEAD + sent_line(news_id("12860210"), "ลิงก์เดียวกัน"), caps=OLD_CAPS).run("before"),
                     False, "ผ่านเช็กซ้ำไปแล้ว")
        files = {**raw_files("12860210"), "_เช็กซ้ำ-x.json": b"{}"}
        self.refused(self.j1(files=files).run("before"), False, "ผ่านการเช็กซ้ำหรือการคัดมาแล้ว")

    def test_desk1_same_link_goes_to_dup_with_no_ai(self):
        """ANVIL ข้อ 267 (คุณTop 5 ธ.ค. 2569 "แก้ ANVIL"): ลิงก์เดียวกับข่าวที่ผ่านแล้ว → before ส่งผลเอง ทาง ซ้ำ ไม่ถาม AI"""
        code = news_id("12860210")
        sent = SENT_HEAD + sent_line(code, "ข่าวเดิมลิงก์นี้")
        j = self.j1(sent=sent, result="")
        b = j.run("before")
        self.assertEqual(sorted(b), ["result"], "จบเองอย่างเดียว ไม่มี prompt/attach")
        res = b["result"]
        self.assertEqual(res["port"], "ซ้ำ")
        self.assertIn("ไม่ได้ถาม AI", res["note"])
        self.assertEqual(j.note(SENT), sent, "ข่าวซ้ำไม่จด")
        made, data = j.deliver(res)
        self.assertEqual(data["folder"], code)
        self.assertEqual(sorted(made), sorted([*raw_files("12860210"), f"_เช็กซ้ำ-{code}.json", f"ใบเช็กซ้ำ-{code}.md"]))
        chk = json.loads(made[f"_เช็กซ้ำ-{code}.json"])
        self.assertEqual((chk["ซ้ำ"], chk["เรื่องเดียวกับ"], chk["ลิงก์เดียวกัน"], chk["ข่าวเดิม"]), (True, code, True, "ข่าวเดิมลิงก์นี้"))
        self.assertIn("ลิงก์เดียวกับข่าว", made[f"ใบเช็กซ้ำ-{code}.md"].decode("utf-8"))
        self.assertTrue(j.note(RESULT).splitlines()[5].endswith(f"| ลิงก์เดียวกับ {code} | {code}"), j.note(RESULT))

    def test_desk1_new_story_is_written_down_at_once_and_goes_on(self):
        j, res = self.desk1()
        code = news_id("12860210")
        self.assertEqual(res["port"], "ไม่ซ้ำ")
        note = j.note(SENT)
        self.assertTrue(note.startswith(SENT_HEAD), "หัว Note ไม่แตะ")
        self.assertIn(f"[{code}] วิทัย กาง 11 แผนงานธปท.", note)
        self.assertIn("เหตุการณ์: " + " ; ".join(EVENTS), note)
        made, data = j.deliver(res)
        self.assertEqual(data["folder"], code)
        self.assertEqual(sorted(made), sorted([*raw_files("12860210"), f"_เช็กซ้ำ-{code}.json", f"ใบเช็กซ้ำ-{code}.md"]))
        for n, b in raw_files("12860210").items():
            self.assertEqual(made[n], b, f"{n} ตรงทุกไบต์ ชื่อเดิม")
        chk = json.loads(made[f"_เช็กซ้ำ-{code}.json"])
        self.assertEqual((chk["ข่าว"], chk["ซ้ำ"], chk["เรื่องเดียวกับ"], chk["เหตุการณ์ในข่าว"]), (code, False, "", EVENTS))
        self.assertEqual(data["values"], json.loads(raw_files("12860210")["_data-1.json"])["values"])

    def test_desk1_same_story_with_nothing_new_stops_here(self):
        old = "abcdef0123"
        result = "# ผลคัดข่าว v2\n\nหัวเก่า\nสรุป 48 ชั่วโมงล่าสุด: ✅ ผ่าน 1\n\n- 2020-01-01 00:00 ✅ ผ่าน 20 | ข่าวเก่าเกินเก็บ | x | 1\n"
        sent = SENT_HEAD + sent_line(old, "ธปท.แถลงแผนปีหน้า")
        j, res = self.desk1(ans=ans1(same=old), sent=sent, result=result)
        self.assertEqual(res["port"], "ซ้ำ")
        self.assertEqual(j.note(SENT), sent, "ข่าวซ้ำไม่จด")
        made, _ = j.deliver(res)
        self.assertIn("ไม่มีอะไรใหม่", made[f"ใบเช็กซ้ำ-{news_id('12860210')}.md"].decode("utf-8"))
        table = j.note(RESULT).splitlines()
        self.assertEqual(table[:5], ["# ผลคัดข่าว v2", "", table[2], "", table[4]], "หัวกระดาษแบบใหม่ ไม่มีบรรทัดสรุปนับ")
        self.assertTrue(table[5].endswith(f"🔁 ซ้ำ - | วิทัย กาง 11 แผนงานธปท. ปี 70 ชูแก้หนี้ครัวเรือน-หนุน SME เข้าถึงสินเชื่อ-กำกับดูแล Non Bank "
                                          f"| เรื่องเดียวกับ {old} ไม่มีอะไรใหม่ | {news_id('12860210')}"), table[5])
        self.assertEqual(len(table), 6, "แถวเก่าเกิน 24 ชม. ถูกลบ")

    def test_desk1_follow_up_story_goes_on_and_is_written_down(self):
        old = "abcdef0123"
        j, res = self.desk1(ans=ans1(same=old, new="ประกาศรายละเอียดมาตรการใหม่เพิ่ม 3 ข้อ"),
                            sent=SENT_HEAD + sent_line(old, "ธปท.แถลงแผนปีหน้า"))
        self.assertEqual(res["port"], "ไม่ซ้ำ")
        self.assertIn(f"[{news_id('12860210')}]", j.note(SENT))

    def test_desk1_bad_answers_are_retried(self):
        old = "abcdef0123"
        sent = SENT_HEAD + sent_line(old, "ข่าวเดิม")
        for a, word in [(ans1(same="9999999999"), "รหัสข่าวจากรายการ"), (ans1(new="มีของใหม่"), "ไม่ได้บอกว่าเรื่องเดียวกับ"),
                        (ans1(events=[]), "1–6 ข้อ"), (ans1(events=["สั้น"]), "8–160"), (ans1(events=["ก ข ค ง จ ; ฉ ช ซ"]), "ห้ามมี ;"),
                        (ans1(summary="ข่าวจาก ryt9 วันนี้มีเรื่องสำคัญ"), "ชื่อสำนักข่าว"), (ans1(summary="ดู https://x.com ประกอบ"), "ลิงก์"),
                        (ans1(summary="ก :: ข ค ง จ ฉ ช"), "ห้ามมี ::")]:
            with self.subTest(word=word):
                j = self.j1(sent=sent)
                j.run("before")
                self.refused(j.run("after", a), True, word)
                self.assertEqual(j.note(SENT), sent, "คำตอบผิดไม่จด")

    # ---------------------------------------------------------------- 4.1ข และเทียบกับ 4.1 เดิม
    def chain(self, src, a1, scores, trends=(), port="ผ่าน", sent=SENT_HEAD):
        j, r1 = self.desk1(src, ans=a1, sent=sent)
        made, data = j.deliver(r1)
        j2 = self.j2(as_folder_piece(made, data))
        b = j2.run("before")
        a2 = ans2(scores, port, trends)
        self.ok(a2, S2)
        return j2, b, j2.run("after", a2)

    def old_way(self, src, a1, scores, trends=(), port="ผ่าน", sent=SENT_HEAD):
        j = self.j2(raw_files(src), rules=R_OLD, ports=P_OLD, extra={SENT: (sent, True)})
        j.run("before")
        rec = {**ans2(scores, port, trends)["record"], **a1["record"]}
        a = {"record": rec, "port": port}
        self.ok(a, S_OLD)
        return j, j.run("after", a)

    def test_desk2_sends_out_what_the_old_41_sent(self):
        for src, scores, trends, port, a1 in [
            ("12860210", [4, 1, 4, 5, 1, 2, 5, 3], ["ธปท."], "ผ่าน", ans1()),
            ("12860189", [0, 0, 2, 1, 0, 0, 3, 0], [], "ตกรอบ", ans1(summary="บริษัทเล็กแจ้งย้ายสำนักงานใหญ่ไปอาคารใหม่")),
            ("เว็บอื่น-01", [3, 3, 4, 3, 0, 1, 5, 4], ["ทอง"], "ผ่าน", ans1(summary="ราคาทองในประเทศขึ้นตามตลาดโลกวันนี้")),
        ]:
            with self.subTest(src=src):
                j2, b, new = self.chain(src, a1, scores, trends, port)
                jo, old = self.old_way(src, a1, scores, trends, port)
                self.assertNotIn("error", new, new)
                self.assertEqual(new["port"], old["port"])
                self.assertEqual(new["values"], old["values"])
                mn, dn = j2.deliver(new)
                mo, do = jo.deliver(old)
                self.assertEqual(dn, do)
                self.assertEqual(sorted(mn), sorted(mo), "ชื่อไฟล์ในชิ้นงานเหมือนเดิมทุกไฟล์ (ไม่มีไฟล์ของ 4.1ก)")
                code = news_id(src)
                for n in mo:
                    if n.startswith("_คัดข่าว-"):
                        # ต่างได้ช่องเดียว: เกณฑ์ผ่าน (4.1 เดิม 18 · 4.1ข ตั้ง 21 หลังห้องทดลอง) ลำดับช่องและค่าอื่นต้องเหมือนทุกตัว
                        jn, jo_ = json.loads(mn[n]), json.loads(mo[n])
                        self.assertEqual((jn.pop("เกณฑ์ผ่าน"), jo_.pop("เกณฑ์ผ่าน")), (21, 18))
                        self.assertEqual(list(jn.items()), list(jo_.items()), f"{n} เหมือน 4.1 เดิมทุกช่อง ยกเว้นเกณฑ์ผ่าน")
                    elif not n.startswith("ใบคะแนนข่าว-"):
                        self.assertEqual(mn[n], mo[n], f"{n} เหมือน 4.1 เดิมทุกไบต์")
                sheet = mn[f"ใบคะแนนข่าว-{code}.md"].decode("utf-8")
                self.assertIn("ข่าวซ้ำ (4.1ค): ไม่ซ้ำ", sheet)
                self.assertIn(f"รวม {sum(scores)} คะแนน → {port}", sheet)
                self.assertNotIn("ข่าวที่ผ่านเช็กซ้ำไปแล้วใน", b["prompt"], "โต๊ะให้คะแนนไม่เห็นรายการ")
                self.assertIn("ไม่ซ้ำเรื่องที่ผ่านไปแล้ว", b["prompt"])
                # ตู้เอกสาร 4.2 อ่านหัวข่าวจากค่าติดชิ้นงานได้ (memory.Piece ตัวจริง)
                self.assertEqual(Piece(None, {"data": dn, "items": []}).values.get("title"), do["values"]["title"])

    def test_desk2_follow_up_story_tells_freshness_and_keeps_fields(self):
        old = "abcdef0123"
        a1 = ans1(same=old, new="ประกาศรายละเอียดมาตรการใหม่เพิ่ม 3 ข้อ")
        j2, b, r = self.chain("12860210", a1, [4, 1, 4, 5, 1, 2, 5, 3], ["ธปท."], sent=SENT_HEAD + sent_line(old, "ธปท.แถลงแผนปีหน้า"))
        self.assertIn("ข่าวต่อเนื่องของเรื่องที่ผ่านไปแล้ว (ธปท.แถลงแผนปีหน้า)", b["prompt"])
        made, _ = j2.deliver(r)
        rec = json.loads(made[f"_คัดข่าว-{news_id('12860210')}.json"])
        self.assertEqual((rec["เรื่องเดียวกับ"], rec["มีอะไรใหม่"]), (old, a1["record"]["มีอะไรใหม่"]))

    def test_desk2_refuses_news_that_did_not_pass_desk1(self):
        j, r1 = self.desk1()
        made, data = j.deliver(r1)
        code = news_id("12860210")
        cases = [
            (raw_files("12860210"), "ผลเช็กซ้ำจาก 4.1ค"),
            ({**as_folder_piece(made, data), f"_เช็กซ้ำ-{code}.json": json.dumps({"ซ้ำ": True}).encode()}, "ไม่ใช่ผลของข่าวที่ไม่ซ้ำ"),
            ({**as_folder_piece(made, data), f"_เช็กซ้ำ-{code}.json":
              made[f"_เช็กซ้ำ-{code}.json"].replace(code.encode(), b"0123456789")}, "ไม่ตรงกับผลเช็กซ้ำ"),
        ]
        for files, word in cases:
            with self.subTest(word=word):
                self.refused(self.j2(files).run("before"), False, word)

    # ---------------------------------------------------------------- ตารางผล: หลายงานเขียนพร้อมกัน
    # เทสต์ตารางผลจากหลายงานพร้อมกัน ย้ายไป ทดสอบ_ป้ายข่าว.py (5 ธ.ค. 2569: 4.1ข เขียนหัวกระดาษคู่กับ 4.1ค เทียบเรื่องซ้ำ แล้ว)


if __name__ == "__main__":
    unittest.main(verbosity=2)
