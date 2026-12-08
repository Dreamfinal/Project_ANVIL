"""🧭 ดูเส้นทาง (phase 7 item 200, owner 27 Nov 2026: "บอสฉันอยากเห็นว่าข่าวชิ้นนึงมันผ่าน อะไรมาบ้าง … ผ่าน 1 2 3 4 5
ข้ามโรงงาน แล้วทำต่อ 1 2 3 4 5 … ไล่ได้ว่า แต่ละสถาณี งานออกมาเป็นอย่างไร (ต้องดูผลลัพท์ได้)").

From one piece back to where it started, station by station, across factories. Read only, and only stored facts:

- a piece knows the job that made it (origin.job; a gate's or a 📦 store's copy keeps it), the job knows the pieces
  it got (inputs), so the walk goes piece → job → the piece it got → its job … until a piece with no job: one put in
  at ▶ (origin None), one a gate's timer made, or one another factory sent (origin.from);
- a piece another factory sent: the 📥 ช่องรับ says which piece reached the send gate (from.packet, kept since this
  item); one sent before it is found by the inbox row the receiving run took (same sender run and gate, same files)
  and the sender's piece that row was made from (sent_to.id), so the news already made is followed too;
- a job that got several pieces (a pair, a box fed many at once): the walk follows the first one of its first input,
  the others are said (side) with their own packet, for a walk of their own.

Each station says what came out of it for this piece (its files and data, the files to read where the station's
words are), the run it was in, how it went (tries, time, tokens) and its last log. Who may see which factory is the
caller's (may_see): the owner every one, a team member those opened to the team; a factory not theirs is said by
name only and the walk stops there."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

from pymongo.database import Database

from . import queue as q
from . import store
from .factories import INBOX

MAX_STEPS = 300  # stations of one walk: a piece that went round a loop many times stops here, said (cut)
SIDE_SHOWN = 5  # the other pieces a job got (besides the one followed), named one by one


def piece_path(db: Database, run_id: str, packet: str, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """The way one piece of a run came, first station first. packet = a piece of that run (a result, one sitting at
    a box, one a box made); may_see(flow name) = may the caller look at that factory's runs."""
    f = q.on_run(db, run_id)
    p = f.packets.find_one({"_id": packet})
    if not p or packet_run(p) != run_id:
        raise q.QueueError(404, "PIECE_NOT_FOUND", "ไม่พบชิ้นงานนี้ในรอบนี้")
    steps, cut = _walk(db, f, p, may_see)
    return {"run_id": run_id, "packet": packet, "steps": steps, "cut": cut, "total": _total(steps)}


