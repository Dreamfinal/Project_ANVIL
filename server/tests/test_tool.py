"""🧰 The AI tool of a team member (phase 7 item 189 step 1; anvil/toolchange.py, aitool/anvil_mcp.py).

Owner 21 Nov 2026: the team's Claude / Codex edit factories through a tool instead of dragging the screen. Step 1
passes when (Codex's test): one sentence is changed with a member's rights, read back the same from the live room,
the library and the folder, and a change the Server stopped in the middle of is finished without doing it twice.

Each test class has a Server process of its own (its own database, data and projects folder); the stop tests pull
the plug on it (ANVIL_TEST_TOOL_DIE_AFTER) and start it again.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_tool
"""

from __future__ import annotations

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

from fan import drop_all  # noqa: E402
from test_runtime import JOIN, MONGO_URI, free_port, mongo_ok  # noqa: E402

VERSION = "0.1.0"
FAR = {"X-Forwarded-For": "203.0.113.89"}  # the member, from another house
IDLE = {"ops": [], "selected": [], "want": []}
MD = "# หน้าที่\nเขียนข่าวสั้น 3 ย่อหน้า\n# ข้อห้าม\nห้ามเดาตัวเลข\n"
QUIET_WRITE = 4.0  # live.QUIET, then the ~2 s live tries to put a held file in place (projects._replace)


def quote(s: str) -> str:
    return urllib.parse.quote(s, safe="")


