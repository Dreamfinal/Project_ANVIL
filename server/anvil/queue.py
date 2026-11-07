"""ANVIL job queue: runs, packets, jobs, leases and routing along the published graph.

Guarantees (see docs/DESIGN-phase1.md section 5):
- a READY job is handed to exactly one worker at a time (compare-and-swap inside a transaction)
- every claim gets a fresh secret token; only the current token may heartbeat / complete / fail,
  so a worker whose lease expired can never commit late results
- an expired lease puts the job back to READY automatically (up to max_attempts, then DEAD)
- completing a job, creating its output packets, routing them along the pipes and creating the
  next jobs happen in ONE transaction: there is no moment where a job is done but its output is lost
- a completion retried with the same request_id returns the stored answer instead of running twice
- per-box concurrency is counted on the server across all workers
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from pymongo import ReturnDocument
from pymongo.database import Database

from .compile import DEFAULT_MAX_HOPS, PACKAGE_NAME as PACKAGE_RE, compile_flow, file_refs

LEASE_SECONDS = int(os.environ.get("ANVIL_LEASE_SECONDS", "60"))
MAX_ATTEMPTS = int(os.environ.get("ANVIL_MAX_ATTEMPTS", "5"))
RETRY_BACKOFF_SECONDS = 2
MAX_PACKAGES = 5000  # Python packages a worker may report
LOGS_KEPT = 5  # log.txt of the last N attempts are kept on a job


class QueueError(Exception):
    def __init__(self, status: int, code: str, message: str, detail: Any = None):
        super().__init__(message)
        self.status, self.code, self.message, self.detail = status, code, message, detail


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fingerprint(obj: Any) -> str:
    return sha(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str))


def in_txn(db: Database, fn: Callable[[Any], Any]) -> Any:
    """Run fn(session) in a transaction; pymongo retries transient conflicts for us."""
    with db.client.start_session() as s:
        return s.with_transaction(lambda sess: fn(sess))


# --------------------------------------------------------------------------- publish / runs

def publish(db: Database, name: str, flow: dict[str, Any]) -> dict[str, Any]:
    from .agents import resolve
    flow = resolve(db, flow)  # every box gets its Agent as the library has it now
    compiled = compile_flow(flow)
    if not compiled["ok"]:
        raise QueueError(422, "FLOW_HAS_ERRORS", "ผังยังมีจุดผิด เผยแพร่ไม่ได้",
                         [i for i in compiled["issues"] if i["level"] == "error"])
    # files attached to boxes (scripts) must already be uploaded: workers fetch them by sha256
    for n in flow.get("nodes") or []:
        if n.get("kind") == "box":
            try:
                _check_items(db, file_refs(n.get("executor") or {}))
            except QueueError as e:
                raise QueueError(422, e.code, f"กล่อง {n.get('label') or n.get('id')}: {e.message}") from None
    # boxes with a control panel: build "AGENTS.md ที่ใช้จริง" once here, the version this run uses
    from .panel import PanelError
    from .panelstore import attach_built
    try:
        attach_built(db, flow, compiled)
    except PanelError as e:
        raise QueueError(422, "PANEL_BROKEN", str(e)) from None
    vid = new_id("v")
    db.flow_versions.insert_one({"_id": vid, "name": name, "flow": flow, "compiled": compiled, "created_at": now()})
    return {"version_id": vid, "name": name, "boxes": len(compiled["boxes"]),
            "routes": sum(len(r) for r in compiled["routes"].values()), "entries": compiled["entries"]}


def _version(db: Database, vid: str, s=None) -> dict[str, Any]:
    v = db.flow_versions.find_one({"_id": vid}, session=s)
    if not v:
        raise QueueError(404, "VERSION_NOT_FOUND", f"ไม่พบผังเวอร์ชัน {vid}")
    return v


def _resolve_port(box: dict[str, Any], port: str, side: str) -> str:
    for p in box[side]:
        if port in (p["id"], p["name"]):
            return p["id"]
    raise QueueError(422, "PORT_NOT_FOUND", f"กล่อง {box['label']} ไม่มีพอร์ต {port}")


def _resolve_box(compiled: dict[str, Any], box: str) -> str:
    if box in compiled["boxes"]:
        return box
    hits = [bid for bid, b in compiled["boxes"].items() if b["label"] == box]
    if len(hits) == 1:
        return hits[0]
    raise QueueError(422, "BOX_NOT_FOUND", f"ไม่พบกล่อง {box}" if not hits else f"มีกล่องชื่อ {box} หลายกล่อง ใช้ id แทน")


def start_run(db: Database, version_id: str, inputs: list[dict[str, Any]],
              max_attempts: int | None = None, lease_seconds: int | None = None) -> dict[str, Any]:
    v = _version(db, version_id)
    compiled = v["compiled"]
    prepared = []
    for item in inputs:
        bid = _resolve_box(compiled, str(item.get("box", "")))
        pid = _resolve_port(compiled["boxes"][bid], str(item.get("port", "")), "inputs")
        prepared.append((bid, pid, item.get("items") or [], item.get("data")))
    for _, _, items, _ in prepared:
        _check_items(db, items)
    run_id = new_id("run")

    def txn(s):
        db.runs.insert_one({"_id": run_id, "version_id": version_id, "name": v["name"], "created_at": now(),
                            "max_attempts": max_attempts or MAX_ATTEMPTS,
                            "lease_seconds": lease_seconds or LEASE_SECONDS, "inputs": len(prepared)}, session=s)
        run = {"_id": run_id, "version_id": version_id, "max_attempts": max_attempts or MAX_ATTEMPTS,
               "lease_seconds": lease_seconds or LEASE_SECONDS}
        for bid, pid, items, data in prepared:
            pkt = {"_id": new_id("pk"), "run_id": run_id, "trace": new_id("tr"), "origin": None,
                   "items": items, "data": data, "hops": {}, "created_at": now()}
            db.packets.insert_one(pkt, session=s)
            _deliver(db, s, run, compiled, pkt, bid, pid)
        return run_id

    in_txn(db, txn)
    return {"run_id": run_id, "inputs": len(prepared)}


def _check_items(db: Database, items: list[dict[str, Any]]) -> None:
    for it in items:
        h = it.get("sha256")
        if not isinstance(h, str) or len(h) != 64:
            raise QueueError(422, "BAD_ITEM", "ไฟล์ในซองต้องอ้างด้วย sha256")
        if not db["blobs.files"].find_one({"filename": h}, {"_id": 1}):
            raise QueueError(422, "BLOB_MISSING", f"ยังไม่ได้อัปโหลดไฟล์ {it.get('name') or h}")


# --------------------------------------------------------------------------- delivery / routing

def _deliver(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], pkt: dict[str, Any], node: str, port: str) -> None:
    """A packet arrived at node:port — a box (create a job) or a gate (let the gate decide)."""
    if node in compiled.get("gates", {}):
        from .gates import gate_receive
        gate_receive(db, s, run, compiled, node, port, pkt)
        return
    _deliver_box(db, s, run, compiled, [pkt], node, port)


def _deliver_box(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], pkts: list[dict[str, Any]],
                 box: str, port: str) -> None:
    """One job for these packets (several when a gate released a batch), or wait for the box's own join."""
    spec = compiled["boxes"][box]
    if len(pkts) > 1 or spec.get("trigger", "each") != "join":
        _new_job(db, s, run, spec, box, {port: [p["_id"] for p in pkts]}, pkts[0]["trace"])
        return
    pkt = pkts[0]
    key = f"{run['_id']}:{box}:{pkt['trace']}"
    buf = db.join_buffers.find_one_and_update(
        {"_id": key}, {"$push": {f"ports.{port}": pkt["_id"]},
                       "$setOnInsert": {"run_id": run["_id"], "box": box, "trace": pkt["trace"], "created_at": now()}},
        upsert=True, return_document=ReturnDocument.AFTER, session=s)
    required = [p["id"] for p in spec["inputs"] if p.get("required", True)] or [p["id"] for p in spec["inputs"]]
    ports = buf.get("ports", {})
    if not all(ports.get(p) for p in required):
        return
    take = {p: [ids[0]] for p, ids in ports.items() if ids}
    rest = {f"ports.{p}": ids[1:] for p, ids in ports.items() if ids}
    if all(not ids[1:] for ids in ports.values()):
        db.join_buffers.delete_one({"_id": key}, session=s)
    else:
        db.join_buffers.update_one({"_id": key}, {"$set": rest}, session=s)
    _new_job(db, s, run, spec, box, take, pkt["trace"])


