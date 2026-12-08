"""Phase 4 step 1: the control panel format, checking it, and building "AGENTS.md ที่ใช้จริง"."""

import os
import random
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from anvil.fakepanel import generate  # noqa: E402
from anvil.panel import END_HEADING, MAX_CONTROLS, PRIORITY_LINE, Builder, PanelError, build, check_panel, roll  # noqa: E402

MD = "# หน้าที่\nหาข่าวจาก CNN\nเขียนสรุป\n\n# ขั้นตอน\n1. ค้น\n\n## ย่อย\nรายละเอียด\n\n# ข้อห้าม\nห้ามเดา\n"


def panel(*controls):
    return {"schema": "anvil-panel/1", "controls": list(controls)}


def values(**v):
    return {"schema": "anvil-panel-values/1", "values": v}


SWITCH = {"id": "src", "type": "switch", "name": "แหล่งข่าว", "default": False,
          "off": {"text": "หาข่าวจาก CNN"}, "on": {"text": "หาข่าวจาก Bloomberg"}, "place": {"replace": "หาข่าวจาก CNN"}}


class BuildTests(unittest.TestCase):
    def test_original_is_untouched_without_values(self):
        b = build(MD, panel(SWITCH), None)
        self.assertEqual(b["text"], MD, "default = the original text")
        self.assertEqual(b["marks"], [[2, 2]], "the replaced line is marked as coming from the panel")

    def test_replace_switch(self):
        b = build(MD, panel(SWITCH), values(src=True))
        self.assertIn("หาข่าวจาก Bloomberg\nเขียนสรุป", b["text"])
        self.assertNotIn("CNN", b["text"])
        self.assertEqual(MD, "# หน้าที่\nหาข่าวจาก CNN\nเขียนสรุป\n\n# ขั้นตอน\n1. ค้น\n\n## ย่อย\nรายละเอียด\n\n# ข้อห้าม\nห้ามเดา\n")

    def test_every_type_and_place(self):
        b = build(MD, panel(
            {"id": "fresh", "type": "steps", "name": "ความสด", "default": "1 วัน", "place": {"under": "ขั้นตอน"},
             "options": [{"label": "1 ชม.", "text": "ข่าวไม่เกิน 1 ชั่วโมง"}, {"label": "1 วัน", "text": "ข่าวไม่เกิน 1 วัน"}]},
            {"id": "n", "type": "number", "name": "จำนวน", "min": 1, "max": 50, "default": 5, "text": "หาข่าว {ค่า} ข่าว"},
            {"id": "lang", "type": "select", "name": "ภาษา", "group": "ภาษา", "default": "ไทย",
             "options": [{"label": "ไทย", "text": "เขียนภาษาไทย"}, {"label": "อังกฤษ", "text": "เขียนภาษาอังกฤษ"}]},
            {"id": "cats", "type": "multi", "name": "หมวด", "default": [],
             "options": [{"label": "การเมือง", "text": "รวมข่าวการเมือง"}, {"label": "กีฬา", "text": "รวมข่าวกีฬา"}]},
            {"id": "kw", "type": "text", "name": "คำค้น", "default": "", "text": "เน้นคำว่า {ค่า}", "place": {"under": "# หน้าที่"}},
        ), values(fresh="1 ชม.", n=12.0, cats=["กีฬา", "การเมือง"], kw="ทองคำ"))
        t = b["text"]
        self.assertIn("1. ค้น\n- ข่าวไม่เกิน 1 ชั่วโมง\n\n## ย่อย", t, "under a heading: its own text, before sub-headings")
        self.assertIn("เขียนสรุป\n- เน้นคำว่า ทองคำ\n", t)
        self.assertTrue(t.endswith(f"# {END_HEADING}\n{PRIORITY_LINE}\n## ทั่วไป\n- หาข่าว 12 ข่าว\n- รวมข่าวการเมือง\n- รวมข่าวกีฬา\n\n"
                                   "## ภาษา\n- เขียนภาษาไทย\n"), t)
        lines = t.split("\n")
        marked = [lines[i - 1] for a, z in b["marks"] for i in range(a, z + 1)]
        self.assertIn("- ข่าวไม่เกิน 1 ชั่วโมง", marked)
        self.assertNotIn("ห้ามเดา", marked, "original lines are not marked")
        self.assertEqual(b["problems"], {})

    def test_empty_text_field_keeps_the_original(self):
        c = {"id": "kw", "type": "text", "name": "คำค้น", "default": "", "text": "หาข่าว {ค่า}", "place": {"replace": "หาข่าวจาก CNN"}}
        self.assertEqual(build(MD, panel(c), values())["text"], MD)
        self.assertIn("หาข่าว Reuters", build(MD, panel(c), values(kw="Reuters"))["text"])

    def test_problems_leave_the_control_out(self):
        b = build(MD, panel(
            {**SWITCH, "id": "a", "place": {"replace": "ไม่มีในไฟล์"}},
            {**SWITCH, "id": "b", "place": {"under": "ไม่มีหัวข้อนี้"}},
            {**SWITCH, "id": "c", "default": "yes"},
            {"id": "d", "type": "knob3d", "name": "ชนิดใหม่"},
            {**SWITCH, "id": "a"},
            {**SWITCH, "id": "e"},
        ), values(e="เปิด"))
        self.assertEqual(set(b["problems"]), {"a", "b", "c", "e"}, b["problems"])
        self.assertIn("หาข้อความเดิมไม่เจอ", b["problems"]["a"])
        self.assertIn("รหัสปุ่ม (id) ซ้ำ", check_panel(panel({**SWITCH, "id": "x"}, {**SWITCH, "id": "x"}))["problems"]["x"])
        self.assertIn("ใช้ค่าเริ่มต้นแทน", b["problems"]["e"])
        self.assertEqual(b["unsupported"], [{"id": "d", "name": "ชนิดใหม่", "type": "knob3d"}], "unknown types are listed, not errors")
        self.assertEqual(b["text"], MD, "e falls back to its default (off = the original)")

    def test_whole_line_match_first_and_no_double_replace(self):
        md = "ข้อความเดิมของปุ่ม 10\nข้อความเดิมของปุ่ม 1\n"
        sw = lambda cid, line, on: {"id": cid, "type": "switch", "name": cid, "default": True,  # noqa: E731
                                    "off": {"text": line}, "on": {"text": on}, "place": {"replace": line}}
        b = build(md, panel(sw("p1", "ข้อความเดิมของปุ่ม 1", "หนึ่ง"), sw("p10", "ข้อความเดิมของปุ่ม 10", "สิบ")))
        self.assertEqual(b["text"], "สิบ\nหนึ่ง\n")
        b = build("ก\n", panel(sw("x", "ก", "ข"), sw("y", "ก", "ค")))
        self.assertEqual((b["text"], list(b["problems"])), ("ข\n", ["y"]), "a place is replaced once")

    def test_same_values_same_text(self):
        md, c, v = generate(400)
        self.assertEqual(build(md, c, v)["text"], build(md, c, v)["text"])

    def test_limits(self):
        with self.assertRaises(PanelError):
            check_panel({"controls": []})
        with self.assertRaises(PanelError):
            check_panel(panel(*[{**SWITCH, "id": str(i)} for i in range(MAX_CONTROLS + 1)]))
        with self.assertRaises(PanelError):
            check_panel(panel(), size=21 * 1024 * 1024)


