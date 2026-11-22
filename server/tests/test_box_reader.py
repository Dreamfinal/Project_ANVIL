"""ตัวอ่านผลกล่อง (phase 7 item 189, for the session that tunes the news factory): what one box got and made in a
run, job by job (queue.box_jobs; GET /api/runs/{run}/boxes/{box}/jobs and the team's pair).

Codex 22 Nov 2026 (letter 20): one trace can go through a box twice (Part 2 round 2: s4_5 had two jobs on ...dfaae8,
one DONE, one FAILED after 3 tries), so jobs are told apart by job_id; a failed job can still make pieces (⚠ ทางของงาน
พัง sends what came in on); the reason is "as the Server kept it", with the try it came from.

The jobs are driven from here as a machine would (claim / heartbeat / fail / complete on the same database), against a
Server process of its own. No AI, no Worker.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_box_reader
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from fan import drop_all  # noqa: E402
from test_runtime import MONGO_URI, mongo_ok  # noqa: E402
from test_tool import FAR, Srv  # noqa: E402

MD = "# หน้าที่\nเขียนร่างข่าว\n"


def log_text(n: int, answer: str) -> bytes:
    """A log.txt as Codex writes one: its header (model, effort), the prompt after "user", the answer after "codex"."""
    return (f"[ANVIL] ครั้งที่ {n}\nOpenAI Codex v0.167\n--------\nmodel: gpt-6-luna\nreasoning effort: high\n--------\n"
            f"user\nคำสั่งของครั้งที่ {n}\nบรรทัดสอง\ncodex\n{answer}\ntokens used\n1234\n").encode("utf-8")


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class BoxReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient

        from anvil import blobs, queue as q
        from anvil.teamshare import set_shared
        cls.q = q
        cls.tmp = Path(tempfile.mkdtemp(prefix="anvil-reader-"))
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.db = MongoClient(MONGO_URI, tz_aware=True)[cls.dbname]
        cls.s = Srv(cls.tmp, cls.dbname).start()
        cls.name = f"อ่านผล-{uuid.uuid4().hex[:4]}"
        ai = {"type": "agent", "provider": "codex", "agents_md": MD}

        def box(nid, label, outs, **more):
            return {"id": nid, "kind": "box", "parent": None, "label": label, "x": 10, "y": 20,
                    "inputs": [{"id": "in", "name": "เข้า", "required": True}],
                    "outputs": [{"id": p, "name": n} for p, n in outs], "executor": ai, **more}
        # a writes, b checks; b's "redo" goes back into a (at most once), so one piece goes through a twice
        flow = {"schema": "anvil-flow/1", "name": cls.name, "nodes": [
            box("a", "1 เขียน", [("out", "ร่าง"), ("hold", "พัง")], on_fail="hold"),
            box("b", "2 ตรวจ", [("pass", "ผ่าน"), ("redo", "แก้")]),
            {"id": "v", "kind": "gate", "parent": None, "label": "วาล์ว", "x": 0, "y": 0, "gate": {"type": "valve", "open": True},
             "inputs": [{"id": "in", "name": "in"}], "outputs": [{"id": "out", "name": "out"}]}], "edges": [
            {"id": "e1", "from": {"node": "a", "port": "out"}, "to": {"node": "b", "port": "in"}},
            {"id": "e3", "from": {"node": "b", "port": "pass"}, "to": {"node": "v", "port": "in"}},
            {"id": "e2", "from": {"node": "b", "port": "redo"}, "to": {"node": "a", "port": "in"}, "maxHops": 1}]}
        s, v = cls.s.req("POST", f"/api/flows/{urllib.parse.quote(cls.name, safe='')}/publish", flow)
        assert s == 200, v
        cls.news = [{**blobs.put(cls.db, f"ข่าว {k}".encode("utf-8")), "name": "รับแฟ้ม/packet.json"} for k in (1, 2, 3)]
        s, r = cls.s.req("POST", "/api/runs", {"version_id": v["version_id"], "max_attempts": 3,
                                               "ai": {"provider": "codex", "model": "gpt-6-luna", "effort": "high"},
                                               "inputs": [*({"box": "a", "port": "in", "items": [it], "data": {"k": k}}
                                                            for k, it in enumerate(cls.news, 1)),
                                                          {"box": "b", "port": "in", "items": [], "data": {"k": 4}}]})
        assert s == 200, r
        cls.rid = r["run_id"]
        w = q.register_worker(cls.db, "เครื่องทดสอบ", ["codex"], 4)
        cls.w = cls.db.workers.find_one({"_id": w["worker_id"]})
        f = q.on_run(cls.db, cls.rid)
        cls.f = f
        # piece 4 goes into b straight away: it waits until the end (its machine is gone on its last try)
        f.jobs.update_many({"box": "b"}, {"$set": {"not_before": q.now().replace(year=2099)}})
        cls.trace4 = f.jobs.find_one({"box": "b"})["trace"]
        others = {"box": "b", "status": "READY", "trace": {"$ne": cls.trace4}}

        def take(box):
            got = q.claim(cls.db, cls.w)
            assert got and got["box"]["id"] == box, got
            q.heartbeat(cls.db, cls.w, got["job_id"], got["token"], {"model": "gpt-6-luna", "effort": "high"})
            return got

        def log(n, answer):
            return blobs.put(cls.db, log_text(n, answer))

        def ok(got, outputs, n=1, answer='{"ok": true}'):
            q.complete(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex, outputs, log=log(n, answer),
                       metrics={"seconds": 3.5, "tokens": 900})

        draft = blobs.put(cls.db, "ร่างที่ 1".encode("utf-8"))
        # piece 1: a (job 1) writes, b sends it back, a (job 2, the same trace) fails three times
        j1 = take("a")
        cls.trace1 = j1["trace"]
        # a file of the box's own called data.json (Codex letter 21: it met the piece's data.json in --files)
        own = {**blobs.put(cls.db, '{"ไฟล์ของกล่อง": true}'.encode("utf-8")), "name": "data.json"}
        ok(j1, {"out": [{"items": [{**draft, "name": "ร่าง.md"}, own], "data": {"ร่าง": 1}}]})
        j2 = take("a")  # piece 2 first: the oldest job goes first
        cls.trace2 = j2["trace"]
        ok(j2, {"out": [{"items": [{**draft, "name": "ร่าง.md"}], "data": {"ร่าง": 2, "ยาว": "ก" * 5000}}]})
        j3 = take("a")
        cls.trace3 = j3["trace"]
        ok(j3, {"out": [{"items": [], "data": {"ร่าง": 3, "ข้อความ": "ไม่มีไฟล์ มีแต่ data"}}]})
        jb = take("b")
        assert jb["trace"] == cls.trace1, (jb["trace"], cls.trace1)
        ok(jb, {"redo": [{"items": [{**draft, "name": "ร่าง.md"}], "data": {"แก้": "ย่อหน้า 2"}}]}, answer='{"redo": 1}')
        # b's job of piece 2 waits (not taken here); a takes piece 1 again and fails it three times
        f.jobs.update_many({"box": "b", "status": "READY"}, {"$set": {"not_before": q.now().replace(year=2099)}})
        for n in (1, 2, 3):
            f.jobs.update_many({"box": "a", "status": "READY"}, {"$set": {"not_before": q.now()}})
            got = q.claim(cls.db, cls.w)
            assert got and got["box"]["id"] == "a" and got["trace"] == cls.trace1, got
            cls.twice = got["job_id"]
            q.heartbeat(cls.db, cls.w, got["job_id"], got["token"], {"model": "gpt-6-luna", "effort": "high"})
            q.fail(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex,
                   f"แบบฟอร์ม: กติกาของกล่อง after: ครั้งที่ {n} " + "ข" * (4100 if n == 3 else 10),
                   log=log(n, '{"form": ' if n == 2 else f'{{"try": {n},\n "หลายบรรทัด": true}}'))
        cls.first = j1["job_id"]
        # b: piece 2 fails once then passes; piece 3 fails for good, and b has no ⚠ ทางของงานพัง
        f.jobs.update_many(others, {"$set": {"not_before": q.now()}})
        got = take("b")
        assert got["trace"] == cls.trace2, got
        q.fail(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex, "ครั้งแรกยังไม่ผ่าน", log=log(1, '{"x": 1}'))
        got = take("b")  # piece 2 waits its backoff: piece 3 comes first
        assert got["trace"] == cls.trace3, got
        q.fail(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex, "ไม่ลองซ้ำ", retryable=False, log=log(1, '{"x": 3}'))
        f.jobs.update_many(others, {"$set": {"not_before": q.now()}})
        got = take("b")
        assert got["trace"] == cls.trace2 and got["attempt"] == 2, got
        ok(got, {"pass": [{"items": [], "data": {"ผ่าน": True}}]}, n=2)
        # piece 4 at b: two tries the box's rules refuse, then the machine is gone on the third (DEAD, LEASE_EXPIRED)
        for n in (1, 2, 3):
            f.jobs.update_many({"box": "b", "status": "READY"}, {"$set": {"not_before": q.now()}})
            got = take("b")
            assert got["attempt"] == n, got
            cls.dead = got["job_id"]
            if n < 3:
                q.fail(cls.db, cls.w, got["job_id"], got["token"], uuid.uuid4().hex, f"กฎไม่ผ่าน ครั้งที่ {n}", log=log(n, '{"x": 4}'))
        f.jobs.update_one({"_id": cls.dead}, {"$set": {"lease.expires_at": q.now().replace(year=2000)}})
        assert q.reap_expired(cls.db) == 1

    @classmethod
    def tearDownClass(cls):
        cls.s.stop()
        drop_all(cls.db.client, cls.dbname)
        cls.db.client.close()
        shutil.rmtree(cls.tmp, True)

    def read(self, box="a", headers=None, team=False, **query):
        path = f"/api/{'team/' if team else ''}runs/{self.rid}/boxes/{urllib.parse.quote(box, safe='')}/jobs"
        if query:
            path += "?" + urllib.parse.urlencode(query)
        return self.s.req("GET", path, None, headers)

    # ---- the jobs, told apart
    def test_r1_one_trace_twice_two_jobs(self):
        s, r = self.read(trace=self.trace1[-6:])
        self.assertEqual(s, 200, r)
        self.assertEqual([(j["job_id"], j["status"]) for j in r["jobs"]], [(self.first, "DONE"), (self.twice, "FAILED")])
        self.assertEqual({j["trace"] for j in r["jobs"]}, {self.trace1})
        self.assertEqual((r["total"], r["shown"], r["more"], r["label"], r["logs_kept"]), (2, 2, False, "1 เขียน", 5))
        s, whole = self.read(trace=self.trace1)
        self.assertEqual([j["job_id"] for j in whole["jobs"]], [self.first, self.twice], "the whole trace finds the same")

    def test_r2_what_a_job_that_passed_got_and_made(self):
        s, r = self.read(trace=self.trace1)
        j = r["jobs"][0]
        self.assertEqual(j["got"], [{"port": "in", "port_name": "เข้า", "packet": j["got"][0]["packet"],
                                     "items": [{"name": "รับแฟ้ม/packet.json", "sha256": self.news[0]["sha256"],
                                                "size": self.news[0]["size"]}],
                                     "data": '{"k": 1}', "data_cut": False}])
        self.assertEqual(len(j["made"]), 1)
        m = j["made"][0]
        self.assertEqual((m["port"], m["port_name"], m["on_fail"], m["items"][0]["name"]), ("out", "ร่าง", False, "ร่าง.md"))
        self.assertEqual(json.loads(m["data"]), {"ร่าง": 1})
        self.assertEqual(m["where"]["route"], "a:out>b:in")
        self.assertEqual((j["attempt"], j["max_attempts"], j["metrics"]["tokens"]), (1, 3, 900))
        self.assertEqual([(t["attempt"], t["ok"]) for t in j["tries"]], [(1, True)])
        self.assertIsNone(j["error"])
        self.assertEqual(j["ran_with"]["reported"]["model"], "gpt-6-luna")
        self.assertEqual(j["ran_with"]["picked"], {"provider": "codex", "model": "gpt-6-luna", "effort": "high"})

    def test_r3_a_failed_job_every_try_and_what_it_sent_on(self):
        s, r = self.read(trace=self.trace1, status="FAILED")
        self.assertEqual(s, 200, r)
        [j] = r["jobs"]
        self.assertEqual((j["job_id"], j["attempt"]), (self.twice, 3))
        self.assertEqual([(t["attempt"], t["ok"], bool(t["log"])) for t in j["tries"]],
                         [(1, False, True), (2, False, True), (3, False, True)])
        self.assertTrue(all(t["error"].startswith(f"แบบฟอร์ม: กติกาของกล่อง after: ครั้งที่ {t['attempt']}") for t in j["tries"]))
        self.assertEqual(len({t["log"]["sha256"] for t in j["tries"]}), 3, "each try its own log")
        e = j["error"]
        self.assertEqual((e["attempt"], e["cut_at_server"], len(e["text"])), (3, True, 4000), "kept as the Server has it")
        self.assertEqual(j["failed_to"], "hold")
        self.assertEqual(len(j["made"]), 1, "a failed job still made a piece: what came in, by ⚠ ทางของงานพัง")
        m = j["made"][0]
        self.assertEqual((m["port"], m["port_name"], m["on_fail"]), ("hold", "พัง", True))
        self.assertEqual(m["items"][0]["name"], "ร่าง.md")
        self.assertEqual(json.loads(m["data"])["status"], "FAILED")
        self.assertEqual(m["where"], {"sink_port": "a:hold", "flags": ["sink"]})
        self.assertEqual(j["got"][0]["items"][0]["name"], "ร่าง.md", "the second time it got b's piece")

    def test_r4_status_trace_limit(self):
        s, r = self.read(status="DONE")
        self.assertEqual([j["status"] for j in r["jobs"]], ["DONE", "DONE", "DONE"])
        s, r = self.read(limit=1)
        self.assertEqual((r["total"], r["shown"], r["more"]), (4, 1, True), "says there were more")
        s, r = self.read(trace="zzzzzz")
        self.assertEqual((s, r["jobs"], r["total"]), (200, [], 0), "no match: an empty list, not 404")
        s, r = self.read(trace=self.trace2[-6:])
        self.assertEqual(len(r["jobs"]), 1)
        self.assertTrue(r["jobs"][0]["made"][0]["data_cut"])
        self.assertEqual(len(r["jobs"][0]["made"][0]["data"]), 4000)

    def test_r7_failed_then_passed_and_failed_with_no_way_out(self):
        s, r = self.read(box="b", trace=self.trace2)
        [j] = r["jobs"]
        self.assertEqual((j["status"], j["attempt"]), ("DONE", 2))
        self.assertEqual(j["error"]["text"], "ครั้งแรกยังไม่ผ่าน")
        self.assertEqual((j["error"]["attempt"], j["error"]["earlier_try"]), (1, True), "the reason of try 1, the job passed after")
        self.assertEqual([(t["attempt"], t["ok"], t.get("error")) for t in j["tries"]], [(1, False, "ครั้งแรกยังไม่ผ่าน"), (2, True, None)])
        self.assertEqual([(m["port"], m["where"].get("route")) for m in j["made"]], [("pass", "b:pass>v:in")])
        self.assertEqual(j["made_total"], 1, "one piece left the box")
        self.assertEqual([(m["port"], m["where"]) for m in j["onward"]], [("pass", {"sink_port": "v:out", "flags": ["sink"]})],
                         "the valve passed it on: there apart, not a second piece made")
        self.assertEqual(j["onward_total"], 1)
        s, r = self.read(box="b", trace=self.trace3)
        [j] = r["jobs"]
        self.assertEqual((j["status"], j["attempt"], j["error"]["earlier_try"]), ("FAILED", 1, False))
        self.assertEqual((j["made"], j["made_total"], j["failed_to"]), ([], 0, None), "no ⚠ way out: nothing sent on")
        self.assertEqual(json.loads(j["got"][0]["data"])["ข้อความ"], "ไม่มีไฟล์ มีแต่ data", "words with no file come too")
        self.assertEqual(j["got"][0]["items"], [])
        s, r = self.read(trace=self.trace1, status="FAILED")
        self.assertFalse(r["jobs"][0]["error"]["earlier_try"], "a's last try is the one that failed")
        self.assertEqual(json.loads(r["jobs"][0]["got"][0]["data"]), {"แก้": "ย่อหน้า 2"})

    def test_r8_the_reason_of_a_machine_gone_is_not_an_earlier_try(self):
        """Codex letter 21: try 1 refused by the rules, the last try's machine gone for good (DEAD, LEASE_EXPIRED)."""
        s, r = self.read(box="b", trace=self.trace4)
        [j] = r["jobs"]
        self.assertEqual((j["job_id"], j["status"], j["attempt"]), (self.dead, "DEAD", 3))
        self.assertEqual(j["error"], {"text": "LEASE_EXPIRED", "attempt": None, "cut_at_server": False, "earlier_try": False},
                         "not said to be try 2's, nor an old one")
        self.assertEqual([(t["attempt"], t["ok"], t.get("error")) for t in j["tries"]],
                         [(1, False, "กฎไม่ผ่าน ครั้งที่ 1"), (2, False, "กฎไม่ผ่าน ครั้งที่ 2"), (3, None, None)])
        self.assertEqual([e["event"] for e in j["events"]], ["failed", "failed", "lease_expired"])

    def test_r0_no_name_given_twice_in_a_module(self):
        """A helper named as a module's own variable took its place (Codex letter 21: _made, the new jobs' clock of
        queue.py, became the reader's function). No module of anvil/ gives one top-level name twice."""
        import ast
        import threading
        from collections import defaultdict

        from anvil import queue as q
        self.assertIsInstance(q._made, threading.local)
        twice = []
        for p in sorted((HERE.parent / "anvil").glob("*.py")):
            seen = defaultdict(list)
            for n in ast.parse(p.read_text(encoding="utf-8")).body:
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    seen[n.name].append(n.lineno)
                elif isinstance(n, ast.Assign):
                    for t in n.targets:
                        if isinstance(t, ast.Name):
                            seen[t.id].append(n.lineno)
            twice += [f"{p.name}: {k} {v}" for k, v in seen.items() if len(v) > 1]
        self.assertEqual(twice, [])

    def test_r5_what_is_refused_in_thai(self):
        cases = [({"status": "failed"}, "status"), ({"limit": 0}, "limit"), ({"limit": 201}, "limit"),
                 ({"limit": "ยี่สิบ"}, "limit"), ({"trace": "ab"}, "trace"), ({"statu": "FAILED"}, "statu"),
                 ({"trace": "a.b*cd"}, "trace")]
        for query, field in cases:
            s, r = self.read(**query)
            self.assertEqual((s, r.get("code")), (422, "BAD_REQUEST"), (query, r))
            self.assertIn(field, r["detail"])
            self.assertTrue(r["detail"].startswith("ค่าที่ส่งมาไม่ถูก"), r)
        s, r = self.read(box="ไม่มี")
        self.assertEqual((s, r.get("code")), (404, "BOX_NOT_IN_RUN"), r)
        self.assertIn("ไม่มีกล่อง", r["detail"])
        s, r = self.s.req("GET", f"/api/runs/run_{self.f.key}_{'0' * 20}/boxes/a/jobs")
        self.assertEqual((s, r.get("code")), (404, "RUN_NOT_FOUND"), r)
        s, r = self.read(headers=FAR)
        self.assertIn(s, (401, 403), "from another house without the owner's key: refused")

    # ---- the team
    def fetch(self, path, headers):
        """A file, as bytes (status, data)."""
        r = urllib.request.Request(self.s.url + path, headers=headers)
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def member(self, role):
        s, m = self.s.req("POST", "/api/members/request", {"name": f"ทีม-{role}-{uuid.uuid4().hex[:4]}"}, FAR)
        self.assertEqual(s, 200, m)
        self.assertEqual(self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})[0], 200)
        return {**FAR, "X-Member-Key": m["key"]}

    def test_r6_a_member_reads_an_open_run_only(self):
        from anvil.teamshare import set_shared
        viewer = self.member("view")
        s, r = self.read(team=True, headers=viewer)
        self.assertEqual((s, r.get("code")), (404, "RUN_NOT_FOUND"), "a factory not opened to the team")
        set_shared(self.db, self.name, True)
        self.addCleanup(set_shared, self.db, self.name, False)
        s, r = self.read(team=True, headers=viewer, trace=self.trace1)
        self.assertEqual(s, 200, r)
        s, mine = self.read(trace=self.trace1)
        self.assertEqual(r, mine, "the same reader as the owner's")
        for t in r["jobs"][1]["tries"]:  # every log it names, and every file, a member can fetch from that run
            s, data = self.fetch(f"/api/team/runs/{self.rid}/blobs/{t['log']['sha256']}", viewer)
            self.assertEqual(s, 200)
            self.assertIn(f"คำสั่งของครั้งที่ {t['attempt']}".encode("utf-8"), data)
        sha = r["jobs"][1]["made"][0]["items"][0]["sha256"]
        self.assertEqual(self.fetch(f"/api/team/runs/{self.rid}/blobs/{sha}", viewer), (200, "ร่างที่ 1".encode("utf-8")))
        s, r = self.read(team=True, headers=FAR)
        self.assertIn(s, (401, 403), r)


if __name__ == "__main__":
    unittest.main()
