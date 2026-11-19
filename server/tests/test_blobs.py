"""🧹 Stored files nothing names (phase 7 item 166): what keeps a file, what the sweep deletes, and a file used
while the sweep looks is kept. Needs MongoDB on 27027.

Run from server/:  .venv\\Scripts\\python.exe -m unittest tests.test_blobs
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from anvil import blobs, store  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


class BlobTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.name = f"anvil_test_blobs_{uuid.uuid4().hex[:8]}"
        self.db = self.cli[self.name]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.name)
        self.addCleanup(store.drop_all, self.db)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))

    def put(self, data: bytes, days_old: float = 8) -> str:
        """A stored file last used days_old days ago."""
        h = blobs.put(self.db, data)["sha256"]
        then = datetime.now(timezone.utc) - timedelta(days=days_old)
        self.db[blobs.FILES].update_many({"filename": h}, {"$set": {"uploadDate": then, "metadata.used_at": then}})
        return h

    def stored(self, h: str) -> bool:
        f = self.db[blobs.FILES].find_one({"filename": h})
        return f is not None and self.db[blobs.CHUNKS].count_documents({"files_id": f["_id"]}) > 0

    def test_b1_the_same_bytes_are_stored_once_and_marked_used(self):
        a = blobs.put(self.db, b"one")
        old = self.db[blobs.FILES].find_one({"filename": a["sha256"]})["metadata"]["used_at"]
        b = blobs.put(self.db, b"one")
        self.assertEqual(a, b)
        self.assertEqual(a["size"], 3)
        self.assertEqual(self.db[blobs.FILES].count_documents({"filename": a["sha256"]}), 1)
        self.assertGreaterEqual(self.db[blobs.FILES].find_one({"filename": a["sha256"]})["metadata"]["used_at"], old)
        self.assertEqual(blobs.read(self.db, a["sha256"]), b"one")
        self.assertEqual(blobs.have(self.db, [a["sha256"], "0" * 64, a["sha256"]]), {a["sha256"]})
        with self.assertRaises(blobs.Missing):
            blobs.read(self.db, "0" * 64)

    def test_b2_what_keeps_a_file_and_what_does_not(self):
        in_doc = self.put(b"named in a field deep in a document")
        as_key = self.put(b"named as a key")
        in_text = self.put(b"named inside a longer text")
        in_factory = self.put(b"named by a piece in a factory's own database")
        on_disk = self.put(b"named by a flow file in a project folder")
        inner = self.put(b"named only inside another kept file")
        outer = self.put(json.dumps({"nodes": [{"executor": {"script": {"sha256": inner}}}]}).encode())
        nobody = self.put(b"nobody names this, 8 days old")
        in_binary = self.put(b"named only inside a picture")
        picture = self.put(b"\x89PNG\x00\x00" + in_binary.encode())  # binary: its bytes name no file
        fresh = self.put(b"nobody names this, stored yesterday", days_old=1)
        self.db.settings.insert_one({"_id": "x", "deep": [{"ref": {"sha256": in_doc}}], "map": {as_key: 1},
                                     "note": f"the file sha256:{in_text}.", "outer": outer, "pic": picture})
        f = store.for_flow(self.db, "โรงงานทดสอบ")
        f.packets.insert_one({"_id": "pk1", "items": [{"name": "a.txt", "sha256": in_factory}]})
        proj = self.tmp / "โปรเจกต์" / "กล่อง"
        proj.mkdir(parents=True)
        (proj.parent / "ผัง.anvil.json").write_text(json.dumps({"nodes": [{"ref": on_disk}]}), encoding="utf-8")

        got = blobs.unused(self.db, [self.tmp / "โปรเจกต์", self.tmp / "ไม่มีโฟลเดอร์นี้"])
        self.assertEqual(got["files"], 2, got)  # nobody, in_binary
        self.assertEqual(got["in_use"]["files"], 8, got)
        self.assertEqual(got["recent"]["files"], 1, "unused, but newer than 7 days")
        self.assertEqual(got["named_in_files"], 1, "inner, through outer")
        self.assertEqual(got["total"]["files"], 11)
        for h in (in_doc, as_key, in_text, in_factory, on_disk, inner, outer, nobody, in_binary, picture, fresh):
            self.assertTrue(self.stored(h), "counting deletes nothing")

        out = blobs.sweep(self.db, [self.tmp / "โปรเจกต์"])
        self.assertEqual((out["deleted"], out["kept_now"]), (2, 0), out)
        self.assertEqual(out["freed"], len(b"nobody names this, 8 days old") + len(b"named only inside a picture"))
        for h in (nobody, in_binary):
            self.assertFalse(self.stored(h), "deleted, its chunks too")
            self.assertEqual(self.db[blobs.CHUNKS].count_documents({}), self.db[blobs.FILES].count_documents({}),
                             "every chunk left belongs to a file left (each file here is one chunk)")
        for h in (in_doc, as_key, in_text, in_factory, on_disk, inner, outer, picture, fresh):
            self.assertTrue(self.stored(h))
        self.assertEqual(blobs.unused(self.db, [self.tmp / "โปรเจกต์"])["files"], 0, "nothing left to sweep")

    def test_b3_a_file_used_while_the_sweep_looks_is_kept(self):
        """The race the one place is for: a worker's result names a file the sweep already found unnamed."""
        h = self.put(b"a worker is about to name this")
        other = self.put(b"really unused")
        real = blobs._named_in_files

        def meanwhile(c, kept, known):
            n = real(c, kept, known)
            self.assertEqual(blobs.have(self.db, [h]), {h})  # after the snapshot: the sweep did not see it
            return n
        with mock.patch.object(blobs, "_named_in_files", meanwhile):
            out = blobs.sweep(self.db, [])
        self.assertEqual((out["deleted"], out["kept_now"]), (1, 1), out)
        self.assertTrue(self.stored(h))
        self.assertFalse(self.stored(other))

    def test_b4_a_file_named_after_the_snapshot_was_named_before_it_too(self):
        """A copy of a reference made while the sweep reads (a piece moved to a store box) comes from a document
        the snapshot holds, so the file is kept."""
        h = self.put(b"moved piece")
        f = store.for_flow(self.db, "โรงงานทดสอบ")
        f.packets.insert_one({"_id": "old", "items": [{"sha256": h}]})
        real = blobs._named_in_databases

        def move(c, known):
            out = real(c, known)
            f.packets.insert_one({"_id": "new", "items": [{"sha256": h}]})
            f.packets.delete_one({"_id": "old"})
            return out
        with mock.patch.object(blobs, "_named_in_databases", move):
            out = blobs.sweep(self.db, [])
        self.assertEqual(out["deleted"], 0, out)
        self.assertTrue(self.stored(h))

    def test_b5_drop_leaves_a_file_stored_again_a_moment_ago(self):
        """An edit-history point trimmed while a new point stores the same flow."""
        h = blobs.put(self.db, b"flow")["sha256"]
        self.assertEqual(blobs.drop(self.db, h), 0)
        self.assertTrue(self.stored(h))
        self.put(b"flow", days_old=1)
        self.assertEqual(blobs.drop(self.db, h), 1)
        self.assertFalse(self.stored(h))

    def test_b7_a_check_writes_only_a_mark_older_than_an_hour(self):
        """A write waits for the disk: checking a file used a moment ago is one read (test_fac2 was slower)."""
        fresh = blobs.put(self.db, b"uploaded a moment ago")["sha256"]
        mark = self.db[blobs.FILES].find_one({"filename": fresh})["metadata"]["used_at"]
        self.assertEqual(blobs.have(self.db, [fresh]), {fresh})
        self.assertEqual(self.db[blobs.FILES].find_one({"filename": fresh})["metadata"]["used_at"], mark, "not written")
        old = self.put(b"used two hours ago", days_old=2 / 24)
        before = self.db[blobs.FILES].find_one({"filename": old})["metadata"]["used_at"]
        self.assertEqual(blobs.have(self.db, [old, fresh]), {old, fresh})
        self.assertGreater(self.db[blobs.FILES].find_one({"filename": old})["metadata"]["used_at"], before, "marked again")
        self.assertLess(blobs.TOUCH_EVERY * 24, blobs.GRACE, "a mark may lag an hour: far below the 7 days")

    def test_b6_an_upload_in_parts_is_marked_used(self):
        data = b"x" * 10
        import hashlib
        h = hashlib.sha256(data).hexdigest()
        up = blobs.open_upload(self.db, h)
        up.write(data)
        up.close()
        self.assertEqual(blobs.read(self.db, h), data)
        self.assertIn("used_at", self.db[blobs.FILES].find_one({"filename": h})["metadata"])
        self.assertEqual(blobs.unused(self.db, [])["recent"]["files"], 1)


if __name__ == "__main__":
    unittest.main()
