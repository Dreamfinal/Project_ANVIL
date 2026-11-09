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


def put(db, data: bytes) -> dict:
    return {"sha256": pj.blob_put(db, data), "size": len(data)}


def agent_box(nid: str, label: str, executor: dict) -> dict:
    return {"id": nid, "kind": "box", "parent": None, "label": label, "x": 10, "y": 20,
            "inputs": [{"id": "in", "name": "เข้า", "required": True}], "outputs": [{"id": "out", "name": "ออก"}],
            "executor": executor}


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
        self.assertTrue(pj.delete_preset(folder, a["id"]))
        self.assertEqual([x["settings"] for x in pj.list_presets(folder)], [{"perSet": 2}])
        self.assertEqual(pj.read_schedule(folder), {})
        pj.write_schedule(folder, True)
        self.assertTrue(pj.read_schedule(folder)["active"])


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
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
               "ANVIL_BACKUP_HOURS": "0", "PYTHONIOENCODING": "utf-8"}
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

    def test_4_agents_newer_in_the_folder_win(self):
        s, a = self.req("POST", "/api/agents", {"name": "ผู้ช่วย", "category": "x", "total": 1,
                                                 "def": {"type": "agent", "provider": "codex", "agents_md": "# คลัง\n"}})
        self.assertEqual(s, 200, a)
        s, r = self.req("POST", "/api/projects", {"name": "ใช้คลัง"})
        q = urllib.parse.quote("ใช้คลัง")
        f = self.flow("ใช้คลัง", "# คลัง\n")
        f["nodes"][0]["executor"]["agent"] = {"id": a["id"], "name": "ผู้ช่วย"}
        self.assertEqual(self.req("PUT", f"/api/flows/{q}", f)[0], 200)
        agents = Path(r["path"]) / "กล่อง" / "01-คัดประเด็น" / "AGENTS.md"
        time.sleep(1.2)
        agents.write_text("# แก้ด้วยโปรแกรมอื่น\n", "utf-8")  # newer than the library
        s, ld = self.req("GET", f"/api/projects/{q}/load")
        self.assertEqual(ld["synced"], 1)
        lib = {x["id"]: x for x in self.req("GET", "/api/agents")[1]["agents"]}
        self.assertEqual(lib[a["id"]]["def"]["agents_md"], "# แก้ด้วยโปรแกรมอื่น\n")
        self.assertIn("ใช้คลัง", self.req("GET", "/api/agents")[1]["uses"][a["id"]])
        # the library changed afterwards (from another flow): the library's version stays
        time.sleep(1.2)
        self.req("PUT", f"/api/agents/{a['id']}", {"def": {"type": "agent", "provider": "codex", "agents_md": "# ใหม่กว่า\n"}})
        s, ld = self.req("GET", f"/api/projects/{q}/load")
        self.assertEqual(ld["synced"], 0)
        lib = {x["id"]: x for x in self.req("GET", "/api/agents")[1]["agents"]}
        self.assertEqual(lib[a["id"]]["def"]["agents_md"], "# ใหม่กว่า\n")
        # an Agent used by a project cannot be deleted
        self.assertEqual(self.req("DELETE", f"/api/agents/{a['id']}")[0], 409)

    def test_6_panel_autosave_and_migrate_takes_the_library(self):
        # an old flow whose panel values were turned after it was saved: the library has the newer values
        controls = put(self.db, b'{"controls": []}')
        old_vals, new_vals = put(self.db, b'{"values": {"a": 1}}'), put(self.db, b'{"values": {"a": 2}}')
        d = {"type": "agent", "provider": "codex", "agents_md": "# x\n", "panel": {"controls": controls, "values": old_vals, "count": 0}}
        s, a = self.req("POST", "/api/agents", {"name": "แผง", "category": "x", "total": 1, "def": {**d, "panel": {**d["panel"], "values": new_vals}}})
        self.assertEqual(s, 200, a)
        flows = self.tmp / "data" / "flows"
        flows.mkdir(parents=True, exist_ok=True)
        old = {"schema": "anvil-flow/1", "name": "แผงเก่า",
               "nodes": [agent_box("b1", "1 แผง", {**d, "agent": {"id": a["id"], "name": "แผง"}})], "edges": []}
        (flows / "แผงเก่า.json").write_text(json.dumps(old, ensure_ascii=False), "utf-8")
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


if __name__ == "__main__":
    unittest.main()