def _new_job(db: Database, s, run: dict[str, Any], spec: dict[str, Any], box: str,
             inputs: dict[str, list[str]], trace: str) -> None:
    if run.get("cancelled"):
        return  # a cancelled run lets running jobs finish but starts nothing new
    t = now()
    db.jobs.insert_one({
        "_id": new_id("job"), "run_id": run["_id"], "version_id": run["version_id"], "box": box,
        "inputs": inputs, "trace": trace, "status": "READY", "attempt": 0,
        "max_attempts": run.get("max_attempts", MAX_ATTEMPTS), "lease_seconds": run.get("lease_seconds", LEASE_SECONDS),
        "requires": spec.get("requires") or [], "concurrency": spec.get("concurrency"),
        "not_before": t, "created_at": t, "updated_at": t, "lease": None, "history": [],
    }, session=s)


def send(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], src: str, port: str,
         pieces: list[dict[str, Any]], batch: bool = False, stats: dict[str, int] | None = None) -> dict[str, int]:
    """Send pieces leaving src:port along every pipe of that port.

    A piece is {items, data, trace, hops, origin}. With batch=True each target box gets all pieces in ONE
    job (used by AND / Buffer); otherwise every piece is its own delivery.
    """
    stats = stats if stats is not None else {"packets": 0, "routed": 0, "sinks": 0, "dropped": 0}
    routes = compiled["routes"].get(f"{src}:{port}", [])
    for pc in pieces:
        stats["packets"] += 1
        if not routes:
            db.packets.insert_one({"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                                   "items": pc.get("items") or [], "data": pc.get("data"), "hops": pc.get("hops") or {},
                                   "sink": True, "sink_port": f"{src}:{port}", "created_at": now()}, session=s)
            stats["sinks"] += 1
    for r in routes:
        rk = f"{src}:{port}>{r['box']}:{r['port']}"
        limit = r.get("maxHops") or DEFAULT_MAX_HOPS
        made = []
        for pc in pieces:
            hops = pc.get("hops") or {}
            n = hops.get(rk, 0) + 1
            pkt = {"_id": new_id("pk"), "run_id": run["_id"], "trace": pc["trace"], "origin": pc.get("origin"),
                   "items": pc.get("items") or [], "data": pc.get("data"), "hops": {**hops, rk: n}, "route": rk,
                   "created_at": now(), **({"leg": pc["leg"]} if pc.get("leg") else {})}
            if n > limit:
                pkt.update(dropped=True, drop_reason="HOP_LIMIT", drop_route=rk)
                db.packets.insert_one(pkt, session=s)
                stats["dropped"] += 1
                continue
            db.packets.insert_one(pkt, session=s)
            made.append(pkt)
            stats["routed"] += 1
        if not made:
            continue
        if batch and r["box"] in compiled["boxes"]:
            _deliver_box(db, s, run, compiled, made, r["box"], r["port"])
        else:
            for pkt in made:
                _deliver(db, s, run, compiled, pkt, r["box"], r["port"])
    return stats


