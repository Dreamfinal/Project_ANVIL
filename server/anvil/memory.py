"""🛢 ถังจำ: the memory gate (phase 7 item 43; owner 10 Nov 2026: "อยากเพิ่มเกตตัวนึง คือรูป database … เชคข่าวซ้ำ
เชคหัวข้อข่าวซ้ำ").

A bucket is a named memory in the central database, shared by every gate (and every factory) that names it. A piece
going through the gate is looked up by the keys the gate is set to (a value such as `url` or `title`, the first line
of its file, the whole file): seen before = out by "dup", else out by "new" and, when the gate records, written into
the bucket. Runs on the Server inside the delivery's transaction: no worker, no AI.

    memory_buckets  {_id: name, created_at, by}
    memory_entries  {_id, bucket, at, flow, run, gate, label, fields{key: shown}, sims{key: normalised text}}
    memory_keys     {_id: "<bucket>\\x1f<key>\\x1f<sha1 of normalised>", bucket, entry, at}   (exact look-up, and the lock:
                    two gates recording the same value at once write the same document, one of them retries and sees it)
    memory_hits     (factory db) {_id: packet, run_id, gate, out}   what the gate did, for the run's picture
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import unicodedata
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database

from . import queue as q
from . import store
# the settings' rules live apart, with no database, so the team web can check a flow with them (phase 7 item 130)
from .memory_rules import FROMS, MAX_KEYS, MAX_NEAR, NAME_RE, config_problem  # noqa: F401 (memory.config_problem stays)

BUCKETS, ENTRIES, KEYS, HITS = "memory_buckets", "memory_entries", "memory_keys", "memory_hits"
SIMILAR_SCAN = 20_000          # "คล้ายกัน" looks at this many newest entries of the bucket (in the days set)
MAX_READ = 2 * 1024 * 1024     # a file bigger than this is not read for its content
TEXT_EXT = (".json", ".md", ".txt", ".html", ".htm", ".csv", ".xml")
ZW = re.compile(r"[​-‍⁠﻿]")
URLISH = re.compile(r"^(https?://|www\.)", re.I)
DROP_PARAMS = re.compile(r"^(utm_.*|fbclid|gclid|igshid|mc_cid|mc_eid|ref|ref_src)$", re.I)


def ensure(c: Database) -> None:
    """Central indexes; made before any transaction writes the collections."""
    c[ENTRIES].create_index([("bucket", ASCENDING), ("at", DESCENDING)])
    c[ENTRIES].create_index([("bucket", ASCENDING), ("run", ASCENDING)])
    c[KEYS].create_index([("bucket", ASCENDING)])
    c[KEYS].create_index([("entry", ASCENDING)])
    for name in (BUCKETS,):
        if name not in c.list_collection_names():
            try:
                c.create_collection(name)
            except Exception:  # noqa: BLE001 - made by another process meanwhile
                pass


# --------------------------------------------------------------------------- settings

def key_id(k: dict[str, Any]) -> str:
    """The same key in two gates is the same key in the bucket ("value:url" · "first_line" · "file")."""
    return f"value:{str(k.get('field') or '').strip()}" if k.get("from", "value") == "value" else k["from"]


def key_word(k: dict[str, Any]) -> str:
    f = k.get("from", "value")
    return str(k.get("field") or "").strip() if f == "value" else "บรรทัดแรก" if f == "first_line" else "ทั้งไฟล์"


# --------------------------------------------------------------------------- reading a piece

def _norm_text(v: Any) -> str:
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, sort_keys=True)
    s = ZW.sub("", unicodedata.normalize("NFC", s)).lower()
    return " ".join(s.split())


def _norm_url(s: str) -> str:
    try:
        u = urlsplit(s if "://" in s else "http://" + s)
    except ValueError:
        return s
    host = (u.hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    query = urlencode(sorted((k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if not DROP_PARAMS.match(k)))
    return host + (u.path.rstrip("/") or "") + (f"?{query}" if query else "")


def normalise(v: Any) -> str:
    s = _norm_text(v)
    return _norm_url(s) if URLISH.match(s) and " " not in s else s


def _dig(values: dict[str, Any], field: str) -> Any:
    if field in values:
        return values[field]
    cur: Any = values
    for part in field.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _read(c: Database, sha: str) -> bytes | None:
    from . import blobs
    try:
        stream = blobs.stream(c, sha)
    except blobs.Missing:
        return None
    return None if stream.length > MAX_READ else stream.read()


class Piece:
    """What the gate can see of one piece: the values sent with it, the .json file's fields, its text."""

    def __init__(self, c: Database, pkt: dict[str, Any]):
        self.c = c
        data = pkt.get("data")
        v = data.get("values") if isinstance(data, dict) and isinstance(data.get("values"), dict) else data
        self.values: dict[str, Any] = dict(v) if isinstance(v, dict) else {}
        self.items = [it for it in pkt.get("items") or [] if isinstance(it, dict) and it.get("sha256")]
        self._text: str | None | bool = False
        self._json_done = False
        if isinstance(data, dict) and isinstance(data.get("text"), str):
            self._text = data["text"]  # typed in the run dialog

    def _texts(self) -> list[tuple[str, bytes]]:
        out = []
        for it in self.items:
            name = str(it.get("name") or "").lower()
            if name.endswith(TEXT_EXT) and not name.endswith(".values.json") and (it.get("size") or 0) <= MAX_READ:
                raw = _read(self.c, it["sha256"])
                if raw is not None:
                    out.append((name, raw))
            if len(out) >= 3:
                break
        return out

    def _json_fields(self) -> None:
        if self._json_done:
            return
        self._json_done = True
        for name, raw in self._texts():
            if name.endswith(".json"):
                try:
                    doc = json.loads(raw.decode("utf-8-sig"))
                except ValueError:
                    continue
                if isinstance(doc, dict):
                    for k, val in doc.items():
                        self.values.setdefault(k, val)
                    return

    def text(self) -> str | None:
        if self._text is False:
            self._text = None
            for _name, raw in self._texts():
                self._text = raw.decode("utf-8-sig", "replace")
                break
        return self._text if isinstance(self._text, str) else None

    def get(self, k: dict[str, Any]) -> tuple[str, str] | None:
        """(shown, normalised) for one key, None when the piece does not have it."""
        f = k.get("from", "value")
        if f == "value":
            field = str(k.get("field") or "").strip()
            val = _dig(self.values, field)
            if val is None:
                self._json_fields()
                val = _dig(self.values, field)
            if val is None or (isinstance(val, str) and not val.strip()):
                return None
            shown = val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)
            return shown.strip()[:500], normalise(val)
        if f == "first_line":
            t = self.text()
            for line in (t or "").splitlines():
                line = line.strip().lstrip("#").strip()
                if line:
                    return line[:500], normalise(line)
            return None
        # the whole file: the same files (by content) = the same piece; its text for "คล้ายกัน"
        if not self.items and self.text() is None:
            return None
        shas = "+".join(sorted(it["sha256"] for it in self.items))
        t = self.text()
        shown = (self.items[0].get("name") if self.items else None) or (t or "")[:80]
        return str(shown)[:500], (normalise(t)[:5000] if t else shas)


