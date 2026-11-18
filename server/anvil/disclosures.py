"""Factory-local reuse of public disclosure scans by the news desks (phase 7 item 128).

A feature for the news factories' index boxes (1.2.1 / 1.2.1.1), not a general store for boxes: the rows are
disclosures (issuer, title, locator, url) and FRESH / OVERLAP are that desk's rules. A box opts in by requiring
TAG (its "requires" list); only a job of such a box reaches these routes, with its own lease token."""

from __future__ import annotations

import base64
import json
import zlib
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Any

from pymongo import UpdateOne
from pymongo.errors import DuplicateKeyError

from . import queue as q
from .bodies import DisclosureReserve, DisclosureRow, DisclosureSave, DisclosureWindow

TAG = "disclosure-cache"  # the box asks for it in "requires"; a worker that can hand the index to a box offers it
FRESH = timedelta(hours=1)
OVERLAP = timedelta(minutes=20)
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


@lru_cache(maxsize=256)
def ensure(real_db) -> None:
    real_db.disclosure_rows.create_index([("key", 1), ("first", 1), ("last", 1)])


def timestamp(value: str) -> int:
    # MongoDB dates have millisecond precision. The desk's boundaries are microsecond precise.
    return (datetime.fromisoformat(value) - EPOCH) // timedelta(microseconds=1)


def iso(value: int) -> str:
    return (EPOCH + timedelta(microseconds=value)).isoformat()


def checked(db, job_id: str, owner: str, session=None) -> bool:
    return db.jobs.find_one(
        {"_id": job_id, "status": "CLAIMED", "lease.token_hash": owner,
         "lease.expires_at": {"$gt": q.now()}}, {"_id": 1}, session=session) is not None


def _ready(record: dict, window: DisclosureWindow, now: datetime):
    after, through = timestamp(window.after), timestamp(window.through)
    for span in record.get("spans", []):
        if span["start"] <= after and span["through"] >= through and now - span["saved"] < FRESH:
            return span
    return None


def _entry(db, window: DisclosureWindow, span: dict, session) -> dict:
    rows = db.disclosure_rows.find(
        {"key": window.key, "$or": [{"first": None}, {"first": {"$lte": timestamp(window.through)},
                                                      "last": {"$gt": timestamp(window.after)}}]},
        {"_id": 0, "row": 1}, session=session).sort([("first", 1), ("_id", 1)])
    return {**{k: span[k] for k in ("coverage", "gaps", "source_notes")}, "rows": [r["row"] for r in rows]}


def lookup(db, window: DisclosureWindow) -> dict:
    def read(session):
        record = db.disclosure_scans.find_one({"_id": window.key}, session=session) or {}
        span = _ready(record, window, q.now())
        reservation = record.get("reservation")
        busy = bool(reservation and not span and checked(db, reservation["job"], reservation["owner"], session))
        return {"entry": _entry(db, window, span, session) if span else None, "busy": busy}

    return q.in_txn(db, read)