class OffAndOrderTests(unittest.TestCase):
    """Owner 10 Nov 2026: every card can be switched off · groups sorted by importance, top first."""
    CTRLS = (
        SWITCH,
        {"id": "n", "type": "number", "name": "จำนวน", "group": "ก", "min": 1, "max": 50, "default": 5, "text": "หาข่าว {ค่า} ข่าว"},
        {"id": "tone", "type": "steps", "name": "น้ำเสียง", "group": "ข", "default": "กลาง",
         "options": [{"label": "สุภาพ", "text": "เขียนสุภาพ"}, {"label": "กลาง", "text": "เขียนกลางๆ"}]},
        {"id": "luck", "type": "chance", "name": "แทรกมุก", "group": "ข", "default": 100, "hit": {"text": "แทรกมุก 1 มุก"}, "miss": {"text": ""}},
    )

    def test_off_controls_add_nothing_and_keep_the_original(self):
        on = build(MD, panel(*self.CTRLS), values(src=True, n=9))
        self.assertIn("หาข่าวจาก Bloomberg", on["text"])
        self.assertIn("- หาข่าว 9 ข่าว", on["text"])
        b = Builder(MD, panel(*self.CTRLS))
        off = b.build({**values(src=True, n=9), "off": ["src", "n", "luck"]})
        t = off["text"]
        self.assertIn("หาข่าวจาก CNN\n", t, "a replacing control switched off leaves the original text")
        self.assertNotIn("Bloomberg", t)
        self.assertNotIn("หาข่าว 9", t)
        self.assertNotIn("⟦สุ่ม", t, "a random control switched off is not rolled")
        self.assertEqual(roll(off)[0].count("มุก"), 0)
        self.assertEqual(off["values"]["n"], 9, "the value is kept for when it is switched on again")
        self.assertEqual(sorted(off["off"]), ["luck", "n", "src"])
        self.assertNotIn(PRIORITY_LINE, t, "only one group left in the end section: no priority line")
        back = b.build(values(src=True, n=9))  # the same Builder: switched on again
        self.assertEqual(back["text"], on["text"])
        self.assertIn("แทรกมุก 1 มุก", roll(back)[0])
        everything_off = b.build({**values(), "off": [c["id"] for c in self.CTRLS]})
        self.assertEqual(everything_off["text"], MD, "every card off = the original AGENTS.md")

    def test_group_order_is_the_priority(self):
        doc = panel(*self.CTRLS)
        t = build(MD, doc, values())["text"]
        self.assertLess(t.index("## ก"), t.index("## ข"))
        self.assertIn(f"# {END_HEADING}\n{PRIORITY_LINE}", t)
        t2 = build(MD, {**doc, "group_order": ["ข", "ก"]}, values())["text"]
        self.assertLess(t2.index("## ข"), t2.index("## ก"), "the group moved up comes first")
        self.assertEqual(sorted(t2.split("\n")), sorted(t.split("\n")), "same lines, only the order changes")


