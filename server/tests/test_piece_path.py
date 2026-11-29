"""🧭 the way of what a box got, asked by the box's own script (phase 7 item 222). Run with the replica set on port
27027, like test_runtime."""

import json
import socket
import threading
import unittest
import uuid
from datetime import timedelta
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import uvicorn

from anvil import api, blobs, lineage, queue as q, store
from anvil.db import connect


class PiecePathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = "test_piece_path_" + uuid.uuid4().hex[:12]
        cls.central = connect(db_name=cls.name)
        cls.db = store.for_flow(cls.central, "ทดสอบรีพอท")
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        cls.port = sock.getsockname()[1]
        cls.api_server = uvicorn.Server(uvicorn.Config(api.app, lifespan="off", log_level="error"))
        cls.api_thread = threading.Thread(target=cls.api_server.run, kwargs={"sockets": [sock]}, daemon=True)
        cls.api_thread.start()
        # a story: put in at ▶ → เขียน → ตรวจ, and the piece ตรวจ made reaches the report box
        cls.raw = blobs.put(cls.central, "ต้นข่าว".encode("utf-8"))
        cls.draft = blobs.put(cls.central, "# ร่าง\n\nย่อหน้าเปิด".encode("utf-8"))
        cls.score = blobs.put(cls.central, "# [72.6] ผลประเมิน".encode("utf-8"))
        cls.elsewhere = blobs.put(cls.central, "ไฟล์ที่ไม่ได้อยู่บนทางนี้".encode("utf-8"))
        cls.run_id = "run_" + uuid.uuid4().hex[:8]
        d = cls.db
        d.runs.insert_one({"_id": cls.run_id, "created_at": q.now()})
        it = lambda name, b: {"name": name, "sha256": b["sha256"], "size": b["size"]}
        d.packets.insert_one({"_id": "pk_start", "run_id": cls.run_id, "trace": "tr_1", "origin": None, "items": [it("ryt9-1.md", cls.raw)]})
        d.jobs.insert_one({"_id": "job_write", "run_id": cls.run_id, "box": "write", "trace": "tr_1", "status": "DONE",
                           "inputs": {"in": ["pk_start"]}, "created_at": q.now()})
        d.packets.insert_one({"_id": "pk_draft", "run_id": cls.run_id, "trace": "tr_1", "items": [it("1.md", cls.draft)],
                              "origin": {"box": "write", "port": "out", "job": "job_write"}})
        d.jobs.insert_one({"_id": "job_judge", "run_id": cls.run_id, "box": "judge", "trace": "tr_1", "status": "DONE",
                           "inputs": {"in": ["pk_draft"]}, "created_at": q.now()})
        d.packets.insert_one({"_id": "pk_judged", "run_id": cls.run_id, "trace": "tr_1", "leg": "ฉบับนักเขียนคนแรก",
                              "items": [it("[72.6]1.md", cls.draft), it("_ผลประเมิน-1.md", cls.score)],
                              "origin": {"box": "judge", "port": "pass", "job": "job_judge"}})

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

    def job(self, asks=True, status="CLAIMED"):
        job = store.scoped_id("job", self.db)
        token = uuid.uuid4().hex
        self.db.jobs.insert_one({"_id": job, "run_id": self.run_id, "status": status, "box": "report", "trace": "tr_1",
                                 "requires": [lineage.TAG] if asks else [], "inputs": {"in": ["pk_judged", "pk_gone"]}, "created_at": q.now(),
                                 "lease": {"token_hash": q.sha(token), "expires_at": q.now() + timedelta(minutes=5)}})
        return job, token

    def get(self, job, tail=""):
        jid, token = job
        req = Request(f"http://127.0.0.1:{self.port}/api/worker/jobs/{jid}/path{tail}",
                      headers={"X-Anvil-Job-Token": token} if token else {})
        try:
            with urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except HTTPError as e:
            return e.code, e.read(2048)

    def test_the_way_of_every_piece_the_box_got(self):
        status, body = self.get(self.job())
        self.assertEqual(status, 200, body)
        got = json.loads(body)
        self.assertEqual(got["flow"], "ทดสอบรีพอท")
        first, gone = got["pieces"]
        self.assertEqual(first["leg"], "ฉบับนักเขียนคนแรก")
        self.assertEqual([(s["kind"], s.get("box")) for s in first["steps"]], [("start", None), ("box", "write"), ("box", "judge")])
        self.assertEqual(first["steps"][2]["got_items"][0]["name"], "1.md")  # what the judge got: the draft it scored
        self.assertEqual(gone, {"packet": "pk_gone", "port": "in", "missing": True})
        # where this story went in this run, and which way it left each station
        self.assertEqual([(s["box"], s["status"], s["out"]) for s in got["story"] if s["box"] != "report"],
                         [("write", "DONE", ["out"]), ("judge", "DONE", ["pass"])])

    def test_files_only_on_those_ways(self):
        job = self.job()
        status, body = self.get(job, f"/files/{self.score['sha256']}")
        self.assertEqual((status, body.decode("utf-8")), (200, "# [72.6] ผลประเมิน"))
        self.assertEqual(self.get(job, f"/files/{self.raw['sha256']}")[0], 200)  # the start, two stations back
        self.assertEqual(self.get(job, f"/files/{self.elsewhere['sha256']}")[0], 404)
        status, body = self.get(job, "/files/NOT-A-SHA")
        self.assertEqual(status, 422)
        self.assertIn("sha256", body.decode("utf-8"))

    def test_refused_without_the_running_job_that_asks_for_it(self):
        self.assertEqual(self.get((self.job()[0], ""))[0], 403)  # no token
        self.assertEqual(self.get((self.job()[0], "wrong"))[0], 403)
        self.assertEqual(self.get(self.job(asks=False))[0], 403)  # the box did not ask for piece-path
        self.assertEqual(self.get(self.job(status="DONE"))[0], 403)  # finished: its token is no good any more


if __name__ == "__main__":
    unittest.main()