def reserve(db, window: DisclosureReserve, job_id: str, owner: str) -> dict:
    try:
        db.disclosure_scans.update_one({"_id": window.key}, {"$setOnInsert": {"spans": []}}, upsert=True)
    except DuplicateKeyError:
        # Another worker just created the lock document. Both now contend on that document.
        pass

    def claim(session):
        now = q.now()
        if not checked(db, job_id, owner, session):
            raise q.QueueError(409, "LEASE_LOST", "ใบจองงานหมดอายุแล้ว")
        record = db.disclosure_scans.find_one({"_id": window.key}, session=session)
        if span := _ready(record, window, now):
            return {"status": "ready", "entry": _entry(db, window, span, session)}
        previous = record.get("reservation")
        request = window.model_dump(exclude={"resume"})
        if previous and checked(db, previous["job"], previous["owner"], session):
            if previous["owner"] == owner and previous["window"] == request:
                return {"status": "reserved", "scan_from": iso(previous["start"])}
            return {"status": "busy"}
        start = timestamp(window.start)
        if window.resume:
            through = timestamp(window.through)
            checkpoints = [s["through"] for s in record["spans"] if s["start"] <= start <= s["through"]]
            if checkpoints:
                start = max(start, min(max(checkpoints), through) - OVERLAP // timedelta(microseconds=1))
        db.disclosure_scans.update_one(
            {"_id": window.key}, {"$set": {"reservation": {
                "job": job_id, "owner": owner, "window": request, "start": start}}}, session=session)
        return {"status": "reserved", "scan_from": iso(start)}

    return q.in_txn(db, claim)


def _extend(spans: list[dict], span: dict) -> list[dict]:
    # Include only connected, certified spans. Gaps never become verified coverage.
    kept = []
    for old in sorted(spans, key=lambda x: x["start"]):
        if old["through"] < span["start"] or span["through"] < old["start"]:
            kept.append(old)
            continue
        span["start"] = min(span["start"], old["start"])
        span["through"] = max(span["through"], old["through"])
        for k in ("coverage", "source_notes"):
            span[k] = list(dict.fromkeys([*span[k], *old[k]]))[:250]
    return [*kept, span]


def _write_rows(db, key: str, rows, session) -> None:
    writes = []
    for item in rows:
        row = item.model_dump()
        row["from"], row["to"] = row.pop("first"), row.pop("last")
        first, last = (timestamp(item.first), timestamp(item.last)) if item.first is not None else (None, None)
        identity = q.sha(json.dumps([key, item.url, item.locator, first, last], ensure_ascii=False))
        writes.append(UpdateOne({"_id": identity}, {"$set": {"key": key, "first": first, "last": last, "row": row}},
                                upsert=True))
    if writes:
        db.disclosure_rows.bulk_write(writes, session=session)


def save(db, body: DisclosureSave, job_id: str, owner: str) -> dict:
    window = body.window
    digest = q.sha(body.model_dump_json())

    def publish(session):
        if not checked(db, job_id, owner, session):
            raise q.QueueError(409, "LEASE_LOST", "ใบจองงานหมดอายุแล้ว")
        record = db.disclosure_scans.find_one({"_id": window.key}, session=session) or {}
        prior = record.get("last_save") or {}
        if prior.get("owner") == owner and prior.get("digest") == digest:
            return {"entry": _entry(db, window, prior["span"], session)}
        claim = record.get("reservation") or {}
        if claim.get("owner") != owner or claim.get("window") != window.model_dump():
            raise q.QueueError(409, "DISCLOSURE_RESERVATION", "ช่วงนี้ไม่ได้จองไว้โดยงานนี้")
        start, end = claim["start"], timestamp(window.through)
        if any(row.first is not None and (timestamp(row.last) < start or timestamp(row.first) > end)
               for row in body.rows):
            raise q.QueueError(422, "DISCLOSURE_WINDOW", "พบประกาศนอกช่วงที่จองค้น")
        span: dict[str, Any] = {"start": start, "through": end, "saved": q.now(),
                                **body.model_dump(include={"coverage", "gaps", "source_notes"})}
        _write_rows(db, window.key, body.rows, session)
        spans = _extend(record["spans"], dict(span)) if body.complete else record["spans"]
        if body.complete:
            span = spans[-1]
        db.disclosure_scans.update_one(
            {"_id": window.key},
            {"$set": {"spans": spans, "last_save": {"owner": owner, "digest": digest, "span": span}},
             "$unset": {"reservation": ""}}, session=session)
        return {"entry": _entry(db, window, span, session)}

    return q.in_txn(db, publish)


def import_note(db, text: str, *, dry_run: bool = False) -> dict:
    """Seed pristine keys from the old index Note, preserving the original freshness dates."""
    book = json.loads(text or "{}")
    entries = []
    for key, record in book.items():
        entry = json.loads(zlib.decompress(base64.b64decode(record["body"], validate=True)))
        rows = [DisclosureRow(**{k: r[k] for k in ("issuer", "title", "locator", "url")},
                              first=r["from"], last=r["to"]) for r in entry["rows"]]
        if "checked" in record:
            checkpoint = record["checked"]
        else:
            checkpoint = record if not entry["gaps"] else None
        spans = []
        if checkpoint:
            start = checkpoint.get("start")
            if start is None:
                start = datetime.fromisoformat(checkpoint["through"]).replace(
                    hour=0, minute=0, second=0, microsecond=0).isoformat()
            window = DisclosureWindow(key=key, start=start, after=start, through=checkpoint["through"])
            spans.append({"start": timestamp(window.start), "through": timestamp(window.through),
                          "saved": datetime.fromisoformat(checkpoint["saved"]), "gaps": [],
                          "coverage": entry["coverage"], "source_notes": entry["source_notes"]})
        entries.append((key, spans, rows))

    if dry_run:
        return {"keys": len(entries), "rows": sum(len(rows) for _, _, rows in entries),
                "checked_spans": sum(len(spans) for _, spans, _ in entries)}

    ensure(db.real)
    imported = 0
    for key, spans, rows in entries:
        def seed(session):
            if db.disclosure_scans.find_one({"_id": key}, {"_id": 1}, session=session):
                return 0
            db.disclosure_scans.insert_one({"_id": key, "spans": spans}, session=session)
            _write_rows(db, key, rows, session)
            return len(rows)

        imported += q.in_txn(db, seed)
    return {"keys": len(entries), "rows": imported}
