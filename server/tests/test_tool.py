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

VERSION = "0.5.0"  # = toolchange.TOOL_LATEST and aitool VERSION (item 228)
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
        same Agent when shared_agent). Its quoted name, its folder and the Agent's id (in this factory's own library,
        phase 7 item 203: so the factory first)."""
        s, r = self.s.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        s, ag = self.s.req("POST", f"/api/flows/{quote(name)}/agents", {"name": "นักเขียน", "category": "เขียนข่าว", "total": 2, "def": {
            "type": "agent", "provider": "codex", "agents_md": MD}})
        self.assertEqual(s, 200, ag)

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

    def lib(self, name: str):
        """The Agent library of this factory: the "agents" of its own database (phase 7 item 203; the central one has
        none, and self.db is the plain central database, which would read an empty collection without saying so)."""
        from anvil import store
        f = store.for_flow(self.db, name, create=False)
        self.assertIsNotNone(f, f"no factory {name}")
        return f.agents

    def agent_doc(self, aid: str, name: str | None = None) -> dict | None:
        """An Agent as a library has it: factory `name`'s, or (no name) the one factory's whose library has this id.
        A test with more than one factory says which: the same id may be in two (a box of B pointing at A's id)."""
        if name is not None:
            return self.lib(name).find_one({"_id": aid})
        from anvil import store
        found = [(f.flow, d) for f in store.all_factories(self.db) if (d := f.agents.find_one({"_id": aid}))]
        self.assertEqual(len(found), 1, f"{aid} in the libraries of {[n for n, _ in found]}: say which factory")
        return found[0][1]

    def library_md(self, aid: str, name: str | None = None) -> str:
        return self.agent_doc(aid, name)["def"]["agents_md"]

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
        lib0 = self.agent_doc(aid)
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
            self.assertEqual(self.agent_doc(aid), lib0, "the library as it was, its date too")
            self.assertEqual(len(self.history(name)), hist)
            # ส่งจริง
            full = {**body, "request_id": uuid.uuid4().hex, "why": "ข่าวยาวขึ้น", "scope": tried["scope"], "rollback": []}
            s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
            self.assertEqual(s, 200, done)
            told = [{"do": "edit_text", "box": box, "label": b["label"], "what": "AGENTS.md: เปลี่ยน 9 ตัวอักษร เป็น 9 ตัวอักษร"}]
            self.assertEqual((tried["changes"], done["changes"]), (told, told), "each change asked, said")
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
        self.lib(name).update_one({"_id": aid}, {"$set": {"def.agents_md": "# คนอื่นแก้\n"}})  # the owner, meanwhile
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
        self.lib(name).update_one({"_id": aid}, {"$set": {"def.agents_md": "# คนอื่นแก้ต่อ\n"}})  # the owner, meanwhile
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
        lib = self.agent_doc(aid)
        five = MD.replace("3 ย่อหน้า", "5 ย่อหน้า")
        from anvil.agent_refs import agent_rev
        r0 = agent_rev(lib["name"], lib["def"])  # the version the screen's copy is (item 189 step 2ก)
        ops = [{"k": "node", "id": "b1", "set": {"executor": {"type": "agent", "provider": "codex", "agents_md": five}}},
               {"k": "node", "id": "b2", "set": {"executor": {**lib["def"], "agents_md": five, "agent": {"id": aid, "name": lib["name"], "rev": r0}}}}]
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
            s, r = self.s.req("PUT", f"/api/flows/{q}/agents/{aid}", {"def": {**lib["def"], "agents_md": five}, "base": r0})  # the library page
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

    def test_8_an_agent_id_put_on_a_box_in_another_room_is_that_factorys(self):
        """Was (Codex): another factory's room that put the Agent on a box counted as sharing it (AGENT_SHARED).
        Phase 7 item 203: each factory has its own library, so B's box with A's id holds B's Agent (its room made one
        with that id in B's library): A's change goes on its own and leaves B's box and B's Agent as they were."""
        q, _folder, aid = self.factory("เจ้าของ Agent")
        qb, _folder_b, _aid_b = self.factory("อีกโรงงาน")
        web, _m = self.member()
        tool = self.tool_key(web)
        lib = self.agent_doc(aid, "เจ้าของ Agent")
        op = {"k": "node", "id": "b1", "set": {"executor": {**lib["def"], "agent": {"id": aid, "name": lib["name"]}}}}
        s, r = self.s.req("POST", f"/api/team/live/{qb}/sync", {"cid": "nan-b", **IDLE, "ops": [op]}, web)
        self.assertEqual(s, 200, r)
        self.assertEqual(self.library_md(aid, "อีกโรงงาน"), MD, "B's library has an Agent of that id of its own")
        b = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b2", None, tool)[1]
        self.assertEqual((b["agent"]["shared"], b["agent"]["boxes"]), (False, ["เจ้าของ Agent/b2"]), b["agent"])
        s, done, _full, tried = self.change(q, "b2", b["base"], "3 ย่อหน้า", "4 ย่อหน้า", tool)
        self.assertEqual(s, 200, done)
        self.assertFalse([t for t in tried["touches"] if "อีกโรงงาน" in t], tried["touches"])
        self.assertEqual(self.library_md(aid, "เจ้าของ Agent"), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        time.sleep(1.5)  # a live tick or two: nothing of A's change reaches B
        self.assertEqual((self.room_md(qb, "b1"), self.library_md(aid, "อีกโรงงาน")), (MD, MD), "B's box and Agent stay")
        self.assertEqual(self.history("อีกโรงงาน"), [])

    # ---- step 3: boxes and pipes (plan data/เครื่องมือAIทีม/แผนขั้น3.md · Codex 21 Nov 2026)
    def flow_b(self, name: str, big: bool = False) -> tuple[str, Path]:
        """A factory open to the team, as Part 2 พาร์ท B has it: in group g4, s3_3 takes two pipes on "in" already
        (from vs, and back from qc's "redo" at most once). Across groups: a1 → b1 and a2 → b2 through people's group
        ports; gC's way in leads to c1 and c2 both; t1 at the top."""
        s, r = self.s.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        ai = {"type": "agent", "provider": "codex", "agents_md": MD}

        def box(nid, parent, ins=("in",), outs=("out",), x=10, y=20):
            names = {"in": "เข้า", "out": "ออก", "redo": "ทำใหม่", "pass": "ผ่าน"}
            return {"id": nid, "kind": "box", "parent": parent, "label": f"กล่อง {nid}", "x": x, "y": y,
                    "inputs": [{"id": p, "name": names.get(p, p), "required": True} for p in ins],
                    "outputs": [{"id": p, "name": names.get(p, p)} for p in outs], "executor": ai}

        def group(gid, ins=(), outs=()):
            return {"id": gid, "kind": "group", "parent": None, "label": f"กรุ๊ป {gid}", "x": 0, "y": 0, "w": 800, "h": 300,
                    "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs], "collapsed": False}

        def edge(eid, a, ap, b, bp, hops=None):
            return {"id": eid, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}, **({"maxHops": hops} if hops else {})}
        nodes = [group("g4"), box("vs", "g4"), box("s3_3", "g4", y=150), box("qc", "g4", outs=("pass", "redo"), y=300),
                 group("gA", outs=("p_oa", "p_oa2")), box("a1", "gA"), box("a2", "gA", y=150),
                 group("gB", ins=("p_ib", "p_ib2")), box("b1", "gB"), box("b2", "gB", y=150),
                 group("gC", ins=("p_ic",)), box("c1", "gC"), box("c2", "gC", y=150), box("t1", None, y=900)]
        edges = [edge("e_vs", "vs", "out", "s3_3", "in"), edge("e_redo", "qc", "redo", "s3_3", "in", 1),
                 edge("e_s3qc", "s3_3", "out", "qc", "in"),
                 edge("e_a1", "a1", "out", "gA", "p_oa"), edge("e_ab", "gA", "p_oa", "gB", "p_ib"), edge("e_b1", "gB", "p_ib", "b1", "in"),
                 edge("e_a2", "a2", "out", "gA", "p_oa2"), edge("e_ab2", "gA", "p_oa2", "gB", "p_ib2"), edge("e_b2", "gB", "p_ib2", "b2", "in"),
                 edge("e_c1", "gC", "p_ic", "c1", "in"), edge("e_c2", "gC", "p_ic", "c2", "in")]
        if big:  # as big as Part 1 (125 boxes, 367 pipes)
            for g in range(5):
                nodes.append(group(f"big{g}"))
                for i in range(25):
                    nodes.append(box(f"k{g}_{i}", f"big{g}", outs=("out", "redo", "pass"), y=i * 120))
                for i in range(24):
                    for k, p in enumerate(("out", "redo", "pass")):
                        edges.append(edge(f"ek{g}_{i}_{k}", f"k{g}_{i}", p, f"k{g}_{i + 1}", "in"))
        q = quote(name)
        s, r2 = self.s.req("PUT", f"/api/flows/{q}", {"schema": "anvil-flow/1", "name": name, "nodes": nodes, "edges": edges})
        self.assertEqual(s, 200, r2)
        self.assertEqual(self.s.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        return q, Path(r["path"])

    def flow_file(self, folder: Path) -> dict:
        from anvil.projects import read_project
        return read_project(self.db, folder)["flow"]

    def shape(self, folder: Path) -> tuple[dict, dict]:
        """The flow's boxes and pipes as the folder has them (the tool's marks aside)."""
        f = self.flow_file(folder)
        return {n["id"]: n for n in f["nodes"]}, {e["id"]: e for e in f["edges"]}

    def tried(self, q: str, tool: dict, changes: list, base: dict | None = None, why: str = "ทดสอบขั้น 3") -> tuple[int, dict, dict]:
        body = {"base": base or {}, "changes": changes}
        s, t = self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)
        return s, t, {**body, "request_id": uuid.uuid4().hex, "why": why, "scope": t.get("scope") if s == 200 else "0" * 64, "rollback": []}

    def send(self, q: str, tool: dict, changes: list, base: dict | None = None) -> tuple[int, dict, dict]:
        s, t, full = self.tried(q, tool, changes, base)
        self.assertEqual(s, 200, t)
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        return s, done, full

    GATE_IN = [{"do": "add_gate", "key": "entry", "gate": "receive", "label": "ทางเข้าทดสอบ · Part 2", "group": "g4", "config": {}},
               {"do": "connect", "from": {"box": "entry", "port": "ออก"}, "to": {"box": "s3_3", "port": "เข้า"}}]

    def test_s3a_a_gate_and_a_pipe_in_one_group(self):
        """พาร์ท B: a receive gate in g4, piped into s3_3's "in", which has two pipes already: those two stay as they
        were, value for value (Codex)."""
        name = "พาร์ทB เกตทดสอบ"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        nodes0, edges0 = self.shape(folder)
        s, t, full = self.tried(q, tool, self.GATE_IN)
        self.assertEqual(s, 200, t)
        self.assertTrue(t["ok"], t)
        self.assertEqual(t["pieces"]["boxes_added"], 1, t)
        self.assertEqual(t["pieces"]["pipes_added"], 1, t)
        self.assertEqual(self.shape(folder), (nodes0, edges0), "ลอง: nothing changes")
        told = [{"do": "add_gate", "what": "เพิ่มเกต ทางเข้าทดสอบ · Part 2 ในกรุ๊ป กรุ๊ป g4"},
                {"do": "connect", "what": "ต่อท่อ ทางเข้าทดสอบ · Part 2 · ออก → กล่อง s3_3 · เข้า"}]
        self.assertEqual(t["changes"], told, "a gate and a pipe are changes too: not an empty list (the pilot, 21 Nov 2026)")
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        self.assertEqual(done["changes"], told)
        gid = done["made"]["entry"]
        nodes, edges = self.shape(folder)
        gate = nodes[gid]
        self.assertEqual((gate["kind"], gate["parent"], gate["gate"], gate["inputs"], [p["id"] for p in gate["outputs"]]),
                         ("gate", "g4", {"type": "receive", "autostart": False}, [], ["out"]), "does not start runs by itself")
        self.assertEqual({k: v for k, v in edges.items() if k in edges0}, edges0, "every pipe there before, as it was")
        new = [e for k, e in edges.items() if k not in edges0]
        self.assertEqual([(e["from"], e["to"]) for e in new], [({"node": gid, "port": "out"}, {"node": "s3_3", "port": "in"})])
        self.assertEqual({k: v for k, v in nodes.items() if k not in (gid, "g4")}, {k: v for k, v in nodes0.items() if k != "g4"},
                         "no other box changed")
        self.assertEqual({**nodes["g4"], "h": 300}, nodes0["g4"], "the group only grew to hold the gate")
        self.assertGreater(gate["y"], max(n["y"] for n in nodes0.values() if n.get("parent") == "g4"), "below the boxes there")
        self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool), (200, done), "sent again: the same ids")
        self.assertEqual(len(self.shape(folder)[0]), len(nodes0) + 1, "one gate, not two")
        h = self.history(name)
        self.assertEqual(len(h), 1, h)
        self.assertIn("เพิ่มเกต ทางเข้าทดสอบ · Part 2", h[0]["text"])
        self.assertIn("ต่อท่อ", h[0]["text"])
        s, f = self.s.req("GET", f"/api/team/tool/flows/{q}", None, tool)
        self.assertEqual(s, 200, f)
        self.assertIn(f"ทางเข้าทดสอบ · Part 2 · ออก → กล่อง s3_3 · เข้า", [p["says"] for p in f["pipes"]])
        redo = [p for p in f["pipes"] if p["from"] == {"box": "qc", "port": "redo"}]
        self.assertEqual([p.get("max_hops") for p in redo], [1], "the way back still at most once")

    def test_s3b_a_third_pipe_across_groups_then_taken_away(self):
        """Codex: two pipes across groups; a third added and taken away: the first two, and every group port, as they
        were to the letter. A group port that leads to two boxes is not used for a pipe meant for one."""
        name = "ท่อข้ามกรุ๊ป"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        before = self.shape(folder)
        third = {"from": {"box": "a1", "port": "ออก"}, "to": {"box": "b2", "port": "เข้า"}}
        s, done, _f = self.send(q, tool, [{"do": "connect", **third}])
        self.assertEqual(s, 200, done)
        nodes, edges = self.shape(folder)
        self.assertEqual(nodes, before[0], "the group ports there are used (each carries what it carried, and more)")
        added = [e for k, e in edges.items() if k not in before[1]]
        self.assertEqual([(e["from"], e["to"]) for e in added], [({"node": "gA", "port": "p_oa"}, {"node": "gB", "port": "p_ib2"})])
        ways = {p["says"] for p in self.s.req("GET", f"/api/team/tool/flows/{q}", None, tool)[1]["pipes"]}
        self.assertTrue({"กล่อง a1 · ออก → กล่อง b1 · เข้า", "กล่อง a2 · ออก → กล่อง b2 · เข้า", "กล่อง a1 · ออก → กล่อง b2 · เข้า"} <= ways, ways)
        s, done, _f = self.send(q, tool, [{"do": "disconnect", **third}])
        self.assertEqual(s, 200, done)
        self.assertEqual(self.shape(folder), before, "taken away: as it was to the letter")
        # gC's way in leads to c1 and c2: a pipe for c1 only gets a port of its own, and loses it when it goes
        to_c1 = {"from": {"box": "t1", "port": "ออก"}, "to": {"box": "c1", "port": "เข้า"}}
        s, done, _f = self.send(q, tool, [{"do": "connect", **to_c1}])
        self.assertEqual(s, 200, done)
        gc = self.shape(folder)[0]["gC"]
        self.assertEqual(len(gc["inputs"]), 2, gc)
        self.assertTrue(gc["inputs"][1]["id"].startswith("tp_"), gc)
        ways = {p["says"] for p in self.s.req("GET", f"/api/team/tool/flows/{q}", None, tool)[1]["pipes"]}
        self.assertIn("กล่อง t1 · ออก → กล่อง c1 · เข้า", ways)
        self.assertNotIn("กล่อง t1 · ออก → กล่อง c2 · เข้า", ways, "not to c2 as well")
        s, done, _f = self.send(q, tool, [{"do": "disconnect", **to_c1}])
        self.assertEqual(s, 200, done)
        self.assertEqual(self.shape(folder), before, "the tool's own port went with its pipe")

    def test_s3c_a_box_removed_with_its_pipes(self):
        name = "ลบกล่อง"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        s, r, _f = self.tried(q, tool, [{"do": "remove_box", "box": "b1"}])
        self.assertEqual((s, r["code"]), (422, "BASE"), "what was not read is not removed")
        points0 = len(self.s.req("GET", f"/api/projects/{q}/edits")[1]["points"])
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, tool)[1]["base"]
        nodes0, edges0 = self.shape(folder)
        s, done, _f = self.send(q, tool, [{"do": "remove_box", "box": "b1"}], {"b1": base})
        self.assertEqual(s, 200, done)
        nodes, edges = self.shape(folder)
        self.assertNotIn("b1", nodes)
        self.assertEqual(set(edges0) - set(edges), {"e_b1"}, "its own pipe, no other")
        self.assertEqual(nodes["gB"], nodes0["gB"], "people's group ports stay, even with nothing left")
        points = self.s.req("GET", f"/api/projects/{q}/edits")[1]["points"]
        self.assertGreaterEqual(len(points), max(points0, 1))
        self.assertEqual(points[0]["edges"], len(edges0), "the newest point to go back to: as it was before")
        self.assertIn("ลบกล่อง กล่อง b1", self.history(name)[0]["text"])
        # a gate is read and removed the same way; a tool's group port left with nothing goes with it
        s, done, _f = self.send(q, tool, [{"do": "connect", "from": {"box": "t1", "port": "ออก"}, "to": {"box": "c1", "port": "เข้า"}}])
        self.assertEqual(s, 200, done)
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/t1", None, tool)[1]["base"]
        s, done, _f = self.send(q, tool, [{"do": "remove_box", "box": "t1"}], {"t1": base})
        self.assertEqual(s, 200, done)
        self.assertEqual([p["id"] for p in self.shape(folder)[0]["gC"]["inputs"]], ["p_ic"])

    def test_s3d_what_is_refused(self):
        name = "ขั้น3 ไม่รับ"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        shape0 = self.shape(folder)
        cases = [
            ([{"do": "connect", "from": {"box": "a1", "port": "ออก"}, "to": {"box": "a2", "port": "ออก"}}], 422, "PORT_NOT_FOUND"),
            ([{"do": "connect", "from": {"box": "a1", "port": "ออก"}, "to": {"box": "b1", "port": "เข้า"}}], 409, "PIPE_EXISTS"),
            ([{"do": "disconnect", "from": {"box": "t1", "port": "ออก"}, "to": {"box": "b1", "port": "เข้า"}}], 404, "PIPE_NOT_FOUND"),
            ([{"do": "add_box", "key": "x", "label": "ใหม่", "group": "ไม่มี", "inputs": [], "outputs": [], "agents_md": None}], 404, "GROUP_NOT_FOUND"),
            ([{"do": "connect", "from": {"box": "ไม่มี", "port": "ออก"}, "to": {"box": "b1", "port": "เข้า"}}], 404, "BOX_NOT_FOUND"),
            ([self.GATE_IN[0], {"do": "connect", "from": {"box": "entry", "port": "ออก"}, "to": {"box": "s3_3", "port": "ไม่มี"}}],
             422, "PORT_NOT_FOUND"),  # one good and one bad: nothing
            ([{"do": "add_gate", "key": f"g{i}", "gate": "or", "label": "x", "group": None} for i in range(11)], 422, None),
            ([{"do": "add_gate", "key": "c", "gate": "clock", "label": "x", "group": None}], 422, None),  # starts runs by itself
            ([{"do": "add_gate", "key": "r", "gate": "receive", "label": "x", "group": None, "config": {"autostart": "false"}}],
             422, "NEW_ERRORS"),  # "false" is not false: the check says so, ส่งจริง refuses
        ]
        for changes, status, code in cases:
            s, r, full = self.tried(q, tool, changes)
            if code == "NEW_ERRORS":
                self.assertEqual((s, r["ok"]), (200, False), r)
                s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
            self.assertEqual(s, status, (changes, r))
            if code:
                self.assertEqual(r["code"], code, r)
        self.assertEqual(self.shape(folder), shape0, "nothing changed at all")
        # what ลอง read changed: a pipe added at the same port meanwhile, by someone on the screen
        s, t, full = self.tried(q, tool, [{"do": "connect", "from": {"box": "t1", "port": "ออก"}, "to": {"box": "b2", "port": "เข้า"}}])
        self.assertEqual(s, 200, t)
        op = {"k": "edge", "id": "e_someone", "v": {"from": {"node": "gA", "port": "p_oa"}, "to": {"node": "gB", "port": "p_ib2"}}}
        s, r = self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "ops": [op]})
        self.assertEqual(s, 200, r)
        self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)[1]["code"], "SCOPE_CHANGED")
        # someone holds the box: it is not removed
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b2", None, tool)[1]["base"]
        s, r = self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "want": ["b2"]})
        self.assertEqual(s, 200, r)
        s, r, _f = self.tried(q, tool, [{"do": "remove_box", "box": "b2"}], {"b2": base})
        self.assertEqual((s, r["code"]), (423, "LOCKED"), r)
        # one who may only look: no
        web2, _m2 = self.member("ดูเฉยๆ", role="view")
        s, r, _f = self.tried(q, self.tool_key(web2), self.GATE_IN)
        self.assertEqual(s, 403, r)

    def test_s3e_stopped_half_way(self):
        """Stopped right after each state, started again, the same request sent: one gate, one pipe, the pipes there
        before as they were, one history entry."""
        for state in ("planned", "room", "written", "folder"):
            with self.subTest(state=state):
                name = f"ขั้น3 ดับ {state}"
                q, folder = self.flow_b(name)
                web, _m = self.member(f"น้อง {state}")
                tool = self.tool_key(web)
                nodes0, edges0 = self.shape(folder)
                changes = [*self.GATE_IN, {"do": "add_port", "box": "vs", "side": "in", "name": "ทดสอบ"}]
                s, t, full = self.tried(q, tool, changes)
                self.assertEqual(s, 200, t)
                self.send_dying(state, q, full, tool)
                self.s.start()
                s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
                self.assertEqual(s, 200, done)
                nodes, edges = self.shape(folder)
                self.assertEqual(len(nodes), len(nodes0) + 1, "one gate")
                self.assertEqual([p["name"] for p in nodes["vs"]["inputs"]], ["เข้า", "ทดสอบ"])
                self.assertEqual({k: v for k, v in edges.items() if k in edges0}, edges0)
                self.assertEqual(len(edges), len(edges0) + 1, "one pipe")
                self.assertEqual(len(self.history(name)), 1)
                self.assertEqual([d["state"] for d in self.requests_of(name).find()], ["done"])

    def test_s3f_only_a_pipe_changed_while_stopped(self):
        """Codex: the folder has the change, the Server stops before its record says so, and another program puts in
        a file without the mark, where only the new pipe changed (its ceiling) and someone piped out of the new gate:
        the change is put back where it is still the change's own, their pipe and the gate it needs stay, and no pipe
        is left without an end."""
        from anvil.projects import write_project
        name = "ขั้น3 แก้แต่ท่อ"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        nodes0, edges0 = self.shape(folder)
        s, t, full = self.tried(q, tool, self.GATE_IN)
        self.assertEqual(s, 200, t)
        self.send_dying("written", q, full, tool)
        self.assertEqual(self.requests_of(name).find_one()["state"], "room")
        flow = self.flow_file(folder)
        flow.pop("tool_changes", None)
        gid = next(n["id"] for n in flow["nodes"] if n["id"] not in nodes0)
        mine = next(e for e in flow["edges"] if e["id"] not in edges0)
        mine["maxHops"] = 3  # only the pipe
        flow["edges"].append({"id": "e_theirs", "from": {"node": gid, "port": "out"}, "to": {"node": "vs", "port": "in"}})
        write_project(self.db, folder, flow)
        self.s.start()
        doc = self.requests_of(name).find_one()
        self.assertEqual(doc["state"], "failed", doc)
        self.assertIn("ยังอยู่", doc["error"])
        nodes, edges = self.shape(folder)
        self.assertIn(gid, nodes, "the gate their pipe goes out of stays")
        self.assertEqual(edges[mine["id"]]["maxHops"], 3, "their change of the pipe stays")
        self.assertIn("e_theirs", edges)
        self.assertTrue(all(e["from"]["node"] in nodes and e["to"]["node"] in nodes for e in edges.values()), "no pipe without an end")
        self.assertEqual(self.history(name), [])
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, r["code"]), (409, "REQUEST_FAILED"), r)

    def test_s3g_reading_a_factory(self):
        name = "อ่านโรงงาน"
        q, _folder = self.flow_b(name, big=True)
        web, _m = self.member()
        tool = self.tool_key(web)
        s, f = self.s.req("GET", f"/api/team/tool/flows/{q}", None, tool)
        self.assertEqual(s, 200, f)
        self.assertEqual((f["counts"]["boxes"], f["counts"]["groups"]), (135, 9), f["counts"])
        self.assertGreater(f["counts"]["pipes"], 350)
        self.assertLess(len(json.dumps(f, ensure_ascii=False).encode()), 300_000, "a big factory in short")
        s, c = self.s.req("GET", f"/api/team/tool/flows/{q}/check", None, tool)
        self.assertEqual(s, 200, c)
        self.assertIn("issues", c)
        self.assertEqual(self.s.req("GET", f"/api/team/tool/flows/{q}/history", None, tool)[0], 200)
        self.assertEqual(self.s.req("GET", f"/api/team/tool/flows/{q}/runs", None, tool), (200, {"runs": []}))
        self.assertEqual(self.s.req("GET", "/api/team/tool/runs/r_nothere", None, tool)[0], 404)
        s, r = self.s.req("POST", "/api/projects", {"name": "ไม่ได้เปิดให้ทีม"})
        self.assertEqual(s, 200, r)
        self.assertIn(self.s.req("GET", f"/api/team/tool/flows/{quote('ไม่ได้เปิดให้ทีม')}", None, tool)[0], (403, 404))
        self.assertEqual(self.s.req("GET", f"/api/tool/flows/{q}")[0], 200, "the owner's own route, the same function")

    # ---- Codex 21 Nov 2026, step 3 round 1: the five places found
    def ways(self, q: str, tool: dict) -> set[str]:
        s, f = self.s.req("GET", f"/api/team/tool/flows/{q}", None, tool)
        self.assertEqual(s, 200, f)
        return {p["says"] for p in f["pipes"]}

    def no_loose_pipes(self, folder: Path) -> None:
        from anvil.compile import compile_flow
        codes = [i["code"] for i in compile_flow(self.flow_file(folder))["issues"] if i["level"] == "error"]
        self.assertFalse([c for c in codes if c.startswith("EDGE_")], codes)

    def test_s3h_an_ai_box_with_pipes_in_and_out(self):
        """Codex 1: a new AI box in a group, piped in and out across groups, in one request (its ports' ids are new
        at every ลอง: the scope must not change with them)."""
        name = "กล่อง AI ใหม่พร้อมท่อ"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        changes = [{"do": "add_box", "key": "w", "label": "นักเขียนใหม่", "group": "gB", "inputs": ["รับ"], "outputs": ["ส่ง"], "agents_md": MD},
                   {"do": "connect", "from": {"box": "a1", "port": "ออก"}, "to": {"box": "w", "port": "รับ"}},
                   {"do": "connect", "from": {"box": "w", "port": "ส่ง"}, "to": {"box": "t1", "port": "เข้า"}}]
        s, done, full = self.send(q, tool, changes)
        self.assertEqual(s, 200, done)
        w = done["made"]["w"]
        node = self.shape(folder)[0][w]
        self.assertEqual((node["parent"], node["executor"]["agents_md"]), ("gB", MD))
        ways = self.ways(q, tool)
        self.assertTrue({"กล่อง a1 · ออก → นักเขียนใหม่ · รับ", "นักเขียนใหม่ · ส่ง → กล่อง t1 · เข้า",
                         "กล่อง a1 · ออก → กล่อง b1 · เข้า", "กล่อง a2 · ออก → กล่อง b2 · เข้า"} <= ways, ways)
        self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool), (200, done))
        self.no_loose_pipes(folder)

    def test_s3i_a_put_back_keeps_what_someone_elses_way_needs(self):
        """Codex 2: t1 → c1 through a group port the tool added; stopped before its record said so; meanwhile another
        program changed the ceiling of its pipe and piped a1 into the same port. The put back keeps the port and the
        pieces a1 → c1 goes through: no pipe points at nothing, and a1 → c1 still goes."""
        from anvil.projects import write_project
        name = "คืนค่าไม่ตัดทางคนอื่น"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        s, t, full = self.tried(q, tool, [{"do": "connect", "from": {"box": "t1", "port": "ออก"}, "to": {"box": "c1", "port": "เข้า"}}])
        self.assertEqual(s, 200, t)
        self.send_dying("written", q, full, tool)
        flow = self.flow_file(folder)
        flow.pop("tool_changes", None)
        tp = next(p["id"] for n in flow["nodes"] if n["id"] == "gC" for p in n["inputs"] if p["id"].startswith("tp_"))
        top = next(e for e in flow["edges"] if e["from"]["node"] == "t1")
        top["maxHops"] = 3
        flow["edges"].append({"id": "e_c", "from": {"node": "gA", "port": "p_oa"}, "to": {"node": "gC", "port": tp}})
        write_project(self.db, folder, flow)
        self.s.start()
        doc = self.requests_of(name).find_one()
        self.assertEqual(doc["state"], "failed", doc)
        self.assertIn("ยังอยู่", doc["error"])
        self.no_loose_pipes(folder)
        self.assertIn("กล่อง a1 · ออก → กล่อง c1 · เข้า", self.ways(q, tool), "their way still goes")
        self.assertEqual(self.shape(folder)[1][top["id"]]["maxHops"], 3, "their change stays")

    def test_s3j_what_a_disconnect_decides_on_is_in_its_scope(self):
        """Codex 3: ลอง takes t1 → c1 away (two pieces and the tool's port); meanwhile someone pipes a1 into that port:
        what may go is not what ลอง said any more: SCOPE_CHANGED."""
        name = "ถอดแล้วมีคนต่อเข้าช่องเดียวกัน"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        pipe = {"from": {"box": "t1", "port": "ออก"}, "to": {"box": "c1", "port": "เข้า"}}
        s, done, _f = self.send(q, tool, [{"do": "connect", **pipe}])
        self.assertEqual(s, 200, done)
        tp = next(p["id"] for p in self.shape(folder)[0]["gC"]["inputs"] if p["id"].startswith("tp_"))
        s, t, full = self.tried(q, tool, [{"do": "disconnect", **pipe}])
        self.assertEqual((s, t["pieces"]["pipes_removed"]), (200, 2), t)
        op = {"k": "edge", "id": "e_c", "v": {"from": {"node": "gA", "port": "p_oa"}, "to": {"node": "gC", "port": tp}}}
        self.assertEqual(self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "ops": [op]})[0], 200)
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, r.get("code")), (409, "SCOPE_CHANGED"), r)
        s, t, full = self.tried(q, tool, [{"do": "disconnect", **pipe}])  # tried again: one piece goes, a1 → c1 stays
        self.assertEqual((s, t["pieces"]["pipes_removed"]), (200, 1), t)
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, r)
        ways = self.ways(q, tool)
        self.assertIn("กล่อง a1 · ออก → กล่อง c1 · เข้า", ways)
        self.assertNotIn("กล่อง t1 · ออก → กล่อง c1 · เข้า", ways)
        self.no_loose_pipes(folder)

    def test_s3k_a_disconnect_leaves_other_groups_alone(self):
        """Codex 4: someone's pipe half done in gB through a port the tool added (nothing comes into it yet); a pipe
        taken away in g4 does not take it."""
        name = "ถอดท่อไม่กวาดกรุ๊ปอื่น"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        gb = self.shape(folder)[0]["gB"]
        ops = [{"k": "node", "id": "gB", "set": {"inputs": [*gb["inputs"], {"id": "tp_half1", "name": "ครึ่งทาง"}]}},
               {"k": "edge", "id": "e_half", "v": {"from": {"node": "gB", "port": "tp_half1"}, "to": {"node": "b1", "port": "in"}}}]
        self.assertEqual(self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "ops": ops})[0], 200)
        time.sleep(QUIET_WRITE)
        nodes0, edges0 = self.shape(folder)
        s, done, _f = self.send(q, tool, [{"do": "disconnect", "from": {"box": "vs", "port": "ออก"}, "to": {"box": "s3_3", "port": "เข้า"}}])
        self.assertEqual(s, 200, done)
        nodes, edges = self.shape(folder)
        self.assertEqual(nodes["gB"], nodes0["gB"], "the half done port stays")
        self.assertEqual(set(edges0) - set(edges), {"e_vs"}, "only the pipe asked for")

    def test_s3m_a_pipe_whose_end_was_removed_is_not_put_back(self):
        """Codex 21 Nov 2026 (round 2): vs:out → s3_3:in taken away and a port added to vs in one request, stopped
        after the folder had it; meanwhile another program removed vs. The put back keeps their removal: vs and e_vs
        stay gone (e_vs back would point at nothing), the other pipe into s3_3:in stays, and the record says so."""
        from anvil.projects import write_project
        name = "ปลายท่อถูกลบระหว่างดับ"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        _nodes0, edges0 = self.shape(folder)
        s, t, full = self.tried(q, tool, [{"do": "disconnect", "from": {"box": "vs", "port": "ออก"}, "to": {"box": "s3_3", "port": "เข้า"}},
                                          {"do": "add_port", "box": "vs", "side": "in", "name": "ทดสอบ"}])
        self.assertEqual(s, 200, t)
        self.send_dying("written", q, full, tool)
        flow = self.flow_file(folder)
        flow.pop("tool_changes", None)
        flow["nodes"] = [n for n in flow["nodes"] if n["id"] != "vs"]
        flow["edges"] = [e for e in flow["edges"] if "vs" not in (e["from"]["node"], e["to"]["node"])]
        write_project(self.db, folder, flow)
        self.s.start()
        doc = self.requests_of(name).find_one()
        self.assertEqual(doc["state"], "failed", doc)
        self.assertIn("ไม่ได้ใส่", doc["error"])
        nodes, edges = self.shape(folder)
        self.assertNotIn("vs", nodes, "their removal stays")
        self.assertNotIn("e_vs", edges, "not put back pointing at nothing")
        self.assertEqual(edges["e_redo"], edges0["e_redo"], "the other pipe into s3_3:in, as it was")
        self.no_loose_pipes(folder)
        self.assertEqual(self.history(name), [])

    def test_s3l_a_record_of_step_1_still_open_when_updated(self):
        """Codex 5: a record written by step 1 (no things in its plan), still open when the Server is updated, is
        finished at start like any other."""
        name = "ใบงานรุ่นขั้น1"
        q, folder, aid = self.factory(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        full = self.tried_body(q, tool, ["b2"])
        self.send_dying("library", q, full, tool)
        reqs = self.requests_of(name)
        reqs.update_one({}, {"$unset": {"plan.things": "", "plan.made": "", "plan.said": "", "plan.ways_added": "", "plan.changes": ""}})
        self.assertNotIn("things", reqs.find_one()["plan"])
        self.s.start()
        self.assertEqual([d["state"] for d in reqs.find()], ["done"])
        want = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        self.assertEqual((self.folder_md(folder, "b2"), self.library_md(aid)), (want, want))
        h = self.history(name)
        self.assertEqual(len(h), 1, h)
        self.assertIn("แก้คำสั่งกล่อง 2 เขียน", h[0]["text"])
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, "sent again: its answer")
        self.assertEqual(done["changes"], [{"do": "edit_text", "box": "b2", "label": "2 เขียน",
                                            "what": "AGENTS.md: เปลี่ยน 9 ตัวอักษร เป็น 9 ตัวอักษร"}], "an old record: its boxes' text, as before")


    @unittest.skipUnless(os.name == "nt", "holds a file open the way Windows refuses to replace it")
    # ---- item 228: the layout (plan data/เครื่องมือAIทีม/แผนขั้น6.md · owner 30 Nov 2026: a change as big as the
    # judges of เฝ้า 4 goes in as one, nobody sent out)
    def ways_of(self, q: str, tool: dict) -> dict[str, list]:
        s, f = self.s.req("GET", f"/api/team/tool/flows/{q}", None, tool)
        self.assertEqual(s, 200, f)
        out: dict[str, list] = {}
        for p in f["pipes"]:
            out.setdefault(p["says"], []).append(p.get("max_hops"))
        return out

    def test_l1_a_new_group_and_boxes_moved_into_it(self):
        """A group made, b1 (piped in from a1 through gA and gB) and qc (a way back to s3_3 at most once) moved into
        it in one request: every way goes where it went, its ceiling too; nothing else moved; sent again, one group."""
        name = "จัดผัง ย้ายเข้ากรุ๊ป"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        nodes0, edges0 = self.shape(folder)
        ways0 = self.ways_of(q, tool)
        changes = [{"do": "add_group", "key": "judge", "label": "6 · กรรมการ", "detail": "กรรมการกล่องเดียว", "group": None,
                    "x": 2000, "y": 500, "w": 900, "h": 500},
                   {"do": "move_into", "box": "b1", "group": "judge", "x": 100, "y": 80},
                   {"do": "move_into", "box": "qc", "group": "judge"}]
        s, t, full = self.tried(q, tool, changes)
        self.assertEqual(s, 200, t)
        self.assertTrue(t["ok"], t)
        self.assertEqual(self.shape(folder), (nodes0, edges0), "ลอง: nothing changes")
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        gid = done["made"]["judge"]
        nodes, edges = self.shape(folder)
        g = nodes[gid]
        self.assertEqual((g["kind"], g["parent"], g["label"], g["detail"], g["x"], g["y"], g["w"], g["h"]),
                         ("group", None, "6 · กรรมการ", "กรรมการกล่องเดียว", 2000, 500, 900, 500))
        self.assertEqual((nodes["b1"]["parent"], nodes["b1"]["x"], nodes["b1"]["y"]), (gid, 100, 80))
        self.assertEqual(nodes["qc"]["parent"], gid)
        self.assertEqual(self.ways_of(q, tool), ways0, "every way as it went, at most once back to s3_3 too")
        self.assertEqual({k: v for k, v in nodes.items() if k not in (gid, "b1", "qc", "gB", "g4")},
                         {k: v for k, v in nodes0.items() if k not in ("b1", "qc", "gB", "g4")}, "nothing else changed")
        self.assertTrue(any(p["id"].startswith("tp_") for p in g["inputs"]), g)
        self.assertEqual(nodes["gA"], nodes0["gA"], "gA's own port carries a1's way still: no port of the tool beside it")
        self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool), (200, done), "sent again: the same")
        self.assertEqual(sum(1 for n in self.shape(folder)[0].values() if n.get("kind") == "group"),
                         sum(1 for n in nodes0.values() if n.get("kind") == "group") + 1, "one group, not two")
        h = self.history(name)
        self.assertEqual(len(h), 1, h)
        self.assertIn("เพิ่มกรุ๊ป 6 · กรรมการ", h[0]["text"])
        self.assertIn("ย้าย กล่อง b1 เข้ากรุ๊ป 6 · กรรมการ", h[0]["text"])
        # and back out to the top: the ways still as they were
        s, done, _f = self.send(q, tool, [{"do": "move_into", "box": "qc", "group": None, "x": 3000, "y": 40}])
        self.assertEqual(s, 200, done)
        self.assertEqual(self.ways_of(q, tool), ways0)
        self.assertIsNone(self.shape(folder)[0]["qc"]["parent"])

    def test_l2_names_ports_the_way_to_hold_and_places(self):
        name = "จัดผัง ชื่อและช่อง"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        nodes0, _e0 = self.shape(folder)
        s, done, _f = self.send(q, tool, [
            {"do": "rename", "box": "gA", "label": "1 · เขียน", "detail": "เขียนและเกลา"},
            {"do": "rename", "box": "qc", "label": "6.1 กรรมการ"},
            {"do": "add_port", "box": "qc", "side": "out", "name": "พักงาน"},
            {"do": "set_fail_port", "box": "qc", "port": "พักงาน"},
            {"do": "rename_port", "box": "qc", "side": "out", "port": "ผ่าน", "name": "ผ่าน · เขียนไทย"},
            {"do": "add_port", "box": "gC", "side": "out", "name": "ออกจากกรุ๊ป"},
            {"do": "rename_port", "box": "gC", "side": "in", "port": "p_ic", "name": "เข้ากรุ๊ป"},
            {"do": "place", "items": [{"box": "t1", "x": 700, "y": 900}, {"box": "gC", "x": 50, "y": 60, "w": 1000, "h": 400}]}])
        self.assertEqual(s, 200, done)
        nodes, _e = self.shape(folder)
        self.assertEqual((nodes["gA"]["label"], nodes["gA"]["detail"]), ("1 · เขียน", "เขียนและเกลา"))
        qc = nodes["qc"]
        self.assertEqual([p["name"] for p in qc["outputs"]], ["ผ่าน · เขียนไทย", "ทำใหม่", "พักงาน"])
        self.assertEqual(qc["on_fail"], qc["outputs"][2]["id"])
        self.assertEqual([p["name"] for p in nodes["gC"]["inputs"]], ["เข้ากรุ๊ป"], "the id stays, its pipes with it")
        self.assertEqual([p["name"] for p in nodes["gC"]["outputs"]], ["ออกจากกรุ๊ป"])
        self.assertEqual((nodes["t1"]["x"], nodes["t1"]["y"]), (700, 900))
        self.assertEqual([nodes["gC"][k] for k in ("x", "y", "w", "h")], [50, 60, 1000, 400])
        # a port with a pipe goes only with its pipe taken away first, in the same request; the way to hold stays
        s, t, _f = self.tried(q, tool, [{"do": "remove_port", "box": "qc", "side": "out", "port": "ทำใหม่"}])
        self.assertEqual((s, t["code"]), (409, "PORT_IN_USE"), t)
        s, t, _f = self.tried(q, tool, [{"do": "remove_port", "box": "qc", "side": "out", "port": "พักงาน"}])
        self.assertEqual((s, t["code"]), (409, "PORT_IS_FAIL"), t)
        s, t, _f = self.tried(q, tool, [{"do": "place", "items": [{"box": "t1", "x": 1, "y": 2, "w": 300}]}])
        self.assertEqual((s, t["code"]), (422, "NO_SIZE"), t)
        s, t, _f = self.tried(q, tool, [{"do": "rename_port", "box": "qc", "side": "out", "port": "ทำใหม่", "name": "พักงาน"}])
        self.assertEqual((s, t["code"]), (422, "PORT_DUP"), t)
        s, t, _f = self.tried(q, tool, [{"do": "move_into", "box": "gA", "group": "gA"}])
        self.assertEqual((s, t["code"]), (422, "GROUP_IN_ITSELF"), t)
        s, t, _f = self.tried(q, tool, [{"do": "move_into", "box": "a1", "group": "gA"}])
        self.assertEqual((s, t["code"]), (422, "SAME_GROUP"), t)
        s, t, _f = self.tried(q, tool, [{"do": "move_into", "box": "a1", "group": "b1"}])
        self.assertEqual((s, t["code"]), (404, "GROUP_NOT_FOUND"), t)
        s, done, _f = self.send(q, tool, [
            {"do": "disconnect", "from": {"box": "qc", "port": "ทำใหม่"}, "to": {"box": "s3_3", "port": "เข้า"}},
            {"do": "remove_port", "box": "qc", "side": "out", "port": "ทำใหม่"},
            {"do": "set_fail_port", "box": "qc", "port": None},
            {"do": "remove_port", "box": "qc", "side": "out", "port": "พักงาน"}])
        self.assertEqual(s, 200, done)
        qc = self.shape(folder)[0]["qc"]
        self.assertEqual(([p["name"] for p in qc["outputs"]], qc.get("on_fail")), (["ผ่าน · เขียนไทย"], None))
        self.assertNotIn("e_redo", self.shape(folder)[1])
        self.assertEqual(self.shape(folder)[0]["s3_3"], nodes0["s3_3"])

    def test_l3_the_same_part_changed_meanwhile_or_another(self):
        """Somebody on the screen renames the box between ลอง and ส่งจริง: not written over (ลองใหม่). Somebody
        works on another part meanwhile, or drags the same box: it goes in, theirs stays."""
        name = "จัดผัง พร้อมกัน"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        mine = [{"do": "rename", "box": "b2", "label": "ชื่อใหม่ของฉัน"}, {"do": "move_into", "box": "b2", "group": None, "x": 5, "y": 5}]
        s, t, full = self.tried(q, tool, mine)
        self.assertEqual(s, 200, t)
        op = {"k": "node", "id": "b2", "set": {"label": "ชื่อของหัวหน้า"}}
        self.assertEqual(self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "ops": [op]})[0], 200)
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, r["code"]), (409, "SCOPE_CHANGED"), r)
        time.sleep(QUIET_WRITE)
        self.assertEqual(self.shape(folder)[0]["b2"]["label"], "ชื่อของหัวหน้า", "theirs stays")
        s, t, full = self.tried(q, tool, mine)
        self.assertEqual(s, 200, t)
        ops = [{"k": "node", "id": "t1", "set": {"label": "หัวหน้าแก้กล่องอื่น", "x": 77}},
               {"k": "node", "id": "c1", "set": {"x": 123}}]
        self.assertEqual(self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "ops": ops})[0], 200)
        s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, done)
        time.sleep(QUIET_WRITE)
        nodes, _e = self.shape(folder)
        self.assertEqual((nodes["b2"]["label"], nodes["b2"]["parent"]), ("ชื่อใหม่ของฉัน", None))
        self.assertEqual((nodes["t1"]["label"], nodes["t1"]["x"], nodes["c1"]["x"]), ("หัวหน้าแก้กล่องอื่น", 77, 123), "theirs stays")
        self.assertIn("กล่อง a2 · ออก → ชื่อใหม่ของฉัน · เข้า", self.ways_of(q, tool))

    def test_l4_a_box_someone_has_open_moves_but_keeps_its_name(self):
        name = "จัดผัง ล็อก"
        q, folder = self.flow_b(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        self.assertEqual(self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-screen", **IDLE, "want": ["b1"]})[0], 200)
        s, t, _f = self.tried(q, tool, [{"do": "rename", "box": "b1", "label": "x"}])
        self.assertEqual((s, t["code"]), (423, "LOCKED"), t)
        s, done, _f = self.send(q, tool, [{"do": "place", "items": [{"box": "b1", "x": 300, "y": 30}]},
                                          {"do": "move_into", "box": "b1", "group": "gA"}])
        self.assertEqual(s, 200, done)
        self.assertEqual(self.shape(folder)[0]["b1"]["parent"], "gA", "moved, as the room lets anybody drag it")

    def test_l5_stopped_half_way_through_a_move(self):
        for state in ("planned", "room", "folder"):
            with self.subTest(state=state):
                name = f"จัดผัง ดับ {state}"
                q, folder = self.flow_b(name)
                web, _m = self.member(f"น้อง {state}")
                tool = self.tool_key(web)
                ways0 = self.ways_of(q, tool)
                changes = [{"do": "add_group", "key": "j", "label": "กรรมการ", "group": None},
                           {"do": "move_into", "box": "b1", "group": "j"}, {"do": "rename", "box": "b1", "label": "6.1"}]
                s, t, full = self.tried(q, tool, changes)
                self.assertEqual(s, 200, t)
                self.send_dying(state, q, full, tool)
                self.s.start()
                s, done = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
                self.assertEqual(s, 200, done)
                nodes, _e = self.shape(folder)
                self.assertEqual((nodes["b1"]["parent"], nodes["b1"]["label"]), (done["made"]["j"], "6.1"))
                self.assertEqual(sum(1 for n in nodes.values() if n.get("label") == "กรรมการ"), 1, "one group")
                self.assertEqual({k.replace("กล่อง b1", "6.1"): v for k, v in ways0.items()}, self.ways_of(q, tool))
                self.assertEqual([d["state"] for d in self.requests_of(name).find()], ["done"])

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


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class AgentVersionTests(unittest.TestCase):
    """Step 2ก: a copy of a library Agent held from before someone changed it is never written over the newer one
    (Codex 21 Nov 2026). Every change of an Agent says the version it was made from: the owner's page and deploy.py
    (PUT /api/flows/<factory>/agents/<id> base), a member's screen (executor.agent.rev, which the box holds with its copy)."""

    setUp = ToolTests.setUp
    factory = ToolTests.factory
    member = ToolTests.member

    def full(self, q: str, aid: str) -> dict:
        s, r = self.s.req("POST", f"/api/flows/{q}/agents/full", {"ids": [aid]})
        self.assertEqual(s, 200, r)
        return r["agents"][0]

    def put(self, q: str, aid: str, body: dict):
        return self.s.req("PUT", f"/api/flows/{q}/agents/{aid}", body)

    def sync(self, q: str, web: dict, cid: str, ops: list | None = None) -> dict:
        s, r = self.s.req("POST", f"/api/team/live/{q}/sync", {"cid": cid, **IDLE, **({"ops": ops} if ops else {})}, web)
        self.assertEqual(s, 200, r)
        return r

    def box_in_room(self, q: str, web: dict, box: str) -> dict:
        return next(n for n in self.sync(q, web, f"look-{uuid.uuid4().hex[:6]}")["doc"]["nodes"] if n["id"] == box)

    def wait_room(self, q: str, web: dict, box: str, rev: str) -> dict:
        deadline = time.time() + 10
        while time.time() < deadline:
            n = self.box_in_room(q, web, box)
            if n["executor"]["agent"].get("rev") == rev:
                return n
            time.sleep(0.3)
        self.fail(f"the room did not get version {rev[:8]} of the Agent: {n['executor']['agent']}")

    def edit_op(self, node: dict, md: str, **more) -> dict:
        return {"k": "node", "id": node["id"], "set": {"executor": {**node["executor"], "agents_md": md}, **more}, "unset": []}

    def test_v1_the_owners_save_says_its_version(self):
        q, _folder, aid = self.factory("รุ่นของ Agent")
        a = self.full(q, aid)
        d1 = {**a["def"], "agents_md": "# รุ่น 1\n"}
        s, r = self.put(q, aid, {"def": d1})
        self.assertEqual(s, 422, r)
        self.assertIn("base", json.dumps(r, ensure_ascii=False))
        s, r = self.put(q, aid, {"def": d1, "base": "0" * 64})
        self.assertEqual((s, r.get("code")), (409, "AGENT_STALE"), r)
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], MD, "not taken: nothing changed")
        s, one = self.put(q, aid, {"def": d1, "base": a["rev"]})
        self.assertEqual(s, 200, one)
        self.assertNotEqual(one["rev"], a["rev"])
        d2 = {**a["def"], "agents_md": "# รุ่น 2 จากของเก่า\n"}
        s, r = self.put(q, aid, {"def": d2, "base": a["rev"]})
        self.assertEqual((s, r.get("code")), (409, "AGENT_STALE"), "made from the version before รุ่น 1")
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], "# รุ่น 1\n")
        s, r = self.put(q, aid, {"def": d1, "base": a["rev"]})
        self.assertEqual((s, r["rev"]), (200, one["rev"]), "what the library has already is no change (sent twice)")
        self.assertEqual(self.put(q, aid, {"total": 3})[0], 200, "how many units: no version asked")

    def test_v2_a_room_open_gets_the_new_version(self):
        q, _folder, aid = self.factory("ห้องได้รุ่นใหม่")
        web, _m = self.member()
        n = self.box_in_room(q, web, "b2")
        a = self.full(q, aid)
        self.assertEqual(n["executor"]["agent"]["rev"], a["rev"], "the box holds the library's version")
        s, one = self.put(q, aid, {"def": {**a["def"], "agents_md": "# ใหม่จากหน้าคลัง\n"}, "base": a["rev"]})
        self.assertEqual(s, 200, one)
        n = self.wait_room(q, web, "b2", one["rev"])
        self.assertEqual(n["executor"]["agents_md"], "# ใหม่จากหน้าคลัง\n", "the room shows the library's, not its old copy")

    def test_v3_a_change_made_from_A_after_the_room_got_B(self):
        """Codex: the screen read A, the library became B, the room got B before the screen sent its change of A."""
        q, _folder, aid = self.factory("จากรุ่นเก่า")
        web, _m = self.member()
        cid = "nan-web"
        r = self.sync(q, web, cid)
        a_node = next(n for n in r["doc"]["nodes"] if n["id"] == "b2")
        a = self.full(q, aid)
        s, b = self.put(q, aid, {"def": {**a["def"], "agents_md": "# B ของหัวหน้า\n"}, "base": a["rev"]})
        self.assertEqual(s, 200, b)
        self.wait_room(q, web, "b2", b["rev"])
        r = self.sync(q, web, cid, [self.edit_op(a_node, "# แก้จาก A\n", label="2 เขียน (ชื่อใหม่)")])
        fix = [f for f in r["fix"] if f["id"] == "b2"]
        self.assertEqual(len(fix), 1, r["fix"])
        self.assertTrue(fix[0].get("stale"), fix[0])
        self.assertEqual(fix[0]["v"]["executor"]["agents_md"], "# B ของหัวหน้า\n", "the box keeps the library's")
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], "# B ของหัวหน้า\n", "B stays")
        n = self.box_in_room(q, web, "b2")
        self.assertEqual((n["label"], n["executor"]["agents_md"]), ("2 เขียน (ชื่อใหม่)", "# B ของหัวหน้า\n"),
                         "the name that came with it is taken, the Agent's part is not")

    def test_v4_a_member_goes_on_typing(self):
        """Their next change goes before the new version of their last one reaches them: still theirs."""
        q, _folder, aid = self.factory("พิมพ์ต่อ")
        web, _m = self.member()
        cid = "nan-web"
        node = next(n for n in self.sync(q, web, cid)["doc"]["nodes"] if n["id"] == "b2")
        for i in (1, 2, 3):
            r = self.sync(q, web, cid, [self.edit_op(node, f"# พิมพ์ครั้งที่ {i}\n")])
            self.assertEqual(r["fix"], [], f"change {i}")
            self.assertEqual(self.full(q, aid)["def"]["agents_md"], f"# พิมพ์ครั้งที่ {i}\n")
        other, _m2 = self.member("ต้น")
        theirs = self.box_in_room(q, other, "b2")
        a = self.full(q, aid)
        self.assertEqual(self.put(q, aid, {"def": {**a["def"], "agents_md": "# หัวหน้าแก้ต่อ\n"}, "base": a["rev"]})[0], 200)
        r = self.sync(q, web, cid, [self.edit_op(node, "# พิมพ์ครั้งที่ 4\n")])
        self.assertTrue([f for f in r["fix"] if f.get("stale")], "someone else wrote it since: refused")
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], "# หัวหน้าแก้ต่อ\n")
        r = self.sync(q, other, "ton-web", [self.edit_op(theirs, "# ต้นแก้จากของที่เห็น\n")])
        self.assertTrue([f for f in r["fix"] if f.get("stale")], "another page's version from before is not the newest either")

    def test_v5_an_agent_put_on_a_box_is_the_librarys(self):
        """Codex: an Agent from a shelf loaded long ago brings its old settings: the box takes the library's."""
        q, _folder, aid = self.factory("ติดจากชั้นเก่า")
        web, _m = self.member()
        cid = "nan-web"
        b1 = next(n for n in self.sync(q, web, cid)["doc"]["nodes"] if n["id"] == "b1")
        old = {"type": "agent", "provider": "codex", "agents_md": "# ชั้นเก่า\n", "agent": {"id": aid, "name": "นักเขียน"}}
        r = self.sync(q, web, cid, [{"k": "node", "id": "b1", "set": {"executor": old}, "unset": []}])
        fix = [f for f in r["fix"] if f["id"] == "b1"]
        self.assertEqual(len(fix), 1, r)
        self.assertEqual(fix[0]["v"]["executor"]["agents_md"], MD, "the library's copy")
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], MD, "the library is not written")
        self.assertEqual(self.box_in_room(q, web, "b1")["executor"]["agent"]["id"], aid)
        self.assertNotEqual(b1["executor"].get("agent"), aid)

    def test_v6_a_folders_old_copy_does_not_win(self):
        """A factory left with an old copy, saved after the library changed: opening it keeps the library's.
        Its copy edited with another program (from the library's version): the folder's goes in, as before."""
        from anvil.projects import read_project, write_project
        name = "สำเนาในโฟลเดอร์"
        q, folder, aid = self.factory(name)
        a = self.full(q, aid)
        flow = read_project(self.db, folder)["flow"]
        b2 = next(n for n in flow["nodes"] if n["id"] == "b2")
        self.assertEqual(b2["executor"]["agent"].get("rev"), a["rev"], "the folder's copy says its version")
        s, one = self.put(q, aid, {"def": {**a["def"], "agents_md": "# รุ่นใหม่ในคลัง\n"}, "base": a["rev"]})
        self.assertEqual(s, 200, one)
        time.sleep(1.2)  # the folder saved after the library's change
        write_project(self.db, folder, flow)
        self.assertEqual(self.s.req("GET", f"/api/projects/{q}/load")[0], 200)
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], "# รุ่นใหม่ในคลัง\n", "the old copy did not go back in")
        flow = read_project(self.db, folder)["flow"]
        b2 = next(n for n in flow["nodes"] if n["id"] == "b2")
        b2["executor"] = {**b2["executor"], "agents_md": "# แก้ด้วย Notepad\n", "agent": {"id": aid, "name": "นักเขียน", "rev": one["rev"]}}
        write_project(self.db, folder, flow)
        self.assertEqual(self.s.req("GET", f"/api/projects/{q}/load")[0], 200)
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], "# แก้ด้วย Notepad\n", "edited from the library's version: it goes in")

    def test_v7_a_copy_without_a_version_does_not_win(self):
        """Codex 22 Nov 2026: a folder copy with no version, the same files, older settings, saved after the library
        changed: the files' past cannot see settings, so a copy without a version never goes in."""
        from anvil.projects import read_project, write_project
        q, folder, aid = self.factory("สำเนาไม่บอกรุ่น")
        a = self.full(q, aid)
        s, b = self.put(q, aid, {"def": {**a["def"], "model": "gpt-luna"}, "base": a["rev"]})
        self.assertEqual(s, 200, b)
        flow = read_project(self.db, folder)["flow"]
        b2 = next(n for n in flow["nodes"] if n["id"] == "b2")
        b2["executor"] = {**a["def"], "agent": {"id": aid, "name": "นักเขียน"}}  # the settings before, no version
        time.sleep(1.2)
        write_project(self.db, folder, flow)
        self.assertEqual(self.s.req("GET", f"/api/projects/{q}/load")[0], 200)
        self.assertEqual(self.full(q, aid)["def"].get("model"), "gpt-luna", "the library's stays")

    def test_v8_the_owners_save_refused_the_room_shows_the_librarys(self):
        """Codex 22 Nov 2026: the owner's page put its copy in the room, its save was refused: the members see what runs."""
        q, _folder, aid = self.factory("เจ้าของบันทึกไม่ผ่าน")
        web, _m = self.member()
        a = self.full(q, aid)
        s, r = self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-page", **IDLE})
        self.assertEqual(s, 200, r)
        b2 = next(n for n in r["doc"]["nodes"] if n["id"] == "b2")
        s, other = self.put(q, aid, {"def": {**a["def"], "agents_md": "# อีกหน้าบันทึกก่อน\n"}, "base": a["rev"]})
        self.assertEqual(s, 200, other)
        self.wait_room(q, web, "b2", other["rev"])  # that save is in the room first: only the refusal can undo what follows
        s, r = self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-page", **IDLE, "ops": [self.edit_op(b2, "# ร่างของหัวหน้า\n")]})
        self.assertEqual((s, r["fix"]), (200, []), r)
        time.sleep(2.5)  # a couple of live ticks: nothing else takes the owner's copy out
        self.assertEqual(self.box_in_room(q, web, "b2")["executor"]["agents_md"], "# ร่างของหัวหน้า\n", "the room holds it meanwhile")
        s, r = self.put(q, aid, {"def": {**a["def"], "agents_md": "# ร่างของหัวหน้า\n"}, "base": a["rev"]})
        self.assertEqual((s, r.get("code")), (409, "AGENT_STALE"), r)
        n = self.wait_room(q, web, "b2", other["rev"])
        self.assertEqual(n["executor"]["agents_md"], "# อีกหน้าบันทึกก่อน\n")

    def test_v9_going_on_typing_is_one_members_page(self):
        """Codex 22 Nov 2026: what a page's own saves went through is that member's and that page's: another member
        sending the same page name gets none of it."""
        q, _folder, aid = self.factory("พิมพ์ต่อของใคร")
        web, _m = self.member()
        node = next(n for n in self.sync(q, web, "same-page")["doc"]["nodes"] if n["id"] == "b2")
        self.assertEqual(self.sync(q, web, "same-page", [self.edit_op(node, "# ของแนน\n")])["fix"], [])
        other, _m2 = self.member("ต้น")
        r = self.sync(q, other, "same-page", [self.edit_op(node, "# ของต้นจากรุ่นก่อน\n")])
        self.assertTrue([f for f in r["fix"] if f.get("stale")], r["fix"])
        self.assertEqual(self.full(q, aid)["def"]["agents_md"], "# ของแนน\n")


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class AgentShareTests(unittest.TestCase):
    """Step 2ข: the box's Agent other boxes use too (plan data/เครื่องมือAIทีม/แผนขั้น2.md, checked by Codex): the AI
    says which way, "this_box" (a copy of its own) or "all_boxes" (every box using it), never guessed.

    Phase 7 item 203: each factory has its own library, so "every box" is every box of this factory: the tests of
    another factory's box (s4, s8, s9, s14-s16) now say it is left alone; s10 (one entry in the other factory's
    history) and s17 (merged into s14) are gone, as they only made sense with one library shared by every factory."""

    setUp = ToolTests.setUp
    factory = ToolTests.factory
    member = ToolTests.member
    tool_key = ToolTests.tool_key
    folder_md = ToolTests.folder_md
    room_md = ToolTests.room_md
    lib = ToolTests.lib
    agent_doc = ToolTests.agent_doc
    library_md = ToolTests.library_md
    history = ToolTests.history
    send_dying = ToolTests.send_dying

    def read(self, q: str, box: str, tool: dict) -> dict:
        s, r = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{box}", None, tool)
        self.assertEqual(s, 200, r)
        return r

    def body(self, q: str, tool: dict, edits: list[tuple[str, str, str, str | None]]) -> dict:
        boxes = list(dict.fromkeys(b for b, *_ in edits))
        return {"base": {b: self.read(q, b, tool)["base"] for b in boxes},
                "changes": [{"do": "edit_text", "box": b, "old": o, "new": n, **({"agent": a} if a else {})} for b, o, n, a in edits]}

    def tryit(self, q: str, tool: dict, body: dict):
        return self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)

    def send(self, q: str, tool: dict, body: dict, scope: str | None = None):
        if scope is None:
            s, tried = self.tryit(q, tool, body)
            self.assertEqual(s, 200, tried)
            scope = tried["scope"]
        full = {**body, "request_id": uuid.uuid4().hex, "why": "ทดสอบ 2ข", "scope": scope, "rollback": []}
        return (*self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool), full)

    def box_ref(self, folder: Path, box: str) -> dict:
        from anvil.projects import read_project
        return next(n for n in read_project(self.db, folder)["flow"]["nodes"] if n["id"] == box)["executor"].get("agent") or {}

    def another(self, name: str, aid: str, src: str, open_: bool) -> tuple[str, Path]:
        """Another factory whose box c1 holds a copy of factory src's Agent with its id; open to the team or not."""
        lib = self.agent_doc(aid, src)
        s, r = self.s.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        box = {"id": "c1", "kind": "box", "parent": None, "label": "ค1", "x": 0, "y": 0, "inputs": [], "outputs": [],
               "executor": {**lib["def"], "agent": {"id": aid, "name": lib["name"]}}}
        q = quote(name)
        self.assertEqual(self.s.req("PUT", f"/api/flows/{q}", {"schema": "anvil-flow/1", "name": name, "nodes": [box], "edges": []})[0], 200)
        if open_:
            self.assertEqual(self.s.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        return q, Path(r["path"])

    def other_left_alone(self, other: str, folder: Path, aid: str) -> None:
        """The other factory's box c1 and its library's Agent of that id (when its library has one) are as made."""
        self.assertEqual(self.folder_md(folder, "c1"), MD, f"{other}: its box stays")
        theirs = self.agent_doc(aid, other)
        self.assertTrue(theirs is None or theirs["def"]["agents_md"] == MD, theirs)
        self.assertEqual(self.history(other), [])

    def copies_unused(self) -> list[str]:
        """Agents of each factory's library no box of that factory's saved flow holds (a copy left behind)."""
        from anvil import store
        from anvil.agents import boxes_using
        from anvil.projects import FLOW_FILE
        used = boxes_using(self.tmp / "nothing", {p.name: p / FLOW_FILE for p in (self.tmp / "projects").iterdir()})
        return [a["name"] for f in store.all_factories(self.db) for a in f.agents.find({}, {"name": 1})
                if f.flow not in used.get(a["_id"], {})]

    def test_s1_this_box_gets_a_copy_of_its_own(self):
        name = "แยกสำเนา"
        q, folder, aid = self.factory(name, shared_agent=True)
        tool = self.tool_key(self.member()[0])
        seen = self.read(q, "b2", tool)["agent"]
        self.assertTrue(seen["shared"], seen)
        self.assertIn("this_box", seen["say"])
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "5 ย่อหน้า", "this_box")]))
        self.assertEqual(s, 200, done)
        ref = self.box_ref(folder, "b2")
        self.assertNotEqual(ref["id"], aid)
        self.assertEqual(ref["name"], "นักเขียน · 2 เขียน")
        new = MD.replace("3 ย่อหน้า", "5 ย่อหน้า")
        self.assertEqual((self.folder_md(folder, "b2"), self.room_md(q, "b2"), self.library_md(ref["id"])), (new, new, new))
        copy = self.agent_doc(ref["id"], name)
        self.assertEqual((copy["category"], copy["total"]), ("เขียนข่าว", 1), "in the group of the one it was copied from")
        self.assertEqual((self.library_md(aid), self.folder_md(folder, "b3"), self.room_md(q, "b3")), (MD, MD, MD), "the Agent and b3 stay")
        self.assertEqual(self.box_ref(folder, "b3")["id"], aid)
        h = self.history(name)
        self.assertEqual(len(h), 1, h)
        self.assertIn("แยก Agent นักเขียน ให้กล่อง 2 เขียน แล้วแก้", h[0]["text"])

    def test_s2_all_boxes_changes_every_one(self):
        name = "แก้ทุกกล่อง"
        q, folder, aid = self.factory(name, shared_agent=True)
        tool = self.tool_key(self.member()[0])
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "6 ย่อหน้า", "all_boxes")]))
        self.assertEqual(s, 200, done)
        new = MD.replace("3 ย่อหน้า", "6 ย่อหน้า")
        self.assertEqual(self.library_md(aid), new)
        for b in ("b2", "b3"):
            self.assertEqual((self.room_md(q, b), self.folder_md(folder, b), self.box_ref(folder, b)["id"]), (new, new, aid), b)
        self.assertIn("แก้ Agent นักเขียน ทุกกล่อง (2 กล่องใน 1 โรงงาน)", self.history(name)[0]["text"])
        self.assertEqual(self.copies_unused(), [])

    def test_s3_said_wrongly_is_refused(self):
        q, _folder, _aid = self.factory("บอกผิด")
        tool = self.tool_key(self.member()[0])
        s, r = self.tryit(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "this_box")]))
        self.assertEqual((s, r.get("code")), (422, "AGENT_NOT_SHARED"), r)
        q2, _folder2, _aid2 = self.factory("เลือกปน", shared_agent=True)
        s, r = self.tryit(q2, tool, self.body(q2, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "this_box"),
                                                        ("b3", "ห้ามเดา", "ห้ามเดาเด็ดขาด", "all_boxes")]))
        self.assertEqual((s, r.get("code")), (422, "AGENT_CHOICE"), r)
        s, r = self.tryit(q2, tool, self.body(q2, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "this_box"),
                                                        ("b2", "ห้ามเดา", "ห้ามเดาเด็ดขาด", None)]))
        self.assertEqual((s, r.get("code")), (422, "AGENT_CHOICE"), r)
        self.assertEqual(self.copies_unused(), [])

    def test_s4_a_factory_the_member_cannot_see(self):
        """Was: a factory not open to the team whose box held the same id made the Agent shared and hidden
        (AGENT_SHARED, AGENT_HIDDEN). Phase 7 item 203: that box holds the hidden factory's own Agent: this factory's
        one box is not shared, its change goes as any other, and the hidden factory is not named nor touched."""
        name = "เห็นได้"
        q, _folder, aid = self.factory(name)
        _qx, fx = self.another("ลับของหัวหน้า", aid, name, open_=False)
        tool = self.tool_key(self.member()[0])
        seen = self.read(q, "b2", tool)["agent"]
        self.assertEqual((seen["shared"], seen["boxes"], seen["counted"]), (False, [f"{name}/b2"], True), seen)
        self.assertNotIn("ลับของหัวหน้า", json.dumps(seen, ensure_ascii=False))
        s, r = self.tryit(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "all_boxes")]))
        self.assertEqual((s, r.get("code")), (422, "AGENT_NOT_SHARED"), r)
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", None)]))
        self.assertEqual(s, 200, done)
        self.assertNotIn("ลับของหัวหน้า", json.dumps(done, ensure_ascii=False))
        self.assertEqual(self.library_md(aid, name), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        self.other_left_alone("ลับของหัวหน้า", fx, aid)

    def test_s5_a_box_took_the_agent_after_the_try(self):
        q, _folder, aid = self.factory("มีคนติดเพิ่ม", shared_agent=True)
        tool = self.tool_key(self.member()[0])
        body = self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "all_boxes")])
        s, tried = self.tryit(q, tool, body)
        self.assertEqual(s, 200, tried)
        lib = self.agent_doc(aid)
        op = {"k": "node", "id": "b1", "set": {"executor": {**lib["def"], "agent": {"id": aid, "name": lib["name"]}}}, "unset": []}
        s, r = self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss", **IDLE, "ops": [op]})
        self.assertEqual(s, 200, r)
        s, r, _full = self.send(q, tool, body, tried["scope"])
        self.assertEqual((s, r.get("code")), (409, "SCOPE_CHANGED"), r)
        self.assertEqual(self.library_md(aid), MD)

    def test_s6_stopped_after_the_copy_was_made(self):
        name = "ดับหลังทำสำเนา"
        q, folder, aid = self.factory(name, shared_agent=True)
        tool = self.tool_key(self.member()[0])
        body = self.body(q, tool, [("b2", "3 ย่อหน้า", "7 ย่อหน้า", "this_box")])
        s, tried = self.tryit(q, tool, body)
        self.assertEqual(s, 200, tried)
        full = {**body, "request_id": uuid.uuid4().hex, "why": "ทดสอบ 2ข", "scope": tried["scope"], "rollback": []}
        self.send_dying("library", q, full, tool)
        self.assertEqual(self.lib(name).count_documents({}), 2, "the copy is in the library")
        self.s.start()
        ref = self.box_ref(folder, "b2")
        self.assertNotEqual(ref["id"], aid, "finished as the Server started")
        self.assertEqual(self.folder_md(folder, "b2"), MD.replace("3 ย่อหน้า", "7 ย่อหน้า"))
        self.assertEqual(self.copies_unused(), [])
        s, again = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual(s, 200, again)
        self.assertEqual(self.lib(name).count_documents({}), 2, "sent again: no second copy")

    def test_s7_stopped_then_someone_else_wrote_the_box_no_copy_left(self):
        from anvil.projects import read_project, write_project
        name = "ดับแล้วคนอื่นแก้"
        q, folder, aid = self.factory(name, shared_agent=True)
        tool = self.tool_key(self.member()[0])
        body = self.body(q, tool, [("b2", "3 ย่อหน้า", "8 ย่อหน้า", "this_box")])
        s, tried = self.tryit(q, tool, body)
        self.assertEqual(s, 200, tried)
        full = {**body, "request_id": uuid.uuid4().hex, "why": "ทดสอบ 2ข", "scope": tried["scope"], "rollback": []}
        self.send_dying("library", q, full, tool)
        flow = read_project(self.db, folder)["flow"]
        for n in flow["nodes"]:
            if n["id"] == "b2":
                n["executor"] = {"type": "agent", "provider": "codex", "agents_md": "# ของคนอื่น\n"}  # another program, meanwhile
        write_project(self.db, folder, flow)
        self.s.start()
        self.assertEqual(self.folder_md(folder, "b2"), "# ของคนอื่น\n", "theirs stays")
        self.assertEqual(self.lib(name).count_documents({}), 1, "the copy no box uses is gone")
        self.assertEqual(self.library_md(aid), MD)
        self.assertEqual(self.history(name), [])

    def test_s8_another_open_factory_is_not_reached(self):
        """Was: all_boxes changed the boxes of another open factory holding the same id too, with an entry in its
        history. Phase 7 item 203: that box holds the other factory's own Agent: its room, folder, library and history
        stay as they were."""
        name = "ต้นทาง"
        q, _folder, aid = self.factory(name)
        qb, folder_b = self.another("ปลายทาง", aid, name, open_=True)
        self.assertEqual(self.s.req("POST", f"/api/live/{qb}/sync", {"cid": "boss-b", **IDLE})[0], 200)  # its room is open
        tool = self.tool_key(self.member()[0])
        seen = self.read(q, "b2", tool)["agent"]
        self.assertEqual((seen["shared"], seen["boxes"]), (False, [f"{name}/b2"]), seen)
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "9 ย่อหน้า", None)]))
        self.assertEqual(s, 200, done)
        self.assertEqual(self.library_md(aid, name), MD.replace("3 ย่อหน้า", "9 ย่อหน้า"))
        time.sleep(1.5)  # a live tick or two: nothing of it reaches the other room
        self.assertEqual(self.room_md(qb, "c1"), MD, "the other room keeps its own")
        self.other_left_alone("ปลายทาง", folder_b, aid)
        self.assertEqual(len(self.history(name)), 1)

    # ---- Codex 22 Nov 2026 (ฉบับ 17 ตอบ)
    requests_of = ToolTests.requests_of

    def two_agents(self, src: str, dst: str) -> tuple[str, str, Path, str, str]:
        """Factory src: s1 holds Agent A, s2 Agent B (of src's library) · factory dst (open to the team): d1 holds A's
        id, d2 B's."""
        def make(name):
            s, r = self.s.req("POST", "/api/projects", {"name": name})
            self.assertEqual(s, 200, r)
            return quote(name), Path(r["path"])

        def put(name, boxes):
            nodes = [{"id": b, "kind": "box", "parent": None, "label": b, "x": 0, "y": 0, "inputs": [], "outputs": [],
                      "executor": {"type": "agent", "provider": "codex", "agents_md": MD, "agent": {"id": a, "name": "x"}}} for b, a in boxes]
            q = quote(name)
            self.assertEqual(self.s.req("PUT", f"/api/flows/{q}", {"schema": "anvil-flow/1", "name": name, "nodes": nodes, "edges": []})[0], 200)
            self.assertEqual(self.s.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        q, _f = make(src)
        ids = []
        for n in ("ก", "ข"):
            s, a = self.s.req("POST", f"/api/flows/{q}/agents", {"name": f"นักเขียน{n}", "category": "", "total": 4,
                                                                "def": {"type": "agent", "provider": "codex", "agents_md": MD}})
            self.assertEqual(s, 200, a)
            ids.append(a["id"])
        put(src, [("s1", ids[0]), ("s2", ids[1])])
        qd, fd = make(dst)
        put(dst, [("d1", ids[0]), ("d2", ids[1])])
        return q, qd, fd, ids[0], ids[1]

    def test_s9_two_agents_swapped_over_there_after_the_try(self):
        """Was: the boxes over there were in the scope, so their swap after the try was SCOPE_CHANGED. Phase 7 item
        202: they hold that factory's own Agents, not in the scope: the change goes, and nothing over there changes."""
        from anvil.projects import read_project, write_project
        src, dst = "สองตัว", "สองตัวปลาย"
        q, _qd, fd, a, b = self.two_agents(src, dst)
        tool = self.tool_key(self.member()[0])
        body = self.body(q, tool, [("s1", "3 ย่อหน้า", "4 ย่อหน้า", None), ("s2", "3 ย่อหน้า", "5 ย่อหน้า", None)])
        s, tried = self.tryit(q, tool, body)
        self.assertEqual(s, 200, tried)
        self.assertFalse([t for t in tried["touches"] if dst in t], tried["touches"])
        flow = read_project(self.db, fd)["flow"]
        for n in flow["nodes"]:  # over there, meanwhile: d1 takes B and d2 takes A
            n["executor"]["agent"]["id"] = b if n["id"] == "d1" else a
        write_project(self.db, fd, flow)
        s, r, _full = self.send(q, tool, body, tried["scope"])
        self.assertEqual(s, 200, r)
        self.assertEqual((self.library_md(a, src), self.library_md(b, src)),
                         (MD.replace("3 ย่อหน้า", "4 ย่อหน้า"), MD.replace("3 ย่อหน้า", "5 ย่อหน้า")))
        self.assertEqual((self.folder_md(fd, "d1"), self.folder_md(fd, "d2")), (MD, MD), "over there: as it was")
        self.assertEqual(self.history(dst), [])

    def test_s11_a_copy_keeps_the_warning_of_an_older_version(self):
        q, _folder, aid = self.factory("สำเนาย้อนรุ่น", shared_agent=True)
        tool = self.tool_key(self.member()[0])
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "all_boxes")]))
        self.assertEqual(s, 200, done)
        s, tried = self.tryit(q, tool, self.body(q, tool, [("b2", "4 ย่อหน้า", "3 ย่อหน้า", "this_box")]))
        self.assertEqual(s, 200, tried)
        self.assertTrue(tried["old_versions"], "what the Agent moved on from, on the split")
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b3", "4 ย่อหน้า", "6 ย่อหน้า", "this_box")]))
        self.assertEqual(s, 200, done)
        s, tried = self.tryit(q, tool, self.body(q, tool, [("b3", "6 ย่อหน้า", "4 ย่อหน้า", None)]))
        self.assertEqual(s, 200, tried)
        self.assertTrue(tried["old_versions"], "what the copy had before it was split off")

    def test_s12_sent_again_across_the_update(self):
        from anvil.bodies import ToolChanges
        from anvil.toolchange import rev
        name = "ส่งซ้ำข้ามรุ่น"
        q, _folder, _aid = self.factory(name)
        tool = self.tool_key(self.member()[0])
        s, done, full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", None)]))
        self.assertEqual(s, 200, done)
        d = ToolChanges.model_validate(full).model_dump(by_alias=True)
        for c in d["changes"]:
            c.pop("agent", None)  # as the Server before 2ข took it
        self.requests_of(name).update_one({"request_id": full["request_id"]}, {"$set": {"fp": rev(d)}})
        s, again = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", full, tool)
        self.assertEqual((s, again), (200, done))
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes", {**full, "changes": [{**full["changes"][0], "agent": "this_box"}]}, tool)
        self.assertEqual((s, r.get("code")), (409, "REQUEST_REUSED"), r)

    def test_s13_a_box_of_its_own_words(self):
        q, _folder, _aid = self.factory("คำสั่งของตัวเอง")
        tool = self.tool_key(self.member()[0])
        for way in ("this_box", "all_boxes"):
            s, r = self.tryit(q, tool, self.body(q, tool, [("b1", "3 ย่อหน้า", "4 ย่อหน้า", way)]))
            self.assertEqual((s, r.get("code")), (422, "AGENT_NOT_LIBRARY"), r)

    def test_s14_another_factorys_flow_not_read_does_not_pause_it(self):
        """Was (with s17): another factory's flow that could not be read ({ broken, [] or no file) paused a library
        Agent (AGENT_USES_UNKNOWN). Phase 7 item 203: only this factory's boxes hold this factory's Agent, so the
        others are not read for it: all_boxes goes, and the broken flow is left as it is."""
        from anvil.projects import FLOW_FILE
        name = "นับไม่ครบ"
        q, _folder, aid = self.factory(name, shared_agent=True)
        _qx, fx = self.another("ไฟล์เสีย", aid, name, open_=False)
        good = (fx / FLOW_FILE).read_bytes()
        tool = self.tool_key(self.member()[0])
        for broken in ("{ ไม่ใช่ JSON", "[]", None):
            if broken is None:
                (fx / FLOW_FILE).unlink()
            else:
                (fx / FLOW_FILE).write_text(broken, encoding="utf-8")
            seen = self.read(q, "b2", tool)["agent"]
            self.assertEqual((seen["counted"], seen["boxes"]), (True, [f"{name}/b2", f"{name}/b3"]), (broken, seen))
            s, r = self.tryit(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "all_boxes")]))
            self.assertEqual(s, 200, (broken, r))
            self.assertNotIn("ไฟล์เสีย", json.dumps(r, ensure_ascii=False))
        (fx / FLOW_FILE).write_bytes(good)
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "all_boxes")]))
        self.assertEqual(s, 200, done)
        self.assertEqual(self.library_md(aid, name), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        self.other_left_alone("ไฟล์เสีย", fx, aid)

    # ---- Codex 22 Nov 2026 (ฉบับ 18 ตอบ): not every factory read
    def test_s15_one_box_here_one_not_read_goes_as_one(self):
        """Was: A and B, one box each with the same id, B's flow not read: only this_box went (503). Phase 7 item 203:
        B's box holds B's own Agent: A's one box is not shared, so it goes as a plain change, and B's file stays."""
        from anvil.projects import FLOW_FILE
        name = "หนึ่งกล่องที่นี่"
        q, folder, aid = self.factory(name)
        _qx, fx = self.another("อีกที่อ่านไม่ได้", aid, name, open_=True)
        (fx / FLOW_FILE).write_text("{ ไม่ใช่ JSON", encoding="utf-8")
        tool = self.tool_key(self.member()[0])
        seen = self.read(q, "b2", tool)["agent"]
        self.assertEqual((seen["counted"], seen["shared"]), (True, False), seen)
        s, r = self.tryit(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", "this_box")]))
        self.assertEqual((s, r.get("code")), (422, "AGENT_NOT_SHARED"), r)
        s, done, _full = self.send(q, tool, self.body(q, tool, [("b2", "3 ย่อหน้า", "4 ย่อหน้า", None)]))
        self.assertEqual(s, 200, done)
        self.assertEqual(self.box_ref(folder, "b2")["id"], aid, "b2 keeps its Agent")
        self.assertEqual(self.library_md(aid, name), MD.replace("3 ย่อหน้า", "4 ย่อหน้า"))
        self.assertEqual((fx / FLOW_FILE).read_text(encoding="utf-8"), "{ ไม่ใช่ JSON")

    def test_s16_a_copy_put_back_while_another_flow_is_not_read_goes(self):
        """As s7 (stopped, someone else wrote the box), with another factory's flow not read. Was: the copy stayed (that
        flow might hold it). Phase 7 item 203: only this factory's boxes may hold it, so it goes as in s7."""
        from anvil.projects import FLOW_FILE, read_project, write_project
        name = "คืนค่าตอนนับไม่ครบ"
        q, folder, aid = self.factory(name, shared_agent=True)
        _qx, fx = self.another("ผังเสียตอนคืน", aid, name, open_=False)
        tool = self.tool_key(self.member()[0])
        body = self.body(q, tool, [("b2", "3 ย่อหน้า", "8 ย่อหน้า", "this_box")])
        s, tried = self.tryit(q, tool, body)
        self.assertEqual(s, 200, tried)
        full = {**body, "request_id": uuid.uuid4().hex, "why": "ทดสอบ 2ข", "scope": tried["scope"], "rollback": []}
        self.send_dying("library", q, full, tool)
        self.assertEqual(self.lib(name).count_documents({}), 2, "the copy is in the library")
        flow = read_project(self.db, folder)["flow"]
        for n in flow["nodes"]:
            if n["id"] == "b2":
                n["executor"] = {"type": "agent", "provider": "codex", "agents_md": "# ของคนอื่น\n"}
        write_project(self.db, folder, flow)
        (fx / FLOW_FILE).write_text("{ ไม่ใช่ JSON", encoding="utf-8")
        self.s.start()
        self.assertEqual(self.folder_md(folder, "b2"), "# ของคนอื่น\n", "theirs stays")
        self.assertEqual(self.lib(name).count_documents({}), 1, "the copy no box of this factory uses is gone")
        doc = self.requests_of(name).find_one({"request_id": full["request_id"]})
        self.assertEqual(doc["state"], "failed", doc)
        self.assertEqual(self.library_md(aid, name), MD)
        self.assertEqual(self.history(name), [])

    def test_s18_an_agent_is_not_deleted_while_its_flow_is_not_read(self):
        """The library page's ลบ (Codex 22 Nov 2026), of the factory's own library since phase 7 item 203 (POST
        .../agents/delete): its flow not read may hold it, so no · a box holds it: skipped, not deleted · an open room
        counts, whatever the file says."""
        from anvil.projects import FLOW_FILE
        name = "ผังที่ใช้ตัวลบ"
        s, r = self.s.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        qx, fx = quote(name), Path(r["path"])
        s, a = self.s.req("POST", f"/api/flows/{qx}/agents", {"name": "ลบไม่ได้", "category": "189", "total": 1,
                                                             "def": {"type": "agent", "provider": "codex", "agents_md": MD}})
        self.assertEqual(s, 200, a)
        box = {"id": "c1", "kind": "box", "parent": None, "label": "ค1", "x": 0, "y": 0, "inputs": [], "outputs": [],
               "executor": {"type": "agent", "provider": "codex", "agents_md": MD, "agent": {"id": a["id"], "name": "ลบไม่ได้"}}}
        self.assertEqual(self.s.req("PUT", f"/api/flows/{qx}", {"schema": "anvil-flow/1", "name": name, "nodes": [box], "edges": []})[0], 200)
        self.assertEqual(self.s.req("POST", f"/api/projects/{qx}/team", {"open": True})[0], 200)  # a live room is for a factory open to the team
        good = (fx / FLOW_FILE).read_bytes()
        delete = lambda: self.s.req("POST", f"/api/flows/{qx}/agents/delete", {"ids": [a["id"]]})  # noqa: E731
        held = {"deleted": [], "skipped": [{"id": a["id"], "name": "ลบไม่ได้", "boxes": ["ค1"]}], "missing": [], "undo": None}
        for broken in ("{ ไม่ใช่ JSON", "[]", None):
            if broken is None:
                (fx / FLOW_FILE).unlink()
            else:
                (fx / FLOW_FILE).write_text(broken, encoding="utf-8")
            s, r = delete()
            self.assertIn(s, (404, 422, 503), (broken, r))
            self.assertIsNotNone(self.agent_doc(a["id"], name), (broken, "still in the library"))
        (fx / FLOW_FILE).write_bytes(good)
        self.assertEqual(delete(), (200, held), "a box holds it: skipped")
        # its room open: the room has c1 with it, whatever the file says now
        s, r = self.s.req("POST", f"/api/live/{qx}/sync", {"cid": "boss-del", **IDLE})
        self.assertEqual(s, 200, r)
        (fx / FLOW_FILE).write_text("{ ไม่ใช่ JSON", encoding="utf-8")
        self.assertEqual(delete(), (200, held))
        # the folder read, without c1 (as before the room puts c1 there): the room has it, so no
        (fx / FLOW_FILE).write_text(json.dumps({"schema": "anvil-flow/1", "name": name, "nodes": [], "edges": []}), encoding="utf-8")
        self.assertEqual(delete(), (200, held))
        self.assertIsNotNone(self.agent_doc(a["id"], name), "still in the library")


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
        tools.tried[tools._what("f", "b1", "a", "b")[0]] = {"scope": "1" * 64}
        # every tool goes through request() (0.3.0: it may find the owner's new address): its settings, no Sheet
        old_call, old_sleep, old_doc = m.call, m.time.sleep, m.load_doc
        m.call, m.time.sleep, m.load_doc = fake_call, lambda s: None, lambda: {"server": "http://x", "key": "k"}
        try:
            with self.assertRaises(m.ToolFail) as e:
                tools.apply_edit_text("f", "b1", "a", "b", "ทดสอบ")
            self.assertIn("ยังไม่รู้ว่าแก้แล้วหรือยัง", e.exception.text)
            self.assertEqual(tools.apply_edit_text("f", "b1", "a", "b", "ทดสอบ"), {"done": True})
        finally:
            m.call, m.time.sleep, m.load_doc = old_call, old_sleep, old_doc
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
        self.assertEqual(names, ["anvil_status", "list_factories", "read_box", "try_edit_text", "apply_edit_text", "read_flow",
                                 "check_flow", "history", "list_runs", "read_run", "read_path", "try_changes", "apply_changes",
                                 "pull_box", "push_box"])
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
        # step 3: a gate and a pipe through the same two calls; the AI never carries a base or a scope
        changes = [{"do": "add_gate", "key": "entry", "gate": "receive", "label": "ทางเข้า", "group": None},
                   {"do": "connect", "from": {"box": "entry", "port": "ออก"}, "to": {"box": "b1", "port": "เข้า"}}]
        bad, r = tool("apply_changes", factory="ผ่าน MCP", changes=changes, why="x")
        self.assertTrue(bad and "try_changes" in r["refused"], "try first")
        bad, r = tool("try_changes", factory="ผ่าน MCP", changes=changes)
        self.assertFalse(bad, r)
        self.assertTrue(r["ok"], r)
        bad, r = tool("apply_changes", factory="ผ่าน MCP", changes=changes, why="ทางเข้าใหม่")
        self.assertFalse(bad, r)
        gid = r["made"]["entry"]
        bad, f = tool("read_flow", factory="ผ่าน MCP")
        self.assertFalse(bad, f)
        self.assertIn({"box": gid, "port": "out"}, [p["from"] for p in f["pipes"]])
        bad, r = tool("list_runs", factory="ผ่าน MCP", limit="5")
        self.assertTrue(bad and "integer" in r["refused"], "an integer is an integer")
        bad, r = tool("try_changes", factory="ผ่าน MCP", changes=[{"do": "remove_box", "box": gid}])
        self.assertTrue(bad and "read_box" in r["refused"], "what goes is read first")


if __name__ == "__main__":
    unittest.main()