# --------------------------------------------------------------------------- comparing

def _grams(s: str) -> set[str]:
    s = s.replace(" ", "")
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def likeness(a: str, b: str, ga: set[str] | None = None) -> float:
    """0–1: how much two texts share (letter pairs; Thai has no spaces between words). ga = a's pairs, when the
    caller compares one text with many (look: the piece's value against up to SIMILAR_SCAN entries)."""
    if a == b:
        return 1.0
    ga = _grams(a) if ga is None else ga
    gb = _grams(b)
    return 2 * len(ga & gb) / (len(ga) + len(gb)) if ga and gb else 0.0


NEAR = 0.3  # what look lists as "ใกล้เคียง"; the lowest likeness look has any use for


def _cannot_reach(ga: set[str], b: str) -> bool:
    """b shares too few letter pairs with ga to reach NEAR, whatever they are: b has at most len(b) - 1 pairs, and
    2·shared / (|a| + |b|) is at most 2·|b| / (|a| + |b|). Skipping these changes no result (phase 7 item 145)."""
    nb = max(1, len(b) - b.count(" ") - 1)
    return nb < len(ga) and 2 * nb / (len(ga) + nb) < NEAR


def _kdoc_id(bucket: str, kid: str, normed: str) -> str:
    return f"{bucket}\x1f{kid}\x1f{hashlib.sha1(normed.encode('utf-8')).hexdigest()}"


def _entry_view(e: dict[str, Any]) -> dict[str, Any]:
    fields = dict(e.get("fields") or {})
    if e.get("state"):
        fields.update(state=e["state"])
        if e.get("story_ref"):
            fields["story_ref"] = e["story_ref"]
        if e.get("finished_at"):
            fields["finished_at"] = e["finished_at"].isoformat()
    return {"id": e["_id"], "label": e.get("label") or "", "at": e["at"].isoformat() if e.get("at") else None,
            "flow": e.get("flow") or "", "fields": fields}


