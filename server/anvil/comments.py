"""💬 คำขอคำชี้แจง, the comment-request queue (phase 7 item 82; the two-box design agreed with Codex 15 Nov 2026).

A story that says something about a person or a company asks them for their side first. ANVIL never sends the
question itself: someone on the team sends it, and ANVIL keeps what was asked, who sent it, when, how, the proof of
contact, and what came back, bound to the claim in the story it is about.

- "💬 เปิดคำขอ" (a box, code only) puts every `comment_requests[]` entry of the files that pass it into this queue,
  one recipient per request, keyed by case_id + request_id: the same file passing again opens nothing twice.
- the team works the queue in the dialog "💬 คำขอคำชี้แจง": mark it sent (with proof), record an answer (full,
  partial, an explicit refusal), or that the person could not be reached.
- "💬 รวมคำตอบ" (a box, code only) writes `comment_results[]` from the queue as it is at that moment. That is the
  cutoff of that version of the story; an answer that comes after it goes, as a piece of its own, out of the box's
  "late" way out (to 7.1, where an editor decides on a follow-up or a correction), once per answer version.

No proof of sending = "รอคนส่ง", always. One queue for every factory (the central database).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .bodies import CommentAnswer, CommentFile, CommentSent, CommentUnreachable

TH = timezone(timedelta(hours=7))  # a deadline written without a time zone is Bangkok time

# the seven states (Codex 15 Nov 2026), in the order a request goes through them
STATUS = {
    "waiting_send": "รอคนส่ง",
    "sent": "ส่งแล้วรอ",
    "partial": "ตอบบางส่วน",
    "answered": "ตอบแล้ว",
    "declined": "ปฏิเสธชัดแจ้ง",
    "no_reply": "ครบกำหนดโดยไม่มีคำตอบ",
    "unreachable": "ติดต่อไม่สำเร็จ",
    "deferred": "เลื่อนถาม",  # phase 7 item 83: in deferred[], no request yet: still owed a chance to answer
    "public_statement": "คำชี้แจงจากเอกสาร",  # item 83 (owner 16 Nov 2026): heard through what the party published
    "no_public_statement": "ไม่พบคำชี้แจงที่เปิดเผย",  # ... searched readable documents and found nothing
}
OPEN = {"waiting_send", "sent", "partial"}  # a story with one of these still waits for an answer (before the deadline)
ANSWER_KINDS = {"full": "answered", "partial": "partial", "declined": "declined"}
TEXT = 4000  # characters kept of one free-text field
LONG = 40_000  # characters kept of an answer's text
FILE_MAX = 30 * 1024 * 1024


class CommentError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(d: Any) -> str | None:
    return d.isoformat() if isinstance(d, datetime) else None


def _when(raw: Any) -> datetime | None:
    """An ISO time as written (2026-11-20T17:00, 2026-11-20 17:00+07:00, …Z); no zone = Bangkok."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        d = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=TH)
    return d.astimezone(timezone.utc)


def _aware(d: Any) -> datetime | None:
    if not isinstance(d, datetime):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)  # Mongo gives times back without a zone


def _text(v: Any, n: int = TEXT) -> str:
    if v is None:
        return ""
    if not isinstance(v, str):
        v = json.dumps(v, ensure_ascii=False)
    return v.strip()[:n]


def _plain(v: Any, depth: int = 0) -> Any:
    """What a box wrote, kept as JSON (cut down: long strings, deep or long lists)."""
    if depth > 6:
        return _text(v, 500)
    if isinstance(v, dict):
        return {str(k)[:100]: _plain(x, depth + 1) for k, x in list(v.items())[:60]}
    if isinstance(v, list):
        return [_plain(x, depth + 1) for x in v[:60]]
    if isinstance(v, str):
        return v[:TEXT]
    if v is None or isinstance(v, (bool, int, float)):
        return v
    return str(v)[:500]


def key(case_id: str, request_id: str) -> str:
    return "cr_" + hashlib.sha256(f"{case_id}\x00{request_id}".encode("utf-8")).hexdigest()[:24]


def _recipient(v: Any) -> tuple[dict[str, Any] | None, str]:
    if isinstance(v, list):
        if len(v) != 1:
            return None, f"หนึ่งคำขอมีผู้รับได้คนเดียว (ได้ {len(v)}) แยกเป็นหลายคำขอ"
        v = v[0]
    if isinstance(v, str) and v.strip():
        v = {"name": v.strip()}
    if not isinstance(v, dict) or not _text(v.get("name") or v.get("org") or v.get("organization")):
        return None, "ไม่ได้บอกผู้รับ (recipient.name)"
    return {k: _text(x, 500) for k, x in v.items() if isinstance(k, str) and x not in (None, "")}, ""


def _claims(r: dict[str, Any]) -> list[str]:
    ids = r.get("claim_ids") if isinstance(r.get("claim_ids"), list) else [r.get("claim_id")]
    return [_text(x, 200) for x in ids if x not in (None, "")][:50]


