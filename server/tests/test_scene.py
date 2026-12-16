"""🏭 The 3D industrial estate (phase 8 item 273): what the walk-in view of a factory is drawn from (scene.py;
GET /api/flows/{name}/scene, …/scene/live and the team's twins). Two runs of one factory go at once, driven from here
as a machine would. No AI, no Worker.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_scene
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
import urllib.parse
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

from fan import drop_all  # noqa: E402
from test_runtime import MONGO_URI, mongo_ok  # noqa: E402
from test_tool import FAR, Srv  # noqa: E402

SECRET = "ข้อความที่ต้องไม่หลุดไปกับภาพ"


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient

        from anvil import queue as q
        cls.tmp = Path(tempfile.mkdtemp(prefix="anvil-scene-"))
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.db = MongoClient(MONGO_URI, tz_aware=True)[cls.dbname]
        cls.s = Srv(cls.tmp, cls.dbname).start()
        cls.name = f"นิคม-{uuid.uuid4().hex[:4]}"
        cls.at = f"/api/flows/{urllib.parse.quote(cls.name, safe='')}"
        ai = {"type": "agent", "provider": "codex", "agents_md": f"# หน้าที่\n{SECRET}\n"}

        def box(nid, label, parent):
            return {"id": nid, "kind": "box", "parent": parent, "label": label, "x": 10, "y": 20,
                    "inputs": [{"id": "in", "name": "เข้า", "required": True}],
                    "outputs": [{"id": "out", "name": "ส่งต่อ"}], "executor": ai}
        flow = {"schema": "anvil-flow/1", "name": cls.name, "nodes": [
            {"id": "g1", "kind": "group", "parent": None, "label": "หาข่าว", "x": 0, "y": 0, "w": 300, "h": 200,
             "inputs": [], "outputs": [{"id": "gout", "name": "ออก"}]},
            box("a", "1.1", "g1"),
            {"id": "v", "kind": "gate", "parent": None, "label": "วาล์ว", "x": 400, "y": 20, "gate": {"type": "valve", "open": True},
             "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}]},
            box("c", "2.1", None),
            {"id": "s", "kind": "sticker", "parent": None, "label": "โน้ต", "x": 0, "y": 0, "inputs": [], "outputs": [],
             "sticker": {"mark": "note", "text": SECRET}}],
            "edges": [{"id": "e1", "from": {"node": "a", "port": "out"}, "to": {"node": "g1", "port": "gout"}},
                      {"id": "e2", "from": {"node": "g1", "port": "gout"}, "to": {"node": "v", "port": "in"}},
                      {"id": "e3", "from": {"node": "v", "port": "out"}, "to": {"node": "c", "port": "in"}}]}
        s, r = cls.s.req("PUT", cls.at, flow)
        assert s == 200, r
        s, v = cls.s.req("POST", f"{cls.at}/publish", flow)
        assert s == 200, v
        for _ in range(2):
            s, r = cls.s.req("POST", "/api/runs", {"version_id": v["version_id"], "max_attempts": 1,
                                                   "inputs": [{"box": "a", "port": "in", "items": [], "data": {"k": k}} for k in (1, 2)]})
            assert s == 200, r
            cls.rid = r["run_id"]
        w = q.register_worker(cls.db, "เครื่องทดสอบ", ["codex"], 4)
        cls.w = cls.db.workers.find_one({"_id": w["worker_id"]})

    @classmethod
    def tearDownClass(cls):
        cls.s.stop()
        drop_all(cls.db.client, cls.dbname)
        cls.db.client.close()
        shutil.rmtree(cls.tmp, True)

    def test_s1_the_plan_has_places_and_no_work(self):
        s, r = self.s.req("GET", f"{self.at}/scene")
        self.assertEqual(s, 200, r)
        self.assertEqual([n["id"] for n in r["nodes"]], ["g1", "a", "v", "c"], "the stickers stay on the board")
        self.assertEqual([e["id"] for e in r["edges"]], ["e1", "e2", "e3"])
        a = r["nodes"][1]
        self.assertEqual((a["label"], a["parent"], a["x"], a["y"], a["work"]["type"]), ("1.1", "g1", 10, 20, "agent"))
        self.assertEqual(r["nodes"][2]["gate"], {"type": "valve", "open": True})
        self.assertNotIn(SECRET, json.dumps(r, ensure_ascii=False))

    def test_s2_work_in_hand_over_every_run(self):
        from anvil import queue as q
        live = lambda: self.s.req("GET", f"{self.at}/scene/live")[1]  # noqa: E731
        self.assertEqual(live()["boxes"], {"a": {"ready": 4, "doing": 0}}, "both runs' pieces")
        got = [q.claim(self.db, self.w) for _ in range(3)]
        self.assertEqual(len({g["run_id"] for g in got}), 2, "jobs of both runs are in hand")
        r = live()
        self.assertEqual(r["boxes"], {"a": {"ready": 1, "doing": 3}})
        self.assertEqual([x["w"] for x in r["claimed"]["a"]], [self.w["_id"]] * 3)
        self.assertEqual(r["workers"], {self.w["_id"]: "เครื่องทดสอบ"})
        q.complete(self.db, self.w, got[0]["job_id"], got[0]["token"], uuid.uuid4().hex, {"out": [{"items": [], "data": {}}]})
        r = live()
        self.assertEqual(r["boxes"], {"a": {"ready": 1, "doing": 2}, "c": {"ready": 1, "doing": 0}})
        self.assertEqual([(x["box"], x["ports"]) for x in r["recent"]], [("a", ["out"])], "the pipe its piece went along")

    def test_s3_the_team_sees_an_open_factory_only(self):
        from anvil.teamshare import set_shared
        s, m = self.s.req("POST", "/api/members/request", {"name": f"ทีม-{uuid.uuid4().hex[:4]}"}, FAR)
        self.assertEqual(s, 200, m)
        self.assertEqual(self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})[0], 200)
        viewer = {**FAR, "X-Member-Key": m["key"]}
        team = self.at.replace("/api/", "/api/team/", 1)
        for what in ("scene", "scene/live"):
            self.assertEqual(self.s.req("GET", f"{team}/{what}", None, viewer)[0], 404, "not opened to the team")
            self.assertEqual(self.s.req("GET", f"{self.at}/{what}", None, FAR)[0], 403, "the owner's route is the owner's")
        set_shared(self.db, self.name, True)
        self.addCleanup(set_shared, self.db, self.name, False)
        for what in ("scene", "scene/live"):
            s, r = self.s.req("GET", f"{team}/{what}", None, viewer)
            self.assertEqual(s, 200, r)
            self.assertEqual(sorted(r), sorted(self.s.req("GET", f"{self.at}/{what}")[1]))
        self.assertEqual(self.s.req("GET", f"{team}/scene", None, {**FAR, "X-Member-Key": "mk_wrong"})[0], 401)

    def test_s4_a_factory_that_never_ran_and_one_that_is_not_there(self):
        self.assertEqual(self.s.req("GET", "/api/flows/nope/scene")[0], 404)
        s, r = self.s.req("GET", "/api/flows/nope/scene/live")
        self.assertEqual((s, r), (200, {"boxes": {}, "claimed": {}, "recent": [], "workers": {}}))


if __name__ == "__main__":
    unittest.main()
