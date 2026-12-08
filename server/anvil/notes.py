"""📝 Note: a free page of text a factory keeps, that the Agents of the boxes it is stuck on read before every job
(phase 7 item 17; owner 10 Nov 2026: "เราแค่มีกฏให้ว่า ถ้าเอา note ใส่ input agent จะอ่านมันเสมอ และถ้ามีการแก้โน๊ต
รอบหน้าก็ต้องอ่านใหม่" · "ทีมจะทำเป็นลิส จะทำเป็นเชคบอค จะทำเป็นอะไรก็ได้").

- A note belongs to the factory (its own database), not to a run: it is kept across every run.
- A box carries {notes: [{id, mode}]} in the flow (compile.NOTE_MODES: "r" = the Agent reads it, "rw" = and may change
  it, "code" / "code_rw" = only the box's programs read / change it, the AI never sees it). No pipe: a note
  is stuck on the box like its Agent, so it never starts a job.
- When a machine takes a job, it gets the latest text of every note of the box (claim). A note the box may change
  comes back with the job's result: saved over the version the job read; if someone saved it meanwhile, the lines
  the job changed are put into the newer text (merge) instead of overwriting it.
- Every save keeps the text before it (note_hist), so any version can be brought back.

    notes:     {_id, name, text, rev, at, by}
    note_hist: {_id, note, rev, text, at, by}   (the text as it was before save number rev+1)
"""

from __future__ import annotations

import difflib
import uuid
from datetime import datetime, timezone
from typing import Any

from pymongo import ReturnDocument
from pymongo.database import Database

from . import store
from .compile import NOTE_MODES as MODES, NOTE_WRITES, clean_box_notes  # noqa: F401 - one rule for both

MAX_TEXT = 200_000   # characters: a note is read on every job, a huge one costs tokens every time
MAX_NAME = 80
HIST_KEPT = 30       # versions kept per note


class NoteError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _view(n: dict[str, Any]) -> dict[str, Any]:
    return {"id": n["_id"], "name": n["name"], "text": n.get("text") or "", "rev": n.get("rev", 0),
            "at": n["at"].isoformat() if n.get("at") else None, "by": n.get("by") or ""}


def _clean_name(v: Any) -> str:
    name = " ".join(str(v or "").split())[:MAX_NAME]
    if not name:
        raise NoteError(422, "ตั้งชื่อ Note ก่อน")
    return name


def _clean_text(v: Any) -> str:
    text = str(v if v is not None else "").replace("\r\n", "\n")
    if len(text) > MAX_TEXT:
        raise NoteError(422, f"Note ยาวเกิน {MAX_TEXT:,} ตัวอักษร (Agent ต้องอ่านทั้งหมดทุกงาน)")
    return text


def _factory(db: Database, flow: str, create: bool) -> store.FactoryDB | None:
    return store.for_flow(db, flow, create=create)


def list_notes(db: Database, flow: str) -> list[dict[str, Any]]:
    f = _factory(db, flow, create=False)
    return [] if f is None else [_view(n) for n in f.notes.find().sort("name", 1)]


def create(db: Database, flow: str, name: Any, text: Any, by: str) -> dict[str, Any]:
    f = _factory(db, flow, create=True)
    title, body = _clean_name(name), _clean_text(text)
    if f.notes.find_one({"name": title}, {"_id": 1}):
        raise NoteError(409, f'มี Note ชื่อ "{title}" แล้ว')
    doc = {"_id": "nt_" + uuid.uuid4().hex[:16], "name": title, "text": body, "rev": 1, "at": _now(), "by": by[:80]}
    f.notes.insert_one(doc)
    return _view(doc)


def _keep(f: Database, s, n: dict[str, Any]) -> None:
    """The text before a save: one more version to go back to (the oldest beyond HIST_KEPT are dropped)."""
    f.note_hist.insert_one({"_id": "nh_" + uuid.uuid4().hex[:16], "note": n["_id"], "rev": n.get("rev", 0),
                            "text": n.get("text") or "", "at": n.get("at"), "by": n.get("by") or ""}, session=s)
    old = [h["_id"] for h in f.note_hist.find({"note": n["_id"]}, {"_id": 1}, session=s).sort("rev", -1).skip(HIST_KEPT)]
    if old:
        f.note_hist.delete_many({"_id": {"$in": old}}, session=s)


