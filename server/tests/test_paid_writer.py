import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import MagicMock, patch

from anvil import paid_writer as writer


class PaidWriterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        with writer.ledger(self.directory) as db, db:
            db.execute("UPDATE policy SET version='v-test', usd=200, project='proj_test'")
        self.source = self.enterContext(patch.object(writer, "source", return_value=("run", "news", {})))
        self.key = self.enterContext(patch.object(writer, "store_get", return_value="fixture"))
        self.send = self.enterContext(patch.object(writer, "post"))
        self.response = {"model": writer.MODEL, "service_tier": "default", "status": "completed", "id": "receipt",
                         "usage": {"input_tokens": 100, "output_tokens": 40, "input_tokens_details":
                                   {"cached_tokens": 10, "cache_write_tokens": 50,
                                    "cache_write_tokens_details": {"ttl_12h_tokens": 5}}},
                         "output": [{"content": [{"type": "output_text", "text": '{"draft":1}'}]}]}
        self.send.return_value = self.response

    def submit(self, job="job"):
        return writer.write(self.directory, MagicMock(), job, {"_id": "worker"}, "lease")

    def test_concurrent_and_later_duplicate(self):
        sending, release = Event(), Event()

        def wait_for_duplicate(key, data, project):
            self.assertEqual(project, "proj_test")
            self.assertEqual(json.loads(data)["model"], writer.MODEL)
            sending.set()
            self.assertTrue(release.wait(10))
            return self.response

        self.send.side_effect = wait_for_duplicate
        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(self.submit)
            try:
                self.assertTrue(sending.wait(10))
                with self.assertRaises(writer.WriterError):
                    self.submit("second")
            finally:
                release.set()
            self.assertEqual(first.result(), {"draft": 1})
        self.assertEqual(self.submit("third"), {"draft": 1})
        self.send.assert_called_once()
        with writer.ledger(self.directory) as db:
            row = db.execute("SELECT * FROM calls").fetchone()
            self.assertEqual((row["amount"], row["receipt"]), (618500, "receipt"))

    def test_ambiguous_request_blocks_replay_and_reserves_budget(self):
        self.send.side_effect = TimeoutError()
        with self.assertRaises(writer.WriterError):
            self.submit()
        with writer.ledger(self.directory) as db, db:
            db.execute("UPDATE calls SET started='2000-01-01'")
            db.execute("UPDATE policy SET usd=2")
        with self.assertRaises(writer.WriterError):
            self.submit()
        self.source.return_value = ("another", "new article", {})
        with self.assertRaisesRegex(writer.WriterError, "วงเงิน"):
            self.submit()
        self.send.assert_called_once()

    def test_disabled_before_key_and_no_paid_request(self):
        with writer.ledger(self.directory) as db, db:
            db.execute("UPDATE policy SET version=''")
        with self.assertRaises(writer.WriterError):
            self.submit()
        self.key.assert_not_called()
        self.send.assert_not_called()

    def test_read_only_rejection_does_not_spend_or_retry(self):
        self.send.side_effect = writer.Rejected(502, "403")
        with self.assertRaises(writer.Rejected):
            self.submit()
        with self.assertRaisesRegex(writer.WriterError, "เคยเริ่มแล้ว"):
            self.submit()
        report = writer.usage_report(self.directory)
        self.assertEqual((report["cost_usd"], report["reserved_usd"]), (0, 0))
        self.assertEqual(report["recent"][0]["state"], "rejected")
        self.assertNotIn("answer", report["recent"][0])
        self.send.assert_called_once()

    def test_unfinished_answer_records_bill_without_replaying(self):
        self.response.update(status="incomplete", output=[])
        with self.assertRaisesRegex(writer.WriterError, "ไม่ครบ"):
            self.submit()
        with self.assertRaises(writer.WriterError):
            self.submit()
        report = writer.usage_report(self.directory)
        self.assertEqual((report["recent"][0]["state"], report["reserved_usd"]), ("incomplete", 0))
        self.assertEqual(report["cost_usd"], 0.0006185)
        self.send.assert_called_once()

    def test_actual_lease_and_provenance_checks(self):
        lookup = self.source
        with patch.object(writer, "source", ORIGINAL_SOURCE):
            factory = MagicMock()
            factory.jobs.find_one.return_value = None
            with self.assertRaises(writer.WriterError):
                writer.source(factory, "x", {"_id": "worker"}, "lease", "v-test")
            criteria = factory.jobs.find_one.call_args.args[0]
            self.assertEqual((criteria["lease.worker"], criteria["box"]), ("worker", "s5_2"))
            self.assertIn("lease.expires_at", criteria)
            factory.jobs.find_one.return_value = {"run_id": "r", "version_id": "v-other", "inputs": {"in": ["p"]}}
            factory.flow_versions.find_one.side_effect = [{"flow": {"name": "one"}}, {"flow": {"name": "other"}}]
            with self.assertRaisesRegex(writer.WriterError, "ผังรุ่นนี้"):
                writer.source(factory, "x", {"_id": "worker"}, "lease", "v-test")
            factory.jobs.find_one.return_value["version_id"] = "v-test"
            factory.runs.find_one.return_value = {"member": "team"}
            with self.assertRaises(writer.WriterError):
                writer.source(factory, "x", {"_id": "worker"}, "lease", "v-test")
            factory.packets.find_one.assert_not_called()
            factory.runs.find_one.return_value = {"_id": "r"}
            factory.packets.find_one.return_value = None
            with self.assertRaises(writer.WriterError):
                writer.source(factory, "x", {"_id": "worker"}, "lease", "v-test")
            self.assertEqual(factory.packets.find_one.call_args.args[0]["origin.box"], "prepare")
        lookup.assert_not_called()


ORIGINAL_SOURCE = writer.source
