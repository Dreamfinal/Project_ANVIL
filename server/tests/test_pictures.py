"""🖼 Pictures that served their purpose go by themselves (phase 8 item 283, pictures.py): set at a box or a 📥 store,
off unless set, never a picture something still to happen needs, never a file that is not a picture. Needs MongoDB
on 27027.

Run from server/:  .venv\\Scripts\\python.exe -m unittest tests.test_pictures
"""

from __future__ import annotations

import os
import sys
import unittest
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from anvil import blobs, pictures, store  # noqa: E402

MONGO_URI = "mongodb://127.0.0.1:27027/?directConnection=true"
PNG = b"\x89PNG\r\n\x1a\n"
OLD = datetime.now(timezone.utc) - timedelta(days=3)


class PictureTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.cli = MongoClient(MONGO_URI, tz_aware=True, serverSelectionTimeoutMS=3000)
        self.db = self.cli[f"anvil_test_pictures_{uuid.uuid4().hex[:8]}"]
        self.addCleanup(self.cli.close)
        self.addCleanup(self.cli.drop_database, self.db.name)
        self.addCleanup(store.drop_all, self.db)
        self.n = 0

    def factory(self, name, boxes=None, stores=None):
        f = store.for_flow(self.db, name)
        gates = {g: {"type": "store", "config": {"picture_hours": h}} for g, h in (stores or {}).items()}
        f.flow_versions.insert_one({"_id": f"v_{f.key}_{uuid.uuid4().hex[:8]}", "name": name, "created_at": datetime.now(timezone.utc),
                                    "compiled": {"boxes": {b: {"label": b, **({"picture_hours": h} if h else {})}
                                                           for b, h in (boxes or {}).items()},
                                                 "gates": gates, "routes": {}}})
        return f

    def file(self, data=None, old=True, name="รูป.png"):
        data = data or PNG + uuid.uuid4().bytes * 10
        r = blobs.put(self.db, data)
        if old:
            self.db["blobs.files"].update_one({"filename": r["sha256"]}, {"$set": {"uploadDate": OLD, "metadata.used_at": OLD}})
        return {"name": name, "sha256": r["sha256"], "size": r["size"]}

    def piece(self, f, items, **fields):
        self.n += 1
        doc = {"_id": f"pk_{uuid.uuid4().hex[:20]}", "run_id": f"run_{f.key}_r{self.n}", "trace": f"tr_{self.n}", "items": items,
               "created_at": OLD, "route": "A:out>B:in", "taken": ["B"], **fields}
        f.packets.insert_one(doc)
        return doc

    def there(self, item):  # only looks: blobs.have would mark the file used now
        return self.db["blobs.files"].count_documents({"filename": item["sha256"]}) == 1

    def test_p1_a_used_picture_older_than_the_setting_goes_and_says_why(self):
        f = self.factory("รูป", boxes={"A": 24})
        pic = self.file()
        self.piece(f, [pic], origin={"box": "A"})
        r = pictures.sweep(self.db)
        self.assertEqual((r["deleted"], self.there(pic)), (1, False), r)
        self.assertIn("24 ชม.", pictures.gone_text(self.db, pic["sha256"]))

    def test_p2_off_unless_set_and_new_or_other_files_stay(self):
        off = self.factory("ไม่ตั้ง", boxes={"A": None})
        f = self.factory("ตั้ง", boxes={"A": 24})
        kept = self.file()
        self.piece(off, [kept], origin={"box": "A"})
        new, md = self.file(old=False), self.file(data=b"# news text", name="ข่าว.md")
        fake = self.file(data=b"not a picture at all", name="ปลอม.png")
        self.piece(f, [new, md, fake], origin={"box": "A"})
        self.assertEqual(pictures.sweep(self.db)["deleted"], 0)
        self.assertTrue(all(self.there(x) for x in (kept, new, md, fake)))

    def test_p3_still_needed_anywhere_stays(self):
        f = self.factory("รูป", boxes={"A": 24})
        other = self.factory("ภาษาอื่น")
        waiting, same_story, claimed, inbox = (self.file() for _ in range(4))
        self.piece(f, [waiting, same_story, claimed, inbox], origin={"box": "A"})
        self.piece(other, [waiting], sink=True, sink_port="Z:out", route=None, taken=[])  # waits in another factory
        p = self.piece(f, [same_story], origin={"box": "B"})  # used up, but the same story still waits:
        self.piece(f, [self.file()], sink=True, sink_port="Y:out", route=None, taken=[], trace=p["trace"])
        run = self.piece(f, [claimed], origin={"box": "B"})["run_id"]
        f.jobs.insert_one({"_id": f"job_{f.key}_1", "run_id": run, "status": "CLAIMED"})
        store.central(self.db).factory_inbox.insert_one({"_id": "ib_1", "flow": "x", "status": "waiting", "items": [inbox]})
        r = pictures.sweep(self.db)
        self.assertEqual(r["deleted"], 0, r)
        self.assertTrue(all(self.there(x) for x in (waiting, same_story, claimed, inbox)))

    def test_p4_a_store_with_the_setting_lets_go_of_what_sits_in_it(self):
        f = self.factory("เว็บ", stores={"done": 24})
        posted, elsewhere = self.file(), self.file()
        self.piece(f, [posted], sink=True, sink_port="done:out", route=None, taken=[])
        self.piece(f, [elsewhere], sink=True, sink_port="fail:out", route=None, taken=[])  # a store without it
        r = pictures.sweep(self.db, dry=True)
        self.assertEqual((r["deleted"], self.there(posted)), (1, True), "dry: only counted")
        pictures.sweep(self.db)
        self.assertEqual((self.there(posted), self.there(elsewhere)), (False, True))


if __name__ == "__main__":
    unittest.main()