def check(r: Any, case_id: str = "") -> tuple[dict[str, Any] | None, str]:
    """(the request as kept, "") or (None, why it cannot be opened)."""
    if not isinstance(r, dict):
        return None, "คำขอต้องเป็น object"
    rid = _text(r.get("request_id"), 200)
    cid = _text(r.get("case_id") or case_id, 200)
    if not rid:
        return None, "ไม่มี request_id"
    if not cid:
        return None, "ไม่มี case_id (ในคำขอหรือในแฟ้ม)"
    who, why = _recipient(r.get("recipient"))
    if who is None:
        return None, why
    # 4.4 of the FMT round (Codex, 15 Nov 2026) writes the recipient as text and the role beside it
    role = _text(r.get("role") or r.get("recipient_role"), 500)
    if role and not who.get("role"):
        who["role"] = role
    question = _text(r.get("question") or r.get("questions"), LONG)
    if not question:
        return None, "ไม่มีคำถาม (question)"
    deadline = r.get("deadline_at") or r.get("deadline")
    if deadline not in (None, "") and _when(deadline) is None:
        return None, f"กำหนดรอ {deadline!r} ไม่ใช่เวลาแบบ ISO (เช่น 2026-11-20T17:00+07:00)"
    return {
        "request_id": rid, "case_id": cid, "claim_ids": _claims(r), "claim": _text(r.get("claim")),
        # phase 7 item 83: who the desk assigned (must_ask[].recipient_id), so the box can tell who was asked; only when given,
        # so a request already in the queue is not taken as changed
        **({"recipient_id": x} if (x := _text(r.get("recipient_id") or who.get("id"), 200)) else {}),
        "sentence": _text(r.get("sentence") or r.get("draft_sentence")),
        "evidence": _plain(r.get("evidence")), "recipient": who, "question": question,
        # as_of (4.4's own name) counts only when it is a time, so a cutoff is never made up from the run time
        "cutoff_at": _text(r.get("cutoff_at") or r.get("news_cutoff_at")
                           or (r.get("as_of") if _when(r.get("as_of")) is not None else ""), 100),
        "deadline_at": _text(deadline, 100), "timezone": _text(r.get("timezone"), 60) or "Asia/Bangkok",
        "if_answered": _text(r.get("if_answered") or r.get("decision_if_answered") or r.get("change_if_answered")
                             or r.get("what_changes")),
    }, ""


def _deadline(doc: dict[str, Any]) -> datetime | None:
    return _when((doc.get("request") or {}).get("deadline_at"))


def status_of(doc: dict[str, Any], at: datetime | None = None) -> str:
    """The state now: sent (or answered in part) and the deadline passed with nothing more = no_reply."""
    s = doc.get("status") or "waiting_send"
    end = _deadline(doc)
    if s == "sent" and end is not None and (at or _now()) >= end:
        return "no_reply"
    return s


def waiting(doc: dict[str, Any], at: datetime | None = None) -> bool:
    s = status_of(doc, at)
    if s == "partial":
        end = _deadline(doc)
        return end is None or (at or _now()) < end
    return s in OPEN


# --------------------------------------------------------------------------------------------- the boxes

def open_requests(db, reqs: list[dict[str, Any]], case_id: str, where: dict[str, Any]) -> dict[str, Any]:
    """💬 เปิดคำขอ: into the queue. A request already there is not opened again; until it is sent, what the box
    wrote now replaces what it wrote before (after that, what was sent stays and the change is noted)."""
    opened, again, problems = [], [], []
    now = _now()
    seen = {"at": now, **{k: _text(where.get(k), 200) for k in ("flow", "run_id", "box")}}
    for r in reqs:
        req, why = check(r, case_id)
        if req is None:
            problems.append({"request_id": _text((r or {}).get("request_id") if isinstance(r, dict) else "", 200), "why": why})
            continue
        _id = key(req["case_id"], req["request_id"])
        old = db.comment_requests.find_one({"_id": _id}, {"request": 1, "status": 1})
        if old is None:
            try:
                db.comment_requests.insert_one({
                    "_id": _id, "case_id": req["case_id"], "request_id": req["request_id"], "request": req,
                    "status": "waiting_send", "opened_at": now, "updated_at": now, "seen": [seen], "answers": [],
                    "history": [{"at": now, "by": where.get("box") or "", "what": "เปิดคำขอ"}]})
                opened.append(req["request_id"])
                continue
            except Exception:  # opened a moment ago by another job: as "again"
                old = db.comment_requests.find_one({"_id": _id}, {"request": 1, "status": 1}) or {}
        again.append(req["request_id"])
        upd: dict[str, Any] = {"$push": {"seen": {"$each": [seen], "$slice": -50}}, "$set": {"updated_at": now}}
        if old.get("request") != req:
            if old.get("status") == "waiting_send":
                upd["$set"]["request"] = req
                upd["$push"]["history"] = {"at": now, "by": where.get("box") or "", "what": "แก้คำขอก่อนส่ง"}
            else:
                upd["$set"]["changed_after_send"] = req
                upd["$push"]["history"] = {"at": now, "by": where.get("box") or "",
                                           "what": "คำขอในแฟ้มเปลี่ยนหลังส่งแล้ว (ที่ส่งไปยังเป็นแบบเดิม)"}
        db.comment_requests.update_one({"_id": _id}, upd)
    return {"opened": opened, "again": again, "problems": problems}


