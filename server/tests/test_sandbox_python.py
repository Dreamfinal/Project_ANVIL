"""The Python a Codex agent runs its scripts with on Windows (worker.sandbox_python): it must start before an
agent is given it, a broken copy is made again, and one that cannot be mended stops the job before any AI.

17 Nov 2026, job_8b0fed7b_7d84c983c5514a45ae1c (box 5.2): the copy in %TEMP% had python.exe but had lost
Lib/encodings and most of Lib; the agent ran 13 shell commands hunting for a Python for 6 minutes.
No Mongo, no Server and no AI: python -m unittest tests.test_sandbox_python"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import worker  # noqa: E402

BASE = Path(getattr(sys, "_base_executable", sys.executable)).resolve().parent


def starts(exe: Path) -> subprocess.CompletedProcess:
    return subprocess.run([str(exe), "-X", "utf8", "-B", "-c", "import encodings, json; print('ok')"],
                          capture_output=True, timeout=60)


@unittest.skipUnless(os.name == "nt", "the copy is made for Codex's sandbox user on Windows only")
class SandboxPythonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-sbpy-"))  # in %TEMP%, like a worker's own folder
        self.said: list[str] = []
        worker._SANDBOX_PY_OK.clear()

    def tearDown(self):
        worker.remove_tree(self.tmp)

    def fresh(self) -> Path:
        exe = worker.sandbox_python(self.tmp, say=self.said.append)
        self.assertEqual(starts(exe).returncode, 0)
        return exe

    def test_made_once_then_started(self):
        exe = self.fresh()
        self.assertTrue((exe.parent / worker.PY_FILES).is_file(), "the copy lists its files")
        self.assertEqual(starts(exe).stdout.strip(), b"ok")
        worker._SANDBOX_PY_OK.clear()
        self.said.clear()
        self.assertEqual(worker.sandbox_python(self.tmp, say=self.said.append), exe)
        self.assertEqual(self.said, [], "a whole copy is used as it is: nothing to say")

    def test_lost_encodings_is_made_again(self):
        """the case of 17 Nov: python.exe there, Lib/encodings gone"""
        exe = self.fresh()
        worker.remove_tree(exe.parent / "Lib" / "encodings")
        r = starts(exe)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(b"encodings", r.stderr, "the broken copy fails as the job's did")
        self.said.clear()
        worker._SANDBOX_PY_OK.clear()
        self.assertEqual(worker.sandbox_python(self.tmp, say=self.said.append), exe)
        self.assertEqual(starts(exe).stdout.strip(), b"ok", "mended")
        self.assertIn("ไฟล์หายไป", self.said[0])
        self.assertIn("encodings", self.said[0])
        self.assertIn("ทำสำเนา Python ของ Agent ใหม่แล้ว", self.said[-1])
        self.assertEqual([p.name for p in exe.parent.parent.iterdir()], [exe.parent.name], "nothing left beside it")

    def test_old_copy_without_a_list_is_made_again(self):
        """a copy made before 17 Nov has no .anvil-files: it cannot be told whole, so it is made once more"""
        exe = self.fresh()
        (exe.parent / worker.PY_FILES).unlink()
        (exe.parent / "Lib" / "encodings" / "__init__.py").unlink()  # and broken as the job's was
        worker._SANDBOX_PY_OK.clear()
        self.said.clear()
        worker.sandbox_python(self.tmp, say=self.said.append)
        self.assertIn(worker.PY_FILES, self.said[0])
        self.assertEqual(starts(exe).returncode, 0)

    def test_a_good_start_counts_for_a_while(self):
        exe = self.fresh()
        worker.remove_tree(exe.parent / "Lib" / "encodings")
        self.said.clear()
        worker.sandbox_python(self.tmp, say=self.said.append)  # checked a moment ago: not again yet
        self.assertEqual(self.said, [])
        worker._SANDBOX_PY_OK[exe.parent] -= worker.SANDBOX_PY_RECHECK + 1  # ten minutes later
        worker.sandbox_python(self.tmp, say=self.said.append)
        self.assertEqual(starts(exe).returncode, 0)
        self.assertTrue(self.said)


class FakeClient:
    def __init__(self):
        self.calls: list[tuple[str, str, dict]] = []

    def json(self, method, path, body=None, headers=None):
        self.calls.append((method, path, body))
        return {}

    def put_file(self, path):
        return {"sha256": "x", "size": Path(path).stat().st_size}


@unittest.skipUnless(os.name == "nt", "the copy is made for Codex's sandbox user on Windows only")
class CannotBeMendedTests(unittest.TestCase):
    """A Python that cannot be copied whole (here: a made-up install with python.exe and an empty encodings):
    the job ends on the worker's side with the path and the reason, and no AI is asked."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-sbpy-"))
        self.base = self.tmp / "bad-install"
        (self.base / "Lib" / "encodings").mkdir(parents=True)
        (self.base / "Lib" / "encodings" / "__init__.py").write_text("raise ImportError('broken on purpose')\n")
        # Lib/os.py is how python.exe knows its own Lib is here (without it, it would find the real install)
        shutil.copy(BASE / "Lib" / "os.py", self.base / "Lib" / "os.py")
        for f in BASE.iterdir():
            if f.is_file() and f.suffix.lower() in (".exe", ".dll"):
                shutil.copy(f, self.base / f.name)
        self.was = getattr(sys, "_base_executable", None)
        sys._base_executable = str(self.base / "python.exe")
        worker._SANDBOX_PY_OK.clear()

    def tearDown(self):
        if self.was is None:
            del sys._base_executable
        else:
            sys._base_executable = self.was
        worker.remove_tree(self.tmp)

    def test_raised_with_the_path_and_why(self):
        with self.assertRaises(worker.WorkerPythonBroken) as e:
            worker.sandbox_python(self.tmp / "work")
        self.assertIn("python.exe", str(e.exception))
        self.assertIn("ยังไม่ได้", str(e.exception))

    def test_job_fails_before_any_ai(self):
        work = self.tmp / "work"
        cache = work / "_cache"
        cache.mkdir(parents=True)
        (cache / "abc").write_text("print('hi')\n", encoding="utf-8")
        job = {"job_id": "job_t", "attempt": 1, "token": "t", "lease_seconds": 60, "trace": "tr", "inputs": {},
               "box": {"id": "b", "label": "5.2 ทดสอบ", "inputs": [], "outputs": [{"id": "o", "name": "ผล"}],
                       "executor": {"type": "agent-python", "provider": "codex", "agents_md": "# งาน\nทำงาน\n",
                                    "scripts": [{"name": "desk_support.py", "sha256": "abc"}]}}}
        client, ai, logged = FakeClient(), [], []
        was_cli, was_run = worker.find_cli, worker.Job._run_process
        worker.find_cli = lambda provider: ai.append(("find_cli", provider)) or "codex.exe"
        worker.Job._run_process = lambda self, *a, **k: ai.append(("run", a))
        try:
            j = worker.Job(client, job, work, logged.append)
            j.cache = cache
            j.run()
        finally:
            worker.find_cli, worker.Job._run_process = was_cli, was_run
        self.assertEqual(ai, [], "no AI tool was looked for or started")
        fails = [b for m, p, b in client.calls if p.endswith("/fail")]
        self.assertEqual(len(fails), 1)
        self.assertEqual(fails[0]["kind"], "WORKER_PYTHON")
        self.assertFalse(fails[0]["retryable"])
        self.assertIn("python.exe", fails[0]["error"])
        self.assertEqual(fails[0]["metrics"]["tokens"], 0)
        self.assertIn("log", fails[0], "log.txt went with it")
        log = (work / "job_t-1" / "log.txt").read_text(encoding="utf-8")
        self.assertIn("ยังไม่ได้เรียก AI", log)
        self.assertIn(str(self.tmp / "work"), log, "the log names where the copy is")


if __name__ == "__main__":
    unittest.main()
