"""How many jobs at once one machine is told to take (queue.want_slots). Needs Mongo, no AI, no Server, no Worker.

Owner 17 Nov 2026: "เพดานมันไม่มีสิ ถ้าฉันรันแล้วค้างนั่นแหละเพดานที่ฉันต้องรู้ด้วยตัวฉันเอง" - there is no ceiling: 32, then
200, were the helper's own guesses. Run: cd server; python -m unittest tests.test_slots
"""
import os
import sys
import unittest
import uuid
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402

MONGO_URI = os.environ.get("ANVIL_MONGO_URI", "mongodb://127.0.0.1:27027/?directConnection=true")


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

    # a claim looks at every limit in one look before it takes anything (queue._no_room, phase 8 item 278)

    def job(self, box, age, **more):
        t = q.now() - timedelta(seconds=age)
        d = {"_id": f"job_{uuid.uuid4().hex}", "status": "READY", "not_before": t, "created_at": t, "requires": [], "member": None,
             "workers": None, "run_id": "run_a", "box": box, "attempt": 0, "version_id": "v", "inputs": {}, "trace": "tr", **more}
        self.f.real.jobs.insert_one(d)
        return d["_id"]

    def take(self):
        """What claim() takes, without the box's own text (there is no flow version here)."""
        from unittest import mock

        class Took(Exception):
            pass
        with mock.patch.object(q, "_version", side_effect=Took):
            try:
                self.assertIsNone(q.claim(self.db, self.me))
                return None
            except Took:
                return self.f.real.jobs.find_one({"status": "CLAIMED"}, sort=[("lease.claimed_at", -1)])["_id"]

    def test_a_full_box_does_not_hide_the_work_behind_it(self):
        # 40 older jobs of a box at its "ทำพร้อมกัน 1": the claim looked at the 25 oldest and gave up
        self.f.real.box_counters.insert_one({"_id": "box:full", "running": 1})
        for k in range(40):
            self.job("full", 100 - k, concurrency=1, box_counter="box:full")
        free = self.job("free", 5)
        store.mark_busy(self.f)
        self.assertEqual(self.take(), free)
        self.assertIsNone(self.take(), "only the full box is left")
        self.assertEqual(self.f.real.box_counters.find_one({"_id": "box:full"})["running"], 1)
        self.f.real.box_counters.update_one({"_id": "box:full"}, {"$set": {"running": 0}})
        self.assertIsNotNone(self.take(), "a place came free")

    def test_run_and_box_limits(self):
        for k in range(3):
            self.job("a", 50 - k, run_cap=2)
        for k in range(3):
            self.job("b", 40 - k, run_id="run_b", run_cap=9, box_cap=1)
        other = self.job("c", 1, run_id="run_b", run_cap=9)
        store.mark_busy(self.f)
        self.assertEqual(q.want_slots(self.db, self.me), 2 + 1 + 1)
        got = [self.take() for _ in range(5)]
        by = {j["_id"]: (j["run_id"], j["box"]) for j in self.f.real.jobs.find({"status": "CLAIMED"})}
        self.assertEqual([by.get(x) for x in got], [("run_a", "a"), ("run_a", "a"), ("run_b", "b"), ("run_b", "c"), None])
        self.assertIn(other, got)
        self.assertEqual(q.want_slots(self.db, self.me), 4, "what it holds, nothing more to take")


if __name__ == "__main__":
    unittest.main()