def _route_outputs(db: Database, s, run: dict[str, Any], compiled: dict[str, Any], job: dict[str, Any],
                   outputs: dict[str, list[dict[str, Any]]], hops: dict[str, int]) -> dict[str, int]:
    spec = compiled["boxes"][job["box"]]
    out_ids = {p["id"] for p in spec["outputs"]}
    stats = {"packets": 0, "routed": 0, "sinks": 0, "dropped": 0}
    for port, items in outputs.items():
        if port not in out_ids:
            raise QueueError(422, "UNKNOWN_OUTPUT_PORT", f"กล่อง {spec['label']} ไม่มีพอร์ตส่ง {port}")
        pieces = [{"items": it.get("items") or [], "data": it.get("data"), "trace": job["trace"], "hops": hops,
                   "origin": {"box": job["box"], "port": port, "job": job["_id"]}} for it in items]
        send(db, s, run, compiled, job["box"], port, pieces, stats=stats)
    return stats


# --------------------------------------------------------------------------- workers

def register_worker(db: Database, name: str, tags: list[str], slots: int) -> dict[str, Any]:
    key = "wk_" + secrets.token_urlsafe(32)
    wid = new_id("w")
    db.workers.insert_one({"_id": wid, "name": name[:80], "key_hash": sha(key), "tags": sorted(set(tags)),
                           "slots": max(1, int(slots)), "approved": True, "created_at": now(), "last_seen": now()})
    return {"worker_id": wid, "key": key}


def authenticate(db: Database, key: str) -> dict[str, Any]:
    w = db.workers.find_one({"key_hash": sha(key)})
    if not w or not w.get("approved"):
        raise QueueError(401, "WORKER_UNKNOWN", "เครื่องนี้ยังไม่ได้ลงทะเบียนหรือยังไม่ได้รับอนุมัติ")
    return w


def clean_packages(py: Any) -> list[str] | None:
    """The Python packages (import names) a worker says it has; None = not sent this time."""
    if not isinstance(py, list):
        return None
    return sorted({p for p in py if isinstance(p, str) and PACKAGE_RE.fullmatch(p)})[:MAX_PACKAGES]


def worker_tags(tags: list[str], py: list[str]) -> list[str]:
    """Everything a machine offers: its tags plus py:<name> for every Python package it has."""
    return sorted(set(tags) | {f"py:{p}" for p in py})


def claim(db: Database, worker: dict[str, Any], tags: list[str] | None = None,
          py: list[str] | None = None) -> dict[str, Any] | None:
    tags = sorted(set(tags if tags is not None else worker.get("tags") or []))
    # the package list only comes when it changed (it can be long); otherwise use the stored one
    packages = py if py is not None else worker.get("py") or []
    offers = worker_tags(tags, packages)
    token = secrets.token_urlsafe(32)

    def txn(s):
        t = now()
        cands = db.jobs.find({"status": "READY", "not_before": {"$lte": t},
                              "requires": {"$not": {"$elemMatch": {"$nin": offers}}}},
                             session=s).sort("created_at", 1).limit(25)
        for job in cands:
            limit = job.get("concurrency")
            ckey = f"{job['version_id']}:{job['box']}"
            if limit:
                db.box_counters.update_one({"_id": ckey}, {"$setOnInsert": {"running": 0}}, upsert=True, session=s)
                ok = db.box_counters.find_one_and_update({"_id": ckey, "running": {"$lt": limit}},
                                                         {"$inc": {"running": 1}}, session=s)
                if not ok:
                    continue
            lease = {"worker": worker["_id"], "token_hash": sha(token),
                     "expires_at": t + timedelta(seconds=job.get("lease_seconds", LEASE_SECONDS)), "claimed_at": t}
            got = db.jobs.find_one_and_update({"_id": job["_id"], "status": "READY"},
                                              {"$set": {"status": "CLAIMED", "lease": lease, "updated_at": t},
                                               "$inc": {"attempt": 1}},
                                              return_document=ReturnDocument.AFTER, session=s)
            if not got:
                if limit:
                    db.box_counters.update_one({"_id": ckey}, {"$inc": {"running": -1}}, session=s)
                continue
            return got
        return None

    job = in_txn(db, txn)
    # the tags a machine claims with are what it really has now (e.g. codex installed later): show those
    db.workers.update_one({"_id": worker["_id"]}, {"$set": {"last_seen": now(), "tags": tags,
                                                            **({"py": py} if py is not None else {})}})
    if not job:
        return None
    v = _version(db, job["version_id"])
    spec = v["compiled"]["boxes"][job["box"]]
    pkt_ids = [pid for ids in job["inputs"].values() for pid in ids]
    pkts = {p["_id"]: p for p in db.packets.find({"_id": {"$in": pkt_ids}})}
    labels = {**{k: b["label"] for k, b in v["compiled"]["boxes"].items()},
              **{k: g["label"] for k, g in v["compiled"].get("gates", {}).items()}}

    def from_label(p):
        o = p.get("origin") or {}
        return labels.get(o.get("box"), "") if o else ""
    inputs = {port: [{"packet": pid, "items": pkts[pid].get("items") or [], "data": pkts[pid].get("data"),
                      "from": from_label(pkts[pid]), "leg": pkts[pid].get("leg")}
                     for pid in ids if pid in pkts] for port, ids in job["inputs"].items()}
    return {"job_id": job["_id"], "token": token, "attempt": job["attempt"], "run_id": job["run_id"],
            "lease_seconds": job.get("lease_seconds", LEASE_SECONDS), "expires_at": job["lease"]["expires_at"].isoformat(),
            "box": {"id": job["box"], **{k: spec[k] for k in ("label", "inputs", "outputs", "executor", "trigger")}},
            "inputs": inputs, "trace": job["trace"]}


