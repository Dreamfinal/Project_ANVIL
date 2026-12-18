"""🖼 Pictures that served their purpose go by themselves (phase 8 item 283, owner 18 Dec 2026: "ถ้ายิงขึ้นเว็บไปแล้ว
และข่าวนั้นเก่ากว่า 24ชม ให้ลบ asset ทิ้ง … เก็บแต่ตัวข่าว รูปอะลบทิ้งไป", and "ลบด้วย" for the reference and raw pictures
of เฝ้า 5, which were most of the space: 733 MB of reference PNGs beside 127 MB of posted WebP on that day).

Set in the flow, off unless set (compile.py checks the number, PICTURE_HOURS):
  - a box's `picture_hours`: the pictures in what this box sent out
  - a 📥 store's `picture_hours` (in its gate config): the pictures in what came into this store
Each factory is read as its newest version has it (what its last run or publish compiled), as the stock counts are.

A picture goes once nobody stored or named it for that many hours (blobs.drop_unused_since: the mark the file sweep
goes by, which a finishing job that names the file again renews). Only the file goes: the pieces, the news text, the
files beside it and the dedupe records (🛢 buckets, Notes) stay. Whatever the hours, a picture stays while something
still to happen may need it, in any factory, not only one with the setting:
  - a piece still waiting (stock.PARKED and still on its way, as the screen shows it), except one sitting in the
    very store whose setting this is
  - any piece of the same story (trace) as a waiting one: one picture serves every language of a story
  - any piece of a run with work left (a job READY, CLAIMED or HELD) or something held, timed or paired at a gate
  - what another factory sent that nobody took yet (factory_inbox waiting)
  - the factory's newest version, its library Agents and its 💾 slots (a picture as a box's example file)
Only files named like pictures and that are pictures by their first bytes: a .md or .json beside them is never touched.

Not under the rule "a backup younger than a day before deleting stored files" of the file sweep (handoff §2): the
nightly backup holds every picture that was younger than the hours set when it ran. What went is written in
`pictures_gone` (central, GONE_DAYS) so a screen says why a picture is not there."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo.database import Database

from . import blobs, store

GONE = "pictures_gone"
GONE_DAYS = 30
RUN_ALIVE = ("READY", "CLAIMED", "HELD")
_SHA = re.compile(rb"[0-9a-f]{64}")
_PIECE = re.compile(r"pk_[0-9a-f]+")
NAMES = (".png", ".jpg", ".jpeg", ".webp", ".gif")  # looked at further (is_picture); other files are never read


def is_picture(first: bytes) -> bool:
    """PNG, JPEG, GIF or WebP, by the first bytes of the file."""
    return (first.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF87a", b"GIF89a"))
            or (first[:4] == b"RIFF" and first[8:12] == b"WEBP"))


def settings(compiled: dict[str, Any]) -> tuple[dict[str, int], dict[str, int]]:
    """({box: hours}, {store gate: hours}) set in a compiled version."""
    boxes = {b: int(s["picture_hours"]) for b, s in (compiled.get("boxes") or {}).items() if s.get("picture_hours")}
    stores = {g: int((s.get("config") or {})["picture_hours"]) for g, s in (compiled.get("gates") or {}).items()
              if s.get("type") == "store" and (s.get("config") or {}).get("picture_hours")}
    return boxes, stores


def _shas(doc: dict[str, Any]) -> set[str]:
    return {i["sha256"] for i in doc.get("items") or [] if isinstance(i, dict) and isinstance(i.get("sha256"), str)}


def _in_text(data: bytes) -> set[str]:
    return {m.decode("ascii") for m in _SHA.findall(data)}


def _candidates(f: store.FactoryDB, boxes: dict[str, int], stores: dict[str, int], out: dict[str, int]) -> None:
    """The files named like pictures in what the boxes with the setting sent out and in what came into the stores with
    it: file → hours (the shortest, when a file is under more than one setting)."""
    def add(p: dict[str, Any], hours: int) -> None:
        for i in p.get("items") or []:
            s = i.get("sha256") if isinstance(i, dict) else None
            if isinstance(s, str) and str(i.get("name") or "").lower().endswith(NAMES):
                out[s] = min(out.get(s, hours), hours)
    fields = {"origin.box": 1, "sink_port": 1, "items.sha256": 1, "items.name": 1}
    if boxes:
        for p in f.packets.find({"origin.box": {"$in": list(boxes)}}, fields):
            add(p, boxes[p["origin"]["box"]])
    if stores:
        for p in f.packets.find({"sink_port": {"$in": [f"{g}:out" for g in stores]}}, fields):
            add(p, stores[p["sink_port"].split(":", 1)[0]])


def _needed(c: Database, f: store.FactoryDB, version: dict[str, Any], stores: dict[str, int], out: set[str]) -> None:
    """Add to `out` the files of this factory that something still to happen may need (the module's list)."""
    from . import stock
    compiled = version["compiled"]
    drawn = compiled["routes"]
    opened = stock._open_routes(f, f.flow, compiled)
    alive = set(f.jobs.distinct("run_id", {"status": {"$in": list(RUN_ALIVE)}}))
    named: set[str] = set()
    for coll in ("gate_held", "gate_timers", "join_buffers"):
        for d in f[coll].find():
            alive |= {d.get("run_id")} | set(d.get("runs") or [])
            named |= set(_PIECE.findall(json.dumps(d, default=str)))
    alive.discard(None)
    here = {f"{g}:out" for g in stores}
    fields = {"sink": 1, "sink_port": 1, "route": 1, "taken": 1, "trace": 1, "items.sha256": 1}
    traces: set[str] = set()
    for p in f.packets.find(stock.PARKED, fields):
        if p.get("sink") and p.get("sink_port") in here:
            continue  # what sits in the store whose setting this is: its pictures are the ones to go
        if stock._visible(p, drawn) or stock._visible(p, opened):
            out |= _shas(p)
            if p.get("trace"):
                traces.add(p["trace"])
    ors: list[dict[str, Any]] = []
    if traces:
        ors += [{"trace": {"$in": list(traces)}}, {"copied_trace": {"$in": list(traces)}}]
    if alive:
        ors.append({"run_id": {"$in": list(alive)}})
    if named:
        ors.append({"_id": {"$in": list(named)}})
    if ors:
        for p in f.packets.find({"$or": ors}, {"items.sha256": 1}):
            out |= _shas(p)
    out |= _in_text(json.dumps(version, default=str).encode())
    for a in f.agents.find():
        out |= _in_text(json.dumps(a, default=str).encode())
    for p in f.edit_points.find({"slot": {"$exists": True}}, {"sha": 1}):
        try:
            out |= _in_text(blobs.read(c, p["sha"]))
        except blobs.Missing:
            pass


def sweep(db: Database, dry: bool = False, as_if: dict[str, tuple[dict[str, int], dict[str, int]]] | None = None) -> dict[str, Any]:
    """Delete the pictures due (dry = only count them). as_if = {factory: ({box: hours}, {store: hours})} counts as if
    those were set and nothing else (to see what turning it on would do); None = as each factory's newest version says."""
    from . import stock
    c = store.central(db)
    due: dict[str, int] = {}
    needed: set[str] = set()
    for f in store.all_factories(c):
        version = stock._latest(f)
        if not version or not version.get("compiled"):
            continue
        boxes, stores = as_if.get(f.flow, ({}, {})) if as_if is not None else settings(version["compiled"])
        _candidates(f, boxes, stores, due)
        _needed(c, f, version, stores, needed)
    for d in c.factory_inbox.find({"status": "waiting"}, {"items.sha256": 1}):
        needed |= _shas(d)
    report = {"files": len(due), "needed": 0, "not_pictures": 0, "too_new": 0, "deleted": 0, "bytes": 0, "dry": dry}
    gone = []
    for sha, hours in due.items():
        if sha in needed:
            report["needed"] += 1
            continue
        if not is_picture(blobs.head(c, sha)):
            report["not_pictures"] += 1
            continue
        freed = blobs.drop_unused_since(c, sha, timedelta(hours=hours), dry=dry)
        if not freed:
            report["too_new"] += 1
            continue
        report["deleted"] += 1
        report["bytes"] += freed
        if not dry:
            gone.append({"_id": sha, "at": datetime.now(timezone.utc), "hours": hours})
    if gone:
        c[GONE].create_index("at", expireAfterSeconds=GONE_DAYS * 86400)
        for g in gone:
            c[GONE].replace_one({"_id": g["_id"]}, g, upsert=True)
    return report


def gone_text(db: Database, sha: str) -> str | None:
    """Why a stored file is not there, when this module deleted it."""
    g = store.central(db)[GONE].find_one({"_id": sha})
    if not g:
        return None
    at = g["at"].replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=7)))
    return f"รูปนี้ลบแล้วเมื่อ {at:%d/%m %H:%M} เพราะใช้เสร็จแล้วเกิน {g['hours']} ชม. (ตามที่ตั้งไว้ที่กล่อง)"