class Srv:
    """A Server on a fixed port and folders, to stop like a pulled plug and start again."""

    def __init__(self, tmp: Path, dbname: str):
        self.tmp, self.dbname, self.port = tmp, dbname, free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.proc, self.n = None, 0

    def start(self, **env: str) -> "Srv":
        self.n += 1
        e = {k: v for k, v in os.environ.items() if k != "ANVIL_TEST_TOOL_DIE_AFTER"}
        e.update({"ANVIL_DB": self.dbname, "ANVIL_PORT": str(self.port), "ANVIL_DATA_DIR": str(self.tmp / "data"),
                  "ANVIL_PROJECTS_DIR": str(self.tmp / "projects"), "ANVIL_JOIN_TOKEN": JOIN, "ANVIL_MONGO_URI": MONGO_URI,
                  "ANVIL_BACKUP_HOURS": "0", "PYTHONIOENCODING": "utf-8", "ANVIL_TRASH_DIR": str(self.tmp / "trash"), **env})
        (self.tmp / "data").mkdir(exist_ok=True)
        self.log = open(self.tmp / f"server-{self.n}.log", "wb")
        self.proc = subprocess.Popen([sys.executable, str(SERVER_DIR / "run_api.py")], env=e, stdout=self.log, stderr=subprocess.STDOUT)
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                urllib.request.urlopen(self.url + "/api/health", timeout=1)
                return self
            except Exception:
                if self.proc.poll() is not None:
                    break
                time.sleep(0.2)
        raise RuntimeError("server did not start: " + (self.tmp / f"server-{self.n}.log").read_text("utf-8", "replace"))

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
        if self.proc:
            self.proc.wait()
            self.log.close()
        self.proc = None

    def req(self, method: str, path: str, body=None, headers=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        r = urllib.request.Request(self.url + path, data=data, method=method,
                                   headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, json.loads(resp.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null")


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class ToolTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-tool-"))
        self.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        self.db = MongoClient(MONGO_URI, tz_aware=True)[self.dbname]
        self.addCleanup(lambda: (drop_all(self.db.client, self.dbname), self.db.client.close(), shutil.rmtree(self.tmp, True)))
        self.s = Srv(self.tmp, self.dbname).start()
        self.addCleanup(self.s.stop)

    # ---- helpers
    def factory(self, name: str, shared_agent: bool = False) -> tuple[str, Path, str]:
        """A factory open to the team: b1 with its own AGENTS.md, b2 with an Agent of the library (and b3 with the
        same Agent when shared_agent). Its quoted name, its folder and the Agent's id."""
        s, ag = self.s.req("POST", "/api/agents", {"name": "นักเขียน", "category": name, "total": 2, "def": {
            "type": "agent", "provider": "codex", "agents_md": MD}})
        self.assertEqual(s, 200, ag)
        s, r = self.s.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)

        def box(nid, label, ex):
            return {"id": nid, "kind": "box", "parent": None, "label": label, "x": 10, "y": 20,
                    "inputs": [{"id": "in", "name": "เข้า", "required": True}], "outputs": [{"id": "out", "name": "ออก"}], "executor": ex}
        lib = {"type": "agent", "provider": "codex", "agents_md": MD, "agent": {"id": ag["id"], "name": "นักเขียน"}}
        nodes = [box("b1", "1 คัดข่าว", {"type": "agent", "provider": "codex", "agents_md": MD}), box("b2", "2 เขียน", lib)]
        if shared_agent:
            nodes.append(box("b3", "3 เขียนอีกมุม", lib))
        q = quote(name)
        s, r2 = self.s.req("PUT", f"/api/flows/{q}", {"schema": "anvil-flow/1", "name": name, "nodes": nodes, "edges": []})
        self.assertEqual(s, 200, r2)
        self.assertEqual(self.s.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        return q, Path(r["path"]), ag["id"]

    def member(self, name: str = "แนน", role: str = "edit") -> tuple[dict, dict]:
        """An approved member: (their web headers, their member record)."""
        s, m = self.s.req("POST", "/api/members/request", {"name": name}, FAR)
        self.assertEqual(s, 200, m)
        self.assertEqual(self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": role})[0], 200)
        return {**FAR, "X-Member-Key": m["key"]}, m

    def tool_key(self, web: dict) -> dict:
        s, t = self.s.req("POST", "/api/team/tool/ticket", None, web)
        self.assertEqual(s, 200, t)
        s, j = self.s.req("POST", "/api/team/tool/join", {"ticket": t["ticket"]}, {**FAR, "X-Anvil-Tool": VERSION})
        self.assertEqual(s, 200, j)
        return {**FAR, "X-Anvil-Tool": VERSION, "X-Anvil-Tool-Key": j["key"]}

    def change(self, q: str, box: str, base: dict, old: str, new: str, tool: dict, why: str = "ทดสอบ", rid: str | None = None,
               rollback: list | None = None, scope: str | None = None):
        body = {"base": {box: base}, "changes": [{"do": "edit_text", "box": box, "old": old, "new": new}]}
        s, tried = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)
        self.assertEqual(s, 200, tried)
        full = {**body, "request_id": rid or uuid.uuid4().hex, "why": why, "scope": scope or tried["scope"], "rollback": rollback or []}
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        return s, done, full, tried

    def folder_md(self, folder: Path, box: str) -> str:
        from anvil.projects import read_project
        flow = read_project(self.db, folder)["flow"]
        return next(n for n in flow["nodes"] if n["id"] == box)["executor"]["agents_md"]

    def room_md(self, q: str, box: str) -> str:
        s, r = self.s.req("POST", f"/api/live/{q}/sync", {"cid": f"look-{uuid.uuid4().hex[:6]}", **IDLE})
        self.assertEqual(s, 200, r)
        return next(n for n in r["doc"]["nodes"] if n["id"] == box)["executor"]["agents_md"]

    def library_md(self, aid: str) -> str:
        return self.db.agents.find_one({"_id": aid})["def"]["agents_md"]

    def history(self, name: str) -> list[dict]:
        s, h = self.s.req("GET", f"/api/projects/{quote(name)}/edits")
        self.assertEqual(s, 200, h)
        return [e for e in h["entries"] if e["text"].startswith("🧰")]

    # ---- the key
    def test_1_the_key_goes_with_the_member(self):
        q, _folder, _aid = self.factory("กุญแจ")
        web, m = self.member()
        s, t = self.s.req("POST", "/api/team/tool/ticket", None, web)
        self.assertEqual(s, 200, t)
        join = lambda ticket, v=VERSION: self.s.req("POST", "/api/team/tool/join", {"ticket": ticket}, {**FAR, "X-Anvil-Tool": v})  # noqa: E731
        self.assertEqual(join(t["ticket"], "0.0.9")[0], 426, "an old tool is told to download a new one")
        s, j = join(t["ticket"])
        self.assertEqual(s, 200, j)
        self.assertEqual(join(t["ticket"])[0], 403, "a ticket is used once")
        self.assertEqual(join(m["ticket"])[0], 403, "the worker's ticket is not the tool's")
        tool = {**FAR, "X-Anvil-Tool": VERSION, "X-Anvil-Tool-Key": j["key"]}
        s, me = self.s.req("GET", "/api/team/tool/me", None, tool)
        self.assertEqual((s, me["name"], me["versions"]["update"]), (200, "แนน", False), me)
        self.assertEqual(self.s.req("GET", "/api/team/tool/flows", None, tool)[1]["flows"], ["กุญแจ"])
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, {**FAR, "X-Anvil-Tool-Key": j["key"]})[0], 426, "no version: no")
        self.assertEqual(self.s.req("GET", "/api/team/flows", None, {**FAR, "X-Member-Key": j["key"]})[0], 401, "not a member key")
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, {"X-Anvil-Tool": VERSION})[0], 401,
                         "from this machine too: no key, nothing (the tool is never the owner)")
        self.assertEqual(self.s.req("GET", "/api/team/tool/flows/x/boxes/b1", None, {**web, "X-Anvil-Tool": VERSION})[0], 401,
                         "a member key is not the tool's")
        self.assertEqual(self.s.req("POST", f"/api/members/{m['member_id']}/suspend")[0], 200)
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, tool)[0], 403, "suspended: the tool stops at once")
        self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "edit"})
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, tool)[0], 200)

    # ---- one sentence
    def test_2_one_sentence_through_a_members_rights(self):
        name = "แก้ประโยค"
        q, folder, aid = self.factory(name)
        web, m = self.member()
        tool = self.tool_key(web)
        hist0 = len(self.history(name))
        lib0 = self.db.agents.find_one({"_id": aid})
        for box, read_back in (("b1", None), ("b2", aid)):
            hist = len(self.history(name))
            s, b = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{box}", None, tool)
            self.assertEqual(s, 200, b)
            self.assertEqual(b["agents_md"], MD)
            self.assertEqual(b["agent"] is not None, read_back is not None)
            body = {"base": {box: b["base"]}, "changes": [{"do": "edit_text", "box": box, "old": "3 ย่อหน้า", "new": "4 ย่อหน้า"}]}
            # ลอง: nothing at all changes
            s, tried = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)
            self.assertEqual(s, 200, tried)
            self.assertTrue(tried["ok"], tried)
            self.assertEqual(self.room_md(q, box), MD)
            self.assertEqual(self.folder_md(folder, box), MD)
            self.assertEqual(self.db.agents.find_one({"_id": aid}), lib0, "the library as it was, its date too")
            self.assertEqual(len(self.history(name)), hist)
            # ส่งจริง
            full = {**body, "request_id": uuid.uuid4().hex, "why": "ข่าวยาวขึ้น", "scope": tried["scope"], "rollback": []}
            s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
            self.assertEqual(s, 200, done)
            want = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
            self.assertEqual(self.room_md(q, box), want, "the live room")
            self.assertEqual(self.folder_md(folder, box), want, "the folder, before the answer came")
            if read_back:
                self.assertEqual(self.library_md(aid), want, "the library")
            # sent again (the answer lost): the same answer, done once
            s, again = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
            self.assertEqual((s, again), (200, done))
            # the same id with something else: no
            other = {**full, "why": "อย่างอื่น"}
            self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", other, tool)[0], 409)
            # what was read is old now
            s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)
            self.assertEqual((s, r["code"]), (409, "STALE"), r)
        h = self.history(name)
        self.assertEqual(len(h), hist0 + 2, h)
        self.assertTrue(all(e["who"] == "แนน · AI" and "ข่าวยาวขึ้น" in e["text"] for e in h), h)
        self.assertFalse(self.db.members.find_one({"_id": m["member_id"]}).get("role") is None)

    def test_3_what_is_refused(self):
        name = "ไม่รับ"
        q, _folder, _aid = self.factory(name, shared_agent=True)
        web, m = self.member()
        tool = self.tool_key(web)
        read = lambda box: self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{box}", None, tool)[1]  # noqa: E731
        tryit = lambda box, old, new, base=None: self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", {  # noqa: E731
            "base": {box: base or read(box)["base"]}, "changes": [{"do": "edit_text", "box": box, "old": old, "new": new}]}, tool)
        s, r = tryit("b1", "ไม่มีคำนี้", "x")
        self.assertEqual((s, r["code"]), (422, "TEXT_NOT_ONCE"))
        s, r = tryit("b1", "\n", "x")
        self.assertEqual((s, r["code"]), (422, "TEXT_NOT_ONCE"), "found more than once")
        s, r = tryit("b2", "3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual((s, r["code"]), (409, "AGENT_SHARED"))
        self.assertIn("b3", r["detail"])
        s, r = tryit("b9", "x", "y", {"node": "0" * 64, "agent": None})
        self.assertEqual(s, 404)
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", {"base": {}, "changes": [
            {"do": "edit_text", "box": "b1", "old": "a", "new": "b"}]}, tool)
        self.assertEqual(s, 422, "the base must be said")
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", {"base": {"b1": read("b1")["base"]}, "changes": [
            {"do": "edit_text", "box": "b1", "old": "a", "new": "b", "extra": 1}]}, tool)
        self.assertEqual(s, 422, "an unknown key")
        # someone holds the box in the room
        lock = self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan-web", **{**IDLE, "want": ["b1"]}}, web)
        self.assertEqual(lock[0], 200, lock)
        s, r = tryit("b1", "3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual((s, r["code"]), (423, "LOCKED"), r)
        self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan-web", **IDLE}, web)
        # a wrong scope
        s, r, _full, _t = self.change(q, "b1", read("b1")["base"], "3 ย่อหน้า", "4 ย่อหน้า", tool, scope="0" * 64)
        self.assertEqual((s, r["code"]), (409, "SCOPE_CHANGED"))
        # put back to view only after ลอง: ส่งจริง is refused
        b = read("b1")["base"]
        body = {"base": {"b1": b}, "changes": [{"do": "edit_text", "box": "b1", "old": "3 ย่อหน้า", "new": "4 ย่อหน้า"}]}
        s, tried = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)
        self.assertEqual(s, 200, tried)
        self.s.req("POST", f"/api/members/{m['member_id']}/approve", {"role": "view"})
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes",
                          {**body, "request_id": uuid.uuid4().hex, "why": "ทดสอบ", "scope": tried["scope"]}, tool)
        self.assertEqual((s, r["code"]), (403, "MEMBER_VIEW_ONLY"))
        self.assertEqual(self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[0], 200, "reading still works")
        # a factory not open to the team
        self.s.req("POST", f"/api/projects/{q}/team", {"open": False})
        self.assertEqual(self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[0], 404)

    def test_4_an_old_version_only_on_purpose(self):
        name = "รุ่นเก่า"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        base = lambda: self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[1]["base"]  # noqa: E731
        s, r, _f, _t = self.change(q, "b1", base(), "3 ย่อหน้า", "4 ย่อหน้า", tool)
        self.assertEqual(s, 200, r)
        s, r, _f, tried = self.change(q, "b1", base(), "4 ย่อหน้า", "3 ย่อหน้า", tool)
        self.assertEqual(tried["old_versions"][0]["what"], ["AGENTS.md"], tried)
        self.assertEqual((s, r["code"]), (409, "OLD_VERSION"), "the AGENTS.md the box had before")
        self.assertEqual(self.folder_md(folder, "b1"), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        s, r, _f, _t = self.change(q, "b1", base(), "4 ย่อหน้า", "3 ย่อหน้า", tool, why="คุณTop สั่งให้ย้อน", rollback=["b1"])
        self.assertEqual(s, 200, r)
        self.assertEqual(self.folder_md(folder, "b1"), MD)
        self.assertIn("ย้อนรุ่น", self.history(name)[0]["text"])
        s, r, _f, _t = self.change(q, "b1", base(), "3 ย่อหน้า", "5 ย่อหน้า", tool, rollback=["b1"])
        self.assertEqual((s, r["code"]), (422, "NOT_A_ROLLBACK"))

    # ---- the Server stops half way
    def stopped_at(self, state: str, box: str) -> None:
        """Stop the Server right after `state`, start it again, send the same request: once, everywhere the same."""
        name = f"ดับ-{state}-{box}"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{box}", None, tool)[1]["base"]
        body = {"base": {box: base}, "changes": [{"do": "edit_text", "box": box, "old": "3 ย่อหน้า", "new": "4 ย่อหน้า"}]}
        tried = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)[1]
        full = {**body, "request_id": uuid.uuid4().hex, "why": "ทดสอบดับ", "scope": tried["scope"], "rollback": []}
        self.s.stop()
        self.s.start(ANVIL_TEST_TOOL_DIE_AFTER=state)
        with self.assertRaises(Exception, msg="no answer: the Server went down"):
            self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.s.proc.wait(10)
        self.s.stop()
        self.s.start()
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        want = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual(self.folder_md(folder, box), want, "the folder")
        self.assertEqual(self.room_md(q, box), want, "the live room")
        if box == "b2":
            self.assertEqual(self.library_md(aid), want, "the library")
        self.assertEqual(len(self.history(name)), 1, "one change in the history")
        reqs = self.db.client[f"{self.dbname}_f_" + self.db.factory_dbs.find_one({"name": name})["_id"]].change_requests
        self.assertEqual([d["state"] for d in reqs.find()], ["done"])

    def test_5a_stopped_after_the_library(self):
        self.stopped_at("library", "b2")

    def test_5b_stopped_after_the_room(self):
        self.stopped_at("room", "b1")

    def test_5c_stopped_after_the_room_with_an_agent(self):
        self.stopped_at("room", "b2")

    def test_5d_stopped_before_anything(self):
        self.stopped_at("planned", "b2")

    def test_5e_stopped_after_the_folder(self):
        self.stopped_at("folder", "b1")

    def test_5f_finished_at_start_without_being_sent_again(self):
        name = "ดับแล้วเปิด"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b2", None, tool)[1]["base"]
        self.s.stop()
        self.s.start(ANVIL_TEST_TOOL_DIE_AFTER="library")
        with self.assertRaises(Exception):
            self.change(q, "b2", base, "3 ย่อหน้า", "4 ย่อหน้า", tool)
        self.s.proc.wait(10)
        self.s.stop()
        self.assertEqual(self.library_md(aid), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"), "the library was written")
        self.s.start()
        self.assertEqual(self.folder_md(folder, "b2"), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"), "finished as the Server started")
        self.assertEqual(len(self.history(name)), 1)

    def test_5g_someone_changed_it_meanwhile_put_back(self):
        name = "มีคนแก้ระหว่างดับ"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b2", None, tool)[1]["base"]
        self.s.stop()
        self.s.start(ANVIL_TEST_TOOL_DIE_AFTER="library")
        with self.assertRaises(Exception):
            self.change(q, "b2", base, "3 ย่อหน้า", "4 ย่อหน้า", tool)
        self.s.proc.wait(10)
        self.s.stop()
        mine = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        self.db.agents.update_one({"_id": aid}, {"$set": {"def.agents_md": "# คนอื่นแก้\n"}})  # the owner, meanwhile
        self.s.start()
        self.assertEqual(self.library_md(aid), "# คนอื่นแก้\n", "someone else's change stays")
        self.assertNotEqual(self.folder_md(folder, "b2"), mine)
        self.assertEqual(self.history(name), [])


    # ---- Codex 21 Nov 2026 (ฉบับ 4 ตอบ): what the recovery must never do
    def requests_of(self, name: str):
        return self.db.client[f"{self.dbname}_f_" + self.db.factory_dbs.find_one({"name": name})["_id"]].change_requests

    def node_of(self, folder: Path, box: str) -> dict:
        from anvil.projects import read_project
        return next(n for n in read_project(self.db, folder)["flow"]["nodes"] if n["id"] == box)

    def send_dying(self, state: str, q: str, full: dict, tool: dict) -> None:
        """Send `full` to a Server that stops right after `state`; leave it stopped."""
        self.s.stop()
        self.s.start(ANVIL_TEST_TOOL_DIE_AFTER=state)
        with self.assertRaises(Exception, msg="no answer: the Server went down"):
            self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.s.proc.wait(10)
        self.s.stop()

    def tried_body(self, q: str, tool: dict, boxes: list[str], why: str = "ทดสอบดับ") -> dict:
        read = lambda b: self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{b}", None, tool)[1]["base"]  # noqa: E731
        body = {"base": {b: read(b) for b in boxes},
                "changes": [{"do": "edit_text", "box": b, "old": "3 ย่อหน้า", "new": "4 ย่อหน้า"} for b in boxes]}
        s, tried = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)
        self.assertEqual(s, 200, tried)
        return {**body, "request_id": uuid.uuid4().hex, "why": why, "scope": tried["scope"], "rollback": []}

    def test_6a_agent_taken_off_the_box_while_stopped(self):
        """Codex: stopped after the library; meanwhile someone took the Agent off the box and wrote its own words.
        Was: the Agent put back on the box over their words, and 200."""
        from anvil.projects import read_project, write_project
        name = "ถอด Agent ระหว่างดับ"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b2"])
        self.send_dying("library", q, full, tool)
        self.assertEqual(self.library_md(aid), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"), "the library was written")
        flow = read_project(self.db, folder)["flow"]  # the owner, meanwhile, with another program
        for n in flow["nodes"]:
            if n["id"] == "b2":
                n["executor"] = {"type": "agent", "provider": "codex", "agents_md": "# คนเขียนเอง\n"}
        write_project(self.db, folder, flow)
        self.s.start()
        b2 = self.node_of(folder, "b2")
        self.assertEqual((b2["executor"]["agents_md"], b2["executor"].get("agent")), ("# คนเขียนเอง\n", None), "their words stay")
        self.assertEqual(self.room_md(q, "b2"), "# คนเขียนเอง\n")
        self.assertEqual(self.library_md(aid), MD, "what this change wrote in the library went back")
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, r["code"]), (409, "REQUEST_FAILED"), r)
        self.assertEqual(self.history(name), [])

    def test_6b_saved_then_changed_while_stopped(self):
        """Codex: one request of two boxes, stopped after the folder; meanwhile someone changed the second box's
        Agent. Was: 409 REQUEST_FAILED while the first box kept this change's words."""
        name = "บันทึกครบแล้วมีคนแก้"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b1", "b2"])
        self.send_dying("folder", q, full, tool)
        want = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual((self.folder_md(folder, "b1"), self.library_md(aid)), (want, want), "all of it was saved")
        self.db.agents.update_one({"_id": aid}, {"$set": {"def.agents_md": "# คนอื่นแก้ต่อ\n"}})  # the owner, meanwhile
        self.s.start()
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        self.assertTrue(done["done"])
        self.assertIn("2 เขียน", done["changed_since"], done)
        self.assertEqual(self.folder_md(folder, "b1"), want, "what this change saved")
        self.assertEqual(self.library_md(aid), "# คนอื่นแก้ต่อ\n", "and what came after it, both stay")
        self.assertEqual(self.room_md(q, "b2"), "# คนอื่นแก้ต่อ\n")
        self.assertEqual(len(self.history(name)), 1)
        self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool), (200, done), "the same answer again")
        self.assertEqual([d["state"] for d in self.requests_of(name).find()], ["done"])

    def test_6c_stopped_before_anything_keeps_the_request(self):
        """Codex: nothing written is "stopped", not forgotten: the same id with the same change goes on, with another
        change it is refused (it was deleted, so the id could be used again for something else)."""
        name = "ดับก่อนเขียน"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b1"])
        self.send_dying("planned", q, full, tool)
        self.s.start()
        self.assertEqual([d["state"] for d in self.requests_of(name).find()], ["stopped"])
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", {**full, "why": "เนื้อหาอื่น"}, tool)
        self.assertEqual((s, r["code"]), (409, "REQUEST_REUSED"), r)
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        self.assertEqual(self.folder_md(folder, "b1"), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        self.assertEqual([d["state"] for d in self.requests_of(name).find()], ["done"])
        self.assertEqual(len(self.history(name)), 1)

    def test_6d_the_folder_written_then_stopped_before_its_record(self):
        """Codex: the folder has the change, the record still says "room", and while stopped someone changed the box
        with another program. The flow file's mark says it went in: done, and their change stays."""
        from anvil.projects import read_doc, read_project, write_project
        name = "บันทึกแล้วดับก่อนจด"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b1"])
        self.send_dying("written", q, full, tool)
        self.assertEqual(self.requests_of(name).find_one()["state"], "room")
        self.assertIn(self.requests_of(name).find_one()["_id"], read_doc(folder)["tool_changes"], "the mark is in the file")
        flow = read_project(self.db, folder)["flow"]  # the owner, meanwhile, with another program
        for n in flow["nodes"]:
            if n["id"] == "b1":
                n["executor"] = {**n["executor"], "agents_md": "# คนแก้ต่อ\n"}
        write_project(self.db, folder, flow)
        self.s.start()
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        self.assertIn("1 คัดข่าว", done["changed_since"], done)
        self.assertEqual(self.folder_md(folder, "b1"), "# คนแก้ต่อ\n", "their change stays")
        self.assertEqual(self.room_md(q, "b1"), "# คนแก้ต่อ\n")
        self.assertEqual(len(self.history(name)), 1)
        self.assertEqual([d["state"] for d in self.requests_of(name).find()], ["done"])

    def test_6e_stopped_while_putting_back(self):
        """Codex: a put back the folder does not have yet stays to do ("undoing"), and is done after a stop: the folder
        must not keep this change's words for a box whose Agent went back in the library."""
        from anvil.projects import read_project, write_project
        name = "ดับตอนคืนค่า"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b1", "b2"])
        self.send_dying("written", q, full, tool)  # all in the folder; the record still "room"
        want = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual((self.folder_md(folder, "b1"), self.folder_md(folder, "b2")), (want, want))
        flow = read_project(self.db, folder)["flow"]  # meanwhile another program puts back an old file without the mark
        flow.pop("tool_changes", None)
        for n in flow["nodes"]:
            if n["id"] == "b1":
                n["executor"] = {**n["executor"], "agents_md": "# ไฟล์เก่าจากที่อื่น\n"}
        write_project(self.db, folder, flow)
        with self.assertRaises(RuntimeError, msg="recovery puts back, and the Server stops before the folder has it"):
            self.s.start(ANVIL_TEST_TOOL_DIE_AFTER="undo-room")
        self.s.stop()
        self.assertEqual(self.requests_of(name).find_one()["state"], "undoing", "still to do")
        self.assertEqual(self.library_md(aid), MD, "the library went back")
        self.assertEqual(self.folder_md(folder, "b2"), want, "the folder not yet")
        self.s.start()
        self.assertEqual(self.requests_of(name).find_one()["state"], "failed")
        self.assertEqual(self.folder_md(folder, "b2"), MD, "the folder has the put back too")
        self.assertEqual(self.folder_md(folder, "b1"), "# ไฟล์เก่าจากที่อื่น\n", "the other program's stays")
        self.assertEqual(self.library_md(aid), MD)
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, r["code"]), (409, "REQUEST_FAILED"), r)
        self.assertEqual(self.history(name), [])

    def test_6f_an_id_used_again_after_its_record_expired(self):
        """Codex: the history is kept per record, not per member and request_id (a record expires after 7 days)."""
        name = "เลขเดิมหลังหมดอายุ"
        q, _folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        first = self.tried_body(q, tool, ["b1"])
        self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", first, tool)[0], 200)
        self.requests_of(name).delete_many({})  # as the TTL index does after 7 days
        second = {**self.tried_body(q, tool, ["b2"]), "request_id": first["request_id"]}
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", second, tool)
        self.assertEqual(s, 200, r)
        self.assertEqual(len(self.history(name)), 2, "two changes, two entries")

    def test_7_old_versions_wait_when_the_database_fails(self):
        """Codex: an old version the database did not take must not let that version back in later unnoticed, also
        after the Server stopped meanwhile."""
        from anvil.past import WAITING_FILE
        name = "จดรุ่นเก่าไม่ได้"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        flag = self.tmp / "past-fails"
        self.s.stop()
        self.s.start(ANVIL_TEST_PAST_FAILS=str(flag))
        flag.write_text("x")
        five = MD.replace("3 ย่อหน้า", "5 ย่อหน้า")
        op = {"k": "node", "id": "b1", "set": {"executor": {"type": "agent", "provider": "codex", "agents_md": five}}}
        s, r = self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan-web", **IDLE, "ops": [op]}, web)
        self.assertEqual(s, 200, r)
        self.assertEqual(self.room_md(q, "b1"), five, "the edit itself goes in")
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[1]["base"]
        back = {"base": {"b1": base}, "changes": [{"do": "edit_text", "box": "b1", "old": "5 ย่อหน้า", "new": "3 ย่อหน้า"}]}
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
        self.assertEqual((s, r["code"]), (503, "PAST_DUE"), r)
        self.assertTrue((self.tmp / "data" / WAITING_FILE).exists(), "kept on disk too")
        deadline = time.time() + 10
        while self.folder_md(folder, "b1") != five and time.time() < deadline:
            time.sleep(0.3)
        self.assertEqual(self.folder_md(folder, "b1"), five, "the edit is in the folder")
        self.s.stop()  # the Server stops while the database still refuses
        flag.unlink()
        self.s.start()
        back["base"]["b1"] = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[1]["base"]
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
        self.assertEqual(s, 200, r)
        self.assertEqual(r["old_versions"][0]["what"], ["AGENTS.md"], "written after the Server started again, and known")
        self.assertFalse((self.tmp / "data" / WAITING_FILE).exists(), "nothing waits any more")

    def test_7d_a_waiting_file_not_readable_at_start(self):
        """Codex: the file of rows waiting is there but cannot be read when the Server starts. Was: "nothing waits",
        and going back was let through; now refused until the file has been read and written to the database."""
        from anvil.past import WAITING_FILE
        name = "อ่านไฟล์รอจดไม่ได้"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        fails, unreadable = self.tmp / "past-fails", self.tmp / "past-unreadable"
        self.s.stop()
        self.s.start(ANVIL_TEST_PAST_FAILS=str(fails), ANVIL_TEST_PAST_UNREADABLE=str(unreadable))
        fails.write_text("x")
        five = MD.replace("3 ย่อหน้า", "5 ย่อหน้า")
        op = {"k": "node", "id": "b1", "set": {"executor": {"type": "agent", "provider": "codex", "agents_md": five}}}
        s, r = self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan-web", **IDLE, "ops": [op]}, web)
        self.assertEqual(s, 200, r)
        waiting = self.tmp / "data" / WAITING_FILE
        self.assertTrue(waiting.exists())
        deadline = time.time() + 20
        while self.folder_md(folder, "b1") != five and time.time() < deadline:  # the edit in the folder before the stop
            time.sleep(0.5)
        self.assertEqual(self.folder_md(folder, "b1"), five)
        self.s.stop()
        fails.unlink()
        unreadable.write_text("x")  # the database takes rows again; the file cannot be read
        self.s.start(ANVIL_TEST_PAST_UNREADABLE=str(unreadable))
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[1]["base"]
        back = {"base": {"b1": base}, "changes": [{"do": "edit_text", "box": "b1", "old": "5 ย่อหน้า", "new": "3 ย่อหน้า"}]}
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
        self.assertEqual((s, r["code"]), (503, "PAST_DUE"), r)
        self.assertTrue(waiting.exists(), "the file is not written over while not read")
        unreadable.unlink()
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
        self.assertEqual(s, 200, r)
        self.assertEqual(r["old_versions"][0]["what"], ["AGENTS.md"], "read, written and known")
        self.assertFalse(waiting.exists())

    def kept_nowhere(self):
        """The database refuses old versions and the file of rows waiting cannot be written (in place of a full
        disk), from the start of a new Server; a function that ends it."""
        from anvil.past import WAITING_FILE
        flag = self.tmp / "past-fails"
        self.s.stop()
        self.s.start(ANVIL_TEST_PAST_FAILS=str(flag))
        flag.write_text("x")
        blocked = (self.tmp / "data" / WAITING_FILE).with_suffix(".tmp")
        blocked.mkdir()

        def end():
            blocked.rmdir()
            flag.unlink()
        return end

    def test_7e_a_screen_edit_kept_nowhere_is_not_taken(self):
        """Codex: the screen was told saved while the old versions were in memory only (a box of its own and a box
        of a library Agent). Now refused with keep (the screen keeps what was typed and sends it again), nothing
        changed; sent again once they can be kept, it goes in and the old version is known after a restart."""
        from anvil.live import NOT_KEPT_WHY
        name = "จอแก้ตอนจดไม่ได้"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        lib = self.db.agents.find_one({"_id": aid})
        five = MD.replace("3 ย่อหน้า", "5 ย่อหน้า")
        ops = [{"k": "node", "id": "b1", "set": {"executor": {"type": "agent", "provider": "codex", "agents_md": five}}},
               {"k": "node", "id": "b2", "set": {"executor": {**lib["def"], "agents_md": five, "agent": {"id": aid, "name": lib["name"]}}}}]
        end = self.kept_nowhere()
        try:
            s, r = self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan-web", **IDLE, "ops": ops}, web)
            self.assertEqual(s, 200, r)
            fix = {f["id"]: f for f in r["fix"]}
            self.assertEqual((sorted(fix), fix["b1"].get("keep"), fix["b2"].get("keep")), (["b1", "b2"], True, True), r["fix"])
            self.assertEqual(fix["b1"]["why"], NOT_KEPT_WHY)
            self.assertIn("ยังบันทึก Agent ไม่ได้", fix["b2"]["why"])
            self.assertEqual((self.room_md(q, "b1"), self.room_md(q, "b2"), self.library_md(aid)), (MD,) * 3, "not taken")
            time.sleep(QUIET_WRITE)
            self.assertEqual((self.folder_md(folder, "b1"), self.folder_md(folder, "b2")), (MD, MD))
            s, r = self.s.req("PUT", f"/api/agents/{aid}", {"def": {**lib["def"], "agents_md": five}})  # the library page
            self.assertEqual((s, r.get("code")), (503, "OLD_NOT_KEPT"), r)
            self.assertEqual(self.library_md(aid), MD)
        finally:
            end()
        s, r = self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": "nan-web", **IDLE, "ops": ops}, web)  # the screen again
        self.assertEqual((s, r["fix"]), (200, []), r)
        self.assertEqual((self.room_md(q, "b1"), self.library_md(aid)), (five, five))
        deadline = time.time() + 20
        while self.folder_md(folder, "b1") != five and time.time() < deadline:
            time.sleep(0.5)
        self.s.stop()
        self.s.start()
        for b in ("b1", "b2"):
            base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{b}", None, tool)[1]["base"]
            back = {"base": {b: base}, "changes": [{"do": "edit_text", "box": b, "old": "5 ย่อหน้า", "new": "3 ย่อหน้า"}]}
            s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
            self.assertEqual(s, 200, r)
            self.assertEqual(r["old_versions"][0]["what"], ["AGENTS.md"], b)

    def test_7f_a_file_of_another_program_leaves_old_versions(self):
        """Claude, with Codex's round 4: a script that writes the folder over a box (as the one that put the 19 Nov
        rules back did): what the box had is old from then on, as when edited on a screen."""
        from anvil.projects import AGENTS_FILE, read_doc
        name = "ไฟล์โปรแกรมอื่นทับกล่อง"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        self.assertEqual(self.room_md(q, "b1"), MD)
        box_dir = next(n["folder"] for n in read_doc(folder)["nodes"] if n["id"] == "b1")
        five = MD.replace("3 ย่อหน้า", "5 ย่อหน้า")
        (folder / box_dir / AGENTS_FILE).write_text(five, encoding="utf-8")
        deadline = time.time() + 20
        while self.room_md(q, "b1") != five and time.time() < deadline:
            time.sleep(0.5)
        self.assertEqual(self.room_md(q, "b1"), five, "the file came into the room")
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[1]["base"]
        back = {"base": {"b1": base}, "changes": [{"do": "edit_text", "box": "b1", "old": "5 ย่อหน้า", "new": "3 ย่อหน้า"}]}
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
        self.assertEqual(s, 200, r)
        self.assertEqual(r["old_versions"][0]["what"], ["AGENTS.md"])

    def test_7b_an_agents_old_versions_wait_too(self):
        """Codex: the same with a box of a library Agent. Was: the waiting row of the central could not go in the
        file (its .key is a collection), and after a restart going back was not known."""
        from anvil.past import WAITING_FILE
        name = "จดรุ่นเก่าของ Agent ไม่ได้"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        flag = self.tmp / "past-fails"
        self.s.stop()
        self.s.start(ANVIL_TEST_PAST_FAILS=str(flag))
        flag.write_text("x")
        full = self.tried_body(q, tool, ["b2"])
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, r)
        four = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual((self.room_md(q, "b2"), self.library_md(aid), self.folder_md(folder, "b2")), (four,) * 3)
        kept = json.loads((self.tmp / "data" / WAITING_FILE).read_text(encoding="utf-8"))
        self.assertIn(("central", aid), [(w["in"], w["rows"][0]["agent"]) for w in kept], "kept on disk")
        self.s.stop()
        flag.unlink()
        self.s.start()
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b2", None, tool)[1]["base"]
        back = {"base": {"b2": base}, "changes": [{"do": "edit_text", "box": "b2", "old": "4 ย่อหน้า", "new": "3 ย่อหน้า"}]}
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", back, tool)
        self.assertEqual(s, 200, r)
        self.assertEqual(r["old_versions"][0]["what"], ["AGENTS.md"], "known after the restart")
        self.assertFalse((self.tmp / "data" / WAITING_FILE).exists())

    def test_7c_old_versions_kept_nowhere_refuse_the_change(self):
        """Codex: neither the database nor the file can keep the old versions (a full disk): the change is refused
        before it writes anything, not answered "done" with the rows in memory only."""
        name = "จดรุ่นเก่าไม่ได้ทั้งสองที่"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b1", "b2"])
        end = self.kept_nowhere()
        try:
            s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
            self.assertEqual((s, r["code"]), (503, "PAST_DUE"), r)
            self.assertEqual((self.room_md(q, "b1"), self.room_md(q, "b2"), self.library_md(aid)), (MD,) * 3, "nothing changed")
            self.assertEqual((self.folder_md(folder, "b1"), self.folder_md(folder, "b2")), (MD, MD))
            self.assertEqual(list(self.requests_of(name).find()), [], "not even a record")
        finally:
            end()
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, r)
        self.assertEqual(len(self.history(name)), 1)

    @unittest.skipUnless(os.name == "nt", "holds a file open the way Windows refuses to replace it")
    def test_8_an_agent_just_put_on_a_box_in_another_open_room(self):
        """Codex: the other factories are counted from their folders; one open in a room may have put the Agent on a
        box and not written it yet. Its folder is held open here, so it cannot."""
        from anvil.projects import FLOW_FILE
        q, _folder, aid = self.factory("เจ้าของ Agent")
        qb, folder_b, _aid_b = self.factory("อีกโรงงาน")
        web, _m = self.member()
        tool = self.tool_key(web)
        lib = self.db.agents.find_one({"_id": aid})
        with open(folder_b / FLOW_FILE, "rb"):
            op = {"k": "node", "id": "b1", "set": {"executor": {**lib["def"], "agent": {"id": aid, "name": lib["name"]}}}}
            s, r = self.s.req("POST", f"/api/team/live/{qb}/sync", {"cid": "nan-b", **IDLE, "ops": [op]}, web)
            self.assertEqual(s, 200, r)
            time.sleep(QUIET_WRITE)  # the room has tried to write its folder, and could not
            from anvil.agents import uses
            self.assertNotIn("อีกโรงงาน", uses(self.tmp / "nothing", {"อีกโรงงาน": folder_b / FLOW_FILE}).get(aid) or {})
            base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b2", None, tool)[1]["base"]
            s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", {"base": {"b2": base}, "changes": [
                {"do": "edit_text", "box": "b2", "old": "3 ย่อหน้า", "new": "4 ย่อหน้า"}]}, tool)
            self.assertEqual((s, r.get("code")), (409, "AGENT_SHARED"), r)
            self.assertIn("อีกโรงงาน", r["detail"])

    @unittest.skipUnless(os.name == "nt", "holds a file open the way Windows refuses to replace it")
    def test_9_a_file_that_came_in_while_saving(self):
        """Codex: the room takes a file of another program in first when it writes; "done" only when the change is
        still there after it."""
        from anvil.projects import AGENTS_FILE, FLOW_FILE, read_doc
        name = "ไฟล์เข้ามาระหว่างบันทึก"
        q, folder, _aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b1"])
        held = open(folder / FLOW_FILE, "rb")
        try:
            s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
            self.assertEqual((s, r["code"]), (503, "NOT_IN_FOLDER"), r)
            box_dir = next(n["folder"] for n in read_doc(folder)["nodes"] if n["id"] == "b1")
            (folder / box_dir / AGENTS_FILE).write_text("# โปรแกรมอื่น\n", encoding="utf-8")
            deadline = time.time() + 20
            while self.room_md(q, "b1") != "# โปรแกรมอื่น\n" and time.time() < deadline:
                time.sleep(0.5)
            self.assertEqual(self.room_md(q, "b1"), "# โปรแกรมอื่น\n", "the file came into the room")
        finally:
            held.close()
        deadline = time.time() + 20
        while time.time() < deadline and self.requests_of(name).find_one()["state"] not in ("done", "failed"):
            time.sleep(0.5)
        self.assertEqual(self.requests_of(name).find_one()["state"], "failed")
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, r["code"]), (409, "REQUEST_FAILED"), r)
        self.assertIn("โปรแกรมอื่น", r["detail"])
        self.assertEqual(self.folder_md(folder, "b1"), "# โปรแกรมอื่น\n")
        self.assertNotIn(self.requests_of(name).find_one()["_id"], read_doc(folder).get("tool_changes") or {},
                         "the file that came in took the mark away")
        self.assertEqual(self.history(name), [])


