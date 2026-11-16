"""How many jobs at once one machine is told to take (queue.want_slots). Needs Mongo, no AI, no Server, no Worker.

Owner 17 Nov 2026: "เพดานมันไม่มีสิ ถ้าฉันรันแล้วค้างนั่นแหละเพดานที่ฉันต้องรู้ด้วยตัวฉันเอง" - there is no ceiling: 32, then
200, were the helper's own guesses. Run: cd server; python -m unittest tests.test_slots
"""
import sys
import unittest
import uuid
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


class WantSlotsTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.db = self.cli[f"anvil_test_slots_{uuid.uuid4().hex[:8]}"]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.db.name)
        self.f = store.for_flow(self.db, f"เพดาน-{uuid.uuid4().hex[:6]}")
        self.addCleanup(self.cli.drop_database, self.f.real.name)
        self.me = {"_id": "w_test_me", "tags": [], "py": []}

    def ready(self, n, workers=None):
        t = q.now() - timedelta(seconds=5)
        self.f.real.jobs.insert_many([{"_id": f"job_{uuid.uuid4().hex}", "status": "READY", "not_before": t,
                                       "created_at": t, "requires": [], "member": None, "workers": workers}
                                      for _ in range(n)])

    def test_sent_to_this_machine_alone_has_no_ceiling(self):
        # "เครื่อง A รัน 50 ตัว" - and 500 too: everything sent to it alone opens a slot
        self.ready(500, workers=[self.me["_id"]])
        self.assertEqual(q.want_slots(self.db, self.me), 500)

    def test_open_work_has_no_ceiling_either(self):
        # work for any machine, with no other machine on: all of it is this machine's
        self.ready(260)
        self.assertEqual(q.want_slots(self.db, self.me), 260)

    def test_a_run_capped_at_n_at_once_still_opens_only_n(self):
        # "รันพร้อมกัน n ชุด" (phase 7 item 75) still decides: 300 waiting, 40 at once -> 40
        t = q.now() - timedelta(seconds=5)
        self.f.real.jobs.insert_many([{"_id": f"job_{uuid.uuid4().hex}", "status": "READY", "not_before": t,
                                       "created_at": t, "requires": [], "member": None, "workers": None,
                                       "run_id": "run_cap", "run_cap": 40} for _ in range(300)])
        self.assertEqual(q.want_slots(self.db, self.me), 40)

    def test_a_paused_machine_takes_nothing(self):
        self.ready(10, workers=[self.me["_id"]])
        self.assertEqual(q.want_slots(self.db, {**self.me, "paused": True}), 0)


if __name__ == "__main__":
    unittest.main()