class PauseAndClashTests(unittest.TestCase):
    """Phase 7 item 204 (owner 28 Nov 2026): a whole skill (group) can be paused · two skills that give opposite
    instructions are found from the panel's clash rules."""
    MISSING = {"id": "missing", "type": "select", "name": "เมื่อข้อมูลขาด", "group": "ตรวจข้อเท็จจริง", "default": "หยุดรอ",
               "options": [{"label": "หยุดรอ", "text": "ข้อมูลขาดให้หยุดรอ"}, {"label": "ทำเครื่องหมาย", "text": "ข้อมูลขาดให้ทำเครื่องหมายแล้วไปต่อ"}]}
    ASSUME = {"id": "assume", "type": "switch", "name": "ตั้งสมมติฐาน", "group": "ร่างเร็ว", "default": True,
              "on": {"text": "ข้อมูลขาดให้ตั้งสมมติฐานแล้วร่างต่อ"}, "off": {"text": ""}}
    READERS = {"id": "readers", "type": "multi", "name": "ผู้อ่าน", "group": "ร่างเร็ว", "default": [],
               "options": [{"label": "นักลงทุน", "text": "เขียนให้นักลงทุน"}, {"label": "คนทั่วไป", "text": "เขียนให้คนทั่วไป"}]}
    RULE = {"id": "k1", "a": {"control": "missing", "values": ["หยุดรอ"]}, "b": {"control": "assume", "values": [True]},
            "why": "ข้อมูลขาด: ข้างหนึ่งให้หยุด อีกข้างให้ร่างต่อ"}

    def doc(self, *rules):
        return {**panel(SWITCH, self.MISSING, self.ASSUME, self.READERS), "clashes": list(rules)}

    def test_pausing_a_skill_is_every_card_of_it_off(self):
        b = Builder(MD, self.doc())
        on = b.build(values())
        self.assertIn("ข้อมูลขาดให้ตั้งสมมติฐาน", on["text"])
        paused = b.build({**values(readers=["นักลงทุน"]), "paused": ["ร่างเร็ว"]})
        self.assertNotIn("ตั้งสมมติฐาน", paused["text"])
        self.assertNotIn("นักลงทุน", paused["text"])
        self.assertIn("ข้อมูลขาดให้หยุดรอ", paused["text"], "the other skill stays")
        self.assertEqual(paused["paused"], ["ร่างเร็ว"])
        self.assertEqual(paused["values"]["readers"], ["นักลงทุน"], "values are kept for when the skill is used again")
        self.assertEqual(paused["off"], [], "a paused skill does not switch its cards off one by one")
        back = b.build({**values(readers=["นักลงทุน"]), "off": ["readers"]})
        self.assertNotIn("นักลงทุน", back["text"], "a card switched off stays off when its skill is used again")
        self.assertIn("ตั้งสมมติฐาน", back["text"])
        self.assertEqual(build(MD, self.doc(), {**values(), "paused": ["ไม่มีสกิลนี้"]})["text"], on["text"])

    def test_a_paused_skill_that_replaces_text_gives_the_original_back(self):
        src = {**SWITCH, "group": "แหล่ง"}
        b = build(MD, panel(src), {**values(src=True), "paused": ["แหล่ง"]})
        self.assertIn("หาข่าวจาก CNN\n", b["text"])
        self.assertNotIn("Bloomberg", b["text"])

    def test_a_rule_holds_only_while_both_sides_have_their_values(self):
        b = Builder(MD, self.doc(self.RULE))
        self.assertEqual(b.build(values())["clashes"], ["k1"])
        self.assertEqual(b.build(values(missing="ทำเครื่องหมาย"))["clashes"], [])
        self.assertEqual(b.build(values(assume=False))["clashes"], [])
        self.assertEqual(b.build({**values(), "off": ["assume"]})["clashes"], [], "a card switched off says nothing")
        self.assertEqual(b.build({**values(), "paused": ["ร่างเร็ว"]})["clashes"], [], "nor does a paused skill")
        self.assertEqual(b.build(values(), summary=True)["clashes"], ["k1"], "the summary says it too")
        multi = {"id": "k2", "a": {"control": "readers", "values": ["นักลงทุน"]}, "b": {"control": "missing", "values": ["หยุดรอ"]},
                 "why": "ทดสอบ"}
        m = Builder(MD, self.doc(multi))
        self.assertEqual(m.build(values(readers=["คนทั่วไป"]))["clashes"], [])
        self.assertEqual(m.build(values(readers=["คนทั่วไป", "นักลงทุน"]))["clashes"], ["k2"], "one chosen option is enough")

    def test_rules_that_cannot_be_checked_are_refused_with_why(self):
        bad = [
            {**self.RULE, "id": "no-control", "a": {"control": "nope", "values": ["หยุดรอ"]}},
            {**self.RULE, "id": "bad-value", "a": {"control": "missing", "values": ["หยุด"]}},
            {**self.RULE, "id": "one-not-true", "b": {"control": "assume", "values": [1]}},
            {**self.RULE, "id": "same", "b": {"control": "missing", "values": ["ทำเครื่องหมาย"]}},
            {**self.RULE, "id": "no-why", "why": " "},
            {**self.RULE, "id": "extra", "level": "แรง"},
            {**self.RULE, "id": "empty", "a": {"control": "missing", "values": []}},
            {**self.RULE, "id": "k1"},
            {**self.RULE, "id": "k1"},
        ]
        checked = check_panel(self.doc(*bad))
        self.assertEqual([r["id"] for r in checked["_clashes"]], ["k1"], "only the first good rule is used")
        cp = checked["clash_problems"]
        self.assertIn("ไม่มีปุ่ม nope", cp["กฎ no-control"])
        self.assertIn("ไม่มีค่า", cp["กฎ bad-value"])
        self.assertIn("ไม่มีค่า 1", cp["กฎ one-not-true"])
        self.assertIn("สองปุ่มที่ต่างกัน", cp["กฎ same"])
        self.assertIn("เหตุผล", cp["กฎ no-why"])
        self.assertIn("เท่านั้น", cp["กฎ extra"])
        self.assertIn("อย่างน้อย 1 ค่า", cp["กฎ empty"])
        self.assertEqual(cp["กฎ k1"], "รหัสกฎซ้ำ")
        number = {"id": "n", "type": "number", "name": "จำนวน", "min": 1, "max": 9, "default": 3, "text": "หา {ค่า} ข่าว"}
        rule_n = {**self.RULE, "a": {"control": "n", "values": [3]}}
        self.assertIn("ตั้งกฎขัดกันไม่ได้", check_panel({**panel(number, self.ASSUME), "clashes": [rule_n]})["clash_problems"]["กฎ k1"])
        self.assertEqual(check_panel({**panel(), "clashes": {"k1": 1}})["clash_problems"], {"กฎขัดกัน": "clashes ต้องเป็นรายการ"})
        self.assertEqual(check_panel(panel(SWITCH))["clash_problems"], {}, "a panel without rules has no rule problems")
        b = build(MD, self.doc(*bad), values())
        self.assertEqual(b["clashes"], ["k1"])
        self.assertEqual(b["clash_problems"], cp)


