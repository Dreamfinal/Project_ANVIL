"""tests/__init__.py: a test run that is cut off (killed, no tearDown) takes the programs it started along (25 Nov
2026: three cut-off runs of 22 Nov left Server copies open for two and a half days)."""

import subprocess
import sys
import time
import unittest
from pathlib import Path

import psutil

SERVER_DIR = Path(__file__).resolve().parent.parent

# a stand-in for a test run: starts a long program (as a test starts run_api.py), says its pid, then waits to be cut
RUN = """
import subprocess, sys, time
{tie}
p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
print(p.pid, flush=True)
time.sleep(120)
"""


def _started(tie: str) -> tuple[subprocess.Popen, list[psutil.Process]]:
    run = subprocess.Popen([sys.executable, "-c", RUN.format(tie=tie)], cwd=str(SERVER_DIR), stdout=subprocess.PIPE,
                           text=True)
    pid = int(run.stdout.readline())
    started = psutil.Process(pid)
    deadline = time.time() + 10
    while not started.children() and time.time() < deadline:  # the venv's python.exe starts the real one
        time.sleep(0.1)
    return run, [started, *started.children(recursive=True)]


def _running(p: psutil.Process) -> bool:
    try:
        return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:  # went between the two questions
        return False


def _alive_after(procs: list[psutil.Process], seconds: float) -> list[psutil.Process]:
    left = procs
    deadline = time.time() + seconds
    while time.time() < deadline:
        left = [p for p in procs if _running(p)]
        if not left:
            return []
        time.sleep(0.2)
    return left


@unittest.skipUnless(sys.platform == "win32", "the job object is Windows'; elsewhere nothing is tied")
class DieWithRun(unittest.TestCase):
    def cut(self, tie: str) -> list[psutil.Process]:
        run, procs = _started(tie)
        self.addCleanup(lambda: [p.kill() for p in procs if _running(p)])
        self.addCleanup(run.stdout.close)
        run.kill()  # cut off: no tearDown, no cleanup code runs
        run.wait()
        return _alive_after(procs, 5)

    def test_cut_off_run_takes_what_it_started(self):
        self.assertEqual(self.cut("import tests"), [])

    def test_without_it_they_stay(self):
        """The test sees the leak: a run that does not import tests leaves its program running."""
        self.assertNotEqual(self.cut(""), [])

    def test_this_run_is_tied(self):
        import tests
        self.assertIsNotNone(tests.JOB)


if __name__ == "__main__":
    unittest.main()
