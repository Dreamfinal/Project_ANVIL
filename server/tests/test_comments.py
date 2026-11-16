"""💬 the request checker: the names a real 4.4 writes (Codex on FMT, 15 Nov 2026) are read, the standard names win."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from anvil import comments  # noqa: E402

FMT = {"request_id": "FMT-44-C1-BOARD", "case_id": "FMT-โอนลูกหนี้มีเงื่อนไข-2026-11-11", "claim_id": "C1-C3",
       "recipient": "คณะกรรมการ FMT (ชื่อผู้ตอบรายบุคคลยังไม่ทราบ)", "role": "เจ้าของข้อเสนอ/บริษัท",
       "question": "โปรดแจกแจงสิ่งตอบแทนที่ FMT ได้รับจากการให้หลักประกัน",
       "evidence": ["D4 Information Memorandum", "D6 ประกาศ SET"],
       "decision_if_answered": "ใช้ระบุประโยชน์ตอบแทนและขอบเขตความเสี่ยงของ FMT",
       "status": "รอคนส่ง", "as_of": "2026-11-12T09:30:08+07:00"}


class CheckTests(unittest.TestCase):
    def test_k1_what_a_real_44_writes_keeps_the_role_the_cutoff_and_what_changes(self):
        got, why = comments.check(dict(FMT))
        self.assertEqual(why, "")
        self.assertEqual(got["recipient"], {"name": "คณะกรรมการ FMT (ชื่อผู้ตอบรายบุคคลยังไม่ทราบ)", "role": "เจ้าของข้อเสนอ/บริษัท"})
        self.assertEqual(got["cutoff_at"], "2026-11-12T09:30:08+07:00")
        self.assertEqual(got["if_answered"], "ใช้ระบุประโยชน์ตอบแทนและขอบเขตความเสี่ยงของ FMT")
        self.assertEqual(got["claim_ids"], ["C1-C3"], "a range is not guessed: 4.4 is to send claim_ids")
        # the standard names win
        std, _ = comments.check({**FMT, "recipient": {"name": "IR", "role": "นักลงทุนสัมพันธ์"},
                                 "cutoff_at": "2026-11-12T08:00+07:00", "if_answered": "แก้ย่อหน้า 3"})
        self.assertEqual((std["recipient"]["role"], std["cutoff_at"], std["if_answered"]),
                         ("นักลงทุนสัมพันธ์", "2026-11-12T08:00+07:00", "แก้ย่อหน้า 3"))
        # as_of that is not a time is not a cutoff (the collect box then uses its own time, as before)
        loose, _ = comments.check({**FMT, "as_of": "ช่วงเช้า"})
        self.assertEqual(loose["cutoff_at"], "")



CASE = "FMT-โอนลูกหนี้มีเงื่อนไข-2026-11-11"
MUST = [{"case_id": CASE, "recipient_id": "FMT-BOARD", "recipient": {"name": "บอร์ด FMT", "role": "ผู้เสนอรายการ"},
         "claim_ids": ["C1", "C3"], "reason": "เหตุผลและสิ่งตอบแทน"},
        {"case_id": CASE, "recipient_id": "FMT-IFA", "recipient": {"name": "IFA ของ FMT", "role": "ผู้ประเมินความเป็นธรรม"},
         "claim_ids": ["C1", "C3"], "reason": "ฐานมูลค่าลูกหนี้"}]


def dossier(**kw):
    """an FMT-shaped file: cutoff 12 Nov 09:30:08, D6 readable (published 11 Nov), D9 blocked by the site"""
    return {"run": {"as_of": "2026-11-12T09:30:08+07:00"}, "active_case": CASE, "must_ask": MUST,
            "sources": {"D6": {"title": "ประกาศ SET วาระ 2-3", "public_from": "2026-11-11T19:39:00+07:00"},
                        "D7": {"title": "ความเห็น IFA", "public_from": "2026-11-12"},
                        "D9": {"title": "Full Detailed News", "public_from": "2026-11-11T19:39:00+07:00"}},
            "document_results": [{"request_id": "D9-CAAR", "source_id": "D9", "status": "blocked"}], **kw}


def said(who, claim, src="D6", **kw):
    return {"recipient_id": who, "claim_ids": [claim], "source_id": src, "locator": "หน้า 3 วาระ 2",
            "quote": "รายการนี้ช่วยให้บริษัทได้วงเงิน", "how_it_answers": "บอกสิ่งตอบแทน", "coverage": "direct", **kw}


def none_found(who, claim, *searched):
    return {"recipient_id": who, "claim_ids": [claim], "searched": [{"source_id": s, "part": "ทั้งฉบับ", "result": r}
                                                                    for s, r in searched]}


class MustAskTests(unittest.TestCase):
    """item 83: who the desk listed is heard through what they published (owner 16 Nov 2026: the factory contacts
    nobody), checked in code"""

    def test_k3_the_board_heard_on_c1_but_not_c3_is_caught(self):
        f = dossier(public_statements=[said("FMT-BOARD", "C1"), said("FMT-IFA", "C1", "D7"), said("FMT-IFA", "C3", "D7")])
        gaps = comments.must_ask_gaps(MUST, [], None, CASE, f)
        self.assertEqual([(g["recipient_id"], g["claim_ids"]) for g in gaps], [("FMT-BOARD", ["C3"])])
        self.assertIn("บอร์ด FMT (FMT-BOARD) ขาด C3", gaps[0]["why"])

    def test_k4_read_and_not_found_goes_on_but_d9_blocked_alone_does_not(self):
        heard = [said("FMT-BOARD", "C1"), said("FMT-IFA", "C1", "D7"), said("FMT-IFA", "C3", "D7")]
        f = dossier(public_statements=heard, no_public_statement=[none_found("FMT-BOARD", "C3", ("D6", "not_found"),
                                                                             ("D9", "unavailable"))])
        self.assertEqual(comments.must_ask_gaps(MUST, [], None, CASE, f), [], "D6 read, nothing on C3: on, with the scope")
        f = dossier(public_statements=heard, no_public_statement=[none_found("FMT-BOARD", "C3", ("D9", "not_found"))])
        gaps = comments.must_ask_gaps(MUST, [], None, CASE, f)
        self.assertIn("เอกสารที่เปิดไม่ได้ไม่นับว่าไม่พบ", gaps[0]["why"], "D9 is blocked: 'not found' in it means nothing")
        self.assertEqual(gaps[-1]["recipient_id"], "FMT-BOARD")
        res = comments.public_results(dossier(public_statements=heard,
                                              no_public_statement=[none_found("FMT-BOARD", "C3", ("D6", "อ่านแล้วไม่พบ"))]), CASE)
        self.assertEqual([(r["recipient_id"], r["status_code"], r["waiting"]) for r in res],
                         [("FMT-BOARD", "public_statement", False), ("FMT-IFA", "public_statement", False),
                          ("FMT-IFA", "public_statement", False), ("FMT-BOARD", "no_public_statement", False)])
        self.assertEqual(res[1]["note"], "เวลาเผยแพร่ยืนยันได้แค่วันที่", "D7 has a day only, the cutoff's own day")

    def test_k5_what_does_not_count(self):
        f = dossier(public_statements=[said("FMT-BOARD", "C1", "D9"),                       # blocked
                                       said("FMT-BOARD", "C3", "D99"),                      # not in the file
                                       said("FMT-IFA", "C1", published_at="2026-11-13"),    # after the cutoff
                                       {**said("FMT-IFA", "C3"), "coverage": "ทั้งหมด"},    # not direct / partial
                                       {**said("FMT-IFA", "C3"), "locator": ""}])
        whys = [g["why"] for g in comments.must_ask_gaps(MUST, [], None, CASE, f)]
        for part in ("D9 ยังเปิดไม่ได้ (blocked)", "ไม่พบ D99", "หลังเวลาตัด", "coverage ต้องเป็น direct หรือ partial",
                     "ขาด locator"):
            self.assertTrue(any(part in w for w in whys), (part, whys))
        # asking someone no longer counts: the factory contacts nobody
        gaps = comments.must_ask_gaps(MUST, [{"request_id": "R1", "recipient_id": "FMT-BOARD", "recipient": {"name": "x"},
                                              "claim_ids": ["C1", "C3"], "question": "?"}], None, CASE, dossier())
        self.assertIn("คำขอ/เลื่อนถามไม่นับแล้ว", gaps[0]["why"])
        self.assertEqual(comments.must_ask_gaps([], [], None, CASE, dossier()), [], "must_ask: [] = the desk said nobody")
        self.assertEqual(comments.must_ask_gaps({"x": 1}, [], None, CASE)[0]["why"], "must_ask ต้องเป็นรายการ")

    def test_k6_the_4_4_that_passed_with_nothing_is_short_of_both(self):
        gaps = comments.must_ask_gaps(MUST, [], None, CASE, dossier())
        self.assertEqual([(g["recipient_id"], g["claim_ids"]) for g in gaps],
                         [("FMT-BOARD", ["C1", "C3"]), ("FMT-IFA", ["C1", "C3"])])


class FlowFileTests(unittest.TestCase):
    def test_k2_a_flow_file_as_it_is_on_disk_is_checked_without_a_crash(self):
        """15 Nov 2026: the flow file of the trial factory sent as it is on disk ({"file": "AGENTS.md"}) was a 500"""
        import uuid
        from pymongo import MongoClient
        from anvil.panelstore import panel_issues
        c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
        name = "anvil_test_k2_" + uuid.uuid4().hex[:8]
        self.addCleanup(c.drop_database, name)
        box = {"id": "b", "kind": "box", "label": "4.4 วางแผน", "executor": {
            "type": "agent", "agents_md": {"file": "AGENTS.md"}, "panel": {"controls": {"sha256": ""}}}}
        self.assertEqual(panel_issues(c[name], {"nodes": [box], "edges": []}), [],
                         "the flow check already says the box has no AGENTS.md")


if __name__ == "__main__":
    unittest.main()