class RollTests(unittest.TestCase):
    CRYPTO ={"id": "crypto", "type": "chance", "name": "ข่าวคริปโต", "default": 30,
              "hit": {"text": "หาข่าวคริปโต"}, "miss": {"text": ""}}
    TONE = {"id": "tone", "type": "weighted", "name": "โทน", "options": [
        {"label": "จริงจัง", "text": "เขียนจริงจัง", "weight": 50}, {"label": "ขำ", "text": "เขียนขำๆ", "weight": 20}]}

    def test_slots_are_left_for_the_worker(self):
        b = build(MD, panel(self.CRYPTO, self.TONE))
        self.assertIn("⟦สุ่ม:0⟧", b["text"])
        self.assertEqual([s["control"] for s in b["slots"]], ["crypto", "tone"])

    def test_chance_is_close_to_what_was_set_and_misses_disappear(self):
        b = build(MD, panel(self.CRYPTO), values(crypto=30))
        rng = random.Random(3)
        hits = 0
        for _ in range(1000):
            text, r = roll(b, rng)
            self.assertNotIn("⟦สุ่ม", text)
            if r["crypto"] == "ติด":
                hits += 1
                self.assertIn("- หาข่าวคริปโต", text)
            else:
                self.assertNotIn("คริปโต", text, "the agent never sees the option it did not get")
                self.assertNotIn("\n- \n", text, "an empty result leaves no empty line")
        self.assertLess(abs(hits - 300), 50, hits)
        self.assertEqual(roll(build(MD, panel(self.CRYPTO), values(crypto=0)))[1], {"crypto": "ไม่ติด"})
        self.assertEqual(roll(build(MD, panel(self.CRYPTO), values(crypto=100)))[1], {"crypto": "ติด"})

    def test_weighted(self):
        b = build(MD, panel(self.TONE), values(tone={"จริงจัง": 80, "ขำ": 20}))
        rng = random.Random(5)
        got = [roll(b, rng)[1]["tone"] for _ in range(1000)]
        self.assertLess(abs(got.count("จริงจัง") - 800), 50)
        only = build(MD, panel(self.TONE), values(tone={"จริงจัง": 0, "ขำ": 5}))
        self.assertEqual({roll(only, rng)[1]["tone"] for _ in range(50)}, {"ขำ"}, "weight 0 never comes up")


class ReceiptTests(unittest.TestCase):
    """Step 3: the read receipt checks at least one line the panel put in, in the text as rolled for the job."""

    def test_rolled_text_knows_its_panel_lines(self):
        from anvil.panel import roll_full
        md = "\n".join(f"บรรทัดเดิม {i}" for i in range(1, 31)) + "\n"
        c = [{"id": "x", "type": "chance", "name": "สุ่ม", "default": 0, "hit": {"text": "ติด"}, "miss": {"text": ""}},
             {"id": "n", "type": "number", "name": "จำนวน", "min": 1, "max": 9, "default": 3, "text": "ทำ {ค่า} ชิ้น"}]
        text, rolls, marked = roll_full(build(md, panel(*c)), random.Random(1))
        lines = text.split("\n")
        self.assertEqual(rolls, {"x": "ไม่ติด"})
        self.assertIn("- ทำ 3 ชิ้น", [lines[i - 1] for i in marked], "line numbers follow the removed miss line")
        self.assertTrue(all(not lines[i - 1].startswith("บรรทัดเดิม") for i in marked))

    def test_receipt_takes_a_panel_line(self):
        from anvil.worker import md_lines, pick_check_lines
        lines = md_lines("\n".join(f"บรรทัด {i}" for i in range(1, 61)))
        rng = random.Random(9)
        for _ in range(200):
            got = pick_check_lines(lines, rng, prefer={42})
            self.assertIn(42, got)
            self.assertEqual(len(got), 3)
        self.assertEqual(len(pick_check_lines(lines, rng)), 3, "no panel: as before")


