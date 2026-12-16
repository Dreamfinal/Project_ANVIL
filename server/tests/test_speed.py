"""The speed-up of phase 7 items 143-145: what the Server keeps in memory or skips must not change any answer.
Needs Mongo only (no Server, no Worker). Run: cd server; python -m unittest tests.test_speed
"""
import random
import sys
import unittest
import uuid
from datetime import timedelta
from pathlib import Path

from pymongo import monitoring

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import memory  # noqa: E402
from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"


def box(nid, md):
    return {"id": nid, "kind": "box", "parent": None, "label": nid, "x": 0, "y": 0,
            "inputs": [{"id": "in", "name": "in", "required": True}], "outputs": [{"id": "out", "name": "out"}],
            "executor": {"type": "agent", "provider": "codex", "agents_md": md}, "requires": ["t"]}


def walk(v):
    """Every (key, value) in a nested document."""
    if isinstance(v, dict):
        for k, x in v.items():
            yield k, x
            yield from walk(x)
    elif isinstance(v, list):
        for x in v:
            yield from walk(x)


class MongoCase(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000,
                               event_listeners=getattr(self, "listeners", []))
        self.db = store.guarded(self.cli[f"anvil_test_speed_{uuid.uuid4().hex[:8]}"])
        self.addCleanup(self.cli.close)
        self.addCleanup(lambda: [self.cli.drop_database(n) for n in self.cli.list_database_names()
                                 if n == self.db.name or n.startswith(self.db.name + "_f_")])
        self.f = store.for_flow(self.db, f"เร็ว-{uuid.uuid4().hex[:6]}")


class VersionTests(MongoCase):
    """Phase 7 item 143: a version keeps each AGENTS.md once, as a file; a worker still gets the text."""

    def publish(self, md):
        flow = {"schema": "anvil-flow/1", "name": self.f.flow, "nodes": [box("a", md), box("b", md)],
                "edges": [{"id": "e1", "from": {"node": "a", "port": "out"}, "to": {"node": "b", "port": "in"}}]}
        return q.publish(self.db, self.f.flow, flow, library=False)["version_id"]

    def test_agents_md_is_kept_once_as_a_file_and_comes_back_letter_for_letter(self):
        md = "\n".join(f"บรรทัด {i} ข้อความยาวๆ" for i in range(2000)) + "\nTASK: ตอบ\n"
        vid = self.publish(md)
        doc = self.f.real.flow_versions.find_one({"_id": vid})
        self.assertNotIn("agents_md", [k for k, _ in walk(doc)])
        refs = [x for k, x in walk(doc) if k == "agents_md_ref"]
        self.assertEqual(len(refs), 4)  # two boxes, in "flow" and in "compiled"
        self.assertEqual(len({r["sha256"] for r in refs}), 1)
        self.assertEqual(self.db["blobs.files"].count_documents({"filename": refs[0]["sha256"]}), 1)
        q._texts.clear()  # read from the files, not from memory
        ex = q._version(self.f, vid)["compiled"]["boxes"]["a"]["executor"]
        got = q.with_agents(self.f, ex)
        self.assertEqual(got["agents_md"], md)
        self.assertNotIn("agents_md_ref", got)

    def test_a_version_from_before_still_gives_its_text(self):
        ex = {"type": "agent", "agents_md": "แบบเก่า"}
        self.assertIs(q.with_agents(self.f, ex), ex)
        self.assertEqual(q.agents_text(self.f, ex), "แบบเก่า")

    def test_versions_are_kept_in_memory_and_a_change_to_one_is_caught(self):
        vid = self.publish("งาน")
        q._versions.clear()
        a = q._version(self.f, vid)
        self.assertNotIn("flow", a)  # only factories.start_group reads it, and asks for it
        self.assertIs(q._version(self.f, vid), a)
        self.assertIn("flow", q._version(self.f, vid, with_flow=True))
        old = q._CHECK_CACHE
        q._CHECK_CACHE = True
        try:
            q._versions.clear()
            v = q._version(self.f, vid)
            v["compiled"]["boxes"]["a"]["label"] = "แก้"
            with self.assertRaises(RuntimeError):
                q._version(self.f, vid)
        finally:
            q._CHECK_CACHE = old
            q._versions.clear()