def look(c: Database, s, cfg: dict[str, Any], piece: Piece) -> dict[str, Any]:
    """What the bucket knows of this piece: {have{kid: (shown, norm)}, dup: entry|None, why, near[]}."""
    bucket = cfg["bucket"].strip()
    days = int(cfg.get("within_days", 30))  # not "days": a Timer's "days" are weekdays
    since = q.now() - timedelta(days=days) if days else None
    keys = cfg["keys"]
    have = {}
    for k in keys:
        got = piece.get(k)
        if got:
            have[key_id(k)] = got
    dup, why = None, ""
    for k in keys:
        kid = key_id(k)
        if kid not in have or k.get("match", "exact") != "exact":
            continue
        d = c[KEYS].find_one({"_id": _kdoc_id(bucket, kid, have[kid][1])}, session=s)
        if d and (since is None or d["at"] >= since):
            e = c[ENTRIES].find_one({"_id": d["entry"]}, session=s)
            if e:
                dup, why = e, f"{key_word(k)} ตรงกัน"
                break
    near: list[tuple[float, dict[str, Any]]] = []
    sim_keys = [k for k in keys if key_id(k) in have and k.get("match") == "similar"]
    want_near = int(cfg.get("near", 3))
    if (sim_keys or want_near) and have:
        cmp_keys = sim_keys or [k for k in keys if key_id(k) in have]
        flt: dict[str, Any] = {"bucket": bucket}
        if since is not None:
            flt["at"] = {"$gte": since}
        proj = {"label": 1, "at": 1, "flow": 1, "fields": 1, **{f"sims.{key_id(k)}": 1 for k in cmp_keys}}
        best: tuple[float, dict[str, Any], dict[str, Any]] | None = None
        mine = {key_id(k): _grams(have[key_id(k)][1]) for k in cmp_keys}  # once, not once per entry
        for e in c[ENTRIES].find(flt, proj, session=s).sort("at", DESCENDING).limit(SIMILAR_SCAN):
            sims = e.get("sims") or {}
            score, hit = 0.0, None
            for k in cmp_keys:
                kid = key_id(k)
                old = sims.get(kid)
                if old and (old == have[kid][1] or not _cannot_reach(mine[kid], old)):
                    v = likeness(have[kid][1], old, mine[kid])
                    if v > score:
                        score, hit = v, k
            if score >= NEAR:
                near.append((score, e))
            if hit is not None and hit.get("match") == "similar" and score * 100 >= int(hit.get("percent", 85)):
                if best is None or score > best[0]:
                    best = (score, e, hit)
        if dup is None and best is not None:
            dup, why = best[1], f"{key_word(best[2])} คล้ายกัน {round(best[0] * 100)}%"
        near.sort(key=lambda x: -x[0])
    return {"have": have, "dup": dup, "why": why,
            "near": [{**_entry_view(e), "percent": round(sc * 100)} for sc, e in near[:want_near]]}


def gate(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, pkt: dict[str, Any], flow: str) -> None:
    """The memory gate: look the piece up, send it out by "new" or "dup", record it when set to."""
    cfg = compiled["gates"][gid]["config"]
    c = store.central(db)
    bucket = cfg["bucket"].strip()
    piece = Piece(c, pkt)
    found = look(c, s, cfg, piece)
    have, dup = found["have"], found["dup"]
    note: dict[str, Any] = {"ถัง": bucket, "ผล": "ซ้ำ" if dup else "ใหม่"}
    if dup:
        note["ซ้ำเพราะ"] = found["why"]
        note["ชนกับ"] = _entry_view(dup)
    if found["near"]:
        note["ของเก่าที่ใกล้เคียง"] = found["near"]
    out = "dup" if dup else "new"
    if not have:
        note["เตือน"] = "ชิ้นนี้ไม่มีค่าที่ตั้งให้ใช้ดูว่าซ้ำ (" + ", ".join(key_word(k) for k in cfg["keys"]) + ") จึงไปทาง ใหม่ และไม่ได้จดลงถัง"
    elif not dup and cfg.get("record", True):
        t = q.now()
        eid = "me_" + secrets.token_hex(10)
        # the name shown in the bucket: a headline reads better than a link
        shown = [v[0] for v in have.values()]
        label = next((x for x in shown if not URLISH.match(x)), shown[0])[:200]
        c[BUCKETS].update_one({"_id": bucket}, {"$setOnInsert": {"created_at": t, "by": flow}}, upsert=True, session=s)
        reservation = {}
        if cfg.get("finish_at"):
            reservation = {"state": "reserved", "reservation_packet": pkt["_id"], "trace": pkt["trace"]}
            note.update(state="reserved", reservation_id=eid)
        c[ENTRIES].insert_one({"_id": eid, **reservation, "bucket": bucket, "at": t, "flow": flow, "run": run["_id"], "gate": gid,
                               "label": label, "fields": {kid: v[0] for kid, v in have.items()},
                               "text": " · ".join(shown)[:3000],  # what the bucket screen's search looks in
                               "sims": {kid: v[1][:2000] for kid, v in have.items()}}, session=s)
        for kid, v in have.items():
            # the same document for the same value: two gates recording it at once clash, one retries and finds it
            c[KEYS].update_one({"_id": _kdoc_id(bucket, kid, v[1])},
                               {"$set": {"bucket": bucket, "entry": eid, "at": t}}, upsert=True, session=s)
        note["จดลงถังแล้ว"] = True
    data = pkt.get("data")
    data = dict(data) if isinstance(data, dict) else ({} if data is None else {"ค่าเดิม": data})
    data["ถังจำ"] = note
    db[HITS].insert_one({"_id": pkt["_id"], "run_id": run["_id"], "gate": gid, "out": out,
                         **({"missing": True} if not have else {})}, session=s)
    from .gates import _piece
    pc = _piece(pkt)
    pc["data"] = data
    q.send(db, s, run, compiled, gid, out, [pc])