class AnalysisTests(unittest.TestCase):
    """Step 4: cutting AGENTS.md into parts, checking what the AI wrote, putting the parts together."""

    def test_parts_follow_headings_and_size(self):
        from anvil.panel import split_parts
        self.assertEqual(split_parts(MD), [(1, 12)], "a short file is one part")
        md = "# ก\n" + "ข" * 50 + "\n# ค\n" + "ง" * 50 + "\n# จ\n" + "ฉ" * 50 + "\n"
        self.assertEqual(split_parts(md, max_chars=120), [(1, 4), (5, 6)], "whole sections together up to the size")
        long = "# ยาว\n" + "\n".join("ล" * 40 for _ in range(10)) + "\n"
        parts = split_parts(long, max_chars=100)
        self.assertEqual((parts[0][0], parts[-1][1]), (1, 11), "a long section is cut by lines, nothing lost")
        self.assertTrue(all(b >= a for a, b in parts))
        self.assertEqual(split_parts(""), [])

    def test_ai_lists_are_checked_against_the_original(self):
        from anvil.panel import check_analysis
        sw = {**SWITCH, "help": "เปิด = หาจาก Bloomberg · ปิด = หาจาก CNN"}
        self.assertEqual(check_analysis(panel(sw), MD), [])
        bad = check_analysis(panel({**sw, "place": {"replace": "หาข่าวจาก BBC"}},
                                   {**sw, "id": "u", "place": {"under": "ไม่มีหัวข้อนี้"}},
                                   {**sw, "id": "x", "default": "yes"}), MD)
        self.assertEqual(len(bad), 3, bad)
        self.assertTrue(check_analysis({"hello": 1}, MD), "not a panel at all")
        # names and help are for the owner (8 Nov 2026)
        owner = check_analysis(panel({**sw, "name": "ห้ามใช้ CNN"}, {**SWITCH, "id": "h"}), MD)
        self.assertEqual(len(owner), 2, owner)
        self.assertTrue(any("คำปฏิเสธ" in b for b in owner) and any("เปิด =" in b for b in owner))

    def test_review_is_checked_and_applied(self):
        from anvil.panel import apply_review, check_review
        a, b = {**SWITCH, "group": "เดิม"}, {**SWITCH, "id": "b", "group": "เดิม", "on": {"text": "x", "example": "ex"}}
        ok = [{"id": "src", "action": "remove", "why": "ซ้ำกับ b"},
              {"id": "b", "action": "keep", "name": "แหล่งข่าวหลัก", "group": "แหล่งข่าว", "help": "เปิด = Bloomberg · ปิด = CNN"}]
        self.assertEqual(check_review(ok, [a, b]), [])
        self.assertTrue(check_review(ok[1:], [a, b]), "every control must be decided")
        self.assertTrue(check_review([ok[0], {**ok[1], "name": "ไม่ใช้ CNN"}], [a, b]), "negative names are refused")
        out, summary = apply_review(panel(a, b), ok)
        self.assertEqual([c["id"] for c in out["controls"]], ["b"])
        self.assertEqual((out["controls"][0]["name"], out["controls"][0]["group"], out["controls"][0]["on"]["example"]),
                         ("แหล่งข่าวหลัก", "แหล่งข่าว", "ex"), "texts and examples are untouched")
        self.assertEqual(summary["removed"], [{"id": "src", "name": SWITCH["name"], "why": "ซ้ำกับ b"}])

    def test_parts_merge_with_unique_ids(self):
        from anvil.panel import merge_parts
        m = merge_parts([{"controls": [{"id": "a"}, {"id": "b"}]}, {"controls": [{"id": "a"}, {"id": "a"}]}, None])
        self.assertEqual([c["id"] for c in m["controls"]], ["a", "b", "a-2", "a-3"])


class ExampleTests(unittest.TestCase):
    """Examples per value (owner 8 Nov 2026: "ถ้าเปิด ตัวอย่างเป็นยังไง ถ้าปิดละ" — for people and for the AI):
    the example of the value in use goes into AGENTS.md right after the control's text, quoted."""

    def heads(self, text):
        from anvil.panel import HEADING
        return [ln for ln in text.split("\n") if HEADING.match(ln)]

    def test_switch_example_follows_its_text_and_never_makes_a_heading(self):
        from anvil.panel import EXAMPLE_HEAD
        sw = {**SWITCH, "on": {"text": "หาข่าวจาก Bloomberg", "example": "# พาดหัว Bloomberg\nเนื้อข่าว"},
              "off": {"text": "หาข่าวจาก CNN", "example": "เนื้อข่าวจาก CNN"}}
        on = build(MD, panel(sw), values(src=True))
        self.assertIn(f"หาข่าวจาก Bloomberg\n{EXAMPLE_HEAD}\n> # พาดหัว Bloomberg\n> เนื้อข่าว\n", on["text"])
        self.assertEqual(self.heads(on["text"]), self.heads(MD), "an example line is quoted, never a heading")
        self.assertNotIn("CNN", on["text"], "only the example of the value in use")
        off = build(MD, panel(sw), values(src=False))
        self.assertIn("> เนื้อข่าวจาก CNN", off["text"])
        self.assertTrue(any(a <= 3 <= z for a, z in off["marks"]), "the example lines are panel lines")

    def test_number_uses_the_nearest_example(self):
        n = {"id": "n", "type": "number", "name": "จำนวน", "default": 3, "min": 1, "max": 10, "text": "หา {ค่า} ข่าว",
             "place": {"under": "ขั้นตอน"}, "examples": [{"at": 1, "text": "ข่าวเดียว"}, {"at": 10, "text": "สิบข่าว"}]}
        self.assertIn("> ข่าวเดียว", build(MD, panel(n), values(n=3))["text"])
        self.assertIn("> สิบข่าว", build(MD, panel(n), values(n=8))["text"])
        self.assertIn("- หา 8 ข่าว\n  ตัวอย่างผลที่ต้องการ", build(MD, panel(n), values(n=8))["text"])

    def test_snippet_inside_a_line_keeps_the_example_on_that_line(self):
        sel = {"id": "s", "type": "select", "name": "งาน", "default": "ข่าว", "place": {"replace": "ข่าว"},
               "options": [{"label": "ข่าว", "text": "ข่าว"}, {"label": "บทความ", "text": "บทความ", "example": "ย่อหน้าแรก\nย่อหน้าสอง"}]}
        out = build(MD, panel(sel), values(s="บทความ"))["text"]
        self.assertEqual(out.count("\n"), MD.count("\n"), "no line added inside the sentence")
        self.assertIn("หาบทความ (ตัวอย่างผลที่ต้องการ", out)
        self.assertIn("ย่อหน้าแรก / ย่อหน้าสอง)จาก CNN", out)

    def test_random_results_carry_their_example(self):
        ch = {"id": "c", "type": "chance", "name": "คำคม", "default": 100, "place": {"under": "ข้อห้าม"},
              "hit": {"text": "ปิดท้ายด้วยคำคม", "example": "ฝนไม่ตก ฟ้าไม่ร้อง"}, "miss": {"text": ""}}
        text, res = roll(build(MD, panel(ch)), random.Random(1))
        self.assertEqual(res, {"c": "ติด"})
        self.assertIn("- ปิดท้ายด้วยคำคม\n  ตัวอย่างผลที่ต้องการ", text)
        self.assertIn("  > ฝนไม่ตก ฟ้าไม่ร้อง", text)

    def test_example_alone_and_bad_examples(self):
        sw = {"id": "e", "type": "switch", "name": "ท้าย", "default": False, "on": {"text": "x"},
              "off": {"text": "", "example": "ไม่มีอะไรเพิ่ม"}}
        out = build(MD, panel(sw))["text"]
        self.assertIn("- ตัวอย่างผลที่ต้องการ", out, "an example with no text still reaches the agent")
        bad = {**SWITCH, "on": {"text": "x", "example": 5}}
        self.assertIn("ตัวอย่าง", check_panel(panel(bad))["problems"]["src"])
        badn = {"id": "n", "type": "number", "name": "n", "default": 1, "min": 1, "max": 2, "text": "{ค่า}", "examples": [{"at": "x"}]}
        self.assertIn("n", check_panel(panel(badn))["problems"])


