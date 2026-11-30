"""🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237): a lasting link anyone who has it may open, to read what sits in
one store now. A piece that comes into the store shows in the same link at once; one deleted or let out is gone.

Owner, 30 Nov 2026: "ที่ฉันต้องหารคือส่งลิ้งให้ทีมแล้วทีมเข้ามาดูได้เลย ส่วนข่าวเราก็ยิงใส่เรื่อยๆ สะสมไปเรื่อยๆ ไม่ต้องรอมาคอยรวม"
· who may open it: "ใครมีลิงก์ก็เปิดได้".

- one link per store, kept in the central database (`read_links`) by the factory's key, so a renamed factory keeps
  its links; the secret in the link is the only thing that opens it (a new secret = the old link is dead at once)
- read only: the list of pieces in the store and the files of those pieces, nothing else of the factory or the
  file store (a file that is in the store no more is "not found")
- the page people see: a .html file of the factory's own the owner picked (it reads the list and the files with
  fetch), or the plain list of files ANVIL has (read_plain.html). ANVIL knows nothing of what the files are.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pymongo.database import Database

from . import blobs
from . import queue as q
from . import stock
from . import store

COL = "read_links"
PLAIN_PAGE = Path(__file__).with_name("read_plain.html")
MAX_PAGE = 5 * 1024 * 1024  # a page is code and layout; the files come by fetch
# the page may talk to this Server only, load nothing from elsewhere, and is never put inside another site's page
PAGE_CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data: blob:; "
            "font-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def _c(db: Database):
    return store.central(db)[COL]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _factory(db: Database, flow: str) -> store.FactoryDB:
    f = store.for_flow(db, flow, create=False)
    if f is None:
        raise q.QueueError(404, "NO_FACTORY", f"ไม่พบโรงงาน {flow} (ยังไม่เคยเผยแพร่)")
    return f


def _store_label(f: store.FactoryDB, gate: str) -> str:
    """The store's name on the canvas; refused when the newest version has no such 📥 กล่องเก็บของ."""
    v = stock._latest(f)
    g = ((v or {}).get("compiled") or {}).get("gates", {}).get(gate)
    if not g or g.get("type") != "store":
        raise q.QueueError(422, "NOT_A_STORE", "ลิงก์อ่านทำได้เฉพาะกล่องเก็บของ (ในผังที่เผยแพร่ล่าสุด)")
    return g.get("label") or gate


def _link(db: Database, f: store.FactoryDB, gate: str) -> dict[str, Any]:
    doc = _c(db).find_one({"key": f.key, "gate": gate})
    if not doc:
        raise q.QueueError(404, "NO_READ_LINK", "กล่องนี้ยังไม่มีลิงก์อ่าน")
    return doc


def _shown(doc: dict[str, Any]) -> dict[str, Any]:
    return {"gate": doc["gate"], "secret": doc["_id"], "page": doc.get("page"), "made_at": doc.get("made_at")}


def listing(db: Database, flow: str) -> dict[str, Any]:
    """The links of this factory, and the address people outside open them at (the team's fixed one)."""
    from .discovery import PRIMARY_URL
    f = store.for_flow(db, flow, create=False)
    links = [] if f is None else [_shown(d) for d in _c(db).find({"key": f.key}).sort("made_at", 1)]
    return {"base": PRIMARY_URL.rstrip("/") + "/read/", "links": links}


def make(db: Database, flow: str, gate: str) -> dict[str, Any]:
    """A new link of this store (one per store: a second one is refused, "เปลี่ยนรหัส" makes a new secret)."""
    f = _factory(db, flow)
    _store_label(f, gate)
    if _c(db).find_one({"key": f.key, "gate": gate}, {"_id": 1}):
        raise q.QueueError(409, "READ_LINK_EXISTS", "กล่องนี้มีลิงก์อ่านอยู่แล้ว · อยากได้ลิงก์ใหม่ กด เปลี่ยนรหัส")
    doc = {"_id": secrets.token_urlsafe(18), "key": f.key, "gate": gate, "page": None, "made_at": _now()}
    _c(db).insert_one(doc)
    return _shown(doc)


