"""📍 ชิ้นงานอยู่ที่ไหน (owner 26 Nov 2026): where each piece of a run is now, for the run bar's list and a press that
takes the board to that box (stock.run_where; GET /api/runs/{run}/where and the team's /api/team/runs/{run}/where).

Three pieces go into a factory with a group: piece 1 goes all the way (a result at 2.1), piece 2 fails at 1.2 for
good (no ⚠ ทางของงานพัง: it stays there), piece 3 is stopped before 1.2 took it (HELD). The jobs are driven from here
as a machine would, against a Server process of its own. No AI, no Worker.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_run_where
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
import urllib.parse
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from fan import drop_all  # noqa: E402
from test_runtime import MONGO_URI, mongo_ok  # noqa: E402
from test_tool import FAR, Srv  # noqa: E402


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class RunWhereTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient

        from anvil import queue as q
        cls.tmp = Path(tempfile.mkdtemp(prefix="anvil-where-"))
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.db = MongoClient(MONGO_URI, tz_aware=True)[cls.dbname]
        cls.s = Srv(cls.tmp, cls.dbname).start()
        cls.name = f"ที่อยู่-{uuid.uuid4().hex[:4]}"
        ai = {"type": "agent", "provider": "codex", "agents_md": "# หน้าที่\nทำต่อ\n"}

        def box(nid, label, parent):
            return {"id": nid, "kind": "box", "parent": parent, "label": label, "x": 10, "y": 20,
                    "inputs": [{"id": "in", "name": "เข้า", "required": True}],
                    "outputs": [{"id": "out", "name": "ส่งต่อ"}], "executor": ai}
        flow = {"schema": "anvil-flow/1", "name": cls.name, "nodes": [
            {"id": "g1", "kind": "group", "parent": None, "label": "กรุ๊ป 1 หาข่าว", "x": 0, "y": 0, "w": 300, "h": 200,
             "inputs": [{"id": "gin", "name": "เข้า"}], "outputs": [{"id": "gout", "name": "ออก"}]},
            box("a", "1.1", "g1"), box("b", "1.2", "g1"), box("c", "2.1", None)], "edges": [
            {"id": "e1", "from": {"node": "a", "port": "out"}, "to": {"node": "b", "port": "in"}},
            {"id": "e2", "from": {"node": "b", "port": "out"}, "to": {"node": "g1", "port": "gout"}},
            {"id": "e3", "from": {"node": "g1", "port": "gout"}, "to": {"node": "c", "port": "in"}}]}
        s, v = cls.s.req("POST", f"/api/flows/{urllib.parse.quote(cls.name, safe='')}/publish", flow)
        assert s == 200, v
        s, r = cls.s.req("POST", "/api/runs", {"version_id": v["version_id"], "max_attempts": 1,
                                               "inputs": [{"box": "a", "port": "in", "items": [], "data": {"k": k}} for k in (1, 2, 3)]})
        assert s == 200, r
        cls.rid = r["run_id"]
        w = q.register_worker(cls.db, "เครื่องทดสอบ", ["codex"], 4)
        cls.w = cls.db.workers.find_one({"_id": w["worker_id"]})
        f = q.on_run(cls.db, cls.rid)
        cls.k = {f.packets.find_one({"_id": {"$in": list(j["inputs"]["in"])}})["data"]["k"]: j["trace"]
                 for j in f.jobs.find({"box": "a"}, {"inputs": 1, "trace": 1})}

        def take(box, trace):
            got = q.claim(cls.db, cls.w)
            assert got and got["box"]["id"] == box and got["trace"] == trace, (got, box, trace)
            return got

        def ok(got):
            q.complete(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex, {"out": [{"items": [], "data": {"ok": 1}}]})
        for k in (1, 2, 3):
            ok(take("a", cls.k[k]))
        # piece 3's job at 1.2 waits (a machine takes the oldest job first), so pieces 1 and 2 go on before it
        f.jobs.update_many({"box": "b", "trace": cls.k[3]}, {"$set": {"not_before": q.now().replace(year=2099)}})
        ok(take("b", cls.k[1]))
        got = take("b", cls.k[2])
        q.fail(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex, "พังจริง", retryable=False)
        ok(take("c", cls.k[1]))
        s, r = cls.s.req("POST", f"/api/runs/{cls.rid}/stop", {"how": "now"})  # piece 3 waits at 1.2: HELD
        assert s == 200, r

    @classmethod
    def tearDownClass(cls):
        cls.s.stop()
        drop_all(cls.db.client, cls.dbname)
        cls.db.client.close()
        shutil.rmtree(cls.tmp, True)

    def test_w1_each_piece_where_it_is(self):
        s, r = self.s.req("GET", f"/api/runs/{self.rid}/where")
        self.assertEqual(s, 200, r)
        got = [(p["n"], p["trace"], p["kind"], p["node"], p["label"], [g["label"] for g in p["groups"]], p["flow"], p["count"])
               for p in r["pieces"]]
        self.assertEqual(got, [(1, self.k[1], "result", "c", "2.1", [], self.name, 1),
                               (2, self.k[2], "failed", "b", "1.2", ["กรุ๊ป 1 หาข่าว"], self.name, 1),
                               (3, self.k[3], "held", "b", "1.2", ["กรุ๊ป 1 หาข่าว"], self.name, 1)])
        self.assertEqual(r["pieces"][0]["port"], "ส่งต่อ", "a result says the way out it left by")
        self.assertEqual(r["pieces"][1]["groups"], [{"id": "g1", "label": "กรุ๊ป 1 หาข่าว"}], "the group's id, to open it")
        self.assertEqual(r["more"], 0)

    def test_w2_a_piece_taken_on_is_no_longer_there(self):
        """Piece 3 goes on (▶ รันต่อ): it is at 1.2 at work, then a result at 2.1 · the list follows it."""
        from anvil import queue as q
        s, r = self.s.req("POST", f"/api/runs/{self.rid}/resume")
        self.assertEqual(s, 200, r)
        q.on_run(self.db, self.rid).jobs.update_many({"trace": self.k[3]}, {"$set": {"not_before": q.now()}})
        s, r = self.s.req("GET", f"/api/runs/{self.rid}/where")
        self.assertEqual([(p["n"], p["kind"]) for p in r["pieces"] if p["n"] == 3], [(3, "queued")])
        for box in ("b", "c"):
            got = q.claim(self.db, self.w)
            self.assertEqual((got["box"]["id"], got["trace"]), (box, self.k[3]))
            q.complete(self.db, self.w, got["job_id"], got["token"], uuid.uuid4().hex, {"out": [{"items": [], "data": {}}]})
        s, r = self.s.req("GET", f"/api/runs/{self.rid}/where")
        self.assertEqual([(p["n"], p["kind"], p["label"]) for p in r["pieces"] if p["n"] == 3], [(3, "result", "2.1")])

    def test_w3_the_team_reads_an_open_run_only(self):
        from anvil.teamshare import set_shared
        s, m = self.s.req("POST", "/api/members/request", {"name": f"ทีม-{uuid.uuid4().hex[:4]}"}, FAR)
        self.assertEqual(s, 200, m)
        self.assertEqual(self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})[0], 200)
        viewer = {**FAR, "X-Member-Key": m["key"]}
        s, r = self.s.req("GET", f"/api/team/runs/{self.rid}/where", None, viewer)
        self.assertNotEqual(s, 200, "a run of a factory not opened to the team stays closed")
        set_shared(self.db, self.name, True)
        self.addCleanup(set_shared, self.db, self.name, False)
        s, r = self.s.req("GET", f"/api/team/runs/{self.rid}/where", None, viewer)
        self.assertEqual(s, 200, r)
        self.assertEqual(r, self.s.req("GET", f"/api/runs/{self.rid}/where")[1], "the same answer as the owner's")
        s, r = self.s.req("GET", f"/api/runs/{self.rid}/where", None, FAR)
        self.assertNotEqual(s, 200, "the owner's route is the owner's")

    def test_w4_unknown_run(self):
        s, r = self.s.req("GET", "/api/runs/run_nope/where")
        self.assertEqual(s, 404, r)


if __name__ == "__main__":
    unittest.main()