def _owned_filter(job_id: str, worker: dict[str, Any], token: str) -> dict[str, Any]:
    return {"_id": job_id, "status": "CLAIMED", "lease.worker": worker["_id"],
            "lease.token_hash": sha(token), "lease.expires_at": {"$gt": now()}}


def heartbeat(db: Database, worker: dict[str, Any], job_id: str, token: str) -> dict[str, Any]:
    job = db.jobs.find_one({"_id": job_id}, {"lease_seconds": 1})
    secs = (job or {}).get("lease_seconds", LEASE_SECONDS)
    exp = now() + timedelta(seconds=secs)
    r = db.jobs.update_one(_owned_filter(job_id, worker, token), {"$set": {"lease.expires_at": exp, "updated_at": now()}})
    if r.matched_count != 1:
        raise QueueError(409, "LEASE_LOST", "ใบจองหมดอายุหรือถูกส่งให้เครื่องอื่นแล้ว หยุดงานนี้")
    return {"expires_at": exp.isoformat()}


def _release_counter(db: Database, s, job: dict[str, Any]) -> None:
    if job.get("concurrency"):
        db.box_counters.update_one({"_id": f"{job['version_id']}:{job['box']}"}, {"$inc": {"running": -1}}, session=s)


def _with_receipt(db: Database, worker: dict[str, Any], op: str, job_id: str, request_id: str,
                  fp: str, body: Callable[[Any], dict[str, Any]]) -> dict[str, Any]:
    if not request_id or len(request_id) > 200:
        raise QueueError(422, "REQUEST_ID", "ต้องส่ง request_id")
    rid = sha(f"{worker['_id']}|{op}|{job_id}|{request_id}")

    def txn(s):
        old = db.receipts.find_one({"_id": rid}, session=s)
        if old:
            if old["fingerprint"] != fp:
                raise QueueError(409, "CONFLICTING_REPLAY", "request_id เดิมแต่เนื้อหาไม่ตรงกับครั้งก่อน")
            return {**old["response"], "replayed": True}
        resp = body(s)
        db.receipts.insert_one({"_id": rid, "fingerprint": fp, "response": resp, "created_at": now()}, session=s)
        return resp

    return in_txn(db, txn)


def _clean_read_check(rc: Any) -> dict[str, Any] | None:
    """The worker's summary of a matched read receipt (read check, layer 2), kept on the job."""
    if not isinstance(rc, dict):
        return None
    lines = [int(n) for n in (rc.get("lines") or []) if isinstance(n, int) and not isinstance(n, bool)][:10]
    heads = rc.get("headings")
    return {"ok": bool(rc.get("ok")), "lines": lines, "headings": heads if isinstance(heads, int) else None}


def _clean_log(db: Database, log: Any) -> dict[str, Any] | None:
    """log.txt of a job (what the script or agent printed), already uploaded as a blob by the worker."""
    if not isinstance(log, dict):
        return None
    ref = {"sha256": log.get("sha256"), "size": log.get("size") if isinstance(log.get("size"), int) else 0}
    _check_items(db, [ref])
    return {**ref, "truncated": bool(log.get("truncated"))}


def _clean_metrics(m: Any) -> dict[str, Any] | None:
    """Time and cost of one try, from the worker (golden triangle): seconds, and AI tokens
    (None = the AI tool did not report them; scripts use 0)."""
    if not isinstance(m, dict):
        return None
    sec, tok = m.get("seconds"), m.get("tokens")
    ok_num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e12  # noqa: E731
    return {"seconds": round(float(sec), 2) if ok_num(sec) else None,
            "tokens": int(tok) if ok_num(tok) else None}


def _clean_rolls(r: Any) -> dict[str, str] | None:
    """What a control panel's random controls rolled for one job: {control id: result}."""
    if not isinstance(r, dict):
        return None
    out = {str(k)[:200]: str(v)[:200] for k, v in list(r.items())[:5000] if isinstance(v, str)}
    return out or None


def _qc_score(outputs: dict[str, list[dict[str, Any]]]) -> float | None:
    """The score a QC job gave: the mean of the scores on its pieces (the worker already refused pieces
    without one)."""
    scores = []
    for items in outputs.values():
        for it in items:
            v = ((it.get("data") or {}).get("values") or {}) if isinstance(it.get("data"), dict) else {}
            s = v.get("score") if isinstance(v, dict) else None
            if isinstance(s, (int, float)) and not isinstance(s, bool):
                scores.append(float(s))
    return round(sum(scores) / len(scores), 4) if scores else None


def _log_entry(job: dict[str, Any], log: dict[str, Any], ok: bool, t: datetime) -> dict[str, Any]:
    return {"$push": {"logs": {"$each": [{"attempt": job["attempt"], "ok": ok, "at": t, **log}], "$slice": -LOGS_KEPT}}}


