"""anvil/winloop.py: a caller hanging up while the Server lets it in must not shut the Server's door (24 Nov 2026,
Python's Windows loop closed the listening socket on WinError 64 and Part 1's live run stalled)."""

import asyncio
import socket
import sys
import unittest

if sys.platform == "win32":
    from anvil import winloop

HUNG_UP = OSError(22, "The specified network name is no longer available", None, 64)  # what the Server's log showed


class Echo(asyncio.Protocol):
    def connection_made(self, transport):
        self.t = transport

    def data_received(self, data):
        self.t.write(data)


def _hang_up_first(loop, times=1):
    """The next `times` finished accepts fail as one where the caller hung up; the real ones follow."""
    real = loop._proactor.accept
    left = [times]

    def accept(sock):
        if left[0] > 0:
            left[0] -= 1
            f = loop.create_future()
            f.set_exception(HUNG_UP)
            return f
        return real(sock)
    loop._proactor.accept = accept


def _talk(loop, port):
    """A caller after the hang-ups: does the Server still let it in and answer?"""
    async def go():
        r, w = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), 5)
        w.write(b"ping")
        got = await asyncio.wait_for(r.read(4), 5)
        w.close()
        return got
    return loop.run_until_complete(go())


@unittest.skipUnless(sys.platform == "win32", "the weakness is in Python's Windows loop only")
class KeepAccepting(unittest.TestCase):
    def serve(self, loop, times):
        _hang_up_first(loop, times)
        door = socket.create_server(("127.0.0.1", 0))  # the port is known before the hang-ups land
        port = door.getsockname()[1]
        server = loop.run_until_complete(loop.create_server(Echo, sock=door))
        self.addCleanup(lambda: (server.close(), loop.run_until_complete(server.wait_closed()), loop.close()))
        loop.run_until_complete(asyncio.sleep(0.05))  # let the failed accepts come back
        return port

    def test_door_stays_open_after_callers_hang_up(self):
        loop = winloop.loop_factory()
        self.assertIsInstance(loop, winloop.KeepAcceptingLoop)
        before = winloop.KeepAcceptingLoop.dropped
        port = self.serve(loop, 3)
        self.assertEqual(_talk(loop, port), b"ping")
        self.assertEqual(winloop.KeepAcceptingLoop.dropped - before, 3)

    def test_pythons_own_loop_shuts_the_door(self):
        """The test sees the weakness: on Python's loop the same hang-up leaves nobody let in (if this starts
        passing, Python fixed it and anvil/winloop.py can go)."""
        loop = asyncio.ProactorEventLoop()
        loop.set_exception_handler(lambda *_: None)  # Python logs "Accept failed on a socket"; not needed here
        port = self.serve(loop, 1)
        with self.assertRaises((ConnectionRefusedError, OSError)):
            _talk(loop, port)

    def test_server_runs_on_it(self):
        """uvicorn takes the loop by name, as main() gives it."""
        from uvicorn.config import Config
        factory = Config(app=lambda *_: None, loop="anvil.winloop:loop_factory").get_loop_factory()
        loop = factory()
        self.addCleanup(loop.close)
        self.assertIsInstance(loop, winloop.KeepAcceptingLoop)


if __name__ == "__main__":
    unittest.main()
