"""📄 คลังเอกสาร (phase 7 item 81): reading the text, Thai marks, when published, bot pages, versions."""

import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from anvil import docstore  # noqa: E402
from pdf_helper import tiny_pdf  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"
SET_URL = "https://weblink.set.or.th/dat/news/202611/0000NWS121120260845442830T.pdf"
LONG = ("The board approved a CNY 240 million loan facility secured by trade receivables of the company and its "
        "subsidiary for working capital until the end of 2027 subject to terms")
BOT_PAGE = b'<html>\n<head>\n<META NAME="robots" CONTENT="noindex,nofollow">\n<script src="/_Incapsula_Resource?SWJIYLWA=x">\n</script>\n<body>\n</body></html>\n'


class TextTests(unittest.TestCase):
    def test_t1_thai_marks_from_the_private_area_come_back_as_letters(self):
        # ก + low mai ek (PUA) + sara aa · น + nikhahit + mai ek + sara aa (sara am in two pieces)
        text, n = docstore.fix_thai("กา นํ่า")
        self.assertEqual(text, "ก่า น่ำ")
        self.assertEqual(n, 2)
        good = docstore.text_quality("[หน้า 1]\n" + "บริษัท กุ่ม ทำกำไร 33.0 ล้านบาท " * 20, 1)
        self.assertEqual(good["status"], "ok", good)
        bad = docstore.text_quality("[หน้า 1]\n" + "บริษ ั ท ก ่ ำไร " * 20, 1)
        self.assertEqual(bad["status"], "garbled", bad)
        empty = docstore.text_quality("[หน้า 1]\n\n[หน้า 2]\n", 2)
        self.assertEqual(empty["status"], "no_text", "a scanned PDF has pages but no words")

    def test_t2_pages_and_sections_are_marked_so_a_box_can_point_back(self):
        got = docstore.read_text(tiny_pdf("Board resolution 2026"), "application/pdf", "u")
        self.assertEqual((got["kind"], got["pages"]), ("pdf", 1))
        self.assertTrue(got["text"].startswith("[หน้า 1]\n"), got["text"][:40])
        self.assertIn("Board resolution 2026", got["text"])
        page = ("<html><head><title>ข่าว</title><script>x()</script></head><body><nav>เมนู</nav><h1>มติคณะกรรมการ</h1>"
                "<p>อนุมัติ</p><table><tr><td>วงเงิน</td><td>240</td></tr></table><h2>เงื่อนไข</h2><p>ผิดนัด</p></body></html>")
        got = docstore.read_text(page.encode("utf-8"), "text/html; charset=utf-8", "u")
        self.assertEqual((got["kind"], got["pages"]), ("html", 2))
        self.assertIn("[ส่วน 1]\n## มติคณะกรรมการ", got["text"])
        self.assertIn("วงเงิน | 240", got["text"], "a table row keeps its cells together")
        self.assertIn("[ส่วน 2]\n## เงื่อนไข", got["text"])
        self.assertNotIn("เมนู", got["text"])
        self.assertNotIn("x()", got["text"])

    def test_t2b_a_page_the_layout_way_gives_nothing_for_is_read_the_plain_way(self):
        """FMT's 268-page IFA opinion (15 Nov 2026): layout gave 0 words, plain gave 120,241"""
        from unittest import mock
        from pypdf import PageObject
        real = PageObject.extract_text

        def layout_blind(page, *a, **k):
            return "" if k.get("extraction_mode") == "layout" else real(page, *a, **k)
        with mock.patch.object(PageObject, "extract_text", autospec=True, side_effect=layout_blind):
            got = docstore.read_text(tiny_pdf(LONG), "application/pdf", "u")
        self.assertIn("working capital", got["text"])
        self.assertEqual(got["quality"]["status"], "ok", got["quality"])
        self.assertEqual(got["quality"]["plain_pages"], 1)
        self.assertIn("อ่านแบบธรรมดา", got["quality"]["note"])

    def test_t3_every_publish_time_says_where_it_came_from(self):
        hints = docstore.published(SET_URL, {"CreationDate": "D:20261112084500+07'00'"}, "Wed, 12 Nov 2026 01:46:00 GMT")
        self.assertEqual(hints[0], {"at": "2026-11-12T08:45:44+07:00", "from": "เลขเวลาในชื่อไฟล์ SET (เวลาไทย)"})
        self.assertEqual(hints[1]["from"], "วันสร้างที่บันทึกใน PDF")
        self.assertEqual(hints[2]["at"], "2026-11-12T01:46:00+00:00")
        self.assertEqual(docstore.published("https://example.com/a.pdf", {}, None), [])

    def test_t4_a_bot_check_page_is_named_not_worked_around(self):
        self.assertIn("Incapsula", docstore.turned_away(200, "text/html", BOT_PAGE, SET_URL))
        self.assertIn("403", docstore.turned_away(403, "text/html", b"", SET_URL))
        self.assertIsNone(docstore.turned_away(404, "text/html", b"not found", SET_URL), "a plain 404 is a failure, not a bot check")
        self.assertIsNone(docstore.turned_away(200, "application/pdf", tiny_pdf("x"), SET_URL))
        self.assertIn("หน้าเว็บสั้นๆ", docstore.turned_away(200, "text/html", b"<html><body></body></html>", SET_URL))


class StoreTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True)
        self.name = f"anvil_test_docs_{uuid.uuid4().hex[:8]}"
        self.db = self.cli[self.name]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.name)

    def test_s1_same_url_new_bytes_is_a_new_version_and_the_old_one_stays(self):
        url = "https://example.com/ประกาศ.pdf"
        docstore.want(self.db, url, "blocked", "เว็บส่งหน้ากันโปรแกรมอัตโนมัติ", {"request_id": "R1", "reason": "ตรวจวันมีผล"}, "f", "run", "1.2.2")
        self.assertEqual([w["url"] for w in docstore.wanted(self.db)], [url])
        first = docstore.upload(self.db, url, tiny_pdf("version one"), "", "เบน10")
        self.assertEqual((first["version"], first["source"], first["by"], first["kind"]), (1, "upload", "เบน10", "pdf"))
        self.assertEqual(docstore.wanted(self.db), [], "the file someone dropped in fills what was wanted")
        again = docstore.upload(self.db, url, tiny_pdf("version one"), "", "หัวหน้า")
        self.assertEqual(again["version"], 1, "the same bytes again is not a new version")
        second = docstore.upload(self.db, url, tiny_pdf("version two"), "application/pdf", "หัวหน้า")
        self.assertEqual(second["version"], 2)
        self.assertNotEqual(second["sha256"], first["sha256"])
        self.assertEqual(docstore.lookup(self.db, url)["sha256"], second["sha256"], "a lookup gives the newest")
        versions = self.db.doc_urls.find_one({"_id": url})["versions"]
        self.assertEqual([v["sha256"] for v in versions], [first["sha256"], second["sha256"]], "the old version stays")
        import gridfs
        text = gridfs.GridFSBucket(self.db, bucket_name="blobs").open_download_stream_by_name(first["text_sha256"]).read()
        self.assertIn(b"version one", text, "the text of the old version is still there to quote")
        self.assertTrue(first["captured_at"].endswith("+00:00"), first["captured_at"])
        with self.assertRaises(ValueError):
            docstore.upload(self.db, "ไม่ใช่ลิงก์", b"x", "", "หัวหน้า")


    def test_s2_a_document_read_by_an_older_way_is_read_again_when_looked_up(self):
        url = "https://example.com/ifa.pdf"
        first = docstore.upload(self.db, url, tiny_pdf(LONG), "application/pdf", "หัวหน้า")
        self.assertEqual(first["text_quality"]["status"], "ok")
        # as it was kept before READER 2: no text found
        self.db.doc_store.update_one({"_id": first["sha256"]}, {"$unset": {"reader": ""},
                                     "$set": {"quality": {"status": "no_text", "note": "", "words": 0}}})
        again = docstore.lookup(self.db, url)
        self.assertEqual(again["text_quality"]["status"], "ok", "read again with the better reader")
        self.assertEqual(self.db.doc_store.find_one({"_id": first["sha256"]})["reader"], docstore.READER)
        self.assertEqual(docstore.lookup(self.db, url)["text_quality"]["status"], "ok")

if __name__ == "__main__":
    unittest.main()
