"""เทสต์แผนป้ายข่าว (4.1ก อ่านข่าว ติดป้าย → 4.1ค เทียบเรื่องซ้ำ → 4.1ข) แบบไม่เรียก AI · 5 ธ.ค. 2569

โฟลเดอร์งานแบบที่เครื่องรับงานทำจริง (ใช้ Job / as_folder_piece ของ ทดสอบ_2โต๊ะ.py) · คำตอบปลอมผ่าน schema_errors ตัวจริงก่อน
เช็กว่า: ป้ายถูกทำเป็นแบบกลาง · คำตอบผิดได้ตอบใหม่ · 4.1ค ยื่นให้ AI เฉพาะข่าวที่ป้ายหรือคำตรง (+ บรรทัดเก่าไม่มีป้าย) ·
ชิ้นที่ 4.1ค ส่งต่อเหมือน 4.1ก เช็กเรื่องซ้ำ เดิม (4.1ข รับได้ไม่ต้องแก้) · Note มีป้ายต่อท้าย อ่านกลับได้ · เก็บ 48 ชม. ·
ส่วนป้ายกลางในสองกล่องตรงกันทุกตัวอักษร
รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/v2/A_คัดข่าว/ทดสอบ/ทดสอบ_ป้ายข่าว.py"
"""
import importlib
import json
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
K = importlib.import_module("ทดสอบ_2โต๊ะ")
A = HERE.parent
TAGB = A / "ใหม่" / "4.1ก อ่านข่าว ติดป้าย"
CMPB = A / "ใหม่" / "4.1ค เทียบเรื่องซ้ำ"
RT, RC = TAGB / "ติดป้าย.rules.py", CMPB / "เทียบซ้ำ.rules.py"
ST = json.loads((TAGB / "ติดป้าย.schema.json").read_text(encoding="utf-8"))
SC = json.loads((CMPB / "เทียบซ้ำ.schema.json").read_text(encoding="utf-8"))
PT, PC = ["ติดป้ายแล้ว", "พักงาน"], ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"]
SRC = "12860210"  # ข่าวจริง: ผู้ว่า ธปท. แถลงแผนงานปี 70
CODE = K.news_id(SRC)


def tags(who=("แบงก์ชาติ", "วิทัย รัตนากร"), topics=("กฎเกณฑ์และหน่วยงานกำกับ",), nums=("11",), words=("แผนงานปี 70", "แก้หนี้ครัวเรือน"),
         day=None) -> dict:
    return {"ใคร": list(who), "เรื่องอะไร": list(topics), "ตัวเลขหลัก": list(nums), "คำหลัก": list(words),
            "วันที่เหตุการณ์": day or datetime.now(K.TH).strftime("%Y-%m-%d")}


def ans_t(**kw) -> dict:
    return {"record": {"เรื่องโดยย่อ": "ผู้ว่าการธนาคารกลางแถลงแผนงานปีหน้า 11 ข้อ เน้นแก้หนี้ครัวเรือน", "เหตุการณ์ในข่าว": list(K.EVENTS),
                       "ป้าย": tags(**kw)}, "port": "ติดป้ายแล้ว"}


def ans_c(same="", new="") -> dict:
    return {"record": {"เรื่องเดียวกับ": same, "มีอะไรใหม่": new}, "port": "ซ้ำ" if same and not new else "ไม่ซ้ำ"}


def tline(code: str, title: str, tag: str | None, hours_ago: float = 1) -> str:
    at = datetime.now(K.TH) - timedelta(hours=hours_ago)
    return (f"- {at:%Y-%m-%d %H:%M} [{code}] {title} :: เรื่องย่อของ {title} :: เหตุการณ์: เหตุการณ์ของ {title}"
            + (f" :: ป้าย: {tag}" if tag else "") + "\n")


