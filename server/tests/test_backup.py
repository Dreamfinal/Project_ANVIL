"""Backups read each database from its own snapshot (phase 7 item 169, one snapshot per database since 28 Nov
2026): what changes in a database while it is read is not in the backup, the stored files are copied after the
databases, a snapshot MongoDB could not keep falls back to a plain read and the manifest says so, and any other
failure is said, not hidden. Needs MongoDB on 27027.

Run from server/:  .venv\\Scripts\\python.exe -m unittest tests.test_backup
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from bson import json_util  # noqa: E402
from pymongo.errors import OperationFailure  # noqa: E402

from anvil import backup, blobs, store  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


class BackupTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.name = f"anvil_test_backup_{uuid.uuid4().hex[:8]}"
        self.db = self.cli[self.name]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.name)
        self.addCleanup(store.drop_all, self.db)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = mock.patch.dict(os.environ, {"ANVIL_BACKUP_DIR": str(self.tmp / "backups")})
        env.start()
        self.addCleanup(env.stop)
        self.db.aaa_first.insert_one({"_id": 1})  # read first: the moment things change below
        self.db.zzz_later.insert_one({"_id": 1})  # read after that moment
        self.f = store.for_flow(self.db, "โรงงานทดสอบ")
        self.f.packets.insert_one({"_id": "pk1"})
        blobs.put(self.db, b"a file in a packet")

    def make(self):
        return backup.make_backup(self.db, self.tmp, self.tmp / "flows")

    def manifest(self, b):
        with zipfile.ZipFile(b["path"]) as z:
            return json.loads(z.read("manifest.json"))

    def left_over(self):
        return sorted(p.name for p in (self.tmp / "backups").glob("*.part"))

    def test_k1_what_changes_in_a_database_while_it_is_read_is_not_in_it(self):
        """MongoDB 8 does not list collections inside a snapshot (code 72): before item 169 every backup fell
        back to plain reads without saying so. Each database has its own moment, taken when its reading starts:
        a write made while that database is read is not in the backup; one made in a factory before its turn is.
        One snapshot over everything outlived the 300 s MongoDB keeps one (27 Nov 2026)."""
        real, done = json_util.dumps, []

        def meanwhile(doc, *a, **k):
            if not done:  # the first document of the central database: a run moves on meanwhile
                done.append("central")
                self.db.zzz_later.insert_one({"_id": 2})
                self.f.packets.insert_one({"_id": "pk_before_its_turn"})
            elif doc.get("_id") == "pk1" and "factory" not in done:  # the factory's own reading
                done.append("factory")
                self.f.packets.insert_one({"_id": "pk_while_read"})
                blobs.put(self.db, b"stored while the backup reads")
            return real(doc, *a, **k)
        with mock.patch.object(json_util, "dumps", meanwhile):
            b = self.make()
        self.assertEqual(done, ["central", "factory"])
        man = self.manifest(b)
        self.assertIs(man["snapshot"], True, "read from snapshots, not the plain fallback")
        self.assertIs(b["snapshot"], True, "the list of backups says so too")
        self.assertEqual(man["collections"]["zzz_later"], 1, "the document written meanwhile is not in it")
        with zipfile.ZipFile(b["path"]) as z:
            ids = [json_util.loads(x)["_id"] for x in z.read(f"factories/{self.f.key}/packets.jsonl").splitlines()]
        self.assertEqual(sorted(ids), ["pk1", "pk_before_its_turn"],
                         "the factory is as it was when its own reading began: not the piece written during it")
        self.assertEqual(man["blobs"], 2, "the files are listed after the databases: one stored meanwhile is "
                                          "there too (unused), so none a document names can be missing")
        self.assertEqual(self.db.zzz_later.count_documents({}), 2, "the write itself went through")
        self.assertEqual(self.left_over(), [])

    def test_k5_only_the_two_newest_automatic_backups_stay(self):
        """Phase 8 item 281 (owner 16 Dec 2026: "ปรับให้เหลือ 2 เกินลบทิ้ง"): the older automatic ones go, a manual one stays."""
        self.assertEqual(backup.AUTO_KEEP, 2)
        d = backup.backup_dir(self.tmp)
        d.mkdir(parents=True, exist_ok=True)
        for n, kind in enumerate(("manual", "auto", "auto", "auto"), 1):
            p = d / f"anvil-{kind}-2026120{n}-000000.zip"
            p.write_bytes(b"x")
            os.utime(p, (n * 1000, n * 1000))
        backup.prune(self.tmp)
        self.assertEqual(sorted(p.name for p in d.iterdir()), ["anvil-auto-20261203-000000.zip", "anvil-auto-20261204-000000.zip",
                                                               "anvil-manual-20261201-000000.zip"])

    def test_k2_a_snapshot_mongodb_could_not_keep_is_read_plainly_and_says_so(self):
        real, tried = backup._write, []

        def too_old(db, part, flow_dir, kind, snap, *a, **k):
            if snap:
                tried.append(1)
                raise OperationFailure("snapshot too old", code=239)
            return real(db, part, flow_dir, kind, snap, *a, **k)
        with mock.patch.object(backup, "_write", too_old):
            b = self.make()
        self.assertEqual(tried, [1])
        man = self.manifest(b)
        self.assertIs(man["snapshot"], False, "the manifest says it was read plainly")
        self.assertEqual(man["collections"]["zzz_later"], 1)
        self.assertEqual(man["factories"][self.f.key]["collections"]["packets"], 1)
        self.assertEqual(self.left_over(), [])

    def test_k3_any_other_failure_is_said_not_hidden_behind_a_plain_read(self):
        def refused(db, part, flow_dir, kind, snap, *a, **k):
            part.write_bytes(b"half a zip")
            raise OperationFailure("listCollections in a snapshot", code=72)
        with mock.patch.object(backup, "_write", refused):
            with self.assertRaises(OperationFailure) as e:
                self.make()
        self.assertEqual(e.exception.code, 72)
        self.assertEqual(list((self.tmp / "backups").glob("anvil-*.zip")), [], "no backup that looks whole")
        self.assertEqual(self.left_over(), [], "and no half-written one left behind")


    def test_k4_a_file_swept_after_the_list_is_left_out_not_a_failure(self):
        """The files are copied plainly after the databases: blobs.sweep may drop one nothing has named for 7 days
        between the list and its copy. That one is left out; the backup still finishes."""
        import gridfs
        gone = blobs.put(self.db, b"nothing names this")["sha256"]
        real = gridfs.GridFSBucket.open_download_stream

        def swept(bucket, file_id, *a, **k):
            if self.db["blobs.files"].find_one({"_id": file_id}, {"filename": 1})["filename"] == gone:
                raise gridfs.errors.NoFile("swept meanwhile")
            return real(bucket, file_id, *a, **k)
        with mock.patch.object(gridfs.GridFSBucket, "open_download_stream", swept):
            b = self.make()
        man = self.manifest(b)
        self.assertIs(man["snapshot"], True)
        self.assertEqual(man["blobs"], 1, "the swept file is left out, the other is there")
        with zipfile.ZipFile(b["path"]) as z:
            self.assertNotIn(f"blobs/{gone}", z.namelist())
        self.assertEqual(self.left_over(), [])


if __name__ == "__main__":
    unittest.main()