CLAIM_LABELS = ("title", "headline", "name", "topic", "หัวข้อ", "ชื่อ")


def claim(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, pkt: dict[str, Any], flow: str,
          take: int | None = None) -> bool:
    """🎫 จองคิว (phase 7 item 191; owner 25 Nov 2026: "กล่องนี้ไม่ว่าจะตั้งรันกี่ session มันก็จะไม่สนใจ มันจะรันครั้งละ 1
    เท่านั้น"): the piece brings a list; its first items no one has taken within the days set are taken (written into
    the bucket) and leave by "got", one piece each; none left = the piece leaves by "none" with why.

    Two sessions taking from the same list at the same time do not get the same item: taking writes the item's key
    document (memory_keys), the same document for the same value, inside the delivery's transaction; the second
    clashes, its delivery is tried again and then sees the item taken (the memory gate's "ตรงกัน" works the same way).
    take = instead of the gate's own number (ask). Returns whether an item went out.
    The bucket is the memory gate's: a 🛢 ถังจำ on the same bucket and key sees a taken item as "ซ้ำ"."""
    cfg = compiled["gates"][gid]["config"]
    c = store.central(db)
    bucket, field = cfg["bucket"].strip(), cfg["list"].strip()
    key = str(cfg.get("key") or "").strip()
    take = take or int(cfg.get("take", 1))
    days = int(cfg.get("within_days", 30))
    since = q.now() - timedelta(days=days) if days else None
    piece = Piece(c, pkt)
    items = _dig(piece.values, field)
    if items is None:
        piece._json_fields()
        items = _dig(piece.values, field)
    kid = f"value:{key}" if key else f"item:{field}"
    data = pkt.get("data")
    if cfg.get("keep"):
        # 📋 เก็บรายชื่อไว้ (phase 7 item 262): a list that comes in is kept, nothing is handed out · a piece with no list
        # is a "one more, please" (a run started at this gate sends one per set): it is handed out from the kept list
        if isinstance(items, list):
            goes_on = q.list_goes_on(run, compiled, gid)
            _keep_list(db, s, run, gid, pkt, flow, items, data, field, output=not goes_on)
            if goes_on:
                q.ask_after_list(db, s, run, compiled, gid, pkt, len(items))
            return False
        kept = db[LISTS].find_one({"_id": gid}, session=s)
        if not kept:
            _request_ends(db, s, run, gid, pkt, "CLAIM_NO_LIST",
                          f"🎫 {compiled['gates'][gid]['label']} ยังไม่มีรายชื่อ · รันกล่องที่ส่งรายชื่อมาให้เกตนี้ก่อน")
            return False
        items, data = kept["items"], kept.get("data")
    base = dict(data) if isinstance(data, dict) else ({} if data is None else {"ค่าเดิม": data})
    # the values sent with the piece: under "values", or the data itself (as Piece reads them)
    wrapped = isinstance(base.get("values"), dict)
    sent_values = base["values"] if wrapped else base
    note: dict[str, Any] = {"ถัง": bucket, "รายการ": field}
    got: list[tuple[int, Any, tuple[str, str]]] = []
    taken = missing = 0
    if not isinstance(items, list):
        note["เหตุ"] = f"ชิ้นนี้ไม่มีรายการ '{field}' (ต้องเป็นรายการ [ ... ] ในค่าที่แนบมา หรือในไฟล์ .json ของชิ้น)"
    else:
        seen: set[str] = set()
        for n, item in enumerate(items, 1):
            if len(got) >= take:
                break
            val = _dig(item, key) if key and isinstance(item, dict) else (None if key else item)
            if val is None or (isinstance(val, str) and not val.strip()):
                missing += 1
                continue
            shown = (val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)).strip()[:500]
            norm = normalise(val)
            if norm in seen:
                continue
            seen.add(norm)
            d = c[KEYS].find_one({"_id": _kdoc_id(bucket, kid, norm)}, session=s)
            if d and (since is None or d["at"] >= since):
                taken += 1
                continue
            got.append((n, item, (shown, norm)))
        note.update(ทั้งหมด=len(items), มีคนหยิบไปแล้ว=taken)
        if missing:
            note["ไม่มีค่า"] = f"{missing} ตัวในรายการไม่มี '{key}' จึงไม่ได้หยิบ"
        if not got:
            note["เหตุ"] = "ทุกตัวในรายการมีคนหยิบไปแล้ว" if items else "รายการว่าง"
    if pkt.get("ask") and not got:
        # the run itself asked (ask) and no one is free: that list is done, the ask leaves no trace
        db.packets.delete_one({"_id": pkt["_id"]}, session=s)
        return False
    t = q.now()
    out = []
    for n, item, (shown, norm) in got:
        eid = "me_" + secrets.token_hex(10)
        label = next((str(item[k]) for k in CLAIM_LABELS if isinstance(item, dict) and isinstance(item.get(k), str) and item[k].strip()),
                     shown)[:200]
        c[BUCKETS].update_one({"_id": bucket}, {"$setOnInsert": {"created_at": t, "by": flow}}, upsert=True, session=s)
        c[ENTRIES].insert_one({"_id": eid, "bucket": bucket, "at": t, "flow": flow, "run": run["_id"], "gate": gid,
                               "label": label, "fields": {kid: shown}, "text": shown[:3000], "sims": {kid: norm[:2000]}}, session=s)
        # the same document for the same value: two sessions taking it at once clash, one retries and finds it taken
        c[KEYS].update_one({"_id": _kdoc_id(bucket, kid, norm)}, {"$set": {"bucket": bucket, "entry": eid, "at": t}},
                           upsert=True, session=s)
        # the item is the piece now: its values (the list itself stays behind, it was the whole menu)
        values = {k: v for k, v in sent_values.items() if k not in (field, "จองคิว")}
        values.update(item if isinstance(item, dict) else {"ตัวที่ได้": item})
        mark = {**note, "ได้ตัวที่": n, "ได้": label}
        sent = ({**{k: v for k, v in base.items() if k != "values"}, "values": values, "จองคิว": mark} if wrapped
                else {**values, "จองคิว": mark})
        out.append({"items": [], "data": sent, "trace": pkt["trace"], "hops": pkt.get("hops") or {}, "origin": pkt.get("origin")})
    db[HITS].insert_one({"_id": pkt["_id"], "run_id": run["_id"], "gate": gid, "out": "got" if got else "none",
                         "n": len(got)}, session=s)
    if out:
        q.send(db, s, run, compiled, gid, "got", out)
    elif cfg.get("keep"):
        # the kept list has no one free left: the run started here has nothing more to do, it stops by itself (no
        # "หมดคิว" piece parked for each one asked: owner 4 Dec 2026 counted them as Output by mistake)
        _request_ends(db, s, run, gid, pkt, "CLAIM_EMPTY",
                      f"🎫 {compiled['gates'][gid]['label']}: รายชื่อหมดแล้ว (ทุกตัวมีคนหยิบไปแล้ว)")
    else:
        from .gates import _piece
        pc = _piece(pkt)
        pc["data"] = {**base, "จองคิว": note}
        q.send(db, s, run, compiled, gid, "none", [pc])
    return bool(got)