class BusyTests(MongoCase):
    """Phase 7 item 144: factories with no READY / CLAIMED job are not asked; new work counts at once."""

    def job(self, status="READY"):
        t = q.now() - timedelta(seconds=5)
        self.f.real.jobs.insert_one({"_id": f"job_{uuid.uuid4().hex}", "status": status, "not_before": t,
                                     "created_at": t, "requires": [], "member": None, "workers": None})

    def keys(self):
        return [f.key for f in store.busy_factories(self.db)]

    def test_an_idle_factory_is_skipped_and_new_work_counts_at_once(self):
        idle = store.for_flow(self.db, f"ว่าง-{uuid.uuid4().hex[:6]}")
        self.assertEqual(self.keys(), [])
        self.job()
        store.mark_busy(self.f)  # what _new_job does
        self.assertEqual(self.keys(), [self.f.key])
        self.assertNotIn(idle.key, self.keys())

    def test_work_put_in_by_hand_is_seen_after_the_next_look(self):
        self.assertEqual(self.keys(), [])
        self.job("CLAIMED")
        old = store.BUSY_SECONDS, store.BUSY_ALL_SECONDS
        store.BUSY_SECONDS = 0.0
        try:
            # item 251: the look in between asks only the factories that had work: one put in by hand is seen at
            # the look at every factory
            self.assertEqual(self.keys(), [])
            store.BUSY_ALL_SECONDS = 0.0
            self.assertEqual(self.keys(), [self.f.key])
            store.BUSY_ALL_SECONDS = 60.0
            self.f.real.jobs.delete_many({})
            self.assertEqual(self.keys(), [], "a factory with no work left drops out at the next look")
        finally:
            store.BUSY_SECONDS, store.BUSY_ALL_SECONDS = old

    def test_slots_are_worked_out_once_per_few_seconds(self):
        me = {"_id": f"w_{uuid.uuid4().hex[:6]}", "tags": [], "py": []}
        self.job()
        store.mark_busy(self.f)
        self.assertEqual(q.slots_for(self.db, me), 1)
        self.job()  # put in by hand: no new work was marked
        self.assertEqual(q.slots_for(self.db, me), 1)  # the answer of a moment ago
        self.assertEqual(q.want_slots(self.db, me), 2)  # the count itself is not kept
        store.mark_busy(self.f)  # what a run starting does: the machine hears about it at once
        self.assertEqual(q.slots_for(self.db, me), 2)


class MemoryTests(MongoCase):
    """Phase 7 item 145: memory hits live in the factory's database; the similarity scan skips only what cannot
    be near."""

    def test_memory_hits_are_a_factory_collection(self):
        self.assertIn("memory_hits", store.FACTORY_COLLECTIONS)
        self.assertIn("run_id_1_gate_1", self.f.real.memory_hits.index_information())
        with self.assertRaises(store.WrongDatabase):
            self.db.memory_hits.find_one({})

    def test_hits_left_in_the_central_database_move_to_their_factory(self):
        rid = store.scoped_id("run", self.f)
        self.f.runs.insert_one({"_id": rid, "name": self.f.flow})
        plain = store.plain(self.db)
        plain.memory_hits.insert_many([{"_id": "p1", "run_id": rid, "gate": "g", "out": "new"},
                                       {"_id": "p2", "run_id": "run_gone", "gate": "g", "out": "dup"}])
        self.assertEqual(store.move_memory_hits(self.db, log=lambda *_: None), 1)
        self.assertEqual(self.f.real.memory_hits.find_one({"_id": "p1"})["out"], "new")
        self.assertNotIn("memory_hits", plain.list_collection_names())
        self.assertEqual(plain.before145_memory_hits.count_documents({}), 2)  # the old copy is kept
        self.assertEqual(store.move_memory_hits(self.db, log=lambda *_: None), 0)

    def test_what_is_skipped_could_never_be_near(self):
        rnd = random.Random(145)
        letters = "กขคงจฉชซทนบปผพมยรลวสหอะาิีึืุูเแโใไ่้๊๋abc "
        for _ in range(3000):
            a = "".join(rnd.choice(letters) for _ in range(rnd.randint(1, 400)))
            b = "".join(rnd.choice(letters) for _ in range(rnd.randint(1, 400)))
            ga = memory._grams(a)
            if memory._cannot_reach(ga, b):
                self.assertLess(memory.likeness(a, b, ga), memory.NEAR, (a, b))
            self.assertEqual(memory.likeness(a, b, ga), memory.likeness(a, b))