TODAY = datetime.now(K.TH).strftime("%Y-%m-%d")
T_BOT = f"ใคร=ธปท. | เรื่อง=นโยบายการเงินและดอกเบี้ย | เลข=2.25 | คำ=กนง. | วัน={TODAY}"
T_GOLD = f"ใคร=ทองคำ | เรื่อง=ราคาทองและโลหะมีค่า | เลข=59850 | คำ=ทองคำแท่ง | วัน={TODAY}"


class P(unittest.TestCase):
    def setUp(self):
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def job(self, rules, ports, files, notes=None) -> "K.Job":
        j = K.Job(rules, ports, files, notes or {})
        self.jobs.append(j)
        return j

    def tagged(self, src=SRC, **kw) -> tuple[dict, dict]:
        j = self.job(RT, PT, K.raw_files(src))
        j.run("before")
        a = ans_t(**kw)
        self.assertEqual(K.schema_errors(a, ST), [])
        res = j.run("after", a)
        self.assertNotIn("error", res, res)
        return j.deliver(res)

    def cmp(self, sent: str, result: str | None = None, src=SRC, **kw):
        made, data = self.tagged(src, **kw)
        notes = {K.SENT: (sent, True)}
        if result is not None:
            notes[K.RESULT] = (result, True)
        return self.job(RC, PC, K.as_folder_piece(made, data), notes), made

    # ---------------------------------------------------------------- ป้ายกลาง
    def test_the_shared_block_is_the_same_in_both_boxes(self):
        a, b = RT.read_text(encoding="utf-8"), RC.read_text(encoding="utf-8")
        cut = lambda s: s[s.index("# ==== ป้ายกลาง"):s.index("# ==== จบป้ายกลาง ====")]  # noqa: E731
        self.assertEqual(cut(a), cut(b), "รัน ใส่ป้ายกลาง.py หลังแก้ป้ายกลางใน 4.1ก")
        enum = ST["properties"]["record"]["properties"]["ป้าย"]["properties"]["เรื่องอะไร"]["items"]["enum"]
        self.assertIn(f"TOPICS = {tuple(enum)!r}".replace("'", '"')[:30], cut(a).replace("'", '"').replace("\n          ", " ")[:200])

    # ---------------------------------------------------------------- 4.1ก อ่านข่าว ติดป้าย
    def test_tag_desk_makes_the_standard_tags_and_sends_the_news_on(self):
        j = self.job(RT, PT, K.raw_files(SRC))
        b = j.run("before")
        self.assertEqual(b["attach"], [f"in/ข่าว/{K.card(SRC).name}"])
        for w in ("ภาวะตลาดหุ้น", "ธุรกรรมหุ้นของบริษัท", "ธปท. ← แบงก์ชาติ", "TTB ← ทีทีบี"):
            self.assertIn(w, b["prompt"])
        made, data = self.tagged(who=("แบงก์ชาติ", "ทีทีบี", "บริษัท ปตท. จำกัด (มหาชน)"), nums=("12,079.20", "3.13%", "2569", "2", "61,609.90", "15-20%", "6-8"))
        tg = json.loads(made[f"_ป้ายข่าว-{CODE}.json"])
        self.assertEqual(tg["ป้าย"]["ใคร"], ["ธปท.", "TTB", "PTT"])
        self.assertEqual(tg["ป้าย"]["ตัวเลขหลัก"], ["12079.2", "3.13", "61609.9", "15", "20"],
                         "ปีและเลขเล็กไม่ใช้ · ตัดคอมม่าและศูนย์ท้าย · ช่วงได้สองตัว")
        self.assertEqual(sorted(made), sorted([*K.raw_files(SRC), f"_ป้ายข่าว-{CODE}.json"]))
        for n, b_ in K.raw_files(SRC).items():
            self.assertEqual(made[n], b_, "ไฟล์ขาเข้าตรงทุกไบต์")
        self.assertEqual(data["folder"], CODE)

    def test_tag_desk_asks_again_when_tags_are_wrong(self):
        j = self.job(RT, PT, K.raw_files(SRC))
        for kw, word in ((dict(topics=("หุ้นไทย",)), "เรื่องอะไร"), (dict(words=("ตลาด",)), "กว้างเกินไป"),
                         (dict(who=("A, B",)), "ป้าย.ใคร"), (dict(nums=("3.3 ล้านบาร์เรล",)), "ตัวเลขอย่างเดียว"),
                         (dict(day="3 ธ.ค."), "YYYY-MM-DD"), (dict(who=[f"บริษัทที่{i}" for i in range(11)]), "ไม่เกิน 10 ชื่อ")):
            a = ans_t(**kw)
            a["record"]["ป้าย"]["เรื่องอะไร"] = list(kw.get("topics", ("กฎเกณฑ์และหน่วยงานกำกับ",)))
            K.T.refused(self, j.run("after", a), True, word)

    def test_tag_desk_takes_news_with_no_named_actor(self):
        made, _ = self.tagged(who=())
        self.assertEqual(json.loads(made[f"_ป้ายข่าว-{CODE}.json"])["ป้าย"]["ใคร"], [])

    def test_tag_desk_refuses_news_that_went_through_already(self):
        files = {**K.raw_files(SRC), "_เช็กซ้ำ-abc.json": b"{}"}
        K.T.refused(self, self.job(RT, PT, files).run("before"), False, "ผ่านการติดป้ายหรือการคัดมาแล้ว")

    # ---------------------------------------------------------------- 4.1ค เทียบเรื่องซ้ำ
    def test_compare_desk_shows_only_the_lines_whose_tags_or_words_match(self):
        sent = (K.SENT_HEAD + tline("aaaaaaaaaa", "กนง.คงดอกเบี้ย", T_BOT) + tline("bbbbbbbbbb", "ทองขึ้น 300", T_GOLD)
                + tline("cccccccccc", "ข่าวเก่าก่อนมีป้าย", None)
                + tline("dddddddddd", "เกินสองวัน", T_BOT, hours_ago=49) + tline("eeeeeeeeee", "ยังไม่ถึงสองวัน", T_GOLD, hours_ago=47))
        j, _ = self.cmp(sent)
        b = j.run("before")
        p = b["prompt"]
        self.assertIn("aaaaaaaaaa: กนง.คงดอกเบี้ย", p, "ใครตรง (แบงก์ชาติ = ธปท.)")
        self.assertIn("cccccccccc: ข่าวเก่าก่อนมีป้าย", p, "บรรทัดเก่าไม่มีป้าย ส่งไปทั้งหมด")
        self.assertNotIn("bbbbbbbbbb", p, "ข่าวทองไม่เกี่ยว")
        self.assertNotIn("dddddddddd", p, "เกิน 48 ชม. ไม่นับ")
        self.assertIn("เฉพาะ 2 ข่าว", p)
        self.assertIn("จากทั้งหมด 4 ข่าว", p, "47 ชม. ยังนับ (เก็บ 48 ชม.)")
        self.assertIn("ผู้ว่าการธนาคารกลางแถลงแผนงานปีหน้า 11 ข้อ วันนี้", p, "เหตุการณ์จากโต๊ะอ่านข่าว")
        self.assertEqual(b["attach"], [f"in/ข่าว/{K.card(SRC).name}"])

    def test_compare_desk_sends_what_the_old_check_desk_sent(self):
        j, made = self.cmp(K.SENT_HEAD + tline("aaaaaaaaaa", "กนง.คงดอกเบี้ย", T_BOT))
        j.run("before")
        a = ans_c()
        self.assertEqual(K.schema_errors(a, SC), [])
        res = j.run("after", a)
        self.assertEqual(res["port"], "ไม่ซ้ำ")
        out, data = j.deliver(res)
        # 4.1ก เช็กเรื่องซ้ำ เดิม กับข่าวเดียวกัน เหตุการณ์เดียวกัน
        jo = K.T.j1(self, SRC, sent=K.SENT_HEAD)
        self.jobs.append(jo)
        jo.run("before")
        old, odata = jo.deliver(jo.run("after", K.ans1(summary=ans_t()["record"]["เรื่องโดยย่อ"])))
        self.assertEqual(sorted(out), sorted(old), "ชื่อไฟล์ในชิ้นเหมือนเดิม (ไม่มี _ป้ายข่าว ไม่มี _data ของเครื่องรับงาน)")
        for n in out:
            if n.startswith("_เช็กซ้ำ-"):
                x, y = json.loads(out[n]), json.loads(old[n])
                x.pop("เวลาเช็ก"), y.pop("เวลาเช็ก")
                self.assertEqual(list(x.items()), list(y.items()))
            elif not n.startswith("ใบเช็กซ้ำ-"):
                self.assertEqual(out[n], old[n], n)
        self.assertEqual(data, odata)
        # Note: บรรทัดใหม่มีป้าย อ่านกลับได้ · บรรทัดเดิมอยู่
        note = j.note(K.SENT)
        self.assertIn("[aaaaaaaaaa]", note)
        last = note.rstrip("\n").splitlines()[-1]
        self.assertIn(f"[{CODE}]", last)
        self.assertIn(" :: ป้าย: ใคร=ธปท.,วิทัย รัตนากร | เรื่อง=กฎเกณฑ์และหน่วยงานกำกับ | เลข=11 | คำ=แผนงานปี 70,แก้หนี้ครัวเรือน", last)
        # 4.1ข รับชิ้นนี้ได้ไม่ต้องแก้
        j2 = K.T.j2(self, K.as_folder_piece(out, data))
        self.assertNotIn("error", j2.run("before"))

    def test_compare_desk_dup_stops_and_wrong_code_asks_again(self):
        j, _ = self.cmp(K.SENT_HEAD + tline("aaaaaaaaaa", "กนง.คงดอกเบี้ย", T_BOT) + tline("bbbbbbbbbb", "ทองขึ้น 300", T_GOLD),
                        result="")
        j.run("before")
        K.T.refused(self, j.run("after", ans_c("bbbbbbbbbb")), True, "รหัสจากรายการที่ยื่นให้")
        before = j.note(K.SENT)
        res = j.run("after", ans_c("aaaaaaaaaa"))
        self.assertEqual(res["port"], "ซ้ำ")
        self.assertEqual(j.note(K.SENT), before, "ข่าวซ้ำไม่จด")
        self.assertIn("🔁 ซ้ำ - |", j.note(K.RESULT))
        self.assertIn("เก็บ 48 ชั่วโมง", j.note(K.RESULT))

    def test_compare_desk_sends_all_when_nothing_matches_but_the_topic_is_there(self):
        sent = K.SENT_HEAD + tline("bbbbbbbbbb", "ทองขึ้น 300", T_GOLD) + tline("ffffffffff", "ทองลง", T_GOLD)
        j, _ = self.cmp(sent, who=("สมาคมค้าทองคำ",), topics=("ราคาทองและโลหะมีค่า",), nums=(), words=("ราคาขายออก",),
                        day=(datetime.now(K.TH) - timedelta(days=3)).strftime("%Y-%m-%d"))
        p = j.run("before")["prompt"]
        self.assertIn("ทั้งหมด 2 ข่าว", p, "ผิดสังเกต: ส่งทั้งหมด")
        self.assertIn("bbbbbbbbbb", p)
        self.assertIn("ffffffffff", p)

    def test_compare_desk_same_link_goes_to_dup_with_no_ai(self):
        """ANVIL ข้อ 267: ลิงก์เดียวกับข่าวที่ผ่านแล้ว → before ส่งผลเอง ทาง ซ้ำ · เครื่องรุ่นก่อนนั้น = หยุดแบบเดิม"""
        sent = K.SENT_HEAD + tline(CODE, "ข่าวนี้เอง", T_BOT)
        j, _ = self.cmp(sent, result="")
        b = j.run("before")
        self.assertEqual(sorted(b), ["result"])
        self.assertEqual(b["result"]["port"], "ซ้ำ")
        self.assertEqual(j.note(K.SENT), sent, "ข่าวซ้ำไม่จด")
        made, data = j.deliver(b["result"])
        self.assertEqual(data["folder"], CODE)
        self.assertFalse([n for n in made if n.startswith("_ป้ายข่าว-")], "ไฟล์ป้ายไม่ส่งต่อ")
        chk = json.loads(made[f"_เช็กซ้ำ-{CODE}.json"])
        self.assertEqual((chk["ซ้ำ"], chk["เรื่องเดียวกับ"], chk["ลิงก์เดียวกัน"]), (True, CODE, True))
        self.assertIn(f"| ลิงก์เดียวกับ {CODE} | {CODE}", j.note(K.RESULT))
        made, data = self.tagged()
        old = K.Job(RC, PC, K.as_folder_piece(made, data), {K.SENT: (sent, True)}, K.OLD_CAPS)
        self.jobs.append(old)
        K.T.refused(self, old.run("before"), False, "ผ่านเช็กซ้ำไปแล้ว")

    def test_compare_desk_needs_the_tag_file_of_this_news(self):
        files = K.raw_files(SRC)
        K.T.refused(self, self.job(RC, PC, files, {K.SENT: (K.SENT_HEAD, True)}).run("before"), False, "_ป้ายข่าว-")

    def test_result_table_from_4_1c_and_many_4_1b_jobs_merges_cleanly(self):
        """4.1ค จดแถวซ้ำ แล้วงาน 4.1ข สามงานอ่านตารางฉบับเดียวกันและส่งกลับทีละงาน: notes.merge ของ Server ได้แถวครบ หัวกระดาษเดียว
        (หัวกระดาษของ 4.1ค กับ 4.1ข ต้องตรงกันทุกตัวอักษร ไม่งั้นรวมแล้วเพี้ยน)"""
        j, _ = self.cmp(K.SENT_HEAD + tline("aaaaaaaaaa", "กนง.คงดอกเบี้ย", T_BOT), result="")
        j.run("before")
        self.assertEqual(j.run("after", ans_c("aaaaaaaaaa"))["port"], "ซ้ำ")
        base = j.note(K.RESULT)
        mine = []
        for src, scores in (("12860210", [4, 1, 4, 5, 1, 2, 5, 0]), ("12860189", [0, 0, 2, 1, 0, 0, 3, 0]),
                            ("12860148", [3, 3, 3, 3, 3, 3, 3, 0])):
            jc, _ = self.cmp(K.SENT_HEAD, src=src)
            jc.run("before")
            out, data = jc.deliver(jc.run("after", ans_c()))
            j2 = K.T.j2(self, K.as_folder_piece(out, data), result=base)
            j2.run("before")
            self.assertNotIn("error", j2.run("after", K.ans2(scores)))
            mine.append(j2.note(K.RESULT))
        cur = base
        for m in mine:
            cur = K.merge(base, m, cur)
        lines = cur.split("\n")
        self.assertEqual(sum(1 for ln in lines if ln.startswith("# ผลคัดข่าว v2")), 1)
        self.assertEqual(sum(1 for ln in lines if ln.startswith("กล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข")), 1)
        rows = [ln for ln in lines if ln.startswith("- ")]
        self.assertEqual(len(rows), 4, cur)
        self.assertEqual(rows[-1].split(" ")[3], "🔁", "แถวซ้ำเดิมอยู่ล่างสุด แถวใหม่ทั้งสามอยู่บน")
        head_end = lines.index(next(ln for ln in lines if ln.startswith("แต่ละบรรทัด:")))
        self.assertTrue(all(ln.startswith("- ") for ln in lines[head_end + 1:] if ln), "ไม่มีแถวไปอยู่ในหัวกระดาษ")


if __name__ == "__main__":
    unittest.main(verbosity=1)
