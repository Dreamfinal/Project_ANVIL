"""End-to-end tests: real Server process + real Worker processes + MongoDB (replica set).

Skipped automatically when the ANVIL MongoDB is not running (scripts/mongo-start.ps1).
Each test class run uses its own throw-away database.
"""

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER_DIR = HERE.parent
sys.path.insert(0, str(SERVER_DIR))
sys.path.insert(0, str(HERE))  # pdf_helper

from anvil.worker import ApiError, Client  # noqa: E402
from fan import FanDB, drop_all  # noqa: E402
from pdf_helper import tiny_pdf  # noqa: E402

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


def gate(nid, gtype, ins, outs, **cfg):
    return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0, "gate": {"type": gtype, **cfg},
            "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs]}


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
               "ANVIL_REAP_SECONDS": "0.5", "ANVIL_JOIN_TOKEN": JOIN, "ANVIL_MONGO_URI": MONGO_URI, "ANVIL_BACKUP_HOURS": "0",
               "ANVIL_CHECK_CACHE": "1",  # a saved version kept in memory must not be changed by its readers (item 143)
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
        cls.db = FanDB(MongoClient(MONGO_URI, tz_aware=True)[cls.dbname])

    @classmethod
    def tearDownClass(cls):
        cls.server.kill()
        cls.server.wait()
        cls.server_log.close()
        drop_all(cls.db.client, cls.dbname)
        cls.db.client.close()

    # -- helpers
    def workers(self, n, tags, slots=2, env=None, label="", args=()):
        procs, logs, names = [], [], []
        for i in range(n):
            name = f"{self._testMethodName[:20]}{label}-{i}"
            names.append(name)
            logs.append(open(self.tmp / f"{name}.log", "wb"))
            p = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url,
                                  "--join-token", JOIN, "--name", name, "--tags", ",".join(tags),
                                  "--slots", str(slots), "--key-file", str(self.tmp / f"{name}.json"),
                                  "--workdir", str(self.tmp / "work" / name), *args],
                                 stdout=logs[-1], stderr=subprocess.STDOUT,
                                 env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})})
            procs.append(p)

        def stop():
            for p in procs:
                p.kill()
                p.wait()
            for f in logs:
                f.close()
            # GET /api/workers lists the 200 oldest machines: without this the suite's own dead ones fill the list and a
            # later test never sees its new machine (14 Dec 2026, test_r7b)
            self.db.workers.delete_many({"name": {"$in": names}})
        self.addCleanup(stop)
        return procs

    def start(self, f, inputs, **kw):
        v = self.admin.json("POST", "/api/flows/t/publish", f)
        return self.admin.json("POST", "/api/runs", {"version_id": v["version_id"], "inputs": inputs, **kw})["run_id"]

    def member_start(self, name, ip, tags, env):
        """🔒 Claude runs only as a member's run on their own machine (phase 7 item 248): a member approved, their
        machine (the ticket) with these tags and environment, and start(f, inputs, **kw) for their runs."""
        far = {"X-Forwarded-For": ip}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": name}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        me = self._testMethodName[:20]
        log = open(self.tmp / f"{me}-member.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", r["ticket"],
                              "--name", f"{me}-pc", "--tags", ",".join(tags), "--slots", "2",
                              "--key-file", str(self.tmp / f"{me}-member.json"), "--workdir", str(self.tmp / "work" / f"{me}-member")],
                             stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8", **env})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        fname = f"{me}-ทีม"
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": fname}}, upsert=True)

        def start(f, inputs, **kw):
            v = web.json("POST", "/api/team/flows/" + urllib.parse.quote(fname) + "/publish",
                         {"flow": {**f, "name": fname}}, headers=key)
            return web.json("POST", "/api/team/runs", {"version_id": v["version_id"], "inputs": inputs, **kw}, headers=key)["run_id"]
        return start

    def wait(self, run_id, timeout=240, states=("finished", "cancelled")):
        deadline = time.time() + timeout
        while time.time() < deadline:
            st = self.admin.json("GET", f"/api/runs/{run_id}")
            if st["state"] in states:
                return st
            time.sleep(0.3)
        self.fail(f"run did not finish: {st}")

    # -- tests
    def test_pulse_one_question_for_the_board(self):
        """Phase 7 item 98: what the owner's board asked on six clocks comes in one question, the same answers as the
        six; asked again with the fingerprint of an answer and nothing changed, only "same" comes back."""
        name = "pulse-test"
        parts = "workers,valves,inbox,server_run"
        p = self.admin.json("GET", f"/api/flows/{name}/pulse?parts={parts}")
        self.assertEqual(set(p) - {"v"}, {"workers", "pending_members", "valves", "schedule", "inbox", "server_run"})
        self.assertEqual(p["valves"], self.admin.json("GET", f"/api/valves?flow={name}"))
        self.assertEqual(p["schedule"], self.admin.json("GET", f"/api/flows/{name}/schedule"))
        self.assertEqual(p["inbox"], self.admin.json("GET", f"/api/flows/{name}/inbox"))
        self.assertEqual(p["server_run"], self.admin.json("GET", f"/api/flows/{name}/server-run"))
        self.assertEqual(sorted(w["worker_id"] for w in p["workers"]["workers"]),
                         sorted(w["worker_id"] for w in self.admin.json("GET", "/api/workers")["workers"]))
        # only what is asked for
        only = self.admin.json("GET", f"/api/flows/{name}/pulse?parts=valves")
        self.assertEqual(set(only) - {"v"}, {"valves", "schedule"})
        # nothing changed: "same"; a valve turned: the new answer
        again = self.admin.json("GET", f"/api/flows/{name}/pulse?parts=valves&v={only['v']}")
        self.assertEqual(again, {"v": only["v"], "same": True})
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "valve1", "open": False})
        moved = self.admin.json("GET", f"/api/flows/{name}/pulse?parts=valves&v={only['v']}")
        self.assertNotIn("same", moved)
        self.assertEqual(moved["valves"], {"valve1": False})
        self.assertNotEqual(moved["v"], only["v"])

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
        run = self.start(flow(nodes, edges), [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(100)])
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
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(12)], lease_seconds=3)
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
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}], lease_seconds=2)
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
        run = self.start(f, [{"box": "W", "port": "in", "blank": True, "data": {"n": 1}}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["dropped"], 1)
        self.assertEqual(st["boxes"]["W"]["DONE"], 4)
        self.assertEqual(st["boxes"]["R"]["DONE"], 4)

    def test_4b_past_the_hop_limit_goes_down_the_fail_pipe(self):
        """Owner 25 Nov 2026: "ถ้าเป็นการแก้งานฉันให้วนไม่เกิน 3 นะ ถ้าเกินลงไปพักงานเลย". The checker sends the draft
        back once more than its pipe allows: the piece goes out of the checker's ⚠ ทางของงานพัง into the store, with
        why, not dropped. A checker without one still drops it (test_4)."""
        tag = "t4b"
        f = flow([box("W", ins=("in", "fix"), outs=("draft",), requires=[tag], executor={"type": "passthrough", "port": "draft"},
                      **{"inputs": [{"id": "in", "name": "in", "required": True}, {"id": "fix", "name": "fix", "required": False}]}),
                  box("R", outs=("pass", "fail", "hold"), requires=[tag], executor={"type": "passthrough", "port": "fail"},
                      on_fail="hold"),
                  gate("st", "store", ["in"], ["out"])],
                 [edge("W", "draft", "R", "in"), edge("R", "fail", "W", "fix", maxHops=3), edge("R", "hold", "st", "in")])
        self.workers(1, [tag])
        run = self.start(f, [{"box": "W", "port": "in", "blank": True, "data": {"n": 1}}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["dropped"], 0)
        self.assertEqual((st["boxes"]["W"]["DONE"], st["boxes"]["R"]["DONE"]), (4, 4), "three rounds back, then held")
        held = list(self.db.packets.find({"run_id": run, "sink_port": "st:in"})) or \
            list(self.db.packets.find({"run_id": run, "route": {"$regex": "^R:hold>st:in"}}))
        self.assertEqual(len(held), 1, "the piece is in the store")
        self.assertEqual((held[0]["data"]["n"], held[0]["data"]["status"]), (1, "FAILED"))
        self.assertIn("วนครบ 3 รอบ", held[0]["data"]["failed"]["error"])
        # 🧭 ดูเส้นทาง (item 200): every lap is a station of its own, the how-many-th time it came to the box said
        path = self.admin.json("GET", f"/api/runs/{run}/path?packet={held[0]['_id']}")
        self.assertEqual([(s["kind"], s.get("label"), s.get("round")) for s in path["steps"]],
                         [("start", None, None)] + [(k, b, n) for n in (1, 2, 3, 4) for k, b in (("box", "W"), ("box", "R"))])
        self.assertEqual((path["total"]["stations"], path["total"]["again"]), (8, 6))

    def test_5_join_waits_for_both_branches(self):
        tag = "t5"
        jbox = box("J", ins=("x", "y"), requires=[tag], trigger="join")
        f = flow([box("S", requires=[tag]), box("a", requires=[tag]), box("b", requires=[tag]), jbox],
                 [edge("S", "out", "a", "in"), edge("S", "out", "b", "in"),
                  edge("a", "out", "J", "x"), edge("b", "out", "J", "y")])
        self.workers(2, [tag])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(5)])
        self.wait(run, timeout=60)
        jobs = list(self.db.jobs.find({"run_id": run, "box": "J"}))
        self.assertEqual(len(jobs), 5)
        self.assertTrue(all(set(j["inputs"]) == {"x", "y"} for j in jobs))
        self.assertEqual(len({j["trace"] for j in jobs}), 5, "each story joined with its own pair")
        # 🧭 ดูเส้นทาง (item 200): the walk follows J's first input (x, from a); what came by y is said beside it
        out = self.admin.json("GET", f"/api/runs/{run}/results")[0]
        path = self.admin.json("GET", f"/api/runs/{run}/path?packet={out['packet']}")
        self.assertEqual([s.get("label") for s in path["steps"]], [None, "S", "a", "J"])
        j = path["steps"][-1]
        self.assertEqual(j["got_port"], "x")
        self.assertEqual([(x["port"], x["from"]) for x in j["side"]], [("y", "b")])
        self.assertEqual(j["side_more"], 0)

    def test_6_pipe_counts_follow_the_drawn_pipes(self):
        tag = "t6"
        f = flow([box("A", requires=[tag]), group("G"), box("g1", "G", requires=[tag]), box("g2", "G", requires=[tag]),
                  box("C", requires=[tag])],
                 [edge("A", "out", "G", "gin"), edge("G", "gin", "g1", "in"), edge("g1", "out", "g2", "in"),
                  edge("g2", "out", "G", "gout"), edge("G", "gout", "C", "in")])
        ids = [e["id"] for e in f["edges"]]
        self.workers(1, [tag])
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(5)])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["edges"], {i: 5 for i in ids}, "every drawn pipe, including group ports, carried 5 packets")
        self.assertEqual(st["boxes"]["g1"]["DONE"], 5)

    def test_7_cancel_stops_new_work(self):
        tag = "t7"
        f = flow([box("A", requires=[tag]), box("S", requires=[tag], executor={"type": "passthrough", "delay": 0.4}),
                  box("C", requires=[tag])],
                 [edge("A", "out", "S", "in"), edge("S", "out", "C", "in")])
        self.workers(1, [tag], slots=1)
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(20)])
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

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_8b_codex_gets_only_the_extras_a_box_ticked(self):
        """Phase 7 item 73 (owner 13 Nov 2026: "ถ้าเราเลือกเครื่องมือเองได้ มันน่าจะไวขึ้นนะ"): a box with a list switches
        off the rest of the machine's Codex (and its MCP servers unless plugins are ticked); a box without one, nothing."""
        tag = "t8b"
        home = self.tmp / "codex-home-t8b"
        home.mkdir(exist_ok=True)
        (home / "config.toml").write_text('[mcp_servers.demo_mcp]\ncommand = "x"\n', encoding="utf-8")
        ai = lambda nid, extras: box(nid, requires=[tag], executor={  # noqa: E731
            "type": "llm-cli", "provider": "codex", "prompt": "TASK: SHOW_ARGS", **({"extras": extras} if extras is not None else {})})
        f = flow([ai("none", []), ai("img", ["image"]), ai("plug", ["plugins"]), ai("old", None)], [])
        self.workers(1, [tag], env={"ANVIL_CODEX": str(HERE / "fake_codex.cmd"), "ANVIL_TEST_PYTHON": sys.executable,
                                    "CODEX_HOME": str(home)})
        run = self.start(f, [{"box": b, "port": "in", "data": {"text": "x"}} for b in ("none", "img", "plug", "old")])
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"DONE": 4}, st)
        got = {}
        for r in self.admin.json("GET", f"/api/runs/{run}/results"):
            body = urllib.request.urlopen(f"{self.url}/api/blobs/{r['items'][0]['sha256']}").read().decode("utf-8")
            got[r["port"].split(":")[0]] = next(line for line in body.splitlines() if line.startswith("args="))
        self.assertIn("--disable image_generation", got["none"])
        self.assertIn("--disable plugins", got["none"])
        self.assertIn("--disable multi_agent", got["none"])
        self.assertIn("-c mcp_servers.demo_mcp.enabled=false", got["none"])
        self.assertNotIn("in_app_browser", got["none"], "a name this Codex does not know is not given")
        self.assertNotIn("image_generation", got["img"])
        self.assertIn("--disable plugins", got["img"])
        self.assertNotIn("--disable plugins", got["plug"])
        self.assertNotIn("demo_mcp", got["plug"])
        self.assertNotIn("--disable", got["old"], "a box made before keeps everything")

    def test_9_ai_box_waits_for_a_machine_that_has_the_tool(self):
        f = flow([box("ai", requires=["t9"], executor={"type": "llm-cli", "provider": "claude", "prompt": "x"})], [])
        (self.tmp / "no-apps-t9").mkdir(exist_ok=True)  # nor the Claude Code the Claude app keeps
        self.workers(1, ["t9"], env={"ANVIL_CLAUDE": "", "PATH": os.environ.get("SystemRoot", "C:\\Windows"),
                                     "LOCALAPPDATA": str(self.tmp / "no-apps-t9")}, slots=1)
        run = self.start(f, [{"box": "ai", "port": "in", "data": {"text": "x"}}])
        time.sleep(4)
        st = self.admin.json("GET", f"/api/runs/{run}")
        self.assertEqual(st["jobs"], {"READY": 1}, "no worker without claude may take the job")
        self.admin.json("POST", f"/api/runs/{run}/cancel")

    # ---------------------------------------------------------------- gates
    def job_sizes(self, run, box):
        return sorted(sum(len(v) for v in j["inputs"].values()) for j in self.db.jobs.find({"run_id": run, "box": box}))

    def test_g1_or_merges_two_sources(self):
        t = "g1"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("or1", "or", ["x", "y"], ["out"]), box("C", requires=[t])],
                 [edge("A", "out", "or1", "x"), edge("B", "out", "or1", "y"), edge("or1", "out", "C", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)]
                         + [{"box": "B", "port": "in", "blank": True, "data": {"n": 10 + i}} for i in range(2)])
        self.wait(run, timeout=60)
        self.assertEqual(self.job_sizes(run, "C"), [1, 1, 1, 1, 1], "every piece passes on its own")

    def test_g2_and_pair_waits_for_both_legs(self):
        t = "g2"
        f = flow([box("S", requires=[t]), box("a", requires=[t]), box("b", requires=[t], executor={"type": "passthrough", "delay": 0.5}),
                  gate("and2", "and", ["x", "y"], ["out"], mode="pair"), box("J", requires=[t])],
                 [edge("S", "out", "a", "in"), edge("S", "out", "b", "in"),
                  edge("a", "out", "and2", "x"), edge("b", "out", "and2", "y"), edge("and2", "out", "J", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(4)])
        self.wait(run, timeout=60)
        jobs = list(self.db.jobs.find({"run_id": run, "box": "J"}))
        self.assertEqual(len(jobs), 4)
        for j in jobs:
            traces = {p["trace"] for p in self.db.packets.find({"_id": {"$in": j["inputs"]["in"]}})}
            self.assertEqual((len(j["inputs"]["in"]), len(traces)), (2, 1), "one piece from each leg, same story")

    def test_g2b_and_with_one_way_out_per_way_in(self):
        """Owner 10 Nov 2026 ("ข้อความ+รูป … AND มันควรกำหนดขาออกได้"): leg x leaves by o_x, leg y by o_y; the next box
        gets both in ONE job, each in its own port. "AND ครบทุกชิ้น" the same, with every piece of a leg."""
        t = "g2b"
        f = flow([box("S", requires=[t]), box("a", requires=[t]), box("b", requires=[t], executor={"type": "passthrough", "delay": 0.4}),
                  gate("and2b", "and", ["x", "y"], ["o_x", "o_y"], mode="pair"), box("J", ins=("txt", "pic"), requires=[t])],
                 [edge("S", "out", "a", "in"), edge("S", "out", "b", "in"), edge("a", "out", "and2b", "x"), edge("b", "out", "and2b", "y"),
                  edge("and2b", "o_x", "J", "txt"), edge("and2b", "o_y", "J", "pic")])
        self.workers(1, [t], slots=2)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])
        self.wait(run, timeout=60)
        jobs = list(self.db.jobs.find({"run_id": run, "box": "J"}))
        self.assertEqual(len(jobs), 3)
        for j in jobs:
            self.assertEqual({p: len(ids) for p, ids in j["inputs"].items()}, {"txt": 1, "pic": 1}, "text and picture in their own ports")
            traces = {p["trace"] for p in self.db.packets.find({"_id": {"$in": j["inputs"]["txt"] + j["inputs"]["pic"]}})}
            self.assertEqual(len(traces), 1, "the same story")
        # AND ครบทุกชิ้น: 3 translations + 1 picture, still one job, by port
        nodes = [box("S", requires=[t]), box("img", requires=[t]), gate("all2b", "and", ["text", "pic"], ["o_text", "o_pic"], mode="all"),
                 box("asm", ins=("txt", "pic"), requires=[t])]
        edges = [edge("S", "out", "img", "in"), edge("img", "out", "all2b", "pic"),
                 edge("all2b", "o_text", "asm", "txt"), edge("all2b", "o_pic", "asm", "pic")]
        for i in range(3):
            nodes.append(box(f"tr{i}", requires=[t], executor={"type": "passthrough", "delay": 0.2 * i}))
            edges += [edge("S", "out", f"tr{i}", "in"), edge(f"tr{i}", "out", "all2b", "text")]
        run = self.start(flow(nodes, edges), [{"box": "S", "port": "in", "blank": True, "data": {"n": 9}}])
        self.wait(run, timeout=60)
        j = self.db.jobs.find_one({"run_id": run, "box": "asm"})
        self.assertEqual({p: len(ids) for p, ids in j["inputs"].items()}, {"txt": 3, "pic": 1})
        # the outputs must follow the legs; one left without a pipe is a warning
        bad = flow([box("S"), gate("g", "and", ["x", "y"], ["o_x"]), box("J")], [edge("S", "out", "g", "x"), edge("g", "o_x", "J", "in")])
        codes = {i["code"] for i in self.admin.json("POST", "/api/compile", bad)["issues"] if i["level"] == "error"}
        self.assertIn("GATE_PORTS", codes)
        loose = flow([box("S"), box("S2"), gate("g", "and", ["x", "y"], ["o_x", "o_y"]), box("J")],
                     [edge("S", "out", "g", "x"), edge("S2", "out", "g", "y"), edge("g", "o_x", "J", "in")])
        self.assertIn("AND_OUT_LOOSE", {i["code"] for i in self.admin.json("POST", "/api/compile", loose)["issues"]})

    def test_g3b_and_all_lets_go_when_both_legs_finish_at_once(self):
        """Phase 7 item 223 (found by item 222's test): the two legs' jobs finish within a few ms (one leg parks its
        piece, so nothing comes in on it), each completion read the other job as still running in its own transaction,
        and the gate held for good (4 runs in 4 before the fix). Now every check writes one mark per story first."""
        t = "g3b"
        put = lambda name, files: self.upload(name, "import os, pathlib\nout = pathlib.Path(os.environ['ANVIL_OUT'])\n" + "".join(  # noqa: E731
            f"(out / {port!r} / {f!r}).write_text('x')\n" for port, f in files))
        py = lambda f: {"type": "python", "scripts": [f], "main": f["name"]}  # noqa: E731
        nodes = [box("S", requires=[t], executor=py(put("s.py", [("out", "12860099.md")]))),
                 box("J", requires=[t], executor=py(put("j.py", [("out", "[1]12860099.md"), ("out", "_r-12860099.md")]))),
                 box("P", outs=("แฟ้ม", "พัก"), requires=[t], executor=py(put("p.py", [("พัก", "r.md")]))),
                 gate("all", "and", ["a", "b"], ["out"], mode="all"), box("R", requires=[t])]
        edges = [edge("S", "out", "J", "in"), edge("S", "out", "P", "in"), edge("J", "out", "all", "a"),
                 edge("P", "แฟ้ม", "all", "b"), edge("all", "out", "R", "in")]
        self.workers(1, [t], slots=2)
        for _ in range(4):
            run = self.start(flow(nodes, edges), [{"box": "S", "port": "in", "blank": True}])
            self.wait(run, timeout=60)
            self.assertEqual(self.job_sizes(run, "R"), [2], "the judge's two pieces let go together, once")
            self.assertEqual(self.db.gate_held.count_documents({"run_id": run}), 0)

    def test_g3c_and_all_never_lets_a_story_go_with_a_way_in_empty(self):
        """Phase 7 item 249, owner 2 Dec 2026 (เฝ้า 5): "▶ ทำ" on 2.6 behind "AND ครบทุกชิ้น" ran on the ใบสั่งแปล alone,
        the picture never came, and the box fell into พักงาน: "มันควรจะรันไม่ได้ตั้งแต่แรกต่างหากละ ถ้า and ยังไม่ปล่อยออกมา"
        · "บางทีฉันกดรันทั้งโรงงาน … มันทำงานเองทั้งๆที่มันยังไม่มีคู่เลย". The boxes of the other leg were not in that run,
        so "nothing above works on it" was true at once. "▶" on the box after it: a story short of a leg stays where it
        waits and the run window says which leg. "▶" on the whole factory takes it into the gate, which holds it, no job.
        As before: a leg whose box tried the story in the run and parked it is not waited for, and neither is a way in
        with no pipe."""
        t, name = "g3c", "ครบทุกชิ้นไม่ปล่อยขาเดียว-g3c"
        put = lambda name, files: self.upload(name, "import os, pathlib\nout = pathlib.Path(os.environ['ANVIL_OUT'])\n" + "".join(  # noqa: E731
            f"(out / {port!r} / {f!r}).write_text('x')\n" for port, f in files))
        py = lambda f: {"type": "python", "scripts": [f], "main": f["name"]}  # noqa: E731
        self.workers(1, [t], slots=2)

        # in one run: the picture box tried the story and parked it, the translation goes on alone, as before
        park = flow([box("S", requires=[t]), box("T", requires=[t]),
                     box("P", outs=("แฟ้ม", "พัก"), requires=[t], executor=py(put("p.py", [("พัก", "r.md")]))),
                     gate("all", "and", ["text", "pic"], ["o_text", "o_pic"], mode="all"), box("R", ins=("txt", "pic"), requires=[t])],
                    [edge("S", "out", "T", "in"), edge("S", "out", "P", "in"), edge("T", "out", "all", "text"),
                     edge("P", "แฟ้ม", "all", "pic"), edge("all", "o_text", "R", "txt"), edge("all", "o_pic", "R", "pic")])
        run = self.start(park, [{"box": "S", "port": "in", "blank": True}])
        self.wait(run, timeout=60)
        self.assertEqual([{p: len(ids) for p, ids in j["inputs"].items()} for j in self.db.jobs.find({"run_id": run, "box": "R"})],
                         [{"txt": 1}])

        # a way in with no pipe: the gate does not wait for it
        loose = flow([box("S", requires=[t]), box("T", requires=[t]),
                      gate("all", "and", ["text", "pic"], ["o_text", "o_pic"], mode="all"), box("R", ins=("txt", "pic"), requires=[t])],
                     [edge("S", "out", "T", "in"), edge("T", "out", "all", "text"),
                      edge("all", "o_text", "R", "txt"), edge("all", "o_pic", "R", "pic")])
        run = self.start(loose, [{"box": "S", "port": "in", "blank": True}])
        self.wait(run, timeout=60)
        self.assertEqual(self.job_sizes(run, "R"), [1])

        # "▶" on the box after it, and on the whole factory, with pieces waiting in front of the gate
        f = flow([box("S", requires=[t]), box("A", requires=[t]), box("P", requires=[t]),
                  gate("all", "and", ["l_a", "l_p"], ["o_l_a", "o_l_p"], mode="all"),
                  box("J", ins=("article", "art"), outs=("out", "hold"), requires=[t + "-j"])],
                 [edge("S", "out", "A", "in"), edge("S", "out", "P", "in"), edge("A", "out", "all", "l_a"),
                  edge("P", "out", "all", "l_p"), edge("all", "o_l_a", "J", "article"), edge("all", "o_l_p", "J", "art")])
        run = self.start_named(name, f, [{"box": "S", "port": "in", "blank": True, "data": {"n": k}} for k in range(2)],
                               range={"boxes": ["S", "A", "P"], "label": "ต้นทาง"})
        self.wait(run)
        vid = self.db.runs.find_one({"_id": run})["version_id"]
        fdb = self.db.factory(name)
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        self.assertEqual(stock()["J"]["ready"], 2)
        pics = [p for p in self.admin.json("GET", f"/api/flows/{name}/stock/J?waiting=1")["pieces"] if p["from"] == "P"]
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [pics[0]["id"]]})
        self.assertEqual((stock()["J"].get("ready", 0), stock()["J"].get("short", 0)), (1, 1), "one story short of its picture")
        one = {"version_id": vid, "inputs": [], "range": {"from": "J", "to": "J"}, "take": "first"}
        r = self.admin.json("POST", "/api/runs", one)
        self.assertEqual(r["taken"], 1, "the whole story only")
        jobs = list(fdb.jobs.find({"run_id": r["run_id"], "box": "J"}))
        self.assertEqual([{p: len(ids) for p, ids in j["inputs"].items()} for j in jobs], [{"article": 1, "art": 1}])
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", one)
        self.assertEqual(e.exception.code, "PAIR_NOT_WHOLE")
        self.assertIn("ยังขาดขา", str(e.exception))
        self.assertIn('"l_p"', str(e.exception))
        self.assertEqual(stock()["A"]["here"], 1, "the news stays at A")
        whole = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "all"})
        self.assertEqual(whole["taken"], 1)
        time.sleep(1.5)
        self.assertEqual(fdb.jobs.count_documents({"run_id": whole["run_id"], "box": "J"}), 0, "no job without the picture")
        self.assertTrue(fdb.gate_held.find_one({"run_id": whole["run_id"], "gate": "all"}), "the news waits in the gate")
        self.admin.json("POST", f"/api/runs/{whole['run_id']}/stop", {"how": "now"})

    def test_g3_and_all_waits_until_upstream_is_quiet(self):
        t = "g3"
        nodes = [box("S", requires=[t]), box("img", requires=[t]), gate("all", "and", ["text", "pic"], ["out"], mode="all"),
                 box("asm", requires=[t])]
        edges = [edge("S", "out", "img", "in"), edge("img", "out", "all", "pic"), edge("all", "out", "asm", "in")]
        for i, d in enumerate([0, 0.3, 1.2]):  # three translators, one of them slow
            nodes.append(box(f"tr{i}", requires=[t], executor={"type": "passthrough", "delay": d}))
            edges += [edge("S", "out", f"tr{i}", "in"), edge(f"tr{i}", "out", "all", "text")]
        self.workers(1, [t], slots=3)
        run = self.start(flow(nodes, edges), [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])
        self.wait(run, timeout=90)
        self.assertEqual(self.job_sizes(run, "asm"), [4, 4, 4], "3 translations + 1 picture per story, in one job")

    def test_g3b_and_all_waits_for_every_port_of_the_last_box(self):
        """Owner 12 Nov 2026 ("and แทนที่มันจะรอของครบ แล้วค่อยส่ง แต่มันไม่รอ มันส่งเลย"): QC หมวด6, the last box, sent
        "ข้อมูลเนื้อหา" and "รูป" in one job; "AND ครบทุกชิ้น" let go as soon as the first arrived, so 02-10 got two jobs
        (everything, then the picture alone). The check waits until every piece of that job has arrived."""
        t = "g3b"
        nodes = [box("S", requires=[t]), box("fast", requires=[t]),
                 box("qc", outs=("txt", "pic"), requires=[t], executor={"type": "passthrough", "every_port": True, "delay": 0.5}),
                 gate("cat", "and", ["txt", "pic"], ["o_txt", "o_pic"], mode="all"),
                 gate("fin", "and", ["txt", "pic", "brief"], ["o_txt", "o_pic", "o_brief"], mode="all"),
                 box("pack", ins=("txt", "pic", "brief"), requires=[t]),
                 box("solo", ins=("txt", "pic"), requires=[t])]
        edges = [edge("S", "out", "fast", "in"), edge("S", "out", "qc", "in"), edge("S", "out", "fin", "brief"),
                 edge("fast", "out", "fin", "txt"),
                 edge("qc", "txt", "cat", "txt"), edge("qc", "pic", "cat", "pic"),
                 edge("cat", "o_txt", "fin", "txt"), edge("cat", "o_pic", "fin", "pic"),
                 edge("fin", "o_txt", "pack", "txt"), edge("fin", "o_pic", "pack", "pic"), edge("fin", "o_brief", "pack", "brief")]
        self.workers(1, [t], slots=3)
        run = self.start(flow(nodes[:-1], edges), [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])
        self.wait(run, timeout=60)
        jobs = list(self.db.jobs.find({"run_id": run, "box": "pack"}))
        self.assertEqual(sorted(sorted((p, len(ids)) for p, ids in j["inputs"].items()) for j in jobs),
                         [[("brief", 1), ("pic", 1), ("txt", 2)]] * 2, "one job per story, with every piece")
        # the box's two ports straight into one AND, no AND in between
        f = flow([nodes[0], nodes[2], gate("one", "and", ["txt", "pic"], ["o_txt", "o_pic"], mode="all"), nodes[-1]],
                 [edge("S", "out", "qc", "in"), edge("qc", "txt", "one", "txt"), edge("qc", "pic", "one", "pic"),
                  edge("one", "o_txt", "solo", "txt"), edge("one", "o_pic", "solo", "pic")])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": 9}}])
        self.wait(run, timeout=60)
        self.assertEqual([{p: len(ids) for p, ids in j["inputs"].items()} for j in self.db.jobs.find({"run_id": run, "box": "solo"})],
                         [{"txt": 1, "pic": 1}])

    def test_g4_xor_first_one_wins(self):
        t = "g4"
        f = flow([box("S", requires=[t]), box("fast", requires=[t]), box("slow", requires=[t], executor={"type": "passthrough", "delay": 1}),
                  gate("x1", "xor", ["a", "b"], ["out"]), box("C", requires=[t])],
                 [edge("S", "out", "fast", "in"), edge("S", "out", "slow", "in"), edge("fast", "out", "x1", "a"),
                  edge("slow", "out", "x1", "b"), edge("x1", "out", "C", "in")])
        self.workers(1, [t], slots=3)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])
        st = self.wait(run, timeout=60)
        self.assertEqual(self.job_sizes(run, "C"), [1, 1, 1])
        self.assertEqual(self.db.packets.count_documents({"run_id": run, "drop_reason": "XOR_LATE"}), 3)
        self.assertEqual(st["gates"]["x1"]["detail"], "ทิ้ง 3")

    def test_g5_buffer_collects_then_release_flushes(self):
        t = "g5"
        f = flow([box("S", requires=[t]), box("R", requires=[t], executor={"type": "passthrough", "delay": 5}),
                  gate("buf", "buffer", ["in", "release"], ["out"], size=4), box("C", requires=[t])],
                 [edge("S", "out", "buf", "in"), edge("R", "out", "buf", "release"), edge("buf", "out", "C", "in")])
        self.workers(1, [t], slots=2)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(10)]
                         + [{"box": "R", "port": "in", "data": {"go": 1}}])
        self.wait(run, timeout=90)
        self.assertEqual(self.job_sizes(run, "C"), [2, 4, 4], "4 + 4 when full, then the last 2 on release")
        ns = sorted(p["data"]["n"] for j in self.db.jobs.find({"run_id": run, "box": "C"})
                    for p in self.db.packets.find({"_id": {"$in": j["inputs"]["in"]}}))
        self.assertEqual(ns, list(range(10)))

    def test_g6_buffer_without_release_keeps_waiting(self):
        t = "g6"
        f = flow([box("S", requires=[t]), gate("buf6", "buffer", ["in", "release"], ["out"], size=4), box("C", requires=[t])],
                 [edge("S", "out", "buf6", "in"), edge("buf6", "out", "C", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(6)])
        st = self.wait(run, timeout=60, states=("waiting",))
        self.assertEqual(self.job_sizes(run, "C"), [4])
        self.assertEqual((st["gates"]["buf6"]["detail"], st["gates"]["buf6"]["light"]), ("2/4", "red"))
        self.admin.json("POST", f"/api/runs/{run}/cancel")

    def test_g7_filter_splits_by_value(self):
        t = "g7"
        f = flow([box("S", requires=[t]), gate("flt", "filter", ["in"], ["pass", "fail"], field="n", op=">=", value=5),
                  box("P", requires=[t]), box("F", requires=[t])],
                 [edge("S", "out", "flt", "in"), edge("flt", "pass", "P", "in"), edge("flt", "fail", "F", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(10)])
        self.wait(run, timeout=60)
        self.assertEqual((len(self.job_sizes(run, "P")), len(self.job_sizes(run, "F"))), (5, 5))

    # ---- ⑂ แยกทาง, the switch gate (phase 7 item 242)
    @staticmethod
    def switch(nid, ways, field="โต๊ะ"):
        """A switch gate: ways = {port id: the value its way takes}, plus "other" (ไม่ตรงทางไหน)"""
        return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0, "gate": {"type": "switch", "field": field},
                "inputs": [{"id": "in", "name": "เข้า"}],
                "outputs": [{"id": p, "name": v} for p, v in ways.items()] + [{"id": "other", "name": "ไม่ตรงทางไหน"}]}

    def test_g7s_switch_sends_each_piece_the_way_named_after_its_value(self):
        """Owner 1 Dec 2026 ("ถ้ามัน output เดียว แล้วไปแยกที่ if เอา ว่า บกเลือกใคร"): the value sent with the piece, or the
        field in ANY of its .json files (not only the first one, as IF reads), names the way. No value, a value no way
        is named after, or two label files that disagree: "ไม่ตรงทางไหน", never a guess."""
        t = "g7s"
        f = flow([box("S", requires=[t]), self.switch("sw", {"a": "ค่าเงิน", "b": " หุ้น ", "c": "7"}),
                  box("A", requires=[t]), box("B", requires=[t]), box("C", requires=[t]), box("O", requires=[t])],
                 [edge("S", "out", "sw", "in"), edge("sw", "a", "A", "in"), edge("sw", "b", "B", "in"),
                  edge("sw", "c", "C", "in"), edge("sw", "other", "O", "in")])
        self.workers(1, [t])
        other = self.upload("ข่าว.json", json.dumps({"หัวข้อ": "x"}, ensure_ascii=False))
        label_b = self.upload("_ป้าย.json", json.dumps({"โต๊ะ": "หุ้น"}, ensure_ascii=False))
        label_a = self.upload("_ป้ายอีกใบ.json", json.dumps({"โต๊ะ": "ค่าเงิน"}, ensure_ascii=False))
        big = self.upload("ใหญ่.json", json.dumps({"โต๊ะ": "ค่าเงิน", "เติม": "x" * 300_000}, ensure_ascii=False))
        run = self.start(f, [{"box": "S", "port": "in", "data": {"โต๊ะ": "ค่าเงิน"}},   # → A
                             {"box": "S", "port": "in", "data": {"โต๊ะ": "หุ้น  "}},    # → B (trimmed)
                             {"box": "S", "port": "in", "data": {"โต๊ะ": 7}},          # → C (a number as digits)
                             {"box": "S", "port": "in", "data": {"โต๊ะ": "ทองคำ"}},    # no such way → O
                             {"box": "S", "port": "in", "data": {"อื่น": 1}},          # no value → O
                             {"box": "S", "port": "in", "data": {"โต๊ะ": True}},       # not a name → O
                             {"box": "S", "port": "in", "items": [other, label_b], "data": None},     # 2nd file → B
                             {"box": "S", "port": "in", "items": [label_a, label_b], "data": None},   # disagree → O
                             {"box": "S", "port": "in", "items": [big], "data": None}])               # too big to open → O
        self.wait(run, timeout=60)
        self.assertEqual([len(self.job_sizes(run, b)) for b in "ABCO"], [1, 2, 1, 5])

    def test_g7u_a_run_of_the_switchs_group_takes_what_waits_at_it(self):
        """Phase 7 item 245 (owner 1 Dec 2026: "ถ้างานมันไปคาที่แยกทาง จะกดเริ่มงานไม่ได้เลย … ควรทำ รันให้มันเริ่มรันที่เกตได้ด้วย"):
        what a run of the box before the switch sent through it sits at the gate ("📦 คา", Nu's case: the writer it
        went to was folded in its group) and waits for the box of its way · "▶ รันต่อ" there (the run window set to the
        boxes of the gate's group, App.runGate) takes each to the writer its label names."""
        t, name = "g7u", "รันต่อจากเกต-g7u"
        f = flow([box("S", requires=[t]), self.switch("sw", {"w1": "Toh", "w2": "Joey"}, field="นักเขียน"),
                  box("W1", requires=[t]), box("W2", requires=[t]), gate("st", "store", ["in"], ["out"])],
                 [edge("S", "out", "sw", "in"), edge("sw", "w1", "W1", "in"), edge("sw", "w2", "W2", "in"),
                  edge("sw", "other", "st", "in")])
        self.workers(1, [t])
        run = self.start_named(name, f, [{"box": "S", "port": "in", "data": {"นักเขียน": w}} for w in ("Toh", "Joey", "Joey")],
                               range={"from": "S", "to": "S"})
        self.wait(run)
        stock = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual((stock["sw"]["here"], stock["W1"]["ready"], stock["W2"]["ready"]), (3, 1, 2),
                         "sitting at the gate, each waiting for the box of its way")
        vid = self.db.runs.find_one({"_id": run})["version_id"]
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"boxes": ["W1", "W2"], "label": "ทีม"},
                                                  "take": "first"})
        self.assertEqual(r["taken"], 3)
        st = self.wait(r["run_id"])
        self.assertEqual((st["boxes"]["W1"]["DONE"], st["boxes"]["W2"]["DONE"]), (1, 2), "each to the writer its label names")
        stock = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual((stock["W1"]["ready"], stock["W2"]["ready"]), (0, 0), "nothing left waiting behind the gate")

    def test_g7t_switch_takes_a_draft_sent_back_to_its_own_writer(self):
        """Nu's shape (เฝ้า 4): the editor's order and the referee's "send it back" come into the same switch, which
        hands each to the writer its label names; the loop pipe still stops at its hop limit."""
        t = "g7t"
        f = flow([box("S", requires=[t]), self.switch("sw", {"w1": "Toh", "w2": "Joey"}, field="นักเขียน"),
                  box("W1", outs=("draft",), requires=[t], executor={"type": "passthrough", "port": "draft"}),
                  box("W2", outs=("draft",), requires=[t], executor={"type": "passthrough", "port": "draft"}),
                  box("R", outs=("pass", "fail"), requires=[t], executor={"type": "passthrough", "port": "fail"}),
                  gate("st", "store", ["in"], ["out"])],
                 [edge("S", "out", "sw", "in"), edge("sw", "w1", "W1", "in"), edge("sw", "w2", "W2", "in"),
                  edge("sw", "other", "st", "in"), edge("W1", "draft", "R", "in"), edge("W2", "draft", "R", "in"),
                  edge("R", "fail", "sw", "in", maxHops=2)])
        self.workers(1, [t])
        run = self.start(f, [{"box": "S", "port": "in", "data": {"นักเขียน": "Joey"}}])
        st = self.wait(run, timeout=60)
        self.assertEqual((st["boxes"].get("W1", {}).get("DONE", 0), st["boxes"]["W2"]["DONE"], st["boxes"]["R"]["DONE"]), (0, 3, 3),
                         "first draft + two laps back, every one to Joey")
        r = self.admin.json("POST", "/api/compile", flow([
            {**self.switch("x1", {"a": "ค่าเงิน"}), "gate": {"type": "switch"}},
            {**self.switch("x2", {"a": "ค่าเงิน", "b": "ค่าเงิน"})},
            {**self.switch("x3", {"a": " "})},
            {**self.switch("x4", {}), "outputs": [{"id": "a", "name": "ค่าเงิน"}]}], []))
        got = {(i["node"], i["code"]) for i in r["issues"] if i["level"] == "error"}
        self.assertTrue({("x1", "GATE_CONFIG"), ("x2", "GATE_PORTS"), ("x3", "GATE_PORTS"), ("x4", "GATE_PORTS")} <= got, got)

    # ---- 🛢 ถังจำ, the memory gate (phase 7 item 43)
    def mem_flow(self, t, **cfg):
        return flow([box("S", requires=[t]), gate("mem", "memory", ["in"], ["new", "dup"], **cfg),
                     box("N", requires=[t]), box("D", requires=[t])],
                    [edge("S", "out", "mem", "in"), edge("mem", "new", "N", "in"), edge("mem", "dup", "D", "in")])

    def mem_notes(self, run, box_id):
        out = []
        for j in self.db.jobs.find({"run_id": run, "box": box_id}):
            for p in self.db.packets.find({"_id": {"$in": j["inputs"]["in"]}}):
                out.append(p["data"]["ถังจำ"])
        return out

    def test_g7m_memory_gate_catches_news_seen_before(self):
        """Owner 10 Nov 2026 ("เชคข่าวซ้ำ"): the same link (written a little differently) is "dup", in the same run and
        in a later one; what it clashed with goes along for the next box to read."""
        t = "g7m"
        f = self.mem_flow(t, bucket="ข่าว-g7m", keys=[{"from": "value", "field": "url", "match": "exact"}], within_days=30, record=True)
        self.workers(1, [t])
        urls = ["https://a.com/x", "https://b.com/y", "http://www.a.com/x/?utm_source=fb", "https://b.com/y#top"]
        run = self.start(f, [{"box": "S", "port": "in", "data": {"url": u, "title": f"ข่าว {i}"}} for i, u in enumerate(urls)])
        self.wait(run, timeout=60)
        self.assertEqual((len(self.job_sizes(run, "N")), len(self.job_sizes(run, "D"))), (2, 2))
        dups = self.mem_notes(run, "D")
        self.assertTrue(all(n["ผล"] == "ซ้ำ" and n["ซ้ำเพราะ"] == "url ตรงกัน" and n["ชนกับ"]["label"] for n in dups))
        self.assertTrue(all(n.get("จดลงถังแล้ว") for n in self.mem_notes(run, "N")))
        st = self.admin.json("GET", f"/api/runs/{run}")
        self.assertEqual(st["gates"]["mem"]["detail"], "ใหม่ 2 · ซ้ำ 2")
        # a later run remembers
        run2 = self.start(f, [{"box": "S", "port": "in", "data": {"url": "https://a.com/x"}},
                              {"box": "S", "port": "in", "data": {"url": "https://c.com/z"}}])
        self.wait(run2, timeout=60)
        self.assertEqual((len(self.job_sizes(run2, "N")), len(self.job_sizes(run2, "D"))), (1, 1))
        b = {x["name"]: x for x in self.admin.json("GET", "/api/memory")["buckets"]}
        self.assertEqual(b["ข่าว-g7m"]["count"], 3)
        ents = self.admin.json("GET", "/api/memory/" + urllib.request.quote("ข่าว-g7m") + "/entries")
        self.assertEqual(ents["total"], 3)
        # taking an entry out forgets it
        gone = [e["id"] for e in ents["entries"] if "c.com" in e["fields"].get("value:url", "")]
        self.assertEqual(self.admin.json("POST", "/api/memory/" + urllib.request.quote("ข่าว-g7m") + "/delete", {"ids": gone})["deleted"], 1)
        run3 = self.start(f, [{"box": "S", "port": "in", "data": {"url": "https://c.com/z"}}])
        self.wait(run3, timeout=60)
        self.assertEqual(len(self.job_sizes(run3, "N")), 1)

    def test_g7n_memory_gate_similar_titles_check_only_and_missing(self):
        """"เชคหัวข้อข่าวซ้ำ": a title much like one in the bucket is "dup"; a gate that only checks writes nothing;
        a piece without the value goes "new" with a warning and is not written."""
        t = "g7n"
        rec = self.mem_flow(t, bucket="หัวข้อ-g7n", keys=[{"from": "value", "field": "title", "match": "similar", "percent": 80}],
                            within_days=0, record=True, near=3)
        self.workers(1, [t])
        run = self.start(rec, [{"box": "S", "port": "in", "data": {"title": "น้ำท่วมหนักที่เชียงใหม่ ทหารเร่งช่วยชาวบ้าน"}}])
        self.wait(run, timeout=60)
        chk = self.mem_flow(t, bucket="หัวข้อ-g7n", keys=[{"from": "value", "field": "title", "match": "similar", "percent": 80}],
                            within_days=0, record=False, near=3)
        run2 = self.start(chk, [{"box": "S", "port": "in", "data": {"title": "น้ำท่วมหนักที่เชียงใหม่ ทหารเร่งช่วยชาวบ้านแล้ว"}},
                                {"box": "S", "port": "in", "data": {"title": "ราคาทองวันนี้ขึ้นอีก 200 บาท"}},
                                {"box": "S", "port": "in", "data": {"other": 1}}])
        self.wait(run2, timeout=60)
        self.assertEqual((len(self.job_sizes(run2, "N")), len(self.job_sizes(run2, "D"))), (2, 1))
        dup = self.mem_notes(run2, "D")[0]
        self.assertTrue(dup["ซ้ำเพราะ"].startswith("title คล้ายกัน"))
        news = self.mem_notes(run2, "N")
        self.assertEqual(sum(1 for n in news if "เตือน" in n), 1)
        self.assertFalse(any(n.get("จดลงถังแล้ว") for n in news))
        self.assertEqual(self.admin.json("GET", "/api/memory/" + urllib.request.quote("หัวข้อ-g7n") + "/entries")["total"], 1)

    def test_g7p_if_checks_how_old_the_news_is(self):
        """Owner 10 Nov 2026 ("เชควันที่ข่าว"): IF "อายุไม่เกิน N วัน" reads the date as sites write it (Thai year and
        months too); not a date = "ไม่จริง"; a date inside the piece's .json file counts as well."""
        from datetime import datetime, timedelta, timezone
        t = "g7p"
        now = datetime.now(timezone(timedelta(hours=7)))
        thai_m = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
        d2, d3, d40 = now - timedelta(days=2), now - timedelta(days=3), now - timedelta(days=40)
        f = flow([box("S", requires=[t]), gate("age", "filter", ["in"], ["pass", "fail"], field="วันที่", op="newer", value=7),
                  box("P", requires=[t]), box("F", requires=[t])],
                 [edge("S", "out", "age", "in"), edge("age", "pass", "P", "in"), edge("age", "fail", "F", "in")])
        self.workers(1, [t])
        in_file = self.upload("ข่าว.json", json.dumps({"หัวข้อ": "x", "วันที่": d3.strftime("%Y-%m-%dT%H:%M:%S+07:00")}, ensure_ascii=False))
        run = self.start(f, [{"box": "S", "port": "in", "data": {"วันที่": d2.strftime("%Y-%m-%d")}},
                             {"box": "S", "port": "in", "data": {"วันที่": f"{d2.day} {thai_m[d2.month - 1]} {d2.year + 543}"}},
                             {"box": "S", "port": "in", "data": {"วันที่": d40.strftime("%d/%m/") + str(d40.year + 543)}},
                             {"box": "S", "port": "in", "data": {"วันที่": "เมื่อวาน"}},
                             {"box": "S", "port": "in", "items": [in_file], "data": None}])
        self.wait(run, timeout=60)
        self.assertEqual((len(self.job_sizes(run, "P")), len(self.job_sizes(run, "F"))), (3, 2))
        r = self.admin.json("POST", "/api/compile", flow([gate("a2", "filter", ["in"], ["pass", "fail"], field="วันที่", op="older", value="x")], []))
        self.assertTrue(any(i["code"] == "GATE_CONFIG" and "จำนวนวัน" in i["message"] for i in r["issues"]))

    # ---- 🎫 จองคิว, the claim gate (phase 7 item 191)
    def claim_flow(self, t, **cfg):
        return flow([box("S", requires=[t]), gate("q", "claim", ["in"], ["got", "none"], **cfg),
                     box("G", requires=[t]), box("X", requires=[t])],
                    [edge("S", "out", "q", "in"), edge("q", "got", "G", "in"), edge("q", "none", "X", "in")])

    def claim_got(self, run, box_id="G"):
        out = []
        for j in self.db.jobs.find({"run_id": run, "box": box_id}):
            for p in self.db.packets.find({"_id": {"$in": j["inputs"]["in"]}}):
                out.append(p["data"])
        return out

    def test_g7q_claim_gate_gives_each_session_a_different_item(self):
        """Owner 25 Nov 2026 ("กล่องนี้ไม่ว่าจะตั้งรันกี่ session มันก็จะไม่สนใจ มันจะรันครั้งละ 1 เท่านั้น"): sessions
        choosing from the same list at the same time each get an item no one else took; a later run takes the next
        one; all taken = "none" with why; a 🛢 ถังจำ on the same bucket and key sees a taken item as "ซ้ำ"."""
        t = "g7q"
        menu = [{"url": "https://a.com/1", "title": "เรื่อง A"}, {"url": "https://b.com/2", "title": "เรื่อง B"},
                {"url": "https://www.a.com/1/?utm_source=x", "title": "A อีกที"},  # the same link as A: taken once
                {"title": "ไม่มีลิงก์"}, {"url": "https://c.com/3", "title": "เรื่อง C"}]
        f = self.claim_flow(t, bucket="คิว-g7q", list="ranking", key="url", take=1, within_days=1)
        self.workers(3, [t])
        # four sessions at once for three items
        run = self.start(f, [{"box": "S", "port": "in", "data": {"ranking": menu, "รอบ": i}} for i in range(4)])
        self.wait(run, timeout=60)
        got = self.claim_got(run)
        self.assertEqual(sorted(g["url"] for g in got), ["https://a.com/1", "https://b.com/2", "https://c.com/3"])
        self.assertTrue(all("ranking" not in g and g["จองคิว"]["ได้"].startswith("เรื่อง") for g in got))
        none = self.claim_got(run, "X")
        self.assertEqual(len(none), 1)
        self.assertEqual(none[0]["จองคิว"]["เหตุ"], "ทุกตัวในรายการมีคนหยิบไปแล้ว")
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["gates"]["q"]["detail"], "ได้คิว 3 · หมดคิว 1")
        # a 🛢 ถังจำ on the same bucket and key: what was taken is "ซ้ำ"
        mem = self.mem_flow(t, bucket="คิว-g7q", keys=[{"from": "value", "field": "url", "match": "exact"}], record=False)
        run2 = self.start(mem, [{"box": "S", "port": "in", "data": {"url": "https://b.com/2"}}])
        self.wait(run2, timeout=60)
        self.assertEqual(len(self.job_sizes(run2, "D")), 1)
        # take 2 from a new list: two pieces, in the list's order
        f2 = self.claim_flow(t, bucket="คิว-g7q", list="ranking", key="url", take=2)
        run3 = self.start(f2, [{"box": "S", "port": "in", "data": {"ranking": menu + [{"url": "https://d.com/4"},
                                                                                       {"url": "https://e.com/5"}, {"url": "https://f.com/6"}]}}])
        self.wait(run3, timeout=60)
        self.assertEqual(sorted(g["url"] for g in self.claim_got(run3)), ["https://d.com/4", "https://e.com/5"])

    def test_g7q2_a_piece_out_of_claims_says_why_where_it_is_kept(self):
        """คุณTop, 29 Nov 2026 (เฝ้า 1: the RYT9 list sat in 1.5 พักงาน, "มันไม่ยอมบอกเหตุผล"): a piece that left a
        🎫 จองคิว by "หมดคิว" into a 📥 กล่องเก็บของ says why, in the box's window and in 📍 ชิ้นงานอยู่ที่ไหน; a piece
        that got its item says nothing of the kind."""
        t, name = "g7q2", "หมดคิว-g7q2"
        f = flow([box("S", requires=[t]), gate("q", "claim", ["in"], ["got", "none"], bucket="คิว-g7q2", list="ข่าว", key="url"),
                  gate("park", "store", ["in"], ["out"]), gate("ok", "store", ["in"], ["out"])],
                 [edge("S", "out", "q", "in"), edge("q", "none", "park", "in"), edge("q", "got", "ok", "in")])
        self.workers(1, [t])
        menu = {"ข่าว": [{"url": "https://r.com/1", "title": "หนึ่ง"}, {"url": "https://r.com/2", "title": "สอง"}]}
        for _ in range(3):  # 2 items: the third piece finds them all taken
            run = self.start_named(name, f, [{"box": "S", "port": "in", "data": menu}])
            self.wait(run, timeout=60)
        parked = self.admin.json("GET", f"/api/flows/{name}/stock/park")["pieces"]
        self.assertEqual([p.get("why") for p in parked], ["หมดคิว: ทุกตัวในรายการมีคนหยิบไปแล้ว (หยิบไปแล้ว 2 จาก 2 ตัว)"])
        self.assertTrue(all("why" not in p for p in self.admin.json("GET", f"/api/flows/{name}/stock/ok")["pieces"]))
        where = self.admin.json("GET", f"/api/runs/{run}/where")["pieces"]
        self.assertEqual([(w["kind"], w["node"], w.get("why")) for w in where],
                         [("store", "park", "หมดคิว: ทุกตัวในรายการมีคนหยิบไปแล้ว (หยิบไปแล้ว 2 จาก 2 ตัว)")])

    def test_g7r_claim_gate_settings(self):
        bad = lambda **c: [i["message"] for i in self.admin.json("POST", "/api/compile", self.claim_flow("g7r", **c))["issues"]  # noqa: E731
                           if i["code"] == "GATE_CONFIG"]
        self.assertTrue(any("ถัง" in m for m in bad(bucket="", list="ranking", key="url")))
        self.assertTrue(any("รายการ" in m for m in bad(bucket="b", list="", key="url")))
        self.assertTrue(any("1–50" in m for m in bad(bucket="b", list="ranking", key="url", take=0)))
        self.assertEqual(bad(bucket="b", list="ranking", key=""), [])

    def test_g7q3_a_claim_gate_that_keeps_its_list_hands_out_one_per_ask(self):
        """Phase 7 item 262 (owner 4 Dec 2026, group ryt9: "กล่องแรกเราลิสรายชื่อ … เกตต่อไปจะจองคิว … ควรเริ่มรันจากเกตจอง
        ได้ ฉันจะได้ส่ง 10 session ไปลุยหยิบงานในคิวไปทำ"). 📋 keep: the list L sends is kept by the gate (the run of L
        has Output 1, nothing is handed out); a run started at the gate, 3 at once with no Output set, asks one item per
        set: M gets each of the 5 once, then the list is out and the run ends by itself (no "หมดคิว" piece anywhere);
        a run asking again gets nothing and ends; a new list comes, a run with Output 1 gets exactly one new item.
        An ask must be an empty piece; a gate not keeping its list is no place to start."""
        t, name = "g7q3", "เก็บรายชื่อ-g7q3"
        f = flow([box("L", requires=[t]),
                  gate("q3", "claim", ["in"], ["got", "none"], bucket="คิว-g7q3", list="ข่าว", key="url", keep=True),
                  box("M", requires=[t]), box("X", requires=[t])],
                 [edge("L", "out", "q3", "in"), edge("q3", "got", "M", "in"), edge("q3", "none", "X", "in")])
        self.workers(2, [t])
        menu = [{"url": f"https://n.com/{i}", "title": f"ข่าว {i}"} for i in range(5)]
        run = self.start_named(name, f, [{"box": "L", "port": "in", "data": {"values": {"ข่าว": menu, "เว็บ": "n.com"}}}],
                               limits={"at_once": 1, "feed": {"n": 1}, "stop": {"results": 1}}, range={"boxes": ["L"]})
        st = self.wait(run, timeout=60, states=("stopped",))
        self.assertEqual((st["series"]["results"], st["jobs"]), (1, {"DONE": 1}), "the list kept is the run's Output, M not run")
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["gates"]["q3"]["detail"], "เก็บรายชื่อ 1 ครั้ง")
        kept = self.db.factory(name).claim_lists.find_one({"_id": "q3"})
        self.assertEqual((kept["n"], kept["data"]), (5, {"values": {"เว็บ": "n.com"}}), "kept without the list itself")
        lst = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]["q3"]["list"]
        self.assertEqual((lst["n"], lst["free"]), (5, 5), "the gate's label: 5 kept, 5 free")

        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        ask = lambda limits=None, inputs=None: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": inputs or [{"box": "q3", "port": "in", "blank": True}],
            "range": {"boxes": ["M"], "label": "ทำใบข่าว"}, **({"limits": limits} if limits else {})})["run_id"]
        run = ask({"at_once": 3, "feed": {"all": True}})  # no Output, no stop: the list running out ends it
        st = self.wait(run, timeout=90)
        got = sorted(g["values"]["url"] for g in self.claim_got(run, "M"))
        self.assertEqual(got, sorted(x["url"] for x in menu), "each item once, over three at once")
        self.assertTrue(all(g["values"]["เว็บ"] == "n.com" for g in self.claim_got(run, "M")), "the list's other values go along")
        self.assertEqual(self.db.jobs.count_documents({"run_id": run, "box": "X"}), 0, "no หมดคิว piece")
        self.assertIn("รายชื่อหมดแล้ว", st["series"]["empty"])
        self.assertEqual(st["jobs"], {"DONE": 5})
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]["q3"]["list"]["free"], 0)

        run = ask({"at_once": 3, "feed": {"all": True}})
        st = self.wait(run, timeout=60)
        self.assertEqual((self.db.jobs.count_documents({"run_id": run}), st["series"]["launched"]), (0, 1), "one ask, nothing left")
        self.assertIn("รายชื่อหมดแล้ว", st["series"]["empty"])

        more = menu + [{"url": "https://n.com/5"}, {"url": "https://n.com/6"}]
        self.wait(self.start_named(name, f, [{"box": "L", "port": "in", "data": {"values": {"ข่าว": more}}}],
                                   range={"boxes": ["L"]}), timeout=60)
        run = ask({"at_once": 1, "feed": {"all": True}, "stop": {"results": 1}})  # 3 at once would ask 3 at the start
        self.wait(run, timeout=60, states=("stopped", "finished"))
        self.assertEqual([g["values"]["url"] for g in self.claim_got(run, "M")], ["https://n.com/5"], "Output 1: one new item")
        # the run window sends a range of boxes (from/to) when the gate's group is one box of a group inside a group:
        # owner 4 Dec 2026, "เริ่มรันไม่ได้: ของที่ใส่ต้องเข้ากล่องแรกของช่วง (1.4 ทำใบข่าว ryt9)"
        run = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "q3", "port": "in", "blank": True}],
                                                    "range": {"from": "M", "to": "M"},
                                                    "limits": {"at_once": 1, "feed": {"all": True}, "stop": {"results": 1}}})["run_id"]
        self.wait(run, timeout=60, states=("stopped", "finished"))
        self.assertEqual([g["values"]["url"] for g in self.claim_got(run, "M")], ["https://n.com/6"], "a range of boxes: the same")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "q3", "port": "in", "blank": True}],
                                                  "range": {"from": "L", "to": "L"}})
        self.assertEqual(e.exception.code, "RANGE_INPUT", "L is before the gate, not where it hands out")
        # 📋 ดูรายชื่อ / 🗑 ล้างรายชื่อ (owner 5 Dec 2026: "ไอตรงนั้นมันเซพไว้ตรงไหน ทำไมมันกดดูก็ไม่ได้ กดลบก็ไม่ได้")
        shown = self.admin.json("GET", f"/api/flows/{name}/claim-list/q3")
        self.assertEqual((shown["n"], shown["free"], shown["more"]), (7, 0, 0))
        self.assertEqual([(r["n"], r["key"], r["taken"]) for r in shown["items"][:2]],
                         [(1, "https://n.com/0", True), (2, "https://n.com/1", True)])
        self.assertEqual(shown["items"][0]["label"], "ข่าว 0", "the title, when the item has one")
        self.assertEqual(shown["items"][-1]["label"], "https://n.com/6", "else the value it is told by")
        for bad in ({}, {"all": "true"}, {"all": False}):
            with self.assertRaises(ApiError) as e:
                self.admin.json("POST", f"/api/flows/{name}/claim-list/q3/clear", bad)
            self.assertEqual(e.exception.status, 422)
        for gid in ("L", "nope"):
            with self.assertRaises(ApiError) as e:
                self.admin.json("GET", f"/api/flows/{name}/claim-list/{gid}")
            self.assertEqual(e.exception.status, 404, "only a 🎫 gate that keeps its list")
        keys = self.db.central.memory_keys.count_documents({"bucket": "คิว-g7q3"})
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/claim-list/q3/clear", {"all": True}), {"deleted": 7})
        self.assertIsNone(self.db.factory(name).claim_lists.find_one({"_id": "q3"}))
        self.assertNotIn("list", self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get("q3", {}), "the 📋 label goes")
        self.assertEqual(self.db.central.memory_keys.count_documents({"bucket": "คิว-g7q3"}), keys, "the bucket is not touched")
        self.assertEqual([(x["act"], x["n"]) for x in self.admin.json("GET", f"/api/flows/{name}/stock/q3")["log"]], [("list_clear", 7)])
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/claim-list/q3")["items"], [], "nothing kept now")

        with self.assertRaises(ApiError) as e:
            ask(inputs=[{"box": "q3", "port": "in", "data": {"values": {"ข่าว": more}}}])
        self.assertEqual(e.exception.code, "GATE_ASK")
        plain = flow([box("L", requires=[t]), gate("q4", "claim", ["in"], ["got", "none"], bucket="คิว-g7q3", list="ข่าว"),
                      box("M", requires=[t])], [edge("L", "out", "q4", "in"), edge("q4", "got", "M", "in")])
        v2 = self.admin.json("POST", "/api/flows/เก็บรายชื่อ-g7q3b/publish", plain)["version_id"]
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [{"box": "q4", "port": "in", "blank": True}]})
        self.assertEqual(e.exception.code, "BOX_NOT_FOUND")
        r = self.admin.json("POST", "/api/compile", self.claim_flow("g7q3", bucket="b", list="ข่าว", keep="yes"))
        self.assertTrue(any(i["code"] == "GATE_CONFIG" and "keep" in i["message"] for i in r["issues"]))

    def test_g7q4_a_kept_list_is_handed_out_in_the_run_that_brings_it(self):
        """Phase 8 item 272 (owner 14 Dec 2026, เฝ้า 1, ten sites ticked in one run, 10 at once, every few minutes for an
        hour: "มันรันแค่ py กล่องแรก ของแต่ละเว็บเอง แต่มันไม่ยอมรันตรงเกตจองคิว"). A run that has the boxes after a 📋 gate
        too goes on: the list is kept, then handed out one per place until no one is free, never more at once than
        "พร้อมกัน", and only then is the run over. Two sites in one run: both lists out. A run of the first box only
        keeps the list and hands out nothing (g7q3)."""
        from datetime import datetime, timedelta, timezone
        t, name = "g7q4", "แจกต่อเอง-g7q4"
        site = lambda x: ([box(f"L{x}", requires=[t]),  # noqa: E731
                           gate(f"q{x}", "claim", ["in"], ["got", "none"], bucket=f"คิว-g7q4{x}", list="ข่าว", key="url", keep=True),
                           box(f"M{x}", requires=[t]), box(f"X{x}", requires=[t])],
                          [edge(f"L{x}", "out", f"q{x}", "in"), edge(f"q{x}", "got", f"M{x}", "in"), edge(f"q{x}", "none", f"X{x}", "in")])
        (na, ea), (nb, eb) = site("a"), site("b")
        f = flow([*na, *nb], [*ea, *eb])
        menu = lambda x, a, b: {"values": {"ข่าว": [{"url": f"https://{x}.com/{i}"} for i in range(a, b)], "เว็บ": x}}  # noqa: E731
        lists = lambda a, b: [{"box": "La", "port": "in", "data": menu("a", a, b)}, {"box": "Lb", "port": "in", "data": menu("b", a, b)}]  # noqa: E731
        urls = lambda run, x: sorted(g["values"]["url"] for g in self.claim_got(run, f"M{x}"))  # noqa: E731
        want = lambda x, a, b: [f"https://{x}.com/{i}" for i in range(a, b)]  # noqa: E731
        ticked = {"boxes": ["La", "Ma", "Lb", "Mb"]}
        self.workers(6, [t])
        run = self.start_named(name, f, lists(0, 4), limits={"at_once": 3, "feed": {"n": 1}}, range=ticked)
        st = self.wait(run, timeout=90)
        self.assertEqual((urls(run, "a"), urls(run, "b")), (want("a", 0, 4), want("b", 0, 4)), "each site's list, each item once")
        self.assertEqual(st["jobs"], {"DONE": 10}, "no หมดคิว piece, no job twice")
        self.assertEqual((st["series"]["launched"], st["series"]["finished"]), (1, 1), "the set is over when its lists are")
        self.assertEqual(st["series"]["results"], 8, "Output = the news, not the lists")
        jobs = list(self.db.jobs.find({"run_id": run}, {"created_at": 1, "finished_at": 1}))
        at = lambda when: sum(j["created_at"] <= when < j["finished_at"] for j in jobs)  # noqa: E731
        self.assertLessEqual(max(at(j["created_at"]) for j in jobs), 3, "never more than 3 at once")
        self.assertEqual(self.db.packets.count_documents({"run_id": run, "ask": True}), 8, "an ask that got nothing leaves no trace")

        run = self.start_named(name, f, lists(0, 4), limits={"at_once": 3, "feed": {"n": 1}}, range=ticked)
        st = self.wait(run, timeout=60)
        self.assertEqual((st["jobs"], st["series"]["finished"]), ({"DONE": 2}, 1), "all taken before: the run ends by itself")

        run = self.start_named(name, f, lists(0, 6), limits={"at_once": 1, "feed": {"n": 1}, "stop": {"results": 3}}, range=ticked)
        self.wait(run, timeout=60, states=("stopped", "finished"))
        self.assertEqual(len(urls(run, "a") + urls(run, "b")), 3, "Output 3 stops it")
        # "รันต่อ" finishes what the run holds and takes nothing new; what is free stays on the list for the next run
        self.assertEqual(self.admin.json("POST", f"/api/runs/{run}/resume")["run_id"], run)
        self.wait(run, timeout=60)
        self.assertEqual(len(urls(run, "a") + urls(run, "b")), 3, "nothing new after รันต่อ")
        rest = self.start_named(name, f, lists(0, 6), limits={"at_once": 3, "feed": {"n": 1}}, range=ticked)
        self.wait(rest, timeout=60)
        self.assertEqual(sorted(sum((urls(r, x) for r in (run, rest) for x in "ab"), [])), want("a", 4, 6) + want("b", 4, 6))
        # ⏰ เว้นระยะ: one item per wait, and the run waits (not over) while the list is not out
        f_db = self.db.factory(name)
        run = self.start_named(name, f, [{"box": "La", "port": "in", "data": menu("a", 20, 22)}],
                               limits={"at_once": 3, "feed": {"n": 1}, "pace": {"min": 5, "max": 5}}, range={"boxes": ["La", "Ma"]})
        for n in (1, 2):
            self.wait(run, timeout=60, states=("waiting",))
            self.assertEqual(len(urls(run, "a")), n)
            f_db.runs.update_one({"_id": run}, {"$set": {"series.next_in": datetime.now(timezone.utc) - timedelta(seconds=1)}})
            if n == 1:
                end = time.time() + 30
                while len(urls(run, "a")) < 2 and time.time() < end:
                    time.sleep(0.5)
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 3}, "the list out: the run ends")
        # the whole factory, no limits (▶): what is free goes out at once
        self.wait(run2 := self.start_named(name, f, lists(6, 9)), timeout=90)
        self.assertEqual((urls(run2, "a"), urls(run2, "b")), (want("a", 6, 9), want("b", 6, 9)))

    def test_g7q5_a_run_that_watches_a_box_hands_out_the_kept_list_before_it(self):
        """Phase 8 item 277 (คุณTop 15 Dec 2026, group 10ข of เฝ้า 1: 10.1 makes the list every hour, 📡 เฝ้ากล่อง on 10.4
        behind 10.2 จองคิว (379 free) → 10.3 เช็กซ้ำ, "มันก็มีงานคออยู่ … แต่มันไม่ยอมทำงาน น่าจะเป็นเพราะเกตมันไม่ใช่กล่อง").
        What a 📋 gate keeps waits for the boxes after it as a piece does: a run that watches takes it, one item per free
        place, then the next list when it comes. A duplicate goes to the store; a closed valve on the way = nothing is
        handed out; "หยิบ n ชิ้น" and ⏰ เว้นระยะ count the items; a run of what waits now (no watch) does not ask."""
        tl, tm, name = "g7q5-l", "g7q5-m", "เฝ้ารายชื่อ-g7q5"
        f = flow([box("L", requires=[tl]),
                  gate("q5", "claim", ["in"], ["got", "none"], bucket="คิว-g7q5", list="ข่าว", key="url", keep=True, take=2),
                  gate("m5", "memory", ["in"], ["new", "dup"], bucket="ซ้ำ-g7q5", keys=[{"from": "value", "field": "title"}]),
                  gate("v5", "valve", ["in"], ["out"], open=True), gate("k5", "store", ["in"], ["out"]),
                  box("M", requires=[tm])],
                 [edge("L", "out", "q5", "in"), edge("q5", "got", "m5", "in"), edge("q5", "none", "k5", "in"),
                  edge("m5", "new", "v5", "in"), edge("m5", "dup", "k5", "in"), edge("v5", "out", "M", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        fdb = self.db.factory(name)
        self.workers(1, [tl])
        item = lambda i, title=None: {"url": f"https://n.com/{i}", "title": title or f"ข่าวที่ {i} ของวัน"}  # noqa: E731

        def brings(items):
            self.wait(self.start_named(name, f, [{"box": "L", "port": "in", "data": {"values": {"ข่าว": items, "เว็บ": "n.com"}}}],
                                       range={"boxes": ["L"]}), timeout=60)

        def watch(limits, **k):
            return self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "M", "to": "M"},
                                                         "take": "first", "wait": True, "limits": {"how": "finish", **limits}, **k})
        ready = lambda run: fdb.jobs.count_documents({"run_id": run, "status": "READY"})  # noqa: E731
        free = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]["q5"]["list"]["free"]  # noqa: E731
        state = lambda run: self.admin.json("GET", f"/api/runs/{run}")  # noqa: E731
        urls = lambda run: sorted(g["values"]["url"] for g in self.claim_got(run, "M"))  # noqa: E731
        want = lambda *n: [f"https://n.com/{i}" for i in n]  # noqa: E731

        def soon(check, what, timeout=30):
            end = time.time() + timeout
            while time.time() < end:
                if check():
                    return
                time.sleep(0.2)
            self.fail(what)

        brings([item(0), item(1), item(2, "ข่าวที่ 1 ของวัน"), item(3), item(4)])  # 2 has the headline of 1
        # no machine that does the work is on: nothing leaves the list for a run that cannot work on it
        off = Client(self.url).json("POST", "/api/workers/register", {"name": "g7q5-off", "tags": [tm]}, headers={"X-Join-Token": JOIN})
        from datetime import datetime, timedelta, timezone
        self.db.workers.update_one({"_id": off["worker_id"]}, {"$set": {"last_seen": datetime.now(timezone.utc) - timedelta(minutes=5)}})
        idle = watch({"at_once": 2, "feed": {"all": True}, "stop": {"minutes": 60}}, workers=[off["worker_id"]])
        time.sleep(2)
        self.assertEqual((idle["taken"], free()), (0, 5), "its machine is off: the list is not touched")
        self.admin.json("POST", f"/api/runs/{idle['run_id']}/cancel")
        # the valve on the way is shut: nothing is handed out (it would sit at the gate and count as taken)
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v5", "open": False})
        r = watch({"at_once": 2, "feed": {"all": True}, "stop": {"minutes": 60}})
        run = r["run_id"]
        time.sleep(2)
        self.assertEqual((r["taken"], ready(run), free()), (0, 0, 5), "shut: the list stays as it is")
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v5", "open": True})
        soon(lambda: ready(run) == 2, "open: two go in, as many as the run does at once")
        time.sleep(2)
        self.assertEqual((ready(run), free()), (2, 3), "no more than at once, though the gate hands 2 to each ask")
        self.workers(2, [tm])
        soon(lambda: len(urls(run)) == 4 and free() == 0, "the list goes out to its end")
        soon(lambda: state(run)["state"] == "waiting", "then the run waits, it is not over")
        self.assertEqual(urls(run), want(0, 1, 3, 4), "each once; the duplicate headline is not worked on")
        self.assertEqual(state(run)["series"]["taken"], 5, "taken = items off the list, the duplicate too")
        self.assertEqual(fdb.packets.count_documents({"run_id": run, "sink_port": "k5:out"}), 1, "only the duplicate is in the store")
        n = fdb.packets.count_documents({"run_id": run})
        time.sleep(2)
        self.assertEqual(fdb.packets.count_documents({"run_id": run}), n, "watching an empty list leaves nothing behind")
        # the box before the gate brings a new list in another run: taken with no one pressing anything
        brings([item(i) for i in (3, 4, 5, 6)])
        soon(lambda: len(urls(run)) == 6, "the new list goes out too")
        self.assertEqual(urls(run), want(0, 1, 3, 4, 5, 6))
        soon(lambda: state(run)["jobs"] == {"DONE": 6} and state(run)["state"] == "waiting", "all six done, waiting again")
        self.admin.json("POST", f"/api/runs/{run}/stop", {"how": "finish"})

        # a run of what waits now is not a watch: it takes pieces, the list is asked by ▶ แจกงาน (item 262)
        brings([item(i) for i in range(10, 16)])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "M", "to": "M"}, "take": "first",
                                                  "limits": {"at_once": 1, "feed": {"all": True}}})
        self.assertEqual((e.exception.code, free()), ("NOTHING_WAITING", 6))
        # "หยิบ 3 ชิ้น": three items, then the run ends by itself · ticked boxes are the same as a range
        run = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"boxes": ["M"]}, "take": "first", "wait": True,
                                                    "limits": {"at_once": 2, "feed": {"n": 3}}})
        self.assertEqual(run["taken"], 2, "the answer says what went in at the start")
        self.assertEqual(self.wait(run["run_id"], timeout=60)["jobs"], {"DONE": 3})
        self.assertEqual(free(), 3)
        # ⏰ เว้นระยะ: one, then the wait
        run = watch({"at_once": 3, "feed": {"all": True}, "stop": {"minutes": 60}, "pace": {"min": 5, "max": 5}})["run_id"]
        soon(lambda: len(urls(run)) == 1, "the first goes in")
        time.sleep(2)
        self.assertEqual((len(urls(run)), free()), (1, 2), "the next only when the wait is up")
        self.admin.json("POST", f"/api/runs/{run}/cancel")

    def test_g7o_memory_gate_needs_a_bucket(self):
        r = self.admin.json("POST", "/api/compile", self.mem_flow("g7o", bucket="", keys=[{"from": "value", "field": "url"}]))
        self.assertTrue(any(i["code"] == "GATE_CONFIG" and "ถัง" in i["message"] for i in r["issues"]))

    def test_g8_a_closed_valve_is_a_pipe_taken_off(self):
        """Owner 11 Nov 2026: "วาว์ลอะ ควรมีพฤติกรรมที่ว่า ถ้าปิด ของจะไม่ไหลมาเส้นนี้เลย" · "วาว์ล จะไม่มีของมากองอีก":
        nothing goes down a closed valve's line and nothing waits in front of it; with another pipe the piece goes
        that way only; with none it sits at the box before the valve (not lost), and opening the valve lets nothing
        out by itself: "▶" on the box behind it takes it."""
        t, name = "g8", "วาล์ว-g8"
        self.workers(1, [t])
        f = flow([box("S", requires=[t]), gate("valve8", "valve", ["in"], ["out"], open=False), box("C", requires=[t]),
                  box("D", requires=[t])],
                 [edge("S", "out", "valve8", "in"), edge("valve8", "out", "C", "in"), edge("S", "out", "D", "in")])
        run = self.start_named(name, f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["state"], "finished", "nothing held: the run ends")
        # owner 12 Nov 2026: "นายลืมบอกเวลารวมอะ": the run's time, from its start to its last job, not growing after
        self.assertGreater(st["elapsed"], 0)
        time.sleep(1.5)
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["elapsed"], st["elapsed"], "a finished run's time stays")
        self.assertEqual((st["gates"]["valve8"]["light"], st["gates"]["valve8"]["held"]), ("red", 0))
        self.assertEqual((self.job_sizes(run, "C"), self.job_sizes(run, "D")), ([], [1, 1, 1]), "only along the open pipe")
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        self.assertEqual(stock().get("S", {}).get("here", 0), 0, "nothing sits for the closed line")

        name = "วาล์ว-g8b"
        f = flow([box("S", requires=[t]), gate("valve8", "valve", ["in"], ["out"], open=False), box("C", requires=[t])],
                 [edge("S", "out", "valve8", "in"), edge("valve8", "out", "C", "in")])
        run = self.start_named(name, f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])
        st = self.wait(run, timeout=60)
        self.assertEqual((st["state"], self.job_sizes(run, "C")), ("finished", []))
        s = stock()
        self.assertEqual((s["S"]["here"], s.get("C", {}).get("ready", 0)), (3, 0), "the only way on is shut: the pieces sit at S, not ready at C")
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "C"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING", "▶ on C takes nothing through a closed valve")
        r = self.admin.json("POST", "/api/valves", {"flow": name, "gate": "valve8", "open": True})
        self.assertEqual(r["released"], 0, "opening lets nothing out by itself")
        self.assertEqual((stock()["S"]["here"], stock()["C"]["ready"]), (3, 3), "open: they wait for C")
        r = self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "C"})
        self.assertEqual(r["inputs"], 3)
        self.assertEqual(self.wait(r["run_id"], timeout=60)["jobs"], {"DONE": 3}, "taken through the open valve")
        self.assertEqual(stock().get("S", {}).get("here", 0), 0)

    def test_g8c_nothing_is_ready_through_a_closed_valve(self):
        """Phase 8 item 276 (คุณTop 15 Dec 2026, เฝ้า 4: 📥 ช่องรับ → วาล์ว → ⊘ เปิดทาง → 🔌 ChatGPT API, "ถ้าปิดวาว์ลไว้มันไม่ควร
        ขึ้นงานพร้อมทำนะ"): the box behind a closed valve counts and lists nothing, "▶" on it (or on the whole factory, when
        every way is closed) takes nothing out of the inbox; the valve open, they are ready again and C gets them."""
        t = "g8c"
        self.workers(1, [t])
        a = self.upload("a.md", "หนึ่ง")
        for name, other in (("วาล์ว-g8c-ทางเดียว", False), ("วาล์ว-g8c-มีทางอื่น", True)):
            f = flow([gate("ib", "receive", [], ["out"]), gate("v1", "valve", ["in"], ["out"]),
                      gate("v2", "valve", ["in"], ["out"], open=False), box("C", requires=[t]), box("B", requires=[t])],
                     [edge("ib", "out", "v1", "in"), edge("v1", "out", "v2", "in"), edge("v2", "out", "C", "in"),
                      *([edge("ib", "out", "B", "in")] if other else [])])
            vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
            self.admin.json("POST", f"/api/flows/{name}/inbox/import", {"inbox": "ib", "pieces": [{"items": [a]}] * 3})
            at = lambda n, k: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
            listed = lambda n: len(self.admin.json("GET", f"/api/flows/{name}/stock/{n}?waiting=1")["pieces"])  # noqa: E731
            valve = lambda g, o: self.admin.json("POST", "/api/valves", {"flow": name, "gate": g, "open": o})  # noqa: E731
            inbox = lambda: self.admin.json("GET", f"/api/flows/{name}/inbox")["waiting"]  # noqa: E731
            for v1, v2 in ((True, False), (False, True), (False, False)):
                valve("v1", v1), valve("v2", v2)
                self.assertEqual((at("ib", "here"), at("C", "ready"), listed("C")), (3, 0, 0), (name, v1, v2))
                drawn = self.admin.json("POST", f"/api/flows/{name}/stock/as-drawn", f)["boxes"]
                self.assertEqual(drawn.get("C", {}).get("ready", 0), 0, "the run window counts the same")
                tries = [("/api/runs/box", {"version_id": vid, "box": "C"})]
                if not other:
                    tries.append(("/api/runs", {"version_id": vid, "inputs": [], "take": "all"}))
                for path, body in tries:
                    with self.assertRaises(ApiError) as e:
                        self.admin.json("POST", path, body)
                    self.assertEqual(e.exception.code, "NOTHING_WAITING")
                self.assertEqual(inbox(), {"ib": 3}, "they stay in the inbox")
            self.assertEqual(at("B", "ready"), 3 if other else 0, "the open pipe is not touched")
            valve("v1", True), valve("v2", True)
            self.assertEqual((at("C", "ready"), listed("C")), (3, 3))
            r = self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "C"})
            self.assertEqual(self.wait(r["run_id"], timeout=60)["jobs"], {"DONE": 3}, "C had them all")
            self.assertEqual((at("C", "ready"), at("B", "ready"), inbox()), (0, 3 if other else 0, {}))

    def test_g8d_an_and_gate_behind_a_closed_valve(self):
        """Item 276: one leg of a story comes through a closed valve: the story is not whole, so not ready; open, it is."""
        t, name = "g8d", "วาล์ว-g8d"
        self.workers(1, [t])
        f = flow([box("S", requires=[t]), gate("v", "valve", ["in"], ["out"]), gate("J", "and", ["a", "b"], ["out"], mode="pair"),
                  box("C", requires=[t]), box("M", requires=[t])],
                 [edge("S", "out", "v", "in"), edge("v", "out", "J", "a"), edge("S", "out", "M", "in"), edge("M", "out", "J", "b"),
                  edge("J", "out", "C", "in")])
        self.wait(self.start_named(name, f, [{"box": "S", "port": "in", "blank": True, "data": {"n": 1}}], range={"from": "S", "to": "S"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "M", "to": "M"}, "take": "first"})["run_id"])
        c = lambda: (lambda b: (b.get("ready", 0), b.get("short", 0)))(  # noqa: E731
            self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get("C", {}))
        valve = lambda o: self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v", "open": o})  # noqa: E731
        self.assertEqual(c(), (1, 0), "both legs wait, the valve open")
        valve(False)
        self.assertEqual(c()[0], 0, "a leg behind the closed valve")
        valve(True)
        self.assertEqual(c(), (1, 0))

    def test_g9_timeout_fires_only_when_late(self):
        t = "g9"
        f = flow([box("S", requires=[t]), box("slow", requires=[t], executor={"type": "passthrough", "delay": 4}),
                  box("quick", requires=[t]),
                  gate("late", "timeout", ["start", "arrived"], ["late"], seconds=2),
                  gate("ontime", "timeout", ["start", "arrived"], ["late"], seconds=3),
                  box("L", requires=[t]), box("L2", requires=[t])],
                 [edge("S", "out", "late", "start"), edge("S", "out", "slow", "in"), edge("slow", "out", "late", "arrived"),
                  edge("late", "late", "L", "in"),
                  edge("S", "out", "ontime", "start"), edge("S", "out", "quick", "in"), edge("quick", "out", "ontime", "arrived"),
                  edge("ontime", "late", "L2", "in")])
        self.workers(1, [t], slots=4)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])
        self.wait(run, timeout=60)
        self.assertEqual((len(self.job_sizes(run, "L")), len(self.job_sizes(run, "L2"))), (2, 0))

    def test_g10_clock_starts_a_run(self):
        t = "g10"
        f = flow([gate("clk", "clock", [], ["tick"], every_minutes=60), box("C", requires=[t])],
                 [edge("clk", "tick", "C", "in")])
        v = self.admin.json("POST", "/api/flows/t/publish", f)
        self.workers(1, [t])
        run = self.admin.json("POST", "/api/clocks/fire", {"version_id": v["version_id"], "gate": "clk"})["run_id"]
        self.wait(run, timeout=60)
        res = self.admin.json("GET", f"/api/runs/{run}/results")
        self.assertEqual(len(res), 1)
        self.assertIn("tick", res[0]["data"])

    def test_g11_clock_schedule_fires_by_itself(self):
        t = "g11"
        f = flow([gate("clk11", "clock", [], ["tick"], every_minutes=60), box("C", requires=[t])],
                 [edge("clk11", "tick", "C", "in")])
        self.admin.json("PUT", "/api/flows/sched11", {**f, "name": "sched11"})
        sch = self.admin.json("POST", "/api/flows/sched11/schedule", {"active": True})
        self.assertTrue(sch["active"])
        self.assertIn("clk11", sch["next"])
        from datetime import datetime, timedelta, timezone
        self.db.flow_schedules.update_one({"_id": "sched11"},
                                          {"$set": {"next.clk11": datetime.now(timezone.utc) - timedelta(seconds=1)}})
        self.workers(1, [t])
        deadline = time.time() + 30
        run = None
        while not run and time.time() < deadline:
            r = self.db.runs.find_one({"name": "sched11", "trigger.clock": "clk11"})
            run = r and r["_id"]
            time.sleep(0.3)
        self.assertIsNotNone(run, "the server started the run on its own")
        self.wait(run, timeout=30)
        nxt = self.db.flow_schedules.find_one({"_id": "sched11"})["next"]["clk11"]
        self.assertGreater(nxt, datetime.now(timezone.utc) + timedelta(minutes=50), "next tick moved an hour ahead")
        self.admin.json("POST", "/api/flows/sched11/schedule", {"active": False})

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_g14_and_gate_legs_become_folders(self):
        t = "g14"
        f = flow([box("S", requires=[t]), box("w", requires=[t]), box("p", requires=[t]),
                  gate("and14", "and", ["a", "b"], ["out"], mode="pair"),
                  box("asm", requires=[t], executor={"type": "llm-cli", "provider": "codex", "prompt": "TASK: assemble"})],
                 [edge("S", "out", "w", "in"), edge("S", "out", "p", "in"), edge("w", "out", "and14", "a"),
                  edge("p", "out", "and14", "b"), edge("and14", "out", "asm", "in")])
        f["nodes"][3]["inputs"] = [{"id": "a", "name": "บทความ"}, {"id": "b", "name": "รูป"}]
        self.workers(1, [t], env={"ANVIL_CODEX": str(HERE / "fake_codex.cmd"), "ANVIL_TEST_PYTHON": sys.executable})
        run = self.start(f, [{"box": "S", "port": "in", "data": {"text": "ข่าว"}}])
        self.wait(run, timeout=60)
        res = self.admin.json("GET", f"/api/runs/{run}/results")
        body = urllib.request.urlopen(f"{self.url}/api/blobs/{res[0]['items'][0]['sha256']}").read().decode("utf-8")
        files = body.split("files=")[1]
        self.assertIn("in/บทความ/01-w/", files, "pieces are grouped by the AND leg name, then by the box they came from")
        self.assertIn("in/รูป/02-p/", files)

    def test_g15_and_all_waits_for_a_loop_back_to_finish(self):
        """Writer ⇄ referee loops (referee always sends it back, at most 3 laps) upstream of an AND (every piece).
        The AND must wait until the loop has died out, then release what it has — never hang."""
        t = "g15"
        f = flow([box("S", requires=[t]),
                  box("W", ins=("in", "fix"), outs=("draft",), requires=[t], executor={"type": "passthrough", "port": "draft", "delay": 0.3},
                      **{"inputs": [{"id": "in", "name": "in", "required": True}, {"id": "fix", "name": "fix", "required": False}]}),
                  box("R", outs=("pass", "fail"), requires=[t], executor={"type": "passthrough", "port": "fail", "delay": 0.3}),
                  box("img", requires=[t]),
                  gate("all15", "and", ["text", "pic"], ["out"], mode="all"), box("asm", requires=[t])],
                 [edge("S", "out", "W", "in"), edge("W", "draft", "R", "in"), edge("R", "fail", "W", "fix", maxHops=3),
                  edge("R", "pass", "all15", "text"), edge("S", "out", "img", "in"), edge("img", "out", "all15", "pic"),
                  edge("all15", "out", "asm", "in")])
        self.workers(1, [t], slots=3)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": 1}}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["state"], "finished", "the AND did not hang")
        self.assertEqual((st["boxes"]["W"]["DONE"], st["boxes"]["R"]["DONE"], st["dropped"]), (4, 4, 1))
        asm = list(self.db.jobs.find({"run_id": run, "box": "asm"}))
        self.assertEqual(len(asm), 1)
        self.assertEqual(len(asm[0]["inputs"]["in"]), 1, "only the picture: the text never passed the referee")
        last_loop = max(j["finished_at"] for j in self.db.jobs.find({"run_id": run, "box": {"$in": ["W", "R"]}}))
        self.assertGreaterEqual(asm[0]["created_at"], last_loop, "released only after the loop finished")

    def test_g16_and_all_with_loop_that_passes(self):
        t = "g16"
        f = flow([box("S", requires=[t]),
                  box("W", ins=("in", "fix"), outs=("draft",), requires=[t], executor={"type": "passthrough", "port": "draft"},
                      **{"inputs": [{"id": "in", "name": "in", "required": True}, {"id": "fix", "name": "fix", "required": False}]}),
                  box("R", outs=("pass", "fail"), requires=[t], executor={"type": "passthrough", "port": "pass", "delay": 0.5}),
                  box("img", requires=[t]), gate("all16", "and", ["text", "pic"], ["out"], mode="all"), box("asm", requires=[t])],
                 [edge("S", "out", "W", "in"), edge("W", "draft", "R", "in"), edge("R", "fail", "W", "fix", maxHops=3),
                  edge("R", "pass", "all16", "text"), edge("S", "out", "img", "in"), edge("img", "out", "all16", "pic"),
                  edge("all16", "out", "asm", "in")])
        self.workers(1, [t], slots=3)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])
        self.wait(run, timeout=60)
        self.assertEqual(self.job_sizes(run, "asm"), [2, 2, 2], "text + picture for each story")

    def test_g17_delay_counts_down_each_piece(self):
        t = "g17"
        f = flow([box("S", requires=[t]), gate("d17", "delay", ["in"], ["out"], seconds=3), box("C", requires=[t])],
                 [edge("S", "out", "d17", "in"), edge("d17", "out", "C", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])
        st = self.wait(run, timeout=30, states=("waiting",))
        self.assertEqual((st["gates"]["d17"]["held"], st["gates"]["d17"]["light"]), (2, "red"))
        self.wait(run, timeout=30)
        s_done = max(j["finished_at"] for j in self.db.jobs.find({"run_id": run, "box": "S"}))
        c_jobs = list(self.db.jobs.find({"run_id": run, "box": "C"}))
        self.assertEqual(len(c_jobs), 2)
        self.assertGreaterEqual(min(j["created_at"] for j in c_jobs) - s_done, __import__("datetime").timedelta(seconds=2.5),
                                "each piece waited about the delay before moving on")

    def test_g18_not_is_placeholder_only(self):
        f = flow([box("S"), gate("n18", "not", ["in"], ["out"]), box("C")],
                 [edge("S", "out", "n18", "in"), edge("n18", "out", "C", "in")])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/publish", f)
        self.assertEqual(e.exception.status, 422)
        self.assertIn("NOT_UNFINISHED", [i["code"] for i in e.exception.body["issues"]])
        unwired = flow([box("S"), gate("n18", "not", ["in"], ["out"])], [])
        self.admin.json("POST", "/api/flows/t/publish", unwired)  # an unconnected NOT does not block a run

    def test_g13_buffer_can_collect_across_runs(self):
        t = "g13"
        f = flow([box("S", requires=[t]), gate("buf13", "buffer", ["in", "release"], ["out"], size=3, scope="flow"),
                  box("C", requires=[t])],
                 [edge("S", "out", "buf13", "in"), edge("buf13", "out", "C", "in")])
        f["name"] = "across13"
        self.workers(1, [t])
        v = self.admin.json("POST", "/api/flows/across13/publish", f)
        run1 = self.admin.json("POST", "/api/runs", {"version_id": v["version_id"],
                                                     "inputs": [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)]})["run_id"]
        st1 = self.wait(run1, timeout=60, states=("waiting",))
        self.assertEqual(st1["gates"]["buf13"]["detail"], "2/3")
        run2 = self.admin.json("POST", "/api/runs", {"version_id": v["version_id"],
                                                     "inputs": [{"box": "S", "port": "in", "blank": True, "data": {"n": 9}}]})["run_id"]
        self.wait(run2, timeout=60)
        self.assertEqual(self.job_sizes(run2, "C"), [3], "two pieces from the first run + one from the second")
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run1}")["state"], "finished", "run 1 no longer waits")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_g12_ai_box_values_feed_a_filter(self):
        t = "g12"
        f = flow([box("ai", requires=[t], executor={"type": "llm-cli", "provider": "codex", "prompt": "TASK: VALUES score it"}),
                  gate("f12", "filter", ["in"], ["pass", "fail"], field="คะแนน", op=">=", value=7),
                  box("P", requires=[t]), box("F", requires=[t])],
                 [edge("ai", "out", "f12", "in"), edge("f12", "pass", "P", "in"), edge("f12", "fail", "F", "in")])
        self.workers(1, [t], env={"ANVIL_CODEX": str(HERE / "fake_codex.cmd"), "ANVIL_TEST_PYTHON": sys.executable})
        run = self.start(f, [{"box": "ai", "port": "in", "data": {"text": "ข่าว"}}])
        self.wait(run, timeout=60)
        self.assertEqual((len(self.job_sizes(run, "P")), len(self.job_sizes(run, "F"))), (1, 0))
        res = self.admin.json("GET", f"/api/runs/{run}/results")
        self.assertEqual(res[0]["data"]["values"], {"คะแนน": 8})
        self.assertEqual([i["name"] for i in res[0]["items"]], ["answer.md"], "the values file is not sent as a file")

    # ---------------------------------------------------------------- phase 3: what a box has attached
    def upload(self, name, text):
        p = self.tmp / "up" / uuid.uuid4().hex[:6] / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text).lstrip(), encoding="utf-8")
        return self.admin.put_file(p)

    def body(self, item):
        return urllib.request.urlopen(f"{self.url}/api/blobs/{item['sha256']}").read().decode("utf-8")

    FAKE = {"ANVIL_CODEX": str(HERE / "fake_codex.cmd"), "ANVIL_TEST_PYTHON": sys.executable}

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r4_the_canvas_sees_model_effort_and_steps_while_an_agent_works(self):
        """Owner 10 Nov 2026: "มันรันจริงป่าวเนี่ย … รันด้วยโมเดลอะไร effort อะไร": while Codex works, the machine reads
        its log and says (with each heartbeat) the model and effort, how many steps, and the latest one."""
        t = "r4"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "PROGRESS ทำงานช้าๆ"})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        deadline, seen = time.time() + 40, None
        while time.time() < deadline:
            claimed = (self.admin.json("GET", f"/api/runs/{run}").get("live") or {}).get("claimed", {}).get("ag") or []
            p = (claimed[0].get("p") if claimed else None) or {}
            if p.get("steps", 0) >= 2:
                seen = p
                break
            time.sleep(0.5)
        self.assertIsNotNone(seen, "the progress reached the canvas while the job ran")
        self.assertEqual((seen["model"], seen["effort"]), ("gpt-fake-luna", "high"))
        self.assertTrue(seen["last"].startswith("รันคำสั่ง:"), seen)
        self.assertLess(seen["age"], 15)
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})

    def test_r5_the_run_dialog_picks_the_model_and_effort(self):
        """Owner 10 Nov 2026: "ค่าเริ่มต้นโมเดลตอนนี้มันรันด้วย luna medium มันต้องมีปุ่มให้ปรับก่อนกดรันนะ": the model /
        effort picked in the run dialog reaches Codex for every AI box of the run (not the box's own); without a pick
        the machine's defaults (never what an older flow still has in the box); a bad pick is refused."""
        t = "r5"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "ARGS",
                                                     "model": "gpt-box-own", "effort": "low"})], [])
        self.workers(1, [t], env=self.FAKE)
        answer = lambda run: self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])  # noqa: E731
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], ai={"model": "gpt-picked", "effort": "xhigh"})
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        self.assertIn("model=gpt-picked effort=xhigh", answer(run))
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["ai"], {"model": "gpt-picked", "effort": "xhigh"})
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        # owner 10 Nov 2026: the model is picked when you press run, not in the box: an older flow's box model is not used
        # phase 7 item 182 (owner 20 Nov 2026: "ค่าประจำเครื่องก็ไม่ควรเป็น astra"): no pick = Luna high, not the machine's own
        self.assertRegex(answer(run), r"model=gpt-6-luna effort=high\r?\n", "no pick: Luna high, not the box's or the machine's")
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["ai"], {"model": "gpt-6-luna", "effort": "high"})
        with self.assertRaises(ApiError) as e:
            self.start(f, [{"box": "ag", "port": "in", "blank": True, "data": {}}], ai={"effort": "a lot"})
        self.assertEqual(e.exception.status, 422)

    def test_r5c_a_box_locked_to_a_model_keeps_it(self):
        """Phase 7 item 260 (owner 4 Dec 2026: "ถ้าติ๊กเลือกไว้กล่องนี้จะใช้โมเดลตามที่ตั้งค่าไว้ในกล่อง จะไม่ใช้ค่าที่ตั้งไว้ในรัน"):
        a box with a 🔒 locked model runs with it whatever the run picked; the box beside it without a lock runs with the
        run's pick. The job reader says which was used and that it was locked. The owner's run with a box locked to
        Claude is refused (item 248), naming the box, and no run is made."""
        t = "r5c"
        locked = {"provider": "codex", "model": "gpt-locked", "effort": "low"}
        f = flow([box("lk", requires=[t], ai_lock=locked, executor={"type": "agent", "provider": "codex", "agents_md": "ARGS"}),
                  box("free", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "ARGS"})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "lk", "port": "in", "data": {"text": "x"}}, {"box": "free", "port": "in", "data": {"text": "y"}}],
                         ai={"model": "gpt-picked", "effort": "xhigh"})
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 2})
        said = [self.body(r["items"][0]) for r in self.admin.json("GET", f"/api/runs/{run}/results")]
        self.assertEqual(len(said), 2)
        self.assertEqual(sum("model=gpt-locked effort=low" in s for s in said), 1, "the locked box: its lock, not the run's pick")
        self.assertEqual(sum("model=gpt-picked effort=xhigh" in s for s in said), 1, "the box beside it: the run's pick")
        job = self.db.jobs.find_one({"run_id": run, "box": "lk"})
        self.assertEqual(job["ai_lock"], locked)
        seen = self.admin.json("GET", f"/api/runs/{run}/boxes/lk/jobs")["jobs"][0]["ran_with"]
        self.assertEqual((seen["picked"], seen.get("locked")), (locked, True))

        claude = flow([box("lk", requires=[t], ai_lock={"provider": "claude", "model": "sonnet"},
                           executor={"type": "agent", "provider": "codex", "agents_md": "ARGS"})], [])
        runs = self.db.runs.count_documents({})
        with self.assertRaises(ApiError) as e:
            self.start(claude, [{"box": "lk", "port": "in", "data": {"text": "x"}}])
        self.assertEqual((e.exception.status, e.exception.code), (422, "CLAUDE_LOCKED"))
        self.assertIn("กล่อง lk ล็อกโมเดลไว้ที่ Claude", str(e.exception))
        self.assertEqual(self.db.runs.count_documents({}), runs, "no run was made")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r7_the_run_dialog_picks_claude_instead_of_codex(self):
        """Owner 10 Nov 2026: "ตอนรัน ให้เลือกโมเดลเป็น claude ได้ด้วย … ในอนาคตจะได้ใช้ค่ายไหนก็ได้": a box set to Codex
        runs on Claude Code when the run picks Claude: only a machine with Claude takes it, the box's Codex model is not
        passed to Claude, the picked Claude model is; without the pick it stays Codex. Since phase 7 item 248 only a
        member's run on their own machine may pick Claude (the owner's is refused: test_r7b), so these are a member's."""
        t = "r7"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "ARGS",
                                                     "model": "gpt-box-own", "effort": "low"})], [])
        # a machine with Claude Code only: no Codex on PATH, none from the Codex desktop app
        (self.tmp / "no-apps").mkdir(exist_ok=True)
        claude_only = {"ANVIL_CLAUDE": str(HERE / "fake_claude.cmd"), "ANVIL_CODEX": "", "ANVIL_TEST_PYTHON": sys.executable,
                       "PATH": os.environ.get("SystemRoot", "C:\\Windows") + "\\System32", "LOCALAPPDATA": str(self.tmp / "no-apps")}
        start = self.member_start("เคลาด์r7", "203.0.113.31", [t], claude_only)
        answer = lambda run: self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])  # noqa: E731
        run = start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], ai={"provider": "claude", "model": "fable", "effort": "high"})
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1}, (self.db.jobs.find_one({"run_id": run}) or {}).get("error"))
        self.assertIn("ตอบจาก fake claude\nmodel=fable\neffort=high", answer(run), "claude --model fable --effort high")
        job = self.db.jobs.find_one({"run_id": run})
        self.assertIn("claude", job["requires"])
        self.assertNotIn("codex", job["requires"], "no Codex needed for this run")
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["ai"], {"provider": "claude", "model": "fable", "effort": "high"})
        run = start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], ai={"provider": "claude"})
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        self.assertIn("model=sonnet\neffort=high", answer(run), "the box's Codex model is not given to Claude: Sonnet high (item 182)")
        # team 02 (12 Nov 2026): only the tools a box works with, no skills or MCP servers of the machine
        self.assertIn("tools=Read,Write,Edit,Glob,Grep\nstrict-mcp=True\nno-skills=True\n", answer(run))
        # no pick: still Codex, which this machine does not have, so it waits for one that has
        run = start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        time.sleep(3)
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["jobs"], {"READY": 1}, "Codex jobs wait for a Codex machine")
        self.assertIn("codex", self.db.jobs.find_one({"run_id": run})["requires"])
        self.admin.json("POST", f"/api/runs/{run}/cancel")
        with self.assertRaises(ApiError):
            self.start(f, [{"box": "ag", "port": "in", "blank": True, "data": {}}], ai={"provider": "gemini-cli"})
        # while Claude works the canvas sees its steps (owner 10 Nov 2026: "ไม่มี%คืบหน้าเลย … รันอยู่จริงๆหรือมันค้าง"):
        # Claude Code runs with --output-format stream-json, one event per line; the tokens still come from its result
        slow = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "PROGRESS ทำงานช้าๆ"})], [])
        run = start(slow, [{"box": "ag", "port": "in", "data": {"text": "x"}}], ai={"provider": "claude", "model": "haiku"})
        deadline, seen = time.time() + 40, None
        while time.time() < deadline:
            claimed = (self.admin.json("GET", f"/api/runs/{run}").get("live") or {}).get("claimed", {}).get("ag") or []
            p = (claimed[0].get("p") if claimed else None) or {}
            if p.get("steps", 0) >= 2:
                seen = p
                break
            time.sleep(0.5)
        self.assertIsNotNone(seen, "Claude's steps reached the canvas while the job ran")
        self.assertEqual(seen["model"], "haiku")
        self.assertTrue(seen["last"].startswith("รันคำสั่ง: dir in"), seen)
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        self.assertEqual((self.db.jobs.find_one({"run_id": run}).get("metrics") or {}).get("tokens"), 345,
                         "300 in + 45 out, from the result event")
        # Claude Code whose login ran out (Top's machine): said plainly, tried once
        gone = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "LOGIN_GONE"})], [])
        run = start(gone, [{"box": "ag", "port": "in", "data": {"text": "x"}}], ai={"provider": "claude"}, max_attempts=3)
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 1)
        self.assertTrue(job["error"].startswith("Claude Code ในเครื่อง "), job["error"][:120])
        self.assertIn("/login", job["error"])

    def test_r7b_claude_is_locked_for_the_owner_and_a_admin_on_the_servers_machines(self):
        """🔒 Phase 7 item 248 (owner 1 Dec 2026: "ช่วยเมคชัวด้วยนะว่ามันลอคได้จริงๆ ฉันไม่อยากให้โควต้านายกับฉันหมดซะก่อน" ·
        "รวมถึง admin ที่สั่ง server รันด้วย"): ▶ of the owner (and a script sending /api/runs itself) and a แอดมิน's run on
        the machines picked are refused with Claude, said in Thai, never switched to Codex; the Server's own kind of
        worker (--no-claude) does not offer Claude even where Claude Code is there."""
        t = "r7b"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "claude", "agents_md": "ARGS"})], [])
        one = [{"box": "ag", "port": "in", "data": {"text": "x"}}]
        runs = self.db.runs.count_documents({})
        for ai in ({"provider": "claude"}, {"provider": "claude", "model": "fable", "effort": "max"}):
            with self.assertRaises(ApiError) as e:
                self.start(f, one, ai=ai)
            self.assertEqual((e.exception.status, e.exception.code), (422, "CLAUDE_LOCKED"))
            self.assertIn("ใช้ได้แค่ Codex", str(e.exception))
        self.assertEqual(self.db.runs.count_documents({}), runs, "no run was made")

        # the Server's kind of machine: Claude Code is there, --no-claude does not offer it
        (self.tmp / "no-apps").mkdir(exist_ok=True)
        fake = {"ANVIL_CLAUDE": str(HERE / "fake_claude.cmd"), "LOCALAPPDATA": str(self.tmp / "no-apps")}
        self.workers(1, [t, "claude"], env=fake, label="-locked", args=["--no-claude"])
        self.workers(1, [t], env=fake, label="-open")
        deadline, tags = time.time() + 30, {}
        while time.time() < deadline and len(tags) < 2:
            tags = {w["name"]: w["tags"] for w in self.admin.json("GET", "/api/workers")["workers"]
                    if w["name"].startswith("test_r7b_claude_is_l")}
            time.sleep(0.3)
        locked = next(v for k, v in tags.items() if "-locked" in k)
        self.assertNotIn("claude", locked, "neither found nor typed in --tags")
        self.assertIn(t, locked)
        self.assertIn("claude", next(v for k, v in tags.items() if "-open" in k), "without the switch Claude is offered as before")

        # 🛡 a แอดมิน running on the Server's machine: refused the same
        far = {"X-Forwarded-For": "203.0.113.33"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "แอดมินr7b"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "admin"})
        boss_pc = next(w["worker_id"] for w in self.admin.json("GET", "/api/workers")["workers"] if "-locked" in w["name"])
        name = "r7b-ทีม"
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        v = web.json("POST", "/api/team/flows/" + urllib.parse.quote(name) + "/publish", {"flow": {**f, "name": name}}, headers=key)
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/runs/on", {"version_id": v["version_id"], "inputs": one, "workers": [boss_pc],
                                                    "ai": {"provider": "claude"}}, headers=key)
        self.assertEqual((e.exception.status, e.exception.code), (422, "CLAUDE_LOCKED"))
        # Codex on the same machines goes
        run = web.json("POST", "/api/team/runs/on", {"version_id": v["version_id"], "inputs": one, "workers": [boss_pc]}, headers=key)["run_id"]
        self.assertIn("codex", self.db.jobs.find_one({"run_id": run})["requires"])
        self.admin.json("POST", f"/api/runs/{run}/cancel")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r6_a_model_the_account_cannot_use_says_so_and_is_not_tried_again(self):
        """10 Nov 2026 (owner: "ทำไมมันรันแล้วพังอะ"): Top's Codex defaulted to gpt-6-luna, which a ChatGPT account may
        not use; every one of 3 tries failed with a long log. Now: one try, and a reason a person can act on."""
        t = "r6"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "MODEL_REFUSED"})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], max_attempts=3)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 1, "not tried again")
        self.assertTrue(job["error"].startswith("โมเดล gpt-6-luna ใช้กับบัญชี Codex ของเครื่อง "), job["error"][:200])
        self.assertIn("AI ที่ใช้รอบนี้", job["error"])

    def test_p1_python_box_runs_uploaded_scripts(self):
        t = "p1"
        helper = self.upload("helper.py", "def shout(s):\n    return s.upper() + ' !'\n")
        main = self.upload("หลัก.py", """
            import os, pathlib, time
            from helper import shout
            time.sleep(1)  # long enough that the second machine picks up work too
            text = " ".join(p.read_text() for p in sorted(pathlib.Path("in/in").rglob("*.txt")))
            out = pathlib.Path(os.environ["ANVIL_OUT"]) / "out"
            (out / "ผล.txt").write_text(shout(text) + " ไทย")
            print("เสร็จ")
        """)
        f = flow([box("py", requires=[t], executor={"type": "python", "scripts": [helper, main], "main": "หลัก.py"})], [])
        self.workers(2, [t], slots=1)
        run = self.start(f, [{"box": "py", "port": "in", "data": {"text": f"hello {i}"}} for i in range(4)])
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"DONE": 4}, st)
        machines = {j["lease"]["worker"] for j in self.db.jobs.find({"run_id": run})}
        self.assertEqual(len(machines), 2, "both machines fetched the scripts and ran them")
        bodies = sorted(self.body(r["items"][0]) for r in self.admin.json("GET", f"/api/runs/{run}/results"))
        self.assertEqual(bodies, [f"HELLO {i} ! ไทย" for i in range(4)], "every machine ran the same uploaded scripts")

    def test_d1_document_box_fetches_once_keeps_the_text_and_names_a_bot_page(self):
        """📄 คลังเอกสาร (phase 7 item 81): each request gets a result; the text by page; a bot page is listed, not passed"""
        import http.server
        import threading
        from pdf_helper import tiny_pdf
        hits = {}
        pages = {
            "/ประกาศ.pdf": ("application/pdf", tiny_pdf("CNY 240 million facility")),
            "/news.html": ("text/html; charset=utf-8",
                           "<html><body><h1>มติคณะกรรมการ</h1><p>อนุมัติให้เสนอผู้ถือหุ้นพิจารณา</p></body></html>".encode("utf-8")),
            "/blocked.pdf": ("text/html", b'<html><script src="/_Incapsula_Resource?x=1"></script><body></body></html>'),
        }

        class Site(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = urllib.parse.unquote(self.path)
                hits[path] = hits.get(path, 0) + 1
                ctype, body = pages.get(path, ("text/plain", b"nope"))
                self.send_response(200 if path in pages else 404)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        base = f"http://127.0.0.1:{site.server_address[1]}"
        dossier = {"case": "FMT", "history": [{"box": "1.2.1.2", "document_requests": [
            {"request_id": "D1", "url": base + "/%E0%B8%9B%E0%B8%A3%E0%B8%B0%E0%B8%81%E0%B8%B2%E0%B8%A8.pdf",
             "reason": "ตรวจวงเงินกู้สูงสุด", "case_id": "FMT", "source_id": "D1"},
            {"request_id": "D2", "url": base + "/news.html", "reason": "ตรวจสถานะวาระ"},
            {"request_id": "D3", "url": base + "/blocked.pdf", "reason": "ตรวจวันมีผล"},
        ]}]}
        t = "d1"
        f = flow([box("docs", requires=[t], outs=("out", "missing"), executor={"type": "docs"})], [])
        self.workers(1, [t])
        run = self.start(f, [{"box": "docs", "port": "in", "data": dossier}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 1}, st)
        pk = self.db.packets.find_one({"run_id": run, "origin.box": "docs"})
        self.assertEqual(pk["origin"]["port"], "missing", "one document is missing, so the file goes out the missing way")
        names = sorted(it["name"] for it in pk["items"])
        self.assertEqual(names, ["_data-1.json", "เอกสาร/D1.pdf", "เอกสาร/D1.txt", "เอกสาร/D2.html", "เอกสาร/D2.txt"], names)
        # both are a few words only (no_text), so each comes with its original for the box to read itself
        items = {it["name"]: it for it in pk["items"]}
        got = json.loads(self.body(items["_data-1.json"]))
        self.assertEqual(got["case"], "FMT", "the file goes on with what it had")
        res = {r["request_id"]: r for r in got["document_results"]}
        self.assertEqual([res[k]["status"] for k in ("D1", "D2", "D3")], ["ok", "ok", "blocked"])
        self.assertEqual((res["D1"]["kind"], res["D1"]["pages"], res["D1"]["source_id"]), ("pdf", 1, "D1"))
        self.assertEqual(res["D1"]["text_file"], "เอกสาร/D1.txt")
        self.assertIn("Incapsula", res["D3"]["note"])
        self.assertIn("CNY 240 million facility", self.body(items["เอกสาร/D1.txt"]))
        self.assertTrue(self.body(items["เอกสาร/D2.txt"]).startswith("[ส่วน 1]\n## มติคณะกรรมการ"))
        wanted = self.admin.json("GET", "/api/docs")["wanted"]
        self.assertEqual([w["url"] for w in wanted], [base + "/blocked.pdf"], "the bot page is listed for the team")
        # the same requests again: the store answers, the site is not asked twice
        run2 = self.start(f, [{"box": "docs", "port": "in", "data": dossier}])
        self.assertEqual(self.wait(run2, timeout=60)["jobs"], {"DONE": 1})
        self.assertEqual(hits["/ประกาศ.pdf"], 1)
        self.assertEqual(hits["/news.html"], 1)
        self.assertEqual(hits["/blocked.pdf"], 2, "a document that is still wanted is asked for again")
        pk2 = self.db.packets.find_one({"run_id": run2, "origin.box": "docs"})
        got2 = json.loads(self.body({it["name"]: it for it in pk2["items"]}["_data-1.json"]))
        self.assertTrue(all(r.get("from_store") for r in got2["document_results"] if r["status"] == "ok"))
        # someone drops the file in by hand: the next run finds all three, out the main way
        up = urllib.request.Request(f"{self.url}/api/docs/upload?url={urllib.parse.quote(base + '/blocked.pdf', safe='')}",
                                    data=tiny_pdf("effective 13 Nov"), method="POST", headers={"Content-Type": "application/pdf"})
        self.assertEqual(json.loads(urllib.request.urlopen(up).read())["doc"]["source"], "upload")
        self.assertEqual(self.admin.json("GET", "/api/docs")["wanted"], [])
        run3 = self.start(f, [{"box": "docs", "port": "in", "data": dossier}])
        self.assertEqual(self.wait(run3, timeout=60)["jobs"], {"DONE": 1})
        pk3 = self.db.packets.find_one({"run_id": run3, "origin.box": "docs"})
        self.assertEqual(pk3["origin"]["port"], "out")
        self.assertEqual(hits["/blocked.pdf"], 2)

    def test_d3_a_document_that_did_not_come_is_tried_again_when_the_file_comes_back(self):
        """📄 (Codex on FMT, 15 Nov 2026): a file released from 4.8 still carries "D9 blocked" from the first try.
        Before the team adds D9 it goes out the missing way again; after, D9 comes from the store and the file goes
        on to 4.5, with one result for D9 (the new one, saying what it was before)"""
        import http.server
        import threading
        from pdf_helper import tiny_pdf
        hits = {"n": 0}

        class Site(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                hits["n"] += 1
                body = b'<html><script src="/_Incapsula_Resource?x=1"></script><body></body></html>'
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        url = f"http://127.0.0.1:{site.server_address[1]}/0609NWS111120261939006330E.pdf"
        dossier = {"case": "FMT", "document_requests": [{"request_id": "D9", "url": url, "reason": "ตารางลูกหนี้"}],
                   "document_results": [{"request_id": "D9", "url": url, "status": "blocked", "note": "Incapsula"}]}
        t = "d3"
        f = flow([box("docs", requires=[t], outs=("out", "missing"), executor={"type": "docs"})], [])
        self.workers(1, [t])

        def once():
            run = self.start(f, [{"box": "docs", "port": "in", "data": dossier}])
            self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
            pk = self.db.packets.find_one({"run_id": run, "origin.box": "docs"})
            items = {it["name"]: it for it in pk["items"]}
            return pk["origin"]["port"], json.loads(self.body(items["_data-1.json"])), items

        port, got, _ = once()
        self.assertEqual(port, "missing", "D9 is still not there: the file waits again")
        self.assertEqual(hits["n"], 1, "the earlier 'blocked' is not taken as done: it is asked for again")
        self.assertEqual([(r["request_id"], r["status"]) for r in got["document_results"]], [("D9", "blocked")],
                         "one result per document: the new try takes the place of the old one")
        self.assertEqual(got["document_results"][0]["before"]["status"], "blocked")
        up = urllib.request.Request(f"{self.url}/api/docs/upload?url={urllib.parse.quote(url, safe='')}",
                                    data=tiny_pdf("The receivables schedule lists 12 accounts"), method="POST",
                                    headers={"Content-Type": "application/pdf"})
        urllib.request.urlopen(up).read()
        port, got, items = once()
        self.assertEqual(port, "out", "D9 is in the store now: on to 4.5")
        self.assertEqual(hits["n"], 1, "from the store, the site is not asked")
        [r] = got["document_results"]
        self.assertEqual((r["status"], r.get("from_store"), r["before"]["status"]), ("ok", True, "blocked"))
        self.assertIn(r.get("text_file") or r.get("original_file"), items)

    def test_d2_what_came_in_goes_on_as_one_piece_with_the_original_of_a_scan(self):
        """📄 (Codex on FMT, 15 Nov 2026): the piece's own data file is not sent on as a second piece, a file named
        _data-1.json is not overwritten by it, and a document with no text comes with its original"""
        import http.server
        import threading
        from pdf_helper import tiny_pdf
        pages = {"/a.pdf": tiny_pdf("The board approved a CNY 240 million loan facility secured by trade receivables "
                                    "of the company and its subsidiary for working capital until the end of 2027 subject to terms"),
                 "/scan.pdf": tiny_pdf("")}

        class Site(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                ctype, body = "application/pdf", pages.get(self.path, b"")
                self.send_response(200 if self.path in pages else 404)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.addCleanup(site.shutdown)
        base = f"http://127.0.0.1:{site.server_address[1]}"
        dossier = {"case": "FMT", "document_requests": [
            {"request_id": "A", "url": base + "/a.pdf", "reason": "วงเงิน"},
            {"request_id": "S", "url": base + "/scan.pdf", "reason": "ภาพสแกน"}]}
        t = "d2"
        # the second box gets a folder piece: its files + {"folder": ...} as the piece's own data
        f = flow([box("d1", requires=[t], executor={"type": "docs"}), box("d2", requires=[t], executor={"type": "docs"})],
                 [edge("d1", "out", "d2", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "d1", "port": "in", "data": dossier}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 2}, st)
        pks = list(self.db.packets.find({"run_id": run, "origin.box": "d2"}))
        self.assertEqual(len(pks), 1, "one piece in, one piece out")
        items = {it["name"]: it for it in pks[0]["items"]}
        self.assertEqual(sorted(items), ["_data-1.json", "เอกสาร/A.txt", "เอกสาร/S.pdf", "เอกสาร/S.txt"])
        got = json.loads(self.body(items["_data-1.json"]))
        self.assertEqual(got["case"], "FMT", "the file the run started with is not overwritten by the piece's data")
        res = {r["request_id"]: r for r in got["document_results"]}
        self.assertEqual(len(got["document_results"]), 2, "the second box does not ask again for what has a result")
        self.assertEqual(res["A"]["text_quality"]["status"], "ok")
        self.assertNotIn("original_file", res["A"])
        self.assertEqual((res["S"]["text_quality"]["status"], res["S"]["original_file"]), ("no_text", "เอกสาร/S.pdf"))
        self.assertTrue(self.body(items["เอกสาร/S.pdf"]).startswith("%PDF"))

    def test_c3_who_the_desk_listed_is_heard_through_documents_before_the_story_goes_on(self):
        """💬 (item 83; owner 16 Nov 2026: the factory contacts nobody, a party is heard through what it published):
        short of a party or a claim, the file goes out "ขาดผู้รับ" saying who and nothing is queued; heard on every
        claim (or read and found nothing), it goes on, the old note gone, and รวมคำตอบ shows how each was heard"""
        case = "C3-FMT"
        must = [{"case_id": case, "recipient_id": "FMT-BOARD", "recipient": {"name": "บอร์ด FMT"}, "claim_ids": ["C1", "C3"]},
                {"case_id": case, "recipient_id": "FMT-IFA", "recipient": {"name": "IFA ของ FMT"}, "claim_ids": ["C1"]}]
        base = {"active_case": case, "run": {"as_of": "2026-11-12T09:30:08+07:00"}, "must_ask": must,
                "sources": {"D6": {"public_from": "2026-11-11T19:39:00+07:00"}, "D9": {}},
                "document_results": [{"request_id": "D9", "source_id": "D9", "status": "blocked"}]}
        said = lambda who, claim: {"recipient_id": who, "claim_ids": [claim], "source_id": "D6", "locator": "หน้า 3",
                                   "quote": "บริษัทได้วงเงิน", "how_it_answers": "สิ่งตอบแทน", "coverage": "direct"}
        t = "c3"
        f = flow([box("o", requires=[t], outs=("out", "missing"), executor={"type": "comments-open", "require_must_ask": True}),
                  box("c", requires=[t], outs=("out", "pending", "late"), executor={"type": "comments-collect"})],
                 [edge("o", "out", "c", "in")])
        self.workers(1, [t])

        def once(doc):
            plan = self.upload("แผน-4.5.json", json.dumps(doc, ensure_ascii=False))
            run = self.start(f, [{"box": "o", "port": "in", "items": [plan], "data": None}])
            st = self.wait(run, timeout=60)
            self.assertNotIn("FAILED", st["jobs"], st)
            pk = self.db.packets.find_one({"run_id": run, "origin.box": "o"})
            got = json.loads(self.body({it["name"]: it for it in pk["items"]}["แผน-4.5.json"]))
            log = self.body({b["box"]: b for b in self.admin.json("GET", f"/api/runs/{run}/logs")}["o"]["jobs"][0]["logs"][0])
            return run, pk["origin"]["port"], got, log

        # nothing heard, D9 blocked and said to have nothing: short of both, nothing queued
        run, port, got, log = once({**base, "no_public_statement": [
            {"recipient_id": "FMT-BOARD", "claim_ids": ["C3"], "searched": [{"source_id": "D9", "result": "not_found"}]}]})
        self.assertEqual(port, "missing")
        self.assertEqual([g["recipient_id"] for g in got["must_ask_missing"]], ["FMT-BOARD", "FMT-BOARD", "FMT-IFA"])
        self.assertIn("เอกสารที่เปิดไม่ได้ไม่นับว่าไม่พบ", got["must_ask_missing"][0]["why"])
        self.assertIn("ไม่ลงคิวสักรายการ", log)
        self.assertEqual(self.db.comment_requests.count_documents({"case_id": case}), 0)
        # the board heard on C1 only
        run, port, got, _ = once({**base, "public_statements": [said("FMT-BOARD", "C1"), said("FMT-IFA", "C1")]})
        self.assertEqual((port, [g["why"] for g in got["must_ask_missing"]]), ("missing", ["บอร์ด FMT (FMT-BOARD) ขาด C3"]))
        # C3: D6 read, nothing there: on to รวมคำตอบ, the old note gone, nothing waits
        run, port, got, log = once({**base, "must_ask_missing": [{"why": "เก่า"}], "history": [{"comment_requests": [
                                        {"request_id": "R-OLD", "recipient": {"name": "บอร์ด FMT"}, "question": "?"}]}],
                                    "public_statements": [said("FMT-BOARD", "C1"), said("FMT-IFA", "C1")],
                                    "no_public_statement": [{"recipient_id": "FMT-BOARD", "claim_ids": ["C3"],
                                                             "searched": [{"source_id": "D6", "result": "not_found"},
                                                                          {"source_id": "D9", "result": "unavailable"}]}]})
        self.assertEqual(port, "out")
        self.assertNotIn("must_ask_missing", got)
        self.assertIn("คำมอบหมาย 2 ราย ครบ", log)
        self.assertIn("คำขอเก่า 1 รายการในแฟ้ม (เช่นใน history) ไม่ลงคิว", log, "an old round's ask is not queued")
        self.assertIn("ตรวจคำชี้แจงจากเอกสาร · ไม่ใช้ AI · ไม่ติดต่อใคร", log)
        self.assertEqual(got["history"][0]["comment_requests"][0]["request_id"], "R-OLD", "the history is kept")
        pc = self.db.packets.find_one({"run_id": run, "origin.box": "c"})
        self.assertEqual(pc["origin"]["port"], "out", "heard through documents: nothing waits")
        res = json.loads(self.body({it["name"]: it for it in pc["items"]}["แผน-4.5.json"]))["comment_results"]
        self.assertEqual([(r["recipient_id"], r["claim_ids"], r["status"]) for r in res],
                         [("FMT-BOARD", ["C1"], "คำชี้แจงจากเอกสาร"), ("FMT-IFA", ["C1"], "คำชี้แจงจากเอกสาร"),
                          ("FMT-BOARD", ["C3"], "ไม่พบคำชี้แจงที่เปิดเผย")])
        self.assertEqual(self.db.comment_requests.count_documents({"case_id": case}), 0)
        # no must_ask at all, with the box set to need it
        run, port, got, _ = once({k: v for k, v in base.items() if k != "must_ask"})
        self.assertEqual(port, "missing")
        self.assertIn("ไม่พบคำมอบหมาย must_ask", got["must_ask_missing"][0]["why"])

    def test_c2_a_file_without_requests_is_said_in_the_log(self):
        """💬 (15 Nov 2026, Codex's first real run): 4.4 wrote no comment_requests and 💬 เปิดคำขอ passed the file on
        without a word; now its log says so, and nothing goes into the queue"""
        t = "c2"
        f = flow([box("o", requires=[t], executor={"type": "comments-open"}), box("n", requires=[t])],
                 [edge("o", "out", "n", "in")])
        self.workers(1, [t])
        plan = self.upload("แผน-4.4.json", json.dumps({"case_id": "C2-ไม่มีคำขอ", "plan": "ถาม FMT"}, ensure_ascii=False))
        run = self.start(f, [{"box": "o", "port": "in", "items": [plan], "data": None}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"].get("DONE"), 2, st)
        logs = {b["box"]: b for b in self.admin.json("GET", f"/api/runs/{run}/logs")}
        log = self.body(logs["o"]["jobs"][0]["logs"][0])
        self.assertIn("แผน-4.4.json: ไม่มี comment_requests · ส่งต่อโดยไม่ลงคิว", log)
        self.assertEqual(self.db.comment_requests.count_documents({"case_id": "C2-ไม่มีคำขอ"}), 0)

    def test_c1_a_comment_request_is_opened_once_sent_by_a_person_and_a_late_answer_goes_to_the_editor(self):
        """💬 (phase 7 item 82, the two boxes agreed with Codex 15 Nov 2026): the request goes into the queue once,
        stays "รอคนส่ง" until someone records the send with proof, and an answer after the cutoff goes out of
        รวมคำตอบ's late way out to wait at 7.1 (no run started)"""
        import urllib.error

        def call(method, path, body=None, raw=None, ctype="application/json"):
            data = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
            req = urllib.request.Request(self.url + path, data=data, method=method, headers={"Content-Type": ctype})
            try:
                return 200, json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read().decode("utf-8"))
        t = "c1"
        dossier = {"case_id": "FMT-C1", "news_version": "ร่าง 1", "comment_requests": [
            {"request_id": "R1", "claim_id": "CL1", "claim": "บริษัทค้ำประกันสินเชื่อให้บริษัทแม่โดยไม่คิดค่าธรรมเนียม",
             "sentence": "FMT ค้ำประกันโดยไม่คิดค่าธรรมเนียม", "recipient": {"name": "คณะกรรมการ FMT", "role": "บอร์ด"},
             "question": "ทำไมจึงไม่คิดค่าธรรมเนียม", "deadline_at": "2099-01-01T17:00", "if_answered": "เพิ่มคำชี้แจงในย่อหน้า 3"},
            {"request_id": "R2", "recipient": [{"name": "ก"}, {"name": "ข"}], "question": "?"}]}
        f = flow([box("o", requires=[t], executor={"type": "comments-open"}),
                  box("c", requires=[t], outs=("out", "pending", "late"), executor={"type": "comments-collect"}),
                  box("ed", requires=[t])],
                 [edge("o", "out", "c", "in"), edge("c", "late", "ed", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "o", "port": "in", "data": dossier}])
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 2}, st)
        docs = list(self.db.comment_requests.find({"case_id": "FMT-C1"}))
        self.assertEqual([d["request_id"] for d in docs], ["R1"], "one recipient per request: R2 is not opened")
        pk = self.db.packets.find_one({"run_id": run, "origin.box": "c"})
        self.assertEqual(pk["origin"]["port"], "pending", "a story still waiting for an answer")
        got = json.loads(self.body({it["name"]: it for it in pk["items"]}["_data-1.json"]))
        self.assertEqual([(r["request_id"], r["status"]) for r in got["comment_results"]],
                         [("R1", "รอคนส่ง"), ("R2", "ไม่ได้ลงคิว")], "what was not opened is said, not dropped")
        self.assertIn("ผู้รับได้คนเดียว", got["comment_open_problems"][0]["why"])
        cid = docs[0]["_id"]

        code, r = call("POST", f"/api/comments/{cid}/answer", {"kind": "full", "text": "x", "responder": "y"})
        self.assertEqual(code, 400, "no answer before the send is recorded")
        code, r = call("POST", f"/api/comments/{cid}/sent", {"channel": "อีเมล"})
        self.assertEqual(code, 400, "no proof of contact = still รอคนส่ง")
        self.assertIn("หลักฐาน", r["detail"])
        code, r = call("POST", f"/api/comments/{cid}/sent", {"channel": "อีเมล", "proof_note": "Message-ID <a1@fmt>", "to": "ir@fmt"})
        self.assertEqual((code, r["request"]["status"]), (200, "ส่งแล้วรอ"))
        code, up = call("POST", "/api/comments/file?name=reply.pdf", raw=b"%PDF-1.4 reply", ctype="application/pdf")
        self.assertEqual(code, 200, up)
        code, r = call("POST", f"/api/comments/{cid}/answer", {
            "kind": "full", "text": "ค่าธรรมเนียมรวมอยู่ในสัญญาบริการ", "responder": "นาย ก", "role": "เลขานุการบริษัท",
            "attribution": "อ้างชื่อได้", "file": up["file"], "received_at": "2026-11-15T10:00+07:00"})
        self.assertEqual((code, r["request"]["status"]), (200, "ตอบแล้ว"), r)
        late = r["request"]["late"]
        self.assertTrue(late and late.get("packet"), "the answer came after รวมคำตอบ took the request: late")
        lp = self.db.packets.find_one({"_id": late["packet"]})
        self.assertEqual((lp["sink_port"], lp["run_id"]), ("c:late", None), "waits at 7.1's way in, no run")
        items = {it["name"]: it for it in lp["items"]}
        self.assertEqual(sorted(items), ["คำชี้แจง/R1-ans1-v1.pdf", "คำตอบช้า.json"])
        body = json.loads(self.body(items["คำตอบช้า.json"]))
        self.assertEqual((body["case_id"], body["news_version"], body["claim_ids"], body["answer"]["version"]),
                         ("FMT-C1", "ร่าง 1", ["CL1"], 1))
        self.assertEqual(body["sent"]["proof_note"], "Message-ID <a1@fmt>")
        waiting = self.admin.json("GET", "/api/flows/t/stock")
        self.assertGreaterEqual(waiting["boxes"]["ed"]["ready"], 1, waiting["boxes"].get("ed"))

        # the same file again: nothing opened twice; the answer is in the story, so it goes on the main way
        run2 = self.start(f, [{"box": "o", "port": "in", "data": dossier}])
        self.assertEqual(self.wait(run2, timeout=60)["jobs"], {"DONE": 2}, "7.1 waits for ▶: it does not run by itself")
        self.assertEqual(self.db.comment_requests.count_documents({"case_id": "FMT-C1"}), 1)
        pk2 = self.db.packets.find_one({"run_id": run2, "origin.box": "c"})
        self.assertEqual(pk2["origin"]["port"], "out")
        items2 = {it["name"]: it for it in pk2["items"]}
        got2 = json.loads(self.body(items2["_data-1.json"]))
        res = got2["comment_results"][0]
        self.assertEqual((res["status"], res["answers"][0]["file"]["path"]), ("ตอบแล้ว", "คำชี้แจง/R1-ans1-v1.pdf"))
        self.assertIn("คำชี้แจง/R1-ans1-v1.pdf", items2)
        self.assertEqual(self.db.packets.count_documents({"late_answer.request": cid}), 1, "one late piece per answer version")

    def test_p2_python_script_that_fails_is_retried(self):
        t = "p2"
        bad = self.upload("พัง.py", "import sys\nprint('สคริปต์เสีย')\nsys.exit(3)\n")
        f = flow([box("py", requires=[t], executor={"type": "python", "scripts": [bad], "main": "พัง.py"})], [])
        self.workers(1, [t])
        run = self.start(f, [{"box": "py", "port": "in", "data": {"text": "x"}}], max_attempts=2)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 2, "tried again before giving up")
        self.assertIn("รหัส 3", job["error"])
        self.assertIn("สคริปต์เสีย", job["error"], "what the script printed is kept")

    def test_n1_notes_are_read_every_job_and_editable_ones_come_back(self):
        """Phase 7 item 17 (owner 10 Nov 2026: "ถ้าเอา note ใส่ input agent จะอ่านมันเสมอ และถ้ามีการแก้โน๊ต รอบหน้าก็ต้อง
        อ่านใหม่"): a note stuck on a box reaches every job in its latest text; a box allowed to change it sends its
        change back (two jobs at once: both changes kept, merged); a read-only box cannot change it."""
        t, name = "n1", "โน้ต-n1"
        web = self.admin.json("POST", f"/api/flows/{urllib.parse.quote(name)}/notes", {"name": "เว็บข่าว", "text": "- [ ] a.com\n- [ ] b.com\n"})
        rule = self.admin.json("POST", f"/api/flows/{urllib.parse.quote(name)}/notes", {"name": "กฎ", "text": "ห้ามเดา\n"})
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/flows/{urllib.parse.quote(name)}/notes", {"name": "กฎ", "text": ""})
        self.assertEqual(e.exception.status, 409, "one name once")
        # the box reads both notes, writes what it read as its result, and ticks one line of the note it may change
        script = self.upload("note.py", """
            import json, pathlib, os
            p = json.load(open("ports.json", encoding="utf-8"))
            web = pathlib.Path(p["notes"]["เว็บข่าว"]["file"])
            rule = pathlib.Path(p["notes"]["กฎ"]["file"])
            seen = web.read_text(encoding="utf-8") + "|" + rule.read_text(encoding="utf-8")
            tag = os.environ["ANVIL_TRACE"][-4:]
            web.write_text(web.read_text(encoding="utf-8") + f"- [x] {tag}\\n", encoding="utf-8")
            rule.write_text("แก้ไม่ได้\\n", encoding="utf-8")
            out = pathlib.Path(list(p["outputs"].values())[0])
            (out / "seen.txt").write_text(seen, encoding="utf-8")
        """)
        f = {**flow([box("B", requires=[t], executor={"type": "python", "scripts": [script], "main": "note.py"},
                         notes=[{"id": web["id"], "mode": "rw"}, {"id": rule["id"], "mode": "r"}])], []), "name": name}
        self.workers(1, [t], slots=2)
        run = self.start_named(name, f, [{"box": "B", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])
        self.wait(run, timeout=60)
        notes = {n["name"]: n for n in self.admin.json("GET", f"/api/flows/{urllib.parse.quote(name)}/notes")["notes"]}
        ticked = [l for l in notes["เว็บข่าว"]["text"].split("\n") if l.startswith("- [x]")]
        self.assertEqual(len(ticked), 2, "both jobs' lines kept, even when they read the same version")
        self.assertTrue(notes["เว็บข่าว"]["by"].startswith("Agent (B"))
        self.assertEqual(notes["กฎ"]["text"], "ห้ามเดา\n", "a read-only note is not changed by the box")
        seen = [self.body(r["items"][0]) for r in self.admin.json("GET", f"/api/runs/{run}/results")]
        self.assertTrue(all("- [ ] a.com" in s and "ห้ามเดา" in s for s in seen), "every job read the notes")
        # the team changes the note: the next job reads the new text; the old one is kept to go back to
        self.admin.json("PUT", f"/api/flows/{urllib.parse.quote(name)}/notes/{web['id']}", {"text": "- [ ] c.com\n"})
        run2 = self.start_named(name, f, [{"box": "B", "port": "in", "blank": True, "data": {"n": 9}}])
        self.wait(run2, timeout=60)
        seen2 = self.body(self.admin.json("GET", f"/api/runs/{run2}/results")[0]["items"][0]).replace(chr(13) + chr(10), chr(10))
        self.assertTrue(seen2.startswith("- [ ] c.com\n") and "a.com" not in seen2, f"the latest text, always: {seen2!r}")
        hist = self.admin.json("GET", f"/api/flows/{urllib.parse.quote(name)}/notes/{web['id']}/history")["versions"]
        self.assertGreaterEqual(len(hist), 3)
        self.assertEqual(hist[-1]["text"], "- [ ] a.com\n- [ ] b.com\n", "the first version is still there")
        # 🗑 ลบประวัติ: "all" said, never taken from a missing field · the Note and its latest text stay
        clear = f"/api/flows/{urllib.parse.quote(name)}/notes/{web['id']}/history/clear"
        for bad in ({}, {"all": "true"}, {"all": False}):
            with self.assertRaises(ApiError) as e:
                self.admin.json("POST", clear, bad)
            self.assertEqual(e.exception.status, 422)
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/flows/{urllib.parse.quote(name)}/notes/nt_nope/history/clear", {"all": True})
        self.assertEqual(e.exception.status, 404)
        before = {n["id"]: n for n in self.admin.json("GET", f"/api/flows/{urllib.parse.quote(name)}/notes")["notes"]}[web["id"]]
        self.assertEqual(self.admin.json("POST", clear, {"all": True}), {"deleted": len(hist)})
        self.assertEqual(self.admin.json("GET", f"/api/flows/{urllib.parse.quote(name)}/notes/{web['id']}/history")["versions"], [])
        kept = {n["id"]: n for n in self.admin.json("GET", f"/api/flows/{urllib.parse.quote(name)}/notes")["notes"]}[web["id"]]
        self.assertEqual((kept["text"], kept["rev"]), (before["text"], before["rev"]), "the Note's latest text is not touched")
        self.assertEqual(self.admin.json("DELETE", f"/api/flows/{urllib.parse.quote(name)}/notes/{rule['id']}")["deleted"], rule["id"])
        run3 = self.start_named(name, f, [{"box": "B", "port": "in", "blank": True, "data": {"n": 10}}])
        self.assertEqual(self.wait(run3, timeout=60)["jobs"], {"FAILED": 1}, "a deleted note is no longer given (the script expected it)")

    def test_p3_publish_needs_scripts_to_be_uploaded(self):
        f = flow([box("py", executor={"type": "python", "main": "x.py",
                                      "scripts": [{"name": "x.py", "sha256": "b" * 64, "size": 1}]})], [])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/publish", f)
        self.assertEqual(e.exception.code, "BLOB_MISSING")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_p4_agent_gets_the_whole_agents_md_numbered(self):
        t = "p4"
        md = "\n".join(f"บรรทัด {i}" for i in range(1, 31)) + "\nTASK: ตอบ\n"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": md})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "ข่าว"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        for line in (" 1 | บรรทัด 1", "15 | บรรทัด 15", "30 | บรรทัด 30", "31 | TASK: ตอบ", "AGENTS.md จบ (บรรทัด 31 จาก 31)"):
            self.assertIn(line, got)
        self.assertIn("prompt-has-task=True", got)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_p4_a_desk_head_is_told_where_each_way_out_goes(self):
        """Owner 18 Nov 2026 (a desk head picks which reporter gets each story; the team kept the list in a Note):
        each output in the prompt says its next stop, read off the pipes, and its ➡ ส่งเมื่อ…"""
        t = "p4desk"
        head = box("head", outs=("pol", "eco", "end"), requires=[t],
                   executor={"type": "agent", "provider": "codex", "agents_md": "# งาน\nแจกข่าว\n"})
        for p, w in zip(head["outputs"], ("ข่าวสภา เลือกตั้ง", "หุ้น ค่าเงิน", "ไม่ใช่ข่าว")):
            p["when"] = w
        f = flow([head, box("r1", label="นักข่าวการเมือง"), box("r2", label="นักข่าวเศรษฐกิจ")],
                 [edge("head", "pol", "r1", "in"), edge("head", "eco", "r2", "in")])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "head", "port": "in", "data": {"text": "ข่าว"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 2})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertIn("· ไปต่อที่: นักข่าวการเมือง · ส่งเมื่อ: ข่าวสภา เลือกตั้ง", got)
        self.assertIn("· ไปต่อที่: นักข่าวเศรษฐกิจ · ส่งเมื่อ: หุ้น ค่าเงิน", got)
        self.assertIn("· ไม่มีท่อต่อ (เป็นผลลัพธ์ของสาย) · ส่งเมื่อ: ไม่ใช่ข่าว", got)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_p4b_inputs_go_into_the_prompt_last_and_the_run_is_timed(self):
        """Phase 7 item 80 (job_30419940_2c3b8d507ae64b5a84ee, 14 Nov 2026: 282 s, of which the agent's commands took
        16 s; it opened its input four times): the text of the input files is in the prompt (JSON with every value,
        one member a line), at the end, after what is the same for every job; and the log and metrics say where the
        time went."""
        t = "p4b"
        md = "# งาน\nTIMED อ่านของแล้วตอบ\n"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": md})], [])
        self.workers(1, [t], env=self.FAKE)
        data = {"run": {"id": "R1"}, "history": [{"step": "3.3", "rows": [{"case": "GRAND", "q": "ถาม" * 60}]}]}
        run = self.start(f, [{"box": "ag", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        outs, md_at = got.index("ที่ส่งผล (เขียนไฟล์ลงที่นี่)"), got.index("===== AGENTS.md เริ่ม")
        ins, att = got.index("ของที่ได้รับ (อ่านอย่างเดียว)"), got.index("เนื้อไฟล์ที่ได้รับ (แนบครบทั้งไฟล์")
        self.assertLess(outs, md_at)
        self.assertLess(md_at, got.index("ใบยืนยันการอ่าน (ต้องทำทุกงาน"))
        self.assertLess(got.index("ใบยืนยันการอ่าน (ต้องทำทุกงาน"), ins, "this job's lines come after what stays the same")
        self.assertLess(ins, att)
        self.assertIn("_data-1.json (แนบเนื้อไว้ท้ายคำสั่ง)", got)
        self.assertIn('"case":"GRAND"', got, "the JSON, every value, no spaces for looks")
        self.assertIn(f"ไม่ต้องเปิด _คู่มือของงานนี้.md มาอ่านซ้ำ", got)
        job = self.db.jobs.find_one({"run_id": run})
        tm = job["metrics"]["timing"]
        self.assertEqual(tm["tool_calls"], 2)
        self.assertAlmostEqual(tm["tool_seconds"], 1.0, places=1)
        self.assertGreaterEqual(tm["total"], 2)
        self.assertGreaterEqual(tm["first_step"], 0.8)
        log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][0])
        self.assertRegex(log, r"\[ANVIL\] เวลา: รวม [\d.]+ วิ .* คำสั่งที่ Agent รัน 1 วิ \(2 ครั้ง\)")
        self.assertRegex(log, r"\[ANVIL\] เวลาแต่ละขั้น \(วินาทีนับจากเริ่ม\): \+[\d.]+ codex · \+[\d.]+ exec")

    FORM_SCHEMA = json.dumps({
        "type": "object", "additionalProperties": False, "required": ["port", "record", "values"],
        "properties": {"port": {"type": "string"}, "values": {"type": "object"},
                       "record": {"type": "object", "required": ["assessments"],
                                  "properties": {"assessments": {"type": "array", "items": {
                                      "type": "object", "required": ["input_row_id", "verdict", "score"],
                                      "properties": {"input_row_id": {"type": "string"}, "verdict": {"type": "string"},
                                                     "score": {"type": "number", "minimum": 0, "maximum": 10}}}}}}}})

    def form_box(self, t, md, rules=True, **more):
        form = {"schema": self.upload("แบบฟอร์ม.schema.json", self.FORM_SCHEMA)}
        if rules:
            form["rules"] = self.upload("แบบฟอร์ม.rules.py", (HERE / "form_rules_example.py").read_text(encoding="utf-8"))
        return box("fm", outs=("ผ่าน", "กลับแก้", "พัก"), requires=[t],
                   executor={"type": "agent", "provider": "codex", "agents_md": md, "answer": "form", "form": form, **more})

    def form_result(self, run):
        """The one file the box sent, its port, and the values beside it."""
        job = self.db.jobs.find_one({"run_id": run})
        log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][-1])
        pk = self.db.packets.find_one({"run_id": run, "origin.box": "fm"})
        return job, log, pk

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f1_a_form_box_answers_once_and_the_worker_makes_the_file(self):
        """Phase 7 item 80, round 2 (agreed with Codex 14 Nov 2026): the agent answers one JSON envelope with no tools
        (read-only sandbox, shell switched off), the input's text in the prompt, no read receipt; the box's rules
        (`before` / `after`) say what to ask and make the file; the worker writes it into the port the rules chose."""
        t = "f1"
        self.workers(1, [t], env=self.FAKE)
        data = {"rows": [{"id": "B-1"}, {"id": "B-2"}], "history": [{"step": "3.3"}]}
        run = self.start(flow([self.form_box(t, "# งาน\nประเมินทุกแถว\n")], []), [{"box": "fm", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        self.assertEqual(pk["sink_port"].split(":", 1)[1], "ผ่าน")
        item = pk["items"][0]
        self.assertEqual(item["name"], "แฟ้ม-ผล.json")
        doc = json.loads(self.body(item))
        self.assertEqual([h["step"] for h in doc["history"]], ["3.3", "fm"], "the record added to the input's history")
        rec = doc["history"][-1]
        self.assertEqual([a["input_row_id"] for a in rec["assessments"]], ["B-1", "B-2"])
        self.assertTrue(rec["saw_input"], "the input's text was in the prompt")
        self.assertEqual(rec["sandbox"], "read-only")
        self.assertIn("shell_tool", rec["disabled"])
        self.assertEqual((rec["search"], rec["told_search_only"]), (False, False), "no web search without the switch")
        self.assertFalse(rec["has_receipt"], "no read receipt in this mode")
        self.assertEqual((pk.get("data") or {}).get("values"), {"score": 20})
        self.assertIn("[ANVIL] โหมดตอบเป็นแบบฟอร์ม · คู่มือ sha256 ", log)
        self.assertIn("กติกาของกล่อง before พิมพ์ว่า:\nกติกาตัวอย่าง: พบ 2 แถว", log)
        self.assertIn("[ANVIL] โหมดแบบฟอร์ม: ไม่พบการเรียกเครื่องมือใน log", log)
        self.assertIn("[ANVIL] พอร์ต: AI ขอ ผ่าน · ส่งจริง ผ่าน", log)
        self.assertNotIn("read_check", job)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f1f_a_form_box_sends_one_piece_as_a_folder_with_an_input_copied_byte_for_byte(self):
        """Phase 7 item 211 (owner 29 Nov 2026, 1.1 บก.กลุ่มผู้อ่าน v2 of เฝ้า 2: the news, its data, its details and
        the reader sheet go on as ONE piece): a name in _form_result.json may hold folders, "from" copies an input
        file of the job as it is, the values go beside the folder; a name that climbs out or a from outside the
        input is refused."""
        t = "f1f"
        self.workers(1, [t], env=self.FAKE)
        data = {"rows": [{"id": "B-1"}], "as_folder": "ok"}
        run = self.start(flow([self.form_box(t, "# งาน\nประเมินทุกแถว\n")], []), [{"box": "fm", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        pks = list(self.db.packets.find({"run_id": run, "origin.box": "fm"}))
        self.assertEqual(len(pks), 1, "one folder = one piece")
        items = {i["name"]: i for i in pks[0]["items"]}
        self.assertEqual(sorted(items), ["ต้นฉบับ/_data-1.json", "ผล.json"])
        got = self.db.jobs.find_one({"run_id": run})
        sent = self.body(items["ต้นฉบับ/_data-1.json"])
        self.assertEqual(json.loads(sent), data, "the input file itself, not a rewrite")
        self.assertEqual(sent, json.dumps(data, ensure_ascii=False, indent=2).replace("\n", os.linesep),
                         "byte for byte as the worker wrote it (its own line ends kept)")
        self.assertEqual((pks[0].get("data") or {}).get("values"), {"score": 1})
        self.assertEqual((pks[0].get("data") or {}).get("folder"), "ชิ้น")
        self.assertEqual(got["status"], "DONE")
        for how, why in (("climb", "ชื่อไฟล์ใช้ไม่ได้"), ("from_outside", "ต้องเป็นไฟล์รับเข้าของงานนี้")):
            run = self.start(flow([self.form_box(t, "# งาน\nประเมินทุกแถว\n")], []),
                             [{"box": "fm", "port": "in", "data": {"rows": [{"id": "B-1"}], "as_folder": how}}], max_attempts=1)
            st = self.wait(run, timeout=90)
            self.assertEqual(st["jobs"], {"FAILED": 1}, how)
            self.assertIn(why, st["errors"][0]["error"], how)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f1g_the_rules_end_the_job_in_before_and_no_ai_is_called(self):
        """Phase 7 item 267 (owner 5 Dec 2026 "แก้ ANVIL": 4.1ก of เฝ้า 1 caught a news it had passed already and could
        only fail the job into พักงาน, red): `before` writes {"result": …} as `after` would, the job is DONE with no AI
        called and 0 tokens, the files go out the port it names. A result with a prompt beside it, a port the box does
        not have, or a bad file name fail the job at once (the same input gives the same next time)."""
        t = "f1g"
        self.workers(1, [t], env=self.FAKE)
        data = {"rows": [{"id": "B-1"}], "done_before": "ok"}
        run = self.start(flow([self.form_box(t, "# งาน\nประเมินทุกแถว\n")], []), [{"box": "fm", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        self.assertEqual(pk["sink_port"].split(":", 1)[1], "พัก")
        items = {i["name"]: i for i in pk["items"]}
        self.assertEqual(sorted(items), ["ต้นฉบับ.json", "ผล.json"])
        self.assertEqual(json.loads(self.body(items["ต้นฉบับ.json"])), data)
        self.assertEqual(json.loads(self.body(items["ผล.json"])), {"skipped": ["B-1"]})
        self.assertEqual((pk.get("data") or {}).get("values"), {"score": 0})
        self.assertEqual(job["metrics"]["tokens"], 0)
        self.assertIn("[ANVIL] กติกาของกล่องจบงานเองตั้งแต่ before · ไม่ได้เรียก AI (0 token) · ส่งทาง พัก · เหตุ: แถวนี้ตัดสินไปแล้ว", log)
        self.assertNotIn("[ANVIL] โหมดแบบฟอร์ม:", log, "codex never ran")
        for how, why in (("mixed", "มาคู่กับ prompt ไม่ได้"), ("bad_port", "result.port ต้องเป็นหนึ่งใน"),
                         ("climb", "_form_before.json: ชื่อไฟล์ใช้ไม่ได้")):
            run = self.start(flow([self.form_box(t, "# งาน\nประเมินทุกแถว\n")], []),
                             [{"box": "fm", "port": "in", "data": {"rows": [{"id": "B-1"}], "done_before": how}}])
            st = self.wait(run, timeout=90)
            self.assertEqual(st["jobs"], {"FAILED": 1}, how)
            self.assertIn(why, st["errors"][0]["error"], how)
            self.assertEqual(self.db.jobs.find_one({"run_id": run})["attempt"], 1, f"{how}: not tried again")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f1b_a_form_box_with_the_internet_switch_searches_and_nothing_else(self):
        """Phase 7 item 183 (owner 20 Nov 2026, 11.8 of โรงงานนักหาข่าวมือโปร: 2 minutes of search in a 9.6-minute job):
        a form box with 🌐 ออกเน็ต gets Codex's web search (--search before exec) and is told it is the only tool;
        commands stay off and the sandbox read-only; the rules know the worker can (capabilities.form_web_search)."""
        t = "f1b"
        self.workers(1, [t], env=self.FAKE)
        run = self.start(flow([self.form_box(t, "# งาน\nค้นแล้วประเมิน\n", internet=True)], []),
                         [{"box": "fm", "port": "in", "data": {"rows": [{"id": "W-1"}]}}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        rec = json.loads(self.body(pk["items"][0]))["history"][-1]
        self.assertEqual((rec["search"], rec["told_search_only"], rec["sandbox"]), (True, True, "read-only"))
        self.assertIn("shell_tool", rec["disabled"])
        self.assertIn("· ค้นเว็บได้ (สวิตช์ออกเน็ต)", log)
        # item 224 (owner 29 Nov 2026 "อนุญาต เริ่มเลย"): Codex runs with --json; log.txt still reads as its text log
        # (header, "web search:", "tokens used" = input − cached + output) and the rules get the pages it searched or
        # opened, the addresses from the search tool: a page it could not open has none and is only counted
        self.assertEqual(job["metrics"]["tokens"], 1234)
        for line in ("session id: ", "web search: ข่าวทดสอบ", "web search: เปิด https://example.org/เปิด", "warning: a line that is not an event",
                     "codex\n{", "tokens used\n1,234", "[ANVIL] หน้าเว็บจากเครื่องมือค้นเว็บ (_form_web.json ให้กติกาของกล่อง): 2 ที่อยู่ (เปิดอ่านได้ 1 · เปิดไม่ได้ 1)"):
            self.assertIn(line, log)
        self.assertNotIn('{"type"', log, "no raw event in log.txt")
        self.assertEqual([(p["url"], p["seen"]) for p in rec["web"]["pages"]],
                         [("https://example.org/ค้น/%E0%B8%81", "ผลค้นหา"), ("https://example.org/เปิด", "เปิดอ่าน")])
        self.assertEqual((rec["web"]["opened"], rec["web"]["failed_opens"], rec["web"]["searches"]), (1, 1, 2))

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_n2_a_note_for_the_programs_never_reaches_the_ai(self):
        """Phase 7 item 186 (owner 20 Nov 2026, the list of sites the programs cannot open: "ถ้าลิสมันใหญ่มากๆ agent จะ
        เจอปัญหาคอนแทคเต็มแทน และจะทำให้คุณภาพการคิดลดลง"): a note stuck as code / code_rw is a file in ports.json for
        the box's rules, which may change it (it comes back); the AI's prompt has the r note and not it, in the form
        mode and in the agent mode."""
        t, name = "n2", "โน้ต-n2"
        route = f"/api/flows/{urllib.parse.quote(name)}/notes"
        ai = self.admin.json("POST", route, {"name": "ให้ AI", "text": "NOTE_MARK_AI\n"})
        code = self.admin.json("POST", route, {"name": "ให้โปรแกรม", "text": "NOTE_MARK_CODE\n"})
        rules = self.upload("n2.rules.py", """
            import json, pathlib, sys
            stage, root = sys.argv[1], pathlib.Path(sys.argv[2])
            note = json.loads((root / "ports.json").read_text(encoding="utf-8"))["notes"]["ให้โปรแกรม"]
            if stage == "before":
                path = root / note["file"]
                saw = path.read_text(encoding="utf-8")
                path.write_text(saw + "จดโดยกติกา\\n", encoding="utf-8")
                (root / "_n2_saw.txt").write_text(saw, encoding="utf-8")
                (root / "_form_before.json").write_text(json.dumps({"prompt": "ตอบ", "attach": []}), encoding="utf-8")
            else:
                rec = json.loads((root / "_form_answer.json").read_text(encoding="utf-8"))["record"]
                out = {"marks": rec["note_marks"], "rules_saw": (root / "_n2_saw.txt").read_text(encoding="utf-8"),
                       "editable": note["editable"]}
                (root / "_form_result.json").write_text(json.dumps({"port": "ผ่าน", "files": [{"name": "ผล.json", "json": out}]},
                                                                  ensure_ascii=False), encoding="utf-8")
        """)
        notes = [{"id": ai["id"], "mode": "r"}, {"id": code["id"], "mode": "code_rw"}]
        fm = {**self.form_box(t, "# งาน\nตอบ\n"), "notes": notes}
        fm["executor"]["form"]["rules"] = rules
        agent = box("ag", requires=[t], notes=[{"id": ai["id"], "mode": "r"}, {"id": code["id"], "mode": "code"}],
                    executor={"type": "agent", "provider": "codex", "agents_md": "# งาน\nตอบ\n"})
        self.workers(1, [t], env=self.FAKE)
        run = self.start_named(name, {**flow([fm, agent], []), "name": name},
                               [{"box": "fm", "port": "in", "data": {"x": 1}}, {"box": "ag", "port": "in", "data": {"text": "ข่าว"}}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 2})
        _, _, pk = self.form_result(run)
        got = json.loads(self.body(pk["items"][0]))
        self.assertEqual(got["marks"], ["NOTE_MARK_AI"], "the form's AI saw the r note only")
        self.assertEqual((got["rules_saw"], got["editable"]), ("NOTE_MARK_CODE\n", True), "the rules read it and may change it")
        texts = {n["name"]: n["text"] for n in self.admin.json("GET", route)["notes"]}
        self.assertEqual(texts["ให้โปรแกรม"], "NOTE_MARK_CODE\nจดโดยกติกา\n", "what the rules wrote came back")
        said = self.body(self.db.packets.find_one({"run_id": run, "origin.box": "ag"})["items"][0])
        told = [line for line in said.splitlines() if line.startswith("- _note/")]
        self.assertEqual(len(told), 1, f"the agent is told of the r note and not of the code note: {told}")
        self.assertNotIn("โปรแกรม", told[0])

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f2_a_row_left_out_is_tried_again_and_told_which(self):
        t = "f2"
        self.workers(1, [t], env=self.FAKE)
        data = {"rows": [{"id": "A"}, {"id": "B"}]}
        run = self.start(flow([self.form_box(t, "FORM_MISS_ONCE ประเมิน\n")], []), [{"box": "fm", "port": "in", "data": data}],
                         max_attempts=2)
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        self.assertEqual(job["attempt"], 2)
        self.assertIn("แบบฟอร์ม: กติกาของกล่อง after: ตอบไม่ครบ: ขาด B", " ".join(h.get("error", "") for h in job["history"]))
        doc = json.loads(self.body(pk["items"][0]))
        self.assertTrue(doc["history"][-1]["retold"], "the second try was told what was wrong")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f2l_the_ai_cites_ids_and_anvil_puts_the_links(self):
        """Phase 7 item 268 (owner 5 Dec 2026: "ติ๊ก ไม่ให้ ai จด url / anvil จะทำให้"): with 🔗 the AI never sees a link
        of its files (ids [L1] … and a table of sites), cites the web pages by the search tool's own ids, and every id
        is the link again letter for letter before the rules read the answer; a link it types that is not one of them
        goes back with which; compile keeps the tick to the form mode and gives the job a tag only new workers have."""
        from anvil.compile import compile_flow
        t = "f2l"
        self.workers(1, [t], env=self.FAKE)
        data = {"rows": [{"id": "L-1", "url": "https://example.com/ข่าว/1"}]}
        run = self.start(flow([self.form_box(t, "# งาน\nLINKS_TEST ประเมิน\n", internet=True, links="anvil")], []),
                         [{"box": "fm", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        rec = json.loads(self.body(pk["items"][0]))["history"][-1]
        self.assertEqual(rec["assessments"][0]["verdict"],
                         "ดู https://example.org/เปิด https://example.org/ค้น/%E0%B8%81 และ https://example.com/ข่าว/1.",
                         "every id is its link, letter for letter (the full stop stays outside)")
        self.assertEqual((rec["link_rule_told"], rec["link_in_prompt"]), (True, False), "told the rule, shown no link")
        # the table told the site and the file only; the fake copies its line back, so its [L1] became the link too
        self.assertEqual(rec["link_table"], ["https://example.com/ข่าว/1 = example.com · ใน in/in/_data-1.json"])
        self.assertIn("[ANVIL] 🔗 ANVIL ใส่ลิงก์ให้: เปลี่ยนรหัสเป็นลิงก์ 2 ที่ (หน้าเว็บ) · 2 ที่ (ลิงก์ในไฟล์ 1 ลิงก์)", log)
        self.assertEqual(rec["web"]["refs"], {"turn0search0": "https://example.org/ค้น/%E0%B8%81",
                                              "turn1view0": "https://example.org/เปิด"})
        self.assertIn("link-ids", job["requires"])
        # a bent link typed the first time: back with which, the second answer (ids) passes
        run = self.start(flow([self.form_box(t, "# งาน\nLINKS_TEST LINKS_TYPED_ONCE ประเมิน\n", internet=True, links="anvil")], []),
                         [{"box": "fm", "port": "in", "data": data}], max_attempts=2)
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        self.assertEqual(job["attempt"], 2)
        self.assertIn("พิมพ์ลิงก์เอง (กล่องนี้ให้ ANVIL ใส่ลิงก์ ใช้รหัสแทน เช่น [turn0search3] หรือ [L1]): https://example.org/เปด",
                      " ".join(h.get("error", "") for h in job["history"]))
        self.assertTrue(json.loads(self.body(pk["items"][0]))["history"][-1]["assessments"][0]["verdict"].startswith(
            "ดู https://example.org/เปิด"))
        # compile: the form mode only · a value it does not know is refused, never guessed
        plain = box("ag", executor={"type": "agent", "provider": "codex", "agents_md": "# งาน\n", "links": "anvil"})
        odd = {**self.form_box(t, "# งาน\n")}
        odd["executor"] = {**odd["executor"], "links": "yes"}
        for b, want in ((plain, "ใช้ได้เฉพาะกล่อง 🧠 AI คิดอย่างเดียว"), (odd, "ต้องเป็น anvil หรือไม่ตั้ง")):
            r = compile_flow({**flow([b], []), "name": "ลิงก์"})
            self.assertTrue(any(i["code"] == "LINKS" and want in i["message"] for i in r["issues"] if i["level"] == "error"),
                            [i for i in r["issues"] if i["level"] == "error"])

    @unittest.skipUnless(os.name == "nt", "fake claude wrapper is a .cmd file")
    def test_f2m_with_claude_and_the_web_the_files_links_are_ids_and_found_pages_typed(self):
        """Phase 7 item 268, round 2 (owner 5 Dec 2026 "ตรวจโรงงานตั้งแต่เฝ้า1ถึงเฝ้า5 … ให้ติ๊กฟังค์ชั่นนี้ได้เลย"; the
        team's diggers ran on Claude 2 Dec): Claude's web search shows no ids, so a ticked box with 🌐 still runs on
        Claude: the files' links by id as with Codex, the pages it found typed as before, left to the box's rules."""
        t = "f2m"
        (self.tmp / "no-apps").mkdir(exist_ok=True)
        start = self.member_start("เคลาด์f2m", "203.0.113.33", [t], {
            "ANVIL_CLAUDE": str(HERE / "fake_claude.cmd"), "ANVIL_CODEX": "", "ANVIL_TEST_PYTHON": sys.executable,
            "PATH": os.environ.get("SystemRoot", "C:\\Windows") + "\\System32", "LOCALAPPDATA": str(self.tmp / "no-apps")})
        data = {"rows": [{"id": "L-1", "url": "https://example.com/ข่าว/1"}]}
        run = start(flow([self.form_box(t, "# งาน\nLINKS_TEST ประเมิน\n", internet=True, links="anvil")], []),
                    [{"box": "fm", "port": "in", "data": data}], ai={"provider": "claude"})
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1}, (self.db.jobs.find_one({"run_id": run}) or {}).get("error"))
        job, log, pk = self.form_result(run)
        rec = json.loads(self.body(pk["items"][0]))["history"][-1]
        self.assertEqual(rec["assessments"][0]["verdict"], "ดู https://example.com/ข่าว/1 และ https://found.example/หน้า")
        self.assertFalse(rec["link_in_prompt"], "the file's link went as an id")
        self.assertIn("[ANVIL] 🔗 ANVIL ใส่ลิงก์ให้ กับ Claude ที่ออกเน็ต: ลิงก์ในไฟล์ใช้รหัส", log)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f3_a_second_rework_goes_to_hold_and_the_log_says_why(self):
        t = "f3"
        self.workers(1, [t], env=self.FAKE)
        data = {"rows": [{"id": "A"}], "rework_used": True}
        run = self.start(flow([self.form_box(t, "PORT=กลับแก้ ประเมิน\n")], []), [{"box": "fm", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        self.assertEqual(pk["sink_port"].split(":", 1)[1], "พัก")
        self.assertIn("[ANVIL] พอร์ต: AI ขอ กลับแก้ · ส่งจริง พัก · เหตุ: ใช้สิทธิกลับแก้ไปแล้ว", log)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f4_what_cannot_work_stops_without_trying_again(self):
        """An input too big for the budget, or two main files: the same next time, so no retry, and it says why."""
        t = "f4"
        self.workers(1, [t], env=self.FAKE)
        big = {"rows": [{"id": "A"}], "long": "ข" * 3000}
        run = self.start(flow([self.form_box(t, "ประเมิน\n", attach_kb=1)], []), [{"box": "fm", "port": "in", "data": big}],
                         max_attempts=3)
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 1, "not tried again")
        self.assertIn("แฟ้มใหญ่เกินงบของโหมดแบบฟอร์ม", job["error"])
        self.assertIn("งบ 1 KB", job["error"])

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f5_an_answer_off_the_schema_or_port_fails_and_is_tried_again(self):
        t = "f5"
        self.workers(1, [t], env=self.FAKE)
        run = self.start(flow([self.form_box(t, "FORM_NOT_SCHEMA FORM_TOOL ประเมิน\n", rules=False)], []),
                         [{"box": "fm", "port": "in", "data": {"rows": []}}], max_attempts=2)
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 2, "tried again")
        self.assertIn("แบบฟอร์ม: คำตอบไม่ตรง schema 1 จุด: $: มี extra ที่ schema ไม่ได้บอก", job["error"])
        log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][-1])
        self.assertIn("[ANVIL] โหมดแบบฟอร์ม: เรียกเครื่องมือ 1 ครั้ง ค้นเว็บ 0 ครั้ง (เป้าคือ 0)", log)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f6_without_rules_the_record_goes_where_the_agent_said(self):
        t = "f6"
        self.workers(1, [t], env=self.FAKE)
        run = self.start(flow([self.form_box(t, "PORT=กลับแก้ ROW:X\n", rules=False)], []),
                         [{"box": "fm", "port": "in", "data": {"rows": []}}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        self.assertEqual(pk["sink_port"].split(":", 1)[1], "กลับแก้")
        self.assertEqual(pk["items"][0]["name"], "ผล.json")
        self.assertEqual(json.loads(self.body(pk["items"][0]))["assessments"][0]["input_row_id"], "X")

    IMAGE_RULES = """import hashlib, json, sys
from pathlib import Path
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
def write(name, doc):
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
if stage == "before":
    if not (info.get("capabilities") or {}).get("form_input_images"):
        write("_form_before.json", {"error": "เครื่องรับงานรุ่นนี้ยังส่งภาพไม่ได้", "retry": False})
        sys.exit(0)
    main = next(p for p in info["inputs"] if p.endswith(".json"))
    mode = json.loads((job / main).read_text(encoding="utf-8-sig"))["mode"]
    page = lambda p: int(Path(p).stem.split("-")[1])
    pics = sorted((p for p in info["inputs"] if p.endswith(".png")), key=page)
    images = [{"source_id": "D4", "page": page(p), "path": p, "sha256": hashlib.sha256((job / p).read_bytes()).hexdigest(),
               "original_sha256": "a" * 64} for p in pics]
    if mode == "bad_hash":
        images[5]["sha256"] = "0" * 64
    if mode == "missing":
        images[5]["path"] = images[5]["path"].replace("D4-17", "D4-18")
    write("_form_before.json", {"prompt": "ตรวจตัวเลข คำยก และผู้พูดกับภาพหน้า", "attach": [], "images": images})
    sys.exit(0)
answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8"))
write("_form_result.json", {"port": answer["port"], "files": [{"name": "ผล.json", "json": answer["record"]}]})
"""

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f8_a_form_box_sends_the_pictures_of_the_input_pages(self):
        """Phase 7 item 90 (Codex 16 Nov 2026): the rules list pictures of the input's pages (`images` in
        _form_before.json); each is checked to be an input file of the job with that sha256 and goes with the prompt
        (codex --image) in that order, said in the log and in the prompt. One missing or with another sha256: the job
        stops before the AI is called (not tried again), and says which source and page."""
        t = "f8"
        self.workers(1, [t], env=self.FAKE)
        form = {"schema": self.upload("แบบฟอร์ม.schema.json", self.FORM_SCHEMA),
                "rules": self.upload("ภาพ.rules.py", self.IMAGE_RULES)}
        f = flow([box("fm", outs=("ผ่าน", "กลับแก้", "พัก"), requires=[t],
                      executor={"type": "agent", "provider": "codex", "agents_md": "ตรวจ FMT\n", "answer": "form", "form": form})], [])
        pages = (22, 12, 13, 19, 14, 15, 16, 17)  # put in out of order: the rules say the order
        pics = [self.upload_bytes(f"D4-{n}.png", b"\x89PNG\r\n\x1a\nfake-page-" + str(n).encode()) for n in pages]

        def once(mode):
            main = self.upload("แฟ้ม.json", json.dumps({"mode": mode}))
            run = self.start(f, [{"box": "fm", "port": "in", "items": [main, *pics], "data": None}], max_attempts=2)
            st = self.wait(run, timeout=90)
            job = self.db.jobs.find_one({"run_id": run})
            log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][-1])
            return st, job, log, run

        st, job, log, run = once("ok")
        self.assertEqual(st["jobs"], {"DONE": 1}, job.get("error"))
        pk = self.db.packets.find_one({"run_id": run, "origin.box": "fm"})
        rec = json.loads(self.body(pk["items"][0]))
        order = [f"D4-{n}.png" for n in (12, 13, 14, 15, 16, 17, 19, 22)]
        self.assertEqual(rec["images"], order, "all 8 pictures, in the rules' order")
        self.assertEqual([x.split(" (")[0] for x in rec["image_order_in_prompt"]], [f"D4 หน้า {n}" for n in (12, 13, 14, 15, 16, 17, 19, 22)])
        self.assertIn("[ANVIL] ภาพที่แนบกับคำสั่ง 8 ภาพ ตามลำดับ: 1. D4 หน้า 12 sha256 ", log)
        self.assertIn("· 8. D4 หน้า 22 sha256 ", log)
        self.assertIn("(ต้นฉบับ " + "a" * 64 + ")", log)
        not_seen = next((x for x in log.splitlines() if "ไฟล์ที่ไม่ได้แนบ" in x), "")
        self.assertNotIn(".png", not_seen, "a picture sent is not listed as one the AI does not see")
        self.assertIn("session id:", log, "the AI was called")

        for mode, why in (("bad_hash", "sha256 ไม่ตรง"), ("missing", "ไม่มีไฟล์นี้ในแฟ้มรับเข้าของงาน")):
            st, job, log, run = once(mode)
            self.assertEqual(st["jobs"], {"FAILED": 1}, mode)
            self.assertEqual(job["attempt"], 1, f"{mode}: not tried again")
            self.assertIn("ภาพที่กติกาของกล่องขอให้แนบ ใช้ไม่ได้ 1 ภาพ จึงไม่ได้เรียก AI", job["error"])
            self.assertIn("ภาพที่ 6 (D4 หน้า 17 · ", job["error"])
            self.assertIn(why, job["error"])
            self.assertIn("ภาพที่ 6 (D4 หน้า 17 · ", log)
            self.assertNotIn("session id:", log, f"{mode}: the AI was not called")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f10_a_form_box_sends_its_example_files(self):
        """Phase 7 item 125 (owner 18 Nov 2026: "ตัวอย่างงานก็สำคัญนะ เพราะตัวอย่างจะทำให้ ai ทำงานได้ดีขึ้น"): the AI opens
        no file in the form mode, so the worker hands over the box's example files: the text of an .md and of an example
        PDF in the prompt (marked as examples, before the input's text), the pictures with it (codex --image) and named
        in the prompt; a PDF with no text read out of it cannot go and the log says so; the examples count in the
        box's budget (too big: stops, not tried again, says the examples)."""
        t = "f10"
        self.workers(1, [t], env=self.FAKE)
        text = self.upload("คู่มือ.pdf.txt", "ข้อความคู่มือ EXAMPLE_PDF\n")
        examples = [self.upload("ข่าวตัวอย่าง.md", "# ข่าวตัวอย่าง EXAMPLE_MD\n"),
                    self.upload_bytes("ภาพตัวอย่าง.png", b"\x89PNG\r\n\x1a\nfake-example"),
                    {**self.upload_bytes("คู่มือ.pdf", b"%PDF-fake"),
                     "text": {"sha256": text["sha256"], "size": text["size"], "pages": 1, "words": 2}},
                    self.upload_bytes("สแกน.pdf", b"%PDF-scan")]
        data = {"rows": [{"id": "A"}]}
        run = self.start(flow([self.form_box(t, "ประเมิน\n", examples=examples)], []), [{"box": "fm", "port": "in", "data": data}])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1})
        job, log, pk = self.form_result(run)
        rec = json.loads(self.body(pk["items"][0]))["history"][-1]
        self.assertEqual(rec["examples_in_prompt"], ["ตัวอย่าง/ข่าวตัวอย่าง.md", "ตัวอย่าง/คู่มือ.pdf.txt (ข้อความที่อ่านออกจาก คู่มือ.pdf)"])
        self.assertEqual(rec["example_texts"], ["EXAMPLE_MD", "EXAMPLE_PDF"])
        self.assertTrue(rec["examples_before_input"])
        self.assertTrue(rec["saw_input"])
        self.assertEqual(rec["images"], ["ภาพตัวอย่าง.png"])
        self.assertEqual(rec["image_order_in_prompt"], ["ตัวอย่าง/ภาพตัวอย่าง.png (ภาพตัวอย่าง แนบมากับคำสั่งนี้ ไม่ใช่ข้อมูลของงาน)"])
        self.assertIn("[ANVIL] ไฟล์ตัวอย่างที่ส่งไปกับคำสั่ง: ข้อความ 2 ไฟล์", log)
        self.assertIn("· ภาพ 1 ภาพ", log)
        self.assertIn("[ANVIL] ไฟล์ตัวอย่างที่ส่งไม่ได้ (PDF ไม่มีข้อความที่อ่านออก): สแกน.pdf", log)

        big = [self.upload("ตัวอย่างยาว.md", "ข" * 3000)]
        run = self.start(flow([self.form_box(t, "ประเมิน\n", examples=big, attach_kb=2)], []),
                         [{"box": "fm", "port": "in", "data": data}], max_attempts=3)
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 1, "not tried again")
        self.assertIn("และไฟล์ตัวอย่าง 1 ไฟล์ (8.8 KB)", job["error"])
        self.assertIn("งบ 2 KB", job["error"])

    @unittest.skipUnless(os.name == "nt", "fake claude wrapper is a .cmd file")
    def test_f9_a_form_box_runs_with_claude_too(self):
        """Phase 7 item 105 (owner 17 Nov 2026: "อยากให้คอนเซป "AIคิดอย่างเดียว" claudeมันใช้ได้ด้วย"): run with Claude, a
        form box is the same "AI thinks only": no tools (--tools ""), no MCP of the machine, the schema to --json-schema,
        the input's text in the prompt, the pictures of the input's pages in the one message (in the rules' order);
        the answer (structured_output) goes through the same rules and becomes the same file."""
        t = "f9"
        (self.tmp / "no-apps").mkdir(exist_ok=True)
        # a member's run on their own machine: the one kind that may use Claude (phase 7 item 248)
        start = self.member_start("เคลาด์f9", "203.0.113.32", [t], {
            "ANVIL_CLAUDE": str(HERE / "fake_claude.cmd"), "ANVIL_CODEX": "", "ANVIL_TEST_PYTHON": sys.executable,
            "PATH": os.environ.get("SystemRoot", "C:\\Windows") + "\\System32", "LOCALAPPDATA": str(self.tmp / "no-apps")})
        data = {"rows": [{"id": "B-1"}, {"id": "B-2"}], "history": [{"step": "3.3"}]}
        run = start(flow([self.form_box(t, "# งาน\nประเมินทุกแถว\n")], []), [{"box": "fm", "port": "in", "data": data}],
                    ai={"provider": "claude"})
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1}, (self.db.jobs.find_one({"run_id": run}) or {}).get("error"))
        job, log, pk = self.form_result(run)
        self.assertEqual(pk["sink_port"].split(":", 1)[1], "ผ่าน")
        rec = json.loads(self.body(pk["items"][0]))["history"][-1]
        self.assertEqual([a["input_row_id"] for a in rec["assessments"]], ["B-1", "B-2"])
        self.assertTrue(rec["saw_input"], "the input's text was in the prompt")
        self.assertEqual((rec["tools"], rec["strict_mcp"]), ("", True), "no tools, no MCP servers of the machine")
        self.assertEqual(rec["schema_required"], ["port", "record", "values"], "the box's schema went to --json-schema")
        self.assertFalse(rec["has_receipt"])
        self.assertIn("[ANVIL] โหมดแบบฟอร์ม: ไม่พบการเรียกเครื่องมือใน log", log, "handing in the answer is not a step of work")
        self.assertEqual(job["metrics"].get("tokens"), 560)

        # the pictures of the input's pages, in the rules' order, go with the prompt
        form = {"schema": self.upload("แบบฟอร์ม.schema.json", self.FORM_SCHEMA), "rules": self.upload("ภาพ.rules.py", self.IMAGE_RULES)}
        f = flow([box("fm", outs=("ผ่าน", "กลับแก้", "พัก"), requires=[t],
                      executor={"type": "agent", "provider": "codex", "agents_md": "ตรวจ FMT\n", "answer": "form", "form": form})], [])
        pics = [self.upload_bytes(f"D4-{n}.png", b"\x89PNG\r\n\x1a\nfake-page-" + str(n).encode()) for n in (22, 12, 13, 19, 14, 15, 16, 17)]
        run = start(f, [{"box": "fm", "port": "in", "items": [self.upload("แฟ้ม.json", json.dumps({"mode": "ok"})), *pics], "data": None}],
                    ai={"provider": "claude"})
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 1}, (self.db.jobs.find_one({"run_id": run}) or {}).get("error"))
        rec = json.loads(self.body(self.db.packets.find_one({"run_id": run, "origin.box": "fm"})["items"][0]))
        self.assertEqual(rec["pictures"], ["image/png"] * 8)
        self.assertEqual([x.split(" (")[0] for x in rec["image_order_in_prompt"]], [f"D4 หน้า {n}" for n in (12, 13, 14, 15, 16, 17, 19, 22)])

    CHECK_PY = """import json, sys
from pathlib import Path
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_check_job.json").read_text(encoding="utf-8"))
text = "".join((job / f).read_text(encoding="utf-8") for fs in info["outputs"].values() for f in fs)
print("ตัวตรวจ: อ่าน", sum(len(fs) for fs in info["outputs"].values()), "ไฟล์ ครั้งที่", info["attempt"])
if "NO_RETRY" in text:
    res = {"error": "ไฟล์รับเข้าผิดรูป แก้ด้วยการทำใหม่ไม่ได้", "retry": False}
elif "ครั้งก่อนของงานนี้ ผลไม่ผ่านตัวตรวจหลังงาน" in text:
    res = {"note": "ข้อหลักครบ"}
else:
    res = {"error": "rows[0].attributed ขาดยอดลูกหนี้เข้าเกณฑ์ 1,529.02 ล้านบาท", "retry": True}
(job / "_check_result.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
"""

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_f7_an_agent_box_check_after_the_work_sends_it_back_with_the_reason(self):
        """🔎 ตัวตรวจหลังงาน (phase 7 item 85, Codex 16 Nov 2026: 5.4 rewrote a draft and dropped 1,529.02 from
        `attributed`, a fact that had passed): an ordinary Agent box's own code checks what the agent wrote before it
        goes on; not passed = the job is done again and told why; a check that says no retry stops the job. The agent
        is told there is a check and may read it. A form box uses its rules instead."""
        from anvil.compile import compile_flow
        t = "f7"
        chk = self.upload("ตรวจข้อหลัก.py", self.CHECK_PY)
        ag = lambda md: flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": md,
                                                              "check": chk})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(ag("# งาน\nเขียนร่างใหม่\n"), [{"box": "ag", "port": "in", "data": {"text": "ร่าง"}}], max_attempts=2)
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"DONE": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 2)
        self.assertEqual(job.get("check_fails"), 1)
        first = next(h for h in job["history"] if h.get("error"))
        self.assertEqual(first.get("kind"), "AFTER_CHECK")
        self.assertIn("ตัวตรวจหลังงาน: ตรวจข้อหลัก.py after: rows[0].attributed ขาดยอดลูกหนี้เข้าเกณฑ์ 1,529.02", first["error"])
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertIn("🔎 ตัวตรวจหลังงาน: เมื่อคุณจบงาน ANVIL จะรัน เครื่องมือ/ตรวจข้อหลัก.py", got, "the agent is told")
        self.assertIn("ครั้งก่อนของงานนี้ ผลไม่ผ่านตัวตรวจหลังงาน: ตรวจข้อหลัก.py after: rows[0].attributed ขาดยอด", got,
                      "the second try is told why")
        log = "".join(self.body(x) for x in self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"])
        self.assertIn("ตรวจข้อหลัก.py after พิมพ์ว่า:\nตัวตรวจ: อ่าน 1 ไฟล์ ครั้งที่ 2", log)
        self.assertIn("[ANVIL] 🔎 ตัวตรวจหลังงาน (ตรวจข้อหลัก.py) ผ่าน · ข้อหลักครบ", log)

        run = self.start(ag("# งาน\nNO_RETRY\n"), [{"box": "ag", "port": "in", "data": {"text": "ร่าง"}}], max_attempts=3)
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"FAILED": 1})
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 1, "the check said trying again gives the same")
        self.assertIn("แก้ด้วยการทำใหม่ไม่ได้", job["error"])
        self.assertEqual(self.db.packets.count_documents({"run_id": run, "origin.box": "ag"}), 0, "nothing went on")

        def codes(ex):
            out = compile_flow(flow([box("ag", executor={"type": "agent", "provider": "codex", "agents_md": "x", **ex})], []))
            return {i["code"] for i in out["issues"] if i["level"] == "error"}
        self.assertNotIn("CHECK_FILE", codes({"check": chk}))
        self.assertIn("CHECK_FORM", codes({"check": chk, "answer": "form", "form": {}}))
        self.assertIn("CHECK_FILE", codes({"check": {"name": "ตรวจ.txt", "sha256": chk["sha256"]}}))

    def test_p4c_a_box_can_keep_its_inputs_out_of_the_prompt(self):
        f = flow([box("ag", requires=["p4c"], executor={"type": "agent", "provider": "codex", "agents_md": "ตอบ\n", "attach_kb": 0})], [])
        self.workers(1, ["p4c"], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "ข่าวลับ"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertNotIn("เนื้อไฟล์ที่ได้รับ", got)
        self.assertIn("ข้อความ-1.txt", got)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_p5_agent_with_scripts_finds_them_read_only_in_tools(self):
        t = "p5"
        tool = self.upload("ทักทาย.py", "import os\nprint('สวัสดี', os.access(__file__, os.W_OK))\n")
        pkg = self.upload("แพ็กเกจ.py", "import pymongo\nprint('มี pymongo')\n")
        f = flow([box("ap", requires=[t], executor={"type": "agent-python", "provider": "codex",
                                                     "agents_md": "RUN_TOOL แล้วส่งผล", "scripts": [tool, pkg]})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ap", "port": "in", "data": {"text": "x"}}])
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"DONE": 1})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertIn("tool ทักทาย.py exit=0 said=สวัสดี False", got, "script is there, runs, and is read-only")
        self.assertIn("tool แพ็กเกจ.py exit=0 said=มี pymongo", got, "the machine's packages are there too")
        self.assertIn("เครื่องมือ/ทักทาย.py", got, "the prompt lists the scripts")
        if os.name == "nt":
            # Codex's Windows sandbox cannot open a Python in the user's folder: a copy in %TEMP% is used
            self.assertRegex(got, r"tool python=.*_python.*python\.exe")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_p6_editing_agents_md_does_not_change_a_started_run(self):
        t = "p6"
        ag = lambda md: flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": md})], [])
        run1 = self.start(ag("TASK: ฉบับหนึ่ง"), [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        run2 = self.start(ag("TASK: ฉบับสอง"), [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        self.workers(1, [t], env=self.FAKE)  # both runs wait until now: the file was edited in between
        got = {}
        for run in (run1, run2):
            self.wait(run, timeout=60)
            got[run] = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertIn("ฉบับหนึ่ง", got[run1])
        self.assertNotIn("ฉบับสอง", got[run1])
        self.assertIn("ฉบับสอง", got[run2])

    def test_p7_log_of_every_job_is_kept_for_the_results_page(self):
        t = "p7"
        ok = self.upload("ดี.py", "print('บันทึกจากสคริปต์ ไทย')\n")
        bad = self.upload("เสีย.py", "print('ก่อนพัง')\nraise SystemExit(2)\n")
        f = flow([box("ok", requires=[t], executor={"type": "python", "scripts": [ok], "main": "ดี.py"}),
                  box("bad", requires=[t], executor={"type": "python", "scripts": [bad], "main": "เสีย.py"})], [])
        self.workers(1, [t])
        run = self.start(f, [{"box": "ok", "port": "in", "data": {"text": "x"}},
                             {"box": "bad", "port": "in", "data": {"text": "x"}}], max_attempts=2)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 1, "FAILED": 1})
        logs = {b["box"]: b for b in self.admin.json("GET", f"/api/runs/{run}/logs")}
        self.assertEqual(logs["ok"]["total"], 1)
        good = logs["ok"]["jobs"][0]["logs"]
        self.assertEqual([e["ok"] for e in good], [True])
        self.assertIn("บันทึกจากสคริปต์ ไทย", self.body(good[0]), "what the script printed, even when it worked")
        tries = logs["bad"]["jobs"][0]["logs"]
        self.assertEqual([(e["attempt"], e["ok"]) for e in tries], [(2, False), (1, False)], "every try, newest first")
        self.assertIn("ก่อนพัง", self.body(tries[0]))
        self.assertEqual(st["errors"][0]["log"]["sha256"], tries[0]["sha256"], "the error links to its log")

    def test_p8_script_packages_send_the_job_to_a_machine_that_has_them(self):
        t = "p8"
        pkgs = self.tmp / "pkgs-p8"
        (pkgs / "anvil_pkg_p8").mkdir(parents=True, exist_ok=True)
        (pkgs / "anvil_pkg_p8" / "__init__.py").write_text("VALUE = 'จากแพ็กเกจ'\n", encoding="utf-8")
        helper = self.upload("ช่วย.py", "X = 1\n")
        main = self.upload("หลัก.py", """
            import os, pathlib
            import ช่วย
            import anvil_pkg_p8
            (pathlib.Path(os.environ["ANVIL_OUT"]) / "out" / "ผล.txt").write_text(anvil_pkg_p8.VALUE)
        """)
        found = self.admin.json("POST", "/api/scripts/packages", {"scripts": [helper, main]})
        self.assertEqual(found["packages"], ["anvil_pkg_p8"], "not os / pathlib, not the box's own script")
        f = flow([box("py", requires=[t], executor={"type": "python", "scripts": [helper, main], "main": "หลัก.py",
                                                    "packages": found["packages"]})], [])
        self.workers(1, [t], label="ไม่มี")
        run = self.start(f, [{"box": "py", "port": "in", "data": {"text": "x"}}])
        time.sleep(4)
        st = self.admin.json("GET", f"/api/runs/{run}")
        self.assertEqual(st["jobs"], {"READY": 1}, "a machine without the package does not take the job")
        self.assertEqual([(w["box"], w["missing"]) for w in st["waiting_for"]], [("py", ["py:anvil_pkg_p8"])])
        self.workers(1, [t], env={"PYTHONPATH": str(pkgs)}, label="มี")
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 1})
        self.assertEqual(st["waiting_for"], [])
        self.assertEqual(self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0]), "จากแพ็กเกจ")
        names = {w["worker_id"]: w for w in self.admin.json("GET", "/api/workers")["workers"]}
        job = self.db.jobs.find_one({"run_id": run})
        self.assertIn("anvil_pkg_p8", names[job["lease"]["worker"]]["py"], "done by the machine that has it")

    # ---------------------------------------------------------------- phase 3: example files
    def upload_bytes(self, name, data):
        p = self.tmp / "up" / uuid.uuid4().hex[:6] / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return self.admin.put_file(p)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_x1_agent_gets_every_kind_of_example_file_on_every_machine(self):
        t = "x1"
        md = self.upload("ข่าวดี-01.md", "# ข่าวตัวอย่าง\nเนื้อข่าวที่ดี\n")
        txt = self.upload("หัวข้อ.txt", "หัวข้อสั้น กระชับ\n")
        pdf = self.upload_bytes("คู่มือ.pdf", tiny_pdf("ANVIL example page"))
        jpg = self.upload_bytes("ภาพ.jpg", b"\xff\xd8\xff\xe0fake-jpeg")
        png = self.upload_bytes("ปก.png", b"\x89PNG\r\n\x1a\nfake-png")
        text = self.admin.json("POST", "/api/examples/pdf-text", {"sha256": pdf["sha256"]})
        self.assertEqual((text["pages"], text["words"] > 0), (1, True), text)
        self.assertIn("ANVIL example page", self.body(text))
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/examples/pdf-text", {"sha256": jpg["sha256"]})
        self.assertEqual(e.exception.status, 422, "not a PDF")
        examples = [md, txt, {**pdf, "text": text}, jpg, png]
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex",
                                                     "agents_md": "EXAMPLES SLOW ดูแบบจาก ตัวอย่าง/ข่าวดี-01.md",
                                                     "examples": examples})], [])
        self.workers(2, [t], slots=1, env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": f"ข่าว {i}"}} for i in range(4)])
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"DONE": 4})
        machines = {j["lease"]["worker"] for j in self.db.jobs.find({"run_id": run})}
        self.assertEqual(len(machines), 2, "both machines fetched the example files")
        want = sorted([(r["name"], r["sha256"]) for r in (md, txt, pdf, jpg, png)] + [("คู่มือ.pdf.txt", text["sha256"])])
        for r in self.admin.json("GET", f"/api/runs/{run}/results"):
            got = self.body(r["items"][0]).replace("\r\n", "\n")
            found = sorted((m[0], m[1]) for m in re.findall(r"^example (\S+) sha=(\w+) writable=False$", got, re.M))
            self.assertEqual(found, want, "every file, the same bytes on every machine, read-only")
            self.assertIn("images=['ภาพ.jpg', 'ปก.png']", got, "pictures go with the prompt (codex --image)")
            self.assertIn("pdf-text=" + "===== หน้า 1 ===== ANVIL example page", got, "the PDF's text is next to it")
            self.assertIn("ตัวอย่าง/คู่มือ.pdf.txt ให้อ่านไฟล์นั้น", got, "the prompt lists the examples")
            self.assertIn("ห้ามคัดลอกไฟล์ตัวอย่างไปส่งเป็นผลงาน", got)
        self.assertEqual(sorted(self.db.flow_versions.find_one({"_id": self.db.runs.find_one({"_id": run})["version_id"]})["compiled"]["boxes"]["ag"]["files"]),
                         ["AGENTS.md"] + sorted(f"ตัวอย่าง/{n}" for n, _ in want), "the run is tied to these versions")

    def test_x2_publish_needs_example_files_to_be_uploaded(self):
        f = flow([box("ag", executor={"type": "agent", "provider": "codex", "agents_md": "ทำงาน",
                                      "examples": [{"name": "ก.md", "sha256": "c" * 64, "size": 1}]})], [])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/publish", f)
        self.assertEqual(e.exception.code, "BLOB_MISSING")
        good = self.upload_bytes("ข.pdf", tiny_pdf("x"))
        f["nodes"][0]["executor"]["examples"] = [{**good, "text": {"sha256": "d" * 64, "size": 1, "pages": 1, "words": 1}}]
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/publish", f)
        self.assertEqual(e.exception.code, "BLOB_MISSING", "the PDF's text must be there too")

    # ---------------------------------------------------------------- phase 3: golden triangle + Work / QC
    def start_named(self, name, f, inputs, **kw):
        v = self.admin.json("POST", f"/api/flows/{name}/publish", f)
        return self.admin.json("POST", "/api/runs", {"version_id": v["version_id"], "inputs": inputs, **kw})["run_id"]

    def wipe(self, name, node):
        """"🗑 ลบทั้งหมด" as the screen does it (phase 7 item 185): with the stamp of the list it showed."""
        seen = self.admin.json("GET", f"/api/flows/{name}/stock/{node}")["seen"]
        return self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"node": node, "seen": seen})

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_s1_time_tokens_and_qc_scores_land_on_the_right_box(self):
        t = "s1"
        f = flow([box("work", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "TOKENS=5000 เขียนข่าว"}),
                  box("qc", requires=[t], executor={"type": "agent", "provider": "codex", "role": "qc",
                                                     "agents_md": "QC_SCORE ให้คะแนน 0-10"})],
                 [edge("work", "out", "qc", "in")])
        self.workers(1, [t], slots=3, env=self.FAKE)
        name = "สถิติ-s1"
        inputs = [{"box": "work", "port": "in", "data": {"text": f"ข่าว score={s}"}} for s in (90, 55, 70)]
        run = self.start_named(name, f, inputs)
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"DONE": 6}, st)
        work, qc = st["stats"]["work"], st["stats"]["qc"]
        self.assertEqual({k: work["tokens"][k] for k in ("avg", "min", "max", "n", "sum")},
                         {"avg": 5000, "min": 5000, "max": 5000, "n": 3, "sum": 15000})
        self.assertEqual(qc["tokens"]["avg"], 1234)
        self.assertEqual(work["seconds"]["n"], 3)
        self.assertGreater(work["seconds"]["min"], 0)
        self.assertLessEqual(work["seconds"]["min"], work["seconds"]["avg"])
        self.assertLessEqual(work["seconds"]["avg"], work["seconds"]["max"])
        self.assertEqual({k: work["score"][k] for k in ("avg", "min", "max", "n")}, {"avg": 71.67, "min": 55, "max": 90, "n": 3},
                         "QC scores count for the Work box that made the pieces")
        self.assertEqual({k: qc["given"][k] for k in ("avg", "min", "max")}, {"avg": 71.67, "min": 55, "max": 90})
        self.assertNotIn("score", qc, "nothing scored the QC box's own pieces")
        res = self.admin.json("GET", f"/api/runs/{run}/results")
        self.assertEqual(sorted(r["score"] for r in res), [55, 70, 90], "every result piece carries its score")
        self.assertTrue(all(r["metrics"]["tokens"] == 1234 and r["metrics"]["seconds"] > 0 for r in res))
        self.assertEqual(work["checked"], {"n": 3, "failed": 0}, "no piece under 50: nothing thrown out")
        # the fail rate ("⛔ เสีย"): a piece the QC box scores under 50 counts as thrown out for the box that made it
        bad = self.wait(self.start_named("สถิติ-s1-เสีย", f, [{"box": "work", "port": "in", "data": {"text": f"ข่าว score={s}"}}
                                                              for s in (20, 90)]), timeout=60)
        self.assertEqual(bad["stats"]["work"]["checked"], {"n": 2, "failed": 1})
        # a second run: the "สะสมทุกรอบ" view adds both up
        self.wait(self.start_named(name, f, inputs[:1]), timeout=60)
        fs = self.admin.json("GET", f"/api/flows/{name}/stats")
        self.assertEqual((fs["runs"], fs["stats"]["work"]["tokens"]["n"], fs["stats"]["work"]["score"]["n"]), (2, 4, 4))
        # phase 7 item 77: the box's numbers run by run (newest first), and clearing them (one run, all, and back)
        rounds = self.admin.json("GET", f"/api/flows/{name}/stats/work")["runs"]
        self.assertEqual([(r["n"], r["jobs"], r["tokens"], r["tokens_sum"], r["score"]) for r in rounds],
                         [(2, 1, 5000, 5000, 90), (1, 3, 5000, 15000, 71.67)])
        self.assertEqual(sorted(j["score"] for j in rounds[1]["list"]), [55, 70, 90])
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stats/qc")["runs"][1]["given"], 71.67)
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stats/work/clear", {"run_id": run})["cleared"], 3)
        fs = self.admin.json("GET", f"/api/flows/{name}/stats")["stats"]
        self.assertEqual((fs["work"]["tokens"]["n"], fs["work"]["score"]["n"]), (1, 1), "the first run no longer counts")
        self.assertEqual(fs["qc"]["given"]["n"], 4, "the QC box keeps its own numbers")
        self.assertNotIn("work", self.admin.json("GET", f"/api/runs/{run}")["stats"], "nor in that run's own view")
        self.assertEqual(len(self.admin.json("GET", f"/api/runs/{run}/results")), 3, "the pieces stay")
        self.admin.json("POST", f"/api/flows/{name}/stats/work/clear", {"all": True})
        after = self.admin.json("GET", f"/api/flows/{name}/stats/work")
        self.assertEqual((after["runs"], after["cleared"]), ([], 4))
        self.assertNotIn("work", self.admin.json("GET", f"/api/flows/{name}/stats")["stats"])
        # owner 29 Nov 2026: after ล้าง the next run is รอบที่ 1 again, not the factory's 3rd run
        self.wait(self.start_named(name, f, inputs[:1]), timeout=60)
        self.assertEqual([r["n"] for r in self.admin.json("GET", f"/api/flows/{name}/stats/work")["runs"]], [1])
        self.admin.json("POST", f"/api/flows/{name}/stats/work/clear", {"all": True})
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stats/work/restore")["restored"], 5)
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stats")["stats"]["work"]["score"]["n"], 5)
        self.assertEqual([r["n"] for r in self.admin.json("GET", f"/api/flows/{name}/stats/work")["runs"]], [3, 2, 1],
                         "brought back: counted again among the runs shown")
        # owner 4 Dec 2026, 🗑 ลบถาวร: what was cleared leaves the database; it cannot come back, the pieces stay
        self.admin.json("POST", f"/api/flows/{name}/stats/work/clear", {"run_id": run})
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stats/work/purge", {"all": True}),
                         {"deleted": 3, "left": 0})
        self.assertEqual(self.db.jobs.count_documents({"run_id": run, "box": "work"}), 0, "gone from the database")
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stats/work")["cleared"], 0)
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stats/work/restore")["restored"], 0)
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stats")["stats"]["work"]["score"]["n"], 2,
                         "a restore after the purge does not bring back the scores of the deleted jobs")
        self.assertEqual(len(self.admin.json("GET", f"/api/runs/{run}/results")), 3, "the pieces stay")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_s2_qc_without_a_number_fails_retries_and_warns(self):
        t = "s2"
        no_score = self.upload("ตรวจ.py", """
            import os, pathlib
            (pathlib.Path(os.environ["ANVIL_OUT"]) / "out" / "ผล.txt").write_text("ผ่าน")
        """)
        f = flow([box("text", requires=[t], executor={"type": "agent", "provider": "codex", "role": "qc", "agents_md": "QC_TEXT"}),
                  box("none", requires=[t], executor={"type": "python", "role": "qc", "scripts": [no_score], "main": "ตรวจ.py"})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "text", "port": "in", "data": {"text": "x"}},
                             {"box": "none", "port": "in", "data": {"text": "x"}}], max_attempts=2)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"FAILED": 2})
        self.assertEqual((st["boxes"]["text"]["QC_FAILS"], st["boxes"]["none"]["QC_FAILS"]), (2, 2))
        errs = {e["box"]: e["error"] for e in st["errors"]}
        self.assertIn("ไม่ใช่ตัวเลข", errs["text"])
        self.assertIn("ไม่มี score", errs["none"])
        self.assertEqual(st["results"], 0, "a QC box without a score sends nothing on")
        self.assertEqual(st["stats"]["text"]["wasted"], {"tries": 2, "seconds": st["stats"]["text"]["wasted"]["seconds"],
                                                         "tokens": 2468}, "failed tries still cost tokens")
        self.assertEqual(st["stats"]["none"]["wasted"]["tokens"], 0, "scripts use no tokens")

    def test_s3_python_box_has_time_and_no_tokens(self):
        t = "s3"
        script = self.upload("ช้า.py", "import time\ntime.sleep(0.5)\n")
        f = flow([box("py", requires=[t], executor={"type": "python", "scripts": [script], "main": "ช้า.py"})], [])
        self.workers(1, [t])
        st = self.wait(self.start(f, [{"box": "py", "port": "in", "data": {"text": "x"}}]), timeout=60)
        s = st["stats"]["py"]
        self.assertEqual((s["tokens"]["avg"], s["tokens"]["n"]), (0, 1))
        self.assertGreaterEqual(s["seconds"]["min"], 0.5)

    # ---------------------------------------------------------------- phase 3: internet switch, pictures, worker key
    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_n1_internet_switch_is_per_box_and_sources_reach_the_results(self):
        t = "n1"
        f = flow([box("net", requires=[t], executor={"type": "agent", "provider": "codex", "internet": True,
                                                    "agents_md": "NET SOURCES หาข่าว"}),
                  box("lazy", requires=[t], executor={"type": "agent", "provider": "codex", "internet": True, "agents_md": "NET"}),
                  box("off", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "NET SOURCES"})], [])
        self.workers(1, [t], slots=3, env=self.FAKE)
        run = self.start(f, [{"box": b, "port": "in", "data": {"text": "x"}} for b in ("net", "lazy", "off")])
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 3})
        res = {r["port"].split(":")[0]: r for r in self.admin.json("GET", f"/api/runs/{run}/results")}
        got = {b: self.body(r["items"][0]) for b, r in res.items()}
        self.assertIn("search=True network=True", got["net"], "web search and sandbox network for this box")
        self.assertIn("search=False network=False", got["off"], "off by default")
        self.assertIn("_แหล่งที่มา.md", got["net"], "the prompt asks for the sources file")
        self.assertNotIn("กล่องนี้ออกเน็ตได้", got["off"])
        self.assertIn("ใช้ตัวเลขยอดขาย", self.body(res["net"]["sources"]))
        self.assertEqual((res["lazy"]["internet"], res["lazy"]["sources"]), (True, None), "no sources file: shown as missing")
        self.assertNotIn("internet", res["off"], "a box without the switch has no sources to show")
        logs = {b["box"]: b for b in self.admin.json("GET", f"/api/runs/{run}/logs")}
        self.assertEqual(logs["net"]["jobs"][0]["sources"]["sha256"], res["net"]["sources"]["sha256"])

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_n2_pictures_flow_on_and_the_image_folder_of_the_job_is_cleaned(self):
        t = "n2"
        home = self.tmp / "codex-home-n2"
        other = home / "generated_images" / "someone-else"
        other.mkdir(parents=True)
        (other / "keep.png").write_bytes(b"x")
        f = flow([box("pic", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "MAKE_IMAGE วาดรูป"})], [])
        self.workers(1, [t], env={**self.FAKE, "CODEX_HOME": str(home)})
        run = self.start(f, [{"box": "pic", "port": "in", "data": {"text": "x"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        names = sorted(i["name"] for r in self.admin.json("GET", f"/api/runs/{run}/results") for i in r["items"])
        self.assertEqual(names, ["answer.md", "รูป.png"], "the picture copied to out/ flows on")
        left = sorted(p.name for p in (home / "generated_images").iterdir())
        self.assertEqual(left, ["someone-else"], "this job's picture folder is gone, other folders stay")
        self.assertIn("บันทึกหรือคัดลอกรูปลงโฟลเดอร์ของพอร์ตส่งใน out/", self.body(
            next(r for r in self.admin.json("GET", f"/api/runs/{run}/results") if r["items"][0]["name"] == "answer.md")["items"][0]))

    @unittest.skipUnless(os.name == "nt", "DPAPI is Windows only")
    def test_n3_worker_key_is_not_kept_as_plain_text(self):
        t = "n3"
        self.workers(1, [t])
        f = flow([box("a", requires=[t])], [])
        self.wait(self.start(f, [{"box": "a", "port": "in", "data": {"text": "x"}}]), timeout=30)
        doc = json.loads((self.tmp / f"{self._testMethodName[:20]}-0.json").read_text(encoding="utf-8"))
        self.assertIn("key_dpapi", doc)
        self.assertNotIn("key", doc, "an agent that can read the file still cannot use the key")

    # ---------------------------------------------------------------- phase 3 section 10: Agent library
    def test_a1_agent_library_gun_and_bullet(self):
        t = "a1"
        v1 = self.upload("งาน.py", 'import os, pathlib\n(pathlib.Path(os.environ["ANVIL_OUT"]) / "out" / "ผล.txt").write_text("ฉบับหนึ่ง")\n')
        v2 = self.upload("งาน.py", 'import os, pathlib\n(pathlib.Path(os.environ["ANVIL_OUT"]) / "out" / "ผล.txt").write_text("ฉบับสอง")\n')
        # 📚 the library of the factory the flow is published as ("t": each factory has its own, phase 7 item 203)
        self.admin.json("PUT", "/api/flows/t", flow([], []))
        a = self.admin.json("POST", "/api/flows/t/agents", {"name": "นักเขียน", "category": "คลังทดสอบ", "total": 2,
                                                             "def": {"type": "python", "scripts": [v1], "main": "งาน.py"}})
        self.assertTrue(a["id"].startswith("ag_"))
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/agents", {"name": "ผิด", "def": {"type": "none"}})
        self.assertEqual(e.exception.status, 422, "only agent / python / agent-python go in the library")
        # a box holding an old copy: publishing takes the Agent as the library has it now
        self.admin.json("PUT", f"/api/flows/t/agents/{a['id']}", {"def": {"type": "python", "scripts": [v2], "main": "งาน.py"}, "base": a["rev"]})
        node = box("ใช้", requires=[t], executor={"type": "python", "scripts": [v1], "main": "งาน.py",
                                                  "agent": {"id": a["id"], "name": "นักเขียน"}})
        f = flow([node], [])
        self.workers(1, [t])
        st = self.wait(self.start(f, [{"box": "ใช้", "port": "in", "data": {"text": "x"}}]), timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 1})
        res = self.admin.json("GET", f"/api/runs/{st['run_id']}/results")
        self.assertEqual(self.body(res[0]["items"][0]), "ฉบับสอง", "every unit of an Agent is the same Agent")
        # the boxes holding it come from the saved flow; an Agent in a box is not deleted (skipped, and said where)
        self.admin.json("PUT", "/api/flows/t", f)
        lib = self.admin.json("GET", "/api/flows/t/agents")
        self.assertEqual(lib["boxes"][a["id"]], [{"id": "ใช้", "label": "ใช้"}])
        r = self.admin.json("POST", "/api/flows/t/agents/delete", {"ids": [a["id"]]})
        self.assertEqual((r["deleted"], r["skipped"][0]["boxes"]), ([], ["ใช้"]))
        c = self.admin.json("POST", f"/api/flows/t/agents/{a['id']}/copy")
        self.assertEqual((c["name"], c["total"], c["def"]["scripts"][0]["sha256"]), ("นักเขียน (สำเนา)", 1, v2["sha256"]))
        self.assertEqual(self.admin.json("POST", "/api/flows/t/agents/delete", {"ids": [c["id"]]})["deleted"], [c["id"]])
        # moving an old box in keeps the id it already has
        moved = self.admin.json("POST", "/api/flows/t/agents", {"id": "ag_oldbox123", "name": "กล่องเก่า", "def": {"type": "agent", "agents_md": "x"}})
        self.assertEqual(moved["id"], "ag_oldbox123")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/agents", {"id": "ag_oldbox123", "name": "ซ้ำ", "def": {"type": "agent", "agents_md": "x"}})
        self.assertEqual(e.exception.status, 409)

    # ---------------------------------------------------------------- phase 4: control panel
    def put_json(self, name, doc):
        return self.upload_bytes(name, json.dumps(doc, ensure_ascii=False).encode("utf-8"))

    PANEL_MD = "# หน้าที่\nหาข่าวจาก CNN\nTASK: ตอบ\n\n# ข้อห้าม\nห้ามเดา\n"
    PANEL = {"schema": "anvil-panel/1", "controls": [
        {"id": "src", "type": "switch", "name": "แหล่งข่าว", "default": False, "off": {"text": "หาข่าวจาก CNN"},
         "on": {"text": "หาข่าวจาก Bloomberg"}, "place": {"replace": "หาข่าวจาก CNN"}},
        {"id": "n", "type": "number", "name": "จำนวนข่าว", "min": 1, "max": 50, "default": 5, "text": "หาข่าว {ค่า} ข่าว"},
        {"id": "crypto", "type": "chance", "name": "ข่าวคริปโต", "default": 100, "hit": {"text": "หาข่าวคริปโตด้วย"},
         "miss": {"text": ""}, "place": {"under": "หน้าที่"}}]}

    def test_k1m_the_main_group_is_on_every_agent(self):
        """phase 7 10B: one set of Main controls on every Agent; each box keeps its own values."""
        from anvil import panelstore
        main = self.put_json("main.json", {"schema": "anvil-panel/1", "controls": [
            {"id": "m_lang", "type": "select", "name": "ภาษา", "default": "ไทย", "options": [
                {"label": "ไทย", "text": "ตอบเป็นภาษาไทย"}, {"label": "อังกฤษ", "text": "ตอบเป็นภาษาอังกฤษ"}]}]})
        try:
            self.assertEqual(self.admin.json("GET", "/api/panel-main")["count"], 0, "no Main group to start with")
            with self.assertRaises(ApiError, msg="a file that is not a panel"):
                self.admin.json("PUT", "/api/panel-main", {"controls": self.put_json("x.json", {"hello": 1})})
            self.assertEqual(self.admin.json("PUT", "/api/panel-main", {"controls": main})["count"], 1)
            controls = self.put_json("แผง.json", self.PANEL)
            vals = self.put_json("ค่า.json", {"schema": "anvil-panel-values/1", "values": {"m_lang": "อังกฤษ"}})
            b = self.admin.json("POST", "/api/panels/build", {"agents_md": self.PANEL_MD, "controls": controls, "values": vals,
                                                              "with_text": True})
            self.assertEqual(b["count"], 4, "3 of the box + 1 of Main")
            self.assertIn("ตอบเป็นภาษาอังกฤษ", b["text"], "this box set Main's control to English")
            self.assertIn("หาข่าว 5 ข่าว", b["text"], "the box's own controls still build")
            # at publish: a box without its own panel still gets Main (at its starting value)
            f = {"nodes": [
                {"id": "a", "kind": "box", "label": "a", "executor": {"type": "agent", "agents_md": "# หน้าที่\nช่วย\n"}},
                {"id": "b", "kind": "box", "label": "b", "executor": {"type": "agent", "agents_md": self.PANEL_MD,
                                                                     "panel": {"controls": controls, "values": vals}}},
                {"id": "p", "kind": "box", "label": "p", "executor": {"type": "python", "scripts": []}}]}
            compiled = {"boxes": {n["id"]: {"executor": dict(n["executor"]), "files": {}} for n in f["nodes"]}, "issues": []}
            from anvil import blobs
            panelstore.attach_built(self.db.central, f, compiled, blobs.put)
            text = lambda k: json.loads(panelstore.read_blob(self.db.central, compiled["boxes"][k]["executor"]["built"]["sha256"]))["text"]  # noqa: E731
            self.assertIn("ตอบเป็นภาษาไทย", text("a"))
            self.assertIn("ตอบเป็นภาษาอังกฤษ", text("b"))
            self.assertNotIn("built", compiled["boxes"]["p"]["executor"], "a Python box has no AGENTS.md")
        finally:
            self.db.settings.delete_one({"_id": panelstore.MAIN_SETTING})

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k1_agent_gets_the_agents_md_built_from_the_panel(self):
        t = "k1"
        controls = self.put_json("แผง.json", self.PANEL)
        vals = self.put_json("ค่า.json", {"schema": "anvil-panel-values/1", "values": {"src": True, "n": 12}})
        ex = {"type": "agent", "provider": "codex", "agents_md": self.PANEL_MD,
              "panel": {"controls": controls, "values": vals, "count": 3}}
        preview = self.admin.json("POST", "/api/panels/build", {"agents_md": self.PANEL_MD, "controls": controls, "values": vals,
                                                                "with_text": True})
        self.assertIn("หาข่าวจาก Bloomberg", preview["text"])
        self.assertEqual(preview["random"], [{"control": "crypto", "name": "ข่าวคริปโต", "type": "chance"}])
        self.assertEqual((preview["paused"], preview["clashes"], preview["clash_problems"]), ([], [], {}),
                         "item 204: what is paused and what clashes come with every build")
        unsaved = self.admin.json("POST", "/api/panels/build", {"agents_md": self.PANEL_MD, "controls": controls,
                                                                "values_doc": {"values": {"n": 3}}, "with_text": True})
        self.assertIn("หาข่าว 3 ข่าว", unsaved["text"], "a preview of values not saved yet")
        light = self.admin.json("POST", "/api/panels/build", {"agents_md": self.PANEL_MD, "controls": controls,
                                                              "values_doc": {"values": {"n": 70}}, "with_text": False})
        self.assertNotIn("text", light, "the panel without its preview pane gets no text")
        self.assertNotIn("marks", light)
        self.assertEqual(list(light["problems"].values()), ["ค่าที่ตั้งไว้ใช้ไม่ได้ ใช้ค่าเริ่มต้นแทน"], "70 is out of 1–50")
        fake = self.admin.json("POST", "/api/panels/fake", {"count": 300})
        built = self.admin.json("POST", "/api/panels/build", {"agents_md": fake["agents_md"], "controls": fake["controls"],
                                                              "values": fake["values"], "with_text": False})
        self.assertEqual((built["count"], built["problems"]), (300, {}), "a fake panel fits its own AGENTS.md")
        f = flow([box("ag", requires=[t], executor=ex)], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        for line in ("2 | หาข่าวจาก Bloomberg", "| - หาข่าวคริปโตด้วย", "| - หาข่าว 12 ข่าว", "| # ค่าที่ตั้งจากแผงควบคุม"):
            self.assertIn(line, got)
        self.assertNotIn("CNN", got.split("---prompt---")[1], "the agent only gets the built version")
        self.assertNotIn("⟦สุ่ม", got, "random slots are filled by the worker")
        self.assertTrue(self.db.jobs.find_one({"run_id": run})["read_check"]["ok"], "the read receipt checks the built text")
        version = self.db.flow_versions.find_one({"_id": self.db.runs.find_one({"_id": run})["version_id"]})
        spec = version["compiled"]["boxes"]["ag"]
        self.assertIn("AGENTS.md (ใช้จริง)", spec["files"])
        self.assertEqual(spec["panel"]["count"], 3)
        # the original is kept as it was: once, in the files, by sha256 (phase 7 item 143)
        ref = version["flow"]["nodes"][0]["executor"]["agents_md_ref"]
        self.assertEqual(self.body(ref), self.PANEL_MD)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k3_rolls_are_kept_summed_up_and_checked_by_the_receipt(self):
        t = "k3"
        md = "# หน้าที่\n" + "\n".join(f"ข้อเดิม {i}" for i in range(1, 40)) + "\nTASK: ตอบ\n"
        doc = {"schema": "anvil-panel/1", "controls": [
            {"id": "coin", "type": "chance", "name": "หัวก้อย", "default": 50, "hit": {"text": "ทำแบบหัว"}, "miss": {"text": "ทำแบบก้อย"}},
            {"id": "tone", "type": "weighted", "name": "โทน", "options": [{"label": "จริงจัง", "text": "เขียนจริงจัง", "weight": 3},
                                                                          {"label": "ขำ", "text": "เขียนขำ", "weight": 1}]}]}
        controls = self.put_json("แผง.json", doc)
        vals = self.put_json("ค่า.json", {"schema": "anvil-panel-values/1", "values": {}})
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": md,
                                                     "panel": {"controls": controls, "values": vals, "count": 2}})], [])
        self.workers(1, [t], slots=4, env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": f"x{i}"}} for i in range(24)])
        self.assertEqual(self.wait(run, timeout=180)["jobs"], {"DONE": 24})
        summary = self.admin.json("GET", f"/api/runs/{run}/rolls")
        self.assertEqual(len(summary), 1)
        coin, tone = summary[0]["controls"]
        self.assertEqual((summary[0]["jobs"], sum(coin["counts"].values()), sum(tone["counts"].values())), (24, 24, 24))
        self.assertEqual(coin["set"], {"ติด": 50, "ไม่ติด": 50})
        self.assertEqual(tone["set"], {"จริงจัง": 75.0, "ขำ": 25.0})
        self.assertTrue(set(coin["counts"]) <= {"ติด", "ไม่ติด"})
        for r in self.admin.json("GET", f"/api/runs/{run}/results"):
            got = self.body(r["items"][0])
            prompt = got.split("---prompt---")[1]
            numbered = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\s*(\d+) \| (.*)$", prompt, re.M)}
            asked = [int(n) for n in re.findall(r'"(\d+)": "<ข้อความของบรรทัด', prompt)]
            self.assertTrue(any(not numbered[n].startswith(("ข้อเดิม", "#", "TASK")) for n in asked),
                            f"one checked line comes from the panel: {[numbered[n] for n in asked]}")
            self.assertEqual(sum(("ทำแบบหัว" in prompt, "ทำแบบก้อย" in prompt)), 1, "the agent sees only what was rolled")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k4_agent_python_scripts_read_the_panel_settings(self):
        t = "k4"
        tool = self.upload("อ่านค่า.py", "import json\nd = json.load(open('ค่าตั้ง.json', encoding='utf-8'))\nprint(d['ค่า']['n'], d['สุ่ม']['crypto'])\n")
        controls = self.put_json("แผง.json", self.PANEL)
        vals = self.put_json("ค่า.json", {"schema": "anvil-panel-values/1", "values": {"n": 7}})
        f = flow([box("ap", requires=[t], executor={"type": "agent-python", "provider": "codex", "scripts": [tool],
                                                     "agents_md": self.PANEL_MD + "RUN_TOOL\n",
                                                     "panel": {"controls": controls, "values": vals, "count": 3}})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ap", "port": "in", "data": {"text": "x"}}])
        self.assertEqual(self.wait(run, timeout=120)["jobs"], {"DONE": 1})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertIn("tool อ่านค่า.py exit=0 said=7 ติด", got, "ค่าตั้ง.json has the values and this job's rolls")
        self.assertIn("ค่าตั้ง.json", got, "the prompt tells the agent about it")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k5_ai_analysis_in_parts_checked_and_retried(self):
        t = "k5"
        sec = lambda h, n: f"# {h}\n" + "\n".join(f"{h} ข้อ {i} " + "ก" * 300 for i in range(n)) + "\n"  # noqa: E731
        md = sec("หน้าที่", 12) + sec("ขั้นตอน", 12) + sec("ข้อห้าม", 12) + "BAD_PANEL_ONCE\n"
        from anvil.panel import split_parts
        self.assertGreaterEqual(len(split_parts(md)), 2, "a long AGENTS.md is analysed in several parts")
        self.workers(2, [t], slots=2, env=self.FAKE)
        r = self.admin.json("POST", "/api/panels/analyze", {"box": {"label": "นักข่าว", "requires": [t],
                            "executor": {"type": "agent", "provider": "codex", "agents_md": md, "effort": "low"}},
                            "level": "มาก", "model": "gpt-test-astra", "effort": "xhigh"})
        # the model and effort picked in the dialog win over the box's own
        ver = lambda rid: self.db.flow_versions.find_one({"_id": self.db.runs.find_one({"_id": rid})["version_id"]})  # noqa: E731
        ex = ver(r["run_id"])["compiled"]["boxes"]["วิเคราะห์"]["executor"]
        self.assertEqual((ex.get("model"), ex.get("effort")), ("gpt-test-astra", "xhigh"))
        # what the worker gets is the run's pick (queue.picked): before item 182 these runs had none and went to Luna /
        # the machine's own default
        pick = {"provider": "codex", "model": "gpt-test-astra", "effort": "xhigh"}
        self.assertEqual(self.db.runs.find_one({"_id": r["run_id"]})["ai"], pick)
        self.wait(r["run_id"], timeout=120)
        # parts done → the whole-panel review step runs as one more job; the result waits for it
        deadline = time.time() + 120
        res = self.admin.json("GET", f"/api/panels/analyze/{r['run_id']}")
        self.assertIn(res["state"], ("reviewing", "finished"))
        while res["state"] == "reviewing" and time.time() < deadline:
            time.sleep(0.5)
            res = self.admin.json("GET", f"/api/panels/analyze/{r['run_id']}")
        self.assertEqual(res["state"], "finished")
        self.assertEqual(len(res["parts"]), len(r["parts"]))
        self.assertTrue(all(p["status"] == "DONE" and p["wrong"] == 1 and p["controls"] > 0 for p in res["parts"]),
                        f"every part's first list was refused (text not in the original) and done again: {res['parts']}")
        rv = res["review"]
        self.assertEqual((rv["state"], rv["before"], rv["kept"], len(rv["removed"])), ("done", 36, 24, 12),
                         "the review removed the 12 ข้อห้าม controls")
        rjob = self.db.jobs.find_one({"run_id": rv["run_id"]})
        self.assertEqual(rjob.get("panel_fails"), 1, "the review's first answer (a name starting with ห้าม) was refused")
        controls = res["panel"]["controls"]
        self.assertEqual(len(controls), 24, "one switch per line, all parts together, minus the removed ones")
        self.assertEqual(len({c["id"] for c in controls}), 24)
        self.assertTrue(all(c["group"].startswith("หมวด ") and "เปิด =" in c["help"] for c in controls), "renamed by the review")
        self.assertEqual(controls[0]["on"]["example"], "งานแบบเข้ม", "the review never touches texts or examples")
        self.assertEqual(self.admin.json("GET", f"/api/panels/analyze/{r['run_id']}")["review"]["run_id"], rv["run_id"],
                         "the review step is started once")
        rex = ver(rv["run_id"])["compiled"]["boxes"]["ตรวจทาน"]["executor"]
        self.assertEqual((rex.get("model"), rex.get("effort")), ("gpt-test-astra", "xhigh"), "the review uses the same pick")
        self.assertEqual(self.db.runs.find_one({"_id": rv["run_id"]})["ai"], pick, "and its run says so to the worker")
        # cancelled after every part was done (owner 9 Nov 2026: the window closed as the review began):
        # the paid work still gives its result
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")
        again = self.admin.json("GET", f"/api/panels/analyze/{r['run_id']}")
        self.assertEqual((again["state"], len(again["panel"]["controls"]), again["review"]["run_id"]),
                         ("finished", 24, rv["run_id"]))
        # what the analysis made really builds into the AGENTS.md
        cref = self.put_json("แผง.json", res["panel"])
        b = self.admin.json("POST", "/api/panels/build", {"agents_md": md, "controls": cref,
                                                          "values_doc": {"values": {controls[0]["id"]: True}}, "with_text": True})
        self.assertEqual(b["problems"], {})
        self.assertIn("(เข้มขึ้น)", b["text"])
        with self.assertRaises(ApiError):
            self.admin.json("POST", "/api/panels/analyze", {"box": {"executor": {"type": "python"}}, "level": "กลาง"})
        for bad in ({"effort": 'high" x="1'}, {"model": "gpt 6; rm"}):
            with self.assertRaises(ApiError, msg=f"refused: {bad}"):
                self.admin.json("POST", "/api/panels/analyze", {"box": {"label": "x", "executor": {
                    "type": "agent", "provider": "codex", "agents_md": md}}, "level": "กลาง", **bad})

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k5b_a_member_analyses_a_panel_on_their_own_machine(self):
        """Owner 10 Nov 2026: "ปุ่ม 'ให้ AI วิเคราะห์' เปิดให้ลูกทีมใช้ได้ด้วย แต่จะใช้โควต้า codex ในเครื่องเขานะ": every job
        (the parts and the review) is the member's, on their machine; only they see it; a view-only member cannot."""
        t = "k5b"
        md = "# หน้าที่\nหน้าที่ ข้อ 1 เขียนข่าว\nหน้าที่ ข้อ 2 ตรวจข่าว\n# ข้อห้าม\nข้อห้าม ข้อ 1 ห้ามเดา\n"
        far = {"X-Forwarded-For": "203.0.113.15"}
        web = Client(self.url)
        keys = {}
        for who, role in (("ฝน", "edit"), ("ดูเฉยๆ", "view")):
            r = web.json("POST", "/api/members/request", {"name": who}, headers=far)
            keys[who] = ({**far, "X-Member-Key": r["key"]}, r)
            self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": role})
        key, me = keys["ฝน"]
        log = open(self.tmp / "k5b-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", me["ticket"],
                              "--name", "k5b-pc", "--tags", t, "--slots", "2", "--key-file", str(self.tmp / "k5b.json"),
                              "--workdir", str(self.tmp / "work" / "k5b")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8", **self.FAKE})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        self.workers(1, [t], env=self.FAKE, label="-owner")  # the owner's machine must not get any of it
        body = {"box": {"label": "นักข่าวของฝน", "requires": [t], "executor": {"type": "agent", "provider": "codex", "agents_md": md}},
                "level": "กลาง"}
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/panels/analyze", body, headers=keys["ดูเฉยๆ"][0])
        self.assertEqual(e.exception.status, 403, "view only: no")
        r = web.json("POST", "/api/team/panels/analyze", body, headers=key)
        deadline = time.time() + 120
        res = web.json("GET", f"/api/team/panels/analyze/{r['run_id']}", headers=key)
        while res["state"] != "finished" and time.time() < deadline:
            time.sleep(0.5)
            res = web.json("GET", f"/api/team/panels/analyze/{r['run_id']}", headers=key)
        self.assertEqual(res["state"], "finished", res)
        self.assertEqual(res["review"]["state"], "done")
        self.assertGreater(len(res["panel"]["controls"]), 0)
        mine = self.db.workers.find_one({"member": me["member_id"]})["_id"]
        for rid in (r["run_id"], res["review"]["run_id"]):
            jobs = list(self.db.jobs.find({"run_id": rid}))
            self.assertTrue(jobs)
            self.assertTrue(all(j.get("member") == me["member_id"] and j["lease"]["worker"] == mine for j in jobs),
                            "parts and review: the member's jobs, on the member's machine")
        with self.assertRaises(ApiError) as e:
            web.json("GET", f"/api/team/panels/analyze/{r['run_id']}", headers=keys["ดูเฉยๆ"][0])
        self.assertEqual(e.exception.status, 404, "someone else's analysis is not shown")

    def test_m6_the_owner_sends_a_box_to_a_members_machine(self):
        """Owner 10 Nov 2026: "เลือกเครื่องTop ให้เครื่องTopรันกล่อง 1 … เลือกเครื่องนี้ รันกล่อง 2 … ให้เครื่องเซิบเว่อคุม
        เครื่องลูก" · "หัวหน้าใช้ได้เลย": in the run dialog each box may get its machine, a member's machine too. A box sent
        to the member's machine runs there only; the owner's other work never goes there."""
        t = "m6"
        far = {"X-Forwarded-For": "203.0.113.16"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "ท็อป"}, headers=far)
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        log = open(self.tmp / "m6-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", r["ticket"],
                              "--name", "m6-top", "--tags", t, "--slots", "1", "--key-file", str(self.tmp / "m6.json"),
                              "--workdir", str(self.tmp / "work" / "m6")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        self.workers(1, [t], label="-owner")
        deadline = time.time() + 30
        while time.time() < deadline and self.db.workers.count_documents({"member": r["member_id"]}) == 0:
            time.sleep(0.3)
        top = self.db.workers.find_one({"member": r["member_id"]})["_id"]
        mine = self.db.workers.find_one({"name": {"$regex": "^test_m6_the_owner_se.*-owner-0$"}})["_id"]
        f = flow([box("A", requires=[t], executor={"type": "passthrough", "delay": 0.3}),
                  box("B", requires=[t], executor={"type": "passthrough", "delay": 0.3})], [edge("A", "out", "B", "in")])
        ins = [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)]

        run = self.start(f, ins, box_workers={"A": [top], "B": [mine]})
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"DONE": 6}, st)
        by_box = {}
        for j in self.db.jobs.find({"run_id": run}):
            by_box.setdefault(j["box"], set()).add(j["lease"]["worker"])
        self.assertEqual(by_box, {"A": {top}, "B": {mine}}, "box A on the member's machine, box B on the owner's")
        a = self.db.jobs.find_one({"run_id": run, "box": "A"})
        self.assertIsNone(a.get("member"), "still the owner's run (the owner's results)")

        # nothing picked: the member's machine takes none of the owner's work
        run = self.start(f, ins)
        self.assertEqual(self.wait(run, timeout=90)["jobs"], {"DONE": 6})
        self.assertEqual({j["lease"]["worker"] for j in self.db.jobs.find({"run_id": run})}, {mine})
        with self.assertRaises(ApiError) as e:
            self.start(f, ins, box_workers={"A": ["w_nope"]})
        self.assertEqual(e.exception.status, 422)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k8_port_file_format_is_checked(self):
        # owner 9 Nov 2026: a port says what kind of file goes through it; the fake agent writes answer.md
        t = "k8"
        self.workers(1, [t], env=self.FAKE)
        for fmt, ok in (("md", True), ("pdf", False)):
            b = box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": "# งาน\nเขียนคำตอบ\n"})
            b["outputs"] = [{"id": "out", "name": "รายงาน", "format": fmt}]
            run = self.start(flow([b], []), [{"box": "ag", "port": "in", "data": {"text": "x"}}], max_attempts=1)
            st = self.wait(run, timeout=60)
            job = self.db.jobs.find_one({"run_id": run})
            if ok:
                self.assertEqual(st["jobs"], {"DONE": 1})
            else:
                self.assertNotEqual(job["status"], "DONE")
                self.assertIn("รับเฉพาะไฟล์ .pdf แต่ได้ answer.md", job.get("error") or "")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k7_improve_panel_review_then_polish_and_only_better(self):
        """"ปรับปรุงแผง" (8 Nov 2026): review the panel there is, then write help / examples for what lacks them;
        the result is better on every measure and says nothing new to the Agent."""
        t = "k7"
        md = "# ทั่วไป\nเขียนสั้น\nใช้ภาษาง่าย\n# ข้อห้าม\nห้ามแต่งข้อมูล\nBAD_PANEL_ONCE\n"
        def sw(cid, group, text, **kw):  # noqa: E306
            return {"id": cid, "type": "switch", "name": f"เรื่อง {cid}", "group": group, "help": "กำหนดว่า…", "default": False,
                    "off": {"text": text}, "on": {"text": text + " (เข้มขึ้น)"}, "place": {"replace": text}, **kw}
        controls = {"schema": "anvil-panel/1", "controls": [
            sw("a", "ทั่วไป", "เขียนสั้น", on={"text": "เขียนสั้น (เข้มขึ้น)", "example": "ของเดิมที่เจ้าของเขียน"}),
            sw("b", "ทั่วไป", "ใช้ภาษาง่าย"),
            sw("x", "ข้อห้าม", "ห้ามแต่งข้อมูล"),
            {"id": "n", "type": "number", "name": "จำนวนย่อหน้า", "group": "ทั่วไป", "help": "", "default": 3, "min": 1, "max": 9,
             "text": "เขียน {ค่า} ย่อหน้า"},
            {"id": "s", "type": "select", "name": "น้ำเสียง", "group": "ทั่วไป", "help": "เลือกน้ำเสียง", "default": "กลาง",
             "options": [{"label": "กลาง", "text": "น้ำเสียงกลาง", "example": "มีอยู่แล้ว"}, {"label": "สนุก", "text": "น้ำเสียงสนุก"}]},
        ]}
        from anvil.panel import agent_part
        box = {"label": "นักข่าว", "requires": [t], "executor": {"type": "agent", "provider": "codex", "agents_md": md}}
        h = self.admin.json("POST", "/api/panels/health", {"controls": controls})
        self.assertEqual((h["count"], h["help_ok"], h["examples_ok"]), (5, 1, 0))
        self.assertLess(h["score"], 100)
        self.workers(1, [t], slots=2, env=self.FAKE)
        r = self.admin.json("POST", "/api/panels/improve", {"box": box, "controls": controls, "model": "gpt-test", "effort": "high"})
        self.assertEqual(r["state"], "started")
        deadline, res = time.time() + 150, {"state": "reviewing"}
        while res["state"] in ("reviewing", "polishing") and time.time() < deadline:
            time.sleep(0.5)
            res = self.admin.json("GET", f"/api/panels/improve/{r['run_id']}")
        self.assertEqual(res["state"], "finished", res)
        self.assertEqual([x["id"] for x in res["review"]["removed"]], ["x"], "the review removed the ข้อห้าม control")
        self.assertTrue(res["better"], res["why_not"])
        self.assertEqual(res["health_after"]["score"], 100)
        self.assertTrue(all(j["status"] == "DONE" and j["wrong"] == 1 for j in res["polish_jobs"]),
                        f"the first polish answer (a line starting with #) was refused and done again: {res['polish_jobs']}")
        after = {c["id"]: c for c in res["panel"]["controls"]}
        before = {c["id"]: c for c in controls["controls"]}
        self.assertEqual(sorted(after), ["a", "b", "n", "s"])
        for cid, c in after.items():
            self.assertEqual(agent_part(c), agent_part(before[cid]), f"{cid}: what the Agent gets is the same")
        self.assertEqual(after["a"]["on"]["example"], "ของเดิมที่เจ้าของเขียน", "an example already there is kept")
        self.assertTrue(after["a"]["off"]["example"].startswith("ตัวอย่าง a off"))
        self.assertEqual(after["s"]["options"][0]["example"], "มีอยู่แล้ว")
        self.assertEqual([e["at"] for e in after["n"]["examples"]], [1, 9])
        self.assertTrue(after["b"]["help"].startswith("เปิด ="), "help from the review")
        # both steps ran on the model and effort picked
        for rid in (r["run_id"], self.db.runs.find_one({"_id": r["run_id"]})["improve"]["polish"]):
            v = self.db.flow_versions.find_one({"_id": self.db.runs.find_one({"_id": rid})["version_id"]})
            ex = next(iter(v["compiled"]["boxes"].values()))["executor"]
            self.assertEqual((ex.get("model"), ex.get("effort")), ("gpt-test", "high"))
            self.assertEqual(self.db.runs.find_one({"_id": rid})["ai"], {"provider": "codex", "model": "gpt-test", "effort": "high"})
        # a panel that is fine already costs nothing
        fine = self.admin.json("POST", "/api/panels/improve", {"box": box, "controls": res["panel"]})
        self.assertEqual(fine["state"], "fine")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_k6_a_started_run_keeps_the_panel_values_of_its_start(self):
        t = "k6"
        controls = self.put_json("แผง.json", self.PANEL)
        mk = lambda n: flow([box("ag", requires=[t], executor={  # noqa: E731
            "type": "agent", "provider": "codex", "agents_md": self.PANEL_MD, "panel": {"controls": controls, "count": 3,
            "values": self.put_json(f"ค่า{n}.json", {"schema": "anvil-panel-values/1", "values": {"n": n}})}})], [])
        run1 = self.start(mk(3), [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        run2 = self.start(mk(9), [{"box": "ag", "port": "in", "data": {"text": "x"}}])  # the panel was changed in between
        self.workers(1, [t], env=self.FAKE)
        got = {}
        for run in (run1, run2):
            self.wait(run, timeout=60)
            got[run] = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        self.assertIn("หาข่าว 3 ข่าว", got[run1])
        self.assertNotIn("หาข่าว 9 ข่าว", got[run1])
        self.assertIn("หาข่าว 9 ข่าว", got[run2])

    def test_k2_broken_or_missing_panels_are_caught(self):
        controls = self.put_json("แผง.json", self.PANEL)
        vals = self.put_json("ค่า.json", {"schema": "anvil-panel-values/1", "values": {}})
        node = lambda panel: box("ag", executor={"type": "agent", "provider": "codex", "agents_md": "# งาน\nทำงาน\n",  # noqa: E731
                                                 "panel": panel})
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/publish", flow([node({"controls": {"sha256": "e" * 64}, "values": vals})], []))
        self.assertEqual(e.exception.code, "BLOB_MISSING")
        r = self.admin.json("POST", "/api/compile", flow([node({"controls": controls, "values": vals})], []))
        self.assertTrue(r["ok"])
        self.assertIn("PANEL_CONTROLS", [i["code"] for i in r["issues"]], "src cannot find CNN in this AGENTS.md")
        # item 204: a clash on the panel, and a rule that cannot be checked, are said by the flow check
        md2 = "# งาน\nหาข่าวจาก CNN\n"
        both = self.put_json("แผงขัดกัน.json", {**self.PANEL, "clashes": [
            {"id": "k1", "a": {"control": "src", "values": [False]}, "b": {"control": "crypto", "values": [True]}, "why": "x"},
            {"id": "k2", "a": {"control": "src", "values": [False]}, "b": {"control": "n", "values": [5]}, "why": "x"}]})
        n2 = box("ag", executor={"type": "agent", "provider": "codex", "agents_md": md2, "panel": {"controls": both, "values": vals}})
        codes = [i["code"] for i in self.admin.json("POST", "/api/compile", flow([n2], []))["issues"]]
        self.assertIn("PANEL_CLASH_RULES", codes, "crypto is a chance and n a number: neither can be named in a rule")
        self.assertNotIn("PANEL_CLASH", codes)
        sw = {"id": "deep", "type": "switch", "name": "ลงลึก", "default": True, "on": {"text": "ลงลึก"}, "off": {"text": ""}}
        holds = self.put_json("แผงขัดกันจริง.json", {**self.PANEL, "controls": self.PANEL["controls"] + [sw], "clashes": [
            {"id": "k1", "a": {"control": "src", "values": [False]}, "b": {"control": "deep", "values": [True]}, "why": "x"}]})
        n3 = box("ag", executor={"type": "agent", "provider": "codex", "agents_md": md2, "panel": {"controls": holds, "values": vals}})
        self.assertIn("PANEL_CLASH", [i["code"] for i in self.admin.json("POST", "/api/compile", flow([n3], []))["issues"]])
        notpanel = self.put_json("ไม่ใช่แผง.json", {"hello": 1})
        r = self.admin.json("POST", "/api/compile", flow([node({"controls": notpanel, "values": vals})], []))
        self.assertFalse(r["ok"])
        self.assertIn("PANEL_BROKEN", [i["code"] for i in r["issues"]])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/flows/t/publish", flow([node({"controls": notpanel, "values": vals})], []))
        self.assertEqual(e.exception.code, "PANEL_BROKEN")

    # ---------------------------------------------------------------- phase 3: read check
    MD = "# หน้าที่\nสรุปข่าว\n## ขั้นตอน\n" + "\n".join(f"ข้อ {i}" for i in range(1, 20)) + "\n# ข้อห้าม\nห้ามเดา\n"

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r1_matching_read_receipt_passes_and_is_kept(self):
        t = "r1"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex", "agents_md": self.MD})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        rc = self.db.jobs.find_one({"run_id": run})["read_check"]
        self.assertTrue(rc["ok"])
        self.assertEqual((len(rc["lines"]), rc["headings"]), (3, 3))
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}/read-checks"),
                         [{"box": "ag", "label": "ag", "passed": 1, "wrong": 0, "last_wrong": None}])

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r2_wrong_read_receipt_fails_retries_and_warns(self):
        t = "r2"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex",
                                                     "agents_md": self.MD + "WRONG_RECEIPT\n"})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], max_attempts=2)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"FAILED": 1})
        self.assertEqual(st["boxes"]["ag"]["READ_FAILS"], 2, "both tries counted on the box")
        self.assertIn("ไม่ตรงกับต้นฉบับ", st["errors"][0]["error"])
        checks = self.admin.json("GET", f"/api/runs/{run}/read-checks")[0]
        self.assertEqual((checks["passed"], checks["wrong"]), (0, 2))
        self.assertIn("อ่าน AGENTS.md ไม่ครบ", checks["last_wrong"])
        self.assertEqual(st["results"], 0, "nothing flows on from a box that did not read its AGENTS.md")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r2t_codex_tools_broke_is_its_own_warning_and_each_job_gets_its_own_temp(self):
        """Phase 7 item 210 (run_7a5db1ac_1a3fec607c9e4d708c56, 29 Nov 2026): 10 Codex jobs at once could not write in
        their own folders ("Access … is denied") and the box said "อ่าน AGENTS.md ไม่ครบ 13". Now that is counted as
        TOOL_FAILS with the real reason, and every Codex job has its folder readied (`codex sandbox`) and a TEMP of
        its own inside the job folder, so Codex never gives rights on the whole %TEMP%."""
        t = "r2t"
        f = flow([box("ag", requires=[t], executor={"type": "agent", "provider": "codex",
                                                     "agents_md": self.MD + "TOOLS_BROKE\n"})], [])
        self.workers(1, [t], env=self.FAKE)
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], max_attempts=2)
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"FAILED": 1})
        self.assertEqual(st["boxes"]["ag"].get("TOOL_FAILS"), 2, "both tries counted as the tool's trouble")
        self.assertNotIn("READ_FAILS", st["boxes"]["ag"], "not counted as a wrong reading")
        self.assertIn("เครื่องมือของ AI ขัดข้อง", st["errors"][0]["error"])
        self.assertIn("Access is denied", st["errors"][0]["error"])
        checks = self.admin.json("GET", f"/api/runs/{run}/read-checks")[0]
        self.assertEqual((checks["passed"], checks["wrong"]), (0, 0))
        job = self.db.jobs.find_one({"run_id": run})
        log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][-1])
        self.assertIn("[ANVIL] เตรียม sandbox ของ Codex แล้ว", log)
        self.assertIn("เพราะเครื่องมือของ AI ขัดข้อง", log)
        temp = re.search(r"^TEMP=(.*)$", log, re.M).group(1).strip()
        self.assertRegex(temp.lower(), re.escape(job["_id"].lower()) + r"-\d\\_tmp$", "the job folder's own _tmp")

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r4_receipt_is_checked_in_session_before_the_first_web_search(self):
        """Owner 12 Nov 2026 (run_30419940, station 1.2): a missing receipt and "D4" for "D5" were caught only after
        the web search. Now the agent reads the result while it works, fixes it in the same session (one try,
        one session id) and searches only after "ยืนยันการอ่านผ่าน"; a right receipt goes straight on."""
        md = "# หน้าที่\nค้นประกาศ\n## ขั้นตอน\n" + "\n".join(f'"D5", ข้อ {i}' for i in range(1, 20)) + "\n# ข้อห้าม\nห้ามเดา\n"
        cases = {"ok": ("", ["ผ่าน (ครั้งที่ 1)"], 1),
                 "missing": ("LIVE_MISSING_ONCE\n", ["ยังไม่ได้รับใบยืนยัน", "ผ่าน (ครั้งที่ 1)"], 1),
                 "wrong": ("LIVE_WRONG_ONCE\n", ["ไม่ผ่าน (ครั้งที่ 1)", "แก้บรรทัด", "ผ่าน (ครั้งที่ 2)"], 2)}
        self.workers(1, ["r4"], env=self.FAKE)
        for name, (word, said, tries) in cases.items():
            with self.subTest(name):
                f = flow([box("ag", requires=["r4"], executor={"type": "agent", "provider": "codex",
                                                               "agents_md": md + "LIVE\n" + word})], [])
                run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], max_attempts=1)
                st = self.wait(run, timeout=60)
                self.assertEqual(st["jobs"], {"DONE": 1}, "fixed in the same try: not sent back")
                job = self.db.jobs.find_one({"run_id": run})
                self.assertEqual(job["attempt"], 1)
                self.assertEqual(job["read_check"]["live"], {"tries": tries, "passed": True, "searches_before": 0})
                got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
                lives = [ln[6:] for ln in got.splitlines() if ln.startswith("live: ")]
                self.assertEqual(len(lives), len(said), lives)
                for want, have in zip(said, lives):
                    self.assertTrue(have.startswith(want), (want, have))
                if name == "missing":
                    self.assertIn("_ยืนยันการอ่าน.json", got, "says the file name")
                if name == "wrong":
                    self.assertNotIn("แก้บรรทัด []", got, "the result names the wrong line")
                log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][0])
                self.assertEqual(len(re.findall(r"session id:", log)), 1, "one session")
                passed, search = log.index("[ANVIL] ยืนยันการอ่านผ่าน"), log.index("web search:")
                self.assertLess(passed, search, "the receipt passed before the first web search")
                self.assertIn("[ANVIL] ลำดับ: ยืนยันการอ่านผ่าน → เริ่มค้นเว็บ", log)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r4b_wrong_line_points_at_the_guide_file_and_the_closing_line_matches(self):
        """run_30419940 / job_30419940_1a82806c (14 Nov 2026): "ไม่ผ่าน" said "กลับไปอ่าน AGENTS.md" and the agent looked
        for a file that is not in the job folder. Now the job's AGENTS.md (panel values in) is a file in the job folder,
        and "ไม่ผ่าน" names its full path and the line: line 59 copied short (that day a "-" put in front, forgiven
        since 27 Nov 2026) is fixed from that file in the same session. And a long log (more than 200 KB after the pass) still ends with the line of the last check,
        not "ไม่ผ่านจนจบงาน"."""
        md = "# หน้าที่\n" + "\n" * 57 + "LIVE LIVE_SHORT_ONCE BIG_LOG ใช้ต้นฉบับของรอบนี้เท่านั้น\n\nห้ามเดา\n"
        self.assertEqual([i + 1 for i, ln in enumerate(md.split("\n")) if ln.strip()], [1, 59, 61], "the lines checked")
        self.workers(1, ["r4b"], env=self.FAKE)
        f = flow([box("ag", requires=["r4b"], executor={"type": "agent", "provider": "codex", "agents_md": md})], [])
        run = self.start(f, [{"box": "ag", "port": "in", "data": {"text": "x"}}], max_attempts=1)
        st = self.wait(run, timeout=90)
        self.assertEqual(st["jobs"], {"DONE": 1}, "fixed in the same try")
        job = self.db.jobs.find_one({"run_id": run})
        self.assertEqual(job["attempt"], 1)
        self.assertEqual(job["read_check"]["lines"], [1, 59, 61])
        self.assertEqual(job["read_check"]["live"], {"tries": 2, "passed": True, "searches_before": 0})
        got = self.body(self.admin.json("GET", f"/api/runs/{run}/results")[0]["items"][0])
        lives = [ln[6:] for ln in got.splitlines() if ln.startswith("live: ")]
        self.assertEqual(len(lives), 3, lives)
        self.assertTrue(lives[0].startswith("ไม่ผ่าน (ครั้งที่ 1): บรรทัด 59 ไม่ตรงกับต้นฉบับ"), lives)
        self.assertEqual(lives[1], "เปิด _คู่มือของงานนี้.md บรรทัด [59]", "opened the file the result named, at line 59")
        self.assertTrue(lives[2].startswith("ผ่าน (ครั้งที่ 2)"), lives)
        self.assertIn("_คู่มือของงานนี้.md ในโฟลเดอร์งาน", got, "the prompt names the file")
        self.assertIn("ไม่มีไฟล์ชื่อ AGENTS.md ในโฟลเดอร์งาน", got)
        log = self.body(self.admin.json("GET", f"/api/runs/{run}/logs")[0]["jobs"][0]["logs"][0])
        self.assertEqual(len(re.findall(r"session id:", log)), 1, "one session")
        self.assertIn("[ANVIL] ยืนยันการอ่านผ่าน (ครั้งที่ 2)", log)
        self.assertNotIn("ไม่ผ่านจนจบงาน", log)
        self.assertIn("[ANVIL] ลำดับ: ยืนยันการอ่านผ่าน → เริ่มค้นเว็บ", log)
        raw = log.encode("utf-8")
        self.assertGreater(len(raw) - raw.index("[ANVIL] ยืนยันการอ่านผ่าน".encode("utf-8")), 200_000,
                           "the pass is more than 200 KB before the end")

    def test_r5_live_receipt_check_and_search_order(self):
        """ReceiptWatch on its own: the same lines as the end check, a write is checked once it stops changing,
        and search_order counts searches before the pass."""
        import tempfile
        from anvil import worker as w
        md = w.md_lines("# หน้าที่\nก\n## ขั้นตอน\n\"D5\",\nข\n")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            rw = w.ReceiptWatch(d, md, [4])
            self.assertTrue((d / w.RECEIPT_RESULT).read_text(encoding="utf-8").startswith("ยังไม่ได้รับใบยืนยัน"))
            self.assertIsNone(rw.look())
            (d / w.RECEIPT).write_text(json.dumps({"บรรทัด": {"4": "\"D4\","}, "หัวข้อ": ["หน้าที่", "ขั้นตอน"]}), encoding="utf-8")
            self.assertIsNone(rw.look(), "just written: wait one look")
            note = rw.look()
            self.assertIn("ไม่ผ่าน", note)
            said = (d / w.RECEIPT_RESULT).read_text(encoding="utf-8")
            self.assertTrue(said.startswith("ไม่ผ่าน (ครั้งที่ 1): บรรทัด 4"), said)
            self.assertIn('"\\"D4\\","', said, "shows what it wrote, not the answer")
            self.assertNotIn("D5", said)
            (d / w.RECEIPT).write_text(json.dumps({"บรรทัด": {"4": "\"D5\","}, "หัวข้อ": ["หน้าที่"]}), encoding="utf-8")
            rw.look()
            said = (d / w.RECEIPT_RESULT).read_text(encoding="utf-8")
            self.assertIn("ขาด 1 หัวข้อ", rw.look() or said, "headings left out are counted, not named")
            self.assertNotIn("ขั้นตอน", (d / w.RECEIPT_RESULT).read_text(encoding="utf-8"))
            (d / w.RECEIPT).write_text(json.dumps({"บรรทัด": {"4": "\"D5\","}, "หัวข้อ": ["หน้าที่", "ขั้นตอน"]}), encoding="utf-8")
            rw.look()
            self.assertEqual(rw.look(), "[ANVIL] ยืนยันการอ่านผ่าน (ครั้งที่ 3)")
            self.assertTrue(rw.passed)
        log = ("web search: ก\n[ANVIL] ยืนยันการอ่านผ่าน (ครั้งที่ 1)\nweb search: ข\n"
               + json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebFetch"}]}}) + "\n")
        self.assertEqual(w.search_order(log), {"passed": True, "searches_before": 1, "searches": 3})

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r3_read_test_button_returns_a_summary(self):
        t = "r3"
        node = {"label": "ag", "requires": [t], "executor": {"type": "agent-python", "provider": "codex", "agents_md": self.MD,
                                                             "scripts": [self.upload("x.py", "print(1)\n")]}}  # as the editor sends it
        self.workers(1, [t], env=self.FAKE)
        run = self.admin.json("POST", "/api/read-test", {"box": node})["run_id"]
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        res = self.admin.json("GET", f"/api/runs/{run}/results")
        self.assertEqual([i["name"] for i in res[0]["items"]], ["สรุปการอ่าน.md"])
        got = self.body(res[0]["items"][0])
        for h in ("หน้าที่", "ขั้นตอน", "ข้อห้าม"):
            self.assertIn(h, got)
        with self.assertRaises(ApiError):
            self.admin.json("POST", "/api/read-test", {"box": {"label": "p", "executor": {"type": "python"}, "requires": []}})
        # owner 18 Nov 2026: "ปุ่มทดสอบอ่าน มันกดรันไม่ได้": a box that holds an Agent of the library is read as the
        # window sends it, not swapped for the library's settings (which lost read_test and did the real work)
        self.admin.json("PUT", "/api/flows/คลังอ่าน", {**flow([], []), "name": "คลังอ่าน"})
        a = self.admin.json("POST", "/api/flows/คลังอ่าน/agents", {"name": "ทดสอบอ่านคลัง", "category": "คลังทดสอบ",
                                                                    "def": {"type": "agent", "provider": "codex", "agents_md": "# อื่น\nฉบับในคลัง\n"}})
        held = {**node, "executor": {"type": "agent", "provider": "codex", "agents_md": self.MD,
                                     "agent": {"id": a["id"], "name": "ทดสอบอ่านคลัง"}}}
        run = self.admin.json("POST", "/api/read-test", {"box": held})["run_id"]
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        res = self.admin.json("GET", f"/api/runs/{run}/results")
        self.assertEqual([i["name"] for i in res[0]["items"]], ["สรุปการอ่าน.md"])
        self.assertIn("หน้าที่", self.body(res[0]["items"][0]), "the AGENTS.md in the window, not the library's")

    def test_r3b_read_test_window_picks_the_ai_and_shows_how_it_goes(self):
        """Owner 12 Nov 2026: "ฉันเลือกโมเดลไม่ได้เหรอ" · "มันขึ้นว่ารอผล ซึ่งฉันไม่รู้เลยว่าต้องรอไปอีกนานแค่ไหน และมันค้างหรือ
        เปล่า": the read test takes the AI picked in its window, and its view says why it waits, who works on it
        and how far, the time earlier tests took, and the summary at the end."""
        t = "r3b"
        node = {"label": "ag", "requires": [t], "executor": {"type": "agent", "provider": "codex", "agents_md": self.MD}}
        pick = {"model": "gpt-test-pick", "effort": "low"}
        run = self.admin.json("POST", "/api/read-test", {"box": node, "ai": pick})["run_id"]
        v = self.admin.json("GET", f"/api/read-test/{run}")
        self.assertEqual((v["status"], v["summary"]), ("READY", None))
        self.assertTrue(v["waiting"], "no machine with the tag yet: the view says why it waits")
        self.assertEqual(v["ai"], pick)
        self.workers(1, [t], env=self.FAKE)
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        v = self.admin.json("GET", f"/api/read-test/{run}")
        self.assertEqual((v["state"], v["status"], v["waiting"], v["error"]), ("finished", "DONE", None, None))
        for h in ("หน้าที่", "ขั้นตอน", "ข้อห้าม"):
            self.assertIn(h, v["summary"])
        self.assertGreater(v["avg"], 0, "the time this test took counts for the next one")
        self.assertEqual(self.db.runs.find_one({"_id": run})["ai"], pick, "the run keeps the AI picked in the window")
        for bad in ({"effort": "loud"}, {"model": "gpt 6; rm"}, {"provider": "other"}):
            with self.assertRaises(ApiError, msg=f"refused: {bad}"):
                self.admin.json("POST", "/api/read-test", {"box": node, "ai": bad})
        with self.assertRaises(ApiError) as e:  # a run that is not a read test
            self.admin.json("GET", f"/api/read-test/{self.start(flow([box('x', requires=[t])], []), [{'box': 'x', 'port': 'in', 'blank': True, 'data': {}}])}")
        self.assertEqual(e.exception.status, 404)

    @unittest.skipUnless(os.name == "nt", "fake codex wrapper is a .cmd file")
    def test_r3c_a_member_tests_reading_on_their_own_machine(self):
        """Owner 12 Nov 2026: "น้องๆฉันใช้ปุ่มทดลองอ่านไม่ได้ (มันไม่มีให้กด)": like "ให้ AI วิเคราะห์", a member's read test
        runs on their own machine only; only they see it or cancel it; a view-only member cannot start one."""
        t = "r3c"
        far = {"X-Forwarded-For": "203.0.113.17"}
        web = Client(self.url)
        keys = {}
        for who, role in (("ฝน", "edit"), ("ดูเฉยๆ", "view")):
            r = web.json("POST", "/api/members/request", {"name": who}, headers=far)
            keys[who] = ({**far, "X-Member-Key": r["key"]}, r)
            self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": role})
        key, me = keys["ฝน"]
        body = {"box": {"label": "นักข่าวของฝน", "requires": [t], "executor": {"type": "agent", "provider": "codex", "agents_md": self.MD}}}
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/read-test", body, headers=keys["ดูเฉยๆ"][0])
        self.assertEqual(e.exception.status, 403, "view only: no")
        self.workers(1, [t], env=self.FAKE, label="-owner")  # the owner's machine must not get it
        rid = web.json("POST", "/api/team/read-test", body, headers=key)["run_id"]
        v = web.json("GET", f"/api/team/read-test/{rid}", headers=key)
        self.assertIn("ของคุณ", v["waiting"], "the member's own machine is off: the view says so")
        log = open(self.tmp / "r3c-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", me["ticket"],
                              "--name", "r3c-pc", "--tags", t, "--slots", "1", "--key-file", str(self.tmp / "r3c.json"),
                              "--workdir", str(self.tmp / "work" / "r3c")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8", **self.FAKE})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        deadline = time.time() + 120
        while v["state"] != "finished" and time.time() < deadline:
            time.sleep(0.5)
            v = web.json("GET", f"/api/team/read-test/{rid}", headers=key)
        self.assertEqual(v["state"], "finished", v)
        self.assertIn("หน้าที่", v["summary"])
        mine = self.db.workers.find_one({"member": me["member_id"]})["_id"]
        job = self.db.jobs.find_one({"run_id": rid})
        self.assertEqual((job.get("member"), job["lease"]["worker"]), (me["member_id"], mine), "on the member's machine")
        with self.assertRaises(ApiError) as e:
            web.json("GET", f"/api/team/read-test/{rid}", headers=keys["ดูเฉยๆ"][0])
        self.assertEqual(e.exception.status, 404, "someone else's read test is not shown")
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/team/read-test/{rid}/cancel", {}, headers=keys["ดูเฉยๆ"][0])
        self.assertEqual(e.exception.status, 404, "nor cancelled")
        w.kill(); w.wait()
        rid2 = web.json("POST", "/api/team/read-test", body, headers=key)["run_id"]
        web.json("POST", f"/api/team/read-test/{rid2}/cancel", {}, headers=key)
        self.assertEqual(web.json("GET", f"/api/team/read-test/{rid2}", headers=key)["state"], "cancelled")

    # ---------------------------------------------------------------- phase 5: run settings, live picture, machines
    def wait_state(self, run_id, states, timeout=90):
        return self.wait(run_id, timeout=timeout, states=states)

    def test_p1_sets_and_rounds(self):
        t = "p1"
        f = flow([box("A", requires=[t]), box("B", requires=[t], executor={"type": "passthrough", "delay": 0.2})],
                 [edge("A", "out", "B", "in")])
        self.workers(2, [t], slots=2)
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}, {"box": "A", "port": "in", "blank": True, "data": {"n": 2}}],
                         limits={"at_once": 3, "feed": {"n": 6}})
        st = self.wait(run)
        self.assertEqual(st["state"], "finished")
        self.assertEqual((st["series"]["launched"], st["series"]["finished"], st["series"]["total"]), (6, 6, 6))
        self.assertEqual(st["results"], 12, "6 sets × 2 packets")
        traces = {p["trace"].split("_")[1] for p in self.db.packets.find({"run_id": run, "sink": True})}
        self.assertEqual(traces, {f"s{k}" for k in range(1, 7)}, "every set has its own number")
        # never more than 3 jobs at the same time (phase 7 item 190: "พร้อมกัน n" counts jobs, all boxes together), with
        # 4 slots on the machines: what is worked on at any moment, from when each job was claimed to when it ended
        spans = [(j["lease"]["claimed_at"], j["finished_at"]) for j in self.db.jobs.find({"run_id": run})]
        top = max(sum(1 for a, b in spans if a <= t0 < b) for t0, _ in spans)
        self.assertLessEqual(top, 3)

    def test_p2_range_from_box_to_box(self):
        t = "p2"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), box("C", requires=[t]), box("D", requires=[t])],
                 [edge("A", "out", "B", "in"), edge("B", "out", "C", "in"), edge("A", "out", "D", "in")])
        self.workers(1, [t])
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}], limits={"at_once": 1, "feed": {"n": 1}},
                         range={"from": "A", "to": "B"})
        st = self.wait(run)
        self.assertEqual(st["jobs"], {"DONE": 2}, "C and D are outside the range")
        self.assertEqual(st["range"]["out_of_range"], 1, "the piece flowing to D was not worked on")
        self.assertEqual([r["port"] for r in self.admin.json("GET", f"/api/runs/{run}/results")], ["B:out"],
                         "what leaves the last box of the range is the result")
        with self.assertRaises(ApiError) as e:
            self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {}}], range={"from": "D", "to": "C"})
        self.assertEqual(e.exception.code, "RANGE_NOT_CONNECTED")
        with self.assertRaises(ApiError) as e:
            self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {}}], range={"from": "B", "to": "C"})
        self.assertEqual(e.exception.code, "RANGE_INPUT")

    def test_p2c_run_one_group(self):
        """Phase 7 item 101 (owner 17 Nov 2026: "จริงๆมันคือโหมดรันหลายกล่องนั่นแหละ แต่แทนที่ user จะกดเลือกกล่องไหนถึงกล่องไหน
        ก็เป็นเลือกกรุ๊ปแทนไง"): a group A, B, C that branches (A to B, A through an open valve to C). Every box of the group
        works, B too (from A to C alone would leave B out); what C sends to D outside the group waits at D."""
        t, name = "p2c", "รันกรุ๊ป-p2c"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("v", "valve", ["in"], ["out"], open=True),
                  box("C", requires=[t]), box("D", requires=[t])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "v", "in"), edge("v", "out", "C", "in"), edge("C", "out", "D", "in")])
        self.workers(1, [t])
        grp = {"boxes": ["A", "B", "C"], "label": "กรุ๊ป 1"}
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}], limits={"at_once": 1, "feed": {"n": 1}}, range=grp)
        st = self.wait(run)
        self.assertEqual(st["jobs"], {"DONE": 3}, "A, B and C work, D is outside the group")
        self.assertEqual((st["range"]["group"], st["range"]["boxes"], st["range"]["out_of_range"]), ("กรุ๊ป 1", 3, 1))
        self.assertEqual(sorted(st["boxes"]), ["A", "B", "C"])
        self.assertIn("v", self.db.runs.find_one({"_id": run})["range"]["allowed"], "the valve between A and C is in")
        stock = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual(stock["D"]["ready"], 1, "what left the group waits for D")
        with self.assertRaises(ApiError) as e:
            self.start_named(name, f, [{"box": "B", "port": "in", "blank": True, "data": {}}], range=grp)
        self.assertEqual(e.exception.code, "RANGE_INPUT", "new pieces go into the group's first box")
        vid = self.db.runs.find_one({"_id": run})["version_id"]
        with self.assertRaises(ApiError) as e:  # nothing waits for A, B or C: only for D, outside
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": grp, "take": "first"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING")
        self.assertIn("กรุ๊ป 1", str(e.exception))
        # what waits inside the group is taken: a piece stopped in front of C
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"boxes": ["D"], "label": "ปลาย"},
                                                  "take": "first"})
        self.assertEqual(r["taken"], 1, "D's piece, taken by a group of D alone")
        self.wait(r["run_id"])

    def test_p2e_run_the_boxes_ticked_only(self):
        """Phase 7 item 131 (owner 18 Nov 2026: "การเลือกหลายกล่องคือมันต้องติ๊กเลย ว่าอยากรันกล่องไหน เช่นติ๊กว่า 1 3 5
        มันก็จะรันกล่อง 1 3 5 ไม่ใช่ รัน 1 2 3 4 5"): A → B → C → D → E, with a piece waiting for C. Ticked A, C and E: A
        works the new piece, C the one waiting for it, and B and D do not run: what A and C sent waits there."""
        t, name = "p2e", "ติ๊กกล่อง-p2e"
        f = flow([box(b, requires=[t]) for b in "ABCDE"],
                 [edge("A", "out", "B", "in"), edge("B", "out", "C", "in"), edge("C", "out", "D", "in"), edge("D", "out", "E", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 0}}], range={"from": "A", "to": "B"}))
        stock = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual(stock["C"]["ready"], 1, "a piece waits for C")
        ticked = {"boxes": ["A", "C", "E"]}
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}], limits={"at_once": 1, "feed": {"n": 1}},
                               range=ticked, take="first")
        st = self.wait(run)
        self.assertEqual(st["jobs"], {"DONE": 2}, "A and C work; B and D are not ticked, E gets nothing")
        self.assertEqual(sorted(st["boxes"]), ["A", "C"])
        self.assertEqual(st["range"]["boxes"], 3)
        self.assertNotIn("group", st["range"], "ticked boxes are not a group")
        stock = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual((stock["B"]["ready"], stock["D"]["ready"]), (1, 1), "what A and C sent waits at B and D")
        self.assertEqual(stock.get("C", {}).get("ready", 0), 0)
        with self.assertRaises(ApiError) as e:  # B is not ticked: nothing new goes into it
            self.start_named(name, f, [{"box": "B", "port": "in", "blank": True, "data": {}}], range=ticked)
        self.assertEqual(e.exception.code, "RANGE_INPUT")
        self.assertIn("กล่องที่ติ๊ก", str(e.exception))

    def test_p2d_waiting_order_and_picked_pieces(self):
        """Phase 7 item 104 (owner 17 Nov 2026: "เวลาทำงานจะทำงานจากบนลงล่าง คุณสามารถเลื่อนลำดับได้" · "เขาอาจจะเลือกรัน
        งานที่ 1 3 4 6 จากทั้งหมด 10 งาน"): 6 pieces wait for B. "⏳ รอทำ" lists them oldest first; moved, the list and
        the run follow the new order (a run of one takes the top one, jobs are worked on top first); a run of
        picked pieces takes those only."""
        t, name = "p2d", "ลำดับรอทำ-p2d"
        f = flow([box("A", requires=[t]), box("B", requires=[t])], [edge("A", "out", "B", "in")])
        self.workers(1, [t])
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": k}} for k in range(6)], range={"from": "A", "to": "A"})
        self.wait(run)
        vid = self.db.runs.find_one({"_id": run})["version_id"]
        look = lambda: [p["id"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/B?waiting=1")["pieces"]]  # noqa: E731
        first = look()
        self.assertEqual(len(first), 6)
        fdb = self.db.factory(name)
        made = [fdb.packets.find_one({"_id": i})["created_at"] for i in first]
        self.assertEqual(made, sorted(made), "oldest first, as they are worked on")

        # moved: the last to the top, the first to the end
        want = [first[5], *first[1:5], first[0]]
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/order", {"ids": want})["ordered"], 6)
        self.assertEqual(look(), want)

        # a run of one piece takes the top one
        b = {"from": "B", "to": "B"}
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": b, "take": "first",
                                                  "limits": {"at_once": 1, "feed": {"n": 1}}})
        self.assertEqual(r["taken"], 1)
        self.wait(r["run_id"])
        self.assertEqual(look(), want[1:], "the top one was done")

        # picked: the 1st and 3rd of what is left, nothing else
        pick = [want[1], want[3]]
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": b, "take": "first", "pick": pick,
                                                  "limits": {"at_once": 1, "feed": {"n": 1}}})
        self.assertEqual(r["taken"], 1, "one at a time: the second goes in when the first is done (phase 7 item 190)")
        self.assertEqual(self.db.runs.find_one({"_id": r["run_id"]})["picked"], 2)
        self.wait(r["run_id"])
        self.assertEqual(look(), [want[2], want[4], want[5]], "the ones not picked still wait, in their order")
        with self.assertRaises(ApiError) as e:  # picked again: already done
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": b, "take": "first", "pick": pick})
        self.assertEqual(e.exception.code, "NOTHING_WAITING")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "A", "port": "in", "blank": True, "data": {}}], "pick": pick})
        self.assertEqual(e.exception.code, "BAD_REQUEST", "the run's form refuses it before the queue (item 126)")

        # the rest, moved again (the last first): the jobs are made, and so claimed, in that order
        rest = [want[5], want[2], want[4]]
        self.admin.json("POST", f"/api/flows/{name}/stock/order", {"ids": rest})
        self.assertEqual(look(), rest)
        trace = {i: fdb.packets.find_one({"_id": i})["trace"] for i in rest}
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": b, "take": "first"})
        self.assertEqual(r["taken"], 3)
        jobs = list(fdb.jobs.find({"run_id": r["run_id"]}).sort("created_at", 1))
        self.assertEqual([j["trace"] for j in jobs], [trace[i] for i in rest], "top first")
        self.assertEqual(len({j["created_at"] for j in jobs}), 3, "one after the other, not at the same moment")
        self.wait(r["run_id"])
        self.assertEqual(look(), [])

    def test_p2b_a_store_the_range_pipes_into_keeps_what_comes(self):
        """Owner 14 Nov 2026: "มันมีข่าวเสียพยายามจะไหลลงกล่องเสีย แต่ว่ากล่องเสียไม่เห็นมีงานงอกขึ้นมาเลย": a run of A–B,
        A also pipes into a 📥 store (its way out shut, leading on to C): the piece goes into the store, not "out of range"."""
        t, name = "p2b", "ช่วงลงกล่องเก็บ-p2b"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("st", "store", ["in"], ["out"]), box("C", requires=[t])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "st", "in"), edge("st", "out", "C", "in")])
        self.workers(1, [t])
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}], range={"from": "A", "to": "B"})
        st = self.wait(run)
        self.assertEqual(st["jobs"], {"DONE": 2}, "C is outside the range")
        self.assertIn("st", self.db.runs.find_one({"_id": run})["range"]["allowed"])
        self.assertFalse(self.db.packets.find_one({"run_id": run, "drop_reason": "OUT_OF_RANGE"}), "nothing bounced")
        stock = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual(stock["st"]["here"], 1, "the store keeps it")
        self.assertFalse((stock.get("A") or {}).get("here"), "nothing sits at A")

    def test_p3_target_reached_finish_then_resume(self):
        t = "p3"
        f = flow([box("A", requires=[t], executor={"type": "passthrough", "delay": 0.3}),
                  box("B", requires=[t], executor={"type": "passthrough", "delay": 0.3})], [edge("A", "out", "B", "in")])
        with self.assertRaises(ApiError) as e:
            self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {}}], limits={"at_once": 2, "feed": {"all": True}})
        self.assertEqual(e.exception.code, "SERIES_NEVER_STOPS")
        self.workers(1, [t], slots=2)
        run = self.start(f, [{"box": "A", "port": "in", "blank": True, "data": {}}],
                         limits={"at_once": 2, "feed": {"all": True}, "stop": {"results": 3}, "how": "finish"})
        st = self.wait_state(run, ("stopped",))
        self.assertIn("Output ครบ 3 ชิ้น", st["stop"]["why"])
        self.assertGreaterEqual(st["results"], 3)
        self.assertNotIn("CLAIMED", st["jobs"])
        launched = st["series"]["launched"]
        held = st["jobs"].get("HELD", 0)
        r = self.admin.json("POST", f"/api/runs/{run}/resume")
        self.assertEqual(r["resumed_jobs"], held)
        st = self.wait(run)
        self.assertEqual(st["state"], "finished")
        self.assertEqual(st["series"]["launched"], launched, "รันต่อ only finishes what was left, starts no new set")
        self.assertEqual(st["series"]["finished"], launched)

    def test_p4_stop_now_takes_back_running_jobs(self):
        t = "p4"
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 4})], [])
        self.workers(1, [t], slots=2)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], limits={"at_once": 2, "feed": {"n": 2}}, lease_seconds=3)
        deadline = time.time() + 30
        while self.db.jobs.count_documents({"run_id": run, "status": "CLAIMED"}) < 2 and time.time() < deadline:
            time.sleep(0.1)
        self.admin.json("POST", f"/api/runs/{run}/stop", {"how": "now"})
        st = self.admin.json("GET", f"/api/runs/{run}")
        self.assertEqual(st["state"], "stopped")
        self.assertEqual(st["jobs"], {"HELD": 2})
        time.sleep(2)  # the worker hears its lease is gone on the next heartbeat and drops the work
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["jobs"], {"HELD": 2}, "a late result is refused")
        self.admin.json("POST", f"/api/runs/{run}/resume")
        st = self.wait(run, timeout=60)
        self.assertEqual((st["state"], st["results"]), ("finished", 2))

    def test_p4b_stop_now_after_stop_new_and_cancel_take_back_the_running_job(self):
        """10 Nov 2026 (owner: "น้องฉันกดหยุดงานแล้ว งานไม่ยอมหยุด ปุ่มยังแดงอยู่เลย"): "หยุดรับงานใหม่" first, then
        "หยุดทันที", takes back the job being worked on; "ยกเลิกรอบ" stops a job being worked on too (no late DONE)."""
        t = "p4b"
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 6})], [])
        self.workers(1, [t], slots=1)
        claimed = lambda run: self.db.jobs.count_documents({"run_id": run, "status": "CLAIMED"})  # noqa: E731

        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], lease_seconds=3)
        deadline = time.time() + 30
        while claimed(run) < 1 and time.time() < deadline:
            time.sleep(0.1)
        self.admin.json("POST", f"/api/runs/{run}/stop", {"how": "finish"})
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["jobs"], {"CLAIMED": 1}, "finishing: it goes on")
        self.admin.json("POST", f"/api/runs/{run}/stop", {"how": "now"})
        st = self.admin.json("GET", f"/api/runs/{run}")
        self.assertEqual((st["state"], st["jobs"]), ("stopped", {"HELD": 1}), "now: taken back after all")
        self.admin.json("POST", f"/api/runs/{run}/cancel")

        run2 = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], lease_seconds=3)
        deadline = time.time() + 30
        while claimed(run2) < 1 and time.time() < deadline:
            time.sleep(0.1)
        r = self.admin.json("POST", f"/api/runs/{run2}/cancel")
        self.assertEqual(r["cancelled_jobs"], 1)
        time.sleep(8)  # longer than the job: the machine was told on its heartbeat and dropped it
        st = self.admin.json("GET", f"/api/runs/{run2}")
        self.assertEqual((st["state"], st["jobs"], st["results"]), ("cancelled", {"CANCELLED": 1}, 0), "no late DONE")

    def test_p14_a_store_keeps_until_let_out(self):
        """Phase 7 item 49, 📥 กล่องเก็บของ (owner 11 Nov 2026: "พอไหลมา ก็เก็บไว้ที่กล่องนี้" · "ถ้าฉันอยากใช้ของในกล่องนั้น
        … มันควรไหลออกไปได้นะ"): what comes in stays there over the run even with a pipe out of it; "▶" on the box after
        it does not take it; its way out is closed until opened; "ปล่อยออก" sends all of it along the pipe (through the
        valve) and on to the end."""
        t, name = "p14", "เก็บของ-p14"
        f = flow([box("A", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("v14", "valve", ["in"], ["out"], open=True),
                  box("C", requires=[t]), gate("sx", "store", ["in"], ["out"])],
                 [edge("A", "out", "st", "in"), edge("st", "out", "v14", "in"), edge("v14", "out", "C", "in"),
                  edge("C", "out", "sx", "in")])
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        release = lambda g: self.admin.json("POST", "/api/runs/release", {"version_id": vid, "gate": g})  # noqa: E731
        self.workers(1, [t])
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)])
        st = self.wait(run)
        self.assertEqual((st["jobs"], st["results"]), ({"DONE": 2}, 2), "A ran; C did not: kept in the store")
        s = stock()
        self.assertEqual((s["st"]["here"], s["st"].get("release"), s.get("C", {}).get("ready", 0)), (2, 2, 0))
        kept = self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]
        self.assertEqual([(p["kind"], p["to"]) for p in kept], [("kept", ["C"])] * 2, "the list of what is kept, and where it would go")
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stock/C?waiting=1")["pieces"], [], "not waiting for C")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "C"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING", "▶ on C does not empty the store")
        with self.assertRaises(ApiError) as e:  # owner: "กล่องเก็บของ ควรปิดช่องออกได้นะ ฉันจะได้ไม่ต้องต่อวาว"
            release("st")
        self.assertEqual(e.exception.code, "STORE_CLOSED", "its way out starts closed")
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "st", "open": True})

        r = release("st")
        self.assertEqual(r["inputs"], 2)
        st = self.wait(r["run_id"])
        self.assertEqual(st["jobs"], {"DONE": 2}, "both went through the valve into C")
        s = stock()
        self.assertEqual((s.get("st", {}).get("here", 0), s["sx"]["here"], s["sx"].get("release", 0)), (0, 2, 0),
                         "out of the first store, kept in the one at the end")
        self.assertEqual(sorted(p["data"]["n"] for p in self.admin.json("GET", f"/api/runs/{r['run_id']}/results")), [1, 2])
        for g, code in (("st", "NOTHING_KEPT"), ("sx", "STORE_NO_PIPE"), ("A", "NOT_A_STORE")):
            with self.assertRaises(ApiError) as e:
                release(g)
            self.assertEqual(e.exception.code, code)

    def test_p15_pull_or_copy_finished_work_into_a_store(self):
        """Phase 7 item 53 (owner 11 Nov 2026: "งานที่มันทำเสร็จแล้ว แล้วคาอยู่ บางทีฉันอยากทำสำเนา มันไว้ก่อน" · "กดดูดไปได้เลย
        โดยไม่ต้องรัน" · "คือมีดูด กับก๊อปปี้" · "วันดีคืนดี … ต่อสายจากกล่องเก็บให้ไหลไป 1.2 เลย โดยไม่ต้องต่อโรงงาน 1.1"):
        finished pieces at a box go into a 📥 กล่องเก็บของ its pipe leads to (through a valve), with no run. Copy keeps
        them at the box; pull takes them away (the box after it no longer gets them). Not through a closed valve, not
        into a store with no pipe from the box. Later the store lets them out into the next box."""
        t, name = "p15", "ดูดก๊อป-p15"
        f = flow([box("A", requires=[t]), box("B", requires=[t])], [edge("A", "out", "B", "in")])
        self.workers(1, [t])
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3)],
                               range={"from": "A", "to": "A"})
        self.wait(run)
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        self.assertEqual(stock()["A"]["here"], 3, "A's 3 pieces sit at A, waiting for B")
        # now a store is wired from A (through a valve), and a store that is not
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("v", "valve", ["in"], ["out"], open=True),
                  gate("st", "store", ["in"], ["out"]), gate("far", "store", ["in"], ["out"])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "v", "in"), edge("v", "out", "st", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        put = lambda **b: self.admin.json("POST", f"/api/flows/{name}/stock/to-store", {"version_id": vid, "node": "A", **b})  # noqa: E731
        at_a = self.admin.json("GET", f"/api/flows/{name}/stock/A")["pieces"]
        self.assertEqual(len(at_a), 3)
        with self.assertRaises(ApiError) as e:
            put(all=True, store="far", move=False)
        self.assertEqual(e.exception.code, "STORE_NOT_CONNECTED")
        with self.assertRaises(ApiError) as e:
            put(all=True, store="B", move=False)
        self.assertEqual(e.exception.code, "NOT_A_STORE")

        # copy one: it is in the store, still at A
        self.assertEqual(put(store="st", ids=[at_a[0]["id"]], move=False)["copied"], 1)
        s = stock()
        self.assertEqual((s["A"]["here"], s["st"]["here"], s["B"]["ready"]), (3, 1, 3), "a copy: still at A, still for B")
        kept = self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]
        self.assertEqual([(p["kind"], p["data"], p.get("copy")) for p in kept], [("kept", at_a[0]["data"], True)])
        # a copy is a story of its own (owner 12 Nov 2026: "ไอดีมันเหมือนกันเป๊ะเลย มันจะมีปัญหาในอนาคตไหม"), and says where from
        self.assertNotEqual(kept[0]["trace"], at_a[0]["trace"])
        self.assertEqual(kept[0]["copy_of"], at_a[0]["trace"])
        # copied twice: two stories, so a gate after the store never takes them for one
        self.assertEqual(put(store="st", ids=[at_a[0]["id"]], move=False)["copied"], 1)
        two = self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]
        self.assertEqual(len({p["trace"] for p in two}), 2)
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [two[0]["id"]]})
        self.assertEqual(len(self.admin.json("GET", f"/api/runs/{run}/results")), 3, "the copy is not one more result of the run that made it")

        # a closed valve on the way: nothing goes
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v", "open": False})
        with self.assertRaises(ApiError) as e:
            put(all=True, store="st", move=True)
        self.assertEqual(e.exception.code, "VALVE_CLOSED")
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v", "open": True})

        # pull all: gone from A, B gets nothing; the store has the copy + 3
        self.assertEqual(put(all=True, store="st", move=True)["moved"], 3)
        s = stock()
        self.assertEqual((s.get("A", {}).get("here", 0), s.get("B", {}).get("ready", 0), s["st"]["here"]), (0, 0, 4))
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "B"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING", "pulled: B no longer gets them")
        self.assertEqual(put(all=True, store="st", move=True)["moved"], 0, "nothing left to pull")

        # one day: the store is wired into B instead of A → B, and lets its pieces out into B
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("st", "store", ["in"], ["out"])],
                 [edge("st", "out", "B", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "st", "open": True})
        r = self.admin.json("POST", "/api/runs/release", {"version_id": vid, "gate": "st"})
        self.assertEqual(r["inputs"], 4)
        st = self.wait(r["run_id"])
        self.assertEqual(st["jobs"], {"DONE": 4}, "B worked on them without A")
        self.assertEqual(sorted(p["data"]["n"] for p in self.admin.json("GET", f"/api/runs/{r['run_id']}/results")),
                         sorted([at_a[0]["data"]["n"], 1, 2, 3]))

    def test_p15c_pull_or_copy_from_one_store_into_another(self):
        """Owner 12 Nov 2026: "ฉันอยากดูดของจากกล่องไปใส่อีกกล่องนึง (ฉันจะแบ๊คอัพมันไว้) แต่มันดูดจากกล่องเก็บของใส่กล่องเก็บ
        ของไม่ได้" · "ก๊อปปี้ด้วย": what a store keeps is copied / pulled into the store its pipe leads to, only while
        its way out is open."""
        t, name = "p15c", "เก็บต่อเก็บ-p15c"
        f = flow([box("A", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("bk", "store", ["in"], ["out"])],
                 [edge("A", "out", "st", "in"), edge("st", "out", "bk", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3)]))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        put = lambda **b: self.admin.json("POST", f"/api/flows/{name}/stock/to-store", {"version_id": vid, "node": "st", "store": "bk", **b})  # noqa: E731
        here = lambda g: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(g, {}).get("here", 0)  # noqa: E731
        self.assertEqual((here("st"), here("bk")), (3, 0))
        with self.assertRaises(ApiError) as e:
            put(all=True, move=False)
        self.assertEqual(e.exception.code, "STORE_CLOSED", "its way out starts closed")
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "st", "open": True})
        kept = self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]
        self.assertEqual(put(ids=[kept[0]["id"]], move=False)["copied"], 1)
        self.assertEqual((here("st"), here("bk")), (3, 1), "a copy: still in the first store")
        self.assertEqual(put(all=True, move=False)["copied"], 3)
        self.assertEqual((here("st"), here("bk")), (3, 4))
        self.assertEqual(put(all=True, move=True)["moved"], 3)
        self.assertEqual((here("st"), here("bk")), (0, 7), "pulled: all in the backup")
        self.assertEqual(sorted(p["data"]["n"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/bk")["pieces"]),
                         sorted([kept[0]["data"]["n"], 1, 2, 3, 1, 2, 3]))

    def test_p15d_pull_or_copy_from_a_store_along_its_pipe_into_a_box(self):
        """Owner 12 Nov 2026: "ฉันอยากก๊อบงานจากกล่องเก็บของเอาไปใส่ 1.1 มันทำไม่ได้อะ" · "ทำไมนายไม่ทำให้มันดูด/ก๊อบโดยอิงจาก
        เส้นทางล่ะ": what a store keeps goes along its pipe (through a valve) to a box, waiting there for "▶" on that box
        only, with no run; the store's way out and the valve must be open; a copy stays kept."""
        t, name = "p15d", "เก็บไปกล่อง-p15d"
        f = flow([box("A", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("v", "valve", ["in"], ["out"], open=False),
                  box("C", requires=[t]), box("D", requires=[t])],
                 [edge("A", "out", "st", "in"), edge("st", "out", "v", "in"), edge("v", "out", "C", "in"), edge("st", "out", "D", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3)]))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        put = lambda node="st", to="C", **b: self.admin.json(  # noqa: E731
            "POST", f"/api/flows/{name}/stock/to-store", {"version_id": vid, "node": node, "store": to, **b})
        at = lambda n, k: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        self.assertEqual((at("st", "here"), at("C", "ready"), at("D", "ready")), (3, 0, 0), "kept: waits for nobody")
        with self.assertRaises(ApiError) as e:
            put(all=True, move=False)
        self.assertEqual(e.exception.code, "STORE_CLOSED")
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "st", "open": True})
        with self.assertRaises(ApiError) as e:
            put(all=True, move=False)
        self.assertEqual(e.exception.code, "VALVE_CLOSED", "the valve on the way to C is shut")
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v", "open": True})
        kept = self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]
        self.assertEqual(put(ids=[kept[0]["id"]], move=False)["copied"], 1)
        self.assertEqual((at("st", "here"), at("C", "ready"), at("D", "ready")), (3, 1, 0), "a copy: still kept, waits for C only")
        w = self.admin.json("GET", f"/api/flows/{name}/stock/C?waiting=1")["pieces"]
        self.assertEqual([(p["from"], p["data"]["n"]) for p in w], [("st", kept[0]["data"]["n"])])
        self.assertEqual(len(self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]), 3, "not listed as kept twice")
        self.assertEqual(put(all=True, move=True)["moved"], 3)
        self.assertEqual((at("st", "here"), at("C", "ready"), at("D", "ready")), (0, 4, 0), "pulled: gone from the store")
        # "▶" on D takes none of them; "▶" on C takes them all
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "D", "to": "D"}, "take": "first"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING")
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "C", "to": "C"}, "take": "first"})
        self.assertEqual(r["taken"], 4)
        self.wait(r["run_id"])
        self.assertEqual((at("C", "ready"), at("C", "here")), (0, 4))
        # what A makes goes into the store and waits for nobody behind it (▶ on A alone fills its store, item 115)
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 9}}],
                                                        "range": {"from": "A", "to": "A"}})["run_id"])
        self.assertEqual((at("A", "here"), at("st", "here"), at("C", "ready"), at("D", "ready")), (0, 1, 0, 0))
        with self.assertRaises(ApiError) as e:
            put(all=True, node="A", to="C", move=False)
        self.assertEqual(e.exception.code, "NOT_A_STORE", "a box's own pieces already wait for the box after it")

    def test_p15e_a_backup_box_keeps_a_copy_and_puts_it_back_where_it_sat(self):
        """Phase 7 item 163 (owner 19 Nov 2026: "กล่องเก็บของ ตอนนี้มันทำหลายหน้าที่เกิน … ฉันอยากเพิ่มกล่อง Backup มาต่างหาก ·
        เวลาจะแบ๊คอัพงานที่คา ก็แค่เลือกว่าจะ backup ไปกล่องไหน (โดยไม่ต้องต่อท่อ …) · เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ"):
        a 🗄 กล่อง Backup with no pipe takes a copy of what sits at a box or a store; the piece stays where it is; a piece
        is not kept twice; "↩ คืนที่เดิม" puts it back where it sat, and not while it still sits there; a run never takes
        a copy; a 📥 กล่องเก็บของ no longer puts anything back."""
        t, name = "p15e", "กล่องBackup-p15e"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("bk", "backup", [], [])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "st", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3)],
                                   range={"from": "A", "to": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n, k="here": self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        put = lambda node, **b: self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": node, "backup": "bk", **b})  # noqa: E731
        back = lambda **b: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "move": False, **b})  # noqa: E731
        self.assertEqual((at("A"), at("B", "ready"), at("st"), at("bk")), (3, 3, 3, 0))

        self.assertEqual(put("A", all=True), {"backed_up": 3, "already": 0, "backup": "bk"})
        self.assertEqual((at("A"), at("B", "ready"), at("bk")), (3, 3, 3), "a copy: A keeps its pieces for B")
        self.assertEqual(put("A", all=True)["already"], 3, "the same pieces are not kept twice")
        copies = self.admin.json("GET", f"/api/flows/{name}/stock/bk")["pieces"]
        self.assertEqual({(p["kind"], p["home"]["label"], p["home"]["port"]) for p in copies}, {("backup", "A", "out")})
        self.assertEqual(back(all=True), {"restored": 0, "already": 3, "stayed": 0, "drop_later": 0, "took_before": {}},
                         "still sitting at A: not put back twice")
        self.assertEqual({p["state"] for p in copies}, {"there"}, "item 185: told before pressing")
        self.assertEqual({tuple(p["waits_for"]) for p in copies}, {("B",)})

        # B takes them, the copies stay in the backup (no run takes a copy)
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})
        self.assertEqual(r["taken"], 3)
        self.wait(r["run_id"])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "all"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING", "the copies are not work waiting anywhere")
        self.assertEqual((at("A"), at("B", "ready"), at("bk")), (0, 0, 3))

        # back where it sat: finished at A, waiting for B again; the copy stays
        self.assertEqual(back(ids=[copies[0]["id"]])["restored"], 1)
        self.assertEqual((at("A"), at("B", "ready"), at("bk")), (1, 1, 3))
        at_a = self.admin.json("GET", f"/api/flows/{name}/stock/A")["pieces"]
        self.assertEqual([(p["kind"], p["data"]["n"]) for p in at_a], [("on", copies[0]["data"]["n"])])
        self.assertEqual(back(all=True), {"restored": 2, "already": 1, "stayed": 0, "drop_later": 0, "took_before": {"B": 2}},
                         "item 185: B took these after the backup, it gets them again, and it is said")
        self.assertEqual((at("A"), at("B", "ready"), at("bk")), (3, 3, 3))
        put_back = self.admin.json("GET", f"/api/flows/{name}/stock/A")["pieces"]
        self.assertEqual({(p["restored"]["from"], p["restored"]["by"]) for p in put_back}, {("bk", "หัวหน้า")}, "where from, by whom")

        # item 167 "คืนแล้วลบสำเนาในกล่อง Backup ทิ้ง" ticked · item 185: the copy goes only once the piece put back went
        # on; thrown away at A before that, the copy stays (20 Nov 2026: put back, deleted 11 s later, gone from both)
        pieces = lambda n: self.admin.json("GET", f"/api/flows/{name}/stock/{n}")["pieces"]  # noqa: E731
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})
        self.wait(r["run_id"])
        self.assertEqual((at("A"), at("bk")), (0, 3))
        self.assertEqual(back(ids=[copies[0]["id"]], move=True), {"restored": 1, "already": 0, "stayed": 0, "drop_later": 1, "took_before": {"B": 1}})
        self.assertEqual((at("A"), at("B", "ready"), at("bk")), (1, 1, 3), "back at A · the copy stays until B takes it")
        self.assertEqual({p["id"]: p["state"] for p in pieces("bk")}[copies[0]["id"]], "leaving")
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [pieces("A")[0]["id"]]})
        self.assertEqual((at("A"), at("bk")), (0, 3), "thrown away at A before it went on: the copy is still here")
        kept = {p["id"]: p for p in pieces("bk")}[copies[0]["id"]]
        self.assertEqual((kept["state"], kept.get("kept_back")), ("ready", True))
        self.assertEqual(back(ids=[copies[0]["id"]], move=True)["drop_later"], 1)
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})["run_id"])
        self.assertEqual((at("A"), at("bk")), (0, 2), "B took it: now the copy is gone")
        self.assertNotIn(copies[0]["id"], [p["id"] for p in pieces("bk")])
        self.assertEqual(back(all=True, move=True), {"restored": 2, "already": 0, "stayed": 0, "drop_later": 2, "took_before": {"B": 2}})
        self.assertEqual((at("A"), at("B", "ready"), at("bk")), (2, 2, 2), "the copies wait for B to take the pieces")
        self.assertEqual(put("A", all=True)["already"], 2, "a copy waiting to go still counts: not backed up twice")
        self.assertEqual(back(all=True, move=True), {"restored": 0, "already": 2, "stayed": 0, "drop_later": 0, "took_before": {}},
                         "still at A: not put back")

        # what a store keeps: backed up from the store, put back into the store
        self.assertEqual(put("st", all=True)["backed_up"], 3)
        self.wipe(name, "st")
        self.assertEqual(at("st"), 0)
        from_st = [p["id"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/bk")["pieces"] if p["home"]["label"] == "st"]
        self.assertEqual(back(ids=from_st)["restored"], 3)
        self.assertEqual({p["kind"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]}, {"kept"})
        self.assertEqual((at("st"), at("bk"), at("B", "ready")), (3, 5, 2), "kept in the store again, not on its way to B")

        def refused(call, code):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual(e.exception.code, code)
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": "A", "backup": "st", "all": True}),
                "NOT_A_BACKUP")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "st", "move": False, "all": True}),
                "NOT_A_BACKUP")
        refused(lambda: put("bk", all=True), "FROM_BACKUP")

        # A taken out of the flow: its copies stay in the backup, they cannot go back (said, not guessed)
        self.wipe(name, "A")
        f2 = flow([box("B", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("bk", "backup", [], [])], [])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f2)["version_id"]
        self.assertEqual(back(all=True), {"restored": 0, "already": 3, "stayed": 2, "drop_later": 0, "took_before": {}},
                         "st still has its pieces · A is gone (its two copies stayed: the pieces put back were thrown away)")
        self.assertEqual(at("bk"), 5)
        gone = [p for p in self.admin.json("GET", f"/api/flows/{name}/stock/bk")["pieces"] if "home" not in p]
        self.assertEqual(len(gone), 2)
        self.assertEqual({p.get("state") for p in gone}, {"gone"})

    def test_p122_a_wrong_or_missing_value_is_refused_not_guessed(self):
        """Phase 7 item 122 (owner 17 Nov 2026: "ออกแบบ API ให้ใช้ผิดได้ยาก"): the 📦 stock routes take a model
        (anvil/bodies.py). A list left out is no longer "all", the text "false" is no longer a move, an unknown key
        (a typo) is refused: each with a Thai line, and nothing moves. The team routes take the same models."""
        t, name = "p15i", "ใช้ผิดยาก-p15i"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("st", "store", ["in"], ["out"])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "st", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)],
                                   range={"from": "A", "to": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get("here", 0)  # noqa: E731
        before = (at("A"), at("st"))
        self.assertEqual(before, (2, 2), "A keeps its pieces for B, the store got a copy (item 115)")
        put = lambda b: self.admin.json("POST", f"/api/flows/{name}/stock/to-store", {"version_id": vid, "node": "A", "store": "st", **b})  # noqa: E731

        def refused(call, says):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"))
            self.assertIn(says, e.exception.body["detail"])
            self.assertTrue(e.exception.body["detail"].startswith("ค่าที่ส่งมาไม่ถูก"))

        refused(lambda: put({"move": True}), "ทั้งหมด (all: true)")  # no ids, no all: not "every piece"
        refused(lambda: put({"move": "false", "all": True}), "move: ต้องเป็น true หรือ false")
        refused(lambda: put({"all": True}), "move: ต้องระบุ")
        refused(lambda: put({"move": True, "all": True, "ids": ["x"]}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: put({"move": True, "all": False}), "all: ต้องเป็น true")
        refused(lambda: put({"move": True, "all": True, "idz": ["x"]}), "idz: ไม่รู้จักช่องนี้")
        refused(lambda: put({"move": True, "ids": []}), "ids: ต้องมีอย่างน้อยหนึ่งรายการ")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "move": False}),
                "ทั้งหมด (all: true)")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "all": True}),
                "move: ต้องระบุ")  # item 167: kept or thrown away is always said
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "all": True, "move": "true"}),
                "move: ต้องเป็น true หรือ false")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "store": "st", "move": False, "all": True}),
                "store: ไม่รู้จักช่องนี้")  # the old "↩ คืนกลับ" of a 📥 กล่องเก็บของ (item 163: only a backup box puts back)
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": "A", "all": True}),
                "backup: ต้องระบุ")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/delete", {}), "(node)")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": ["x"], "node": "A"}), "(node)")
        # item 185: all of a box only as the list showed it
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"node": "A"}), "seen")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": ["x"], "seen": "y"}), "seen")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/stock/order", {"ids": "x"}), "ids: ต้องเป็นรายการ")
        self.assertEqual((at("A"), at("st")), before, "nothing moved, nothing thrown away")
        self.assertEqual(put({"move": False, "all": True})["copied"], 2, "said out loud: every piece")

    def test_p124_the_risky_routes_refuse_a_wrong_or_missing_value(self):
        """Phase 7 item 124 (step 2 of item 122's plan): the routes that guessed the larger thing take a model now.
        A role left out or mistyped was "edit", the text "false" opened a valve, a missing inbox threw away every
        inbox, a missing run cleared every run's numbers, a missing "paused" paused a machine. Each is refused with
        a Thai line and nothing changes; said out loud, each still works."""
        name = "ใช้ผิดยาก-p124"
        f = flow([box("A", requires=["p124"]), gate("v", "valve", ["in"], ["out"])], [edge("A", "out", "v", "in")])
        self.admin.json("POST", f"/api/flows/{name}/publish", f)

        def refused(call, says):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"))
            self.assertIn(says, e.exception.body["detail"])

        post = lambda path, body=None: self.admin.json("POST", path, body)  # noqa: E731
        # 👥 a member: no role, a mistyped role, an unknown key; then the role picked
        m = Client(self.url).json("POST", "/api/members/request", {"name": "p124"}, headers={"X-Forwarded-For": "203.0.113.24"})
        mid = m["member_id"]
        refused(lambda: post(f"/api/members/{mid}/approve", {}), "role: ต้องระบุ")
        # "admin" is a right now (item 202, 🛡 แอดมิน): a word that is no right is still refused
        refused(lambda: post(f"/api/members/{mid}/approve", {"role": "boss"}), "role: ต้องเป็น")
        refused(lambda: post(f"/api/members/{mid}/approve", {"role": "edit", "rol": "view"}), "rol: ไม่รู้จักช่องนี้")
        mine = lambda: next(x for x in self.admin.json("GET", "/api/members")["members"] if x["member_id"] == mid)  # noqa: E731
        self.assertEqual(mine()["status"], "pending", "not let in by a guess")
        self.assertEqual(post(f"/api/members/{mid}/approve", {"role": "view"})["role"], "view")
        # 🚰 a valve: the text "false", a number, nothing
        refused(lambda: post("/api/valves", {"flow": name, "gate": "v", "open": "false"}), "open: ต้องเป็น true หรือ false")
        refused(lambda: post("/api/valves", {"flow": name, "gate": "v", "open": 0}), "open: ต้องเป็น true หรือ false")
        refused(lambda: post("/api/valves", {"flow": name, "gate": "v"}), "open: ต้องระบุ")
        self.assertEqual(self.admin.json("GET", f"/api/valves?flow={name}"), {}, "the valve was not touched")
        self.assertEqual(post("/api/valves", {"flow": name, "gate": "v", "open": False})["open"], False)
        # ⏹ a stop: no how, a mistyped how (the route and the queue both refuse)
        refused(lambda: post("/api/runs/r_none/stop", {}), "how: ต้องระบุ")
        refused(lambda: post("/api/runs/r_none/stop", {"how": "later"}), "how: ต้องเป็น")
        # 📥 throw away what waits: which inbox is said
        refused(lambda: post(f"/api/flows/{name}/inbox/clear", {}), "inbox: ต้องระบุ")
        refused(lambda: post(f"/api/flows/{name}/inbox/clear", {"inbox": ""}), "inbox: ห้ามว่าง")
        self.assertEqual(post(f"/api/flows/{name}/inbox/clear", {"inbox": "rx"})["thrown"], 0)
        # 📊 a box's numbers: one run or all, never both, never neither; bringing back is its own route
        refused(lambda: post(f"/api/flows/{name}/stats/A/clear", {}), "(all: true)")
        refused(lambda: post(f"/api/flows/{name}/stats/A/clear", {"run_id": "r1", "all": True}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: post(f"/api/flows/{name}/stats/A/clear", {"undo": True}), "undo: ไม่รู้จักช่องนี้")
        self.assertEqual(post(f"/api/flows/{name}/stats/A/clear", {"all": True})["cleared"], 0)
        self.assertEqual(post(f"/api/flows/{name}/stats/A/restore")["restored"], 0)
        # 🗑 delete for good: "every" said out loud, never by sending nothing
        refused(lambda: post(f"/api/flows/{name}/stats/A/purge", {}), "all: ต้องระบุ")
        refused(lambda: post(f"/api/flows/{name}/stats/A/purge", {"all": "true"}), "all:")
        self.assertEqual(post(f"/api/flows/{name}/stats/A/purge", {"all": True}), {"deleted": 0, "left": 0})
        # 🖥 a machine: paused is said
        refused(lambda: post("/api/workers/w_none/pause", {}), "paused: ต้องระบุ")
        refused(lambda: post("/api/workers/w_none/pause", {"paused": "true"}), "paused: ต้องเป็น true หรือ false")

    def test_p126_a_run_is_one_thing_and_an_empty_range_is_refused(self):
        """Phase 7 item 126 (step 3 of item 122's plan): POST /api/runs did four things picked by which key came
        ("stock", "release", "factories", or a plain run) and a range sent empty ran the whole factory. Now a route
        each, a body of one route is refused at another, and a range is whole or refused; nothing starts."""
        t, name = "p126", "รันอย่างเดียว-p126"
        f = flow([box("A", requires=[t]), box("B", requires=[t])], [edge("A", "out", "B", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        put = [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}]
        run = lambda b: self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": put, **b})  # noqa: E731

        def refused(call, says):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"), e.exception.body)
            self.assertIn(says, e.exception.body["detail"])

        refused(lambda: run({"range": {}}), "อย่างใดอย่างหนึ่ง")  # an empty range: not the whole factory
        refused(lambda: run({"range": {"boxes": []}}), "range.boxes: ต้องมีอย่างน้อยหนึ่งรายการ")
        refused(lambda: run({"range": {"from": "A"}}), "ทั้งกล่องแรก (from) และกล่องสุดท้าย (to)")
        refused(lambda: run({"range": {"from": "", "to": "B"}}), "range.from: ห้ามว่าง")
        refused(lambda: run({"range": {"from": "A", "to": "A", "boxes": ["A"]}}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: run({"stock": "A"}), "stock: ไม่รู้จักช่องนี้")  # ▶ on a box is /api/runs/box
        refused(lambda: run({"release": "st"}), "release: ไม่รู้จักช่องนี้")
        refused(lambda: run({"factories": [name]}), "factories: ไม่รู้จักช่องนี้")
        refused(lambda: run({"take": "everything"}), "take: ต้องเป็น first หรือ all")
        refused(lambda: run({"pick": ["x"]}), "(take)")
        refused(lambda: run({"inbox": "false"}), "inbox: ต้องเป็น true หรือ false")
        refused(lambda: run({"series": {"conc": 2, "rounds": 1}}), "series: ไม่รู้จักช่องนี้")  # the old form (phase 7 item 190)
        refused(lambda: run({"limits": {"at_once": 0, "feed": {"n": 1}}}), "limits.at_once")
        refused(lambda: run({"limits": {"at_once": 2}}), "limits.feed: ต้องระบุ")  # how many go in is said, never guessed
        refused(lambda: run({"limits": {"at_once": 2, "feed": {}}}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: run({"limits": {"at_once": 2, "feed": {"all": False}}}), "limits.feed.all")
        refused(lambda: run({"limits": {"at_once": 2, "feed": {"n": 1}, "how": "later"}}), "limits.how: ต้องเป็น finish หรือ now")
        refused(lambda: run({"limits": {"at_once": 2, "feed": {"n": 1}, "boxes": {"A": {}}}}), "ตั้งอย่างน้อย 1 ช่อง")
        # a box's "Input" is gone (phase 7 item 207): refused, never read as something else
        refused(lambda: run({"limits": {"at_once": 2, "feed": {"n": 1}, "boxes": {"A": {"take": 1}}}}), "take: ไม่รู้จักช่องนี้")
        refused(lambda: self.admin.json("POST", "/api/runs/group", {"version_id": vid, "factories": [name],
                                                                    "limits": {"at_once": 1, "feed": {"n": 1}, "boxes": {"A": {"good": 1}}}}),
                "โรงงานเดียว")
        refused(lambda: self.admin.json("POST", "/api/runs", {"inputs": put}), "version_id หรือ flow")
        refused(lambda: self.admin.json("POST", "/api/runs/box", {"version_id": vid}), "box: ต้องระบุ")
        refused(lambda: self.admin.json("POST", "/api/runs/group", {"version_id": vid, "factories": []}),
                "factories: ต้องมีอย่างน้อยหนึ่งรายการ")
        refused(lambda: self.admin.json("POST", "/api/runs/group", {"version_id": vid, "factories": [name], "range": {"from": "A", "to": "A"}}),
                "range: ไม่รู้จักช่องนี้")
        with self.assertRaises(ApiError) as e:  # a box the flow does not have: the queue refuses it, nothing starts
            self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "ไม่มีกล่องนี้"})
        self.assertEqual(e.exception.status, 422)
        self.assertNotEqual(e.exception.code, "BAD_REQUEST", "the form was right; the box is what is not there")
        self.assertEqual(self.db.factory(name).runs.count_documents({}), 0, "not one run started")
        self.workers(1, [t])
        r = run({"range": {"from": "A", "to": "A"}})
        self.assertEqual(self.wait(r["run_id"])["boxes"].get("B"), None, "said out loud: A alone")

    def test_p135_agents_panels_memory_and_clocks_refuse_a_wrong_body(self):
        """Phase 7 item 135 (step 5 of item 122's plan): {"all": "false"} emptied a memory bucket, {"active": "false"}
        turned the clocks on, {"force": "false"} started a paid AI run, a mistyped level became "กลาง", requires sent
        as one text became its letters, a flow_doc with no name was published under "". Each is refused in Thai now,
        and nothing happens."""
        from anvil.memory import ENTRIES
        t, name, bucket = "p135", "นาฬิกา-p135", "ถัง-p135"
        f = {**flow([gate("clk", "clock", [], ["tick"], every_minutes=60), box("C", requires=[t])],
                    [edge("clk", "tick", "C", "in")]), "name": name}
        self.admin.json("PUT", f"/api/flows/{name}", f)
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]

        def refused(call, says):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"), e.exception.body)
            self.assertIn(says, e.exception.body["detail"])

        # 🛢 memory: a bucket of two entries stays as it is
        self.admin.json("POST", "/api/memory", {"name": bucket})
        self.db.central[ENTRIES].insert_many([{"_id": f"p135-{i}", "bucket": bucket, "label": str(i)} for i in (1, 2)])
        forget = lambda b: self.admin.json("POST", f"/api/memory/{urllib.request.quote(bucket)}/delete", b)  # noqa: E731
        refused(lambda: forget({"all": "false"}), "all: ต้องเป็น true")
        refused(lambda: forget({"ids": ["p135-1"], "all": True}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: forget({}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: forget({"drop": True}), "drop: ไม่รู้จักช่องนี้")
        self.assertEqual(self.db.central[ENTRIES].count_documents({"bucket": bucket}), 2, "nothing was forgotten")
        self.assertEqual(forget({"ids": ["p135-1"]})["deleted"], 1)
        # ⏰ clocks: stay off, nothing published under ""
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/schedule", {"active": "false"}),
                "active: ต้องเป็น true หรือ false")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/schedule", {"active": False, "flow": f}), "(active: true)")
        self.assertFalse(self.admin.json("GET", f"/api/flows/{name}/schedule")["active"], "the clocks stayed off")
        refused(lambda: self.admin.json("POST", "/api/clocks/fire", {"gate": "clk", "flow_doc": f}), "ต้องมากับชื่อโรงงาน (flow)")
        refused(lambda: self.admin.json("POST", "/api/clocks/fire", {"gate": "clk", "version_id": vid, "flow": name}),
                "อย่างใดอย่างหนึ่ง")
        self.assertEqual(self.db.factory(name).runs.count_documents({}), 0, "no clock fired")
        # 🎛 panels: no AI run starts
        # a factory not made yet (this test run alone: no panel analysed before) has no runs
        runs = lambda: sum(f.runs.count_documents({}) for f in map(self.db.factory, ("วิเคราะห์แผง", "ปรับปรุงแผง")) if f is not None)  # noqa: E731
        before = runs()
        pbox = {"label": "x", "requires": [t], "executor": {"type": "agent", "provider": "codex", "agents_md": "# หน้าที่\nช่วย\n"}}
        refused(lambda: self.admin.json("POST", "/api/panels/improve", {"box": pbox, "controls": self.PANEL, "force": "false"}),
                "force: ต้องเป็น true หรือ false")
        refused(lambda: self.admin.json("POST", "/api/panels/analyze", {"box": pbox, "level": "กลาก"}),
                "level: ต้องเป็น น้อย, กลาง หรือ มาก")
        refused(lambda: self.admin.json("POST", "/api/panels/analyze", {"box": {**pbox, "requires": t}, "level": "กลาง"}),
                "box.requires: ต้องเป็นรายการ")
        refused(lambda: self.admin.json("POST", "/api/panels/analyze", {"box": pbox, "level": "กลาง", "existing": {"a": 1}}),
                "existing: ต้องเป็นรายการ")
        refused(lambda: self.admin.json("POST", "/api/panels/analyze", {"box": pbox, "level": "กลาง", "model": None}),
                "ห้ามส่ง null")
        self.assertEqual(runs(), before, "no AI run started")
        cref = self.put_json("แผง-p135.json", self.PANEL)
        refused(lambda: self.admin.json("POST", "/api/panels/build", {"agents_md": "#", "controls": cref, "values_doc": {},
                                                                      "with_text": "false"}), "with_text: ต้องเป็น true หรือ false")
        refused(lambda: self.admin.json("POST", "/api/panels/build", {"agents_md": "#", "controls": cref, "values": cref,
                                                                      "values_doc": {}, "with_text": True}), "อย่างใดอย่างหนึ่ง")
        refused(lambda: self.admin.json("POST", "/api/panels/fake", {"count": True}), "count: ต้องเป็นจำนวนเต็ม")
        # 🤖 the library: an over-long category is refused, not cut; null is not "leave it"
        d = {"type": "agent", "provider": "codex", "agents_md": "# x\n"}
        lib = f"/api/flows/{name}/agents"  # 📚 the factory's own library (item 203)
        refused(lambda: self.admin.json("POST", lib, {"name": "x", "category": "ก" * 81, "def": d}), "category: ยาวเกินไป")
        refused(lambda: self.admin.json("POST", lib, {"name": "x", "total": True, "def": d}), "total: ต้องเป็นจำนวนเต็ม")
        a = self.admin.json("POST", lib, {"name": "ผู้ช่วย-p135", "def": d})
        refused(lambda: self.admin.json("PUT", f"{lib}/{a['id']}", {"name": None}), "ส่ง null ไม่ได้")
        refused(lambda: self.admin.json("PUT", f"{lib}/{a['id']}", {}), "บอกสิ่งที่จะเปลี่ยน")
        self.assertEqual(self.admin.json("PUT", f"{lib}/{a['id']}", {"category": "หมวด-p135"})["name"], "ผู้ช่วย-p135")
        refused(lambda: self.admin.json("POST", f"{lib}/delete", {"all": True}), "ids: ต้องระบุ")
        # 📥 more than 5000 pieces at once: refused, not cut
        up = self.upload("p135.md", "หนึ่ง")
        refused(lambda: self.admin.json("POST", f"/api/flows/{name}/inbox/import",
                                        {"inbox": "ib", "pieces": [{"items": [up]}] * 5001}), "pieces: มีรายการมากเกินไป")
        self.admin.json("POST", f"{lib}/delete", {"ids": [a["id"]]})

    def test_p136_machines_joining_and_comments_refuse_a_wrong_body(self):
        """Phase 7 item 136 (the last family of item 122's plan): a fail with no "retryable" or the text "false" was
        tried again, a complete with no outputs finished the job empty and its pieces vanished, a mistyped os gave the
        Windows installer, {"open": "false"} opened the way in, {"action": "slots"} stopped this machine's worker, tags
        sent as one text became their letters. Each is refused in Thai and nothing changes; what every worker version
        sends still goes through."""
        t = "p136"

        def refused(call, says):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"), e.exception.body)
            self.assertIn(says, e.exception.body["detail"])

        join = {"X-Join-Token": JOIN}
        # 🖥 a machine joins: tags as one text are refused (no machine with the tags p, 1, 3, 0)
        refused(lambda: Client(self.url).json("POST", "/api/workers/register", {"name": "p136-letters", "tags": t},
                                              headers=join), "tags: ต้องเป็นรายการ")
        self.assertIsNone(self.db.workers.find_one({"name": "p136-letters"}))
        reg = Client(self.url).json("POST", "/api/workers/register", {"name": "p136-pc", "tags": [t], "slots": 1}, headers=join)
        w = Client(self.url, reg["key"])
        refused(lambda: w.json("POST", "/api/worker/claim", {"tags": t}), "tags: ต้องเป็นรายการ")
        run = self.start(flow([box("A", requires=[t])], []), [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}])
        job = w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # as a worker before 7 Nov 2026: tags only
        self.assertEqual(job["box"]["id"], "A")
        url = lambda op: f"/api/worker/jobs/{job['job_id']}/{op}"  # noqa: E731
        w.json("POST", url("heartbeat"), {"token": job["token"]})  # an older worker: no progress
        w.json("POST", url("heartbeat"), {"token": job["token"], "progress": {"model": None, "effort": None, "steps": 0,
                                                                              "last": None, "quiet": 2}})
        end = {"token": job["token"], "request_id": f"{job['job_id']}:1:p136"}
        refused(lambda: w.json("POST", url("fail"), {**end, "error": "boom"}), "retryable: ต้องระบุ")
        refused(lambda: w.json("POST", url("fail"), {**end, "error": "boom", "retryable": "false"}),
                "retryable: ต้องเป็น true หรือ false")
        refused(lambda: w.json("POST", url("complete"), end), "outputs: ต้องระบุ")
        mine = self.db.jobs.find_one({"_id": job["job_id"]})
        self.assertEqual((mine["status"], mine["attempt"]), ("CLAIMED", 1), "not tried again, not finished empty")
        w.json("POST", url("complete"), {**end, "outputs": {"out": [{"items": [], "data": {"n": 1}}]},
                                         "metrics": {"seconds": 1, "tokens": None}})
        self.assertEqual(self.wait(run, timeout=30)["jobs"], {"DONE": 1})
        # 👥 the installer: a mistyped os, or no sheet, is refused; the member's ticket stays as it was
        far = {"X-Forwarded-For": "203.0.113.130"}
        m = Client(self.url).json("POST", "/api/members/request", {"name": "p136"}, headers=far)
        key = {**far, "X-Member-Key": m["key"]}
        ticket = lambda: self.db.members.find_one({"_id": m["member_id"]})["ticket_hash"]  # noqa: E731
        before = ticket()
        refused(lambda: Client(self.url).json("POST", "/api/members/installer", {"server": self.url, "os": "mca", "sheet": False},
                                              headers=key), "os: ต้องเป็น windows หรือ mac")
        refused(lambda: Client(self.url).json("POST", "/api/members/installer", {"server": self.url, "os": "windows"},
                                              headers=key), "sheet: ต้องระบุ")
        self.assertEqual(ticket(), before, "no new ticket")
        # 🌐 the way in from other houses, 🖥 this machine's worker: untouched by the text "false" or the action "slots"
        gw, local = self.admin.json("GET", "/api/gateway"), self.admin.json("GET", "/api/workers")["local"]
        refused(lambda: self.admin.json("POST", "/api/gateway", {"open": "false"}), "open: ต้องเป็น true หรือ false")
        refused(lambda: self.admin.json("POST", "/api/gateway", {}), "open: ต้องระบุ")
        refused(lambda: self.admin.json("POST", "/api/local-worker", {"action": "slots", "slots": 3}),
                "action: ต้องเป็น start หรือ stop")
        refused(lambda: self.admin.json("POST", "/api/local-worker", {"action": "stop", "slots": 3}), "(action: start)")
        self.assertEqual(self.admin.json("GET", "/api/gateway"), gw, "the way in was not touched")
        self.assertEqual(self.admin.json("GET", "/api/workers")["local"], local, "this machine's worker was not touched")
        # 💬 a record on a request: a route each, a mistyped kind or an unknown key refused
        refused(lambda: self.admin.json("POST", "/api/comments/cr_none/answer", {"kind": "ful", "responder": "x", "text": "y"}),
                "kind: ต้องเป็น full, partial หรือ declined")
        refused(lambda: self.admin.json("POST", "/api/comments/cr_none/sent", {"channel": "อีเมล", "proof": "x"}),
                "proof: ไม่รู้จักช่องนี้")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/comments/cr_none/forget", {})
        self.assertEqual(e.exception.status, 404, "no such record")
        refused(lambda: self.admin.json("POST", "/api/read-test", {"box": {"label": "x", "executor": {"type": "agent"},
                                                                          "requires": t}}), "box.requires: ต้องเป็นรายการ")

    def test_p15g_waiting_pieces_no_more_at_once_than_asked(self):
        """Owner 13 Nov 2026 (phase 7 item 75): "ฉันตั้งค่าการรัน ว่า 1 session รัน 5 รอบ แต่พอกดรัน มันกลายเป็นรัน 5 session
        พร้อมๆกันอะ": "▶" on a box with pieces waiting, "รันพร้อมกัน 1" → one job at a time, the rest wait their turn."""
        ta, tb, name = "p15g-a", "p15g-b", "ทีละงาน-p15g"
        f = flow([box("A", requires=[ta]), box("B", requires=[tb])], [edge("A", "out", "B", "in")])
        self.workers(1, [ta])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3)],
                                   range={"from": "A", "to": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        reg = lambda n: Client(self.url).json("POST", "/api/workers/register", {"name": n, "tags": [tb], "slots": 5},  # noqa: E731
                                              headers={"X-Join-Token": JOIN})
        w1, w2 = Client(self.url, reg("p15g-1")["key"]), Client(self.url, reg("p15g-2")["key"])
        at_b = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get("B", {}).get("ready", 0)  # noqa: E731
        lim = lambda **k: {"at_once": 1, "how": "finish", **k}  # noqa: E731
        go = lambda **k: self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"},  # noqa: E731
                                                               "take": "first", "limits": lim(**k)})
        finish = lambda w, job: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete",  # noqa: E731
                                       {"token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {}}]}})
        # 1 at once, 2 in: 2 of the 3 pieces, one at a time (the second goes in when the first is done); the third stays
        r = go(feed={"n": 2})
        self.assertEqual(r["taken"], 1, "no more than the run works on at once (phase 7 item 190)")
        self.assertEqual(at_b(), 2, "the rest stay where they wait")
        done = []
        for _ in range(2):
            job = w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"]
            self.assertIsNotNone(job)
            self.assertIsNone(w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"], "one at a time")
            self.assertIsNone(w2.json("POST", "/api/worker/claim", {"tags": [tb]})["job"], "not on another machine either")
            finish(w1, job)
            done.append(job["job_id"])
        self.assertEqual(len(set(done)), 2)
        self.assertEqual(at_b(), 1, "2 in all: the third still waits")
        st = self.wait(r["run_id"])
        self.assertEqual(st["state"], "finished")
        self.assertTrue(st["series"]["waiting"])
        # a stop target holds too: all of them ("ทั้งหมดที่คา"), stop at 1 result; what was not taken yet waits for later
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (4, 5)], range={"from": "A", "to": "A"}))
        r = go(feed={"all": True}, stop={"results": 1})
        self.assertEqual(r["taken"], 1)
        finish(w1, w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"])
        st = self.admin.json("GET", f"/api/runs/{r['run_id']}")
        self.assertIn("Output ครบ 1", st["stop"]["why"])
        self.assertIsNone(w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"], "stopped: nothing new starts")
        self.assertNotIn("HELD", st["jobs"], "nothing else went in: it still waits at B")
        self.assertEqual(at_b(), 2)
        # without the setting ("▶ ทำต่อ" on the box) they all go at once, as before, the stopped ones too
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})
        self.assertEqual(r["taken"], 2)
        self.assertIsNotNone(w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"])
        self.assertIsNotNone(w2.json("POST", "/api/worker/claim", {"tags": [tb]})["job"])
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")

    def test_p15g2_a_one_at_a_time_box_does_not_take_the_runs_room(self):
        """Phase 7 item 263, owner 5 Dec 2026 (เฝ้า 1 · ▶ 4.1ก + 4.1ข, ทำต่อของที่คา, Session 5): "กล่องแรกมันจะทำทีละ1 session
        (ซึ่งถูกต้อง) แต่กล่อง2มันควรจะทำ 1-4 session … งานที่คาอยู่กล่องที่ 2 มันจะหยิบมาทำทีละ 1 session เท่านั้น".
        A box that works one at a time (concurrency 1) gets no more of what waits than it can work on: the run's room
        goes to the box after it, not to jobs queued behind the one at work."""
        ts, ta, tb, name = "p15g2-s", "p15g2-a", "p15g2-b", "ทีละงานไม่กินช่อง-p15g2"
        f = flow([box("S", ins=(), requires=[ts]), box("A", requires=[ta], concurrency=1), box("B", requires=[tb])],
                 [edge("S", "out", "A", "in"), edge("A", "out", "B", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        reg = lambda n, t: Client(self.url, Client(self.url).json(  # noqa: E731
            "POST", "/api/workers/register", {"name": n, "tags": [t], "slots": 10}, headers={"X-Join-Token": JOIN})["key"])
        ws, wa = reg("p15g2-s", ts), reg("p15g2-a", ta)
        finish = lambda w, job, n=1: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"i": i}} for i in range(n)]}})
        # 10 pieces wait in front of A (S made them first: they are the oldest), then 4 in front of B (A did 4 of them)
        fdb = self.db.factory(name)
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "S", "port": ""}], "range": {"from": "S", "to": "S"}})
        finish(ws, ws.json("POST", "/api/worker/claim", {"tags": [ts]})["job"], 14)
        self.wait(r["run_id"])
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "A", "to": "A"}, "take": "first",
                                                  "limits": {"at_once": 1, "feed": {"n": 4}, "how": "finish"}})
        for _ in range(4):
            finish(wa, wa.json("POST", "/api/worker/claim", {"tags": [ta]})["job"])
        self.wait(r["run_id"])
        at = lambda b: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(b, {}).get("ready", 0)  # noqa: E731
        self.assertEqual((at("A"), at("B")), (10, 4))
        # ▶ A + B, what waits, Session 5: A works on 1, B on 4 (before: 5 into A, 4 of them queued behind the one at work)
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"boxes": ["A", "B"], "label": "สองกล่อง"},
                                                  "take": "first", "limits": {"at_once": 5, "feed": {"all": True}, "how": "finish"}})
        going = lambda b: fdb.jobs.count_documents({"run_id": r["run_id"], "box": b, "status": {"$in": ["READY", "CLAIMED"]}})  # noqa: E731
        self.assertEqual((going("A"), going("B")), (1, 4), "A one at a time, the rest of the room to B")
        self.assertEqual((at("A"), at("B")), (9, 0))
        # A's job done: its piece goes on to B in the run (B 5 = the room is full, A waits); a B job done: the room
        # goes to A first, still one at a time
        finish(wa, wa.json("POST", "/api/worker/claim", {"tags": [ta]})["job"])
        self.assertEqual((going("A"), going("B"), at("A")), (0, 5, 9))
        wb = reg("p15g2-b", tb)
        finish(wb, wb.json("POST", "/api/worker/claim", {"tags": [tb]})["job"])
        self.assertEqual((going("A"), going("B"), at("A")), (1, 4, 8))
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")

    def test_p15h_runs_that_wait_share_what_comes_to_their_box(self):
        """Phase 7 item 172 ("pc2 ตั้งให้รันกล่อง 4 5 6 เป็นเวลา 60นาที มันก็จะรัน 4 5 6 "รอ" ได้"): two runs wait at B, each
        taking 1 at a time. A's pieces, finished by another run later, go into them as they come, each piece once; a run
        that reaches its target takes no more; one whose machines are all off takes nothing until one is on."""
        from datetime import datetime, timedelta, timezone
        ta, tb, name = "p15h-a", "p15h-b", "รอรับงาน-p15h"
        f = flow([box("A", requires=[ta]), box("B", requires=[tb])], [edge("A", "out", "B", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        reg = lambda n: Client(self.url).json("POST", "/api/workers/register", {"name": n, "tags": [tb], "slots": 5},  # noqa: E731
                                              headers={"X-Join-Token": JOIN})
        r1, r3 = reg("p15h-1"), reg("p15h-3")
        w1 = Client(self.url, r1["key"])
        at_b = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get("B", {}).get("ready", 0)  # noqa: E731
        wait = lambda targets, **k: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first", "wait": True,
            "limits": {"at_once": 1, "feed": {"all": True}, "stop": targets, "how": "finish"}, **k})
        st = lambda r: self.admin.json("GET", f"/api/runs/{r['run_id']}")  # noqa: E731
        jobs_of = lambda r: list(self.db.jobs.find({"run_id": r["run_id"]}))  # noqa: E731
        finish = lambda job: w1.json("POST", f"/api/worker/jobs/{job['job_id']}/complete",  # noqa: E731
                                     {"token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"done": 1}}]}})

        def soon(check, what, timeout=15):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if check():
                    return
                time.sleep(0.2)
            self.fail(what)

        # what is refused: no stop target (it would wait for ever), new pieces with it, no box
        for bad, say in (({}, "เงื่อนไขหยุด"), ({"results": 1}, "ใส่ของใหม่")):
            with self.assertRaises(ApiError) as e:
                body = {"version_id": vid, "inputs": [{"box": "B", "port": "in", "data": {"text": "x"}}] if say == "ใส่ของใหม่" else [],
                        "range": {"from": "B", "to": "B"}, "take": "first", "wait": True,
                        "limits": {"at_once": 1, "feed": {"all": True}, "stop": bad, "how": "finish"}}
                self.admin.json("POST", "/api/runs", body)
            self.assertEqual(e.exception.status, 422)
            self.assertIn(say, str(e.exception.body))
        # nothing waits yet: not refused, the runs wait
        one, two = wait({"results": 1}), wait({"results": 5})
        self.assertEqual((one["taken"], two["taken"]), (0, 0))
        for r in (one, two):
            s = st(r)
            self.assertEqual(s["state"], "waiting")
            self.assertTrue(s["series"]["wait"])
        # three pieces finished at A by another run (another machine): one each, the third waits for room
        self.workers(1, [ta])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3)],
                                   range={"from": "A", "to": "A"}))
        soon(lambda: len(jobs_of(one)) == 1 and len(jobs_of(two)) == 1, "each run that waits took one piece")
        self.assertEqual(at_b(), 1, "no more than each has room for: the third still waits")
        # one's job done: it reached its target (1 result), so it stops and the third stays for two
        # (whichever of the two jobs is claimed first, the third ends up in two: one stops at 1 result)
        for _ in range(2):
            job = w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"]
            self.assertIsNotNone(job)
            finish(job)
        soon(lambda: len(jobs_of(two)) == 2, "the third went into the run with room")
        s1 = st(one)
        self.assertIn("Output ครบ 1", s1["stop"]["why"])
        self.assertEqual(len(jobs_of(one)), 1, "a run that reached its target takes no more")
        third = w1.json("POST", "/api/worker/claim", {"tags": [tb]})["job"]
        self.assertEqual(third["run_id"], two["run_id"])
        finish(third)
        self.assertEqual(at_b(), 0)
        # each piece once: three B jobs, from three different pieces of A
        took = [pid for r in (one, two) for j in jobs_of(r) for ids in j["inputs"].values() for pid in ids]
        src = {self.db.packets.find_one({"_id": p})["from_stock"] for p in took}
        self.assertEqual((len(took), len(src)), (3, 3))
        soon(lambda: st(two)["state"] == "waiting", "two waits again when it has nothing to do")
        self.admin.json("POST", f"/api/runs/{two['run_id']}/stop", {"how": "finish"})
        self.assertEqual(st(two)["state"], "stopped")

        # a run whose machine is off takes nothing; once the machine is on it takes what waits
        self.db.workers.update_one({"_id": r3["worker_id"]}, {"$set": {"last_seen": datetime.now(timezone.utc) - timedelta(minutes=5)}})
        three = wait({"results": 1}, workers=[r3["worker_id"]])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 4}}], range={"from": "A", "to": "A"}))
        time.sleep(2)
        self.assertEqual(len(jobs_of(three)), 0, "its machine is off: the piece waits for a machine that is on")
        self.assertEqual(at_b(), 1)
        self.db.workers.update_one({"_id": r3["worker_id"]}, {"$set": {"last_seen": datetime.now(timezone.utc)}})
        soon(lambda: len(jobs_of(three)) == 1, "its machine is on: the timer gives it the piece")
        self.admin.json("POST", f"/api/runs/{three['run_id']}/cancel")

    def test_p15j_limits_one_rule_and_the_rows_of_the_boxes(self):
        """Phase 7 item 190 (owner 22 Nov 2026: "กล่อง1รัน 20 เลย … พอกล่อง1มีงานออกมา 5ชิ้น จะกลายเป็นกล่อง 1 15 session กล่อง 2
        5 session" · "ให้มันเป็นไปในทางเดียวกัน ไม่ใช่ตัดผ้าแปะๆ" · "3 ระบบนี้มันตั้งค่าแยกกันได้"). A → B → C, pieces waiting
        for A. "พร้อมกัน 3" is jobs of the run, all boxes together: a job of A that ends leaves its place to what it sent
        to B, and A takes a new piece only once the run has room. Then the rows of the boxes: B no more than 1 at once
        and on until 2 pieces sent on (a job that fails does not count), C on until 1 sent on (a box's "take" is gone
        since item 207); what comes to a full box waits in front of it, nothing lost."""
        ts, ta, tb, tc, name = "p15j-s", "p15j-a", "p15j-b", "p15j-c", "เพดาน-p15j"
        f = flow([box("S", requires=[ts]), box("A", requires=[ta]), box("B", requires=[tb]), box("C", requires=[tc])],
                 [edge("S", "out", "A", "in"), edge("A", "out", "B", "in"), edge("B", "out", "C", "in")])
        self.workers(1, [ts])
        made = lambda n: self.wait(self.start_named(name, f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}}  # noqa: E731
                                                              for i in range(n)], range={"from": "S", "to": "S"}))
        made(5)
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        fdb = self.db.factory(name)
        reg = lambda t: Client(self.url, Client(self.url).json("POST", "/api/workers/register",  # noqa: E731
                                                              {"name": t, "tags": [t], "slots": 20}, headers={"X-Join-Token": JOIN})["key"])
        w = {t: reg(t) for t in (ta, tb, tc)}
        claim = lambda t: w[t].json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        done = lambda t, job, n=1: w[t].json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": k}} for k in range(n)]}})
        broke = lambda t, job: w[t].json("POST", f"/api/worker/jobs/{job['job_id']}/fail", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "error": "พังตั้งใจ", "retryable": False})
        going = lambda rid, b=None: fdb.jobs.count_documents({"run_id": rid, "status": {"$in": ["READY", "CLAIMED"]},  # noqa: E731
                                                              **({"box": b} if b else {})})
        stock = lambda b: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(b, {}).get("ready", 0)  # noqa: E731
        go = lambda limits: self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "first",  # noqa: E731
                                                                  "range": {"from": "A", "to": "C"}, "limits": limits})

        # one rule: 3 at once, 4 pieces in
        r = go({"at_once": 3, "feed": {"n": 4}})
        rid = r["run_id"]
        self.assertEqual((r["taken"], going(rid, "A")), (3, 3), "no more than the run works on at once")
        done(ta, claim(ta))
        self.assertEqual((going(rid, "A"), going(rid, "B")), (2, 1), "A's place went to what it sent to B, A took nothing new")
        self.assertEqual(stock("A"), 2)
        done(tb, claim(tb))
        self.assertEqual((going(rid, "A"), going(rid, "C")), (2, 1))
        done(tc, claim(tc))
        self.assertEqual(going(rid, "A"), 3, "the run had room: A took the 4th piece")
        self.assertEqual(stock("A"), 1, "4 in all: the 5th still waits")
        while going(rid):  # the rest, the furthest along first
            for t in (tc, tb, ta):
                if (job := claim(t)):
                    done(t, job)
        st = self.wait(rid, timeout=30)
        self.assertEqual((st["state"], st["series"]["taken"], st["series"]["pieces"]), ("finished", 4, 4))
        self.assertEqual(st["jobs"], {"DONE": 12})

        # the rows of the boxes: B 1 at once and on until 2 sent on, C on until 1 sent on
        made(5)  # 6 wait for A now
        r = go({"at_once": 10, "feed": {"all": True}, "boxes": {"B": {"at_once": 1, "good": 2}, "C": {"good": 1}}})
        rid = r["run_id"]
        self.assertEqual(r["taken"], 6)
        for _ in range(6):
            done(ta, claim(ta))
        self.assertEqual(going(rid, "B"), 2, "B never starts more than it still needs for 2")
        self.assertEqual(stock("B"), 4, "the other 4 wait in front of B")
        first = claim(tb)
        self.assertIsNotNone(first)
        self.assertIsNone(claim(tb), "B: 1 at once")
        broke(tb, first)
        self.assertEqual((going(rid, "B"), stock("B")), (2, 3), "a job that failed does not count: B took one more")
        done(tb, claim(tb))
        self.assertEqual(going(rid, "C"), 1)
        done(tb, claim(tb))
        self.assertEqual((going(rid, "B"), stock("B")), (0, 3), "2 sent on: B takes no more")
        self.assertEqual((going(rid, "C"), stock("C")), (1, 1), "C needs 1: the second waits in front of it")
        done(tc, claim(tc))
        st = self.wait(rid, timeout=30)
        self.assertEqual(st["state"], "finished")
        rows = st["series"]["boxes"]
        self.assertEqual((rows["B"]["made"], rows["B"]["good"], rows["B"]["at_once"]), (2, 2, 1))
        self.assertEqual((rows["C"]["started"], rows["C"]["made"], rows["C"]["good"]), (1, 1, 1))
        # what waited at a full box is taken by a later run, as anything waiting
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "first", "range": {"from": "B", "to": "B"}})
        self.assertEqual(r["taken"], 3)
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")

    def test_p15n_a_first_box_does_its_own_work_until_its_good(self):
        """Phase 7 item 197 (owner 27 Nov 2026: "ถ้ามันคือสถาณีแรก … มันไม่ต้องรองานอะไรเลย … หน้าที่ข้องมันคือ ทำงานของตัวเอง
        ให้ครบ3" · "ให้ดูว่ามี input ไหม"). S has no input port and "ได้ผลครบ 3": after one job it starts another of its
        own, one at a time, each told how many are still wanted, until 3 went on; the set is done only then. A first box
        whose jobs send nothing twice in a row stops (gave_up), and a box with an input is never started again."""
        t, name = "p15n", "กล่องแรกทำเอง-p15n"
        f = flow([box("S", ins=(), requires=[t]), box("A", requires=[t])], [edge("S", "out", "A", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        fdb = self.db.factory(name)
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])
        claim = lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        done = lambda job, n: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": k}} for k in range(n)]}})
        going = lambda rid: fdb.jobs.count_documents({"run_id": rid, "box": "S", "status": {"$in": ["READY", "CLAIMED"]}})  # noqa: E731
        go = lambda: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": [{"box": "S", "port": ""}], "range": {"from": "S", "to": "S"},
            "limits": {"at_once": 10, "feed": {"n": 1}, "boxes": {"S": {"good": 3}}, "how": "finish"}})

        rid = go()["run_id"]
        wants = []
        for n in (1, 0, 2):
            self.assertEqual(going(rid), 1, "one job of S at a time")
            job = claim()
            wants.append(job.get("want"))
            done(job, n)
        self.assertEqual(wants, [3, 2, 2], "each job is told how many pieces are still wanted")
        self.assertIsNone(claim(), "3 went on: S starts no more")
        st = self.wait(rid, timeout=30)
        self.assertEqual((st["state"], st["series"]["finished"], st["series"]["total"]), ("finished", 1, 1))
        row = st["series"]["boxes"]["S"]
        self.assertEqual((row["started"], row["made"]), (3, 3))
        self.assertNotIn("gave_up", row)

        # nothing twice in a row: S stops trying, the run ends
        rid = go()["run_id"]
        done(claim(), 0)
        done(claim(), 0)
        self.assertIsNone(claim())
        st = self.wait(rid, timeout=30)
        row = st["series"]["boxes"]["S"]
        self.assertEqual((st["state"], row["started"], row["made"], row["gave_up"]), ("finished", 2, 0, 2))

        # a box with an input port waits for work: "ได้ผลครบ" never starts it on its own
        rid = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "S", "port": ""}],
                                                    "range": {"from": "S", "to": "S"}})["run_id"]
        done(claim(), 1)  # its piece waits in front of A
        self.wait(rid, timeout=30)
        waiting = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]["A"]["ready"]
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "first", "range": {"from": "A", "to": "A"},
                                                  "limits": {"at_once": 10, "feed": {"all": True}, "boxes": {"A": {"good": 3}}}})
        jobs = []
        while (job := claim()):
            jobs.append(job)
            done(job, 0)  # sent nothing: a box with an input waits for work, it is not started again on its own
        self.assertTrue(0 < len(jobs) <= waiting, "A works only on the pieces that wait for it")
        self.assertTrue(all(j.get("want") is None for j in jobs), "only a first box is told how many")
        self.assertEqual(self.wait(r["run_id"], timeout=30)["state"], "finished")

    def test_p15p_the_runs_output_keeps_a_first_box_going_and_counts_what_is_sent_on(self):
        """Phase 7 item 209 (owner 29 Nov 2026 ran group v2 of เฝ้า 1, Session 1 · Output 5: "มันดันได้แค่ 1 output แล้ว
        หยุดทันทีเลย"). S has no input port and no "ได้ผลครบ" of its own; the run's Output is 3 and its work leaves by a
        send gate to another factory. What was sent counts as Output; S does its own work again, one job at a time,
        not told a number, until 3 went out; A (it has an input) only works on what comes. Two jobs of S in a row that
        send nothing and it stops. Without an Output, S works once as before."""
        t, name, other = "p15p", "กล่องแรกตามOutput-p15p", "กล่องแรกตามOutput-รับ-p15p"
        self.admin.json("POST", f"/api/flows/{other}/publish", {**flow([gate("ib", "receive", [], ["out"]), box("B", requires=[t])],
                                                                      [edge("ib", "out", "B", "in")]), "name": other})
        f = flow([box("S", ins=(), requires=[t]), box("A", requires=[t]), gate("G", "send", ["in"], [], factory=other, inbox="ib")],
                 [edge("S", "out", "A", "in"), edge("A", "out", "G", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])
        claim = lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        done = lambda job, n: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": k}} for k in range(n)]}})
        go = lambda stop: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": [{"box": "S", "port": ""}],
            "limits": {"at_once": 1, "feed": {"n": 1}, "stop": stop, "how": "finish"}})["run_id"]

        rid = go({"results": 3})
        boxes = []
        while (job := claim()):
            boxes.append(job["box"]["id"])
            self.assertIsNone(job.get("want"), "the run's Output is not told to the box")
            done(job, 1)
        self.assertEqual(boxes, ["S", "A"] * 3, "S again only after what it made went out (Session 1), and 3 times")
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertIn("Output ครบ 3 ชิ้น", st["stop"]["why"])
        self.assertEqual((st["series"]["results"], st["results"], st["sent"]), (3, 0, 3), "3 sent on = Output 3 · none kept here")

        # S sends nothing twice in a row: it stops, the run ends short of its Output
        rid = go({"results": 3})
        done(claim(), 0)
        done(claim(), 0)
        self.assertIsNone(claim())
        st = self.wait(rid, timeout=30)
        self.assertEqual((st["state"], st["series"]["results"]), ("finished", 0))

        # no Output set: S works once, as before
        rid = go({"tokens": 10**9})
        boxes = []
        while (job := claim()):
            boxes.append(job["box"]["id"])
            done(job, 1)
        self.assertEqual(boxes, ["S", "A"])
        self.assertEqual(self.wait(rid, timeout=30)["state"], "finished")

    def test_p15q_what_leaves_a_group_is_its_output(self):
        """Phase 7 item 232 (owner 30 Nov 2026 ran group "1 · นักเจาะข่าว 11 หมวด" of เฝ้า 3, Output 1, 1 at once: "มัน
        พยายามจะรัน กล่องละ 1 output" · the first job's work went on to 2.1 outside the group, the run stayed at Output
        0 and took the next waiting piece, and the next). Pieces wait for A1 and A2 of a group; A1/A2 → N outside it,
        their ⚠ ทางงานพัง "hold" → H outside it. A piece out by "hold" is not Output; the next one out to N is, and the
        run stops at Output 1 with the other pieces still waiting where they were."""
        t, name = "p15q", "Outputของกรุ๊ป-p15q"
        f = flow([box("S1", requires=[t]), box("S2", requires=[t]),
                  *[box(a, requires=[t], outs=("out", "hold"), on_fail="hold") for a in ("A1", "A2")],
                  box("N", requires=[t]), box("H", requires=[t])],
                 [edge("S1", "out", "A1", "in"), edge("S2", "out", "A2", "in"),
                  *[e for a in ("A1", "A2") for e in (edge(a, "out", "N", "in"), edge(a, "hold", "H", "in"))]])
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])
        claim = lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        done = lambda job, port: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {port: [{"items": [], "data": {"k": 1}}]}})
        seed = self.start_named(name, f, [{"box": b, "port": "in", "blank": True, "data": {"n": i}} for b in ("S1", "S2") for i in (1, 2)],
                                range={"boxes": ["S1", "S2"], "label": "ต้นทาง"})
        while (job := claim()):
            done(job, "out")
        self.wait(seed, timeout=30)
        at = lambda b: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(b, {}).get("ready", 0)  # noqa: E731
        self.assertEqual((at("A1"), at("A2")), (2, 2))
        vid = self.db.runs.find_one({"_id": seed})["version_id"]
        rid = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"boxes": ["A1", "A2"], "label": "กรุ๊ป"},
                                                    "take": "first", "limits": {"at_once": 1, "feed": {"all": True},
                                                                                "stop": {"results": 1}, "how": "finish"}})["run_id"]
        done(claim(), "hold")  # it gave up / held: out of the group by ⚠ ทางงานพัง, not Output
        st = self.admin.json("GET", f"/api/runs/{rid}")
        self.assertNotIn("stop", st)
        self.assertEqual((st["series"]["results"], st["range"]["out_of_range"], st["range"]["ended"]), (0, 1, 0))
        done(claim(), "out")  # out of the group to N: Output 1
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertIn("Output ครบ 1", st["stop"]["why"])
        self.assertEqual((st["series"]["results"], st["range"]["ended"]), (1, 1))
        self.assertIsNone(claim(), "stopped: no third piece taken")
        self.assertEqual(at("A1") + at("A2"), 2, "the other two still wait in the group")
        self.assertEqual((at("N"), at("H")), (1, 1), "what left it waits for N / H")

    def test_p15q2_a_piece_sent_down_two_pipes_is_one_output(self):
        """Phase 7 item 259 (owner 4 Dec 2026 ran group "เฝ้าคู่แข่ง v2 ryt9" with Output 10 and got 5: "เหมือนมันนับ
        output แบบรายกล่อง อันนี้น่าจะบัค" · its 1.4 sends each card to the team's lane and to the v2 valve). Group S → A;
        A's out has two pipes, to N1 and N2 outside the group. Output 2: S works again until two pieces left, though each
        left by both pipes (4 ends). Then a job of A that sends two pieces with no files, only data: that is Output 2."""
        t, name = "p15q2", "Outputสองท่อ-p15q2"
        f = flow([box("S", ins=(), requires=[t]), box("A", requires=[t]), box("N1", requires=[t]), box("N2", requires=[t])],
                 [edge("S", "out", "A", "in"), edge("A", "out", "N1", "in"), edge("A", "out", "N2", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])
        claim = lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        done = lambda job, n: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": k}} for k in range(n)]}})
        go = lambda: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": [{"box": "S", "port": ""}], "range": {"boxes": ["S", "A"], "label": "กรุ๊ป"},
            "limits": {"at_once": 1, "feed": {"n": 1}, "stop": {"results": 2}, "how": "finish"}})["run_id"]

        rid = go()
        boxes = []
        while (job := claim()):
            boxes.append(job["box"]["id"])
            done(job, 1)
        self.assertEqual(boxes, ["S", "A"] * 2, "two stories, not one counted by both its pipes")
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertIn("Output ครบ 2 ชิ้น", st["stop"]["why"])
        self.assertEqual((st["series"]["results"], st["range"]["ended"]), (2, 4), "4 ends (2 pipes each) = Output 2")

        rid = go()
        job = claim()
        self.assertEqual(job["box"]["id"], "S")
        done(job, 1)
        job = claim()
        self.assertEqual(job["box"]["id"], "A")
        done(job, 2)  # two pieces of one job, same trace, no files: two pieces of Output, not one
        self.assertIsNone(claim(), "Output 2 already: S is not started again")
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertEqual((st["series"]["results"], st["range"]["ended"]), (2, 4))

    def test_p15q3_one_at_a_time_counts_every_run_and_version(self):
        """Phase 7 item 260 (owner 4 Dec 2026: "กล่องนี้รันทีละ 1 เสมอ แม้ว่าจะตั้งค่ารันยังไงก็ตาม"): a box set to "ไม่เกิน 1
        งาน" works on one job at a time over every run, also a run started after the flow was edited (another version:
        until now each version had a count of its own, and 4.1 คัดข่าว could work on two). The second job waits until
        the first is done, then goes."""
        t, name = "p15q3", "ทีละหนึ่ง-p15q3"
        one = [{"box": "A", "port": "in", "data": {"k": 1}}]
        start = lambda label: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": self.admin.json("POST", f"/api/flows/{name}/publish",
                                          flow([box("A", requires=[t], concurrency=1, label=label)], []))["version_id"],
            "inputs": one})["run_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])
        claim = lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        r1 = start("A")
        r2 = start("A แก้ชื่อ")  # the flow edited: a new version
        self.assertNotEqual(self.db.runs.find_one({"_id": r1})["version_id"], self.db.runs.find_one({"_id": r2})["version_id"])
        first = claim()
        self.assertIsNotNone(first)
        self.assertIsNone(claim(), "the other run's job of A waits: one at a time over both runs")
        w.json("POST", f"/api/worker/jobs/{first['job_id']}/complete", {
            "token": first["token"], "request_id": first["job_id"], "outputs": {"out": [{"items": [], "data": {"k": 1}}]}})
        second = claim()
        self.assertIsNotNone(second, "the first one done: the second goes")
        self.assertNotEqual(first["run_id"], second["run_id"])
        w.json("POST", f"/api/worker/jobs/{second['job_id']}/complete", {
            "token": second["token"], "request_id": second["job_id"], "outputs": {"out": [{"items": [], "data": {"k": 1}}]}})
        for rid in (r1, r2):
            self.assertEqual(self.wait(rid, timeout=30)["jobs"], {"DONE": 1})
        self.assertEqual(self.db.box_counters.find_one({"_id": "box:A"})["running"], 0, "the count is given back")

    def test_p15r_stop_when_this_many_jobs_failed(self):
        """Phase 7 item 233 (owner 30 Nov 2026: ""หยุดรันเมื่อมีงานพัง" ใส่จำนวน เช่น พัง 10 จะหยุดรัน" → "ติ๊กก่อนจึง
        หยุด"). Stop target failed 2, one at a time: a try that fails and goes again is not counted, a job that gives up
        is; the second one stops the run ("งานพังครบ 2 งาน") and the piece not started yet is held. "ส่งซ้ำ" with no
        stop target at all is refused (with this one alone it was too, until item 239)."""
        t, name = "p15r", "หยุดเมื่องานพัง-p15r"
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", flow([box("A", requires=[t])], []))["version_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])

        def claim(timeout=15):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if (job := w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]):
                    return job
                time.sleep(0.3)
            return None
        done = lambda job: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": 1}}]}})
        broke = lambda job, again: w.json("POST", f"/api/worker/jobs/{job['job_id']}/fail", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "error": "พังตั้งใจ", "retryable": again})
        run = lambda stop, feed: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "max_attempts": 2, "inputs": [{"box": "A", "port": "in", "data": {"text": f"ข่าว {i}"}} for i in range(4)],
            "limits": {"at_once": 1, "feed": feed, "stop": stop, "how": "finish"}})

        with self.assertRaises(ApiError) as e:
            run({}, {"all": True})
        self.assertEqual(e.exception.code, "SERIES_NEVER_STOPS")
        rid = run({"failed": 2}, {"n": 1})["run_id"]
        broke(claim(), True)  # tried again later (2 s): not counted
        broke(claim(), False)  # gave up: 1 · had the try above counted, the run would stop here
        st = self.admin.json("GET", f"/api/runs/{rid}")
        self.assertNotIn("stop", st)
        self.assertEqual(st["series"]["targets"], {"failed": 2})
        done(claim())
        broke(claim(), False)  # 2: the run stops, the job to be tried again is held
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertIn("งานพังครบ 2 งาน", st["stop"]["why"])
        self.assertEqual(st["jobs"], {"FAILED": 2, "DONE": 1, "HELD": 1})
        self.assertIsNone(claim(timeout=2))

    def test_p15t_stop_when_pieces_came_into_a_store(self):
        """Phase 7 item 239 (owner 1 Dec 2026: "ถ้ากล่อง 1.5 พักงาน มีของเข้าไป 1ชิ้น(หรือมากกว่า1ชิ้น) จะหยุดรันทันที").
        A → store ok, B → store park, stop target "ของเข้า park ครบ 1 ชิ้น", one job at a time: what A sends into ok
        is not counted; the piece B sends into park stops the run, and what was not started is held. "ส่งซ้ำ" with this
        target alone (or งานพังครบ alone) is taken now. A target that is not a store of the flow is refused."""
        t, name = "p15t", "หยุดเมื่อของเข้ากล่อง-p15t"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("ok", "store", ["in"], ["out"]),
                  gate("park", "store", ["in"], ["out"])], [edge("A", "out", "ok", "in"), edge("B", "out", "park", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])

        def claim(timeout=15):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if (job := w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]):
                    return job
                time.sleep(0.3)
            return None
        done = lambda job: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": 1}}]}})
        run = lambda stop, feed, inputs: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": inputs, "limits": {"at_once": 1, "feed": feed, "stop": stop, "how": "finish"}})
        ins = lambda box, n: [{"box": box, "port": "in", "data": {"text": f"{box} {i}"}} for i in range(n)]  # noqa: E731

        for bad in ({"gate": "A", "n": 1}, {"gate": "nope", "n": 1}, {"gate": "park", "n": 1, "x": 1}, {"gate": "park", "n": 0}):
            with self.assertRaises(ApiError, msg=str(bad)) as e:
                run({"store": bad}, {"n": 1}, ins("B", 1))
            self.assertEqual(e.exception.code, "BAD_REQUEST" if set(bad) != {"gate", "n"} or bad["n"] < 1 else "BAD_LIMITS", bad)
        rid = run({"store": {"gate": "park", "n": 1}}, {"n": 1}, ins("A", 2) + ins("B", 2))["run_id"]
        st = self.admin.json("GET", f"/api/runs/{rid}")
        self.assertEqual(st["series"]["targets"], {"store": {"gate": "park", "n": 1, "label": "park"}})
        seen = []
        while (job := claim(timeout=5)) is not None:
            seen.append(job["box"]["id"])
            done(job)
            st = self.admin.json("GET", f"/api/runs/{rid}")
            if job["box"]["id"] == "A":
                self.assertNotIn("stop", st, "a piece into ok is not counted")
            else:
                break
        self.assertIn("B", seen)
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertIn("ของเข้า park ครบ 1 ชิ้น", st["stop"]["why"])
        self.assertEqual(st["series"]["stored"], 1)
        self.assertGreaterEqual(st["jobs"].get("HELD", 0), 1, "what was not started waits")
        self.assertIsNone(claim(timeout=2))
        self.admin.json("POST", f"/api/runs/{rid}/cancel")

        # ส่งซ้ำ (feed all) with only stops that may never come: taken, and it stops when the piece comes
        rid = run({"store": {"gate": "park", "n": 1}, "failed": 5}, {"all": True}, ins("B", 1))["run_id"]
        done(claim())
        st = self.wait(rid, timeout=30, states=("stopped",))
        self.assertIn("ของเข้า park ครบ 1 ชิ้น", st["stop"]["why"])
        self.admin.json("POST", f"/api/runs/{rid}/cancel")

    def test_p15s_a_run_that_goes_on_until_stopped(self):
        """Phase 7 item 234 (owner 30 Nov 2026, group "1 · เฝ้าคู่แข่ง v2 ryt9" of เฝ้า 1, Session 1 · Output 1: "ทำงาน
        ไปเรื่อยๆจนกว่าผู้ใช้จะกดหยุดเอง" + a random wait of 7–15 minutes). S (no input) → A, Output 1 a round, loop,
        wait 2–3 minutes: round 1 stops at its Output and waits (the wait drawn in 2–3); when it is up, round 2 starts
        by itself as a run of its own with the same settings; stop pressed on round 1 (a page may still show it) ends
        the chain at round 2, and no round 3 comes. A chain's "งานพังครบ 1" counts over its rounds and ends it. What
        cannot go with it is refused."""
        from datetime import datetime, timedelta, timezone
        t, name = "p15s", "ทำไปเรื่อยๆ-p15s"
        f = flow([box("S", ins=(), requires=[t]), box("A", requires=[t])], [edge("S", "out", "A", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])

        def soon(check, what, timeout=20):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if (got := check()):
                    return got
                time.sleep(0.3)
            self.fail(what)
        claim = lambda: soon(lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"], "a job to claim")  # noqa: E731
        done = lambda job: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": 1}}]}})
        st = lambda rid: self.admin.json("GET", f"/api/runs/{rid}")  # noqa: E731
        lim = lambda stop, **k: {"at_once": 1, "feed": {"n": 1}, "stop": stop, "how": "finish", "loop": True, **k}  # noqa: E731
        go = lambda limits, **k: self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "S", "port": ""}],  # noqa: E731
                                                                       "limits": limits, **k})["run_id"]
        due = lambda rid: self.db.runs.update_one({"_id": rid}, {"$set": {"loop.next_at": datetime.now(timezone.utc) - timedelta(seconds=1)}})  # noqa: E731

        # what cannot go with it
        for bad, say in (({"at_once": 1, "feed": {"n": 1}, "gap": {"min": 7, "max": 15}}, "loop: true"),
                         (lim({}, gap={"min": 15, "max": 7}), "ไม่มากกว่า")):
            with self.assertRaises(ApiError) as e:
                go(bad)
            self.assertEqual(e.exception.status, 422)
            self.assertIn(say, str(e.exception.body))

        r1 = go(lim({"results": 1}, gap={"min": 2, "max": 3}))
        done(claim())  # S
        done(claim())  # A: Output 1, round 1 stops and waits
        s1 = soon(lambda: (x := st(r1)).get("loop", {}).get("next_at") and x, "round 1 draws its wait")
        self.assertEqual((s1["state"], s1["loop"]["round"], s1["loop"]["going"]), ("waiting", 1, True))
        left = (datetime.fromisoformat(s1["loop"]["next_at"]) - datetime.now(timezone.utc)).total_seconds()
        self.assertTrue(100 <= left <= 181, left)
        self.assertIn(s1["loop"]["wait_minutes"], (2, 3))
        self.assertIsNone(w.json("POST", "/api/worker/claim", {"tags": [t]})["job"], "nothing before the wait is up")
        due(r1)
        r2 = soon(lambda: st(r1)["loop"].get("next_run"), "round 2 starts by itself")
        s2 = st(r2)
        self.assertEqual((s2["loop"]["round"], s2["loop"]["chain"], s2["series"]["targets"]), (2, r1, {"results": 1}))
        job = claim()
        self.assertEqual(job["run_id"], r2)
        # stop pressed on round 1: the chain ends, round 2 (the last) is the one stopped
        self.admin.json("POST", f"/api/runs/{r1}/stop", {"how": "finish"})
        done(job)
        s2 = soon(lambda: (x := st(r2))["state"] == "stopped" and x, "round 2 stopped")
        self.assertEqual((s2["loop"]["going"], s2["loop"]["end"]), (False, "คุณสั่งหยุด"))
        due(r2)
        time.sleep(2)
        self.assertNotIn("next_run", st(r2)["loop"], "no round 3")
        self.assertEqual(self.db.runs.count_documents({"loop.chain": r1}), 2)

        # the chain's งานพังครบ 1, no wait: round 1 ends with its work done (S gave up), so it would go on, but its
        # failed job is the chain's one: the chain ends
        r = go(lim({"failed": 1}))
        job = claim()
        w.json("POST", f"/api/worker/jobs/{job['job_id']}/fail", {"token": job["token"], "request_id": job["job_id"],
                                                                    "error": "พังตั้งใจ", "retryable": False})
        s = soon(lambda: (x := st(r)).get("loop", {}).get("end") and x, "the chain ends")
        self.assertIn("งานพังครบ 1 งาน", s["loop"]["end"])
        self.assertEqual(self.db.runs.count_documents({"loop.chain": r}), 1)

    def test_p15t_a_wait_before_each_next_piece(self):
        """Phase 7 item 243 (owner 1 Dec 2026, the random wait shown only under 🔁 วนรอบใหม่: "มันควรใช้ได้ทุกอันสิ"):
        ⏰ เว้นระยะ 2–3 minutes with ส่งของชุดเดิมซ้ำ, Session 3, Output 2: one set goes in, not three; the run waits
        (not finished) with nothing to claim until the wait is up, then the next set goes in by itself. With ครั้งเดียว
        the one set goes in and no wait is drawn after it: the run finishes with its job. A wrong wait is refused, and
        it goes with 🔁 วนรอบใหม่ too."""
        from datetime import datetime, timedelta, timezone
        t, name = "p15t", "เว้นระยะ-p15t"
        f = flow([box("A", requires=[t])], [])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        w = Client(self.url, Client(self.url).json("POST", "/api/workers/register", {"name": t, "tags": [t], "slots": 20},
                                                   headers={"X-Join-Token": JOIN})["key"])

        def soon(check, what, timeout=20):
            deadline = time.time() + timeout
            while time.time() < deadline:
                if (got := check()):
                    return got
                time.sleep(0.3)
            self.fail(what)
        claim = lambda: w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]  # noqa: E731
        done = lambda job: w.json("POST", f"/api/worker/jobs/{job['job_id']}/complete", {  # noqa: E731
            "token": job["token"], "request_id": job["job_id"], "outputs": {"out": [{"items": [], "data": {"k": 1}}]}})
        st = lambda rid: self.admin.json("GET", f"/api/runs/{rid}")  # noqa: E731
        go = lambda limits: self.admin.json("POST", "/api/runs", {  # noqa: E731
            "version_id": vid, "inputs": [{"box": "A", "port": "in", "data": {"k": 1}}], "limits": limits})["run_id"]
        pace = {"min": 2, "max": 3}

        for bad in ({"min": 3, "max": 2}, {"min": 0, "max": 2}, {"min": 2}):
            with self.assertRaises(ApiError) as e:
                go({"at_once": 1, "feed": {"n": 1}, "pace": bad})
            self.assertEqual(e.exception.status, 422)

        r = go({"at_once": 3, "feed": {"all": True}, "stop": {"results": 2}, "pace": pace})
        job = soon(claim, "the first set")
        self.assertIsNone(claim(), "one set, not three")
        s = st(r)
        self.assertEqual(s["series"]["launched"], 1)
        self.assertIn(s["series"]["pace_minutes"], (2, 3))
        left = (datetime.fromisoformat(s["series"]["next_in"]) - datetime.now(timezone.utc)).total_seconds()
        self.assertTrue(100 <= left <= 181, left)
        done(job)
        s = soon(lambda: (x := st(r))["jobs"].get("DONE") and x, "the first job done")
        self.assertEqual(s["state"], "waiting", "waits for the next set, not finished")
        self.assertIsNone(claim(), "nothing before the wait is up")
        self.db.runs.update_one({"_id": r}, {"$set": {"series.next_in": datetime.now(timezone.utc) - timedelta(seconds=1)}})
        done(soon(claim, "the next set goes in by itself"))
        s = soon(lambda: (x := st(r))["state"] == "stopped" and x, "Output 2 stops the run")
        self.assertEqual(s["series"]["launched"], 2)

        r = go({"at_once": 3, "feed": {"n": 1}, "pace": pace})  # ครั้งเดียว: nothing after the one set
        done(soon(claim, "the one set"))
        s = soon(lambda: (x := st(r))["state"] == "finished" and x, "finishes with its job")
        self.assertNotIn("next_in", s["series"])

        r = go({"at_once": 1, "feed": {"n": 1}, "stop": {"results": 1}, "loop": True, "gap": pace, "pace": pace})
        self.assertEqual(self.db.runs.find_one({"_id": r})["series"]["pace"], pace)
        self.admin.json("POST", f"/api/runs/{r}/cancel")

    def test_p15i_no_blank_envelope_goes_in_unless_said(self):
        """Owner 19 Nov 2026 ("มันไม่ควรเกิดซองเปล่าเกิดขึ้นอีก"): a piece with no file and no text into a box that takes
        pieces is refused, the team web too; blank: true lets one in on purpose; a first box with no in-port starts."""
        name = "ซองเปล่า-p15i"
        f = flow([box("S", ins=()), box("A")], [])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        for piece in ({"box": "A", "port": "in"}, {"box": "A", "port": "in", "data": {"n": 0}}, {"box": "A", "port": "in", "data": {}}):
            with self.assertRaises(ApiError) as e:
                self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [piece]})
            self.assertEqual(e.exception.status, 422)
            self.assertIn("ซองเปล่า", str(e.exception.body))
        with self.assertRaises(ApiError) as e:  # 14 at once, as on 19 Nov 2026: refused before any set starts
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "A", "port": "in", "data": {"n": 0}}],
                                                  "limits": {"at_once": 14, "feed": {"n": 14}, "how": "finish"}})
        self.assertIn("ซองเปล่า", str(e.exception.body))
        with self.assertRaises(ApiError) as e:  # blank said, but it carries text: wrong, refused
            self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"text": "x"}}]})
        self.assertEqual(e.exception.status, 422)
        ok = [self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [p]})["run_id"] for p in (
            {"box": "A", "port": "in", "blank": True}, {"box": "A", "port": "in", "data": {"text": "งานจริง"}},
            {"box": "S", "port": ""})]
        for rid in ok:
            self.admin.json("POST", f"/api/runs/{rid}/cancel")

    def test_p15f_a_restored_piece_waits_for_the_boxes_it_waited_for(self):
        """Phase 7 item 163 ("เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ"): A piped to B and C, B already took A's pieces, then
        they were backed up and C took them too. Put back, they wait for C again and not for B (as when backed up). A
        result (no pipe) goes back as a result; one put back after a pipe was drawn from its box waits for that pipe."""
        t, name = "p15f", "คืนที่เดิม-p15f"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), box("C", requires=[t]), gate("bk", "backup", [], [])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "C", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)],
                                   range={"from": "A", "to": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n, k="here": self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        put = lambda node: self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": node, "backup": "bk", "all": True})  # noqa: E731
        back = lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "move": False, "all": True})  # noqa: E731
        run = lambda b: self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": b, "to": b}, "take": "first"})["run_id"])  # noqa: E731
        self.assertEqual((at("A"), at("B", "ready"), at("C", "ready")), (2, 2, 2))
        run("B")
        self.assertEqual((at("A"), at("B", "ready"), at("C", "ready")), (2, 0, 2), "B took them, they wait for C")
        self.assertEqual(put("A")["backed_up"], 2)
        run("C")
        self.assertEqual(at("A"), 0)
        self.assertEqual(back()["restored"], 2)
        self.assertEqual((at("A"), at("B", "ready"), at("C", "ready")), (2, 0, 2), "back as it was: for C, not for B")

        # B's results (B has no pipe out): back as results
        self.assertEqual(put("B")["backed_up"], 2)
        self.wipe(name, "B")
        self.assertEqual(back()["restored"], 2)
        self.assertEqual({p["kind"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/B")["pieces"]}, {"result"})
        # a pipe from B drawn since: the piece put back is not lost between "result" and "taken"
        self.wipe(name, "B")
        f2 = flow(f["nodes"], f["edges"] + [edge("B", "out", "C", "in")])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f2)["version_id"]
        self.assertEqual(back()["restored"], 2)
        self.assertEqual((at("B"), at("C", "ready")), (2, 4), "waits for the new pipe (and A's two for C as before)")

    def test_p15g_a_restored_piece_takes_a_valve_opened_since(self):
        """Owner 4 Dec 2026 (เฝ้า 4: 📥 ช่องรับ → 0.1, and → ⊘ เปิดทาง · ChatGPT API → 🔌, "แก้ได้เลย"): the piece left A
        while the valve was shut (that pipe cut), was backed up waiting for B only, the valve opened, ↩ put it back: it
        waits for C behind the valve too. Once C had it, put back again it waits for B only (C is not given it twice)."""
        t, name = "p15g", "คืนผ่านวาล์ว-p15g"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), box("C", requires=[t]),
                  gate("v", "valve", ["in"], ["out"], open=False), gate("bk", "backup", [], [])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "v", "in"), edge("v", "out", "C", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}],
                                   range={"boxes": ["A"], "label": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        ready = lambda n: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get("ready", 0)  # noqa: E731
        to = lambda: [p["to"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/A")["pieces"]]  # noqa: E731
        back = lambda: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "move": False, "all": True})  # noqa: E731
        self.assertEqual((to(), ready("C")), ([["B"]], 0), "the shut valve cut the pipe to C")
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/backup",
                                         {"version_id": vid, "node": "A", "backup": "bk", "all": True})["backed_up"], 1)
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v", "open": True})
        self.wipe(name, "A")
        self.assertEqual(back()["restored"], 1)
        self.assertEqual((to(), ready("B"), ready("C")), ([["B", "C"]], 1, 1), "opened since: C gets it too")
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "C", "to": "C"}, "take": "first"})["run_id"])
        self.assertEqual((to(), ready("C")), ([["B"]], 0), "C took it")
        self.wipe(name, "A")
        self.assertEqual(back()["restored"], 1)
        self.assertEqual((to(), ready("B"), ready("C")), ([["B"]], 1, 0), "C had it: put back, not for C twice")

    def test_p185_a_box_cannot_be_used_wrong(self):
        """Phase 7 item 185 (team 20 Nov 2026: "กดคืนงานแล้วงานหายบ้าง กดคืนงานไม่ได้บ้าง กดคืนงานไม่ครบบ้าง" · Big: "งานมันมี
        7งาน แต่มันแบ๊คอัพไปได้แค่ 4งาน" · owner: "เหมือน usb c ที่เสียบด้านไหนก็ไม่มีทางผิดพลาด"): a piece on two pipes is
        one piece everywhere (count, list, backup, delete) · "🗑 ลบทั้งหมด" throws away only what the list showed · each
        piece says whether a copy is kept · 🕘 says who did what · "ก๊อปปี้" into a store leaves nothing waiting for it."""
        t, name = "p185", "ใช้ผิดไม่ได้-p185"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), box("C", requires=[t]), gate("bk", "backup", [], [])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "C", "in")])
        self.workers(1, [t])
        # run as part of a group (range.boxes): what goes outside it stops at A, one copy per pipe (Big's 02-0-ตัวแจกงาน)
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)],
                                   range={"boxes": ["A"], "label": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        box_at = lambda n: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {})  # noqa: E731
        listed = lambda n: self.admin.json("GET", f"/api/flows/{name}/stock/{n}")  # noqa: E731
        self.assertEqual((box_at("A")["here"], box_at("A")["files"]), (4, 2), "2 pieces, each on 2 pipes: 2, not 4")
        rows = listed("A")["pieces"]
        self.assertEqual([(len(p["ids"]), p["ways"], p["to"], p["backed_up"]) for p in rows], [(2, 2, ["B", "C"], [])] * 2)

        # 🗄 backed up: 2 copies, and each piece says where its copy is
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/backup",
                                         {"version_id": vid, "node": "A", "backup": "bk", "all": True})["backed_up"], 2)
        self.assertEqual({tuple(p["backed_up"]) for p in listed("A")["pieces"]}, {("bk",)})

        # 🗑 ลบทั้งหมด with the list as it was: a piece put back since is not thrown away unseen
        seen = listed("A")["seen"]
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": rows[0]["ids"]})
        self.assertEqual(box_at("A")["files"], 1, "one row = both pipes")
        stale = listed("A")["seen"]
        self.assertNotEqual(stale, seen)
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"node": "A", "seen": seen})
        self.assertEqual((e.exception.status, e.exception.code), (409, "CHANGED"))
        self.assertEqual(box_at("A")["files"], 1, "nothing thrown away")
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/restore",
                                         {"version_id": vid, "backup": "bk", "move": False, "all": True})["restored"], 1)
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"node": "A", "seen": stale})
        self.assertEqual(e.exception.code, "CHANGED", "the piece put back came after that list")
        self.assertEqual(self.wipe(name, "A")["deleted"], 2, "counted per piece, as the list shows")
        self.assertEqual(box_at("A").get("files", 0), 0)

        # 🕘 who did what, here and at the backup box
        acts = [(x["act"], x["n"], x["by"], x.get("other")) for x in listed("A")["log"]]
        self.assertEqual(acts, [("delete", 2, "หัวหน้า", None), ("restore", 1, "หัวหน้า", "bk"), ("delete", 1, "หัวหน้า", None),
                                ("backup", 2, "หัวหน้า", "bk")])
        self.assertEqual([(x["act"], x["here"], x.get("other")) for x in listed("bk")["log"]], [("restore", False, "A"), ("backup", False, "A")])

        # "ก๊อปปี้" into a 📥 store beside the real line (the old way of backing up, Part 2 "Backup 01"): the store has it,
        # so nothing waits at A for that pipe any more; the real line to B still waits
        # (Part 2: the store was piped in after the work was sitting there, so the work waited for it too)
        f1 = flow([box("A", requires=[t]), box("B", requires=[t])], [edge("A", "out", "B", "in")])
        self.wait(self.start_named(name, f1, [{"box": "A", "port": "in", "blank": True, "data": {"n": 9}}], range={"from": "A", "to": "A"}))
        f2 = flow([box("A", requires=[t]), box("B", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("bk", "backup", [], [])],
                  [edge("A", "out", "B", "in"), edge("A", "out", "st", "in")])
        vid2 = self.admin.json("POST", f"/api/flows/{name}/publish", f2)["version_id"]
        self.assertEqual(box_at("A")["files"], 1)
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/to-store",
                                         {"version_id": vid2, "node": "A", "store": "st", "move": False, "all": True})["copied"], 1)
        self.assertEqual((box_at("A")["files"], box_at("B")["ready"], box_at("st")["here"]), (1, 1, 1), "a copy: still at A for B")
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid2, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})["run_id"])
        self.assertEqual(box_at("A").get("files", 0), 0, "B took it, the store has its copy: nothing left waiting at A forever")
        self.assertEqual(box_at("st")["here"], 1, "and the store has it once")
        self.assertEqual(listed("A")["log"][0]["act"], "copy")

        # 🗑 ลบประวัติ (owner 4 Dec 2026): every line A's 🕘 shows goes, shared ones too (gone from bk's 🕘 as well);
        # one line stays, who cleared how many · "all" said, never taken from a missing field
        for bad in ({"node": "A"}, {"node": "A", "all": "true"}, {"all": True}):
            with self.assertRaises(ApiError) as e:
                self.admin.json("POST", f"/api/flows/{name}/stock/log/clear", bad)
            self.assertEqual(e.exception.status, 422)
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/log/clear", {"node": "A", "all": True}), {"deleted": 5})
        self.assertEqual([(x["act"], x["n"], x["by"]) for x in listed("A")["log"]], [("clear", 5, "หัวหน้า")])
        self.assertEqual(listed("bk")["log"], [], "the lines it shared with A went too")
        self.assertEqual(box_at("st")["here"], 1, "the pieces are not touched")

    def test_p15h_an_and_pair_story_goes_in_whole(self):
        """Phase 7 item 113 (โรงงานทดลอง, 17 Nov 2026): the news and its picture waited in front of an AND gate "จับคู่",
        "▶" on the box after it with 1 × 1 took the picture alone into the gate and made no job, the news stayed
        outside, and "รันต่อ" after stopping had nothing to wake. A story goes in whole and counts once; one missing a
        leg makes nothing move and says which leg; a leg a stopped run held in the gate comes along."""
        t, tj, name = "p15h", "p15h-j", "จับคู่ทั้งเรื่อง-p15h"
        f = flow([box("S", requires=[t]), box("A", requires=[t]), box("P", requires=[t]),
                  gate("pr", "and", ["l_a", "l_p"], ["o_l_a", "o_l_p"], mode="pair"),
                  box("J", ins=("article", "art"), outs=("out", "hold"), requires=[tj])],
                 [edge("S", "out", "A", "in"), edge("S", "out", "P", "in"), edge("A", "out", "pr", "l_a"),
                  edge("P", "out", "pr", "l_p"), edge("pr", "o_l_a", "J", "article"), edge("pr", "o_l_p", "J", "art")])
        self.workers(1, [t])
        run = self.start_named(name, f, [{"box": "S", "port": "in", "blank": True, "data": {"n": k}} for k in range(3)],
                               range={"boxes": ["S", "A", "P"], "label": "ต้นทาง"})
        self.wait(run)
        vid = self.db.runs.find_one({"_id": run})["version_id"]
        fdb = self.db.factory(name)
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        self.assertEqual(stock()["J"]["ready"], 3, "3 stories, not 6 pieces")
        # owner 1 Dec 2026 ("รอ 2 ชิ้น" but 3 in the list): the pieces those stories are come along for the label
        self.assertEqual(stock()["J"]["ready_pieces"], 6)
        one = {"version_id": vid, "inputs": [], "range": {"from": "J", "to": "J"}, "take": "first",
               "limits": {"at_once": 1, "feed": {"n": 1}}}

        # 1 × 1: the news and the picture of one story, one job with both
        r = self.admin.json("POST", "/api/runs", one)
        self.assertEqual(r["taken"], 1)
        jobs = list(fdb.jobs.find({"run_id": r["run_id"], "box": "J"}))
        self.assertEqual(len(jobs), 1, "one job")
        self.assertEqual({p: len(ids) for p, ids in jobs[0]["inputs"].items()}, {"article": 1, "art": 1})
        traces = {p["trace"] for p in fdb.packets.find({"_id": {"$in": jobs[0]["inputs"]["article"] + jobs[0]["inputs"]["art"]}})}
        self.assertEqual(len(traces), 1, "the same story")
        self.assertEqual(stock()["J"]["ready"], 2, "the other two stories wait, both legs")
        self.assertEqual(stock()["J"]["ready_pieces"], 4)
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")

        # picked one leg of a story: nothing moves, both pieces of it have to be picked
        left = self.admin.json("GET", f"/api/flows/{name}/stock/J?waiting=1")["pieces"]
        self.assertEqual(len(left), 4)
        news = [p for p in left if p["from"] == "A"]
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {**one, "pick": [news[0]["id"]]})
        self.assertEqual(e.exception.code, "PAIR_NOT_WHOLE")
        self.assertIn("ต้องเลือก", str(e.exception))
        self.assertIn('"l_p"', str(e.exception))
        self.assertEqual(stock()["J"]["ready"], 2, "everything stays where it waits")

        # a leg the whole factory's run took into the gate, that run stopped (the case reported): it comes along
        pic = next(p for p in left if p["from"] == "P" and p["trace"] == news[0]["trace"])
        held = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "all", "pick": [pic["id"]]})
        self.assertEqual(held["taken"], 1)
        self.assertTrue(fdb.gate_held.find_one({"run_id": held["run_id"], "gate": "pr"}), "the picture waits in the gate")
        self.admin.json("POST", f"/api/runs/{held['run_id']}/stop", {"how": "now"})
        self.assertEqual(stock()["J"]["ready"], 2, "its story still counts: the news outside, the picture in the gate")
        self.assertEqual(stock()["J"]["ready_pieces"], 4, "the picture in the gate is one of its pieces")
        r = self.admin.json("POST", "/api/runs", {**one, "pick": [news[0]["id"]]})
        self.assertEqual(r["taken"], 1)
        jobs = list(fdb.jobs.find({"run_id": r["run_id"], "box": "J"}))
        self.assertEqual(len(jobs), 1, "the stopped run's picture and the news: one job")
        traces = {p["trace"] for p in fdb.packets.find({"_id": {"$in": jobs[0]["inputs"]["article"] + jobs[0]["inputs"]["art"]}})}
        self.assertEqual(traces, {news[0]["trace"]})
        self.assertIsNone(fdb.gate_held.find_one({"run_id": held["run_id"]}), "no longer held by the stopped run")
        self.admin.json("POST", f"/api/runs/{r['run_id']}/cancel")

        # a story missing a leg: nothing moves, the run window says which leg
        last = [p for p in self.admin.json("GET", f"/api/flows/{name}/stock/J?waiting=1")["pieces"] if p["from"] == "P"]
        self.assertEqual(len(last), 1)
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [last[0]["id"]]})
        self.assertEqual((stock()["J"].get("ready", 0), stock()["J"].get("short", 0)), (0, 1))
        self.assertNotIn("ready_pieces", stock()["J"], "a story short of a leg is not ready: its pieces are not either")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", one)
        self.assertEqual(e.exception.code, "PAIR_NOT_WHOLE")
        self.assertIn("ยังขาดขา", str(e.exception))
        self.assertIn('"l_p"', str(e.exception))
        self.assertEqual(stock()["A"]["here"], 1, "the news stays at A")

    def test_p15i_what_waits_for_a_registry_check_counts_once_there(self):
        """Owner's team, 17 Nov 2026 (7.1 → 7.2 จองรหัสเหตุการณ์ → 7.3.1 new / 7.3.2 dup): a news item done at 7.1 showed
        "รอทำ 1 ชิ้น" at both 7.3.1 and 7.3.2, as if sent both ways. Until 7.2 has looked it counts once, at 7.2; after,
        at the box of the way chosen. "▶" on a box behind 7.2, and the group run, still take it (through 7.2)."""
        t, name = "p15i", "ตรวจทะเบียนก่อนนับ-p15i"
        f = flow([box("S", requires=[t]),
                  gate("mem", "memory", ["in"], ["new", "dup"], bucket="ทะเบียน-p15i",
                       keys=[{"from": "value", "field": "event_key", "match": "exact"}], within_days=0, record=True),
                  box("N", requires=[t]), box("D", requires=[t])],
                 [edge("S", "out", "mem", "in"), edge("mem", "new", "N", "in"), edge("mem", "dup", "D", "in")])
        self.workers(1, [t])
        seed = self.start_named(name, f, [{"box": "S", "port": "in", "data": {"event_key": "EV-OLD"}}])  # in the registry
        self.wait(seed)
        vid = self.db.runs.find_one({"_id": seed})["version_id"]
        fdb = self.db.factory(name)
        self.wipe(name, "N")  # its result: not part of this
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        at = lambda n, k: stock().get(n, {}).get(k, 0)  # noqa: E731

        def at_7_1(*keys):  # one news item new, one with a code already in the registry, done at 7.1 (S) only
            self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "range": {"from": "S", "to": "S"},
                                                            "inputs": [{"box": "S", "port": "in", "data": {"event_key": k}} for k in keys]})["run_id"])
            st = stock()
            self.assertEqual(st["mem"]["check"], 2, "2 pieces waiting at 7.2, before it has looked")
            for b in ("N", "D"):
                self.assertEqual(st[b]["ready"], 0, f"nothing counted at {b} yet")
                self.assertEqual(st[b]["checks"], {"mem": 2}, "what may come through 7.2")
            self.assertEqual(len(self.admin.json("GET", f"/api/flows/{name}/stock/mem?waiting=1")["pieces"]), 2)
            self.assertEqual(len(self.admin.json("GET", f"/api/flows/{name}/stock/N?waiting=1")["pieces"]), 2,
                             "▶ on 7.3.1 still sees them")
            pieces = self.admin.json("GET", f"/api/flows/{name}/stock/S")["pieces"]
            self.assertEqual({tuple(p["to"]) for p in pieces}, {("mem",)}, "on their way to 7.2, not to both boxes")

        def jobs(run, b):
            return fdb.jobs.count_documents({"run_id": run, "box": b})

        # ▶ on 7.3.1 alone: 7.2 looks, the new one is worked on there, the dup waits for 7.3.2
        at_7_1("EV-NEW-1", "EV-OLD")
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "N", "to": "N"}, "take": "first"})
        self.assertEqual(r["taken"], 2)
        self.wait(r["run_id"])
        self.assertEqual((jobs(r["run_id"], "N"), jobs(r["run_id"], "D")), (1, 0))
        self.assertEqual((at("mem", "check"), at("N", "ready"), at("D", "ready")), (0, 0, 1), "after: the dup at 7.3.2 only")
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "D", "to": "D"}, "take": "first"})
        self.assertEqual(r["taken"], 1)
        self.wait(r["run_id"])
        self.assertEqual(jobs(r["run_id"], "D"), 1)
        self.assertEqual(at("D", "ready"), 0)

        # the group's run: both through 7.2 in one run, one job at each box
        at_7_1("EV-NEW-2", "EV-OLD")
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "first",
                                                  "range": {"boxes": ["S", "N", "D"], "label": "G7"}})
        self.assertEqual(r["taken"], 2)
        self.wait(r["run_id"])
        self.assertEqual((jobs(r["run_id"], "S"), jobs(r["run_id"], "N"), jobs(r["run_id"], "D")), (0, 1, 1))
        st = stock()
        self.assertEqual(sum(b.get("ready", 0) + b.get("check", 0) for b in st.values()), 0, "nothing left waiting")

    def test_p15j_the_last_box_of_a_run_still_fills_its_store(self):
        """17 Nov 2026 (8.1 จัดหน้าข่าว HTML, "งานมันไม่ไหลลงกล่อง มันคาอยู่"): ▶ on 8.1 alone, the page stayed at 8.1 as
        "คา 1" and the store หน้าอ่านข่าว HTML behind it stayed empty, though the run had the store in its range. What
        leaves the last box still goes into its store; a pipe to a box outside the range still waits for that box."""
        t, name = "p15j", "กล่องสุดท้ายลงคลัง-p15j"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), box("C", requires=[t]),
                  gate("st", "store", ["in"], ["out"], open=False), gate("st2", "store", ["in"], ["out"])],
                 [edge("A", "out", "st", "in"), edge("A", "out", "B", "in"), edge("C", "out", "st2", "in")])
        self.workers(1, [t])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n, k: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731

        # ▶ on a box that pipes only into a store (8.1 → หน้าอ่านข่าว HTML)
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "range": {"from": "C", "to": "C"},
                                                        "inputs": [{"box": "C", "port": "in", "blank": True, "data": {"n": 1}}]})["run_id"])
        self.assertEqual((at("C", "here"), at("st2", "here")), (0, 1), "into the store, nothing left at C")

        # ▶ on a box that pipes into a store and into the next box (7.3.1 → ข่าวเสร็จ and 8.1)
        self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "range": {"from": "A", "to": "A"},
                                                        "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 2}}]})["run_id"])
        self.assertEqual((at("st", "here"), at("A", "here"), at("B", "ready")), (1, 1, 1),
                         "a copy in the store, the piece waits at A for B")
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})
        self.assertEqual(r["taken"], 1)
        self.wait(r["run_id"])
        self.assertEqual((at("A", "here"), at("st", "here")), (0, 1), "B took it; the store keeps its copy")

    def test_p15l_the_last_group_flows_through_its_gates_to_the_end(self):
        """17 Nov 2026 (owner: "งานตรงกรุ๊ปสุดท้าย พอทำเสร็จ มันจะต้องไหลไปกล่องสุดท้าย หรือถ้า ต่อ"ไปโรงงานอื่น" มันจะต้อง
        ไหลไปต่อได้ แต่ปัจุบันมันไม่ไหลอะ มันคาอยู่ในที่งานสุดท้ายในกรุ๊ป"): the last box B of the flow pipes through an
        open valve into the 📥 store at the end, and through another open valve into a send gate to another factory.
        Run as the group of B, as ▶ on B alone, and as a range A to B: every time the piece reaches the store and the
        other factory, nothing stays at B, nothing is out of range. Gates are not work; no box after B is run."""
        tag, name, other = "p15l", "กรุ๊ปสุดท้าย-p15l", "กรุ๊ปสุดท้าย-p15l-รับ"
        _, fb = self._factories(tag, "x", other)
        self.admin.json("POST", f"/api/flows/{other}/publish", fb)
        f = {**flow([box("A", requires=[tag]), box("B", requires=[tag]),
                     gate("v", "valve", ["in"], ["out"], open=True), gate("st", "store", ["in"], ["out"]),
                     gate("v2", "valve", ["in"], ["out"], open=True), gate("S", "send", ["in"], [], factory=other, inbox="ib")],
                    [edge("A", "out", "B", "in"), edge("B", "out", "v", "in"), edge("v", "out", "st", "in"),
                     edge("B", "out", "v2", "in"), edge("v2", "out", "S", "in")]), "name": name}
        self.workers(1, [tag])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n, k: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        sent = lambda: self.admin.json("GET", f"/api/flows/{other}/inbox")["waiting"].get("ib", 0)  # noqa: E731
        for n, (how, into) in enumerate([({"boxes": ["B"], "label": "ปลาย"}, "B"), ({"from": "B", "to": "B"}, "B"),
                                         ({"from": "A", "to": "B"}, "A")], start=1):
            st = self.wait(self.admin.json("POST", "/api/runs", {"version_id": vid, "range": how,
                                                                 "inputs": [{"box": into, "port": "in", "blank": True, "data": {"n": n}}]})["run_id"])
            self.assertEqual(st["range"]["out_of_range"], 0, (how, st["range"]))
            self.assertEqual((at("B", "here"), at("st", "here"), sent()), (0, n, n), how)

    def test_p15k_a_box_that_gives_up_sends_its_file_down_its_fail_pipe(self):
        """Phase 7 item 116 (17 Nov 2026, 6.2 เขียนเนื้อข่าว failed 3 times, 6.4 พักงาน stayed empty; owner: "ถ้างานเสร็จไป
        ท่อนี้ ถ้างานพังไปอีกท่อนี้ ฉันจะต้องเห็นในหน้า uxui จริงๆว่ามันไหลไปไหน"). A box with ⚠ ทางของงานพัง: while it
        tries again the run says which try and why the last failed; when it gives up, the file it was given is in the
        store at the end of that pipe in the same moment the job shows FAILED, and the run points at that very piece,
        also when the store holds one from an earlier run. 0 AI jobs (a script that exits with an error)."""
        t, name = "p15k", "ทางงานพัง-p15k"
        bad = self.upload("พัง.py", "import sys\nprint('สคริปต์เสีย')\nsys.exit(3)\n")
        f = flow([box("P", requires=[t], outs=("out", "hold"), executor={"type": "python", "scripts": [bad], "main": "พัง.py"},
                      on_fail="hold"),
                  box("N", requires=[t]), gate("st", "store", ["in"], ["out"])],
                 [edge("P", "out", "N", "in"), edge("P", "hold", "st", "in")])
        self.workers(1, [t])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n, k: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731

        def watch(run_id):
            """the run window left open: every status it would get, until the run is over"""
            seen, deadline = [], time.time() + 90
            while time.time() < deadline:
                st = self.admin.json("GET", f"/api/runs/{run_id}")
                seen.append(st)
                if st["state"] in ("finished", "cancelled"):
                    return seen
                time.sleep(0.2)
            self.fail(f"run did not finish: {seen[-1]}")

        kept = []
        for n, rng in ((1, {"from": "P", "to": "P"}), (2, None)):  # ▶ on the box alone, then the whole flow
            run = self.admin.json("POST", "/api/runs", {"version_id": vid, "max_attempts": 3, **({"range": rng} if rng else {}),
                                                        "inputs": [{"box": "P", "port": "in", "blank": True, "data": {"n": n}}]})["run_id"]
            seen = watch(run)
            tries = sorted({r["try"] for st in seen for r in st.get("retrying") or []})
            self.assertEqual(tries[-1:], [3], f"the window said which try came next: {tries}")
            self.assertTrue(all(r["max"] == 3 and "สคริปต์เสีย" in r["error"] and r["on_fail"] == "hold"
                                for st in seen for r in st.get("retrying") or []), "with why the last try failed")
            first = next(st for st in seen if st["jobs"].get("FAILED"))
            e = first["errors"][0]
            self.assertEqual((e["tries"], e["max"], e["went"]["port_name"]), (3, 3, "hold"),
                             "the first status that shows FAILED already says where the file went")
            self.assertEqual([(x["kind"], x["node"]) for x in e["went"]["to"]], [("store", "st")])
            pk = e["went"]["to"][0]["packet"]
            self.assertNotIn(pk, kept, "this run's own piece, not the one kept from the run before")
            kept.append(pk)
            got = self.db.packets.find_one({"_id": pk})
            self.assertEqual((got["data"]["n"], got["data"]["status"], got["data"]["failed"]["tries"]), (n, "FAILED", 3))
            self.assertIn("รหัส 3", got["data"]["failed"]["error"])
            self.assertEqual((at("st", "here"), at("P", "here"), at("N", "ready")), (n, 0, 0), "one piece per run, in the store only")
            self.assertIn(pk, [x["id"] for x in self.admin.json("GET", f"/api/flows/{name}/stock/st")["pieces"]])

        # no fail pipe chosen: the file stays with the failed job, and the run says so
        f2 = flow([box("Q", requires=[t], executor={"type": "python", "scripts": [bad], "main": "พัง.py"})], [])
        run = self.start(f2, [{"box": "Q", "port": "in", "blank": True, "data": {"n": 9}}], max_attempts=1)
        self.assertEqual(self.wait(run, timeout=60)["errors"][0]["went"], {"port": None})
        # a fail pipe that points at a way out the box no longer has: said when the flow is checked
        gone = flow([box("R", requires=[t], on_fail="ไม่มี")], [])
        self.assertIn("ON_FAIL_PORT", {i["code"] for i in self.admin.json("POST", "/api/compile", gone)["issues"]})

    def test_p15l_a_failed_piece_goes_back_to_the_box_that_failed(self):
        """Phase 7 item 173 (owner 19 Nov 2026, tidying โรงงานนักหาข่าวมือโปร: "นายทำเองเลย"): that factory piped every
        box to one store and back through a Python box with a way out to every station. "↻ ทำใหม่" in the store puts
        a failed job's inputs, as the job got them (data without the failure mark), at the way in of the box that
        failed, no pipe, no run; after the cause is fixed "▶" there does the work. Once only (a second press sends
        nothing), and not when the box is gone or the job got several pieces on one port. 0 AI jobs."""
        t, name = "p15l", "ทำใหม่ที่กล่องที่พัง-p15l"
        bad = self.upload("พัง.py", "import sys\nprint('สคริปต์เสีย')\nsys.exit(3)\n")
        good = self.upload("ดี.py", """
            import json, pathlib
            p = json.load(open("ports.json", encoding="utf-8"))
            (pathlib.Path(p["outputs"]["out"]) / "ok.txt").write_text("ok", encoding="utf-8")
        """)
        py = lambda s, m: {"type": "python", "scripts": [s], "main": m}  # noqa: E731
        shape = lambda ex: flow([box("P", requires=[t], outs=("out", "hold"), executor=ex, on_fail="hold"),  # noqa: E731
                                 box("S", requires=[t]), gate("buf", "buffer", ["in", "release"], ["out"], size=2),
                                 box("Q", requires=[t], outs=("out", "hold"), executor=py(bad, "พัง.py"), on_fail="hold"),
                                 gate("st", "store", ["in"], ["out"])],
                                [edge("P", "hold", "st", "in"), edge("S", "out", "buf", "in"), edge("buf", "out", "Q", "in"), edge("Q", "hold", "st", "in")])
        self.workers(1, [t])
        enc = urllib.parse.quote(name)
        v1 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(bad, "พัง.py")), "name": name})["version_id"]
        at = lambda n, k: self.admin.json("GET", f"/api/flows/{enc}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        run = self.admin.json("POST", "/api/runs", {"version_id": v1, "max_attempts": 1, "inputs": [
            {"box": "P", "port": "in", "blank": True, "data": {"n": 7}},
            *[{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)]]})["run_id"]
        self.wait(run, timeout=90)
        self.assertEqual(at("st", "here"), 3, "P's piece and the two Q got together")
        kept = self.admin.json("GET", f"/api/flows/{enc}/stock/st")["pieces"]
        mine = next(p for p in kept if p["data"]["n"] == 7)
        self.assertEqual(mine["redo"], {"box": "P", "label": "P"}, "the window says where ↻ sends it")
        self.assertTrue(all("หลายชิ้น" in p["redo"]["why"] for p in kept if p["id"] != mine["id"]), "a batch is not split")

        # the cause fixed in a new version; P gets its piece back, waiting at its way in, not done yet
        v2 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(good, "ดี.py")), "name": name})["version_id"]
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "st"})
        self.assertEqual(e.exception.status, 422, "which pieces must be said: ids, or all: true")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "P", "all": True})
        self.assertEqual(e.exception.status, 422, "only from a store")
        r = self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "st", "all": True})
        self.assertEqual((r["jobs"], r["to"], r["already"], len(r["stayed"])), (1, {"P": 1}, 0, 1))
        self.assertEqual((at("st", "here"), at("P", "ready")), (2, 1), "it left the store and waits at P")
        again = self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "st", "ids": [mine["id"]]})
        self.assertEqual((again["jobs"], at("P", "ready")), (0, 1), "pressed again: nothing more is sent")
        took = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"from": "P", "to": "P"}, "take": "first"})
        self.assertEqual(took["taken"], 1)
        self.wait(took["run_id"], timeout=60)
        job = self.db.jobs.find_one({"run_id": took["run_id"], "box": "P"})
        self.assertEqual(job["status"], "DONE")
        got = self.db.packets.find_one({"_id": job["inputs"]["in"][0]})
        self.assertEqual(got["data"], {"n": 7}, "the data the job got first, without the failure mark")
        self.assertEqual((at("P", "here"), at("P", "ready"), at("st", "here")), (1, 0, 2))

        # the box gone from the flow: the piece stays in the store, with why
        v3 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**flow([gate("st", "store", ["in"], ["out"])], []), "name": name})["version_id"]
        r = self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v3, "store": "st", "all": True})
        self.assertEqual(r["jobs"], 0)
        self.assertTrue(all("ไม่มีในผัง" in x["why"] for x in r["stayed"]))

    def test_p15m_a_piece_sent_back_by_redo_still_meets_its_pair(self):
        """Phase 7 item 194 (owner 26 Nov 2026, "เอาแบบ ก"): Part 2's picture failed at 3.1, ↻ sent it back, it passed,
        and 4.1 "รอข่าวและภาพให้ครบคู่" waited for ever, because ↻ gave it a new story id and the AND "จับคู่" pairs
        by story. ↻ keeps the job's story: the article that waited at the gate from another run meets the picture."""
        t, name = "p15m", "ทำใหม่แล้วยังจับคู่-p15m"
        bad = self.upload("พัง.py", "import sys\nprint('สคริปต์เสีย')\nsys.exit(3)\n")
        good = self.upload("ดี.py", """
            import json, pathlib
            p = json.load(open("ports.json", encoding="utf-8"))
            (pathlib.Path(p["outputs"]["out"]) / "ภาพ.txt").write_text("ok", encoding="utf-8")
        """)
        py = lambda s, m: {"type": "python", "scripts": [s], "main": m}  # noqa: E731
        shape = lambda ex: flow([box("A", requires=[t]), box("W", requires=[t]),  # noqa: E731
                                 box("P", requires=[t], outs=("out", "hold"), executor=ex, on_fail="hold"),
                                 gate("st", "store", ["in"], ["out"]),
                                 gate("pair", "and", ["article", "art"], ["out"], mode="pair"), box("J", requires=[t])],
                                [edge("A", "out", "W", "in"), edge("A", "out", "P", "in"), edge("P", "hold", "st", "in"),
                                 edge("W", "out", "pair", "article"), edge("P", "out", "pair", "art"), edge("pair", "out", "J", "in")])
        self.workers(1, [t])
        enc = urllib.parse.quote(name)
        v1 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(bad, "พัง.py")), "name": name})["version_id"]
        # one run per group, as the news factory is tested: the article and the picture wait in front of the pair
        run = self.admin.json("POST", "/api/runs", {"version_id": v1, "max_attempts": 1, "range": {"boxes": ["A", "W", "P"]},
                                                    "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}]})["run_id"]
        self.wait(run, timeout=90)
        first = self.db.jobs.find_one({"run_id": run, "box": "P"})
        self.assertEqual(first["status"], "FAILED")

        v2 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(good, "ดี.py")), "name": name})["version_id"]
        r = self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "st", "all": True})
        self.assertEqual((r["jobs"], r["to"]), (1, {"P": 1}))
        again = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"boxes": ["P"]}, "take": "first"})
        self.wait(again["run_id"], timeout=90)
        job = self.db.jobs.find_one({"run_id": again["run_id"], "box": "P"})
        self.assertEqual((job["status"], job["trace"]), ("DONE", first["trace"]), "↻ kept the job's story")
        # ▶ on the box after the pair: the article and the picture of one story go through together
        took = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"boxes": ["J"]}, "take": "first"})
        self.wait(took["run_id"], timeout=90)
        met = self.db.jobs.find_one({"run_id": took["run_id"], "box": "J"})
        self.assertIsNotNone(met, "the picture sent back met the article at the pair")
        self.assertEqual(met["status"], "DONE")

    def test_p15p_pieces_sent_back_to_a_box_fed_by_an_and_go_in_as_one_job(self):
        """Phase 7 item 247 (owner 1 Dec 2026, "แก้เลย"): เฝ้า 5's 2.6 คำบรรยายรูป gets the picture and the ใบสั่งแปล in one
        job from the AND gate 2.6ก (a way out per way in). It failed, ↻ sent both pieces back on their story, and ▶ made
        one job of each, so both failed (no picture · no ใบสั่งแปล). The pieces of one story, one per port, go in as one
        job; a box fed from two places still gets one job per piece."""
        t, name = "p15p", "ทำใหม่สองขา-p15p"
        both = lambda ok: self.upload("สองขา.py" if ok else "พังสองขา.py", f"""
            import json, pathlib, sys
            p = json.load(open("ports.json", encoding="utf-8"))
            got = [k for k in ("a", "b") if any(pathlib.Path(p["inputs"][k]).rglob("*"))]
            if got != ["a", "b"] or not {ok}:
                print("ได้แค่", got)
                sys.exit(3)
            (pathlib.Path(p["outputs"]["out"]) / "ครบ.txt").write_text("ok", encoding="utf-8")
        """)  # noqa: E731
        py = lambda ok: {"type": "python", "scripts": [both(ok)], "main": "สองขา.py" if ok else "พังสองขา.py"}  # noqa: E731
        shape = lambda ex: flow([box("A", requires=[t]), box("X", requires=[t]), box("Y", requires=[t]),  # noqa: E731
                                 gate("and", "and", ["x", "y"], ["o_x", "o_y"], mode="all"),
                                 box("C", ins=("a", "b"), outs=("out", "hold"), requires=[t], executor=ex, on_fail="hold"),
                                 gate("st", "store", ["in"], ["out"])],
                                [edge("A", "out", "X", "in"), edge("A", "out", "Y", "in"), edge("X", "out", "and", "x"),
                                 edge("Y", "out", "and", "y"), edge("and", "o_x", "C", "a"), edge("and", "o_y", "C", "b"),
                                 edge("C", "hold", "st", "in")])
        self.workers(1, [t])
        enc = urllib.parse.quote(name)
        v1 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(False)), "name": name})["version_id"]
        run = self.admin.json("POST", "/api/runs", {"version_id": v1, "max_attempts": 1,
                                                    "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}]})["run_id"]
        self.wait(run, timeout=90)
        (first,) = list(self.db.jobs.find({"run_id": run, "box": "C"}))
        self.assertEqual((first["status"], sorted(first["inputs"])), ("FAILED", ["a", "b"]), "the gate gave C one job of both")

        v2 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(True)), "name": name})["version_id"]
        r = self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "st", "all": True})
        self.assertEqual((r["jobs"], r["to"]), (1, {"C": 1}))
        again = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"boxes": ["C"]}, "take": "first"})
        self.wait(again["run_id"], timeout=90)
        jobs = list(self.db.jobs.find({"run_id": again["run_id"], "box": "C"}))
        self.assertEqual(len(jobs), 1, "one job, not one per piece")
        self.assertEqual((jobs[0]["status"], sorted(jobs[0]["inputs"]), jobs[0]["trace"]), ("DONE", ["a", "b"], first["trace"]))

        # the state ↻ left on the real factory before the fix: one failed job per piece, both on the story (sent back
        # one by one): ▶ still makes one job of them
        from datetime import datetime, timezone
        tr = jobs[0]["trace"]
        for port, ids in jobs[0]["inputs"].items():
            o = self.db.packets.find_one({"_id": ids[0]})
            self.db.factory(name).packets.insert_one({"_id": f"pk_p15p_{port}", "run_id": None, "trace": tr, "origin": o.get("origin"),
                                        "items": o.get("items") or [], "data": o.get("data"), "hops": {},
                                        "route": f"st:out>C:{port}", "drop_reason": "SENT_IN", "sent_in": "C",
                                        "redo_of": f"job_p15p_{port}", "created_at": datetime.now(timezone.utc)})
        third = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"boxes": ["C"]}, "take": "first"})
        self.wait(third["run_id"], timeout=90)
        jobs = list(self.db.jobs.find({"run_id": third["run_id"], "box": "C"}))
        self.assertEqual([(j["status"], sorted(j["inputs"])) for j in jobs], [("DONE", ["a", "b"])])

    def test_p15o_a_piece_held_on_purpose_goes_back_to_a_box_picked_and_meets_its_pair(self):
        """Phase 7 item 196 (owner 27 Nov 2026, "วางแผนแก้ปุ่ม ↻" · "ทำตามแผนเลย"): 3.3 put Part 2's TILA picture on hold
        (3.2 ruled "พัก"), not a failure, so ↻ could not send it back, and one put in by hand gets a new story and never
        meets its article at 4.1. ↻ with a box: only one the story passed before the box it came out of, only for pieces
        picked, never guessed; it goes on its story, and meets the article at the pair."""
        t, name = "p15o", "พักแล้วทำใหม่-p15o"
        hold = self.upload("พัก.py", """
            import json, pathlib
            p = json.load(open("ports.json", encoding="utf-8"))
            (pathlib.Path(p["outputs"]["hold"]) / "ภาพ.txt").write_text("ภาพนี้สื่อผิด", encoding="utf-8")
        """)
        good = self.upload("ดี.py", """
            import json, pathlib
            p = json.load(open("ports.json", encoding="utf-8"))
            (pathlib.Path(p["outputs"]["out"]) / "ภาพ.txt").write_text("ok", encoding="utf-8")
        """)
        py = lambda s, m: {"type": "python", "scripts": [s], "main": m}  # noqa: E731
        shape = lambda ex: flow([box("A", requires=[t]), box("W", requires=[t]),  # noqa: E731
                                 box("P", requires=[t], outs=("out", "hold"), executor=ex),
                                 gate("st", "store", ["in"], ["out"]),
                                 gate("pair", "and", ["article", "art"], ["out"], mode="pair"), box("J", requires=[t])],
                                [edge("A", "out", "W", "in"), edge("A", "out", "P", "in"), edge("P", "hold", "st", "in"),
                                 edge("W", "out", "pair", "article"), edge("P", "out", "pair", "art"), edge("pair", "out", "J", "in")])
        self.workers(1, [t])
        enc = urllib.parse.quote(name)
        v1 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(hold, "พัก.py")), "name": name})["version_id"]
        run = self.admin.json("POST", "/api/runs", {"version_id": v1, "range": {"boxes": ["A", "W", "P"]},
                                                    "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}]})["run_id"]
        self.wait(run, timeout=90)
        first = self.db.jobs.find_one({"run_id": run, "box": "P"})
        self.assertEqual(first["status"], "DONE", "held on purpose, not failed")
        (piece,) = self.admin.json("GET", f"/api/flows/{enc}/stock/st")["pieces"]
        self.assertEqual(piece["redo"], {"choices": [{"box": "A", "label": "A"}, {"box": "P", "label": "P"}], "suggest": None},
                         "the boxes its story passed before the one it came out of: not W (the other way), not J (after)")

        v2 = self.admin.json("POST", f"/api/flows/{enc}/publish", {**shape(py(good, "ดี.py")), "name": name})["version_id"]
        go = lambda **kw: self.admin.json("POST", f"/api/flows/{enc}/stock/redo", {"version_id": v2, "store": "st", **kw})  # noqa: E731
        for kw in ({"all": True, "box": "P"}, {"ids": [piece["id"]], "port": "in"}, {"ids": [piece["id"]], "box": "ไม่มี"}):
            with self.assertRaises(ApiError) as e:
                go(**kw)
            self.assertEqual(e.exception.status, 422, kw)
        for wrong in ("W", "J"):
            r = go(ids=[piece["id"]], box=wrong)
            self.assertEqual((r["jobs"], len(r["stayed"])), (0, 1), f"{wrong}: not a box this story passed before P")
        self.assertEqual(go(ids=[piece["id"]])["jobs"], 0, "no box: only failed pieces go back, nothing guessed")
        r = go(ids=[piece["id"]], box="P")
        self.assertEqual((r["jobs"], r["to"]), (1, {"P": 1}))
        self.assertEqual(go(ids=[piece["id"]], box="P")["jobs"], 0, "once: it left the store")
        sent = self.db.packets.find_one({"redo_of_held": piece["id"]})
        self.assertNotIn("ภาพ.txt", [i["name"] for i in sent.get("items") or []],
                         "back to the box it came out of: what that job was given, not what it held")
        again = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"boxes": ["P"]}, "take": "first"})
        self.wait(again["run_id"], timeout=90)
        job = self.db.jobs.find_one({"run_id": again["run_id"], "box": "P"})
        self.assertEqual((job["status"], job["trace"]), ("DONE", first["trace"]), "↻ kept the story")
        took = self.admin.json("POST", "/api/runs", {"version_id": v2, "inputs": [], "range": {"boxes": ["J"]}, "take": "first"})
        self.wait(took["run_id"], timeout=90)
        met = self.db.jobs.find_one({"run_id": took["run_id"], "box": "J"})
        self.assertIsNotNone(met, "the picture done again met the article at the pair")
        self.assertEqual(met["status"], "DONE")

    def test_p15g_a_closed_valve_to_a_store_keeps_nothing_waiting(self):
        """Owner 13 Nov 2026: 1.3 piped to 2.1 (in the next group) and through a closed valve into a backup store, "▶" on
        2.1: "งานที่ข้ามกรุ๊ป พอกดรัน มันไม่ยอมเดรนหายไป มันยังคาอยู่ 5". The closed line is a pipe taken off for now, as
        in a run: gone from A once B took them; opening the valve shows them on their way to the store again."""
        t, name = "p15g", "วาล์วปิดไม่ค้าง-p15g"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("v", "valve", ["in"], ["out"], open=False),
                  gate("st", "store", ["in"], ["out"])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "v", "in"), edge("v", "out", "st", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2, 3, 4, 5)],
                                   range={"from": "A", "to": "A"}))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        at = lambda n, k: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        self.assertEqual((at("A", "here"), at("B", "ready")), (5, 5))
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})
        self.assertEqual(r["taken"], 5)
        self.wait(r["run_id"])
        self.assertEqual((at("A", "here"), at("st", "here")), (0, 0), "B took them: nothing left at A for the closed line")
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stock/A")["pieces"], [])
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v", "open": True})
        self.assertEqual(at("A", "here"), 5, "the valve open: on their way to the store again")
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/to-store",
                                         {"version_id": vid, "node": "A", "store": "st", "move": True, "all": True})["moved"], 5)
        self.assertEqual((at("A", "here"), at("st", "here")), (0, 5))

    def test_p15b_a_store_lets_nothing_out_through_a_closed_valve(self):
        """"▶ ปล่อยออก" with the store's only way out through a closed valve: refused, nothing taken out."""
        t, name = "p15b", "ปล่อยวาล์ว-p15b"
        f = flow([box("A", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("v", "valve", ["in"], ["out"], open=False),
                  box("C", requires=[t])],
                 [edge("A", "out", "st", "in"), edge("st", "out", "v", "in"), edge("v", "out", "C", "in")])
        self.workers(1, [t])
        self.wait(self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}]))
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "st", "open": True})
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs/release", {"version_id": vid, "gate": "st"})
        self.assertEqual(e.exception.code, "VALVE_CLOSED")
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]["st"]["here"], 1, "still kept")

    def test_p16_waiting_counted_as_drawn_and_dots_only_where_pieces_went(self):
        """Owner 12 Nov 2026: "ฉันรัน 1.2 แล้ว งานยังคา 1.1 อยู่เลย" (1.1 re-piped to 1.2 since the last publish: the run
        window saw nothing waiting for 1.2) · "มันวิ่งไปทั้งสองเส้น ไปทั้เส้นกล่องทิ้ง และไปทั้ง 1.3" (a finished piece
        flowed along every pipe of its box)."""
        t, name = "p16", "นับตามผัง-p16"
        A = box("A", outs=("out", "rej"), requires=[t])
        to_b = flow([A, box("B", requires=[t]), box("C", requires=[t]), box("D", requires=[t])],
                    [edge("A", "out", "B", "in"), edge("A", "rej", "D", "in")])
        to_c = flow(to_b["nodes"], [edge("A", "out", "C", "in"), edge("A", "rej", "D", "in")])
        self.workers(1, [t])
        st = self.wait(self.start_named(name, to_c, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)],
                                        range={"from": "A", "to": "A"}))
        self.assertEqual(st["results"], 2)
        s = self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]
        self.assertEqual((s["A"]["here"], s.get("B", {}).get("ready", 0), s["C"]["ready"]), (2, 0, 2), "as published")
        s = self.admin.json("POST", f"/api/flows/{name}/stock/as-drawn", to_b)["boxes"]
        self.assertEqual((s.get("B", {}).get("ready", 0), s.get("C", {}).get("ready", 0)), (2, 0), "as drawn now: for B")
        with self.assertRaises(ApiError) as e:  # not a flow at all: refused (phase 7 item 135), not counted as published
            self.admin.json("POST", f"/api/flows/{name}/stock/as-drawn", {"nodes": "?"})
        self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"))
        # the last box of the run's range keeps what it made: no dot leaves it
        self.assertTrue(st["live"]["recent"])
        self.assertEqual({tuple(r["ports"]) for r in st["live"]["recent"]}, {()}, "stayed at A")
        # a whole run: A's piece goes out of "out" only, so only that pipe shows it
        st = self.wait(self.start_named(name, to_b, [{"box": "A", "port": "in", "blank": True, "data": {"n": 3}}]))
        self.assertEqual({tuple(r["ports"]) for r in st["live"]["recent"] if r["box"] == "A"}, {("out",)})

    def test_p13b_stopped_work_of_a_first_box_with_no_input_is_done_by_its_play(self):
        """Owner 12 Nov 2026 (a stopped run left one piece at 1.1 กำหนดรอบข่าว, a first box with no input; "▶ ทำ" on it
        started a run with "งานเสร็จ 0/0"): the stopped job of a box with no input ports is worked on again, not dropped."""
        t, name = "p13b", "กล่องแรก-p13b"
        f = flow([box("S", ins=(), requires=[t])], [])
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        old = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "S", "port": "", "data": None}],
                                                     "limits": {"at_once": 1, "feed": {"n": 1}}})["run_id"]
        self.admin.json("POST", f"/api/runs/{old}/stop", {"how": "finish"})
        self.assertEqual(self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]["S"]["ready"], 1)
        self.workers(1, [t])
        r = self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": "S"})
        self.assertEqual(r["inputs"], 1)
        st = self.wait(r["run_id"], timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 1}, "the stopped piece is done, not lost")

    def test_p13_a_first_box_with_no_input_just_starts(self):
        """Owner 10 Nov 2026: "กล่องแรก สถานีแรก มันเป็นจุดเริ่มต้น มันไม่ต้องมี input ก็ได้นิ": a box with no input port
        at all is started with port "" (nothing goes in): one job per set, with no inputs; the wrong way round is
        refused (port "" on a box that has inputs, a made-up port on one that has none)."""
        t = "p13"
        self.workers(1, [t])
        f = flow([box("S", ins=(), requires=[t]), box("B", requires=[t])], [edge("S", "out", "B", "in")])
        run = self.start(f, [{"box": "S", "port": "", "blank": True, "data": {"n": 0}}], limits={"at_once": 2, "feed": {"n": 4}})
        st = self.wait(run, timeout=60)
        self.assertEqual(st["state"], "finished")
        jobs = list(self.db.jobs.find({"run_id": run}))
        self.assertEqual(len(jobs), 4, "4 sets, one start each")
        self.assertTrue(all(j["box"] == "S" and j["inputs"] == {} and j["status"] == "DONE" for j in jobs))
        run = self.start(f, [{"box": "S", "port": "", "data": None}])
        self.assertEqual(self.wait(run, timeout=60)["jobs"], {"DONE": 1})
        for bad in ([{"box": "B", "port": "", "data": None}], [{"box": "S", "port": "in", "data": None}]):
            with self.assertRaises(ApiError) as e:
                self.start(f, bad)
            self.assertEqual(e.exception.status, 422)

    def test_p12_run_ten_at_once_on_a_two_slot_machine(self):
        """Owner 10 Nov 2026: "ฉันตั้งให้มันรัน 3 session พร้อมกัน แต่พอรันจริงมันรันแค่ 2" · "ช่องงานไม่ควรไปอยู่ที่อื่น มันควร
        อยู่ตอนจะกดรัน … ถ้าเลือกจะรัน 10 session มันก็ต้องรันพร้อมกันได้ 10 session": a machine set to 2 slots works on
        10 at once when the run asks for 10 sets at once, and goes back to 2 after."""
        t = "p12"
        self.workers(1, [t], slots=2)
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 5})], [])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], limits={"at_once": 10, "feed": {"n": 10}})
        top, deadline = 0, time.time() + 40
        while time.time() < deadline:
            top = max(top, self.db.jobs.count_documents({"run_id": run, "status": "CLAIMED"}))
            if top >= 10:
                break
            time.sleep(0.2)
        self.assertEqual(top, 10, "10 at once on one machine set to 2 slots")
        # this test's own machine: "test_p12" alone also matched those of test_p122 / p124 / p126, which run first
        machines = [w for w in self.admin.json("GET", "/api/workers")["workers"] if w["name"].startswith("test_p12_run")]
        self.assertEqual((machines[0]["busy"], machines[0]["slots"]), (10, 10), "the machines tab says 10/10")
        st = self.wait(run, timeout=60)
        self.assertEqual(st["jobs"], {"DONE": 10})

    def test_p12b_each_machine_runs_what_was_sent_to_it(self):
        """Owner 12 Nov 2026: "ถ้าฉันเซทว่าเครื่อง A รัน 50 ตัวมันก้ต้องรันได้ 50ตัวพร้อมกัน พอฉันสั่งอีกรอบเครื่องB รัน 20ตัว
        มันก็ต้องรัน 20ตัวพร้อมกัน และฉันจะมี 70 session อยู่ในระบบ": a run sent to machine A alone and one sent to B
        alone both run all at once (before, A's were halved while B was on, and 32 was the most)."""
        t = "p12b"
        self.workers(2, [t], slots=2)
        deadline = time.time() + 30
        while time.time() < deadline:
            ws = {w["name"]: w["worker_id"] for w in self.admin.json("GET", "/api/workers")["workers"] if w["name"].startswith("test_p12b") and w["online"]}
            if len(ws) == 2:
                break
            time.sleep(0.3)
        a, b = (ws[k] for k in sorted(ws))
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 25})], [])
        ra = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], limits={"at_once": 40, "feed": {"n": 40}}, workers=[a])
        rb = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], limits={"at_once": 12, "feed": {"n": 12}}, workers=[b])
        top, deadline = {a: 0, b: 0}, time.time() + 60
        while time.time() < deadline:
            for w in (a, b):
                top[w] = max(top[w], self.db.jobs.count_documents({"status": "CLAIMED", "lease.worker": w}))
            if top[a] >= 40 and top[b] >= 12:
                break
            time.sleep(0.2)
        self.assertEqual((top[a], top[b]), (40, 12), "40 at once on A, 12 at once on B, 52 in all")
        self.assertEqual(self.wait(ra, timeout=90)["jobs"], {"DONE": 40})
        self.assertEqual(self.wait(rb, timeout=90)["jobs"], {"DONE": 12})

    def test_p10_work_sits_at_the_boxes(self):
        """Phase 7 10E (owner 10 Nov 2026): work belongs to the factory, not to a run. What a box finished and did
        not pass on sits at that box; "▶" on the next box takes it (and only it); a stopped run's work waits at its
        box; any piece can be deleted and then no longer counts."""
        t, name = "p10", "สายพาน-p10"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("v10", "valve", ["in"], ["out"], open=True),
                  box("C", requires=[t])],
                 [edge("A", "out", "B", "in"), edge("B", "out", "v10", "in"), edge("v10", "out", "C", "in")])
        stock = lambda: self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"]  # noqa: E731
        box_run = lambda b: self.admin.json("POST", "/api/runs/box", {"version_id": vid, "box": b})  # noqa: E731
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]

        # a stopped run before any machine is on: its work waits at box A
        old = self.admin.json("POST", "/api/runs", {"version_id": vid, "limits": {"at_once": 2, "feed": {"n": 2}},
                                                     "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 0}}]})["run_id"]
        self.admin.json("POST", f"/api/runs/{old}/stop", {"how": "finish"})
        self.assertEqual(stock()["A"], {"here": 0, "files": 0, "held": 2, "ready": 2})
        pcs = self.admin.json("GET", f"/api/flows/{name}/stock/A")["pieces"]
        self.assertEqual([p["kind"] for p in pcs], ["held", "held"])
        # delete one of them; "▶" on A takes the other one into a run of A alone
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [pcs[0]["id"]]})["deleted"], 1)
        self.assertEqual(stock()["A"]["held"], 1)
        self.workers(1, [t])
        r = box_run("A")
        self.assertEqual(r["inputs"], 1)
        st = self.wait(r["run_id"])
        self.assertEqual(st["jobs"], {"DONE": 1}, "box A alone")
        self.assertEqual(self.db.jobs.count_documents({"run_id": old, "status": "CANCELLED"}), 2, "moved / deleted, not done twice")
        s = stock()
        self.assertEqual((s["A"]["here"], s["A"]["held"], s["B"]["ready"]), (1, 0, 1), "A's piece sits at A, waits for B")

        # a run of A → B: what B made sits at B, waiting for C through the valve
        run = self.start_named(name, f, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in (1, 2)],
                               range={"from": "A", "to": "B"})
        self.wait(run)
        s = stock()
        self.assertEqual((s["B"]["here"], s["C"]["ready"]), (2, 2))
        on_b = self.admin.json("GET", f"/api/flows/{name}/stock/B")["pieces"]
        self.assertEqual({(p["kind"], tuple(p["to"])) for p in on_b}, {("on", ("C",))})
        # 👁 what waits for C can be looked at first (owner 10 Nov 2026: "กดดูไม่ได้เพราะ … มันจะรันโรงงานทันทีเลย"):
        # B's 2 pieces, with where they came from; nothing is run by looking
        for_c = self.admin.json("GET", f"/api/flows/{name}/stock/C?waiting=1")["pieces"]
        self.assertEqual(sorted((p["kind"], p["from"], p["out_port"]) for p in for_c), [("waiting", "B", "out")] * 2)
        self.assertTrue(all(p["items"] or p["data"] is not None for p in for_c))
        self.assertEqual(stock()["C"]["ready"], 2, "looking took nothing")
        self.assertEqual([p["from"] for p in self.admin.json("GET", f"/api/flows/{name}/stock/B?waiting=1")["pieces"]], ["A"],
                         "A's piece waits for B")
        # "▶" on C: works on B's 2 pieces (through the valve), not on A's one; nothing from box 1 again
        r = box_run("C")
        self.assertEqual(r["inputs"], 2)
        st = self.wait(r["run_id"])
        self.assertEqual((st["jobs"], st["results"]), ({"DONE": 2}, 2))
        s = stock()
        self.assertEqual((s["B"]["here"], s["C"]["here"], s["C"]["ready"], s["A"]["here"]), (0, 2, 0, 1),
                         "like a conveyor: C took them from B; the results sit at C")
        with self.assertRaises(ApiError) as e:
            box_run("C")
        self.assertEqual(e.exception.code, "NOTHING_WAITING")

        # delete a result: gone from the box, from the run's results and from the box's numbers
        res = self.admin.json("GET", f"/api/flows/{name}/stock/C")["pieces"]
        self.assertEqual([p["kind"] for p in res], ["result", "result"])
        seconds = lambda: (self.admin.json("GET", f"/api/flows/{name}/stats")["stats"].get("C", {}).get("seconds") or {}).get("n", 0)  # noqa: E731
        self.assertEqual(seconds(), 2)
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [res[0]["id"]]})
        self.assertEqual(stock()["C"]["here"], 1)
        self.assertEqual(len(self.admin.json("GET", f"/api/runs/{r['run_id']}/results")), 1)
        self.assertEqual(seconds(), 1, "a deleted piece no longer counts")
        self.assertEqual(self.wipe(name, "C")["deleted"], 1, "all of box C")
        self.assertEqual(stock().get("C", {}).get("here", 0), 0)

    def test_p5_time_target_and_tokens_counted(self):
        t = "p5"
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 0.2})], [])
        self.workers(1, [t])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {}}], limits={"at_once": 1, "feed": {"all": True}, "stop": {"minutes": 1}})
        self.db.runs.update_one({"_id": run}, {"$set": {"series.until": self.db.runs.find_one({"_id": run})["created_at"]}})
        st = self.wait_state(run, ("stopped",), timeout=30)
        self.assertIn("ครบเวลา 1 นาที", st["stop"]["why"])

    def test_p6_run_only_on_chosen_machines(self):
        t = "p6"
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 0.1})], [])
        self.workers(2, [t], slots=2)
        deadline = time.time() + 60  # the second machine can take a while to join when the whole suite is running
        while not (w1 := self.db.workers.find_one({"name": {"$regex": "^test_p6.*-1$"}})) and time.time() < deadline:
            time.sleep(0.1)
        self.assertIsNotNone(w1, "the second machine joined")
        chosen = w1["_id"]
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(8)],
                         limits={"at_once": 1, "feed": {"n": 1}}, workers=[chosen])
        self.wait(run)
        self.assertEqual({j["lease"]["worker"] for j in self.db.jobs.find({"run_id": run})}, {chosen})

    def test_p7_live_picture_who_works_on_what(self):
        t = "p7"
        f = flow([box("S", requires=[t], executor={"type": "passthrough", "delay": 2.5})], [])
        self.workers(1, [t], slots=2)
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])
        deadline = time.time() + 30
        live = {}
        while time.time() < deadline:
            live = self.admin.json("GET", f"/api/runs/{run}")["live"]
            if len(live["claimed"].get("S", [])) == 2:
                break
            time.sleep(0.2)
        self.assertEqual(len(live["claimed"]["S"]), 2, "two sessions on box S")
        w = live["claimed"]["S"][0]["w"]
        self.assertEqual(live["workers"][w], "test_p7_live_picture-0")
        st = self.wait(run)
        self.assertEqual({r["box"] for r in st["live"]["recent"]}, {"S"}, "jobs that just finished, for the dots on the pipes")

    def test_p8_new_machine_waits_for_approval_pause_revoke(self):
        t = "p8"
        far = {"X-Join-Token": JOIN, "X-Forwarded-For": "203.0.113.9"}  # as if it came through the tunnel
        reg = Client(self.url).json("POST", "/api/workers/register", {"name": "บ้านน้า", "tags": [t]}, headers=far)
        self.assertFalse(reg["approved"])
        w = Client(self.url, reg["key"])
        with self.assertRaises(ApiError) as e:
            w.json("POST", "/api/worker/claim", {"tags": [t]})
        self.assertEqual(e.exception.code, "WORKER_PENDING")
        row = next(x for x in self.admin.json("GET", "/api/workers")["workers"] if x["worker_id"] == reg["worker_id"])
        self.assertEqual((row["approved"], row["online"]), (False, True), "the owner sees it waiting")
        self.admin.json("POST", f"/api/workers/{reg['worker_id']}/approve")
        f = flow([box("S", requires=[t])], [])
        run = self.start(f, [{"box": "S", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])
        self.admin.json("POST", f"/api/workers/{reg['worker_id']}/pause", {"paused": True})
        self.assertIsNone(w.json("POST", "/api/worker/claim", {"tags": [t]})["job"], "a paused machine takes nothing new")
        self.admin.json("POST", f"/api/workers/{reg['worker_id']}/pause", {"paused": False})
        job = w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]
        self.assertIsNotNone(job)
        r = self.admin.json("POST", f"/api/workers/{reg['worker_id']}/revoke")
        self.assertEqual(r["returned_jobs"], 1)
        self.assertEqual(self.db.jobs.find_one({"_id": job["job_id"]})["status"], "READY", "its job went back to the queue")
        with self.assertRaises(ApiError) as e:
            w.json("POST", "/api/worker/claim", {"tags": [t]})
        self.assertEqual(e.exception.code, "WORKER_REVOKED")
        self.admin.json("POST", f"/api/runs/{run}/cancel")
        reg2 = Client(self.url).json("POST", "/api/workers/register", {"name": "แปลกหน้า", "tags": [t]}, headers=far)
        self.admin.json("POST", f"/api/workers/{reg2['worker_id']}/reject")
        with self.assertRaises(ApiError) as e:
            Client(self.url, reg2["key"]).json("POST", "/api/worker/claim", {"tags": [t]})
        self.assertEqual(e.exception.code, "WORKER_UNKNOWN")

    def test_p10_busy_machine_stays_online(self):
        """A machine whose slots are all on long jobs does not come to claim; its heartbeats keep it online."""
        from datetime import datetime, timedelta, timezone
        t = "p10"
        reg = Client(self.url).json("POST", "/api/workers/register", {"name": "p10-busy", "tags": [t], "slots": 1},
                                    headers={"X-Join-Token": JOIN})
        w = Client(self.url, reg["key"])
        run = self.start(flow([box("S", requires=[t])], []), [{"box": "S", "port": "in", "blank": True, "data": {"n": 1}}])
        job = w.json("POST", "/api/worker/claim", {"tags": [t]})["job"]
        self.db.workers.update_one({"_id": reg["worker_id"]}, {"$set": {"last_seen": datetime.now(timezone.utc) - timedelta(minutes=10)}})
        mine = lambda: next(x for x in self.admin.json("GET", "/api/workers")["workers"] if x["worker_id"] == reg["worker_id"])  # noqa: E731
        self.assertFalse(mine()["online"])
        w.json("POST", f"/api/worker/jobs/{job['job_id']}/heartbeat", {"token": job["token"]})
        self.assertTrue(mine()["online"], "a heartbeat counts as seen")
        self.admin.json("POST", f"/api/runs/{run}/cancel")
        self.admin.json("POST", f"/api/workers/{reg['worker_id']}/revoke")

    def test_p9_run_presets_saved_per_flow(self):
        p = self.admin.json("POST", "/api/flows/t/run-presets", {"name": "ผลิตจริง", "settings": {"atOnce": 10, "feedOn": True, "feedN": 30}})
        self.assertEqual([x["name"] for x in self.admin.json("GET", "/api/flows/t/run-presets")], ["ผลิตจริง"])
        self.admin.json("PUT", f"/api/flows/t/run-presets/{p['id']}", {"name": "ผลิตจริง 2", "settings": {"atOnce": 4, "feedOn": True, "feedN": 4}})
        self.assertEqual([(x["id"], x["name"], x["settings"]["atOnce"]) for x in self.admin.json("GET", "/api/flows/t/run-presets")],
                         [(p["id"], "ผลิตจริง 2", 4)], "saved over, same id")
        self.admin.json("DELETE", f"/api/flows/t/run-presets/{p['id']}")
        self.assertEqual(self.admin.json("GET", "/api/flows/t/run-presets"), [])

    # ---- phase 7 10C: pipes to other factories
    def _factories(self, tag, a, b, autostart=False, slow=0.0):
        """Factory a: box A → send gate → inbox "ib" of factory b. Factory b: receive gate ib → box B (→ result);
        box K of b is a second start box that keeps a run of b going while slow > 0."""
        fa = {**flow([box("A", requires=[tag]), gate("S", "send", ["in"], [], factory=b, inbox="ib")],
                     [edge("A", "out", "S", "in")]), "name": a}
        fb = {**flow([gate("ib", "receive", [], ["out"], autostart=autostart), box("B", requires=[tag]),
                      box("K", requires=[tag], executor={"type": "passthrough", "delay": slow})],
                     [edge("ib", "out", "B", "in")]), "name": b}
        return fa, fb

    def _run_as(self, name, f, inputs, **kw):
        v = self.admin.json("POST", f"/api/flows/{name}/publish", f)
        return self.admin.json("POST", "/api/runs", {"version_id": v["version_id"], "inputs": inputs, **kw})

    def test_fac1_pieces_wait_in_the_other_factory_until_its_run_takes_them(self):
        tag = "x1"
        fa, fb = self._factories(tag, "x1-ส่ง", "x1-รับ")
        self.workers(1, [tag], slots=2)
        st = self.wait(self._run_as("x1-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(3)])["run_id"])
        self.assertEqual(st["results"], 0, "what went to the other factory is not a result here")
        self.assertIn("ส่งไป x1-รับ 3 ชิ้น", st["gates"]["S"]["detail"])
        self.assertEqual(self.admin.json("GET", "/api/flows/x1-รับ/inbox")["waiting"], {"ib": 3})
        # a run of the other factory without "เอาของที่รออยู่" leaves them waiting
        r0 = self._run_as("x1-รับ", fb, [{"box": "K", "port": "in", "data": {"k": 1}}])
        self.wait(r0["run_id"])
        self.assertEqual(self.admin.json("GET", "/api/flows/x1-รับ/inbox")["waiting"], {"ib": 3})
        r = self._run_as("x1-รับ", fb, [], inbox=True)
        self.assertEqual(r["from_inbox"], 3)
        st = self.wait(r["run_id"])
        got = sorted(x["data"]["n"] for x in self.admin.json("GET", f"/api/runs/{r['run_id']}/results"))
        self.assertEqual(got, [0, 1, 2], "each piece arrives once, with what it carried")
        self.assertEqual(st["jobs"], {"DONE": 3})
        self.assertEqual(self.admin.json("GET", "/api/flows/x1-รับ/inbox")["waiting"], {})

    def test_fac1p_path_walks_back_across_factories(self):
        """Phase 7 item 200 (owner 27 Nov 2026: "ผ่าน 1 2 3 4 5 ข้ามโรงงาน แล้วทำต่อ 1 2 3 4 5 บอสสามารถดูได้ … ต้องดูผลลัพท์
        ได้"): from a result of the receiving factory back to what was put in at ▶ in the sending one, station by
        station, each with what came out of it; a piece sent before the sender said its packet is followed too."""
        tag = "x1p"
        fa, fb = self._factories(tag, "x1p-ส่ง", "x1p-รับ")
        self.workers(1, [tag], slots=2)
        self.wait(self._run_as("x1p-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])["run_id"])
        r = self._run_as("x1p-รับ", fb, [], inbox=True)
        self.wait(r["run_id"])
        res = self.admin.json("GET", f"/api/runs/{r['run_id']}/results")
        self.assertEqual(len(res), 2)
        one = next(x for x in res if x["data"]["n"] == 1)

        def walk(pk=one["packet"]):
            return self.admin.json("GET", f"/api/runs/{r['run_id']}/path?packet={pk}")
        got = walk()
        self.assertEqual([(s["kind"], s["flow"], s.get("label")) for s in got["steps"]],
                         [("start", "x1p-ส่ง", None), ("box", "x1p-ส่ง", "A"), ("cross", "x1p-รับ", None), ("box", "x1p-รับ", "B")])
        start, a, cross, b = got["steps"]
        self.assertIn('"n": 1', start["data"], "what was put in at ▶, of this piece (not the other one)")
        self.assertIn('"n": 1', a["data"], "what came out of station A for this piece")
        self.assertEqual((cross["from_flow"], cross["send_gate"], cross["inbox"], cross["found"]), ("x1p-ส่ง", "S", "ib", True))
        self.assertEqual((b["packet"], b["status"], b["round"]), (one["packet"], "DONE", 1))
        self.assertEqual(got["total"]["stations"], 2)
        self.assertEqual(got["total"]["factories"], 2)
        self.assertEqual(a["blob_run"], a["run_id"], "its files are read through the run that made them")
        # sent before item 200: no packet in the inbox row, found by the row the run took and its files
        fdb = self.db.factory("x1p-รับ")
        fdb.packets.update_many({"run_id": r["run_id"]}, {"$unset": {"origin.from.packet": "", "origin.from.trace": ""}})
        self.db["factory_inbox"].update_many({"flow": "x1p-รับ"}, {"$unset": {"from.packet": "", "from.trace": ""}})
        old = walk()
        self.assertEqual([(s["kind"], s["flow"]) for s in old["steps"]], [(s["kind"], s["flow"]) for s in got["steps"]])
        self.assertEqual(old["steps"][0]["data"], start["data"])
        # one piece, said by its id; a piece of another run is not this run's
        with self.assertRaises(ApiError) as e:
            walk("pk_nothere")
        self.assertEqual(e.exception.code, "PIECE_NOT_FOUND")
        with self.assertRaises(ApiError) as e:
            self.admin.json("GET", f"/api/runs/{r['run_id']}/path?packet={one['packet']}&all=true")
        self.assertEqual(e.exception.status, 422, "a key the route does not know is refused")

    def test_fac1q_path_from_any_row_of_the_stock_window(self):
        """🧭 ดูเส้นทาง from the 📦 window, any box (owner 29 Nov 2026: "ปุ่มดูเส้นทาง มันมีให้กดแค่บางกล่อง บางกล่องอย่าง
        แบ๊คอัพหรือกล่องข้ามโรงงาน ปุ่มจะหายไป … ควรดูได้หมดนะ"): what waits in a 📥 ช่องรับ walks back into the sender,
        and so does its copy in a 🗄 กล่อง Backup, whose run is the sender's (asked through that run it is not found)."""
        tag, name = "x1q", "x1q-รับ"
        fa, fb = self._factories(tag, "x1q-ส่ง", name)
        fb["nodes"].append(gate("bk", "backup", [], []))
        self.admin.json("PUT", f"/api/flows/{name}", fb)
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", fb)["version_id"]
        self.workers(1, [tag], slots=2)
        self.wait(self._run_as("x1q-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": 7}}])["run_id"])
        pieces = lambda n: self.admin.json("GET", f"/api/flows/{name}/stock/{n}")["pieces"]  # noqa: E731
        path = lambda piece: self.admin.json("GET", f"/api/flows/{name}/path?piece={piece}")  # noqa: E731
        sent, = pieces("ib")
        self.assertEqual((sent["kind"], sent["id"][:3]), ("inbox", "ib_"))
        want = [("start", "x1q-ส่ง", None), ("box", "x1q-ส่ง", "A"), ("cross", name, None)]
        got = path(sent["id"])
        self.assertEqual([(s["kind"], s["flow"], s.get("label")) for s in got["steps"]], want)
        self.assertIn('"n": 7', got["steps"][1]["data"], "what station A made for this piece")
        self.assertEqual((got["steps"][2]["found"], got["steps"][2]["inbox"]), (True, "ib"))
        # its copy in a backup box: the same way back
        self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": "ib", "backup": "bk", "all": True})
        copy, = pieces("bk")
        self.assertEqual([(s["kind"], s["flow"], s.get("label")) for s in path(copy["id"])["steps"]], want)
        with self.assertRaises(ApiError) as e:  # what the window asked before: through the run the copy says
            self.admin.json("GET", f"/api/runs/{copy['path_run']}/path?packet={copy['id']}")
        self.assertEqual(e.exception.code, "PIECE_NOT_FOUND")
        # one row, said by an id of a kind the window lists
        for bad in ("tr_x1q", "pk_nothere"):
            with self.assertRaises(ApiError) as e:
                path(bad)
            self.assertEqual(e.exception.status, 422 if bad.startswith("tr_") else 404)

    def test_fac1s_a_kept_copy_keeps_its_way_when_runs_are_cleared(self):
        """Phase 7 item 255 (owner 3 Dec 2026: "ถ้างานเข้ากล่องแบ๊คอัพ แล้วรีกลับมา จะไม่สามารถดู "เส้นทาง" ของมันได้อีกเลย …
        หรือเป็นเพราะการที่ฉันเคลีย database" → "ทำทั้ง Backup และเก็บของ"): a copy in a 🗄 Backup or a 📥 กล่องเก็บของ has no
        run, so it outlives the runs cleared away; the way it came is saved with it then, passed on to the piece put back
        and to what a run makes of that, and its files are named so the sweep keeps them."""
        t, name = "x1s", "เส้นทางรอด-x1s"
        f = flow([box("A", requires=[t]), box("B", requires=[t]), gate("st", "store", ["in"], ["out"]), gate("bk", "backup", [], [])],
                 [edge("A", "out", "B", "in"), edge("A", "out", "st", "in")])
        self.workers(1, [t])
        doc = self.upload("ข่าว.md", "# ข่าวทดสอบ x1s")
        first = self.start_named(name, f, [{"box": "A", "port": "in", "items": [doc], "data": {"n": 5}}], range={"from": "A", "to": "A"})
        self.wait(first)
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", f)["version_id"]
        path = lambda piece: self.admin.json("GET", f"/api/flows/{name}/path?piece={piece}")  # noqa: E731
        kinds = lambda got: [(s["kind"], s.get("label")) for s in got["steps"]]  # noqa: E731
        self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": "A", "backup": "bk", "all": True})
        self.admin.json("POST", f"/api/flows/{name}/stock/to-store", {"version_id": vid, "node": "A", "store": "st", "move": False, "all": True})
        copy, = self.admin.json("GET", f"/api/flows/{name}/stock/bk")["pieces"]
        fdb = self.db.factory(name)
        st_copy = fdb.packets.find_one({"sink_port": "st:out", "run_id": None})
        self.assertIsNotNone(st_copy, "ก๊อปปี้ into the store: a copy of no run")
        live = kinds(path(copy["id"]))
        self.assertEqual(live, [("start", None), ("box", "A")], "while the run is there the way is walked as before")

        # the owner clears the runs away: their runs, jobs and pieces go, the copies of no run stay
        fdb.runs.delete_many({})
        fdb.jobs.delete_many({})
        fdb.packets.delete_many({"run_id": {"$ne": None}})
        for piece, where in ((copy["id"], "bk"), (st_copy["_id"], "st")):
            got = path(piece)
            self.assertEqual(kinds(got), [("start", None), ("box", "A"), ("saved", where)], f"the way saved going into {where}")
            a = got["steps"][1]
            self.assertTrue(a["saved"])
            self.assertIn('"n": 5', a["data"], "what A made for this piece, as it was")
            self.assertEqual([it["sha256"] for it in a["items"]], [doc["sha256"]])
            self.assertIsNone(a.get("log"), "no log is kept")
            self.assertEqual(got["total"]["stations"], 1)
        self.assertTrue(fdb.packets.find_one({"_id": copy["id"], "path_saved.files": doc["sha256"]}),
                        "its files are named, so the sweep keeps them (blobs.sweep keeps a file named anywhere)")

        # put back where it sat, then taken by a run of B: still the whole way, then B
        self.assertEqual(self.admin.json("POST", f"/api/flows/{name}/stock/restore",
                                         {"version_id": vid, "backup": "bk", "move": False, "all": True})["restored"], 1)
        back = fdb.packets.find_one({"restored_from": copy["id"]})
        self.assertEqual(kinds(path(back["_id"])), [("start", None), ("box", "A"), ("saved", "bk")])
        r = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "range": {"from": "B", "to": "B"}, "take": "first"})
        self.assertEqual(r["taken"], 1)
        self.wait(r["run_id"])
        res, = self.admin.json("GET", f"/api/runs/{r['run_id']}/results")
        got = self.admin.json("GET", f"/api/runs/{r['run_id']}/path?packet={res['packet']}")
        self.assertEqual(kinds(got), [("start", None), ("box", "A"), ("saved", "bk"), ("box", "B")])
        self.assertEqual(got["total"]["stations"], 2)

        # a piece of no copy whose run was cleared says so, as before
        fdb.packets.update_one({"_id": back["_id"]}, {"$unset": {"path_saved": ""}})
        self.assertEqual(kinds(path(back["_id"])), [("gone", None)])

    def test_fac1k_a_cabinet_sends_trend_news_first_when_the_other_factory_has_room(self):
        """Phase 7 item 256, 🗂 ตู้เอกสาร (owner 3 Dec 2026: "คอนเซปคือ "ทำก่อน" มันจะทำข่าวติดเทรนก่อน พอทำจนหมด ถึงจะทำข่าว
        ที่ไม่ติดเทรน" · the team: "1 ทอง 2 ฟุตบอล 3 ข่าวมันไก่ … ทำทองก่อนจนหมด แล้วค่อยทำฟุตบอล" · "เฝ้า 2 เราจะไม่แตะ" ·
        picked "ส่งเมื่อเฝ้า 2 ว่าง"): news waits in the cabinet; the Server sends the top of its queue (the Note's order,
        read when sending) only while the other factory has fewer than `room` of what it sent not started; the way out
        closed sends nothing; what waited longer than its days is thrown away; "ปล่อยออก" and a pipe to a box are refused."""
        from datetime import timedelta
        tag, a, b = "x1k", "x1k-ตู้", "x1k-รับ"
        qa = urllib.parse.quote(a)
        note = self.admin.json("POST", f"/api/flows/{qa}/notes", {"name": "ลำดับเทรนด์", "text": "หมายเหตุ: คนหาเทรนด์แก้\n1 ทอง: ทอง, gold\n2 ฟุตบอล\n"})
        cab = gate("cab", "store", ["in"], ["out"], mode="cabinet", note=note["id"], field="title", room=2, keep_days=7, open=True)
        fa = {**flow([box("A", requires=[tag]), cab, gate("S", "send", ["in"], [], factory=b, inbox="ib")],
                     [edge("A", "out", "cab", "in"), edge("cab", "out", "S", "in")]), "name": a}
        fb = {**flow([gate("ib", "receive", [], ["out"], autostart=False), box("B", requires=[tag])], [edge("ib", "out", "B", "in")]), "name": b}
        self.admin.json("POST", f"/api/flows/{urllib.parse.quote(b)}/publish", fb)
        self.workers(1, [tag], slots=4)
        central = self.db.client[self.dbname]["factory_inbox"]

        def waiting(n, why):
            deadline = time.time() + 20
            while time.time() < deadline:
                got = sorted(d["data"]["title"] for d in central.find({"flow": b, "status": "waiting"}))
                if len(got) >= n:
                    time.sleep(1.5)  # nothing more comes after it
                    got = sorted(d["data"]["title"] for d in central.find({"flow": b, "status": "waiting"}))
                    self.assertEqual(len(got), n, why)
                    return got
                time.sleep(0.3)
            self.fail(f"{why}: {n} waiting at {b}, got {got}")

        titles = ["ราคาทองขึ้น", "ฟุตบอลไทยชนะ", "มันไก่อร่อย", "Gold hits a record", "หุ้นตก", "Golden era of chips"]
        self.wait(self._run_as(a, fa, [{"box": "A", "port": "in", "data": {"title": t}} for t in titles])["run_id"])
        self.assertEqual(waiting(2, "room 2: two go, the gold ones (gold of 'Golden' is not the word gold)"),
                         ["Gold hits a record", "ราคาทองขึ้น"])
        info = self.admin.json("GET", f"/api/flows/{qa}/stock")["boxes"]["cab"]["cabinet"]
        self.assertEqual((info["counts"], info["other"], info["pending"]),
                         ([{"name": "ทอง", "n": 0}, {"name": "ฟุตบอล", "n": 1}], 3, 2), info)

        # the trend-finder changes the Note: what waits is reordered at once; the other factory works on what it got.
        # Its run is let to end with the way out closed: while a run of it goes, what the cabinet sends goes straight
        # into that run (right, but the test could not tell which two were sent next)
        self.admin.json("PUT", f"/api/flows/{qa}/notes/{note['id']}", {"text": "1 มันไก่\n2 ทอง\n3 ฟุตบอล\n"})
        self.admin.json("POST", "/api/valves", {"flow": a, "gate": "cab", "open": False})
        self.wait(self._run_as(b, fb, [], inbox=True)["run_id"])
        time.sleep(1.5)
        self.assertEqual(central.count_documents({"flow": b, "status": "waiting"}), 0, "closed: nothing sent")
        self.admin.json("POST", "/api/valves", {"flow": a, "gate": "cab", "open": True})
        self.assertEqual(waiting(2, "what it got was done: two more, the Note's new order"), ["ฟุตบอลไทยชนะ", "มันไก่อร่อย"])

        # the way out closed: nothing goes, nothing is thrown away
        self.admin.json("POST", "/api/valves", {"flow": a, "gate": "cab", "open": False})
        self.wait(self._run_as(b, fb, [], inbox=True)["run_id"])
        self.wait(self._run_as(a, fa, [{"box": "A", "port": "in", "data": {"title": "ทองเก่า"}}])["run_id"])
        time.sleep(2)
        self.assertEqual(central.count_documents({"flow": b, "status": "waiting"}), 0, "closed: nothing sent")
        fdb = self.db.factory(a)
        old = fdb.packets.find_one({"sink_port": "cab:out", "data.title": "ทองเก่า"})
        fdb.packets.update_one({"_id": old["_id"]}, {"$set": {"created_at": old["created_at"] - timedelta(days=8)}})
        self.admin.json("POST", "/api/valves", {"flow": a, "gate": "cab", "open": True})
        self.assertEqual(waiting(2, "open again: what is left goes, news first, the 8-day-old one is not sent"),
                         ["Golden era of chips", "หุ้นตก"])
        self.assertTrue(fdb.packets.find_one({"_id": old["_id"]})["deleted"], "more than 7 days in the cabinet: thrown away")
        sent = fdb.packets.find_one({"sink_port": "cab:out", "data.title": "ราคาทองขึ้น"})
        self.assertEqual(sent["cab_sent"]["topic"], "ทอง", "why it went when it did, kept with it")
        # waking the other factory after a send: a FactoryDB refuses bool(), `for_flow(...) or f` raised in the loop
        # (the real Server said it 20 times, 4 Dec 2026) and the cabinets after it waited a tick
        self.server_log.flush()
        self.assertNotIn("document cabinets:", (self.tmp / "server.log").read_text("utf-8", "replace"))

        # it sends by itself: no "ปล่อยออก", and its way out goes to one "ส่งไปโรงงานอื่น" only
        vid = self.admin.json("POST", f"/api/flows/{qa}/publish", fa)["version_id"]
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs/release", {"version_id": vid, "gate": "cab"})
        self.assertEqual(e.exception.code, "CABINET_SENDS_ITSELF")
        to_box = {**fa, "nodes": fa["nodes"] + [box("C", requires=[tag])], "edges": fa["edges"] + [edge("cab", "out", "C", "in")]}
        self.assertIn("CABINET_OUT", {i["code"] for i in self.admin.json("POST", "/api/compile", to_box)["issues"] if i["level"] == "error"})
        bad = {**fa, "nodes": [n if n["id"] != "cab" else {**n, "gate": {**n["gate"], "room": 0}} for n in fa["nodes"]]}
        self.assertTrue([i for i in self.admin.json("POST", "/api/compile", bad)["issues"] if i["level"] == "error" and i.get("node") == "cab"],
                        "room 0 refused, in Thai")

    def test_fac1k2_what_comes_in_goes_to_a_run_that_works_on_it_and_the_cabinet_counts_every_copy(self):
        """Phase 8 item 282 (owner 18 Dec 2026: "เฝ้า1 v2 ตอนส่งไปเฝ้า 2 v2 มันมีงานคาอยู่ในตู้ แต่งานไม่ไหลต่อ"): เฝ้า 2 v2
        ran its first box in one run and the boxes after it in a newer one. What the cabinet sent went into the newer
        run, stopped at the edge of its range before the first box, and stayed there; the cabinet read that copy only
        and counted the piece as not started, though an older run had worked on a second copy of it. A piece now goes
        to a going run whose range lets it on past the inbox, and a piece is started when any copy of it is."""
        from anvil import cabinet
        ta, tb, a, b = "x1k2a", "x1k2b", "x1k2-ส่ง", "x1k2-รับ"
        fa = {**flow([box("A", requires=[ta]), gate("S", "send", ["in"], [], factory=b, inbox="ib")], [edge("A", "out", "S", "in")]), "name": a}
        fb = {**flow([gate("ib", "receive", [], ["out"], autostart=False), box("B1", requires=[tb]), box("B2", requires=[tb])],
                     [edge("ib", "out", "B1", "in"), edge("B1", "out", "B2", "in")]), "name": b}
        whole = self._run_as(b, fb, [{"box": "B1", "port": "in", "blank": True, "data": {"n": "keep"}}])["run_id"]  # no machine for tb yet: going
        vid = self.admin.json("POST", f"/api/flows/{urllib.parse.quote(b)}/publish", fb)["version_id"]
        late = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [{"box": "B2", "port": "in", "blank": True, "data": {"n": "late"}}],
                                                     "range": {"from": "B2", "to": "B2"}})["run_id"]  # newer, B2 only
        self.workers(1, [ta], slots=2)
        self.wait(self._run_as(a, fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": "sent"}}])["run_id"])
        central = self.db.client[self.dbname]["factory_inbox"]
        doc = central.find_one({"flow": b, "data.n": "sent"})
        self.assertEqual((doc["status"], doc["run_id"]), ("taken", whole), "the newest run starts at B2: the piece goes to the one that has B1")
        fdb = self.db.factory(b)
        copy = fdb.packets.find_one({"origin.from.packet": doc["from"]["packet"]})
        self.assertFalse(copy.get("dropped"), "it waits for B1 in the run that has it, not stopped at the edge of a range")
        self.assertFalse(cabinet._started(fdb, doc), "its B1 job: no machine took it yet")
        # a stale copy at the edge of the newer run's range, as the old way left them: it does not decide
        fdb.packets.insert_one({"_id": "pk_x1k2_stale", "run_id": late, "trace": "tr_x1k2_stale", "dropped": True,
                                "drop_reason": "OUT_OF_RANGE", "origin": {"box": "ib", "port": "out", "from": doc["from"]}})
        self.workers(1, [tb], slots=2)
        self.wait(whole)
        self.wait(late)
        self.assertTrue(cabinet._started(fdb, doc), "a machine worked on one copy: started, the stale copy beside it or not")

    def test_fac1r_a_box_that_asks_reads_the_way_of_what_it_got(self):
        """Phase 7 item 222 (owner 29 Nov 2026: a box "ทำรีพอท" — "งานอะไรที่ไหลเข้ากล่องนี้ มันจะกลายเป็นรีพอท html"):
        a box with piece-path in its requires gets ANVIL_PATH_URL + ANVIL_JOB_TOKEN, and through them the 🧭 way of each
        piece the AND gate handed it (by leg), a file on that way, and where the same story went in the run (a lane
        that parked its piece and so never reached the gate). A box that did not ask gets neither."""
        t = "x1r"
        write = self.upload("เขียน.py", """
            import os, pathlib
            out = pathlib.Path(os.environ["ANVIL_OUT"]) / "out"
            (out / "12860099.md").write_text("# พาดหัวทดสอบ\\n\\nย่อหน้าเปิดของข่าวทดสอบที่ยาวพอจะเป็นย่อหน้าเปิด", encoding="utf-8")
        """)
        judge = self.upload("ตรวจ.py", """
            import os, pathlib
            text = pathlib.Path("in/in/12860099.md").read_text(encoding="utf-8")
            out = pathlib.Path(os.environ["ANVIL_OUT"]) / "out"
            (out / "[71.5]12860099.md").write_text(text, encoding="utf-8")
            (out / "_ผลประเมิน-รอบ1-12860099.md").write_text("# [71.5] ผลประเมิน", encoding="utf-8")
        """)
        park = self.upload("พัก.py", """
            import os, pathlib
            (pathlib.Path(os.environ["ANVIL_OUT"]) / "พัก" / "เหตุ.md").write_text("ยังแปลงไม่ได้", encoding="utf-8")
        """)
        read = self.upload("อ่านทาง.py", """
            import json, os, pathlib, urllib.request
            out = pathlib.Path(os.environ["ANVIL_OUT"]) / "out"
            url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
            if not url:
                (out / "ไม่มีทาง.json").write_text(json.dumps({"token": bool(token)}), encoding="utf-8")
                raise SystemExit(0)
            get = lambda tail="": urllib.request.urlopen(urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token}), timeout=30).read()
            got = json.loads(get())
            # each file the judge wrote is a piece of its own: both came in on the leg, by the same way
            pc = next(p for p in got["pieces"] if any(i["name"].startswith("[71.5]") for i in p["items"]))
            draft = pc["steps"][1]["items"][0]
            (out / "สรุป.json").write_text(json.dumps({
                "n": len(got["pieces"]), "leg": pc.get("leg"), "labels": [s.get("label") for s in pc["steps"]],
                "story": sorted([s["label"], s["out"]] for s in got["story"]),
                "draft": get("/files/" + draft["sha256"]).decode("utf-8")}, ensure_ascii=False), encoding="utf-8")
        """)
        py = lambda f: {"type": "python", "scripts": [f], "main": f["name"]}  # noqa: E731
        nodes = [box("S", requires=[t], executor=py(write), label="1.2 เขียน"),
                 box("J", requires=[t], executor=py(judge), label="1.4 กรรมการ"),
                 box("P", outs=("แฟ้ม", "พัก"), requires=[t], executor=py(park), label="3.1 แปลง"),
                 gate("all", "and", ["ฉบับนักเขียนคนแรก", "ฉบับสูตร 2"], ["out"], mode="all"),
                 box("R", requires=[t, "piece-path"], executor=py(read), label="ทำรีพอท"),
                 box("R0", requires=[t], executor=py(read), label="ไม่ได้ขอ")]
        edges = [edge("S", "out", "J", "in"), edge("S", "out", "P", "in"), edge("J", "out", "all", "ฉบับนักเขียนคนแรก"),
                 edge("P", "แฟ้ม", "all", "ฉบับสูตร 2"), edge("all", "out", "R", "in"), edge("all", "out", "R0", "in")]
        self.workers(1, [t], slots=2)  # the judge and the parking lane often finish in the same instant (item 223)
        run = self.start(flow(nodes, edges), [{"box": "S", "port": "in", "blank": True}])
        st = self.wait(run, timeout=120)
        self.assertEqual(st["jobs"], {"DONE": 5}, st)
        files = {it["name"]: it for r in self.admin.json("GET", f"/api/runs/{run}/results") for it in r["items"]}
        got = json.loads(self.body(files["สรุป.json"]))
        self.assertEqual((got["n"], got["leg"]), (2, "ฉบับนักเขียนคนแรก"), "the judge's two files, each a piece, on its leg")
        self.assertEqual(got["labels"], [None, "1.2 เขียน", "1.4 กรรมการ"], "▶ → เขียน → กรรมการ, the piece the judge passed")
        self.assertTrue(got["draft"].startswith("# พาดหัวทดสอบ"), "a file on the way, read through the job")
        self.assertIn(["3.1 แปลง", ["พัก"]], got["story"], "the lane that never reached the gate: where it went, by which way")
        self.assertEqual(json.loads(self.body(files["ไม่มีทาง.json"])), {"token": False}, "a box that did not ask gets neither")

    def test_fac1b_a_group_run_sends_on_to_the_other_factory(self):
        """Phase 7 item 112 (17 Nov 2026, the team's report: Big ran the group "เขียนบทความ" of บทความทั่วไป Part 1, ART001
        stopped in front of "ส่งไป Part 2" as out of the range, and Part 2 never got it): a group run sends what it
        finished on through a send gate right after it; a piece that waits in front of a send gate counts as waiting
        for it, and "ทำต่อของที่คาอยู่" of the whole factory sends it on."""
        tag = "x1b"
        fa = {**flow([box("A", requires=[tag]), gate("v", "valve", ["in"], ["out"], open=True),
                      gate("S", "send", ["in"], [], factory="x1b-รับ", inbox="ib")],
                     [edge("A", "out", "v", "in"), edge("v", "out", "S", "in")]), "name": "x1b-ส่ง"}
        _, fb = self._factories(tag, "x1b-ส่ง", "x1b-รับ")
        self.admin.json("POST", "/api/flows/x1b-รับ/publish", fb)
        self.workers(1, [tag], slots=2)
        r = self._run_as("x1b-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}], range={"boxes": ["A"], "label": "เขียน"},
                         limits={"at_once": 1, "feed": {"n": 1}})
        st = self.wait(r["run_id"])
        self.assertEqual(st["range"]["out_of_range"], 0, st["range"])
        self.assertEqual(self.admin.json("GET", "/api/flows/x1b-รับ/inbox")["waiting"], {"ib": 1}, "the group's work went on to the other factory")
        # the way out closed: what the next run of A makes waits in front of the valve, for the send gate
        self.admin.json("POST", "/api/valves", {"flow": "x1b-ส่ง", "gate": "v", "open": False})
        st = self.wait(self._run_as("x1b-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": 2}}])["run_id"])
        self.admin.json("POST", "/api/valves", {"flow": "x1b-ส่ง", "gate": "v", "open": True})
        stock = self.admin.json("GET", "/api/flows/x1b-ส่ง/stock")["boxes"]
        self.assertEqual(stock.get("S", {}).get("ready"), 1, stock)
        vid = self.db.runs.find_one({"_id": r["run_id"]})["version_id"]
        t = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [], "take": "all"})
        self.assertEqual(t["taken"], 1)
        self.wait(t["run_id"])
        self.assertEqual(self.admin.json("GET", "/api/flows/x1b-รับ/inbox")["waiting"], {"ib": 2})
        self.assertNotIn("S", {k for k, v in self.admin.json("GET", "/api/flows/x1b-ส่ง/stock")["boxes"].items() if v.get("ready")})

    def test_fac2_a_going_run_of_the_other_factory_takes_pieces_at_once(self):
        tag = "x2"
        fa, fb = self._factories(tag, "x2-ส่ง", "x2-รับ", slow=6)
        # its database is made now: its 30 indexes took 5 of the 6 seconds K works, then the run of x2-รับ was over
        self.admin.json("POST", "/api/flows/x2-ส่ง/publish", fa)
        self.workers(1, [tag], slots=3)
        rb = self._run_as("x2-รับ", fb, [{"box": "K", "port": "in", "data": {"k": 1}}])["run_id"]
        deadline = time.time() + 30
        while self.admin.json("GET", f"/api/runs/{rb}")["jobs"].get("CLAIMED", 0) < 1 and time.time() < deadline:
            time.sleep(0.2)
        st = self.wait(self._run_as("x2-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": i}} for i in range(2)])["run_id"])
        self.assertEqual(self.admin.json("GET", "/api/flows/x2-รับ/inbox")["waiting"], {}, "nothing waits")
        st = self.wait(rb)
        got = sorted(x["data"]["n"] for x in self.admin.json("GET", f"/api/runs/{rb}/results") if "n" in (x["data"] or {}))
        self.assertEqual(got, [0, 1])
        self.assertIn("รับมา 2 ชิ้น", st["gates"]["ib"]["detail"])
        # phase 7 10D: each factory keeps its runs in its own database; the pieces crossed in one transaction
        da, db_ = self.db.factory("x2-ส่ง"), self.db.factory("x2-รับ")
        self.assertNotEqual(da.name, db_.name)
        self.assertIsNone(da.runs.find_one({"_id": rb}))
        self.assertEqual(db_.runs.find_one({"_id": rb})["name"], "x2-รับ")
        self.assertEqual(db_.jobs.count_documents({"run_id": rb, "box": "B"}), 2)
        self.assertEqual(da.jobs.count_documents({"box": "B"}), 0, "nothing of the other factory is mixed in")
        self.assertNotIn("jobs", self.db.central.list_collection_names(), "the central database keeps no jobs")
        key = self.db.central.factory_dbs.find_one({"name": "x2-รับ"})["_id"]
        self.assertTrue(rb.startswith(f"run_{key}_"), "a run's id says which factory it is in")

    def test_fac3_an_inbox_can_start_its_factory_by_itself(self):
        tag = "x3"
        fa, fb = self._factories(tag, "x3-ส่ง", "x3-รับ", autostart=True)
        self.admin.json("PUT", "/api/flows/x3-รับ", fb)  # what starts is the saved flow
        self.workers(1, [tag], slots=2)
        self.wait(self._run_as("x3-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": 7}}])["run_id"])
        deadline = time.time() + 30
        run = None
        while time.time() < deadline and not run:
            run = self.db.runs.find_one({"name": "x3-รับ", "trigger.inbox": "ib"})
            time.sleep(0.3)
        self.assertIsNotNone(run, "the Server started a run of the other factory")
        self.wait(run["_id"])
        self.assertEqual([x["data"] for x in self.admin.json("GET", f"/api/runs/{run['_id']}/results")], [{"n": 7}])
        self.assertEqual(self.admin.json("GET", "/api/flows/x3-รับ/inbox")["waiting"], {})

    def test_fac3c_the_layout_page_finds_the_run_the_server_started(self):
        """The run bar of a run the Server started by itself (pieces came in, "start by itself" on): the layout page
        asks GET /api/flows/{name}/server-run and gets it while it still goes · not a run the owner started ·
        nothing once it is cancelled."""
        tag = "x3c"  # no machine has this tag: the run stays going
        _, fb = self._factories(tag, "x3c-ส่ง", "x3c-รับ", autostart=True)
        self.admin.json("PUT", "/api/flows/x3c-รับ", fb)
        ask = lambda: self.admin.json("GET", "/api/flows/x3c-รับ/server-run")["run"]  # noqa: E731
        self.assertIsNone(ask())
        a = self.upload("a.md", "หนึ่ง")
        self.admin.json("POST", "/api/flows/x3c-รับ/inbox/import", {"inbox": "ib", "pieces": [{"items": [a]}]})
        deadline, got = time.time() + 30, None
        while time.time() < deadline and not got:
            got = ask()
            time.sleep(0.3)
        self.assertIsNotNone(got, "the Server started a run by itself and the page finds it")
        self.assertEqual(got["why"], "inbox")
        # (a run that still goes takes what comes in, so the owner's own run is started only now)
        mine = self._run_as("x3c-รับ", fb, [{"box": "K", "port": "in", "data": {"k": 1}}])
        self.assertEqual(ask()["run_id"], got["run_id"], "not the run the owner started: that one has its bar already")
        self.assertEqual(self.db.runs.find_one({"_id": got["run_id"]})["trigger"], {"inbox": ["ib"]})
        self.assertIsNone(self.admin.json("GET", "/api/flows/ไม่มีโรงงานนี้/server-run")["run"])
        self.admin.json("POST", f"/api/runs/{got['run_id']}/cancel", {})
        self.assertIsNone(ask(), "a cancelled run has no bar to bring up (the owner's run still goes)")
        self.admin.json("POST", f"/api/runs/{mine['run_id']}/cancel", {})

    def test_fac3b_files_and_a_folder_imported_into_an_inbox(self):
        """"นำเข้าไฟล์ / โฟลเดอร์" on a receive gate: each file one piece, or a folder as one piece; they wait,
        then a run that takes what waits works on them (no sending factory at all)."""
        tag = "x3b"
        _, fb = self._factories(tag, "x3b-ส่ง", "x3b-รับ")
        self.workers(1, [tag], slots=2)
        a, b = self.upload("a.md", "หนึ่ง"), self.upload("b.md", "สอง")
        sub = self.upload("c.md", "สาม")
        imp = lambda pieces: self.admin.json("POST", "/api/flows/x3b-รับ/inbox/import", {"inbox": "ib", "pieces": pieces})  # noqa: E731
        self.assertEqual(imp([{"items": [a]}, {"items": [b]}]), {"waiting": 2, "taken": 0})
        self.assertEqual(imp([{"items": [{**a, "name": "ชุด/a.md"}, {**sub, "name": "ชุด/ย่อย/c.md"}], "data": {"folder": "ชุด"}}]),
                         {"waiting": 1, "taken": 0})
        self.assertEqual(self.admin.json("GET", "/api/flows/x3b-รับ/inbox")["waiting"], {"ib": 3})
        with self.assertRaises(ApiError):
            imp([{"items": [{"name": "x.md", "sha256": "0" * 64, "size": 1}]}])  # never uploaded
        with self.assertRaises(ApiError):
            imp([])
        r = self._run_as("x3b-รับ", fb, [], inbox=True)
        self.assertEqual(r["from_inbox"], 3)
        self.wait(r["run_id"])
        res = self.admin.json("GET", f"/api/runs/{r['run_id']}/results")
        self.assertEqual(sorted(len(x["items"]) for x in res), [1, 1, 2], "the folder stayed one piece")
        self.assertEqual(self.admin.json("GET", "/api/flows/x3b-รับ/inbox")["waiting"], {})

    def test_fac3c_a_run_of_what_waits_takes_nothing_that_comes_later(self):
        """Phase 7 item 266 (owner 5 Dec 2026, "แก้ได้เลย"): ▶ on เฝ้า 2's box 2.1, 1 piece of what waited, took 5:
        each job it began let 🗂 ตู้เอกสาร send one more, and what reached the inbox went straight into the going run.
        A run of "ทำต่อของที่คาอยู่" takes what waited when it began (so many, or the ones picked), never what comes
        later: that waits in the inbox. A run of "เอาของที่รออยู่" (no take) still takes what comes while it goes."""
        tag = "x3g"
        _, fb = self._factories(tag, "x3g-ส่ง", "x3g-รับ", slow=3.0)
        a, b, c = self.upload("a.md", "หนึ่ง"), self.upload("b.md", "สอง"), self.upload("c.md", "สาม")
        imp = lambda x: self.admin.json("POST", "/api/flows/x3g-รับ/inbox/import", {"inbox": "ib", "pieces": [{"items": [x]}]})  # noqa: E731
        imp(a)
        imp(b)
        r = self._run_as("x3g-รับ", fb, [], range={"from": "B", "to": "B"}, take="first",
                         limits={"at_once": 1, "feed": {"n": 1}})
        self.assertEqual(r["taken"], 1)
        # no machine yet: its job waits, the run is going
        self.assertEqual(imp(c), {"waiting": 1, "taken": 0}, "what came later waits, the run took its 1 piece only")
        self.assertEqual(self.admin.json("GET", "/api/flows/x3g-รับ/inbox")["waiting"], {"ib": 2})
        self.workers(1, [tag], slots=2)
        self.wait(r["run_id"])
        self.assertEqual(len(self.admin.json("GET", f"/api/runs/{r['run_id']}/results")), 1)
        self.assertEqual(self.admin.json("GET", "/api/flows/x3g-รับ/inbox")["waiting"], {"ib": 2})
        # a run that took what waits (no take, 📥 inbox) and is still going takes what comes while it goes
        d = self.upload("d.md", "สี่")
        r2 = self._run_as("x3g-รับ", fb, [{"box": "K", "port": "in", "data": {"k": 1}}], inbox=True)
        self.assertEqual(r2["from_inbox"], 2)
        self.assertEqual(imp(d), {"waiting": 0, "taken": 1}, "box K (3 s) keeps it going")
        self.assertEqual(self.wait(r2["run_id"])["results"], 4)
        self.assertEqual(self.admin.json("GET", "/api/flows/x3g-รับ/inbox")["waiting"], {})

    def test_fac3d_what_waits_in_an_inbox_is_listed_where_it_is_counted(self):
        """Owner 19 Nov 2026: "มันขึ้นว่ามีงานคา 1ชิ้น แต่พอกดดูงาน มันไม่มีงาน". What waits in a 📥 ช่องรับ counts there
        ("คา") and for the box after it ("รอทำ"): both lists show it, with where it came from; ↑↓ orders it, 🗑 throws
        it away (one, or the whole inbox), and the counts follow."""
        _, fb = self._factories("x3d", "x3d-ส่ง", "x3d-รับ")
        self.admin.json("PUT", "/api/flows/x3d-รับ", fb)
        a, b = self.upload("a.md", "หนึ่ง"), self.upload("b.md", "สอง")
        imp = lambda items: self.admin.json("POST", "/api/flows/x3d-รับ/inbox/import", {"inbox": "ib", "pieces": [{"items": items}]})  # noqa: E731
        imp([a])
        at = lambda node, w=0: self.admin.json("GET", f"/api/flows/x3d-รับ/stock/{node}" + ("?waiting=1" if w else ""))  # noqa: E731
        got = at("ib")
        self.assertEqual(([p["kind"] for p in got["pieces"]], got["more"]), (["inbox"], 0), "listed before the factory ever ran")
        self.admin.json("POST", "/api/flows/x3d-รับ/publish", fb)
        imp([b])
        self.assertEqual(self.admin.json("GET", "/api/flows/x3d-รับ/stock")["boxes"]["ib"]["here"], 2)
        got = at("ib")
        self.assertEqual(([p["items"][0]["name"] for p in got["pieces"]], got["more"]), (["b.md", "a.md"], 0), "newest first")
        self.assertEqual({(p["kind"], p["sender"], tuple(p["to"])) for p in got["pieces"]}, {("inbox", "นำเข้าเอง", ("B",))})
        wait = at("B", 1)
        self.assertEqual([(p["kind"], p["from"], p["items"][0]["name"]) for p in wait["pieces"]],
                         [("waiting", "ib", "a.md"), ("waiting", "ib", "b.md")], "what waits for B, oldest first")
        ids = [p["id"] for p in wait["pieces"]]
        self.assertEqual(self.admin.json("POST", "/api/flows/x3d-รับ/stock/order", {"ids": ids[::-1]})["ordered"], 2)
        self.assertEqual([p["id"] for p in at("B", 1)["pieces"]], ids[::-1], "↑↓ moved them")
        self.assertEqual(self.admin.json("POST", "/api/flows/x3d-รับ/stock/delete", {"ids": [ids[0]]})["deleted"], 1)
        self.assertEqual([p["id"] for p in at("ib")["pieces"]], [ids[1]])
        self.assertEqual(self.wipe("x3d-รับ", "ib")["deleted"], 1)
        self.assertEqual(at("ib")["pieces"], [])
        self.assertEqual(self.admin.json("GET", "/api/flows/x3d-รับ/inbox")["waiting"], {})
        self.assertEqual(self.db["factory_inbox"].count_documents({"flow": "x3d-รับ", "status": "thrown"}), 2, "kept, marked thrown away")

    def test_fac3e_what_waits_in_an_inbox_is_backed_up_and_put_back_there(self):
        """Phase 7 item 199 (owner 27 Nov 2026, "off 2": 7 pieces off 1 sent, "ฉันจะดูดงานเข้ากล่องแบ๊คอัพ มันดูดไม่ได้"):
        🗄 แบ็กอัป copies what waits in a 📥 ช่องรับ (it stays waiting there), not twice · ↩ คืนที่เดิม puts it back waiting
        in that inbox, from the same sender, and not while it still waits there · a run takes it like any sent piece ·
        "คืนแล้วลบสำเนา": the copy goes once a run took the piece put back."""
        tag, name = "x3e", "x3e-รับ"
        _, fb = self._factories(tag, "x3e-ส่ง", name)
        fb["nodes"].append(gate("bk", "backup", [], []))
        self.admin.json("PUT", f"/api/flows/{name}", fb)
        vid = self.admin.json("POST", f"/api/flows/{name}/publish", fb)["version_id"]
        a, b = self.upload("a.md", "หนึ่ง"), self.upload("b.md", "สอง")
        self.admin.json("POST", f"/api/flows/{name}/inbox/import", {"inbox": "ib", "pieces": [{"items": [a], "data": {"folder": "12860144"}},
                                                                                             {"items": [b]}]})
        at = lambda n, k="here": self.admin.json("GET", f"/api/flows/{name}/stock")["boxes"].get(n, {}).get(k, 0)  # noqa: E731
        pieces = lambda n, w=0: self.admin.json("GET", f"/api/flows/{name}/stock/{n}?waiting={w}")["pieces"]  # noqa: E731
        put = lambda **b: self.admin.json("POST", f"/api/flows/{name}/stock/backup", {"version_id": vid, "node": "ib", "backup": "bk", **b})  # noqa: E731
        back = lambda **b: self.admin.json("POST", f"/api/flows/{name}/stock/restore", {"version_id": vid, "backup": "bk", "move": False, **b})  # noqa: E731
        waiting = lambda: self.admin.json("GET", f"/api/flows/{name}/inbox")["waiting"]  # noqa: E731
        self.assertEqual({tuple(p["backed_up"]) for p in pieces("ib")}, {()}, "no copy yet, and it is said")

        self.assertEqual(put(all=True), {"backed_up": 2, "already": 0, "backup": "bk"})
        self.assertEqual((waiting(), at("bk")), ({"ib": 2}, 2), "a copy: both still wait in the inbox")
        self.assertEqual(put(all=True)["already"], 2, "not kept twice")
        self.assertEqual({tuple(p["backed_up"]) for p in pieces("ib")}, {("bk",)})
        copies = pieces("bk")
        self.assertEqual({(p["kind"], p["home"]["label"], p["state"], tuple(p["waits_for"])) for p in copies}, {("backup", "ib", "there", ("B",))})
        self.assertEqual(back(all=True), {"restored": 0, "already": 2, "stayed": 0, "drop_later": 0, "took_before": {}},
                         "still waiting in the inbox: not put back twice")

        # thrown away from the inbox: put back there, from the same sender, marked where from
        gone = [p for p in pieces("ib") if p["items"][0]["name"] == "a.md"][0]
        self.admin.json("POST", f"/api/flows/{name}/stock/delete", {"ids": [gone["id"]]})
        self.assertEqual(waiting(), {"ib": 1})
        self.assertEqual(back(all=True), {"restored": 1, "already": 1, "stayed": 0, "drop_later": 0, "took_before": {}})
        self.assertEqual(waiting(), {"ib": 2})
        again = [p for p in pieces("ib") if p["items"][0]["name"] == "a.md"][0]
        self.assertEqual((again["kind"], again["sender"], again["restored"]["from"], again["restored"]["by"]), ("inbox", "นำเข้าเอง", "bk", "หัวหน้า"))
        # owner 3 Dec 2026: 🎯 โหมดโฟกัส (what waits for B) tells the piece put back is "ข่าวเดิม": its folder, and where from
        self.assertEqual({(p["items"][0]["name"], p.get("folder"), (p.get("restored") or {}).get("from")) for p in pieces("B", 1)},
                         {("a.md", "12860144", "bk"), ("b.md", None, None)})
        self.assertEqual({p.get("folder") for p in pieces("bk")}, {"12860144", None}, "its copy in the backup says the same folder")
        self.assertEqual(put(all=True)["already"], 2, "the piece put back is the same piece: not backed up again")
        self.assertEqual(at("bk"), 2)

        # a run takes both; ↩ with "ลบสำเนา": waiting again, B gets them again (said), the copies go once a run took them
        self.workers(1, [tag], slots=2)
        self.wait(self._run_as(name, fb, [], inbox=True)["run_id"])
        self.assertEqual(waiting(), {})
        self.assertEqual({p["state"] for p in pieces("bk")}, {"ready"})
        self.assertEqual(back(all=True, move=True), {"restored": 2, "already": 0, "stayed": 0, "drop_later": 2, "took_before": {"B": 2}})
        self.assertEqual((waiting(), at("bk")), ({"ib": 2}, 2), "the copies stay until a run takes the pieces")
        self.assertEqual({p["state"] for p in pieces("bk")}, {"leaving"})
        self.wait(self._run_as(name, fb, [], inbox=True)["run_id"])
        self.assertEqual((waiting(), at("bk")), ({}, 0), "taken: now the copies are gone")

    def test_fac4_the_flow_check_knows_the_other_factory(self):
        fa, fb = self._factories("x4", "x4-ส่ง", "x4-รับ")
        codes = lambda f: {i["code"] for i in self.admin.json("POST", "/api/compile", f)["issues"]}  # noqa: E731
        self.assertIn("FACTORY_MISSING", codes(fa))
        self.admin.json("PUT", "/api/flows/x4-รับ", fb)
        self.assertNotIn("FACTORY_MISSING", codes(fa))
        self.assertNotIn("INBOX_MISSING", codes(fa))
        fa["nodes"][1]["gate"]["inbox"] = "nope"
        self.assertIn("INBOX_MISSING", codes(fa))
        fa["nodes"][1]["gate"]["inbox"] = "ib"
        fb["nodes"][0]["gate"]["format"] = "pdf"
        self.admin.json("PUT", "/api/flows/x4-รับ", fb)
        fa["nodes"][0]["outputs"][0]["format"] = "md"
        self.assertIn("INBOX_FORMAT", codes(fa))
        listed = self.admin.json("GET", "/api/factories")
        mine = next(x for x in listed["factories"] if x["name"] == "x4-รับ")
        self.assertEqual([i["id"] for i in mine["inboxes"]], ["ib"])
        fa["name"] = "x4-รับ"
        fa["nodes"][1]["gate"]["factory"] = "x4-รับ"
        self.assertIn("SEND_TO_SELF", codes(fa))

    # ---- phase 7 item 2: team members
    def test_m1_a_member_asks_the_owner_checks_the_code_approves_and_suspends(self):
        far = {"X-Forwarded-For": "203.0.113.9"}  # as if through the tunnel, from another house
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "  สมชาย  "}, headers=far)
        self.assertRegex(r["code"], r"^\d{4}$", "a pairing code of 4 digits")
        key, ticket = r["key"], r["ticket"]
        me = lambda: web.json("GET", "/api/members/me", headers={**far, "X-Member-Key": key})  # noqa: E731
        self.assertEqual((me()["status"], me()["name"]), ("pending", "สมชาย"))
        # a member key is never the owner: owner calls from outside are refused with it
        for method, path in (("GET", "/api/members"), ("GET", "/api/workers"), ("GET", "/api/join-token"),
                             ("POST", f"/api/members/{r['member_id']}/approve")):
            with self.assertRaises(ApiError) as e:
                web.json(method, path, {} if method == "POST" else None, headers={**far, "X-Member-Key": key})
            self.assertEqual(e.exception.status, 403, path)
        listed = self.admin.json("GET", "/api/members")["members"]
        ask = next(m for m in listed if m["member_id"] == r["member_id"])
        self.assertEqual((ask["status"], ask["code"], ask["worker"]), ("pending", r["code"], None), "the owner sees the same code")

        # the member's machine joins with the ticket (once), waits with the member
        tag = "m1"
        log = open(self.tmp / "m1-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", ticket,
                              "--name", "m1-pc", "--tags", tag, "--slots", "1", "--key-file", str(self.tmp / "m1.json"),
                              "--workdir", str(self.tmp / "work" / "m1")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        deadline = time.time() + 30
        while time.time() < deadline and not me()["worker"]:
            time.sleep(0.3)
        self.assertEqual(me()["worker"]["name"], "m1-pc (สมชาย)")
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/workers/register", {"name": "again"}, headers={**far, "X-Member-Ticket": ticket})
        self.assertEqual(e.exception.status, 403, "a ticket works once")
        wk = next(x for x in self.admin.json("GET", "/api/workers")["workers"] if x["name"] == "m1-pc (สมชาย)")
        self.assertFalse(wk["approved"])
        self.assertEqual(wk["member"]["name"], "สมชาย")

        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "view"})
        self.assertEqual((me()["status"], me()["role"]), ("approved", "view"))
        wk = next(x for x in self.admin.json("GET", "/api/workers")["workers"] if x["worker_id"] == wk["worker_id"])
        self.assertTrue(wk["approved"], "one approval lets the person and the machine in")
        # the owner's run is never done on the member's machine (their Codex quota is theirs)
        run = self.start(flow([box("A", requires=[tag])], []), [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}])
        deadline = time.time() + 30
        while time.time() < deadline and not next(x for x in self.admin.json("GET", "/api/workers")["workers"]
                                                  if x["worker_id"] == wk["worker_id"])["online"]:
            time.sleep(0.3)
        time.sleep(12)  # a waiting machine asks every 10 s: by now it has asked for work as an approved one
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["jobs"], {"READY": 1}, "the member's machine left it")
        self.admin.json("POST", f"/api/runs/{run}/cancel")

        # the team web may call the member calls (and only those) from its own address
        def preflight(path, header="Access-Control-Allow-Origin"):
            req = urllib.request.Request(self.url + path, method="OPTIONS", headers={
                "Origin": "http://localhost:5174", "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "x-member-key"})
            try:
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return resp.headers.get(header)
            except urllib.error.HTTPError as e:
                return e.headers.get(header)
        self.assertEqual(preflight("/api/members/me"), "http://localhost:5174")
        self.assertIn("DELETE", preflight("/api/team/flows/x/notes/y", "Access-Control-Allow-Methods"),
                      "the team web deletes notes and run settings")
        self.assertIsNone(preflight("/api/members"), "owner calls are not open to the team web")
        self.assertIsNone(preflight("/api/workers"))

        # suspended: the web key and the machine stop at once
        self.admin.json("POST", f"/api/members/{r['member_id']}/suspend")
        self.assertEqual(me()["status"], "suspended")
        w.wait(timeout=30)
        self.assertIn("ระงับสิทธิ์", (self.tmp / "m1-worker.log").read_text("utf-8", "replace"), "the machine says why it stopped")
        self.assertNotIn(wk["worker_id"], [x["worker_id"] for x in self.admin.json("GET", "/api/workers")["workers"]])
        self.admin.json("POST", f"/api/members/{r['member_id']}/remove")
        with self.assertRaises(ApiError) as e:
            me()
        self.assertEqual(e.exception.status, 401)

    def test_m2_strangers_are_refused_and_requests_are_limited(self):
        web = Client(self.url)
        far = {"X-Forwarded-For": "203.0.113.10"}
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/members/request", {"name": "   "}, headers=far)
        self.assertEqual(e.exception.status, 422)
        r = web.json("POST", "/api/members/request", {"name": "คนแปลกหน้า"}, headers=far)
        self.admin.json("POST", f"/api/members/{r['member_id']}/reject")
        self.assertEqual(web.json("GET", "/api/members/me", headers={"X-Member-Key": r["key"]})["status"], "rejected")
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/workers/register", {"name": "x"}, headers={"X-Member-Ticket": r["ticket"]})
        self.assertEqual(e.exception.status, 403, "a refused request's ticket does not work")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "view"})
        self.assertEqual(e.exception.status, 409, "a refused request is not approved later by mistake")
        for _ in range(25):
            try:
                web.json("POST", "/api/members/request", {"name": "สแปม"}, headers=far)
            except ApiError as e:
                self.assertEqual(e.status, 429)
                break
        else:
            self.fail("requests waiting at once are limited")
        for m in self.admin.json("GET", "/api/members")["members"]:
            if m["name"] == "สแปม":
                self.admin.json("POST", f"/api/members/{m['member_id']}/reject")

    # ---- phase 7 item 5: a member runs from the team web, on their own machine
    def test_m3_a_member_runs_their_flow_on_their_own_machine(self):
        import hashlib
        far = {"X-Forwarded-For": "203.0.113.11"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "มิ้นท์"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        tag = "m3"
        log = open(self.tmp / "m3-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", r["ticket"],
                              "--name", "m3-pc", "--tags", tag, "--slots", "1", "--key-file", str(self.tmp / "m3.json"),
                              "--workdir", str(self.tmp / "work" / "m3")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        name = "m3-ทีม"
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        f = {**flow([box("A", requires=[tag])], []), "name": name}

        # only a flow opened to the team, nothing that reaches other factories
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/flows/" + urllib.parse.quote("ลับ") + "/publish", {"flow": f}, headers=key)
        self.assertEqual(e.exception.status, 404)
        sending = {**f, "nodes": f["nodes"] + [gate("S", "send", ["in"], [], factory="x", inbox="y")]}
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/flows/" + urllib.parse.quote(name) + "/publish", {"flow": sending}, headers=key)
        self.assertEqual((e.exception.status, e.exception.code), (422, "MEMBER_SEND"))

        # the member's files go up first (only what is missing), then the run
        data = "ข่าวจากน้อง".encode("utf-8")
        digest = hashlib.sha256(data).hexdigest()
        with self.assertRaises(ApiError) as e:  # a wrong value is refused, not skipped (phase 7 item 134)
            web.json("POST", "/api/team/blobs/missing", {"shas": [digest, "nope"]}, headers=key)
        self.assertEqual((e.exception.status, e.exception.code), (422, "BAD_REQUEST"))
        self.assertEqual(web.json("POST", "/api/team/blobs/missing", {"shas": [digest]}, headers=key)["missing"], [digest])
        req = urllib.request.Request(f"{self.url}/api/team/blobs/{digest}", data=data, method="PUT",
                                     headers={**key, "Content-Type": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            self.assertTrue(json.loads(resp.read())["stored"])
        self.assertEqual(web.json("POST", "/api/team/blobs/missing", {"shas": [digest]}, headers=key)["missing"], [])
        v = web.json("POST", "/api/team/flows/" + urllib.parse.quote(name) + "/publish", {"flow": f}, headers=key)
        run = web.json("POST", "/api/team/runs", {"version_id": v["version_id"], "inputs": [
            {"box": "A", "port": "in", "items": [{"name": "ข่าว.txt", "sha256": digest, "size": len(data)}], "data": None}]},
            headers=key)["run_id"]
        self.assertTrue(all(j.get("member") == r["member_id"] for j in self.db.jobs.find({"run_id": run})), "every job is the member's")
        deadline = time.time() + 60
        while time.time() < deadline:
            st = web.json("GET", f"/api/team/runs/{run}", headers=key)
            if st["state"] == "finished":
                break
            time.sleep(0.3)
        self.assertEqual(st["state"], "finished", st)
        self.assertEqual((st["by"]["name"], st["mine"], st["by"]["machine"]), ("มิ้นท์", True, True))
        self.assertEqual(st["my_worker"]["name"], "m3-pc (มิ้นท์)")
        self.assertEqual(self.admin.json("GET", f"/api/runs/{run}")["by"]["name"], "มิ้นท์", "the owner sees who ran it")
        res = web.json("GET", f"/api/team/runs/{run}/results", headers=key)
        self.assertEqual(res[0]["items"][0]["sha256"], digest)
        with urllib.request.urlopen(urllib.request.Request(f"{self.url}/api/team/runs/{run}/blobs/{digest}", headers=key)) as resp:
            self.assertEqual(resp.read(), data)
        with self.assertRaises(urllib.error.HTTPError) as he:
            urllib.request.urlopen(urllib.request.Request(f"{self.url}/api/team/runs/{run}/blobs/{'0' * 64}", headers=key))
        self.assertEqual(he.exception.code, 404, "only files of that run")
        for what in ("logs", "read-checks", "rolls"):
            web.json("GET", f"/api/team/runs/{run}/{what}", headers=key)
        # the work sitting at the boxes (phase 7 10E): the member sees it, reads its files and may delete it
        qn = urllib.parse.quote(name)
        # "สะสมทุกรอบ" in the team web: every run of the flow
        stats = web.json("GET", f"/api/team/flows/{qn}/stats", headers=key)
        self.assertEqual((stats["runs"], stats["stats"]["A"]["seconds"]["n"]), (1, 1))
        self.assertEqual(web.json("GET", f"/api/team/flows/{qn}/stock", headers=key)["boxes"]["A"]["here"], 1)
        pc = web.json("GET", f"/api/team/flows/{qn}/stock/A", headers=key)["pieces"]
        self.assertEqual((pc[0]["kind"], pc[0]["by"]), ("result", "มิ้นท์"))
        with urllib.request.urlopen(urllib.request.Request(f"{self.url}/api/team/flows/{qn}/blobs/{digest}", headers=key)) as resp:
            self.assertEqual(resp.read(), data, "a file of a piece sitting at a box")
        self.assertEqual(web.json("POST", f"/api/team/flows/{qn}/stock/delete", {"ids": [pc[0]["id"]]}, headers=key)["deleted"], 1)
        self.assertEqual(web.json("GET", f"/api/team/flows/{qn}/stock", headers=key)["boxes"].get("A", {}).get("here", 0), 0)
        # the valve switch a run obeys (owner 30 Nov 2026 "แก้เลย"): the team web turns the very switch the owner does
        self.admin.json("POST", "/api/valves", {"flow": name, "gate": "v1", "open": False})
        self.assertEqual(web.json("GET", f"/api/team/flows/{qn}/valves", headers=key), {"v1": False}, "the team sees the switch")
        web.json("POST", f"/api/team/flows/{qn}/valves", {"gate": "v1", "open": True}, headers=key)
        self.assertEqual(self.admin.json("GET", f"/api/valves?flow={qn}"), {"v1": True}, "the owner and a run see what the team set")
        for bad in ({"gate": "v1", "open": "false"}, {"gate": "v1"}, {"flow": name, "gate": "v1", "open": False}):
            with self.assertRaises(ApiError, msg=bad):
                web.json("POST", f"/api/team/flows/{qn}/valves", bad, headers=key)
        self.assertEqual(self.admin.json("GET", f"/api/valves?flow={qn}"), {"v1": True}, "a wrong ask turns nothing")
        # ⏸ เปิดปิดโรงงาน (phase 7 item 251): a member who may edit switches the owner's factory; switched off nothing of
        # it starts (the lists' ⏸ is tests.test_factory_switch: this flow is no project folder, the lists name those)
        offed = lambda: self.db.central.factory_dbs.find_one({"name": name}).get("off", False)  # noqa: E731
        for bad in ({}, {"on": "false"}, {"on": 0}, {"on": False, "flow": name}):
            with self.assertRaises(ApiError, msg=bad) as e:
                web.json("POST", f"/api/team/flows/{qn}/power", bad, headers=key)
            self.assertEqual(e.exception.status, 422)
        self.assertFalse(offed(), "a wrong ask switches nothing")
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/team/flows/{urllib.parse.quote('ไม่มีโรงงานนี้')}/power", {"on": False}, headers=key)
        self.assertEqual(e.exception.status, 404, "a name no factory has switches nothing, makes nothing")
        self.assertEqual(web.json("POST", f"/api/team/flows/{qn}/power", {"on": False}, headers=key), {"name": name, "on": False})
        self.assertTrue(offed())
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/runs", {"version_id": v["version_id"], "inputs": [
                {"box": "A", "port": "in", "items": [{"name": "ข่าว.txt", "sha256": digest, "size": len(data)}], "data": None}]}, headers=key)
        self.assertEqual((e.exception.status, e.exception.code), (409, "FACTORY_OFF"))
        self.assertEqual(self.admin.json("POST", f"/api/projects/{qn}/power", {"on": True}), {"name": name, "on": True})
        self.assertFalse(offed())
        # 📝 Notes (phase 7 item 17): a member who may edit writes one; the save says who
        nt = web.json("POST", f"/api/team/flows/{qn}/notes", {"name": "ของทีม", "text": "- [ ] 1\n"}, headers=key)
        nt = web.json("PUT", f"/api/team/flows/{qn}/notes/{nt['id']}", {"text": "- [x] 1\n"}, headers=key)
        self.assertEqual((nt["by"], [n["name"] for n in web.json("GET", f"/api/team/flows/{qn}/notes", headers=key)["notes"]]),
                         ("มิ้นท์", ["ของทีม"]))
        # "แบบการรัน": one list for the owner and the team
        pr = web.json("POST", f"/api/team/flows/{qn}/run-presets", {"name": "ชุดน้อง", "settings": {"perSet": 2}}, headers=key)
        self.assertEqual([x["name"] for x in self.admin.json("GET", f"/api/flows/{qn}/run-presets")], ["ชุดน้อง"], "the owner sees it")
        self.admin.json("POST", f"/api/flows/{qn}/run-presets", {"name": "ชุดหัวหน้า", "settings": {"perSet": 5}})
        self.assertEqual([x["name"] for x in web.json("GET", f"/api/team/flows/{qn}/run-presets", headers=key)], ["ชุดน้อง", "ชุดหัวหน้า"])
        web.json("DELETE", f"/api/team/flows/{qn}/run-presets/{pr['id']}", headers=key)
        self.assertEqual([x["name"] for x in self.admin.json("GET", f"/api/flows/{qn}/run-presets")], ["ชุดหัวหน้า"])
        for path in ("stats", "run-presets"):
            with self.assertRaises(ApiError) as e:
                web.json("GET", f"/api/team/flows/{urllib.parse.quote('ลับ')}/{path}", headers=key)
            self.assertEqual(e.exception.status, 404, "only flows opened to the team")
        # "ส่งไปโรงงาน": only the factories opened to the team
        for fname in ("m3-รับ", "m3-ลับ"):
            self.admin.json("PUT", "/api/flows/" + urllib.parse.quote(fname),
                            {**flow([gate("ib", "receive", [], ["out"]), box("B", requires=[tag])], [edge("ib", "out", "B", "in")]), "name": fname})
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": "m3-รับ"}})
        listed = web.json("GET", "/api/team/factories", headers=key)
        self.assertIn("m3-รับ", [x["name"] for x in listed["factories"]])
        self.assertNotIn("m3-ลับ", [x["name"] for x in listed["factories"]], "a factory not opened to the team stays unseen")
        self.assertEqual(next(x for x in listed["factories"] if x["name"] == "m3-รับ")["inboxes"][0]["id"], "ib")
        self.db.central.settings.update_one({"_id": "team_share"}, {"$pull": {"names": "m3-รับ"}})

        # the owner's runs: seen, not stopped by a member · runs of flows not opened: not there
        own = self.start({**f, "name": "t"}, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}])
        with self.assertRaises(ApiError) as e:
            web.json("GET", f"/api/team/runs/{own}", headers=key)
        self.assertEqual(e.exception.status, 404, "a run of a flow not opened to the team")
        v2 = self.admin.json("POST", "/api/flows/" + urllib.parse.quote(name) + "/publish", f)
        boss = self.admin.json("POST", "/api/runs", {"version_id": v2["version_id"], "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 2}}]})["run_id"]
        st = web.json("GET", f"/api/team/runs/{boss}", headers=key)
        self.assertFalse(st["mine"])
        self.assertNotIn("by", st)
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/team/runs/{boss}/cancel", {}, headers=key)
        self.assertEqual(e.exception.status, 403)
        self.admin.json("POST", f"/api/runs/{boss}/cancel")
        self.admin.json("POST", f"/api/runs/{own}/cancel")
        # the member stops their own run
        run2 = web.json("POST", "/api/team/runs", {"version_id": v["version_id"], "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 3}}]},
                        headers=key)["run_id"]
        web.json("POST", f"/api/team/runs/{run2}/cancel", {}, headers=key)
        # view only: may look, may not run
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "view"})
        web.json("GET", f"/api/team/runs/{run}", headers=key)
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/runs", {"version_id": v["version_id"], "inputs": []}, headers=key)
        self.assertEqual(e.exception.status, 403)
        web.json("GET", f"/api/team/flows/{qn}/stock", headers=key)
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/team/flows/{qn}/stock/delete", {"node": "A", "seen": "x"}, headers=key)
        self.assertEqual(e.exception.status, 403, "view only: may look at the work, not delete it")
        web.json("GET", f"/api/team/flows/{qn}/notes", headers=key)
        with self.assertRaises(ApiError) as e:
            web.json("PUT", f"/api/team/flows/{qn}/notes/{nt['id']}", {"text": "x"}, headers=key)
        self.assertEqual(e.exception.status, 403, "view only: may read the notes, not change them")
        self.admin.json("POST", f"/api/members/{r['member_id']}/suspend")

    # ---- 🛡 แอดมิน (owner 28 Nov 2026): a member made admin runs from the team web on the machines they pick
    def test_m3d_an_admin_runs_from_the_team_web_on_the_servers_machine(self):
        far = {"X-Forwarded-For": "203.0.113.14"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "ท็อปแล็ปท็อป"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        mid = r["member_id"]
        self.admin.json("POST", f"/api/members/{mid}/approve", {"role": "edit"})
        tag = "m3d"
        self.workers(1, [tag])  # the Server's own machine (the join code), not the member's
        deadline = time.time() + 30
        while time.time() < deadline:
            mine = [w for w in self.admin.json("GET", "/api/workers")["workers"] if w["name"].startswith("test_m3d_an_admin_r")]
            if mine:
                break
            time.sleep(0.3)
        boss_pc = mine[0]["worker_id"]
        name = "m3d-ทีม"
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        f = {**flow([box("A", requires=[tag])], []), "name": name}
        v = web.json("POST", "/api/team/flows/" + urllib.parse.quote(name) + "/publish", {"flow": f}, headers=key)
        one = {"box": "A", "port": "in", "blank": True, "data": {"n": 1}}
        on = {"version_id": v["version_id"], "inputs": [one], "workers": [boss_pc]}

        # "แก้และรันได้": their own machine only · neither the machines nor a run on them
        for method, path, body in (("POST", "/api/team/runs/on", on), ("GET", "/api/team/workers", None)):
            with self.assertRaises(ApiError) as e:
                web.json(method, path, body, headers=key)
            self.assertEqual((e.exception.status, e.exception.code), (403, "MEMBER_NOT_ADMIN"), path)

        # only the owner sets the right, said every time
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", f"/api/members/{mid}/role", {"role": "boss"})
        self.assertEqual(e.exception.status, 422, "a mistyped right is refused, never guessed")
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/members/{mid}/role", {"role": "admin"}, headers=key)
        self.assertEqual(e.exception.status, 403, "a member cannot make themselves admin")
        self.admin.json("POST", f"/api/members/{mid}/role", {"role": "admin"})
        self.assertEqual(web.json("GET", "/api/members/me", headers=key)["role"], "admin")

        listed = web.json("GET", "/api/team/workers", headers=key)
        self.assertIn(boss_pc, [w["worker_id"] for w in listed["workers"]])
        self.assertIsNone(listed["mine"], "this member has no machine of their own")
        # what the run takes is checked: a machine not there, box machines with no machines for the run
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/runs/on", {**on, "workers": ["w_nope"]}, headers=key)
        self.assertEqual((e.exception.status, e.exception.code), (422, "NO_SUCH_MACHINE"))
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/runs/on", {"version_id": v["version_id"], "inputs": [one], "box_workers": {"A": [boss_pc]}}, headers=key)
        self.assertEqual(e.exception.status, 422, "the run's machines are said every time")

        # on the Server's machine: the owner's kind of run, with the admin's name on it
        run = web.json("POST", "/api/team/runs/on", {**on, "box_workers": {"A": [boss_pc]}}, headers=key)["run_id"]
        self.assertTrue(all(j.get("member") is None for j in self.db.jobs.find({"run_id": run})), "no job waits for a member's machine")
        st = self.wait(run, timeout=60)
        self.assertEqual(st["boxes"]["A"]["DONE"], 1)
        self.assertEqual(st["by_admin"]["name"], "ท็อปแล็ปท็อป", "the owner sees who ran it")
        self.assertNotIn("by", st, "not a member's run (their machine, their quota)")
        team_st = web.json("GET", f"/api/team/runs/{run}", headers=key)
        self.assertTrue(team_st["mine"])
        self.assertEqual(next(x for x in self.admin.json("GET", "/api/runs") if x["run_id"] == run)["by"], "ท็อปแล็ปท็อป")
        # a plain team run of an admin is still on their own machine
        plain = web.json("POST", "/api/team/runs", {"version_id": v["version_id"], "inputs": [one]}, headers=key)["run_id"]
        self.assertTrue(all(j.get("member") == mid for j in self.db.jobs.find({"run_id": plain})))
        web.json("POST", f"/api/team/runs/{plain}/cancel", {}, headers=key)

        # several factories at once, on the machines picked too
        grp = web.json("POST", "/api/team/runs/group/on", {"version_id": v["version_id"], "factories": [name], "inputs": [one],
                                                            "workers": [boss_pc]}, headers=key)
        self.assertEqual(self.wait(grp["run_id"], timeout=60)["by_admin"]["name"], "ท็อปแล็ปท็อป")

        # back to "แก้และรันได้": no more machines to pick, but a run they started is still theirs to stop
        late = web.json("POST", "/api/team/runs/on", on, headers=key)["run_id"]
        self.admin.json("POST", f"/api/members/{mid}/role", {"role": "edit"})
        with self.assertRaises(ApiError) as e:
            web.json("POST", "/api/team/runs/on", on, headers=key)
        self.assertEqual(e.exception.status, 403)
        try:
            web.json("POST", f"/api/team/runs/{late}/cancel", {}, headers=key)
        except ApiError as e:  # it may be over already; what matters is that it is not refused as someone else's
            self.assertNotEqual(e.status, 403, f"theirs to stop: {e}")
        # someone else's run is not: the owner's own run on the same flow
        v2 = self.admin.json("POST", "/api/flows/" + urllib.parse.quote(name) + "/publish", f)
        boss = self.admin.json("POST", "/api/runs", {"version_id": v2["version_id"], "inputs": [one]})["run_id"]
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/team/runs/{boss}/cancel", {}, headers=key)
        self.assertEqual(e.exception.status, 403)
        self.wait(boss, timeout=60)
        self.admin.json("POST", f"/api/members/{mid}/suspend")

    def test_m3c_the_team_web_sends_agents_md_as_a_file_reference(self):
        """Phase 7 item 156 (19 Nov 2026: Ben and Nu could not run "เขียนข่าว_1 - Part2 หาข่าว", 126 boxes): ▶ รัน sent
        every AGENTS.md as text twice, in the box and in its Agent, 15 MB, and the team's fixed address takes 10 MB.
        Now a reference {sha256, size} to a file uploaded once: the version is the same as with the text."""
        import hashlib

        from anvil import queue as q
        far = {"X-Forwarded-For": "203.0.113.31"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "m3c"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        name = "m3c-ทีม"
        qn = urllib.parse.quote(name)
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        md = "# นักข่าว\n" + "\n".join(f"กติกาข้อ {i}: หาข่าวจากแหล่งที่เชื่อถือได้" for i in range(200)) + "\nTASK: ตอบ\n"
        data = md.encode("utf-8")
        ref = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
        agent_ex = {"type": "agent", "provider": "codex", "agents_md": md, "agent": {"id": "ag_m3c", "name": "นักข่าว"}}
        ex_ref = {k: v for k, v in agent_ex.items() if k != "agents_md"} | {"agents_md_ref": ref}
        plain = {"type": "agent", "provider": "codex", "agents_md": md}  # a box with no Agent of the library
        plain_ref = {"type": "agent", "provider": "codex", "agents_md_ref": ref}
        nodes = lambda a, b: [box("A", executor=a), box("B", executor=b)]  # noqa: E731
        publish = lambda a, b: web.json("POST", f"/api/team/flows/{qn}/publish", {  # noqa: E731
            "flow": {**flow(nodes(a, b), []), "name": name}}, headers=key)

        # not uploaded yet: refused in Thai, never run as an empty box
        with self.assertRaises(ApiError) as e:
            publish(ex_ref, plain_ref)
        self.assertEqual((e.exception.status, e.exception.code), (422, "AGENTS_MD_MISSING"))
        self.assertIn("ยังไม่ถึงเครื่องหัวหน้า", str(e.exception))
        req = urllib.request.Request(f"{self.url}/api/team/blobs/{ref['sha256']}", data=data, method="PUT",
                                     headers={**key, "Content-Type": "application/octet-stream"})
        urllib.request.urlopen(req, timeout=30).read()

        # wrong values are refused, not guessed
        for bad, code in (({**plain_ref, "agents_md": md}, "AGENTS_MD_BOTH"),
                          ({**plain_ref, "agents_md_ref": {**ref, "size": ref["size"] + 1}}, "AGENTS_MD_REF"),
                          ({**plain_ref, "agents_md_ref": {"sha256": "nope", "size": 1}}, "AGENTS_MD_REF"),
                          ({**plain_ref, "agents_md_ref": {**ref, "size": "5"}}, "AGENTS_MD_REF"),
                          ({**plain_ref, "agents_md_ref": {**ref, "extra": 1}}, "AGENTS_MD_REF")):
            with self.assertRaises(ApiError) as e:
                publish(ex_ref, bad)
            self.assertEqual((e.exception.status, e.exception.code), (422, code), bad)

        def texts(vid):
            v = self.db.flow_versions.find_one({"_id": vid})
            return [q.agents_text(self.db.central, v["compiled"]["boxes"][b]["executor"]) for b in ("A", "B")]  # files: central

        with_refs = publish(ex_ref, plain_ref)["version_id"]
        with_text = publish(agent_ex, plain)["version_id"]  # a team web from before keeps working
        self.assertEqual(texts(with_refs), [md, md], "the boxes get the text, every character")
        self.assertEqual(texts(with_refs), texts(with_text), "the same version either way")

    def test_m3e_a_members_run_takes_the_factorys_library_not_the_pages_copy(self):
        """Phase 7 item 221 (29 Nov 2026: 1.2 1.3 3.1 of "เฝ้า 4 เขียนและรูป" were fixed on the Server and ran their old
        rules 4 times from the owner's team web, Ctrl+F5 did not help): the page sent the Agent copies its browser
        keeps and they won over the library. A member's ▶ now runs every box's Agent as the factory library has it,
        as the owner's ▶ does, whatever the page sends; the page is told which boxes it held older."""
        from anvil import queue as q
        far = {"X-Forwarded-For": "203.0.113.33"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "m3e"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        name = "m3e-ทีม"
        qn = urllib.parse.quote(name)
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        old = {"type": "agent", "provider": "codex", "agents_md": "# กติกาเก่า\nTASK: ตอบ\n"}
        new = {"type": "agent", "provider": "codex", "agents_md": "# กติกาใหม่ ซ่อมลิงก์แล้ว\nTASK: ตอบ\n"}
        own = {"type": "agent", "provider": "codex", "agents_md": "# กล่องนี้ไม่มีในคลัง\nTASK: ตอบ\n"}
        held = lambda d, aid, n: {**d, "agent": {"id": aid, "name": n}}  # noqa: E731
        drawn = {**flow([box("A", executor=held(old, "ag_m3e1234", "นักเขียน")),
                         box("B", executor=held(own, "ag_m3e9999", "นอกคลัง"))], []), "name": name}
        self.admin.json("PUT", f"/api/flows/{qn}", drawn)
        self.admin.json("POST", f"/api/flows/{qn}/agents", {"id": "ag_m3e1234", "name": "นักเขียน", "def": new})

        def texts(vid):
            v = self.db.flow_versions.find_one({"_id": vid})
            return [q.agents_text(self.db.central, v["compiled"]["boxes"][b]["executor"]) for b in ("A", "B")]

        v = web.json("POST", f"/api/team/flows/{qn}/publish", {"flow": drawn}, headers=key)
        self.assertEqual(texts(v["version_id"]), [new["agents_md"], own["agents_md"]],
                         "the library's Agent runs; a box whose Agent is not in the library keeps its own")
        self.assertEqual(v["stale"], [{"box": "A", "agent": "ag_m3e1234"}])
        fresh = {**drawn, "nodes": [box("A", executor=held(new, "ag_m3e1234", "นักเขียน")), drawn["nodes"][1]]}
        v = web.json("POST", f"/api/team/flows/{qn}/publish", {"flow": fresh}, headers=key)
        self.assertEqual(v["stale"], [], "a page holding the library's copy is not told anything")
        stale_page = {"id": "ag_m3e1234", "name": "นักเขียน", "category": name, "total": 1, "def": old}
        with self.assertRaises(ApiError) as e:  # a team web from before item 221 (its browser's copies): refused now
            web.json("POST", f"/api/team/flows/{qn}/publish", {"flow": drawn, "agents": [stale_page]}, headers=key)
        self.assertEqual(e.exception.status, 422)

    def test_m4_a_member_sends_to_another_factory_and_it_runs_on_their_machine(self):
        """Phase 7 10F (owner 10 Nov 2026: "ใครกด ก็รันที่เครื่องคนนั้น"): a member's run that sends to another
        factory open to the team makes a run of theirs there, on their machine; the owner's inbox is not touched."""
        far = {"X-Forwarded-For": "203.0.113.12"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "เบน"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        tag = "m4"
        log = open(self.tmp / "m4-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", r["ticket"],
                              "--name", "m4-mac", "--tags", tag, "--slots", "1", "--key-file", str(self.tmp / "m4.json"),
                              "--workdir", str(self.tmp / "work" / "m4")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        fa, fb = self._factories(tag, "m4-ส่ง", "m4-รับ")  # the inbox does not start by itself: a member's pieces do
        self.admin.json("PUT", "/api/flows/m4-รับ", fb)
        share = lambda n: self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": n}}, upsert=True)  # noqa: E731
        share("m4-ส่ง")
        qa = urllib.parse.quote("m4-ส่ง")
        with self.assertRaises(ApiError) as e:
            web.json("POST", f"/api/team/flows/{qa}/publish", {"flow": fa}, headers=key)
        self.assertEqual(e.exception.code, "MEMBER_SEND", "the other factory is not open to the team yet")
        share("m4-รับ")
        v = web.json("POST", f"/api/team/flows/{qa}/publish", {"flow": fa}, headers=key)
        mine = self.db.central.members.find_one({"_id": r["member_id"]})["worker_id"]
        workers_of = lambda rid: {(j.get("lease") or {}).get("worker") for j in self.db.factory("m4-รับ").jobs.find({"run_id": rid})}  # noqa: E731

        # "หลายโรงงาน": one press of ▶, a run in each factory, both the member's, on their machine
        res = web.json("POST", "/api/team/runs/group", {"version_id": v["version_id"], "factories": ["m4-ส่ง", "m4-รับ"],
                                                  "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 5}}]}, headers=key)
        self.assertEqual([x["flow"] for x in res["runs"]], ["m4-รับ", "m4-ส่ง"], "the end of the pipe first")
        rb = next(x["run_id"] for x in res["runs"] if x["flow"] == "m4-รับ")
        st = self.wait(rb, timeout=60)
        # (under load the piece may still be on its way from m4-ส่ง when m4-รับ first looks finished)
        deadline = time.time() + 30
        while time.time() < deadline and not self.admin.json("GET", f"/api/runs/{rb}/results"):
            time.sleep(0.5)
            st = self.wait(rb, timeout=60)
        self.assertEqual([x["data"] for x in self.admin.json("GET", f"/api/runs/{rb}/results")], [{"n": 5}])
        self.assertEqual(st["by"]["name"], "เบน")
        self.assertEqual(workers_of(rb), {mine}, "worked on by the member's machine")
        self.assertEqual({g["flow"] for g in self.admin.json("GET", f"/api/runs/{res['run_id']}")["group"]}, {"m4-รับ"})
        # 🧭 ดูเส้นทาง on the team web (item 200): back into m4-ส่ง while it is open to the team; by name only once it is not
        out = self.admin.json("GET", f"/api/runs/{rb}/results")[0]["packet"]
        tp = lambda: web.json("GET", f"/api/team/runs/{rb}/path?packet={out}", headers=key)  # noqa: E731
        self.assertEqual([s["kind"] for s in tp()["steps"]], ["start", "box", "cross", "box"])
        self.db.central.settings.update_one({"_id": "team_share"}, {"$pull": {"names": "m4-ส่ง"}})
        hidden = tp()["steps"]
        self.assertEqual([(s["kind"], s.get("hidden")) for s in hidden], [("cross", True), ("box", None)])
        self.assertEqual(hidden[0]["from_flow"], "m4-ส่ง")
        share("m4-ส่ง")

        # one factory only: what it sends waits at the other one (not in the owner's inbox), until taken
        run = web.json("POST", "/api/team/runs", {"version_id": v["version_id"],
                                                  "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 6}}]}, headers=key)["run_id"]
        self.wait(run, timeout=60)
        self.assertEqual(self.admin.json("GET", "/api/flows/m4-รับ/inbox")["waiting"], {}, "not in the owner's inbox")
        qb = urllib.parse.quote("m4-รับ")
        self.assertEqual(web.json("GET", f"/api/team/flows/{qb}/stock", headers=key)["boxes"]["B"]["ready"], 1)
        vb = web.json("POST", f"/api/team/flows/{qb}/publish", {"flow": fb}, headers=key)
        r2 = web.json("POST", "/api/team/runs/box", {"version_id": vb["version_id"], "box": "B"}, headers=key)
        self.assertEqual(r2["inputs"], 1)
        self.wait(r2["run_id"], timeout=60)
        self.assertEqual([x["data"] for x in self.admin.json("GET", f"/api/runs/{r2['run_id']}/results")], [{"n": 6}])
        self.assertEqual(workers_of(r2["run_id"]), {mine})
        self.assertIn("projects", web.json("GET", "/api/team/overview", headers=key))
        self.admin.json("POST", f"/api/members/{r['member_id']}/suspend")

    def test_m4b_what_a_member_imports_runs_on_their_machine(self):
        """Phase 7 item 137 (owner 18 Nov 2026: "เครื่องน้องๆ แม้จะรีเฟรสแล้ว ก็ไม่มีให้เลือกไฟล์"): a member imports a
        file into an inbox from the team web; it waits as theirs (not in the owner's count, an owner's run that takes
        what waits leaves it), and ▶ on the box after the inbox, pressed by them, works on it on their machine."""
        far = {"X-Forwarded-For": "203.0.113.13"}
        web = Client(self.url)
        r = web.json("POST", "/api/members/request", {"name": "บิ๊ก"}, headers=far)
        key = {**far, "X-Member-Key": r["key"]}
        self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": "edit"})
        tag = "m4b"
        log = open(self.tmp / "m4b-worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", self.url, "--ticket", r["ticket"],
                              "--name", "m4b-mac", "--tags", tag, "--slots", "1", "--key-file", str(self.tmp / "m4b.json"),
                              "--workdir", str(self.tmp / "work" / "m4b")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        _, fb = self._factories(tag, "m4b-ส่ง", "m4b-รับ")
        self.admin.json("PUT", "/api/flows/m4b-รับ", fb)
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": "m4b-รับ"}}, upsert=True)
        qb = urllib.parse.quote("m4b-รับ")
        a = self.upload("a.md", "หนึ่ง")
        self.assertEqual(web.json("POST", f"/api/team/flows/{qb}/inbox/import", {"inbox": "ib", "pieces": [{"items": [a]}]}, headers=key),
                         {"waiting": 1, "taken": 0})
        self.assertEqual(self.admin.json("GET", "/api/flows/m4b-รับ/inbox")["waiting"], {}, "not in the owner's count")
        self.assertEqual(web.json("GET", f"/api/team/flows/{qb}/inbox", headers=key)["waiting"], {"ib": 1})
        r0 = self._run_as("m4b-รับ", fb, [{"box": "K", "port": "in", "data": {"k": 1}}], inbox=True)
        self.assertEqual(r0["from_inbox"], 0, "the owner's run does not take the member's piece")
        self.admin.json("POST", f"/api/runs/{r0['run_id']}/cancel", {})
        vb = web.json("POST", f"/api/team/flows/{qb}/publish", {"flow": fb}, headers=key)
        r2 = web.json("POST", "/api/team/runs/box", {"version_id": vb["version_id"], "box": "B"}, headers=key)
        self.assertEqual(r2["inputs"], 1)
        self.wait(r2["run_id"], timeout=60)
        self.assertEqual([len(x["items"]) for x in self.admin.json("GET", f"/api/runs/{r2['run_id']}/results")], [1])
        mine = self.db.central.members.find_one({"_id": r["member_id"]})["worker_id"]
        self.assertEqual({(j.get("lease") or {}).get("worker") for j in self.db.factory("m4b-รับ").jobs.find({"run_id": r2["run_id"]})}, {mine})
        self.assertEqual(web.json("GET", f"/api/team/flows/{qb}/inbox", headers=key)["waiting"], {})
        self.admin.json("POST", f"/api/members/{r['member_id']}/suspend")

    def test_m7_one_main_group_for_the_whole_team(self):
        """phase 7 10B (owner 11 Nov 2026 "ใช้ของหัวหน้า น้องแก้ได้ด้วย"): the team web shows the owner's Main, a member
        with "แก้และรันได้" changes it for everyone, a "ดูอย่างเดียว" member cannot, and a member's run uses it."""
        import hashlib
        from anvil import panelstore, queue as qq
        far = {"X-Forwarded-For": "203.0.113.17"}
        web = Client(self.url)
        keys = {}
        for who, role in (("มิ้นท์", "edit"), ("ดูเฉย", "view")):
            r = web.json("POST", "/api/members/request", {"name": who}, headers=far)
            self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": role})
            keys[role] = {**far, "X-Member-Key": r["key"]}
        name = "m7-ทีม"
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        self.addCleanup(lambda: self.db.central.settings.update_one({"_id": "team_share"}, {"$pull": {"names": name}}))
        self.addCleanup(lambda: self.db.settings.delete_one({"_id": panelstore.MAIN_SETTING}))
        self.db.settings.delete_one({"_id": panelstore.MAIN_SETTING})

        self.assertEqual(web.json("GET", "/api/team/panel-main", headers=keys["view"])["count"], 0, "no Main to start with")
        with self.assertRaises(ApiError) as e:
            web.json("GET", "/api/team/panel-main/file", headers=keys["view"])
        self.assertEqual(e.exception.status, 404)
        with self.assertRaises(ApiError) as e:
            web.json("GET", "/api/team/panel-main")
        self.assertEqual(e.exception.status, 401, "only members")

        # the member's Main file goes up like any file of theirs, then becomes the one Main
        data = json.dumps({"schema": "anvil-panel/1", "controls": [
            {"id": "m_lang", "type": "select", "name": "ภาษา", "default": "อังกฤษ", "options": [
                {"label": "ไทย", "text": "ตอบเป็นภาษาไทย"}, {"label": "อังกฤษ", "text": "ตอบเป็นภาษาอังกฤษ"}]}]},
            ensure_ascii=False).encode("utf-8")
        digest = hashlib.sha256(data).hexdigest()
        req = urllib.request.Request(f"{self.url}/api/team/blobs/{digest}", data=data, method="PUT",
                                     headers={**keys["edit"], "Content-Type": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()
        ref = {"sha256": digest, "size": len(data)}
        with self.assertRaises(ApiError) as e:
            web.json("PUT", "/api/team/panel-main", {"controls": ref}, headers=keys["view"])
        self.assertEqual(e.exception.status, 403, "ดูอย่างเดียว cannot change Main")
        self.assertEqual(self.admin.json("GET", "/api/panel-main")["count"], 0)
        m = web.json("PUT", "/api/team/panel-main", {"controls": ref}, headers=keys["edit"])
        self.assertEqual((m["count"], m["updated_by"]), (1, "มิ้นท์"))
        owner = self.admin.json("GET", "/api/panel-main")
        self.assertEqual((owner["controls"]["sha256"], owner["updated_by"]), (digest, "มิ้นท์"), "the owner has the member's Main")
        seen = web.json("GET", "/api/team/panel-main", headers=keys["view"])
        self.assertEqual(seen["controls"]["sha256"], digest, "every member sees the same Main")
        got = urllib.request.urlopen(urllib.request.Request(f"{self.url}/api/team/panel-main/file", headers=keys["view"]), timeout=30).read()
        self.assertEqual(got, data, "the team web gets the file to show and check it")

        # a member's run: every Agent box gets that Main
        f = {**flow([box("A", executor={"type": "agent", "agents_md": "# หน้าที่\nช่วย\n"})], []), "name": name}
        v = web.json("POST", "/api/team/flows/" + urllib.parse.quote(name) + "/publish", {"flow": f}, headers=keys["edit"])
        built = qq._version(self.db.central, v["version_id"])["compiled"]["boxes"]["A"]["executor"]["built"]
        self.assertIn("ตอบเป็นภาษาอังกฤษ", json.loads(panelstore.read_blob(self.db.central, built["sha256"]))["text"])

        # the owner changes it back: the members see that one
        self.admin.json("PUT", "/api/panel-main", {"controls": self.put_json("main2.json", {"schema": "anvil-panel/1", "controls": []})})
        self.assertIsNone(self.admin.json("GET", "/api/panel-main")["updated_by"], "the owner's own change")
        self.assertEqual(web.json("GET", "/api/team/panel-main", headers=keys["edit"])["count"], 0)

    def test_p11_run_several_factories_and_take_what_waits(self):
        """Phase 7 10F run dialog: "หลายโรงงาน" makes a group of runs that pieces cross into; "ทำต่อของที่คาอยู่" of a
        whole factory takes what waits there (an inbox too); with nothing anywhere a run is refused."""
        tag = "p11"
        fa, fb = self._factories(tag, "p11-ส่ง", "p11-รับ")
        self.admin.json("PUT", "/api/flows/p11-รับ", fb)
        self.workers(1, [tag], slots=2)
        st = self.wait(self._run_as("p11-ส่ง", fa, [{"box": "A", "port": "in", "blank": True, "data": {"n": 1}}])["run_id"])
        self.assertEqual(self.admin.json("GET", "/api/flows/p11-รับ/stock")["boxes"]["B"]["ready"], 1, "waits in the inbox, for B")
        va = self.admin.json("POST", "/api/flows/p11-ส่ง/publish", fa)["version_id"]
        res = self.admin.json("POST", "/api/runs/group", {"version_id": va, "factories": ["p11-รับ"],
                                                    "inputs": [{"box": "A", "port": "in", "blank": True, "data": {"n": 2}}]})
        rb = next(x["run_id"] for x in res["runs"] if x["flow"] == "p11-รับ")
        self.wait(res["run_id"])
        self.wait(rb)
        self.assertEqual([x["data"] for x in self.admin.json("GET", f"/api/runs/{rb}/results")], [{"n": 2}],
                         "the group's run took the piece of its group, not the one waiting")
        vb = self.admin.json("POST", "/api/flows/p11-รับ/publish", fb)["version_id"]
        r = self.admin.json("POST", "/api/runs", {"version_id": vb, "inputs": [], "take": "all"})
        self.assertEqual(r["taken"], 1)
        self.wait(r["run_id"])
        self.assertEqual([x["data"] for x in self.admin.json("GET", f"/api/runs/{r['run_id']}/results")], [{"n": 1}])
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs", {"version_id": vb, "inputs": [], "take": "all"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING")
        with self.assertRaises(ApiError) as e:
            self.admin.json("POST", "/api/runs/group", {"version_id": va, "factories": ["p11-รับ"], "inputs": [], "take": "all"})
        self.assertEqual(e.exception.code, "NOTHING_WAITING", "a group with nothing to do anywhere")
        self.assertFalse(list(self.db.factory("p11-รับ").runs.find({"group": {"$exists": True}, "cancelled": {"$ne": True}}))[1:],
                         "the refused group left no run behind")

    # ---- 🗑 ลบ ข่าวที่รอที่เกต 📝 วางคำตอบ (phase 7 item 252)
    def test_p252_owner_and_team_throw_away_a_story_waiting_for_an_answer(self):
        """Owner 3 Dec 2026: "ฉันไม่สามารถลบออกได้เลย ถ้าทีมไม่ยอมมาส่งงาน ฉันอยากให้มันลบออกได้". The owner and a member
        who may run (as ส่งคำตอบ and 📦 ลบ) throw a story away; a view-only member may not; the run stops waiting; an
        answer that comes after is refused; "all" only said out loud, with the list the screen showed."""
        name = "p252-ทีม"
        qn = urllib.parse.quote(name)
        self.db.central.settings.update_one({"_id": "team_share"}, {"$addToSet": {"names": name}}, upsert=True)
        f = {**flow([box("C", ins=("in", "brief"), outs=("out", "rest"), executor={"type": "combine"}, on_fail="rest"),
                     gate("brief", "paste", [], ["out"], mode="prompt", text="# โจทย์ทีม"),
                     gate("paste", "paste", ["in"], ["out"], mode="answer")],
                    [edge("brief", "out", "C", "brief"), edge("C", "out", "paste", "in")]), "name": name}
        self.admin.json("PUT", f"/api/flows/{qn}", f)
        vid = self.admin.json("POST", f"/api/flows/{qn}/publish", f)["version_id"]

        def story(code):
            item = self.upload(f"ผลเจาะ-{code}.md", f"# ผลเจาะ {code}\n")
            run = self.admin.json("POST", "/api/runs", {"version_id": vid, "inputs": [
                {"box": "C", "port": "in", "items": [item], "data": {"folder": code}}]})["run_id"]
            self.wait(run, timeout=60, states=("waiting",))  # the Server packs the zip itself, the story waits at the gate
            return run

        def waiting():
            return self.admin.json("GET", f"/api/flows/{qn}/paste/paste")

        def refused(call, status, says):
            with self.assertRaises(ApiError) as e:
                call()
            self.assertEqual(e.exception.status, status, e.exception.body)
            self.assertIn(says, json.dumps(e.exception.body, ensure_ascii=False))

        run1, run2 = story("252001"), story("252002")
        got = waiting()
        self.assertEqual([w["story"] for w in got["waiting"]], ["252001", "252002"])
        one, two = (w["id"] for w in got["waiting"])
        drop = f"/api/flows/{qn}/paste/paste/drop"
        # a wrong body is refused in Thai, nothing guessed: no list is not "all", all goes with the list seen
        refused(lambda: self.admin.json("POST", drop, {}), 422, "ทั้งหมด (all: true)")
        refused(lambda: self.admin.json("POST", drop, {"ids": []}), 422, "ids")
        refused(lambda: self.admin.json("POST", drop, {"all": True}), 422, "seen")
        refused(lambda: self.admin.json("POST", drop, {"all": "true", "seen": got["seen"]}), 422, "all")
        refused(lambda: self.admin.json("POST", drop, {"ids": [one], "seen": got["seen"]}), 422, "seen")
        refused(lambda: self.admin.json("POST", drop, {"all": True, "seen": "เก่า"}), 409, "โหลดใหม่")
        self.assertEqual(len(waiting()["waiting"]), 2, "nothing thrown away")

        # the team: a view-only member may look, not throw away; a member who may run throws one away
        members = {}
        for who, role, ip in (("ฝ้าย", "edit", "203.0.113.52"), ("ดูอย่างเดียว", "view", "203.0.113.53")):
            far = {"X-Forwarded-For": ip}
            r = Client(self.url).json("POST", "/api/members/request", {"name": who}, headers=far)
            self.admin.json("POST", f"/api/members/{r['member_id']}/approve", {"role": role})
            members[role] = {**far, "X-Member-Key": r["key"]}
        web = Client(self.url)
        tdrop = f"/api/team/flows/{qn}/paste/paste/drop"
        self.assertEqual(len(web.json("GET", f"/api/team/flows/{qn}/paste/paste", headers=members["view"])["waiting"]), 2)
        refused(lambda: web.json("POST", tdrop, {"ids": [one]}, headers=members["view"]), 403, "")
        self.assertEqual(web.json("POST", tdrop, {"ids": [one]}, headers=members["edit"]), {"deleted": 1, "stories": ["252001"]})
        self.assertEqual(self.wait(run1, timeout=30)["state"], "finished", "the run does not wait for ever")
        # an answer for it that comes after is refused, from anyone
        refused(lambda: web.json("POST", f"/api/team/flows/{qn}/paste/paste/{urllib.parse.quote(one)}/answer",
                                 {"text": "# คำตอบที่มาช้า"}, headers=members["edit"]), 404, "ถูกลบ")
        refused(lambda: self.admin.json("POST", f"/api/flows/{qn}/paste/paste/{urllib.parse.quote(one)}/answer",
                                        {"text": "# คำตอบที่มาช้า"}), 404, "ถูกลบ")
        # the owner: everything left, said out loud with the list seen
        left = waiting()
        self.assertEqual([w["id"] for w in left["waiting"]], [two])
        self.assertEqual(self.admin.json("POST", drop, {"all": True, "seen": left["seen"]})["deleted"], 1)
        self.assertEqual(self.wait(run2, timeout=30)["state"], "finished")
        self.assertEqual(waiting()["waiting"], [])
        pkts = self.db.factory(name).packets
        self.assertTrue(all(p.get("deleted") for p in pkts.find({"_id": {"$in": [one[2:], two[2:]]}})),
                        "the pieces go as 📦 ลบ's do: the file sweep takes their zip once nobody names it")


# ---- phase 5 group 1: tests that start and stop their own Server ------------------------------
class OwnServer:
    """A Server process on a fixed port and data folder, so a test can kill it and start it again."""

    def __init__(self, tmp: Path, dbname: str, port: int, env: dict[str, str] | None = None):
        self.tmp, self.dbname, self.port, self.extra = tmp, dbname, port, env or {}
        self.url = f"http://127.0.0.1:{port}"
        self.proc = None
        self.n = 0

    def start(self) -> "OwnServer":
        self.n += 1
        env = {k: v for k, v in os.environ.items() if k not in ("ANVIL_JOIN_TOKEN", "ANVIL_ADMIN_TOKEN")}
        env.update({"ANVIL_DB": self.dbname, "ANVIL_PORT": str(self.port), "ANVIL_DATA_DIR": str(self.tmp),
                    "ANVIL_REAP_SECONDS": "0.5", "ANVIL_MONGO_URI": MONGO_URI, "PYTHONIOENCODING": "utf-8", "ANVIL_BACKUP_HOURS": "0",
                    **self.extra})
        self.log = open(self.tmp / f"server-{self.n}.log", "wb")
        self.proc = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_api.py")], env=env,
                                     stdout=self.log, stderr=subprocess.STDOUT)
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                urllib.request.urlopen(self.url + "/api/health", timeout=1)
                return self
            except Exception:
                time.sleep(0.2)
        raise RuntimeError("server did not start: " + (self.tmp / f"server-{self.n}.log").read_text("utf-8", "replace"))

    def kill(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.kill()  # like pulling the plug: no shutdown code runs
            self.proc.wait()
        if self.proc:
            self.log.close()
        self.proc = None


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class ServerLifeTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-life-"))
        self.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        self.db = FanDB(MongoClient(MONGO_URI, tz_aware=True)[self.dbname])
        self.addCleanup(lambda: (drop_all(self.db.client, self.dbname), self.db.client.close()))

    def server(self, **env) -> OwnServer:
        s = OwnServer(self.tmp, self.dbname, free_port(), env)
        self.addCleanup(s.kill)
        return s.start()

    @unittest.skipUnless(os.name == "nt", "DPAPI is Windows only")
    def test_s1_server_secrets_are_protected(self):
        """Phase 5 C8: the old plain token files are moved into a protected file and deleted, the join code is
        read from the machines tab, a new code stops the old one, and plain worker key files get protected."""
        (self.tmp / "join_token.txt").write_text("old-join-123", encoding="utf-8")
        (self.tmp / "admin_token.txt").write_text("old-admin-456", encoding="utf-8")
        (self.tmp / "x-worker.json").write_text(json.dumps({"server": "http://x", "worker_id": "w_x", "key": "wk_plain"}),
                                                encoding="utf-8")
        s = self.server()
        self.assertFalse((self.tmp / "join_token.txt").exists())
        self.assertFalse((self.tmp / "admin_token.txt").exists())
        raw = (self.tmp / "server-secrets.json").read_text(encoding="utf-8")
        self.assertNotIn("old-join-123", raw)
        self.assertNotIn("old-admin-456", raw)
        self.assertLessEqual({"join_token", "admin_token"}, set(json.loads(raw)))
        self.assertIn("dpapi", json.loads(raw)["join_token"])
        kf = json.loads((self.tmp / "x-worker.json").read_text(encoding="utf-8"))
        self.assertNotIn("key", kf)
        self.assertIn("key_dpapi", kf)

        admin = Client(s.url)
        self.assertEqual(admin.json("GET", "/api/join-token")["join_token"], "old-join-123", "the same code as before")
        far = {"X-Forwarded-For": "203.0.113.9"}
        with self.assertRaises(ApiError) as e:
            Client(s.url).json("GET", "/api/join-token", headers=far)
        self.assertEqual(e.exception.status, 403, "only this machine (or the admin token) can see the code")
        self.assertEqual(Client(s.url).json("GET", "/api/join-token", headers={**far, "X-Admin-Token": "old-admin-456"})
                         ["join_token"], "old-join-123", "the admin token still works after the move")
        reg = Client(s.url).json("POST", "/api/workers/register", {"name": "s1-a", "tags": ["s1"]},
                                 headers={"X-Join-Token": "old-join-123"})
        new = admin.json("POST", "/api/join-token")["join_token"]
        self.assertNotEqual(new, "old-join-123")
        with self.assertRaises(ApiError) as e:
            Client(s.url).json("POST", "/api/workers/register", {"name": "s1-b", "tags": ["s1"]},
                               headers={"X-Join-Token": "old-join-123"})
        self.assertEqual(e.exception.status, 403, "the old code cannot add machines any more")
        Client(s.url).json("POST", "/api/workers/register", {"name": "s1-b", "tags": ["s1"]}, headers={"X-Join-Token": new})
        self.assertIsNone(Client(s.url, reg["key"]).json("POST", "/api/worker/claim", {"tags": ["s1"]})["job"],
                          "a machine that joined with the old code keeps working")
        s.kill()
        s.start()
        self.assertEqual(admin.json("GET", "/api/join-token")["join_token"], new, "the new code survives a restart")

    def test_s5_old_runs_move_into_their_factories_once(self):
        """Phase 7 10D: a database from before (every run in one shared database) is moved on the first start of
        the new Server: each run, its jobs and packets go into its factory's own database, the counts are checked,
        and the old collections are kept as before10d_*. Old ids keep working; a second start moves nothing."""
        from datetime import datetime, timezone
        c = self.db.central
        t0 = datetime.now(timezone.utc)
        for name, rid in (("ข่าว", "run_aaaaaaaaaaaaaaaaaaaa"), ("ข่าว", "run_bbbbbbbbbbbbbbbbbbbb"), ("สรุป", "run_cccccccccccccccccccc")):
            vid = "v_" + rid[4:]
            c.flow_versions.insert_one({"_id": vid, "name": name, "created_at": t0,
                                        "compiled": {"ok": True, "boxes": {"S": {"label": "S", "inputs": [], "outputs": []}},
                                                     "routes": {}, "gates": {}, "entries": []}})
            c.runs.insert_one({"_id": rid, "version_id": vid, "name": name, "created_at": t0, "inputs": 1})
            c.jobs.insert_one({"_id": "job_" + rid[4:], "run_id": rid, "version_id": vid, "box": "S", "status": "DONE",
                               "inputs": {}, "trace": "tr_x", "created_at": t0})
            c.packets.insert_one({"_id": "pk_" + rid[4:], "run_id": rid, "trace": "tr_x", "items": [], "data": {"n": rid},
                                  "sink": True, "sink_port": "S:out", "created_at": t0})
        s = self.server()
        admin = Client(s.url)
        names = sorted(r["name"] for r in c.factory_dbs.find())
        self.assertEqual(names, ["ข่าว", "สรุป"], "one database per factory")
        self.assertEqual(self.db.factory("ข่าว").runs.count_documents({}), 2)
        self.assertEqual(self.db.factory("สรุป").packets.count_documents({}), 1)
        self.assertNotIn("runs", c.list_collection_names(), "the shared collection is put aside")
        self.assertEqual(c.before10d_runs.count_documents({}), 3, "and kept, not deleted")
        st = admin.json("GET", "/api/runs/run_cccccccccccccccccccc")
        self.assertEqual((st["name"], st["state"], st["results"]), ("สรุป", "finished", 1), "an old id still opens its run")
        self.assertEqual(admin.json("GET", "/api/flows/ข่าว/stats")["runs"], 2)
        s.kill()
        s.start()
        self.assertEqual(self.db.factory("ข่าว").runs.count_documents({}), 2, "the second start moves nothing")

    def test_s2_timers_survive_a_server_restart(self):
        """Phase 5 B (moved from phase 2): pull the Server's plug while a delay, a timeout and a clock count down.
        Whatever came due while it was off fires once when it is back; whatever is not due yet fires on time."""
        from datetime import datetime, timedelta, timezone
        s = self.server(ANVIL_JOIN_TOKEN=JOIN)
        admin = Client(s.url)
        t = "s2"
        f = flow([box("S", requires=[t]),
                  gate("d1", "delay", ["in"], ["out"], seconds=5), box("C1", requires=[t]),
                  gate("d2", "delay", ["in"], ["out"], seconds=22), box("C2", requires=[t]),
                  box("slow", requires=[t], executor={"type": "passthrough", "delay": 25}),
                  gate("late", "timeout", ["start", "arrived"], ["late"], seconds=5), box("L", requires=[t])],
                 [edge("S", "out", "d1", "in"), edge("d1", "out", "C1", "in"),
                  edge("S", "out", "d2", "in"), edge("d2", "out", "C2", "in"),
                  edge("S", "out", "slow", "in"), edge("S", "out", "late", "start"), edge("slow", "out", "late", "arrived"),
                  edge("late", "late", "L", "in")])
        clock = flow([gate("clk", "clock", [], ["tick"], every_minutes=60), box("K", requires=[t])],
                     [edge("clk", "tick", "K", "in")])
        admin.json("PUT", "/api/flows/clock-s2", {**clock, "name": "clock-s2"})
        admin.json("POST", "/api/flows/clock-s2/schedule", {"active": True})
        log = open(self.tmp / "worker.log", "wb")
        w = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", s.url, "--join-token", JOIN,
                              "--name", "s2", "--tags", t, "--slots", "4", "--key-file", str(self.tmp / "s2.json"),
                              "--workdir", str(self.tmp / "work")], stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.addCleanup(lambda: (w.kill(), w.wait(), log.close()))
        v = admin.json("POST", "/api/flows/t/publish", f)
        run = admin.json("POST", "/api/runs", {"version_id": v["version_id"], "inputs": [{"box": "S", "port": "in", "blank": True, "data": {"n": 1}}]})["run_id"]
        deadline = time.time() + 30
        while not self.db.gate_timers.count_documents({"run_id": run}) == 3 and time.time() < deadline:
            time.sleep(0.2)
        self.assertEqual(self.db.gate_timers.count_documents({"run_id": run}), 3, "two delays and a timeout counting")
        s_done = self.db.jobs.find_one({"run_id": run, "box": "S"})["finished_at"]
        self.db.flow_schedules.update_one({"_id": "clock-s2"},
                                          {"$set": {"next.clk": datetime.now(timezone.utc) + timedelta(seconds=2)}})

        s.kill()
        off = datetime.now(timezone.utc)
        time.sleep(9)  # d1, the timeout and the clock all come due while the Server is off
        self.assertEqual(self.db.jobs.count_documents({"run_id": run, "box": {"$in": ["C1", "L"]}}), 0)
        self.assertIsNone(self.db.runs.find_one({"name": "clock-s2"}))
        # 9 Nov 2026: the Server can fire what came due before start() sees it answering (C1 was made 81 ms
        # before 'back'), so "after it came back" means after the restart began; nothing ran while it was off (above)
        restarting = datetime.now(timezone.utc)
        s.start()
        back = datetime.now(timezone.utc)
        self.assertGreater(back - off, timedelta(seconds=8))

        def wait_job(b, secs=20):
            end = time.time() + secs
            while time.time() < end:
                j = self.db.jobs.find_one({"run_id": run, "box": b})
                if j:
                    return j
                time.sleep(0.2)
            self.fail(f"{b} never got its piece")

        self.assertGreaterEqual(wait_job("C1")["created_at"], restarting, "the delay that came due while off moved on")
        self.assertGreaterEqual(wait_job("L")["created_at"], restarting, "the timeout that came due while off fired 'late'")
        c2 = wait_job("C2", 40)
        self.assertGreaterEqual(c2["created_at"] - s_done, timedelta(seconds=21), "the delay not due yet waited its full time")
        self.assertLess(c2["created_at"] - s_done, timedelta(seconds=28), "…and not much longer")
        end = time.time() + 20
        while time.time() < end and not self.db.runs.find_one({"name": "clock-s2"}):
            time.sleep(0.2)
        time.sleep(2)
        self.assertEqual(self.db.runs.count_documents({"name": "clock-s2"}), 1, "the missed tick fired once, not twice")
        nxt = self.db.flow_schedules.find_one({"_id": "clock-s2"})["next"]["clk"]
        self.assertGreater(nxt, datetime.now(timezone.utc) + timedelta(minutes=50), "the next tick is an hour on")
        for b in ("C1", "C2", "L"):
            self.assertEqual(self.db.jobs.count_documents({"run_id": run, "box": b}), 1, f"{b} got its piece once")
        admin.json("POST", f"/api/runs/{run}/cancel")

    def cli(self, *args, server_url):
        env = {**os.environ, "ANVIL_DB": self.dbname, "ANVIL_DATA_DIR": str(self.tmp), "ANVIL_MONGO_URI": MONGO_URI,
               "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, str(SERVER_DIR / "anvil_cli.py"), "--server", server_url, *args],
                              env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)

    def test_s3_backup_and_restore(self):
        """Phase 5 B: back up while the Server runs (by itself and from the button), change things, restore with the
        Server off: runs, files in packets, machines and flow drafts come back; what was there is backed up first."""
        s = self.server(ANVIL_JOIN_TOKEN=JOIN, ANVIL_BACKUP_HOURS="24")
        admin = Client(s.url)
        end = time.time() + 20
        while time.time() < end and not list((self.tmp / "backups").glob("anvil-auto-*.zip")):
            time.sleep(0.3)
        self.assertEqual(len(list((self.tmp / "backups").glob("anvil-auto-*.zip"))), 1, "the first automatic backup")

        f = flow([box("S", requires=["s3"])], [])
        admin.json("PUT", "/api/flows/ผังสำรอง", {**f, "name": "ผังสำรอง"})
        src = self.tmp / "ข่าว.txt"
        src.write_bytes("ข่าวที่ต้องอยู่หลังกู้คืน".encode("utf-8") * 50)
        item = admin.put_file(src)
        Client(s.url).json("POST", "/api/workers/register", {"name": "s3-pc", "tags": ["s3"]}, headers={"X-Join-Token": JOIN})
        v = admin.json("POST", "/api/flows/t/publish", f)
        run1 = admin.json("POST", "/api/runs", {"version_id": v["version_id"],
                                                 "inputs": [{"box": "S", "port": "in", "items": [item], "data": None}]})["run_id"]
        b = admin.json("POST", "/api/backups")
        self.assertEqual(b["kind"], "manual")
        listed = admin.json("GET", "/api/backups")["backups"]
        self.assertEqual(listed[0]["name"], b["name"], "newest first")
        self.assertEqual(listed[0]["runs"], 1)
        counts = {c: self.db[c].count_documents({}) for c in ("runs", "jobs", "packets", "workers", "flow_versions", "blobs.files")}

        # things change after the backup
        admin.json("PUT", "/api/flows/ผังใหม่", {**f, "name": "ผังใหม่"})
        (self.tmp / "flows" / "ผังสำรอง.json").unlink()
        run2 = admin.json("POST", "/api/runs", {"version_id": v["version_id"], "inputs": [{"box": "S", "port": "in", "blank": True, "data": {"n": 2}}]})["run_id"]

        r = self.cli("restore", b["name"], "--yes", server_url=s.url)
        self.assertNotEqual(r.returncode, 0, "no restore while the Server runs")
        self.assertIn("ปิด Server ก่อน", r.stderr)
        s.kill()
        r = self.cli("restore", b["name"], "--yes", server_url=s.url)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual({c: self.db[c].count_documents({}) for c in counts}, counts, "the database is as it was")
        self.assertIsNotNone(self.db.runs.find_one({"_id": run1}))
        self.assertIsNone(self.db.runs.find_one({"_id": run2}), "the run started after the backup is gone")
        self.assertEqual(sorted(p.name for p in (self.tmp / "flows").glob("*.json")), ["ผังสำรอง.json"])
        old = [p for p in self.tmp.iterdir() if p.name.startswith("flows.before-restore-")]
        self.assertEqual([sorted(x.name for x in old[0].glob("*.json"))], [["ผังใหม่.json"]], "the drafts before the restore are kept")
        self.assertEqual(len(list((self.tmp / "backups").glob("anvil-before-restore-*.zip"))), 1, "a backup of what was there")

        s.start()
        self.assertEqual(urllib.request.urlopen(f"{s.url}/api/blobs/{item['sha256']}").read(), src.read_bytes(),
                         "the file in the packet came back byte for byte")
        self.assertEqual(admin.json("GET", "/api/flows/ผังสำรอง")["name"], "ผังสำรอง")
        self.assertIn("state", admin.json("GET", f"/api/runs/{run1}"))
        listed = admin.json("GET", "/api/backups")["backups"]
        self.assertEqual(sorted(x["kind"] for x in listed), ["auto", "before-restore", "manual"])

    def run_worker(self, server_url, key_file, *extra, timeout=40):
        return subprocess.run([sys.executable, str(SERVER_DIR / "run_worker.py"), "--server", server_url,
                               "--name", "s4", "--key-file", str(key_file), "--idle-exit", "2",
                               "--workdir", str(self.tmp / "work"), *extra],
                              capture_output=True, text=True, encoding="utf-8", timeout=timeout,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def test_s4_worker_checks_the_server_before_sending_anything(self):
        """Phase 5 C5: https only (http on this machine / home network), the address must be an ANVIL Server,
        and the same one the machine joined; the join code and the key are only sent after that."""
        import http.server
        import threading
        seen = []

        class NotAnvil(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append((self.path, dict(self.headers)))
                body = b'{"ok": true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_POST = do_GET

            def log_message(self, *a):
                pass

        fake = http.server.HTTPServer(("127.0.0.1", 0), NotAnvil)
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (fake.shutdown(), fake.server_close()))
        r = self.run_worker(f"http://127.0.0.1:{fake.server_port}", self.tmp / "k1.json", "--join-token", "secret-join")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ไม่ใช่ Server ของ ANVIL", r.stdout + r.stderr)
        self.assertEqual([p for p, _ in seen], ["/api/health"], "only asked who it is")
        self.assertFalse(any("X-Join-Token" in h or "Authorization" in h for _, h in seen), "no code was sent")

        r = self.run_worker("http://8.8.8.8:8790", self.tmp / "k2.json", "--join-token", "secret-join", timeout=20)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ต่อได้เฉพาะ https", r.stdout + r.stderr, "plain http over the internet is refused")

        a = self.server(ANVIL_JOIN_TOKEN=JOIN)
        r = self.run_worker(a.url, self.tmp / "k3.json", "--join-token", JOIN)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        kf = json.loads((self.tmp / "k3.json").read_text(encoding="utf-8"))
        self.assertEqual(kf["server_id"], Client(a.url).json("GET", "/api/health")["server_id"], "the machine remembers its Server")
        other = OwnServer(Path(tempfile.mkdtemp(prefix="anvil-other-")), self.dbname + "_b", free_port(), {"ANVIL_JOIN_TOKEN": JOIN})
        self.addCleanup(lambda: drop_all(self.db.client, self.dbname + "_b"))
        self.addCleanup(other.kill)
        other.start()
        r = self.run_worker(other.url, self.tmp / "k3.json", "--join-token", JOIN)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ไม่ใช่เครื่องที่เข้าร่วมไว้", r.stdout + r.stderr, "a key is never offered to another Server")
        r = self.run_worker(a.url, self.tmp / "k3.json")
        self.assertEqual(r.returncode, 0, "the same Server still works without the join code: " + r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
