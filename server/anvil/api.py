"""ANVIL Server.

Run: python server/run_api.py   (listens on 127.0.0.1:8790 by default)

Admin endpoints (flows, publish, runs) accept requests from this machine only, or with the
X-Admin-Token header (kept protected in data/server-secrets.json). Worker endpoints need the worker's own key.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import tempfile
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from . import __version__
from . import queue as q
from .compile import compile_flow

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("ANVIL_DATA_DIR", ROOT / "data"))
FLOW_DIR = Path(os.environ.get("ANVIL_FLOW_DIR", DATA_DIR / "flows"))
NAME_RE = re.compile(r"^[0-9A-Za-z฀-๿ _.-]{1,64}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_FLOW_BYTES = 8 * 1024 * 1024
MAX_BLOB_BYTES = int(os.environ.get("ANVIL_MAX_BLOB_MB", "256")) * 1024 * 1024
REAP_SECONDS = float(os.environ.get("ANVIL_REAP_SECONDS", "5"))

_db = None
_db_lock = threading.Lock()


def get_db():
    global _db
    if _db is None:
        with _db_lock:
            if _db is None:
                from .db import connect
                _db = connect()
    return _db


# The server's own secrets (phase 5 C8): the join token helper machines type once, and the admin token for
# admin calls from another machine. Kept in data/server-secrets.json, DPAPI-protected on Windows (secretbox),
# so an agent on this machine that can read files still cannot read them. The owner sees the join token on
# the machines tab. Older installs had plain data/join_token.txt / admin_token.txt: moved in, then deleted.
SECRETS_FILE = "server-secrets.json"
_secrets: dict[str, str] = {}
_secrets_lock = threading.Lock()


def _secret(name: str, env: str) -> str:
    from .secretbox import store_get, store_put
    if os.environ.get(env):
        return os.environ[env]
    with _secrets_lock:
        if name in _secrets:
            return _secrets[name]
        legacy = DATA_DIR / f"{name}.txt"
        val = store_get(DATA_DIR / SECRETS_FILE, name)
        if val is None:
            val = legacy.read_text(encoding="utf-8").strip() if legacy.exists() else secrets.token_urlsafe(24)
            store_put(DATA_DIR / SECRETS_FILE, name, val)
        if legacy.exists():
            legacy.unlink()  # only once the protected copy is on disk
        _secrets[name] = val
        return val


def _new_secret(name: str, env: str) -> str:
    """A fresh value (the "เปลี่ยนรหัส" button). Machines that already joined keep their own keys."""
    from .secretbox import store_put
    if os.environ.get(env):
        raise HTTPException(409, f"รหัสนี้ตั้งไว้ใน {env} ของ Server เปลี่ยนจากหน้าจอไม่ได้")
    with _secrets_lock:
        val = secrets.token_urlsafe(24)
        store_put(DATA_DIR / SECRETS_FILE, name, val)
        _secrets[name] = val
        return val


def _protect_old_key_files() -> None:
    """Worker key files in data/ written before keys were protected (e.g. a test worker): protect them now."""
    if os.name != "nt" or not DATA_DIR.exists():
        return
    from .worker import save_key
    for p in DATA_DIR.glob("*.json"):
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(doc, dict) and doc.get("key") and doc.get("worker_id"):
                save_key(p, doc)
        except Exception as e:
            print(f"[anvil] could not protect {p.name}: {e!r}", flush=True)


def _reaper(stop: threading.Event) -> None:
    from .gates import tick
    while not stop.wait(REAP_SECONDS):
        try:
            q.reap_expired(get_db())
        except Exception as e:  # keep the loop alive; the next tick retries
            print(f"[anvil] reaper: {e!r}", flush=True)
        try:
            tick(get_db())  # due timeouts and clocks
        except Exception as e:
            print(f"[anvil] gate timers: {e!r}", flush=True)
        try:
            q.tick_series(get_db())  # runs with a time target ("หยุดเมื่อเวลาผ่านไป n นาที")
        except Exception as e:
            print(f"[anvil] run targets: {e!r}", flush=True)


BACKUP_HOURS = float(os.environ.get("ANVIL_BACKUP_HOURS", "24"))  # 0 = no automatic backups


def _backup_loop(stop: threading.Event) -> None:
    """An automatic backup when the last one is BACKUP_HOURS old (checked every 10 minutes, and at start).
    Its own thread, so a long backup never holds up the timers."""
    from . import backup
    wait = 5.0
    while not stop.wait(wait):
        wait = 600.0
        try:
            age = backup.last_auto_age_hours(DATA_DIR)
            if age is None or age >= BACKUP_HOURS:
                b = backup.make_backup(get_db(), DATA_DIR, FLOW_DIR, kind="auto")
                print(f"[anvil] automatic backup {b['name']} ({b['size'] // 1024} KB)", flush=True)
        except Exception as e:
            print(f"[anvil] automatic backup: {e!r}", flush=True)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # create the tokens up front so the owner can hand the join token to helper machines
    _secret("join_token", "ANVIL_JOIN_TOKEN")
    _secret("admin_token", "ANVIL_ADMIN_TOKEN")
    _protect_old_key_files()
    stop = threading.Event()
    t = threading.Thread(target=_reaper, args=(stop,), daemon=True, name="anvil-reaper")
    t.start()
    if BACKUP_HOURS > 0:
        threading.Thread(target=_backup_loop, args=(stop,), daemon=True, name="anvil-backup").start()
    if gateway().wanted():
        try:
            gateway().open()  # the way in from other houses stays open across restarts until closed
        except Exception as e:
            print(f"[anvil] gateway: {e}", flush=True)
    yield
    if _gw is not None:
        _gw.close(remember=False)
    stop.set()
    _stop_local_worker()


app = FastAPI(title="ANVIL", version=__version__, lifespan=lifespan)


@app.exception_handler(q.QueueError)
async def _queue_error(_req: Request, e: q.QueueError):
    return JSONResponse(status_code=e.status, content={"detail": e.message, "code": e.code, "issues": e.detail})


# ---------------------------------------------------------------- auth

def is_local(request: Request) -> bool:
    """A request from this machine itself (not through a tunnel, which adds forwarding headers)."""
    host = request.client.host if request.client else ""
    forwarded = any(h in request.headers for h in ("x-forwarded-for", "cf-connecting-ip", "forwarded"))
    return host in ("127.0.0.1", "::1", "localhost") and not forwarded


def require_admin(request: Request, x_admin_token: str | None = Header(default=None)) -> None:
    if is_local(request):
        return
    if x_admin_token and secrets.compare_digest(x_admin_token, _secret("admin_token", "ANVIL_ADMIN_TOKEN")):
        return
    raise HTTPException(403, "ต้องเรียกจากเครื่อง Server หรือใส่ X-Admin-Token")


def require_worker(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "ต้องมีกุญแจของเครื่อง (Authorization: Bearer ...)")
    return q.authenticate(get_db(), authorization[7:].strip())


def worker_or_admin(request: Request, authorization: str | None = Header(default=None),
                    x_admin_token: str | None = Header(default=None)) -> None:
    if authorization:
        require_worker(authorization)
    else:
        require_admin(request, x_admin_token)


# ---------------------------------------------------------------- flows (drafts)

def _path(name: str) -> Path:
    if not NAME_RE.match(name) or name.strip(" .") != name or ".." in name:
        raise HTTPException(400, "ชื่อผังใช้ได้เฉพาะตัวอักษรไทย อังกฤษ ตัวเลข ช่องว่าง - _ . ยาวไม่เกิน 64 ตัว")
    return FLOW_DIR / f"{name}.json"


@app.get("/api/health")
def health() -> dict[str, Any]:
    # no key needed: a Worker asks this first, to be sure it talks to this ANVIL Server before sending its key
    return {"ok": True, "service": "anvil", "version": __version__, "server_id": server_id()}


def server_id() -> str:
    """This Server's public identity (phase 5 C5): Workers remember it when they join, the Sheet row carries it."""
    return _secret("server_id", "ANVIL_SERVER_ID")


