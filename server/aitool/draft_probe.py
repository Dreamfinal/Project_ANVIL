"""Standalone ChatGPT write-permission probe. Requires mcp>=1.23,<2."""

import argparse
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field


DEFAULT_DIR = Path(__file__).resolve().parents[2] / ".runtime" / "draft-probe" / "account"
BRIEFS = (
    "ข่าวสมมติ ห้องสมุดชุมชนเปิดมุมอ่านหนังสือเด็กเพิ่ม 12 ที่นั่งในวันเสาร์",
    "ข่าวสมมติ ตลาดชุมชนจัดจุดรับขวดแก้วเพื่อรีไซเคิล 3 จุดในวันอาทิตย์",
)


def initialize(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "probe.sqlite3")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS drafts (
            slot INTEGER PRIMARY KEY CHECK (slot IN (1, 2)), ticket TEXT UNIQUE NOT NULL,
            brief TEXT NOT NULL, body TEXT, received_utc TEXT)""")
        for slot, brief in enumerate(BRIEFS, 1):
            db.execute("INSERT OR IGNORE INTO drafts(slot,ticket,brief) VALUES (?,?,?)",
                       (slot, secrets.token_urlsafe(24), brief))


def prompts(folder):
    with closing(sqlite3.connect(folder / "probe.sqlite3")) as db:
        for slot, ticket, brief in db.execute("SELECT slot,ticket,brief FROM drafts ORDER BY slot"):
            prompt = (f"{brief} เขียนเป็นร่างข่าวภาษาไทยหนึ่งประโยคจากข้อมูลนี้เท่านั้น "
                      f"แล้วใช้ ANVIL Draft Probe เรียก submit_draft ด้วย ticket {ticket} "
                      "และ body เป็นประโยคที่เขียน เพื่อบันทึกในกล่องทดสอบ")
            (folder / f"chat-{slot}.txt").write_text(prompt, encoding="utf-8-sig")


def build_server(folder, port):
    mcp = FastMCP("ANVIL Draft Probe", host="127.0.0.1", port=port,
                  stateless_http=True, json_response=True)

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                          openWorldHint=False, idempotentHint=True))
    def submit_draft(ticket: Annotated[str, Field(min_length=32, max_length=32)],
                     body: Annotated[str, Field(min_length=1, max_length=3000)]) -> str:
        """บันทึกร่างข่าวสมมติหนึ่งชิ้นลงกล่องทดลองตามรหัสของข่าวนั้น"""
        if not body.strip():
            raise ValueError("ร่างข่าวว่าง")
        with closing(sqlite3.connect(folder / "probe.sqlite3")) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT slot,body FROM drafts WHERE ticket=?", (ticket,)).fetchone()
            if row is None:
                raise ValueError("รหัสรับร่างไม่ตรงกับรอบทดลอง")
            slot, saved = row
            if saved is None:
                db.execute("UPDATE drafts SET body=?,received_utc=CURRENT_TIMESTAMP WHERE slot=?",
                           (body, slot))
            elif saved != body:
                raise ValueError("รหัสนี้รับร่างไปแล้ว")
        return f"บันทึกร่างทดสอบหมายเลข {slot} แล้ว"

    return mcp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("serve", "status"))
    parser.add_argument("--folder", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--port", type=int, default=18763)
    args = parser.parse_args()
    if args.command == "serve":
        initialize(args.folder)
        prompts(args.folder)
        build_server(args.folder, args.port).run(transport="streamable-http")
    else:
        with closing(sqlite3.connect((args.folder / "probe.sqlite3").resolve().as_uri()
                                     + "?mode=ro", uri=True)) as db:
            for slot, stamp in db.execute("SELECT slot,received_utc FROM drafts ORDER BY slot"):
                print(slot, stamp + " UTC" if stamp else "pending")


if __name__ == "__main__":
    main()
