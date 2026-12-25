"""เทสต์ของชุด D (กรุ๊ป 4 แก่นข่าว v2 + กรุ๊ป 5 กิ่ง v2) · ไม่เรียก AI · ไม่ต่อเน็ต (Yahoo/FRED/เว็บ เป็นของปลอมทั้งหมด)
รัน: cd work/v2/D_แก่นและกิ่ง/ทดสอบ && ../../../../server/.venv/Scripts/python.exe -m unittest test_แก่นและกิ่ง -v"""
import ast
import datetime
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

import ของปลอม as F
from เครื่องมือทดสอบ import NEW, FormJob, load, python_box, schema_errors

HERE = Path(__file__).resolve().parent
DATA = HERE / "ข้อมูล"
LABEL = {"4.1": "4.1 นักข่าวบอกแก่นข่าว", "4.2": "4.2 ผิดจากที่คาดไหม", "4.3": "4.3 บก.ชั่งน้ำหนักแก่นข่าว", "5.1": "5.1 แตกกิ่ง",
         "5.2": "5.2 ตัดแต่งกิ่ง", "5.3": "5.3 นักเจาะกิ่ง", "5.4": "5.4 เลือกหุ้นก่อนดูราคา"}
RULES = {"4.1": "แก่นข่าว.rules.py", "4.2": "แก่นข่าว.rules.py", "4.3": "แก่นข่าว.rules.py", "5.1": "กิ่ง.rules.py",
         "5.2": "กิ่ง.rules.py", "5.3": "นักเจาะกิ่ง.rules.py", "5.4": "กิ่ง.rules.py"}
SCHEMA = {"4.1": "แก่น", "4.2": "คาดหมาย", "4.3": "บก", "5.1": "แตกกิ่ง", "5.2": "ตัดแต่งกิ่ง", "5.3": "นักเจาะกิ่ง", "5.4": "เลือกหุ้น"}
PORT = {"4.1": "ส่งต่อ", "4.2": "ส่งต่อ", "4.3": "แก่นข่าว", "5.1": "ส่งตัดแต่งกิ่ง", "5.2": "ส่งค้นกิ่ง", "5.3": "ผลกิ่ง", "5.4": "ล็อกรายชื่อ"}


def start(code: str) -> dict:
    """ชิ้นงานที่กรุ๊ป 4 ได้รับ: ชิ้นงานจริงจากเฝ้า 2 (ชุด B) + ไฟล์ของลำต้นตามสัญญา (ของปลอม)"""
    return {**load(DATA / code), **F.trunk(code)}


def box(k: str, piece: dict, code: str, attempt: int = 1) -> FormJob:
    return FormJob(LABEL[k], LABEL[k], RULES[k], piece, code, attempt)


def answer_ok(k: str, record: dict) -> dict:
    schema = json.loads((NEW / LABEL[k] / f"{SCHEMA[k]}.schema.json").read_text(encoding="utf-8"))
    bad = schema_errors({"port": PORT[k], "record": record}, schema)
    assert not bad, f"คำตอบปลอมของ {k} ไม่ตรงแบบฟอร์ม: {bad[:5]}"
    return record


def step(t, k, piece, code, record, attempt=1, **kw):
    """รันกล่อง AI หนึ่งกล่อง: before แล้ว after · คืน (ผล, ชิ้นงานถัดไปหรือ None, คำสั่ง)"""
    j = box(k, piece, code, attempt)
    before = j.before()
    t.assertNotIn("error", before, before)
    rec = record(before["prompt"]) if callable(record) else record
    res = j.after(PORT[k], answer_ok(k, rec), **kw)
    return res, (j.piece(res) if "files" in res else None), before["prompt"]


canary = lambda prompt: re.search(r"## รหัสห้อง\n(\S+)", prompt).group(1)  # noqa: E731


def rooms_of(prompt):
    return json.loads(prompt.split("\n", 1)[1])["ห้อง"]


def unchanged(t, before: dict, after: dict):
    """ทุกไฟล์ที่ได้รับ ส่งต่อครบตรงทุกไบต์ (กติกากลางข้อ 2)"""
    for rel, data in before.items():
        t.assertIn(rel, after, f"ไฟล์หาย: {rel}")
        t.assertEqual(after[rel], data, f"ไฟล์ถูกแก้: {rel}")


def editor_rec(code, beat=False):
    def make(prompt):
        a = F.editor_answer(code, beat)
        voters = [r["ห้อง"] for r in rooms_of(prompt) if r["ข้อเสนอ"].get("แก่น")]
        a["ห้องที่หนุน"] = voters[:1]
        a["คู่ที่ตัดสิน"] = [{"ก": voters[0], "ข": voters[1], "ความสัมพันธ์": "เสริมกัน", "คำที่ชี้": "2.1%"}] if len(voters) == 2 else []
        return a
    return make


