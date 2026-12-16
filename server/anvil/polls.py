"""What the open pages ask again and again (phase 8 item 278). On 15 Dec 2026 six pages looking at the same runs asked
the same questions at the same moments, the Server worked each one out from nothing, and the machines doing the real
work waited behind them: a finished job took 14 to 36 seconds to hand in, and new calls were refused.

`ask(key, work)` answers such a question:
- the same question asked by several pages while one answer waits its turn is worked out once and given to all of them;
- every answer is worked out after it was asked for, never an older one: a page that just changed something sees it;
- no more than AT_ONCE answers are worked out at the same time, on threads of their own, so pages can wait for pages
  but never hold up a machine that claims, beats or hands in a job.

For reading only, and only what is the same for everyone who may ask: the route checks who asks first, and what
differs per person (a member's own machine, "mine") is part of the key or added afterwards."""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Callable, Hashable

import anyio
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response

AT_ONCE = int(os.environ.get("ANVIL_POLLS_AT_ONCE", "3"))

_waiting: dict[Hashable, asyncio.Task] = {}  # not begun yet: whoever asks now gets this answer too
_last: dict[Hashable, asyncio.Task] = {}  # the newest one of each question, begun or not: the next begins after it
_room: tuple[asyncio.AbstractEventLoop, anyio.CapacityLimiter] | None = None


def _limiter() -> anyio.CapacityLimiter:
    global _room
    loop = asyncio.get_running_loop()
    if _room is None or _room[0] is not loop:  # (a test opens several Servers' loops in one process)
        _room = (loop, anyio.CapacityLimiter(AT_ONCE))
        _waiting.clear()
        _last.clear()
    return _room[1]


async def ask(key: Hashable, work: Callable[[], Any]) -> Any:
    """The answer of work(), shared by everyone who asks `key` before it begins. The answer is one object for all of
    them: read it, never change it (see answer)."""
    room = _limiter()
    task = _waiting.get(key)
    if task is None:
        task = _waiting[key] = asyncio.create_task(_work(key, work, _last.get(key), room))
        _last[key] = task
        task.add_done_callback(lambda t: _ended(key, t))
    return await asyncio.shield(task)  # one page going away does not take the answer from the others


async def _work(key: Hashable, work: Callable[[], Any], before: asyncio.Task | None, room: anyio.CapacityLimiter) -> Any:
    if before is not None:
        await asyncio.wait([before])
    async with room:
        _waiting.pop(key, None)  # it begins: who asks from now on gets the next one
        return await anyio.to_thread.run_sync(work, limiter=anyio.CapacityLimiter(1))


def _ended(key: Hashable, task: asyncio.Task) -> None:
    if _last.get(key) is task:
        _last.pop(key)
    if _waiting.get(key) is task:
        _waiting.pop(key)
    if not task.cancelled():
        task.exception()  # said to whoever asked; seen here so it is not logged again when they all left


def as_json(value: Any) -> bytes:
    return json.dumps(jsonable_encoder(value), ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def reply(body: bytes) -> Response:
    return Response(body, media_type="application/json")


async def answer(key: Hashable, work: Callable[[], Any]) -> Response:
    """ask(), already written as JSON on the thread that worked it out (once for all the pages)."""
    return reply(await ask(key, lambda: as_json(work())))
