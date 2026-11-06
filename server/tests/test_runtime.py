"""End-to-end tests: real Server process + real Worker processes + MongoDB (replica set).

Skipped automatically when the ANVIL MongoDB is not running (scripts/mongo-start.ps1).
Each test class run uses its own throw-away database.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER_DIR = HERE.parent
sys.path.insert(0, str(SERVER_DIR))

from anvil.worker import ApiError, Client  # noqa: E402

MONGO_URI = os.environ.get("ANVIL_MONGO_URI", "mongodb://127.0.0.1:27027/?directConnection=true")
JOIN = "test-join-token"


def mongo_ok() -> bool:
    try:
        from pymongo import MongoClient
        MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500).admin.command("ping")
        return True
    except Exception:
        return False


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---- flow helpers -----------------------------------------------------------------------
def box(nid, parent=None, ins=("in",), outs=("out",), executor=None, requires=None, **extra):
    n = {"id": nid, "kind": "box", "parent": parent, "label": nid, "x": 0, "y": 0,
         "inputs": [{"id": p, "name": p, "required": True} for p in ins],
         "outputs": [{"id": p, "name": p} for p in outs],
         "executor": executor or {"type": "passthrough"}, "requires": requires or []}
    n.update(extra)
    return n


def group(nid, parent=None):
    return {"id": nid, "kind": "group", "parent": parent, "label": nid, "x": 0, "y": 0, "w": 300, "h": 200,
            "inputs": [{"id": "gin", "name": "เข้า"}], "outputs": [{"id": "gout", "name": "ออก"}]}


_n = [0]


def edge(a, ap, b, bp, **extra):
    _n[0] += 1
    return {"id": f"e{_n[0]}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}, **extra}


def flow(nodes, edges):
    return {"schema": "anvil-flow/1", "name": "t", "nodes": nodes, "edges": edges}


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient
        cls.tmp = Path(tempfile.mkdtemp(prefix="anvil-test-"))
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.port = free_port()
        cls.url = f"http://127.0.0.1:{cls.port}"
        env = {**os.environ, "ANVIL_DB": cls.dbname, "ANVIL_PORT": str(cls.port), "ANVIL_DATA_DIR": str(cls.tmp),
               "ANVIL_REAP_SECONDS": "0.5", "ANVIL_JOIN_TOKEN": JOIN, "ANVIL_MONGO_URI": MONGO_URI,
               "PYTHONIOENCODING": "utf-8"}
        cls.server_log = open(cls.tmp / "server.log", "wb")
        cls.server = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_api.py")], env=env,
                                      stdout=cls.server_log, stderr=subprocess.STDOUT)
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                urllib.request.urlopen(cls.url + "/api/health", timeout=1)
                break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError("server did not start: " + (cls.tmp / "server.log").read_text("utf-8", "replace"))
        cls.admin = Client(cls.url)
        cls.db = MongoClient(MONGO_URI, tz_aware=True)[cls.dbname]

    @classmethod
    def tearDownClass(cls):
        cls.server.kill()
        cls.server.wait()
        cls.server_log.close()
        cls.db.client.drop_database(cls.dbname)
        cls.db.client.close()

    # -- helpers
    def workers(self, n, tags, slots=2, env=None):
        procs, logs = [], []
        for i in range(n):
            name = f"{self._testMethodName[:20]}-{i}"
            logs.append(open(self.tmp / f"{name}.log", "wb"))
            p = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url,
                                  "--join-token", JOIN, "--name", name, "--tags", ",".join(tags),
                                  "--slots", str(slots), "--key-file", str(self.tmp / f"{name}.json"),
                                  "--workdir", str(self.tmp / "work" / name)],
                                 stdout=logs[-1], stderr=subprocess.STDOUT,
                                 env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})})
            procs.append(p)

        def stop():
            for p in procs:
                p.kill()
                p.wait()
            for f in logs:
                f.close()
        self.addCleanup(stop)
        return procs

    def start(self, f, inputs, **kw):
        v = self.admin.json("POST", "/api/flows/t/publish", f)
        return self.admin.json("POST", "/api/runs", {"version_id": v["version_id"], "inputs": inputs, **kw})["run_id"]

    def wait(self, run_id, timeout=240):
        deadline = time.time() + timeout
        while time.time() < deadline:
            st = self.admin.json("GET", f"/api/runs/{run_id}")
            if st["state"] in ("finished", "cancelled"):
                return st
            time.sleep(0.3)
        self.fail(f"run did not finish: {st}")

    # -- tests
    def test_1_hundred_packets_through_group_of_twenty(self):
        tag = "t1"
        nodes = [box("A", requires=[tag]), group("G"), box("C", requires=[tag])]
        edges = [edge("A", "out", "G", "gin")]
        for i in range(1, 21):
            nodes.append(box(f"g{i}", "G", requires=[tag]))
            if i > 1:
                edges.append(edge(f"g{i-1}", "out", f"g{i}", "in"))
        edges += [edge("G", "gin", "g1", "in"), edge("g20", "out", "G", "gout"), edge("G", "gout", "C", "in")]
        self.workers(3, [tag], slots=2)
        t0 = time.time()
        run = self.start(flow(nodes, edges), [{"box": "A", "port": "in", "data": {"n": i}} for i in range(100)])
        st = self.wait(run)
        took = time.time() - t0
        results = self.admin.json("GET", f"/api/runs/{run}/results")
        ns = sorted(r["data"]["n"] for r in results)
        self.assertEqual(ns, list(range(100)), "every packet arrives exactly once")
        self.assertEqual(st["jobs"], {"DONE": 2200})
        self.assertEqual({r["port"] for r in results}, {"C:out"})
        print(f"\n  100 ซอง × 22 กล่อง = 2200 งาน เสร็จใน {took:.1f} วินาที", file=sys.stderr)

    def test_2_killed_worker_job_moves_to_another_machine(self):
        tag = "t2"
        f = flow([box("A", requires=[tag]), box("S", requires=[tag], executor={"type": "passthrough", "delay": 1.5}),
                  box("C", requires=[tag])],
                 [edge("A", "out", "S", "in"), edge("S", "out", "C", "in")])
        procs = self.workers(3, [tag], slots=1)
        run = self.start(f, [{"box": "A", "port": "in", "data": {"n": i}} for i in range(12)], lease_seconds=3)
        victim = None
        deadline = time.time() + 60
        while victim is None and time.time() < deadline:
            j = self.db.jobs.find_one({"run_id": run, "box": "S", "status": "CLAIMED"})
            if j:
                victim = j["lease"]["worker"]
            time.sleep(0.05)
        self.assertIsNotNone(victim)
        name = self.db.workers.find_one({"_id": victim})["name"]
        procs[int(name.rsplit("-", 1)[1])].kill()  # pull the plug mid-job
        self.wait(run, timeout=120)
        ns = sorted(r["data"]["n"] for r in self.admin.json("GET", f"/api/runs/{run}/results"))
        self.assertEqual(ns, list(range(12)))
        moved = list(self.db.jobs.find({"run_id": run, "history.event": "lease_expired", "history.worker": victim}))
        self.assertTrue(moved, "the killed worker's job was handed to another worker")
        self.assertTrue(all(j["status"] == "DONE" and j["attempt"] >= 2 for j in moved))
        self.assertTrue(all(j["lease"]["worker"] != victim for j in moved))

    def test_3_late_result_rejected_and_retry_is_idempotent(self):
        tag = "t3"
        f = flow([box("A", requires=[tag]), box("B", requires=[tag])], [edge("A", "out", "B", "in")])
        reg = lambda n: Client(self.url).json("POST", "/api/workers/register", {"name": n, "tags": [tag]},
                                              headers={"X-Join-Token": JOIN})
        w1, w2 = Client(self.url, reg("slow")["key"]), Client(self.url, reg("fast")["key"])
        run = self.start(f, [{"box": "A", "port": "in", "data": {"n": 1}}], lease_seconds=2)
        j1 = w1.json("POST", "/api/worker/claim", {"tags": [tag]})["job"]
        self.assertEqual(j1["box"]["id"], "A")
        time.sleep(3.2)  # lease runs out; the reaper puts the job back
        j2 = w2.json("POST", "/api/worker/claim", {"tags": [tag]})["job"]
        self.assertEqual((j2["job_id"], j2["attempt"]), (j1["job_id"], 2))
        out = {"out": [{"items": [], "data": {"n": 1}}]}
        with self.assertRaises(ApiError) as e:
            w1.json("POST", f"/api/worker/jobs/{j1['job_id']}/complete", {"token": j1["token"], "request_id": "r1", "outputs": out})
        self.assertEqual(e.exception.code, "LEASE_LOST")
        body = {"token": j2["token"], "request_id": "r2", "outputs": out}
        first = w2.json("POST", f"/api/worker/jobs/{j2['job_id']}/complete", body)
        again = w2.json("POST", f"/api/worker/jobs/{j2['job_id']}/complete", body)
        self.assertTrue(again.get("replayed"))
        self.assertEqual(first["routed"], 1)
        self.assertEqual(self.db.jobs.count_documents({"run_id": run, "box": "B"}), 1, "retry did not create a second job")
        with self.assertRaises(ApiError) as e:
            w2.json("POST", f"/api/worker/jobs/{j2['job_id']}/complete", {**body, "outputs": {"out": []}})
        self.assertEqual(e.exception.code, "CONFLICTING_REPLAY")

    def test_4_loop_back_stops_at_hop_limit(self):
        tag = "t4"
        f = flow([box("W", ins=("in", "fix"), outs=("draft",), requires=[tag], executor={"type": "passthrough", "port": "draft"},
                      **{"inputs": [{"id": "in", "name": "in", "required": True}, {"id": "fix", "name": "fix", "required": False}]}),
                  box("R", outs=("pass", "fail"), requires=[tag], executor={"type": "passthrough", "port": "fail"})],
                 [edge("W", "draft", "R", "in"), edge("R", "fail", "W", "fix", maxHops=3)])
        self.workers(1, [tag])
        run = self.start(f, [{"box": "W", "port": "in", "data": {"n": 1}}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["dropped"], 1)
        self.assertEqual(st["boxes"]["W"]["DONE"], 4)
        self.assertEqual(st["boxes"]["R"]["DONE"], 4)

    def test_5_join_waits_for_both_branches(self):
        tag = "t5"
        jbox = box("J", ins=("x", "y"), requires=[tag], trigger="join")
        f = flow([box("S", requires=[tag]), box("a", requires=[tag]), box("b", requires=[tag]), jbox],
                 [edge("S", "out", "a", "in"), edge("S", "out", "b", "in"),
                  edge("a", "out", "J", "x"), edge("b", "out", "J", "y")])
        self.workers(2, [tag])
        run = self.start(f, [{"box": "S", "port": "in", "data": {"n": i}} for i in range(5)])
        self.wait(run, timeout=60)
        jobs = list(self.db.jobs.find({"run_id": run, "box": "J"}))
        self.assertEqual(len(jobs), 5)
        self.assertTrue(all(set(j["inputs"]) == {"x", "y"} for j in jobs))
        self.assertEqual(len({j["trace"] for j in jobs}), 5, "each story joined with its own pair")

    def test_6_pipe_counts_follow_the_drawn_pipes(self):
        tag = "t6"
        f = flow([box("A", requires=[tag]), group("G"), box("g1", "G", requires=[tag]), box("g2", "G", requires=[tag]),
                  box("C", requires=[tag])],
                 [edge("A", "out", "G", "gin"), edge("G", "gin", "g1", "in"), edge("g1", "out", "g2", "in"),
                  edge("g2", "out", "G", "gout"), edge("G", "gout", "C", "in")])
        ids = [e["id"] for e in f["edges"]]
        self.workers(1, [tag])
        run = self.start(f, [{"box": "A", "port": "in", "data": {"n": i}} for i in range(5)])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["edges"], {i: 5 for i in ids}, "every drawn pipe, including group ports, carried 5 packets")
        self.assertEqual(st["boxes"]["g1"]["DONE"], 5)

    def test_7_cancel_stops_new_work(self):
        tag = "t7"
        f = flow([box("A", requires=[tag]), box("S", requires=[tag], executor={"type": "passthrough", "delay": 0.4}),
                  box("C", requires=[tag])],
                 [edge("A", "out", "S", "in"), edge("S", "out", "C", "in")])
        self.workers(1, [tag], slots=1)
        run = self.start(f, [{"box": "A", "port": "in", "data": {"n": i}} for i in range(20)])
        time.sleep(1.5)
        r = self.admin.json("POST", f"/api/runs/{run}/cancel")
        self.assertGreater(r["cancelled_jobs"], 0)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["state"], "cancelled")
        self.assertLess(st["results"], 20)
        self.assertEqual(st["jobs"].get("READY", 0) + st["jobs"].get("CLAIMED", 0), 0)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_8_ai_box_reads_inputs_and_picks_its_output_port(self):
        tag = "t8"
        ai = lambda nid, outs, prompt: box(nid, outs=outs, requires=[tag],
                                           executor={"type": "llm-cli", "provider": "codex", "prompt": prompt})
        f = flow([ai("sum", ("out",), "TASK: summarise"), ai("chk", ("pass", "fail"), "TASK: FAIL this one")],
                 [edge("sum", "out", "chk", "in")])
        env = {"ANVIL_CODEX": str(HERE / "fake_codex.cmd"), "ANVIL_TEST_PYTHON": sys.executable}
        self.workers(1, [tag], env=env)
        run = self.start(f, [{"box": "sum", "port": "in", "data": {"text": "ข่าวทดสอบ ANVIL"}}])
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"DONE": 2}, st)
        results = self.admin.json("GET", f"/api/runs/{run}/results")
        self.assertEqual([r["port"] for r in results], ["chk:fail"], "the agent chose the second port")
        body = urllib.request.urlopen(f"{self.url}/api/blobs/{results[0]['items'][0]['sha256']}").read().decode("utf-8")
        self.assertIn("ข่าวทดสอบ ANVIL", body, "typed text travelled through both AI boxes as files")
        self.assertIn("prompt-has-task=True", body)

    def test_9_ai_box_waits_for_a_machine_that_has_the_tool(self):
        f = flow([box("ai", requires=["t9"], executor={"type": "llm-cli", "provider": "claude", "prompt": "x"})], [])
        self.workers(1, ["t9"], env={"ANVIL_CLAUDE": "", "PATH": os.environ.get("SystemRoot", "C:\\Windows")}, slots=1)
        run = self.start(f, [{"box": "ai", "port": "in", "data": {"text": "x"}}])
        time.sleep(4)
        st = self.admin.json("GET", f"/api/runs/{run}")
        self.assertEqual(st["jobs"], {"READY": 1}, "no worker without claude may take the job")
        self.admin.json("POST", f"/api/runs/{run}/cancel")


if __name__ == "__main__":
    unittest.main()