def core_group(t, code, piece):
    res, p1, prompt1 = step(t, "4.1", piece, code, lambda p: F.core_answer(code, canary(p)))
    t.assertEqual(res["port"], "ส่งต่อ")
    res, p2, prompt2 = step(t, "4.2", p1, code, lambda p: F.expect_answer(code, canary(p)))
    # ห้องความคาดหมายต้องไม่เห็นแก่นของห้องถามตรง (หลักของต้นไม้ 5.5)
    core_text = json.loads(p1[f"_ห้องแก่น-{code}.json"])["คำตอบ"]["แก่น"]
    t.assertNotIn(core_text, prompt2)
    t.assertNotIn("_ห้องแก่น", prompt2)
    t.assertNotEqual(canary(prompt1), canary(prompt2))
    res, p3, prompt3 = step(t, "4.3", p2, code, editor_rec(code))
    t.assertEqual(res["port"], "แก่นข่าว")
    t.assertNotIn(canary(prompt1), prompt3)  # บก. เห็นคำตอบของห้องโดยไม่มีรหัสห้อง
    unchanged(t, piece, p3)
    card = json.loads(p3[f"_แก่นข่าว-{code}.json"])
    for key in ("แก่น", "เปลี่ยนอะไร", "ให้ใคร", "ส่วนประกอบ", "ผิดจากที่คาด"):
        t.assertIn(key, card)
    t.assertTrue(all(p["ตรวจคำยก"] == "ตรง" for p in card["ส่วนประกอบ"]))
    t.assertIn(f"# ใบแก่นข่าว — {code}", p3[f"ใบแก่นข่าว-{code}.md"].decode("utf-8"))
    return p3, card


def c_reader_ok(t, code, piece):
    """อ่านชิ้นงานสุดท้ายด้วยตัวอ่านรหัสข้อเท็จจริงของชุด C (อ่านรหัสข้อเท็จจริง.py.part ที่ 6.1/6.2 ใช้) ต้องไม่มีปัญหา
    และทุกแหล่งที่มีไฟล์ต้นฉบับ ต้องชี้ไฟล์ที่มีอยู่จริงในชิ้นงาน"""
    import re as re_
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="ชุดD-อ่านC-"))
    for rel_, data in piece.items():
        (d / rel_).parent.mkdir(parents=True, exist_ok=True)
        (d / rel_).write_bytes(data)
    names = list(piece)
    ns = {"re": re_, "json": json, "job": d, "inputs": names, "rel": {n: n for n in names}, "NEWS_BANNED": []}
    snap = HERE.parent / "เดิม" / "ชุดC"
    for part in ("ของกลางv2", "อ่านรหัสข้อเท็จจริง"):
        exec(compile((snap / f"{part}.py.part").read_text(encoding="utf-8"), part, "exec"), ns)
    pick = lambda pat: next((n for n in names if "/" not in n and re_.fullmatch(pat, n)), None)  # noqa: E731
    facts, found, bad = ns["read_facts"](code, pick)
    t.assertEqual(bad, [], "ตัวอ่านของชุด C ไม่รับไฟล์ของชุด D")
    for f in facts:
        if f["_แหล่ง"].get("ไฟล์ต้นฉบับ"):
            t.assertTrue(ns["source_files"](f["_แหล่ง"]), f"{f['รหัส']}: ไฟล์ต้นฉบับไม่มีในชิ้นงาน")
    return facts


def branch_group(t, code, piece, web=None, price_web=None, pages=None, seen=None):
    pages = pages or F.PAGES
    res, p1, _ = step(t, "5.1", piece, code, F.sprout_answer(code))
    t.assertEqual(res["port"], "ส่งตัดแต่งกิ่ง")
    res, p2, _ = step(t, "5.2", p1, code, F.prune_answer(code))
    picked = json.loads(p2[f"_กิ่งที่เลือก-{code}.json"])
    res, p3, prompt3 = step(t, "5.3", p2, code, F.dig_answer(code), web_pages=F.web_pages(pages), web=web or {"pages": pages})
    t.assertEqual(res["port"], "ผลกิ่ง")
    res, p4, prompt4 = step(t, "5.4", p3, code, F.market_answer(code))
    t.assertEqual(res["port"], "ล็อกรายชื่อ")
    if seen is not None:
        seen["5.4"] = prompt4
    rc, out, said = python_box("5.5 ดึงราคาจริง", "ดึงราคา.py", p4, code, ["ราคา", "พักงาน"], price_web)
    t.assertEqual(rc, 0, said)
    p5 = out["ราคา"]
    rc, out, said = python_box("5.6 รวมผลกิ่ง", "รวมผลกิ่ง.py", p5, code, ["รวมผลกิ่ง", "พักงาน"])
    t.assertEqual(rc, 0, said)
    p6 = out["รวมผลกิ่ง"]
    for before, after in ((piece, p1), (p1, p2), (p2, p3), (p3, p4), (p4, p5), (p5, p6)):
        unchanged(t, before, after)
    c_reader_ok(t, code, p6)
    merged = json.loads(p6[f"_รวมผลกิ่ง-{code}.json"])
    md = p6[f"รวมผลกิ่ง-{code}.md"].decode("utf-8")
    for h in ("## ข้อเท็จจริงใหม่ที่ตรวจแล้ว", "## รอดูเมื่อถึงวัน", "## ช่องว่างที่ห้ามเขียนเกิน"):
        t.assertIn(h, md)
    return picked, p3, p5, merged, prompt3


