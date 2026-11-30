"""🧰 a finished change request is kept a day (phase 7 item 230; owner 30 Nov 2026: "เปลี่ยนเป็น 24ชม ลบไปเลย")."""

import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from anvil import store  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


def _ttl(coll, field):
    return next((i.get("expireAfterSeconds") for i in coll.list_indexes() if dict(i["key"]) == {field: 1}), None)


class ExpireTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True)
        self.name = f"anvil_test_ttl_{uuid.uuid4().hex[:8]}"
        self.db = self.cli[self.name]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.name)

    def test_e1_a_new_factory_keeps_a_finished_change_request_one_day(self):
        store.ensure_factory_indexes(self.db)
        self.assertEqual(_ttl(self.db.change_requests, "finished_at"), 24 * 3600)

    def test_e2_a_factory_made_with_seven_days_is_changed_in_place_and_keeps_its_records(self):
        self.db.change_requests.create_index("finished_at", expireAfterSeconds=7 * 24 * 3600)
        self.db.change_requests.insert_one({"_id": "r1", "state": "planned"})  # still to finish: no finished_at
        store.ensure_factory_indexes(self.db)  # was IndexOptionsConflict: every index after it went unmade
        self.assertEqual(_ttl(self.db.change_requests, "finished_at"), 24 * 3600)
        self.assertEqual(self.db.change_requests.count_documents({}), 1)
        self.assertEqual(_ttl(self.db.agents_undo, "at"), 24 * 3600, "the indexes after it are made too")
        store.ensure_factory_indexes(self.db)  # the next start: nothing to change, no error


if __name__ == "__main__":
    unittest.main()
