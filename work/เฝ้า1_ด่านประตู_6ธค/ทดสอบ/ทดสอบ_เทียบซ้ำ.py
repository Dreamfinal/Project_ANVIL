"""เทสต์กล่อง 4.1ค เทียบซ้ำ รุ่น 3 (อยู่หลัง 4.1ข · เลขข้อเหตุการณ์) แบบไม่เรียก AI · 7 ธ.ค. 2569

ข่าววิ่งตามสายจริง: 4.1ก ติดป้าย → 4.1ข News Value → 4.1ค เทียบซ้ำ (กติกาตัวจริงทั้งสามกล่อง · โฟลเดอร์งานแบบ worker)
เช็กว่า: ข่าวไม่ซ้ำเข้าตู้ด้วยชิ้นเดียวกับที่ 4.1ข ทำ (= ชิ้นที่เข้าตู้ในรุ่น 2.6) ตรงทุกไบต์ ไม่มี _ป้ายข่าว และค่า คิว ติดไปด้วย ·
ข่าวซ้ำ/ข่าวต่อเนื่องถูกเติมในใบคัดข่าว · เลขข้อ 1 = ซ้ำ · ข้อ 2 ขึ้นไป = ไม่นับ · ส่วนป้ายกลางตรงกับ 4.1ก
แผน: ../แผน_ย้ายเช็กซ้ำหลังด่าน.md
รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/เฝ้า1_ด่านประตู_6ธค/ทดสอบ/ทดสอบ_เทียบซ้ำ.py"
"""
import importlib
import json
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / "v2" / "A_คัดข่าว" / "ทดสอบ"))
sys.path.insert(0, str(H))
P = importlib.import_module("ทดสอบ_ป้ายข่าว")   # 4.1ก ติดป้าย: กติกา แบบฟอร์ม คำตอบปลอม
D = importlib.import_module("ทดสอบ_ด่านประตู")  # 4.1ข News Value: กติกา แบบฟอร์ม คำตอบปลอม
K = P.K                                           # โฟลเดอร์งานแบบ worker
from anvil import cabinet_rules  # noqa: E402

BOXF = H.parent / "ใหม่" / "4.1ค เทียบซ้ำ"
RC = BOXF / "เทียบซ้ำ.rules.py"
SC = json.loads((BOXF / "เทียบซ้ำ.schema.json").read_text(encoding="utf-8"))
PC = ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"]
SRC, CODE = P.SRC, P.CODE
LINE_V26 = "- ข่าวซ้ำ (4.1ค): ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว"


def ans_c(same="", new="", at=None, port=None) -> dict:
    at = (1 if same else 0) if at is None else at
    return {"record": {"เรื่องเดียวกับ": same, "ตรงกับเหตุการณ์ข้อ": at, "มีอะไรใหม่": new},
            "port": port or ("ซ้ำ" if same and not new and at == 1 else "ไม่ซ้ำ")}


def line(code: str, title: str, events: list | None, tag: str, hours_ago: float = 1) -> str:
    at = datetime.now(K.TH) - timedelta(hours=hours_ago)
    return (f"- {at:%Y-%m-%d %H:%M} [{code}] {title} :: เรื่องย่อของ {title}"
            + (f" :: เหตุการณ์: {' ; '.join(events)}" if events else "") + f" :: ป้าย: {tag}\n")


WRAP = line("aaaaaaaaaa", "สรุปตลาดวันนี้", ["ดัชนีหุ้นปิดลบ", "แบงก์ชาติแถลงแผนงานปี 70", "ทองขึ้น"], P.T_BOT)
OLDLINE = line("cccccccccc", "ข่าวเก่าไม่มีเหตุการณ์", None, P.T_BOT)