def ask(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], gid: str, trace: str, take: int | None = None) -> bool:
    """One more item from a 📋 kept list, asked by the run that brought the list (phase 8 item 272), not by a run started
    at the gate. False = no one is free (nothing went out, the run goes on with its other work)."""
    from .gates import _flow_name
    pkt = {"_id": q.new_id("pk"), "run_id": run["_id"], "trace": trace, "origin": None, "ask": True, "items": [], "data": None,
           "hops": {}, "created_at": q.now()}
    db.packets.insert_one(pkt, session=s)
    if not db[LISTS].find_one({"_id": gid}, {"_id": 1}, session=s):  # cleared by hand meanwhile (🗑 ล้างรายชื่อ)
        db.packets.delete_one({"_id": pkt["_id"]}, session=s)
        return False
    return claim(db, s, run, compiled, gid, pkt, _flow_name(db, s, run), take=take)


LISTS = "claim_lists"  # (factory db) {_id: gate, flow, field, items, data, n, at, run, by_packet} the kept list (item 262)


def _keep_list(db: Database, s, run: dict[str, Any], gid: str, pkt: dict[str, Any], flow: str, items: list[Any],
               data: Any, field: str, output: bool) -> None:
    """📋 the list that came in becomes the gate's list (the one before it is replaced); the piece ends here. output =
    it counts as the run's Output (one list kept = one thing done: the run of the box that makes the list stops at its
    Output); not in a run that goes on and hands the list out, whose Output is what comes of the items (item 272)."""
    base = dict(data) if isinstance(data, dict) else {}
    vals = base.get("values") if isinstance(base.get("values"), dict) else None
    # what is kept goes out with every item handed out: the piece's other values, not the list (the whole menu)
    keep_data = ({**{k: v for k, v in base.items() if k != "values"}, "values": {k: v for k, v in vals.items() if k != field}}
                 if vals is not None else {k: v for k, v in base.items() if k != field})
    t = q.now()
    db[LISTS].replace_one({"_id": gid}, {"flow": flow, "field": field, "items": items, "data": keep_data, "n": len(items),
                                         "at": t, "run": run["_id"], "by_packet": pkt["_id"]}, upsert=True, session=s)
    db.packets.update_one({"_id": pkt["_id"]}, {"$set": {"dropped": True, "drop_reason": "CLAIM_LIST_KEPT", **({"list_kept": True} if output else {})}},
                          session=s)
    db[HITS].insert_one({"_id": pkt["_id"], "run_id": run["_id"], "gate": gid, "out": "list", "n": len(items)}, session=s)


