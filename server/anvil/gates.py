"""Gates: small parts that run on the server (no worker, no AI) and decide when pieces move on.

Every function here runs inside the caller's transaction (session `s`), so a gate holding, releasing or
dropping a piece is committed together with the delivery that caused it.

Held pieces live in `gate_held`:   {_id, run_id|None, flow, gate, kind, trace?, traces[], ports{port:[pkt]}, items[pkt]}
                                   (kind "paste" = a story at a 📝 วางคำตอบ, chatbox.paste_arrive)
Timers live in `gate_timers`:      {_id, run_id, gate, trace, packet, due_at}
"First wins" marks in `gate_seen`: {_id}
Valve switches in `gate_controls`: {_id: "<flow>:<gate>", open}
Clock schedules in `flow_schedules`: {_id: flow, version_id, active, next: {gate: due_at}}
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo import ReturnDocument
from pymongo.database import Database

from . import queue as q, store


def _piece(pkt: dict[str, Any], leg: str | None = None) -> dict[str, Any]:
    pc = {"items": pkt.get("items") or [], "data": pkt.get("data"), "trace": pkt["trace"],
          "hops": pkt.get("hops") or {}, "origin": pkt.get("origin")}
    if leg:
        pc["leg"] = leg  # the AND leg it came in on: the next box gets a folder with this name
    return pc


def _leg_names(compiled: dict[str, Any], gid: str) -> dict[str, str]:
    return {p["id"]: p["name"] for p in compiled["gates"][gid]["inputs"]}


def _pkts(db: Database, s, ids: list[str]) -> list[dict[str, Any]]:
    by = {p["_id"]: p for p in db.packets.find({"_id": {"$in": ids}}, session=s)}
    return [by[i] for i in ids if i in by]


def _flow_name(db: Database, s, run: dict[str, Any]) -> str:
    if run.get("name"):
        return run["name"]
    r = db.runs.find_one({"_id": run["_id"]}, {"name": 1}, session=s)
    return (r or {}).get("name") or ""


def _drop(db: Database, s, pkt: dict[str, Any], reason: str) -> None:
    db.packets.update_one({"_id": pkt["_id"]}, {"$set": {"dropped": True, "drop_reason": reason}}, session=s)


# --------------------------------------------------------------------------- arrival

def gate_receive(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, port: str,
                 pkt: dict[str, Any]) -> None:
    if run.get("cancelled"):
        return
    g = compiled["gates"][gid]
    t, cfg = g["type"], g["config"]
    trace = pkt["trace"]

    if t == "or":
        q.send(db, s, run, compiled, gid, "out", [_piece(pkt)])

    elif t == "xor":
        key = f"x:{run['_id']}:{gid}:{trace}"
        if db.gate_seen.find_one({"_id": key}, session=s):
            _drop(db, s, pkt, "XOR_LATE")
        else:
            db.gate_seen.insert_one({"_id": key, "run_id": run["_id"], "at": q.now()}, session=s)
            q.send(db, s, run, compiled, gid, "out", [_piece(pkt)])

    elif t == "and":
        key = f"a:{run['_id']}:{gid}:{trace}"
        doc = db.gate_held.find_one_and_update(
            {"_id": key}, {"$push": {f"ports.{port}": pkt["_id"]},
                           "$set": {"updated_at": q.now()},
                           "$setOnInsert": {"run_id": run["_id"], "gate": gid, "kind": "and_" + cfg.get("mode", "pair"),
                                            "trace": trace, "traces": [trace]}},
            upsert=True, return_document=ReturnDocument.AFTER, session=s)
        if cfg.get("mode", "pair") == "pair":
            _and_pair_fire(db, s, run, compiled, gid, doc)
        elif not q.sweep_soon(db, s, run, compiled, [trace]):  # once the rest of this send has arrived too
            sweep(db, s, run, compiled, [trace])

    elif t == "buffer":
        scope_key = run["_id"] if cfg.get("scope", "run") == "run" else "flow:" + _flow_name(db, s, run)
        key = f"b:{scope_key}:{gid}"
        if port == "release":
            _drop(db, s, pkt, "RELEASE_SIGNAL")
            doc = db.gate_held.find_one({"_id": key}, session=s)
            if doc and doc.get("items"):
                _buffer_release(db, s, run, compiled, gid, doc, len(doc["items"]))
            return
        doc = db.gate_held.find_one_and_update(
            {"_id": key}, {"$push": {"items": pkt["_id"], "traces": trace, "runs": run["_id"]}, "$set": {"updated_at": q.now()},
                           "$setOnInsert": {"run_id": run["_id"] if cfg.get("scope", "run") == "run" else None,
                                            "flow": _flow_name(db, s, run), "gate": gid, "kind": "buffer"}},
            upsert=True, return_document=ReturnDocument.AFTER, session=s)
        size = int(cfg["size"])
        while doc and len(doc.get("items") or []) >= size:
            doc = _buffer_release(db, s, run, compiled, gid, doc, size)

    elif t == "filter":
        # a value not sent with the piece is looked for in its .json file too (phase 7 item 43)
        def json_fields() -> dict[str, Any]:
            from . import store
            from .memory import Piece
            p = Piece(store.central(db), pkt)
            p._json_fields()
            return p.values
        out = "pass" if matches(pkt.get("data"), cfg, json_fields) else "fail"
        q.send(db, s, run, compiled, gid, out, [_piece(pkt)])

    elif t == "switch":
        # phase 7 item 242, ⑂ แยกทาง: the way named after the piece's value; anything else leaves by "other"
        way = switch_way(db, pkt, cfg["field"].strip(), compiled["gates"][gid]["outputs"])
        q.send(db, s, run, compiled, gid, way, [_piece(pkt)])

    elif t == "valve":
        if valve_open(db, s, _flow_name(db, s, run), gid, cfg):
            q.send(db, s, run, compiled, gid, "out", [_piece(pkt)])
        else:
            # shut: nothing waits in front of a valve (owner 11 Nov 2026: "วาว์ล จะไม่มีของมากองอีก"). Pipes into a
            # closed valve are skipped when pieces are sent (queue.open_routes); one that still got here (taken from
            # the stock, or the valve shut a moment ago) stays at the node before it, like a piece outside a run's range
            db.packets.update_one({"_id": pkt["_id"]}, {"$set": {"dropped": True, "drop_reason": "VALVE_CLOSED",
                                                                "drop_node": gid}}, session=s)

    elif t == "send":
        # phase 7 10C: to the inbox of another factory (into its going run at once, or waiting there)
        from .factories import arrive
        arrive(db, s, run, compiled, gid, pkt)

    elif t == "store":
        # phase 7 item 49, 📥 กล่องเก็บของ: kept here (a result at this gate's "out", pipe or no pipe), until "ปล่อยออก"
        q.keep(db, s, run, gid, "out", _piece(pkt))
        if cfg.get("mode") == "cabinet":
            store.wake(db)  # 🗂 ตู้เอกสาร (phase 7 item 256): the Server's timer loop sends it when the other factory has room

    elif t == "paste":
        # phase 7 item 250, 📝 วางคำตอบ: waits here for a person's answer (a 📝 โจทย์ทีม gate has no way in)
        from .chatbox import paste_arrive
        paste_arrive(db, s, run, gid, pkt)

    elif t == "memory":
        # phase 7 item 43, 🛢 ถังจำ: seen before = "dup", else "new" (and written into the bucket when set to)
        from .memory import gate as memory_gate
        memory_gate(db, s, run, compiled, gid, pkt, _flow_name(db, s, run))

    elif t == "claim":
        # phase 7 item 191, 🎫 จองคิว: the first items of the list no one has taken yet, one piece each ("none" = all taken)
        from .memory import claim
        claim(db, s, run, compiled, gid, pkt, _flow_name(db, s, run))

    elif t == "delay":
        # count down per piece; the server's timer loop sends it on when the time is up
        db.gate_timers.insert_one({"_id": f"d:{pkt['_id']}", "kind": "delay", "run_id": run["_id"], "gate": gid,
                                   "trace": trace, "packet": pkt["_id"],
                                   "due_at": q.now() + timedelta(seconds=int(cfg["seconds"]))}, session=s)
        store.wake(db)  # the Server's timer loop counts it down (phase 7 item 251)

    elif t == "timeout":
        key = f"{run['_id']}:{gid}:{trace}"
        if port == "arrived":
            db.gate_seen.update_one({"_id": "t:" + key}, {"$setOnInsert": {"run_id": run["_id"], "at": q.now()}},
                                    upsert=True, session=s)
            db.gate_timers.delete_one({"_id": key}, session=s)
            _drop(db, s, pkt, "ARRIVED_MARK")
        elif not db.gate_seen.find_one({"_id": "t:" + key}, session=s):
            db.gate_timers.update_one(
                {"_id": key}, {"$setOnInsert": {"run_id": run["_id"], "gate": gid, "trace": trace, "packet": pkt["_id"],
                                                "due_at": q.now() + timedelta(seconds=int(cfg["seconds"]))}},
                upsert=True, session=s)
            store.wake(db)  # the Server's timer loop counts it down (phase 7 item 251)
        else:
            _drop(db, s, pkt, "ALREADY_ARRIVED")


def _and_pair_fire(db, s, run, compiled, gid, doc) -> None:
    ins = [p["id"] for p in compiled["gates"][gid]["inputs"]]
    legs = _leg_names(compiled, gid)
    while doc and all((doc.get("ports") or {}).get(p) for p in ins):
        take = [(p, doc["ports"][p][0]) for p in ins]
        rest = {f"ports.{p}": doc["ports"][p][1:] for p in ins}
        doc = db.gate_held.find_one_and_update({"_id": doc["_id"]}, {"$set": rest},
                                               return_document=ReturnDocument.AFTER, session=s)
        by = {pk["_id"]: pk for pk in _pkts(db, s, [i for _, i in take])}
        _and_out(db, s, run, compiled, gid, [(p, _piece(by[i], legs.get(p))) for p, i in take if i in by])
    if doc and not any((doc.get("ports") or {}).values()):
        db.gate_held.delete_one({"_id": doc["_id"]}, session=s)


def _buffer_release(db, s, run, compiled, gid, doc, n) -> dict[str, Any] | None:
    take, rest = doc["items"][:n], doc["items"][n:]
    pk = _pkts(db, s, take)
    if rest:
        left = _pkts(db, s, rest)
        doc = db.gate_held.find_one_and_update(
            {"_id": doc["_id"]}, {"$set": {"items": rest, "traces": [p["trace"] for p in left],
                                           "runs": sorted({p["run_id"] for p in left})}},
            return_document=ReturnDocument.AFTER, session=s)
    else:
        db.gate_held.delete_one({"_id": doc["_id"]}, session=s)
        doc = None
    q.send(db, s, run, compiled, gid, "out", [_piece(p) for p in pk], batch=True)
    sweep(db, s, run, compiled, sorted({p["trace"] for p in pk}))
    return doc


# --------------------------------------------------------------------------- AND (every piece)

# "AND ครบทุกชิ้น" lets a story go once nothing above it still works on it, with what came: a way in whose boxes
# tried the story and sent nothing (its picture parked) is not waited for, on purpose. The hole (phase 7 item 249,
# owner 2 Dec 2026, เฝ้า 5): "▶ ทำ" on 2.6 behind it, and "▶" on the whole factory taking what waited, brought the
# ใบสั่งแปล alone; the picture's boxes were not in that run at all, so "nothing above works on it" was true at once
# and the gate let the ใบสั่งแปล go, the box ran and fell into พักงาน: "มันควรจะรันไม่ได้ตั้งแต่แรกต่างหากละ ถ้า and
# ยังไม่ปล่อยออกมา" · "บางทีฉันกดรันทั้งโรงงาน … มันทำงานเองทั้งๆที่มันยังไม่มีคู่เลย". A way in still empty whose boxes
# have had no job of the story in this run has not tried yet: the story waits in the gate.

def legs_needed(compiled: dict[str, Any], gid: str) -> list[str]:
    """The ways in of an AND gate a story needs a piece on before "▶" on a box after the gate takes it (stock): "จับคู่"
    every way in; "ครบทุกชิ้น" every way in a pipe comes to (item 249: the boxes of the others are not in that run)."""
    g = (compiled.get("gates") or {}).get(gid) or {}
    ins = [p["id"] for p in g.get("inputs") or []]
    if (g.get("config") or {}).get("mode", "pair") == "pair":
        return ins
    fed = {r["port"] for lst in (compiled.get("routes") or {}).values() for r in lst if r.get("box") == gid}
    return [p for p in ins if p in fed]


def _leg_boxes(compiled: dict[str, Any], gid: str, leg: str) -> list[str]:
    """Every box that can (directly or through others) send something into this way in of the gate."""
    into: dict[str, set[str]] = {}
    for key, lst in (compiled.get("routes") or {}).items():
        src = key.split(":", 1)[0]
        for r in lst:
            into.setdefault(r["box"], set()).add(src)
            into.setdefault(f"{r['box']}:{r['port']}", set()).add(src)
    seen: set[str] = set()
    todo = list(into.get(f"{gid}:{leg}", ()))
    while todo:
        x = todo.pop()
        if x in seen or x == gid:
            continue
        seen.add(x)
        todo.extend(into.get(x, ()))
    return sorted(b for b in seen if b in compiled["boxes"])


def _untried_leg(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, doc: dict[str, Any],
                 trace: str) -> bool:
    """A way in of this "ครบทุกชิ้น" gate with nothing of the story whose boxes had no job of it in this run (item 249)."""
    have = {p for p, lst in (doc.get("ports") or {}).items() if lst}
    for leg in legs_needed(compiled, gid):
        if leg in have:
            continue
        boxes = _leg_boxes(compiled, gid, leg)
        if not db.jobs.find_one({"run_id": run["_id"], "trace": trace, "box": {"$in": boxes}}, {"_id": 1}, session=s):
            return True
    return False


def sweep(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], traces: list[str]) -> None:
    """Release every "AND (all pieces)" gate whose upstream has gone quiet for one of these stories, unless a way in
    has not tried the story in this run yet (_untried_leg, item 249)."""
    if not compiled.get("gates") or run.get("cancelled"):
        return
    if any(g["type"] == "and" and (g.get("config") or {}).get("mode") == "all" for g in compiled["gates"].values()):
        # one mark per story that every check here writes first (phase 7 item 223, found by item 222's test): two
        # legs whose jobs finish in the same instant each read the other job as still running, in their own
        # transaction, so neither let the gate go and it held for good. Both writing this mark, the later one hits a
        # write conflict, its transaction runs again (queue.in_txn) and then sees the other job done.
        for trace in traces:
            db.gate_seen.update_one({"_id": f"aq:{run['_id']}:{trace}"},
                                    {"$inc": {"checks": 1}, "$setOnInsert": {"run_id": run["_id"], "at": q.now()}},
                                    upsert=True, session=s)
    for trace in traces:
        for doc in list(db.gate_held.find({"run_id": run["_id"], "kind": "and_all", "trace": trace}, session=s)):
            gid = doc["gate"]
            up = compiled["upstream"].get(gid, [])
            up_boxes = [b for b in up if b in compiled["boxes"]]
            up_gates = [g for g in up if g in compiled["gates"]]
            if db.jobs.find_one({"run_id": run["_id"], "trace": trace, "box": {"$in": up_boxes},
                                 "status": {"$in": ["READY", "CLAIMED"]}}, {"_id": 1}, session=s):
                continue
            if db.join_buffers.find_one({"run_id": run["_id"], "trace": trace, "box": {"$in": up_boxes}}, {"_id": 1}, session=s):
                continue
            if up_gates and (db.gate_held.find_one({"gate": {"$in": up_gates}, "traces": trace,
                                                    "$or": [{"run_id": run["_id"]}, {"run_id": None}]}, {"_id": 1}, session=s)
                             or db.gate_timers.find_one({"run_id": run["_id"], "gate": {"$in": up_gates}, "trace": trace},
                                                        {"_id": 1}, session=s)):
                continue
            if _untried_leg(db, s, run, compiled, gid, doc, trace):
                continue  # a way in has not tried this story in this run: it waits here, nothing goes on alone (item 249)
            legs = _leg_names(compiled, gid)
            pairs = [(port, i) for port, lst in (doc.get("ports") or {}).items() for i in lst]
            db.gate_held.delete_one({"_id": doc["_id"]}, session=s)
            if pairs:
                by = {pk["_id"]: pk for pk in _pkts(db, s, [i for _, i in pairs])}
                _and_out(db, s, run, compiled, gid, [(port, _piece(by[i], legs.get(port))) for port, i in pairs if i in by])


def _and_out(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str,
             legs: list[tuple[str, dict[str, Any]]]) -> None:
    """What an AND gate lets go, together: legs = [(input leg, piece)]. One way out per way in ("o_<leg>"): each
    piece by its own output, one job per next box (queue.send_together). One "out" (as before): all of them in
    one job into the port that pipe goes to, in folders by leg name."""
    if compiled["gates"][gid].get("split"):
        q.send_together(db, s, run, compiled, gid, [(f"o_{leg}", pc) for leg, pc in legs])
    else:
        q.send(db, s, run, compiled, gid, "out", [pc for _, pc in legs], batch=True)


# --------------------------------------------------------------------------- switch (⑂ แยกทาง, phase 7 item 242)

SWITCH_JSON_MAX = 256 * 1024  # a label file is small: bigger .json files of the piece are not opened


def _switch_text(v: Any) -> str | None:
    """A value as a way's name is written: text trimmed, a whole number as digits. Anything else (true/false, a list,
    an object, an empty text) names no way."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int) or (isinstance(v, float) and v.is_integer()):
        return str(int(v))
    if isinstance(v, str):
        return v.strip() or None
    return None


