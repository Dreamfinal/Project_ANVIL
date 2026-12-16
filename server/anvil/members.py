"""Team members (phase 7 item 2; design: docs/DESIGN-phase7.md section 4).

Someone on the team web asks for access ("ขอสิทธิ์รัน") with their name. They get:
  - a pairing code of 4 digits, shown on their web page and on their worker, that the owner checks with them
    (e.g. over LINE) before approving: a stranger who found the link cannot slip in
  - a member key (kept in their browser), useless until the owner approves
  - a one-time ticket their worker joins with instead of the join code (phase 7 item 4 puts it in the installer)
One approval lets both in: the person (web) and their machine (worker). Suspending stops both at once.

    members: {_id: "m_…", name, code, status: pending | approved | rejected | suspended, role: admin | edit | view,
              key_hash, ticket_hash, ticket_until, worker_id?, created_at, approved_at?, last_seen?}

A member key never counts as the owner: the owner's calls stay "this machine or X-Admin-Token" (api.require_admin).
Their AI tool has a key of its own (phase 7 item 189, "🧰 the AI tool's key" below), which goes with the member.
A member's machine only takes jobs of runs that member started (queue.claim; runs from the web come in phase 7 item 5).
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Any

from pymongo.database import Database

from . import queue as q

STATUSES = ("pending", "approved", "rejected", "suspended")
ROLES = {"admin": "แอดมิน (แก้ รัน และเลือกเครื่องที่รันได้)", "edit": "แก้และรันได้", "view": "ดูอย่างเดียว"}
# 🛡 แอดมิน (owner 28 Nov 2026: "ถ้าปรับเป็น admin คนๆนั้นจะได้สิทธิ์แบบ server คือสั่งรันเครื่องอื่นได้ (เอาแค่เรื่องรันพอ)" ·
# "ฉันจะกดจาก laptop แล้วเลือกเครื่องให้ไปรันบน Server แทน"): everything "edit" may, and ▶ รัน on the machines they
# pick (api /api/team/runs/on). Each right takes in the ones below it; only the owner sets a role (approve).
RANK = {"view": 0, "edit": 1, "admin": 2}
NEED_SAY = {"edit": "สิทธิ์ของคุณดูได้อย่างเดียว", "admin": "เลือกเครื่องที่รันได้เฉพาะแอดมิน · ขอหัวหน้าให้ปรับสิทธิ์เป็นแอดมินก่อน"}


def may(role: Any, need: str) -> bool:
    """The member's role takes in this right ("view" < "edit" < "admin"); an unknown role has none."""
    return RANK.get(str(role or ""), -1) >= RANK[need]
PENDING_HOURS = 24  # a request nobody answered goes away after this
TICKET_DAYS = 7  # a worker ticket not used by then no longer works
TICKETS_KEPT = 3  # the last installers downloaded that still work (until one of them is used)
MAX_PENDING = 20  # requests waiting at once (the request page is open to anyone who has the address)
ONLINE_SECONDS = 60  # the member's web page asks every ~20 s
SEEN_EVERY = 20  # s: a member's last_seen is written again only this old (queue.mark_seen says why, 28 Nov 2026)


def _seen(db: Database, m: dict[str, Any]) -> None:
    """The member was seen now (every team-web request asks, 1-2 a second per open page): written only when old."""
    if q.stale(m.get("last_seen"), SEEN_EVERY):
        q.quick(db.members).update_one({"_id": m["_id"]}, {"$set": {"last_seen": q.now()}})


class MemberError(q.QueueError):
    pass


def _clean_name(name: Any) -> str:
    n = " ".join(str(name or "").split())[:40]
    if not n:
        raise MemberError(422, "NAME_EMPTY", "ใส่ชื่อของคุณก่อน")
    return n


def _expire(db: Database) -> None:
    db.members.delete_many({"status": "pending", "created_at": {"$lt": q.now() - timedelta(hours=PENDING_HOURS)}})


def pending(db: Database) -> int:
    """How many wait for the owner's yes: what the board asks every 3 seconds (item 278: it asked for the whole list,
    which looks into every factory, and swept old requests away each time)."""
    return db.members.count_documents({"status": "pending", "guest": {"$ne": True},
                                       "created_at": {"$gte": q.now() - timedelta(hours=PENDING_HOURS)}})


