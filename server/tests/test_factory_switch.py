"""Phase 7 item 251: ⏰ the Server's timer loop looks only at factories something of which waits for it, and
⏸ a factory switched off is not looked at, its jobs are not taken and no run of it starts.
Owner 2 Dec 2026: "บางโรงงาน … ทีมแค่ทำทิ้งไว้ แล้วไม่ได้เข้าไปดูหรือใช้นานแล้ว มันก็ไม่ควรจะเดินตรวจ" ·
"ปุ่มปิดเปิดโรงงานก็ยังต้องมีอยู่ บางโรงงานไม่ได้ใช้เลย แค่เก็บไว้ดูเฉยๆ จะเชคทำไมอะ".
Needs Mongo only (no Server, no Worker). Run: cd server; python -m unittest tests.test_factory_switch
"""
import sys
import unittest
import uuid
from datetime import timedelta
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402
from anvil.bodies import FactoriesSwitch, FactorySwitch  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


def flow(name):
    box = {"id": "a", "kind": "box", "parent": None, "label": "a", "x": 0, "y": 0,
           "inputs": [{"id": "in", "name": "in", "required": True}], "outputs": [{"id": "out", "name": "out"}],
           "executor": {"type": "agent", "provider": "codex", "agents_md": "TASK: ตอบ\n"}, "requires": ["t"]}
    return {"schema": "anvil-flow/1", "name": name, "nodes": [box], "edges": []}