def switch_values(db: Database, pkt: dict[str, Any], field: str) -> list[Any]:
    """Every value of `field` the piece carries: the one sent with it, else the field at the top of each of its small
    .json files (not .values.json), every file looked at, not only the first (unlike IF, memory.Piece._json_fields)."""
    import json
    from . import blobs, store
    data = pkt.get("data")
    sent = data.get("values") if isinstance(data, dict) and isinstance(data.get("values"), dict) else data
    if isinstance(sent, dict) and field in sent:
        return [sent[field]]
    c, found = store.central(db), []
    for it in pkt.get("items") or []:
        name = str(it.get("name") or "").lower() if isinstance(it, dict) else ""
        if not name.endswith(".json") or name.endswith(".values.json") or not it.get("sha256") \
                or (it.get("size") or 0) > SWITCH_JSON_MAX:
            continue
        try:
            doc = json.loads(blobs.read(c, it["sha256"]).decode("utf-8-sig"))
        except (blobs.Missing, ValueError):
            continue
        if isinstance(doc, dict) and field in doc:
            found.append(doc[field])
    return found


def switch_way(db: Database, pkt: dict[str, Any], field: str, outputs: list[dict[str, Any]]) -> str:
    """The id of the way out named after the piece's value of `field`. "other" when the piece has no such value,
    has two different ones (two label files that disagree: never guess between them), or no way has that name."""
    names = {_switch_text(v) for v in switch_values(db, pkt, field)}
    if len(names) != 1 or None in names:
        return "other"
    want = names.pop()
    for p in outputs:
        if p["id"] != "other" and str(p.get("name") or "").strip() == want:
            return p["id"]
    return "other"


