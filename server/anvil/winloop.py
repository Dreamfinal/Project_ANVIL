"""The Server's event loop on Windows: Python's ProactorEventLoop, except that one caller hanging up while being let in
no longer shuts the Server's door.

Why (24 Nov 2026): Python 3.13's ProactorEventLoop._start_serving closes the *listening* socket when an accept fails,
and on Windows an accept fails whenever the caller drops the connection before it is taken
(WinError 64 "The specified network name is no longer available", 10054 reset). The Server process went on running
but took no connection at all: the screen showed "โหลดรายการไม่ได้: 500 · ต่อเครื่องหัวหน้าไม่ได้", the worker's
results were refused (WinError 10061) and Part 1's live run of 24 jobs at once stalled at ~10:40 until the Server was
restarted. Busy runs open and drop many connections, so this gets likelier exactly when it costs most.

This is a local fix of one Python weakness, not a pattern for other code: KeepAcceptingLoop copies CPython 3.13's
accept loop (asyncio/proactor_events.py, _start_serving) and changes one branch. A failed *finished* accept is one
caller's connection: it is dropped, logged on one line, and the door is armed again for the next caller. Everything
else (arming the accept itself failing, the socket closed on shutdown, cancellation) behaves as Python's does.
It leans on private parts of asyncio (_proactor, _accept_futures, _make_socket_transport); loop_factory() falls back
to Python's own loop when they are not there (another Python version), so the Server still starts."""

from __future__ import annotations

import asyncio
import logging
import sys
from typing import Any

log = logging.getLogger("anvil.winloop")

PRIVATE = ("_start_serving", "_make_socket_transport", "_make_ssl_transport")  # methods the copied loop needs


def _usable() -> bool:
    if sys.platform != "win32":
        return False
    if not all(hasattr(asyncio.ProactorEventLoop, a) for a in PRIVATE):
        log.warning("Python รุ่นนี้ไม่มีส่วนที่ตัวแก้ประตู Server ใช้ · ใช้ loop เดิมของ Python")
        return False
    return True


if sys.platform == "win32":
    from asyncio import exceptions, trsock

    class KeepAcceptingLoop(asyncio.ProactorEventLoop):
        """ProactorEventLoop whose listening sockets survive a caller that hangs up while being let in."""

        dropped = 0  # callers dropped while being let in (a count for the tests and the log)

        def _start_serving(self, protocol_factory, sock, sslcontext=None, server=None, backlog=100,
                           ssl_handshake_timeout=None, ssl_shutdown_timeout=None):

            def loop(f: Any = None) -> None:
                try:
                    if f is not None:
                        try:
                            conn, addr = f.result()
                        except OSError as exc:  # this caller hung up before it was let in: keep the door open
                            if sock.fileno() == -1:  # the Server is closing its door itself
                                return
                            type(self).dropped += 1
                            log.warning("ทิ้งการเชื่อมต่อที่หลุดระหว่างรับเข้า (%s) · ประตู Server ยังเปิดรับต่อ", exc)
                        else:
                            protocol = protocol_factory()
                            if sslcontext is not None:
                                self._make_ssl_transport(
                                    conn, protocol, sslcontext, server_side=True,
                                    extra={"peername": addr}, server=server,
                                    ssl_handshake_timeout=ssl_handshake_timeout,
                                    ssl_shutdown_timeout=ssl_shutdown_timeout)
                            else:
                                self._make_socket_transport(conn, protocol, extra={"peername": addr}, server=server)
                    if self.is_closed():
                        return
                    f = self._proactor.accept(sock)
                except OSError as exc:  # as Python does: arming the accept failed, the socket itself is bad
                    if sock.fileno() != -1:
                        self.call_exception_handler({
                            "message": "Accept failed on a socket",
                            "exception": exc,
                            "socket": trsock.TransportSocket(sock),
                        })
                        sock.close()
                except exceptions.CancelledError:
                    sock.close()
                else:
                    self._accept_futures[sock.fileno()] = f
                    f.add_done_callback(loop)

            self.call_soon(loop)


def loop_factory() -> asyncio.AbstractEventLoop:
    """uvicorn's loop= ("anvil.winloop:loop_factory"): KeepAcceptingLoop on Windows, Python's own loop elsewhere."""
    if _usable():
        return KeepAcceptingLoop()
    return asyncio.new_event_loop()