class สายเต็ม(unittest.TestCase):
    """ข่าวจริงสี่ข่าว เดินครบ 4.1 → 5.6 ด้วยคำตอบปลอม"""

    def test_เกาหลี_สองกิ่งเอกสาร_คำยกไม่เจอ_มีความคาดหมาย(self):
        code = F.KOREA
        piece = start(code)
        # 4.1 ครั้งแรกคำยกไม่ตรง → ตีกลับให้ตอบใหม่ · ครั้งที่สองยังไม่ตรง → ใช้ได้พร้อมจดข้อที่ผิด
        res, _, _ = step(self, "4.1", piece, code, lambda p: F.core_answer(code, canary(p), bad=True))
        self.assertTrue(res.get("retry"))
        self.assertIn("คำยกไม่อยู่ใน T2", res["error"])
        res, p1, _ = step(self, "4.1", piece, code, lambda p: F.core_answer(code, canary(p), bad=True), attempt=2)
        self.assertIn("ข้อที่ตรวจไม่ผ่าน", json.loads(p1[f"_ห้องแก่น-{code}.json"]))
        p3, card = core_group(self, code, piece)
        self.assertEqual(card["ผิดจากที่คาด"]["สถานะ"], "ต่ำกว่าคาด")
        self.assertEqual(card["ผิดจากที่คาด"]["แหล่ง"], "S2")
        picked, p_dig, p_price, merged, prompt3 = branch_group(self, code, p3)
        self.assertEqual([b["รหัส"] for b in picked["กิ่ง"] if b["ทาง"] == "ค้นเอกสาร"], ["B1", "B2"])
        self.assertEqual(picked["ทางค้นเอกสาร"], "ค้น")
        self.assertEqual(picked["ทางวัดราคา"], "ข้าม")
        facts = json.loads(p_dig[f"_ข้อเท็จจริงกิ่ง-{code}.json"])
        status = {f["รหัส"]: f["ตรวจคำยก"] for f in facts["ข้อเท็จจริง"]}
        self.assertEqual(status, {"B1-1": "ตรง", "B2-1": "ตรง", "B2-2": "ไม่พบในต้นฉบับ"})
        self.assertIn("ต้นฉบับ/กิ่ง-B1-1-kostat.go.kr.md", p_dig)
        self.assertIn("ต้นฉบับ/กิ่ง-B2-1-www.motie.go.kr.md", p_dig)
        self.assertNotIn(f"_ราคา-{code}.json", p_price)  # ไม่มีกิ่งราคา = ส่งผ่าน
        self.assertEqual({x["รหัส"] for x in merged["ข้อเท็จจริงใหม่ที่ตรวจแล้ว"]}, {"B1-1", "B2-1"})
        self.assertTrue(any("B2-2" in x["ห้ามเขียนเกิน"] for x in merged["ช่องว่างที่ห้ามเขียนเกิน"]))
        self.assertTrue(any(x["กิ่ง"] == "B2" and "ยังไม่มีคำสั่งซื้อ" in x["ห้ามเขียนเกิน"] for x in merged["ช่องว่างที่ห้ามเขียนเกิน"]))
        self.assertEqual([x["กิ่ง"] for x in merged["รอดูเมื่อถึงวัน"]], ["B3"])

    def test_FORTH_กิ่งราคา_ดึงราคาได้_งดตอบความคาดหมาย(self):
        code = F.FORTH_ID
        piece = start(code)
        p3, card = core_group(self, code, piece)
        self.assertEqual(card["ผิดจากที่คาด"]["สถานะ"], "งดตอบ")
        # บก. เขียนว่าเกินคาดเป็นข้อเท็จจริงทั้งที่ห้องคาดหมายงดตอบ → ตีกลับ
        p2 = dict(p3)
        res, _, _ = step(self, "4.3", p2, code, editor_rec(code, beat=True))
        self.assertTrue(res.get("retry"))
        self.assertIn("ห้ามเขียนว่าเกินคาด", res["error"])
        # 5.4 ครั้งแรกหน่วยผิด (THB per share) → ตีกลับ
        res, p1, _ = step(self, "5.1", p3, code, F.sprout_answer(code))
        res, p2, _ = step(self, "5.2", p1, code, F.prune_answer(code))
        res, p3b, _ = step(self, "5.3", p2, code, F.dig_answer(code), web_pages=F.web_pages(), web={"pages": F.PAGES})
        res, _, prompt = step(self, "5.4", p3b, code, F.market_answer(code, bad_unit=True))
        self.assertTrue(res.get("retry"))
        self.assertIn("unit ของ FORTH.BK", res["error"])
        self.assertNotIn("FORTH.BK", prompt)  # คำสั่งของโต๊ะตลาดไม่มีราคาของตราสาร (ยังไม่ได้ดึง)
        picked, p_dig, p_price, merged, _ = branch_group(self, code, p3, price_web={"yahoo": F.YAHOO})
        price = json.loads(p_price[f"_ราคา-{code}.json"])
        self.assertEqual(price["สถานะ"], "compared")
        kinds = {f["รหัส"]: f["ตรวจคำยก"] for f in price["ข้อเท็จจริง"]}
        self.assertEqual(kinds, {"P1": "ตรง", "P2": "ตรง", "P3": "ตรง"})
        self.assertEqual(price["ข้อเท็จจริง"][2]["คำนวณจาก"], ["P1", "P2"])
        self.assertIn("ต้นฉบับ/ราคา-ตาราง.md", p_price)
        self.assertIn("z", price["ข้อเท็จจริง"][2])
        self.assertTrue(any(n.startswith("ต้นฉบับ/ราคา-1-FORTH.BK") for n in p_price))
        new = {x["รหัส"] for x in merged["ข้อเท็จจริงใหม่ที่ตรวจแล้ว"]}
        self.assertEqual(new, {"B1-1", "P1", "P2", "P3"})
        self.assertTrue(any("เกินคาด" in x["ห้ามเขียนเกิน"] for x in merged["ช่องว่างที่ห้ามเขียนเกิน"]))
        self.assertEqual([x["กิ่ง"] for x in merged["สำรอง"]], ["B3"])

    def test_ดอลลาร์เยน_ดึงราคาไม่ได้เพราะเน็ตล่ม_ชื่อสำนักข่าวหลุด(self):
        code = F.YEN
        piece = start(code)
        res, _, _ = step(self, "4.1", piece, code, lambda p: F.core_answer(code, canary(p), bad=True))
        self.assertTrue(res.get("retry"))
        self.assertIn("ชื่อสำนักข่าว", res["error"])
        p3, card = core_group(self, code, piece)
        picked, p_dig, p_price, merged, prompt3 = branch_group(self, code, p3, price_web={"offline": True})
        self.assertEqual(picked["ทางค้นเอกสาร"], "ข้าม")
        self.assertIn("ไม่มีกิ่งให้ค้น", prompt3)
        self.assertEqual(set(p_dig), set(F.trunk(code)) | set(p3) | {f"_กิ่งทั้งหมด-{code}.json", f"กิ่งทั้งหมด-{code}.md",
                                                                       f"_กิ่งที่เลือก-{code}.json", f"ตัดแต่งกิ่ง-{code}.md"})
        price = json.loads(p_price[f"_ราคา-{code}.json"])
        self.assertEqual(price["สถานะ"], "fetch_failed")
        self.assertEqual(price["ข้อเท็จจริง"], [])
        self.assertEqual(merged["ข้อเท็จจริงใหม่ที่ตรวจแล้ว"], [])
        self.assertTrue(any("ไม่ได้วัด" in x["ห้ามเขียนเกิน"] for x in merged["ช่องว่างที่ห้ามเขียนเกิน"]))

    def test_ธปท_ไม่เลือกกิ่งค้นเลย(self):
        code = F.BOT_ID
        piece = start(code)
        p3, card = core_group(self, code, piece)
        picked, p_dig, p_price, merged, prompt3 = branch_group(self, code, p3)
        self.assertEqual(picked["ชนิดข่าว"], "ข่าวสั้น")
        self.assertEqual((picked["ทางค้นเอกสาร"], picked["ทางวัดราคา"]), ("ข้าม", "ข้าม"))
        self.assertNotIn(f"_ข้อเท็จจริงกิ่ง-{code}.json", p_dig)
        self.assertNotIn(f"_ล็อกราคา-{code}.json", p_price)
        self.assertEqual(merged["ข้อเท็จจริงใหม่ที่ตรวจแล้ว"], [])
        self.assertEqual([x["กิ่ง"] for x in merged["ตอบจากลำต้น"]], ["B3"])