def _request_ends(db: Database, s, run: dict[str, Any], gid: str, pkt: dict[str, Any], reason: str, why: str) -> None:
    """A "one more" that gets nothing: it ends here, and a run asking set after set starts no more sets (what was handed
    out before goes on to the end, then the run is finished · not hold_run, which would hold the jobs not started yet),
    with why on the run bar (`series.empty`). A run of one ask just ends."""
    db.packets.update_one({"_id": pkt["_id"]}, {"$set": {"dropped": True, "drop_reason": reason}}, session=s)
    if not db[HITS].find_one({"_id": pkt["_id"]}, {"_id": 1}, session=s):
        db[HITS].insert_one({"_id": pkt["_id"], "run_id": run["_id"], "gate": gid, "out": "none", "n": 0}, session=s)
    cur = db.runs.find_one({"_id": run["_id"]}, {"series": 1}, session=s) or {}
    if cur.get("series"):
        db.runs.update_one({"_id": run["_id"]}, {"$set": {"series.total": cur["series"].get("launched", 0), "series.empty": why}},
                           session=s)


def _kept_marks(db: Database, doc: dict[str, Any], cfg: dict[str, Any]) -> list[tuple[Any, Any, str | None, bool]]:
    """Each item of a 📋 kept list as the gate sees it now: (item, its value to tell it by, that value normalised
    (None = the item has no such value: never handed out), taken within the days set). One reading for the gate's
    number (kept_list) and the list window (list_view), so the two always agree."""
    c = store.central(db)
    bucket, key = cfg["bucket"].strip(), str(cfg.get("key") or "").strip()
    kid = f"value:{key}" if key else f"item:{doc.get('field') or cfg['list']}"
    days = int(cfg.get("within_days", 30))
    since = q.now() - timedelta(days=days) if days else None
    rows: list[tuple[Any, Any, str | None]] = []
    for item in doc.get("items") or []:
        val = _dig(item, key) if key and isinstance(item, dict) else (None if key else item)
        rows.append((item, val, None if val is None or (isinstance(val, str) and not val.strip()) else normalise(val)))
    ids = {x: _kdoc_id(bucket, kid, x) for _, _, x in rows if x is not None}
    unique = list(dict.fromkeys(ids.values()))
    taken: set[str] = set()
    for i in range(0, len(unique), 500):
        find: dict[str, Any] = {"_id": {"$in": unique[i:i + 500]}}
        if since is not None:
            find["at"] = {"$gte": since}
        taken.update(d["_id"] for d in c[KEYS].find(find, {"_id": 1}))
    return [(item, val, x, x is not None and ids[x] in taken) for item, val, x in rows]


def kept_list(db: Database, gid: str, cfg: dict[str, Any]) -> dict[str, Any] | None:
    """The 📋 kept list as the gate's label shows it: how many, how many still free, when it came (None = none yet)."""
    doc = db[LISTS].find_one({"_id": gid}, {"items": 1, "n": 1, "at": 1, "field": 1})
    if not doc:
        return None
    free = {x for _, _, x, taken in _kept_marks(db, doc, cfg) if x is not None and not taken}
    return {"n": doc.get("n", 0), "free": len(free), "at": doc["at"].isoformat() if doc.get("at") else None}


LIST_SHOWN = 500  # items the 📋 window lists (a list of thousands is counted, not drawn)