def request(db: Database, name: Any) -> dict[str, Any]:
    """"ขอสิทธิ์รัน" from the team web: a pending request, its pairing code, the member key and the worker ticket."""
    _expire(db)
    if db.members.count_documents({"status": "pending"}) >= MAX_PENDING:
        raise MemberError(429, "TOO_MANY_REQUESTS", "มีคำขอรออนุมัติมากเกินไป บอกหัวหน้าให้ดูคำขอที่ค้างอยู่ก่อน")
    taken = {m["code"] for m in db.members.find({"status": "pending"}, {"code": 1})}
    code = next(c for c in iter(lambda: f"{secrets.randbelow(10000):04d}", None) if c not in taken)
    key, ticket = "mk_" + secrets.token_urlsafe(32), "mt_" + secrets.token_urlsafe(24)
    mid = q.new_id("m")
    t = q.now()
    db.members.insert_one({"_id": mid, "name": _clean_name(name), "code": code, "status": "pending", "role": "edit",
                           "key_hash": q.sha(key), "ticket_hash": q.sha(ticket), "ticket_until": t + timedelta(days=TICKET_DAYS),
                           "worker_id": None, "created_at": t, "last_seen": t})
    return {"member_id": mid, "code": code, "key": key, "ticket": ticket, "status": "pending"}


# ---------------------------------------------------------------- the view-only link (phase 7 item 76)
# Owner 13 Nov 2026: "ฉันส่งลิ้งให้คนอื่น ทีนี้คนอื่นอะ เขาแค่อยากดูโรงงาน แต่ไม่ได้อยากแก้ไขหรือรันอะไร มันควรมีโหมดดู
# อย่างเดียวนะ แบบที่ไม่ต้องลงทะเบียนอะ" · sees what a "ดูอย่างเดียว" member sees, every factory opened to the team.
# One member that is always "view", with no name to type, no code to check, no machine; its key is in the link. The
# owner copies it again any time (kept here), makes a new one (the old link stops at once) or turns it off.

GUEST_ID = "m_viewlink"
GUEST_NAME = "ผู้ชม (ลิงก์ดูอย่างเดียว)"


def view_link(db: Database, action: str = "get") -> dict[str, Any]:
    """Owner: "get" what is on, "new" a new link (the old one stops), "off" no link."""
    if action == "off":
        db.members.delete_one({"_id": GUEST_ID})
    elif action == "new":
        key, t = "mk_" + secrets.token_urlsafe(32), q.now()
        db.members.replace_one({"_id": GUEST_ID}, {
            "_id": GUEST_ID, "name": GUEST_NAME, "code": "", "status": "approved", "role": "view", "guest": True,
            "key_hash": q.sha(key), "link_key": key, "ticket_hash": None, "ticket_hashes": [], "worker_id": None,
            "created_at": t, "approved_at": t, "last_seen": None}, upsert=True)
    m = db.members.find_one({"_id": GUEST_ID})
    if not m:
        return {"on": False}
    return {"on": True, "key": m["link_key"], "created_at": m["created_at"].isoformat(),
            "last_seen": m["last_seen"].isoformat() if m.get("last_seen") else None}


def by_key(db: Database, key: str | None) -> dict[str, Any] | None:
    if not key or not key.startswith("mk_"):
        return None
    return db.members.find_one({"key_hash": q.sha(key)})


def me(db: Database, key: str | None) -> dict[str, Any]:
    """What the member's web page shows: still waiting, approved (and how much), refused, suspended."""
    m = by_key(db, key)
    if not m:
        raise MemberError(401, "MEMBER_UNKNOWN", "คำขอนี้ไม่มีแล้ว (หมดเวลาหรือหัวหน้าไม่รับ) ขอสิทธิ์ใหม่ได้")
    _seen(db, m)
    w = db.workers.find_one({"_id": m.get("worker_id")}, KIT_FIELDS) if m.get("worker_id") else None
    return {"member_id": m["_id"], "name": m["name"], "code": m["code"], "status": m["status"], "role": m.get("role"),
            "role_label": ROLES.get(m.get("role") or "", ""), **({"guest": True} if m.get("guest") else {}),
            "worker": {"name": w["name"], "online": _online(w.get("last_seen"), 20), **_kit(w)} if w else None,
            **({} if m.get("guest") else {"tool": tool_state(m)})}


# what the team web and the machines tab show about a member's Worker files (phase 7 item 130)
KIT_FIELDS = {"name": 1, "last_seen": 1, "tags": 1, "slots": 1, "member": 1, "kit": 1, "update_asked": 1}


