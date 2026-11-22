"""🧰 The AI tool's zip and its installer (phase 7 item 189 step 5 · anvil/toolkit.py, aitool/anvil_mcp.py --setup).

Plan data/เครื่องมือAIทีม/แผนขั้น5.md (letter 25), Codex 22 Nov 2026. Step 5 stops when (Codex): the zip comes from the
team web, both installers put the tool into the apps of a test home and anvil_status answers the right name and
rights, installing again or taking it off leaves every other setting as it was, and the new-version bar is right
for each machine (5ข, the team web). The apps' settings here are files of the test (ANVIL_CLAUDE_CONFIG,
CODEX_HOME, ANVIL_CODEX_CLI): nothing touches the Claude or Codex of the machine running the tests.
Run: cd server; .venv\\Scripts\\python.exe -m unittest tests.test_toolkit
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import uuid
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER_DIR = HERE.parent
sys.path.insert(0, str(SERVER_DIR))
sys.path.insert(0, str(HERE))

from fan import drop_all  # noqa: E402
from test_runtime import MONGO_URI, free_port, mongo_ok  # noqa: E402
import test_tool  # noqa: E402  (the module, not its classes: a TestCase imported here would run here too)
from test_tool import FAR, Srv  # noqa: E402

KIT = "ANVIL-AI-tool"
FILES = {"ติดตั้ง-Windows.cmd", "ถอนการติดตั้ง-Windows.cmd", "ติดตั้ง-Mac.command", "ถอนการติดตั้ง-Mac.command",
         "anvil_mcp.py", "คู่มือ-AI.md", "อ่านก่อน-สำหรับคน.md", "finder.zip", "เริ่ม.json"}
CLAUDE_BEFORE = '{\n  "theme": "dark",\n  "mcpServers": {\n    "other": {"command": "node", "args": ["x.js"]}\n  }\n}\n'
CODEX_BEFORE = ('model = "gpt-5"\r\n# my own notes\r\n\r\n[mcp_servers.other]\r\ncommand = "npx"\r\nargs = ["-y", "other"]\r\n\r\n'
                '[profiles.fast]\r\nmodel = "gpt-5-mini"\r\n')
FAKE_CODEX = '''import json, sys
from pathlib import Path
store = Path(sys.argv[1])
have = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
a = sys.argv[2:]
if a[:2] == ["mcp", "get"]:
    if a[2] not in have:
        sys.exit(f"No MCP server named {a[2]!r} found.")
    print(json.dumps({"name": a[2], "enabled": True, "transport": {"type": "stdio", **have[a[2]]}}))
elif a[:2] == ["mcp", "add"]:
    name, rest = a[2], a[3:]
    env = {}
    while rest[0] == "--env":
        k, v = rest[1].split("=", 1)
        env[k] = v
        rest = rest[2:]
    assert rest[0] == "--"
    have[name] = {"command": rest[1], "args": rest[2:], "env": env}
    store.write_text(json.dumps(have), encoding="utf-8")
elif a[:2] == ["mcp", "remove"]:
    have.pop(a[2], None)
    store.write_text(json.dumps(have), encoding="utf-8")
else:
    sys.exit("unknown")
'''


@unittest.skipUnless(mongo_ok(), "ANVIL MongoDB is not running")
class KitTests(unittest.TestCase):
    def setUp(self):
        from pymongo import MongoClient
        self.tmp = Path(tempfile.mkdtemp(prefix="anvil-kit-"))
        self.dbname = f"anvil_test_{uuid.uuid4().hex[:8]}"
        self.db = MongoClient(MONGO_URI, tz_aware=True)[self.dbname]
        self.addCleanup(lambda: (drop_all(self.db.client, self.dbname), self.db.client.close(), shutil.rmtree(self.tmp, True)))
        self.s = Srv(self.tmp, self.dbname).start()
        self.addCleanup(self.s.stop)
        self.t = test_tool.ToolTests("test_1_the_key_goes_with_the_member")
        self.t.s, self.t.db = self.s, self.db
        self.web, self.m = self.t.member("ฝน")
        self.home = self.tmp / "ai-home"
        self.claude = self.tmp / "Claude" / "claude_desktop_config.json"
        self.codex = self.tmp / "codex-home"
        self.claude.parent.mkdir(parents=True)
        self.codex.mkdir()
        self.n = 0

    # ---- helpers
    def kit(self, body=None, web=None) -> tuple[int, bytes, dict]:
        b = {"server": self.s.url, "sheet": False} if body is None else body
        r = urllib.request.Request(self.s.url + "/api/team/tool/kit", data=json.dumps(b).encode(), method="POST",
                                   headers={"Content-Type": "application/json", **(web or self.web)})
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                return resp.status, resp.read(), {k.lower(): v for k, v in resp.headers.items()}
        except urllib.error.HTTPError as e:
            return e.code, e.read(), {k.lower(): v for k, v in e.headers.items()}

    def unzip(self, sheet: bool = False, web=None) -> Path:
        s, data, _h = self.kit({"server": self.s.url, "sheet": sheet}, web)
        self.assertEqual(s, 200, data[:300])
        self.n += 1
        to = self.tmp / f"Downloads-{self.n}"
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            z.extractall(to)
        return to / KIT

    def env(self, **more: str) -> dict:
        return {**os.environ, "ANVIL_AI_HOME": str(self.home), "ANVIL_CLAUDE_CONFIG": str(self.claude),
                "CODEX_HOME": str(self.codex), "ANVIL_CODEX_CLI": "none", "ANVIL_INSTALL_YES": "1",
                "PYTHONIOENCODING": "utf-8", **more}

    def run_mcp(self, *args: str, **env: str) -> tuple[int, str]:
        r = subprocess.run([sys.executable, str(args[0]), *args[1:]], env=self.env(**env), capture_output=True, timeout=300,
                           stdin=subprocess.DEVNULL)
        return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")

    def setup(self, folder: Path, **env: str) -> tuple[int, str]:
        return self.run_mcp(folder / "anvil_mcp.py", "--setup", str(folder), **env)

    def uninstall(self, folder: Path, **env: str) -> tuple[int, str]:
        return self.run_mcp(folder / "anvil_mcp.py", "--uninstall", **env)

    def keys(self, mid: str = "") -> list:
        return self.db.members.find_one({"_id": mid or self.m["member_id"]}).get("tool_keys") or []

    def tickets(self, mid: str = "") -> list:
        return self.db.members.find_one({"_id": mid or self.m["member_id"]}).get("tool_tickets") or []

    def stops_its_check(self) -> dict:
        """PYTHONPATH for a run whose check of the new set does not pass (the tool started there exits at once, as
        when the owner's machine stopped answering just then): a sitecustomize of the test, nothing in the tool."""
        d = self.tmp / "check-stops"
        d.mkdir(exist_ok=True)
        (d / "sitecustomize.py").write_text('import os, sys\nif os.environ.get("ANVIL_AI_HOME", "").endswith(".ใหม่"):\n'
                                            '    sys.exit(3)\n', encoding="utf-8")
        return {"PYTHONPATH": str(d)}

    def status(self, **env: str) -> dict:
        """anvil_status through the installed tool, as an app starts it."""
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                               "clientInfo": {"name": "t", "version": "1"}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "anvil_status", "arguments": {}}}]
        r = subprocess.run([sys.executable, str(self.home / "anvil_mcp.py")], env=self.env(**env), timeout=300, capture_output=True,
                           input="".join(json.dumps(m) + "\n" for m in msgs).encode())
        out = [json.loads(x) for x in r.stdout.decode("utf-8").splitlines() if x.strip()]
        res = next(m for m in out if m.get("id") == 2)["result"]
        return {"bad": res["isError"], **json.loads(res["content"][0]["text"])}

    # ---- the zip
    def test_k1_the_zip_of_one_member(self):
        s, data, h = self.kit()
        self.assertEqual(s, 200, data[:300])
        self.assertEqual(h.get("cache-control"), "no-store", "it carries a ticket: no browser or proxy keeps it")
        self.assertIn(f"{KIT}.zip", h.get("content-disposition", ""))
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual({n.split("/", 1)[1] for n in z.namelist()}, FILES)
            self.assertTrue(all(n.startswith(KIT + "/") for n in z.namelist()), "one folder")
            start = json.loads(z.read(f"{KIT}/เริ่ม.json"))
            win = z.read(f"{KIT}/ติดตั้ง-Windows.cmd")
            mac = z.read(f"{KIT}/ติดตั้ง-Mac.command")
            mac_mode = z.getinfo(f"{KIT}/ติดตั้ง-Mac.command").external_attr >> 16
            off = z.read(f"{KIT}/ถอนการติดตั้ง-Windows.cmd")
        self.assertEqual({k: start[k] for k in ("server", "sheet", "member", "member_id")},
                         {"server": self.s.url, "sheet": False, "member": "ฝน", "member_id": self.m["member_id"]})
        self.assertEqual(start["server_id"], self.s.req("GET", "/api/health")[1]["server_id"])
        self.assertTrue(win.startswith(b"@echo off\r\n"), "no BOM before the cmd lines")
        self.assertNotIn(b"\n", win.replace(b"\r\n", b""), "CRLF only")
        self.assertNotIn(b"\r", mac, "LF only")
        self.assertEqual(mac_mode & 0o777, 0o755, "a Mac keeps it runnable")
        for script in (win, mac, off):
            for ph in (b"__MODE__", b"__FIND_PYTHON__"):
                self.assertNotIn(ph, script)
        self.assertIn(b"$Mode  = 'setup'", win)
        self.assertIn(b"$Mode  = 'uninstall'", off)
        self.assertIn("function Find-Python".encode(), win, "the worker installer's way of finding Python")
        self.assertNotIn(start["ticket"].encode(), win + mac + off, "the scripts are the same for everyone")
        # the ticket is this member's, once
        join = lambda: self.s.req("POST", "/api/team/tool/join", {"ticket": start["ticket"]}, {**FAR, "X-Anvil-Tool": "0.3.0"})  # noqa: E731
        s, j = join()
        self.assertEqual((s, j["member"]), (200, "ฝน"), j)
        self.assertEqual(join()[0], 403)
        # refused: an address a worker may not use, a missing or a mistyped field; a view-only member gets one
        for bad in ({"server": "http://example.com", "sheet": False}, {"server": self.s.url}, {"server": self.s.url, "sheet": "false"},
                    {"server": self.s.url, "sheet": False, "os": "mac"}):
            self.assertEqual(self.kit(bad)[0], 422, bad)
        view, _ = self.t.member("ดูเฉยๆ", role="view")
        self.assertEqual(self.kit(web=view)[0], 200, "the tool reads; the Server refuses their changes")
        self.assertIn(self.kit(web={**FAR})[0], (401, 403), "no member key: nothing")

    # ---- install, again, off
    def test_k2_install_again_and_off_keep_every_other_setting(self):
        self.claude.write_text(CLAUDE_BEFORE, encoding="utf-8")
        (self.codex / "config.toml").write_bytes(CODEX_BEFORE.encode("utf-8"))
        folder = self.unzip()
        rc, out = self.setup(folder)
        self.assertEqual(rc, 0, out)
        self.assertIn("กุญแจของ ฝน (แก้และรันได้) ใช้ได้", out)
        self.assertIn("แต่ละแอป: Claude พร้อมใช้ · Codex พร้อมใช้", out)
        doc = json.loads(self.claude.read_text(encoding="utf-8"))
        self.assertEqual(doc["theme"], "dark")
        self.assertEqual(doc["mcpServers"]["other"], {"command": "node", "args": ["x.js"]})
        mine = {"command": sys.executable, "args": [str(self.home / "anvil_mcp.py")], "env": {"ANVIL_AI_HOME": str(self.home)}}
        self.assertEqual(doc["mcpServers"]["anvil"], mine)
        self.assertEqual(self.claude.with_name("claude_desktop_config.json.ก่อนANVIL").read_text(encoding="utf-8"), CLAUDE_BEFORE)
        import tomllib
        toml = tomllib.loads((self.codex / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(toml["mcp_servers"]["other"], {"command": "npx", "args": ["-y", "other"]})
        self.assertEqual(toml["mcp_servers"]["anvil"], mine)
        self.assertEqual(toml["profiles"]["fast"]["model"], "gpt-5-mini")
        self.assertEqual((self.codex / "config.toml.ก่อนANVIL").read_bytes(), CODEX_BEFORE.encode("utf-8"))
        for f in ("anvil_mcp.py", "คู่มือ-AI.md", "finder.zip", "settings.json"):
            self.assertTrue((self.home / f).is_file(), f)
        if os.name == "nt":
            self.assertNotIn("ak_", (self.home / "settings.json").read_text(encoding="utf-8"), "the key sealed")
        self.assertNotIn("ticket", json.loads((folder / "เริ่ม.json").read_text(encoding="utf-8")), "the unzipped copy has no ticket left")
        self.assertEqual(len(self.keys()), 1)
        st = self.status()
        self.assertEqual((st["bad"], st["name"], st["role"]), (False, "ฝน", "edit"), st)
        self.assertEqual(st["versions"]["yours"], "0.3.0")
        self.assertTrue(st["guide"].endswith("คู่มือ-AI.md"))
        # the same machine again, from a new zip: its key goes on; one entry each; the new ticket not used
        folder2 = self.unzip()
        rc, out = self.setup(folder2)
        self.assertEqual(rc, 0, out)
        self.assertIn("ใช้กุญแจเดิม", out)
        self.assertEqual(len(self.keys()), 1)
        self.assertEqual(self.tickets(), [], "the second zip's ticket, not used, taken back (Codex 22 Nov 2026)")
        self.assertNotIn("ticket", json.loads((folder2 / "เริ่ม.json").read_text(encoding="utf-8")))
        self.assertEqual(list(json.loads(self.claude.read_text(encoding="utf-8"))["mcpServers"]), ["other", "anvil"])
        self.assertEqual((self.codex / "config.toml").read_text(encoding="utf-8").count("[mcp_servers.anvil]"), 1)
        # off: everything else as it was, the Codex file to the byte; only this machine's key goes
        other_key = self.t.tool_key(self.web)  # the member's other machine
        rc, out = self.uninstall(folder2)
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(self.claude.read_text(encoding="utf-8")), json.loads(CLAUDE_BEFORE))
        self.assertEqual((self.codex / "config.toml").read_bytes(), CODEX_BEFORE.encode("utf-8"))
        self.assertFalse(self.home.exists())
        self.assertEqual(len(self.keys()), 1, "the other machine's key stays")
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, other_key)[0], 200)
        self.assertIn("ถอนกุญแจของเครื่องนี้", out)

    def test_k3_a_new_key_is_checked_before_the_old_one_goes(self):
        folder = self.unzip()
        self.assertEqual(self.setup(folder)[0], 0)
        old = self.keys()[0]["id"]
        # settings from another owner's Server (another server_id): this zip's ticket gives a new key, and the old
        # one is taken back only after the tool answered with the new one
        p = self.home / "settings.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        p.write_text(json.dumps({**doc, "server_id": "another"}), encoding="utf-8")
        rc, out = self.setup(self.unzip())
        self.assertEqual(rc, 0, out)
        self.assertEqual([k["id"] != old for k in self.keys()], [True], "the new one only")
        # a key the Server no longer has (taken off by hand): a new one from the next zip
        self.db.members.update_one({"_id": self.m["member_id"]}, {"$set": {"tool_keys": []}})
        rc, out = self.setup(self.unzip())
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(self.keys()), 1)
        self.assertFalse(self.status()["bad"])

    def test_k4_what_is_not_ours_is_not_touched(self):
        theirs = '{"mcpServers": {"anvil": {"command": "someone-else"}}}'
        self.claude.write_text(theirs, encoding="utf-8")
        codex = '[mcp_servers.anvil]\ncommand = "also-someone-else"\n'
        (self.codex / "config.toml").write_text(codex, encoding="utf-8")
        folder = self.unzip()
        rc, out = self.setup(folder)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), theirs)
        self.assertEqual((self.codex / "config.toml").read_text(encoding="utf-8"), codex)
        self.assertFalse(self.claude.with_name("claude_desktop_config.json.ก่อนANVIL").exists())
        self.assertIn("ไม่ได้มาจากตัวติดตั้งนี้", out)
        self.assertIn("ANVIL_AI_HOME", out, "what to put in by hand is said")
        self.assertIn("แต่ละแอป: Claude รอตั้งค่าเอง · Codex รอตั้งค่าเอง", out)
        self.assertIn("ยังไม่มีแอปไหนพร้อมใช้ · ขั้นที่ต้องทำเอง", out, "no app can start it yet: not said as installed")
        self.assertNotIn("ปิดแอป Claude", out)
        rc, out = self.uninstall(folder)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), theirs)
        self.assertEqual((self.codex / "config.toml").read_text(encoding="utf-8"), codex)
        # a Claude file that cannot be read: not written over
        self.claude.write_text("{ ไม่ใช่ JSON", encoding="utf-8")
        rc, out = self.setup(self.unzip())
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), "{ ไม่ใช่ JSON")
        self.assertIn("อ่านไฟล์ตั้งค่าของแอป Claude ไม่ออก", out)
        # two Claude folders (the Microsoft Store app's too · Codex 22 Nov 2026): the file the app opens is the one,
        # so the member is told where to look, and neither is written
        store = self.tmp / "Store" / "claude_desktop_config.json"
        store.parent.mkdir()
        self.claude.unlink()
        rc, out = self.setup(self.unzip(), ANVIL_CLAUDE_CONFIG=os.pathsep.join([str(self.claude), str(store)]))
        self.assertEqual(rc, 0, out)
        self.assertIn("Settings → Developer → Edit Config", out)
        self.assertEqual((self.claude.exists(), store.exists()), (False, False))

    def test_k5_python_310_and_the_codex_command(self):
        # Codex 22 Nov 2026: no tomllib before Python 3.11 — a settings file already there is not written by hand
        (self.codex / "config.toml").write_bytes(CODEX_BEFORE.encode("utf-8"))
        rc, out = self.setup(self.unzip(), ANVIL_AI_NO_TOMLLIB="1")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.codex / "config.toml").read_bytes(), CODEX_BEFORE.encode("utf-8"))
        self.assertIn("เก่ากว่า 3.11", out)
        self.assertIn("แต่ละแอป: Claude พร้อมใช้ · Codex รอตั้งค่าเอง", out)
        self.assertIn("ปิดแอป Claude แล้วเปิดใหม่", out)
        self.assertIn("ขั้นที่ต้องทำเอง: ใส่รายการ anvil ให้แอป Codex", out)
        self.assertIn("anvil", json.loads(self.claude.read_text(encoding="utf-8"))["mcpServers"])
        # no file yet: written whole by the installer (nothing of anyone's to check)
        (self.codex / "config.toml").unlink()
        folder = self.unzip()
        rc, out = self.setup(folder, ANVIL_AI_NO_TOMLLIB="1")
        self.assertEqual(rc, 0, out)
        self.assertIn("[mcp_servers.anvil]", (self.codex / "config.toml").read_text(encoding="utf-8"))
        self.uninstall(folder, ANVIL_AI_NO_TOMLLIB="1")
        self.assertFalse((self.codex / "config.toml").exists(), "it had only ours: gone again")
        if os.name != "nt":
            return
        # the codex command first (Codex: `codex mcp add` / `remove`), on 3.10 too
        fake, store = self.tmp / "fake_codex.py", self.tmp / "codex-store.json"
        fake.write_text(FAKE_CODEX, encoding="utf-8")
        cli = self.tmp / "codex.cmd"
        cli.write_text(f'@"{sys.executable}" "{fake}" "{store}" %*\r\n', encoding="utf-8")
        (self.codex / "config.toml").write_bytes(CODEX_BEFORE.encode("utf-8"))
        folder = self.unzip()
        rc, out = self.setup(folder, ANVIL_CODEX_CLI=str(cli), ANVIL_AI_NO_TOMLLIB="1")
        self.assertEqual(rc, 0, out)
        self.assertIn("ผ่านคำสั่ง codex", out)
        got = json.loads(store.read_text(encoding="utf-8"))["anvil"]
        self.assertEqual(got, {"command": sys.executable, "args": [str(self.home / "anvil_mcp.py")], "env": {"ANVIL_AI_HOME": str(self.home)}})
        self.assertEqual((self.codex / "config.toml").read_bytes(), CODEX_BEFORE.encode("utf-8"), "the file is the command's")
        rc, out = self.uninstall(folder, ANVIL_CODEX_CLI=str(cli))
        self.assertEqual(json.loads(store.read_text(encoding="utf-8")), {})
        # someone else's "anvil" in the command: not touched
        store.write_text(json.dumps({"anvil": {"command": "theirs", "args": [], "env": {}}}), encoding="utf-8")
        rc, out = self.setup(self.unzip(), ANVIL_CODEX_CLI=str(cli))
        self.assertEqual(json.loads(store.read_text(encoding="utf-8"))["anvil"]["command"], "theirs")

    def test_k6_no_app_no_ticket_used_and_suspended_said_at_once(self):
        shutil.rmtree(self.claude.parent)
        shutil.rmtree(self.codex)
        rc, out = self.setup(self.unzip())
        self.assertEqual(rc, 1, out)
        self.assertIn("ยังไม่ได้ใช้ตั๋ว", out)
        self.assertEqual(len(self.tickets()), 1)
        self.assertFalse(self.home.exists())
        self.claude.parent.mkdir()
        self.assertEqual(self.setup(self.unzip())[0], 0)
        folder = self.unzip()  # downloaded before: a suspended member gets no zip
        self.assertEqual(self.s.req("POST", f"/api/members/{self.m['member_id']}/suspend")[0], 200)
        self.assertIn(self.kit()[0], (401, 403))
        before = self.claude.read_text(encoding="utf-8")
        rc, out = self.setup(folder)
        self.assertEqual(rc, 1, out)
        self.assertIn("ระงับ", out)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), before)

    def test_k7_the_owners_new_address(self):
        self.assertEqual(self.setup(self.unzip(sheet=True))[0], 0)
        p = self.home / "settings.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual((doc["sheet"], doc["server_id"]), (True, self.s.req("GET", "/api/health")[1]["server_id"]))
        gone = f"http://127.0.0.1:{free_port()}"  # the tunnel the owner's machine had before it was opened again
        p.write_text(json.dumps({**doc, "server": gone}), encoding="utf-8")
        # the finder the zip carries (installer.finder): ANVIL_INSTALL_PRIMARY is asked before the Sheet, checked the
        # same way (signature aside: /api/health and the server_id)
        st = self.status(ANVIL_INSTALL_PRIMARY=self.s.url)
        self.assertEqual((st["bad"], st["name"]), (False, "ฝน"), st)
        self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["server"], self.s.url, "kept for next time")
        # without the Sheet (sheet false): the tool says it, no address is looked for
        # (an answer from another Server is refused by the finder's own check, server_health: not run here, as the
        # finder would go on to the real Sheet on the internet)
        p.write_text(json.dumps({**doc, "server": gone, "sheet": False}), encoding="utf-8")
        st = self.status(ANVIL_INSTALL_PRIMARY=self.s.url)
        self.assertEqual((st["bad"], st["code"]), (True, "UNREACHABLE"), st)

    def test_k8_the_installers_as_a_member_runs_them(self):
        folder = self.unzip()
        if os.name == "nt":
            r = subprocess.run(["cmd", "/c", str(folder / "ติดตั้ง-Windows.cmd")], env=self.env(ANVIL_PYTHON=sys.executable),
                               capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
            out = (r.stdout + r.stderr).decode("utf-8", "replace")
            self.assertEqual(r.returncode, 0, out)
            self.assertIn("กุญแจของ ฝน", out)
            self.assertFalse(self.status()["bad"])
            r = subprocess.run(["cmd", "/c", str(folder / "ถอนการติดตั้ง-Windows.cmd")], env=self.env(ANVIL_PYTHON=sys.executable),
                               capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr).decode("utf-8", "replace"))
            self.assertFalse(self.home.exists())
            self.assertEqual(self.keys(), [])
        bash = shutil.which("bash") if os.name != "nt" else r"C:\Program Files\Git\bin\bash.exe"
        if not bash or not os.path.exists(bash):
            self.skipTest("no bash here")
        fwd = lambda p: str(p).replace("\\", "/")  # noqa: E731
        folder = self.unzip()
        r = subprocess.run([bash, fwd(folder / "ติดตั้ง-Mac.command")], env=self.env(ANVIL_PYTHON=fwd(sys.executable)),
                           capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
        out = (r.stdout + r.stderr).decode("utf-8", "replace")
        self.assertEqual(r.returncode, 0, out)
        self.assertIn("กุญแจของ ฝน", out)
        r = subprocess.run([bash, fwd(folder / "ถอนการติดตั้ง-Mac.command")], env=self.env(ANVIL_PYTHON=fwd(sys.executable)),
                           capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr).decode("utf-8", "replace"))
        self.assertFalse(self.home.exists())

    def test_k9_a_kit_of_another_member_on_this_machine(self):
        # Codex 22 Nov 2026: A's key on the machine, B's kit opened — it went on as A, with A's rights
        self.assertEqual(self.setup(self.unzip())[0], 0)
        b_web, b = self.t.member("ต้น", role="view")
        a_key = self.t.tool_key(self.web)  # A's other machine
        folder = self.unzip(web=b_web)
        b_ticket = json.loads((folder / "เริ่ม.json").read_text(encoding="utf-8"))["ticket"]
        s, got = self.s.req("POST", "/api/team/tool/ticket/drop", {"ticket": b_ticket}, a_key)
        self.assertEqual((s, got["dropped"]), (200, False), "A's key never takes back B's ticket")
        self.assertEqual(len(self.tickets(b["member_id"])), 1)
        rc, out = self.setup(folder)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("ใช้กุญแจเดิม", out)
        self.assertIn("กุญแจของ ต้น (ดูอย่างเดียว) ใช้ได้", out)
        st = self.status()
        self.assertEqual((st["bad"], st["name"], st["role"], st["member_id"]), (False, "ต้น", "view", b["member_id"]), st)
        self.assertEqual(len(self.keys(b["member_id"])), 1)
        self.assertEqual(len(self.keys()), 1, "A's key of this machine taken back; A's other machine keeps its own")
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, a_key)[0], 200)
        # and back to A, from A's kit over B's set
        rc, out = self.setup(self.unzip())
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.status()["name"], self.keys(b["member_id"])), ("ฝน", []))

    def test_k10_a_run_that_stops_goes_on_next_time(self):
        # Codex 22 Nov 2026: asked before an app changes · the first time, the key the ticket gave is kept (the
        # ticket is used) · an update leaves the set there working until the new one passed
        self.claude.write_text(CLAUDE_BEFORE, encoding="utf-8")
        folder = self.unzip()
        rc, out = self.setup(folder, **self.stops_its_check())
        self.assertEqual(rc, 1, out)
        self.assertIn("ยังไม่ได้แตะแอปไหน", out)
        self.assertIn("ไม่ต้องโหลดชุดใหม่", out)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), CLAUDE_BEFORE, "no app changed")
        self.assertFalse((self.codex / "config.toml").exists())
        self.assertFalse(self.home.exists())
        self.assertEqual((len(self.keys()), self.tickets()), (1, []), "the ticket is used: its key is kept")
        kid = self.keys()[0]["id"]
        rc, out = self.setup(folder)  # the same folder again
        self.assertEqual(rc, 0, out)
        self.assertIn("ใช้กุญแจเดิม", out)
        self.assertEqual([k["id"] for k in self.keys()], [kid])
        self.assertFalse(self.status()["bad"])
        self.assertFalse(self.home.with_name(self.home.name + ".ใหม่").exists())
        # an update that stops: the set there still works, the apps as they were
        claude_now = self.claude.read_text(encoding="utf-8")
        folder2 = self.unzip()
        rc, out = self.setup(folder2, **self.stops_its_check())
        self.assertEqual(rc, 1, out)
        self.assertIn("ชุดเดิมของเครื่องนี้ยังใช้ได้เหมือนเดิม", out)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), claude_now)
        self.assertFalse(self.status()["bad"])
        self.assertEqual(len(self.tickets()), 1, "the key went on: the new ticket is still there")
        rc, out = self.setup(folder2)
        self.assertEqual(rc, 0, out)
        self.assertEqual((len(self.keys()), self.tickets()), (1, []))
        # a stopped run left, then taken off: the new set goes too, and every key of this machine
        self.setup(self.unzip(), **self.stops_its_check())
        self.assertTrue(self.home.with_name(self.home.name + ".ใหม่").exists())
        rc, out = self.uninstall(folder2)
        self.assertEqual(rc, 0, out)
        self.assertFalse(self.home.exists())
        self.assertFalse(self.home.with_name(self.home.name + ".ใหม่").exists())
        self.assertEqual(self.keys(), [])

    def test_k11_the_leftover_folder_and_taking_off_offline(self):
        # Codex 22 Nov 2026: only the installer's own files go (never a folder by its name alone), a run that stops
        # twice still goes on with the key, and taking off while the owner's machine is away says the key is still on
        ns = self.home.with_name(self.home.name + ".ใหม่")
        ns.mkdir()
        (ns / "ของคนอื่น.txt").write_text("x", encoding="utf-8")
        folder = self.unzip()
        for _ in range(2):  # stops twice in a row
            rc, out = self.setup(folder, **self.stops_its_check())
            self.assertEqual(rc, 1, out)
        kid = [k["id"] for k in self.keys()]
        self.assertEqual(len(kid), 1, "the second stop went on with the key of the first")
        rc, out = self.setup(folder)
        self.assertEqual(rc, 0, out)
        self.assertEqual([k["id"] for k in self.keys()], kid)
        self.assertEqual([x.name for x in ns.iterdir()], ["ของคนอื่น.txt"], "only the installer's files went")
        rc, out = self.uninstall(folder)
        self.assertEqual(rc, 0, out)
        self.assertTrue((ns / "ของคนอื่น.txt").is_file())
        self.assertEqual(self.keys(), [])
        # only a stopped set here, and the owner's machine does not answer: said, the key is still on the Server
        folder2 = self.unzip()
        self.assertEqual(self.setup(folder2, **self.stops_its_check())[0], 1)
        self.assertFalse(self.home.exists())
        p = ns / "settings.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        p.write_text(json.dumps({**doc, "server": f"http://127.0.0.1:{free_port()}"}), encoding="utf-8")
        rc, out = self.uninstall(folder2)
        self.assertEqual(rc, 0, out)
        self.assertIn("ยังถอนกุญแจที่ Server ไม่สำเร็จ", out)
        self.assertEqual(len(self.keys()), 1, "as said: that key still works on the Server")
        self.assertEqual([x.name for x in ns.iterdir()], ["ของคนอื่น.txt"])

    def test_k12_the_web_sees_each_machines_version(self):
        # 5ข (Codex 22 Nov 2026): one key per machine, its version and when last used · the bar = a machine used in the
        # last 30 days on a version below the latest · the member sees their own keys, the owner everyone's
        me = lambda: self.s.req("GET", "/api/members/me", None, self.web)[1]  # noqa: E731
        self.assertEqual(me()["tool"], {"latest": "0.3.0", "old": False, "keys": []})
        self.assertEqual(self.setup(self.unzip())[0], 0)
        other = self.t.tool_key(self.web)  # a second machine
        self.s.req("GET", "/api/team/tool/me", None, other)
        t = me()["tool"]
        self.assertEqual((t["old"], [k["version"] for k in t["keys"]]), (False, ["0.3.0", "0.3.0"]))
        self.assertTrue(all(set(k) == {"id", "version", "old", "last_seen", "created_at"} for k in t["keys"]), "never a hash")
        from datetime import datetime, timedelta, timezone
        first = self.keys()[0]["id"]
        old_one = lambda days: self.db.members.update_one(  # noqa: E731
            {"_id": self.m["member_id"], "tool_keys.id": first},
            {"$set": {"tool_keys.$.version": "0.2.0", "tool_keys.$.last_seen": datetime.now(timezone.utc) - timedelta(days=days)}})
        old_one(3)
        t = me()["tool"]
        self.assertEqual((t["old"], [k["old"] for k in t["keys"]]), (True, [True, False]), "the newer machine does not hide it")
        old_one(31)
        self.assertEqual(me()["tool"]["old"], False, "not used for 30 days: no bar")
        mine = next(m for m in self.s.req("GET", "/api/members")[1]["members"] if m["member_id"] == self.m["member_id"])
        self.assertEqual([k["version"] for k in mine["tool"]["keys"]], ["0.2.0", "0.3.0"], "the owner sees every machine")
        # a machine that calls now says its version on that call, and the bar follows it
        self.assertEqual(self.s.req("GET", "/api/team/tool/me", None, {**other, "X-Anvil-Tool": "0.2.0"})[0], 200)
        self.assertEqual(me()["tool"]["old"], True)
        guest, _ = self.t.member("ลิงก์", role="view")
        self.db.members.update_one({"key_hash": {"$exists": True}, "name": "ลิงก์"}, {"$set": {"guest": True}})
        self.assertNotIn("tool", self.s.req("GET", "/api/members/me", None, guest)[1], "a view link has no AI tool")


if __name__ == "__main__":
    unittest.main()