def renew(db: Database, flow: str, gate: str) -> dict[str, Any]:
    """A new secret: the old link opens nothing from now on, the page picked stays."""
    old = _link(db, _factory(db, flow), gate)
    doc = {**old, "_id": secrets.token_urlsafe(18), "made_at": _now()}
    _c(db).insert_one(doc)
    _c(db).delete_one({"_id": old["_id"]})
    return _shown(doc)


def set_page(db: Database, flow: str, gate: str, sha: str, name: str) -> dict[str, Any]:
    """The factory's own .html as the page of this link (uploaded first with PUT /api/blobs/<sha256>)."""
    doc = _link(db, _factory(db, flow), gate)
    if not name.lower().endswith((".html", ".htm")):
        raise q.QueueError(422, "PAGE_NOT_HTML", "หน้าอ่านต้องเป็นไฟล์ .html")
    if sha not in blobs.have(db, [sha]):
        raise q.QueueError(422, "BLOB_MISSING", "ยังไม่ได้อัปโหลดไฟล์หน้าอ่านขึ้น Server")
    page = {"name": name, "sha256": sha}
    _c(db).update_one({"_id": doc["_id"]}, {"$set": {"page": page}})
    return _shown({**doc, "page": page})


def plain_page(db: Database, flow: str, gate: str) -> dict[str, Any]:
    """Back to ANVIL's plain list of files."""
    doc = _link(db, _factory(db, flow), gate)
    _c(db).update_one({"_id": doc["_id"]}, {"$set": {"page": None}})
    return _shown({**doc, "page": None})


def close(db: Database, flow: str, gate: str) -> dict[str, Any]:
    doc = _link(db, _factory(db, flow), gate)
    _c(db).delete_one({"_id": doc["_id"]})
    return {"closed": True}


# ---------------------------------------------------------------- what the link opens (anyone with it)

def _open(db: Database, secret: str) -> tuple[dict[str, Any], store.FactoryDB]:
    doc = _c(db).find_one({"_id": secret}) if 10 <= len(secret) <= 64 else None
    f = store.by_key(db, doc["key"]) if doc else None
    if f is None:
        raise q.QueueError(404, "NO_READ_LINK", "ไม่พบลิงก์นี้ (อาจถูกปิดหรือเปลี่ยนรหัสแล้ว)")
    return doc, f


def page(db: Database, secret: str) -> bytes:
    doc, _ = _open(db, secret)
    if not doc.get("page"):
        return PLAIN_PAGE.read_bytes()
    try:
        return blobs.read(db, doc["page"]["sha256"])
    except blobs.Missing:
        raise q.QueueError(404, "PAGE_MISSING", "ไฟล์หน้าอ่านของลิงก์นี้ไม่อยู่ในคลังแล้ว") from None


def pieces(db: Database, secret: str) -> dict[str, Any]:
    doc, f = _open(db, secret)
    try:
        label = _store_label(f, doc["gate"])
    except q.QueueError:
        raise q.QueueError(404, "NO_READ_LINK", "กล่องของลิงก์นี้ไม่อยู่ในผังแล้ว") from None
    kept = stock.kept_at(f, doc["gate"]) or []
    return {"factory": f.flow, "store": label, "pieces": [{**p, "at": p["at"].isoformat() if p["at"] else None} for p in kept],
            "more": len(kept) >= stock.MAX_READ}


def file(db: Database, secret: str, sha: str) -> bytes:
    """A file of a piece in the store now (only those)."""
    doc, f = _open(db, secret)
    if not any(it["sha256"] == sha for p in stock.kept_at(f, doc["gate"]) or [] for it in p["items"]):
        raise q.QueueError(404, "NOT_IN_STORE", "ไฟล์นี้ไม่อยู่ในกล่องของลิงก์นี้")
    try:
        return blobs.read(db, sha)
    except blobs.Missing:
        raise q.QueueError(404, "NOT_IN_STORE", "ไฟล์นี้ไม่อยู่ในคลังแล้ว") from None