# --------------------------------------------------------------------------- filter

THAI_MONTHS = {m: i + 1 for i, names in enumerate([
    ("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ."), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."), ("มิถุนายน", "มิ.ย."),
    ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."), ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")])
    for m in names}
EN_MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
THAI_TZ = timezone(timedelta(hours=7))  # a date without a time zone is a Thai date


def read_date(v: Any) -> datetime | None:
    """A news date as people and sites write it: 2026-11-10 · 2026-11-10T08:30:00Z · 10/11/2569 (or 2026) ·
    10 พ.ย. 2569 · 10 พฤศจิกายน 2569 · Nov 10, 2026 · 10 Nov 2026 · Mon, 10 Nov 2026 08:30:00 GMT · a unix time.
    A Buddhist year (> 2400) is made Christian. None = not a date."""
    import re
    from email.utils import parsedate_to_datetime
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        t = float(v) / (1000 if v > 1e11 else 1)  # milliseconds too
        try:
            return datetime.fromtimestamp(t, tz=timezone.utc) if 1e8 < t < 1e10 else None
        except (OverflowError, OSError, ValueError):
            return None
    s = str(v).strip()
    if not s:
        return None
    if re.fullmatch(r"\d{9,13}", s):
        return read_date(int(s))

    def made(y: int, mo: int, d: int, hh: int = 0, mm: int = 0, ss: int = 0, tz=THAI_TZ) -> datetime | None:
        y = y - 543 if y > 2400 else y
        try:
            return datetime(y, mo, d, hh, mm, ss, tzinfo=tz)
        except ValueError:
            return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ](\d{1,2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?\s*(Z|[+-]\d{2}:?\d{2})?)?", s)
    if m:
        tz = THAI_TZ
        if m.group(7):
            z = m.group(7)
            tz = timezone.utc if z == "Z" else timezone((1 if z[0] == "+" else -1) * timedelta(hours=int(z[1:3]), minutes=int(z[-2:])))
        return made(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0), int(m.group(5) or 0), int(m.group(6) or 0), tz)
    m = re.match(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?:\s+(\d{1,2})[:.](\d{2}))?", s)  # day first, as in Thailand
    if m:
        return made(int(m.group(3)), int(m.group(2)), int(m.group(1)), int(m.group(4) or 0), int(m.group(5) or 0))
    m = re.match(r"^(?:วัน\S*\s+)?(?:ที่\s*)?(\d{1,2})\s*([ก-๙.]+)\s*(?:พ\.ศ\.|ค\.ศ\.)?\s*(\d{4})(?:\s+(?:เวลา\s*)?(\d{1,2})[:.](\d{2}))?", s)
    if m and m.group(2).strip() in THAI_MONTHS:
        return made(int(m.group(3)), THAI_MONTHS[m.group(2).strip()], int(m.group(1)), int(m.group(4) or 0), int(m.group(5) or 0))
    try:
        d = parsedate_to_datetime(s)  # Mon, 10 Nov 2026 08:30:00 GMT (RSS)
        if d:
            return d if d.tzinfo else d.replace(tzinfo=THAI_TZ)
    except (TypeError, ValueError, IndexError):
        pass
    low = s.lower().replace(",", " ")
    m = re.match(r"^(?:[a-z]+\s+)?([a-z]{3})[a-z]*\.?\s+(\d{1,2})\s+(\d{4})", low) or None
    if m and m.group(1) in EN_MONTHS:
        return made(int(m.group(3)), EN_MONTHS[m.group(1)], int(m.group(2)))
    m = re.match(r"^(\d{1,2})\s+([a-z]{3})[a-z]*\.?\s+(\d{4})", low)
    if m and m.group(2) in EN_MONTHS:
        return made(int(m.group(3)), EN_MONTHS[m.group(2)], int(m.group(1)))
    return None