def complete(db: Database, worker: dict[str, Any], job_id: str, token: str, request_id: str,
             outputs: dict[str, list[dict[str, Any]]], read_check: Any = None, log: Any = None,
             metrics: Any = None, sources: Any = None, rolls: Any = None) -> dict[str, Any]:
    if not isinstance(outputs, dict):
        raise QueueError(422, "BAD_OUTPUTS", "outputs ต้องเป็น {port: [ {items, data} ]}")
    for items in outputs.values():
        for it in items:
            _check_items(db, it.get("items") or [])
    rc = _clean_read_check(read_check)
    lg = _clean_log(db, log)
    mt = _clean_metrics(metrics)
    src = _clean_log(db, sources)  # _แหล่งที่มา.md of an internet box, uploaded like log.txt
    rl = _clean_rolls(rolls)
    fp = fingerprint({"outputs": outputs, "read_check": rc, "log": lg, "metrics": mt, "sources": src, "rolls": rl,
                      "token": sha(token)})

    def body(s):
        t = now()
        job = db.jobs.find_one_and_update(_owned_filter(job_id, worker, token),
                                          {"$set": {"status": "DONE", "finished_at": t, "updated_at": t,
                                                    **({"read_check": rc} if rc else {}),
                                                    **({"metrics": mt} if mt else {}),
                                                    **({"sources": {k: src[k] for k in ("sha256", "size")}} if src else {}),
                                                    **({"rolls": rl} if rl else {})}},
                                          return_document=ReturnDocument.AFTER, session=s)
        if job and lg:
            db.jobs.update_one({"_id": job_id}, _log_entry(job, lg, True, t), session=s)
        if not job:
            raise QueueError(409, "LEASE_LOST", "ใบจองหมดอายุหรือถูกส่งให้เครื่องอื่นแล้ว ผลนี้ไม่ถูกบันทึก")
        _release_counter(db, s, job)
        v = _version(db, job["version_id"], s)
        run = db.runs.find_one({"_id": job["run_id"]}, session=s)
        pkt_ids = [pid for ids in job["inputs"].values() for pid in ids]
        if ((v["compiled"]["boxes"].get(job["box"]) or {}).get("executor") or {}).get("role") == "qc":
            # a QC box's score goes back onto the pieces it checked, so it counts for the box that made them
            score = _qc_score(outputs)
            if score is not None:
                db.jobs.update_one({"_id": job_id}, {"$set": {"score": score}}, session=s)
                db.packets.update_many({"_id": {"$in": pkt_ids}}, {"$set": {"score": score, "scored_by": job["box"]}},
                                       session=s)
        hops: dict[str, int] = {}
        for p in db.packets.find({"_id": {"$in": pkt_ids}}, {"hops": 1}, session=s):
            for k, n in (p.get("hops") or {}).items():
                hops[k] = max(hops.get(k, 0), n)
        stats = _route_outputs(db, s, run, v["compiled"], job, outputs, hops)
        from .gates import sweep
        sweep(db, s, run, v["compiled"], [job["trace"]])
        return {"job_id": job_id, "status": "DONE", **stats}

    return _with_receipt(db, worker, "complete", job_id, request_id, fp, body)


# failures that are counted on the box: READ_CHECK = AGENTS.md read receipt wrong, QC_SCORE = a QC box gave no score
FAIL_KINDS = {"READ_CHECK": "read_fails", "QC_SCORE": "qc_fails", "PANEL_CHECK": "panel_fails"}


def fail(db: Database, worker: dict[str, Any], job_id: str, token: str, request_id: str,
         error: str, retryable: bool = True, kind: str | None = None, log: Any = None,
         metrics: Any = None, sources: Any = None, rolls: Any = None) -> dict[str, Any]:
    kind = kind if kind in FAIL_KINDS else None
    lg = _clean_log(db, log)
    mt = _clean_metrics(metrics)
    src = _clean_log(db, sources)
    rl = _clean_rolls(rolls)
    fp = fingerprint({"error": error, "retryable": retryable, "kind": kind, "log": lg, "metrics": mt, "sources": src,
                      "token": sha(token)})
    # a failed try still cost time and tokens: kept apart as "lost on failed tries"
    inc: dict[str, Any] = {"wasted.tries": 1} if mt else {}
    if mt and mt["seconds"] is not None:
        inc["wasted.seconds"] = mt["seconds"]
    if mt and mt["tokens"] is not None:
        inc["wasted.tokens"] = mt["tokens"]
    if kind:
        inc[FAIL_KINDS[kind]] = 1

    def body(s):
        t = now()
        job = db.jobs.find_one(_owned_filter(job_id, worker, token), session=s)
        if not job:
            raise QueueError(409, "LEASE_LOST", "ใบจองหมดอายุหรือถูกส่งให้เครื่องอื่นแล้ว")
        again = retryable and job["attempt"] < job["max_attempts"]
        status = "READY" if again else "FAILED"
        db.jobs.update_one({"_id": job_id, "lease.token_hash": sha(token)}, {
            "$set": {"status": status, "lease": None, "updated_at": t, "error": error[:4000],
                     "not_before": t + timedelta(seconds=RETRY_BACKOFF_SECONDS * job["attempt"]),
                     **({"sources": {k: src[k] for k in ("sha256", "size")}} if src else {}),
                     **({"rolls": rl} if rl else {})},
            **({"$inc": inc} if inc else {}),
            "$push": {"history": {"$each": [{"at": t, "worker": worker["_id"], "event": "failed", "error": error[:500],
                                             **({"kind": kind} if kind else {})}],
                                  "$slice": -20},
                      **(_log_entry(job, lg, False, t)["$push"] if lg else {})}}, session=s)
        _release_counter(db, s, job)
        if status == "FAILED":
            _after_terminal(db, s, job)
        return {"job_id": job_id, "status": status}

    return _with_receipt(db, worker, "fail", job_id, request_id, fp, body)


