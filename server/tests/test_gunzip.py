"""Phase 7 item 159: a body the team web squeezed with gzip reaches the routes unpacked; anything else is refused in
Thai. Needs nothing running. Run: cd server; python -m unittest tests.test_gunzip
"""
import asyncio
import gzip
import json
import sys
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from anvil import gunzip  # noqa: E402
from anvil.gunzip import GunzipBody  # noqa: E402


async def _echo(scope, receive, send):
    """What the route would see: the headers and the whole body."""
    body = b""
    while True:
        m = await receive()
        body += m.get("body", b"")
        if not m.get("more_body"):
            break
    out = json.dumps({"headers": {k.decode(): v.decode() for k, v in scope["headers"]}, "size": len(body),
                      "body": body.decode("utf-8", "replace")}).encode()
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": out})


def ask(body: bytes, encoding: str | None, pieces: int = 1):
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    if encoding is not None:
        headers.append((b"content-encoding", encoding.encode()))
    step = max(1, -(-len(body) // pieces))
    parts = [body[i:i + step] for i in range(0, len(body), step)] or [b""]
    msgs = [{"type": "http.request", "body": p, "more_body": i < len(parts) - 1} for i, p in enumerate(parts)]
    sent = []

    async def receive():
        return msgs.pop(0) if msgs else {"type": "http.disconnect"}

    async def send(m):
        sent.append(m)

    scope = {"type": "http", "method": "POST", "path": "/api/team/x", "headers": headers}
    asyncio.run(GunzipBody(_echo)(scope, receive, send))
    status = sent[0]["status"]
    return status, json.loads(b"".join(m.get("body", b"") for m in sent[1:]))


TEXT = json.dumps({"flow": {"nodes": [{"label": "กล่องข่าว %d" % i, "agents_md": "ข้อความไทย " * 200} for i in range(50)]}},
                  ensure_ascii=False).encode("utf-8")


class GunzipTests(unittest.TestCase):
    def test_gzip_body_arrives_plain(self):
        st, j = ask(gzip.compress(TEXT), "gzip", pieces=7)
        self.assertEqual(st, 200)
        self.assertEqual(j["body"].encode("utf-8"), TEXT)
        self.assertNotIn("content-encoding", j["headers"])
        self.assertEqual(j["headers"]["content-length"], str(len(TEXT)))  # the true size, for the size checks

    def test_plain_and_identity_untouched(self):
        for enc in (None, "identity", " Identity "):
            st, j = ask(TEXT, enc)
            self.assertEqual((st, j["size"]), (200, len(TEXT)), enc)

    def test_upper_case_gzip(self):
        st, j = ask(gzip.compress(TEXT), "GZip")
        self.assertEqual((st, j["size"]), (200, len(TEXT)))

    def test_other_encoding_refused(self):
        for enc in ("br", "deflate", "gzip, br"):
            st, j = ask(TEXT, enc)
            self.assertEqual((st, j["code"]), (415, "BAD_ENCODING"), enc)
            self.assertIn("gzip", j["detail"])

    def test_broken_refused(self):
        z = gzip.compress(TEXT)
        for bad in (b"not gzip at all", z[: len(z) // 2], z + b"junk", zlib.compress(TEXT), z + gzip.compress(b"x")):
            st, j = ask(bad, "gzip")
            self.assertEqual((st, j["code"]), (400, "BAD_GZIP"))
            self.assertIn("คลายไม่ออก", j["detail"])

    def test_cap(self):
        old = gunzip.MAX
        gunzip.MAX = 1000
        try:
            st, j = ask(gzip.compress(b"a" * 1001), "gzip")  # tiny squeezed, too big unpacked
            self.assertEqual((st, j["code"]), (413, "TOO_BIG"))
            st, j = ask(gzip.compress(b"a" * 1000), "gzip")  # exactly the cap is fine
            self.assertEqual((st, j["size"]), (200, 1000))
            st, j = ask(bytes(range(256)) * 8, "gzip", pieces=4)  # more than the cap sent at all
            self.assertEqual((st, j["code"]), (413, "TOO_BIG"))
        finally:
            gunzip.MAX = old
        self.assertEqual(gunzip.MAX, 64 * 1024 * 1024)

    def test_inside_team_cors(self):
        """Its refusals need the team web's CORS headers, so it must sit inside _team_cors (added before it)."""
        from anvil.api import app
        names = [getattr(m.cls, "__name__", "") for m in app.user_middleware]  # outermost first
        self.assertIn("GunzipBody", names)
        self.assertEqual(names[-1], "GunzipBody")


if __name__ == "__main__":
    unittest.main()