def _kit(w: dict[str, Any]) -> dict[str, Any]:
    from .installer import kit_version
    current = kit_version()
    return {"kit": q.kit_state(w, current) or "current", "updating": q.updating(w, current)}


def check(db: Database, key: str | None, need: str = "view") -> dict[str, Any]:
    """Every member request: an approved member, with "edit" when the call changes something, "admin" when it
    runs on machines picked (may)."""
    m = by_key(db, key)
    if not m:
        raise MemberError(401, "MEMBER_UNKNOWN", "ต้องขอสิทธิ์จากหัวหน้าก่อน")
    if m["status"] == "pending":
        raise MemberError(403, "MEMBER_PENDING", "รอหัวหน้าอนุมัติ")
    if m["status"] != "approved":
        raise MemberError(403, "MEMBER_SUSPENDED" if m["status"] == "suspended" else "MEMBER_REJECTED",
                          "หัวหน้าระงับสิทธิ์ของคุณแล้ว" if m["status"] == "suspended" else "หัวหน้าไม่รับคำขอนี้")
    if not may(m.get("role"), need):
        raise MemberError(403, "MEMBER_VIEW_ONLY" if need == "edit" else "MEMBER_NOT_ADMIN", NEED_SAY.get(need, "สิทธิ์ของคุณไม่พอ"))
    _seen(db, m)
    return m


def check_machines(db: Database, ids: list[str]) -> None:
    """🛡 The machines a แอดมิน picked: every one is on the machines tab and approved (one revoked, removed or still
    waiting is refused by name, never left for no machine to take). The owner's own runs do not ask this."""
    found = {w["_id"]: w for w in db.workers.find({"_id": {"$in": list(ids)}}, {"name": 1, "approved": 1, "revoked": 1})}
    for wid in ids:
        w = found.get(wid)
        if not w or w.get("revoked"):
            raise MemberError(422, "NO_SUCH_MACHINE", f"ไม่พบเครื่อง {wid} (ถูกถอนสิทธิ์หรือลบไปแล้ว) · เปิดหน้าต่างรันใหม่แล้วเลือกเครื่องอีกครั้ง")
        if not w.get("approved"):
            raise MemberError(422, "MACHINE_NOT_APPROVED", f"เครื่อง {w['name']} ยังไม่ได้รับอนุมัติจากหัวหน้า")


def worker_ticket(db: Database, ticket: str | None) -> dict[str, Any]:
    """A worker joining with a member's ticket (instead of the join code): the member it belongs to."""
    if not ticket or not ticket.startswith("mt_"):
        raise MemberError(403, "TICKET_BAD", "ตั๋วเครื่องรับงานไม่ถูกต้อง")
    h = q.sha(ticket)
    # the newest ticket, or one of the last few installers downloaded and not used yet (10 Nov 2026: Big pressed
    # "⬇ ติดตั้ง" twice and opened the first file, whose ticket the second press had cancelled)
    m = db.members.find_one({"$or": [{"ticket_hash": h}, {"ticket_hashes": h}]})
    if not m:
        raise MemberError(403, "TICKET_BAD", "ตั๋วเครื่องรับงานไม่ถูกต้อง หรือใช้ไปแล้ว")
    if m["status"] not in ("pending", "approved"):
        raise MemberError(403, "TICKET_BAD", "คำขอนี้ถูกปฏิเสธหรือระงับแล้ว")
    if m.get("ticket_until") and q.now() > m["ticket_until"]:
        raise MemberError(403, "TICKET_OLD", "ตั๋วเครื่องรับงานหมดอายุแล้ว ขอสิทธิ์ใหม่จากเว็บทีม")
    return m