class เว็บที่สอง(unittest.TestCase):
    """ข่าวปลอมจากเว็บที่สอง (ใบข่าวของชุด A ทดสอบ/ข้อมูล/เว็บอื่น-01 ตรงทุกไบต์) เดินครบ 4.1 → 5.6
    สัญญาไฟล์ใหม่ (4 ธ.ค. บ่าย): ข่าวมาจากเว็บไหนก็ได้ · รหัสข่าว ลิงก์ และชื่อที่ห้ามเอ่ย อ่านจาก _คัดข่าว ที่เดียว"""

    code = F.GOLD
    card = HERE.parent.parent / "A_คัดข่าว" / "ทดสอบ" / "ข้อมูล" / "เว็บอื่น-01"

    def test_ข้อมูลทดสอบตรงสัญญาใหม่(self):
        piece = start(self.code)
        pick = json.loads(piece[f"ข้อมูลดิบ/_คัดข่าว-{self.code}.json"])
        self.assertEqual(list(pick)[:5], ["ข่าว", "ลิงก์ข่าว", "เว็บต้นทาง", "ไฟล์เดิม", "ชื่อที่ห้ามเอ่ย"])
        self.assertEqual(pick["ข่าว"], hashlib.sha256(pick["ลิงก์ข่าว"].encode()).hexdigest()[:10])  # สูตรของ 4.1 เฝ้า 1 (เทสต์เท่านั้น)
        self.assertEqual(pick["เว็บต้นทาง"], "news.example.co.th")
        self.assertIn("example", pick["ชื่อที่ห้ามเอ่ย"])
        if self.card.exists():  # ใบข่าวต้องเป็นของชุด A ตรงทุกไบต์ (เปลี่ยนแค่ชื่อ)
            src = [f for f in self.card.iterdir() if f.suffix == ".md"]
            self.assertEqual(piece[f"ข้อมูลดิบ/ข่าวต้นทาง-{self.code}.md"], src[0].read_bytes())
        for d in (DATA / k for k in (F.KOREA, F.FORTH_ID, F.YEN, F.BOT_ID, F.GOLD)):
            self.assertTrue(re.fullmatch(r"[0-9a-f]{10}", d.name))
            names = [f.name for f in d.rglob("*") if f.is_file()]
            self.assertIn(f"ข่าวต้นทาง-{d.name}.md", names)
            self.assertFalse([n for n in names if n.startswith("ryt9")], d.name)

    def test_สายเต็ม_ข่าวทองจากเว็บที่สอง(self):
        code = self.code
        piece = start(code)
        # ชื่อเว็บข่าวที่อยู่แค่ใน ชื่อที่ห้ามเอ่ย ของ _คัดข่าว (ไม่มีในรายชื่อคงที่ของชุด C) ก็ถูกตีกลับ
        res, _, _ = step(self, "4.1", piece, code, lambda p: F.core_answer(code, canary(p), bad=True))
        self.assertTrue(res.get("retry"))
        self.assertIn("ชื่อสำนักข่าว (example)", res["error"])
        p3, card = core_group(self, code, piece)
        self.assertEqual(card["ผิดจากที่คาด"]["สถานะ"], "งดตอบ")
        self.assertEqual(card["ข่าว"], code)
        self.assertEqual({p["รหัส"] for p in card["ส่วนประกอบ"]}, {"T1", "T2", "ข่าวต้นทาง"})  # คำยกจากเนื้อข่าวเว็บที่สองตรวจได้
        # 5.3 อ้างหน้าอื่นบนเว็บข่าวต้นทาง (ไม่ใช่เอกสารของกิ่ง) → ตีกลับ · รู้จากช่อง เว็บต้นทาง ใน _คัดข่าว ไม่ได้เขียนชื่อเว็บไว้
        _, q1, _ = step(self, "5.1", p3, code, F.sprout_answer(code))
        _, q2, _ = step(self, "5.2", q1, code, F.prune_answer(code))
        res, _, _ = step(self, "5.3", q2, code, F.dig_answer(code, bad_link=True), web_pages=F.web_pages(F.GOLD_PAGES),
                         web={"pages": F.GOLD_PAGES})
        self.assertTrue(res.get("retry"))
        self.assertIn("เป็นเว็บข่าวต้นทาง (news.example.co.th)", res["error"])
        seen = {}
        picked, p_dig, p_price, merged, _ = branch_group(self, code, p3, pages=F.GOLD_PAGES, price_web={"offline": True}, seen=seen)
        self.assertEqual({b["รหัส"]: b["ทาง"] for b in picked["กิ่ง"]}, {"B1": "ค้นเอกสาร", "B2": "วัดราคา", "B3": "รอวันข้อมูลออก"})
        facts = json.loads(p_dig[f"_ข้อเท็จจริงกิ่ง-{code}.json"])
        self.assertEqual({f["รหัส"]: f["ตรวจคำยก"] for f in facts["ข้อเท็จจริง"]}, {"B1-1": "ตรง"})
        self.assertIn("ต้นฉบับ/กิ่ง-B1-1-assoc-gold.example.or.th.md", p_dig)
        # วันข่าวอ่านจากบรรทัด เวลา: แบบ 2026-12-04 09:20 ได้ → D1 มีวันเผยแพร่ ใบล็อกผ่านโดยไม่ต้องยกวันจากเนื้อข่าว
        d1 = json.loads(seen["5.4"].split("\n", 1)[1])["ต้นฉบับ"]["D1"]
        self.assertEqual(d1["published_at"], "2026-12-04")
        lock = json.loads(p_price[f"_ล็อกราคา-{code}.json"])
        self.assertEqual(lock["ปัญหาทั้งใบ"], [])
        self.assertEqual(lock["แผน"]["published_at"], "2026-12-04")
        price = json.loads(p_price[f"_ราคา-{code}.json"])  # เน็ตล่มหรือยังไม่ถึงวัน: ไม่มีราคา P แต่ข่าวเดินต่อ
        self.assertNotEqual(price["สถานะ"], "compared")
        self.assertEqual(price["ข้อเท็จจริง"], [])
        self.assertEqual({x["รหัส"] for x in merged["ข้อเท็จจริงใหม่ที่ตรวจแล้ว"]}, {"B1-1"})
        waiting = [x["กิ่ง"] for x in merged["รอดูเมื่อถึงวัน"]]  # B2 อยู่ในนี้ด้วยถ้ายังไม่ถึงวันหลังข่าว (ขึ้นกับนาฬิกาตอนรันเทสต์)
        self.assertIn("B3", waiting)
        self.assertLessEqual(set(waiting), {"B2", "B3"})
        final = p_price  # ไฟล์ข่าวต้นทางเดินถึงท้ายกรุ๊ปตรงทุกไบต์ · ไม่มีไฟล์ชื่อตามเว็บใดเลย
        self.assertEqual(final[f"ข้อมูลดิบ/ข่าวต้นทาง-{code}.md"], piece[f"ข้อมูลดิบ/ข่าวต้นทาง-{code}.md"])
        first_name = json.loads(piece[f"ข้อมูลดิบ/_คัดข่าว-{code}.json"])["ไฟล์เดิม"]  # ชื่อใบข่าวตอนเข้าเฝ้า 1 ไม่เดินต่อ
        self.assertFalse([n for n in final if n.endswith(first_name) or "ryt9" in n])