class PastWaitingTests(unittest.TestCase):
    """past.py alone: a row waits until the database has taken it (Codex 21 Nov 2026: while one flush was writing, a
    second said "all written", and test_7 once found no old version)."""

    def test_a_flush_running_elsewhere_is_waited_for(self):
        import threading
        from anvil import past

        writing, go = threading.Event(), threading.Event()

        class Coll:
            full_name = "fake.box_past"

            def create_index(self, *a, **k):
                pass

            def insert_many(self, rows, ordered=True):
                writing.set()
                go.wait(10)
                raise OSError("still down")

        class Db(dict):
            pass
        db = Db(box_past=Coll())
        with past._waiting_lock:
            past._waiting.append({"id": "w1", "field": "box", "factory": None, "flow": None,
                                  "rows": [{"box": "b1", "sha": "0" * 64, "what": "AGENTS.md", "at": None, "by": ""}], "db": db})
        try:
            first = threading.Thread(target=past.flush)
            first.start()
            self.assertTrue(writing.wait(10))
            second: list[bool] = []
            t = threading.Thread(target=lambda: second.append(past.flush()))
            t.start()
            t.join(0.5)
            self.assertTrue(t.is_alive(), "the second flush waits for the first")
            go.set()
            first.join(10)
            t.join(10)
            self.assertEqual(second, [False], "and does not say all written")
            self.assertTrue(past.due())
        finally:
            go.set()
            with past._waiting_lock:
                past._waiting[:] = [w for w in past._waiting if w["id"] != "w1"]