class SpeedTests(unittest.TestCase):
    """Section 7: the server builds the panel after every change; it must stay fast with thousands of controls."""

    def test_5000_controls(self):
        md, c, v = generate(5000)
        chk = check_panel(c)
        t = time.perf_counter()
        b = build(md, c, v, checked=chk)
        took = time.perf_counter() - t
        self.assertEqual((b["count"], b["problems"]), (5000, {}))
        self.assertLess(took, 0.5, f"{took:.2f}s")
        t = time.perf_counter()
        roll(b)
        self.assertLess(time.perf_counter() - t, 0.2)

    def test_summary_matches_the_full_build(self):
        """the panel screen without its preview asks for a summary: same problems, same length, much faster"""
        for n, seed in ((400, 1), (5000, 2)):
            md, c, v = generate(n, seed=seed)
            v["values"]["c00003"] = "ไม่ใช่ตัวเลข"  # a bad value: a problem in both
            chk = check_panel(c)
            full, short = build(md, c, v, checked=chk), build(md, c, v, checked=chk, summary=True)
            self.assertEqual((short["chars"], short["problems"]), (len(full["text"]), full["problems"]))
            self.assertNotIn("text", short)
        for vals in (values(src=True), values(), None):
            full, short = build(MD, panel(SWITCH, {**SWITCH, "id": "e", "place": {}}), vals), build(MD, panel(SWITCH, {**SWITCH, "id": "e", "place": {}}), vals, summary=True)
            self.assertEqual(short["chars"], len(full["text"]))
        md, c, v = generate(20000)
        chk = check_panel(c)
        t = time.perf_counter()
        build(md, c, v, checked=chk, summary=True)
        self.assertLess(time.perf_counter() - t, 0.6)

    def test_a_kept_builder_matches_a_fresh_build(self):
        """the server keeps one Builder per panel and only redoes changed controls: after any run of
        knob turns it gives exactly what a fresh build gives"""
        md, c, v = generate(3000, seed=4)
        chk = check_panel(c)
        b = Builder(md, c, chk)
        rng = random.Random(7)
        vals = dict(v["values"])
        for step in range(8):
            for cid in rng.sample(sorted(vals), 25):
                cur = vals[cid]
                vals[cid] = (not cur) if isinstance(cur, bool) else (cur + 1) if isinstance(cur, (int, float)) else \
                    ("" if cur else "ข้อความใหม่") if isinstance(cur, str) else cur
            vals["c00005"] = "ไม่ใช่ค่า" if step % 2 else vals.get("c00005")
            doc = {**v, "values": dict(vals)}
            for summary in (False, True):
                self.assertEqual(b.build(doc, summary=summary), build(md, c, doc, checked=chk, summary=summary))
        # an empty text field that replaces a snippet keeps the original, not marked as panel text
        ctl = {"id": "t", "type": "text", "name": "แหล่ง", "default": "", "place": {"replace": "หาข่าวจาก CNN"}}
        out = Builder(MD, panel(ctl)).build(values(t=""))
        self.assertIn("หาข่าวจาก CNN", out["text"])
        self.assertEqual(out["marks"], [])
        # the end section keeps its groups in the order of their first control, whatever is switched on
        def sw(cid, group, on_text):
            return {"id": cid, "type": "switch", "name": cid, "default": False, "group": group,
                    "on": {"text": on_text}, "off": {"text": ""}, "place": {}}
        ctls = panel(sw("a1", "ก", "เอ"), sw("b1", "ข", "บี"), sw("a2", "ก", "เอสอง"))
        b = Builder(MD, ctls)
        for vals in (values(a2=True, b1=True), values(a1=True, b1=True), values(b1=True)):
            got = b.build(vals)["text"]
            self.assertEqual(got, build(MD, ctls, vals)["text"])
            if "## ก" in got:
                self.assertLess(got.index("## ก"), got.index("## ข"))
            else:
                self.assertNotIn("เอ", got.split(END_HEADING)[1])
        self.assertNotIn(END_HEADING, b.build(values())["text"])

    def test_20000_controls(self):
        md, c, v = generate(20000)
        chk = check_panel(c)
        t = time.perf_counter()
        b = build(md, c, v, checked=chk)
        took = time.perf_counter() - t
        self.assertEqual(b["count"], 20000)
        self.assertLess(took, 1.5, f"{took:.2f}s (measured 0.29s on this machine)")