class รหัสข่าว(unittest.TestCase):
    """รหัสข่าวอ่านจาก _คัดข่าว ที่เดียว (สัญญาไฟล์ กติกากลางข้อ 1) · ค่าผิดหรือขาด = หยุดพร้อมเหตุผล ไม่เดาจากชื่อไฟล์"""

    def setUp(self):
        self.code = F.GOLD
        self.piece = start(self.code)
        self.pick = f"ข้อมูลดิบ/_คัดข่าว-{self.code}.json"

    def without_pick(self):
        return {k: v for k, v in self.piece.items() if not k.endswith(f"_คัดข่าว-{self.code}.json") or k.startswith("ข้อเสนอเดิม/")}

    def test_ไม่มีคัดข่าว_กล่องAIหยุด(self):
        b = box("4.1", self.without_pick(), self.code).before()
        self.assertFalse(b["retry"])
        self.assertIn("ไม่มี _คัดข่าว", b["error"])

    def test_ไม่มีคัดข่าว_กล่องโปรแกรมงานพัง(self):
        rc, out, said = python_box("5.6 รวมผลกิ่ง", "รวมผลกิ่ง.py", self.without_pick(), self.code, ["รวมผลกิ่ง", "พักงาน"])
        self.assertNotEqual(rc, 0)
        self.assertIn("ไม่มี _คัดข่าว", said)
        self.assertEqual(out, {})

    def test_คัดข่าวรุ่นเก่า_ไม่มีชื่อที่ห้ามเอ่ย(self):
        piece = dict(self.piece)
        doc = json.loads(piece[self.pick])
        del doc["ชื่อที่ห้ามเอ่ย"]
        piece[self.pick] = json.dumps(doc, ensure_ascii=False).encode()
        b = box("4.1", piece, self.code).before()
        self.assertIn("ไม่ครบตามสัญญาไฟล์", b["error"])

    def test_รหัสในไฟล์ไม่ตรงชื่อไฟล์(self):
        piece = dict(self.piece)
        doc = json.loads(piece[self.pick])
        doc["ข่าว"] = "0123456789"
        piece[self.pick] = json.dumps(doc, ensure_ascii=False).encode()
        b = box("4.1", piece, self.code).before()
        self.assertIn("ชื่อไฟล์ไม่ตรงกับรหัสข่าวในไฟล์", b["error"])

    def test_รหัสเลขเว็บเก่า_ไม่รับ(self):
        piece = {k.replace(self.code, "12860150"): v.replace(self.code.encode(), b"12860150") for k, v in self.piece.items()}
        b = box("4.1", piece, "12860150").before()
        self.assertIn("ต้องเป็นรหัสข่าว 10 ตัวอักษร", b["error"])

    def test_ไฟล์ของข่าวอื่นปนมา(self):
        piece = {**self.piece, f"ใบงาน-{F.KOREA}.md": b"# x\n"}
        b = box("4.1", piece, self.code).before()
        self.assertIn("ขาเข้าต้องเป็นข่าวเดียว", b["error"])

    def test_อ่านวันข่าวได้หลายแบบ(self):
        src = (NEW / "ชิ้นงาน.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "news_day")
                or (isinstance(n, ast.Assign) and any(getattr(x, "id", "") == "_NEWS_TH_M" for x in n.targets))]
        ns = {"re": re, "datetime": datetime}
        exec(compile(ast.Module(body=keep, type_ignores=[]), "ชิ้นงาน.py", "exec"), ns)
        cases = {"2026-12-04 09:20 (เวลาตามหน้าข่าว)": "2026-12-04", "Monday November 30, 2026 11:03": "2026-11-30",
                 "30 Nov 2026 08:00": "2026-11-30", "4 ธ.ค. 2569 09:20 น.": "2026-12-04", "4 ธันวาคม 69": "2026-12-04",
                 "04/12/2026 9:20": "2026-12-04", "วันนี้": None, "": None}
        for text, want in cases.items():
            ns["news_time"] = text
            got = ns["news_day"]()
            self.assertEqual(got.isoformat() if got else None, want, text)


