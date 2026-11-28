"""🧰 The box's files through the AI tool (phase 7 item 189 step 2ค; plan data/เครื่องมือAIทีม/แผนขั้น2.md "2ค",
checked by Codex): pull_box writes a box's AGENTS.md and files into a folder of the member's machine, push_box sends
back what changed (set_files), checked as every change of the tool is.

Codex's stop for step 2: a member pulls, edits, pushes the files and reads them back the same, and the files of the
other places stay as they were.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_box_files
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER_DIR = HERE.parent
sys.path.insert(0, str(SERVER_DIR))
sys.path.insert(0, str(HERE))

from test_runtime import mongo_ok  # noqa: E402
import test_tool as tt  # noqa: E402  (the module, not its classes: unittest would run every TestCase found here)
from test_tool import FAR, MD, VERSION, quote  # noqa: E402

MCP = SERVER_DIR / "aitool" / "anvil_mcp.py"
EX1 = "ตัวอย่างข่าวที่ดี: ย่อหน้าแรกบอกว่าเกิดอะไร\n".encode("utf-8")
SCRIPT = b"import json\nprint(json.dumps({'ok': True}))\n"
SCHEMA = b'{"type": "object", "properties": {"title": {"type": "string"}}}\n'
RULES = b"def after(answer):\n    return answer\n"
CHECK = b"def check(folder):\n    return True\n"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def a_pdf(words: str) -> bytes:
    """A one-page PDF that says `words` (pypdf writes it: the Server reads its text with pypdf too)."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    w = PdfWriter()
    page = w.add_blank_page(300, 300)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): w._add_object(font)})})
    body = DecodedStreamObject()
    body.set_data(f"BT /F1 12 Tf 20 150 Td ({words}) Tj ET".encode("latin-1"))
    page[NameObject("/Contents")] = w._add_object(body)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class BoxFilesTests(unittest.TestCase):
    setUp = tt.ToolTests.setUp
    member = tt.ToolTests.member
    tool_key = tt.ToolTests.tool_key
    library_md = tt.ToolTests.library_md
    agent_doc = tt.ToolTests.agent_doc
    lib = tt.ToolTests.lib
    history = tt.ToolTests.history
    factory_shared = tt.ToolTests.factory

    # ---- helpers
    def put(self, raw: bytes, headers: dict | None = None, path: str = "/api/blobs/") -> int:
        r = urllib.request.Request(self.s.url + path + sha(raw), data=raw, method="PUT",
                                   headers={"Content-Type": "application/octet-stream", **(headers or {})})
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status
        except urllib.error.HTTPError as e:
            return e.code

    def get(self, path: str, headers: dict) -> tuple[int, bytes]:
        r = urllib.request.Request(self.s.url + path, headers=headers)
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def made(self, name: str) -> tuple[str, Path, str]:
        """A factory open to the team: b1 (its own AGENTS.md, one example), b2 (a library Agent only it uses), p1
        (python), f1 (answers in a form: schema + rules), c1 (an Agent with a check after its work)."""
        for raw in (EX1, SCRIPT, SCHEMA, RULES, CHECK):
            self.assertEqual(self.put(raw), 200)
        ref = lambda n, raw: {"name": n, "sha256": sha(raw), "size": len(raw)}  # noqa: E731
        agent = {"type": "agent", "provider": "codex", "agents_md": MD}
        s, r = self.s.req("POST", "/api/projects", {"name": name})
        self.assertEqual(s, 200, r)
        s, ag = self.s.req("POST", f"/api/flows/{quote(name)}/agents", {"name": "นักเขียน", "total": 1, "def": agent})  # 📚 the factory's own (item 202)
        self.assertEqual(s, 200, ag)

        def box(nid, ex):
            return {"id": nid, "kind": "box", "parent": None, "label": f"กล่อง {nid}", "x": 0, "y": 0,
                    "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "executor": ex}
        nodes = [box("b1", {**agent, "examples": [ref("ตัวอย่าง1.md", EX1)]}),
                 box("b2", {**agent, "agent": {"id": ag["id"], "name": "นักเขียน"}}),
                 box("p1", {"type": "python", "scripts": [ref("main.py", SCRIPT)], "main": "main.py", "packages": []}),
                 box("f1", {**agent, "answer": "form", "form": {"schema": ref("schema.json", SCHEMA), "rules": ref("rules.py", RULES)}}),
                 box("c1", {**agent, "check": ref("check.py", CHECK)})]
        q = quote(name)
        self.assertEqual(self.s.req("PUT", f"/api/flows/{q}", {"schema": "anvil-flow/1", "name": name, "nodes": nodes, "edges": []})[0], 200)
        self.assertEqual(self.s.req("POST", f"/api/projects/{q}/team", {"open": True})[0], 200)
        return q, Path(r["path"]), ag["id"]

    def ex(self, folder: Path, box: str) -> dict:
        from anvil.projects import read_project
        return next(n for n in read_project(self.db, folder)["flow"]["nodes"] if n["id"] == box)["executor"]

    def mcp(self, web: dict):
        """The tool as Claude / Codex start it, joined with this member's ticket: tool(name, **args) → (refused, answer)."""
        ticket = self.s.req("POST", "/api/team/tool/ticket", None, web)[1]["ticket"]
        env = {**os.environ, "ANVIL_AI_HOME": str(self.tmp / f"ai-{uuid.uuid4().hex[:6]}"), "PYTHONIOENCODING": "utf-8"}
        j = subprocess.run([sys.executable, str(MCP), "--join", ticket, "--server", self.s.url], env=env, capture_output=True, timeout=60)
        self.assertEqual(j.returncode, 0, j.stderr.decode("utf-8", "replace"))
        p = subprocess.Popen([sys.executable, str(MCP)], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: (p.kill(), p.wait(), p.stdin.close(), p.stdout.close()))
        n = [0]

        def rpc(method, params=None):
            n[0] += 1
            p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": n[0], "method": method, "params": params or {}}) + "\n").encode())
            p.stdin.flush()
            return json.loads(p.stdout.readline())
        rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}})

        def tool(name, **args):
            r = rpc("tools/call", {"name": name, "arguments": args})["result"]
            return r["isError"], json.loads(r["content"][0]["text"])
        return tool

    def body(self, q: str, tool: dict, box: str, **change) -> dict:
        s, r = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/{box}", None, tool)
        self.assertEqual(s, 200, r)
        return {"base": {box: r["base"]}, "changes": [{"do": "set_files", "box": box, **change}]}

    def tryit(self, q: str, tool: dict, body: dict):
        return self.s.req("POST", f"/api/team/tool/flows/{q}/changes/try", body, tool)

    # ---- pull, edit, push
    def test_f1_pull_then_push_unchanged_sends_nothing(self):
        name = "ดึงแล้วส่ง"
        q, folder, _aid = self.made(name)
        tool = self.mcp(self.member()[0])
        at = self.tmp / "กล่องของฉัน"
        bad, r = tool("pull_box", factory=name, box="b1", folder=str(at))
        self.assertFalse(bad, r)
        self.assertEqual(sorted(r["files"]), ["AGENTS.md", "examples/ตัวอย่าง1.md"])
        self.assertEqual((at / "AGENTS.md").read_text(encoding="utf-8"), MD)
        self.assertEqual((at / "examples" / "ตัวอย่าง1.md").read_bytes(), EX1)
        bad, r = tool("push_box", factory=name, box="b1", folder=str(at), why="ไม่ได้แก้")
        self.assertEqual((bad, r.get("nothing")), (False, True), r)
        self.assertEqual(self.history(name), [], "nothing sent, nothing in the history")
        bad, r = tool("pull_box", factory=name, box="b1", folder="relative/folder")
        self.assertTrue(bad and "ที่อยู่เต็ม" in r["refused"], r)
        (self.tmp / "มีของ").mkdir()
        (self.tmp / "มีของ" / "งานอื่น.txt").write_text("x", encoding="utf-8")
        bad, r = tool("pull_box", factory=name, box="b1", folder=str(self.tmp / "มีของ"))
        self.assertTrue(bad and "มีของอยู่แล้ว" in r["refused"], "never over files it did not pull")
        bad, r = tool("pull_box", factory=name, box="p1", folder=str(at))
        self.assertTrue(bad and "ใช้โฟลเดอร์อื่น" in r["refused"], "the folder of another box")

    def test_f2_agents_md_and_a_new_example_read_back_the_same(self):
        name = "แก้ไฟล์"
        q, folder, aid = self.made(name)
        tool = self.mcp(self.member()[0])
        at = self.tmp / "b1"
        self.assertFalse(tool("pull_box", factory=name, box="b1", folder=str(at))[0])
        new_md = MD.replace("3 ย่อหน้า", "4 ย่อหน้า")
        (at / "AGENTS.md").write_bytes(new_md.replace("\n", "\r\n").encode("utf-8"))  # written on Windows
        (at / "examples" / "ตัวอย่าง2.md").write_bytes(b"# two\n")
        (at / ".DS_Store").write_bytes(b"mac")  # a Mac's: never sent
        bad, r = tool("push_box", factory=name, box="b1", folder=str(at), why="เพิ่มตัวอย่าง", try_only=True)
        self.assertFalse(bad, r)
        self.assertEqual((r["ok"], r["sent"]), (True, False), r)
        self.assertEqual(self.ex(folder, "b1")["agents_md"], MD, "only tried")
        bad, r = tool("push_box", factory=name, box="b1", folder=str(at), why="เพิ่มตัวอย่าง")
        self.assertFalse(bad, r)
        self.assertTrue(r["done"], r)
        self.assertIn("ตรงกับกล่องแล้ว", r["folder"])
        ex = self.ex(folder, "b1")
        self.assertEqual(ex["agents_md"], new_md, "as the box keeps it: no CRLF")
        self.assertEqual([(e["name"], e["sha256"]) for e in ex["examples"]],
                         [("ตัวอย่าง1.md", sha(EX1)), ("ตัวอย่าง2.md", sha(b"# two\n"))], "the old one first, as it was")
        self.assertEqual(ex["examples"][1]["size"], 6)
        h = self.history(name)[0]["text"]
        self.assertIn("AGENTS.md", h)
        self.assertIn("ตัวอย่าง +1 −0", h)
        self.assertEqual(tool("push_box", factory=name, box="b1", folder=str(at), why="อีกครั้ง")[1].get("nothing"), True,
                         "the folder is the box now")
        bad, chk = tool("check_flow", factory=name)
        self.assertFalse(bad, chk)
        self.assertFalse([i for i in chk["issues"] if i.get("box") == "b1" and i["level"] == "error"], chk)
        # a box of the library: the Agent in the library, the room, the folder
        at2 = self.tmp / "b2"
        self.assertFalse(tool("pull_box", factory=name, box="b2", folder=str(at2))[0])
        (at2 / "AGENTS.md").write_text(MD + "# เพิ่ม\nย่อหน้าละไม่เกิน 3 บรรทัด\n", encoding="utf-8")
        bad, r = tool("push_box", factory=name, box="b2", folder=str(at2), why="เพิ่มข้อห้าม")
        self.assertFalse(bad, r)
        self.assertEqual(self.library_md(aid), MD + "# เพิ่ม\nย่อหน้าละไม่เกิน 3 บรรทัด\n")
        self.assertEqual(self.ex(folder, "b2")["agents_md"], self.library_md(aid))
        # the other places of every box stay as they were
        self.assertEqual(self.ex(folder, "f1")["form"]["schema"]["sha256"], sha(SCHEMA))
        self.assertEqual(self.ex(folder, "p1")["scripts"][0]["sha256"], sha(SCRIPT))

    def test_f3_a_python_boxs_script_and_its_packages(self):
        name = "สคริปต์"
        q, folder, _aid = self.made(name)
        tool = self.mcp(self.member()[0])
        at = self.tmp / "p1"
        bad, r = tool("pull_box", factory=name, box="p1", folder=str(at))
        self.assertEqual((bad, r["files"]), (False, ["scripts/main.py"]), r)
        new = b"import json\nimport requests\nprint(json.dumps({'ok': requests is not None}))\n"
        (at / "scripts" / "main.py").write_bytes(new)
        (at / "scripts" / "helper.py").write_bytes(b"X = 1\n")
        bad, r = tool("push_box", factory=name, box="p1", folder=str(at), why="ใช้ requests")
        self.assertFalse(bad, r)
        ex = self.ex(folder, "p1")
        self.assertEqual([(s["name"], s["sha256"]) for s in ex["scripts"]], [("main.py", sha(new)), ("helper.py", sha(b"X = 1\n"))])
        self.assertEqual((ex["packages"], ex["main"]), (["requests"], "main.py"), "found again, as the screen does")
        self.assertIn("สคริปต์ +2 −1", self.history(name)[0]["text"])
        (at / "scripts" / "main.py").unlink()
        bad, r = tool("push_box", factory=name, box="p1", folder=str(at), why="เอาไฟล์หลักออก")
        self.assertFalse(bad, r)
        self.assertEqual((r["ok"], r["sent"]), (False, False), "ลอง said no (a new error): not sent")
        self.assertIn("SCRIPT_MAIN", [e["code"] for e in r["new_errors"]])
        self.assertEqual(self.ex(folder, "p1")["main"], "main.py")
        self.assertEqual(len(self.ex(folder, "p1")["scripts"]), 2)

    def test_f4_an_old_file_back_only_on_purpose(self):
        name = "ไฟล์รุ่นเก่า"
        q, folder, _aid = self.made(name)
        tool = self.mcp(self.member()[0])
        at = self.tmp / "b1"
        self.assertFalse(tool("pull_box", factory=name, box="b1", folder=str(at))[0])
        (at / "examples" / "ตัวอย่าง1.md").write_bytes(b"version 2\n")
        self.assertFalse(tool("push_box", factory=name, box="b1", folder=str(at), why="รุ่น 2")[0])
        (at / "examples" / "ตัวอย่าง1.md").write_bytes(EX1)  # yesterday's file from another folder
        bad, r = tool("push_box", factory=name, box="b1", folder=str(at), why="กลับไปรุ่น 1")
        self.assertEqual((bad, r["code"]), (True, "OLD_VERSION"), r)
        self.assertEqual(self.ex(folder, "b1")["examples"][0]["sha256"], sha(b"version 2\n"))
        bad, r = tool("push_box", factory=name, box="b1", folder=str(at), why="คุณTop สั่งให้ย้อน", rollback=True)
        self.assertFalse(bad, r)
        self.assertEqual(self.ex(folder, "b1")["examples"][0]["sha256"], sha(EX1))

    def test_f5_stale_folder_and_a_shared_agent(self):
        name = "ใช้ร่วม"
        q, folder, aid = self.factory_shared(name, shared_agent=True)  # b2 and b3 hold one library Agent
        web, _m = self.member()
        tool = self.mcp(web)
        at = self.tmp / "b2"
        self.assertFalse(tool("pull_box", factory=name, box="b2", folder=str(at))[0])
        (at / "AGENTS.md").write_text(MD.replace("3 ย่อหน้า", "2 ย่อหน้า"), encoding="utf-8")
        bad, r = tool("push_box", factory=name, box="b2", folder=str(at), why="สั้นลง")
        self.assertEqual((bad, r["code"]), (True, "AGENT_SHARED"), r)
        bad, r = tool("push_box", factory=name, box="b2", folder=str(at), why="สั้นลง เฉพาะกล่องนี้", agent="this_box")
        self.assertFalse(bad, r)
        b2, b3 = self.ex(folder, "b2"), self.ex(folder, "b3")
        self.assertNotEqual(b2["agent"]["id"], aid, "a copy of its own")
        self.assertEqual((b2["agents_md"], b3["agents_md"], self.library_md(aid)), (MD.replace("3 ย่อหน้า", "2 ย่อหน้า"), MD, MD))
        # the box changed after the pull (someone else): the folder of then is refused, never written over it
        at1 = self.tmp / "b1"
        self.assertFalse(tool("pull_box", factory=name, box="b1", folder=str(at1))[0])
        other = self.tool_key(self.member("ต้น")[0])
        base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, other)[1]["base"]
        body = {"base": {"b1": base}, "changes": [{"do": "edit_text", "box": "b1", "old": "3 ย่อหน้า", "new": "5 ย่อหน้า"}]}
        tried = self.tryit(q, other, body)[1]
        s, r = self.s.req("POST", f"/api/team/tool/flows/{q}/changes",
                          {**body, "request_id": uuid.uuid4().hex, "why": "ต้นแก้", "scope": tried["scope"], "rollback": []}, other)
        self.assertEqual(s, 200, r)
        (at1 / "AGENTS.md").write_text(MD.replace("ห้ามเดาตัวเลข", "ห้ามเดาตัวเลขและชื่อคน"), encoding="utf-8")
        bad, r = tool("push_box", factory=name, box="b1", folder=str(at1), why="เพิ่มข้อห้าม")
        self.assertEqual((bad, r["code"]), (True, "STALE"), r)
        self.assertIn("5 ย่อหน้า", self.ex(folder, "b1")["agents_md"], "ต้น's change stays")
        bad, r = tool("pull_box", factory=name, box="b1", folder=str(at1))
        self.assertTrue(bad and "ยังไม่ได้ส่ง" in r["refused"], "a pull never drops what was edited and not sent")

    def test_f6_form_check_and_a_pdf(self):
        name = "แบบฟอร์ม"
        q, folder, _aid = self.made(name)
        tool = self.mcp(self.member()[0])
        at = self.tmp / "f1"
        bad, r = tool("pull_box", factory=name, box="f1", folder=str(at))
        self.assertEqual(sorted(r["files"]), ["AGENTS.md", "form/rules.py", "form/schema.json"], r)
        new = b'{"type": "object", "properties": {"title": {"type": "string"}, "lead": {"type": "string"}}}\n'
        (at / "form" / "schema.json").write_bytes(new)
        bad, r = tool("push_box", factory=name, box="f1", folder=str(at), why="เพิ่มช่อง lead")
        self.assertFalse(bad, r)
        form = self.ex(folder, "f1")["form"]
        self.assertEqual((form["schema"]["sha256"], form["schema"]["name"], form["rules"]["sha256"]), (sha(new), "schema.json", sha(RULES)))
        (at / "form" / "schema.json").rename(at / "form" / "schema2.json")
        bad, r = tool("push_box", factory=name, box="f1", folder=str(at), why="เปลี่ยนชื่อ")
        self.assertTrue(bad and "เปลี่ยนชื่อไฟล์ไม่ได้" in r["refused"], r)
        at2 = self.tmp / "c1"
        self.assertFalse(tool("pull_box", factory=name, box="c1", folder=str(at2))[0])
        (at2 / "check" / "check.py").write_bytes(b"def check(folder):\n    return False\n")
        pdf = a_pdf("Bangkok rain 40 mm")
        (at2 / "examples").mkdir()
        (at2 / "examples" / "ข่าว.pdf").write_bytes(pdf)
        bad, r = tool("push_box", factory=name, box="c1", folder=str(at2), why="ตัวตรวจใหม่ และตัวอย่าง PDF")
        self.assertFalse(bad, r)
        ex = self.ex(folder, "c1")
        self.assertEqual(ex["check"]["sha256"], sha(b"def check(folder):\n    return False\n"))
        text = ex["examples"][0]["text"]
        self.assertGreater(text["words"], 0, text)
        from anvil import blobs
        self.assertIn("Bangkok", blobs.read(self.db, text["sha256"]).decode("utf-8"), "the Server read it, as the screen's does")

    # ---- what the Server refuses (the tool's routes, without the MCP)
    def test_f7_what_is_refused(self):
        name = "ไม่รับ"
        q, folder, _aid = self.made(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        mine = b"# mine\n"
        self.assertEqual(self.put(mine, tool, "/api/team/tool/blobs/"), 200)
        owners = b"# the owner's, of another factory\n"
        self.assertEqual(self.put(owners), 200)
        ex = lambda *files: {"files": {"examples": [{"name": n, "sha256": s} for n, s in files]}}  # noqa: E731
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", **ex(("ตัวอย่าง1.md", sha(EX1)), ("x.md", sha(owners)))))
        self.assertEqual((s, r["code"]), (403, "FILE_NOT_YOURS"), "a file of the store the box does not have")
        self.db.tool_uploads.insert_one({"member": _m["member_id"], "sha": "e" * 64, "at": __import__("anvil.queue", fromlist=["now"]).now()})
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", **ex(("x.md", "e" * 64))))
        self.assertEqual((s, r["code"]), (404, "FILE_MISSING"))
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", **ex(("ตัวอย่าง1.md", sha(EX1)))))
        self.assertEqual((s, r["code"]), (422, "NOTHING_CHANGES"))
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", **ex(("ก,ข.md", sha(mine)))))
        self.assertEqual(s, 200, r)
        self.assertFalse(r["ok"], "a name ตรวจผัง refuses: a new error")
        self.assertIn("EXAMPLE_NAME", [e["code"] for e in r["new_errors"]])
        s, r = self.tryit(q, tool, self.body(q, tool, "p1", **ex(("x.md", sha(mine)))))
        self.assertEqual((s, r["code"]), (422, "PLACE_NOT_HERE"))
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", files={"examples": None}))
        self.assertEqual(s, 422, "null is not 'delete': [] is")
        s, r = self.tryit(q, tool, self.body(q, tool, "f1", files={"form_schema": {"name": "other.json", "sha256": sha(mine)}}))
        self.assertEqual((s, r["code"]), (422, "FILE_RENAMED"))
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", files={"examples": []}))
        self.assertEqual((s, r["changes"][0]["what"]), (200, "ไฟล์: ตัวอย่าง +0 −1"), "[] = every file of it goes")
        # reading: only a file the box runs now
        path = lambda box, s_: f"/api/team/tool/flows/{q}/boxes/{box}/files/{s_}"  # noqa: E731
        self.assertEqual(self.get(path("b1", sha(EX1)), tool), (200, EX1))
        self.assertEqual(self.get(path("b1", sha(SCRIPT)), tool)[0], 404, "p1's file, asked through b1")
        self.assertEqual(self.get(path("b1", sha(owners)), tool)[0], 404, "any other file of the store")
        self.assertEqual(self.get(path("b1", "0" * 64), tool)[0], 404)
        # a member who may only look: no upload, no change
        viewer = self.tool_key(self.member("ดู", role="view")[0])
        self.assertEqual(self.put(b"# viewer\n", viewer, "/api/team/tool/blobs/"), 403)
        self.assertEqual(self.get(path("b1", sha(EX1)), viewer)[0], 200, "reading is fine")
        self.assertEqual(self.put(b"# no key\n", {**FAR, "X-Anvil-Tool": VERSION}, "/api/team/tool/blobs/"), 401)

    # ---- Codex 23 Nov 2026 (ฉบับ 29ง): rights on files, drafts kept, the scope shown, AGENTS.md is text
    another = tt.AgentShareTests.another

    def put_as(self, digest: str, raw: bytes, headers: dict) -> int:
        r = urllib.request.Request(self.s.url + "/api/team/tool/blobs/" + digest, data=raw, method="PUT",
                                   headers={"Content-Type": "application/octet-stream", **headers})
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status
        except urllib.error.HTTPError as e:
            return e.code

    def tools_here(self, web: dict):
        """The tool in this process (its calls can be cut or slowed), with this member's key: (module, Tools())."""
        import importlib
        ticket = self.s.req("POST", "/api/team/tool/ticket", None, web)[1]["ticket"]
        home = self.tmp / f"ai-{uuid.uuid4().hex[:6]}"
        env = {**os.environ, "ANVIL_AI_HOME": str(home), "PYTHONIOENCODING": "utf-8"}
        j = subprocess.run([sys.executable, str(MCP), "--join", ticket, "--server", self.s.url], env=env, capture_output=True, timeout=60)
        self.assertEqual(j.returncode, 0, j.stderr.decode("utf-8", "replace"))
        old = os.environ.get("ANVIL_AI_HOME")
        os.environ["ANVIL_AI_HOME"] = str(home)
        self.addCleanup(lambda: os.environ.pop("ANVIL_AI_HOME") if old is None else os.environ.__setitem__("ANVIL_AI_HOME", old))
        m = importlib.import_module("aitool.anvil_mcp")
        for name in ("request", "request_raw"):
            self.addCleanup(setattr, m, name, getattr(m, name))
        self.addCleanup(setattr, m.time, "sleep", m.time.sleep)
        return m, m.Tools()

    def test_g1_a_known_sha_with_other_bytes_gives_no_right(self):
        name = "สิทธิ์ไฟล์"
        q, folder, _aid = self.made(name)
        web, _m = self.member()
        tool = self.tool_key(web)
        owners = b"# the owner's file\n"
        self.assertEqual(self.put(owners), 200)
        self.assertEqual(self.put_as(sha(owners), b"anything else", tool), 422, "stored already: its bytes are still checked")
        change = {"files": {"examples": [{"name": "ตัวอย่าง1.md", "sha256": sha(EX1)}, {"name": "x.md", "sha256": sha(owners)}]}}
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", **change))
        self.assertEqual((s, r["code"]), (403, "FILE_NOT_YOURS"), "the wrong bytes gave no right to the file")
        self.assertEqual(self.put_as(sha(owners), owners, tool), 200, "the same bytes: a member who has the file may name it")
        s, r = self.tryit(q, tool, self.body(q, tool, "b1", **change))
        self.assertEqual((s, r["ok"]), (200, True), r)

    def test_g2_a_draft_is_never_lost(self):
        name = "ร่างไม่หาย"
        q, folder, _aid = self.made(name)
        m, tools = self.tools_here(self.member()[0])
        at = self.tmp / "b1"
        tools.pull_box(name, "b1", str(at))
        real = m.request_raw

        def saved_meanwhile(method, path, data=None):  # the member saves AGENTS.md while the box downloads
            (at / "AGENTS.md").write_text("ร่างที่กำลังพิมพ์", encoding="utf-8")
            return real(method, path, data)
        m.request_raw = saved_meanwhile
        with self.assertRaises(m.ToolFail) as e:
            tools.pull_box(name, "b1", str(at))
        self.assertIn("AGENTS.md", e.exception.text)
        self.assertEqual((at / "AGENTS.md").read_text(encoding="utf-8"), "ร่างที่กำลังพิมพ์", "looked at again before replacing")
        m.request_raw = real
        # a mark changed to reach outside the folder: nothing outside is touched
        (at / "AGENTS.md").write_text(MD, encoding="utf-8")
        outside = self.tmp / "ข้างนอก.txt"
        outside.write_text("ของคนอื่น", encoding="utf-8")
        mark = json.loads((at / ".anvil-box.json").read_text(encoding="utf-8"))
        bad = {**mark, "files": {**mark["files"], "../ข้างนอก.txt": sha("ของคนอื่น".encode())}}
        (at / ".anvil-box.json").write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(m.ToolFail):
            tools.pull_box(name, "b1", str(at))
        self.assertTrue(outside.exists())
        (at / ".anvil-box.json").write_text(json.dumps(mark, ensure_ascii=False), encoding="utf-8")
        # sent, and someone else wrote the box right after: pull goes on from what was sent, a later draft stays
        other = self.tool_key(self.member("ต้น")[0])
        real_req = m.request

        def then_someone(method, path, body=None):
            got = real_req(method, path, body)
            if method == "POST" and path.endswith("/changes"):
                base = self.s.req("GET", f"/api/team/tool/flows/{q}/boxes/b1", None, other)[1]["base"]
                b = {"base": {"b1": base}, "changes": [{"do": "edit_text", "box": "b1", "old": "3 ย่อหน้า", "new": "5 ย่อหน้า"}]}
                tried = self.tryit(q, other, b)[1]
                self.assertEqual(self.s.req("POST", f"/api/team/tool/flows/{q}/changes",
                                            {**b, "request_id": uuid.uuid4().hex, "why": "ต้นแก้", "scope": tried["scope"], "rollback": []},
                                            other)[0], 200)
            return got
        m.request = then_someone
        (at / "examples" / "ตัวอย่าง2.md").write_bytes(b"# two\n")
        r = tools.push_box(name, "b1", str(at), "เพิ่มตัวอย่าง")
        m.request = real_req
        self.assertTrue(r["done"], r)
        self.assertIn("ดึงใหม่", r["folder"])
        (at / "examples" / "ร่าง.md").write_bytes(b"# typed after\n")
        with self.assertRaises(m.ToolFail) as e:
            tools.pull_box(name, "b1", str(at))
        self.assertIn("examples/ร่าง.md", e.exception.text, "what was typed after the send is a draft")
        self.assertNotIn("ตัวอย่าง2.md", e.exception.text, "what was sent is not")
        (at / "examples" / "ร่าง.md").unlink()
        tools.pull_box(name, "b1", str(at))
        self.assertIn("5 ย่อหน้า", (at / "AGENTS.md").read_text(encoding="utf-8"), "the other member's change came down")
        self.assertEqual((at / "examples" / "ตัวอย่าง2.md").read_bytes(), b"# two\n")

    def test_g3_the_scope_shown_and_an_answer_lost(self):
        name = "ขอบเขตที่เห็น"
        q, folder, aid = self.factory_shared(name, shared_agent=True)  # b2 and b3
        m, tools = self.tools_here(self.member()[0])
        m.time.sleep = lambda s: None
        at = self.tmp / "b2"
        tools.pull_box(name, "b2", str(at))
        (at / "AGENTS.md").write_text(MD.replace("3 ย่อหน้า", "2 ย่อหน้า"), encoding="utf-8")
        r = tools.push_box(name, "b2", str(at), "สั้นลงทุกกล่อง", agent="all_boxes", try_only=True)
        self.assertEqual(sorted(u for u in r["touches"] if u.startswith("unit:")), [f"unit:{aid}:{name}/b2", f"unit:{aid}:{name}/b3"])
        # a third box of this factory takes the Agent before ส่งจริง (another factory's box would hold an Agent of
        # its own library: item 203)
        a = self.agent_doc(aid, name)
        b4 = {"kind": "box", "parent": None, "label": "4 อีกกล่อง", "x": 10, "y": 300, "inputs": [{"id": "in", "name": "เข้า"}],
              "outputs": [{"id": "out", "name": "ออก"}], "executor": {**a["def"], "agent": {"id": aid, "name": a["name"]}}}
        s, r2 = self.s.req("POST", f"/api/live/{q}/sync", {"cid": "boss-g3", **tt.IDLE,
                                                           "ops": [{"k": "node", "id": "b4", "new": True, "set": b4}]})
        self.assertEqual((s, r2.get("fix")), (200, []), r2)
        with self.assertRaises(m.ToolFail) as e:
            tools.push_box(name, "b2", str(at), "สั้นลงทุกกล่อง", agent="all_boxes")
        self.assertEqual(e.exception.code, "SCOPE_CHANGED")
        self.assertIn(f"{name}/b4", e.exception.text, "the new list, said")
        self.assertEqual(self.library_md(aid), MD, "not sent to 3 boxes when 2 were shown")
        r = tools.push_box(name, "b2", str(at), "สั้นลงทุกกล่อง", agent="all_boxes")  # the member saw the 3: again
        self.assertTrue(r["done"], r)
        self.assertEqual(self.library_md(aid), MD.replace("3 ย่อหน้า", "2 ย่อหน้า"))
        # a send whose answer never came: sent again with its id first (no STALE from its own change)
        (at / "AGENTS.md").write_text(MD.replace("3 ย่อหน้า", "1 ย่อหน้า"), encoding="utf-8")
        real = m.request

        def lost(method, path, body=None):
            got = real(method, path, body)
            if method == "POST" and path.endswith("/changes"):
                raise m.Unreachable("the answer was lost")
            return got
        m.request = lost
        with self.assertRaises(m.ToolFail) as e:
            tools.push_box(name, "b2", str(at), "เหลือย่อหน้าเดียว", agent="all_boxes")
        self.assertIn("ยังไม่รู้ว่าแก้แล้วหรือยัง", e.exception.text)
        m.request = real
        with self.assertRaises(m.ToolFail) as e:
            tools.pull_box(name, "b2", str(at))
        self.assertIn("ยังไม่รู้ผล", e.exception.text)
        r = tools.push_box(name, "b2", str(at), "เหลือย่อหน้าเดียว", agent="all_boxes")
        self.assertTrue(r["done"], r)
        self.assertIn("ตรงกับกล่องแล้ว", r["folder"])
        self.assertEqual(self.library_md(aid), MD.replace("3 ย่อหน้า", "1 ย่อหน้า"))
        self.assertEqual(sum("เหลือย่อหน้าเดียว" in e["text"] for e in self.history(name)), 1, "done once")

    def test_g4_an_example_with_the_agents_md_bytes(self):
        name = "เหมือนคำสั่ง"
        q, folder, _aid = self.made(name)
        m, tools = self.tools_here(self.member()[0])
        at = self.tmp / "b1"
        tools.pull_box(name, "b1", str(at))
        (at / "examples" / "notes.md").write_bytes(MD.encode("utf-8"))  # the box's AGENTS.md, every byte
        r = tools.push_box(name, "b1", str(at), "เก็บคำสั่งไว้เป็นตัวอย่าง")
        self.assertTrue(r["done"], r)
        ex = self.ex(folder, "b1")
        self.assertEqual([e["name"] for e in ex["examples"]], ["ตัวอย่าง1.md", "notes.md"])
        at2 = self.tmp / "อีกที่"
        r = tools.pull_box(name, "b1", str(at2))
        self.assertEqual(r["files"], ["AGENTS.md", "examples/notes.md", "examples/ตัวอย่าง1.md"])
        self.assertEqual((at2 / "examples" / "notes.md").read_bytes(), (at2 / "AGENTS.md").read_bytes())


if __name__ == "__main__":
    unittest.main()