class C(unittest.TestCase):
    def setUp(self):
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def job(self, rules, ports, files, notes=None, caps=None) -> "K.Job":
        j = K.Job(rules, ports, files, notes or {}, caps)
        self.jobs.append(j)
        return j

    def judged(self, nv=None, src=SRC) -> tuple[dict, dict]:
        """4.1ก → 4.1ข: ชิ้นที่ 4.1ข ส่งทาง คิวข (คำตอบปลอมของเทสต์ 4.1ข)"""
        j1 = self.job(P.RT, P.PT, K.raw_files(src))
        j1.run("before")
        made1, data1 = j1.deliver(j1.run("after", P.ans_t()))
        j2 = self.job(D.RULES, D.PORTS, K.as_folder_piece(made1, data1), {"ลำดับเทรนด์": (D.TREND_NONE, False)})
        b2 = j2.run("before")
        self.assertNotIn("error", b2)
        r2 = j2.run("after", D.resolve(nv or D.ans(), D.pieces_of(b2["prompt"])))  # 4.1ข รุ่น 2.9: AI ตอบเลขท่อน
        self.assertIn(r2.get("port"), ("คิวก", "คิวข", "คิวรอ"), r2)
        return j2.deliver(r2)

    def cmp(self, sent: str, result: str | None = None, caps=None):
        made2, data2 = self.judged()
        notes = {K.SENT: (sent, True)}
        if result is not None:
            notes[K.RESULT] = (result, True)
        return self.job(RC, PC, K.as_folder_piece(made2, data2), notes, caps), made2, data2

    def after(self, j, a):
        self.assertEqual(K.schema_errors(a, SC), [], a)
        return j.run("after", a)

    # ------------------------------------------------------------------ ส่วนป้ายกลาง
    def test_the_shared_block_is_the_same_as_the_tag_desk(self):
        a, b = P.RT.read_text(encoding="utf-8"), RC.read_text(encoding="utf-8")
        cut = lambda s: s[s.index("# ==== ป้ายกลาง"):s.index("# ==== จบป้ายกลาง ====")]  # noqa: E731
        self.assertEqual(cut(a), cut(b))

    # ------------------------------------------------------------------ ชิ้นที่เข้าตู้
    def test_new_story_goes_to_the_cabinet_as_41b_made_it(self):
        j, made2, data2 = self.cmp(K.SENT_HEAD + WRAP)
        self.assertNotIn("error", j.run("before"))
        res = self.after(j, ans_c())
        self.assertEqual(res["port"], "ไม่ซ้ำ")
        made3, data3 = j.deliver(res)
        want = {n: b for n, b in made2.items() if not n.startswith("_ป้ายข่าว-")}
        self.assertEqual(sorted(made3), sorted(want), "ไม่มี _ป้ายข่าว ไม่มีไฟล์ของโต๊ะนี้ = ชิ้นที่เข้าตู้ในรุ่น 2.6")
        for n in want:
            self.assertEqual(made3[n], want[n], f"{n} ตรงทุกไบต์")
        self.assertEqual(data3, data2, "ค่าติดชิ้นงานของ 4.1ข (รวม คิว) ไปตู้ตามเดิม")
        topics, _ = cabinet_rules.read_note(D.QUEUE_NOTE)
        rx = [(t["rank"], cabinet_rules.matcher(t["words"])) for t in topics]
        self.assertEqual(cabinet_rules.rank_of(data3["values"]["คิว"], rx), 4, "ตู้เรียงได้ (QB2 · คิวข)")
        last = j.note(K.SENT).rstrip("\n").splitlines()[-1]
        self.assertIn(f"[{CODE}]", last)
        self.assertIn(" :: ป้าย: ใคร=ธปท.,วิทัย รัตนากร", last, "จดลง Note พร้อมป้าย")

    def test_side_event_match_is_not_a_dup_and_changes_nothing(self):
        j, made2, data2 = self.cmp(K.SENT_HEAD + WRAP, result="")
        j.run("before")
        res = self.after(j, ans_c("aaaaaaaaaa", at=2, port="ซ้ำ"))
        self.assertEqual(res["port"], "ไม่ซ้ำ")
        self.assertIn("เรื่องรองของข่าวนั้น", res.get("note", ""))
        made3, _ = j.deliver(res)
        self.assertEqual(made3, {n: b for n, b in made2.items() if not n.startswith("_ป้ายข่าว-")})
        self.assertNotIn("🔁", j.note(K.RESULT))

    def test_dup_on_event_1_stops_with_the_filled_sheet(self):
        j, made2, _ = self.cmp(K.SENT_HEAD + WRAP, result="")
        j.run("before")
        before = j.note(K.SENT)
        res = self.after(j, ans_c("aaaaaaaaaa"))
        self.assertEqual(res["port"], "ซ้ำ")
        made3, _ = j.deliver(res)
        self.assertEqual(j.note(K.SENT), before, "ข่าวซ้ำไม่จด")
        self.assertIn("🔁 ซ้ำ - |", j.note(K.RESULT))
        rec = json.loads(made3[f"_คัดข่าว-{CODE}.json"])
        self.assertEqual((rec["เรื่องเดียวกับ"], rec["มีอะไรใหม่"]), ("aaaaaaaaaa", ""))
        sheet = made3[f"ใบคะแนนข่าว-{CODE}.md"].decode("utf-8")
        self.assertNotIn(LINE_V26, sheet)
        self.assertIn("- ข่าวซ้ำ (4.1ค): เรื่องเดียวกับข่าว aaaaaaaaaa (สรุปตลาดวันนี้) · ไม่มีอะไรใหม่ → ซ้ำ ไม่ไปต่อ", sheet)
        self.assertTrue(json.loads(made3[f"_เช็กซ้ำ-{CODE}.json"])["ซ้ำ"])
        self.assertIn(f"ใบเช็กซ้ำ-{CODE}.md", made3)
        self.assertEqual(made3[f"ข่าวต้นทาง-{CODE}.md"], made2[f"ข่าวต้นทาง-{CODE}.md"])

    def test_follow_up_story_fills_the_two_fields_as_41b_used_to(self):
        j, made2, data2 = self.cmp(K.SENT_HEAD + WRAP)
        j.run("before")
        res = self.after(j, ans_c("aaaaaaaaaa", new="แบงก์ชาติประกาศตัวเลขเป้าหมายหนี้ครัวเรือนใหม่"))
        self.assertEqual(res["port"], "ไม่ซ้ำ")
        made3, data3 = j.deliver(res)
        rec2, rec3 = json.loads(made2[f"_คัดข่าว-{CODE}.json"]), json.loads(made3[f"_คัดข่าว-{CODE}.json"])
        self.assertEqual(list(rec3), list(rec2), "ลำดับช่องเดิม")
        self.assertEqual({k: v for k, v in rec3.items() if k not in ("เรื่องเดียวกับ", "มีอะไรใหม่")},
                         {k: v for k, v in rec2.items() if k not in ("เรื่องเดียวกับ", "มีอะไรใหม่")})
        self.assertEqual((rec3["เรื่องเดียวกับ"], rec3["มีอะไรใหม่"]), ("aaaaaaaaaa", "แบงก์ชาติประกาศตัวเลขเป้าหมายหนี้ครัวเรือนใหม่"))
        s2, s3 = made2[f"ใบคะแนนข่าว-{CODE}.md"].decode("utf-8"), made3[f"ใบคะแนนข่าว-{CODE}.md"].decode("utf-8")
        self.assertEqual(s3, s2.replace(LINE_V26, "- ข่าวซ้ำ (4.1ค): เรื่องเดียวกับข่าว aaaaaaaaaa (สรุปตลาดวันนี้) · "
                                                  "มีอะไรใหม่: แบงก์ชาติประกาศตัวเลขเป้าหมายหนี้ครัวเรือนใหม่"), "รูปบรรทัดแบบรุ่น 2.6")
        self.assertFalse([n for n in made3 if n.startswith(("_เช็กซ้ำ-", "ใบเช็กซ้ำ-", "_ป้ายข่าว-"))])
        self.assertEqual(data3, data2)

    # ------------------------------------------------------------------ รายการที่ยื่นให้ AI (เท่ารุ่น 2)
    def test_the_list_shows_only_matching_lines_with_event_numbers(self):
        gold = line("bbbbbbbbbb", "ทองขึ้น 300", ["ทองขึ้น 300 บาท"], P.T_GOLD)
        old = line("dddddddddd", "เกินสองวัน", ["x"], P.T_BOT, hours_ago=49)
        j, _, _ = self.cmp(K.SENT_HEAD + WRAP + gold + OLDLINE + old)
        b = j.run("before")
        p = b["prompt"]
        self.assertIn("aaaaaaaaaa: สรุปตลาดวันนี้ :: เรื่องย่อของ สรุปตลาดวันนี้ :: เหตุการณ์: (1) ดัชนีหุ้นปิดลบ ; "
                      "(2) แบงก์ชาติแถลงแผนงานปี 70 ; (3) ทองขึ้น", p)
        self.assertIn("cccccccccc: ข่าวเก่าไม่มีเหตุการณ์ :: เรื่องย่อของ ข่าวเก่าไม่มีเหตุการณ์ :: เหตุการณ์: (1) หัวข่าวและเรื่องโดยย่อ", p)
        self.assertNotIn("bbbbbbbbbb", p, "ข่าวทองไม่เกี่ยว")
        self.assertNotIn("dddddddddd", p, "เกิน 48 ชม.")
        self.assertEqual(b["attach"], [f"in/ข่าว/ข่าวต้นทาง-{CODE}.md"], "แนบใบข่าวของ 4.1ข (เนื้อเดียวกับใบข่าวเดิม)")

    def test_wrong_codes_and_event_numbers_ask_again(self):
        j, _, _ = self.cmp(K.SENT_HEAD + WRAP + OLDLINE)
        j.run("before")
        for a, word in ((ans_c("eeeeeeeeee"), "รหัสจากรายการที่ยื่นให้"), (ans_c("aaaaaaaaaa", at=4), "1–3"),
                        (ans_c("aaaaaaaaaa", at=0), "1–3"), (ans_c("cccccccccc", at=2), "1–1"), (ans_c("", at=1), "ต้องเป็น 0")):
            K.T.refused(self, j.run("after", a), True, word)
        bad = ans_c("aaaaaaaaaa")
        bad["record"]["ตรงกับเหตุการณ์ข้อ"] = True
        K.T.refused(self, j.run("after", bad), True, "จำนวนเต็ม")
        missing = ans_c("aaaaaaaaaa")
        del missing["record"]["ตรงกับเหตุการณ์ข้อ"]
        self.assertTrue(K.schema_errors(missing, SC))

    def test_same_link_goes_to_dup_with_no_ai(self):
        sent = K.SENT_HEAD + line(CODE, "ข่าวนี้เอง", ["ผู้ว่าการแถลง"], P.T_BOT)
        j, _, _ = self.cmp(sent, result="")
        b = j.run("before")
        self.assertEqual(sorted(b), ["result"])
        self.assertEqual(b["result"]["port"], "ซ้ำ")
        made3, data3 = j.deliver(b["result"])
        self.assertEqual(data3["folder"], CODE)
        self.assertTrue(json.loads(made3[f"_เช็กซ้ำ-{CODE}.json"])["ลิงก์เดียวกัน"])
        self.assertIn("ลิงก์เดียวกับข่าว", made3[f"ใบคะแนนข่าว-{CODE}.md"].decode("utf-8"))
        self.assertEqual(j.note(K.SENT), sent)

    # ------------------------------------------------------------------ ขาเข้าผิด = หยุด ไม่เรียก AI
    def test_refuses_news_that_did_not_go_through_41b(self):
        j1 = self.job(P.RT, P.PT, K.raw_files(SRC))
        j1.run("before")
        made1, data1 = j1.deliver(j1.run("after", P.ans_t()))
        j = self.job(RC, PC, K.as_folder_piece(made1, data1), {K.SENT: (K.SENT_HEAD, True)})
        K.T.refused(self, j.run("before"), False, "อยู่หลัง", "4.1ข")

    def test_refuses_news_that_41b_threw_away(self):
        made2, data2 = self.judged()
        rec = json.loads(made2[f"_คัดข่าว-{CODE}.json"])
        rec.update({"ผ่าน": False, "บัตรคิว": "ทิ้ง"})
        made2[f"_คัดข่าว-{CODE}.json"] = json.dumps(rec, ensure_ascii=False).encode("utf-8")
        j = self.job(RC, PC, K.as_folder_piece(made2, data2), {K.SENT: (K.SENT_HEAD, True)})
        K.T.refused(self, j.run("before"), False, "ไม่ใช่ข่าวที่ได้บัตรคิว")

    def test_result_table_rows_of_both_boxes_merge(self):
        """4.1ข จด ✅ แล้ว 4.1ค จด 🔁 ในตารางเดียวกัน: notes.merge ของ Server ได้แถวครบ หัวกระดาษเดียว
        (ตารางเริ่มที่หัวกระดาษ แบบที่ ชุด147.py รัน ล้างไว้ทุกรอบ และ Note จริงมีหัวกระดาษอยู่แล้ว)"""
        base = ("# ผลคัดข่าว v2\n\nกล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ 48 ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด\n\n"
                "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด\n")
        j2 = self.job(D.RULES, D.PORTS, D.files(), {"ลำดับเทรนด์": (D.TREND_NONE, False), K.RESULT: (base, True)})
        b2 = j2.run("before")
        self.assertNotIn("error", j2.run("after", D.resolve(D.ans(โดดเด่น=True, ความสนใจของคน=True), D.pieces_of(b2["prompt"]))))
        mine2 = j2.note(K.RESULT)
        j, _, _ = self.cmp(K.SENT_HEAD + WRAP, result=base)
        j.run("before")
        self.assertEqual(self.after(j, ans_c("aaaaaaaaaa"))["port"], "ซ้ำ")
        cur = K.merge(base, j.note(K.RESULT), K.merge(base, mine2, base))
        lines = cur.split("\n")
        self.assertEqual(sum(1 for ln in lines if ln.startswith("# ผลคัดข่าว v2")), 1, cur)
        rows = [ln for ln in lines if ln.startswith("- ")]
        self.assertEqual(len(rows), 2, cur)
        self.assertEqual(sorted(r.split(" ")[3] for r in rows), ["✅", "🔁"])


if __name__ == "__main__":
    unittest.main(verbosity=1, defaultTest="C")