class ด่านตรวจ(unittest.TestCase):
    """ค่าที่ผิดหรือขาด ต้องถูกตีกลับพร้อมเหตุผลภาษาไทย"""

    def setUp(self):
        self.code = F.KOREA
        self.piece = start(self.code)

    def core_done(self):
        p3, _ = core_group(self, self.code, self.piece)
        return p3

    def test_ขาดใบงาน_พักงานด้วยเหตุผล(self):
        piece = {k: v for k, v in self.piece.items() if not k.startswith("ใบงาน-")}
        j = box("4.1", piece, self.code)
        b = j.before()
        self.assertFalse(b["retry"])
        self.assertIn("ใบงาน", b["error"])

    def test_ไฟล์ข้อเท็จจริงลำต้นผิดรูป(self):
        piece = dict(self.piece)
        doc = json.loads(piece[f"_ข้อเท็จจริงลำต้น-{self.code}.json"])
        doc["ข้อเท็จจริง"][0]["ตรวจคำยก"] = "น่าจะตรง"
        piece[f"_ข้อเท็จจริงลำต้น-{self.code}.json"] = json.dumps(doc, ensure_ascii=False).encode()
        b = box("4.1", piece, self.code).before()
        self.assertIn("ตรวจคำยก ต้องเป็น", b["error"])

    def test_บก_ส่งได้ทางเดียว_ไม่พักข่าว(self):
        schema = json.loads((NEW / LABEL["4.3"] / "บก.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["port"]["enum"], ["แก่นข่าว"])

    def test_ตัดแต่งกิ่ง_สำรองนำหน้ากิ่งที่ค้น_ตีกลับ(self):
        p3 = self.core_done()
        _, p1, _ = step(self, "5.1", p3, self.code, F.sprout_answer(self.code))
        res, _, _ = step(self, "5.2", p1, self.code, F.prune_answer(self.code, "สำรองนำหน้า"))
        self.assertTrue(res.get("retry"))
        self.assertIn("อันดับสูงกว่ากิ่งสำรอง", res["error"])

    def test_ตัดแต่งกิ่ง_เกินงบครั้งที่สอง_ระบบย้ายเป็นสำรอง(self):
        code = F.BOT_ID
        p3, _ = core_group(self, code, start(code))
        _, p1, _ = step(self, "5.1", p3, code, F.sprout_answer(code))
        res, _, _ = step(self, "5.2", p1, code, F.prune_answer(code, "เกินงบ"))
        self.assertIn("เกินงบ", res["error"])
        res, p2, _ = step(self, "5.2", p1, code, F.prune_answer(code, "เกินงบ"), attempt=2)
        picked = json.loads(p2[f"_กิ่งที่เลือก-{code}.json"])
        self.assertEqual({b["รหัส"]: b["ทาง"] for b in picked["กิ่ง"]}, {"B1": "ค้นเอกสาร", "B2": "ค้นเอกสาร", "B3": "สำรอง"})
        self.assertIn("ข้อที่ตรวจไม่ผ่าน", picked)

    def test_แตกกิ่ง_คำจากลำต้นไม่ตรงและคำใบ้ขาด(self):
        p3 = self.core_done()
        a = F.sprout_answer(self.code)
        a["กิ่ง"][0]["คำจากลำต้น"] = "ผลผลิตพังทลาย"
        a["คำใบ้"] = a["คำใบ้"][:2]
        res, _, _ = step(self, "5.1", p3, self.code, a)
        self.assertIn("B1: คำจากลำต้น ต้องคัดจากย่อหน้า N4", res["error"])
        self.assertIn("คำใบ้ ต้องมีทุกข้อจากใบงาน", res["error"])

    def test_แตกกิ่ง_มีเสียงผู้อ่านโดยไม่มีหลักฐาน(self):
        p3 = self.core_done()
        a = F.sprout_answer(self.code)
        a["กิ่ง"][1]["ฐาน"] = "มีเสียงผู้อ่าน"
        res, _, _ = step(self, "5.1", p3, self.code, a)
        self.assertIn("ไม่มีเสียงผู้อ่าน", res["error"])

    def test_นักเจาะกิ่ง_ลิงก์ที่ไม่ได้มาจากเครื่องมือค้น_ตีกลับ(self):
        p3 = self.core_done()
        _, p1, _ = step(self, "5.1", p3, self.code, F.sprout_answer(self.code))
        _, p2, _ = step(self, "5.2", p1, self.code, F.prune_answer(self.code))
        res, _, _ = step(self, "5.3", p2, self.code, F.dig_answer(self.code, bad_link=True), web_pages=F.web_pages(), web={"pages": F.PAGES})
        self.assertTrue(res.get("retry"))
        self.assertIn("ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา", res["error"])

    def test_นักเจาะกิ่ง_ดึงหน้าไม่ได้เลย_ตอบใหม่(self):
        p3 = self.core_done()
        _, p1, _ = step(self, "5.1", p3, self.code, F.sprout_answer(self.code))
        _, p2, _ = step(self, "5.2", p1, self.code, F.prune_answer(self.code))
        res, _, _ = step(self, "5.3", p2, self.code, F.dig_answer(self.code), web_pages=F.web_pages(), web={"offline": True})
        self.assertTrue(res.get("retry"))
        self.assertIn("ดึงหน้าในช่อง ต้นฉบับ ไม่ได้เลย", res["error"])
        res, p3b, _ = step(self, "5.3", p2, self.code, F.dig_answer(self.code), attempt=2, web_pages=F.web_pages(), web={"offline": True})
        facts = json.loads(p3b[f"_ข้อเท็จจริงกิ่ง-{self.code}.json"])
        self.assertTrue(all(f["ตรวจคำยก"] == "ไม่มีต้นฉบับ" for f in facts["ข้อเท็จจริง"]))


class ไฟล์ของกล่อง(unittest.TestCase):
    def test_ประกอบใหม่ได้ผลเดิมทุกไบต์(self):
        before = {p: p.read_bytes() for p in NEW.rglob("*") if p.is_file() and "_ต้นแบบ" not in p.parts}
        r = subprocess.run([sys.executable, "-X", "utf8", str(NEW / "ประกอบ.py")], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        after = {p: p.read_bytes() for p in NEW.rglob("*") if p.is_file() and "_ต้นแบบ" not in p.parts}
        self.assertEqual(before, after)

    def test_ส่วนของชุดCวางตรงตัว_และสำเนายังใหม่(self):
        snap = HERE.parent / "เดิม" / "ชุดC"
        live = HERE.parent.parent / "C_ลำต้นและตรวจ" / "ใหม่" / "_ต้นแบบ"
        mine = (NEW / LABEL["5.3"] / "นักเจาะกิ่ง.rules.py").read_text(encoding="utf-8")
        core = (NEW / LABEL["4.1"] / "แก่นข่าว.rules.py").read_text(encoding="utf-8")
        for name in ("ของกลางv2", "ตรวจลิงก์รุ่น4", "เนื้อหาหลักของหน้า"):
            part = (snap / f"{name}.py.part").read_text(encoding="utf-8").rstrip("\n")
            self.assertIn(part, mine, name)
            if live.exists():
                self.assertEqual((live / f"{name}.py.part").read_bytes(), (snap / f"{name}.py.part").read_bytes(),
                                 f"ชุด C แก้ {name} แล้ว: ลอกใหม่ลง เดิม/ชุดC/ แล้วรัน ประกอบ.py")
        self.assertIn((snap / "ของกลางv2.py.part").read_text(encoding="utf-8").rstrip("\n"), core)
        if live.exists():
            self.assertEqual((live / "นักเจาะ.rules.py").read_bytes(), (snap / "นักเจาะ.rules.py").read_bytes())

    def test_ไม่มีชื่อสำนักข่าวในคู่มือ(self):
        for k in LABEL.values():
            text = (NEW / k / "AGENTS.md").read_text(encoding="utf-8")
            for name in ("CNBC", "BBC", "Reuters", "Bloomberg", "อินโฟเควสท์", "เกียวโด", "SBS"):
                self.assertNotIn(name, text, f"{k} มีชื่อ {name}")

    def test_ไม่ผูกกับเว็บข่าวเว็บเดียว(self):
        """สัญญาไฟล์ กติกากลางข้อ 1 (4 ธ.ค. บ่าย): ห้ามชื่อไฟล์ รูปแบบลิงก์ หรือรูปแบบรหัสของเว็บข่าวใดในกติกาและคู่มือ
        (รายชื่อคำต้องห้ามคงที่ของชุด C ยังมีชื่อเว็บได้ จึงตรวจแค่รูปแบบที่ใช้หาไฟล์หรือลิงก์)"""
        files = [f for f in NEW.rglob("*") if f.is_file() and f.suffix in (".py", ".md", ".json")]
        self.assertTrue(files)
        for f in files:
            text = f.read_text(encoding="utf-8")
            for bad in ("ryt9.com", "/s/iq/", "ryt9-", r"(\d+)\.md", "RYT9 —"):
                self.assertNotIn(bad, text, f"{f.relative_to(NEW)} มี {bad}")
            if f.name == "AGENTS.md":
                self.assertNotIn("ryt9", text.casefold(), f.relative_to(NEW))

    def test_กล่องjson_ชี้ไฟล์ที่มีอยู่จริง(self):
        doc = json.loads((HERE.parent / "กล่อง.json").read_text(encoding="utf-8"))
        for b in doc["กล่อง"]:
            for f in b.get("ไฟล์", []):
                self.assertTrue((HERE.parent / f).is_file(), f)


if __name__ == "__main__":
    unittest.main()
