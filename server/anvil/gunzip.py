"""Phase 7 item 159 (owner 19 Nov 2026, after the A/B test: "เอาแบบบีบแหละ"): the team web squeezes a big JSON
body with gzip before it leaves the member's house (a 15 MB factory goes up as 2.6 MB), and says so with
`Content-Encoding: gzip`. This unpacks it before any route sees it, so every route and every form in bodies.py
reads the plain body as before.

Refused, in Thai, never guessed: another encoding (415), a broken gzip (400), more than MAX bytes squeezed or
unpacked (413). The unpacking runs off the event loop (a 15 MB body takes ~80 ms), like the upload routes.
"""
from __future__ import annotations

import json
import zlib
from typing import Any

import anyio

MAX = 64 * 1024 * 1024  # unpacked: bigger than anything the team web sends; stops a small zip bomb


def _unpack(data: bytes) -> bytes | str:
    """The plain body, or why not: "big" / "broken"."""
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)  # gzip only (a zlib or raw deflate stream is broken here)
    try:
        out = d.decompress(data, MAX + 1)
    except zlib.error:
        return "broken"
    if len(out) > MAX:
        return "big"
    if not d.eof or d.unused_data:  # cut short, or something after the gzip
        return "broken"
    return out


async def _refuse(send, status: int, code: str, detail: str) -> None:
    body = json.dumps({"detail": detail, "code": code}, ensure_ascii=False).encode("utf-8")
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json; charset=utf-8"),
                            (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})


class GunzipBody:
    """ASGI middleware: a request with Content-Encoding gzip reaches the app unpacked, without that header and with
    its true Content-Length (so the size checks of the upload routes see the real size)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        enc = None
        for k, v in scope["headers"]:
            if k == b"content-encoding":
                enc = v.decode("latin-1").strip().lower()
        if enc is None or enc == "identity":
            return await self.app(scope, receive, send)
        if enc != "gzip":
            return await _refuse(send, 415, "BAD_ENCODING", f"Server รับข้อมูลที่บีบแบบ gzip เท่านั้น (ส่งมาแบบ {enc[:40]})")

        chunks: list[bytes] = []
        size = 0
        while True:
            m = await receive()
            if m["type"] == "http.disconnect":
                return
            chunks.append(m.get("body", b""))
            size += len(chunks[-1])
            if size > MAX:
                return await _refuse(send, 413, "TOO_BIG", f"ข้อมูลที่ส่งมาใหญ่เกิน {MAX // 1024 // 1024} MB")
            if not m.get("more_body"):
                break
        out = await anyio.to_thread.run_sync(_unpack, b"".join(chunks))
        if out == "big":
            return await _refuse(send, 413, "TOO_BIG", f"ข้อมูลที่บีบมา คลายแล้วใหญ่เกิน {MAX // 1024 // 1024} MB")
        if out == "broken":
            return await _refuse(send, 400, "BAD_GZIP", "ข้อมูลที่บีบมาเสีย คลายไม่ออก (ส่งใหม่อีกครั้ง)")
        assert isinstance(out, bytes)

        headers = [(k, v) for k, v in scope["headers"] if k not in (b"content-encoding", b"content-length")]
        headers.append((b"content-length", str(len(out)).encode()))
        sent = False

        async def plain() -> dict[str, Any]:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": out, "more_body": False}
            return await receive()  # after the body: only the disconnect is left

        await self.app({**scope, "headers": headers}, plain, send)