def reap_expired(db: Database, limit: int = 200) -> int:
    """Put jobs whose lease expired back in the queue (or DEAD after too many attempts)."""
    t = now()
    n = 0
    for job in db.jobs.find({"status": "CLAIMED", "lease.expires_at": {"$lte": t}},
                            {"_id": 1, "lease": 1}).limit(limit):
        def txn(s, job=job):
            cur = db.jobs.find_one({"_id": job["_id"], "status": "CLAIMED",
                                    "lease.token_hash": job["lease"]["token_hash"],
                                    "lease.expires_at": {"$lte": now()}}, session=s)
            if not cur:
                return 0
            dead = cur["attempt"] >= cur["max_attempts"]
            db.jobs.update_one({"_id": cur["_id"]}, {
                "$set": {"status": "DEAD" if dead else "READY", "lease": None, "updated_at": now(),
                         "not_before": now(), **({"error": "LEASE_EXPIRED"} if dead else {})},
                "$push": {"history": {"$each": [{"at": now(), "worker": cur["lease"]["worker"], "event": "lease_expired"}],
                                      "$slice": -20}}}, session=s)
            _release_counter(db, s, cur)
            if dead:
                _after_terminal(db, s, cur)
            return 1
        n += in_txn(db, txn)
    return n


def _after_terminal(db: Database, s, job: dict[str, Any]) -> None:
    """A job gave up for good: an "AND (all pieces)" gate waiting on it may now be able to go."""
    run = db.runs.find_one({"_id": job["run_id"]}, session=s)
    if run:
        from .gates import sweep
        sweep(db, s, run, _version(db, run["version_id"], s)["compiled"], [job["trace"]])


# --------------------------------------------------------------------------- views

def run_status(db: Database, run_id: str) -> dict[str, Any]:
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    v = _version(db, run["version_id"])
    boxes: dict[str, dict[str, int]] = {}
    totals: dict[str, int] = {}
    for row in db.jobs.aggregate([{"$match": {"run_id": run_id}},
                                  {"$group": {"_id": {"box": "$box", "status": "$status"}, "n": {"$sum": 1}}}]):
        b, st = row["_id"]["box"], row["_id"]["status"]
        boxes.setdefault(b, {})[st] = row["n"]
        totals[st] = totals.get(st, 0) + row["n"]
    # wrong AGENTS.md read receipts per box (each one was retried): a warning on the box
    for row in db.jobs.aggregate([{"$match": {"run_id": run_id, "$or": [{"read_fails": {"$gt": 0}}, {"qc_fails": {"$gt": 0}}]}},
                                  {"$group": {"_id": "$box", "n": {"$sum": "$read_fails"}, "q": {"$sum": "$qc_fails"}}}]):
        if row["n"]:
            boxes.setdefault(row["_id"], {})["READ_FAILS"] = row["n"]
        if row["q"]:
            boxes.setdefault(row["_id"], {})["QC_FAILS"] = row["q"]  # a QC box gave no score (each was retried)
    errors = [{"box": j["box"], "label": v["compiled"]["boxes"].get(j["box"], {}).get("label", j["box"]),
               "status": j["status"], "error": (j.get("error") or "")[:1000],
               "log": _public_log((j.get("logs") or [None])[-1])}
              for j in db.jobs.find({"run_id": run_id, "status": {"$in": ["FAILED", "DEAD"]}},
                                    {"box": 1, "status": 1, "error": 1, "logs": 1}).limit(5)]
    waiting_for = _waiting_for(db, v["compiled"], [b for b, c in boxes.items() if c.get("READY")])
    sinks = db.packets.count_documents({"run_id": run_id, "sink": True})
    dropped = db.packets.count_documents({"run_id": run_id, "drop_reason": "HOP_LIMIT"})
    waiting_joins = db.join_buffers.count_documents({"run_id": run_id})
    active = totals.get("READY", 0) + totals.get("CLAIMED", 0)

    # packets per drawn pipe: a route between two real boxes runs through one or more pipes (via)
    via: dict[str, list[str]] = {}
    for src, lst in v["compiled"]["routes"].items():
        for r in lst:
            via[f"{src}>{r['box']}:{r['port']}"] = r["via"]
    edges: dict[str, int] = {}
    for row in db.packets.aggregate([{"$match": {"run_id": run_id, "route": {"$exists": True}, "drop_reason": {"$ne": "HOP_LIMIT"}}},
                                     {"$group": {"_id": "$route", "n": {"$sum": 1}}}]):
        for eid in via.get(row["_id"], []):
            edges[eid] = edges.get(eid, 0) + row["n"]

    if run.get("cancelled") and totals.get("READY"):
        # a job finishing right as the run was cancelled may have queued one more step; sweep it
        n = db.jobs.update_many({"run_id": run_id, "status": "READY"},
                                {"$set": {"status": "CANCELLED", "updated_at": now()}}).modified_count
        totals["READY"] -= n
        totals["CANCELLED"] = totals.get("CANCELLED", 0) + n
        active = totals.get("READY", 0) + totals.get("CLAIMED", 0)
    from .gates import held_anything, run_gates
    if active:
        state = "running"
    elif run.get("cancelled"):
        state = "cancelled"
    elif held_anything(db, run_id):
        state = "waiting"  # nothing to do right now, but gates are holding pieces (buffer, valve, AND, timer)
    else:
        state = "finished"
    return {
        "run_id": run_id, "version_id": run["version_id"], "name": run.get("name"), "state": state,
        "created_at": run["created_at"].isoformat(), "inputs": run.get("inputs", 0),
        "jobs": totals, "boxes": {b: {"label": v["compiled"]["boxes"].get(b, {}).get("label", b), **c} for b, c in boxes.items()},
        "gates": run_gates(db, run, v["compiled"]),
        "edges": edges, "results": sinks, "dropped": dropped, "waiting_joins": waiting_joins,
        "errors": errors, "waiting_for": waiting_for, "stats": box_stats(db, [run_id]),
    }