def gate(nid, gtype, ins, outs, **cfg):
    return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0, "gate": {"type": gtype, **cfg},
            "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs]}


def edge(a, b, pa="out", pb="in"):
    return {"id": f"e_{a}_{b}", "from": {"node": a, "port": pa}, "to": {"node": b, "port": pb}}


class Queries(monitoring.CommandListener):
    """Mongo commands a client sent (a pymongo CommandListener), by "command:collection"."""

    def __init__(self):
        self.seen: list[str] = []

    def started(self, e):
        if e.command_name not in ("endSessions", "hello", "isMaster", "ping", "killCursors"):
            self.seen.append(f"{e.command_name}:{e.command.get(e.command_name)}")

    def succeeded(self, e):
        pass

    def failed(self, e):
        pass


class WaitingQueryTests(MongoCase):
    """Phase 7 item 157: what waits at each box asks MongoDB a few times, not once per valve; the answer is the same.
    Part2 (126 boxes, 11 valves) took 15 queries and 72 ms a poll, 60 of them working out the pipes once per box."""

    def setUp(self):
        self.queries = Queries()
        self.listeners = [self.queries]
        super().setUp()
        from anvil import stock
        self.stock = stock
        # 30 boxes in a line; A goes out through three valves (one switched shut, one open, one shut in its config)
        # and an OR gate; a 🛢-like choice is left out: only what the pipes and valves decide is under test here
        chain = [f"c{i}" for i in range(30)]
        nodes = [box(n, "งาน") for n in ["A", "B", "C", "D", *chain]]
        nodes += [gate("v1", "valve", ["in"], ["out"], open=True), gate("v2", "valve", ["in"], ["out"], open=True),
                  gate("v3", "valve", ["in"], ["out"], open=False), gate("o", "or", ["a", "b"], ["out"])]
        edges = [edge("A", "v1"), edge("v1", "B"), edge("A", "v2"), edge("v2", "C"), edge("A", "v3"), edge("v3", "D"),
                 edge("B", "o", pb="a"), edge("C", "o", pb="b"), edge("o", "c0")]
        edges += [edge(a, b) for a, b in zip(chain, chain[1:])]
        doc = {"schema": "anvil-flow/1", "name": self.f.flow, "nodes": nodes, "edges": edges}
        self.vid = q.publish(self.db, self.f.flow, doc, library=False)["version_id"]
        self.f.gate_controls.insert_one({"_id": f"{self.f.flow}:v1", "open": False})  # switched shut
        t = q.now()
        pk = []
        for i, route in enumerate(["A:out>v1:in", "A:out>v2:in", "A:out>v3:in", "B:out>o:a", "c3:out>c4:in"] * 3):
            pk.append({"_id": f"pk_{i}", "run_id": "run_x", "trace": f"t{i}", "drop_reason": "OUT_OF_RANGE", "route": route,
                       "created_at": t})
        pk.append({"_id": "pk_end", "run_id": "run_x", "trace": "te", "sink": True, "sink_port": "c29:out", "created_at": t})
        pk.append({"_id": "pk_gone", "run_id": "run_x", "trace": "tg", "sink": True, "sink_port": "c29:out",
                   "created_at": t, "deleted": True})
        self.f.real.packets.insert_many(pk)
        self.f.real.jobs.insert_many([{"_id": f"job_{i}", "run_id": "run_x", "box": b, "status": "HELD", "created_at": t}
                                      for i, b in enumerate(["B", "c7", "c7"])])

    def before(self):
        """What waits as the code before item 157 counted it: every version read and sorted, one query per valve,
        the pipes into each box worked out again for each box."""
        from unittest import mock
        stock = self.stock

        def latest(f):
            return f.flow_versions.find_one({}, {"compiled": 1}, sort=[("created_at", -1)])

        def valve_open(db, s, flow, gid, cfg):
            c = db.gate_controls.find_one({"_id": f"{flow}:{gid}"}, session=s)
            return bool(c["open"]) if c else bool(cfg.get("open", True))

        def open_routes(f, flow, compiled, _shut=None):
            routes = compiled["routes"]
            gates = compiled.get("gates") or {}
            valves = [g for g, sp in gates.items() if sp.get("type") == "valve"]
            if f is None or not valves:
                return routes
            shut = {g for g in valves if not valve_open(f, None, flow, g, gates[g].get("config") or {})}
            if not shut:
                return routes
            return {k: [r for r in lst if r["box"] not in shut] or lst for k, lst in routes.items()}

        old_before = stock._gates_before
        with mock.patch.object(stock, "_latest", latest), mock.patch.object(stock, "_open_routes", open_routes), \
                mock.patch.object(stock, "_gates_before", lambda c, b, stop=None, back=None: old_before(c, b, stop)):
            return stock.summary(self.db, self.f.flow)

    def test_the_same_answer_with_fewer_queries(self):
        want = self.before()
        self.assertEqual(want["boxes"]["A"]["here"], 9)  # nothing lost to the closed valves: it waits at A
        self.assertNotEqual(want["boxes"].get("C", {}).get("ready", 0), 0)
        db = self.db
        self.stock.summary(db, self.f.flow)  # the newest version is now in memory, as on a Server that ran a while
        self.queries.seen.clear()
        old = q._CHECK_CACHE
        q._CHECK_CACHE = True  # the version it reads from memory is not changed by counting
        try:
            q._versions.clear()
            self.assertEqual(self.stock.summary(db, self.f.flow), want)
            self.queries.seen.clear()
            self.assertEqual(self.stock.summary(db, self.f.flow), want)
        finally:
            q._CHECK_CACHE = old
            q._versions.clear()
        got = self.queries.seen
        self.assertEqual(got.count("find:gate_controls"), 1, got)  # three valves, one query
        self.assertEqual(got.count("find:flow_versions"), 1, got)  # only the newest one's id; the rest from memory
        self.assertLessEqual(len(got), 6, got)

    def test_the_newest_version_is_found_by_an_index(self):
        plan = self.f.real.flow_versions.find({}, {"_id": 1}).sort("created_at", -1).limit(1).explain()
        self.assertNotIn("COLLSCAN", str(plan["queryPlanner"]["winningPlan"]))
        self.assertEqual(self.stock._latest(self.f)["_id"], self.vid)

    def test_valves_asked_together_answer_as_one_by_one(self):
        from anvil.gates import valve_open, valves_open
        flow = self.f.flow
        self.f.gate_controls.insert_many([{"_id": f"{flow}:v4", "open": True}, {"_id": f"{flow}:v5", "open": 0}])
        cfgs = {"v1": {"open": True}, "v2": {}, "v3": {"open": False}, "v4": {"open": False}, "v5": {}, "v6": {"open": True}}
        one_by_one = {g: valve_open(self.f, None, flow, g, c) for g, c in cfgs.items()}
        self.assertEqual(valves_open(self.f, None, flow, cfgs), one_by_one)
        self.assertEqual(one_by_one, {"v1": False, "v2": True, "v3": False, "v4": True, "v5": False, "v6": True})
        self.assertEqual(valves_open(self.f, None, flow, {}), {})

    def test_the_pipes_worked_out_once_are_the_pipes_worked_out_box_by_box(self):
        compiled = q._version(self.f, self.vid)["compiled"]
        back = self.stock._back(compiled)
        for b in [*compiled["boxes"], *compiled["gates"]]:
            for stop in (None, {"o"}):
                self.assertEqual(self.stock._gates_before(compiled, b, stop, back), self.stock._gates_before(compiled, b, stop))