def stock_path(db: Database, name: str, piece: str, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """🧭 ดูเส้นทาง of any row of the 📦 window, found in this factory (owner 29 Nov 2026: "ปุ่มดูเส้นทาง มันมีให้กดแค่
    บางกล่อง … ควรดูได้หมดนะไม่ว่าจะกล่องไหน"). A run does not always say where a row lives: a 🗄 Backup's copy of what
    another factory sent says the sender's run, a copy imported by hand says none. So the walk starts here, from:
    a piece (pk_), what another factory sent still waiting in a 📥 ช่องรับ (ib_: the walk crosses to the sender at
    once), or a job not done yet (job_: the way the piece it got came, said in `note`)."""
    f = store.for_flow(db, name, create=False)
    if f is None:
        raise q.QueueError(404, "FLOW_NOT_FOUND", "ไม่พบโรงงานนี้")
    note = None
    if piece.startswith("pk_"):
        p = f.packets.find_one({"_id": piece})
    elif piece.startswith("ib_"):
        d = f[INBOX].find_one({"_id": piece, "flow": f.flow, "status": "waiting"})
        # as stock._inbox_piece carries it: the ช่องรับ made it, the sender's piece is said in origin.from
        p = d and {"_id": d["_id"], "run_id": None, "origin": {"box": d["inbox"], "port": "out", "from": d.get("from")},
                   "items": d.get("items") or [], "data": d.get("data"),
                   **({"path_saved": d["path_saved"]} if d.get("path_saved") else {})}  # put back from a 🗄 Backup
    else:
        job = f.jobs.find_one({"_id": piece, "status": "HELD"})
        p = None
        if job:
            parents, _ = _got(f, job, _compiled(f, job.get("version_id"), {}))
            label = ((_compiled(f, job.get("version_id"), {}).get("boxes") or {}).get(job["box"]) or {}).get("label") or job["box"]
            note = f"ชิ้นนี้ยังรอทำที่ {label}: ข้างล่างคือทางที่ของที่มันได้รับเดินมา"
            p = next((x for x in parents if not x.get("missing")), None)
            if p is None:
                return {"run_id": job["run_id"], "packet": piece, "steps": [], "cut": False, "total": _total([]),
                        "note": f"ชิ้นนี้ยังรอทำที่ {label} และไม่มีของที่ได้รับมาให้ไล่ (กล่องแรก หรือของที่ได้รับถูกลบไปแล้ว)"}
    if not p:
        raise q.QueueError(404, "PIECE_NOT_FOUND", "ไม่พบชิ้นนี้ในโรงงานนี้แล้ว (อาจถูกลบหรือถูกรับไปทำแล้ว ลองเปิดหน้าต่างใหม่)")
    steps, cut = _walk(db, f, p, may_see)
    return {"run_id": packet_run(p) or "", "packet": piece, "steps": steps, "cut": cut, "total": _total(steps),
            **({"note": note} if note else {})}


def _walk(db: Database, f: store.FactoryDB, p: dict[str, Any], may_see: Callable[[str], bool]) -> tuple[list[dict[str, Any]], bool]:
    """From piece p of factory f back to where it started: the stations, first one first, and whether it was cut."""
    versions: dict[tuple[str, str], dict[str, Any]] = {}
    steps: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    cut = False
    while True:
        if (f.key, p["_id"]) in seen:
            break  # never: a piece is made after the ones it came from
        seen.add((f.key, p["_id"]))
        if len([s for s in steps if s["kind"] == "box"]) >= MAX_STEPS:
            cut = True
            break
        o = p.get("origin") or {}
        if o.get("job"):
            job = f.jobs.find_one({"_id": o["job"]})
            if not job:
                # its run was cleared away: a copy a 🗄 Backup / 📥 กล่องเก็บของ kept carries the way it saved then (item 255)
                cut = _from_saved(f, p.get("path_saved"), steps, may_see) or cut
                if not p.get("path_saved"):
                    steps.append({"kind": "gone", "flow": f.flow, "why": "งานของสถานีก่อนหน้านี้ถูกลบไปแล้ว"})
                break
            compiled = _compiled(f, job.get("version_id"), versions)
            parents, n_got = _got(f, job, compiled)
            steps.append(_station(f, job, p, compiled, parents, n_got))
            if not parents:
                break
            p = parents[0]
            if p.get("missing"):
                steps.append({"kind": "gone", "flow": f.flow, "why": "ชิ้นที่สถานีนี้ได้รับถูกลบไปแล้ว"})
                break
            continue
        if o.get("from") is not None:
            sender = _sender(db, f, p, o)
            fr = o["from"] or {}
            gate = _gate_label(f, p, o.get("box"), versions)
            cross = {"kind": "cross", "flow": f.flow, "inbox": gate, "from_flow": fr.get("flow") or "",
                     "send_gate": fr.get("label") or "", "imported": bool(fr.get("imported")),
                     **({"by": fr["by"]} if fr.get("by") else {}), "file_items": _items(p), "blob_run": packet_run(p)}
            if fr.get("imported") or sender is None:
                saved = None if fr.get("imported") else (p.get("path_saved") or _saved_inbox_row(db, f, p, o))
                if saved:  # the sender's run was cleared away: the way saved when it was kept (item 255)
                    cut = _from_saved(f, saved, steps, may_see) or cut
                else:
                    steps.append({**cross, "found": False})
                break
            f2, p2 = sender
            if not may_see(f2.flow):
                steps.append({**cross, "found": True, "hidden": True})
                break
            steps.append({**cross, "found": True, "from_flow": f2.flow})
            f, p = f2, p2
            continue
        if o.get("gate") and o.get("packet"):
            # a person's answer pasted at a 📝 วางคำตอบ gate (chatbox.paste_answer, item 258): a new piece with no job,
            # made from the one that waited there; the walk goes on through that one
            steps.append({"kind": "paste", "flow": f.flow, "run_id": packet_run(p),
                          "gate": _gate_label(f, p, o["gate"], versions), "by": o.get("pasted_by") or "",
                          "items": _items(p), **q._reader_data(p), "blob_run": packet_run(p), "packet": p["_id"]})
            waited = f.packets.find_one({"_id": o["packet"]})
            if not waited:
                steps.append({"kind": "gone", "flow": f.flow, "why": "ชิ้นที่รอคำตอบอยู่ที่เกตนี้ถูกลบไปแล้ว"})
                break
            p = waited
            continue
        # no job and from no factory: put in at ▶ (origin None), made by a gate (a timer's tick), or an answer
        # pasted before item 258 (origin.gate, no packet: the piece it was made from is not known)
        gid = o.get("box") or o.get("gate")
        steps.append({"kind": "start", "flow": f.flow, "run_id": packet_run(p),
                      "gate": _gate_label(f, p, gid, versions) if gid else None,
                      "items": _items(p), **q._reader_data(p), "blob_run": packet_run(p),
                      "trace": p.get("trace"), "packet": p["_id"]})
        break
    steps.reverse()
    _rounds(steps)
    return steps, cut


def _rounds(steps: list[dict[str, Any]]) -> None:
    """ "รอบที่ n ที่ผ่านกล่องนี้" counted on this piece's own way (item 270, owner 5 Dec 2026: "ต้องการแผนแก้ไขให้มันทำงาน
    ถูกต้อง"): the how-many-th time the way came to the same box of the same run. It was counted by trace, and the pieces
    one job makes share its trace, so the 2nd and 3rd piece a box split off said round 2 and 3 though no checker sent
    them back. A way saved with a kept copy (item 255) is counted again here too, so an old wrong number is not shown."""
    seen: dict[tuple[str, str, str], int] = {}
    for s in steps:
        if s["kind"] == "box":
            k = (s.get("flow") or "", s.get("run_id") or "", s.get("box") or "")
            seen[k] = seen.get(k, 0) + 1
            s["round"] = seen[k]


# --------------------------------------------------------------------------- the way saved with a kept copy (item 255)
# Owner 3 Dec 2026: "ถ้างานเข้ากล่องแบ๊คอัพ แล้วรีกลับมา จะไม่สามารถดู "เส้นทาง" ของมันได้อีกเลย … หรือเป็นเพราะการที่ฉันเคลีย
# database" → "ทำทั้ง Backup และเก็บของ". A copy in a 🗄 Backup or a 📥 กล่องเก็บของ has no run (run_id None), so it outlives
# the runs the owner clears away; the way it came lived only in those runs' jobs. So the way is saved with the copy when
# it is kept (`path_saved`), passed on to what is made of it with no job between (↩ put back, taken by a run, ↻ redo),
# and _walk reads it where the jobs are gone. Its files are named in `files`: blobs.sweep keeps a file named anywhere,
# and the team web reads them through the factory (team_flow_blob → saved_names).

def save_path(db: Database, f: store.FactoryDB, p: dict[str, Any], label: str) -> dict[str, Any] | None:
    """The way piece p of factory f came, to keep with a copy made of it in label (a backup or store box). None = no
    station to keep (put in at ▶ with nothing before, or already gone). Every factory on the way is kept: who may see
    which is decided when it is read (_from_saved)."""
    steps, cut = _walk(db, f, p, lambda _flow: True)
    steps = [_lean(s) for s in steps if s["kind"] != "saved"]  # an older save's steps stay, its heading goes
    if not any(s["kind"] in ("box", "cross") for s in steps):
        return None
    files = sorted({it["sha256"] for s in steps for it in _named(s) if it.get("sha256")})
    return {"at": q.now(), "label": label, "steps": steps, "cut": cut, "files": files}


def _lean(s: dict[str, Any]) -> dict[str, Any]:
    """A step as kept: without its log (long, and its file would be kept for ever) or a heading's own fields."""
    return {k: v for k, v in s.items() if k not in ("log", "saved")}


def _named(s: dict[str, Any]) -> list[dict[str, Any]]:
    """The files a step shows (what it made, got, carried across, what its other inputs were)."""
    return ((s.get("items") or []) + (s.get("got_items") or []) + (s.get("file_items") or [])
            + [it for x in s.get("side") or [] for it in x.get("items") or []])


def _from_saved(f: store.FactoryDB, saved: dict[str, Any] | None, steps: list[dict[str, Any]],
                may_see: Callable[[str], bool]) -> bool:
    """Put the saved way onto steps (walked backwards: last station first), after a heading that says so, as far as
    the caller may see: a factory not theirs is said by name and the way stops there. Whether it was cut."""
    if not saved or not saved.get("steps"):
        return False
    steps.append({"kind": "saved", "flow": f.flow, "label": saved.get("label") or "", "at": _iso(saved.get("at"))})
    for s in reversed(saved["steps"]):
        if s["kind"] == "cross" and s.get("found") and not s.get("hidden") and not may_see(s.get("from_flow") or ""):
            steps.append({**s, "hidden": True, "saved": True})
            return False
        if s["kind"] in ("box", "start") and not may_see(s.get("flow") or ""):
            return False
        steps.append({**s, "saved": True})
    return bool(saved.get("cut"))


def _saved_inbox_row(db: Database, f: store.FactoryDB, p: dict[str, Any], o: dict[str, Any]) -> dict[str, Any] | None:
    """A piece a run took from a 📥 ช่องรับ, put back there from a 🗄 Backup (↩ คืนที่เดิม): the inbox row this run
    took, with the same files and data, carries the saved way (factories._deliver makes the piece without it)."""
    took = packet_run(p)
    if not took:
        return None
    files = sorted(it.get("sha256") or "" for it in p.get("items") or [])
    for row in store.central(db)[INBOX].find({"flow": f.flow, "inbox": o.get("box"), "run_id": took,
                                              "path_saved": {"$exists": True}}, {"items": 1, "data": 1, "path_saved": 1}).limit(500):
        if sorted(it.get("sha256") or "" for it in row.get("items") or []) == files and row.get("data") == p.get("data"):
            return row["path_saved"]
    return None


def saved_names(db: Database, f: store.FactoryDB, sha: str, may_see: Callable[[str], bool]) -> bool:
    """Is this file one a station shows on a way saved with a copy of this factory, at a station the caller may see?"""
    rows = list(f.packets.find({"path_saved.files": sha}, {"path_saved": 1}).limit(20))
    rows += list(store.central(db)[INBOX].find({"flow": f.flow, "path_saved.files": sha}, {"path_saved": 1}).limit(20))
    for row in rows:
        shown: list[dict[str, Any]] = []
        _from_saved(f, row.get("path_saved"), shown, may_see)
        if any(it.get("sha256") == sha for s in shown if not s.get("hidden") for it in _named(s)):
            return True
    return False


def _total(steps: list[dict[str, Any]]) -> dict[str, Any]:
    boxes = [s for s in steps if s["kind"] == "box"]
    return {"stations": len(boxes),
            "factories": len({s["flow"] for s in steps if s["kind"] in ("box", "start")}),
            "again": sum(1 for s in boxes if s["round"] > 1),
            "tokens": sum(int((s.get("metrics") or {}).get("tokens") or 0) for s in boxes),
            "seconds": round(sum(float((s.get("metrics") or {}).get("seconds") or 0) for s in boxes), 1)}


def packet_run(p: dict[str, Any]) -> str | None:
    """The run a piece is of: a 📦 store's copy has none of its own, it says the run it came from (from_run)."""
    return p.get("run_id") or p.get("from_run")


def _compiled(f: store.FactoryDB, vid: str | None, versions: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    key = (f.key, vid or "")
    if key not in versions:
        try:
            versions[key] = q._version(f, vid)["compiled"] if vid else {}
        except q.QueueError:
            versions[key] = {}  # its version is gone: boxes are named by their id
    return versions[key]


def _gate_label(f: store.FactoryDB, p: dict[str, Any], gid: str | None, versions: dict[tuple[str, str], dict[str, Any]]) -> str:
    run = f.runs.find_one({"_id": packet_run(p)}, {"version_id": 1}) if packet_run(p) else None
    # what waits in a 📥 ช่องรับ is of no run yet: the gate is named as the factory's newest version names it
    top = None if run else f.flow_versions.find_one({}, {"_id": 1}, sort=[("created_at", -1)])
    gates = (_compiled(f, (run or {}).get("version_id") or (top or {}).get("_id"), versions).get("gates") or {})
    return ((gates.get(gid or "") or {}).get("label")) or (gid or "")


def _got(f: store.FactoryDB, job: dict[str, Any], compiled: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """The pieces the job got, the one to follow first (its first input's first piece, in the box's input order),
    at most SIDE_SHOWN others after it; and how many it got. A piece no longer kept is {"_id", "missing": True}."""
    order = [i["id"] for i in ((compiled.get("boxes") or {}).get(job["box"]) or {}).get("inputs") or []]
    inputs = job.get("inputs") or {}
    ports = [x for x in order if x in inputs] + [x for x in inputs if x not in order]
    ids = [(port, pid) for port in ports for pid in inputs[port] or []]
    shown = ids[:SIDE_SHOWN + 1]
    have = {d["_id"]: d for d in f.packets.find({"_id": {"$in": [pid for _, pid in shown]}})}
    return ([{**have[pid], "_port": port} if pid in have else {"_id": pid, "_port": port, "missing": True} for port, pid in shown],
            len(ids))


def _station(f: store.FactoryDB, job: dict[str, Any], made: dict[str, Any], compiled: dict[str, Any],
             parents: list[dict[str, Any]], n_got: int) -> dict[str, Any]:
    """One station: the job, what came out of it for this piece (made), what it got."""
    spec = (compiled.get("boxes") or {}).get(job["box"]) or {}
    outs = {x["id"]: x.get("name") or x["id"] for x in spec.get("outputs") or []}
    ins = {x["id"]: x.get("name") or x["id"] for x in spec.get("inputs") or []}
    port = (made.get("origin") or {}).get("port")
    run = f.runs.find_one({"_id": job["run_id"]}, {"created_at": 1}) or {}
    first = parents[0] if parents else None
    last_log = (job.get("logs") or [None])[-1]
    return {
        "kind": "box", "flow": f.flow, "run_id": job["run_id"], "run_at": _iso(run.get("created_at")),
        "box": job["box"], "label": spec.get("label") or job["box"], "job_id": job["_id"], "trace": job.get("trace"),
        "status": job["status"], "attempt": job.get("attempt") or 0, "max_attempts": job.get("max_attempts") or 0,
        "round": 1,  # counted on the piece's own way when the walk is done (_rounds)
        "metrics": job.get("metrics"), "finished_at": _iso(job.get("finished_at")),
        "error": (q._reader_error(job) or {}).get("text") if job["status"] != "DONE" else None,
        "log": q._public_log(last_log),
        # what came out for this piece: files the station's words are in, its data (cut), by which output
        "packet": made["_id"], "out_port": outs.get(port, port), "on_fail": bool(job.get("failed_to")) and port == job.get("failed_to"),
        "items": _items(made), **q._reader_data(made),
        # the files it got on the way followed: to show what this station itself added to them
        "got_items": _items(first) if first and not first.get("missing") else [],
        "got_port": ins.get(first["_port"], first["_port"]) if first else None,
        "side": [{"packet": x["_id"], "port": ins.get(x["_port"], x["_port"]), "missing": bool(x.get("missing")),
                  **({} if x.get("missing") else {"from": _made_by(f, x, compiled), "items": _items(x)})}
                 for x in parents[1:SIDE_SHOWN + 1]],
        "side_more": max(n_got - 1 - SIDE_SHOWN, 0),
        # the files are read through this run (the team web's /api/team/runs/{run}/blobs/{sha} checks it has them)
        "blob_run": job["run_id"],
    }


def _made_by(f: store.FactoryDB, p: dict[str, Any], compiled: dict[str, Any]) -> str:
    """The station a piece another way came from, by name ("" = put in at ▶ / from another factory)."""
    o = p.get("origin") or {}
    if not o.get("box"):
        return ""
    spec = (compiled.get("boxes") or {}).get(o["box"]) or (compiled.get("gates") or {}).get(o["box"]) or {}
    return spec.get("label") or o["box"]


def _sender(db: Database, f: store.FactoryDB, p: dict[str, Any], o: dict[str, Any]) -> tuple[store.FactoryDB, dict[str, Any]] | None:
    """The piece another factory sent that became p, and that factory (None = not known: imported by hand, or the
    sending run / piece is gone)."""
    fr = o.get("from") or {}
    if fr.get("imported") or not fr.get("run"):
        return None
    try:
        f2 = q.on_run(db, fr["run"])
    except q.QueueError:
        return None
    if fr.get("packet"):
        sent = f2.packets.find_one({"_id": fr["packet"]})
        return (f2, sent) if sent else None
    # sent before the sender said its piece: the inbox row this run took, with the same files and data, and the
    # piece of the sending run that row was made from (factories.arrive marks it sent_to.id)
    files = sorted(it.get("sha256") or "" for it in p.get("items") or [])
    took = packet_run(p)
    for row in store.central(db)[INBOX].find({"from.run": fr["run"], "from.gate": fr.get("gate"), "inbox": o.get("box"),
                                              "run_id": took}, {"items": 1, "data": 1}).limit(500):
        if sorted(it.get("sha256") or "" for it in row.get("items") or []) != files or row.get("data") != p.get("data"):
            continue
        sent = f2.packets.find_one({"run_id": fr["run"], "sent_to.id": row["_id"]})
        if sent:
            return f2, sent
    return None


# --------------------------------------------------------------------------- the way, asked by a running box

TAG = "piece-path"  # a box asks for it in "requires" (its script then gets ANVIL_PATH_URL); a worker that can offers it
JOB_PIECES = 60  # the pieces of one job walked back (an AND gate can hand a box many at once): the rest are counted


def job_paths(db: Database, job_id: str, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """🧭 ดูเส้นทาง of every piece a running job got (phase 7 item 222, owner 29 Nov 2026: a box "ทำรีพอท" — "งาน
    อะไรที่ไหลเข้ากล่องนี้ มันจะกลายเป็นรีพอท html ให้ export ไปอ่านได้"). A box sees only the files it got; where
    they came from, station by station, is what a report of them needs. Read only: the pieces of this job and the
    ones they came from, each with its input (port, the AND leg it came in on) and its walk as piece_path gives it."""
    f = q.on_job(db, job_id)
    job = f.jobs.find_one({"_id": job_id}, {"inputs": 1, "box": 1, "version_id": 1, "run_id": 1, "trace": 1}) or {}
    compiled = _compiled(f, job.get("version_id"), {})
    boxes = compiled.get("boxes") or {}
    ins = {x["id"]: x.get("name") or x["id"] for x in (boxes.get(job.get("box")) or {}).get("inputs") or []}
    ids = [(port, pid) for port, lst in (job.get("inputs") or {}).items() for pid in lst or []]
    have = {d["_id"]: d for d in f.packets.find({"_id": {"$in": [pid for _, pid in ids[:JOB_PIECES]]}})}
    pieces = []
    for port, pid in ids[:JOB_PIECES]:
        p = have.get(pid)
        if p is None:
            pieces.append({"packet": pid, "port": ins.get(port, port), "missing": True})
            continue
        steps, cut = _walk(db, f, p, may_see)
        pieces.append({"packet": pid, "port": ins.get(port, port), **({"leg": p["leg"]} if p.get("leg") else {}),
                       "items": _items(p), "data": p.get("data"), "steps": steps, "cut": cut, "total": _total(steps)})
    return {"job": job_id, "flow": f.flow, "pieces": pieces, "more": max(len(ids) - JOB_PIECES, 0),
            "story": _story(f, job, boxes)}


def _story(f: store.FactoryDB, job: dict[str, Any], boxes: dict[str, Any]) -> list[dict[str, Any]]:
    """Every station this story (trace) came to in this run of this factory, first first, and by which way it left
    it: so a way that did not reach the box (held at 3.2, still at 3.1) is said by what is known, not guessed."""
    if not job.get("run_id") or not job.get("trace"):
        return []
    jobs = list(f.jobs.find({"run_id": job["run_id"], "trace": job["trace"], "_id": {"$ne": job["_id"]}},
                            {"box": 1, "status": 1, "created_at": 1, "finished_at": 1}).sort("created_at", 1).limit(MAX_STEPS))
    outs: dict[str, set[str]] = {}
    for p in f.packets.find({"origin.job": {"$in": [j["_id"] for j in jobs]}}, {"origin": 1}):
        outs.setdefault(p["origin"]["job"], set()).add(p["origin"].get("port") or "")
    rows = []
    for j in jobs:
        spec = boxes.get(j["box"]) or {}
        names = {x["id"]: x.get("name") or x["id"] for x in spec.get("outputs") or []}
        rows.append({"box": j["box"], "label": spec.get("label") or j["box"], "status": j["status"],
                     "at": _iso(j.get("finished_at") or j.get("created_at")),
                     "out": sorted(names.get(x, x) for x in outs.get(j["_id"], ()))})
    return rows


def job_file_named(db: Database, job_id: str, sha: str, may_see: Callable[[str], bool]) -> bool:
    """Is this file one of the ways job_paths gives (a file a station on them got or made)? Only those are read."""
    for pc in job_paths(db, job_id, may_see)["pieces"]:
        named = list(pc.get("items") or [])
        for s in pc.get("steps") or []:
            named += (s.get("items") or []) + (s.get("got_items") or []) + (s.get("file_items") or [])
            named += [it for x in s.get("side") or [] for it in x.get("items") or []]
        if any(it.get("sha256") == sha for it in named):
            return True
    return False


def _items(p: dict[str, Any] | None) -> list[dict[str, Any]]:
    return [q._reader_item(it) for it in (p or {}).get("items") or []]


def _iso(t: Any) -> str | None:
    return t.isoformat() if isinstance(t, datetime) else None


# --------------------------------------------------------------------------- 🌳 Family tree (item 270)
# Owner 5 Dec 2026, of 🧭 ดูเส้นทาง: "ไม่มีมุมมองเดินหน้า ว่าข่าวแม่แตกเป็นกี่ชิ้น ตอนนี้อยู่ไหน … ต้องการแผนแก้ไขให้มันทำงาน
# ถูกต้อง" → "เอาทางนี้ แต่เปลี่ยนชื่อเป็น family tree". One raw news can become several stories, a story several articles,
# across factories; the path walks one piece back, this walks the whole family down from where it started.
#
# A node is one piece as a station made it, with its copies: what one job made by one output, the n-th of them
# (origin.job + origin.n: a gate's or a store's copy keeps it), or a piece with no job (put in at ▶, made by a gate,
# taken in from another factory: run + trace), or an answer pasted at a 📝 gate (origin.packet). Its children: what the
# jobs that took it made (jobs.took, item 270; a job from before it is found by its run and trace and the pieces it
# got), what another factory made of it (sent_to → origin.from.packet), an answer pasted for it. Where it is now is
# said by the places its copies stopped (a store, a closed valve, the end of the board …) or the job not done with it.

TREE_MAX = 300  # nodes of one tree: a bigger family is cut, said (cut)
_JOB = {"box": 1, "version_id": 1, "run_id": 1, "status": 1, "created_at": 1, "inputs": 1}
_PIECE = {"items": 1, "data": 1, "origin": 1, "run_id": 1, "from_run": 1, "trace": 1, "sink": 1, "sink_port": 1,
          "kept": 1, "dropped": 1, "drop_reason": 1, "sent_in": 1, "deleted": 1, "sent_to": 1, "created_at": 1,
          "passed": 1, "moved_to": 1}
_STOP = {  # why a copy stopped where it is: (words, state)
    "VALVE_CLOSED": ("รอหน้าวาล์วที่ปิดอยู่", "stop"), "OUT_OF_RANGE": ("หยุดที่ปลายช่วงของรอบ", "stop"),
    "BOX_FULL": ("รอหน้ากล่องที่ได้ผลครบแล้ว", "stop"), "BOX_FULL_BACK": ("รอหน้ากล่องที่ได้ผลครบแล้ว", "stop"),
    "HOP_LIMIT": ("วนเกินจำนวนรอบที่ท่อยอม จึงหยุด", "gone"), "XOR_LATE": ("มาช้า อีกทางไปก่อนแล้ว", "gone"),
    "CLAIM_LIST_KEPT": ("เก็บเป็นรายชื่อของเกตจองคิว", "end"),
}
_JOB_STATE = {  # a job that took the piece and made nothing (yet): (words, state)
    "READY": ("รอคิวที่", "wait"), "HELD": ("พักไว้ที่", "wait"), "HOLD": ("พักไว้ที่", "wait"),
    "CLAIMED": ("กำลังทำที่", "work"), "FAILED": ("พังที่", "fail"), "DEAD": ("พังที่", "fail"),
    "CANCELLED": ("ยกเลิกที่", "gone"), "DONE": ("ทำเสร็จแต่ไม่มีชิ้นออกที่", "end"),
}


def family_tree(db: Database, name: str, piece: str, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """🌳 the family piece belongs to, from where it started down to every piece made of it, across factories, as far
    as the caller may see. piece = a row of the 📦 window or a piece of a run of factory name (pk_ / ib_ / job_)."""
    f = store.for_flow(db, name, create=False)
    if f is None:
        raise q.QueueError(404, "FLOW_NOT_FOUND", "ไม่พบโรงงานนี้")
    here_f, here = _tree_start(db, f, piece)
    root_f, root = _root(db, here_f, here, may_see)
    versions: dict[tuple[str, str], dict[str, Any]] = {}
    nodes: list[dict[str, Any]] = []
    at: dict[tuple[Any, ...], int] = {}
    todo: list[tuple[store.FactoryDB, dict[str, Any], int | None]] = [(root_f, root, None)]
    while todo and len(nodes) < TREE_MAX:
        tf, p, parent = todo.pop(0)
        key = (tf.key, *_key(p))
        if key in at:  # a job that got this piece and another one (a pair): said once, the other parent named
            if parent is not None and at[key] != parent:
                nodes[at[key]]["also_from"].append(parent)
                nodes[parent]["children"].append(at[key])
            continue
        members = _members(tf, p)
        node = _tree_node(tf, p, members, len(nodes), parent, versions)
        node["here"] = here_f.key == tf.key and any(m["_id"] == here["_id"] for m in members)
        at[key] = node["id"]
        nodes.append(node)
        if parent is not None:
            nodes[parent]["children"].append(node["id"])
        todo += [(cf, c, node["id"]) for cf, c in _below(db, tf, members, node, versions, may_see)]
    _again(nodes)
    return {"root": 0, "nodes": nodes, "cut": bool(todo), "summary": _tree_summary(nodes)}


def _again(nodes: list[dict[str, Any]]) -> None:
    """Children of one piece at the same station by the same way out: made by one job = the piece split (a box made
    several); made by another job or run = the station did it again (▶ again, ↻, ทำต่อของที่คา): again = 1, 2 …
    (0 = the first time), so a redo is not read as a split."""
    for n in nodes:
        groups: dict[tuple[str, str, str], list[str]] = {}
        for cid in n["children"]:
            c = nodes[cid]
            if c["parent"] != n["id"]:
                continue
            g = groups.setdefault((c["flow"], c["label"], c["port"]), [])
            if c["made_by"] not in g:
                g.append(c["made_by"])
            c["again"] = g.index(c["made_by"])


def _tree_start(db: Database, f: store.FactoryDB, piece: str) -> tuple[store.FactoryDB, dict[str, Any]]:
    """The piece the tree is asked from: a piece; what waits in a 📥 ช่องรับ (the piece the other factory sent it from);
    a job not done yet (the first piece it got)."""
    p: dict[str, Any] | None = None
    if piece.startswith("pk_"):
        p = f.packets.find_one({"_id": piece}, _PIECE)
    elif piece.startswith("ib_"):
        d = f[INBOX].find_one({"_id": piece, "flow": f.flow}) or {}
        fr = d.get("from") or {}
        if fr.get("run") and fr.get("packet"):
            try:
                f2 = q.on_run(db, fr["run"])
            except q.QueueError:
                f2 = None
            sent = f2.packets.find_one({"_id": fr["packet"]}, _PIECE) if f2 is not None else None
            if f2 is not None and sent:
                return f2, sent
        if d:
            raise q.QueueError(404, "PIECE_NOT_FOUND", "ชิ้นนี้นำเข้ามาเองหรือส่งมาก่อนมีปุ่มนี้ จึงไม่มีครอบครัวให้ไล่")
    else:
        job = f.jobs.find_one({"_id": piece}, _JOB)
        first = next((pid for lst in (job or {}).get("inputs", {}).values() for pid in lst or []), None)
        p = f.packets.find_one({"_id": first}, _PIECE) if first else None
    if not p:
        raise q.QueueError(404, "PIECE_NOT_FOUND", "ไม่พบชิ้นนี้ในโรงงานนี้แล้ว (อาจถูกลบหรือถูกรับไปทำแล้ว ลองเปิดหน้าต่างใหม่)")
    return f, p


def _root(db: Database, f: store.FactoryDB, p: dict[str, Any],
          may_see: Callable[[str], bool]) -> tuple[store.FactoryDB, dict[str, Any]]:
    """Up from p the way 🧭 goes (the first piece a job got, the piece another factory sent, the piece an answer was
    pasted for) to where it started, staying in factories the caller may see."""
    seen: set[tuple[str, str]] = set()
    versions: dict[tuple[str, str], dict[str, Any]] = {}
    while (f.key, p["_id"]) not in seen and len(seen) < MAX_STEPS:
        seen.add((f.key, p["_id"]))
        o = p.get("origin") or {}
        if o.get("job"):
            job = f.jobs.find_one({"_id": o["job"]}, _JOB)
            if not job:
                break
            parents, _ = _got(f, job, _compiled(f, job.get("version_id"), versions))
            first = next((x for x in parents if not x.get("missing")), None)
            if first is None:
                break  # a first box: what it made is where the family starts
            p = first
            continue
        if o.get("from") is not None:
            sender = _sender(db, f, p, o)
            if sender is None or not may_see(sender[0].flow):
                break
            f, p = sender
            continue
        if o.get("gate") and o.get("packet"):
            waited = f.packets.find_one({"_id": o["packet"]})
            if not waited:
                break
            p = waited
            continue
        break
    return f, p


def _key(p: dict[str, Any]) -> tuple[Any, ...]:
    """Which node a piece is of (see the heading above)."""
    o = p.get("origin") or {}
    if o.get("job"):
        n = o.get("n")
        # a piece made before origin.n (item 259): its copies are told by the same output and the same files
        return ("j", o["job"], n if n is not None else f"{o.get('port')}|{_shas(p)}")
    if o.get("packet"):
        return ("x", o["packet"])
    return ("s", packet_run(p) or "", p.get("trace") or p["_id"])


def _shas(p: dict[str, Any]) -> str:
    return ",".join(sorted(str(it.get("sha256") or "") for it in p.get("items") or []))


def _members(f: store.FactoryDB, p: dict[str, Any]) -> list[dict[str, Any]]:
    """The piece and its copies (the same node), the piece itself first."""
    k = _key(p)
    if k[0] == "j":
        find: dict[str, Any] = {"origin.job": k[1], **({"origin.n": k[2]} if isinstance(k[2], int) else {})}
    elif k[0] == "x":
        find = {"origin.packet": k[1]}
    elif k[1]:
        find = {"run_id": k[1], "trace": k[2]}
    else:
        return [p]
    rest = [x for x in f.packets.find(find, _PIECE).limit(500) if x["_id"] != p["_id"] and _key(x) == k]
    return [p, *rest]


def _tree_node(f: store.FactoryDB, p: dict[str, Any], members: list[dict[str, Any]], nid: int, parent: int | None,
               versions: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    o = p.get("origin") or {}
    label, port = "", ""
    if o.get("job"):
        job = f.jobs.find_one({"_id": o["job"]}, _JOB) or {}
        spec = (_compiled(f, job.get("version_id"), versions).get("boxes") or {}).get(o.get("box") or "") or {}
        label = spec.get("label") or o.get("box") or ""
        port = next((x.get("name") or x["id"] for x in spec.get("outputs") or [] if x["id"] == o.get("port")), o.get("port") or "")
    elif o.get("packet"):
        label = f"📝 วางคำตอบที่ {_gate_label(f, p, o.get('gate'), versions)}"
    elif o.get("from") is not None:
        fr = o.get("from") or {}
        gate = _gate_label(f, p, o.get("box"), versions)
        label = f"📥 นำเข้าเองที่ {gate}" if fr.get("imported") else f"📥 รับจาก {fr.get('flow') or 'โรงงานอื่น'} ที่ {gate}"
    elif o.get("box"):
        label = f"▶ เริ่มจาก {_gate_label(f, p, o.get('box'), versions)}"
    else:
        label = "▶ ของที่ใส่ตอนกดรัน"
    return {"id": nid, "parent": parent, "also_from": [], "children": [], "flow": f.flow, "run_id": packet_run(p),
            "packet": p["_id"], "label": label, "port": port, "title": _title(p), "copies": len(members), "places": [],
            # which job (or run, for a piece with no job) made it: tells a split from a redo (_again)
            "made_by": o.get("job") or f"run:{packet_run(p) or ''}", "again": 0}


def _title(p: dict[str, Any]) -> str:
    """A few words that tell a piece from its siblings: a title it carries, else its first file's name."""
    d = p.get("data")
    if isinstance(d, dict):
        for k in ("title", "หัวข่าว", "หัวเรื่อง", "ชื่อเรื่อง", "headline", "เรื่อง", "name"):
            v = d.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()[:120]
    names = [str(it.get("name") or "") for it in p.get("items") or []]
    return next((n for n in names if n and not n.startswith("_") and not n.endswith(".json")), names[0] if names else "")


def _below(db: Database, f: store.FactoryDB, members: list[dict[str, Any]], node: dict[str, Any],
           versions: dict[tuple[str, str], dict[str, Any]],
           may_see: Callable[[str], bool]) -> list[tuple[store.FactoryDB, dict[str, Any]]]:
    """The pieces made of this node (one of each child node), oldest first; where its copies stopped goes in
    node["places"]."""
    ids = [m["_id"] for m in members]
    idset = set(ids)
    jobs = {j["_id"]: j for j in f.jobs.find({"took": {"$in": ids}}, _JOB).limit(500)}
    # a job from before jobs.took: in the same run and story (trace), and it got one of these pieces
    for run, trace in {(m.get("run_id"), m.get("trace")) for m in members if m.get("run_id") and m.get("trace")}:
        for j in f.jobs.find({"run_id": run, "trace": trace}, _JOB).limit(500):
            if j["_id"] not in jobs and any(pid in idset for lst in (j.get("inputs") or {}).values() for pid in lst or []):
                jobs[j["_id"]] = j
    kids: list[tuple[store.FactoryDB, dict[str, Any]]] = []
    places: list[tuple[str, str]] = []
    for j in sorted(jobs.values(), key=lambda j: j.get("created_at") or q.now()):
        made = _one_each(f.packets.find({"origin.job": j["_id"]}, _PIECE).limit(500))
        if made:
            kids += [(f, x) for x in made]
            continue
        spec = (_compiled(f, j.get("version_id"), versions).get("boxes") or {}).get(j["box"]) or {}
        words, state = _JOB_STATE.get(j.get("status") or "", (f"{j.get('status')} ที่", "wait"))
        places.append((f"{words} {spec.get('label') or j['box']}", state))
    kids += [(f, x) for x in _one_each(f.packets.find({"origin.packet": {"$in": ids}}, _PIECE).limit(200))]
    for m in members:
        if m.get("sent_to"):
            got, place = _sent(db, m, may_see)
            kids += got
            if place:
                places.append(place)
        elif m.get("deleted"):
            places.append(("ถูกลบแล้ว", "gone"))
        elif m.get("passed") or m.get("moved_to"):
            continue  # let out of a store along its pipes, or taken into a 📥 กล่องเก็บของ: its copy goes on from there
        elif m.get("sink"):
            places.append(_parked(f, m, versions))
        elif m.get("dropped") or m.get("drop_reason"):
            r = m.get("drop_reason") or ""
            if r == "SENT_IN":
                places.append((f"รอกด ▶ ที่ {_node_label(f, m, m.get('sent_in') or '', versions)}", "stop"))
            else:
                places.append(_STOP.get(r, (f"หยุด ({r or 'ไม่ทราบเหตุ'})", "stop")))
    if not kids and not places:
        places.append(("อยู่ระหว่างทาง (รอคู่ที่เกต หรือรอเวลาของเกต)", "wait"))
    counted: dict[tuple[str, str], int] = {}
    for x in places:
        counted[x] = counted.get(x, 0) + 1
    node["places"] = [{"text": t, "state": s, "n": n} for (t, s), n in counted.items()]
    return kids


def _one_each(pieces: Any) -> list[dict[str, Any]]:
    """One piece of each node, in the order found (a copy that stopped is kept only when no other is)."""
    best: dict[tuple[Any, ...], dict[str, Any]] = {}
    for p in pieces:
        k = _key(p)
        if k not in best or (best[k].get("dropped") and not p.get("dropped")):
            best[k] = p
    return list(best.values())


def _sent(db: Database, m: dict[str, Any], may_see: Callable[[str], bool]
          ) -> tuple[list[tuple[store.FactoryDB, dict[str, Any]]], tuple[str, str] | None]:
    """What another factory made of piece m it was sent (one piece of each node), or why that is not shown."""
    st = m.get("sent_to") or {}
    flow = st.get("flow") or ""
    f2 = store.for_flow(db, flow, create=False) if flow else None
    if f2 is None:
        return [], (f"ส่งไปโรงงาน {flow or '?'} (ไม่มีโรงงานนี้แล้ว)", "gone")
    if not may_see(f2.flow):
        return [], (f"ส่งไปโรงงาน {f2.flow} (หัวหน้ายังไม่ได้เปิดโรงงานนี้ให้ทีม)", "sent")
    got = _one_each(f2.packets.find({"origin.from.packet": m["_id"]}, _PIECE).limit(50))
    if got:
        return [(f2, x) for x in got], None
    row = store.central(db)[INBOX].find_one({"_id": st.get("id")}, {"status": 1, "inbox": 1}) or {}
    gate = _gate_label(f2, {"_id": "", "run_id": None}, row.get("inbox") or st.get("inbox"), {})
    if row.get("status") == "waiting":
        return [], (f"รอในช่องรับ {gate} ของโรงงาน {f2.flow}", "wait")
    if row.get("status") == "thrown":
        return [], (f"ถูกทิ้งที่ช่องรับ {gate} ของโรงงาน {f2.flow}", "gone")
    return [], (f"ส่งไปโรงงาน {f2.flow} แล้ว (รอบที่รับไปถูกลบแล้ว)", "sent")


def _parked(f: store.FactoryDB, m: dict[str, Any], versions: dict[tuple[str, str], dict[str, Any]]) -> tuple[str, str]:
    """Where a copy that stays at a place is: in a store, a 🗂 cabinet's queue, or a result at the end of the board."""
    node_id = str(m.get("sink_port") or "").split(":")[0]
    spec = _node_spec(f, m, node_id, versions)
    label = spec.get("label") or node_id
    if spec.get("type") == "store" and (spec.get("config") or {}).get("mode") == "cabinet":
        return (f"รอในคิวของ 🗂 {label}", "wait")
    if spec.get("type") == "store" or m.get("kept"):
        return (f"อยู่ใน {label}", "end")
    if node_id in ((_run_compiled(f, m, versions)).get("boxes") or {}):
        return (f"ผลที่ {label} (ปลายทาง)", "end")
    return (f"ค้างที่ {label}", "end")


def _run_compiled(f: store.FactoryDB, p: dict[str, Any], versions: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    run = f.runs.find_one({"_id": packet_run(p)}, {"version_id": 1}) if packet_run(p) else None
    top = None if run else f.flow_versions.find_one({}, {"_id": 1}, sort=[("created_at", -1)])
    return _compiled(f, (run or {}).get("version_id") or (top or {}).get("_id"), versions)


def _node_spec(f: store.FactoryDB, p: dict[str, Any], node_id: str,
               versions: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    c = _run_compiled(f, p, versions)
    return (c.get("gates") or {}).get(node_id) or (c.get("boxes") or {}).get(node_id) or {}


def _node_label(f: store.FactoryDB, p: dict[str, Any], node_id: str, versions: dict[tuple[str, str], dict[str, Any]]) -> str:
    return _node_spec(f, p, node_id, versions).get("label") or node_id


def _tree_summary(nodes: list[dict[str, Any]]) -> dict[str, Any]:
    states: dict[str, int] = {}
    for n in nodes:
        for pl in n["places"]:
            states[pl["state"]] = states.get(pl["state"], 0) + pl["n"]
    made: dict[str, int] = {}
    for n in nodes:
        if n["made_by"].startswith("job"):
            made[n["made_by"]] = made.get(n["made_by"], 0) + 1
    return {"nodes": len(nodes), "factories": len({n["flow"] for n in nodes}),
            # a job that made more than one piece (a news split into stories, a story into articles)
            "splits": sum(1 for k in made.values() if k > 1), "again": sum(1 for n in nodes if n["again"]), "states": states}