class ImproveTests(unittest.TestCase):
    """"ปรับปรุงแผง" (8 Nov 2026): health, what to write, and the result taken only when better."""

    def panel(self):
        return {"schema": "anvil-panel/1", "controls": [
            {"id": "a", "type": "switch", "name": "ห้ามเขียนยาว", "group": "g", "help": "", "default": False,
             "off": {"text": "x"}, "on": {"text": "y"}},
            {"id": "n", "type": "number", "name": "จำนวน", "group": "g", "help": "มากขึ้น = ยาวขึ้น", "default": 2, "min": 1,
             "max": 5, "text": "{ค่า} ข้อ", "examples": [{"at": 1, "text": "หนึ่ง"}, {"at": 5, "text": "ห้า"}]},
        ]}

    def test_health_and_needs(self):
        from anvil.panel import panel_health, polish_chunks, polish_needs
        doc = self.panel()
        h = panel_health(doc)
        self.assertEqual((h["names_ok"], h["help_ok"], h["examples_ok"], h["groups"]), (1, 1, 1, 1))
        self.assertLess(h["score"], 100)
        self.assertEqual(polish_needs(doc["controls"][0]), ["name", "help", "on", "off"])
        self.assertEqual(polish_needs(doc["controls"][1]), [], "a number with two examples needs nothing")
        self.assertEqual([list(c["needs"]) for c in polish_chunks(doc)], [["a"]])
        many = {"schema": "anvil-panel/1", "controls": [{**doc["controls"][0], "id": f"c{i}", "group": f"g{i // 30}"}
                                                       for i in range(120)]}
        self.assertEqual([len(c["controls"]) for c in polish_chunks(many)], [60, 60], "cut at groups, about 50 each")

    def test_polish_is_checked_and_fills_only_what_lacks(self):
        from anvil.panel import apply_polish, check_polish, polish_chunks, why_not_better
        doc = self.panel()
        chunk = polish_chunks(doc)[0]
        good = [{"id": "a", "name": "ความยาวของข่าว", "help": "เปิด = สั้น · ปิด = ยาว", "on": "สั้น", "off": "ยาว"}]
        self.assertEqual(check_polish(good, chunk), [])
        bad = check_polish([{"id": "a", "name": "ไม่ยาว", "help": "สั้น", "on": "# หัวข้อ", "off": ""}], chunk)
        self.assertEqual(len(bad), 4, bad)
        self.assertTrue(check_polish([], chunk), "a control left out")
        after, n = apply_polish(doc, good + [{"id": "n", "examples": [{"at": 2, "text": "แทน"}, {"at": 3, "text": "แทน"}]}])
        self.assertEqual(n, {"names": 1, "help": 1, "examples": 1})
        self.assertEqual(after["controls"][1]["examples"][0]["text"], "หนึ่ง", "examples already there are never replaced")
        self.assertEqual(doc["controls"][0]["name"], "ห้ามเขียนยาว", "the panel given is not changed")
        self.assertEqual(why_not_better(doc, after), [])
        # worse or saying something new to the Agent: refused
        changed = {"schema": "anvil-panel/1", "controls": [{**after["controls"][0], "on": {"text": "อื่น", "example": "สั้น"}},
                                                           after["controls"][1]]}
        self.assertTrue(any("Agent" in w for w in why_not_better(doc, changed)))
        self.assertTrue(why_not_better(after, doc), "going back to the old panel is worse")
        self.assertTrue(why_not_better(doc, doc), "the same panel is not better")

    def test_help_must_fit_a_card(self):
        """9 Nov 2026: help that listed every option in 130–250 characters was cut off on the card and scored 100."""
        from anvil.panel import HELP_MAX, help_problem, panel_health
        sel = {"type": "select"}
        self.assertIsNone(help_problem({**sel, "help": "ยิ่งลึก ยิ่งรู้ว่าใครพูดเป็นคนแรก แต่ใช้เวลานานขึ้น"}))
        self.assertIsNone(help_problem({**sel, "help": "พิมพ์หัวเรื่อง · ว่าง = ไม่เน้น"}), "one 'x = y' is fine")
        self.assertIn("ทีละตัวเลือก", help_problem({**sel, "help": "แคบ = ค้นน้อย · กว้าง = ค้นมาก"}))
        self.assertIn("ยาวเกิน", help_problem({**sel, "help": "ก" * (HELP_MAX + 1)}))
        self.assertIsNone(help_problem({"type": "switch", "help": "เปิด = มีลิงก์สำรอง · ปิด = ลิงก์ต้นทางอย่างเดียว"}))
        self.assertIn("เปิด", help_problem({"type": "switch", "help": "สลับแหล่งข่าว"}))
        listing = {"id": "w", "type": "steps", "name": "น้ำหนักความรุนแรง", "group": "g", "default": "รอง",
                   "help": "รอง = ใช้ทีหลัง · ร่วม = เทียบกัน · นำ = มาก่อน",
                   "options": [{"label": "รอง", "text": "", "example": "ก"}, {"label": "นำ", "text": "x", "example": "ข"}]}
        h = panel_health({"schema": "anvil-panel/1", "controls": [listing]})
        self.assertEqual((h["help_ok"], h["score"] < 100), (0, True))

    def test_controls_named_alike_are_flagged(self):
        from anvil.panel import panel_health, similar_names
        base = {"type": "switch", "group": "g", "help": "เปิด = มาก · ปิด = น้อย", "default": False,
                "off": {"text": "", "example": "ก"}, "on": {"text": "x", "example": "ข"}}
        cs = [{**base, "id": f"d{i}", "name": f"รายละเอียดส่วน {i}"} for i in range(4)] + [{**base, "id": "o", "name": "ภาษาที่ใช้ค้น"}]
        self.assertEqual([len(s) for s in similar_names(cs)], [4])
        self.assertEqual(similar_names(cs[:3] + cs[4:]), [], "3 alike is not flagged")
        h = panel_health({"schema": "anvil-panel/1", "controls": cs})
        self.assertEqual(h["alike"], 4)
        self.assertLess(h["score"], 100)
        self.assertIn("รวมเป็นปุ่มเดียว", h["samples"]["alike"][0]["why"])

    def test_made_up_mark_is_taken_off_examples(self):
        from anvil.panel import apply_review, merge_parts
        c = {"id": "s", "type": "switch", "name": "ลิงก์สำรอง", "group": "g", "help": "เปิด = มี · ปิด = ไม่มี", "default": False,
             "off": {"text": "", "example": "เรื่องสมมติ: มีแค่ลิงก์เดิม"}, "on": {"text": "x", "example": "เรื่องสมมติ : มีลิงก์สำเนา"}}
        merged = merge_parts([{"controls": [c]}])["controls"][0]
        self.assertEqual((merged["off"]["example"], merged["on"]["example"]), ("มีแค่ลิงก์เดิม", "มีลิงก์สำเนา"))
        kept, _ = apply_review({"schema": "anvil-panel/1", "controls": [c]}, [])
        self.assertEqual(kept["controls"][0]["off"]["example"], "มีแค่ลิงก์เดิม")

    def test_review_refuses_help_that_lists_options(self):
        from anvil.panel import check_review
        c = {"id": "q", "type": "select", "name": "ภาษา", "group": "g", "default": "ไทย",
             "options": [{"label": "ไทย", "text": ""}, {"label": "อังกฤษ", "text": "x"}]}
        keep = {"id": "q", "action": "keep", "name": "ภาษาที่ใช้ค้น", "group": "การค้น"}
        self.assertEqual(check_review([{**keep, "help": "ใช้ภาษาไหนค้นข่าวเก่า"}], [c]), [])
        self.assertTrue(check_review([{**keep, "help": "ไทย = ค้นไทย · อังกฤษ = ค้นอังกฤษ"}], [c]))

    def test_news_factory_box_1_panel_reads_well(self):
        """The hand-written panel of โรงงานหาข่าว box 1 (9 Nov 2026): fits its AGENTS.md, scores 100, one made-up story."""
        import json
        from pathlib import Path
        from anvil.panel import check_analysis, panel_health
        ex = Path(__file__).resolve().parents[2] / "examples" / "โรงงานหาข่าว"
        doc = json.loads((ex / "แผง" / "01-บันทึกเบาะแส.json").read_text(encoding="utf-8"))
        md = (ex / "01-บันทึกเบาะแส.md").read_text(encoding="utf-8").rstrip() + "\n\n---\n\n" + \
            (ex / "_กติกากลาง.md").read_text(encoding="utf-8")
        self.assertEqual(check_analysis(doc, md), [])
        self.assertEqual(panel_health(doc)["score"], 100)
        text = json.dumps(doc, ensure_ascii=False)
        self.assertNotIn("เรื่องสมมติ", text)
        self.assertNotIn("ศูนย์บริการ", text)
        self.assertLessEqual(len(doc["controls"]), 20)


