"""Run with the replica set on port 27027, like test_runtime."""

import json
import os
import runpy
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import uvicorn

from anvil import api, disclosures, queue as q, store
from anvil.db import connect


class DisclosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = "test_disclosures_" + uuid.uuid4().hex[:12]
        cls.central = connect(db_name=cls.name)
        cls.db = store.for_flow(cls.central, "ทดสอบดัชนี")
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        cls.port = sock.getsockname()[1]
        cls.api_server = uvicorn.Server(uvicorn.Config(api.app, lifespan="off", log_level="error"))
        cls.api_thread = threading.Thread(target=cls.api_server.run, kwargs={"sockets": [sock]}, daemon=True)
        cls.api_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.api_server.should_exit = True
        cls.api_thread.join(timeout=5)
        cls.central.client.drop_database(cls.db.real.name)
        cls.central.client.drop_database(cls.name)
        cls.central.client.close()

    def setUp(self):
        replacement = patch.object(api, "get_db", return_value=self.central)
        replacement.start()
        self.addCleanup(replacement.stop)

    def job(self, box="scan"):
        job = store.scoped_id("job", self.db)
        token = uuid.uuid4().hex
        self.db.jobs.insert_one({"_id": job, "status": "CLAIMED", "version_id": "version", "box": box,
                                 "requires": [disclosures.TAG] if box == "scan" else [],
                                 "lease": {"token_hash": q.sha(token), "expires_at": q.now() + timedelta(minutes=5)}})
        return job, token

    def response(self, job, action, body):
        jid, token = job
        url = f"http://127.0.0.1:{self.port}/api/worker/jobs/{jid}/disclosures/{action}"
        request = Request(url, data=json.dumps(body).encode("utf-8"), headers={
            "X-Anvil-Job-Token": token, "Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=30) as response:
                return response.status, json.load(response)
        except HTTPError as exc:
            return exc.code, exc.read(2048).decode("utf-8", "replace")

    def post(self, job, action, body):
        status, payload = self.response(job, action, body)
        self.assertEqual(status, 200, payload)
        return payload

    def test_atomic_reservation_failure_partial_and_checked_empty(self):
        base = datetime(2026, 11, 1, 9, tzinfo=timezone.utc)
        key = q.sha(self.id())
        window = dict(key=key, start=base.isoformat(), after=base.isoformat(),
                      through=(base + timedelta(hours=2)).isoformat())
        jobs = [self.job(), self.job()]
        self.assertEqual(self.response(self.job("other"), "lookup", window)[0], 403)
        self.assertEqual(self.response((jobs[0][0], "wrong"), "lookup", window)[0], 403)
        self.assertEqual(self.response((jobs[0][0], ""), "lookup", window)[0], 403)  # no token: refused in Thai
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda j: self.post(j, "reserve", dict(window, resume=True)), jobs))
        self.assertCountEqual([r["status"] for r in results], ["busy", "reserved"])
        winner = next(i for i, r in enumerate(results) if r["status"] == "reserved")
        self.assertTrue(self.post(jobs[1 - winner], "lookup", window)["busy"])
        self.db.jobs.update_one({"_id": jobs[winner][0]}, {"$set": {"status": "FAILED"}})
        self.assertIsNone(self.post(jobs[1 - winner], "lookup", window)["entry"])
        second = jobs[1 - winner]
        self.assertEqual(self.post(second, "reserve", dict(window, resume=True))["status"], "reserved")
        partial = dict(window=window, complete=False, coverage=[], gaps=["อ่านไม่ครบ"], rows=[],
                       source_notes=["https://example.test/register"])
        self.assertEqual(self.post(second, "save", partial)["entry"]["gaps"], ["อ่านไม่ครบ"])
        self.assertIsNone(self.post(second, "lookup", window)["entry"])
        self.assertEqual(self.post(second, "reserve", dict(window, resume=True))["status"], "reserved")
        complete = dict(partial, complete=True, gaps=[], coverage=["ตรวจครบ"])
        self.assertEqual(self.post(second, "save", complete)["entry"]["rows"], [])
        self.assertEqual(self.post(second, "save", complete)["entry"], self.post(second, "lookup", window)["entry"])
        self.assertEqual(self.post(second, "reserve", dict(window, resume=True))["status"], "ready")
        further = dict(window, through=(base + timedelta(hours=4)).isoformat())
        expected = base + timedelta(hours=1, minutes=40)
        claimed = self.post(second, "reserve", dict(further, resume=True))
        self.assertEqual(datetime.fromisoformat(claimed["scan_from"]), expected)

    def test_twenty_thousand_announcements_only_selected_rows_sent(self):
        job = self.job()
        base = datetime(2026, 10, 1, tzinfo=timezone.utc)
        for day in range(10):
            start = base + timedelta(days=day)
            key = q.sha(f"{self.id()}:{day}")
            window = dict(key=key, start=start.isoformat(), after=start.isoformat(),
                          through=(start + timedelta(seconds=2000)).isoformat())
            rows = []
            for row in range(1, 2001):
                point = (start + timedelta(seconds=row)).isoformat()
                rows.append(dict(issuer="บริษัททดสอบ", title=f"ประกาศ {row}", locator=str(row),
                                 url=f"https://example.test/{row}", first=point, last=point))
            self.post(job, "reserve", dict(window, resume=True))
            self.post(job, "save", dict(window=window, complete=True, coverage=["ตรวจครบ"], gaps=[],
                                       source_notes=["https://example.test/register"], rows=rows))
        short = dict(window, after=(start + timedelta(seconds=188)).isoformat(),
                     through=(start + timedelta(seconds=200)).isoformat())
        entry = self.post(job, "lookup", short)["entry"]
        self.assertEqual([r["locator"] for r in entry["rows"]], [str(i) for i in range(189, 201)])
        self.assertGreaterEqual(self.db.disclosure_rows.count_documents({}), 20000)
        stats = self.db.real.command("collStats", "disclosure_rows")
        print(f"\nStorage for 20,000 synthetic rows: {stats['size']:,} bytes BSON, "
              f"{stats['storageSize']:,} bytes on disk plus {stats['totalIndexSize']:,} bytes of indexes.")

    @unittest.skipUnless(os.environ.get("ANVIL_TEST_DISCLOSURE_DESKS"), "needs prepared copies of both factories")
    def test_both_prepared_desks_use_the_cache(self):
        stage = Path(os.environ["ANVIL_TEST_DISCLOSURE_DESKS"])
        for factory in stage.iterdir():
            with self.subTest(factory=factory.name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                scripts = {mode: next((factory / mode).glob("**/index_desk.py")) for mode in ("ก่อนแก้", "หลังแก้")}
                old = runpy.run_path(str(scripts["ก่อนแก้"]))
                job, token = self.job()
                env = {**os.environ, "ANVIL_DISCLOSURE_TOKEN": token,
                       "ANVIL_DISCLOSURE_URL": f"http://127.0.0.1:{self.port}/api/worker/jobs/{job}/disclosures"}
                inputs = root / "in"
                inputs.mkdir()
                outputs = {port: str(root / str(i)) for i, port in enumerate(
                    ("ส่งดัชนี", "กวาดช่วงใหม่", "รอดัชนี", "พักพร้อมเหตุผล"))}
                for out in outputs.values():
                    Path(out).mkdir()

                def write(path, obj):
                    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

                def run(*args):
                    result = subprocess.run([sys.executable, str(scripts["หลังแก้"]), *args],
                                            cwd=root, env=env, encoding="utf-8", capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)

                write(root / "ports.json", {"inputs": {"in": str(inputs)}, "outputs": outputs})
                start = "2026-11-01T09:00:00+07:00"
                end = "2026-11-01T09:45:00+07:00"
                packet = {"run": {"id": "fixture", "as_of": end, "market": factory.name},
                          "history": [{"step": "1.1", "status": "PASS", "run_id": "fixture",
                                       "rows": [{"after_exclusive": start, "as_of": end}]}]}
                packet_file = inputs / "packet.json"
                request = Path(outputs["กวาดช่วงใหม่"]) / "request.json"
                output = Path(outputs["ส่งดัชนี"]) / "indexed.json"
                write(packet_file, packet)
                run()
                queued = json.loads(request.read_bytes())
                other = self.job()
                for spec in queued["needs"]:
                    window = dict(key=spec["key"], start=spec["start"], after=spec["need_from"],
                                  through=spec["through"], resume=True)
                    self.assertEqual(self.post(other, "reserve", window)["status"], "reserved")
                request.unlink()
                run()
                self.assertTrue((Path(outputs["รอดัชนี"]) / "waiting.json").exists())
                self.assertFalse(request.exists(), "a held reservation must not queue another scan")
                self.db.jobs.update_one({"_id": other[0]}, {"$set": {"status": "FAILED"}})
                run()
                packet_file.unlink()
                request.replace(inputs / "request.json")
                run("request")
                scan = json.loads((root / "scan-request.json").read_bytes())["scan"]
                fixture = {}
                reference = []
                for spec in scan:
                    name = spec.get("scan_id", spec["day"])
                    row = {"issuer": "ผู้ออก", "title": name, "locator": name, "url": "https://example.test/notice",
                           "from": "2026-11-01T09:15:00+07:00", "to": "2026-11-01T09:15:00+07:00"}
                    entry = {"coverage": ["ทะเบียน"], "gaps": [], "source_notes": ["https://example.test"],
                             "rows": [row]}
                    if "source" in spec:
                        fixture[name] = dict(entry, complete=True)
                        entry["coverage"] = [old["SOURCES"][spec["source"]] + " · ทะเบียน"]
                        # Keep the unprefixed text in the simulated website response.
                        fixture[name]["coverage"] = ["ทะเบียน"]
                    else:
                        fixture[name] = entry
                    reference.append(entry)
                write(root / "index.json", fixture)
                run("save")
                expected = old["bundle"](packet, reference)
                self.assertEqual(json.loads(output.read_bytes()), expected)
                output.unlink()
                (inputs / "request.json").unlink()
                write(packet_file, packet)
                run()
                self.assertEqual(json.loads(output.read_bytes()), expected)
                self.assertFalse(request.exists(), "a warm cache must not queue a web scan")
