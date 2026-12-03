"""🔒 Claude is locked on this Server (phase 7 item 248). Needs Mongo, no AI, no Server, no Worker.

Owner 1 Dec 2026: "ช่วยเมคชัวด้วยนะว่ามันลอคได้จริงๆ ฉันไม่อยากให้โควต้านายกับฉันหมดซะก่อน" · "รวมถึง admin ที่สั่ง server
รันด้วย": the owner's runs and a แอดมิน's on the machines picked use Codex only; a member's run on their own machine
may use Claude (their own quota). Three locks, each tested alone: start_run refuses, no machine takes such a job, and
the Server's own worker never starts Claude Code. The same over HTTP: tests.test_runtime (test_r7, test_r7b).
Run: cd server; python -m unittest tests.test_claude_lock
"""
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import queue as q  # noqa: E402
from anvil import store  # noqa: E402
from anvil import worker  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"
HERE = Path(__file__).resolve().parent


def one_box(executor):
    node = {"id": "ag", "kind": "box", "parent": None, "label": "ag", "x": 0, "y": 0,
            "inputs": [{"id": "in", "name": "in"}], "outputs": [{"id": "out", "name": "out"}], "executor": executor}
    return {"schema": "anvil-flow/1", "name": "x", "nodes": [node], "edges": []}


CODEX_BOX = {"type": "agent", "provider": "codex", "agents_md": "ทำงาน"}
CLAUDE_BOX = {"type": "agent", "provider": "claude", "agents_md": "ทำงาน", "model": "opus"}


class ServerLockTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.db = self.cli[f"anvil_test_claudelock_{uuid.uuid4().hex[:8]}"]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.db.name)
        self.name = f"ล็อก-{uuid.uuid4().hex[:6]}"
        self.f = store.for_flow(self.db, self.name)
        self.addCleanup(self.cli.drop_database, self.f.real.name)
        self.member = {"_id": "m_nu", "name": "นุ"}
        self.db.members.insert_one({**self.member, "code": "1234", "status": "approved", "role": "admin", "created_at": q.now()})

    def version(self, executor=CODEX_BOX):
        return q.publish(self.db, self.name, one_box(executor), library=False)["version_id"]

    def start(self, ai=None, executor=CODEX_BOX, **kw):
        return q.start_run(self.db, self.version(executor), [{"box": "ag", "port": "in", "data": {"text": "x"}}], ai=ai, **kw)

    def refused(self, **kw):
        runs = self.f.runs.count_documents({})
        with self.assertRaises(q.QueueError) as e:
            self.start(**kw)
        self.assertEqual((e.exception.status, e.exception.code), (422, "CLAUDE_LOCKED"))
        self.assertIn("ใช้ได้แค่ Codex", e.exception.message, "said in Thai")
        self.assertEqual(self.f.runs.count_documents({}), runs, "nothing kept: no run, no job")
        self.assertEqual(self.f.jobs.count_documents({}), 0)

    # -- lock 1: start_run (every way to start a run goes through it: /api/runs, scripts, the team web, the แอดมิน's
    #    machines, 🔁, inbox autostart, ปล่อยออก, the panel's AI, the read test)
    def test_the_owners_run_with_claude_is_refused_not_switched(self):
        self.refused(ai={"provider": "claude"})
        self.refused(ai={"provider": "claude", "model": "fable", "effort": "max"})
        self.refused(ai={"provider": "claude", "effort": "ultra"})

    def test_a_admins_run_on_the_machines_picked_is_refused_too(self):
        # "รวมถึง admin ที่สั่ง server รันด้วย"
        self.refused(ai={"provider": "claude"}, admin=self.member)

    def test_a_members_run_on_their_own_machine_may_use_claude(self):
        r = self.start(ai={"provider": "claude"}, member=self.member)
        run = self.f.runs.find_one({"_id": r["run_id"]})
        self.assertEqual(run["ai"]["provider"], "claude", "their own quota: the pick stays as picked")
        self.assertIn("claude", self.f.jobs.find_one({"run_id": r["run_id"]})["requires"])

    def test_a_box_or_agent_set_to_claude_runs_on_codex_when_nothing_is_picked(self):
        # the box's own provider is never used (queue.picked): Codex with Luna high, never Claude
        r = self.start(executor=CLAUDE_BOX)
        run = self.f.runs.find_one({"_id": r["run_id"]})
        self.assertEqual(run["ai"], {"model": "gpt-6-luna", "effort": "high"})
        job = self.f.jobs.find_one({"run_id": r["run_id"]})
        self.assertEqual(job["requires"], ["codex"])
        self.assertEqual(q.picked(CLAUDE_BOX, run["ai"])["provider"], "codex")
        self.assertNotIn("opus", str(q.picked(CLAUDE_BOX, run["ai"])), "nor the box's Claude model")

    def test_the_panels_ai_takes_the_boxs_provider_and_is_refused_with_claude(self):
        # ให้ AI วิเคราะห์ / ปรับปรุงแผง run with the box's provider (api._ai_of): a Claude box is refused, said
        from anvil.api import _ai_of
        self.refused(ai=_ai_of(CLAUDE_BOX), executor=CLAUDE_BOX)

    def test_an_unknown_provider_is_still_refused_as_unknown(self):
        with self.assertRaises(q.QueueError) as e:
            self.start(ai={"provider": "gemini-cli"})
        self.assertEqual(e.exception.code, "BAD_AI")

    # -- 🔁 ทำงานไปเรื่อยๆ: a chain started with Claude before the lock ends, said why, never tried again
    def test_a_loop_kept_with_claude_ends_instead_of_starting_a_round(self):
        vid = self.version()
        rid = f"run_{self.f.key}_{uuid.uuid4().hex[:20]}"
        self.f.real.runs.insert_one({
            "_id": rid, "version_id": vid, "name": self.name, "created_at": q.now(), "held": True,
            "stop": {"kind": "results"},
            "loop": {"chain": rid, "round": 1, "started": q.now(), "next_at": q.now(), "targets": {},
                     "recipe": {"version_id": vid, "inputs": [{"box": "ag", "port": "in", "data": {"text": "x"}}],
                                "limits": {}, "ai": {"provider": "claude"}, "member": None, "admin": None}}})
        self.assertEqual(q.tick_loops(self.db, [self.f]), 0, "no round started")
        lp = self.f.runs.find_one({"_id": rid})["loop"]
        self.assertTrue(lp.get("done"))
        self.assertIn("ใช้ได้แค่ Codex", lp.get("end", ""))
        self.assertEqual(self.f.runs.count_documents({}), 1)

    # -- lock 2: no machine takes a job of the owner's or a แอดมิน's run that needs Claude (one kept from before)
    def test_no_machine_takes_an_owners_claude_job(self):
        t = q.now()

        def job(member=None, workers=None):
            jid = f"job_{self.f.key}_{uuid.uuid4().hex[:20]}"
            self.f.real.jobs.insert_one({"_id": jid, "status": "READY", "not_before": t, "created_at": t,
                                         "requires": ["claude"], "member": member, "workers": workers})
            return jid
        owners = job()
        sent = job(workers=["w_nu"])  # the owner's, sent to a member's machine
        theirs = job(member="m_nu")
        offers = ["claude", "codex"]
        server_pc = {"_id": "w_server", "tags": offers}
        nu_pc = {"_id": "w_nu", "tags": offers, "member": "m_nu"}
        take = lambda w: {j["_id"] for j in self.f.real.jobs.find({"status": "READY", **q._may_take(w, offers)})}  # noqa: E731
        self.assertEqual(take(server_pc), set(), "the owner's machine, Claude or not")
        self.assertEqual(take(nu_pc), {theirs}, "a member's machine: their own Claude job only")
        self.assertNotIn(owners, take(nu_pc))
        self.assertNotIn(sent, take(nu_pc))
        # a Codex job still goes as before
        self.f.real.jobs.update_one({"_id": owners}, {"$set": {"requires": ["codex", "t1"]}})
        self.assertEqual(take({**server_pc, "tags": ["codex", "t1"]}), set(), "it needs t1, which is not offered")
        self.assertEqual({j["_id"] for j in self.f.real.jobs.find({"status": "READY", **q._may_take(server_pc, ["codex", "t1"])})},
                         {owners})