def new_ticket(db: Database, key: str | None) -> tuple[dict[str, Any], str]:
    """A fresh one-time worker ticket for the member's installer (phase 7 item 4). The last few installers
    downloaded keep working until one of them is used (then none does); a machine joining takes the place of the
    member's old machine."""
    m = by_key(db, key)
    if not m:
        raise MemberError(401, "MEMBER_UNKNOWN", "คำขอนี้ไม่มีแล้ว ขอสิทธิ์ใหม่ได้")
    if m.get("guest"):
        raise MemberError(403, "MEMBER_VIEW_ONLY", "ลิงก์ดูอย่างเดียวติดตั้งเครื่องรับงานไม่ได้ · ขอสิทธิ์จากหัวหน้าก่อน")
    if m["status"] not in ("pending", "approved"):
        raise MemberError(403, "MEMBER_SUSPENDED" if m["status"] == "suspended" else "MEMBER_REJECTED",
                          "หัวหน้าระงับสิทธิ์ของคุณแล้ว" if m["status"] == "suspended" else "หัวหน้าไม่รับคำขอนี้")
    ticket = "mt_" + secrets.token_urlsafe(24)
    db.members.update_one({"_id": m["_id"]}, {"$set": {"ticket_hash": q.sha(ticket),
                                                       "ticket_until": q.now() + timedelta(days=TICKET_DAYS)},
                                              "$push": {"ticket_hashes": {"$each": [q.sha(ticket)], "$slice": -TICKETS_KEPT}}})
    return m, ticket


def join_worker(db: Database, ticket: str | None, name: str, tags: list[str], slots: int) -> dict[str, Any]:
    """Register the member's machine. It waits with the member; when the member is approved already, it is in."""
    m = worker_ticket(db, ticket)
    h = q.sha(ticket or "")
    r = db.members.find_one_and_update({"_id": m["_id"], "$or": [{"ticket_hash": h}, {"ticket_hashes": h}]},
                                       {"$set": {"ticket_hash": None, "ticket_hashes": []}})  # one machine: every ticket is used up
    if not r:
        raise MemberError(403, "TICKET_BAD", "ตั๋วนี้ใช้ไปแล้ว")
    out = q.register_worker(db, f"{name} ({m['name']})"[:80], tags, slots, approved=m["status"] == "approved")
    db.workers.update_one({"_id": out["worker_id"]}, {"$set": {"member": m["_id"], "member_name": m["name"]}})
    if m.get("worker_id"):
        q.revoke_worker(db, m["worker_id"])  # cannot happen with one ticket, but never two machines on one member
    db.members.update_one({"_id": m["_id"]}, {"$set": {"worker_id": out["worker_id"]}})
    return {**out, "code": m["code"], "member": m["name"]}


# ---------------------------------------------------------------- 🧰 the AI tool's key (phase 7 item 189)
# Owner 21 Nov 2026: the team's Claude / Codex edit factories through a tool (MCP) from a zip, not by dragging the
# screen ("มันทำงานผิด และช้ามาก"); the key "ใช้ได้เลย เขาเป็นสมาชิคอยู่แล้ว" (no approval of its own).
# A member asks for a one-time tool ticket (the zip carries it), the tool trades it for a tool key once. A tool key:
#   - is its own kind ("ak_", header X-Anvil-Tool-Key): no member route, no worker route takes it, and it is never
#     the owner, even from this machine (api.require_tool does not look at where the call comes from)
#   - goes with the member: suspended / refused / taken off = it stops at once · "edit" is asked on every change,
#     so a member put back to "ดูอย่างเดียว" cannot send a change prepared before
#   - its own tickets, apart from the worker's (Codex 21 Nov 2026: the worker's ticket is the worker's join)
#     members.tool_tickets: [{hash, until}] (the last TICKETS_KEPT) · members.tool_keys: [{id, hash, created_at,
#     last_seen, version}]

def new_tool_ticket(db: Database, member: dict[str, Any]) -> str:
    """A fresh one-time ticket for the member's AI tool (the member already checked by require_member)."""
    if member.get("guest"):
        raise MemberError(403, "MEMBER_VIEW_ONLY", "ลิงก์ดูอย่างเดียวใช้เครื่องมือ AI ไม่ได้ · ขอเข้าทีมจากหัวหน้าก่อน")
    ticket = "at_" + secrets.token_urlsafe(24)
    db.members.update_one({"_id": member["_id"]}, {"$push": {"tool_tickets": {
        "$each": [{"hash": q.sha(ticket), "until": q.now() + timedelta(days=TICKET_DAYS)}], "$slice": -TICKETS_KEPT}}})
    return ticket