def matches(data: Any, cfg: dict[str, Any], more: Any = None) -> bool:
    """more() = the fields of the piece's .json file, asked for only when the value was not sent with it"""
    values = data.get("values") if isinstance(data, dict) and isinstance(data.get("values"), dict) else data
    values = dict(values) if isinstance(values, dict) else {}
    field, op, want = str(cfg.get("field", "")).strip(), cfg.get("op", "="), cfg.get("value")
    if field not in values and more is not None:
        for k, v in (more() or {}).items():
            values.setdefault(k, v)
    if op == "exists":
        return field in values
    if field not in values:
        return False
    have = values[field]
    if op in ("newer", "older"):
        # phase 7 item 43: how old the news is ("อายุไม่เกิน N วัน" / "เก่ากว่า N วัน"); not a date = not true
        when = read_date(have)
        try:
            days = float(want)
        except (TypeError, ValueError):
            return False
        if when is None:
            return False
        age = (datetime.now(timezone.utc) - when).total_seconds() / 86400
        return age <= days if op == "newer" else age > days
    if op == "contains":
        return str(want) in str(have)
    try:
        a, b = float(have), float(want)
    except (TypeError, ValueError):
        a, b = str(have), str(want)
    return {"=": a == b, "!=": a != b, ">": a > b, ">=": a >= b, "<": a < b, "<=": a <= b}.get(op, False)


