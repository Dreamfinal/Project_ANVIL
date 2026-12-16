"""Everybody sees a run that goes (phase 8 item 275, owner 14 Dec 2026: "อยากให้ตอนกดรันงาน คนอื่นก็มองเห็นเส้น มองเห็น
หลอดการทำงานด้วย"): queue.going_runs, GET /api/flows/{name}/going, the board's pulse and the team's twin.
No AI, no Worker.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_going_runs
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
import urllib.parse
import uuid
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402
from fan import drop_all  # noqa: E402
from test_runtime import MONGO_URI, mongo_ok  # noqa: E402
from test_tool import FAR, Srv  # noqa: E402


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class WhichRunsGo(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True)
        self.db = self.cli[f"anvil_test_going_{uuid.uuid4().hex[:8]}"]
        self.f = store.for_flow(self.db, f"วิ่ง-{uuid.uuid4().hex[:6]}")
        self.addCleanup(self.cli.close)
        self.addCleanup(drop_all, self.cli, self.db.name)
        self.n = 0

    def start(self, statuses=(), **run):
        self.n += 1
        rid = f"run_{self.f.key}_{uuid.uuid4().hex[:20]}"
        self.f.real.runs.insert_one({"_id": rid, "name": self.f.flow, "created_at": q.now() + timedelta(seconds=self.n), **run})
        for s in statuses:
            self.f.real.jobs.insert_one({"_id": f"job_{uuid.uuid4().hex}", "run_id": rid, "status": s, "box": "a", "created_at": q.now()})
        return rid

    def going(self, member=None):
        return q.going_runs(self.db, self.f.flow, member)

    def test_who_pressed_and_whose_it_is(self):
        mine = self.start(["READY"])
        nu = self.start(["CLAIMED", "DONE"], member="m_nu", by="นุ")
        top = self.start(["READY"], admin="m_top", by="Top")
        clock = self.start(["READY"], trigger={"clock": "g"})
        want = [(mine, "หัวหน้า"), (nu, "นุ"), (top, "Top"), (clock, "Server")]
        self.assertEqual([(r["run_id"], r["who"]) for r in self.going()], want, "the first started first")
        self.assertEqual([r["mine"] for r in self.going()], [True, False, False, True])
        self.assertEqual([r["mine"] for r in self.going("m_nu")], [False, True, False, False])
        self.assertEqual([r["mine"] for r in self.going("m_top")], [False, False, True, False], "an admin's run is theirs")

    def test_only_what_moves(self):
        self.start(["DONE"])                                                        # finished
        self.start(["CLAIMED"], cancelled=True)                                     # cancelled
        self.start(["DONE", "HELD"], held=True)                                     # stopped with work left
        self.start([], held=True, series={"wait": {"a": 1}})                        # 📡 stopped
        self.start(["DONE"], loop={"chain": "x", "round": 1, "next_run": "y"})      # the next round took over
        kept = self.start(["DONE"])
        self.f.real.gate_held.insert_one({"run_id": kept, "kind": "join"})          # only kept at a gate
        self.assertEqual(self.going(), [])
        stopping = self.start(["CLAIMED", "HELD"], held=True)
        watching = self.start([], series={"wait": {"a": 1}})
        spaced = self.start(["DONE"], series={"next_in": 5})
        between = self.start(["DONE"], loop={"chain": "x", "round": 2})
        timed = self.start(["DONE"])
        self.f.real.gate_timers.insert_one({"run_id": timed, "due_at": q.now()})
        self.assertEqual([r["run_id"] for r in self.going()], [stopping, watching, spaced, between, timed])

    def test_no_more_than_a_page_can_ask_about(self):
        all_of_them = [self.start(["READY"]) for _ in range(q.GOING_MAX + 3)]
        self.assertEqual([r["run_id"] for r in self.going()], all_of_them[3:], "the newest ones")

    def test_a_factory_that_never_ran(self):
        self.assertEqual(q.going_runs(self.db, "ไม่มี"), [])


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class TheRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient
        cls.tmp = Path(tempfile.mkdtemp(prefix="anvil-going-"))
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.db = MongoClient(MONGO_URI, tz_aware=True)[cls.dbname]
        cls.s = Srv(cls.tmp, cls.dbname).start()

    @classmethod
    def tearDownClass(cls):
        cls.s.stop()
        drop_all(cls.db.client, cls.dbname)
        cls.db.client.close()
        shutil.rmtree(cls.tmp, True)

    def member(self, role):
        s, m = self.s.req("POST", "/api/members/request", {"name": f"ทีม-{uuid.uuid4().hex[:4]}"}, FAR)
        self.assertEqual(s, 200, m)
        self.assertEqual(self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})[0], 200)
        return m["member_id"], {**FAR, "X-Member-Key": m["key"]}

    def test_a_viewer_sees_the_owners_run_of_an_open_factory(self):
        from anvil.teamshare import set_shared
        name = f"วิ่ง-{uuid.uuid4().hex[:4]}"
        at = f"/api/flows/{urllib.parse.quote(name, safe='')}"
        team = at.replace("/api/", "/api/team/", 1)
        flow = {"schema": "anvil-flow/1", "name": name, "edges": [], "nodes": [
            {"id": "a", "kind": "box", "parent": None, "label": "1", "x": 0, "y": 0,
             "inputs": [{"id": "in", "name": "เข้า", "required": True}], "outputs": [{"id": "out", "name": "ออก"}],
             "executor": {"type": "agent", "provider": "codex", "agents_md": "# งาน\nเขียน\n"}}]}
        self.assertEqual(self.s.req("PUT", at, flow)[0], 200)
        s, v = self.s.req("POST", f"{at}/publish", flow)
        self.assertEqual(s, 200, v)
        s, r = self.s.req("POST", "/api/runs", {"version_id": v["version_id"], "inputs": [{"box": "a", "port": "in", "items": [], "data": {"k": 1}}]})
        self.assertEqual(s, 200, r)
        _, viewer = self.member("view")
        self.assertEqual(self.s.req("GET", f"{team}/going", None, viewer)[0], 404, "not opened to the team")
        self.assertEqual(self.s.req("GET", f"{at}/going", None, FAR)[0], 403, "the owner's route is the owner's")
        set_shared(self.db, name, True)
        s, g = self.s.req("GET", f"{team}/going", None, viewer)
        self.assertEqual(s, 200, g)
        self.assertEqual([(x["run_id"], x["who"], x["mine"]) for x in g["runs"]], [(r["run_id"], "หัวหน้า", False)])
        s, st = self.s.req("GET", f"/api/team/runs/{r['run_id']}", None, viewer)
        self.assertEqual((s, st["state"], st["boxes"]["a"]["READY"], st["mine"]), (200, "running", 1, False))
        self.assertIn(self.s.req("POST", f"/api/team/runs/{r['run_id']}/stop", {"how": "now"}, viewer)[0], (401, 403), "seeing is not stopping")
        # the owner's board: with the rest it asks, and only told again when it changed
        s, p = self.s.req("GET", f"{at}/pulse?parts=going&v=")
        self.assertEqual((s, p["going"]), (200, self.s.req("GET", f"{at}/going")[1]))
        self.assertTrue(self.s.req("GET", f"{at}/pulse?parts=going&v={p['v']}")[1]["same"])
        self.assertEqual(self.s.req("POST", f"/api/runs/{r['run_id']}/cancel")[0], 200)
        self.assertEqual(self.s.req("GET", f"{team}/going", None, viewer)[1], {"runs": []})


if __name__ == "__main__":
    unittest.main()
