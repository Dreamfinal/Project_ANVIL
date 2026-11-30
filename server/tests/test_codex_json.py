"""Phase 7 item 224: a Codex form box with 🌐 runs `codex exec --json`; CodexJson turns the events back into the lines of
Codex's text log and keeps the pages its web search found or opened. No Server, no Mongo."""

import io
import json
import tempfile
import unittest
from pathlib import Path

from anvil.worker import CodexJson, LogWatch, codex_tokens


def events(*evs: dict | str) -> bytes:
    return "".join((e if isinstance(e, str) else json.dumps(e, ensure_ascii=False)) + "\n" for e in evs).encode("utf-8")


class CodexJsonTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.src = self.dir / "_codex_events.jsonl"

    def run_events(self, data: bytes, chunks: int = 1) -> tuple[str, CodexJson]:
        c, log = CodexJson(self.src, "gpt-6-luna", "high"), io.BytesIO()
        step = max(1, len(data) // chunks)
        with open(self.src, "wb") as f:
            for i in range(0, len(data), step):  # the file grows while Codex works: a line may come in two parts
                f.write(data[i:i + step])
                f.flush()
                c.pump(log)
        c.pump(log, end=True)
        return log.getvalue().decode("utf-8"), c

    def test_the_text_log_reads_as_before(self):
        """The header the screen reads (model, effort), the steps, and "tokens used" with Codex's own total
        (input − cached + output: 64,074 − 39,936 + 205 = 24,343 on a real 0.167 run, text and session file)."""
        data = events({"type": "thread.started", "thread_id": "01a2-77"}, {"type": "turn.started"},
                      {"type": "item.completed", "item": {"type": "reasoning", "text": "คิดก่อน"}},
                      {"type": "item.completed", "item": {"type": "agent_message", "text": "{\"port\": \"ผ่าน\"}"}},
                      {"type": "turn.completed", "usage": {"input_tokens": 64074, "cached_input_tokens": 39936, "output_tokens": 205}})
        for chunks in (1, 7):
            text, _ = self.run_events(data, chunks)
            self.assertEqual(text, "--------\nmodel: gpt-6-luna\nreasoning effort: high\nsession id: 01a2-77\n--------\n"
                                   "thinking\nคิดก่อน\ncodex\n{\"port\": \"ผ่าน\"}\ntokens used\n24,343\n", chunks)
            self.assertEqual(codex_tokens(text), 24343)
        (self.dir / "log.txt").write_text(text, encoding="utf-8")
        seen = LogWatch(self.dir / "log.txt", {}).look()
        self.assertEqual((seen["model"], seen["effort"]), ("gpt-6-luna", "high"))

    def test_pages_come_from_the_search_tool(self):
        """Search results and opened pages with their addresses as the tool gave them; an opened page wins over the
        same address as a search result; a page that could not be opened has no address: counted, not listed."""
        long = "https://www.drt.go.th/public-relations/%E0%B8%9B%E0%B8%A3%E0%B8%B0%E0%B8%81%E0%B8%B2%E0%B8%A8"
        data = events(
            {"type": "item.completed", "item": {"type": "web_search", "query": "network statement", "results": [
                {"ref_id": "turn0search0", "title": "ประกาศแล้ว", "url": long},
                {"ref_id": "turn0search1", "title": "ค้นหาเอกสาร", "url": "https://www.drt.go.th/documents"}]}},
            {"type": "item.completed", "item": {"type": "web_search", "query": "", "results": [
                {"ref_id": "turn1view0", "title": "ประกาศแล้ว", "url": long},
                {"ref_id": "turn1view1", "title": "Internal Error"}]}})
        text, c = self.run_events(data)
        self.assertEqual(text, f"web search: network statement\nweb search: เปิด {long}\n")
        web = c.registry()
        self.assertEqual([(p["url"], p["seen"]) for p in web["pages"]], [(long, "เปิดอ่าน"), ("https://www.drt.go.th/documents", "ผลค้นหา")])
        self.assertEqual((web["opened"], web["failed_opens"], web["searches"]), (1, 1, 2))

    def test_what_is_not_an_event_and_errors_are_kept(self):
        """Codex's own warnings and errors (tool_trouble and the job's error read them) stay in log.txt as they came."""
        data = events("warning: Model metadata for `x` not found.",
                      {"type": "error", "message": "stream disconnected"},
                      {"type": "turn.failed", "error": {"message": "The model is not supported"}},
                      {"type": "item.completed", "item": {"type": "error", "message": "tool failed"}}) + b"tail without newline"
        text, _ = self.run_events(data, 3)
        self.assertEqual(text, "warning: Model metadata for `x` not found.\nERROR: stream disconnected\n"
                               "ERROR: The model is not supported\nERROR: tool failed\ntail without newline\n")


if __name__ == "__main__":
    unittest.main()