class Case(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.db = store.guarded(self.cli[f"anvil_test_switch_{uuid.uuid4().hex[:8]}"])
        self.addCleanup(self.cli.close)
        self.addCleanup(lambda: [self.cli.drop_database(n) for n in self.cli.list_database_names()
                                 if n == self.db.name or n.startswith(self.db.name + "_f_")])
        self.f = store.for_flow(self.db, f"สวิตช์-{uuid.uuid4().hex[:6]}")
        self.idle = store.for_flow(self.db, f"ทิ้งไว้-{uuid.uuid4().hex[:6]}")

    def start(self):
        vid = q.publish(self.db, self.f.flow, flow(self.f.flow), library=False)["version_id"]
        return q.start_run(self.db, vid, [{"box": "a", "port": "in", "data": {"text": "x"}}])["run_id"]

    def ticked(self):
        return {f.key for f in store.to_tick(self.db)[0]}

    def settle(self):
        awake, since = store.to_tick(self.db)
        q.settle(awake, since)


class TimerLoopTests(Case):
    def test_after_the_first_look_a_factory_with_nothing_waiting_is_not_looked_at(self):
        self.assertEqual(self.ticked(), {self.f.key, self.idle.key}, "the first look (after a start) is at every factory")
        self.settle()
        self.assertEqual(self.ticked(), set(), "nothing waits for the timer loop: no factory is looked at")

    def test_a_run_starting_wakes_its_factory_only(self):
        self.settle()
        self.start()
        self.assertEqual(self.ticked(), {self.f.key})

    def test_a_factory_stays_awake_while_a_timer_counts_down_and_sleeps_after(self):
        self.settle()
        self.f.real.gate_timers.insert_one({"_id": "t1", "run_id": "r", "gate": "g", "due_at": q.now() + timedelta(hours=1)})
        store.wake(self.f)  # what a gate does when it starts a timer
        self.settle()
        self.assertEqual(self.ticked(), {self.f.key}, "the timer still counts: looked at again")
        self.f.real.gate_timers.delete_many({})
        self.settle()
        self.assertEqual(self.ticked(), set())

    def test_runs_that_wait_keep_their_factory_awake(self):
        for i, ser in enumerate([{"wait": True}, {"next_in": q.now()}, {"until": q.now() + timedelta(minutes=5)}]):
            self.f.real.runs.delete_many({})
            self.f.real.runs.insert_one({"_id": f"run_{i}", "series": ser, "created_at": q.now()})
            store.wake(self.f)
            self.settle()
            self.assertEqual(self.ticked(), {self.f.key}, ser)
        self.f.real.runs.update_many({}, {"$set": {"held": True}})  # stopped: nothing waits any more
        self.settle()
        self.assertEqual(self.ticked(), set())

    def test_a_chain_that_goes_on_keeps_its_factory_awake(self):
        self.f.real.runs.insert_one({"_id": "run_l", "created_at": q.now(), "held": True,
                                     "loop": {"chain": "run_l", "round": 1, "next_at": q.now() + timedelta(minutes=9)}})
        store.wake(self.f)
        self.settle()
        self.assertEqual(self.ticked(), {self.f.key}, "between rounds the next one is the loop's to start")
        self.f.real.runs.update_one({"_id": "run_l"}, {"$set": {"loop.done": True}})
        self.settle()
        self.assertEqual(self.ticked(), set())

    def test_a_wake_during_the_look_is_not_lost(self):
        self.settle()
        awake, since = store.to_tick(self.db)
        store.wake(self.f)  # a run started while the loop was looking at the others
        q.settle(awake, since)
        self.assertEqual(self.ticked(), {self.f.key})

    def test_every_factory_is_looked_at_again_after_a_while(self):
        self.settle()
        old = store.TICK_ALL_SECONDS
        store.TICK_ALL_SECONDS = 0.0
        try:
            self.assertEqual(self.ticked(), {self.f.key, self.idle.key}, "a wake missed somewhere is late, never stuck")
        finally:
            store.TICK_ALL_SECONDS = old


class SwitchTests(Case):
    def test_the_switch_takes_only_true_or_false(self):
        self.assertTrue(FactorySwitch.model_validate({"on": False}).on is False)
        for bad in ({}, {"on": "false"}, {"on": 0}, {"on": None}, {"on": False, "all": True}):
            with self.assertRaises(ValidationError, msg=bad):
                FactorySwitch.model_validate(bad)

    def test_switched_off_it_is_not_looked_at_and_its_jobs_are_not_taken(self):
        rid = f"run_{self.f.key}_{uuid.uuid4().hex[:20]}"
        self.f.real.runs.insert_one({"_id": rid, "created_at": q.now(), "held": True})
        t = q.now() - timedelta(seconds=5)
        self.f.real.jobs.insert_one({"_id": f"job_{uuid.uuid4().hex}", "run_id": rid, "status": "HELD", "not_before": t,
                                     "created_at": t, "requires": [], "member": None, "workers": None})
        self.assertEqual(q.switch_factory(self.db, self.f.flow, False, "หัวหน้า"), {"name": self.f.flow, "on": False})
        self.assertTrue(store.is_off(self.f))
        self.assertIn(self.f.flow, store.off_names(self.db))
        self.f.real.jobs.update_many({}, {"$set": {"status": "READY"}})  # left over, put in by hand
        store.mark_busy(self.f)
        self.assertNotIn(self.f.key, {f.key for f in store.busy_factories(self.db)}, "its jobs are not taken")
        self.assertNotIn(self.f.key, self.ticked(), "the timer loop does not look at it")
        self.assertIn(self.f.key, {f.key for f in store.all_factories(self.db)}, "it is still there to look at")

    def test_no_run_of_a_factory_switched_off_starts(self):
        q.switch_factory(self.db, self.f.flow, False, "หัวหน้า")
        with self.assertRaises(q.QueueError) as e:
            self.start()
        self.assertEqual(e.exception.code, "FACTORY_OFF")
        self.assertIn("ปิดอยู่", e.exception.message)
        self.assertEqual(self.f.real.runs.count_documents({}), 0)
        q.switch_factory(self.db, self.f.flow, True, "หัวหน้า")
        self.assertFalse(store.is_off(self.f))
        self.start()
        self.assertEqual(self.f.real.jobs.count_documents({"status": "READY"}), 1)

    def claim(self, rid):
        self.f.real.jobs.update_many({"run_id": rid}, {"$set": {"status": "CLAIMED"}})

    def test_it_is_not_switched_off_while_a_machine_works_on_a_job_of_it(self):
        rid = self.start()
        self.claim(rid)
        with self.assertRaises(q.QueueError) as e:
            q.switch_factory(self.db, self.f.flow, False, "หัวหน้า")
        self.assertEqual(e.exception.code, "RUNS_GOING")
        self.assertIn("เครื่องกำลังทำงานอยู่ 1 งาน", e.exception.message)
        self.assertEqual(e.exception.detail, {"runs": [rid]})
        self.assertFalse(store.is_off(self.f))

    def test_a_run_whose_jobs_wait_for_a_machine_waits_while_it_is_off(self):
        """Owner 2 Dec 2026: old runs of members' machines that never took their jobs kept ลูปเทสนักเขียน from being
        switched off, and the owner had no ⏹ for them ("ปุ่มหยุดมันโชวเครื่องใครเครื่องมัน")."""
        rid = self.start()
        self.assertEqual(q.switch_factory(self.db, self.f.flow, False, "หัวหน้า"), {"name": self.f.flow, "on": False})
        self.assertNotIn(self.f.key, {f.key for f in store.busy_factories(self.db)}, "its waiting job is not taken")
        self.assertEqual(self.f.real.jobs.count_documents({"run_id": rid, "status": "READY"}), 1, "nor lost")
        q.switch_factory(self.db, self.f.flow, True, "หัวหน้า")
        self.assertIn(self.f.key, {f.key for f in store.busy_factories(self.db)}, "switched on, it is taken at once")
        q.stop_run(self.db, rid, "now")

    def test_a_run_that_waits_for_its_boxes_is_switched_off_with_it(self):
        rid = f"run_{self.f.key}_{uuid.uuid4().hex[:20]}"
        self.f.real.runs.insert_one({"_id": rid, "created_at": q.now(), "series": {"wait": True}})
        q.switch_factory(self.db, self.f.flow, False, "หัวหน้า")
        self.assertTrue(store.is_off(self.f))
        self.assertTrue(self.f.real.runs.find_one({"_id": rid})["series"]["wait"], "it still waits, as it was")


class ManyAtOnce(Case):
    """⏸ / ▶ many factories at once (owner 2 Dec 2026: "ปิดโรงงานทุกโรงงานทีเดียวได้ หรือปิดเฉพาะหมวดๆ")."""

    def setUp(self):
        super().setUp()
        from anvil import api
        self.api = api
        old = api.get_db
        api.get_db = lambda: self.db
        self.addCleanup(setattr, api, "get_db", old)

    def test_the_pick_is_names_or_all_never_left_out(self):
        self.assertEqual(FactoriesSwitch.model_validate({"on": False, "names": ["a"]}).names, ["a"])
        self.assertTrue(FactoriesSwitch.model_validate({"on": True, "all": True}).all)
        for bad in ({"on": False}, {"on": False, "names": []}, {"on": False, "all": False},
                    {"on": False, "names": ["a"], "all": True}, {"on": "false", "all": True}, {"names": ["a"]}):
            with self.assertRaises(ValidationError, msg=bad):
                FactoriesSwitch.model_validate(bad)

    def test_a_group_is_switched_off_but_the_one_with_a_run_going_stays_on(self):
        rid = self.start()
        self.f.real.jobs.update_many({"run_id": rid}, {"$set": {"status": "CLAIMED"}})  # in a machine's hands
        r = self.api._factories_switch([self.f.flow, self.idle.flow], False, "หัวหน้า", None)
        self.assertEqual(r["done"], [self.idle.flow])
        self.assertEqual([(x["name"], x["runs"]) for x in r["refused"]], [(self.f.flow, [rid])])
        self.assertTrue(store.is_off(self.idle))
        self.assertFalse(store.is_off(self.f))
        r = self.api._factories_switch([self.idle.flow], True, "หัวหน้า", None)
        self.assertEqual((r["done"], r["refused"]), ([self.idle.flow], []))
        self.assertFalse(store.is_off(self.idle))

    def test_a_name_no_factory_has_switches_nothing(self):
        from anvil.projects import ProjectError
        with self.assertRaises(ProjectError) as e:
            self.api._factories_switch([self.idle.flow, "ไม่มีโรงงานนี้"], False, "หัวหน้า", None)
        self.assertEqual(e.exception.status, 404)
        self.assertFalse(store.is_off(self.idle), "nothing is switched when one name is wrong")

    def test_the_team_switches_only_what_is_opened_to_it(self):
        from anvil.teamshare import ShareError
        with self.assertRaises(ShareError):
            self.api._factories_switch([self.idle.flow], False, "สมาชิก", {self.f.flow})
        self.assertFalse(store.is_off(self.idle))


if __name__ == "__main__":
    unittest.main()