def list_view(db: Database, gid: str, cfg: dict[str, Any]) -> dict[str, Any]:
    """📋 ดูรายชื่อ (owner 5 Dec 2026, 1.2 จองคิว · แจกข่าว ryt9 after clearing its bucket: "ไอตรงนั้นมันเซพไว้ตรงไหน
    ทำไมมันกดดูก็ไม่ได้ กดลบก็ไม่ได้"): the kept list in its order, each item handed out already or still free."""
    doc = db[LISTS].find_one({"_id": gid}, {"items": 1, "n": 1, "at": 1, "field": 1})
    if not doc:
        return {"n": 0, "free": 0, "at": None, "items": [], "more": 0}
    marks = _kept_marks(db, doc, cfg)
    rows = []
    for i, (item, val, norm, taken) in enumerate(marks[:LIST_SHOWN], 1):
        shown = "" if val is None else (val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)).strip()
        label = next((str(item[k]) for k in CLAIM_LABELS if isinstance(item, dict) and isinstance(item.get(k), str) and item[k].strip()),
                     shown or json.dumps(item, ensure_ascii=False))
        rows.append({"n": i, "label": label[:200], "key": shown[:300], "taken": taken, "no_key": norm is None})
    free = {x for _, _, x, taken in marks if x is not None and not taken}
    return {"n": doc.get("n", 0), "free": len(free), "at": doc["at"].isoformat() if doc.get("at") else None,
            "items": rows, "more": max(0, len(marks) - LIST_SHOWN)}


def clear_list(db: Database, gid: str) -> dict[str, Any]:
    """🗑 ล้างรายชื่อ: the gate forgets its kept list (its bucket, who took what, is not touched). The next list the
    box before it sends becomes the gate's list again."""
    doc = db[LISTS].find_one_and_delete({"_id": gid}, {"n": 1})
    return {"deleted": int(doc.get("n", 0)) if doc else 0}


def claim_detail(db: Database, run_id: str, gid: str) -> str:
    got = none = lists = 0
    for r in db[HITS].find({"run_id": run_id, "gate": gid}, {"out": 1, "n": 1}):
        if r.get("out") == "got":
            got += int(r.get("n") or 1)
        elif r.get("out") == "list":
            lists += 1
        else:
            none += 1
    if not (got or none or lists):
        return ""
    return " · ".join(x for x in (f"เก็บรายชื่อ {lists:,} ครั้ง" if lists else "", f"ได้คิว {got:,}" if got or none else "",
                                  f"หมดคิว {none:,}" if none else "") if x)


def finish_output(db, session, job, gid, cfg, pieces, inputs):
    """Called inside job completion. Only the original reserved piece can commit its article."""
    final = cfg["finish_at"]
    if len(pieces) != 1 or len(inputs) != 1:
        return "ต้องปิดข่าวครั้งละหนึ่งชิ้นต่อการจอง"
    p = db.packets.find_one({"_id": inputs[0]}, session=session) or {}
    # Stock.take copies a packet and records its source. Verify the original gate route
    # when a stopped finalizer resumes in a new run.
    if inputs != job["inputs"].get(final["in"]):
        return "ชิ้นปิดข่าวต้องมาจากพอร์ตที่รับการจองสำเร็จ"
    while p.get("from_stock") and not p.get("route"):
        source = db.packets.find_one({"_id": p["from_stock"], "trace": job["trace"]}, session=session)
        if not source:
            return "ไม่พบชิ้นต้นทางที่จองคีย์ก่อนหยุดงาน"
        p = source
    meta = (p.get("data") or {}) if isinstance(p.get("data"), dict) else {}
    proof = meta.get("ถังจำ") or {}
    if (p.get("route") != f"{gid}:new>{job['box']}:{final['in']}" or
            not isinstance(proof, dict) or proof.get("จดลงถังแล้ว") is not True):
        return "ชิ้นนี้ไม่มีหลักฐานจากขาใหม่ของถังจอง กรุณาตามงานที่จองสำเร็จเดิม"
    c = store.central(db)
    record = c[ENTRIES].find_one({"_id": proof.get("reservation_id"), "gate": gid, "bucket": cfg["bucket"],
                                  "trace": p.get("trace"), "state": "reserved"}, session=session)
    if not record:
        return "ไม่พบการจองที่ยังเปิดอยู่ของชิ้นนี้"
    # Bind the proof to the actual packet routed by the gate, also across a stock resume.
    hit = db[HITS].find_one({"_id": record["reservation_packet"], "gate": gid, "out": "new"}, session=session)
    if not hit:
        return "ไม่พบหลักฐานการจองในฐานข้อมูลของโรงงานนี้"
    items = pieces[0].get("items") or []
    files = {i.get("name"): i for i in items}
    required = ("article.md", "handoff.md", "packet.json")
    if any(name not in files for name in required) or len(files) != len(items):
        return "ชุดข่าวต้องมี article.md, handoff.md และ packet.json อย่างละหนึ่งไฟล์"
    if not all(files[name].get("size", 0) > 0 for name in required):
        return "พบไฟล์ว่างในชุดปิดข่าว"
    raw = _read(c, files["packet.json"]["sha256"])
    try:
        doc = json.loads((raw or b"").decode("utf-8-sig"))
    except (ValueError, UnicodeError):
        return "อ่าน packet.json ของชุดปิดข่าวไม่ได้"
    if not isinstance(doc, dict):
        return "packet.json ต้องเป็นออบเจ็กต์"
    key, ref = doc.get("event_key"), doc.get("story_ref")
    if not isinstance(key, str) or not key.strip() or not isinstance(ref, str) or not 0 < len(ref.strip()) <= 300:
        return "packet.json ต้องมี event_key และ story_ref ของชิ้นที่ส่งสำเร็จ"
    key_doc = c[KEYS].find_one({"_id": _kdoc_id(cfg["bucket"], "value:event_key", normalise(key)),
                                 "entry": record["_id"]}, session=session)
    if not key_doc:
        return "event_key ของชุดข่าวไม่ตรงกับการจอง"
    c[ENTRIES].update_one({"_id": record["_id"], "state": "reserved"},
                          {"$set": {"state": "finished", "story_ref": ref.strip(), "finished_at": q.now(),
                                    "finished_job": job["_id"], "finished_run": job["run_id"],
                                    "article_sha256": files["article.md"]["sha256"]}}, session=session)
    return None


