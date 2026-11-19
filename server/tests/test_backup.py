"""Backups read from one snapshot of the database (phase 7 item 169): what changes while a backup is made is not
in it, a snapshot MongoDB could not keep falls back to a plain read and the manifest says so, and any other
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

    def test_k1_what_changes_while_the_backup_is_made_is_not_in_it(self):
        """MongoDB 8 does not list collections inside a snapshot (code 72): before item 169 every backup fell
        back to plain reads without saying so. Writes made while the backup reads land after its snapshot."""
        real, done = json_util.dumps, []

        def meanwhile(doc, *a, **k):
            if not done:  # the first document of the first collection: a run moves on meanwhile
                done.append(1)
                self.db.zzz_later.insert_one({"_id": 2})
                self.f.packets.insert_one({"_id": "pk2"})
                blobs.put(self.db, b"stored while the backup reads")
            return real(doc, *a, **k)
        with mock.patch.object(json_util, "dumps", meanwhile):
            b = self.make()
        self.assertEqual(done, [1])
        man = self.manifest(b)
        self.assertIs(man["snapshot"], True, "read from one snapshot, not the plain fallback")
        self.assertIs(b["snapshot"], True, "the list of backups says so too")
        self.assertEqual(man["collections"]["zzz_later"], 1, "the document written meanwhile is not in it")
        self.assertEqual(man["factories"][self.f.key]["collections"]["packets"], 1, "nor the piece in the factory")
        self.assertEqual(man["blobs"], 1, "nor the file stored meanwhile")
        self.assertEqual(self.db.zzz_later.count_documents({}), 2, "the write itself went through")
        self.assertEqual(self.left_over(), [])

    def test_k2_a_snapshot_mongodb_could_not_keep_is_read_plainly_and_says_so(self):
        real, tried = backup._write, []

        def too_old(db, part, flow_dir, kind, s, *a, **k):
            if s is not None:
                tried.append(1)
                raise OperationFailure("snapshot too old", code=239)
            return real(db, part, flow_dir, kind, s, *a, **k)
        with mock.patch.object(backup, "_write", too_old):
            b = self.make()
        self.assertEqual(tried, [1])
        man = self.manifest(b)
        self.assertIs(man["snapshot"], False, "the manifest says it was read plainly")
        self.assertEqual(man["collections"]["zzz_later"], 1)
        self.assertEqual(man["factories"][self.f.key]["collections"]["packets"], 1)
        self.assertEqual(self.left_over(), [])

    def test_k3_any_other_failure_is_said_not_hidden_behind_a_plain_read(self):
        def refused(db, part, flow_dir, kind, s, *a, **k):
            part.write_bytes(b"half a zip")
            raise OperationFailure("listCollections in a snapshot", code=72)
        with mock.patch.object(backup, "_write", refused):
            with self.assertRaises(OperationFailure) as e:
                self.make()
        self.assertEqual(e.exception.code, 72)
        self.assertEqual(list((self.tmp / "backups").glob("anvil-*.zip")), [], "no backup that looks whole")
        self.assertEqual(self.left_over(), [], "and no half-written one left behind")


if __name__ == "__main__":
    unittest.main()