# --------------------------------------------------------------------------- valves

def valve_open(db: Database, s, flow: str, gid: str, cfg: dict[str, Any]) -> bool:
    return valves_open(db, s, flow, {gid: cfg})[gid]


def valves_open(db: Database, s, flow: str, cfgs: dict[str, dict[str, Any]]) -> dict[str, bool]:
    """{gate: open} of several valves (or ways out of a 📥 กล่องเก็บของ) in one query (phase 7 item 157): the switch
    when someone set it, else what the gate's config says (open unless it says closed). What waits at each box asked
    one query per valve: 11 for Part2 on every 5-second poll of every open page."""
    if not cfgs:
        return {}
    ids = {g: f"{flow}:{g}" for g in cfgs}
    got = {c["_id"]: c for c in db.gate_controls.find({"_id": {"$in": sorted(set(ids.values()))}}, session=s)}
    return {g: bool(got[ids[g]]["open"]) if ids[g] in got else bool(cfg.get("open", True)) for g, cfg in cfgs.items()}


def set_valve(db: Database, flow: str, gid: str, open_: bool) -> dict[str, Any]:
    """Open or shut a valve (or the way out of a 📥 กล่องเก็บของ). Nothing waits at a valve any more (owner 11 Nov
    2026: "วาว์ล จะไม่มีของมากองอีก"), so opening lets nothing out by itself: what was finished while it was shut sits
    at the box before it, for "▶" on the box behind the valve."""
    db.gate_controls.update_one({"_id": f"{flow}:{gid}"}, {"$set": {"open": open_, "at": q.now()}}, upsert=True)
    if open_ and (f := store.for_flow(db, flow, create=False)) is not None:
        store.wake(f)  # a 🗂 ตู้เอกสาร opened sends at the timer loop's next look (item 256), not 5 minutes later
    return {"flow": flow, "gate": gid, "open": open_, "released": 0}


