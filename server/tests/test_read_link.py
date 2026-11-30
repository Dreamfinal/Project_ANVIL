"""🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237): a link anyone may open shows what sits in one store now. Run with
the replica set on port 27027, like test_runtime."""

import json
import socket
import threading
import unittest
import uuid
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
from unittest.mock import patch

import uvicorn

from anvil import api, blobs, members, queue as q, store, teamshare


def gate(nid, gtype, ins, outs, **cfg):
    return {"id": nid, "kind": "gate", "parent": None, "label": nid, "x": 0, "y": 0, "gate": {"type": gtype, **cfg},
            "inputs": [{"id": p, "name": p} for p in ins], "outputs": [{"id": p, "name": p} for p in outs]}


FLOW = {"schema": "anvil-flow/1", "name": "t", "edges": [
    {"id": "e1", "from": {"node": "A", "port": "out"}, "to": {"node": "st", "port": "in"}},
    {"id": "e2", "from": {"node": "A", "port": "out"}, "to": {"node": "sx", "port": "in"}}],
    "nodes": [{"id": "A", "kind": "box", "parent": None, "label": "A", "x": 0, "y": 0, "inputs": [{"id": "in", "name": "in", "required": True}],
               "outputs": [{"id": "out", "name": "out"}], "executor": {"type": "passthrough"}, "requires": []},
              {**gate("st", "store", ["in"], ["out"]), "label": "5.3 รีพอท"}, gate("sx", "store", ["in"], ["out"]),
              gate("v", "valve", ["in"], ["out"])]}


class ReadLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from anvil.db import connect
        cls.name = "test_read_link_" + uuid.uuid4().hex[:12]
        cls.central = connect(db_name=cls.name)
        cls.flow = "ทดสอบลิงก์อ่าน"
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        cls.port = sock.getsockname()[1]
        cls.api_server = uvicorn.Server(uvicorn.Config(api.app, lifespan="off", log_level="error"))
        cls.api_thread = threading.Thread(target=cls.api_server.run, kwargs={"sockets": [sock]}, daemon=True)
        cls.api_thread.start()
        with patch.object(api, "get_db", return_value=cls.central):
            cls.call("POST", f"/api/flows/{cls.flow}/publish", FLOW)
        cls.f = store.for_flow(cls.central, cls.flow, create=False)
        cls.a = blobs.put(cls.central, "# ข่าว ก".encode("utf-8"))
        cls.b = blobs.put(cls.central, "# ข่าว ข".encode("utf-8"))
        cls.other = blobs.put(cls.central, "ไฟล์ของกล่องอื่น".encode("utf-8"))
        cls.page = blobs.put(cls.central, "<!doctype html><p>หน้าอ่านของโรงงาน</p>".encode("utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.api_server.should_exit = True
        cls.api_thread.join(timeout=5)
        cls.central.client.drop_database(cls.f.real.name)
        cls.central.client.drop_database(cls.name)
        cls.central.client.close()

    def setUp(self):
        replacement = patch.object(api, "get_db", return_value=self.central)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.f.packets.delete_many({})
        self.central["read_links"].delete_many({})

    @classmethod
    def call(cls, method, path, body=None, headers=None):
        """(status, bytes, headers) · a request from this machine is the owner's (require_admin)."""
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = Request(f"http://127.0.0.1:{cls.port}{quote(path)}", data=data, method=method,
                      headers={**({"Content-Type": "application/json"} if data else {}), **(headers or {})})
        try:
            with urlopen(req, timeout=30) as r:
                return r.status, r.read(), r.headers
        except HTTPError as e:
            return e.code, e.read(4096), e.headers

    def owner(self, what, body):
        status, raw, _ = self.call("POST", f"/api/flows/{self.flow}/read-link/{what}", body)
        return status, json.loads(raw)

    def keep(self, gate, blob, name):
        pid = q.new_id("pk")
        self.f.packets.insert_one({"_id": pid, "run_id": "run_x", "trace": q.new_id("tr"), "sink": True, "kept": True,
                                   "sink_port": f"{gate}:out", "created_at": q.now(),
                                   "items": [{"name": name, "sha256": blob["sha256"], "size": blob["size"]}]})
        return pid

    def test_what_comes_into_the_store_shows_in_the_same_link(self):
        status, link = self.owner("make", {"gate": "st"})
        self.assertEqual(status, 200, link)
        secret = link["secret"]
        got = lambda: json.loads(self.call("GET", f"/read/{secret}/pieces")[1])  # noqa: E731
        self.assertEqual((got()["store"], got()["pieces"]), ("5.3 รีพอท", []))
        self.keep("st", self.a, "ก.md")
        self.keep("sx", self.other, "อื่น.md")  # another store: never in this link
        self.assertEqual([it["name"] for p in got()["pieces"] for it in p["items"]], ["ก.md"])
        pid = self.keep("st", self.b, "ข.md")
        self.assertEqual([it["name"] for p in got()["pieces"] for it in p["items"]], ["ข.md", "ก.md"], "newest first")
        self.f.packets.update_one({"_id": pid}, {"$set": {"deleted": True}})
        self.assertEqual([it["name"] for p in got()["pieces"] for it in p["items"]], ["ก.md"], "deleted = gone")

    def test_files_only_of_what_sits_in_the_store(self):
        secret = self.owner("make", {"gate": "st"})[1]["secret"]
        self.keep("st", self.a, "ก.md")
        self.keep("sx", self.other, "อื่น.md")
        status, raw, h = self.call("GET", f"/read/{secret}/files/{self.a['sha256']}")
        self.assertEqual((status, raw.decode("utf-8"), h["Content-Type"]), (200, "# ข่าว ก", "application/octet-stream"))
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.call("GET", f"/read/{secret}/files/{self.other['sha256']}")[0], 404)
        self.assertEqual(self.call("GET", f"/read/{secret}/files/{self.page['sha256']}")[0], 404, "in the file store, not in the box")
        self.assertEqual(self.call("GET", f"/read/{secret}/files/NOT-A-SHA")[0], 422)

    def test_the_page_plain_or_the_factorys_own(self):
        secret = self.owner("make", {"gate": "st"})[1]["secret"]
        status, raw, h = self.call("GET", f"/read/{secret}")
        self.assertEqual(status, 200)
        self.assertIn("ANVIL · ลิงก์อ่าน", raw.decode("utf-8"))
        self.assertIn("connect-src 'self'", h["Content-Security-Policy"])
        status, link = self.owner("page", {"gate": "st", "sha256": self.page["sha256"], "name": "อ่านข่าว.html"})
        self.assertEqual((status, link["page"]["name"]), (200, "อ่านข่าว.html"))
        self.assertIn("หน้าอ่านของโรงงาน", self.call("GET", f"/read/{secret}")[1].decode("utf-8"))
        self.assertEqual(self.owner("page", {"gate": "st", "sha256": self.page["sha256"], "name": "หน้า.md"})[1]["code"], "PAGE_NOT_HTML")
        self.assertEqual(self.owner("page", {"gate": "st", "sha256": "0" * 64, "name": "หน้า.html"})[1]["code"], "BLOB_MISSING")
        self.owner("plain-page", {"gate": "st"})
        self.assertIn("ANVIL · ลิงก์อ่าน", self.call("GET", f"/read/{secret}")[1].decode("utf-8"))

    def test_renew_and_close_kill_the_old_link(self):
        old = self.owner("make", {"gate": "st"})[1]["secret"]
        self.assertEqual(self.owner("make", {"gate": "st"})[1]["code"], "READ_LINK_EXISTS", "one link per store")
        new = self.owner("renew", {"gate": "st"})[1]["secret"]
        self.assertNotEqual(old, new)
        self.assertEqual(self.call("GET", f"/read/{old}/pieces")[0], 404)
        self.assertEqual(self.call("GET", f"/read/{new}/pieces")[0], 200)
        listed = json.loads(self.call("GET", f"/api/flows/{self.flow}/read-links")[1])
        self.assertEqual([(x["gate"], x["secret"]) for x in listed["links"]], [("st", new)])
        self.assertTrue(listed["base"].startswith("https://") and listed["base"].endswith("/read/"))
        self.assertEqual(self.owner("close", {"gate": "st"})[0], 200)
        self.assertEqual(self.call("GET", f"/read/{new}")[0], 404)
        self.assertEqual(self.owner("close", {"gate": "st"})[1]["code"], "NO_READ_LINK")

    def test_team_web_admin_only_of_a_factory_opened_to_the_team(self):
        """Owner 30 Nov 2026: "admin ก็ควรเห็นสิ" · the team twins of the owner's routes, 🛡 แอดมิน only."""
        people = {"k-admin": "admin", "k-edit": "edit", "k-view": "view"}
        fake = lambda _db, key: {"_id": key, "name": key, "status": "approved", "role": people[key]} if key in people else None  # noqa: E731
        shared = {self.flow}
        for p in (patch.object(members, "by_key", side_effect=fake), patch.object(members, "_seen"),
                  patch.object(teamshare, "shared", side_effect=lambda _db: shared)):
            p.start()
            self.addCleanup(p.stop)
        team = lambda what, key, body=None: self.call("POST" if body is not None else "GET",  # noqa: E731
                                                       f"/api/team/flows/{self.flow}/{what}", body, {"X-Member-Key": key})
        status, raw, _ = team("read-link/make", "k-admin", {"gate": "st"})
        self.assertEqual(status, 200, raw)
        secret = json.loads(raw)["secret"]
        status, raw, _ = team("read-links", "k-admin")
        self.assertEqual([x["secret"] for x in json.loads(raw)["links"]], [secret])
        for key in ("k-edit", "k-view", "nobody"):
            self.assertIn(team("read-links", key)[0], (401, 403), key)
            self.assertIn(team("read-link/renew", key, {"gate": "st"})[0], (401, 403), key)
        status, raw, _ = team("read-link/page", "k-admin", {"gate": "st", "sha256": self.page["sha256"], "name": "หน้า.html"})
        self.assertEqual((status, json.loads(raw)["page"]["name"]), (200, "หน้า.html"))
        shared.clear()  # the owner closed the factory to the team
        self.assertEqual(team("read-links", "k-admin")[0], 404)
        self.assertEqual(team("read-link/close", "k-admin", {"gate": "st"})[0], 404)
        self.assertEqual(self.call("GET", f"/read/{secret}/pieces")[0], 200, "the link itself stays")

    def test_refused(self):
        self.assertEqual(self.owner("make", {"gate": "A"})[1]["code"], "NOT_A_STORE", "a box is no store")
        self.assertEqual(self.owner("make", {"gate": "v"})[1]["code"], "NOT_A_STORE")
        self.assertEqual(self.owner("make", {"gate": "st", "all": True})[1]["code"], "BAD_REQUEST", "a key it does not know")
        self.assertEqual(self.call("GET", "/read/no-such-link-at-all/pieces")[0], 404)
        # the owner's routes through the tunnel are not the owner's
        status, _, _ = self.call("POST", f"/api/flows/{self.flow}/read-link/make", {"gate": "st"}, {"X-Forwarded-For": "1.2.3.4"})
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