def _file(f: Any) -> dict[str, Any] | None:
    if not isinstance(f, dict) or not re.fullmatch(r"[0-9a-f]{64}", str(f.get("sha256") or "")):
        return None
    return {"sha256": f["sha256"], "name": _text(f.get("name"), 200) or f["sha256"][:12],
            "size": f.get("size") if isinstance(f.get("size"), int) else None,
            "content_type": _text(f.get("content_type"), 100)}


def _answer_out(a: dict[str, Any]) -> dict[str, Any]:
    return {"answer_id": a["answer_id"], "version": a["version"], "kind": a["kind"], "received_at": a.get("received_at"),
            "responder": a.get("responder"), "role": a.get("role"), "text": a.get("text"), "file": a.get("file"),
            "attribution": a.get("attribution"), "answered_points": a.get("answered_points") or [],
            "unanswered_points": a.get("unanswered_points") or [], "claim_ids": a.get("claim_ids") or [],
            "recorded_by": a.get("recorded_by"), "recorded_at": _iso(a.get("recorded_at"))}


def result(doc: dict[str, Any], at: datetime | None = None) -> dict[str, Any]:
    """One `comment_results[]` entry: the request as it stands at `at`."""
    req = doc.get("request") or {}
    s = status_of(doc, at)
    answers = [_answer_out(a) for a in doc.get("answers") or [] if not a.get("replaced")]
    sent = doc.get("sent") or {}
    last = answers[-1] if answers else {}
    return {
        "request_id": doc["request_id"], "case_id": doc["case_id"], "claim_ids": req.get("claim_ids") or [],
        "status": STATUS[s], "status_code": s, "waiting": waiting(doc, at),
        "recipient": req.get("recipient"), "question": req.get("question"), "deadline_at": req.get("deadline_at") or None,
        "sent_at": sent.get("at"), "sent_by": sent.get("by"), "channel": sent.get("channel"),
        "proof": {"note": sent.get("proof_note"), "file": sent.get("proof_file")} if sent else None,
        "answers": answers, "unanswered_points": last.get("unanswered_points") or [],
        "attribution": last.get("attribution"), "note": doc.get("note") or None,
    }


DEFERRED_NEEDS = ("recipient_id", "claim_ids", "reason", "open_when")


def deferred_check(d: Any, case_id: str = "") -> tuple[dict[str, Any] | None, str]:
    """A deferred[] entry (item 83) as kept, or why it does not count: every field filled in."""
    if not isinstance(d, dict):
        return None, "เหตุเลื่อนต้องเป็น object"
    out = {"case_id": _text(d.get("case_id") or case_id, 200), "recipient_id": _text(d.get("recipient_id"), 200),
           "claim_ids": _claims(d), "reason": _text(d.get("reason")), "open_when": _text(d.get("open_when"))}
    gone = [k for k in DEFERRED_NEEDS if not out[k]]
    if gone:
        return None, "เหตุเลื่อนไม่ครบ ขาด " + ", ".join(gone)
    if isinstance(d.get("recipient"), (dict, str)):
        out["recipient"] = _recipient(d["recipient"])[0]
    return out, ""


def _who(m: dict[str, Any]) -> str:
    r = m.get("recipient")
    name = (r.get("name") or r.get("org")) if isinstance(r, dict) else r
    rid = _text(m.get("recipient_id"), 200)
    return f"{_text(name, 200)} ({rid})" if name and rid else _text(name, 200) or rid or "-"


NOT_FOUND = {"not_found", "อ่านแล้วไม่พบ"}
UNAVAILABLE = {"unavailable", "เปิดไม่ได้"}
COVERAGE = {"direct", "partial"}


def _day_only(raw: Any) -> bool:
    return isinstance(raw, str) and len(raw.strip()) == 10 and raw.strip()[4] == "-" and raw.strip()[7] == "-"