def join_tool(db: Database, ticket: str) -> dict[str, Any]:
    """The tool trades its ticket for its key (once: the ticket is used up)."""
    if not ticket.startswith("at_"):
        raise MemberError(403, "TOOL_TICKET_BAD", "ตั๋วเครื่องมือ AI ไม่ถูกต้อง · โหลดชุดใหม่จากเว็บทีม")
    h, t = q.sha(ticket), q.now()
    m = db.members.find_one_and_update(
        {"tool_tickets": {"$elemMatch": {"hash": h, "until": {"$gt": t}}}, "status": "approved", "guest": {"$ne": True}},
        {"$pull": {"tool_tickets": {"hash": h}}})
    if not m:
        raise MemberError(403, "TOOL_TICKET_BAD", "ตั๋วเครื่องมือ AI ใช้ไปแล้ว หมดอายุ หรือสมาชิกถูกระงับ · โหลดชุดใหม่จากเว็บทีม")
    key, kid = "ak_" + secrets.token_urlsafe(32), q.new_id("tk")
    db.members.update_one({"_id": m["_id"]}, {"$push": {"tool_keys": {"id": kid, "hash": q.sha(key), "created_at": t,
                                                                      "last_seen": None, "version": None}}})
    return {"key": key, "key_id": kid, "member": m["name"], "member_id": m["_id"]}


def drop_tool_ticket(db: Database, member: dict[str, Any], ticket: str) -> bool:
    """A ticket of this member taken back unused (the installer kept this machine's key): another member's ticket
    is never touched, whoever sends it."""
    r = db.members.update_one({"_id": member["_id"], "tool_tickets.hash": q.sha(ticket)},
                              {"$pull": {"tool_tickets": {"hash": q.sha(ticket)}}})
    return bool(r.modified_count)


TOOL_RECENT_DAYS = 30  # Codex 22 Nov 2026: the bar counts the machines used in the last 30 days


def tool_state(m: dict[str, Any]) -> dict[str, Any]:
    """The member's AI tool, machine by machine (item 189 step 5ข · a member may have two machines, so their
    highest version would hide an old one): each key's version and when it was last used, never its hash.
    old = a key used in the last 30 days said a version below the latest ("มีเครื่องที่ใช้ใน 30 วันที่ผ่านมายังเป็นรุ่น
    เก่า") · a machine back after longer says its version on its first call, and the bar follows that."""
    from .toolchange import TOOL_LATEST, is_old
    since = q.now() - timedelta(days=TOOL_RECENT_DAYS)
    keys, old = [], False
    for k in m.get("tool_keys") or []:
        v, seen = k.get("version"), k.get("last_seen")
        behind = bool(v) and is_old(v)
        old = old or (behind and seen is not None and seen >= since)
        keys.append({"id": k["id"], "version": v, "old": behind, "last_seen": seen.isoformat() if seen else None,
                     "created_at": k["created_at"].isoformat() if k.get("created_at") else None})
    return {"latest": TOOL_LATEST, "old": old, "keys": keys}


def drop_tool_key(db: Database, key: str) -> str:
    """The tool takes its own key back (item 189 step 5, Codex: "ถอนเฉพาะกุญแจของการติดตั้งนี้"): only the key that
    calls, so the member's other machines go on · after the installer checked a new key works, or on uninstall."""
    h = q.sha(key)
    m = db.members.find_one_and_update({"tool_keys.hash": h}, {"$pull": {"tool_keys": {"hash": h}}},
                                       projection={"tool_keys": 1})
    return next((k["id"] for k in (m or {}).get("tool_keys") or [] if k.get("hash") == h), "")


def check_tool(db: Database, key: str | None, need: str, version: str) -> dict[str, Any]:
    """Every call of the AI tool: an approved member (with "edit" for a change) and which of their keys it is."""
    if not key or not key.startswith("ak_"):
        raise MemberError(401, "TOOL_KEY_UNKNOWN", "เครื่องมือ AI ยังไม่ได้ติดตั้งกุญแจ · ติดตั้งจากชุดที่โหลดจากเว็บทีม")
    h = q.sha(key)
    m = db.members.find_one({"tool_keys.hash": h})
    if not m:
        raise MemberError(401, "TOOL_KEY_UNKNOWN", "กุญแจเครื่องมือ AI นี้ใช้ไม่ได้แล้ว · โหลดชุดใหม่จากเว็บทีม")
    if m.get("guest") or m["status"] != "approved":
        raise MemberError(403, "MEMBER_SUSPENDED", "หัวหน้าระงับสิทธิ์ของคุณแล้ว เครื่องมือ AI ใช้ไม่ได้")
    if not may(m.get("role"), need):
        raise MemberError(403, "MEMBER_VIEW_ONLY", "สิทธิ์ของคุณดูได้อย่างเดียว เครื่องมือ AI แก้ไม่ได้")
    k = next((k for k in m.get("tool_keys") or [] if k.get("hash") == h), {})
    if k.get("version") != version or q.stale(k.get("last_seen"), SEEN_EVERY):
        t = q.now()
        q.quick(db.members).update_one({"_id": m["_id"], "tool_keys.hash": h},
                                       {"$set": {"last_seen": t, "tool_keys.$.last_seen": t, "tool_keys.$.version": version}})
    return m