# --------------------------------------------------------------------------- timers and clocks

def _next_due(cfg: dict[str, Any], after: datetime) -> datetime:
    """Next time a clock fires, in the server's local time zone.

    ``days`` (optional) lists the weekdays it may fire on, 0 = Monday … 6 = Sunday; missing = every day.
    Every-N-minutes clocks only fire on those days and restart counting at midnight of the next allowed day.
    """
    days = set(cfg.get("days") or range(7))
    local = after.astimezone()
    if cfg.get("every_minutes"):
        cand = local + timedelta(minutes=int(cfg["every_minutes"]))
        if cand.weekday() not in days:
            cand = cand.replace(hour=0, minute=0, second=0, microsecond=0)
            while cand.weekday() not in days:
                cand += timedelta(days=1)
        return cand.astimezone(timezone.utc)
    hh, mm = (int(x) for x in cfg["daily"].split(":"))
    cand = local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    while cand <= local or cand.weekday() not in days:
        cand += timedelta(days=1)
    return cand.astimezone(timezone.utc)


def set_schedule(db: Database, flow: str, version_id: str | None, active: bool) -> dict[str, Any]:
    if not active:
        db.flow_schedules.update_one({"_id": flow}, {"$set": {"active": False}}, upsert=True)
        return {"flow": flow, "active": False}
    v = q._version(db, version_id)
    clocks = {gid: g for gid, g in v["compiled"].get("gates", {}).items() if g["type"] == "clock"}
    if not clocks:
        raise q.QueueError(422, "NO_CLOCK", "ผังนี้ไม่มีเกตนาฬิกา")
    t = q.now()
    nxt = {gid: _next_due(g["config"], t) for gid, g in clocks.items()}
    db.flow_schedules.update_one({"_id": flow}, {"$set": {"active": True, "version_id": version_id, "next": nxt,
                                                          "updated_at": t}}, upsert=True)
    return schedule_info(db, flow)


