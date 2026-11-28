"""📢 ประกาศจาก Server (phase 7 item 208; owner 29 Nov 2026: "เมื่อฉันพิมพ์อะไรลงในนั้นแล้วกด ประกาศ เครื่อง client
จะมีป๊อบอัพ ประกาศเด้งขึ้นมา เด้งมากลางจอเลย และจะอยู่แบบนั้น จนกว่า user จะกดรับทราบ" · "คล้ายๆประกาศแพทเกมส์").

- One notice at a time, kept in the central database (it is the Server's, not a factory's). A new one is saved over
  the one before and gets a new id, so a member who pressed รับทราบ on the old one sees the new one pop up.
- The owner writes and deletes it (แผงขวา แท็บ เครื่อง). Approved members read it (/api/team/notice); the team web
  shows it in the middle of the screen until the member holds "กดค้าง 3 วิ เพื่อรับทราบ". The browser keeps that by
  the notice's id (editor/src/Notice.tsx), so F5 never brings it back; only a new notice pops up again.
- Deleting names the id the owner saw: a notice posted meanwhile (another window of the owner) is not taken away
  by a press made on the old one.

    notice: {_id: "current", id, text, at}
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database

MAX_TEXT = 4000   # characters: read in one popup, not a document
_KEY = {"_id": "current"}


class NoticeError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _view(n: dict[str, Any] | None) -> dict[str, Any] | None:
    if not n:
        return None
    return {"id": n["id"], "text": n["text"], "at": n["at"].replace(tzinfo=timezone.utc).isoformat()}


def current(db: Database) -> dict[str, Any] | None:
    """The notice up now, or None. The owner's screen and the team web both read it through here."""
    return _view(db.notice.find_one(_KEY))


def post(db: Database, text: str) -> dict[str, Any]:
    """Put a notice up (bodies.NoticePost has checked the text). Takes the place of the one before."""
    t = datetime.now(timezone.utc)
    t = t.replace(microsecond=t.microsecond // 1000 * 1000)  # what MongoDB keeps: the reply and every read agree
    doc = {"id": uuid.uuid4().hex[:12], "text": text.replace("\r\n", "\n"), "at": t}
    db.notice.replace_one(_KEY, doc, upsert=True)
    return _view(doc)  # type: ignore[return-value]


def drop(db: Database, notice_id: str) -> None:
    """Take down the notice the owner saw (its id). Gone already, or another one up since: refused, nothing taken."""
    now = db.notice.find_one(_KEY)
    if not now:
        raise NoticeError(404, "ไม่มีประกาศอยู่แล้ว")
    if now["id"] != notice_id:
        raise NoticeError(409, "มีประกาศอันใหม่ขึ้นแทนแล้ว ดูประกาศล่าสุดก่อนแล้วค่อยกดลบอีกครั้ง")
    db.notice.delete_one({"_id": "current", "id": notice_id})