class ToolMarksTests(unittest.TestCase):
    """live.mark alone (Codex 21 Nov 2026: with 21 marks the first was cut off while its record was still open)."""

    def test_the_marks_of_open_records_all_stay(self):
        from types import SimpleNamespace
        from anvil import live
        room = SimpleNamespace(meta={})
        n = live.KEEP_MARKS + 5
        for i in range(n):
            live.mark(room, f"r{i}", ["b1"], {f"r{j}" for j in range(i + 1)})  # all still open
        self.assertEqual(len(room.meta[live.TOOL_MARKS]), n)
        self.assertTrue(live.marked(room, "r0"))
        live.mark(room, "new", ["b2"], {"r0", "r3"})  # the others finished meanwhile
        marks = room.meta[live.TOOL_MARKS]
        self.assertEqual(len(marks), live.KEEP_MARKS)
        self.assertTrue(all(k in marks for k in ("r0", "r3", "new")), list(marks))
        self.assertNotIn("r1", marks, "the oldest finished ones go first")
        self.assertIn(f"r{n - 1}", marks)


class McpArgsTests(unittest.TestCase):
    """The MCP alone (no Server): what the AI sends is taken exactly, and a change whose answer never came is sent
    again with the same request_id (Codex 21 Nov 2026)."""

    def setUp(self):
        import importlib
        self.m = importlib.import_module("aitool.anvil_mcp")

    def call_tool(self, tools, name, **args):
        r = self.m.handle(tools, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
        return r["result"]["isError"], json.loads(r["result"]["content"][0]["text"])

    def test_rollback_must_be_true_or_false(self):
        tools = self.m.Tools()
        bad, r = self.call_tool(tools, "apply_edit_text", factory="f", box="b1", old="a", new="b", why="ทดสอบ", rollback="false")
        self.assertTrue(bad)
        self.assertIn("rollback ต้องเป็น boolean", r["refused"])
        bad, r = self.call_tool(tools, "read_box", factory="f", box=7)
        self.assertTrue(bad and "box ต้องเป็น string" in r["refused"], r)
        bad, r = self.call_tool(tools, "read_box", factory="f", box="b1", extra="x")
        self.assertTrue(bad and "ไม่รู้จัก extra" in r["refused"], r)

    def test_an_answer_that_never_came_keeps_its_id(self):
        import urllib.error as ue
        m = self.m
        tools = m.Tools()
        tools.bases[("f", "b1")] = {"node": "0" * 64, "agent": None}
        sent, answers = [], [ue.URLError("down")] * (m.RETRIES + 1) + [{"done": True}]

        def fake_call(server, key, method, path, body=None):
            sent.append(body["request_id"])
            a = answers.pop(0)
            if isinstance(a, Exception):
                raise a
            return a
        tools._server = lambda: ("http://x", "k")
        tools.tried[tools._what("f", "b1", "a", "b")[0]] = {"scope": "1" * 64}
        old_call, old_sleep = m.call, m.time.sleep
        m.call, m.time.sleep = fake_call, lambda s: None
        try:
            with self.assertRaises(m.ToolFail):
                tools.apply_edit_text("f", "b1", "a", "b", "ทดสอบ")
            self.assertEqual(tools.apply_edit_text("f", "b1", "a", "b", "ทดสอบ"), {"done": True})
        finally:
            m.call, m.time.sleep = old_call, old_sleep
        self.assertEqual(len(set(sent)), 1, "every send of that change has one request_id")
        self.assertEqual(len(sent), m.RETRIES + 2)
        self.assertEqual(tools.unknown, {})


class ErrorsOneByOneTests(unittest.TestCase):
    """"No new error" compares errors one by one (Codex 21 Nov 2026: FORM_FILE is said for the rules file and for the
    schema file of one box; fixing one and breaking the other keeps the count)."""

    def test_one_fixed_one_broken_is_a_new_error(self):
        from anvil.toolchange import _error_keys
        rules = {"level": "error", "code": "FORM_FILE", "node": "b1", "edge": None, "message": "กล่อง 1: ต้องมีไฟล์ rules (.py)"}
        schema = {**rules, "message": "กล่อง 1: ต้องมีไฟล์ schema (.json)"}
        warn = {**rules, "level": "warning", "code": "X"}
        self.assertEqual(sum((_error_keys([schema]) - _error_keys([rules])).values()), 1)
        self.assertEqual(sum((_error_keys([rules, warn]) - _error_keys([rules])).values()), 0, "warnings do not count")
        self.assertEqual(sum((_error_keys([rules, rules]) - _error_keys([rules])).values()), 1, "twice is one more")


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class McpTests(unittest.TestCase):
    """The MCP of the zip (aitool/anvil_mcp.py), as Claude / Codex start it: join once, then tools over stdio."""

    def setUp(self):
        from pymongo import MongoClient
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-mcp-"))
        self.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        self.db = MongoClient(MONGO_URI, tz_aware=True)[self.dbname]
        self.addCleanup(lambda: (drop_all(self.db.client, self.dbname), self.db.client.close(), shutil.rmtree(self.tmp, True)))
        self.s = Srv(self.tmp, self.dbname).start()
        self.addCleanup(self.s.stop)

    def test_join_then_edit_one_sentence(self):
        t = ToolTests("test_1_the_key_goes_with_the_member")
        t.s, t.db = self.s, self.db
        q, folder, _aid = t.factory("ผ่าน MCP")
        web, _m = t.member("ฝน")
        ticket = self.s.req("POST", "/api/team/tool/ticket", None, web)[1]["ticket"]
        mcp = SERVER_DIR / "aitool" / "anvil_mcp.py"
        env = {**os.environ, "ANVIL_AI_HOME": str(self.tmp / "ai-home"), "PYTHONIOENCODING": "utf-8"}
        j = subprocess.run([sys.executable, str(mcp), "--join", ticket, "--server", self.s.url], env=env, capture_output=True, timeout=60)
        self.assertEqual(j.returncode, 0, j.stderr.decode("utf-8", "replace"))
        raw = (self.tmp / "ai-home" / "settings.json").read_text(encoding="utf-8")
        self.assertNotIn("ak_", raw, "the key is not kept as plain text") if os.name == "nt" else None
        p = subprocess.Popen([sys.executable, str(mcp)], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdin.close(), p.stdout.close()))
        n = [0]

        def rpc(method, params=None):
            n[0] += 1
            p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": n[0], "method": method, "params": params or {}}) + "\n").encode())
            p.stdin.flush()
            return json.loads(p.stdout.readline())

        def tool(name, **args):
            r = rpc("tools/call", {"name": name, "arguments": args})["result"]
            return r["isError"], json.loads(r["content"][0]["text"])

        init = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})
        self.assertEqual(init["result"]["protocolVersion"], "2025-06-18")
        p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        names = [x["name"] for x in rpc("tools/list")["result"]["tools"]]
        self.assertEqual(names, ["anvil_status", "list_factories", "read_box", "try_edit_text", "apply_edit_text"])
        bad, st = tool("anvil_status")
        self.assertEqual((bad, st["name"]), (False, "ฝน"), st)
        bad, r = tool("try_edit_text", factory="ผ่าน MCP", box="b1", old="3 ย่อหน้า", new="4 ย่อหน้า")
        self.assertTrue(bad and "read_box" in r["refused"], "read first")
        bad, b = tool("read_box", factory="ผ่าน MCP", box="b1")
        self.assertFalse(bad, b)
        self.assertNotIn("base", b, "the tool keeps the base, the AI does not carry it")
        bad, r = tool("apply_edit_text", factory="ผ่าน MCP", box="b1", old="3 ย่อหน้า", new="4 ย่อหน้า", why="x")
        self.assertTrue(bad and "try_edit_text" in r["refused"], "try first")
        bad, r = tool("try_edit_text", factory="ผ่าน MCP", box="b1", old="3 ย่อหน้า", new="4 ย่อหน้า")
        self.assertFalse(bad, r)
        bad, r = tool("apply_edit_text", factory="ผ่าน MCP", box="b1", old="3 ย่อหน้า", new="4 ย่อหน้า", why="ทดลองผ่าน MCP")
        self.assertFalse(bad, r)
        self.assertTrue(r["done"])
        self.assertEqual(t.folder_md(folder, "b1"), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        self.assertEqual(t.history("ผ่าน MCP")[0]["who"], "ฝน · AI")
        bad, r = tool("try_edit_text", factory="ผ่าน MCP", box="b1", old="4 ย่อหน้า", new="5 ย่อหน้า")
        self.assertTrue(bad and "read_box" in r["refused"], "after a change, read again")


if __name__ == "__main__":
    unittest.main()