def schedule_info(db: Database, flow: str) -> dict[str, Any]:
    d = db.flow_schedules.find_one({"_id": flow}) or {}
    return {"flow": flow, "active": bool(d.get("active")), "version_id": d.get("version_id"),
            "next": {k: v.isoformat() for k, v in (d.get("next") or {}).items()}}


def fire_clock(db: Database, version_id: str, gid: str) -> str:
    """Start a new run whose first piece is the clock's tick."""
    from .store import scoped_id
    db = q.on_version(db, version_id)
    v = q._version(db, version_id)
    compiled = v["compiled"]
    g = compiled["gates"][gid]
    run_id = scoped_id("run", db)

    def txn(s):
        db.runs.insert_one({"_id": run_id, "version_id": version_id, "name": v["name"], "created_at": q.now(),
                            "max_attempts": q.MAX_ATTEMPTS, "lease_seconds": q.LEASE_SECONDS, "inputs": 0,
                            "trigger": {"clock": gid}}, session=s)
        run = {"_id": run_id, "version_id": version_id, "name": v["name"],
               "max_attempts": q.MAX_ATTEMPTS, "lease_seconds": q.LEASE_SECONDS}
        tick = {"items": [], "data": {"tick": q.now().isoformat(), "clock": g["label"]}, "trace": q.new_id("tr"),
                "hops": {}, "origin": {"box": gid, "port": "tick"}}
        q.send(db, s, run, compiled, gid, "tick", [tick])
    q.in_txn(db, txn)
    return run_id


def tick(db: Database, factories: list[Any]) -> dict[str, int]:
    """Called every few seconds by the server: fire due timeouts of these factories (the ones the timer loop looks
    at, store.to_tick) and due clocks (a clock of a factory ⏸ switched off moves on without firing)."""
    from .chatbox import combine_due
    fired = {"timeouts": 0, "clocks": 0}
    for f in factories:
        fired["timeouts"] += _due_timers(f)
    fired["combined"] = combine_due(db)  # 📋 รวมโจทย์ (phase 7 item 250): the Server's own jobs
    for sch in list(db.flow_schedules.find({"active": True})):
        for gid, due in (sch.get("next") or {}).items():
            if due > q.now():
                continue
            v = q._version(db, sch["version_id"])
            cfg = v["compiled"]["gates"].get(gid, {}).get("config")
            if not cfg:
                continue
            # move the schedule first: a crash after this never fires twice
            r = db.flow_schedules.update_one({"_id": sch["_id"], f"next.{gid}": due},
                                             {"$set": {f"next.{gid}": _next_due(cfg, max(due, q.now()))}})
            if r.modified_count and not store.is_off(q.on_version(db, sch["version_id"])):
                fire_clock(db, sch["version_id"], gid)
                fired["clocks"] += 1
    return fired


def _due_timers(db: Database) -> int:
    """Due timeouts and delays of one factory."""
    n = 0
    for t in list(db.gate_timers.find({"due_at": {"$lte": q.now()}}).limit(200)):
        def txn(s, t=t):
            cur = db.gate_timers.find_one_and_delete({"_id": t["_id"]}, session=s)
            if not cur:
                return 0
            run = db.runs.find_one({"_id": cur["run_id"]}, session=s)
            if not run or run.get("cancelled"):
                return 0
            compiled = q._version(db, run["version_id"], s)["compiled"]
            pk = _pkts(db, s, [cur["packet"]])
            if pk:
                port = "out" if cur.get("kind") == "delay" else "late"
                q.send(db, s, run, compiled, cur["gate"], port, [_piece(pk[0])])
            sweep(db, s, run, compiled, [cur["trace"]])
            return 1
        n += q.in_txn(db, txn)
    return n


# --------------------------------------------------------------------------- views

