"""Exercise the HTTP write tool using disposable tickets and a temporary database."""

import asyncio
import socket
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from unittest import IsolatedAsyncioTestCase, main

import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from draft_probe import build_server, initialize


class DraftProbeTest(IsolatedAsyncioTestCase):
    async def test_two_slots_and_retries(self):
        with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
            folder = Path(tmp)
            initialize(folder)
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            app = build_server(folder, port).streamable_http_app()
            server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
            task = asyncio.create_task(server.serve(sockets=[sock]))
            try:
                async with asyncio.timeout(15):
                    while not server.started:
                        if task.done():
                            await task
                            self.fail("HTTP server stopped before startup")
                        await asyncio.sleep(0.05)
                with closing(sqlite3.connect(folder / "probe.sqlite3")) as db:
                    tickets = [r[0] for r in db.execute("SELECT ticket FROM drafts ORDER BY slot")]
                    async with streamablehttp_client(f"http://127.0.0.1:{port}/mcp") as (r, w, _):
                        async with ClientSession(r, w) as client:
                            await client.initialize()
                            tool, = (await client.list_tools()).tools
                            self.assertEqual(tool.name, "submit_draft")
                            self.assertIs(tool.annotations.readOnlyHint, False)
                            for ticket, body, error in (
                                ("x"*32, "bad ticket", True), (tickets[0], " ", True),
                                (tickets[0], "draft one", False), (tickets[0], "draft one", False),
                                (tickets[0], "replacement", True), (tickets[1], "draft two", False),
                            ):
                                result = await client.call_tool(tool.name, {"ticket": ticket, "body": body})
                                self.assertEqual(result.isError, error)
                    self.assertEqual(db.execute("SELECT body FROM drafts ORDER BY slot").fetchall(),
                                     [("draft one",), ("draft two",)])
            finally:
                server.should_exit = True
                await task


if __name__ == "__main__":
    main()