class RoomLockTests(unittest.TestCase):
    """Phase 7 item 148: one flow edited together does not wait for another one writing its folder."""

    def setUp(self):
        from anvil import live
        self.live = live
        live.reset()
        self.addCleanup(live.reset)
        for name in ("ก", "ข"):
            live._rooms[name] = live.Room(name, Path("."), {"nodes": [{"id": "n1", "label": name}], "edges": []}, "s")

    def test_a_busy_room_does_not_hold_up_another(self):
        import threading
        busy, done = threading.Event(), threading.Event()

        def hold():
            with self.live._rooms["ข"].lock:  # "ข" writing its folder for a long time
                busy.set()
                done.wait(10)
        th = threading.Thread(target=hold)
        th.start()
        try:
            busy.wait(5)
            got = []
            reader = threading.Thread(target=lambda: got.append(self.live.flow_of("ก")))
            reader.start()
            reader.join(2)
            self.assertFalse(reader.is_alive(), "ก waited for ข")
            self.assertEqual(got[0]["nodes"][0]["label"], "ก")
        finally:
            done.set()
            th.join()

    def test_a_room_ended_meanwhile_is_not_handed_out(self):
        self.assertTrue(self.live.author_next("ก", "คุณTop"))
        self.live._rooms.pop("ก")
        self.assertFalse(self.live.author_next("ก", "คุณTop"))
        self.assertIsNone(self.live.flow_of("ก"))