def _spread(row: dict[str, Any], key: str) -> dict[str, Any] | None:
    n = row.get(f"{key}_n") or 0
    if not n:
        return None
    r = lambda x: round(x, 2) if isinstance(x, float) else x  # noqa: E731
    return {"avg": r(row[f"{key}_avg"]), "min": r(row[f"{key}_min"]), "max": r(row[f"{key}_max"]), "n": n}


def box_stats(db: Database, run_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Golden triangle per box over these runs: time and tokens of finished jobs (average / lowest / highest),
    the scores QC boxes gave to the pieces the box made ("score"), the scores a QC box gave ("given"),
    and what failed tries cost ("wasted")."""
    if not run_ids:
        return {}
    match = {"run_id": run_ids[0]} if len(run_ids) == 1 else {"run_id": {"$in": run_ids}}
    out: dict[str, dict[str, Any]] = {}

    def spread(field: str, key: str) -> dict[str, Any]:
        # $avg / $min / $max skip missing and null values (e.g. tokens an AI tool did not report)
        num = {"$cond": [{"$isNumber": f"${field}"}, 1, 0]}
        return {f"{key}_avg": {"$avg": f"${field}"}, f"{key}_min": {"$min": f"${field}"},
                f"{key}_max": {"$max": f"${field}"}, f"{key}_n": {"$sum": num}}

    for row in db.jobs.aggregate([{"$match": {**match, "status": "DONE", "metrics": {"$exists": True}}},
                                  {"$group": {"_id": "$box", **spread("metrics.seconds", "s"), **spread("metrics.tokens", "t"),
                                              "t_sum": {"$sum": "$metrics.tokens"}}}]):
        b = out.setdefault(row["_id"], {})
        b["seconds"], b["tokens"] = _spread(row, "s"), _spread(row, "t")
        if b["tokens"]:
            b["tokens"]["sum"] = row["t_sum"]
    for row in db.jobs.aggregate([{"$match": {**match, "score": {"$exists": True}}},
                                  {"$group": {"_id": "$box", **spread("score", "g")}}]):
        out.setdefault(row["_id"], {})["given"] = _spread(row, "g")
    for row in db.packets.aggregate([{"$match": {**match, "score": {"$exists": True}, "origin.box": {"$exists": True}}},
                                     {"$group": {"_id": "$origin.box", **spread("score", "q")}}]):
        out.setdefault(row["_id"], {})["score"] = _spread(row, "q")
    for row in db.jobs.aggregate([{"$match": {**match, "wasted": {"$exists": True}}},
                                  {"$group": {"_id": "$box", "tries": {"$sum": "$wasted.tries"},
                                              "seconds": {"$sum": "$wasted.seconds"}, "tokens": {"$sum": "$wasted.tokens"}}}]):
        out.setdefault(row["_id"], {})["wasted"] = {"tries": row["tries"], "seconds": round(row["seconds"] or 0, 2),
                                                    "tokens": row["tokens"] or 0}
    return out


def flow_stats(db: Database, name: str) -> dict[str, Any]:
    """box_stats over every run of the flow with this name (all versions): the "สะสมทุกรอบ" view."""
    run_ids = [r["_id"] for r in db.runs.find({"name": name}, {"_id": 1})]
    return {"name": name, "runs": len(run_ids), "stats": box_stats(db, run_ids)}


def _public_log(e: dict[str, Any] | None) -> dict[str, Any] | None:
    if not e:
        return None
    return {"attempt": e.get("attempt"), "ok": e.get("ok"), "sha256": e["sha256"], "size": e.get("size", 0),
            "truncated": bool(e.get("truncated")), "at": e["at"].isoformat() if e.get("at") else None}


def _online_offers(db: Database, online_seconds: int = 20) -> list[set[str]]:
    t = now()
    return [set(worker_tags(w.get("tags") or [], w.get("py") or []))
            for w in db.workers.find({"last_seen": {"$gte": t - timedelta(seconds=online_seconds)}}, {"tags": 1, "py": 1})]


def _waiting_for(db: Database, compiled: dict[str, Any], box_ids: list[str]) -> list[dict[str, Any]]:
    """Boxes with queued jobs that no machine online right now can take: what is missing
    (an AI tool, a tag, or a Python package py:<name>), counted against the machine that is closest."""
    if not box_ids:
        return []
    offers = _online_offers(db)
    out = []
    for b in box_ids:
        spec = compiled["boxes"].get(b) or {}
        need = set(spec.get("requires") or [])
        if not need or any(need <= o for o in offers):
            continue
        missing = min((sorted(need - o) for o in offers), key=len) if offers else sorted(need)
        out.append({"box": b, "label": spec.get("label", b), "missing": missing, "machines": len(offers)})
    return out


def run_rolls(db: Database, run_id: str) -> list[dict[str, Any]]:
    """What the random controls of each box's control panel rolled in a run, against what was set:
    e.g. ข่าวคริปโต ติด 12 · ไม่ติด 38 (ตั้งไว้ 30%). Counted once per job (its last try)."""
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(db, run["version_id"])["compiled"]["boxes"]
    from .panelstore import load_json
    out = []
    for bid, b in boxes.items():
        ref = (b.get("executor") or {}).get("built")
        if not isinstance(ref, dict):
            continue
        slots = [s for s in (load_json(db, ref).get("slots") or [])]
        if not slots:
            continue
        counts: dict[str, dict[str, int]] = {}
        jobs = 0
        for j in db.jobs.find({"run_id": run_id, "box": bid, "rolls": {"$exists": True}}, {"rolls": 1}):
            jobs += 1
            for cid, res in (j.get("rolls") or {}).items():
                counts.setdefault(cid, {})
                counts[cid][res] = counts[cid].get(res, 0) + 1
        controls = []
        for s in slots:
            set_to = ({"ติด": s["chance"], "ไม่ติด": 100 - s["chance"]} if s["type"] == "chance"
                      else _shares({o["label"]: o["weight"] for o in s["options"]}))
            controls.append({"id": s["control"], "name": s["name"], "type": s["type"], "set": set_to,
                             "counts": counts.get(s["control"], {})})
        out.append({"box": bid, "label": b["label"], "jobs": jobs, "controls": controls})
    return out


def _shares(weights: dict[str, float]) -> dict[str, float]:
    total = sum(weights.values()) or 1
    return {k: round(v * 100 / total, 1) for k, v in weights.items()}


def job_logs(db: Database, run_id: str, per_box: int = 30) -> list[dict[str, Any]]:
    """log.txt of the jobs in a run (what each script / agent printed), newest first, per box."""
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(db, run["version_id"])["compiled"]["boxes"]
    out = []
    for bid, b in boxes.items():
        q = {"run_id": run_id, "box": bid, "logs.0": {"$exists": True}}
        total = db.jobs.count_documents(q)
        if not total:
            continue
        jobs = []
        for j in db.jobs.find(q, {"logs": 1, "status": 1, "trace": 1, "sources": 1}).sort("updated_at", -1).limit(per_box):
            jobs.append({"job_id": j["_id"], "trace": j["trace"], "status": j["status"],
                         "logs": [_public_log(e) for e in reversed(j.get("logs") or [])],
                         **({"sources": j["sources"]} if j.get("sources") else {})})
        out.append({"box": bid, "label": b["label"], "total": total, "jobs": jobs})
    return out


def read_checks(db: Database, run_id: str) -> list[dict[str, Any]]:
    """Read receipts of every Agent box in a run: jobs that passed, wrong receipts (retried), last reason."""
    run = db.runs.find_one({"_id": run_id})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    boxes = _version(db, run["version_id"])["compiled"]["boxes"]
    out = []
    for bid, b in boxes.items():
        if (b.get("executor") or {}).get("type") not in ("agent", "agent-python"):
            continue
        passed, wrong, last = 0, 0, None
        for j in db.jobs.find({"run_id": run_id, "box": bid}, {"read_check": 1, "read_fails": 1, "history": 1}):
            passed += 1 if (j.get("read_check") or {}).get("ok") else 0
            wrong += j.get("read_fails") or 0
            for h in j.get("history") or []:
                if h.get("kind") == "READ_CHECK" and (last is None or h["at"] > last["at"]):
                    last = h
        out.append({"box": bid, "label": b["label"], "passed": passed, "wrong": wrong,
                    "last_wrong": last["error"] if last else None})
    return out


def cancel_run(db: Database, run_id: str) -> dict[str, Any]:
    run = db.runs.find_one_and_update({"_id": run_id}, {"$set": {"cancelled": True, "cancelled_at": now()}})
    if not run:
        raise QueueError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    r = db.jobs.update_many({"run_id": run_id, "status": "READY"},
                            {"$set": {"status": "CANCELLED", "lease": None, "updated_at": now()}})
    db.join_buffers.delete_many({"run_id": run_id})
    from .gates import forget_run
    forget_run(db, run_id)
    return {"run_id": run_id, "cancelled_jobs": r.modified_count}


def list_runs(db: Database, limit: int = 20) -> list[dict[str, Any]]:
    return [{"run_id": r["_id"], "name": r.get("name"), "created_at": r["created_at"].isoformat(),
             "inputs": r.get("inputs", 0), "cancelled": bool(r.get("cancelled"))}
            for r in db.runs.find().sort("created_at", -1).limit(limit)]


def list_workers(db: Database, online_seconds: int = 20) -> list[dict[str, Any]]:
    t = now()
    out = []
    for w in db.workers.find().sort("last_seen", -1).limit(200):
        seen = w.get("last_seen")
        busy = db.jobs.count_documents({"status": "CLAIMED", "lease.worker": w["_id"]})
        out.append({"worker_id": w["_id"], "name": w["name"], "tags": w.get("tags", []), "py": w.get("py") or [],
                    "slots": w.get("slots", 1),
                    "busy": busy, "online": bool(seen and (t - seen).total_seconds() < online_seconds),
                    "last_seen": seen.isoformat() if seen else None})
    return out


def run_results(db: Database, run_id: str, limit: int = 1000) -> list[dict[str, Any]]:
    pkts = list(db.packets.find({"run_id": run_id, "sink": True}).sort("created_at", 1).limit(limit))
    # every piece carries the time and tokens of the job that made it, and its score (golden triangle)
    jobs = {j["_id"]: j for j in db.jobs.find({"_id": {"$in": list({(p.get("origin") or {}).get("job") for p in pkts} - {None})}},
                                               {"metrics": 1, "score": 1, "sources": 1, "box": 1})}
    run = db.runs.find_one({"_id": run_id}, {"version_id": 1})
    boxes = _version(db, run["version_id"])["compiled"]["boxes"] if run else {}
    out = []
    for p in pkts:
        j = jobs.get((p.get("origin") or {}).get("job")) or {}
        values = (p.get("data") or {}).get("values") if isinstance(p.get("data"), dict) else None
        own = values.get("score") if isinstance(values, dict) else None
        score = p.get("score", own if isinstance(own, (int, float)) and not isinstance(own, bool) else None)
        out.append({"packet": p["_id"], "trace": p["trace"], "port": p.get("sink_port"),
                    "items": p.get("items") or [], "data": p.get("data"),
                    "metrics": j.get("metrics"), "score": score,
                    # internet boxes: the links the agent used (_แหล่งที่มา.md), or None when it wrote none
                    **({"internet": True, "sources": j.get("sources")}
                       if ((boxes.get(j.get("box")) or {}).get("executor") or {}).get("internet") else {})})
    return out
