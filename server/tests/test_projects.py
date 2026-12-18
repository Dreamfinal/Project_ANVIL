"""A project = one folder (phase 4): writing a flow into its folder, reading it back (also on another machine,
and after another program changed a file), and the Server endpoints around it.

Run from server/:  .venv\\Scripts\\python.exe -m unittest tests.test_projects
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER_DIR = HERE.parent
sys.path.insert(0, str(SERVER_DIR))
sys.path.insert(0, str(HERE))

from anvil import projects as pj  # noqa: E402
from anvil.worker import Client  # noqa: E402
from fan import drop_all  # noqa: E402
from test_runtime import JOIN, MONGO_URI, free_port, mongo_ok  # noqa: E402


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


IDLE = {"ops": [], "selected": [], "want": []}
"""A live sync's own part when it changes, selects and holds nothing (bodies.py TeamLiveSync: each is said)."""


def put(db, data: bytes) -> dict:
    from anvil import blobs
    return blobs.put(db, data)


def agent_box(nid: str, label: str, executor: dict) -> dict:
    return {"id": nid, "kind": "box", "parent": None, "label": label, "x": 10, "y": 20,
            "inputs": [{"id": "in", "name": "เข้า", "required": True}], "outputs": [{"id": "out", "name": "ออก"}],
            "executor": executor}


class KitFilesTests(unittest.TestCase):
    """The member's kit is found from the files themselves (18 Nov 2026: a kit went out with compile.py asking for
    memory_rules.py, which the Server's list from when it started did not have)."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="anvil-kit-"))
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        (self.base / "__init__.py").write_text("", encoding="utf-8")
        (self.base / "keys.json").write_text("{}", encoding="utf-8")

    def write(self, name: str, text: str) -> None:
        (self.base / name).write_text(text, encoding="utf-8")

    def test_follows_every_import_and_nothing_else(self):
        from anvil.installer import _follow
        self.write("worker.py", "from .a import x\nfrom . import b\n\ndef later():\n    from .c import y\n")
        self.write("a.py", "from .d import z\nimport json\n")
        for n in ("b.py", "c.py", "d.py", "server_only.py"):
            self.write(n, "")
        self.assertEqual(_follow(self.base, "worker.py", ["keys.json"]),
                         ["__init__.py", "a.py", "b.py", "c.py", "d.py", "worker.py", "keys.json"],
                         "what is imported, inside a function too, and what that imports; not the rest of the folder")

    def test_a_missing_module_stops_the_kit(self):
        from anvil.installer import KitIncomplete, _follow
        self.write("worker.py", "from .compile import x\n")
        self.write("compile.py", "from .memory_rules import config_problem\n")
        with self.assertRaises(KitIncomplete) as e:
            _follow(self.base, "worker.py", ["keys.json", "gone.json"])
        self.assertIn("memory_rules.py (ที่ compile.py เรียกใช้)", str(e.exception))
        self.assertIn("gone.json", str(e.exception), "a data file that is not there counts too")

    def test_the_real_kit_has_what_the_worker_imports(self):
        from anvil.installer import FINDER_DATA, FINDER_START, HERE, _follow, kit_files
        files = kit_files()
        for f in ("worker.py", "compile.py", "memory_rules.py", "docstore.py", "discovery_keys.json"):
            self.assertIn(f, files)
        self.assertNotIn("api.py", files, "the Server's own files stay home")
        self.assertEqual(_follow(HERE, FINDER_START, FINDER_DATA),
                         ["__init__.py", "discovery.py", "ed25519.py", "discovery_keys.json"])


class RegistryWriteTests(unittest.TestCase):
    """data/projects.json on Windows (16-17 Nov 2026: opening a project failed with "Access is denied")."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-reg-"))
        self.reg = pj.Registry(self.tmp / "projects.json")
        self.reg.put("a", self.tmp / "a", "id-a")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_reads_and_opens_at_the_same_time(self):
        import threading
        errors: list[BaseException] = []

        def work(i: int) -> None:
            try:
                for _ in range(40):
                    if i % 2:
                        self.reg.touch("a")
                    else:
                        self.assertIsNotNone(self.reg.get("a"))
            except BaseException as e:  # noqa: BLE001
                errors.append(e)
        ts = [threading.Thread(target=work, args=(i,)) for i in range(8)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(self.reg.get("a")["id"], "id-a")

    def test_held_open_by_another_program_for_a_moment(self):
        import threading
        f = open(self.tmp / "projects.json", "rb")  # as a scan or backup would: Windows will not replace it meanwhile
        threading.Timer(0.3, f.close).start()
        self.reg.put("b", self.tmp / "b", "id-b")  # waits for the file, then writes
        self.assertIsNotNone(self.reg.get("b"))

    def test_opening_is_not_stopped_by_a_list_that_cannot_be_written(self):
        old = pj._REPLACE_TRIES
        pj._REPLACE_TRIES = 2
        f = open(self.tmp / "projects.json", "rb")
        try:
            if os.name == "nt":
                with self.assertRaises(PermissionError):
                    self.reg.put("c", self.tmp / "c", "id-c")
            self.reg.touch("a")  # no error: only the "opened at" note is lost
        finally:
            f.close()
            pj._REPLACE_TRIES = old
        self.assertEqual([p.name for p in self.tmp.glob(".tmp-*")], [], "no half-written files left behind")


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class FolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient
        cls.client = MongoClient(MONGO_URI, tz_aware=True)
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.db = cls.client[cls.dbname]

    @classmethod
    def tearDownClass(cls):
        drop_all(cls.client, cls.dbname)
        cls.client.close()

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-proj-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def factory(self) -> dict:
        db = self.db
        controls = json.dumps({"controls": [{"id": "c1", "name": "ปุ่ม"}]}, ensure_ascii=False).encode("utf-8")
        values = b'{"values": {"c1": true}}'
        ex1 = {"type": "agent", "provider": "codex", "agents_md": "# คัดประเด็น\n\nทำงาน\n", "effort": "medium",
               "panel": {"controls": put(db, controls), "values": put(db, values), "count": 1, "preset": None},
               "examples": [{"name": "ข่าว.pdf", **put(db, b"%PDF-fake"), "text": {**put(db, "ข้อความ".encode()), "pages": 1, "words": 1}},
                            {"name": "ตัวอย่าง.md", **put(db, b"# ok\n")}],
               "agent": {"id": "ag_abcdef12", "name": "คัดประเด็น"}}
        ex2 = {"type": "agent-python", "provider": "codex", "agents_md": "# สอง\n", "scripts": [{"name": "main.py", **put(db, b"print(1)\n")}]}
        return {"schema": "anvil-flow/1", "name": "โรงงาน", "nodes": [
            agent_box("b1", "1 คัดประเด็น", ex1), agent_box("b2", "2 วางแผน", ex2),
            {"id": "g1", "kind": "gate", "parent": None, "label": "เวลา", "x": 0, "y": 0, "gate": {"type": "clock"},
             "inputs": [], "outputs": [{"id": "o", "name": "o"}]},
            agent_box("b3", "ส่งต่อ", {"type": "passthrough"})],
            "edges": [{"id": "e1", "from": {"node": "b1", "port": "out"}, "to": {"node": "b2", "port": "in"}}]}

    def test_names(self):
        self.assertEqual(pj.box_folder_name("1 คัดประเด็น", "b1"), "01-คัดประเด็น")
        self.assertEqual(pj.box_folder_name("12. ตรวจ", "b1"), "12-ตรวจ")
        self.assertEqual(pj.box_folder_name("QC ข่าว", "b1"), "QC ข่าว")
        self.assertEqual(pj.box_folder_name('a/b:c?', "b1"), "a_b_c_")
        self.assertEqual(pj.box_folder_name("  ", "b9"), "b9")

    def test_write_then_read_gives_the_same_flow(self):
        f = self.factory()
        folder = self.tmp / "โรงงาน"
        r = pj.write_project(self.db, folder, f)
        box1 = folder / "กล่อง" / "01-คัดประเด็น"
        self.assertEqual((box1 / "AGENTS.md").read_text("utf-8"), "# คัดประเด็น\n\nทำงาน\n")
        self.assertTrue((box1 / "แผงควบคุม.json").is_file())
        self.assertEqual((box1 / "ค่าที่ตั้ง.json").read_bytes(), b'{"values": {"c1": true}}')
        self.assertEqual((box1 / "ตัวอย่าง" / "ข่าว.pdf").read_bytes(), b"%PDF-fake")
        self.assertEqual((box1 / "ตัวอย่าง" / "ข่าว.pdf.txt").read_text("utf-8"), "ข้อความ")
        self.assertEqual((folder / "กล่อง" / "02-วางแผน" / "เครื่องมือ" / "main.py").read_bytes(), b"print(1)\n")
        self.assertFalse((folder / "กล่อง" / "ส่งต่อ").exists(), "a box with no files gets no folder")
        self.assertTrue((folder / "อ่านก่อน.txt").is_file())
        doc = json.loads((folder / "ผัง.anvil.json").read_text("utf-8"))
        self.assertNotIn("คัดประเด็น\n\nทำงาน", json.dumps(doc, ensure_ascii=False), "text lives in AGENTS.md, not inlined")
        self.assertEqual(doc["anvil_project"]["id"], r["id"])
        back = pj.read_project(self.db, folder)
        self.assertEqual(back["flow"]["nodes"], f["nodes"])
        self.assertEqual(back["flow"]["edges"], f["edges"])
        self.assertEqual(back["changed"], [])
        self.assertEqual(back["warnings"], [])
        # writing the same again changes no file
        before = {p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file() and p.name != "ผัง.anvil.json"}
        time.sleep(0.02)
        r2 = pj.write_project(self.db, folder, back["flow"])
        self.assertEqual(r2["written"], [])
        self.assertEqual(r2["id"], r["id"])
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file() and p.name != "ผัง.anvil.json"})

    def test_other_program_edits_and_a_copy_on_another_machine(self):
        f = self.factory()
        folder = self.tmp / "a" / "โรงงาน"
        pj.write_project(self.db, folder, f)
        st = pj.stamp(folder)["stamp"]
        box1 = folder / "กล่อง" / "01-คัดประเด็น"
        (box1 / "AGENTS.md").write_bytes("# แก้ด้วย Notepad\r\nบรรทัด\r\n".encode("utf-8-sig"))
        (box1 / "ค่าที่ตั้ง.json").write_bytes(b'{"values": {"c1": false}}')
        self.assertNotEqual(pj.stamp(folder)["stamp"], st)
        r = pj.read_project(self.db, folder)
        ex = r["flow"]["nodes"][0]["executor"]
        self.assertEqual(ex["agents_md"], "# แก้ด้วย Notepad\nบรรทัด\n", "BOM and CRLF from Notepad are taken off")
        self.assertEqual(ex["panel"]["values"]["sha256"], sha(b'{"values": {"c1": false}}'))
        self.assertEqual(r["changed"], ["กล่อง/01-คัดประเด็น/ค่าที่ตั้ง.json"])
        self.assertEqual(pj.blob_bytes(self.db, sha(b'{"values": {"c1": false}}')), b'{"values": {"c1": false}}')
        # copied to "another machine": a database that has none of the files
        copy = self.tmp / "b" / "โรงงาน"
        shutil.copytree(folder, copy)
        other = self.client[self.dbname + "_b"]
        self.addCleanup(drop_all, self.client, self.dbname + "_b")
        r2 = pj.read_project(other, copy)
        self.assertEqual(r2["warnings"], [])
        for n in r2["flow"]["nodes"]:
            for _rel, ref in pj._refs(n.get("executor") or {}):
                self.assertIsNotNone(pj.blob_bytes(other, ref["sha256"]), "every file is stored on the new machine")
        info = pj.inspect(other, copy)
        self.assertEqual((info["boxes"], info["edges"], info["clocks"], info["missing"]), (3, 1, 1, []))
        self.assertEqual(info["panels"], [{"box": "1 คัดประเด็น", "count": 1}])

    def test_rename_remove_and_missing_files(self):
        f = self.factory()
        folder = self.tmp / "โรงงาน"
        pj.write_project(self.db, folder, f)
        (folder / "กล่อง" / "01-คัดประเด็น" / "โน้ตของฉัน.txt").write_text("ของผู้ใช้", "utf-8")
        f["nodes"][0]["label"] = "1 คัดข่าว"
        f["nodes"][0]["executor"]["examples"] = f["nodes"][0]["executor"]["examples"][1:]  # PDF removed
        f["nodes"] = [n for n in f["nodes"] if n["id"] != "b2"]  # box 2 removed
        r = pj.write_project(self.db, folder, f)
        new = folder / "กล่อง" / "01-คัดข่าว"
        self.assertFalse((folder / "กล่อง" / "01-คัดประเด็น").exists(), "renamed with the box")
        self.assertEqual((new / "โน้ตของฉัน.txt").read_text("utf-8"), "ของผู้ใช้", "the user's own file moves along")
        self.assertFalse((new / "ตัวอย่าง" / "ข่าว.pdf").exists())
        self.assertFalse((new / "ตัวอย่าง" / "ข่าว.pdf.txt").exists())
        self.assertTrue((new / "ตัวอย่าง" / "ตัวอย่าง.md").exists())
        self.assertFalse((folder / "กล่อง" / "02-วางแผน").exists(), "nothing else in it: removed")
        self.assertIn("กล่อง/02-วางแผน/AGENTS.md", r["removed"])
        # a file deleted by hand, on a machine that does not have it either
        (new / "ตัวอย่าง" / "ตัวอย่าง.md").unlink()
        other = self.client[self.dbname + "_c"]
        self.addCleanup(drop_all, self.client, self.dbname + "_c")
        back = pj.read_project(other, folder)
        self.assertEqual(back["flow"]["nodes"][0]["executor"]["examples"], [])
        self.assertTrue(any("ตัวอย่าง.md" in w for w in back["warnings"]))

    def test_bad_paths_in_the_flow_file_are_refused(self):
        folder = self.tmp / "x"
        pj.write_project(self.db, folder, self.factory())
        doc = json.loads((folder / "ผัง.anvil.json").read_text("utf-8"))
        doc["nodes"][0]["folder"] = "../../นอกโฟลเดอร์"
        (folder / "ผัง.anvil.json").write_text(json.dumps(doc, ensure_ascii=False), "utf-8")
        with self.assertRaises(pj.ProjectError):
            pj.read_project(self.db, folder)

    def test_presets_and_schedule(self):
        folder = self.tmp / "p"
        folder.mkdir()
        a = pj.add_preset(folder, "ข่าวด่วน", {"perSet": 1})
        b = pj.add_preset(folder, "ข่าวด่วน", {"perSet": 2})
        self.assertEqual(sorted(p.name for p in (folder / "ชุดค่ารัน").iterdir()), ["ข่าวด่วน (2).json", "ข่าวด่วน.json"])
        self.assertEqual([x["id"] for x in pj.list_presets(folder)], [a["id"], b["id"]])
        # ⚙ ปรับแต่ง (owner 12 Nov 2026): saved over, same id, file and place in the list
        self.assertEqual(pj.update_preset(folder, a["id"], "ข่าวด่วนมาก", {"perSet": 5})["name"], "ข่าวด่วนมาก")
        self.assertEqual([(x["id"], x["name"], x["settings"]) for x in pj.list_presets(folder)][0], (a["id"], "ข่าวด่วนมาก", {"perSet": 5}))
        self.assertEqual(len(list((folder / "ชุดค่ารัน").iterdir())), 2)
        self.assertIsNone(pj.update_preset(folder, "rp_none", "x", {}))
        self.assertTrue(pj.delete_preset(folder, a["id"]))
        self.assertEqual([x["settings"] for x in pj.list_presets(folder)], [{"perSet": 2}])
        self.assertEqual(pj.read_schedule(folder), {})
        pj.write_schedule(folder, True)
        self.assertTrue(pj.read_schedule(folder)["active"])

    def test_the_pipes_as_laid(self):
        """เส้นท่อ.json (phase 7 item 165): kept beside the flow, read back as written, never "changed outside"."""
        folder = self.tmp / "โรงงาน"
        pj.write_project(self.db, folder, self.factory())
        before = pj.stamp(folder)["stamp"]
        self.assertIsNone(pj.read_routes(folder), "none kept yet")
        laid = {"laying": 2, "nodes": [{"id": "b1", "s": "0||out|in", "n": [0, 0, 200, 80]}],
                "pipes": [{"id": "e1", "s": "b1.out>b2.in:0::", "pts": [1, 2, 3, 2], "hops": []}]}
        self.assertGreater(pj.write_routes(folder, laid), 0)
        self.assertEqual(pj.read_routes(folder), laid)
        self.assertEqual(pj.stamp(folder)["stamp"], before, "not part of the flow: no \"changed outside\"")
        (folder / "เส้นท่อ.json").write_text("{ไม่ใช่ json", "utf-8")
        self.assertIsNone(pj.read_routes(folder), "a broken file is laid again, not an error")
        big = {**laid, "pipes": [{"id": f"e{i}", "s": "x" * 4000, "pts": None, "hops": []} for i in range(1100)]}
        with self.assertRaises(pj.ProjectError) as e:
            pj.write_routes(folder, big)
        self.assertEqual(e.exception.code, "TOO_BIG")
        # the pipes of another flow (phase 8 item 284: each folder kept those of the factory opened before it)
        other = {**laid, "nodes": [{"id": "x1", "s": "0||out|in", "n": [0, 0, 200, 80]}]}
        (folder / "เส้นท่อ.json").unlink()
        with self.assertRaises(pj.ProjectError) as e:
            pj.write_routes(folder, other)
        self.assertEqual((e.exception.code, pj.read_routes(folder)), ("OTHER_FLOW", None), "refused, nothing written")
        partly = {**laid, "nodes": laid["nodes"] + other["nodes"]}
        self.assertGreater(pj.write_routes(folder, partly), 0, "a box drawn and not saved yet: still this flow's")


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class LibraryMoveTests(unittest.TestCase):
    """📚 Phase 7 item 203, once at start: the old central library into each factory's own (agents.move_to_factories)."""

    def setUp(self):
        from pymongo import MongoClient
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-libmove-"))
        self.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        self.db = MongoClient(MONGO_URI, tz_aware=True)[self.dbname]
        self.addCleanup(lambda: (drop_all(self.db.client, self.dbname), self.db.client.close(), shutil.rmtree(self.tmp, True)))

    def factory(self, name: str, agents: list[str]) -> Path:
        folder = self.tmp / name
        pj.write_project(self.db, folder, {"schema": "anvil-flow/1", "name": name, "edges": [], "nodes": [
            agent_box(f"b{i}", f"{i} งาน", {"type": "agent", "provider": "codex", "agents_md": "# x\n", "agent": {"id": a, "name": a}})
            for i, a in enumerate(agents)]})
        return folder / pj.FLOW_FILE

    def test_each_agent_goes_to_its_factory_the_rest_are_deleted(self):
        from anvil import store
        from anvil.agents import move_to_factories
        d = {"type": "agent", "provider": "codex", "agents_md": "# x\n"}
        old = [{"_id": "ag_onabox0001", "name": "ในกล่อง", "category": "ชื่อเก่าของโรงงาน", "total": 2, "def": d},
               {"_id": "ag_ingroup001", "name": "ว่างแต่หมวดตรง", "category": "เฝ้าสี่", "total": 1, "def": d},
               {"_id": "ag_nohome0001", "name": "ไม่มีบ้าน", "category": "โรงงานที่ลบไปแล้ว", "total": 1, "def": d},
               {"_id": "ag_twohome001", "name": "สองโรงงาน", "category": "", "total": 2, "def": d}]
        self.db.agents.insert_many([dict(a) for a in old])
        self.db.team_shelf.insert_one({"_id": "m:ag_x", "member": "m"})
        projects = {"เฝ้าสี่": self.factory("เฝ้าสี่", ["ag_onabox0001", "ag_twohome001"]),
                    "เฝ้าห้า": self.factory("เฝ้าห้า", ["ag_twohome001"])}
        said: list[str] = []
        counts = move_to_factories(self.db, self.tmp / "no-old-flows", projects, said.append)
        self.assertEqual(counts, {"moved": 3, "deleted": 1, "waiting": 0}, said)
        four, five = (store.for_flow(self.db, n).agents for n in ("เฝ้าสี่", "เฝ้าห้า"))
        self.assertEqual(sorted(a["_id"] for a in four.find()), ["ag_ingroup001", "ag_onabox0001", "ag_twohome001"])
        self.assertEqual([a["_id"] for a in five.find()], ["ag_twohome001"], "held in two: the same id in each")
        self.assertEqual(four.find_one({"_id": "ag_onabox0001"})["total"], 2, "as it was")
        names = self.db.list_collection_names()
        self.assertNotIn("agents", names, "the central library is gone")
        self.assertNotIn("team_shelf", names, "the machine shelves too")
        self.assertIsNone(move_to_factories(self.db, self.tmp / "no-old-flows", projects, said.append), "once")

    def test_a_flow_not_read_keeps_the_homeless_for_next_time(self):
        from anvil.agents import move_to_factories
        d = {"type": "agent", "provider": "codex", "agents_md": "# x\n"}
        self.db.agents.insert_many([{"_id": "ag_onabox0002", "name": "ในกล่อง", "category": "", "total": 1, "def": d},
                                    {"_id": "ag_nohome0002", "name": "ไม่มีบ้าน", "category": "", "total": 1, "def": d}])
        broken = self.tmp / "เสีย" / pj.FLOW_FILE
        broken.parent.mkdir()
        broken.write_text("{ ไม่ใช่ JSON", "utf-8")
        projects = {"เฝ้าหก": self.factory("เฝ้าหก", ["ag_onabox0002"]), "เสีย": broken}
        counts = move_to_factories(self.db, self.tmp / "no-old-flows", projects, lambda _m: None)
        self.assertEqual(counts, {"moved": 1, "deleted": 0, "waiting": 1})
        self.assertEqual([a["_id"] for a in self.db.agents.find()], ["ag_nohome0002"], "not deleted while a flow is not read")


