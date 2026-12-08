"""🌳 Family tree and the round count of 🧭 ดูเส้นทาง (phase 7 item 270). Run with the replica set on port 27027, like
test_runtime. The family is written straight into two factories' databases (no worker): a news put in at ▶ that one
job split into 3 stories, one story written twice (a redo), one story still waiting, one copy kept in a store, and what
was written sent across to another factory that made its result of it."""

import json
import socket
import threading
import unittest
import uuid
from urllib.request import Request, urlopen
from unittest.mock import patch

import uvicorn

from anvil import api, lineage, queue as q, store
from anvil.db import connect
from anvil.factories import INBOX


class FamilyTreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = "test_family_tree_" + uuid.uuid4().hex[:12]
        cls.central = connect(db_name=cls.name)
        cls.a = store.for_flow(cls.central, "ต้นทาง")
        cls.b = store.for_flow(cls.central, "ปลายทาง")
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        cls.port = sock.getsockname()[1]
        api.app.dependency_overrides[api.require_admin] = lambda: None
        cls.api_server = uvicorn.Server(uvicorn.Config(api.app, lifespan="off", log_level="error"))
        cls.api_thread = threading.Thread(target=cls.api_server.run, kwargs={"sockets": [sock]}, daemon=True)
        cls.api_thread.start()
        a, b, t = cls.a, cls.b, q.now()
        ra, rb = "run_a" + uuid.uuid4().hex[:6], "run_b" + uuid.uuid4().hex[:6]
        cls.ra = ra
        a.runs.insert_one({"_id": ra, "created_at": t})
        b.runs.insert_one({"_id": rb, "created_at": t})
        pk = lambda f, pid, **kw: f.packets.insert_one({"_id": pid, "trace": "tr_1", "items": [], "created_at": q.now(), **kw})  # noqa: E731
        job = lambda f, jid, box, took, status="DONE", run=ra, old=False, trace="tr_1": f.jobs.insert_one(  # noqa: E731
            {"_id": jid, "run_id": run, "box": box, "trace": trace, "status": status, "inputs": {"in": took},
             **({} if old else {"took": took}), "created_at": q.now()})
        made = lambda jid, box, n: {"box": box, "port": "out", "job": jid, "n": n}  # noqa: E731
        pk(a, "pk_news", run_id=ra, origin=None, data={"title": "ข่าวรวมวันนี้"})
        job(a, "job_split", "split", ["pk_news"])
        for n in range(3):  # one job, three stories: the same trace, a split
            pk(a, f"pk_s{n}", run_id=ra, origin=made("job_split", "split", n), data={"title": f"เรื่องที่ {n + 1}"})
        # a copy of story 1 kept in a store (the same node: the same origin)
        pk(a, "pk_s0_kept", run_id=ra, origin=made("job_split", "split", 0), sink=True, sink_port="st:in", kept=True)
        # story 2 written, by a job from before jobs.took (found by run + trace + what it got), then written again
        job(a, "job_w1", "write", ["pk_s1"], old=True)
        pk(a, "pk_w1", run_id=ra, origin=made("job_w1", "write", 0), sent_to={"flow": "ปลายทาง", "inbox": "in", "id": "ib_t1"})
        job(a, "job_w1b", "write", ["pk_s1"])
        pk(a, "pk_w1b", run_id=ra, origin=made("job_w1b", "write", 0), sink=True, sink_port="write:out")
        # story 3 waits for its writer
        job(a, "job_w2", "write", ["pk_s2"], status="READY")
        # the other factory took what was written and made its result of it
        store.central(cls.central)[INBOX].insert_one({"_id": "ib_t1", "flow": "ปลายทาง", "inbox": "in", "status": "taken",
                                                      "run_id": rb, "from": {"flow": "ต้นทาง", "run": ra, "packet": "pk_w1"}})
        pk(b, "pk_in", run_id=rb, trace="tr_b", origin={"box": "in", "port": "out", "from": {"flow": "ต้นทาง", "run": ra, "packet": "pk_w1"}})
        job(b, "job_post", "post", ["pk_in"], run=rb, trace="tr_b")
        pk(b, "pk_post", run_id=rb, trace="tr_b", origin=made("job_post", "post", 0), sink=True, sink_port="post:out")

    @classmethod
    def tearDownClass(cls):
        api.app.dependency_overrides.pop(api.require_admin, None)
        cls.api_server.should_exit = True
        cls.api_thread.join(timeout=5)
        for f in (cls.a, cls.b):
            cls.central.client.drop_database(f.real.name)
        cls.central.client.drop_database(cls.name)
        cls.central.client.close()

    def setUp(self):
        replacement = patch.object(api, "get_db", return_value=self.central)
        replacement.start()
        self.addCleanup(replacement.stop)

    def tree(self, flow, piece, may_see=lambda flow: True):
        t = lineage.family_tree(self.central, flow, piece, may_see)
        return t, {n["packet"]: n for n in t["nodes"]}

    def test_rounds_are_counted_on_the_piece_own_way(self):
        """Story 2 and 3 went to `write` in the same run and story (trace): counted by trace, story 2's second write
        said round 3. On its own way it came to `write` once."""
        way = lineage.piece_path(self.central, self.ra, "pk_w1b", lambda flow: True)
        self.assertEqual([(s.get("box"), s.get("round")) for s in way["steps"]], [(None, None), ("split", 1), ("write", 1)])
        self.assertEqual(way["total"]["again"], 0)

    def test_tree_from_any_piece_starts_at_the_root(self):
        for flow, piece in (("ต้นทาง", "pk_s2"), ("ต้นทาง", "job_w2"), ("ปลายทาง", "pk_post"), ("ปลายทาง", "ib_t1")):
            t, _ = self.tree(flow, piece)
            self.assertEqual((t["nodes"][0]["packet"], t["nodes"][0]["title"]), ("pk_news", "ข่าวรวมวันนี้"), (flow, piece))

    def test_split_redo_waiting_and_across_factories(self):
        t, by = self.tree("ปลายทาง", "pk_post")
        root = t["nodes"][0]
        stories = [t["nodes"][c] for c in root["children"]]
        self.assertEqual([s["title"] for s in stories], ["เรื่องที่ 1", "เรื่องที่ 2", "เรื่องที่ 3"])
        self.assertEqual([s["again"] for s in stories], [0, 0, 0], "one job made the three: a split")
        self.assertEqual((by["pk_s0"]["copies"], [p["text"] for p in by["pk_s0"]["places"]]), (2, ["อยู่ใน st"]))
        written = [t["nodes"][c] for c in by["pk_s1"]["children"]]
        self.assertEqual([(w["packet"], w["again"]) for w in written], [("pk_w1", 0), ("pk_w1b", 1)], "written again: a redo")
        self.assertEqual([p["text"] for p in by["pk_s2"]["places"]], ["รอคิวที่ write"])
        across = [t["nodes"][c] for c in by["pk_w1"]["children"]]
        self.assertEqual([(x["flow"], x["packet"]) for x in across], [("ปลายทาง", "pk_in")])
        self.assertEqual((by["pk_post"]["here"], by["pk_post"]["places"][0]["state"]), (True, "end"))
        self.assertEqual(sum(n["here"] for n in t["nodes"]), 1)
        s = t["summary"]
        self.assertEqual((s["nodes"], s["factories"], s["splits"], s["again"], t["cut"]), (8, 2, 1, 1, False))
        self.assertEqual(s["states"], {"end": 3, "wait": 1})

    def test_a_factory_not_opened_is_said_by_name(self):
        """A team member who may see only ต้นทาง: the tree stops at what was sent, the other factory named."""
        t, by = self.tree("ต้นทาง", "pk_s1", may_see=lambda flow: flow == "ต้นทาง")
        self.assertEqual(by["pk_w1"]["children"], [])
        self.assertEqual([(p["text"], p["state"]) for p in by["pk_w1"]["places"]],
                         [("ส่งไปโรงงาน ปลายทาง (หัวหน้ายังไม่ได้เปิดโรงงานนี้ให้ทีม)", "sent")])
        self.assertNotIn("ปลายทาง", {n["flow"] for n in t["nodes"]})
        # asked from a piece of the hidden factory's side, the climb stays in the factory asked
        t2, _ = self.tree("ปลายทาง", "pk_post", may_see=lambda flow: flow == "ปลายทาง")
        self.assertEqual(t2["nodes"][0]["packet"], "pk_in")

    def test_route_and_refusals(self):
        def get(path):
            with urlopen(Request(f"http://127.0.0.1:{self.port}{path}"), timeout=30) as r:
                return json.loads(r.read())
        from urllib.parse import quote
        got = get(f"/api/flows/{quote('ต้นทาง')}/tree?piece=pk_s1")
        self.assertEqual(got["summary"]["nodes"], 8)
        for bad in ("pk_nothing", "ib_nothing"):
            with self.assertRaises(Exception) as e:
                get(f"/api/flows/{quote('ต้นทาง')}/tree?piece={bad}")
            self.assertIn("404", str(e.exception))
        with self.assertRaises(Exception) as e:  # not a piece id: refused by the form, nothing guessed
            get(f"/api/flows/{quote('ต้นทาง')}/tree?piece=everything")
        self.assertIn("422", str(e.exception))

    def test_new_jobs_say_what_they_took(self):
        """_new_job writes every piece the job got in `took` (indexed), so the tree finds it in any run."""
        src = open(q.__file__, encoding="utf-8").read()
        self.assertIn('"took": [pid for ids in inputs.values() for pid in ids]', src)
        self.assertIn("took_1", self.a.jobs.index_information())


if __name__ == "__main__":
    unittest.main()