def _online(seen, seconds: int = ONLINE_SECONDS) -> bool:
    return bool(seen and (q.now() - seen).total_seconds() < seconds)


def _get(db: Database, mid: str) -> dict[str, Any]:
    m = db.members.find_one({"_id": mid})
    if not m:
        raise MemberError(404, "MEMBER_NOT_FOUND", "ไม่พบสมาชิกนี้")
    return m


def approve(db: Database, mid: str, role: str) -> dict[str, Any]:
    """Owner: let the person and their machine in (also gives back access that was suspended). The role is said
    every time: a role left out or mistyped is refused, never taken as "edit" (phase 7 item 124)."""
    if role not in ROLES:
        raise MemberError(422, "BAD_ROLE", f"สิทธิ์ต้องเป็น {' หรือ '.join(ROLES)}")
    m = _get(db, mid)
    if m.get("guest") and role != "view":
        raise MemberError(422, "BAD_ROLE", "ลิงก์ดูอย่างเดียวเป็นได้แค่ดูอย่างเดียว")
    if m["status"] == "rejected":
        raise MemberError(409, "MEMBER_REJECTED", "คำขอนี้ถูกปฏิเสธไปแล้ว ให้ขอใหม่")
    db.members.update_one({"_id": mid}, {"$set": {"status": "approved", "role": role, "approved_at": q.now()}})
    if m.get("worker_id") and db.workers.find_one({"_id": m["worker_id"]}, {"_id": 1}):
        q.approve_worker(db, m["worker_id"])
    return {"member_id": mid, "status": "approved", "role": role}


def set_role(db: Database, mid: str, role: str) -> dict[str, Any]:
    """🛡 Owner: the right of someone let in, changed on the machines tab (แอดมิน ↔ แก้และรันได้ ↔ ดูอย่างเดียว). Only
    the role: their machine stays as it is (approve would give back a machine the owner took away). A request
    still waiting is approved with its role instead."""
    if role not in ROLES:
        raise MemberError(422, "BAD_ROLE", f"สิทธิ์ต้องเป็น {' หรือ '.join(ROLES)}")
    m = _get(db, mid)
    if m.get("guest"):
        raise MemberError(422, "BAD_ROLE", "ลิงก์ดูอย่างเดียวเป็นได้แค่ดูอย่างเดียว")
    if m["status"] not in ("approved", "suspended"):
        raise MemberError(409, "MEMBER_NOT_IN", "คนนี้ยังไม่ได้อยู่ในทีม · อนุมัติพร้อมเลือกสิทธิ์แทน")
    db.members.update_one({"_id": mid}, {"$set": {"role": role}})
    return {"member_id": mid, "role": role}


def reject(db: Database, mid: str) -> dict[str, Any]:
    """Owner: not this one (a stranger, a wrong code). The request goes away; its machine too."""
    m = _get(db, mid)
    if m["status"] == "approved":
        raise MemberError(409, "MEMBER_APPROVED", "สมาชิกนี้อนุมัติไปแล้ว ใช้ระงับสิทธิ์แทน")
    if m.get("worker_id") and db.workers.find_one({"_id": m["worker_id"]}, {"_id": 1}):
        q.revoke_worker(db, m["worker_id"])  # the machine is told and stops
    db.members.update_one({"_id": mid}, {"$set": {"status": "rejected", "ticket_hash": None, "ticket_hashes": [], "rejected_at": q.now()}})
    return {"member_id": mid, "status": "rejected"}


def suspend(db: Database, mid: str) -> dict[str, Any]:
    """Owner: at once, the member's web key and machine key stop working; jobs their machine holds go back."""
    m = _get(db, mid)
    db.members.update_one({"_id": mid}, {"$set": {"status": "suspended", "suspended_at": q.now()}})
    returned = 0
    if m.get("worker_id") and db.workers.find_one({"_id": m["worker_id"]}, {"_id": 1}):
        returned = q.revoke_worker(db, m["worker_id"])["returned_jobs"]
    return {"member_id": mid, "status": "suspended", "returned_jobs": returned}