def run_gates(db: Database, run: dict[str, Any], compiled: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    flow = run.get("name") or ""
    moved: dict[str, int] = {}
    if any(g["type"] in ("send", "receive") for g in compiled.get("gates", {}).values()):
        from .factories import run_counts
        moved = run_counts(db, run, compiled)
    opened = valves_open(db, None, flow, {gid: g["config"] for gid, g in compiled.get("gates", {}).items()
                                          if g["type"] == "valve"})
    # one question per kind of gate, not one per gate (phase 8 item 278: เฝ้า 5 has dozens, every open page asks)
    of: dict[str, list[str]] = {}
    for gid, g in compiled.get("gates", {}).items():
        of.setdefault(g["type"], []).append(gid)
    legs: dict[str, list[dict[str, Any]]] = {}
    for d in db.gate_held.find({"run_id": run["_id"], "gate": {"$in": of["and"]}}) if of.get("and") else ():
        legs.setdefault(d["gate"], []).append(d)
    timed = {r["_id"]: r["n"] for r in db.gate_timers.aggregate([
        {"$match": {"run_id": run["_id"], "gate": {"$in": [*of.get("timeout", []), *of.get("delay", [])]}}},
        {"$group": {"_id": "$gate", "n": {"$sum": 1}}}])} if of.get("timeout") or of.get("delay") else {}
    kept = {r["_id"]: r["n"] for r in db.packets.aggregate([
        {"$match": {"run_id": run["_id"], "sink": True, "sink_port": {"$in": [f"{g}:out" for g in of["store"]]}}},
        {"$group": {"_id": "$sink_port", "n": {"$sum": 1}}}])} if of.get("store") else {}
    for gid, g in compiled.get("gates", {}).items():
        t, cfg = g["type"], g["config"]
        info: dict[str, Any] = {"label": g["label"], "type": t, "held": 0, "light": "green", "detail": ""}
        if t == "buffer":
            key = f"b:{run['_id'] if cfg.get('scope', 'run') == 'run' else 'flow:' + flow}:{gid}"
            doc = db.gate_held.find_one({"_id": key}) or {}
            n = len(doc.get("items") or [])
            info.update(held=n, detail=f"{n}/{cfg['size']}", light="red" if n else "green")
        elif t == "and":
            docs = legs.get(gid, [])
            n = sum(len(v) for d in docs for v in (d.get("ports") or {}).values())
            info.update(held=n, detail=f"รอ {len(docs)} เรื่อง" if docs else "", light="red" if docs else "green")
        elif t == "valve":
            is_open = opened[gid]
            info.update(open=is_open, light="green" if is_open else "red", detail="เปิด" if is_open else "ปิด")
        elif t == "timeout":
            n = timed.get(gid, 0)
            info.update(held=n, detail=f"จับเวลา {n} เรื่อง" if n else "", light="red" if n else "green")
        elif t == "delay":
            n = timed.get(gid, 0)
            info.update(held=n, detail=f"หน่วงอยู่ {n} ชิ้น" if n else "", light="red" if n else "green")
        elif t == "xor":
            n = db.packets.count_documents({"run_id": run["_id"], "drop_reason": "XOR_LATE",
                                            "route": {"$regex": f">{gid}:"}})
            info.update(detail=f"ทิ้ง {n}" if n else "")
        elif t == "send":
            n = moved.get(gid, 0)
            info.update(held=0, detail=f"ส่งไป {cfg.get('factory')} {n:,} ชิ้น" if n else "")
        elif t == "receive":
            n = moved.get(gid, 0)
            info.update(held=0, detail=f"รับมา {n:,} ชิ้น" if n else "")
        elif t == "store":
            n = kept.get(f"{gid}:out", 0)
            info.update(detail=f"เก็บเข้า {n:,} ชิ้น" if n else "")
        elif t == "paste" and cfg.get("mode") == "answer":
            n = db.gate_held.count_documents({"run_id": run["_id"], "gate": gid, "kind": "paste"})
            info.update(held=n, detail=f"รอวางคำตอบ {n} ข่าว" if n else "", light="red" if n else "green")
        elif t == "memory":
            from .memory import run_detail
            info.update(detail=run_detail(db, run["_id"], gid))
        elif t == "claim":
            from .memory import claim_detail
            info.update(detail=claim_detail(db, run["_id"], gid))
        out[gid] = info
    return out


def held_anything(db: Database, run_id: str) -> bool:
    return bool(db.gate_held.find_one({"$or": [{"run_id": run_id}, {"runs": run_id}]}, {"_id": 1})
                or db.gate_timers.find_one({"run_id": run_id}, {"_id": 1}))


def forget_run(db: Database, run_id: str) -> None:
    db.gate_held.delete_many({"run_id": run_id})
    db.gate_timers.delete_many({"run_id": run_id})
