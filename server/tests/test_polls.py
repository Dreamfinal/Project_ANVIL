"""What the open pages ask again and again (anvil/polls.py, phase 8 item 278)."""
import asyncio
import threading
import time
import unittest

from anvil import polls


class SharedAnswers(unittest.TestCase):
    def setUp(self):
        self.lock, self.now, self.most, self.calls = threading.Lock(), 0, 0, []

    def work(self, name, seconds=0.05):
        def go():
            with self.lock:
                self.now += 1
                self.most = max(self.most, self.now)
                self.calls.append((name, time.perf_counter()))
            time.sleep(seconds)
            with self.lock:
                self.now -= 1
            return name, len(self.calls)
        return go

    def test_pages_asking_the_same_share_one_answer(self):
        async def go():
            first = asyncio.create_task(polls.ask("run", self.work("run")))
            await asyncio.sleep(0.02)  # it is being worked out: these come too late for it, and share the next
            return [await first, *await asyncio.gather(*(polls.ask("run", self.work("run")) for _ in range(20)))]
        got = asyncio.run(go())
        self.assertEqual(len(self.calls), 2, "21 pages, 2 answers")
        self.assertEqual([x[1] for x in got], [1] + [2] * 20)

    def test_an_answer_is_never_older_than_the_question(self):
        said = {"n": 0}

        def read():
            n = said["n"]
            time.sleep(0.03)
            return n

        async def go():
            for k in range(1, 8):
                old = [asyncio.create_task(polls.ask("x", read)) for _ in range(3)]
                await asyncio.sleep(0.01)
                said["n"] = k  # somebody changes it while an answer is being worked out
                self.assertEqual(await polls.ask("x", read), k, "who asks after the change sees the change")
                await asyncio.gather(*old)
        asyncio.run(go())

    def test_no_more_than_so_many_at_once(self):
        async def go():
            await asyncio.gather(*(polls.ask(("run", k), self.work(k)) for k in range(12)))
        asyncio.run(go())
        self.assertEqual(len(self.calls), 12)
        self.assertEqual(self.most, polls.AT_ONCE)

    def test_a_failure_is_told_to_each_and_the_next_ask_starts_anew(self):
        def bad():
            raise ValueError("ไม่พบรอบรันนี้")

        async def go():
            got = await asyncio.gather(*(polls.ask("gone", bad) for _ in range(3)), return_exceptions=True)
            self.assertEqual([str(e) for e in got], ["ไม่พบรอบรันนี้"] * 3)
            self.assertEqual((await polls.ask("gone", self.work("back")))[0], "back")
        asyncio.run(go())

    def test_a_page_that_leaves_does_not_take_the_answer_along(self):
        async def go():
            a = asyncio.create_task(polls.ask("run", self.work("run")))
            b = asyncio.create_task(polls.ask("run", self.work("run")))
            await asyncio.sleep(0.01)
            a.cancel()
            return await b
        self.assertEqual(asyncio.run(go()), ("run", 1))

    def test_the_same_json_as_before(self):
        from datetime import datetime, timezone
        from fastapi.responses import JSONResponse
        from fastapi.encoders import jsonable_encoder
        v = {"ชื่อ": "เฝ้า 5", "at": datetime(2026, 12, 16, tzinfo=timezone.utc), "n": 1.5, "x": None, "s": {1}}
        self.assertEqual(polls.as_json(v), JSONResponse(jsonable_encoder(v)).body)


if __name__ == "__main__":
    unittest.main()