def run_detail(db: Database, run_id: str, gid: str) -> str:
    n = {"new": 0, "dup": 0, "missing": 0}
    for r in db[HITS].aggregate([{"$match": {"run_id": run_id, "gate": gid}},
                                 {"$group": {"_id": "$out", "n": {"$sum": 1}, "m": {"$sum": {"$cond": ["$missing", 1, 0]}}}}]):
        n[r["_id"]] = r["n"]
        n["missing"] += r["m"]
    if not (n["new"] or n["dup"]):
        return ""
    return f"ใหม่ {n['new']:,} · ซ้ำ {n['dup']:,}" + (f" · ไม่มีค่า {n['missing']:,}" if n["missing"] else "")


# --------------------------------------------------------------------------- the buckets screen

def buckets(db: Database) -> list[dict[str, Any]]:
    c = store.central(db)
    counts = {r["_id"]: r for r in c[ENTRIES].aggregate([{"$group": {"_id": "$bucket", "n": {"$sum": 1}, "last": {"$max": "$at"}}}])}
    names = {b["_id"] for b in c[BUCKETS].find({}, {"_id": 1})} | set(counts)
    out = []
    for name in sorted(names):
        r = counts.get(name) or {}
        out.append({"name": name, "count": r.get("n", 0), "last": r["last"].isoformat() if r.get("last") else None})
    return out


def create(db: Database, name: str, by: str = "") -> dict[str, Any]:
    name = (name or "").strip()
    if not NAME_RE.match(name):
        raise ValueError("ชื่อถังยาว 1–60 ตัวอักษร และห้ามมี / หรือ \\")
    store.central(db)[BUCKETS].update_one({"_id": name}, {"$setOnInsert": {"created_at": q.now(), "by": by}}, upsert=True)
    return {"name": name}


def entries(db: Database, bucket: str, search: str = "", skip: int = 0, limit: int = 100) -> dict[str, Any]:
    c = store.central(db)
    flt: dict[str, Any] = {"bucket": bucket}
    if search.strip():
        word = {"$regex": re.escape(search.strip()), "$options": "i"}
        flt["$or"] = [{"label": word}, {"text": word}, {"flow": word}]
    total = c[ENTRIES].count_documents(flt)
    rows = [_entry_view(e) for e in c[ENTRIES].find(flt, {"sims": 0, "text": 0}).sort("at", DESCENDING).skip(max(0, skip)).limit(min(500, max(1, limit)))]
    return {"total": total, "entries": rows}


def remove(db: Database, bucket: str, ids: Any) -> dict[str, Any]:
    """Take entries out of the bucket: these ids, or stock.ALL = empty it (the bucket itself stays). Nothing else
    is "all": a list left out is a mistake in the caller (bodies.MemoryDelete says it out loud)."""
    from .stock import ALL
    c = store.central(db)
    if ids is ALL:
        n = c[ENTRIES].delete_many({"bucket": bucket}).deleted_count
        c[KEYS].delete_many({"bucket": bucket})
        return {"deleted": n}
    if not (isinstance(ids, list) and all(isinstance(i, str) for i in ids)):
        raise TypeError("ids: a list of entry ids, or stock.ALL")
    n = c[ENTRIES].delete_many({"bucket": bucket, "_id": {"$in": ids}}).deleted_count
    c[KEYS].delete_many({"bucket": bucket, "entry": {"$in": ids}})
    return {"deleted": n}