class ServerTests(unittest.TestCase):
    """The endpoints, on a Server of its own (its own database, data folder and projects place)."""

    @classmethod
    def setUpClass(cls):
        from pymongo import MongoClient
        cls.tmp = Path(tempfile.mkdtemp(prefix="anvil-projsrv-"))
        cls.root = cls.tmp / "Documents" / "ANVIL"
        cls.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        cls.port = free_port()
        cls.url = f"http://127.0.0.1:{cls.port}"
        env = {**os.environ, "ANVIL_DB": cls.dbname, "ANVIL_PORT": str(cls.port), "ANVIL_DATA_DIR": str(cls.tmp / "data"),
               "ANVIL_PROJECTS_DIR": str(cls.root), "ANVIL_JOIN_TOKEN": JOIN, "ANVIL_MONGO_URI": MONGO_URI,
               "ANVIL_BACKUP_HOURS": "0", "PYTHONIOENCODING": "utf-8", "ANVIL_TRASH_DIR": str(cls.tmp / "trash")}
        (cls.tmp / "data").mkdir()
        cls.log = open(cls.tmp / "server.log", "wb")
        cls.server = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_api.py")], env=env, stdout=cls.log,
                                      stderr=subprocess.STDOUT)
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                urllib.request.urlopen(cls.url + "/api/health", timeout=1)
                break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError("server did not start: " + (cls.tmp / "server.log").read_text("utf-8", "replace"))
        cls.api = Client(cls.url)
        cls.db = MongoClient(MONGO_URI, tz_aware=True)[cls.dbname]

    @classmethod
    def tearDownClass(cls):
        cls.server.kill()
        cls.server.wait()
        cls.log.close()
        drop_all(cls.db.client, cls.dbname)
        cls.db.client.close()
        shutil.rmtree(cls.tmp, True)

    def req(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        r = urllib.request.Request(self.url + path, data=data, method=method,
                                   headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(r, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null")

    def flow(self, name, text="# งาน\n"):
        return {"schema": "anvil-flow/1", "name": name, "nodes": [
            agent_box("b1", "1 คัดประเด็น", {"type": "agent", "provider": "codex", "agents_md": text})], "edges": []}

    @staticmethod
    def lib(name, rest=""):
        """📚 the route of a factory's own Agent library (phase 7 item 203)."""
        return f"/api/flows/{urllib.parse.quote(name)}/agents{rest}"

    def full(self, name, aid):
        s, r = self.req("POST", self.lib(name, "/full"), {"ids": [aid]})
        self.assertEqual(s, 200, r)
        return r["agents"][0]

    def test_1_create_save_stamp_and_changed_outside(self):
        s, r = self.req("POST", "/api/projects", {"name": "โรงงานหาข่าว"})
        self.assertEqual(s, 200, r)
        folder = Path(r["path"])
        self.assertEqual(folder, self.root / "โรงงานหาข่าว")
        self.assertTrue((folder / "ผัง.anvil.json").is_file())
        s, r = self.req("POST", "/api/projects", {"name": "โรงงานหาข่าว"})
        self.assertEqual((s, r["code"]), (409, "NAME_TAKEN"))
        s, r = self.req("POST", "/api/projects", {"name": "a/b"})
        self.assertEqual(s, 400)
        q = urllib.parse.quote("โรงงานหาข่าว")
        s, ld = self.req("GET", f"/api/projects/{q}/load")
        self.assertEqual(s, 200, ld)
        s, r = self.req("PUT", f"/api/flows/{q}", self.flow("โรงงานหาข่าว"), {"X-Anvil-Stamp": ld["stamp"]})
        self.assertEqual(s, 200, r)
        agents = folder / "กล่อง" / "01-คัดประเด็น" / "AGENTS.md"
        self.assertEqual(agents.read_text("utf-8"), "# งาน\n")
        mine = r["stamp"]
        self.assertEqual(self.req("GET", f"/api/projects/{q}/stamp")[1]["stamp"], mine)
        time.sleep(0.05)
        agents.write_text("# แก้จากข้างนอก\n", "utf-8")
        s, r = self.req("PUT", f"/api/flows/{q}", self.flow("โรงงานหาข่าว", "# ของฉัน\n"), {"X-Anvil-Stamp": mine})
        self.assertEqual((s, r["code"]), (409, "CHANGED_OUTSIDE"))
        self.assertEqual(agents.read_text("utf-8"), "# แก้จากข้างนอก\n", "not written over")
        self.assertEqual(self.req("GET", f"/api/flows/{q}")[1]["nodes"][0]["executor"]["agents_md"], "# แก้จากข้างนอก\n")
        s, r = self.req("PUT", f"/api/flows/{q}", self.flow("โรงงานหาข่าว", "# ของฉัน\n"),
                        {"X-Anvil-Stamp": mine, "X-Anvil-Force": "1"})
        self.assertEqual(s, 200, r)
        self.assertEqual(agents.read_text("utf-8"), "# ของฉัน\n")
        # run settings live in the folder
        s, p = self.req("POST", f"/api/flows/{q}/run-presets", {"name": "ข่าวด่วน", "settings": {"perSet": 1}})
        self.assertEqual(s, 200, p)
        self.assertTrue((folder / "ชุดค่ารัน" / "ข่าวด่วน.json").is_file())
        self.assertEqual([x["name"] for x in self.req("GET", f"/api/flows/{q}/run-presets")[1]], ["ข่าวด่วน"])
        lst = self.req("GET", "/api/projects")[1]
        self.assertEqual([x["name"] for x in lst["projects"]], ["โรงงานหาข่าว"])
        self.assertEqual(lst["projects"][0]["boxes"], 1)
        # publish from the saved project reads the folder
        s, v = self.req("POST", f"/api/flows/{q}/publish")
        self.assertEqual(s, 200, v)

    def test_2_open_a_folder_from_another_machine_and_conflicts(self):
        # a folder made "elsewhere": written straight into a place this Server has never seen
        other = self.tmp / "USB" / "โรงงานเครื่องอื่น"
        pj.write_project(self.db, other, {**self.flow("โรงงานเครื่องอื่น"), "nodes": self.flow("x")["nodes"]})
        pj.add_preset(other, "ทั้งวัน", {"perSet": 3})
        pj.write_schedule(other, True)
        s, r = self.req("POST", "/api/projects/inspect", {"path": str(other)})
        self.assertEqual(s, 200, r)
        info = r["project"]
        self.assertTrue(info["other_machine"])
        self.assertIsNone(info["conflict"])
        self.assertEqual((info["boxes"], info["presets"], info["schedule_active"]), (1, 1, True))
        s, r = self.req("POST", "/api/projects/inspect", {"path": str(self.tmp)})
        self.assertIsNone(r["project"], "not a project")
        s, r = self.req("POST", "/api/projects/open", {"path": str(other)})
        self.assertEqual((s, r["name"], r["other_machine"]), (200, "โรงงานเครื่องอื่น", True))
        q = urllib.parse.quote("โรงงานเครื่องอื่น")
        self.assertFalse(self.req("GET", f"/api/flows/{q}/schedule")[1]["active"], "clocks stay off on a new machine")
        # the same folder copied again: same name somewhere else
        twin = self.tmp / "USB2" / "โรงงานเครื่องอื่น"
        shutil.copytree(other, twin)
        info = self.req("POST", "/api/projects/inspect", {"path": str(twin)})[1]["project"]
        self.assertFalse(info["other_machine"])
        self.assertTrue(info["conflict"]["same_id"])
        s, r = self.req("POST", "/api/projects/open", {"path": str(twin)})
        self.assertEqual((s, r["code"]), (409, "CONFLICT"))
        s, r = self.req("POST", "/api/projects/open", {"path": str(twin), "mode": "new", "new_name": "โรงงานสำเนา"})
        self.assertEqual((s, r["name"]), (200, "โรงงานสำเนา"), r)
        self.assertEqual(pj.read_doc(twin)["name"], "โรงงานสำเนา")
        self.assertNotEqual(pj.read_doc(twin)["anvil_project"]["id"], pj.read_doc(other)["anvil_project"]["id"])
        # moved folder: the list says it is missing; opening it from the new place takes over
        moved = self.tmp / "ย้ายแล้ว"
        shutil.move(str(other), str(moved))
        lst = {x["name"]: x for x in self.req("GET", "/api/projects")[1]["projects"]}
        self.assertTrue(lst["โรงงานเครื่องอื่น"]["missing"])
        self.assertEqual(self.req("GET", f"/api/flows/{q}")[0], 404)
        info = self.req("POST", "/api/projects/inspect", {"path": str(moved)})[1]["project"]
        self.assertTrue(info["conflict"]["missing"])
        s, r = self.req("POST", "/api/projects/open", {"path": str(moved), "mode": "replace"})
        self.assertEqual(s, 200, r)
        self.assertEqual(self.req("GET", f"/api/flows/{q}")[0], 200)
        # forget (the folder stays)
        self.assertEqual(self.req("DELETE", f"/api/projects/{urllib.parse.quote('โรงงานสำเนา')}")[0], 200)
        self.assertTrue(twin.is_dir())

    def test_3_rename_and_migrate_old_flows(self):
        s, r = self.req("POST", "/api/projects", {"name": "ชื่อเดิม"})
        self.assertEqual(s, 200, r)
        s, r = self.req("POST", f"/api/projects/{urllib.parse.quote('ชื่อเดิม')}/rename", {"new_name": "ชื่อใหม่", "folder": True})
        self.assertEqual(s, 200, r)
        self.assertEqual(Path(r["path"]).name, "ชื่อใหม่")
        self.assertFalse((self.root / "ชื่อเดิม").exists())
        s, r = self.req("POST", f"/api/projects/{urllib.parse.quote('ชื่อใหม่')}/rename", {"new_name": "แค่ชื่อผัง", "folder": False})
        self.assertEqual(Path(r["path"]).name, "ชื่อใหม่")
        self.assertEqual(pj.read_doc(Path(r["path"]))["name"], "แค่ชื่อผัง")
        # an old-style flow in data/flows (with a stored file and a saved run setting)
        flows = self.tmp / "data" / "flows"
        flows.mkdir(parents=True, exist_ok=True)
        ex = {"type": "agent", "provider": "codex", "agents_md": "# เก่า\n",
              "examples": [{"name": "a.md", **put(self.db, b"# a\n")}]}
        old = {"schema": "anvil-flow/1", "name": "ผังเก่า", "nodes": [agent_box("b1", "1 เก่า", ex)], "edges": []}
        (flows / "ผังเก่า.json").write_text(json.dumps(old, ensure_ascii=False), "utf-8")
        q = urllib.parse.quote("ผังเก่า")
        self.req("POST", f"/api/flows/{q}/run-presets", {"name": "แบบเก่า", "settings": {"perSet": 5}})
        self.assertIn("ผังเก่า", self.req("GET", "/api/projects")[1]["legacy"])
        s, r = self.req("POST", "/api/projects/migrate", {})
        self.assertEqual(s, 200, r)
        self.assertEqual([m["name"] for m in r["moved"]], ["ผังเก่า"])
        folder = self.root / "ผังเก่า"
        self.assertEqual((folder / "กล่อง" / "01-เก่า" / "ตัวอย่าง" / "a.md").read_bytes(), b"# a\n")
        self.assertEqual([x["name"] for x in self.req("GET", f"/api/flows/{q}/run-presets")[1]], ["แบบเก่า"])
        self.assertFalse((flows / "ผังเก่า.json").exists())
        self.assertTrue((flows / "ย้ายเข้าโฟลเดอร์แล้ว" / "ผังเก่า.json").exists(), "kept, not deleted")
        self.assertNotIn("ผังเก่า", self.req("GET", "/api/projects")[1]["legacy"])

    def test_4b_library_list_without_settings(self):
        """Phase 7 item 178: the list is names only (21.6 MB with every AGENTS.md before), the settings come by id."""
        md = "# ยาว\n" + "ก" * 50_000
        self.assertEqual(self.req("POST", "/api/projects", {"name": "คลังยาว"})[0], 200)
        s, a = self.req("POST", self.lib("คลังยาว"), {"name": "ตัวยาว", "category": "176", "total": 2,
                                                  "def": {"type": "agent-python", "provider": "codex", "agents_md": md, "scripts": []}})
        self.assertEqual(s, 200, a)
        self.assertEqual(a["def"]["agents_md"], md, "made / changed / copied: the answer is still the whole Agent")
        s, lib = self.req("GET", self.lib("คลังยาว"))
        self.assertEqual((lib["factory"], lib["boxes"]), ("คลังยาว", {}))
        row = next(x for x in lib["agents"] if x["id"] == a["id"])
        self.assertEqual(set(row), {"id", "name", "category", "total", "kind", "updated_at"})
        self.assertEqual((row["name"], row["category"], row["total"], row["kind"]), ("ตัวยาว", "176", 2, "agent-python"))
        self.assertNotIn("ก" * 100, json.dumps(lib, ensure_ascii=False))
        s, full = self.req("POST", self.lib("คลังยาว", "/full"), {"ids": [a["id"], "ag_notthere1", a["id"]]})
        self.assertEqual(s, 200, full)
        self.assertEqual([x["id"] for x in full["agents"]], [a["id"]], "each one once")
        self.assertEqual(full["agents"][0]["def"]["agents_md"], md)
        self.assertEqual(full["missing"], ["ag_notthere1"])
        # which ones is always said: none, "all", a bad id, a string for the list, too many, another field = refused
        for bad in ({}, {"ids": []}, {"ids": "all"}, {"all": True}, {"ids": ["../x"]}, {"ids": [a["id"]], "all": True},
                    {"ids": [f"ag_many{i:06d}" for i in range(1001)]}):
            s, r = self.req("POST", self.lib("คลังยาว", "/full"), bad)
            self.assertEqual(s, 422, (bad if len(str(bad)) < 200 else "1001 ids", r))
        self.assertEqual(self.req("POST", self.lib("คลังยาว", "/delete"), {"ids": [a["id"]]})[1]["deleted"], [a["id"]])

    def test_4c_each_factory_has_its_own_library(self):
        """📚 Phase 7 item 203 (owner 28 Nov 2026 "ใช้แบบ Claude"): each factory has a library of its own; ลบ by id only,
        a box's Agent is skipped (asked again right before), เลิกทำ brings the whole batch back as it was; คัดลอก from
        another factory makes copies with ids of their own; ย้ายหมวด; 🔎 the other factories; a name that is no
        factory is not found."""
        d = {"type": "agent", "provider": "codex", "agents_md": "# งาน\n"}
        for f in ("ห้องสมุดสี่", "ห้องสมุดห้า"):
            self.assertEqual(self.req("POST", "/api/projects", {"name": f})[0], 200)
        made = [self.req("POST", self.lib("ห้องสมุดสี่"), {"name": f"ตัว{i}", "category": "ทดลองเก่า", "total": 1, "def": d})[1]
                for i in range(4)]
        five = self.req("POST", self.lib("ห้องสมุดห้า"), {"name": "แปลข่าว", "category": "แปล", "total": 1, "def": d})[1]
        ids = [a["id"] for a in made]
        self.assertEqual(sorted(a["id"] for a in self.req("GET", self.lib("ห้องสมุดสี่"))[1]["agents"]), sorted(ids))
        self.assertEqual([a["id"] for a in self.req("GET", self.lib("ห้องสมุดห้า"))[1]["agents"]], [five["id"]], "its own only")
        self.assertEqual(self.req("POST", self.lib("ห้องสมุดห้า", "/full"), {"ids": [ids[0]]})[1]["missing"], [ids[0]])
        self.assertEqual(self.req("GET", self.lib("ไม่มีโรงงานนี้"))[0], 404)
        # one on a box: skipped, and said where
        f = self.flow("ห้องสมุดสี่")
        f["nodes"][0]["executor"]["agent"] = {"id": ids[0], "name": "ตัว0"}
        self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote('ห้องสมุดสี่')}", f)[0], 200)
        self.assertEqual(self.req("GET", self.lib("ห้องสมุดสี่"))[1]["boxes"], {ids[0]: [{"id": "b1", "label": "1 คัดประเด็น"}]})
        s, r = self.req("POST", self.lib("ห้องสมุดสี่", "/delete"), {"ids": ids + ["ag_notthere9"]})
        self.assertEqual(s, 200, r)
        self.assertEqual((sorted(r["deleted"]), r["skipped"], r["missing"]),
                         (sorted(ids[1:]), [{"id": ids[0], "name": "ตัว0", "boxes": ["1 คัดประเด็น"]}], ["ag_notthere9"]))
        self.assertEqual([a["id"] for a in self.req("GET", self.lib("ห้องสมุดสี่"))[1]["agents"]], [ids[0]])
        # เลิกทำ: the batch back with its name, group and words, once
        s, back = self.req("POST", self.lib("ห้องสมุดสี่", "/restore"), {"undo": r["undo"]})
        self.assertEqual((s, sorted(back["restored"]), back["kept"]), (200, sorted(ids[1:]), []), back)
        self.assertEqual((self.full("ห้องสมุดสี่", ids[2])["name"], self.full("ห้องสมุดสี่", ids[2])["category"],
                          self.full("ห้องสมุดสี่", ids[2])["def"]["agents_md"]), ("ตัว2", "ทดลองเก่า", "# งาน\n"))
        self.assertEqual(self.req("POST", self.lib("ห้องสมุดสี่", "/restore"), {"undo": r["undo"]})[0], 404, "once")
        # which ones is always said: no list, "all", a list that is no list = refused, nothing deleted
        for bad in ({}, {"all": True}, {"ids": []}, {"ids": "all"}, {"ids": [ids[1]], "all": True}):
            s, x = self.req("POST", self.lib("ห้องสมุดสี่", "/delete"), bad)
            self.assertEqual(s, 422, (bad, x))
        self.assertEqual(len(self.req("GET", self.lib("ห้องสมุดสี่"))[1]["agents"]), 4)
        # คัดลอกมาโรงงานนี้: a copy with an id of its own, from = where it came from; the original stays as it was
        s, t = self.req("POST", self.lib("ห้องสมุดห้า", "/take"), {"from": "ห้องสมุดสี่", "ids": [ids[1], "ag_notthere9"]})
        self.assertEqual(s, 200, t)
        c = t["made"][0]
        self.assertEqual((len(t["made"]), t["missing"], c["name"], c["category"], c["from"]), (1, ["ag_notthere9"], "ตัว1", "ทดลองเก่า", "ห้องสมุดสี่"))
        self.assertNotEqual(c["id"], ids[1])
        s, r = self.req("PUT", self.lib("ห้องสมุดห้า", f"/{c['id']}"), {"def": {**d, "agents_md": "# แก้ที่ห้า\n"}, "base": c["rev"]})
        self.assertEqual(s, 200, r)
        self.assertEqual(self.full("ห้องสมุดสี่", ids[1])["def"]["agents_md"], "# งาน\n", "the original is not changed")
        self.assertEqual(self.req("POST", self.lib("ห้องสมุดห้า", "/take"), {"from": "ห้องสมุดห้า", "ids": [c["id"]]})[0], 422, "not from itself")
        # ย้ายหมวด
        s, g = self.req("POST", self.lib("ห้องสมุดสี่", "/regroup"), {"ids": ids[2:], "category": "ใช้จริง"})
        self.assertEqual((s, g["moved"]), (200, 2), g)
        self.assertEqual(self.full("ห้องสมุดสี่", ids[3])["category"], "ใช้จริง")
        # 🔎 the other factories: with their name, not the one skipped
        s, found = self.req("GET", "/api/agents/search?q=" + urllib.parse.quote("ตัว") + "&skip=" + urllib.parse.quote("ห้องสมุดห้า"))
        self.assertEqual(s, 200, found)
        self.assertEqual(sorted((a["factory"], a["name"]) for a in found["agents"] if a["factory"].startswith("ห้องสมุด")),
                         [("ห้องสมุดสี่", f"ตัว{i}") for i in range(4)])
        s, found = self.req("GET", "/api/agents/search?q=" + urllib.parse.quote("ห้องสมุดห้า"))
        self.assertEqual(sorted(a["name"] for a in found["agents"]), ["ตัว1", "แปลข่าว"], "the factory's name finds its Agents")
        self.assertEqual(self.req("GET", "/api/agents/search?qq=x")[0], 422, "a key it does not know")

    def test_4_agents_newer_in_the_folder_win(self):
        s, r = self.req("POST", "/api/projects", {"name": "ใช้คลัง"})
        s, a = self.req("POST", self.lib("ใช้คลัง"), {"name": "ผู้ช่วย", "category": "x", "total": 1,
                                                  "def": {"type": "agent", "provider": "codex", "agents_md": "# คลัง\n"}})
        self.assertEqual(s, 200, a)
        q = urllib.parse.quote("ใช้คลัง")
        f = self.flow("ใช้คลัง", "# คลัง\n")
        f["nodes"][0]["executor"]["agent"] = {"id": a["id"], "name": "ผู้ช่วย"}
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        agents = Path(r["path"]) / "กล่อง" / "01-คัดประเด็น" / "AGENTS.md"
        time.sleep(1.2)
        agents.write_text("# แก้ด้วยโปรแกรมอื่น\n", "utf-8")  # newer than the library
        s, ld = self.req("GET", f"/api/projects/{q}/load")
        self.assertEqual(ld["synced"], 1)
        self.assertEqual(self.full("ใช้คลัง", a["id"])["def"]["agents_md"], "# แก้ด้วยโปรแกรมอื่น\n")
        self.assertIn(a["id"], self.req("GET", self.lib("ใช้คลัง"))[1]["boxes"])
        # the library changed afterwards (the library's page): the library's version stays
        time.sleep(1.2)
        self.assertEqual(self.req("PUT", self.lib("ใช้คลัง", f"/{a['id']}"), {"def": {"type": "agent", "provider": "codex", "agents_md": "# ใหม่กว่า\n"},
                                                                          "base": self.full("ใช้คลัง", a["id"])["rev"]})[0], 200)
        s, ld = self.req("GET", f"/api/projects/{q}/load")
        self.assertEqual(ld["synced"], 0)
        self.assertEqual(self.full("ใช้คลัง", a["id"])["def"]["agents_md"], "# ใหม่กว่า\n")
        # an Agent a box holds is not deleted
        self.assertEqual(self.req("POST", self.lib("ใช้คลัง", "/delete"), {"ids": [a["id"]]})[1]["deleted"], [])

    def test_4b_a_copied_factory_has_agents_of_its_own(self):
        """Owner 27 Nov 2026 ("ถ้าโคลนมา ก็ต้องเป็น agent ของโรงงานนั้นๆ ของใครของมัน แก้ agent แล้วไม่กระทบกัน"): a
        factory copied from another one, or a copied folder opened as a new project, gets Agents of its own; its boxes
        that shared one still share one; a change on one side leaves the other as it was."""
        def lib(aid):
            for f in ("ต้นแบบ", "แฝด", "แฝดสาม"):
                got = self.req("POST", self.lib(f, "/full"), {"ids": [aid]})[1].get("agents") or []
                if got:
                    return {**got[0], "factory": f}
            raise AssertionError(f"{aid} is in no library")

        def ids(name):
            return [n["executor"]["agent"]["id"] for n in self.req("GET", f"/api/flows/{urllib.parse.quote(name)}")[1]["nodes"]]

        def change(aid, text):
            s, r = self.req("PUT", self.lib(lib(aid)["factory"], f"/{aid}"), {"def": {"type": "agent", "provider": "codex", "agents_md": text},
                                                                              "base": lib(aid)["rev"]})
            self.assertEqual(s, 200, r)

        d = {"type": "agent", "provider": "codex", "agents_md": "# ต้นแบบ\n"}
        self.req("POST", "/api/projects", {"name": "ต้นแบบ"})
        s, a = self.req("POST", self.lib("ต้นแบบ"), {"name": "นักเขียน", "category": "งานเขียน", "total": 2, "def": d})
        self.assertEqual(s, 200, a)
        ref = {"id": a["id"], "name": "นักเขียน"}
        f = {"schema": "anvil-flow/1", "name": "ต้นแบบ", "nodes": [
            agent_box("b1", "1 หนึ่ง", {**d, "agent": ref}), agent_box("b2", "2 สอง", {**d, "agent": ref})], "edges": []}
        self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote('ต้นแบบ')}", f)[0], 200)

        s, r = self.req("POST", "/api/projects", {"name": "แฝด", "copy_from": "ต้นแบบ"})
        self.assertEqual(s, 200, r)
        mine = ids("แฝด")
        self.assertEqual(len(set(mine)), 1, "the two boxes still share one Agent")
        self.assertNotEqual(mine[0], a["id"], "but not the first factory's")
        b = lib(mine[0])
        self.assertEqual((b["factory"], b["name"], b["category"], b["total"], b["def"]["agents_md"]), ("แฝด", "นักเขียน", "งานเขียน", 2, "# ต้นแบบ\n"))
        self.assertEqual(ids("ต้นแบบ"), [a["id"], a["id"]], "the first factory keeps its own")

        change(a["id"], "# แก้ที่ต้นแบบ\n")
        self.assertEqual(lib(mine[0])["def"]["agents_md"], "# ต้นแบบ\n", "a change in the first leaves the copy's")
        self.assertEqual(self.req("GET", f"/api/projects/{urllib.parse.quote('แฝด')}/load")[0], 200)
        self.assertEqual(lib(mine[0])["def"]["agents_md"], "# ต้นแบบ\n", "opening the copy takes nothing from the first")
        change(mine[0], "# แก้ที่แฝด\n")
        self.assertEqual(lib(a["id"])["def"]["agents_md"], "# แก้ที่ต้นแบบ\n", "a change in the copy leaves the first's")
        self.assertEqual(self.req("GET", f"/api/projects/{urllib.parse.quote('ต้นแบบ')}/load")[0], 200)
        self.assertEqual(lib(a["id"])["def"]["agents_md"], "# แก้ที่ต้นแบบ\n")

        # the copy's folder copied and opened as a new project: Agents of its own too
        twin = self.tmp / "USB3" / "แฝด"
        shutil.copytree(self.root / "แฝด", twin)
        s, r = self.req("POST", "/api/projects/open", {"path": str(twin), "mode": "new", "new_name": "แฝดสาม"})
        self.assertEqual(s, 200, r)
        third = ids("แฝดสาม")
        self.assertEqual(len(set(third)), 1)
        self.assertNotIn(third[0], (a["id"], mine[0]))
        c = lib(third[0])
        self.assertEqual((c["factory"], c["category"], c["def"]["agents_md"]), ("แฝดสาม", "งานเขียน", "# แก้ที่แฝด\n"))
        change(third[0], "# แก้ที่แฝดสาม\n")
        self.assertEqual(lib(mine[0])["def"]["agents_md"], "# แก้ที่แฝด\n")

    def test_6_panel_autosave_and_migrate_takes_the_library(self):
        # an old flow whose panel values were turned after it was saved: the library has the newer values
        controls = put(self.db, b'{"controls": []}')
        old_vals, new_vals = put(self.db, b'{"values": {"a": 1}}'), put(self.db, b'{"values": {"a": 2}}')
        d = {"type": "agent", "provider": "codex", "agents_md": "# x\n", "panel": {"controls": controls, "values": old_vals, "count": 0}}
        flows = self.tmp / "data" / "flows"
        flows.mkdir(parents=True, exist_ok=True)
        aid = "ag_panel00old"
        old = {"schema": "anvil-flow/1", "name": "แผงเก่า",
               "nodes": [agent_box("b1", "1 แผง", {**d, "agent": {"id": aid, "name": "แผง"}})], "edges": []}
        (flows / "แผงเก่า.json").write_text(json.dumps(old, ensure_ascii=False), "utf-8")
        s, a = self.req("POST", self.lib("แผงเก่า"), {"id": aid, "name": "แผง", "category": "x", "total": 1,
                                                  "def": {**d, "panel": {**d["panel"], "values": new_vals}}})
        self.assertEqual(s, 200, a)
        s, r = self.req("POST", "/api/projects/migrate", {})
        self.assertIn("แผงเก่า", [m["name"] for m in r["moved"]], r)
        vals = self.root / "แผงเก่า" / "กล่อง" / "01-แผง" / "ค่าที่ตั้ง.json"
        self.assertEqual(vals.read_bytes(), b'{"values": {"a": 2}}', "the library's (newer) values, not the old file's")
        q = urllib.parse.quote("แผงเก่า")
        s, ld = self.req("GET", f"/api/projects/{q}/load")
        self.assertEqual(ld["synced"], 0)
        # the panel's own autosave: only its files change, the stamp before is given back
        newer = put(self.db, b'{"values": {"a": 3}}')
        s, r = self.req("POST", f"/api/projects/{q}/panel", {"box": "b1", "panel": {"controls": controls, "values": newer, "count": 0}})
        self.assertEqual(s, 200, r)
        self.assertEqual(r["was"]["stamp"], ld["stamp"])
        self.assertEqual(r["written"], ["กล่อง/01-แผง/ค่าที่ตั้ง.json"])
        self.assertEqual(vals.read_bytes(), b'{"values": {"a": 3}}')
        s, r = self.req("POST", f"/api/projects/{q}/panel", {"box": "nope", "panel": None})
        self.assertEqual((s, r["code"]), (409, "NOT_SAVED"))
        s, r = self.req("POST", f"/api/projects/{q}/panel", {"box": "b1", "panel": None})
        self.assertEqual(s, 200, r)
        self.assertFalse(vals.exists(), "panel removed: its files go")

    def test_5_folder_browser_and_zip(self):
        s, r = self.req("POST", "/api/projects", {"name": "บีบ"})
        s, b = self.req("GET", "/api/fs?path=" + urllib.parse.quote(str(self.root)))
        self.assertEqual(s, 200, b)
        self.assertIn({"name": "บีบ", "boxes": 0}, [d["project"] for d in b["dirs"]])
        with urllib.request.urlopen(f"{self.url}/api/projects/{urllib.parse.quote('บีบ')}/zip") as resp:
            data = resp.read()
        import io
        import zipfile
        names = zipfile.ZipFile(io.BytesIO(data)).namelist()
        self.assertIn("บีบ/ผัง.anvil.json", names)
        self.assertIn("บีบ/อ่านก่อน.txt", names)

    def test_7_team_imports_history_and_storing_a_file_twice(self):
        """Phase 6: work brought in from the team web is recorded (newest first) with its backup; a stored
        file sent again is read to the end before the answer (the sender is not cut off)."""
        import hashlib
        data = ("x" * 3_000_000).encode()
        sha = hashlib.sha256(data).hexdigest()
        for stored in (True, False):
            r = urllib.request.Request(f"{self.url}/api/blobs/{sha}", data=data, method="PUT",
                                       headers={"Content-Type": "application/octet-stream"})
            with urllib.request.urlopen(r, timeout=30) as resp:
                self.assertEqual(json.loads(resp.read())["stored"], stored)
        p = "/api/projects/" + urllib.parse.quote("โรงงานทีม") + "/imports"
        s, r = self.req("POST", p, {"backup": "nope"})
        self.assertEqual(s, 422, r)
        s, first = self.req("POST", p, {"backup": sha, "received": sha, "by": "สมชาย", "note": "แก้สถานี 3",
                                        "changes": ["3 ตั้งคำถาม: AGENTS.md (+2 −0 บรรทัด)"]})
        self.assertEqual(s, 200, first)
        s, second = self.req("POST", p, {"backup": sha, "kind": "undo", "by": "หัวหน้า"})
        self.assertEqual(s, 200, second)
        s, items = self.req("GET", p)
        self.assertEqual([i["kind"] for i in items], ["undo", "import"])
        self.assertEqual(items[1]["by"], "สมชาย")
        self.assertEqual(items[1]["changes"], ["3 ตั้งคำถาม: AGENTS.md (+2 −0 บรรทัด)"])
        self.assertEqual(self.req("GET", "/api/projects/" + urllib.parse.quote("อื่น") + "/imports"), (200, []))

    def test_8_the_owner_opens_flows_to_the_team(self):
        """Phase 7 item 3: an approved member sees only the flows the owner opened (none at first), gets one
        with its library Agents and files, and loses it when it is closed, renamed away or they are suspended."""
        import base64
        far = {"X-Forwarded-For": "203.0.113.20"}  # through the tunnel, from another house
        controls = put(self.db, b'{"controls": [{"id": "a"}]}')
        values = put(self.db, b'{"values": {"a": 1}}')
        for name in ("เปิดให้ทีม", "ลับ"):
            s, r = self.req("POST", "/api/projects", {"name": name})
            self.assertEqual(s, 200, r)
            s, ag = self.req("POST", self.lib(name), {"id": "ag_news000001", "name": "นักข่าว", "category": "ข่าว", "total": 1, "def": {
                "type": "agent", "provider": "codex", "agents_md": "# จากคลัง\n", "panel": {"controls": controls, "values": values, "count": 1}}})
            self.assertEqual(s, 200, ag)
            f = self.flow(name, "# จากคลัง\n")
            f["nodes"][0]["executor"] = {**f["nodes"][0]["executor"], "agent": {"id": ag["id"], "name": "นักข่าว"},
                                         "panel": {"controls": controls, "values": values, "count": 1}}
            self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote(name)}", f)[0], 200)

        s, m = self.req("POST", "/api/members/request", {"name": "แนน"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.assertEqual(self.req("GET", "/api/team/flows", headers=key)[0], 403, "not before the owner approves")
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})
        self.assertEqual(self.req("GET", "/api/team/flows", headers=key)[1]["flows"], [], "none is open at first")
        self.assertEqual(self.req("GET", "/api/team/flows", headers=far)[0], 401, "no key, nothing")
        q = urllib.parse.quote("เปิดให้ทีม")
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}", headers=key)[0], 404)
        # only the owner opens a flow: not a member, not from another house
        self.assertEqual(self.req("POST", f"/api/projects/{q}/team", {"open": True}, key)[0], 403)
        s, r = self.req("POST", f"/api/projects/{q}/team", {"open": True})
        self.assertEqual((s, r["team"]), (200, True), r)
        self.assertEqual(self.req("POST", f"/api/projects/{urllib.parse.quote('ไม่มี')}/team", {"open": True})[0], 404)
        listed = {p["name"]: p["team"] for p in self.req("GET", "/api/projects")[1]["projects"]}
        self.assertEqual((listed["เปิดให้ทีม"], listed["ลับ"]), (True, False))

        s, r = self.req("GET", "/api/team/flows", headers=key)
        self.assertEqual([(f["name"], f["boxes"]) for f in r["flows"]], [("เปิดให้ทีม", 1)], "the closed one is not mentioned")
        self.assertEqual(r["role"], "view")
        self.assertEqual(self.req("GET", f"/api/team/flows/{urllib.parse.quote('ลับ')}", headers=key)[0], 404)
        s, pkg = self.req("GET", f"/api/team/flows/{q}", headers=key)
        self.assertEqual(s, 200, pkg)
        self.assertEqual((pkg["project"], pkg["flow"]["name"], pkg["missing"]), ("เปิดให้ทีม", "เปิดให้ทีม", []))
        self.assertEqual([(a["id"], a["name"], a["def"]["agents_md"]) for a in pkg["agents"]], [(ag["id"], "นักข่าว", "# จากคลัง\n")])
        ex = pkg["flow"]["nodes"][0]["executor"]
        for ref in (ex["panel"]["controls"], ex["panel"]["values"]):
            self.assertIn(ref["sha256"], pkg["blobs"], "the files the flow names go along")
        for digest, b64 in pkg["blobs"].items():
            self.assertEqual(sha(base64.b64decode(b64)), digest)
        self.assertNotIn("folder", pkg["flow"]["nodes"][0], "nothing about the owner's folders")

        # the team web may call these from its own address; the owner's switch stays closed to it
        def preflight(path):
            req = urllib.request.Request(self.url + path, method="OPTIONS", headers={
                "Origin": "http://localhost:5174", "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "x-member-key"})
            try:
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return resp.headers.get("Access-Control-Allow-Origin")
            except urllib.error.HTTPError as e:
                return e.headers.get("Access-Control-Allow-Origin")
        self.assertEqual(preflight(f"/api/team/flows/{q}"), "http://localhost:5174")
        self.assertIsNone(preflight(f"/api/projects/{q}/team"))

        # renamed: still open, under the new name only
        s, r = self.req("POST", f"/api/projects/{q}/rename", {"new_name": "เปิดให้ทีม2", "folder": False})
        self.assertEqual(s, 200, r)
        self.assertEqual([f["name"] for f in self.req("GET", "/api/team/flows", headers=key)[1]["flows"]], ["เปิดให้ทีม2"])
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}", headers=key)[0], 404)
        q2 = urllib.parse.quote("เปิดให้ทีม2")
        # closed again: gone for the team
        self.req("POST", f"/api/projects/{q2}/team", {"open": False})
        self.assertEqual(self.req("GET", "/api/team/flows", headers=key)[1]["flows"], [])
        self.assertEqual(self.req("GET", f"/api/team/flows/{q2}", headers=key)[0], 404)
        # suspended: nothing at all
        self.req("POST", f"/api/projects/{q2}/team", {"open": True})
        self.req("POST", f"/api/members/{m['member_id']}/suspend")
        self.assertEqual(self.req("GET", f"/api/team/flows/{q2}", headers=key)[0], 403)

    def test_8n_a_notice_from_the_server(self):
        """📢 ประกาศ (phase 7 item 208): the owner puts one up, an approved member reads it, a new one takes its place
        with a new id, deleting names the id seen, and nobody else (asking, no key, another house) reads or writes it."""
        far = {"X-Forwarded-For": "203.0.113.21"}
        self.assertEqual(self.req("GET", "/api/notice"), (200, {"notice": None}))
        s, m = self.req("POST", "/api/members/request", {"name": "ประกาศ"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.assertEqual(self.req("GET", "/api/team/notice", headers=key)[0], 403, "not before the owner approves")
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})
        self.assertEqual(self.req("GET", "/api/team/notice", headers=key), (200, {"notice": None}))
        self.assertEqual(self.req("GET", "/api/team/notice", headers=far)[0], 401, "no key, nothing")

        # refused: empty, only spaces, not text, an unknown key, from another house, from a member
        for bad in ({"text": ""}, {"text": "   \n "}, {"text": 5}, {}, {"text": "ก", "all": True}):
            s, r = self.req("POST", "/api/notice", bad)
            self.assertEqual(s, 422, (bad, r))
        self.assertEqual(self.req("POST", "/api/notice", {"text": "x" * 4001})[0], 422, "too long for a popup")
        self.assertEqual(self.req("POST", "/api/notice", {"text": "ก"}, far)[0], 403)
        self.assertEqual(self.req("POST", "/api/notice", {"text": "ก"}, key)[0], 403)
        self.assertEqual(self.req("GET", "/api/notice", headers=key)[0], 403, "the owner's view is the owner's")
        self.assertIsNone(self.req("GET", "/api/notice")[1]["notice"], "nothing went up")

        s, r = self.req("POST", "/api/notice", {"text": "  พรุ่งนี้ปิดเครื่อง 9 โมง\r\nเซฟงานก่อนนะ  "})
        self.assertEqual(s, 200, r)
        first = r["notice"]
        self.assertEqual(first["text"], "พรุ่งนี้ปิดเครื่อง 9 โมง\nเซฟงานก่อนนะ")
        self.assertTrue(first["at"].endswith("+00:00"), first)
        self.assertEqual(self.req("GET", "/api/team/notice", headers=key)[1]["notice"], first)
        self.assertEqual(self.req("GET", "/api/notice")[1]["notice"], first)

        second = self.req("POST", "/api/notice", {"text": "อันใหม่"})[1]["notice"]
        self.assertNotEqual(second["id"], first["id"], "a new notice pops up again for whoever acknowledged the old one")
        self.assertEqual(self.req("GET", "/api/team/notice", headers=key)[1]["notice"], second)

        # deleting: the id seen, said every time
        self.assertEqual(self.req("POST", "/api/notice/delete", {})[0], 422)
        s, r = self.req("POST", "/api/notice/delete", {"id": first["id"]})
        self.assertEqual(s, 409, "a press on the old one never takes the newer one down")
        self.assertEqual(self.req("GET", "/api/team/notice", headers=key)[1]["notice"], second)
        self.assertEqual(self.req("POST", "/api/notice/delete", {"id": second["id"]}, key)[0], 403)
        self.assertEqual(self.req("POST", "/api/notice/delete", {"id": second["id"]}), (200, {"notice": None}))
        self.assertEqual(self.req("GET", "/api/team/notice", headers=key), (200, {"notice": None}))
        self.assertEqual(self.req("POST", "/api/notice/delete", {"id": second["id"]})[0], 404, "gone already")

    def test_8r_the_pipes_as_laid(self):
        """〰 เส้นท่อ.json (phase 7 item 165): the owner and a member who may edit keep the pipes in the folder; a
        view-only member draws them but may not write them; a flow not open to the team is not there; a body that is
        not the pipes, or an old-style flow, is refused in Thai."""
        far = {"X-Forwarded-For": "203.0.113.60"}
        keys = {}
        for who, role in (("เส้นแก้", "edit"), ("เส้นดู", "view")):
            s, m = self.req("POST", "/api/members/request", {"name": who}, far)
            keys[who] = {**far, "X-Member-Key": m["key"]}
            self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})
        edit, view = keys["เส้นแก้"], keys["เส้นดู"]
        s, r = self.req("POST", "/api/projects", {"name": "โรงงานเส้นท่อ"})
        self.assertEqual(s, 200, r)
        folder = Path(r["path"])
        q = urllib.parse.quote("โรงงานเส้นท่อ")
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow("โรงงานเส้นท่อ"))[0], 200)
        laid = {"laying": 2, "nodes": [{"id": "b1", "s": "0||out|in", "n": [10, 20, 200.5, 80]}],
                "pipes": [{"id": "e1", "s": "b1.out>b2.in:0::", "pts": [1, 2, 30, 2, 30, 50, 60, 50], "hops": [30, 20]},
                          {"id": "e2", "s": "b2.out>b1.in:0::", "pts": None, "hops": []}]}

        self.assertEqual(self.req("GET", f"/api/flows/{q}/routes"), (200, {"laid": None}), "none kept yet")
        s, r = self.req("PUT", f"/api/flows/{q}/routes", laid)
        self.assertEqual(s, 200, r)
        self.assertEqual(r["saved"], (folder / "เส้นท่อ.json").stat().st_size)
        self.assertEqual(self.req("GET", f"/api/flows/{q}/routes"), (200, {"laid": laid}))
        stamp = self.req("GET", f"/api/projects/{q}/stamp")[1]["stamp"]
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow("โรงงานเส้นท่อ"), {"X-Anvil-Stamp": stamp})[0], 200,
                         "keeping the pipes is no \"changed outside\"")
        # wrong bodies: refused in Thai, nothing written
        for bad in ({**laid, "laying": "2"}, {**laid, "extra": 1}, {"laying": 2, "nodes": []},
                    {**laid, "pipes": [{"id": "e1", "s": "", "pts": ["1"], "hops": []}]}):
            s, r = self.req("PUT", f"/api/flows/{q}/routes", bad)
            self.assertEqual(s, 422, (bad, r))
            self.assertRegex(json.dumps(r, ensure_ascii=False), "[ก-๙]")
        self.assertEqual(self.req("GET", f"/api/flows/{q}/routes")[1], {"laid": laid})
        self.assertEqual(self.req("GET", f"/api/flows/{urllib.parse.quote('a/b')}/routes")[0], 404)
        # an old-style flow (data/flows) keeps none
        self.assertEqual(self.req("PUT", "/api/flows/old-style-pipes", self.flow("old-style-pipes"))[0], 200)
        self.assertEqual(self.req("GET", "/api/flows/old-style-pipes/routes"), (200, {"laid": None}))
        s, r = self.req("PUT", "/api/flows/old-style-pipes/routes", laid)
        self.assertEqual((s, r["code"]), (409, "NOT_PROJECT"))
        # the pipes of another flow: refused in Thai, what is kept stays (phase 8 item 284)
        other = {**laid, "nodes": [{"id": "x9", "s": "0||out|in", "n": [10, 20, 200.5, 80]}]}
        s, r = self.req("PUT", f"/api/flows/{q}/routes", other)
        self.assertEqual((s, r["code"]), (409, "OTHER_FLOW"))
        self.assertEqual(self.req("GET", f"/api/flows/{q}/routes")[1], {"laid": laid})

        # the team: not open → not there; open → everyone draws them, only "edit" keeps them
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/routes", headers=view)[0], 404)
        self.assertEqual(self.req("PUT", f"/api/team/flows/{q}/routes", laid, edit)[0], 404)
        self.assertEqual(self.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/routes", headers=view), (200, {"laid": laid}))
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/routes", headers=far)[0], 401, "no key, nothing")
        moved = {**laid, "nodes": [{"id": "b1", "s": "0||out|in", "n": [90, 20, 200.5, 80]}]}
        self.assertEqual(self.req("PUT", f"/api/team/flows/{q}/routes", moved, view)[0], 403, "view only: no")
        self.assertEqual(self.req("GET", f"/api/flows/{q}/routes")[1], {"laid": laid})
        self.assertEqual(self.req("PUT", f"/api/team/flows/{q}/routes", other, edit)[1]["code"], "OTHER_FLOW")
        s, r = self.req("PUT", f"/api/team/flows/{q}/routes", moved, edit)
        self.assertEqual(s, 200, r)
        self.assertEqual(self.req("GET", f"/api/flows/{q}/routes")[1], {"laid": moved})

    def test_92_a_member_makes_a_new_factory(self):  # (runs after test_1, which counts the projects)
        """+ โรงงานใหม่ from the team web (owner 10 Nov 2026: "ลูกทีมฉันไม่สามารถ new โรงงานใหม่ได้"): a member who
        may edit and run makes one (empty or a copy of a flow open to the team); it is open to the team at once and
        the owner sees who made it. View-only members, names taken and closed flows are refused."""
        far = {"X-Forwarded-For": "203.0.113.50"}
        keys = {}
        for who, role in (("ต้น", "edit"), ("ดู", "view")):
            s, m = self.req("POST", "/api/members/request", {"name": who}, far)
            keys[who] = {**far, "X-Member-Key": m["key"]}
            self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})
        edit, view = keys["ต้น"], keys["ดู"]

        self.assertEqual(self.req("POST", "/api/team/flows", {"name": "ของดู"}, view)[0], 403, "view only: no")
        s, r = self.req("POST", "/api/team/flows", {"name": "โรงงานของต้น"}, edit)
        self.assertEqual((s, r.get("name"), r.get("by")), (200, "โรงงานของต้น", "ต้น"), r)
        self.assertNotIn("path", r, "nothing about the owner's folders")
        names = [f["name"] for f in self.req("GET", "/api/team/flows", headers=view)[1]["flows"]]
        self.assertIn("โรงงานของต้น", names, "open to the team at once: everyone sees it")
        q = urllib.parse.quote("โรงงานของต้น")
        s, pkg = self.req("GET", f"/api/team/flows/{q}", headers=edit)
        self.assertEqual((s, pkg["flow"]["nodes"]), (200, []), "an empty flow")
        row = next(p for p in self.req("GET", "/api/projects/overview")[1]["projects"] if p["name"] == "โรงงานของต้น")
        self.assertEqual((row["team"], row["made_by"]), (True, "ต้น"))

        # a copy of a flow open to the team keeps its boxes
        f = self.flow("โรงงานของต้น")
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        s, r = self.req("POST", "/api/team/flows", {"name": "สำเนาของต้น", "copy_from": "โรงงานของต้น"}, edit)
        self.assertEqual(s, 200, r)
        s, pkg = self.req("GET", f"/api/team/flows/{urllib.parse.quote('สำเนาของต้น')}", headers=edit)
        self.assertEqual([n["id"] for n in pkg["flow"]["nodes"]], [n["id"] for n in f["nodes"]])

        # refused: a name taken (without the owner's folder in the message), a bad name, a closed flow to copy
        s, r = self.req("POST", "/api/team/flows", {"name": "โรงงานของต้น"}, edit)
        self.assertEqual(s, 409, r)
        self.assertNotIn(":\\", json.dumps(r, ensure_ascii=False))
        self.assertNotIn("/tmp", json.dumps(r, ensure_ascii=False))
        self.assertEqual(self.req("POST", "/api/team/flows", {"name": "../หนี"}, edit)[0], 400)
        self.req("POST", "/api/projects", {"name": "ลับของหัวหน้า"})
        self.assertEqual(self.req("POST", "/api/team/flows", {"name": "แอบคัดลอก", "copy_from": "ลับของหัวหน้า"}, edit)[0], 404)
        self.assertNotIn("แอบคัดลอก", [p["name"] for p in self.req("GET", "/api/projects")[1]["projects"]])

    def test_93_a_member_renames_a_factory_open_to_the_team(self):  # (runs after test_1, which counts the projects)
        """✏️ from the team web (owner 16 Nov 2026, phase 7 item 84: "อยากให้ทีมสามารถเปลี่ยนชื่อโรงงานได้ … ทุกคนในทีม
        รวมเรา จะเห็นชื่อเปลี่ยนไป"): a member who may edit and run renames a factory open to the team; everyone sees
        the new name, whoever asks for the old one is told where it went, other factories' pipes to it follow, the
        history says who. View-only members, closed flows, names taken and a factory that runs are refused."""
        from anvil import store
        far = {"X-Forwarded-For": "203.0.113.60"}
        keys = {}
        for who, role in (("ฝน", "edit"), ("ดูเฉยๆ", "view")):
            s, m = self.req("POST", "/api/members/request", {"name": who}, far)
            keys[who] = {**far, "X-Member-Key": m["key"]}
            self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})
        edit, view = keys["ฝน"], keys["ดูเฉยๆ"]
        for name in ("ชื่อเก่าของทีม", "ส่งให้ชื่อเก่า", "ลับไม่ให้ทีม"):
            self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote('ชื่อเก่าของทีม')}", self.flow("ชื่อเก่าของทีม"))[0], 200)
        sender = {"schema": "anvil-flow/1", "name": "ส่งให้ชื่อเก่า", "nodes": [
            {"id": "g1", "kind": "gate", "label": "ส่งต่อ", "x": 400, "y": 0,
             "gate": {"type": "send", "factory": "ชื่อเก่าของทีม", "inbox": "in1"}}], "edges": []}
        self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote('ส่งให้ชื่อเก่า')}", sender)[0], 200)
        q = urllib.parse.quote("ชื่อเก่าของทีม")
        self.req("POST", f"/api/projects/{q}/team", {"open": True})

        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/rename", {"new_name": "x"}, view)[0], 403, "view only: no")
        self.assertEqual(self.req("POST", f"/api/team/flows/{urllib.parse.quote('ลับไม่ให้ทีม')}/rename",
                                  {"new_name": "เห็นแล้ว"}, edit)[0], 404, "not open to the team: not theirs to rename")
        s, r = self.req("POST", f"/api/team/flows/{q}/rename", {"new_name": "ลับไม่ให้ทีม"}, edit)
        self.assertEqual(s, 409, r)
        self.assertNotIn(":\\", json.dumps(r, ensure_ascii=False), "nothing about the owner's folders")
        job = store.for_flow(self.db, "ชื่อเก่าของทีม").jobs.insert_one({"_id": "job_rename_test", "status": "READY"})
        s, r = self.req("POST", f"/api/team/flows/{q}/rename", {"new_name": "ชื่อใหม่ของทีม"}, edit)
        self.assertEqual((s, r.get("code")), (409, "RUNNING"), r)
        store.for_flow(self.db, "ชื่อเก่าของทีม").jobs.delete_one({"_id": job.inserted_id})

        s, r = self.req("POST", f"/api/team/flows/{q}/rename", {"new_name": "ชื่อใหม่ของทีม"}, edit)
        self.assertEqual((s, r.get("name"), r.get("by"), r.get("senders")), (200, "ชื่อใหม่ของทีม", "ฝน", ["ส่งให้ชื่อเก่า"]), r)
        self.assertNotIn("path", r)
        # everyone sees the new name: the team, and the owner (the folder keeps its name)
        self.assertIn("ชื่อใหม่ของทีม", [f["name"] for f in self.req("GET", "/api/team/flows", headers=view)[1]["flows"]])
        row = next(p for p in self.req("GET", "/api/projects")[1]["projects"] if p["name"] == "ชื่อใหม่ของทีม")
        self.assertTrue(row["path"].endswith("ชื่อเก่าของทีม"), row)
        self.assertNotIn("ชื่อเก่าของทีม", [p["name"] for p in self.req("GET", "/api/projects")[1]["projects"]])
        # the old name says where it went (an editor still open on it follows)
        s, r = self.req("GET", f"/api/team/flows/{q}", headers=view)
        self.assertEqual((s, r.get("code"), (r.get("issues") or {}).get("new_name")), (404, "RENAMED", "ชื่อใหม่ของทีม"), r)
        self.assertIn("(โดย ฝน)", r["detail"])
        s, r = self.req("PUT", f"/api/flows/{q}", self.flow("ชื่อเก่าของทีม"))
        self.assertEqual((s, r.get("code")), (409, "RENAMED"), "no stray file under the old name")
        # the pipe of the other factory points at the new name; the history says who did both
        got = self.req("GET", f"/api/flows/{urllib.parse.quote('ส่งให้ชื่อเก่า')}")[1]
        self.assertEqual(next(n for n in got["nodes"] if n["id"] == "g1")["gate"]["factory"], "ชื่อใหม่ของทีม")
        q2 = urllib.parse.quote("ชื่อใหม่ของทีม")
        self.assertIn("เปลี่ยนชื่อโรงงาน ชื่อเก่าของทีม → ชื่อใหม่ของทีม", json.dumps(self.req("GET", f"/api/projects/{q2}/edits")[1], ensure_ascii=False))
        self.assertIn("ฝน", json.dumps(self.req("GET", f"/api/projects/{q2}/edits")[1], ensure_ascii=False))
        self.assertIn("ปลายทางเปลี่ยนชื่อ", json.dumps(self.req("GET", f"/api/projects/{urllib.parse.quote('ส่งให้ชื่อเก่า')}/edits")[1],
                                                         ensure_ascii=False))
        # another factory given the old name has it for itself: the old name no longer points at the renamed one
        s, r = self.req("POST", f"/api/projects/{urllib.parse.quote('ลับไม่ให้ทีม')}/rename", {"new_name": "ชื่อเก่าของทีม", "folder": False})
        self.assertEqual(s, 200, r)
        s, r = self.req("GET", f"/api/team/flows/{q}", headers=view)
        self.assertEqual((s, r.get("code")), (404, "NOT_SHARED"), r)

    def test_92b_the_view_only_link(self):  # (runs after test_1, which counts the projects)
        """Owner 13 Nov 2026 (phase 7 item 76): "เขาแค่อยากดูโรงงาน แต่ไม่ได้อยากแก้ไขหรือรันอะไร มันควรมีโหมดดูอย่างเดียว
        นะ แบบที่ไม่ต้องลงทะเบียนอะ": a link with a key, no request, no approval; sees what a view-only member sees,
        every flow opened to the team; never edits, runs or gets an installer; a new link or "off" stops it at once."""
        far = {"X-Forwarded-For": "203.0.113.55"}
        for name, open_ in (("ให้ผู้ชมดู", True), ("ลับจากผู้ชม", False)):
            self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
            self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote(name)}", self.flow(name))[0], 200)
            if open_:
                self.req("POST", f"/api/projects/{urllib.parse.quote(name)}/team", {"open": True})
        self.assertEqual(self.req("GET", "/api/view-link")[1], {"on": False})
        self.assertEqual(self.req("POST", "/api/view-link", {"action": "new"}, far)[0], 403, "only the owner makes one")
        s, v = self.req("POST", "/api/view-link", {"action": "new"})
        self.assertTrue(s == 200 and v["on"] and v["key"].startswith("mk_"), v)
        self.assertEqual(self.req("GET", "/api/view-link")[1]["key"], v["key"], "the owner copies it again later")
        key = {**far, "X-Member-Key": v["key"]}
        s, me = self.req("GET", "/api/members/me", headers=key)
        self.assertEqual((s, me["status"], me["role"], me.get("guest")), (200, "approved", "view", True), me)
        names = [f["name"] for f in self.req("GET", "/api/team/flows", headers=key)[1]["flows"]]
        self.assertIn("ให้ผู้ชมดู", names)
        self.assertNotIn("ลับจากผู้ชม", names)
        q = urllib.parse.quote("ให้ผู้ชมดู")
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}", headers=key)[0], 200)
        self.assertEqual(self.req("GET", f"/api/team/flows/{urllib.parse.quote('ลับจากผู้ชม')}", headers=key)[0], 404)
        # looks only
        self.assertEqual(self.req("POST", "/api/team/flows", {"name": "ผู้ชมสร้าง"}, key)[0], 403)
        self.assertEqual(self.req("POST", "/api/team/runs", {"version_id": "x", "inputs": []}, key)[0], 403)
        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/notes", {"name": "n", "text": "t"}, key)[0], 403)
        self.assertEqual(self.req("POST", "/api/members/installer", {"server": self.url, "os": "windows", "sheet": False}, key)[0], 403, "no machine")
        self.assertNotIn(v["key"], json.dumps(self.req("GET", "/api/members")[1]), "not in the members list")
        self.assertIsNotNone(self.req("GET", "/api/view-link")[1]["last_seen"], "the owner sees someone looked")
        # a new link: the old one stops at once
        s, v2 = self.req("POST", "/api/view-link", {"action": "new"})
        self.assertNotEqual(v2["key"], v["key"])
        self.assertEqual(self.req("GET", "/api/team/flows", headers=key)[0], 401)
        key2 = {**far, "X-Member-Key": v2["key"]}
        self.assertEqual(self.req("GET", "/api/team/flows", headers=key2)[0], 200)
        # off: nothing at all
        self.assertEqual(self.req("POST", "/api/view-link", {"action": "off"})[1], {"on": False})
        self.assertEqual(self.req("GET", "/api/team/flows", headers=key2)[0], 401)

    # POSTs a view-only key may make: they read, or touch only the viewer's own things, never the owner's factory
    VIEW_MAY_POST = {
        "/api/team/live/{name}/sync",          # editing together: a viewer gets the others' changes; its own are dropped (edit=False)
        "/api/team/flows/{name}/open",         # opening a flow = reading it (the body says what the browser has)
        "/api/team/flows/{name}/agents/full",  # 📚 reads the settings of Agents of the factory's library (item 203)
        "/api/team/flows/{name}/stock/as-drawn",  # reads what waits at the boxes as the page draws them
        "/api/team/read-test/{run_id}/cancel",    # the member's own read test only
    }

    def test_92h_the_view_only_link_reads_the_panel_never_writes(self):  # (runs after test_1, which counts the projects)
        """Owner 17 Nov 2026: "ลิ้ง ดูอย่างเดียว มันดูอย่างเดียวเกินไป มันกดดูแผงควบคุม agent ไม่ได้ ... อยากให้มันกดดูได้
        กดดาวโหลด agent.md ได้ แค่ห้ามเปลี่ยนเซท": the 👁 link gets a box's AGENTS.md and both panel files (so the panel
        opens read only on the team web), and every call of the team that changes something still refuses it."""
        import base64
        import re
        name = "แผงให้ผู้ชมดู"
        q = urllib.parse.quote(name)
        controls = json.dumps({"schema": "anvil-panel/1", "controls": [
            {"id": "tone", "name": "น้ำเสียง", "type": "switch", "default": True, "text_on": "สุภาพ", "text_off": ""}]}).encode()
        values = json.dumps({"schema": "anvil-panel-values/1", "values": {"tone": False}}).encode()
        panel = {"controls": put(self.db, controls), "values": put(self.db, values), "count": 1, "preset": None}
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        f = self.flow(name, "# งาน\nเขียนข่าวสั้น\n")
        f["nodes"][0]["executor"]["panel"] = panel
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        s, v = self.req("POST", "/api/view-link", {"action": "new"})
        self.assertEqual(s, 200, v)
        self.addCleanup(self.req, "POST", "/api/view-link", {"action": "off"})
        key = {"X-Forwarded-For": "203.0.113.77", "X-Member-Key": v["key"]}
        # reads: the box with its AGENTS.md and panel, the panel's two files, the Main group
        s, pkg = self.req("GET", f"/api/team/flows/{q}", headers=key)
        self.assertEqual(s, 200, pkg)
        box = next(n for n in pkg["flow"]["nodes"] if n["id"] == "b1")
        self.assertIn("เขียนข่าวสั้น", box["executor"]["agents_md"])
        self.assertEqual(box["executor"]["panel"]["controls"]["sha256"], panel["controls"]["sha256"])
        for ref in (panel["controls"], panel["values"]):
            self.assertIn(ref["sha256"], pkg["blobs"], "the panel's files come with the flow")
            self.assertEqual(sha(base64.b64decode(pkg["blobs"][ref["sha256"]])), ref["sha256"])
        self.assertEqual(self.req("GET", "/api/team/panel-main", headers=key)[0], 200)
        # writes: every POST / PUT / DELETE of the team the Server has, found in its source (a new one is checked too)
        src = (SERVER_DIR / "anvil" / "api.py").read_text("utf-8")
        routes = re.findall(r'@app\.(post|put|delete)\("(/api/team/[^"]+)"', src)
        self.assertGreater(len(routes), 20, "found the team's calls")
        admin = set(re.findall(r'@app\.(?:post|put|delete)\("(/api/team/[^"]+)"[^\n]*\n(?:async )?def [^\n]*require_member_admin\)', src))
        self.assertTrue(self.VIEW_MAY_POST <= {p for _, p in routes}, "the list of reads is up to date")
        fill = {"name": q, "n": "1", "point": "x", "nid": "x", "pid": "x", "box": "b1", "run_id": "r_x", "action": "cancel",
                "cid": "x", "digest": sha(b"x"), "aid": "ag_x1234567", "gid": "g1", "gate": "g1", "held": "h1"}
        refused = []
        for method, path in routes:
            if path in self.VIEW_MAY_POST:
                continue
            url = re.sub(r"\{(\w+)\}", lambda m: fill[m.group(1)], path)
            s, r = self.req(method.upper(), url, {}, key)
            if path.startswith("/api/team/tool/") and path != "/api/team/tool/ticket":
                # 🧰 the AI tool's calls take no member key at all (item 189): the view link is refused before anything
                self.assertIn(s, (401, 422, 426), f"{method.upper()} {path}: {r}")
                continue
            # 🛡 the calls only a แอดมิน may make say that instead (28 Nov 2026: ▶ on picked machines, 🔗 links)
            code = "MEMBER_NOT_ADMIN" if path in admin else "MEMBER_VIEW_ONLY"
            self.assertEqual((s, (r or {}).get("code")), (403, code), f"{method.upper()} {path}: {r}")
            refused.append(path)
        self.assertGreater(len(refused), 20)
        self.assertTrue({"/api/team/flows/{name}/agents", "/api/team/flows/{name}/agents/delete", "/api/team/flows/{name}/agents/take"} <= set(refused),
                        "the view link changes nothing of a factory's library (item 203)")
        # nothing changed: the box's panel is as it was
        s, pkg2 = self.req("GET", f"/api/team/flows/{q}", headers=key)
        self.assertEqual(next(n for n in pkg2["flow"]["nodes"] if n["id"] == "b1")["executor"]["panel"], box["executor"]["panel"])

    def test_93_one_page_cannot_wipe_a_flow_edited_together(self):  # (runs after test_1, which counts the projects)
        """10 Nov 2026: a member's page opened a new empty factory and, leaving the news factory, sent "delete every
        box" to it. One request taking away nearly the whole flow is refused (everything stays, the page is told);
        deleting a part still works."""
        name = "กันผังหาย"
        q = urllib.parse.quote(name)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        f = self.flow(name)
        for i in range(2, 9):
            f["nodes"].append(agent_box(f"b{i}", f"{i} กล่อง", {"type": "none"}))
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        far = {"X-Forwarded-For": "203.0.113.60"}
        s, m = self.req("POST", "/api/members/request", {"name": "บิ๊ก"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        sync = lambda **b: self.req("POST", f"/api/team/live/{q}/sync", {"cid": "big1", **IDLE, **b}, key)  # noqa: E731
        s, j = sync()
        self.assertEqual(s, 200, j)
        ids = [n["id"] for n in j["doc"]["nodes"]]
        self.assertEqual(len(ids), 8)

        s, r = sync(epoch=j["epoch"], since=j["rev"], ops=[{"k": "node", "id": i, "del": True} for i in ids])
        self.assertEqual(s, 200, r)
        self.assertEqual(sorted(x["id"] for x in r["fix"]), sorted(ids), "every delete is sent back")
        self.assertIn("กันผังหาย", r["fix"][0]["why"])
        s, again = self.req("POST", f"/api/team/live/{q}/sync", {"cid": "other", **IDLE}, key)
        self.assertEqual(len(again["doc"]["nodes"]), 8, "nothing was taken away")

        s, r = sync(epoch=r["epoch"], since=r["rev"], ops=[{"k": "node", "id": i, "del": True} for i in ids[:3]])
        self.assertEqual(r["fix"], [], "a part may be deleted")
        s, again = self.req("POST", f"/api/team/live/{q}/sync", {"cid": "other2", **IDLE}, key)
        self.assertEqual(len(again["doc"]["nodes"]), 5)
        self.req("POST", f"/api/projects/{q}/team", {"open": False})

    def test_93b_the_owner_sends_a_page_out_of_a_flow(self):  # (runs after test_1, which counts the projects)
        """🚪 kick (owner 26 Nov 2026: the owner's scripts send out whoever has a flow open instead of waiting): the
        page is out of the room at once, its next syncs (and the member's new tabs) get 409 with why, which the
        editor already takes as "เลิกแก้ร่วมกันแล้ว"; the owner's other pages stay; members cannot kick."""
        name = "ผังเตะออก"
        q = urllib.parse.quote(name)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        far = {"X-Forwarded-For": "203.0.113.61"}
        s, m = self.req("POST", "/api/members/request", {"name": "บิ๊กเตะ"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        s, j = self.req("POST", f"/api/team/live/{q}/sync", {"cid": "kick-big1", **IDLE, "want": ["b1"]}, key)
        self.assertEqual(s, 200, j)
        self.assertEqual(self.req("POST", f"/api/live/{q}/sync", {"cid": "kick-boss1", **IDLE})[0], 200)
        self.assertEqual(self.req("POST", f"/api/live/{q}/sync", {"cid": "kick-boss2", **IDLE})[0], 200)

        for bad in ({"cid": "kick-big1"}, {"cid": "kick-big1", "minutes": 0}, {"cid": "kick-big1", "minutes": 31},
                    {"cid": "kick-big1", "minutes": "5"}, {"cid": "", "minutes": 5}):
            self.assertEqual(self.req("POST", f"/api/live/{q}/kick", bad)[0], 422, bad)
        s, r = self.req("POST", f"/api/live/{q}/kick", {"cid": "nobody", "minutes": 5})
        self.assertEqual((s, r["code"]), (404, "LIVE_NOT_HERE"))
        self.assertNotEqual(self.req("POST", f"/api/live/{q}/kick", {"cid": "kick-boss1", "minutes": 5}, key)[0], 200,
                            "a member cannot send anyone out")

        s, r = self.req("POST", f"/api/live/{q}/kick", {"cid": "kick-big1", "minutes": 5})
        self.assertEqual(s, 200, r)
        self.assertEqual((r["sent_out"], r["pages"]), (["บิ๊กเตะ"], 1))
        s, r = self.req("POST", f"/api/live/{q}/sync", {"cid": "kick-boss1", **IDLE})
        self.assertEqual(sorted(p["cid"] for p in r["people"]), ["kick-boss1", "kick-boss2"], "out of the room at once")
        self.assertFalse(any(lk.get("cid") == "kick-big1" for lk in r["locks"]), "its locks let go")
        for cid in ("kick-big1", "kick-big2"):  # the same page, and a new tab of the same member
            s, r = self.req("POST", f"/api/team/live/{q}/sync", {"cid": cid, **IDLE, "ops": [{"k": "node", "id": "x9", "new": True,
                                                                                               "set": {"kind": "box"}, "unset": []}]}, key)
            self.assertEqual((s, r["code"]), (409, "LIVE_SENT_OUT"), cid)
            self.assertIn("หัวหน้าให้ออกจากผังนี้ชั่วคราว 5 นาที", r["detail"])
        s, r = self.req("POST", f"/api/live/{q}/sync", {"cid": "kick-boss1", **IDLE})
        self.assertNotIn("x9", [n["id"] for n in r["doc"]["nodes"]] if r.get("doc") else [], "what it sent did not go in")

        s, r = self.req("POST", f"/api/live/{q}/kick", {"cid": "kick-boss2", "minutes": 1})
        self.assertEqual((s, r["sent_out"]), (200, ["หัวหน้า"]))
        self.assertEqual(self.req("POST", f"/api/live/{q}/sync", {"cid": "kick-boss2", **IDLE})[0], 409)
        self.assertEqual(self.req("POST", f"/api/live/{q}/sync", {"cid": "kick-boss1", **IDLE})[0], 200, "the owner's other page stays")
        self.req("POST", f"/api/projects/{q}/team", {"open": False})

    def test_94_the_owner_deletes_a_factory(self):  # (runs after test_1, which counts the projects)
        """🗑 ลบโรงงาน (owner 10 Nov 2026): asked first with what it takes away; members cannot; the folder goes to the
        trash (kept, put back from there); off the list, closed to the team; a new factory of that name starts empty."""
        from anvil import store
        name = "โรงงานจะลบ"
        q = urllib.parse.quote(name)
        s, r = self.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        folder = Path(r["path"])
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name))[0], 200)
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        s, n = self.req("POST", f"/api/flows/{q}/notes", {"name": "จดไว้", "text": "- [ ] ข้อ 1"})
        self.assertEqual(s, 200, n)
        # another factory sends to it
        other = "ส่งไปที่จะลบ"
        self.assertEqual(self.req("POST", "/api/projects", {"name": other})[0], 200)
        f2 = self.flow(other)
        f2["nodes"].append({"id": "s1", "kind": "gate", "label": "ส่ง", "x": 400, "y": 0,
                            "gate": {"type": "send", "factory": name, "inbox": "in1"}})
        self.assertEqual(self.req("PUT", f"/api/flows/{urllib.parse.quote(other)}", f2)[0], 200)

        far = {"X-Forwarded-For": "203.0.113.70"}
        s, m = self.req("POST", "/api/members/request", {"name": "ลบไม่ได้"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        self.assertEqual(self.req("POST", f"/api/projects/{q}/delete", {"dry": False}, key)[0], 403, "the owner's only")

        s, info = self.req("POST", f"/api/projects/{q}/delete", {"dry": True})
        self.assertEqual(s, 200, info)
        self.assertEqual((info["running"], info["notes"], info["team"], info["senders"]), (0, 1, True, [other]))
        self.assertTrue(folder.is_dir(), "a question takes nothing away")
        self.assertIsNotNone(store.for_flow(self.db, name, create=False))

        s, r = self.req("POST", f"/api/projects/{q}/delete", {"dry": False})
        self.assertEqual(s, 200, r)
        self.assertFalse(folder.exists())
        trashed = Path(r["trash"])
        self.assertTrue((trashed / "ผัง.anvil.json").is_file(), "the folder is kept in the trash")
        names = [p["name"] for p in self.req("GET", "/api/projects")[1]["projects"]]
        self.assertNotIn(name, names)
        self.assertIn(other, names)
        self.assertNotIn(name, [f["name"] for f in self.req("GET", "/api/team/flows", headers=key)[1]["flows"]])
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}", headers=key)[0], 404)
        store.forget_cache()
        self.assertIsNone(store.for_flow(self.db, name, create=False), "the database is off the name")
        self.assertEqual(self.req("POST", f"/api/projects/{q}/delete", {"dry": False})[0], 404)

        # phase 7 item 184: no factory any more. Nothing walks it or finds it by key, so once its database is dropped
        # (as the owner did on 19 Nov 2026) nothing makes it again, not even a Server start (the indexes, once each)
        gone = [d for d in store.central(self.db)[store.REGISTRY].find({"deleted_at": {"$exists": True}})
                if d["name"].startswith(f"{name} · ลบแล้ว ")]
        self.assertEqual(len(gone), 1, gone)
        key, db_of = gone[0]["_id"], gone[0]["db"]
        self.assertNotIn(key, [f.key for f in store.all_factories(self.db)])
        self.assertIsNone(store.by_key(self.db, key))
        self.db.client.drop_database(db_of)
        store.forget_cache()
        store._indexed.clear()  # what a Server start forgets
        store.all_factories(self.db)
        store.busy_factories(self.db)
        self.assertEqual(self.req("GET", "/api/runs")[0], 200)  # the Server walks every factory too
        # phase 8 item 280: nor by its own name in the registry (a script walked every row, the deleted ones too)
        self.assertIsNone(store.for_flow(self.db, gone[0]["name"], create=False))
        with self.assertRaises(ValueError):
            store.for_flow(self.db, gone[0]["name"])
        self.assertNotIn(db_of, self.db.client.list_database_names(), "made again")

        # the same name again: a new, empty factory (no Notes of the old one)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        self.assertEqual(self.req("GET", f"/api/flows/{q}/notes")[1]["notes"], [])

    def test_95_saving_while_edited_together_does_not_freeze_the_server(self):  # (runs after test_1)
        """Phase 7 item 103 (17 Nov 2026: every page and ▶ รัน hung): the owner's save held the project lock and
        asked the room, while the room held its own lock and wanted the project lock. Saves and room syncs at
        the same time must all come back, and the Server still answers after."""
        import threading
        name = "บันทึกระหว่างแก้ร่วม"
        q = urllib.parse.quote(name)
        s, r = self.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name))[0], 200)
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        self.assertEqual(self.req("POST", f"/api/live/{q}/sync", {"cid": "boss1", **IDLE})[0], 200)
        stuck: list[str] = []

        def saves():
            for i in range(60):
                try:
                    self.req("PUT", f"/api/flows/{q}", self.flow(name, f"# รอบ {i}\n"))
                except Exception as e:  # noqa: BLE001
                    stuck.append(f"save {i}: {e!r}")
                    return

        def syncs(cid):
            for i in range(120):
                try:
                    self.req("POST", f"/api/live/{q}/sync", {"cid": cid, **IDLE})
                except Exception as e:  # noqa: BLE001
                    stuck.append(f"sync {cid} {i}: {e!r}")
                    return

        ts = [threading.Thread(target=saves), threading.Thread(target=saves), threading.Thread(target=syncs, args=("a",)),
              threading.Thread(target=syncs, args=("b",))]
        for t in ts:
            t.start()
        for t in ts:
            t.join(120)
        self.assertEqual(stuck, [])
        self.assertFalse(any(t.is_alive() for t in ts), "a save or a sync never came back")
        self.assertEqual(self.req("GET", "/api/health")[0], 200)

    def test_96_134a_a_wrong_or_missing_value_does_nothing(self):  # (named 9x: runs after test_1, which counts the projects)
        """Phase 7 item 134 (owner 17 Nov 2026: "ออกแบบ API ให้ใช้ผิดได้ยาก"): bodies that were read by hand did the big
        thing when a value was left out or mistyped. Each is now refused with a Thai line, and nothing happens."""
        name = "ค่าผิดไม่ทำอะไร"
        q = urllib.parse.quote(name)
        s, r = self.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        folder = Path(r["path"])
        controls = put(self.db, b'{"controls": []}')
        values = put(self.db, b'{"values": {"a": 1}}')
        f = self.flow(name, "# เดิม\n")
        f["nodes"][0]["executor"]["panel"] = {"controls": controls, "values": values, "count": 0}
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        point = self.req("GET", f"/api/projects/{q}/edits")[1]["points"][0]["id"]
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name, "# ใหม่\n") | {"nodes": [
            {**f["nodes"][0], "executor": {**f["nodes"][0]["executor"], "agents_md": "# ใหม่\n"}}]})[0], 200)
        self.assertEqual(self.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        far = {"X-Forwarded-For": "203.0.113.128"}
        s, m = self.req("POST", "/api/members/request", {"name": "ค่าผิด"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        agents_md = folder / "กล่อง" / "01-คัดประเด็น" / "AGENTS.md"

        def refused(method, path, body, headers=None, where=""):
            s, r = self.req(method, path, body, headers)
            self.assertEqual((s, (r or {}).get("code")), (422, "BAD_REQUEST"), f"{path} {body}: {r}")
            self.assertTrue(r["detail"].startswith("ค่าที่ส่งมาไม่ถูก"), r)
            self.assertIn(where, r["detail"])

        # 🗑 an empty body was the real delete; the text "false" too
        refused("POST", f"/api/projects/{q}/delete", {}, where="dry: ต้องระบุ")
        refused("POST", f"/api/projects/{q}/delete", {"dry": "false"}, where="dry: ต้องเป็น true หรือ false")
        self.assertTrue((folder / "ผัง.anvil.json").is_file(), "the factory is still there")
        self.assertIn(name, [p["name"] for p in self.req("GET", "/api/projects")[1]["projects"]])
        # ↩ an empty body went back (the owner's and the team web's)
        refused("POST", f"/api/projects/{q}/edits/{point}/restore", {}, where="dry")
        refused("POST", f"/api/team/flows/{q}/edits/{point}/restore", {}, key, where="dry")
        self.assertEqual(agents_md.read_text("utf-8"), "# ใหม่\n", "not gone back")
        # 🎛 a panel left out was "remove the panel"
        refused("POST", f"/api/projects/{q}/panel", {"box": "b1"}, where="panel: ต้องระบุ")
        self.assertEqual(pj.read_doc(folder)["nodes"][0]["executor"]["panel"]["values"]["sha256"], values["sha256"])
        # 👥 / ✏️ the text "false" was true
        refused("POST", f"/api/projects/{q}/team", {"open": "false"}, where="open")
        refused("POST", f"/api/projects/{q}/team", {}, where="open: ต้องระบุ")
        self.assertTrue(self.req("GET", f"/api/projects/{q}/stamp")[1]["team"], "still open to the team")
        refused("POST", f"/api/projects/{q}/rename", {"new_name": "ชื่อใหม่ค่าผิด", "folder": "false"}, where="folder")
        self.assertTrue(folder.is_dir())
        self.assertIn(name, [p["name"] for p in self.req("GET", "/api/projects")[1]["projects"]], "not renamed")
        # ✍ editing together: a string is not a list of ids, "ขอแก้แทน" is the owner's, since is a number
        refused("POST", f"/api/live/{q}/sync", {"cid": "boss1", **IDLE, "selected": "b1"}, where="selected")
        refused("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE, "takeover": "b1"}, key, where="takeover")
        refused("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE, "epoch": "x", "since": True}, key, where="since")
        refused("POST", f"/api/team/live/{q}/sync", {"cid": "t1"}, key, where="ops: ต้องระบุ")
        # 📚 ลบ in a factory's library (item 203): which ones is always said, "all" is no list, the text "true" no undo
        s, ag = self.req("POST", self.lib(name), {"name": "ของค่าผิด", "def": {"type": "agent", "provider": "codex", "agents_md": "# x"}})
        self.assertEqual(s, 200, ag)
        refused("POST", self.lib(name, "/delete"), {}, where="ids: ต้องระบุ")
        refused("POST", self.lib(name, "/delete"), {"all": True}, where="all")
        refused("POST", self.lib(name, "/restore"), {"undo": "true"}, where="undo")
        refused("POST", self.lib(name, "/take"), {"ids": [ag["id"]]}, where="from")
        refused("POST", self.lib(name, "/regroup"), {"ids": [ag["id"]]}, where="category: ต้องระบุ")
        self.assertEqual([a["id"] for a in self.req("GET", self.lib(name))[1]["agents"]], [ag["id"]], "nothing deleted")
        # 📂 opening: new_name goes with mode new only; 📝 a Note saved with nothing to save
        refused("POST", "/api/projects/open", {"path": str(folder), "new_name": "อื่น"}, where="new_name")
        refused("PUT", f"/api/flows/{q}/notes/nt_x", {}, where="name")
        # a flow that is not a flow at all
        refused("PUT", f"/api/flows/{q}", {"nodes": []}, where="schema: ต้องระบุ")
        refused("POST", "/api/compile", {"schema": "anvil-flow/1", "nodes": "x", "edges": []}, where="nodes: ต้องเป็นรายการ")
        self.assertEqual(agents_md.read_text("utf-8"), "# ใหม่\n")
        self.req("POST", f"/api/projects/{q}/team", {"open": False})

    def test_97_164_the_owner_groups_projects(self):  # (named 9x: runs after test_1, which counts the projects)
        """🗂 Phase 7 item 164 (owner 19 Nov 2026: "โรงงานA -part1 xxx -part2 yyy … ถ้าคลิกที่โรงงาน A มันจะ ขยาย/ย่อ
        part ได้"): the owner saves the whole layout at once; the left tab's list says it in order. A wrong layout is
        refused with a Thai line and changes nothing. A rename keeps the project in its place, a removal takes it out.
        The team sees only what is opened to it, and cannot arrange."""
        names = ["กลุ่ม97 - Part1", "กลุ่ม97 - Part2", "กลุ่ม97 - Part3", "เดี่ยว97"]
        for n in names:
            self.assertEqual(self.req("POST", "/api/projects", {"name": n})[0], 200)
        layout = {"groups": [{"name": "กลุ่ม97", "projects": ["กลุ่ม97 - Part2", "กลุ่ม97 - Part1", "กลุ่ม97 - Part3"]},
                             {"name": "ว่าง97", "projects": []}]}
        s, r = self.req("POST", "/api/projects/groups", layout)
        self.assertEqual(s, 200, r)
        ov = self.req("GET", "/api/projects/overview")[1]
        self.assertEqual(ov["groups"], layout["groups"], "in the owner's order, the empty group kept")

        def refused(body, status=422):
            s, r = self.req("POST", "/api/projects/groups", body)
            self.assertEqual(s, status, f"{body}: {r}")
            self.assertRegex(r["detail"], "[ก-๙]", r)
            self.assertEqual(self.req("GET", "/api/projects/overview")[1]["groups"], layout["groups"], f"{body}: nothing changed")

        refused({})  # an empty body would have wiped every group
        refused({"groups": "ทั้งหมด"})
        refused({"groups": [{"name": "ก", "projects": ["เดี่ยว97"]}, {"name": "ข", "projects": ["เดี่ยว97"]}]})
        refused({"groups": [{"name": "ซ้ำ", "projects": []}, {"name": "ซ้ำ ", "projects": []}]})
        refused({"groups": [{"name": "ไม่มีกลุ่ม", "projects": []}]})
        refused({"groups": [{"name": " ", "projects": []}]})
        refused({"groups": [{"name": "ก", "projects": [], "open": True}]})
        refused({"groups": [{"name": "ก", "projects": ["ไม่มีจริง97"]}]}, 409)

        # ✎ a rename keeps its place; a project taken off the list leaves its group
        q = urllib.parse.quote("กลุ่ม97 - Part1")
        s, r = self.req("POST", f"/api/projects/{q}/rename", {"new_name": "กลุ่ม97 - Part1 ใหม่", "folder": False})
        self.assertEqual(s, 200, r)
        self.req("DELETE", f"/api/projects/{urllib.parse.quote('กลุ่ม97 - Part3')}")
        g = self.req("GET", "/api/projects/overview")[1]["groups"][0]
        self.assertEqual(g, {"name": "กลุ่ม97", "projects": ["กลุ่ม97 - Part2", "กลุ่ม97 - Part1 ใหม่"]})

        # 👥 the team: only what is opened to it, no group left empty, and no arranging
        self.assertEqual(self.req("POST", f"/api/projects/{urllib.parse.quote('กลุ่ม97 - Part2')}/team", {"open": True})[0], 200)
        far = {"X-Forwarded-For": "203.0.113.164"}
        s, m = self.req("POST", "/api/members/request", {"name": "จัดกลุ่ม"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        tg = self.req("GET", "/api/team/overview", headers=key)[1]["groups"]
        self.assertIn({"name": "กลุ่ม97", "projects": ["กลุ่ม97 - Part2"]}, tg)
        self.assertNotIn("ว่าง97", [x["name"] for x in tg])
        self.assertIn(self.req("POST", "/api/projects/groups", {"groups": []}, key)[0], (401, 403))
        self.assertEqual(self.req("POST", "/api/projects/groups", {"groups": []})[0], 200)
        self.assertEqual(self.req("GET", "/api/projects/overview")[1]["groups"], [], "groups [] = no groups at all")

    def test_91_editing_a_flow_together(self):  # (runs after test_1, which counts the projects)
        """Phase 7 item 6: two people in one room see each other's changes in order, locks hold, the folder follows."""
        name = "แก้ร่วมกัน"
        q = urllib.parse.quote(name)
        s, r = self.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        folder = Path(r["path"])
        f = self.flow(name)
        f["nodes"].append(agent_box("b2", "2 เขียน", {"type": "none"}))
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        far = {"X-Forwarded-For": "203.0.113.40"}
        s, m = self.req("POST", "/api/members/request", {"name": "แนน"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        boss = lambda **b: self.req("POST", f"/api/live/{q}/sync", {"cid": "boss1", **IDLE, **b})  # noqa: E731
        nan = lambda **b: self.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan1", **IDLE, **b}, key)  # noqa: E731

        # only a flow opened to the team
        self.assertEqual(boss()[0], 404)
        self.assertEqual(nan()[0], 404)
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        self.assertTrue(self.req("GET", f"/api/projects/{q}/stamp")[1]["team"])

        s, a = boss()
        self.assertEqual(s, 200, a)
        self.assertEqual(sorted(n["id"] for n in a["doc"]["nodes"]), ["b1", "b2"], "joining gives the whole flow")
        s, b = nan()
        self.assertEqual(s, 200, b)
        self.assertEqual({p["name"] for p in b["people"]}, {"หัวหน้า", "แนน"})
        self.assertEqual(len({p["color"] for p in b["people"]}), 2, "each has a colour of their own")
        ea, ra, eb, rb = a["epoch"], a["rev"], b["epoch"], b["rev"]

        # a change reaches the other, not the one who made it
        s, a2 = boss(epoch=ea, since=ra, ops=[{"k": "node", "id": "b1", "set": {"x": 500}}])
        self.assertEqual(a2["ops"], [])
        s, b2 = nan(epoch=eb, since=rb, selected=["b2"])
        self.assertEqual([(o["id"], o["set"]) for o in b2["ops"]], [("b1", {"x": 500})])
        self.assertEqual(b2["ops"][0]["who"], "หัวหน้า")
        rb = b2["rev"]
        # the last one to let go wins, position by position; a new box and a pipe arrive too
        _, x = nan(epoch=eb, since=rb, selected=["b2"], ops=[
            {"k": "node", "id": "n9", "new": True, "set": {"kind": "box", "label": "ใหม่", "x": 1, "y": 2, "executor": {"type": "none"}, "inputs": [], "outputs": []}},
            {"k": "edge", "id": "e9", "v": {"from": {"node": "b1", "port": "out"}, "to": {"node": "b2", "port": "in"}}}])
        rb = x["rev"]
        _, a3 = boss(epoch=ea, since=a2["rev"])
        self.assertEqual({(o["k"], o["id"]) for o in a3["ops"]}, {("node", "n9"), ("edge", "e9")})
        ra = a3["rev"]
        self.assertEqual(next(p for p in a3["people"] if p["name"] == "แนน")["selected"], ["b2"], "who has what selected")

        # a lock: the settings wait, moving does not; deleting does not go through; the holder gets told when taken over
        _, x = nan(epoch=eb, since=rb, want=["b2"])
        rb = x["rev"]
        self.assertEqual([(l["key"], l["name"]) for l in x["locks"]], [("b2", "แนน")])
        _, a4 = boss(epoch=ea, since=ra, ops=[{"k": "node", "id": "b2", "set": {"label": "ทับ"}}, {"k": "node", "id": "b2", "set": {"x": 77}},
                                              {"k": "node", "id": "b2", "del": True}])
        self.assertEqual(len(a4["fix"]), 2, "the label and the delete are refused, the move is not")
        self.assertIn("แนน", a4["fix"][0]["why"])
        self.assertEqual((a4["fix"][1]["v"]["label"], a4["fix"][1]["v"]["x"]), ("2 เขียน", 77))
        ra = a4["rev"]
        _, a5 = boss(epoch=ea, since=ra, takeover="b2", want=["b2"])
        self.assertEqual([(l["key"], l["name"]) for l in a5["locks"]], [("b2", "หัวหน้า")], "the owner may take it over")
        _, x = nan(epoch=eb, since=rb, want=["b2"])
        self.assertEqual([n["key"] for n in x["notes"]], ["b2"])
        rb = x["rev"]
        boss(epoch=ea, since=a5["rev"], want=[])

        # the folder follows by itself, and a file changed by another program comes back in
        deadline = time.time() + 15
        while time.time() < deadline and "n9" not in {n["id"] for n in pj.read_doc(folder)["nodes"]}:
            time.sleep(0.2)
        doc = pj.read_doc(folder)
        self.assertIn("n9", {n["id"] for n in doc["nodes"]})
        self.assertEqual(next(n for n in doc["nodes"] if n["id"] == "b1")["x"], 500)
        self.assertEqual(len(doc["edges"]), 1)
        time.sleep(0.2)
        agents = folder / "กล่อง" / "01-คัดประเด็น" / "AGENTS.md"
        agents.write_text("# แก้ด้วยโปรแกรมอื่น\n", "utf-8")
        deadline = time.time() + 15
        got = []
        while time.time() < deadline and not got:
            _, x = nan(epoch=eb, since=rb)
            rb = x["rev"]
            got = [o for o in x["ops"] if o["id"] == "b1" and "executor" in o.get("set", {})]
            time.sleep(0.3)
        self.assertEqual(got[0]["set"]["executor"]["agents_md"], "# แก้ด้วยโปรแกรมอื่น\n")
        self.assertEqual(got[0]["who"], "โปรแกรมอื่น")

        # an old "since" or another epoch gets the whole flow; someone who may only look changes nothing
        self.assertIn("doc", nan(epoch="other", since=0)[1])
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})
        _, x = nan(epoch=eb, since=rb, ops=[{"k": "node", "id": "b1", "set": {"x": 1}}], want=["b1"])
        self.assertFalse(x["can_edit"])
        self.assertEqual(x["locks"], [])
        self.assertEqual(x["rev"], rb, "nothing changed")

        # an Agent of another factory's library is that factory's (item 203): a member's box bringing its id makes one
        # of this factory's own, and the other factory's stays as it was
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        s, r2 = self.req("POST", "/api/projects", {"name": "ลับ2"})
        s, ag = self.req("POST", self.lib("ลับ2"), {"name": "ใช้ร่วม", "category": "x", "total": 2, "def": {"type": "agent", "provider": "codex", "agents_md": "# เดิม\n"}})
        f2 = self.flow("ลับ2", "# เดิม\n")
        f2["nodes"][0]["executor"]["agent"] = {"id": ag["id"], "name": "ใช้ร่วม"}
        self.assertEqual(self.req("PUT", "/api/flows/" + urllib.parse.quote("ลับ2"), f2)[0], 200)
        ex = {"type": "agent", "provider": "codex", "agents_md": "# น้องแก้\n", "agent": {"id": ag["id"], "name": "ใช้ร่วม"}}
        _, x = nan(epoch=eb, since=rb, ops=[{"k": "node", "id": "b2", "set": {"executor": ex}}])
        self.assertEqual(x["fix"], [], "this factory's own now")
        self.assertEqual(self.full(name, ag["id"])["def"]["agents_md"], "# น้องแก้\n")
        self.assertEqual(self.full("ลับ2", ag["id"])["def"]["agents_md"], "# เดิม\n", "the other factory's is not changed")
        # … and an Agent of this factory's library goes with the box
        s, solo = self.req("POST", self.lib(name), {"name": "เฉพาะผังนี้", "category": "x", "total": 1, "def": {"type": "agent", "provider": "codex", "agents_md": "# ก่อน\n"}})
        ex = {"type": "agent", "provider": "codex", "agents_md": "# ก่อน\n", "agent": {"id": solo["id"], "name": "เฉพาะผังนี้"}}
        _, x = nan(epoch=eb, since=x["rev"], ops=[{"k": "node", "id": "b2", "set": {"executor": ex}}])
        self.assertEqual(x["fix"], [], "put on the box as the library has it")
        ex = {**ex, "agents_md": "# หลัง\n", "agent": {**ex["agent"], "rev": solo["rev"]}}
        _, x = nan(epoch=eb, since=x["rev"], ops=[{"k": "node", "id": "b2", "set": {"executor": ex}}])
        self.assertEqual(x["fix"], [])
        self.assertEqual(self.full(name, solo["id"])["def"]["agents_md"], "# หลัง\n")
        rb = x["rev"]

        # suspended (phase 7 item 8): out of the room and their locks let go at once, not after 30 seconds
        _, x = nan(epoch=eb, since=rb, want=["b1"])
        rb = x["rev"]
        self.assertIn(("b1", "แนน"), [(l["key"], l["name"]) for l in boss(epoch=ea, since=x["rev"])[1]["locks"]])
        self.req("POST", f"/api/members/{m['member_id']}/suspend")
        _, a6 = boss(epoch=ea, since=rb)
        self.assertEqual(a6["locks"], [])
        self.assertEqual([p["name"] for p in a6["people"]], ["หัวหน้า"])
        self.assertIn(nan(epoch=eb, since=rb)[0], (401, 403), "and they cannot come back in")
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})

        # closed to the team: the room ends with its work written
        boss(epoch=ea, since=rb, ops=[{"k": "node", "id": "b1", "set": {"y": 321}}])
        self.req("POST", f"/api/projects/{q}/team", {"open": False})
        self.assertEqual(next(n for n in pj.read_doc(folder)["nodes"] if n["id"] == "b1")["y"], 321)
        self.assertEqual(nan(epoch=eb, since=rb)[0], 404)

    def test_92_history_and_going_back(self):
        """Phase 7 item 7: who changed what, points to go back to, and going back can itself be undone."""
        name = "ย้อนได้"
        q = urllib.parse.quote(name)
        s, r = self.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        folder = Path(r["path"])
        edits = lambda: self.req("GET", f"/api/projects/{q}/edits")[1]  # noqa: E731
        f = self.flow(name, "# ฉบับแรก\n")
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        e = edits()
        self.assertIn("เพิ่มกล่อง 1 คัดประเด็น", [x["text"] for x in e["entries"]])
        self.assertEqual(e["entries"][0]["who"], "หัวหน้า")
        first = e["points"][0]["id"]
        self.assertEqual(e["points"][0]["boxes"], 1)

        # a save that changes nothing says nothing; a change says what changed
        n = len(e["entries"])
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        self.assertEqual(len(edits()["entries"]), n, "the same flow again is not a change")

        # edited together: each person's changes, typing and dragging as one row
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        far = {"X-Forwarded-For": "203.0.113.50"}
        s, m = self.req("POST", "/api/members/request", {"name": "ต้น"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        _, a = self.req("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE}, key)
        ep, rev = a["epoch"], a["rev"]
        for label, x in (("1 ค", 50), ("1 คั", 60), ("1 คัด", 70)):
            _, a = self.req("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE, "epoch": ep, "since": rev, "ops": [{"k": "node", "id": "b1", "set": {"label": label, "x": x}}]}, key)
            rev = a["rev"]
        deadline = time.time() + 10
        while time.time() < deadline and sum(x["n"] for x in edits()["entries"] if x["who"] == "ต้น") < 6:
            time.sleep(0.2)
        mine = [x for x in edits()["entries"] if x["who"] == "ต้น"]
        self.assertEqual(sorted(x["text"] for x in mine), sorted(["เปลี่ยนชื่อกล่อง 1 คัดประเด็น → 1 คัด", "ย้ายกล่อง 1 คัดประเด็น"]), mine)
        self.assertEqual({x["n"] for x in mine}, {3}, "three changes, one row each")
        # a member can read it, and cannot go back
        s, seen = self.req("GET", f"/api/team/flows/{q}/edits", headers=key)
        self.assertEqual((s, len(seen["entries"]) > 0), (200, True))
        self.assertEqual(self.req("POST", f"/api/projects/{q}/edits/{first}/restore", {"dry": False}, key)[0], 403)

        # going back: what would change is said first, and nothing happens yet
        s, dry = self.req("POST", f"/api/projects/{q}/edits/{first}/restore", {"dry": True})
        self.assertEqual(s, 200, dry)
        self.assertEqual(dry["restored"], False)
        self.assertTrue(any("เปลี่ยนชื่อ" in c for c in dry["changes"]), dry)
        self.assertEqual(self.req("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE, "epoch": ep, "since": rev}, key)[1]["ops"], [])
        # the room hears about it, the folder has it, the lock is let go
        self.req("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE, "epoch": ep, "since": rev, "want": ["b1"]}, key)
        s, back = self.req("POST", f"/api/projects/{q}/edits/{first}/restore", {"dry": False})
        self.assertEqual((s, back["restored"], back["live"]), (200, True, True), back)
        _, a = self.req("POST", f"/api/team/live/{q}/sync", {"cid": "t1", **IDLE, "epoch": ep, "since": rev, "want": ["b1"]}, key)
        got = [o for o in a["ops"] if o["id"] == "b1"]
        self.assertEqual((got[0]["set"]["label"], got[0]["set"]["x"]), ("1 คัดประเด็น", 10))
        self.assertTrue(any("ย้อนผัง" in x["text"] for x in a["notes"]), a["notes"])
        self.assertEqual(a["locks"], [], "the note lets the lock go")
        self.assertEqual(next(n for n in pj.read_doc(folder)["nodes"] if n["id"] == "b1")["label"], "1 คัดประเด็น")
        e = edits()
        self.assertEqual(e["points"][1]["why"], "before-restore", [p["why"] for p in e["points"]])

        # … and back again to before going back
        s, again = self.req("POST", f"/api/projects/{q}/edits/{back['before']}/restore", {"dry": False})
        self.assertEqual((s, again["restored"]), (200, True), again)
        self.assertEqual(next(n for n in pj.read_doc(folder)["nodes"] if n["id"] == "b1")["label"], "1 คัด")
        self.assertEqual(self.req("POST", f"/api/projects/{q}/edits/pt_0000000000000000/restore", {"dry": False})[0], 404)

        # not opened to the team: the same, straight in the folder; the library's Agent goes back with the box
        self.req("POST", f"/api/projects/{q}/team", {"open": False})
        s, ag = self.req("POST", self.lib(name), {"name": "ย้อนคลัง", "category": "x", "total": 1, "def": {"type": "agent", "provider": "codex", "agents_md": "# แรก\n"}})
        f2 = self.flow(name, "# แรก\n")
        f2["nodes"][0]["executor"]["agent"] = {"id": ag["id"], "name": "ย้อนคลัง"}
        reg = self.db["factory_dbs"].find_one({"name": name})  # as if the last point were more than 10 minutes old
        self.db.client[reg["db"]].edit_points.update_many({}, {"$set": {"at": datetime(2026, 1, 1, tzinfo=timezone.utc)}})
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f2)[0], 200)
        p1 = edits()["points"][0]["id"]
        self.assertEqual(self.req("PUT", self.lib(name, f"/{ag['id']}"), {"def": {"type": "agent", "provider": "codex", "agents_md": "# สอง\n"},
                                                                       "base": ag["rev"]})[0], 200)
        f3 = self.flow(name, "# สอง\n")
        f3["nodes"][0]["executor"]["agent"] = {"id": ag["id"], "name": "ย้อนคลัง"}
        f3["nodes"][0]["label"] = "ชื่อใหม่"
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f3)[0], 200)
        self.assertIn("แก้ AGENTS.md ของกล่อง 1 คัดประเด็น", [x["text"] for x in edits()["entries"]])
        s, back = self.req("POST", f"/api/projects/{q}/edits/{p1}/restore", {"dry": False})
        self.assertEqual((s, back["restored"], back["live"]), (200, True, False), back)
        self.assertEqual(next(n for n in pj.read_doc(folder)["nodes"] if n["id"] == "b1")["label"], "1 คัดประเด็น")
        self.assertEqual(self.full(name, ag["id"])["def"]["agents_md"], "# แรก\n")

    def test_92c_every_day_kept_and_save_slots(self):  # (runs after test_1, which counts the projects)
        """Phase 7 item 107 (owner 17 Nov 2026): any day can be gone back to (the last point of every day stays, every
        point of the last 2 days); 💾 a slot keeps what was saved in it until a person deletes it."""
        from datetime import timedelta
        name = "ย้อนรายวัน"
        q = urllib.parse.quote(name)
        s, r = self.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name, "# วันนี้\n"))[0], 200)
        edits = lambda: self.req("GET", f"/api/projects/{q}/edits")[1]  # noqa: E731
        e = edits()
        self.assertEqual(e["slots"], 10)
        reg = self.db["factory_dbs"].find_one({"name": name})
        pts = self.db.client[reg["db"]].edit_points
        real = pts.find_one()
        local = datetime.now().astimezone()
        made = []
        for d in range(3, 11):  # 3..10 days ago: three points a day
            for h in (9, 12, 18):
                at = (local - timedelta(days=d)).replace(hour=h, minute=0, second=0, microsecond=0)
                made.append({**real, "_id": f"pt_{d:02d}{h:02d}" + "0" * 10, "at": at.astimezone(timezone.utc)})
        for k in range(4):  # today, a few hours ago
            made.append({**real, "_id": f"pt_99{k:02d}" + "0" * 10, "at": (local - timedelta(minutes=30 + k)).astimezone(timezone.utc)})
        pts.insert_many(made)

        # saving into a slot keeps the flow, and takes away only what nobody can need
        s, sl = self.req("POST", f"/api/projects/{q}/slots/1", {"label": "  ก่อนแก้ใหญ่  "})
        self.assertEqual((s, sl["slot"], sl["label"]), (200, 1, "ก่อนแก้ใหญ่"), sl)
        left = {p["id"] for p in edits()["points"]}
        for d in range(3, 11):
            self.assertIn(f"pt_{d:02d}18" + "0" * 10, left, f"{d} days ago: the last point of the day stays")
            self.assertFalse({f"pt_{d:02d}09" + "0" * 10, f"pt_{d:02d}12" + "0" * 10} & left, f"{d} days ago: the others go")
        self.assertTrue({f"pt_99{k:02d}" + "0" * 10 for k in range(4)} <= left, "today: every point")
        slot = [p for p in edits()["points"] if p.get("slot") == 1]
        self.assertEqual([(p["label"], p["why"]) for p in slot], [("ก่อนแก้ใหญ่", "slot")])

        # a slot is never taken away by the system, however old
        pts.update_one({"slot": 1}, {"$set": {"at": datetime(2025, 1, 1, tzinfo=timezone.utc)}})
        pts.insert_one({**real, "_id": "pt_2025010100000000", "at": datetime(2025, 1, 1, 5, tzinfo=timezone.utc)})
        self.assertEqual(self.req("POST", f"/api/projects/{q}/slots/2", {})[0], 200)
        self.assertEqual(pts.count_documents({"slot": 1}), 1)
        # going back to a slot, and to today afterwards
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name, "# แก้หลังบันทึก\n"))[0], 200)
        s, back = self.req("POST", f"/api/projects/{q}/edits/{slot[0]['id']}/restore", {"dry": False})
        self.assertEqual((s, back["restored"]), (200, True), back)
        s, again = self.req("POST", f"/api/projects/{q}/edits/{back['before']}/restore", {"dry": False})
        self.assertEqual((s, again["restored"]), (200, True), again)

        # saving into a slot that has something: the new one is the slot's, the old one an ordinary point
        self.assertEqual(self.req("POST", f"/api/projects/{q}/slots/1", {"label": "ใหม่"})[0], 200)
        self.assertEqual([p["label"] for p in edits()["points"] if p.get("slot") == 1], ["ใหม่"])
        # only a person deletes; an empty slot, a slot that does not exist, a member: refused
        self.assertEqual(self.req("DELETE", f"/api/projects/{q}/slots/2")[0], 200)
        self.assertFalse(any(p.get("slot") == 2 for p in edits()["points"]))
        self.assertEqual(self.req("DELETE", f"/api/projects/{q}/slots/2")[0], 404)
        self.assertEqual(self.req("POST", f"/api/projects/{q}/slots/11", {})[0], 422)
        far = {"X-Forwarded-For": "203.0.113.51"}
        s, m = self.req("POST", "/api/members/request", {"name": "ช่อง"}, far)
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        self.assertEqual(self.req("POST", f"/api/projects/{q}/slots/3", {}, {**far, "X-Member-Key": m["key"]})[0], 403)
        self.assertIn("บันทึกผังลงช่อง 1 (ใหม่)", [x["text"] for x in edits()["entries"]])

    def test_92d_the_team_uses_the_save_slots(self):  # (runs after test_1, which counts the projects)
        """Phase 7 item 109 (owner 17 Nov 2026: "ฉันอยากให้ทีมใช้งานฟังค์ชั่นนี้ได้ด้วยนะ"): a member who may edit saves
        into a 💾 slot, goes back to any slot, saves over or deletes only their own; the owner, any slot. View-only
        members, flows not open to the team and the history's other points are refused."""
        name = "ช่องของทีม"
        q = urllib.parse.quote(name)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name, "# แรก\n"))[0], 200)
        far = {"X-Forwarded-For": "203.0.113.52"}
        keys, ids = {}, {}
        for who, role in (("ช่องฝน", "edit"), ("ช่องเมฆ", "edit"), ("ช่องดู", "view")):
            s, m = self.req("POST", "/api/members/request", {"name": who}, far)
            keys[who], ids[who] = {**far, "X-Member-Key": m["key"]}, m["member_id"]
            self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})
        rain, cloud, view = keys["ช่องฝน"], keys["ช่องเมฆ"], keys["ช่องดู"]
        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/slots/1", {}, rain)[0], 404, "not open to the team yet")
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        edits = lambda k=None: self.req("GET", f"/api/team/flows/{q}/edits", None, k)[1] if k else self.req("GET", f"/api/projects/{q}/edits")[1]  # noqa: E731
        slot = lambda e, n: next((p for p in e["points"] if p.get("slot") == n), None)  # noqa: E731

        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/slots/1", {}, view)[0], 403, "view only: no")
        s, r = self.req("POST", f"/api/team/flows/{q}/slots/1", {"label": "ของฝน"}, rain)
        self.assertEqual((s, r.get("slot"), r.get("label")), (200, 1, "ของฝน"), r)
        self.assertEqual(self.req("POST", f"/api/projects/{q}/slots/2", {"label": "ของหัวหน้า"})[0], 200)
        # who saved it, and which are mine
        e = edits(rain)
        self.assertEqual((slot(e, 1)["by"], slot(e, 1)["mine"], slot(e, 2)["mine"]), ("ช่องฝน", True, False))
        self.assertFalse(slot(edits(cloud), 1)["mine"])
        self.assertTrue(slot(edits(), 1)["mine"], "the owner: every slot")
        self.assertIn("บันทึกผังลงช่อง 1 (ของฝน)", [x["text"] for x in edits()["entries"] if x["who"] == "ช่องฝน" and x["side"] == "team"])

        # someone else's slot: not saved over, not deleted
        s, r = self.req("POST", f"/api/team/flows/{q}/slots/1", {}, cloud)
        self.assertEqual(s, 403, r)
        self.assertIn("ช่องฝน", json.dumps(r, ensure_ascii=False))
        self.assertEqual(self.req("DELETE", f"/api/team/flows/{q}/slots/2", None, rain)[0], 403)
        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/slots/1", {"label": "ฝนใหม่"}, rain)[0], 200, "their own: yes")
        self.assertEqual(slot(edits(), 1)["label"], "ฝนใหม่")

        # going back to a slot from the team web (any slot), never to the history's other points
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", self.flow(name, "# แก้ทีหลัง\n"))[0], 200)
        owner_slot = slot(edits(cloud), 2)["id"]
        s, dry = self.req("POST", f"/api/team/flows/{q}/edits/{owner_slot}/restore", {"dry": True}, cloud)
        self.assertEqual((s, dry["restored"]), (200, False), dry)
        self.assertGreater(dry["n"], 0)
        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/edits/{owner_slot}/restore", {"dry": False}, view)[0], 403)
        s, back = self.req("POST", f"/api/team/flows/{q}/edits/{owner_slot}/restore", {"dry": False}, cloud)
        self.assertEqual((s, back["restored"]), (200, True), back)
        self.assertIn("ช่องเมฆ", [x["who"] for x in edits()["entries"] if x["text"].startswith("ย้อนผังไปจุด")])
        s, r = self.req("POST", f"/api/team/flows/{q}/edits/{back['before']}/restore", {"dry": False}, cloud)
        self.assertEqual(s, 403, "an ordinary point: the owner's")

        # deleting: their own, and the owner any
        self.assertEqual(self.req("DELETE", f"/api/team/flows/{q}/slots/1", None, rain)[0], 200)
        self.assertEqual(self.req("DELETE", f"/api/team/flows/{q}/slots/1", None, rain)[0], 404)
        self.assertEqual(self.req("POST", f"/api/team/flows/{q}/slots/3", {}, cloud)[0], 200)
        self.assertEqual(self.req("DELETE", f"/api/projects/{q}/slots/3")[0], 200)
        self.assertEqual([p["slot"] for p in edits()["points"] if p.get("slot")], [2])

    def test_92e_the_team_sees_the_factorys_own_library(self):
        """📚 Phase 7 item 203 (owner 28 Nov 2026: Top and Big open "เฝ้า 4 เขียนและรูป" and see the same Agents): a member
        sees the library of a factory open to the team, the same as the owner; one who may edit changes it, one who may
        only look does not; a factory not open to the team has no library for them, and 🔎 does not show it."""
        for name in ("ชั้นเปิดทีม", "ชั้นไม่เปิด"):
            self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
            self.assertEqual(self.req("POST", self.lib(name), {"name": f"นักเขียน{name}", "category": "งาน",
                                                               "def": {"type": "agent", "provider": "codex", "agents_md": "# x"}})[0], 200)
        q = urllib.parse.quote("ชั้นเปิดทีม")
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        far = {"X-Forwarded-For": "203.0.113.54"}
        keys = {}
        for who, role in (("ชั้นบิ๊ก", "edit"), ("ชั้นนุ", "view")):
            s, m = self.req("POST", "/api/members/request", {"name": who}, far)
            keys[who] = {**far, "X-Member-Key": m["key"]}
            self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})
        big, nu = keys["ชั้นบิ๊ก"], keys["ชั้นนุ"]
        team = lambda name, rest="": f"/api/team/flows/{urllib.parse.quote(name)}/agents{rest}"  # noqa: E731
        owner_sees = self.req("GET", self.lib("ชั้นเปิดทีม"))[1]["agents"]
        self.assertEqual(self.req("GET", team("ชั้นเปิดทีม"), None, nu)[1]["agents"], owner_sees, "the same list")
        s, made = self.req("POST", team("ชั้นเปิดทีม"), {"name": "ของบิ๊ก", "def": {"type": "agent", "provider": "codex", "agents_md": "# บิ๊ก"}}, big)
        self.assertEqual(s, 200, made)
        self.assertIn("ของบิ๊ก", [a["name"] for a in self.req("GET", self.lib("ชั้นเปิดทีม"))[1]["agents"]], "the owner sees it at once")
        self.assertEqual(self.req("POST", team("ชั้นเปิดทีม", "/delete"), {"ids": [made["id"]]}, nu)[0], 403, "view only")
        s, r = self.req("POST", team("ชั้นเปิดทีม", "/delete"), {"ids": [made["id"]]}, big)
        self.assertEqual((s, r["deleted"]), (200, [made["id"]]), r)
        self.assertEqual(self.req("POST", team("ชั้นเปิดทีม", "/restore"), {"undo": r["undo"]}, big)[1]["restored"], [made["id"]])
        # not open to the team: no library, nothing to take from it, not in 🔎
        self.assertEqual(self.req("GET", team("ชั้นไม่เปิด"), None, big)[0], 404)
        secret = self.req("GET", self.lib("ชั้นไม่เปิด"))[1]["agents"][0]["id"]
        self.assertEqual(self.req("POST", team("ชั้นเปิดทีม", "/take"), {"from": "ชั้นไม่เปิด", "ids": [secret]}, big)[0], 404)
        found = self.req("GET", "/api/team/agents/search?q=" + urllib.parse.quote("นักเขียน"), None, nu)[1]["agents"]
        self.assertIn("ชั้นเปิดทีม", [a["factory"] for a in found])
        self.assertNotIn("ชั้นไม่เปิด", [a["factory"] for a in found])
        self.assertEqual(self.req("GET", "/api/shelves")[0], 404, "the machine shelves are gone")

    def test_92g_the_team_sees_what_waits_in_an_inbox(self):
        """Phase 7 item 112 (the team's report 17 Nov 2026: "ป้าย 📥 N ชิ้นรออยู่ บนช่องรับไม่ขึ้นเลย"): a member sees how many
        pieces wait in each inbox of a flow open to the team; a flow not open: 404."""
        name = "ช่องรับของทีม"
        q = urllib.parse.quote(name)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        self.db["factory_inbox"].insert_many([{"_id": f"ib_team_{k}", "flow": name, "inbox": "t_in", "items": [], "status": "waiting",
                                              "at": datetime.now(timezone.utc)} for k in range(2)])
        far = {"X-Forwarded-For": "203.0.113.55"}
        s, m = self.req("POST", "/api/members/request", {"name": "ดูช่องรับ"}, far)
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})
        key = {**far, "X-Member-Key": m["key"]}
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/inbox", None, key)[0], 404, "not open to the team")
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/inbox", None, key), (200, {"waiting": {"t_in": 2}}))

    def test_92h_a_member_imports_files_into_an_inbox(self):
        """Phase 7 item 137 (owner 18 Nov 2026: "เครื่องนี้ มันมี ให้เลือกไฟล์ แต่เครื่องน้องๆ แม้จะรีเฟรสแล้ว ก็ไม่มีให้เลือกไฟล์"):
        a member who may edit imports files into an inbox of a flow open to the team; the pieces are theirs (their run
        takes them, they see them, the owner's count does not). View only: 403 · not open to the team: 404."""
        name = "ช่องรับนำเข้าของทีม"
        q = urllib.parse.quote(name)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        far = {"X-Forwarded-For": "203.0.113.56"}
        key = {}
        for who, role in (("นำเข้าได้", "edit"), ("ดูเฉยๆ", "view")):
            s, m = self.req("POST", "/api/members/request", {"name": who}, far)
            self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})
            key[role] = ({**far, "X-Member-Key": m["key"]}, m["member_id"])
        doc = put(self.db, "ข่าวนำเข้า\n".encode())
        body = {"inbox": "t_in", "pieces": [{"items": [{"name": "a.md", **doc}]}, {"items": [{"name": "b.md", **doc}]}], "label": "นำเข้าไฟล์"}
        route = f"/api/team/flows/{q}/inbox/import"
        self.assertEqual(self.req("POST", route, body, key["edit"][0])[0], 404, "not open to the team")
        self.req("POST", f"/api/projects/{q}/team", {"open": True})
        self.assertEqual(self.req("POST", route, body, key["view"][0])[0], 403, "view only")
        lost = {"inbox": "t_in", "pieces": [{"items": [{"name": "c.md", "sha256": "0" * 64, "size": 1}]}]}
        self.assertEqual(self.req("POST", route, lost, key["edit"][0])[0], 422, "a file not uploaded")
        self.assertEqual(self.req("POST", route, body, key["edit"][0]), (200, {"waiting": 2, "taken": 0}))
        docs = list(self.db["factory_inbox"].find({"flow": name}))
        self.assertEqual([(d["member"], d["status"], d["from"]["by"]) for d in docs], [(key["edit"][1], "waiting", "นำเข้าได้")] * 2)
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/inbox", None, key["edit"][0]), (200, {"waiting": {"t_in": 2}}))
        self.assertEqual(self.req("GET", f"/api/team/flows/{q}/inbox", None, key["view"][0]), (200, {"waiting": {}}), "another member's")
        self.assertEqual(self.req("GET", f"/api/flows/{q}/inbox"), (200, {"waiting": {}}), "the owner's count: the owner's pieces")

    def test_8z_a_big_factory_opens_light_on_the_team_web(self):
        """Phase 7 item 87 (owner 16 Nov 2026: big factories load slowly on the team web; a member: slow when
        opening a flow to look at): the team calls go out squeezed for a browser that asks; opening again leaves
        out the files and Agents' work the browser already holds; the check answers each box's name and place only."""
        import base64
        import gzip
        far = {"X-Forwarded-For": "203.0.113.87"}
        script = put(self.db, b"print('hi')\n")
        md = "# งานยาว\n" + "ข่าว " * 4000
        name = "โรงงานใหญ่เบา"
        q = urllib.parse.quote(name)
        self.assertEqual(self.req("POST", "/api/projects", {"name": name})[0], 200)
        s, ag = self.req("POST", self.lib(name), {"name": "นักข่าวยาว", "category": "ข่าว", "total": 1, "def": {
            "type": "agent-python", "provider": "codex", "agents_md": md, "scripts": [{"name": "a.py", **script}]}})
        self.assertEqual(s, 200, ag)
        f = self.flow(name)  # a library Agent's box: its long AGENTS.md is in the library, not in the flow
        f["nodes"][0]["executor"] = {**f["nodes"][0]["executor"], "type": "agent-python",
                                     "scripts": [{"name": "a.py", **script}], "agent": {"id": ag["id"], "name": "นักข่าวยาว"}}
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        self.assertEqual(self.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        s, m = self.req("POST", "/api/members/request", {"name": "เบา"}, far)
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})
        key = {**far, "X-Member-Key": m["key"]}

        # the first time: everything, each Agent with its digest
        s, first = self.req("POST", f"/api/team/flows/{q}/open", {"blobs": [], "agents": {}}, key)
        self.assertEqual(s, 200, first)
        a = first["agents"][0]
        self.assertEqual((a["id"], a["def"]["agents_md"], a.get("same")), (ag["id"], md, None))
        self.assertEqual(len(a["digest"]), 64)
        self.assertIn(script["sha256"], first["blobs"])
        self.assertEqual(sha(base64.b64decode(first["blobs"][script["sha256"]])), script["sha256"])
        # again, holding them: no work, no file, nothing missing
        s, again = self.req("POST", f"/api/team/flows/{q}/open", {"blobs": [script["sha256"]], "agents": {ag["id"]: a["digest"]}}, key)
        self.assertEqual(s, 200, again)
        b = again["agents"][0]
        self.assertEqual((b["id"], b["name"], b["same"], b["digest"]), (ag["id"], "นักข่าวยาว", True, a["digest"]))
        self.assertNotIn("def", b)
        self.assertEqual((again["blobs"], again["missing"]), ({}, []))
        self.assertLess(len(json.dumps(again, ensure_ascii=False)), len(json.dumps(first, ensure_ascii=False)) // 3)
        # an Agent changed on the owner's side: its work comes again
        self.assertEqual(self.req("PUT", self.lib(name, f"/{ag['id']}"), {"def": {**a["def"], "agents_md": md + "เพิ่ม\n"},
                                                                       "base": self.full(name, ag["id"])["rev"]})[0], 200)
        s, changed = self.req("POST", f"/api/team/flows/{q}/open", {"blobs": [script["sha256"]], "agents": {ag["id"]: a["digest"]}}, key)
        self.assertEqual(changed["agents"][0]["def"]["agents_md"], md + "เพิ่ม\n")
        self.assertNotEqual(changed["agents"][0]["digest"], a["digest"])
        # the whole flow as before, for a team web from before this
        s, old = self.req("GET", f"/api/team/flows/{q}", headers=key)
        self.assertEqual((s, "digest" in old["agents"][0], "same" in old["agents"][0]), (200, False, False))
        # not opened to the team: not found, light or not
        self.assertEqual(self.req("POST", f"/api/team/flows/{urllib.parse.quote('ไม่มีผังนี้')}/open", {"blobs": [], "agents": {}}, key)[0], 404)

        # squeezed for a browser that asks; the same answer
        r = urllib.request.Request(self.url + f"/api/team/flows/{q}", headers={**key, "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            self.assertEqual(resp.headers.get("Content-Encoding"), "gzip")
            body = resp.read()
        self.assertEqual(json.loads(gzip.decompress(body)), old)
        self.assertLess(len(body), len(json.dumps(old, ensure_ascii=False).encode("utf-8")) // 3)
        # a stored file never is (workers and downloads read it as it is)
        r = urllib.request.Request(self.url + f"/api/blobs/{script['sha256']}", headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            self.assertIsNone(resp.headers.get("Content-Encoding"))
            self.assertEqual(resp.read(), b"print('hi')\n")
        # a program that does not ask gets it plain
        with urllib.request.urlopen(urllib.request.Request(self.url + f"/api/team/flows/{q}", headers=key), timeout=30) as resp:
            self.assertIsNone(resp.headers.get("Content-Encoding"))

        # the check: each box's name and place, not its whole work (its AGENTS.md)
        s, c = self.req("POST", "/api/compile", f)
        self.assertEqual(s, 200, c)
        self.assertEqual(c["boxes"]["b1"], {"label": "1 คัดประเด็น", "path": c["boxes"]["b1"]["path"]})
        self.assertNotIn(md[:40], json.dumps(c, ensure_ascii=False))
        self.assertTrue(c["ok"], c["issues"])

    def test_9_the_member_installer(self):
        """Phase 7 item 4: the installer a member downloads joins their machine with a fresh one-time ticket,
        after fetching the Worker's files from this Server; the files are all a Worker needs."""
        import io
        import zipfile
        from anvil.installer import kit_files
        far = {"X-Forwarded-For": "203.0.113.30"}
        s, m = self.req("POST", "/api/members/request", {"name": "ต้น"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        self.assertEqual(self.req("POST", "/api/members/installer", {"server": "http://example.com", "os": "windows", "sheet": False}, key)[0], 422,
                         "plain http only on this machine or the home network")
        s, inst = self.req("POST", "/api/members/installer", {"server": self.url, "os": "windows", "sheet": False}, key)
        self.assertEqual(s, 200, inst)
        raw = inst["text"].encode("utf-8")
        self.assertTrue(raw.startswith(b"@echo off\r\n"), "no BOM before the cmd lines")
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""), "CRLF only")
        self.assertIn(m["code"], inst["text"])
        self.assertIn(inst["ticket"], inst["text"])
        for ph in ("__SERVER__", "__SERVER_ID__", "__TICKET__", "__MEMBER__", "__CODE__", "__SHEET__", "__FINDER__"):
            self.assertNotIn(ph, inst["text"], "every value filled in")  # (a random ticket may hold "__" itself)

        def kit(ticket):
            r = urllib.request.Request(self.url + "/api/members/worker-kit", headers={**far, "X-Member-Ticket": ticket})
            try:
                with urllib.request.urlopen(r, timeout=30) as resp:
                    return resp.status, resp.read()
            except urllib.error.HTTPError as e:
                return e.code, b""
        self.assertEqual(kit(m["ticket"])[0], 403, "the ticket from before stops working")
        s, data = kit(inst["ticket"])
        self.assertEqual(s, 200)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(sorted(z.namelist()), sorted(["run_worker.py", "anvil/kit_version.txt"] + [f"anvil/{f}" for f in kit_files()]))
            z.extractall(self.tmp / "kit")
        # the files are enough: every module in the kit imports with nothing else around (the ones worker.py loads
        # only inside a function too, e.g. docstore for 📄 คลังเอกสาร)
        r = subprocess.run([sys.executable, "-I", "-c", "import importlib, pathlib, sys; sys.path.insert(0, sys.argv[1]); "
                            "[importlib.import_module('anvil.' + p.stem) for p in pathlib.Path(sys.argv[1], 'anvil').glob('*.py')]; "
                            "import anvil.worker, anvil.discovery; "
                            "print(anvil.worker.__file__); print(len(anvil.discovery.trusted_keys()))", str(self.tmp / "kit")],
                           capture_output=True, text=True, cwd=str(self.tmp), timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.splitlines()[0].startswith(str(self.tmp / "kit")), r.stdout)
        self.assertGreater(int(r.stdout.splitlines()[1]), 0, "the public keys go along")
        if os.name != "nt":
            return
        # the installer itself, as the member runs it (test mode: no questions, no Codex). The icon goes into a Thai
        # folder (a member's OneDrive\เดสก์ท็อป, 10 Nov 2026): it failed there on a Windows not set to Thai
        cmd = self.tmp / "ติดตั้งเครื่องรับงาน ANVIL.cmd"
        cmd.write_bytes(raw)
        home = self.tmp / "member-home"
        desk = self.tmp / "OneDrive" / "เดสก์ท็อป"
        desk.mkdir(parents=True)
        env = {**os.environ, "ANVIL_INSTALL_YES": "1", "ANVIL_INSTALL_NO_CODEX": "1", "ANVIL_INSTALL_LINK_DIR": str(desk),
               "ANVIL_WORKER_HOME": str(home), "ANVIL_PYTHON": sys.executable, "ANVIL_INSTALL_IDLE_EXIT": "3",
               "COMPUTERNAME": "PC-TON"}
        log = open(self.tmp / "installer.log", "wb")
        p = subprocess.Popen(["cmd", "/c", str(cmd)], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), log.close()))
        me = lambda: self.req("GET", "/api/members/me", headers=key)[1]  # noqa: E731
        deadline = time.time() + 90
        while time.time() < deadline and not me()["worker"] and p.poll() is None:
            time.sleep(0.5)
        out = lambda: (self.tmp / "installer.log").read_text("utf-8", "replace")  # noqa: E731
        self.assertEqual((me()["worker"] or {}).get("name"), "PC-TON (ต้น)", out())
        self.assertEqual(kit(inst["ticket"])[0], 403, "the ticket is used up once the machine joined")
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        p.wait(timeout=60)  # approved, no work for 3 s: the test Worker stops
        self.assertIn(m["code"], out())
        for f in ("app/run_worker.py", "app/anvil/worker.py", "worker-key.json", "start-worker.ps1"):
            self.assertTrue((home / f).is_file(), f)
        start = (home / "start-worker.ps1").read_text("utf-8-sig")
        self.assertIn("--server", start)
        self.assertNotIn(inst["ticket"], start, "the ticket is not kept for later starts")
        self.assertTrue((desk / "เปิดเครื่องรับงาน ANVIL.lnk").is_file(), out())
        self.assertNotIn("ทำไอคอนไม่ได้", out())
        self.assertFalse((home / "worker.pid").exists(), "the installer's window let go when its machine stopped")

        # opened by the team web (anvil-worker:// → start-worker.ps1 -Auto, owner 10 Nov 2026: "แค่กดรันมันก็ควรจะเปิดให้
        # โดยอัติโนมัติ พอเลิกรันก็ปิดไป"): no window, one at a time, closes itself when idle (3 s here, 10 min for real)
        ps = [os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe"),
              "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(home / "start-worker.ps1"), "-Auto"]
        aenv = {**os.environ, "ANVIL_AUTO_IDLE": "6"}
        alog = open(self.tmp / "auto.log", "wb")
        first = subprocess.Popen(ps, env=aenv, stdin=subprocess.DEVNULL, stdout=alog, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: (first.poll() is None and first.kill(), alog.close()))
        deadline = time.time() + 30
        while time.time() < deadline and not (home / "worker.pid").is_file() and first.poll() is None:
            time.sleep(0.3)
        why = lambda: "\n".join(f.read_text("utf-8", "replace")[-1500:] for f in (self.tmp / "auto.log", home / "worker-error.txt",  # noqa: E731
                                                                                   home / "start-worker.ps1") if f.exists())
        self.assertTrue((home / "worker.pid").is_file(), why())
        deadline = time.time() + 30
        while time.time() < deadline and not (me()["worker"] or {}).get("online"):
            time.sleep(0.5)
        self.assertTrue((me()["worker"] or {}).get("online"), "the machine came on by itself")
        second = subprocess.run(ps, env=aenv, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        self.assertEqual(second.returncode, 0)
        self.assertEqual(first.poll(), None, "a second open does not start a second machine")
        first.wait(timeout=60)  # no work for 6 s: it closes itself
        self.assertFalse((home / "worker.pid").exists(), "closed, and says so")
        self.assertTrue((home / "worker-log.txt").is_file(), "what it did is in a file (there is no window)")
        self.req("POST", f"/api/members/{m['member_id']}/suspend")
        self.assertEqual(self.req("POST", "/api/members/installer", {"server": self.url, "os": "windows", "sheet": False}, key)[0], 403)

    def test_9c_an_older_installer_still_works_until_one_is_used(self):
        """10 Nov 2026: Big pressed "⬇ ติดตั้ง" more than once and opened an older file; its ticket had been cancelled
        by the newer download. Now the last few downloads work until one of them joins a machine; then none does."""
        far = {"X-Forwarded-For": "203.0.113.31"}
        s, m = self.req("POST", "/api/members/request", {"name": "บิ๊กติดตั้ง"}, far)
        key = {**far, "X-Member-Key": m["key"]}

        def kit(ticket):
            r = urllib.request.Request(self.url + "/api/members/worker-kit", headers={**far, "X-Member-Ticket": ticket})
            try:
                with urllib.request.urlopen(r, timeout=30) as resp:
                    return resp.status
            except urllib.error.HTTPError as e:
                return e.code
        tickets = [self.req("POST", "/api/members/installer", {"server": self.url, "os": "windows", "sheet": False}, key)[1]["ticket"]
                   for _ in range(4)]
        self.assertEqual([kit(t) for t in tickets], [403, 200, 200, 200], "the last 3 downloads work, an older one not")
        s, w = self.req("POST", "/api/workers/register", {"name": "PC-บิ๊ก", "tags": [], "slots": 1},
                        {**far, "X-Member-Ticket": tickets[1]})
        self.assertEqual(s, 200, w)
        self.assertEqual([kit(t) for t in tickets[1:]], [403, 403, 403], "one machine joined: every installer is used up")
        s, w2 = self.req("POST", "/api/workers/register", {"name": "PC-อีกเครื่อง", "tags": [], "slots": 1},
                         {**far, "X-Member-Ticket": tickets[3]})
        self.assertEqual(s, 403, w2)

    def test_9b_the_mac_installer(self):
        """Phase 7 item 9 (a member on a Mac): the bash installer joins the machine the same way. Run here with
        bash (Git Bash on Windows); the Mac-only parts (python.org, Homebrew, icons) are not reached in test mode."""
        import shutil
        far = {"X-Forwarded-For": "203.0.113.31"}
        s, m = self.req("POST", "/api/members/request", {"name": "เบ'น"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        s, inst = self.req("POST", "/api/members/installer", {"server": self.url, "os": "mac", "sheet": False}, key)
        self.assertEqual(s, 200, inst)
        self.assertEqual((inst["filename"], inst["os"]), ("anvil-worker-install.command", "mac"))
        text = inst["text"]
        self.assertTrue(text.startswith("#!/bin/bash\n"))
        self.assertNotIn("\r", text, "LF only")
        self.assertIn(inst["ticket"], text)
        self.assertIn("MEMBER='เบ'\\''น'", text, "a quote in the name cannot break out of the value")
        for ph in ("__SERVER__", "__SERVER_ID__", "__TICKET__", "__MEMBER__", "__CODE__", "__SHEET__", "__FINDER__"):
            self.assertNotIn(ph, text, "every value filled in")
        bash = shutil.which("bash") if os.name != "nt" else r"C:\Program Files\Git\bin\bash.exe"
        if not bash or not os.path.exists(bash):
            self.skipTest("no bash here")
        script = self.tmp / "anvil-worker-install.command"
        script.write_bytes(text.encode("utf-8"))
        home = self.tmp / "mac-home"
        fwd = lambda p: str(p).replace("\\", "/")  # noqa: E731
        env = {**os.environ, "ANVIL_INSTALL_YES": "1", "ANVIL_INSTALL_NO_CODEX": "1", "ANVIL_INSTALL_NO_SHORTCUTS": "1",
               "ANVIL_WORKER_HOME": fwd(home), "ANVIL_PYTHON": fwd(sys.executable), "ANVIL_INSTALL_IDLE_EXIT": "3",
               "ANVIL_PC_NAME": "MacBook", "TMPDIR": fwd(self.tmp)}
        log = open(self.tmp / "mac-installer.log", "wb")
        p = subprocess.Popen([bash, fwd(script)], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), log.close()))
        me = lambda: self.req("GET", "/api/members/me", headers=key)[1]  # noqa: E731
        deadline = time.time() + 90
        while time.time() < deadline and not me()["worker"] and p.poll() is None:
            time.sleep(0.5)
        out = lambda: (self.tmp / "mac-installer.log").read_text("utf-8", "replace")  # noqa: E731
        self.assertEqual((me()["worker"] or {}).get("name"), "MacBook (เบ'น)", out())
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        p.wait(timeout=60)
        self.assertIn(m["code"], out())
        for f in ("app/run_worker.py", "app/anvil/worker.py", "worker-key.json", "start-worker.sh"):
            self.assertTrue((home / f).is_file(), f)
        start = (home / "start-worker.sh").read_text("utf-8")
        self.assertIn("--server", start)
        self.assertNotIn(inst["ticket"], start, "the ticket is not kept for later starts")
        r = subprocess.run([bash, "-n", fwd(home / "start-worker.sh")], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, "the start script is valid bash: " + r.stderr)
        self.req("POST", f"/api/members/{m['member_id']}/suspend")

    def test_9e_an_installer_finds_the_owners_new_address(self):
        """Phase 7 item 107 (owner 17 Nov 2026, a member's Mac: "ต่อเครื่องหัวหน้าไม่ได้ (https://mixing-picnic-micro-baker
        .trycloudflare.com)"): the owner's machine was opened again and its address changed after the installer was
        made. The installer finds the new address the way a Worker does (the finder it carries, then /api/health
        says it is this ANVIL), and goes on with it. Here the address in the file is dead and the finder is told
        the test Server's address first (ANVIL_INSTALL_PRIMARY), so the real Sheet is never read."""
        import base64
        import re as _re
        import shutil
        sid = self.req("GET", "/api/health")[1]["server_id"]
        far = {"X-Forwarded-For": "203.0.113.32"}
        s, m = self.req("POST", "/api/members/request", {"name": "เบน"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        dead = "http://127.0.0.1:9"
        fwd = lambda p: str(p).replace("\\", "/")  # noqa: E731

        # the finder alone: a zip Python runs, standard library only
        s, inst = self.req("POST", "/api/members/installer", {"server": dead, "os": "mac", "sheet": True}, key)
        self.assertEqual(s, 200, inst)
        finder = _re.search(r"^FINDER='([A-Za-z0-9+/=]+)'", inst["text"], _re.M).group(1)
        fz = self.tmp / "finder.zip"
        fz.write_bytes(base64.b64decode(finder))
        r = subprocess.run([sys.executable, "-I", str(fz), sid], capture_output=True, text=True, timeout=60,
                           env={**os.environ, "ANVIL_INSTALL_PRIMARY": self.url}, cwd=str(self.tmp))
        self.assertEqual((r.returncode, r.stdout.strip()), (0, self.url.rstrip("/")), r.stderr)

        env = {**os.environ, "ANVIL_INSTALL_YES": "1", "ANVIL_INSTALL_NO_CODEX": "1", "ANVIL_INSTALL_NO_SHORTCUTS": "1",
               "ANVIL_PYTHON": fwd(sys.executable), "ANVIL_INSTALL_PRIMARY": self.url, "ANVIL_INSTALL_STOP_BEFORE_START": "1",
               "ANVIL_PC_NAME": "MacBook", "TMPDIR": fwd(self.tmp)}
        bash = shutil.which("bash") if os.name != "nt" else r"C:\Program Files\Git\bin\bash.exe"
        if bash and os.path.exists(bash):
            script = self.tmp / "find-mac.command"
            script.write_bytes(inst["text"].encode("utf-8"))
            home = self.tmp / "find-mac-home"
            r = subprocess.run([bash, fwd(script)], env={**env, "ANVIL_WORKER_HOME": fwd(home)}, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=180)
            out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
            self.assertEqual(r.returncode, 0, out)
            self.assertIn(f"เจอที่อยู่ใหม่: {self.url.rstrip('/')}", out)
            self.assertTrue((home / "app" / "run_worker.py").is_file(), "the Worker's files came from the new address: " + out)
            self.assertIn("--server 'sheet'", (home / "start-worker.sh").read_text("utf-8"), "later starts follow the Sheet")
        if os.name == "nt":
            s, inst = self.req("POST", "/api/members/installer", {"server": dead, "os": "windows", "sheet": True}, key)
            self.assertEqual(s, 200, inst)
            cmd = self.tmp / "find-win.cmd"
            cmd.write_bytes(inst["text"].encode("utf-8"))
            home = self.tmp / "find-win-home"
            r = subprocess.run(["cmd", "/c", str(cmd)], env={**env, "ANVIL_WORKER_HOME": str(home), "ANVIL_PYTHON": sys.executable,
                                                             "ANVIL_INSTALL_LINK_DIR": str(self.tmp / "find-win-desk")},
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
            out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
            self.assertEqual(r.returncode, 0, out)
            self.assertIn(f"เจอที่อยู่ใหม่: {self.url.rstrip('/')}", out)
            self.assertTrue((home / "app" / "run_worker.py").is_file(), "the Worker's files came from the new address: " + out)
        # the address in the file is dead and nothing else is found: the plain message, no ticket sent anywhere
        s, inst = self.req("POST", "/api/members/installer", {"server": dead, "os": "mac", "sheet": False}, key)
        if bash and os.path.exists(bash):
            script = self.tmp / "dead-mac.command"
            script.write_bytes(inst["text"].encode("utf-8"))
            r = subprocess.run([bash, fwd(script)], env={**env, "ANVIL_WORKER_HOME": fwd(self.tmp / "dead-home")},
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
            out = r.stdout.decode("utf-8", "replace")
            self.assertEqual(r.returncode, 1, out)
            self.assertIn("ต่อเครื่องหัวหน้าไม่ได้", out)
            self.assertNotIn("เจอที่อยู่ใหม่", out, "an installer for a typed address does not look elsewhere")
        self.req("POST", f"/api/members/{m['member_id']}/suspend")

    def test_9f_a_members_machine_updates_itself(self):
        """Phase 7 item 130 (owner 18 Nov 2026: "ถ้ามันมีแจ้งเตือนว่าต้องอัพเดทก่อน พอกดปุ่มปุ๊บ มันจะอัพเดทได้เลย"): a member's
        machine running older files shows as behind on the team web and the machines tab; ⟳ อัพเดท makes it load the
        Server's files, put them in place and end with 75 (the start script opens it again), and then it is current."""
        import io
        import zipfile
        from anvil import queue as q
        from anvil.installer import kit_version
        far = {"X-Forwarded-For": "203.0.113.33"}
        s, m = self.req("POST", "/api/members/request", {"name": "อัพ"}, far)
        key = {**far, "X-Member-Key": m["key"]}
        ticket = self.req("POST", "/api/members/installer", {"server": self.url, "os": "windows", "sheet": False}, key)[1]["ticket"]
        self.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        r = urllib.request.Request(self.url + "/api/members/worker-kit", headers={**far, "X-Member-Ticket": ticket})
        with urllib.request.urlopen(r, timeout=30) as resp:
            data = resp.read()
        home = self.tmp / "update-home"
        app = home / "app"
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.read("anvil/kit_version.txt").decode(), kit_version(), "the kit says which version it is")
            z.extractall(app)
        (app / "anvil" / "kit_version.txt").write_text("0123456789abcdef", encoding="utf-8")  # an older machine
        (app / "anvil" / "gone.py").write_text("# not in the new kit\n", encoding="utf-8")
        me = lambda: self.req("GET", "/api/members/me", headers=key)[1]["worker"] or {}  # noqa: E731
        args = [sys.executable, str(app / "run_worker.py"), "--server", self.url, "--name", "PC-อัพ", "--slots", "1",
                "--key-file", str(home / "worker-key.json"), "--no-auto-tags", "--idle-exit", "120"]
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        log = open(self.tmp / "update.log", "wb")
        p = subprocess.Popen(args + ["--ticket", ticket], env=env, cwd=str(home), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), log.close()))
        out = lambda: (self.tmp / "update.log").read_text("utf-8", "replace")  # noqa: E731
        deadline = time.time() + 60
        while time.time() < deadline and me().get("kit") != "old":
            time.sleep(0.5)
        self.assertEqual((me().get("kit"), me().get("updating")), ("old", False), out())
        owner = next(x for x in self.req("GET", "/api/members")[1]["members"] if x["member_id"] == m["member_id"])
        self.assertEqual(owner["worker"]["kit"], "old", "the owner sees it on the machines tab too")

        s, r = self.req("POST", "/api/team/worker/update", None, key)  # the member's own ⟳ อัพเดท
        self.assertEqual((s, r.get("updating")), (200, True), r)
        self.assertTrue(me()["updating"])
        p.wait(timeout=60)
        self.assertEqual(p.returncode, 75, "ends with 75: the start script opens it again\n" + out())
        self.assertIn("อัพเดทแล้ว", out())
        self.assertEqual((app / "anvil" / "kit_version.txt").read_text(encoding="utf-8"), kit_version())
        self.assertFalse((app / "anvil" / "gone.py").exists(), "the folder is the new kit, not old and new mixed")
        self.assertFalse((home / "app.new").exists() or (home / "app.old").exists(), "nothing left beside it")

        # a kit that would not start (a module missing) never replaces files that work
        from anvil.worker import self_update
        broken = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(data)) as z, zipfile.ZipFile(broken, "w") as b:
            for n in z.namelist():
                if n != "anvil/compile.py":
                    b.writestr(n, z.read(n))
        fake = type("FakeClient", (), {"get_bytes": lambda _self, path: broken.getvalue()})()
        spare = self.tmp / "spare-home" / "app"
        shutil.copytree(app, spare)
        with self.assertRaisesRegex(RuntimeError, "เปิดไม่ขึ้น"):
            self_update(fake, spare)
        self.assertTrue((spare / "anvil" / "compile.py").is_file(), "the working files stay")
        self.assertFalse((spare.parent / "app.new").exists())

        p2 = subprocess.Popen(args, env=env, cwd=str(home), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        self.addCleanup(lambda: p2.poll() is None and p2.kill())
        deadline = time.time() + 60
        while time.time() < deadline and me().get("kit") != "current":
            time.sleep(0.5)
        self.assertEqual((me().get("kit"), me().get("updating")), ("current", False), out())
        s, r = self.req("POST", "/api/team/worker/update", None, key)
        self.assertEqual((s, r.get("code")), (409, "WORKER_UP_TO_DATE"), r)
        p2.kill()
        p2.wait(timeout=30)

        # the owner's own button: another member's machine from before item 130 (no version) needs the installer once
        s, m2 = self.req("POST", "/api/members/request", {"name": "เก่า"}, far)
        key2 = {**far, "X-Member-Key": m2["key"]}
        t2 = self.req("POST", "/api/members/installer", {"server": self.url, "os": "windows", "sheet": False}, key2)[1]["ticket"]
        s, w = self.req("POST", "/api/workers/register", {"name": "PC-เก่า", "tags": [], "slots": 1}, {**far, "X-Member-Ticket": t2})
        self.assertEqual(s, 200, w)
        self.assertEqual(self.req("GET", "/api/members/me", headers=key2)[1]["worker"]["kit"], "reinstall")
        s, r = self.req("POST", f"/api/workers/{w['worker_id']}/update")
        self.assertEqual((s, r.get("code")), (409, "WORKER_TOO_OLD"), r)
        self.assertIsNone(q.kit_state({"_id": "w"}, kit_version()), "the owner's own machines run the Server's files")
        for mid in (m["member_id"], m2["member_id"]):
            self.req("POST", f"/api/members/{mid}/suspend")


class SentOutTimeTests(unittest.TestCase):
    """🚪 kick's minutes end by themselves (no Server: the clock is ours here) · a member is held by who they are,
    the owner's pages only one by one."""

    def test_the_minutes_end_and_who_is_held(self):
        from anvil import live
        from anvil import queue as q
        t = time.time()
        live._out[("ผังลอง", "c-old")] = (t - 1, "เก่า")
        live._not_sent_out("ผังลอง", "c-old", {"id": "owner", "side": "boss"}, t)  # over: comes back
        self.assertNotIn(("ผังลอง", "c-old"), live._out, "an ended one is cleared")
        live._out[("ผังลอง", "member:m1")] = (t + 60, "รอก่อน")
        with self.assertRaises(q.QueueError) as e:
            live._not_sent_out("ผังลอง", "tab-new", {"id": "m1", "side": "team"}, t)
        self.assertEqual((e.exception.status, e.exception.code, e.exception.message), (409, "LIVE_SENT_OUT", "รอก่อน"))
        live._not_sent_out("ผังอื่น", "tab-new", {"id": "m1", "side": "team"}, t)  # another flow: not held
        live._not_sent_out("ผังลอง", "tab-x", {"id": "m1", "side": "boss"}, t)  # only a member is held by who
        live._out.pop(("ผังลอง", "member:m1"), None)
        with self.assertRaises(q.QueueError):
            live.kick("ผังลอง", "c1", 0)


if __name__ == "__main__":
    unittest.main()