class WorkerTests(unittest.TestCase):
    """Phase 7 items 150-151 on the worker: one kept connection, files a megabyte at a time, the work folder swept."""

    def setUp(self):
        import hashlib
        import http.server
        import json
        import socketserver
        import threading
        self.blob = ("ข้อมูล" * 300_000).encode("utf-8")
        self.sha = hashlib.sha256(self.blob).hexdigest()
        seen = self.seen = {"conns": set(), "puts": 0, "missing": []}

        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def answer(self, code, body: bytes, ctype="application/json"):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(h):
                seen["conns"].add(h.client_address)
                if h.path == "/api/blobs/" + self.sha:
                    h.answer(200, self.blob, "application/octet-stream")
                elif h.path == "/moved":
                    h.send_response(302)
                    h.send_header("Location", "https://elsewhere.example/")
                    h.send_header("Content-Length", "0")
                    h.end_headers()
                else:
                    h.answer(200, b'{"ok": true}')

            def do_POST(h):
                seen["conns"].add(h.client_address)
                body = json.loads(h.rfile.read(int(h.headers["Content-Length"])))
                seen["missing"].append(body["shas"])
                h.answer(200, json.dumps({"missing": [s for s in body["shas"] if s != self.sha]}).encode())

            def do_PUT(h):
                h.rfile.read(int(h.headers["Content-Length"]))
                seen["puts"] += 1
                h.answer(200, b'{"stored": true}')

        class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True
        self.httpd = S(("127.0.0.1", 0), H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.shutdown)
        from anvil import worker
        self.worker = worker
        self.c = worker.Client(f"http://127.0.0.1:{self.httpd.server_address[1]}")

    def test_one_connection_is_used_again(self):
        for _ in range(5):
            self.assertEqual(self.c.json("GET", "/api/health"), {"ok": True})
        self.assertEqual(len(self.seen["conns"]), 1)

    def test_a_redirect_is_never_followed(self):
        with self.assertRaises(self.worker.ApiError) as e:
            self.c.json("GET", "/moved")
        self.assertEqual(e.exception.status, 302)

    def test_files_come_and_go_by_parts_and_a_known_one_is_not_sent(self):
        import tempfile
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: self.worker.remove_tree(d))
        self.c.get_file(self.sha, d / "a.txt")
        self.assertEqual((d / "a.txt").read_bytes(), self.blob)
        self.assertEqual([p.name for p in d.iterdir()], ["a.txt"])  # no .part left
        with self.assertRaises(RuntimeError):
            self.c.get_file("0" * 64, d / "b.txt")  # the answer is not that file
        self.assertFalse((d / "b.txt").exists())
        self.c.put_file(d / "a.txt")  # the Server has it already
        self.assertEqual(self.seen["puts"], 0)
        (d / "new.txt").write_bytes(b"new")
        self.c.put_file(d / "new.txt")
        self.assertEqual(self.seen["puts"], 1)

    def test_a_cached_file_being_copied_is_not_replaced_by_a_second_download(self):
        # item 218: 3 jobs started together fetched the same box file; one job's copy of it failed with
        # PermissionError 13 because another job's download was put over it while it was being read (Windows)
        import shutil
        import tempfile
        import threading
        d = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: self.worker.remove_tree(d))
        dest = d / "_cache" / self.sha
        self.c.get_file(self.sha, dest, first_wins=True)
        errors, stop = [], threading.Event()

        def copy() -> None:
            while not stop.is_set():
                try:
                    shutil.copyfile(dest, d / f"copy-{threading.get_ident()}")
                except OSError as e:
                    errors.append(e)
        readers = [threading.Thread(target=copy) for _ in range(2)]
        for t in readers:
            t.start()
        try:
            for _ in range(60):
                self.c.get_file(self.sha, dest, first_wins=True)  # the same file again: the first one stays
        finally:
            stop.set()
            for t in readers:
                t.join()
        self.assertEqual(errors, [])
        self.assertEqual(dest.read_bytes(), self.blob)
        self.assertEqual(sorted(p.name for p in dest.parent.iterdir()), [self.sha])  # no .part left

    def test_old_job_folders_and_cache_files_are_swept(self):
        import os
        import tempfile
        import time
        w = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: self.worker.remove_tree(w))
        old = time.time() - 5 * 86400
        for name in ("job_aa_1-1", "job_bb_2-1", "job_cc_3-1"):
            (w / name).mkdir()
            os.utime(w / name, (old, old))
        (w / "keep-me").mkdir()
        os.utime(w / "keep-me", (old, old))
        (w / "_cache").mkdir()
        for i in range(4):
            f = w / "_cache" / f"{i:064x}"
            f.write_bytes(b"x" * 1000)
            t = old + i  # 3 is the one used last
            os.utime(f, (t, t))
        got = self.worker.sweep_work(w, {"job_bb_2-1"}, False, 2500)
        self.assertEqual(got, (2, 2))
        self.assertEqual(sorted(p.name for p in w.iterdir()), ["_cache", "job_bb_2-1", "keep-me"])
        self.assertEqual(sorted(p.name for p in (w / "_cache").iterdir()), [f"{2:064x}", f"{3:064x}"])
        self.assertEqual(self.worker.sweep_work(w, set(), True, 10 ** 9), (0, 0))  # --keep-work keeps folders

    def test_the_timing_reads_the_log_a_line_at_a_time_the_same(self):
        import io
        log = b"head\nexec\nls\n succeeded in 906ms\ncodex\nthinking\nsucceeded in 2s\ntokens used\n123\n"
        samples = [(0.5, 5), (1.0, 12), (2.0, 40), (3.0, 60), (4.0, len(log))]
        a = self.worker.timing_summary(samples, 0.1, 5.0, log, 5)
        b = self.worker.timing_summary(samples, 0.1, 5.0, io.BytesIO(log), 5)
        self.assertEqual(a, b)
        self.assertEqual(a["tool_calls"], 2)


if __name__ == "__main__":
    unittest.main()