def save(db: Database, flow: str, nid: str, by: str, name: Any = None, text: Any = None, s=None) -> dict[str, Any]:
    """The team saves a note (or brings an old version back: text = that version's text)."""
    f = _factory(db, flow, create=False)
    n = f.notes.find_one({"_id": nid}, session=s) if f is not None else None
    if not n:
        raise NoteError(404, "ไม่พบ Note นี้")
    upd: dict[str, Any] = {}
    if name is not None:
        title = _clean_name(name)
        if title != n["name"] and f.notes.find_one({"name": title, "_id": {"$ne": nid}}, {"_id": 1}, session=s):
            raise NoteError(409, f'มี Note ชื่อ "{title}" แล้ว')
        upd["name"] = title
    if text is not None:
        body = _clean_text(text)
        if body != (n.get("text") or ""):
            _keep(f, s, n)
            upd.update(text=body, at=_now(), by=by[:80])
            upd["rev"] = n.get("rev", 0) + 1
    if not upd:
        return _view(n)
    n = f.notes.find_one_and_update({"_id": nid}, {"$set": upd}, return_document=ReturnDocument.AFTER, session=s)
    return _view(n)


def remove(db: Database, flow: str, nid: str) -> dict[str, Any]:
    f = _factory(db, flow, create=False)
    if f is None or not f.notes.delete_one({"_id": nid}).deleted_count:
        raise NoteError(404, "ไม่พบ Note นี้")
    f.note_hist.delete_many({"note": nid})
    return {"deleted": nid}


def clear_history(db: Database, flow: str, nid: str) -> dict[str, Any]:
    """🗑 ลบประวัติ: every older version of one note, for good. The note and its latest text stay."""
    f = _factory(db, flow, create=False)
    if f is None or not f.notes.find_one({"_id": nid}, {"_id": 1}):
        raise NoteError(404, "ไม่พบ Note นี้")
    return {"deleted": f.note_hist.delete_many({"note": nid}).deleted_count}


def history(db: Database, flow: str, nid: str) -> list[dict[str, Any]]:
    f = _factory(db, flow, create=False)
    if f is None:
        return []
    return [{"id": h["_id"], "rev": h.get("rev", 0), "text": h.get("text") or "", "by": h.get("by") or "",
             "at": h["at"].isoformat() if h.get("at") else None}
            for h in f.note_hist.find({"note": nid}).sort("rev", -1).limit(HIST_KEPT)]


# --------------------------------------------------------------------------- jobs

def for_job(f: Database, box_notes: list[dict[str, str]]) -> list[dict[str, Any]]:
    """The notes a machine gets with a job: their latest text (a note deleted since is left out)."""
    if not box_notes:
        return []
    by_id = {n["_id"]: n for n in f.notes.find({"_id": {"$in": [x["id"] for x in box_notes]}})}
    return [{"id": x["id"], "name": by_id[x["id"]]["name"], "text": by_id[x["id"]].get("text") or "",
             "rev": by_id[x["id"]].get("rev", 0), "mode": x["mode"]} for x in box_notes if x["id"] in by_id]


def merge(base: str, mine: str, current: str) -> str:
    """The lines a job changed (base → mine) put into a note someone saved meanwhile (current), line by line:
    a changed line is changed where it still is in the newer text; a line it added goes after the line it followed
    (or at the end); a line it removed is removed if still there. Two jobs ticking different lines both count."""
    b, m, cur = base.split("\n"), mine.split("\n"), current.split("\n")

    def find(block: list[str]) -> int:
        for i in range(len(cur) - len(block) + 1):
            if cur[i:i + len(block)] == block:
                return i
        return -1
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=b, b=m, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        old, new = b[i1:i2], m[j1:j2]
        if old:
            at = find(old)
            if at >= 0:
                cur[at:at + len(old)] = new
            elif new:
                cur.extend(new)  # the line it changed is gone or changed by someone else: keep the job's line too
        else:
            at = find(b[i1 - 1:i1]) if i1 > 0 else -1
            if at >= 0:
                cur[at + 1:at + 1] = new
            else:
                cur.extend(new)
    return "\n".join(cur)


def from_job(f: Database, s, box_notes: list[dict[str, str]], sent: Any, by: str) -> list[str]:
    """Inside the job's completion: notes the box may change (rw) that came back changed. Returns their names."""
    if not isinstance(sent, list):
        return []
    may = {x["id"] for x in box_notes if x["mode"] in NOTE_WRITES}
    changed = []
    for x in sent[:20]:
        if not isinstance(x, dict) or x.get("id") not in may or not isinstance(x.get("text"), str):
            continue
        n = f.notes.find_one({"_id": x["id"]}, session=s)
        if not n:
            continue
        mine = _clean_text(x["text"][:MAX_TEXT])
        cur = n.get("text") or ""
        if x.get("rev") == n.get("rev", 0):
            new = mine
        else:  # saved by someone else after this job read it: merge, do not overwrite their work
            base = x.get("base") if isinstance(x.get("base"), str) else cur
            new = merge(base, mine, cur)
        if new == cur:
            continue
        _keep(f, s, n)
        f.notes.update_one({"_id": n["_id"]}, {"$set": {"text": new, "rev": n.get("rev", 0) + 1, "at": _now(), "by": by[:80]}},
                           session=s)
        changed.append(n["name"])
    return changed