def open_runs(db: Database, mid: str) -> list[tuple[Any, str]]:
    """The runs this member started that are not finished (a job still READY, CLAIMED or HELD), in every factory,
    as (factory, run_id)."""
    from . import store
    return [(f, rid) for f in store.all_factories(db)
            for rid in f.jobs.distinct("run_id", {"member": mid, "status": {"$in": q.BUSY}})]


def remove(db: Database, mid: str) -> dict[str, Any]:
    """Owner: off the list (a suspended or refused member). Asking again makes a new request.
    Their runs not finished are cancelled first (phase 7 item 161): only their own machine takes those jobs
    (queue._may_take), and that machine goes with them, so the runs would wait for ever and keep the factory from
    being deleted or renamed (19 Nov 2026: "โรงงานหาข่าว-Demo" could not be deleted for a run Big started on 10 Nov).
    Suspending does not cancel them: access can be given back, and the runs go on then."""
    m = _get(db, mid)
    if m["status"] in ("approved", "pending"):
        raise MemberError(409, "MEMBER_ACTIVE", "ระงับสิทธิ์หรือไม่รับคำขอก่อน แล้วค่อยลบ")
    runs = open_runs(db, mid)
    for f, rid in runs:
        q.cancel_run(f, rid)
    db.members.delete_one({"_id": mid})
    return {"member_id": mid, "removed": True, "cancelled_runs": len(runs)}


def listing(db: Database) -> list[dict[str, Any]]:
    """Machines tab: requests waiting (newest first), then members."""
    _expire(db)
    out = []
    order = {"pending": 0, "approved": 1, "suspended": 2, "rejected": 3}
    docs = sorted(db.members.find({"status": {"$ne": "rejected"}, "guest": {"$ne": True}}),  # the view link: its own place
                  key=lambda m: (order.get(m["status"], 9), -m["created_at"].timestamp()))
    wids = [m["worker_id"] for m in docs if m.get("worker_id")]
    ws = {w["_id"]: w for w in db.workers.find({"_id": {"$in": wids}}, KIT_FIELDS)}
    # the runs each member started from the team web (phase 7 item 5), newest first: the owner can look at them
    from . import store
    runs: dict[str, list[dict[str, Any]]] = {}
    unfinished: dict[str, int] = {}  # runs not finished, cancelled when the member is taken off (remove)
    mids = [m["_id"] for m in docs if m["status"] != "pending"]
    if mids:
        for f in store.all_factories(db):
            theirs = list(f.runs.find({"member": {"$in": mids}}, {"name": 1, "member": 1, "created_at": 1, "cancelled": 1}).sort("created_at", -1).limit(30))
            for r in theirs:
                runs.setdefault(r["member"], []).append(r)
            if theirs:  # a factory none of them ran in has none of their jobs
                for g in f.jobs.aggregate([{"$match": {"member": {"$in": mids}, "status": {"$in": q.BUSY}}},
                                           {"$group": {"_id": "$member", "runs": {"$addToSet": "$run_id"}}}]):
                    unfinished[g["_id"]] = unfinished.get(g["_id"], 0) + len(g["runs"])
    for m in docs:
        w = ws.get(m.get("worker_id"))
        mine = sorted(runs.get(m["_id"], []), key=lambda r: r["created_at"], reverse=True)[:3]
        out.append({"member_id": m["_id"], "name": m["name"], "code": m["code"], "status": m["status"],
                    "role": m.get("role"), "created_at": m["created_at"].isoformat(),
                    "approved_at": m["approved_at"].isoformat() if m.get("approved_at") else None,
                    "last_seen": m["last_seen"].isoformat() if m.get("last_seen") else None,
                    "online": _online(m.get("last_seen")),
                    "worker": {"worker_id": w["_id"], "name": w["name"], "online": _online(w.get("last_seen"), 20),
                               "slots": w.get("slots", 1),
                               "tools": [t for t in w.get("tags") or [] if t in ("codex", "claude")], **_kit(w)} if w else None,
                    "runs": [{"run_id": r["_id"], "name": r.get("name"), "created_at": r["created_at"].isoformat(),
                              "cancelled": bool(r.get("cancelled"))} for r in mine],
                    "open_runs": unfinished.get(m["_id"], 0), "tool": tool_state(m)})
    return out