class AiModelTests(unittest.TestCase):
    """"ให้ AI วิเคราะห์" asks which model and how hard to think (owner's request 8 Nov 2026)."""

    def test_models_come_from_the_codex_list_of_this_pc(self):
        import json
        import tempfile
        from pathlib import Path

        from anvil.ai_rules import bad_choice
        from anvil.aimodels import codex_models
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            self.assertEqual(codex_models(home), {"models": [], "default_model": None, "default_effort": None})
            (home / "models_cache.json").write_text(json.dumps({"models": [
                {"slug": "gpt-x-luna", "display_name": "X-Luna", "visibility": "list", "priority": 3,
                 "default_reasoning_level": "medium", "supported_reasoning_levels": [{"effort": "low"}, {"effort": "high"}]},
                {"slug": "hidden", "visibility": "hide", "priority": 1},
                {"slug": "gpt-x-sol", "display_name": "X-Sol", "visibility": "list", "priority": 2,
                 "supported_reasoning_levels": [{"effort": "ultra"}, {"effort": "weird"}]},
            ]}), encoding="utf-8")
            (home / "config.toml").write_text('model = "gpt-x-sol"\nmodel_reasoning_effort = "high"\n[profiles.a]\nmodel = "other"\n',
                                              encoding="utf-8")
            m = codex_models(home)
        self.assertEqual([x["id"] for x in m["models"]], ["gpt-x-sol", "gpt-x-luna"], "listed ones only, Codex's order")
        self.assertEqual(m["models"][0]["efforts"], ["ultra"], "levels Codex does not know are left out")
        self.assertEqual((m["default_model"], m["default_effort"]), ("gpt-x-sol", "high"), "top-level keys only")
        self.assertIsNone(bad_choice("gpt-6-astra", "xhigh"))
        self.assertIsNone(bad_choice("", None), "empty = the machine's own default")
        self.assertIsNotNone(bad_choice("gpt 6", None))
        self.assertIsNotNone(bad_choice(None, 'high"'))


if __name__ == "__main__":
    unittest.main()
