"""Phase 4 step 1: the control panel format, checking it, and building "AGENTS.md ที่ใช้จริง"."""

import os
import random
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from anvil.fakepanel import generate  # noqa: E402
from anvil.panel import END_HEADING, MAX_CONTROLS, PanelError, build, check_panel, roll  # noqa: E402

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
        self.assertTrue(t.endswith(f"# {END_HEADING}\n\n## ทั่วไป\n- หาข่าว 12 ข่าว\n- รวมข่าวการเมือง\n- รวมข่าวกีฬา\n\n"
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


class RollTests(unittest.TestCase):
    CRYPTO = {"id": "crypto", "type": "chance", "name": "ข่าวคริปโต", "default": 30,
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

    def test_20000_controls(self):
        md, c, v = generate(20000)
        chk = check_panel(c)
        t = time.perf_counter()
        b = build(md, c, v, checked=chk)
        took = time.perf_counter() - t
        self.assertEqual(b["count"], 20000)
        self.assertLess(took, 1.5, f"{took:.2f}s (measured 0.29s on this machine)")


if __name__ == "__main__":
    unittest.main()