@app.get("/api/flows", dependencies=[Depends(require_admin)])
def list_flows() -> list[dict[str, Any]]:
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for p in sorted(FLOW_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        items.append({"name": p.stem, "updated_at": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(),
                      "bytes": p.stat().st_size})
    return items


@app.get("/api/flows/{name}", dependencies=[Depends(require_admin)])
def get_flow(name: str) -> dict[str, Any]:
    p = _path(name)
    if not p.exists():
        raise HTTPException(404, "ไม่พบผังนี้")
    return json.loads(p.read_text(encoding="utf-8"))


@app.put("/api/flows/{name}", dependencies=[Depends(require_admin)])
def save_flow(name: str, flow: dict[str, Any] = Body(...)) -> dict[str, Any]:
    p = _path(name)
    data = json.dumps(flow, ensure_ascii=False, indent=2).encode("utf-8")
    if len(data) > MAX_FLOW_BYTES:
        raise HTTPException(413, "ผังใหญ่เกิน 8 MB")
    result = compile_flow(flow)
    if any(i["code"] in ("NOT_OBJECT", "SCHEMA", "SHAPE") for i in result["issues"]):
        raise HTTPException(422, "ไฟล์ผังไม่ใช่รูปแบบ anvil-flow/1")
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=FLOW_DIR, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return {"saved": name, "bytes": len(data), "ok": result["ok"], "issues": len(result["issues"])}


@app.post("/api/compile", dependencies=[Depends(require_admin)])
def compile_endpoint(flow: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from .agents import box_agent, resolve
    if any(box_agent(n) for n in flow.get("nodes") or []):
        flow = resolve(get_db(), flow)  # check the Agents as the library has them
    r = compile_flow(flow)
    if any(isinstance((n.get("executor") or {}).get("panel"), dict) for n in flow.get("nodes") or []):
        # control panels live in stored files: check what they build into (cached, so cheap on every edit)
        from .panelstore import panel_issues
        extra = panel_issues(get_db(), flow)
        r["issues"] += extra
        r["ok"] = r["ok"] and not any(i["level"] == "error" for i in extra)
    return r


# ---------------------------------------------------------------- Agent library (phase 3 section 10)

def _agents_call(fn, *args):
    from .agents import AgentError
    try:
        return fn(*args)
    except AgentError as e:
        raise HTTPException(e.status, str(e))


@app.get("/api/agents", dependencies=[Depends(require_admin)])
def agents_list() -> dict[str, Any]:
    """Every Agent in the library, and how many boxes of each saved flow hold each one."""
    from .agents import list_agents, uses
    return {"agents": list_agents(get_db()), "uses": uses(FLOW_DIR)}


@app.post("/api/agents", dependencies=[Depends(require_admin)])
def agents_create(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from .agents import create
    return _agents_call(create, get_db(), body)


@app.put("/api/agents/{aid}", dependencies=[Depends(require_admin)])
def agents_update(aid: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from .agents import update
    return _agents_call(update, get_db(), aid, body)


@app.post("/api/agents/{aid}/copy", dependencies=[Depends(require_admin)])
def agents_copy(aid: str) -> dict[str, Any]:
    from .agents import copy
    return _agents_call(copy, get_db(), aid)


@app.delete("/api/agents/{aid}", dependencies=[Depends(require_admin)])
def agents_delete(aid: str) -> dict[str, Any]:
    from .agents import delete
    return _agents_call(delete, get_db(), aid, FLOW_DIR)


# ---------------------------------------------------------------- control panels (phase 4)

@app.get("/api/ai-models", dependencies=[Depends(require_admin)])
def ai_models() -> dict[str, Any]:
    """The models (and thinking levels) the Codex of this PC offers, for "ให้ AI วิเคราะห์" to pick from."""
    from .aimodels import codex_models
    return codex_models()


@app.post("/api/panels/analyze", dependencies=[Depends(require_admin)])
def panel_analyze(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """"ให้ AI วิเคราะห์": the AGENTS.md is cut into parts by heading and every part becomes its own job (spread over
    the machines like any job). Each job writes แผงควบคุม.json, which the worker checks; a bad one is done again."""
    from .panel import LEVELS, split_parts
    box = body.get("box") or {}
    ex = box.get("executor") if isinstance(box, dict) else None
    if not isinstance(ex, dict) or ex.get("type") not in ("agent", "agent-python") or not (ex.get("agents_md") or "").strip():
        raise HTTPException(422, "วิเคราะห์ได้เฉพาะ Agent ที่มี AGENTS.md")
    level = body.get("level") if body.get("level") in LEVELS else "กลาง"
    existing = [{"id": str(c.get("id")), "name": str(c.get("name") or ""), "type": str(c.get("type") or "")}
                for c in (body.get("existing") or [])[:2000] if isinstance(c, dict)]
    parts = split_parts(ex["agents_md"])
    # the model and effort the person picked in the dialog (empty = the machine's own default); without a pick,
    # the box's own settings
    from .aimodels import bad_choice
    model = body["model"] if "model" in body else ex.get("model")
    effort = body["effort"] if "effort" in body else ex.get("effort")
    if why := bad_choice(model, effort):
        raise HTTPException(422, why)
    executor = {"type": "agent", "agents_md": ex["agents_md"], "provider": ex.get("provider") or "codex",
                **({"model": model} if model else {}), **({"effort": effort} if effort else {}),
                "timeout": ex.get("timeout") or 1800, "panel_analyze": {"level": level, "existing": existing}}
    node = {"id": "วิเคราะห์", "kind": "box", "parent": None, "label": str(box.get("label") or "วิเคราะห์แผง"),
            "x": 0, "y": 0, "inputs": [{"id": "in", "name": "ส่วน"}], "outputs": [{"id": "out", "name": "แผง"}],
            "executor": executor, "requires": [str(t) for t in box.get("requires") or []]}
    flow = {"schema": "anvil-flow/1", "name": "วิเคราะห์แผง", "nodes": [node], "edges": []}
    vid = q.publish(get_db(), "วิเคราะห์แผง", flow)["version_id"]
    inputs = [{"box": "วิเคราะห์", "port": "in", "data": {"part": i + 1, "of": len(parts), "from": a, "to": b}}
              for i, (a, b) in enumerate(parts)]
    run = q.start_run(get_db(), vid, inputs, max_attempts=3)
    # kept for the review step, which runs on the same AI and machines once every part is done
    get_db().runs.update_one({"_id": run["run_id"]}, {"$set": {"panel_box": {
        "label": node["label"], "executor": {k: v for k, v in executor.items() if k != "panel_analyze"},
        "requires": node["requires"]}}})
    return {"run_id": run["run_id"], "parts": [{"part": i + 1, "from": a, "to": b} for i, (a, b) in enumerate(parts)]}


def _sink_json(db, run_id: str, name: str) -> Any:
    """The JSON file called name among a run's results (None when there is none)."""
    import gridfs
    bucket = gridfs.GridFSBucket(db, bucket_name="blobs")
    for p in db.packets.find({"run_id": run_id, "sink": True}):
        item = next((it for it in p.get("items") or [] if it.get("name") == name), None)
        if item:
            try:
                return json.loads(bucket.open_download_stream_by_name(item["sha256"]).read().decode("utf-8"))
            except Exception:
                return None
    return None


def _panel_review(db, run_id: str, merged: dict[str, Any]) -> dict[str, Any]:
    """The review step (8 Nov 2026): once every part is analysed, one more job sees the whole panel and keeps or
    removes each control with the owner's rules, like the hand review of the news factory's panel. Started once
    (the first poll that finds the parts done wins); its result is applied to the merged panel."""
    from .panel import REVIEW_FILE, REVIEW_INPUT, apply_review
    from .panelstore import put_blob
    run = db.runs.find_one({"_id": run_id}) or {}
    box = run.get("panel_box")
    if not box or not merged["controls"]:
        return {"state": "skipped"}
    rid = run.get("panel_review")
    if not rid:
        if not db.runs.find_one_and_update({"_id": run_id, "panel_review": {"$exists": False}},
                                           {"$set": {"panel_review": "starting"}}):
            return {"state": "running"}
        blob = put_blob(db, json.dumps(merged, ensure_ascii=False).encode("utf-8"))
        node = {"id": "ตรวจทาน", "kind": "box", "parent": None, "label": f"{box['label']} (ตรวจทาน)", "x": 0, "y": 0,
                "inputs": [{"id": "in", "name": "รายการ"}], "outputs": [{"id": "out", "name": "ผล"}],
                "executor": {**box["executor"], "panel_review": True}, "requires": box.get("requires") or []}
        vid = q.publish(db, "ตรวจทานแผง", {"schema": "anvil-flow/1", "name": "ตรวจทานแผง", "nodes": [node], "edges": []})["version_id"]
        rid = q.start_run(db, vid, [{"box": "ตรวจทาน", "port": "in", "items": [{"name": REVIEW_INPUT, **blob}], "data": None}],
                          max_attempts=3)["run_id"]
        db.runs.update_one({"_id": run_id}, {"$set": {"panel_review": rid}})
        return {"state": "running", "run_id": rid}
    if rid == "starting":
        return {"state": "running"}
    st = q.run_status(db, rid)
    if st["state"] not in ("finished", "cancelled"):
        return {"state": "running", "run_id": rid, "jobs": st["jobs"]}
    review = _sink_json(db, rid, REVIEW_FILE)
    if not isinstance(review, list):
        err = (st.get("errors") or [{}])[0].get("error") or "ไม่ได้ผลตรวจทาน"
        return {"state": "failed", "run_id": rid, "error": err[:500]}
    panel, summary = apply_review(merged, review)
    return {"state": "done", "run_id": rid, "panel": panel, **summary}


@app.get("/api/panels/analyze/{run_id}", dependencies=[Depends(require_admin)])
def panel_analyze_result(run_id: str) -> dict[str, Any]:
    """How the analysis is going, part by part, and when every part is done, the controls of all parts as one panel."""
    import gridfs
    from .panel import ANALYSIS_FILE, merge_parts
    st = q.run_status(get_db(), run_id)
    db = get_db()
    jobs = list(db.jobs.find({"run_id": run_id}, {"inputs": 1, "status": 1, "error": 1, "attempt": 1, "panel_fails": 1}))
    pkt_part = {p["_id"]: (p.get("data") or {}).get("part")
                for p in db.packets.find({"run_id": run_id, "data.part": {"$exists": True}}, {"data": 1})}
    bucket = gridfs.GridFSBucket(db, bucket_name="blobs")
    found: dict[int, dict[str, Any]] = {}
    for p in db.packets.find({"run_id": run_id, "sink": True}):
        job = db.jobs.find_one({"_id": (p.get("origin") or {}).get("job")}, {"inputs": 1})
        part = next((pkt_part.get(i) for ids in (job or {}).get("inputs", {}).values() for i in ids), None)
        item = next((it for it in p.get("items") or [] if it.get("name") == ANALYSIS_FILE), None)
        if part and item:
            try:
                found[part] = json.loads(bucket.open_download_stream_by_name(item["sha256"]).read().decode("utf-8"))
            except Exception:
                pass
    parts = []
    for j in jobs:
        part = next((pkt_part.get(i) for ids in j.get("inputs", {}).values() for i in ids), None)
        parts.append({"part": part, "status": j["status"], "tries": j.get("attempt", 0), "wrong": j.get("panel_fails", 0),
                      "error": (j.get("error") or "")[:500] if j["status"] in ("FAILED", "DEAD") else None,
                      "controls": len((found.get(part) or {}).get("controls") or [])})
    parts.sort(key=lambda x: x["part"] or 0)
    done = st["state"] in ("finished", "cancelled")
    if not done:
        return {"state": st["state"], "parts": parts, "panel": None}
    merged = merge_parts([found[k] for k in sorted(found)])
    if st["state"] == "cancelled":
        return {"state": "cancelled", "parts": parts, "panel": merged}
    review = _panel_review(db, run_id, merged)
    if review["state"] == "running":  # the parts are done, the whole-panel review is not yet
        return {"state": "reviewing", "parts": parts, "panel": None, "review": review}
    if review["state"] == "done":
        return {"state": "finished", "parts": parts, "panel": review.pop("panel"), "review": review}
    return {"state": "finished", "parts": parts, "panel": merged, "review": review}  # skipped / failed: unreviewed


@app.post("/api/panels/health", dependencies=[Depends(require_admin)])
def panel_health_check(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """"ปรับปรุงแผง", before any AI: how readable the panel is (free)."""
    from .panel import PanelError, panel_health
    try:
        return panel_health(body.get("controls"))
    except PanelError as e:
        raise HTTPException(422, str(e)) from None


def _ai_executor(box: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    """The AI settings a panel job runs with: the box's AGENTS.md and AI tool, the model / effort picked in the
    dialog (empty = the machine's own default)."""
    from .aimodels import bad_choice
    ex = box.get("executor") if isinstance(box, dict) else None
    if not isinstance(ex, dict) or ex.get("type") not in ("agent", "agent-python") or not (ex.get("agents_md") or "").strip():
        raise HTTPException(422, "ใช้ได้เฉพาะ Agent ที่มี AGENTS.md")
    model = body["model"] if "model" in body else ex.get("model")
    effort = body["effort"] if "effort" in body else ex.get("effort")
    if why := bad_choice(model, effort):
        raise HTTPException(422, why)
    return {"type": "agent", "agents_md": ex["agents_md"], "provider": ex.get("provider") or "codex",
            **({"model": model} if model else {}), **({"effort": effort} if effort else {}),
            "timeout": ex.get("timeout") or 1800}


def _one_box_flow(db, name: str, box_id: str, label: str, executor: dict[str, Any], requires: list[str]) -> str:
    node = {"id": box_id, "kind": "box", "parent": None, "label": label, "x": 0, "y": 0,
            "inputs": [{"id": "in", "name": "รายการ"}], "outputs": [{"id": "out", "name": "ผล"}],
            "executor": executor, "requires": requires}
    return q.publish(db, name, {"schema": "anvil-flow/1", "name": name, "nodes": [node], "edges": []})["version_id"]


@app.post("/api/panels/improve", dependencies=[Depends(require_admin)])
def panel_improve(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """"ปรับปรุงแผง" (owner's request 8 Nov 2026): the panel there is now, made to read better, the way the news
    factory's box 1 panel was fixed by hand. Step 1 (this run): the whole-panel review keeps / removes each
    control and gives it a readable name, group and help. Step 2 (started by the first poll after it): help and
    examples for what still lacks them, cut at groups. The result is offered only when it is better (why_not_better)."""
    from .panel import REVIEW_INPUT, PanelError, panel_health, without_examples
    from .panelstore import put_blob
    db = get_db()
    box = body.get("box") or {}
    executor = _ai_executor(box, body)
    doc = body.get("controls")
    try:
        health = panel_health(doc)
    except PanelError as e:
        raise HTTPException(422, str(e)) from None
    if not health["count"]:
        raise HTTPException(422, "แผงนี้ยังไม่มีปุ่ม ใช้ \"ให้ AI วิเคราะห์\" สร้างปุ่มก่อน")
    if health["score"] >= 100 and not body.get("force"):
        return {"state": "fine", "health": health}
    label = str(box.get("label") or "แผง")
    requires = [str(t) for t in box.get("requires") or []]
    before = put_blob(db, json.dumps(doc, ensure_ascii=False).encode("utf-8"))
    review_in = put_blob(db, json.dumps(without_examples(doc), ensure_ascii=False).encode("utf-8"))
    vid = _one_box_flow(db, "ปรับปรุงแผง", "ตรวจทาน", f"{label} (ปรับปรุงแผง: ตรวจทาน)",
                        {**executor, "panel_review": "improve"}, requires)
    rid = q.start_run(db, vid, [{"box": "ตรวจทาน", "port": "in", "items": [{"name": REVIEW_INPUT, **review_in}], "data": None}],
                      max_attempts=3)["run_id"]
    db.runs.update_one({"_id": rid}, {"$set": {"improve": {
        "label": label, "executor": executor, "requires": requires, "before": before, "health_before": health}}})
    return {"state": "started", "run_id": rid, "health": health}


def _job_list(db, run_id: str, key: str) -> list[dict[str, Any]]:
    """The jobs of a panel run, each with the number its input carried in data[key] (part / chunk)."""
    num = {p["_id"]: (p.get("data") or {}).get(key)
           for p in db.packets.find({"run_id": run_id, f"data.{key}": {"$exists": True}}, {"data": 1})}
    out = []
    for j in db.jobs.find({"run_id": run_id}, {"inputs": 1, "status": 1, "error": 1, "attempt": 1, "panel_fails": 1}):
        out.append({key: next((num.get(i) for ids in j.get("inputs", {}).values() for i in ids), None),
                    "status": j["status"], "tries": j.get("attempt", 0), "wrong": j.get("panel_fails", 0),
                    "error": (j.get("error") or "")[:500] if j["status"] in ("FAILED", "DEAD") else None})
    return sorted(out, key=lambda x: x[key] or 0)


def _sink_all(db, run_id: str, name: str) -> list[Any]:
    """Every JSON file called name among a run's results."""
    from .panelstore import read_blob
    out = []
    for p in db.packets.find({"run_id": run_id, "sink": True}):
        for it in p.get("items") or []:
            if it.get("name") == name:
                try:
                    out.append(json.loads(read_blob(db, it["sha256"]).decode("utf-8")))
                except Exception:
                    pass
    return out


@app.get("/api/panels/improve/{run_id}", dependencies=[Depends(require_admin)])
def panel_improve_result(run_id: str) -> dict[str, Any]:
    from .panel import POLISH_FILE, POLISH_INPUT, REVIEW_FILE, apply_polish, apply_review, panel_health, \
        polish_chunks, why_not_better
    from .panelstore import load_json, put_blob
    db = get_db()
    run = db.runs.find_one({"_id": run_id}, {"improve": 1}) or {}
    imp = run.get("improve")
    if not imp:
        raise HTTPException(404, "ไม่พบงานปรับปรุงแผงนี้")
    base = {"health_before": imp["health_before"], "review_jobs": _job_list(db, run_id, "part")}
    st = q.run_status(db, run_id)
    if st["state"] == "cancelled":
        return {**base, "state": "cancelled"}
    if st["state"] != "finished":
        return {**base, "state": "reviewing"}
    review = _sink_json(db, run_id, REVIEW_FILE)
    if not isinstance(review, list):
        err = (st.get("errors") or [{}])[0].get("error") or "ไม่ได้ผลตรวจทาน"
        return {**base, "state": "failed", "error": err[:500]}
    before = load_json(db, imp["before"])
    reviewed, summary = apply_review(before, review)
    base["review"] = summary
    pid = imp.get("polish")
    if not pid:
        chunks = polish_chunks(reviewed)
        if not chunks:
            db.runs.update_one({"_id": run_id}, {"$set": {"improve.polish": "none"}})
            pid = "none"
        else:
            if not db.runs.find_one_and_update({"_id": run_id, "improve.polish": {"$exists": False}},
                                               {"$set": {"improve.polish": "starting"}}):
                return {**base, "state": "polishing", "polish_jobs": []}
            vid = _one_box_flow(db, "ปรับปรุงแผง", "เติม", f"{imp['label']} (ปรับปรุงแผง: เติม)",
                                {**imp["executor"], "panel_polish": True}, imp.get("requires") or [])
            inputs = [{"box": "เติม", "port": "in", "data": {"chunk": i + 1, "of": len(chunks), "count": len(ch["controls"])},
                       "items": [{"name": POLISH_INPUT, **put_blob(db, json.dumps(ch, ensure_ascii=False).encode("utf-8"))}]}
                      for i, ch in enumerate(chunks)]
            pid = q.start_run(db, vid, inputs, max_attempts=3)["run_id"]
            db.runs.update_one({"_id": run_id}, {"$set": {"improve.polish": pid}})
            return {**base, "state": "polishing", "polish_jobs": _job_list(db, pid, "chunk")}
    if pid == "starting":
        return {**base, "state": "polishing", "polish_jobs": []}
    answers: list[Any] = []
    if pid != "none":
        base["polish_jobs"] = _job_list(db, pid, "chunk")
        pst = q.run_status(db, pid)
        if pst["state"] == "cancelled":
            return {**base, "state": "cancelled"}
        if pst["state"] != "finished":
            return {**base, "state": "polishing"}
        for a in _sink_all(db, pid, POLISH_FILE):
            answers += a if isinstance(a, list) else []
    final, filled = apply_polish(reviewed, answers)
    why = why_not_better(before, final)
    return {**base, "state": "finished", "panel": final, "filled": filled, "health_after": panel_health(final),
            "better": not why, "why_not": why}


@app.post("/api/panels/fake", dependencies=[Depends(require_admin)])
def panel_fake(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """A fake panel of n controls (every type, every place) and the AGENTS.md it fits, stored as blobs:
    for measuring how fast the panel screen is (phase 4 section 7)."""
    from .fakepanel import generate
    from .panel import MAX_CONTROLS
    from .panelstore import put_blob
    n = body.get("count")
    if not isinstance(n, int) or not 1 <= n <= MAX_CONTROLS:
        raise HTTPException(422, f"จำนวนปุ่มต้องเป็น 1–{MAX_CONTROLS:,}")
    md, controls, values = generate(n)
    db = get_db()
    return {"agents_md": md, "count": n,
            "controls": put_blob(db, json.dumps(controls, ensure_ascii=False).encode("utf-8")),
            "values": put_blob(db, json.dumps(values, ensure_ascii=False).encode("utf-8"))}


@app.post("/api/panels/build", dependencies=[Depends(require_admin)])
def panel_build(body: dict[str, Any] = Body(...)) -> Response:
    """Preview "AGENTS.md ที่ใช้จริง": {agents_md, controls: {sha256}, values: {sha256} or values_doc (not saved)}.
    The same builder publishing uses."""
    from .panel import PanelError
    from .panelstore import build_box
    controls, values = body.get("controls"), body.get("values")
    if not (isinstance(controls, dict) and SHA_RE.match(str(controls.get("sha256") or ""))):
        raise HTTPException(422, "ต้องระบุไฟล์รายการปุ่ม (controls.sha256)")
    doc = body.get("values_doc")
    if doc is None and not (isinstance(values, dict) and SHA_RE.match(str(values.get("sha256") or ""))):
        raise HTTPException(422, "ต้องระบุค่า (values.sha256 หรือ values_doc)")
    try:
        b = build_box(get_db(), str(body.get("agents_md") or ""), {"controls": controls, "values": values or {"sha256": ""}},
                      values_doc=doc if isinstance(doc, dict) else None, summary=not body.get("with_text", True))
    except PanelError as e:
        raise HTTPException(422, str(e))
    # with_text = false: the panel only needs the problems and sizes (the preview pane is closed), not
    # the whole text, which is about 1 MB for 20,000 controls
    keys = ("problems", "unsupported", "count", "usable", "chars") + (("text", "marks") if body.get("with_text", True) else ())
    out = {k: b[k] for k in keys} | {
        "random": [{"control": s["control"], "name": s["name"], "type": s["type"]} for s in b["slots"]]}
    # sent as it is: FastAPI's own encoder walks every value in Python, slow for 1 MB of text + 20,000 rows
    return Response(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), media_type="application/json")


# ---------------------------------------------------------------- publish / runs

@app.post("/api/flows/{name}/publish", dependencies=[Depends(require_admin)])
def publish_flow(name: str, flow: dict[str, Any] | None = Body(default=None)) -> dict[str, Any]:
    if flow is None:
        flow = get_flow(name)
    return q.publish(get_db(), name, flow)


@app.post("/api/runs", dependencies=[Depends(require_admin)])
def start_run(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    vid = body.get("version_id")
    if not vid and body.get("flow"):
        vid = q.publish(get_db(), body["flow"], get_flow(body["flow"]))["version_id"]
    if not vid:
        raise HTTPException(422, "ต้องระบุ version_id หรือ flow")
    return q.start_run(get_db(), vid, body.get("inputs") or [],
                       max_attempts=body.get("max_attempts"), lease_seconds=body.get("lease_seconds"),
                       series=body.get("series"), range_=body.get("range"), workers=body.get("workers"))


@app.post("/api/runs/{run_id}/stop", dependencies=[Depends(require_admin)])
def stop_run(run_id: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
    """"หยุดรับงานใหม่" (how=finish) or "หยุดทันที" (how=now): nothing is lost, "รันต่อ" carries on."""
    return q.stop_run(get_db(), run_id, str(body.get("how") or "finish"))


@app.post("/api/runs/{run_id}/resume", dependencies=[Depends(require_admin)])
def resume_run(run_id: str) -> dict[str, Any]:
    return q.resume_run(get_db(), run_id)


# saved run settings ("แบบการรัน") per flow, phase 5 E
@app.get("/api/flows/{name}/run-presets", dependencies=[Depends(require_admin)])
def get_run_presets(name: str) -> list[dict[str, Any]]:
    _path(name)
    return [{"id": d["_id"], "name": d["name"], "settings": d["settings"]}
            for d in get_db().run_presets.find({"flow": name}).sort("created_at", 1)]


@app.post("/api/flows/{name}/run-presets", dependencies=[Depends(require_admin)])
def add_run_preset(name: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    _path(name)
    title = str(body.get("name") or "").strip()[:80]
    settings = body.get("settings")
    if not title or not isinstance(settings, dict) or len(json.dumps(settings)) > 20000:
        raise HTTPException(422, "ต้องมีชื่อและค่าตั้งของแบบการรัน")
    db = get_db()
    if db.run_presets.count_documents({"flow": name}) >= 50:
        raise HTTPException(422, "บันทึกแบบการรันได้ไม่เกิน 50 แบบต่อผัง")
    pid = q.new_id("rp")
    db.run_presets.insert_one({"_id": pid, "flow": name, "name": title, "settings": settings, "created_at": q.now()})
    return {"id": pid, "name": title, "settings": settings}


@app.delete("/api/flows/{name}/run-presets/{pid}", dependencies=[Depends(require_admin)])
def delete_run_preset(name: str, pid: str) -> dict[str, Any]:
    get_db().run_presets.delete_one({"_id": pid, "flow": name})
    return {"deleted": pid}


@app.get("/api/runs", dependencies=[Depends(require_admin)])
def list_runs(limit: int = 20) -> list[dict[str, Any]]:
    return q.list_runs(get_db(), min(max(limit, 1), 200))


@app.get("/api/runs/{run_id}", dependencies=[Depends(require_admin)])
def run_status(run_id: str) -> dict[str, Any]:
    return q.run_status(get_db(), run_id)


@app.post("/api/runs/{run_id}/cancel", dependencies=[Depends(require_admin)])
def cancel_run(run_id: str) -> dict[str, Any]:
    run = get_db().runs.find_one({"_id": run_id}, {"panel_review": 1, "improve.polish": 1}) or {}
    # an analysis being cancelled takes its review step along; an improvement its polish step
    for rid in (run.get("panel_review"), (run.get("improve") or {}).get("polish")):
        if rid and rid not in ("starting", "none"):
            try:
                q.cancel_run(get_db(), rid)
            except q.QueueError:
                pass
    return q.cancel_run(get_db(), run_id)


@app.post("/api/valves", dependencies=[Depends(require_admin)])
def set_valve(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from .gates import set_valve as sv
    return sv(get_db(), str(body.get("flow", "")), str(body.get("gate", "")), bool(body.get("open")))


@app.get("/api/valves", dependencies=[Depends(require_admin)])
def get_valves(flow: str) -> dict[str, bool]:
    return {d["_id"].split(":", 1)[1]: bool(d["open"])
            for d in get_db().gate_controls.find({"_id": {"$regex": "^" + re.escape(flow) + ":"}})}


@app.get("/api/flows/{name}/stats", dependencies=[Depends(require_admin)])
def get_flow_stats(name: str) -> dict[str, Any]:
    """Time · tokens · score per box over every run of this flow (the "สะสมทุกรอบ" view)."""
    return q.flow_stats(get_db(), name)


@app.get("/api/flows/{name}/schedule", dependencies=[Depends(require_admin)])
def get_schedule(name: str) -> dict[str, Any]:
    from .gates import schedule_info
    return schedule_info(get_db(), name)


@app.post("/api/flows/{name}/schedule", dependencies=[Depends(require_admin)])
def set_schedule(name: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Turn clock gates on (publishes the saved flow first) or off."""
    from .gates import set_schedule as ss
    active = bool(body.get("active"))
    vid = None
    if active:
        vid = q.publish(get_db(), name, body.get("flow") or get_flow(name))["version_id"]
    return ss(get_db(), name, vid, active)


@app.post("/api/clocks/fire", dependencies=[Depends(require_admin)])
def fire_clock_now(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Fire one clock gate right now (the "ทดสอบนาฬิกา" button). Publishes the given/saved flow first."""
    from .gates import fire_clock
    vid = body.get("version_id")
    if not vid:
        name = str(body.get("flow", ""))
        vid = q.publish(get_db(), name, body.get("flow_doc") or get_flow(name))["version_id"]
    v = q._version(get_db(), vid)
    gid = str(body.get("gate", ""))
    if v["compiled"].get("gates", {}).get(gid, {}).get("type") != "clock":
        raise HTTPException(422, "ไม่พบเกตนาฬิกานี้ในผัง")
    return {"run_id": fire_clock(get_db(), vid, gid), "version_id": vid}


@app.get("/api/workers", dependencies=[Depends(require_admin)])
def list_workers() -> dict[str, Any]:
    return {"workers": q.list_workers(get_db()), "local": _local_worker_state()}


@app.post("/api/workers/{wid}/{action}", dependencies=[Depends(require_admin)])
def manage_worker(wid: str, action: str, body: dict[str, Any] = Body(default={})) -> dict[str, Any]:
    """Machines tab (phase 5 C4): approve / reject a waiting machine, pause / unpause, revoke."""
    db = get_db()
    if action == "approve":
        return q.approve_worker(db, wid)
    if action == "reject":
        return q.reject_worker(db, wid)
    if action == "pause":
        return q.pause_worker(db, wid, bool(body.get("paused", True)))
    if action == "revoke":
        return q.revoke_worker(db, wid)
    raise HTTPException(404, "ไม่รู้จักคำสั่งนี้")


@app.get("/api/join-token", dependencies=[Depends(require_admin)])
def join_token() -> dict[str, Any]:
    """The code helper machines type to join, shown on the machines tab (only to this machine / the admin)."""
    return {"join_token": _secret("join_token", "ANVIL_JOIN_TOKEN")}


@app.get("/api/backups", dependencies=[Depends(require_admin)])
def backups() -> dict[str, Any]:
    """Backups in data/backups, newest first (machines tab, Server card)."""
    from . import backup
    return {"dir": str(backup.backup_dir(DATA_DIR)), "every_hours": BACKUP_HOURS, "keep_auto": backup.AUTO_KEEP,
            "backups": backup.list_backups(DATA_DIR)}


_backup_lock = threading.Lock()


@app.post("/api/backups", dependencies=[Depends(require_admin)])
def backup_now() -> dict[str, Any]:
    from . import backup
    if not _backup_lock.acquire(blocking=False):
        raise HTTPException(409, "กำลังสำรองอยู่ รอสักครู่")
    try:
        return backup.make_backup(get_db(), DATA_DIR, FLOW_DIR, kind="manual")
    finally:
        _backup_lock.release()


_gw = None


def gateway():
    """The Cloudflare tunnel + signed Google Sheet row (phase 5 C1 / C6)."""
    global _gw
    if _gw is None:
        from .gateway import Gateway
        _gw = Gateway(DATA_DIR, int(os.environ.get("ANVIL_PORT", "8790")), server_id, DATA_DIR / SECRETS_FILE)
    return _gw


@app.get("/api/gateway", dependencies=[Depends(require_admin)])
def gateway_state() -> dict[str, Any]:
    return gateway().view()


@app.post("/api/gateway", dependencies=[Depends(require_admin)])
def gateway_switch(request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Open / close the way in from other houses. Only from this machine: closing it through the tunnel
    itself would cut the caller off mid-answer, and opening needs nothing remote."""
    if not is_local(request):
        raise HTTPException(403, "เปิด/ปิดทางเข้าได้จากเครื่อง Server เท่านั้น")
    try:
        return gateway().open() if body.get("open") else gateway().close()
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@app.post("/api/join-token", dependencies=[Depends(require_admin)])
def new_join_token() -> dict[str, Any]:
    """A new join code: the old one can no longer register machines; machines that joined keep working."""
    return {"join_token": _new_secret("join_token", "ANVIL_JOIN_TOKEN")}


# ---------------------------------------------------------------- a helper worker on this machine
# The canvas can start one worker next to the server so a single PC can run flows without a terminal.

_local = {"proc": None, "slots": 0, "log": None}
_local_lock = threading.Lock()


def _local_worker_state() -> dict[str, Any]:
    p = _local["proc"]
    running = bool(p and p.poll() is None)
    return {"running": running, "slots": _local["slots"] if running else 0, "pid": p.pid if running else None,
            "name": _local_name()}


def _local_name() -> str:
    return f"{os.environ.get('COMPUTERNAME', 'server')}-local"


@app.post("/api/local-worker", dependencies=[Depends(require_admin)])
def local_worker(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    import subprocess
    import sys
    action = body.get("action")
    with _local_lock:
        p = _local["proc"]
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=10)
            except Exception:
                p.kill()
        if _local["log"]:
            _local["log"].close()
        _local.update(proc=None, slots=0, log=None)
        if action == "start":
            slots = max(1, min(int(body.get("slots") or 2), 32))
            port = os.environ.get("ANVIL_PORT", "8790")
            name = _local_name()
            log = open(DATA_DIR / "local-worker.log", "ab")
            proc = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "run_worker.py"),
                 "--server", f"http://127.0.0.1:{port}", "--name", name, "--slots", str(slots),
                 "--key-file", str(DATA_DIR / "local-worker.json"), "--parent-pid", str(os.getpid())],
                # the join token goes in the environment, not the command line, which any program can list
                stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONIOENCODING": "utf-8", "ANVIL_JOIN_TOKEN": _secret("join_token", "ANVIL_JOIN_TOKEN")})
            _local.update(proc=proc, slots=slots, log=log)
    return _local_worker_state()


def _stop_local_worker() -> None:
    p = _local["proc"]
    if p and p.poll() is None:
        p.terminate()


@app.get("/api/runs/{run_id}/results", dependencies=[Depends(require_admin)])
def run_results(run_id: str, limit: int = 1000) -> list[dict[str, Any]]:
    return q.run_results(get_db(), run_id, min(max(limit, 1), 10000))


@app.get("/api/runs/{run_id}/read-checks", dependencies=[Depends(require_admin)])
def run_read_checks(run_id: str) -> list[dict[str, Any]]:
    return q.read_checks(get_db(), run_id)


@app.get("/api/runs/{run_id}/rolls", dependencies=[Depends(require_admin)])
def run_rolls(run_id: str) -> list[dict[str, Any]]:
    """What the control panels' random controls rolled in this run, against what was set."""
    return q.run_rolls(get_db(), run_id)


@app.get("/api/runs/{run_id}/logs", dependencies=[Depends(require_admin)])
def run_logs(run_id: str) -> list[dict[str, Any]]:
    return q.job_logs(get_db(), run_id)


@app.post("/api/scripts/packages", dependencies=[Depends(require_admin)])
def script_packages(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Python packages a box's scripts import (not the standard library, not the box's own scripts),
    read from the uploaded files. The editor stores them on the box; compile turns them into py:<name> needs."""
    import gridfs
    from .pyscan import needed_packages, pip_name
    bucket = gridfs.GridFSBucket(get_db(), bucket_name="blobs")
    sources: dict[str, str] = {}
    for ref in body.get("scripts") or []:
        name, digest = str((ref or {}).get("name") or ""), str((ref or {}).get("sha256") or "")
        if not SHA_RE.match(digest):
            raise HTTPException(422, f"สคริปต์ {name} ไม่มี sha256")
        try:
            sources[name] = bucket.open_download_stream_by_name(digest).read().decode("utf-8", "replace")
        except gridfs.errors.NoFile:
            raise HTTPException(404, f"ยังไม่ได้อัปโหลดสคริปต์ {name}")
    packages = needed_packages(sources)
    return {"packages": packages, "pip": {p: pip_name(p) for p in packages}}


@app.post("/api/examples/pdf-text", dependencies=[Depends(require_admin)])
def example_pdf_text(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Read the text out of an uploaded example PDF and store it as its own blob, so every agent
    gets the same words (placed next to the PDF as <name>.pdf.txt). words = 0: a scanned PDF."""
    import gridfs
    from .examples import pdf_text
    digest = str(body.get("sha256") or "")
    if not SHA_RE.match(digest):
        raise HTTPException(422, "ต้องระบุ sha256 ของไฟล์ PDF")
    bucket = gridfs.GridFSBucket(get_db(), bucket_name="blobs")
    try:
        data = bucket.open_download_stream_by_name(digest).read()
    except gridfs.errors.NoFile:
        raise HTTPException(404, "ยังไม่ได้อัปโหลดไฟล์ PDF นี้")
    try:
        r = pdf_text(data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    raw = r["text"].encode("utf-8")
    text_sha = hashlib.sha256(raw).hexdigest()
    if not get_db()["blobs.files"].find_one({"filename": text_sha}, {"_id": 1}):
        bucket.upload_from_stream(text_sha, raw)
    return {"sha256": text_sha, "size": len(raw), "pages": r["pages"], "words": r["words"]}


@app.post("/api/read-test", dependencies=[Depends(require_admin)])
def read_test(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """The "ทดสอบอ่าน" button: run one Agent box alone, asking it to summarise its AGENTS.md
    heading by heading instead of doing the real work (read check, layer 4)."""
    box = body.get("box")
    ex = (box or {}).get("executor") if isinstance(box, dict) else None
    if not isinstance(ex, dict) or ex.get("type") not in ("agent", "agent-python"):
        raise HTTPException(422, "ทดสอบอ่านได้เฉพาะกล่องที่แปะ Agent")
    node = {"id": "ทดสอบอ่าน", "kind": "box", "parent": None, "label": str(box.get("label") or "กล่อง"),
            "x": 0, "y": 0, "inputs": [{"id": "in", "name": "รับ"}], "outputs": [{"id": "out", "name": "สรุป"}],
            "executor": {**ex, "read_test": True}, "requires": [str(t) for t in box.get("requires") or []]}
    flow = {"schema": "anvil-flow/1", "name": "ทดสอบอ่าน", "nodes": [node], "edges": []}
    vid = q.publish(get_db(), "ทดสอบอ่าน", flow)["version_id"]
    run = q.start_run(get_db(), vid, [{"box": node["id"], "port": "in", "data": {"text": "ทดสอบอ่าน"}}], max_attempts=2)
    return {"run_id": run["run_id"], "version_id": vid}


# ---------------------------------------------------------------- blobs (files in packets)

@app.put("/api/blobs/{digest}", dependencies=[Depends(worker_or_admin)])
async def put_blob(digest: str, request: Request) -> dict[str, Any]:
    if not SHA_RE.match(digest):
        raise HTTPException(400, "ชื่อไฟล์ต้องเป็น sha256 ตัวพิมพ์เล็ก")
    import gridfs
    db = get_db()
    if db["blobs.files"].find_one({"filename": digest}, {"_id": 1}):
        return {"sha256": digest, "stored": False}
    bucket = gridfs.GridFSBucket(db, bucket_name="blobs")
    h, size = hashlib.sha256(), 0
    up = bucket.open_upload_stream(digest)
    try:
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_BLOB_BYTES:
                raise HTTPException(413, "ไฟล์ใหญ่เกินกำหนด")
            h.update(chunk)
            up.write(chunk)
        if h.hexdigest() != digest:
            raise HTTPException(422, "เนื้อไฟล์ไม่ตรงกับ sha256 ที่ระบุ")
        up.close()
    except BaseException:
        up.abort()
        raise
    return {"sha256": digest, "stored": True, "bytes": size}


@app.get("/api/blobs/{digest}", dependencies=[Depends(worker_or_admin)])
def get_blob(digest: str):
    if not SHA_RE.match(digest):
        raise HTTPException(400, "ชื่อไฟล์ต้องเป็น sha256")
    import gridfs
    bucket = gridfs.GridFSBucket(get_db(), bucket_name="blobs")
    try:
        stream = bucket.open_download_stream_by_name(digest)
    except gridfs.errors.NoFile:
        raise HTTPException(404, "ไม่พบไฟล์")
    return StreamingResponse(iter(lambda: stream.read(1 << 20), b""), media_type="application/octet-stream",
                             headers={"Content-Length": str(stream.length)})


# ---------------------------------------------------------------- workers

@app.post("/api/workers/register")
def register_worker(request: Request, body: dict[str, Any] = Body(...),
                    x_join_token: str | None = Header(default=None)) -> dict[str, Any]:
    if not x_join_token or not secrets.compare_digest(x_join_token, _secret("join_token", "ANVIL_JOIN_TOKEN")):
        raise HTTPException(403, "รหัสเข้าร่วม (join token) ไม่ถูกต้อง")
    tags = [str(t)[:40] for t in (body.get("tags") or [])][:50]
    # a machine from elsewhere waits for the owner to approve it; this machine itself is trusted
    local = is_local(request)
    return q.register_worker(get_db(), str(body.get("name") or "worker"), tags, int(body.get("slots") or 1),
                             approved=local, local=local)


@app.post("/api/worker/claim")
def worker_claim(body: dict[str, Any] = Body(default={}), worker=Depends(require_worker)) -> dict[str, Any]:
    tags = body.get("tags")
    tags = [str(t)[:100] for t in tags][:200] if isinstance(tags, list) else None
    job = q.claim(get_db(), worker, tags, q.clean_packages(body.get("py")))
    return {"job": job}


@app.post("/api/worker/jobs/{job_id}/heartbeat")
def worker_heartbeat(job_id: str, body: dict[str, Any] = Body(...), worker=Depends(require_worker)) -> dict[str, Any]:
    return q.heartbeat(get_db(), worker, job_id, str(body.get("token", "")))


@app.post("/api/worker/jobs/{job_id}/complete")
def worker_complete(job_id: str, body: dict[str, Any] = Body(...), worker=Depends(require_worker)) -> dict[str, Any]:
    return q.complete(get_db(), worker, job_id, str(body.get("token", "")), str(body.get("request_id", "")),
                      body.get("outputs") or {}, body.get("read_check"), body.get("log"), body.get("metrics"),
                      body.get("sources"), body.get("rolls"))


@app.post("/api/worker/jobs/{job_id}/fail")
def worker_fail(job_id: str, body: dict[str, Any] = Body(...), worker=Depends(require_worker)) -> dict[str, Any]:
    return q.fail(get_db(), worker, job_id, str(body.get("token", "")), str(body.get("request_id", "")),
                  str(body.get("error", ""))[:4000], bool(body.get("retryable", True)), body.get("kind"),
                  body.get("log"), body.get("metrics"), body.get("sources"), body.get("rolls"))


def main() -> None:
    import uvicorn

    host = os.environ.get("ANVIL_HOST", "127.0.0.1")
    port = int(os.environ.get("ANVIL_PORT", "8790"))
    uvicorn.run(app, host=host, port=port, reload=False, log_level=os.environ.get("ANVIL_LOG", "warning"))


if __name__ == "__main__":
    main()