def _in_time(raw: Any, cutoff: datetime | None) -> tuple[bool, bool, str]:
    """(counts, time not confirmed, why not): published by the story's cutoff. A day alone on the cutoff's own day
    counts but the time stays unconfirmed (Codex 16 Nov 2026: the cutoff was 09:30:08 that morning)."""
    if not isinstance(raw, str) or not raw.strip():
        return False, False, "ไม่รู้เวลาเผยแพร่"
    if _day_only(raw):
        if cutoff is None:
            return True, True, ""
        day, cut = raw.strip(), cutoff.astimezone(TH).date().isoformat()
        return day <= cut, day == cut, "" if day <= cut else f"เผยแพร่ {day} หลังเวลาตัด"
    when = _when(raw)
    if when is None:
        return False, False, f"เวลาเผยแพร่ {raw!r} อ่านไม่ได้"
    if cutoff is not None and when > cutoff:
        return False, False, f"เผยแพร่ {raw} หลังเวลาตัด"
    return True, False, ""


def _cutoff(file: dict[str, Any]) -> datetime | None:
    run = file.get("run") if isinstance(file.get("run"), dict) else {}
    return _when(file.get("cutoff_at") or run.get("cutoff_at") or run.get("as_of"))


def _sources(file: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """source_id -> what the file knows of it: sources{} of the dossier + document_results[] of the 📄 box"""
    out: dict[str, dict[str, Any]] = {}
    src = file.get("sources")
    if isinstance(src, dict):
        out.update({str(k): v for k, v in src.items() if isinstance(v, dict)})
    elif isinstance(src, list):
        out.update({str(v.get("id") or v.get("source_id")): v for v in src
                    if isinstance(v, dict) and (v.get("id") or v.get("source_id"))})
    for r in file.get("document_results") or []:
        if isinstance(r, dict):
            for k in (r.get("source_id"), r.get("request_id")):
                if k:
                    out[str(k)] = {**out.get(str(k), {}), "document_result": r}
    return out


def _published(st: dict[str, Any], src: dict[str, Any]) -> Any:
    dr = src.get("document_result") or {}
    return st.get("published_at") or src.get("published_at") or src.get("public_from") or dr.get("published_at")


def statement_check(st: Any, file: dict[str, Any], case_id: str = "") -> tuple[dict[str, Any] | None, str]:
    """A public_statements[] row (item 83, owner 16 Nov 2026: the factory never contacts anyone, so a party is heard
    through what it has published): every field, a source the file can open again, a place in it, published by the
    cutoff. Whether the words are really that party's and really answer the claim is for 4.5 and 5.5 to read."""
    if not isinstance(st, dict):
        return None, "คำชี้แจงต้องเป็น object"
    row = {"case_id": _text(st.get("case_id") or case_id, 200), "recipient_id": _text(st.get("recipient_id"), 200),
           "claim_ids": _claims(st), "source_id": _text(st.get("source_id"), 200), "locator": _text(st.get("locator"), 500),
           "quote": _text(st.get("quote"), LONG), "how_it_answers": _text(st.get("how_it_answers")),
           "coverage": _text(st.get("coverage"), 20), "said_at": _text(st.get("said_at"), 100)}
    gone = [k for k in ("recipient_id", "claim_ids", "source_id", "locator", "quote", "how_it_answers", "coverage")
            if not row[k]]
    if gone:
        return None, "คำชี้แจงไม่ครบ ขาด " + ", ".join(gone)
    if row["coverage"] not in COVERAGE:
        return None, f"coverage ต้องเป็น direct หรือ partial (ได้ {row['coverage']!r})"
    src = _sources(file).get(row["source_id"])
    if src is None:
        return None, f"ไม่พบ {row['source_id']} ใน sources หรือผลคลังเอกสารของแฟ้ม"
    status = (src.get("document_result") or {}).get("status")
    if status not in (None, "ok"):
        return None, f"{row['source_id']} ยังเปิดไม่ได้ ({status})"
    cutoff = _cutoff(file)
    ok, unsure, why = _in_time(_published(st, src), cutoff)
    if not ok:
        return None, f"{row['source_id']}: {why}"
    if row["said_at"]:
        said_ok, _, said_why = _in_time(row["said_at"], cutoff)
        if not said_ok:
            return None, f"said_at: {said_why}"
    row["published_at"] = _text(_published(st, src), 100)
    row["time_unconfirmed"] = unsure
    return row, ""


def none_check(nf: Any, file: dict[str, Any], case_id: str = "") -> tuple[dict[str, Any] | None, str]:
    """A no_public_statement[] row: what was searched and what came of it. A document that could not be opened says
    nothing about what the party published, so it takes at least one document read with nothing found (Codex: D9
    blocked alone is never "ไม่พบคำชี้แจง")."""
    if not isinstance(nf, dict):
        return None, "ผลค้นไม่พบต้องเป็น object"
    row = {"case_id": _text(nf.get("case_id") or case_id, 200), "recipient_id": _text(nf.get("recipient_id"), 200),
           "claim_ids": _claims(nf), "searched": []}
    if not row["recipient_id"] or not row["claim_ids"]:
        return None, "ผลค้นไม่พบไม่ครบ ขาด " + ", ".join(k for k in ("recipient_id", "claim_ids") if not row[k])
    srcs = _sources(file)
    read = 0
    for x in nf.get("searched") if isinstance(nf.get("searched"), list) else []:
        if not isinstance(x, dict):
            continue
        sid, result = _text(x.get("source_id"), 200), _text(x.get("result"), 40)
        blocked = (srcs.get(sid, {}).get("document_result") or {}).get("status") not in (None, "ok")
        res = "unavailable" if (result in UNAVAILABLE or blocked) else ("not_found" if result in NOT_FOUND else result)
        row["searched"].append({"source_id": sid, "part": _text(x.get("part") or x.get("locator"), 500), "result": res})
        read += res == "not_found" and sid in srcs
    if not read:
        return None, "ยังไม่ได้อ่านเอกสารที่เปิดได้สักฉบับ (เอกสารที่เปิดไม่ได้ไม่นับว่าไม่พบ)"
    return row, ""


def must_ask_gaps(must: Any, reqs: list[Any] | None = None, deferred: Any = None, case_id: str = "",
                  file: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """The check (item 83): every party the desk listed in must_ask[], for every claim, has a public_statements[] row
    or a no_public_statement[] row that holds up. Checked in code, so the agent cannot talk its way past it. A request
    to ask someone (comment_requests / deferred) no longer counts: the factory contacts nobody (owner, 16 Nov 2026)."""
    if not isinstance(must, list):
        return [{"why": "must_ask ต้องเป็นรายการ"}]
    file = file or {}
    have: dict[tuple[str, str], set[str]] = {}
    gaps: list[dict[str, Any]] = []
    for name, fn in (("public_statements", statement_check), ("no_public_statement", none_check)):
        for x in file.get(name) if isinstance(file.get(name), list) else []:
            row, why = fn(x, file, case_id)
            if row:
                have.setdefault((row["case_id"], row["recipient_id"]), set()).update(row["claim_ids"])
            else:
                gaps.append({"recipient_id": _text(x.get("recipient_id") if isinstance(x, dict) else "", 200),
                             "claim_ids": _claims(x) if isinstance(x, dict) else [], "why": f"{name}: {why}"})
    asked = bool(reqs) or bool(deferred)
    for m in must:
        if not isinstance(m, dict):
            gaps.append({"why": "คำมอบหมายใน must_ask ต้องเป็น object"})
            continue
        cid, rid = _text(m.get("case_id") or case_id, 200), _text(m.get("recipient_id"), 200)
        if not rid:
            gaps.append({"recipient": m.get("recipient"), "why": f"คำมอบหมาย {_who(m)} ไม่มี recipient_id"})
            continue
        need, got = set(_claims(m)), have.get((cid, rid))
        short = sorted(need - (got or set())) if got is not None else sorted(need)
        if got is None or short:
            if short and got is not None:
                why = f"{_who(m)} ขาด {', '.join(short)}"
            else:
                why = f"{_who(m)} ไม่มีคำชี้แจงจากเอกสารหรือผลค้นที่ไม่พบ" + (f" ({', '.join(short)})" if short else "")
            if asked:
                why += " · คำขอ/เลื่อนถามไม่นับแล้ว เพราะโรงงานไม่ติดต่อใคร"
            gaps.append({"case_id": cid, "recipient_id": rid, "recipient": m.get("recipient"), "claim_ids": short,
                         "reason": _text(m.get("reason")), "why": why})
    return gaps


def public_results(file: Any, case_id: str = "") -> list[dict[str, Any]]:
    """💬 รวมคำตอบ: each party heard through its documents, as comment_results[] entries; none of them waits"""
    out: list[dict[str, Any]] = []
    if not isinstance(file, dict):
        return out
    for x in file.get("public_statements") if isinstance(file.get("public_statements"), list) else []:
        row, _ = statement_check(x, file, case_id)
        if row:
            out.append({"request_id": "", **row, "status": STATUS["public_statement"], "status_code": "public_statement",
                        "waiting": False, "sent_at": None, "proof": None, "answers": [],
                        "note": "เวลาเผยแพร่ยืนยันได้แค่วันที่" if row["time_unconfirmed"] else None})
    for x in file.get("no_public_statement") if isinstance(file.get("no_public_statement"), list) else []:
        row, _ = none_check(x, file, case_id)
        if row:
            out.append({"request_id": "", **row, "status": STATUS["no_public_statement"],
                        "status_code": "no_public_statement", "waiting": False, "sent_at": None, "proof": None,
                        "answers": [], "note": None})
    return out


def deferred_results(deferred: Any, case_id: str = "") -> list[dict[str, Any]]:
    """💬 รวมคำตอบ (item 83): who was deferred, as comment_results[] entries: no request yet, still owed a chance to
    answer (waiting), never counted as sent (Codex 16 Nov 2026)."""
    out = []
    for d in deferred if isinstance(deferred, list) else []:
        dd, _ = deferred_check(d, case_id)
        if dd:
            out.append({"request_id": "", **dd, "recipient": dd.get("recipient"), "status": STATUS["deferred"],
                        "status_code": "deferred", "waiting": True, "sent_at": None, "proof": None, "answers": [],
                        "note": f"ยังไม่เปิดคำขอ · {dd['reason']} · เปิดเมื่อ {dd['open_when']}"})
    return out


def collect(db, reqs: list[dict[str, Any]], case_id: str, where: dict[str, Any]) -> list[dict[str, Any]]:
    """💬 รวมคำตอบ: what each request has now. This is the cutoff of this version of the story: an answer recorded
    after it goes out of the box's "late" way out (where["late_port"]), if the box has one."""
    now = _now()
    out = []
    for r in reqs:
        rid = _text(r.get("request_id") if isinstance(r, dict) else "", 200)
        cid = _text((r.get("case_id") if isinstance(r, dict) else "") or case_id, 200)
        doc = db.comment_requests.find_one({"_id": key(cid, rid)}) if rid and cid else None
        if doc is None:
            out.append({"request_id": rid, "case_id": cid, "status": "ไม่ได้ลงคิว", "status_code": "not_opened",
                        "waiting": False, "note": "คำขอนี้ไม่ได้ผ่านกล่อง 💬 เปิดคำขอ (หรือเปิดไม่ได้) จึงยังไม่มีใครเห็นในคิว"})
            continue
        res = result(doc, now)
        out.append(res)
        db.comment_requests.update_one({"_id": doc["_id"]}, {"$push": {"collected": {"$each": [{
            "at": now, "status": res["status_code"],
            "answers": [[a["answer_id"], a["version"]] for a in res["answers"]],
            "cutoff_at": (doc.get("request") or {}).get("cutoff_at") or now.isoformat(),
            **{k: _text(where.get(k), 200) for k in ("flow", "version_id", "run_id", "box", "late_port", "news_version")},
        }], "$slice": -30}}})
    return out


# --------------------------------------------------------------------------------------------- the team's side

def listing(db, all: bool = False, limit: int = 300) -> list[dict[str, Any]]:
    q: dict[str, Any] = {} if all else {"status": {"$in": sorted(OPEN)}}
    now = _now()
    out = []
    for d in db.comment_requests.find(q).sort("updated_at", -1).limit(limit):
        res = result(d, now)
        last = (d.get("collected") or [{}])[-1]
        out.append({**res, "id": d["_id"], "request": d.get("request"), "opened_at": _iso(d.get("opened_at")),
                    "updated_at": _iso(d.get("updated_at")), "changed_after_send": d.get("changed_after_send"),
                    "flow": (d.get("seen") or [{}])[-1].get("flow"), "box": (d.get("seen") or [{}])[-1].get("box"),
                    "collected_at": _iso(last.get("at")), "late": [{k: x.get(k) for k in ("answer_id", "version", "to", "packet", "why")}
                                                                   | {"at": _iso(x.get("at"))} for x in d.get("late") or []],
                    "history": [{"at": _iso(h.get("at")), "by": h.get("by"), "what": h.get("what")} for h in (d.get("history") or [])[-30:]]})
    return out


def _get(db, cid: str) -> dict[str, Any]:
    doc = db.comment_requests.find_one({"_id": str(cid)})
    if doc is None:
        raise CommentError("ไม่พบคำขอนี้")
    return doc


def _kept(f: CommentFile | None) -> dict[str, Any] | None:
    """A file the screen picked (bodies.CommentFile), as a request keeps it."""
    return _file(f.model_dump()) if f is not None else None


def mark_sent(db, cid: str, body: CommentSent, by: str) -> dict[str, Any]:
    """Someone sent the question. Without proof of contact it stays "รอคนส่ง"."""
    doc = _get(db, cid)
    channel = _text(body.channel, 200)
    note = _text(body.proof_note)
    proof = _kept(body.proof_file)
    if not channel:
        raise CommentError("บอกช่องทางที่ส่ง (อีเมล โทรศัพท์ LINE จดหมาย …)")
    if not note and not proof:
        raise CommentError("ต้องมีหลักฐานการติดต่อ: แนบไฟล์ (ภาพอีเมลที่ส่ง ใบส่ง) หรือเขียนรายละเอียดที่ตรวจย้อนได้ "
                           "(เลขอ้างอิงอีเมล เวลาโทรและเบอร์ปลายทาง) · ไม่มีหลักฐาน = ยังเป็น \"รอคนส่ง\"")
    at = _when(body.at)
    if body.at and at is None:
        raise CommentError("เวลาส่งไม่ถูกต้อง")
    now = _now()
    at = at or now
    if at > now + timedelta(minutes=5):
        raise CommentError("เวลาส่งอยู่ในอนาคต")
    sent = {"at": at.isoformat(), "by": _text(body.by, 200) or by, "channel": channel, "proof_note": note,
            "proof_file": proof, "to": _text(body.to, 500), "recorded_by": by, "recorded_at": now}
    new = doc["status"] if doc["status"] not in ("waiting_send", "unreachable") else "sent"
    db.comment_requests.update_one({"_id": doc["_id"]}, {
        "$set": {"sent": sent, "status": new, "updated_at": now},
        "$push": {"history": {"at": now, "by": by, "what": f"บันทึกการส่ง · {channel}" + (" (แก้ครั้งก่อน)" if doc.get("sent") else "")}}})
    return result(_get(db, cid))


def mark_unreachable(db, cid: str, body: CommentUnreachable, by: str) -> dict[str, Any]:
    doc = _get(db, cid)
    note = _text(body.note)
    if not note:
        raise CommentError("บอกว่าติดต่อทางไหนแล้วไม่สำเร็จ (เช่น อีเมลตีกลับ เบอร์ไม่มีผู้รับ)")
    if doc.get("answers"):
        raise CommentError("คำขอนี้มีคำตอบแล้ว")
    now = _now()
    db.comment_requests.update_one({"_id": doc["_id"]}, {
        "$set": {"status": "unreachable", "note": note, "updated_at": now},
        "$push": {"history": {"at": now, "by": by, "what": f"ติดต่อไม่สำเร็จ · {note[:200]}"}}})
    return result(_get(db, cid))


def add_answer(db, cid: str, body: CommentAnswer, by: str) -> dict[str, Any]:
    """An answer came back (or a fix to one recorded before: answer_id → its next version). An answer that comes
    after a 💬 รวมคำตอบ already took this request goes out of that box's "late" way out."""
    doc = _get(db, cid)
    if not doc.get("sent"):
        raise CommentError("บันทึกการส่งก่อน (ใคร ส่งเมื่อไร ช่องทางไหน หลักฐาน) แล้วค่อยบันทึกคำตอบ")
    kind = body.kind  # full · partial · declined (bodies.CommentAnswer refuses anything else)
    text = _text(body.text, LONG)
    file = _kept(body.file)
    if not text and not file:
        raise CommentError("ใส่คำตอบตามต้นฉบับ หรือแนบไฟล์คำตอบ")
    responder = _text(body.responder, 300)
    if not responder:
        raise CommentError("บอกผู้ตอบ (ชื่อหรือหน่วยงาน)")
    received = _when(body.received_at)
    if body.received_at and received is None:
        raise CommentError("เวลารับคำตอบไม่ถูกต้อง")
    now = _now()
    received = received or now
    points = lambda xs: [_text(x, 1000) for x in xs if _text(x, 1000)]  # noqa: E731  (the model holds the size)
    unanswered = points(body.unanswered_points)
    if kind == "partial" and not unanswered:
        raise CommentError("ตอบบางส่วน: บอกข้อที่ยังไม่ได้ตอบ")
    answers = doc.get("answers") or []
    fix = _text(body.answer_id, 60)
    if fix:
        before = next((a for a in answers if a["answer_id"] == fix and not a.get("replaced")), None)
        if before is None:
            raise CommentError("ไม่พบคำตอบที่จะแก้")
        aid, version = fix, before["version"] + 1
    else:
        aid, version = f"ans{len({a['answer_id'] for a in answers}) + 1}", 1
    ans = {"answer_id": aid, "version": version, "kind": kind, "text": text, "file": file, "responder": responder,
           "role": _text(body.role, 300), "received_at": received.isoformat(),
           "attribution": _text(body.attribution, 1000), "answered_points": points(body.answered_points),
           "unanswered_points": unanswered, "claim_ids": points(body.claim_ids) or (doc.get("request") or {}).get("claim_ids") or [],
           "recorded_by": by, "recorded_at": now}
    status = ANSWER_KINDS[kind]
    upd: dict[str, Any] = {"$set": {"status": status, "updated_at": now}, "$push": {"history": {
        "at": now, "by": by, "what": f"{'แก้' if fix else 'บันทึก'}คำตอบ {aid} รุ่น {version} · {STATUS[status]}"}}}
    if fix:
        db.comment_requests.update_one({"_id": doc["_id"], "answers": {"$elemMatch": {"answer_id": aid, "replaced": {"$ne": True}}}},
                                       {"$set": {"answers.$.replaced": True}})
    db.comment_requests.update_one({"_id": doc["_id"]}, {**upd, "$push": {**upd["$push"], "answers": ans}})
    doc = _get(db, cid)
    late = send_late(db, doc, ans)
    return {**result(doc), "late": late}


# --------------------------------------------------------------------------------------------- after the cutoff

def send_late(db, doc: dict[str, Any], ans: dict[str, Any]) -> dict[str, Any] | None:
    """The answer came after the story's cutoff (a 💬 รวมคำตอบ took this request already): a piece of its own,
    out of that box's "late" way out, waiting at the box its pipe goes to (7.1) for "▶" there (no run, no AI here).
    Once per answer id + version."""
    last = (doc.get("collected") or [None])[-1]
    if not last:
        return None  # no story took this request yet: the next 💬 รวมคำตอบ has it
    if any(x.get("answer_id") == ans["answer_id"] and x.get("version") == ans["version"] for x in doc.get("late") or []):
        return None
    now = _now()
    mark = {"answer_id": ans["answer_id"], "version": ans["version"], "at": now}
    if not last.get("late_port") or not last.get("flow"):
        mark["why"] = "กล่อง 💬 รวมคำตอบ ที่ปิดรอบไม่มีช่องออก late ต่อไว้ บรรณาธิการต้องดูเองในหน้าต่างนี้"
        db.comment_requests.update_one({"_id": doc["_id"]}, {"$push": {"late": mark}})
        return {k: v for k, v in mark.items() if k != "at"}
    from . import queue as q
    from . import store
    from .panelstore import put_blob
    f = store.for_flow(db, last["flow"], create=False)
    if f is None:
        mark["why"] = f"ไม่พบโรงงาน {last['flow']}"
        db.comment_requests.update_one({"_id": doc["_id"]}, {"$push": {"late": mark}})
        return {k: v for k, v in mark.items() if k != "at"}
    req = doc.get("request") or {}
    sent = doc.get("sent") or {}
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", f"{doc['request_id']}-{ans['answer_id']}-v{ans['version']}")
    body = {
        "late_answer": True, "case_id": doc["case_id"], "news_version": last.get("news_version") or None,
        "news_run_id": last.get("run_id"), "cutoff_at": last.get("cutoff_at"), "collected_at": _iso(last.get("at")),
        "status_at_cutoff": STATUS.get(last.get("status") or "", last.get("status")),
        "request_id": doc["request_id"], "claim_ids": ans.get("claim_ids") or req.get("claim_ids") or [],
        "claim": req.get("claim"), "sentence": req.get("sentence"), "question": req.get("question"),
        "recipient": req.get("recipient"),
        "sent": {k: sent.get(k) for k in ("at", "by", "channel", "to", "proof_note", "proof_file")},
        "answer": {**_answer_out(ans), "file": f"คำชี้แจง/{stem}{_ext(ans['file'])}" if ans.get("file") else None},
        "status_now": STATUS[status_of(doc)],
        "for_editor": "คำตอบนี้มาหลังปิดรอบของข่าวรุ่นนี้ บรรณาธิการตัดสินว่าจะทำข่าวติดตาม หรือแก้ข่าวเดิม",
    }
    items = [{"name": "คำตอบช้า.json", **put_blob(db, json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8"))}]
    if ans.get("file"):
        items.append({"name": f"คำชี้แจง/{stem}{_ext(ans['file'])}", "sha256": ans["file"]["sha256"],
                      "size": ans["file"].get("size")})
    pid = q.new_id("pk")
    f.packets.insert_one({"_id": pid, "run_id": None, "from_run": last.get("run_id"), "trace": q.new_id("tr"),
                          "origin": {"box": last["box"], "port": last["late_port"], "job": None}, "items": items,
                          "data": {"folder": f"คำตอบช้า-{stem}"}, "hops": {}, "sink": True,
                          "sink_port": f"{last['box']}:{last['late_port']}",
                          "late_answer": {"request": doc["_id"], "answer_id": ans["answer_id"], "version": ans["version"]},
                          "created_at": q.now()})
    mark.update(to=last["flow"], packet=pid)
    db.comment_requests.update_one({"_id": doc["_id"]}, {"$push": {"late": mark, "history": {
        "at": now, "by": "ANVIL", "what": f"คำตอบมาหลังปิดรอบ ส่งออกช่อง late ของ {last['box']} ใน {last['flow']}"}}})
    return {k: v for k, v in mark.items() if k != "at"}


def _ext(f: dict[str, Any] | None) -> str:
    m = re.search(r"\.[A-Za-z0-9]{1,8}$", (f or {}).get("name") or "")
    return m.group(0).lower() if m else ".bin"


def save_file(db, data: bytes, name: str, content_type: str) -> dict[str, Any]:
    """A proof of contact or an answer's original (an email as PDF, a letter, a screenshot), kept by sha256."""
    from .panelstore import put_blob
    if not data:
        raise CommentError("ไฟล์ว่าง")
    if len(data) > FILE_MAX:
        raise CommentError(f"ไฟล์ใหญ่เกิน {FILE_MAX // 1024 // 1024} MB")
    return {**put_blob(db, data), "name": _text(name, 200) or "ไฟล์", "content_type": _text(content_type, 100)}
