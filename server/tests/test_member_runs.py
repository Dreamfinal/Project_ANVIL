"""A member's runs when the member goes, and the runs that keep a factory from being deleted or renamed
(phase 7 item 161). Needs Mongo, no AI, no Server, no Worker.

19 Nov 2026: "โรงงานหาข่าว-Demo" could not be deleted ("กำลังรันอยู่ 1 งาน" with nobody running it): a run Big started
on 10 Nov waited for Big's machine, which only takes Big's jobs, and Big had been taken off the team.
Run: cd server; python -m unittest tests.test_member_runs
"""
import sys
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import members  # noqa: E402
from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402
from anvil.api import _runs_in_the_way  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


class MemberRunsTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.db = self.cli[f"anvil_test_mruns_{uuid.uuid4().hex[:8]}"]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.db.name)
        self.f = store.for_flow(self.db, f"ค้าง-{uuid.uuid4().hex[:6]}")
        self.addCleanup(self.cli.drop_database, self.f.real.name)
        for mid, name, status in (("m_big", "Big", "suspended"), ("m_nu", "นุ", "approved"), ("m_ben", "เบน", "suspended")):
            self.db.members.insert_one({"_id": mid, "name": name, "code": "1234", "status": status, "role": "edit",
                                        "created_at": q.now()})

    def start(self, member=None, by="", statuses=("READY",)):
        """A run with one job per status given (member None = the owner's)."""
        rid = f"run_{self.f.key}_{uuid.uuid4().hex[:20]}"
        self.f.real.runs.insert_one({"_id": rid, "name": self.f.flow, "created_at": q.now(),
                                     **({"member": member, "by": by} if member else {})})
        for s in statuses:
            self.f.real.jobs.insert_one({"_id": f"job_{self.f.key}_{uuid.uuid4().hex[:20]}", "run_id": rid, "status": s,
                                         "member": member, "requires": [], "created_at": q.now(), "lease": None})
        return rid

    def cancelled(self, rid):
        return bool(self.f.real.runs.find_one({"_id": rid}).get("cancelled"))

    def test_removing_a_member_cancels_their_runs_not_finished(self):
        waiting = self.start("m_big", "Big", ("READY",))
        held = self.start("m_big", "Big", ("DONE", "HELD"))
        done = self.start("m_big", "Big", ("DONE",))
        theirs = self.start("m_ben", "เบน", ("READY",))
        owners = self.start(None, "", ("READY",))
        self.assertEqual(next(m for m in members.listing(self.db) if m["member_id"] == "m_big")["open_runs"], 2,
                         "the machines tab says how many runs go with them")
        r = members.remove(self.db, "m_big")
        self.assertEqual(r["cancelled_runs"], 2)
        self.assertTrue(self.cancelled(waiting) and self.cancelled(held))
        self.assertFalse(self.cancelled(done), "a finished run stays as it was in the history")
        self.assertFalse(self.cancelled(theirs) or self.cancelled(owners), "only the member taken off")
        self.assertEqual(self.f.real.jobs.count_documents({"member": "m_big", "status": {"$in": q.BUSY}}), 0)
        self.assertIsNone(self.db.members.find_one({"_id": "m_big"}))

    def test_suspending_keeps_their_runs(self):
        # access can be given back, and the runs go on then
        self.db.members.update_one({"_id": "m_nu"}, {"$set": {"status": "approved"}})
        rid = self.start("m_nu", "นุ", ("READY",))
        members.suspend(self.db, "m_nu")
        self.assertFalse(self.cancelled(rid))
        self.assertEqual(self.f.real.jobs.count_documents({"run_id": rid, "status": "READY"}), 1)

    def test_runs_in_the_way_say_whose_they_are(self):
        self.assertEqual(_runs_in_the_way(self.db, self.f), [])
        self.assertEqual(_runs_in_the_way(self.db, None), [], "a factory with no database has nothing in the way")
        self.start(None, "", ("READY", "CLAIMED"))
        self.start("m_nu", "นุ", ("READY",))
        self.start("m_big", "Big", ("READY",))
        self.start("m_gone", "Ploy", ("READY",))
        self.start("m_ben", "เบน", ("HELD",))  # held: not in the way (as before)
        orphan = f"run_{self.f.key}_{uuid.uuid4().hex[:20]}"
        self.f.real.jobs.insert_one({"_id": f"job_{uuid.uuid4().hex}", "run_id": orphan, "status": "READY", "member": None})
        got = _runs_in_the_way(self.db, self.f)
        whose = sorted((r["who"], r["jobs"]) for r in got)
        self.assertEqual(whose, sorted([
            ("รอบของคุณ", 2), ("รอบของคุณ", 1), ("รอบของ นุ", 1),
            ("รอบของ Big (ถูกระงับสิทธิ์อยู่ งานรอจนกว่าจะคืนสิทธิ์)", 1),
            ("รอบของ Ploy (ลบออกจากทีมแล้ว ไม่มีเครื่องไหนทำให้ได้)", 1)]))
        self.assertIn(orphan, [r["run_id"] for r in got], "a job whose run is not on record still counts")
        self.assertIn("รอบของหัวหน้า", [r["who"] for r in _runs_in_the_way(self.db, self.f, boss_side=False)],
                      "the team web's rename says the owner's runs are the head's")


if __name__ == "__main__":
    unittest.main()