class WorkerLockTests(unittest.TestCase):
    """lock 3: the Server's own worker (--no-claude) never starts Claude Code, whatever the job says."""

    def setUp(self):
        self.addCleanup(setattr, worker, "NO_CLAUDE", worker.NO_CLAUDE)

    def test_no_claude_finds_no_claude_cli_even_when_one_is_there(self):
        with mock.patch.dict(os.environ, {"ANVIL_CLAUDE": str(HERE / "fake_claude.cmd")}):
            worker.NO_CLAUDE = False
            self.assertEqual(worker.find_cli("claude"), str(HERE / "fake_claude.cmd"), "the fake is found when not locked")
            worker.NO_CLAUDE = True
            self.assertIsNone(worker.find_cli("claude"))

    def test_a_job_that_says_claude_is_refused_before_anything_runs(self):
        worker.NO_CLAUDE = True

        class Nothing:  # the lock comes first: no folder, no files, no process
            def __getattr__(self, name):
                raise AssertionError(f"the job went on to {name}")
        for ex in (CLAUDE_BOX, {"type": "agent-python", "provider": "claude", "agents_md": "x"},
                   {"type": "llm-cli", "provider": "claude", "prompt": "x"},
                   {"type": "agent", "provider": "claude", "agents_md": "x", "answer": "form"}):
            with self.assertRaises(worker.ProviderLocked) as e:
                worker.Job.execute(Nothing(), {"label": "ag", "executor": ex})
            self.assertIn("ไม่ได้เรียก Claude", str(e.exception))
        # Codex goes on (to the job's own work, here the stand-in)
        with self.assertRaises(AssertionError):
            worker.Job.execute(Nothing(), {"label": "ag", "executor": CODEX_BOX})

    def test_no_claude_never_offers_the_claude_tag(self):
        # neither found by itself nor typed in --tags: the machine registers without it, so no Claude job comes to it
        got = {}

        def register(server, sid, name, tags, *rest):
            got["tags"] = tags
            raise SystemExit("stop here")
        for no_claude, want in ((True, False), (False, True)):
            with mock.patch.dict(os.environ, {"ANVIL_CLAUDE": str(HERE / "fake_claude.cmd")}),                     mock.patch.object(worker, "find_server", return_value=("http://127.0.0.1:1", "sid")),                     mock.patch.object(worker, "load_or_register", side_effect=register):
                with self.assertRaises(SystemExit):
                    worker.main(["--server", "http://127.0.0.1:1", "--name", "t", "--tags", "claude,t1",
                                 "--key-file", str(Path(tempfile.gettempdir()) / "anvil-claude-lock-test.json"),
                                 *(["--no-claude"] if no_claude else [])])
            self.assertEqual(worker.NO_CLAUDE, no_claude)
            self.assertIn("t1", got["tags"])
            self.assertEqual("claude" in got["tags"], want, got["tags"])

    def test_the_server_starts_its_own_worker_with_no_claude(self):
        from anvil import api
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(api, "DATA_DIR", Path(tmp)), \
                mock.patch.object(api, "_secret", return_value="join"), mock.patch("subprocess.Popen") as popen:
            api._set_local_worker(1)
            args = popen.call_args[0][0]
            api._local["log"].close()
            api._local.update(proc=None, slots=0, log=None)
        self.assertIn("--no-claude", args)
        self.assertTrue(str(args[1]).endswith("run_worker.py"))


if __name__ == "__main__":
    unittest.main()
