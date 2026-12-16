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
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Any, Callable

import anyio
from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response, StreamingResponse

from . import __version__
from . import disclosures, polls, queue as q
from .chatbox import ChatError
from .bodies import (AgentCreate, AgentFull, AgentPick, AgentRegroup, AgentRestore, AgentSearch, AgentTake, AgentUpdate, BlobsMissing, BoxJobsQuery, BoxStatsClear, BoxStatsPurge, ClockFire, CommentAnswer,
                     CommentsCheck, CommentsCollect, CommentSent, CommentsOpen, CommentUnreachable, DisclosureReserve,
                     DisclosureSave, DisclosureWindow, DocRecord, DocWanted, EditRestore, ExamplePdf, FactoriesSwitch, FactorySwitch, FlowDoc,
                     FlowOpenHave, GatewaySet, ImportAdd, InboxClear, InboxImport, JobBeat, JobComplete, JobFail, MachineBeat,
                     LiveKick, LiveSync, LocalWorkerSet, MemberApprove, MemberInstaller, MemberRequest, MemoryCreate,
                     MemoryDelete, NoteCreate, NoteHistClear, NoteSave, NoticeDelete, NoticePost,
                     PanelAnalyze, PanelBox, PanelBuild, PanelFake, PanelHealth, PanelImprove, PanelMainSet, PiecePathQuery,
                     ProjectCreate, ProjectDelete, ProjectGroups, ProjectOpen, ProjectPanel,
                     ProjectPath, ProjectRename, ProjectTeam, ReadLinkGate, ReadLinkPage, ReadTest, RunBox, RunGroup, RunPresetSave, RunRelease,
                     RoutesSave, RunStart, RunStop, ScheduleSet, ScriptPackages, SlotSave,
                     StockBackup, StockDelete, StockListClear, StockLogClear, StockOrder, StockPathQuery, StockRedo, StockRestore, StockToStore, TeamFlowCreate, TeamFlowRename, TeamLiveSync,
                     MemberRoleSet, TeamPublish, TeamRunGroup, TeamRunGroupOn, TeamRunOn, TeamRunRelease, TeamRunStart, ToolChanges, ToolChangesTry, ToolJoin, ToolKit, ToolTicketDrop,
                     UnusedFilesDelete,
                     TeamValveSet, ValveSet, ViewLinkSet, WorkerClaim, WorkerPause, WorkerRegister, ChatLease, ChatAllow, PasteAnswer, PasteDrop, thai_errors)
from .compile import compile_flow
from .gunzip import GunzipBody
from .installer import KitIncomplete
from .projects import ProjectError

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("ANVIL_DATA_DIR", ROOT / "data"))
THREADS = int(os.environ.get("ANVIL_THREADS", "100"))  # threads for the plain-def routes (phase 7 item 146)
BLOB_WRITE_BYTES = 1024 * 1024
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
                db = connect()
                try:  # 📚 once: the central Agent library into each factory's own (phase 7 item 203)
                    from .agents import move_to_factories
                    move_to_factories(db, FLOW_DIR, _project_files())
                except Exception as e:  # noqa: BLE001 - what is not moved yet stays where it was: tried again next start
                    print(f"[anvil] 203: Agent library into each factory: {e!r}", flush=True)
                _db = db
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


def _live_loop(stop: threading.Event) -> None:
    """Flows being edited together (phase 7 item 6): who left, locks that ended, writing the folder."""
    from .live import tick
    while not stop.wait(1.0):
        try:
            tick(get_db(), _project_lock)
        except Exception as e:
            print(f"[anvil] live editing: {e!r}", flush=True)


def _reaper(stop: threading.Event) -> None:
    from .gates import tick
    from . import store
    while not stop.wait(REAP_SECONDS):
        try:
            q.reap_expired(get_db())
        except Exception as e:  # keep the loop alive; the next tick retries
            print(f"[anvil] reaper: {e!r}", flush=True)
        try:  # ⏰ only the factories something of which waits for this loop (phase 7 item 251), never one ⏸ off
            awake, since = store.to_tick(get_db())
        except Exception as e:
            print(f"[anvil] factories to look at: {e!r}", flush=True)
            awake, since = [], 0.0
        try:
            tick(get_db(), awake)  # due timeouts and clocks
        except Exception as e:
            print(f"[anvil] gate timers: {e!r}", flush=True)
        try:
            q.tick_series(get_db(), awake)  # runs with a time target ("หยุดเมื่อเวลาผ่านไป n นาที")
        except Exception as e:
            print(f"[anvil] run targets: {e!r}", flush=True)
        try:
            q.tick_loops(get_db(), awake)  # "ทำงานไปเรื่อยๆ" (phase 7 item 234): the next round, after its wait
        except Exception as e:
            print(f"[anvil] runs that go on: {e!r}", flush=True)
        try:
            q.feed_waiting(get_db(), awake)  # "📡 เฝ้ากล่อง" (phase 7 item 172): what came to the boxes of runs that wait
        except Exception as e:
            print(f"[anvil] runs that wait: {e!r}", flush=True)
        try:  # 🗂 ตู้เอกสาร (phase 7 item 256): the top of each queue goes out when the other factory has room
            from .cabinet import tick as cabinet_tick
            cabinet_tick(get_db(), awake)
        except Exception as e:
            print(f"[anvil] document cabinets: {e!r}", flush=True)
        try:  # the ones with nothing left for this loop sleep until a run, a job or a switch wakes them
            q.settle(awake, since)
        except Exception as e:
            print(f"[anvil] factories that sleep: {e!r}", flush=True)
        try:  # inboxes set to "เริ่มรันเองเมื่อมีของเข้า" (phase 7 10C)
            from .factories import autostart
            autostart(get_db(), _saved_flow_or_fail,
                      lambda name, flow: q.publish(get_db(), name, get_flow(name))["version_id"])
        except Exception as e:
            print(f"[anvil] factory inboxes: {e!r}", flush=True)


def _db_guard(stop: threading.Event) -> None:
    """This machine's MongoDB stopped once with nothing to start it again (11 Nov 2026): look every 10 s."""
    from .db import ensure_local_mongo
    while not stop.wait(10):
        try:
            if ensure_local_mongo():
                print(f"[anvil] {datetime.now():%Y-%m-%d %H:%M:%S} the database had stopped: started it again",
                      flush=True)
        except Exception as e:
            print(f"[anvil] database guard: {e!r}", flush=True)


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
    try:  # connect now: a database from before phase 7 10D is moved into one database per factory before any work
        get_db()
    except Exception as e:  # MongoDB not up yet: the first request connects (and moves) instead
        print(f"[anvil] database: {e!r}", flush=True)
    try:  # 🛡 old versions the database did not take before the Server stopped (past.py): known again before any request
        from .past import load as load_past
        load_past(get_db, DATA_DIR)  # the database not up yet: past.flush() reads them later
    except Exception as e:  # noqa: BLE001
        print(f"[anvil] old versions waiting: {e!r}", flush=True)
    try:  # 🧰 changes of the AI tool the Server stopped in the middle of: finished or put back before any request
        from .toolchange import recover
        if recover(_tool_place, get_db()):
            print("[anvil] AI tool: changes left half way finished or put back", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[anvil] AI tool changes after a stop: {e!r}", flush=True)
    # the routes written as plain def run on these threads: 40 (AnyIO's own number) were taken by a few slow claims
    # while the heartbeats behind them waited past their lease (phase 7 item 146)
    anyio.to_thread.current_default_thread_limiter().total_tokens = THREADS
    stop = threading.Event()
    t = threading.Thread(target=_reaper, args=(stop,), daemon=True, name="anvil-reaper")
    t.start()
    threading.Thread(target=_live_loop, args=(stop,), daemon=True, name="anvil-live").start()
    threading.Thread(target=_db_guard, args=(stop,), daemon=True, name="anvil-db-guard").start()
    if BACKUP_HOURS > 0:
        threading.Thread(target=_backup_loop, args=(stop,), daemon=True, name="anvil-backup").start()
    if gateway().wanted():
        try:
            gateway().open()  # the way in from other houses stays open across restarts until closed
        except Exception as e:
            print(f"[anvil] gateway: {e}", flush=True)
    slots = _local_wanted()
    if slots:
        # the worker of this machine was on when the server stopped: on again, once the server is listening
        def _again() -> None:
            if not stop.wait(1.5):
                try:
                    _set_local_worker(slots)
                    print(f"[anvil] worker of this machine on again ({slots} slots)", flush=True)
                except Exception as e:
                    print(f"[anvil] worker of this machine: {e!r}", flush=True)
        threading.Thread(target=_again, daemon=True, name="anvil-local-worker").start()
    yield
    if _gw is not None:
        _gw.close(remember=False)
    stop.set()
    _stop_local_worker()


app = FastAPI(title="ANVIL", version=__version__, lifespan=lifespan)
# phase 7 item 159: a gzipped body (the team web squeezes big ones) is unpacked before any route reads it. Added
# first so it sits inside _team_cors: its Thai refusals still carry the team web's CORS headers
app.add_middleware(GunzipBody)


@app.exception_handler(q.QueueError)
async def _queue_error(_req: Request, e: q.QueueError):
    return JSONResponse(status_code=e.status, content={"detail": e.message, "code": e.code, "issues": e.detail})


@app.exception_handler(ChatError)
async def _chat_error(_req: Request, e: ChatError):
    """🔌 / ✋ boxes (chatbox.py, phase 7 item 250): a Thai refusal, said as it is."""
    return JSONResponse(status_code=e.status, content={"detail": str(e), "code": "CHAT"})


@app.exception_handler(ProjectError)
async def _project_error(_req: Request, e: ProjectError):
    return JSONResponse(status_code=e.status, content={"detail": e.message, "code": e.code, "info": e.detail})


@app.exception_handler(KitIncomplete)
async def _kit_incomplete(_req: Request, e: KitIncomplete):
    """The Worker files on this machine ask for a module that is not here (installer.kit_files): no installer and no
    update goes out until they are complete, and the member's screen says why."""
    return JSONResponse(status_code=503, content={"detail": str(e), "code": "KIT_INCOMPLETE"})


@app.exception_handler(RequestValidationError)
async def _bad_request(_req: Request, e: RequestValidationError):
    """A body or a value a route's model (anvil/bodies.py) refused: one Thai line the screen shows as it is."""
    return JSONResponse(status_code=422, content={"detail": thai_errors(list(e.errors())), "code": "BAD_REQUEST"})


def open_route(why: str):
    """Marks a route anyone may call (no Depends(require_...)), with the reason; anvil_lint.py L2 asks for one."""
    def mark(fn):
        fn.open_route = why
        return fn
    return mark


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


def require_member(x_member_key: str | None = Header(default=None)) -> dict[str, Any]:
    """A team member approved by the owner (phase 7 item 2). Never counts as the owner (require_admin)."""
    from .members import check
    return check(get_db(), x_member_key, "view")


def require_member_edit(x_member_key: str | None = Header(default=None)) -> dict[str, Any]:
    from .members import check
    return check(get_db(), x_member_key, "edit")


def require_member_admin(x_member_key: str | None = Header(default=None)) -> dict[str, Any]:
    """🛡 A member the owner made แอดมิน: ▶ รัน on the machines they pick. Still never the owner (require_admin)."""
    from .members import check
    return check(get_db(), x_member_key, "admin")


def require_tool(x_anvil_tool_key: str | None = Header(default=None),
                 x_anvil_tool: str | None = Header(default=None)) -> dict[str, Any]:
    """🧰 A member's AI tool (phase 7 item 189), in a version the Server still takes. Never the owner, wherever it
    calls from (is_local is not asked), and no member or worker route takes its key."""
    from .members import check_tool
    from .toolchange import check_version
    return check_tool(get_db(), x_anvil_tool_key, "view", check_version(x_anvil_tool))


def require_tool_edit(x_anvil_tool_key: str | None = Header(default=None),
                      x_anvil_tool: str | None = Header(default=None)) -> dict[str, Any]:
    """The same, for a change: the member may edit now (put back to view only after ลอง, ส่งจริง is refused)."""
    from .members import check_tool
    from .toolchange import check_version
    return check_tool(get_db(), x_anvil_tool_key, "edit", check_version(x_anvil_tool))


# The team web lives on another address (Cloudflare): only the member calls may be called from there.
TEAM_ORIGINS = {o.strip().rstrip("/") for o in os.environ.get(
    "ANVIL_TEAM_ORIGINS", "https://mute-recipe-fe57.toptop666.workers.dev,http://localhost:5174,http://127.0.0.1:5174").split(",")
    if o.strip()}
TEAM_PATHS = {"/api/members/request", "/api/members/me", "/api/members/installer", "/api/health"}
TEAM_PREFIX = "/api/team/"  # member-only calls (phase 7 items 3–6); never an owner's call


@app.middleware("http")
async def _team_cors(request: Request, call_next):
    origin = request.headers.get("origin", "").rstrip("/")
    path = request.url.path
    team = origin in TEAM_ORIGINS and (path in TEAM_PATHS or path.startswith(TEAM_PREFIX))
    if team and request.method == "OPTIONS":
        resp = Response(status_code=204)
    else:
        resp = await call_next(request)
    if team:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"  # DELETE: notes, run settings
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Member-Key, Content-Encoding"  # item 159
        resp.headers["Access-Control-Max-Age"] = "600"
        resp.headers["Vary"] = "Origin"
    return resp


class _TeamGzip:
    """Phase 7 item 87 (owner 16 Nov 2026: big factories open slowly on the team web): what the team web asks for
    goes out through the owner's home internet, and its JSON squeezes to a third or less (a 7 MB factory to
    1–4 MB). Only the team calls and the check, only for a browser that asks for gzip; never a stored file."""

    def __init__(self, app):
        from starlette.middleware.gzip import GZipMiddleware
        self.app = app
        self.gz = GZipMiddleware(app, minimum_size=4096, compresslevel=6, exclude_content_types=(
            "application/octet-stream", "application/zip", "application/gzip", "image/*", "audio/*", "video/*",
            "text/event-stream"))

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "") if scope["type"] == "http" else ""
        if (path.startswith(TEAM_PREFIX) or path == "/api/compile") and "/blobs" not in path:
            await self.gz(scope, receive, send)
        else:
            await self.app(scope, receive, send)


app.add_middleware(_TeamGzip)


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


_registry = None
_project_lock = threading.RLock()


def registry():
    """The projects this machine knows (data/projects.json)."""
    global _registry
    if _registry is None:
        from .projects import Registry
        _registry = Registry(DATA_DIR / "projects.json")
    return _registry


def _project_folder(name: str) -> Path | None:
    """The folder of a project; None when `name` is not a project (an old-style flow in data/flows)."""
    from .projects import is_project
    e = registry().get(name)
    if not e:
        return None
    folder = Path(e["path"])
    if not is_project(folder):
        raise ProjectError(404, f"หาโฟลเดอร์ของโปรเจกต์ {name} ไม่เจอ: {folder} (ถูกย้ายหรือลบ?)", "MISSING")
    return folder


def _project_files() -> dict[str, Path]:
    """name → ผัง.anvil.json of every project (to count where the library's Agents are used)."""
    from .projects import FLOW_FILE
    return {n: Path(e["path"]) / FLOW_FILE for n, e in registry().load()["projects"].items()}


@app.get("/api/health")
@open_route("a Worker or the team web asks first, before it has a key: says only that this is ANVIL")
def health() -> dict[str, Any]:
    # no key needed: a Worker asks this first, to be sure it talks to this ANVIL Server before sending its key
    # "db": the database answers too (11 Nov 2026 it was down while this still said ok)
    from .db import reachable
    # "gzip_in" (phase 7 item 159): this Server unpacks a gzipped body, so the team web may squeeze a big one
    return {"ok": True, "service": "anvil", "version": __version__, "server_id": server_id(), "db": reachable(),
            "gzip_in": True}


def server_id() -> str:
    """This Server's public identity (phase 5 C5): Workers remember it when they join, the Sheet row carries it."""
    return _secret("server_id", "ANVIL_SERVER_ID")


@app.get("/api/flows", dependencies=[Depends(require_admin)])
def list_flows() -> list[dict[str, Any]]:
    """Projects (one folder each) and old-style flows in data/flows that are not in a folder yet."""
    from .projects import FLOW_FILE
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    projects = registry().load()["projects"]
    for name, e in projects.items():
        p = Path(e["path"]) / FLOW_FILE
        try:
            st = p.stat()
            items.append({"name": name, "updated_at": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
                          "bytes": st.st_size, "kind": "project", "path": e["path"]})
        except OSError:
            items.append({"name": name, "updated_at": e.get("opened_at"), "bytes": 0, "kind": "project",
                          "path": e["path"], "missing": True})
    for p in FLOW_DIR.glob("*.json"):
        if p.stem not in projects:
            items.append({"name": p.stem, "updated_at": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(),
                          "bytes": p.stat().st_size, "kind": "legacy"})
    items.sort(key=lambda x: x.get("updated_at") or "", reverse=True)
    return items


@app.get("/api/flows/{name}", dependencies=[Depends(require_admin)])
def get_flow(name: str) -> dict[str, Any]:
    folder = _project_folder(name)
    if folder is not None:
        from .projects import read_project
        with _project_lock:
            return {**read_project(get_db(), folder)["flow"], "name": name}
    p = _path(name)
    if not p.exists():
        raise HTTPException(404, "ไม่พบผังนี้")
    return json.loads(p.read_text(encoding="utf-8"))


@app.put("/api/flows/{name}", dependencies=[Depends(require_admin)])
def save_flow(name: str, body: FlowDoc, x_anvil_stamp: str | None = Header(default=None),
              x_anvil_force: str | None = Header(default=None)) -> dict[str, Any]:
    """A project is written into its folder. With X-Anvil-Stamp (what the editor last read or wrote) the save
    is refused when another program changed the folder since (409 CHANGED_OUTSIDE), unless X-Anvil-Force."""
    flow = body.doc()
    folder = _project_folder(name)
    if folder is None:
        from .teamshare import renamed_to
        to = renamed_to(get_db(), name)
        if to and registry().get(to):
            raise ProjectError(409, f"โรงงานนี้เปลี่ยนชื่อเป็น \"{to}\" แล้ว · เปิดชื่อใหม่จากหน้าโปรเจกต์", "RENAMED", {"new_name": to})
    p = _path(name) if folder is None else None
    data = json.dumps(flow, ensure_ascii=False, indent=2).encode("utf-8")
    if len(data) > MAX_FLOW_BYTES:
        raise HTTPException(413, "ผังใหญ่เกิน 8 MB")
    result = compile_flow(flow)
    if any(i["code"] in ("NOT_OBJECT", "SCHEMA", "SHAPE") for i in result["issues"]):
        raise HTTPException(422, "ไฟล์ผังไม่ใช่รูปแบบ anvil-flow/1")
    if folder is not None:
        from .projects import read_project, stamp, write_project
        from .live import author_next
        # the room notices the folder and keeps the history itself. Told BEFORE the project lock: the room takes
        # its own lock first and the project lock inside it (sync, tick, restore), so asking the room while
        # holding the project lock froze the whole Server (phase 7 item 103)
        in_room = author_next(name, "หัวหน้า")
        with _project_lock:
            if x_anvil_stamp and not x_anvil_force:
                now = stamp(folder)
                if now["stamp"] != x_anvil_stamp:
                    if in_room:
                        author_next(name, None)  # nothing written: the next change is not the owner's
                    raise ProjectError(409, "ไฟล์ในโฟลเดอร์ถูกแก้จากข้างนอก", "CHANGED_OUTSIDE", now)
            old = None
            if not in_room:
                try:
                    old = read_project(get_db(), folder)["flow"]
                except ProjectError:
                    old = None
            r = write_project(get_db(), folder, {**flow, "name": name})
        if not in_room:
            try:
                from .history import saved as history_saved
                history_saved(get_db(), name, old, {**flow, "name": name})
            except Exception as e:  # the save itself is done
                print(f"[anvil] history {name}: {e!r}", flush=True)
        return {"saved": name, "bytes": len(data), "ok": result["ok"], "issues": len(result["issues"]),
                "stamp": r["stamp"], "files": r["files"], "path": str(folder)}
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
def compile_endpoint(body: FlowDoc) -> dict[str, Any]:
    """What is wrong with the flow on the screen, as issues (never refused for its content: a body that is not a
    flow at all is)."""
    from .agents import box_agent, resolve
    from .compile import for_editor
    from .flowcheck import check
    flow = body.doc()
    lib = _library_of(flow.get("name"), create=False)
    if lib is not None and any(box_agent(n) for n in flow.get("nodes") or []):
        flow = resolve(lib, flow)  # check the Agents as the factory's library has them
    return for_editor(check(get_db(), flow, _saved_flow))


def _saved_flow(name: str) -> dict[str, Any] | None:
    """A factory's flow as saved (its ผัง.anvil.json only, no files read): for checks across factories."""
    from .projects import read_doc
    folder = _project_folder(name) if registry().get(name) else None
    if folder is not None:
        return read_doc(folder)
    p = _path(name)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _saved_flow_or_fail(name: str) -> dict[str, Any]:
    doc = _saved_flow(name)
    if doc is None:
        raise ProjectError(404, f"ไม่พบโรงงาน {name}", "MISSING")
    return doc


# ---------------------------------------------------------------- projects: one folder each (phase 4)

def _local_only(request: Request) -> None:
    """Browsing folders / opening File Explorer: only on the Server's own machine."""
    if not is_local(request):
        raise HTTPException(403, "ใช้ได้เฉพาะบนเครื่อง Server")


def _abs_folder(raw: Any) -> Path:
    s = str(raw or "").strip().strip('"')
    p = Path(s)
    if not s or not p.is_absolute():
        raise ProjectError(422, "ต้องเป็นที่อยู่โฟลเดอร์แบบเต็ม เช่น C:\\Users\\ชื่อ\\Documents\\ANVIL", "BAD_PATH")
    return p


def _name_taken(name: str) -> str | None:
    e = registry().get(name)
    if e:
        return e["path"]
    if (FLOW_DIR / f"{name}.json").exists():
        return str(FLOW_DIR / f"{name}.json")
    return None


def _boxes(doc: dict[str, Any]) -> int:
    return sum(1 for n in doc.get("nodes") or [] if isinstance(n, dict) and n.get("kind") == "box")


@app.get("/api/projects", dependencies=[Depends(require_admin)])
def projects_list(request: Request) -> dict[str, Any]:
    """หน้าโปรเจกต์: the projects this machine knows (newest first) and old-style flows not moved yet."""
    from .projects import is_project, project_info, read_doc
    from .teamshare import shared
    j = registry().load()
    team = set(shared(get_db()))
    out = []
    for name, e in j["projects"].items():
        folder = Path(e["path"])
        item: dict[str, Any] = {"name": name, "path": e["path"], "opened_at": e.get("opened_at"),
                                "missing": not is_project(folder), "boxes": None, "saved_at": None, "team": name in team}
        if not item["missing"]:
            try:
                doc = read_doc(folder)
                item["boxes"], item["saved_at"] = _boxes(doc), project_info(doc).get("saved_at")
            except ProjectError as err:
                item["error"] = err.message
        out.append(item)
    out.sort(key=lambda x: x.get("opened_at") or "", reverse=True)
    legacy = sorted((p for p in FLOW_DIR.glob("*.json") if p.stem not in j["projects"]) if FLOW_DIR.exists() else [],
                    key=lambda p: p.stat().st_mtime, reverse=True)
    return {"root": str(registry().root()), "projects": out, "legacy": [p.stem for p in legacy],
            "local": is_local(request)}


_sends: dict[str, tuple[tuple[int, int], list[str]]] = {}  # flow file → (its date and size, the factories it sends to)


def _sends_names(name: str) -> list[str] | None:
    """The factories this one sends to, for the project list (None = it cannot be read). Read again only when its file
    changed (phase 8 item 278: every open page had every factory's file read and parsed again each 6 seconds)."""
    from .factories import sends_of
    from .projects import FLOW_FILE
    folder = _project_folder(name)
    if folder is None:
        return None
    st = (folder / FLOW_FILE).stat()
    key, at = str(folder), (st.st_mtime_ns, st.st_size)
    hit = _sends.get(key)
    if hit is None or hit[0] != at:
        doc = _saved_flow(name)
        _sends[key] = hit = (at, sorted({s["factory"] for s in sends_of(doc or {}) if s["factory"]}))
    return hit[1]


TEAM_MADE = "team_made"  # the factories a member made from the team web: {_id: name, member, by, at}


def _overview(only: set[str] | None) -> dict[str, Any]:
    """The project list of the left tab (phase 7 10F): per project who has it open, whether a run of it is
    working (jobs waiting or being worked on), and which projects it sends to. In a steady order (by name),
    so the list does not jump when someone opens another project."""
    from . import store
    from .live import people_in
    from .teamshare import shared
    db = get_db()
    team = set(shared(db))
    people = people_in()
    made = {d["_id"]: d.get("by") for d in db[TEAM_MADE].find({}, {"by": 1})}
    # the factories with jobs waiting or in hand, as the claims see them (phase 7 item 251: one look shared by every
    # page, was a query per factory per page every 5 seconds) · ⏸ the ones switched off
    busy = {f.flow for f in store.busy_factories(db)}
    off = store.off_names(db)
    out = []
    for name in registry().load()["projects"]:
        if only is not None and name not in only:
            continue
        try:
            sends = _sends_names(name)
        except Exception:  # noqa: BLE001 - a folder that cannot be read: listed, marked missing
            sends = None
        out.append({"name": name, "missing": sends is None, "team": name in team, "running": name in busy, "off": name in off,
                    "people": people.get(name, []), "made_by": made.get(name),
                    "sends": sends or []})
    out.sort(key=lambda x: x["name"])
    # 🗂 the owner's groups (phase 7 item 164); the team sees only the projects opened to it, and no group left empty
    listed = {p["name"] for p in out}
    groups = [{"name": g["name"], "projects": [n for n in g["projects"] if n in listed]} for g in registry().groups()]
    if only is not None:
        groups = [g for g in groups if g["projects"]]
    return {"projects": out, "groups": groups}


@app.get("/api/projects/overview", dependencies=[Depends(require_admin)])
async def projects_overview() -> Response:
    return await polls.answer("overview", lambda: _overview(None))


@app.post("/api/projects/groups", dependencies=[Depends(require_admin)])
def projects_groups(body: ProjectGroups) -> dict[str, Any]:
    """🗂 จัดกลุ่มโปรเจกต์ (owner 19 Nov 2026: "โรงงานA -part1 -part2 … ถ้าคลิกที่โรงงาน A มันจะ ขยาย/ย่อ part ได้"):
    the whole layout at once. The owner only: the team sees the groups, it does not arrange them."""
    registry().set_groups([g.model_dump() for g in body.groups])
    return {"groups": registry().groups()}


@app.post("/api/projects", dependencies=[Depends(require_admin)])
def projects_create(body: ProjectCreate) -> dict[str, Any]:
    """สร้างโปรเจกต์ใหม่: <root>/<name>, empty or a copy of another project (its flow, panels and run settings;
    the run history starts fresh)."""
    return _create_project(body.name, _abs_folder(body.root or registry().root()), body.copy_from or "")


def _create_project(name: Any, root: Path, src: str) -> dict[str, Any]:
    from .projects import add_preset, check_name, is_project, list_presets, write_project
    name = check_name(name)
    if _name_taken(name):
        raise ProjectError(409, f"มีโปรเจกต์ชื่อ {name} ในเครื่องนี้แล้ว", "NAME_TAKEN", {"path": _name_taken(name)})
    folder = root / name
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ProjectError(409, f"มีโฟลเดอร์ชื่อนี้แล้ว: {folder}", "FOLDER_EXISTS",
                           {"path": str(folder), "project": is_project(folder)})
    made: list[str] = []
    if src:  # the copy's boxes get Agents of their own: a change in one factory does not change the other (agents.own_copies)
        from .agents import own_copies, resolve
        lib = _library_of(src)
        flow, made = own_copies(lib, _library_of(name), resolve(lib, get_flow(src)))
    else:
        flow = {"schema": "anvil-flow/1", "name": name, "nodes": [], "edges": []}
    with _project_lock:
        try:
            r = write_project(get_db(), folder, {**flow, "name": name})
        except BaseException:
            from .agents import drop_new
            drop_new(_library_of(name), made)
            raise
        if src:
            for x in get_run_presets(src):
                add_preset(folder, x["name"], x["settings"])
        registry().put(name, folder, r["id"], root=root)
    from .teamshare import name_back
    name_back(get_db(), name)
    return {"name": name, "path": str(folder), "presets": len(list_presets(folder))}


@app.post("/api/projects/inspect", dependencies=[Depends(require_admin)])
def projects_inspect(body: ProjectPath) -> dict[str, Any]:
    """Before opening a folder: what it holds, whether it came from another machine, and whether this machine
    already has a project of that name somewhere else. Writes nothing."""
    return _inspect_folder(_abs_folder(body.path))


def _inspect_folder(folder: Path) -> dict[str, Any]:
    """projects_inspect, also asked by projects_open."""
    from .projects import NAME_RE, inspect, is_project
    if not folder.is_dir():
        raise ProjectError(404, f"ไม่พบโฟลเดอร์นี้: {folder}", "NO_FOLDER")
    if not is_project(folder):
        return {"project": None, "path": str(folder)}
    info = inspect(get_db(), folder)
    reg = registry()
    info["known"] = reg.by_path(folder)
    info["other_machine"] = not reg.seen(info["id"])
    info["name_ok"] = bool(NAME_RE.match(info["name"]))
    conflict = None
    if not info["known"]:
        e = reg.get(info["name"])
        if e:
            conflict = {"path": e["path"], "same_id": e.get("id") == info["id"], "missing": not is_project(Path(e["path"]))}
        elif (FLOW_DIR / f"{info['name']}.json").exists():
            conflict = {"path": str(FLOW_DIR / f"{info['name']}.json"), "same_id": False, "missing": False, "legacy": True}
    info["conflict"] = conflict
    return {"project": info, "path": str(folder)}


@app.post("/api/projects/open", dependencies=[Depends(require_admin)])
def projects_open(body: ProjectOpen) -> dict[str, Any]:
    """Put a folder on this machine's list. mode: open (no other project of that name), replace (this folder
    takes the place of the other one), new (a project of its own under new_name, its own run history)."""
    from .projects import FLOW_FILE, _write_atomic, check_name, project_info, read_doc
    folder = _abs_folder(body.path)
    mode = body.mode
    info = _inspect_folder(folder)["project"]
    if info is None:
        raise ProjectError(422, "โฟลเดอร์นี้ยังไม่ใช่โปรเจกต์ ANVIL", "NOT_PROJECT")
    reg = registry()
    if info["known"]:
        reg.touch(info["known"])
        return {"name": info["known"], "other_machine": False}
    name, pid = info["name"], info["id"]
    with _project_lock:
        if mode == "new" or not info["name_ok"]:
            if body.new_name is None:
                raise ProjectError(422, f"ชื่อโฟลเดอร์ \"{info['name']}\" ใช้เป็นชื่อโปรเจกต์ไม่ได้ · เปิดเป็นโปรเจกต์ใหม่ (mode: new) พร้อมตั้งชื่อใหม่ (new_name)", "NAME")
            name = check_name(body.new_name)
            if _name_taken(name):
                raise ProjectError(409, f"มีโปรเจกต์ชื่อ {name} ในเครื่องนี้แล้ว", "NAME_TAKEN")
            doc = read_doc(folder)
            pid = "pj_" + secrets.token_hex(8)
            from .agents import drop_new, own_copies
            # a copied folder: Agents of its own, as a copy made here · from the library of the factory of its old
            # name on this machine when there is one, else from the copies its boxes hold
            doc, made = own_copies(_library_of(info["name"], create=False), _library_of(name), doc)
            doc["name"] = name
            doc["anvil_project"] = {**project_info(doc), "id": pid}
            try:
                _write_atomic(folder / FLOW_FILE, json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"))
            except BaseException:
                drop_new(_library_of(name), made)
                raise
        elif info["conflict"]:
            if mode != "replace":
                raise ProjectError(409, f"เครื่องนี้มีโปรเจกต์ชื่อ {name} อยู่แล้ว", "CONFLICT", info["conflict"])
            from .gates import schedule_info, set_schedule as ss
            if schedule_info(get_db(), name).get("active"):
                ss(get_db(), name, None, False)  # the one replaced stops firing its clocks
        reg.put(name, folder, pid)
    return {"name": name, "other_machine": info["other_machine"]}


def _sync_agents(db, r: dict[str, Any]) -> int:
    """A project's boxes carry a copy of their Agent; the library may hold another version of it (phase 7 item 189
    step 2ก). Each copy says which version of the library it was written from (executor.agent.rev):
      - from the library's version now, and different: the folder was edited by another program since (an AGENTS.md
        changed with Notepad, a copy brought from another machine): the folder's goes into the library
      - from another version: the library changed since the folder got its copy: the library's stays (a factory left
        open with an old copy wrote it back over a newer one, before) · edited in the folder too = said
      - a copy that says no version (written before 2ก, or by a program that took it off): which version it was made
        from cannot be told, so the library's stays (Codex 22 Nov 2026: an old copy with the same files and older
        settings went back over a newer library, the files' past did not see settings) · said."""
    from .agent_refs import agent_rev
    from .agents import LOCK, AgentError, box_agent, update
    nodes = [n for n in r["flow"].get("nodes") or [] if box_agent(n)]
    if not nodes:
        return 0
    with LOCK:  # read the library and write the folder's newer Agents as one (agents.LOCK)
        lib = {a["_id"]: a for a in db.agents.find({"_id": {"$in": [box_agent(n) for n in nodes]}})}
        canon = lambda d: json.dumps(d, sort_keys=True, ensure_ascii=False)  # noqa: E731
        done = 0
        for n in nodes:
            a = lib.get(box_agent(n))
            if not a:
                continue
            ref = n["executor"]["agent"]
            mine = {k: v for k, v in n["executor"].items() if k != "agent"}
            if canon(mine) == canon(a.get("def") or {}):
                continue
            now = agent_rev(a["name"], a["def"])
            if not isinstance(ref.get("rev"), str):
                print(f"[anvil] {r['flow'].get('name')}: Agent {a['name']} in the folder says no version: the library's kept", flush=True)
                continue
            if ref["rev"] != now:
                if agent_rev(ref.get("name") or a["name"], mine) != ref["rev"]:
                    print(f"[anvil] {r['flow'].get('name')}: Agent {a['name']} changed in the folder and in the library "
                          "since: the library's kept", flush=True)
                continue
            try:
                update(db, a["_id"], AgentUpdate.model_validate({"def": mine, "base": now}))
                done += 1
            except AgentError:
                pass
        return done


@app.get("/api/projects/{name}/load", dependencies=[Depends(require_admin)])
def project_load(name: str) -> Response:
    """Open a project: the flow (files stored as blobs), the folder's fingerprint (to notice changes made
    by other programs), what is missing."""
    from .projects import read_project, stamp
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    from .live import flush as live_flush
    from .teamshare import shared
    live_flush(get_db(), name, _project_lock)  # edited together: what the others just did is in the folder first
    with _project_lock:
        r = read_project(get_db(), folder)
        st = stamp(folder)
    synced = _sync_agents(_library_of(name), r)
    registry().touch(name)
    out = {"flow": {**r["flow"], "name": name}, "path": str(folder), "warnings": r["warnings"],
           "changed": r["changed"], "synced": synced, "team": name in shared(get_db()), **st}
    return Response(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), media_type="application/json")


@app.post("/api/projects/{name}/panel", dependencies=[Depends(require_admin)])
def project_panel(name: str, body: ProjectPanel) -> dict[str, Any]:
    """A control panel saves itself as you turn it: its two files go straight into the folder (the rest of the
    flow is left as it is in the folder). `was` = the fingerprint before, so the editor can tell whether
    another program had changed the folder meanwhile."""
    from .projects import read_project, stamp, write_project
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    box, panel = body.box, body.panel
    if panel is not None and not all(isinstance(panel.get(k), dict) for k in ("controls", "values")):
        raise HTTPException(422, "แผงควบคุมต้องอ้างไฟล์รายการปุ่มและไฟล์ค่า")
    with _project_lock:
        was = stamp(folder)
        flow = read_project(get_db(), folder)["flow"]
        node = next((n for n in flow.get("nodes") or [] if isinstance(n, dict) and n.get("id") == box), None)
        if node is None or not isinstance(node.get("executor"), dict):
            raise ProjectError(409, "กล่องนี้ยังไม่ได้บันทึกลงโฟลเดอร์ กดบันทึกผังก่อน", "NOT_SAVED")
        ex = {k: v for k, v in node["executor"].items() if k != "panel"}
        node["executor"] = {**ex, "panel": panel} if panel else ex
        r = write_project(get_db(), folder, {**flow, "name": name})
    from .history import record
    record(get_db(), name, "หัวหน้า", "boss", [{"key": f"panel:{box}", "text": f"ปรับแผงควบคุมของกล่อง {node.get('label') or box}"}])
    return {"was": was, "stamp": r["stamp"], "files": r["files"], "written": r["written"]}


@app.get("/api/projects/{name}/edits", dependencies=[Depends(require_admin)])
def project_edits(name: str) -> dict[str, Any]:
    """ประวัติการแก้ (phase 7 item 7): who changed what, and the points the flow can go back to."""
    from .history import listing
    if _project_folder(name) is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    return listing(get_db(), name)


@app.post("/api/projects/{name}/edits/{point}/restore", dependencies=[Depends(require_admin)])
def project_restore(name: str, point: str, body: EditRestore) -> dict[str, Any]:
    """ย้อนผังไปตอนนี้. dry = only what would change. The flow as it is now is kept first, so this can be undone."""
    from .live import restore
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    return restore(get_db(), name, folder, point, "หัวหน้า", _project_lock, dry=body.dry)


@app.post("/api/projects/{name}/slots/{n}", dependencies=[Depends(require_admin)])
def project_slot_save(name: str, n: int, body: SlotSave) -> dict[str, Any]:
    """💾 บันทึกลงช่อง n (phase 7 item 107, owner 17 Nov 2026: "กดบันทึกแล้วเลือก slot ได้ว่าจะ save slot ไหน save ที่อยู่ใน
    slot นี้ระบบจะไม่ลบให้ มีแค่คนเท่านั้นที่เข้ามาลบเอง"): the flow in the folder now (what the others just did first)."""
    return _slot_save(name, n, body, "หัวหน้า", "boss", None)


@app.delete("/api/projects/{name}/slots/{n}", dependencies=[Depends(require_admin)])
def project_slot_delete(name: str, n: int) -> dict[str, Any]:
    """A person deletes what is in slot n (the system never does). The owner: any slot."""
    return _slot_delete(name, n, "หัวหน้า", "boss", None)


def _slot_folder(name: str) -> Path:
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    return folder


def _slot_not_yours(name: str, n: int, member: dict[str, Any] | None, doing: str) -> None:
    """A member saves over or deletes only a slot they saved themselves (phase 7 item 109, owner 17 Nov 2026: the team
    uses the slots too · "ลบได้เฉพาะคนกด"); the owner, any slot."""
    from .history import slot_point
    if member is None:
        return
    p = slot_point(get_db(), name, n)
    if p is not None and p.get("by_id") != member["_id"]:
        raise HTTPException(403, f"ช่อง {n} เป็นของ {p.get('by') or 'คนอื่น'} {doing}ไม่ได้ · ใช้ช่องที่ว่างหรือช่องของคุณ")


def _slot_save(name: str, n: int, body: SlotSave, who: str, side: str, member: dict[str, Any] | None) -> dict[str, Any]:
    from .history import SlotError, record, save_slot
    from .live import flush as live_flush
    from .projects import read_project
    folder = _slot_folder(name)
    _slot_not_yours(name, n, member, "บันทึกทับ")
    live_flush(get_db(), name, _project_lock)
    with _project_lock:
        flow = {**read_project(get_db(), folder)["flow"], "name": name}
    try:
        doc = save_slot(get_db(), name, flow, n, body.label, who, by_id=member["_id"] if member else "boss")
    except SlotError as e:
        raise HTTPException(422, str(e)) from None
    record(get_db(), name, who, side, [{"key": f"slot:{doc['_id']}", "text": f"บันทึกผังลงช่อง {n}" + (f" ({doc['label']})" if doc.get("label") else "")}])
    return {"slot": n, "id": doc["_id"], "at": doc["at"].isoformat(), "label": doc.get("label", "")}


def _slot_delete(name: str, n: int, who: str, side: str, member: dict[str, Any] | None) -> dict[str, Any]:
    from .history import delete_slot, record
    _slot_folder(name)
    _slot_not_yours(name, n, member, "ลบ")
    if not delete_slot(get_db(), name, n):
        raise HTTPException(404, f"ช่อง {n} ว่างอยู่แล้ว")
    record(get_db(), name, who, side, [{"key": f"slot-del:{n}", "text": f"ลบที่บันทึกในช่อง {n}"}])
    return {"slot": n, "deleted": True}


@app.get("/api/projects/{name}/imports", dependencies=[Depends(require_admin)])
def project_imports(name: str) -> list[dict[str, Any]]:
    """Work brought in from the team web (phase 6), newest first: who, when, what changed, and the backup
    of the flow before it (a stored .anvil file) to go back to."""
    out = []
    for d in get_db().share_imports.find({"project": name}).sort("at", -1).limit(100):
        out.append({"id": d["_id"], "project": d["project"], "at": d["at"].isoformat(), "kind": d.get("kind", "import"),
                    "by": d.get("by", ""), "note": d.get("note", ""), "made_at": d.get("made_at"),
                    "backup": d["backup"], "received": d.get("received"), "changes": d.get("changes", [])})
    return out


@app.post("/api/projects/{name}/imports", dependencies=[Depends(require_admin)])
def project_import_add(name: str, body: ImportAdd) -> dict[str, Any]:
    """Note down work brought in from the team web (or its undo), with the backup to go back to."""
    doc = {"_id": "im_" + secrets.token_hex(8), "project": name, "at": datetime.now(timezone.utc),
           "kind": body.kind, "by": body.by, "note": body.note, "made_at": body.made_at,
           "backup": body.backup, "received": body.received, "changes": list(body.changes)}
    get_db().share_imports.insert_one(doc)
    return {**doc, "id": doc.pop("_id"), "at": doc["at"].isoformat()}


@app.get("/api/projects/{name}/stamp", dependencies=[Depends(require_admin)])
async def project_stamp(name: str) -> Response:
    return await polls.answer(("stamp", name), lambda: _stamp_now(name))


def _stamp_now(name: str) -> dict[str, Any]:
    from .projects import stamp
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    from .teamshare import shared
    return {**stamp(folder), "team": name in shared(get_db())}


def _sends_to(other: str, name: str) -> bool:
    from .factories import sends_of
    try:
        return any(s["factory"] == name for s in sends_of(_saved_flow(other) or {}))
    except Exception:  # noqa: BLE001 - an unreadable folder sends nothing
        return False


def _rename_project(name: str, new_name: Any, folder_too: bool, by: str = "หัวหน้า", side: str = "boss") -> dict[str, Any]:
    """A factory's new name (the owner, or a team member from the team web: phase 7 item 84). folder_too also
    renames the folder (fails while another program holds a file in it). Not while it runs or works on a
    schedule. What is kept under the name goes along: its database, the team share, valves, saved run settings,
    pieces waiting in its inboxes, who made it, and the "ส่งไปโรงงานอื่น" pipes of other factories that send to
    it; whoever had it open is told its new name."""
    from . import store
    from .factories import INBOX
    from .gates import schedule_info
    from .history import record as history_record
    from .projects import FLOW_FILE, _write_atomic, check_name, read_doc, stamp
    from .teamshare import rename_note
    new = check_name(new_name)
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    if new == name:
        return {"name": name, "path": str(folder), **stamp(folder), "senders": []}
    if _name_taken(new):
        raise ProjectError(409, f"มีโปรเจกต์ชื่อ {new} ในเครื่องนี้แล้ว", "NAME_TAKEN")
    db = get_db()
    if schedule_info(db, name).get("active"):
        raise ProjectError(409, "ผังนี้เปิดใช้งานตามเวลาอยู่ ปิดการทำงานตามเวลาก่อนจึงเปลี่ยนชื่อได้", "SCHEDULED")
    in_the_way = _runs_in_the_way(db, store.for_flow(db, name, create=False), boss_side=side == "boss")
    if in_the_way:
        raise _running_error(in_the_way, "เปลี่ยนชื่อ")
    senders = [o for o in registry().load()["projects"] if o != name and _sends_to(o, name)]
    from .live import close as live_close
    for n in [name, *senders]:
        live_close(db, n, _project_lock)  # whoever has it open is told; what they did is in the folder
    fixed: list[str] = []
    with _project_lock:
        target = folder
        if folder_too:
            target = folder.with_name(new)
            if target.exists() and os.path.normcase(str(target)) != os.path.normcase(str(folder)):
                raise ProjectError(409, f"มีโฟลเดอร์ชื่อนี้แล้ว: {target}", "FOLDER_EXISTS")
            try:
                folder.rename(target)
            except OSError:
                raise ProjectError(409, "เปลี่ยนชื่อโฟลเดอร์ไม่ได้ มีโปรแกรมอื่นเปิดไฟล์ในโฟลเดอร์ค้างไว้ ปิดโปรแกรมนั้นแล้วลองใหม่ "
                                        "หรือเลือกเปลี่ยนแค่ชื่อผัง", "FOLDER_BUSY")
        doc = read_doc(target)
        doc["name"] = new
        _write_atomic(target / FLOW_FILE, json.dumps(doc, ensure_ascii=False, indent=2).encode("utf-8"))
        registry().rename(name, new, target)
        from .store import rename as rename_factory
        from .teamshare import renamed as rename_shared
        rename_factory(db, name, new)  # its own database goes with it (phase 7 10D)
        rename_shared(db, name, new)  # still open to the team (phase 7 item 3)
        for d in list(db.gate_controls.find({"_id": {"$regex": "^" + re.escape(name) + ":"}})):  # valves go along
            db.gate_controls.replace_one({"_id": new + d["_id"][len(name):]}, {**d, "_id": new + d["_id"][len(name):]}, upsert=True)
            db.gate_controls.delete_one({"_id": d["_id"]})
        db.run_presets.update_many({"flow": name}, {"$set": {"flow": new}})  # ⚙ saved run settings
        db[INBOX].update_many({"flow": name}, {"$set": {"flow": new}})  # pieces other factories sent it
        db[INBOX].update_many({"from.flow": name}, {"$set": {"from.flow": new}})
        made = db[TEAM_MADE].find_one({"_id": name})
        if made:
            db[TEAM_MADE].replace_one({"_id": new}, {**made, "_id": new}, upsert=True)
            db[TEAM_MADE].delete_one({"_id": name})
        rename_note(db, name, new, by)
        for o in senders:  # their "ส่งไปโรงงานอื่น" pipes point at the new name
            of = _project_folder(o)
            if of is None:
                continue
            odoc = read_doc(of)
            n = 0
            for node in odoc.get("nodes") or []:
                g = node.get("gate") if isinstance(node, dict) else None
                if node.get("kind") == "gate" and isinstance(g, dict) and g.get("type") == "send" \
                        and str(g.get("factory") or "").strip() == name:
                    g["factory"] = new
                    n += 1
            if n:
                _write_atomic(of / FLOW_FILE, json.dumps(odoc, ensure_ascii=False, indent=2).encode("utf-8"))
                fixed.append(o)
    try:  # in the edit history: who renamed it
        history_record(db, new, by, side, [{"key": "flow-name", "text": f"เปลี่ยนชื่อโรงงาน {name} → {new}"}])
        for o in fixed:
            history_record(db, o, by, side, [{"key": f"send-to:{new}", "text": f"ท่อส่งไปโรงงานอื่น: ปลายทางเปลี่ยนชื่อ {name} → {new}"}])
    except Exception as e:  # noqa: BLE001 - the rename itself is done
        print(f"[anvil] history rename {name}: {e!r}", flush=True)
    return {"name": new, "path": str(target), **stamp(target), "senders": fixed}


@app.post("/api/projects/{name}/rename", dependencies=[Depends(require_admin)])
def project_rename(name: str, body: ProjectRename) -> dict[str, Any]:
    """New name; folder = true also renames the folder (fails while another program holds a file in it)."""
    return _rename_project(name, body.new_name, body.folder)


@app.post("/api/projects/{name}/reveal", dependencies=[Depends(require_admin)])
def project_reveal(name: str, request: Request) -> dict[str, Any]:
    """เปิดใน File Explorer (on the Server's machine)."""
    _local_only(request)
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    if os.name != "nt":
        raise HTTPException(501, "เปิดโฟลเดอร์ได้เฉพาะบน Windows")
    os.startfile(str(folder))  # noqa: S606 (a folder this machine's list names)
    return {"opened": str(folder)}


@app.get("/api/projects/{name}/zip", dependencies=[Depends(require_admin)])
def project_zip(name: str) -> StreamingResponse:
    """บีบเป็น .zip เพื่อส่งต่อ: the whole folder."""
    from urllib.parse import quote
    from .projects import zip_folder
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    return StreamingResponse(zip_folder(folder), media_type="application/zip",
                             headers={"Content-Disposition": f"attachment; filename=\"project.zip\"; filename*=UTF-8''{quote(folder.name + '.zip')}"})


@app.delete("/api/projects/{name}", dependencies=[Depends(require_admin)])
def project_forget(name: str) -> dict[str, Any]:
    """เอาออกจากรายการ: the folder itself is not touched."""
    if not registry().remove(name):
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    from .live import close as live_close
    from .teamshare import forget
    live_close(get_db(), name, _project_lock)
    forget(get_db(), name)
    return {"removed": name}


def _runs_in_the_way(db: Any, f: Any, boss_side: bool = True) -> list[dict[str, Any]]:
    """The runs that keep a factory from being deleted or renamed (a job READY or CLAIMED), each with who started it
    and whether anyone can still work on it (phase 7 item 161: the screen said only "กำลังรันอยู่ 1 งาน" for a run of
    a member taken off the team, which no machine would ever take, and the owner could not find it to cancel)."""
    if f is None:
        return []
    jobs = {g["_id"]: g["n"] for g in f.jobs.aggregate([{"$match": {"status": {"$in": ["READY", "CLAIMED"]}}},
                                                       {"$group": {"_id": "$run_id", "n": {"$sum": 1}}}])}
    found = {r["_id"]: r for r in f.runs.find({"_id": {"$in": list(jobs)}}, {"member": 1, "admin": 1, "by": 1, "created_at": 1})}
    # a job whose run is not on record still counts (it would still keep the factory): shown as the owner's
    runs = [found.get(rid) or {"_id": rid, "created_at": datetime.min.replace(tzinfo=timezone.utc)} for rid in jobs]
    status = {m["_id"]: m["status"] for m in db.members.find({"_id": {"$in": [r["member"] for r in runs if r.get("member")]}}, {"status": 1})}
    out = []
    for r in sorted(runs, key=lambda r: r["created_at"]):
        if r.get("admin"):  # 🛡 a แอดมิน's run on the machines picked: the owner's machines may work on it
            who = f"รอบของ {r.get('by') or 'แอดมิน'} (แอดมินสั่งบนเครื่องที่เลือก)"
        elif not r.get("member"):
            who = "รอบของคุณ" if boss_side else "รอบของหัวหน้า"  # the team web's rename asks too (item 84)
        else:
            by = r.get("by") or "สมาชิก"
            who = {"approved": f"รอบของ {by}", "suspended": f"รอบของ {by} (ถูกระงับสิทธิ์อยู่ งานรอจนกว่าจะคืนสิทธิ์)"}.get(
                status.get(r["member"]), f"รอบของ {by} (ลบออกจากทีมแล้ว ไม่มีเครื่องไหนทำให้ได้)")
        out.append({"run_id": r["_id"], "jobs": jobs[r["_id"]], "who": who, "created_at": r["created_at"].isoformat()})
    return out


def _running_error(in_the_way: list[dict[str, Any]], then: str) -> ProjectError:
    """409 RUNNING naming whose runs are in the way; info.in_the_way lets the screen cancel them."""
    whose = " · ".join(f"{r['who']} {r['jobs']} งาน" for r in in_the_way)
    return ProjectError(409, f"โรงงานนี้กำลังรันอยู่: {whose} · หยุดหรือยกเลิกรอบก่อนจึง{then}ได้", "RUNNING",
                        {"in_the_way": in_the_way})


def _delete_info(name: str) -> dict[str, Any]:
    """What deleting this factory takes away, for the question before it."""
    from . import store
    from .factories import INBOX, sends_of
    from .gates import schedule_info
    from .live import people_in
    from .stock import summary
    from .teamshare import shared
    db = get_db()
    f = store.for_flow(db, name, create=False)
    in_the_way = _runs_in_the_way(db, f)
    pieces = 0
    if f is not None:
        try:
            pieces = sum(b.get("here", 0) + b.get("held", 0) for b in summary(db, name)["boxes"].values())
        except Exception:  # noqa: BLE001 - only for the question
            pieces = 0
    senders = []
    for other in registry().load()["projects"]:
        if other == name:
            continue
        try:
            if any(s["factory"] == name for s in sends_of(_saved_flow(other) or {})):
                senders.append(other)
        except Exception:  # noqa: BLE001 - an unreadable folder sends nothing
            pass
    return {"name": name, "running": sum(r["jobs"] for r in in_the_way), "in_the_way": in_the_way, "pieces": pieces,
            "runs": f.runs.count_documents({}) if f is not None else 0,
            "notes": f.notes.count_documents({}) if f is not None else 0,
            "waiting": db[INBOX].count_documents({"flow": name, "status": "waiting"}),
            "people": [p["name"] for p in people_in().get(name, [])], "team": name in shared(db),
            "senders": sorted(senders), "scheduled": bool(schedule_info(db, name).get("active")),
            "folder": str(_project_folder(name) or "")}


TRASH_ENV = "ANVIL_TRASH_DIR"  # (tests) move deleted folders here instead of the Windows Recycle Bin


def _to_trash(folder: Path) -> str:
    """The folder goes to the Windows Recycle Bin (put back from there if it was a mistake). Not on Windows, on a
    network folder (no Recycle Bin there: it would be gone for good) or in tests: moved into a trash folder."""
    alt = os.environ.get(TRASH_ENV)
    if os.name == "nt" and not alt and not str(folder).startswith("\\\\"):
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", ctypes.c_uint), ("pFrom", wintypes.LPCWSTR),
                        ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                        ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
        FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 3, 0x4, 0x10, 0x40, 0x400
        op = SHFILEOPSTRUCTW(None, FO_DELETE, str(folder) + "\0", None,
                             FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI, False, None, None)
        r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if r or op.fAnyOperationsAborted or folder.exists():
            raise ProjectError(409, "ย้ายโฟลเดอร์ไปถังขยะไม่ได้ อาจมีโปรแกรมอื่นเปิดไฟล์ในโฟลเดอร์ค้างไว้ ปิดโปรแกรมนั้นแล้วลองใหม่", "FOLDER_BUSY")
        return "ถังขยะ (Recycle Bin)"
    import shutil
    from datetime import datetime
    root = Path(alt) if alt else folder.parent / "ANVIL ถังขยะ"
    root.mkdir(parents=True, exist_ok=True)
    dest = root / f"{folder.name} {datetime.now().strftime('%Y-%m-%d %H%M%S')}"
    try:
        shutil.move(str(folder), str(dest))
    except OSError:
        raise ProjectError(409, "ย้ายโฟลเดอร์ไม่ได้ อาจมีโปรแกรมอื่นเปิดไฟล์ในโฟลเดอร์ค้างไว้ ปิดโปรแกรมนั้นแล้วลองใหม่", "FOLDER_BUSY") from None
    return str(dest)


@app.post("/api/projects/{name}/delete", dependencies=[Depends(require_admin)])
def project_delete(name: str, body: ProjectDelete) -> dict[str, Any]:
    """ลบโรงงาน (owner only; owner 10 Nov 2026: "ฉันสามารถลบโรงงานได้ไหม" → "ทำเลย"). dry = only what it would take
    away. Not while it runs or works on a schedule. The folder goes to the Recycle Bin; the factory is closed to
    the team, off the list; its database is taken off the name (kept, nobody sees it); its valves and the
    pieces other factories sent it that nobody took yet go."""
    from . import store
    from .factories import INBOX
    from .live import close as live_close
    from .teamshare import forget
    if registry().get(name) is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    info = _delete_info(name)
    if body.dry:
        return info
    if info["in_the_way"]:
        raise _running_error(info["in_the_way"], "ลบ")
    if info["scheduled"]:
        raise ProjectError(409, "โรงงานนี้เปิดทำงานตามเวลาอยู่ ปิดการทำงานตามเวลาก่อนจึงลบได้", "SCHEDULED")
    db = get_db()
    live_close(db, name, _project_lock)  # whoever has it open is told
    forget(db, name)  # closed to the team
    folder = _project_folder(name)
    with _project_lock:
        where = _to_trash(folder) if folder is not None and folder.exists() else ""
        registry().remove(name)
    store.retire(db, name)
    db.gate_controls.delete_many({"_id": {"$regex": "^" + re.escape(name) + ":"}})
    dropped = db[INBOX].delete_many({"flow": name, "status": "waiting"}).deleted_count
    db[TEAM_MADE].delete_one({"_id": name})
    return {"deleted": name, "trash": where, "inbox_dropped": dropped}


def _factory_switch(name: str, on: bool, by: str) -> dict[str, Any]:
    """⏸ / ▶ of the owner and of the team (phase 7 item 251): queue.switch_factory, after the factory is known (a
    project folder, or a factory that has a database: never one made up by a mistyped name)."""
    from . import store
    if _project_folder(name) is None and store.for_flow(get_db(), name, create=False) is None:
        raise ProjectError(404, f"ไม่พบโรงงาน {name}", "NOT_FOUND")
    return q.switch_factory(get_db(), name, on, by)


@app.post("/api/projects/{name}/power", dependencies=[Depends(require_admin)])
def project_power(name: str, body: FactorySwitch) -> dict[str, Any]:
    """⏸ ปิดโรงงาน / ▶ เปิดโรงงาน (owner 2 Dec 2026: "บางโรงงานไม่ได้ใช้เลย แค่เก็บไว้ดูเฉยๆ จะเชคทำไมอะ")."""
    return _factory_switch(name, body.on, "หัวหน้า")


@app.post("/api/team/flows/{name}/power")
def team_flow_power(name: str, body: FactorySwitch, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """The same switch from the team web: a member who may edit and run, on a factory opened to the team."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _factory_switch(name, body.on, member["name"])


def _factories_switch(names: Any, on: bool, by: str, only: set[str] | None) -> dict[str, Any]:
    """⏸ / ▶ many factories at once (item 251): names = these (each known, or nothing is switched), stock.ALL = every
    factory the page lists (only = the team's: those opened to it). One by one through queue.switch_factory: a
    factory with a run still going is not switched off, it is said in refused with its runs; the others are."""
    from . import store
    from .stock import ALL
    from .teamshare import check_open
    db = get_db()
    if names is ALL:
        names = [n for n in registry().load()["projects"] if only is None or n in only]
    else:
        names = list(dict.fromkeys(names))
        for n in names:
            if only is not None:
                check_open(db, n)
            elif _project_folder(n) is None and store.for_flow(db, n, create=False) is None:
                raise ProjectError(404, f"ไม่พบโรงงาน {n} · ยังไม่ได้เปิดปิดโรงงานไหนเลย", "NOT_FOUND")
    done, refused = [], []
    for n in names:
        try:
            q.switch_factory(db, n, on, by)
            done.append(n)
        except q.QueueError as e:
            if e.code != "RUNS_GOING":
                raise
            refused.append({"name": n, "message": e.message, "runs": (e.detail or {}).get("runs", [])})
    return {"on": on, "done": done, "refused": refused}


@app.post("/api/projects/power", dependencies=[Depends(require_admin)])
def projects_power(body: FactoriesSwitch) -> dict[str, Any]:
    """⏸ / ▶ เปิดปิดโรงงานทีละหลายโรงงาน (owner 2 Dec 2026: "ปิดโรงงานทุกโรงงานทีเดียวได้ หรือปิดเฉพาะหมวดๆ"):
    every factory (all) or these names (a หมวด)."""
    from .stock import ALL
    return _factories_switch(ALL if body.all else body.names, body.on, "หัวหน้า", None)


@app.post("/api/team/power")
def team_power(body: FactoriesSwitch, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """The same from the team web: a member who may edit and run, on the factories opened to the team only (all =
    every one of those; a name not opened to the team is refused before anything is switched)."""
    from .stock import ALL
    from .teamshare import shared
    return _factories_switch(ALL if body.all else body.names, body.on, member["name"], set(shared(get_db())))


@app.post("/api/projects/{name}/team", dependencies=[Depends(require_admin)])
def project_team(name: str, body: ProjectTeam) -> dict[str, Any]:
    """เปิดผังนี้ให้ทีม (phase 7 item 3): approved members may open it from the team web. Off by default."""
    from .teamshare import set_shared
    if _project_folder(name) is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name} (เปิดให้ทีมได้เฉพาะผังที่อยู่ในโฟลเดอร์)", "NOT_FOUND")
    on = body.open
    if not on:
        from .live import close as live_close
        live_close(get_db(), name, _project_lock)
    set_shared(get_db(), name, on)
    return {"name": name, "team": on}


# ---- editing a flow together (phase 7 item 6): the owner's ANVIL and the team web, about once a second

def _live_sync(name: str, who: dict[str, Any], body: TeamLiveSync) -> dict[str, Any]:
    from .live import sync
    from .teamshare import check_open
    db = get_db()
    check_open(db, name)
    folder = _project_folder(name)
    if folder is None:
        raise ProjectError(404, f"ไม่พบโปรเจกต์ {name}", "NOT_FOUND")
    return sync(db, name, folder, who, body, _project_lock)


@app.post("/api/live/{name}/sync", dependencies=[Depends(require_admin)])
def live_sync_owner(name: str, body: LiveSync) -> dict[str, Any]:
    return _live_sync(name, {"id": "owner", "name": "หัวหน้า", "side": "boss", "edit": True, "boss": True}, body)


@app.post("/api/live/{name}/flush", dependencies=[Depends(require_admin)])
def live_flush_now(name: str) -> dict[str, Any]:
    """บันทึก on a flow edited together: the folder has it now."""
    from .live import flush
    return flush(get_db(), name, _project_lock) or {"stamp": None, "error": None}


@app.post("/api/live/{name}/kick", dependencies=[Depends(require_admin)])
def live_kick(name: str, body: LiveKick) -> dict[str, Any]:
    """🚪 Send one open page out of a flow for a while (owner only · live.kick): the owner's scripts that change a
    flow send out whoever has it open instead of waiting (owner 26 Nov 2026). No team route: members cannot."""
    from .live import kick
    return kick(name, body.cid, body.minutes)


@app.post("/api/team/live/{name}/sync")
def live_sync_member(name: str, body: TeamLiveSync, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .members import may
    return _live_sync(name, {"id": member["_id"], "name": member["name"], "side": "team", "edit": may(member.get("role"), "edit"), "boss": False}, body)


@app.get("/api/team/flows/{name}/edits")
def team_flow_edits(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """ประวัติการแก้ of a flow opened to the team (reading it; going back is the owner's)."""
    from .history import listing
    from .teamshare import check_open
    db = get_db()
    check_open(db, name)
    return listing(db, name, me=member["_id"])


# ---- 🧰 the AI tool (phase 7 item 189 · anvil/toolchange.py · members.py "the AI tool's key")
# Owner 21 Nov 2026: the team's Claude / Codex edit factories through a tool (MCP) instead of dragging the screen.
# The owner's routes and the team's call the same functions; the team's add the member and check_open.

def _tool_place(name: str) -> "Any":
    """The factory as toolchange.py needs it (None when it has no folder): no check of who may, see _tool_where."""
    from .agents import boxes_using
    from .teamshare import shared
    from .toolchange import Where
    folder = _project_folder(name)
    if folder is None:
        return None
    def boxes() -> tuple[dict[str, dict[str, list[str]]], list[str]]:
        unread: list[str] = []
        return boxes_using(FLOW_DIR, _project_files(), unread), unread
    return Where(get_db(), name, folder, _project_lock, boxes, _saved_flow, lambda: set(shared(get_db())))


def _tool_where(name: str) -> "Any":
    """A factory open to the team, on both sides: a change goes in through its live room, so every screen that has
    it open (the owner's too) sees it at once; the owner's screen of a flow not open to the team is not in a room
    and would save over it."""
    from .teamshare import check_open
    check_open(get_db(), name)
    where = _tool_place(name)
    if where is None:
        raise ProjectError(404, f"ไม่พบโฟลเดอร์ของโรงงาน {name}", "NOT_FOUND")
    return where


def _tool_who(member: dict[str, Any]) -> "Any":
    from .toolchange import Who
    return Who(member["_id"], f"{member['name']} · AI", "team")


def _owner_tool() -> "Any":
    from .toolchange import Who
    return Who("owner", "หัวหน้า · AI", "boss")


@app.post("/api/team/tool/ticket")
def team_tool_ticket(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """A one-time ticket for the member's AI tool (the zip of the team web carries it)."""
    from .members import new_tool_ticket
    return {"ticket": new_tool_ticket(get_db(), member)}


@app.post("/api/team/tool/join")
@open_route("the AI tool trades its one-time ticket for its key (members.join_tool checks the ticket)")
def team_tool_join(body: ToolJoin, x_anvil_tool: str | None = Header(default=None)) -> dict[str, Any]:
    from .members import join_tool
    from .toolchange import check_version, versions
    v = check_version(x_anvil_tool)
    return {**join_tool(get_db(), body.ticket), "versions": versions(v)}


@app.get("/api/team/tool/me")
def team_tool_me(tool: dict[str, Any] = Depends(require_tool), x_anvil_tool: str | None = Header(default=None)) -> dict[str, Any]:
    from .members import ROLES
    from .toolchange import versions
    return {"name": tool["name"], "member_id": tool["_id"], "role": tool.get("role"),
            "role_label": ROLES.get(tool.get("role") or "", ""), "versions": versions(x_anvil_tool or "")}


@app.post("/api/team/tool/key/drop")
def team_tool_key_drop(tool: dict[str, Any] = Depends(require_tool),
                       x_anvil_tool_key: str | None = Header(default=None)) -> dict[str, Any]:
    """The installer takes back the key it calls with, only that one (item 189 step 5): after a new key of the same
    machine worked, or on uninstall · the member's other machines keep theirs."""
    from .members import drop_tool_key
    return {"dropped": drop_tool_key(get_db(), x_anvil_tool_key or "")}


@app.post("/api/team/tool/ticket/drop")
def team_tool_ticket_drop(body: ToolTicketDrop, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    """The installer went on with this machine's key (the same member): the new kit's ticket is no use, so it is
    taken back, only that one and only the caller's own (Codex 22 Nov 2026: "ตั๋วใน ZIP ต้นฉบับยังแลกได้")."""
    from .members import drop_tool_ticket
    return {"dropped": drop_tool_ticket(get_db(), tool, body.ticket)}


@app.post("/api/team/tool/kit")
def team_tool_kit(body: ToolKit, member: dict[str, Any] = Depends(require_member)) -> Response:
    """"โหลดชุดเครื่องมือ AI" on the team web (item 189 step 5): one zip for Windows and Mac with a fresh one-time tool
    ticket of this member (toolkit.py) · a view-only member too (the tool reads, the Server refuses their changes) ·
    a guest link is refused (members.new_tool_ticket) · never kept by a browser or a proxy (no-store: it carries
    the ticket)."""
    from .discovery import DiscoveryError, check_url
    from .members import new_tool_ticket
    from .toolkit import KIT_NAME, check_files, make_kit
    try:
        server = check_url(body.server)
    except DiscoveryError as e:
        raise HTTPException(422, e.message)
    check_files()  # before a ticket: a zip that could not install would only use one up
    ticket = new_tool_ticket(get_db(), member)
    return Response(make_kit(server, server_id(), body.sheet, ticket, member["name"], member["_id"]), media_type="application/zip",
                    headers={"Content-Disposition": f"attachment; filename=\"{KIT_NAME}.zip\"", "Cache-Control": "no-store"})


@app.get("/api/team/tool/flows")
def team_tool_flows(tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    """The factories the owner opened to the team (the only ones the tool reaches)."""
    from .teamshare import shared
    return {"flows": shared(get_db())}


@app.get("/api/team/tool/flows/{name}/boxes/{box}")
def team_tool_box(name: str, box: str, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    from .toolchange import read_box
    return read_box(_tool_where(name), _tool_who(tool), box)


@app.post("/api/team/tool/flows/{name}/changes/try")
def team_tool_try(name: str, body: ToolChangesTry, tool: dict[str, Any] = Depends(require_tool_edit)) -> dict[str, Any]:
    from .toolchange import attempt
    return attempt(_tool_where(name), _tool_who(tool), body)


@app.post("/api/team/tool/flows/{name}/changes")
def team_tool_apply(name: str, body: ToolChanges, tool: dict[str, Any] = Depends(require_tool_edit)) -> dict[str, Any]:
    from .toolchange import apply
    return apply(_tool_where(name), _tool_who(tool), body)


@app.get("/api/team/tool/flows/{name}/boxes/{box}/files/{digest}")
def team_tool_box_file(name: str, box: str, digest: str, tool: dict[str, Any] = Depends(require_tool)):
    """A file the box runs now (pull_box, step 2ค): any other file of the store = 404."""
    from .toolchange import box_file
    return get_blob(box_file(_tool_where(name), box, digest))


@app.put("/api/team/tool/blobs/{digest}")
async def team_tool_blob_put(digest: str, request: Request, tool: dict[str, Any] = Depends(require_tool_edit)) -> dict[str, Any]:
    """A file push_box sends (step 2ค): stored as any upload (checked against its sha256, size limited), and noted as
    this member's for a day: only then may the member's change name it (toolchange._set_files)."""
    return await _tool_blob_put(digest, request, _tool_who(tool))


async def _tool_blob_put(digest: str, request: Request, who: Any) -> dict[str, Any]:
    from .toolchange import upload_allowed, uploaded
    await _off_loop(lambda: upload_allowed(get_db(), who))
    got = await _put_blob(digest, request, known_too=True)  # its bytes checked, even when stored already
    await _off_loop(lambda: uploaded(get_db(), who, digest))
    return got


@app.get("/api/team/tool/flows/{name}")
def team_tool_flow(name: str, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    from .toolchange import read_flow
    return read_flow(_tool_where(name), _tool_who(tool))


@app.get("/api/team/tool/flows/{name}/check")
def team_tool_check(name: str, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    from .toolchange import check_now
    return check_now(_tool_where(name))


@app.get("/api/team/tool/flows/{name}/history")
def team_tool_history(name: str, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    from .toolchange import edits_of
    return edits_of(_tool_where(name))


@app.get("/api/team/tool/flows/{name}/runs")
def team_tool_runs(name: str, limit: int = 20, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    from .toolchange import runs_of
    return runs_of(_tool_where(name), limit)


@app.get("/api/team/tool/runs/{run_id}")
def team_tool_run(run_id: str, box: str | None = None, tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    from .teamshare import open_run
    from .toolchange import read_run
    db = get_db()
    open_run(db, run_id)
    return read_run(db, run_id, box)


@app.get("/api/team/tool/runs/{run_id}/path")
def team_tool_path(run_id: str, query: Annotated[PiecePathQuery, Query()], tool: dict[str, Any] = Depends(require_tool)) -> dict[str, Any]:
    """🧭 ดูเส้นทาง for the team's AI tool (read_path, 0.4.1): as the team web shows it, factories opened to the team only."""
    from .teamshare import open_run, shared
    db = get_db()
    open_run(db, run_id)
    open_ = set(shared(db))
    return _piece_path(run_id, query, lambda flow: flow in open_)


@app.get("/api/tool/flows/{name}", dependencies=[Depends(require_admin)])
def owner_tool_flow(name: str) -> dict[str, Any]:
    from .toolchange import read_flow
    return read_flow(_tool_where(name), _owner_tool())


@app.get("/api/flows/{name}/check", dependencies=[Depends(require_admin)])
def owner_tool_check(name: str) -> dict[str, Any]:
    from .toolchange import check_now
    return check_now(_tool_where(name))


@app.get("/api/flows/{name}/history", dependencies=[Depends(require_admin)])
def owner_tool_history(name: str) -> dict[str, Any]:
    from .toolchange import edits_of
    return edits_of(_tool_where(name))


@app.get("/api/flows/{name}/runs", dependencies=[Depends(require_admin)])
def owner_tool_runs(name: str, limit: int = 20) -> dict[str, Any]:
    from .toolchange import runs_of
    return runs_of(_tool_where(name), limit)


@app.get("/api/tool/runs/{run_id}", dependencies=[Depends(require_admin)])
def owner_tool_run(run_id: str, box: str | None = None) -> dict[str, Any]:
    from .toolchange import read_run
    return read_run(get_db(), run_id, box)


@app.get("/api/flows/{name}/boxes/{box}", dependencies=[Depends(require_admin)])
def owner_tool_box(name: str, box: str) -> dict[str, Any]:
    from .toolchange import read_box
    return read_box(_tool_where(name), _owner_tool(), box)


@app.get("/api/flows/{name}/boxes/{box}/files/{digest}", dependencies=[Depends(require_admin)])
def owner_tool_box_file(name: str, box: str, digest: str):
    from .toolchange import box_file
    return get_blob(box_file(_tool_where(name), box, digest))


@app.put("/api/tool/blobs/{digest}", dependencies=[Depends(require_admin)])
async def owner_tool_blob_put(digest: str, request: Request) -> dict[str, Any]:
    return await _tool_blob_put(digest, request, _owner_tool())


@app.post("/api/flows/{name}/changes/try", dependencies=[Depends(require_admin)])
def owner_tool_try(name: str, body: ToolChangesTry) -> dict[str, Any]:
    from .toolchange import attempt
    return attempt(_tool_where(name), _owner_tool(), body)


@app.post("/api/flows/{name}/changes", dependencies=[Depends(require_admin)])
def owner_tool_apply(name: str, body: ToolChanges) -> dict[str, Any]:
    from .toolchange import apply
    return apply(_tool_where(name), _owner_tool(), body)


@app.get("/api/team/flows/{name}/inbox")
def team_flow_inbox(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """📥 how many pieces from other factories wait in each inbox of a flow open to the team (phase 7 item 112, the
    team's report 17 Nov 2026: "ป้าย 📥 N ชิ้นรออยู่ บนช่องรับไม่ขึ้นเลย"). Looking only: "ทำต่อของที่คาอยู่" takes them.
    With what this member imported (phase 7 item 137)."""
    from .factories import waiting
    from .teamshare import check_open
    check_open(get_db(), name)
    return {"waiting": waiting(get_db(), name, member["_id"])}


# 💾 the save slots from the team web (phase 7 item 109, owner 17 Nov 2026: "ฉันอยากให้ทีมใช้งานฟังค์ชั่นนี้ได้ด้วยนะ"):
# a member who may edit saves into a slot, goes back to any slot, and saves over or deletes only their own slots
@app.post("/api/team/flows/{name}/slots/{n}")
def team_slot_save(name: str, n: int, body: SlotSave, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _slot_save(name, n, body, member["name"], "team", member)


@app.delete("/api/team/flows/{name}/slots/{n}")
def team_slot_delete(name: str, n: int, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _slot_delete(name, n, member["name"], "team", member)


@app.post("/api/team/flows/{name}/edits/{point}/restore")
def team_flow_restore(name: str, point: str, body: EditRestore,
                      member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """ย้อนผังไปช่องบันทึก from the team web: only a 💾 slot's point (the other points stay the owner's)."""
    from .history import is_slot_point
    from .live import restore
    from .teamshare import check_open
    check_open(get_db(), name)
    folder = _slot_folder(name)
    if not is_slot_point(get_db(), name, point):
        raise HTTPException(403, "ทีมย้อนผังได้เฉพาะไปที่ช่องบันทึก 💾 · จุดอื่นในประวัติให้หัวหน้าย้อน")
    return restore(get_db(), name, folder, point, member["name"], _project_lock, dry=body.dry, side="team")


@app.get("/api/team/flows/{name}/blobs/{digest}")
def team_flow_blob(name: str, digest: str, member: dict[str, Any] = Depends(require_member)):
    """A file a flow opened to the team holds (someone just attached it while editing together)."""
    from .live import flow_of
    from .teamshare import check_open, executor_refs, flow_agents
    db = get_db()
    check_open(db, name)
    flow = flow_of(name)
    if not SHA_RE.match(digest):
        raise HTTPException(404, "ไม่พบไฟล์")
    refs: set[str] = set()
    if flow is not None:
        refs = {s for n in flow["nodes"] for s in executor_refs(n.get("executor"))}
        refs |= {s for a in flow_agents(db, name, flow) for s in executor_refs(a["def"])}
    from . import store
    f = store.for_flow(db, name, create=False)
    if digest not in refs and f is not None:
        # or a file an Agent of the factory's library holds, on a box or not (📚 phase 7 item 203: a member opens it
        # in the library's edit pane)
        refs = {s for a in f.agents.find({}, {"def": 1}) for s in executor_refs(a.get("def"))}
    if digest not in refs:
        # or a file a piece of this factory carries (the work sitting at its boxes, phase 7 10E), or one a station shows
        # on the way saved with a copy in its 🗄 Backup / 📥 กล่องเก็บของ, the station's run cleared away (item 255)
        from .lineage import saved_names
        from .teamshare import shared
        if f is None or not (f.packets.find_one({"items.sha256": digest}, {"_id": 1})
                             or saved_names(db, f, digest, lambda flow, open_=set(shared(db)): flow in open_)):
            raise HTTPException(404, "ไม่พบไฟล์")
    return get_blob(digest)


# ---------------------------------------------------------------- the team web, for approved members (phase 7)

def _team_flow_info(name: str) -> dict[str, Any] | None:
    from .projects import is_project, project_info, read_doc
    e = registry().get(name)
    if not e or not is_project(Path(e["path"])):
        return None
    try:
        doc = read_doc(Path(e["path"]))
    except ProjectError:
        return None
    return {"name": name, "boxes": _boxes(doc), "saved_at": project_info(doc).get("saved_at")}


@app.get("/api/team/flows")
def team_flows(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """The flows the owner opened to the team (only those; a closed one is not mentioned at all)."""
    from .teamshare import shared
    flows = [i for i in (_team_flow_info(n) for n in shared(get_db())) if i]
    flows.sort(key=lambda x: x.get("saved_at") or "", reverse=True)
    return {"flows": flows, "role": member.get("role"), "name": member["name"]}


@app.post("/api/team/flows")
def team_flow_create(body: TeamFlowCreate, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """+ โรงงานใหม่ from the team web (owner 10 Nov 2026: "ลูกทีมฉันไม่สามารถ new โรงงานใหม่ได้"): a member who may
    edit and run makes a factory in the owner's projects folder, empty or a copy of one opened to the team. It is
    opened to the team at once (or its maker could not see it). Renaming, deleting, closing it stay the owner's."""
    from .projects import now_iso
    from .teamshare import check_open, set_shared
    db = get_db()
    src = body.copy_from or ""
    if src:
        check_open(db, src)
    try:
        r = _create_project(body.name, registry().root(), src)
    except ProjectError as e:  # the owner's folders are not the member's business
        if e.code in ("NAME_TAKEN", "FOLDER_EXISTS"):
            raise ProjectError(409, f"มีโรงงานชื่อ {body.name} แล้ว · ตั้งชื่ออื่น", e.code) from None
        raise
    set_shared(db, r["name"], True)
    db[TEAM_MADE].update_one({"_id": r["name"]}, {"$set": {"member": member["_id"], "by": member["name"], "at": now_iso()}}, upsert=True)
    return {"name": r["name"], "by": member["name"]}


@app.post("/api/team/flows/{name}/rename")
def team_flow_rename(name: str, body: TeamFlowRename, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """✏️ from the team web (owner 16 Nov 2026: "อยากให้ทีมสามารถเปลี่ยนชื่อโรงงานได้"): a member who may edit and run
    renames a factory opened to the team. Its name only: the folder on the owner's machine keeps its name (it may
    be open there). Deleting stays the owner's."""
    from .teamshare import check_open
    check_open(get_db(), name)
    try:
        r = _rename_project(name, body.new_name, False, member["name"], "team")
    except ProjectError as e:  # the owner's folders are not the member's business
        if e.code in ("NAME_TAKEN", "FOLDER_EXISTS"):
            raise ProjectError(409, f"มีโรงงานชื่อ {body.new_name} แล้ว · ตั้งชื่ออื่น", e.code) from None
        raise
    return {"name": r["name"], "by": member["name"], "senders": r["senders"]}


@app.get("/api/team/ai-models")
def team_ai_models(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """The AI models Codex offers (as on the owner's machine), for the team web's model pick."""
    from .aimodels import codex_models
    return codex_models()


@app.get("/api/team/overview")
async def team_overview(member: dict[str, Any] = Depends(require_member)) -> Response:
    """The left tab's project list in the team web (phase 7 10F): only the flows opened to the team."""
    from .teamshare import shared
    return await polls.answer("team overview", lambda: _overview(set(shared(get_db()))))


@app.get("/api/team/flows/{name}")
def team_flow(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """One flow opened to the team, with its Agents and files: the team web makes a ".anvil" bundle of it."""
    return _team_package(name, None)


@app.post("/api/team/flows/{name}/open")
def team_flow_open(name: str, body: FlowOpenHave,
                   member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """The same, without what the browser already has (phase 7 item 87): body {"blobs": [...], "agents": {id: digest}}
    (teamshare.package)."""
    return _team_package(name, {"blobs": list(body.blobs), "agents": dict(body.agents)})


def _team_package(name: str, have: dict[str, Any] | None) -> dict[str, Any]:
    from .projects import project_info, read_doc, read_project
    from .teamshare import check_open, package
    db = get_db()
    check_open(db, name)
    folder = _project_folder(name)
    if folder is None:
        raise HTTPException(404, "ไม่พบผังนี้")
    from .live import flush as live_flush
    live_flush(db, name, _project_lock)  # being edited together: the latest
    with _project_lock:
        flow = read_project(db, folder)["flow"]
        saved_at = project_info(read_doc(folder)).get("saved_at")
    return package(db, name, flow, saved_at, have)


# ---- a member's run from the team web (phase 7 item 5): on their own machine only, with their Codex quota


def _blobs_missing(body: BlobsMissing) -> dict[str, Any]:
    from . import blobs
    shas = list(body.shas)
    have = blobs.have(get_db(), shas)  # marks the ones there as used: the sender names them next
    return {"missing": [s for s in dict.fromkeys(shas) if s not in have]}


@app.post("/api/team/blobs/missing")
def team_blobs_missing(body: BlobsMissing, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """Which of these files this machine does not have yet (the team web uploads only those)."""
    return _blobs_missing(body)


@app.post("/api/blobs/missing", dependencies=[Depends(worker_or_admin)])
def blobs_missing(body: BlobsMissing) -> dict[str, Any]:
    """The same for a worker (phase 7 item 150): a result or log the Server has already is not sent again."""
    return _blobs_missing(body)


@app.put("/api/team/blobs/{digest}")
async def team_blob_put(digest: str, request: Request, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """A file of the member's flow or run (checked against its sha256, size limited as any upload)."""
    return await put_blob(digest, request)


@app.post("/api/team/flows/{name}/publish")
def team_publish(name: str, body: TeamPublish, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """The flow as the member drew it in the team web, every box's Agent as the factory's library has it now (phase
    7 item 221: the same Agents as the owner's ▶) · stale = the boxes whose Agent the page sent was older, so it
    reads them again."""
    from .teamshare import member_flow, stale_boxes
    db = get_db()
    flow = member_flow(db, name, body.flow.doc())
    stale = stale_boxes(db, name, flow)
    return {**q.publish(db, name, flow), "stale": stale}


# ▶ from the team web: every job goes to the member's own machine (not the factory's inboxes, those are the
# owner's; not a choice of machines). The flow must be open to the team: _team_version checks it.
def _team_version(version_id: str) -> str:
    """The version, of a flow opened to the team (404 when there is no such version)."""
    from .teamshare import check_open
    try:
        v = q._version(get_db(), version_id)
    except q.QueueError:
        raise HTTPException(404, "ไม่พบผังเวอร์ชันนี้")
    check_open(get_db(), v["name"])
    return version_id


@app.post("/api/team/runs")
def team_start_run(body: TeamRunStart, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    vid = _team_version(body.version_id)
    return q.start_run(get_db(), vid, body.plain_inputs(), member=member, **body.run_kw())


@app.post("/api/team/runs/on")
def team_start_run_on(body: TeamRunOn, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    """🛡 ▶ รัน of a แอดมิน on the machines picked (owner 28 Nov 2026: "ฉันจะกดจาก laptop แล้วเลือกเครื่องให้ไปรันบน
    Server แทน laptop ฉัน"): a run like the owner's /api/runs with their name on it, the machines checked first."""
    from .members import check_machines
    vid = _team_version(body.version_id)
    workers, box_workers = body.machines()
    check_machines(get_db(), sorted(set(workers) | {w for ws in (box_workers or {}).values() for w in ws}))
    return q.start_run(get_db(), vid, body.plain_inputs(), workers=workers, box_workers=box_workers, admin=member,
                       **body.run_kw())


@app.post("/api/team/runs/box")
def team_run_box(body: RunBox, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .stock import run_box
    return run_box(get_db(), _team_version(body.version_id), body.box, member=member)


@app.post("/api/team/runs/release")
def team_run_release(body: TeamRunRelease, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .stock import release_store
    return release_store(get_db(), _team_version(body.version_id), body.gate, member=member,
                         ai=body.ai.model_dump() if body.ai else None)


@app.post("/api/team/runs/group")
def team_run_group(body: TeamRunGroup, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """Several factories: every one open to the team, all on the member's machine."""
    from .teamshare import check_open
    vid = _team_version(body.version_id)
    for n in body.factories:
        check_open(get_db(), n)
    return _start_group(vid, list(body.factories), body.opts(), member)


@app.post("/api/team/runs/group/on")
def team_run_group_on(body: TeamRunGroupOn, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    """🛡 Several factories, a แอดมิน's run on the machines picked (as /api/team/runs/on)."""
    from .members import check_machines
    from .teamshare import check_open
    vid = _team_version(body.version_id)
    for n in body.factories:
        check_open(get_db(), n)
    opts = body.opts()
    check_machines(get_db(), sorted(set(opts["workers"]) | {w for ws in (opts["box_workers"] or {}).values() for w in ws}))
    return _start_group(vid, list(body.factories), opts, None, admin=member)


@app.get("/api/team/workers")
def team_workers(member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    """🛡 The machines a แอดมิน may pick in the run window: the approved ones (as the machines tab lists them), the
    Server's own named, and which one is theirs."""
    return {"workers": [w for w in q.list_workers(get_db()) if w["approved"]],
            "server": _local_worker_state()["name"], "mine": member.get("worker_id")}


@app.get("/api/team/flows/{name}/notes")
def team_notes_list(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """The Notes of a flow opened to the team (phase 7 item 17): everyone sees the same."""
    from .notes import list_notes
    from .teamshare import check_open
    check_open(get_db(), name)
    return {"notes": list_notes(get_db(), name)}


@app.post("/api/team/flows/{name}/notes")
def team_notes_create(name: str, body: NoteCreate, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _note_create(name, body, member["name"])


@app.put("/api/team/flows/{name}/notes/{nid}")
def team_notes_save(name: str, nid: str, body: NoteSave, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _note_save(name, nid, body, member["name"])


@app.delete("/api/team/flows/{name}/notes/{nid}")
def team_notes_delete(name: str, nid: str, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .notes import remove
    from .teamshare import check_open
    check_open(get_db(), name)
    return _notes_call(lambda: remove(get_db(), name, nid))


@app.get("/api/team/flows/{name}/notes/{nid}/history")
def team_notes_history(name: str, nid: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .notes import history
    from .teamshare import check_open
    check_open(get_db(), name)
    return {"versions": history(get_db(), name, nid)}


@app.post("/api/team/flows/{name}/notes/{nid}/history/clear")
def team_notes_history_clear(name: str, nid: str, body: NoteHistClear,
                             member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _note_history_clear(name, nid, body)


@app.get("/api/team/flows/{name}/stock")
async def team_stock(name: str, member: dict[str, Any] = Depends(require_member)) -> Response:
    """Work sitting at each box of a flow opened to the team (phase 7 10E): everyone sees the same."""
    from .teamshare import check_open
    await _off_loop(lambda: check_open(get_db(), name))
    return await _stock_now(name)


@app.get("/api/team/flows/{name}/stock/{node}")
def team_stock_pieces(name: str, node: str, waiting: int = 0, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .stock import pieces, waiting as waiting_for
    from .teamshare import check_open
    check_open(get_db(), name)
    return waiting_for(get_db(), name, node) if waiting else pieces(get_db(), name, node)


# The owner's route and the team's route of one action share one function (_stock_*): the team route only adds
# who may call it and check_open. Bodies are models from anvil/bodies.py (phase 7 item 122): the example to copy.

@app.post("/api/team/flows/{name}/stock/order")
def team_stock_order(name: str, body: StockOrder, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"⏳ รอทำ" ↑↓ from the team web (phase 7 item 104): a member who may edit and run sets the order too."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_order(name, body)


@app.post("/api/team/flows/{name}/stock/delete")
def team_stock_delete(name: str, body: StockDelete, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """A member who may edit and run throws away pieces too (owner: the team deletes work that is not good
    enough and tries again)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_delete(name, body, _member_name(member))


@app.post("/api/team/flows/{name}/stock/to-store")
def team_stock_to_store(name: str, body: StockToStore, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"ดูด" / "ก๊อปปี้" into a 📥 กล่องเก็บของ (phase 7 item 53), from the team web: a member who may edit and run."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_to_store(name, body, _member_name(member))


@app.post("/api/team/flows/{name}/stock/backup")
def team_stock_backup(name: str, body: StockBackup, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"🗄 แบ็กอัป" into a 🗄 กล่อง Backup (phase 7 item 163), from the team web: a member who may edit and run."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_backup(name, body, _member_name(member))


@app.post("/api/team/flows/{name}/stock/restore")
def team_stock_restore(name: str, body: StockRestore, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"↩ คืนที่เดิม" from a 🗄 กล่อง Backup (phase 7 item 163), from the team web: a member who may edit and run."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_restore(name, body, _member_name(member))


@app.post("/api/team/flows/{name}/stock/redo")
def team_stock_redo(name: str, body: StockRedo, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"↻ ทำใหม่ที่ …" (phase 7 item 173), from the team web: a member who may edit and run."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_redo(name, body, _member_name(member))


@app.post("/api/team/flows/{name}/stock/log/clear")
def team_stock_log_clear(name: str, body: StockLogClear, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """🗑 ลบประวัติ of one box from the team web: a member who may edit and run (their name stays on the one line left)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_log_clear(name, body, _member_name(member))


def _stock_log_clear(name: str, body: StockLogClear, by: str) -> dict[str, Any]:
    from .stock import clear_log
    return clear_log(get_db(), name, body.node, by)


@app.get("/api/team/flows/{name}/claim-list/{gid}")
def team_claim_list(name: str, gid: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """📋 ดูรายชื่อ of a 🎫 จองคิว gate, from the team web: everyone who sees the factory sees the same."""
    from .stock import claim_list
    from .teamshare import check_open
    check_open(get_db(), name)
    return claim_list(get_db(), name, gid)


@app.post("/api/team/flows/{name}/claim-list/{gid}/clear")
def team_claim_list_clear(name: str, gid: str, body: StockListClear,
                          member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _claim_list_clear(name, gid, body, _member_name(member))


def _claim_list_clear(name: str, gid: str, body: StockListClear, by: str) -> dict[str, Any]:
    """🗑 ล้างรายชื่อ of a 🎫 จองคิว gate (the owner's and the team web's alike): {all: true} · the bucket stays."""
    from .stock import clear_claim_list
    return clear_claim_list(get_db(), name, gid, by)


def _stock_order(name: str, body: StockOrder) -> dict[str, Any]:
    from .stock import reorder
    return reorder(get_db(), name, list(body.ids))


# who pressed, for 🕘 of each box (phase 7 item 185): the owner, or the member by name
OWNER_NAME = "หัวหน้า"


def _member_name(member: dict[str, Any]) -> str:
    return str(member.get("name") or "สมาชิก")


def _stock_delete(name: str, body: StockDelete, by: str) -> dict[str, Any]:
    from .stock import delete
    return delete(get_db(), name, ids=list(body.ids) if body.ids else None, node=body.node, seen=body.seen, by=by)


def _version_of(name: str, vid: str) -> str:
    """A version of this factory (not another one's, which the same pieces' ids would not match)."""
    try:
        v = q._version(get_db(), vid)
    except q.QueueError:
        raise HTTPException(404, "ไม่พบผังเวอร์ชันนี้")
    if v["name"] != name:
        raise HTTPException(422, "ผังเวอร์ชันนี้เป็นของโรงงานอื่น")
    return vid


def _stock_to_store(name: str, body: StockToStore, by: str) -> dict[str, Any]:
    from .stock import to_store
    return to_store(get_db(), _version_of(name, body.version_id), body.node, body.store, body.chosen(), body.move, by=by)


def _stock_backup(name: str, body: StockBackup, by: str) -> dict[str, Any]:
    from .stock import backup
    return backup(get_db(), _version_of(name, body.version_id), body.node, body.backup, body.chosen(), by=by)


def _stock_restore(name: str, body: StockRestore, by: str) -> dict[str, Any]:
    from .stock import restore
    return restore(get_db(), _version_of(name, body.version_id), body.backup, body.chosen(), move=body.move, by=by)


def _stock_redo(name: str, body: StockRedo, by: str) -> dict[str, Any]:
    from .stock import redo
    return redo(get_db(), _version_of(name, body.version_id), body.store, body.chosen(), by=by, box=body.box, port=body.port)


@app.get("/api/team/factories")
def team_factories(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """The send gate's factory list in the team web: only the factories opened to the team (the names of the
    owner's other factories stay on the owner's machine)."""
    from .teamshare import shared
    open_ = set(shared(get_db()))
    out = factories_list()
    return {"factories": [f for f in out["factories"] if f["name"] in open_],
            "links": [x for x in out["links"] if x["from"] in open_ and x["to"] in open_]}


# "แบบการรัน" of a flow opened to the team: one list for everyone (the owner's and the team's), kept where the
# owner's are; members who may edit and run add and delete them
@app.get("/api/team/flows/{name}/run-presets")
def team_run_presets(name: str, member: dict[str, Any] = Depends(require_member)) -> list[dict[str, Any]]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return get_run_presets(name)


@app.post("/api/team/flows/{name}/run-presets")
def team_add_run_preset(name: str, body: RunPresetSave, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _run_preset_add(name, body)


@app.put("/api/team/flows/{name}/run-presets/{pid}")
def team_update_run_preset(name: str, pid: str, body: RunPresetSave, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _run_preset_update(name, pid, body)


@app.delete("/api/team/flows/{name}/run-presets/{pid}")
def team_delete_run_preset(name: str, pid: str, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return delete_run_preset(name, pid)


@app.get("/api/team/flows/{name}/routes")
def team_get_routes(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """〰 the pipes as last laid (phase 7 item 165): anyone the flow is open to draws them at once."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _routes_get(name)


@app.put("/api/team/flows/{name}/routes")
def team_save_routes(name: str, body: RoutesSave, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """Keeping them writes into the owner's folder: only a member who may edit."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _routes_put(name, body)


@app.get("/api/team/flows/{name}/stats")
async def team_flow_stats(name: str, member: dict[str, Any] = Depends(require_member)) -> Response:
    """"สะสมทุกรอบ" in the team web: every run of a flow opened to the team (everyone sees those runs)."""
    from .teamshare import check_open
    await _off_loop(lambda: check_open(get_db(), name))
    return await polls.answer(("stats", name), lambda: q.flow_stats(get_db(), name))


@app.get("/api/team/flows/{name}/stats/{box}")
def team_box_rounds(name: str, box: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return q.box_rounds(get_db(), name, box)


@app.post("/api/team/flows/{name}/stats/{box}/clear")
def team_box_clear(name: str, box: str, body: BoxStatsClear,
                   member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _box_clear(name, box, body)


@app.post("/api/team/flows/{name}/stats/{box}/restore")
def team_box_restore(name: str, box: str, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _box_restore(name, box)


@app.post("/api/team/flows/{name}/stats/{box}/purge")
def team_box_purge(name: str, box: str, body: BoxStatsPurge,
                   member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _box_purge(name, box, body)


@app.get("/api/team/runs/{run_id}")
async def team_run_status(run_id: str, member: dict[str, Any] = Depends(require_member)) -> Response:
    """A run of a flow opened to the team, as the run bar shows it; with the member's own machine, so the bar
    can say when it is off and the work is waiting for it."""
    from .teamshare import open_run
    db = get_db()
    await _off_loop(lambda: open_run(db, run_id))
    st, body = await _run_now(run_id)
    w = await _off_loop(lambda: db.workers.find_one({"_id": member.get("worker_id")}, {"name": 1, "last_seen": 1, "revoked": 1})) \
        if member.get("worker_id") else None
    own: dict[str, Any] = {}
    own["my_worker"] = ({"name": w["name"], "online": bool(w.get("last_seen") and (q.now() - w["last_seen"]).total_seconds() < 20)}
                       if w and not w.get("revoked") else None)
    own["mine"] = member["_id"] in (st.get("by", {}).get("member_id"), st.get("by_admin", {}).get("member_id"))
    return polls.reply(body[:-1] + b"," + polls.as_json(own)[1:])  # the shared answer, and what is this member's


@app.get("/api/team/runs/{run_id}/blobs/{digest}")
def team_run_blob(run_id: str, digest: str, member: dict[str, Any] = Depends(require_member)):
    """A file a run made (or a job's log), for a member looking at that run."""
    from .teamshare import open_run, run_has_blob
    db = get_db()
    open_run(db, run_id)
    if not SHA_RE.match(digest) or not run_has_blob(db, run_id, digest):
        raise HTTPException(404, "ไม่พบไฟล์")
    return get_blob(digest)


@app.get("/api/team/runs/{run_id}/boxes/{box}/jobs")
def team_run_box_jobs(run_id: str, box: str, query: Annotated[BoxJobsQuery, Query()],
                      member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """ตัวอ่านผลกล่อง for a member who may look at this run (a viewer too): what the run's logs and results already
    show them, job by job. Its files come through /api/team/runs/{run_id}/blobs/{digest} (run_has_blob)."""
    from .teamshare import open_run
    open_run(get_db(), run_id)
    return _box_jobs(run_id, box, query)


@app.get("/api/team/runs/{run_id}/path")
def team_piece_path(run_id: str, query: Annotated[PiecePathQuery, Query()],
                    member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """🧭 ดูเส้นทาง for a member who may look at this run: the walk goes on only into factories opened to the team
    (one that is not is said by name). Before /api/team/runs/{run_id}/{what}, which would take "path" as a what."""
    from .teamshare import open_run, shared
    db = get_db()
    open_run(db, run_id)
    open_ = set(shared(db))
    return _piece_path(run_id, query, lambda flow: flow in open_)


@app.get("/api/team/flows/{name}/path")
def team_stock_path(name: str, query: Annotated[StockPathQuery, Query()],
                    member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """🧭 ดูเส้นทาง of a row of the 📦 window of a factory opened to the team: the walk goes on only into factories
    opened to the team, as from a run (team_piece_path)."""
    from .teamshare import check_open, shared
    db = get_db()
    check_open(db, name)
    open_ = set(shared(db))
    return _stock_path(name, query, lambda flow: flow in open_)


@app.get("/api/team/flows/{name}/tree")
def team_family_tree(name: str, query: Annotated[StockPathQuery, Query()],
                     member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """🌳 Family tree (item 270) for a member, from a piece of a factory opened to the team: the family goes on only
    into factories opened to the team (one that is not is said by name)."""
    from .teamshare import check_open, shared
    db = get_db()
    check_open(db, name)
    open_ = set(shared(db))
    return _family_tree(name, query, lambda flow: flow in open_)


def _family_tree(name: str, query: StockPathQuery, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """The owner's and the team's 🌳 Family tree (lineage.family_tree, item 270, owner 5 Dec 2026: "เปลี่ยนชื่อเป็น
    family tree โดยตรงไปเลย สื่อสารง่ายกว่า"): from where the piece's family started, every piece made of it."""
    from .lineage import family_tree
    return family_tree(get_db(), name, query.piece, may_see)


def _stock_path(name: str, query: StockPathQuery, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """The owner's and the team's 🧭 ดูเส้นทาง from the 📦 window: any row, a 🗄 Backup's or a 📥 ช่องรับ's too
    (lineage.stock_path; owner 29 Nov 2026: "ควรดูได้หมดนะไม่ว่าจะกล่องไหน")."""
    from .lineage import stock_path
    return stock_path(get_db(), name, query.piece, may_see)


@app.get("/api/team/runs/{run_id}/{what}")
def team_run_detail(run_id: str, what: str, box: str | None = None, member: dict[str, Any] = Depends(require_member)) -> Any:
    from .teamshare import open_run
    db = get_db()
    open_run(db, run_id)
    if what == "results":
        return q.run_results(db, run_id, box=box)
    if what == "read-checks":
        return q.read_checks(db, run_id)
    if what == "logs":
        return q.job_logs(db, run_id)
    if what == "rolls":
        return q.run_rolls(db, run_id)
    if what == "where":
        from .stock import run_where
        return run_where(db, run_id)
    raise HTTPException(404, "ไม่รู้จักคำขอนี้")


# หยุด / รันต่อ / ยกเลิก in the team web: only the member's own run; the other runs of its group are the member's
# too (started with the same press of ▶)
@app.post("/api/team/runs/{run_id}/stop")
def team_run_stop(run_id: str, body: RunStop, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import own_run
    own_run(get_db(), run_id, member)
    return _stop_run(run_id, body)


@app.post("/api/team/runs/{run_id}/resume")
def team_run_resume(run_id: str, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import own_run
    db = get_db()
    own_run(db, run_id, member)
    return _with_group(run_id, lambda r: q.resume_run(db, r))


@app.post("/api/team/runs/{run_id}/cancel")
def team_run_cancel(run_id: str, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import own_run
    db = get_db()
    own_run(db, run_id, member)
    return _with_group(run_id, lambda r: q.cancel_run(db, r))


@app.post("/api/projects/migrate", dependencies=[Depends(require_admin)])
def projects_migrate() -> dict[str, Any]:
    """ย้ายผังเดิมเข้าโฟลเดอร์ทีเดียว: every old-style flow in data/flows becomes a folder in the projects place,
    with its panels, files and run settings. The old file moves to data/flows/ย้ายเข้าโฟลเดอร์แล้ว (not deleted)."""
    from .gates import schedule_info
    from .projects import add_preset, is_project, read_doc, write_project, write_schedule
    reg = registry()
    root = reg.root()
    moved, failed = [], []
    done_dir = FLOW_DIR / "ย้ายเข้าโฟลเดอร์แล้ว"
    for p in sorted(FLOW_DIR.glob("*.json")) if FLOW_DIR.exists() else []:
        name = p.stem
        if reg.get(name):
            continue
        try:
            from .agents import resolve
            # boxes take their Agent as the library has it now: changes made since the flow was last saved
            # (panel values are saved into the library as you turn them) go into the folder too
            flow = json.loads(p.read_text(encoding="utf-8"))
            lib = _library_of(name, create=False)
            flow = resolve(lib, flow) if lib is not None else flow
            folder, k = root / name, 2
            while folder.exists() and any(folder.iterdir()) and not (is_project(folder) and read_doc(folder).get("name") == name):
                folder, k = root / f"{name} ({k})", k + 1
            with _project_lock:
                r = write_project(get_db(), folder, {**flow, "name": name})
                for d in get_db().run_presets.find({"flow": name}).sort("created_at", 1):
                    add_preset(folder, d["name"], d["settings"], pid=d["_id"],
                               created_at=d["created_at"].isoformat() if isinstance(d.get("created_at"), datetime) else None)
                write_schedule(folder, bool(schedule_info(get_db(), name).get("active")))
                reg.put(name, folder, r["id"], root=root)
            done_dir.mkdir(parents=True, exist_ok=True)
            os.replace(p, done_dir / p.name)
            moved.append({"name": name, "path": str(folder)})
        except (ProjectError, OSError, ValueError) as e:
            failed.append({"name": name, "error": getattr(e, "message", None) or str(e)})
    return {"moved": moved, "failed": failed, "root": str(root)}


@app.get("/api/fs", dependencies=[Depends(require_admin)])
def fs_browse(request: Request, path: str | None = None) -> dict[str, Any]:
    """The folder browser of "เปิดโฟลเดอร์" / "เปลี่ยนที่": folders only, projects marked."""
    _local_only(request)
    from .projects import browse
    return browse(path)


# ---------------------------------------------------------------- 📚 the Agent library of each factory (phase 7 item 203)
# Owner 28 Nov 2026 ("ใช้แบบ Claude"): Top and Big open the same factory and see the same Agents, whichever machine
# they open it on; another factory has its own. The owner's route and the team's route of one action share one
# function (_agents_*), as the 📦 stock family: the team's only adds who may call it and check_open.

def _agents_call(fn, *args):
    from .agents import AgentError, AgentStale, OldNotKept
    try:
        return fn(*args)
    except OldNotKept as e:  # with its code: the screen keeps what was typed and sends it again (agents.OldNotKept)
        raise ProjectError(e.status, str(e), "OLD_NOT_KEPT") from None
    except AgentStale as e:  # with its code: the screen keeps what was typed, and shows the newer version (item 189 step 2ก)
        raise ProjectError(e.status, str(e), "AGENT_STALE") from None
    except AgentError as e:
        raise HTTPException(e.status, str(e))


def _library_of(name: Any, create: bool = True) -> "Any":
    """The database of this factory, where its Agent library is (None: no name, or no database yet and create=False)."""
    from . import store
    if not isinstance(name, str) or not name.strip():
        return None
    return store.for_flow(get_db(), name, create=create)


def _factory_lib(name: str, create: bool = True) -> "Any":
    """The library of a factory that is there (404 for a name that is no factory)."""
    if _project_folder(name) is None and not _path(name).exists():
        raise ProjectError(404, f"ไม่พบโรงงาน {name}", "MISSING")
    return _library_of(name, create)


def _held_now(name: str) -> dict[str, list[dict[str, str]]]:
    """The boxes of this factory holding each Agent now: as its room has them (open together), else as saved.
    Called holding agents.LOCK, so without taking the room's lock (live.boxes_now: the order is room.lock → LOCK)."""
    from .agents import AgentError, in_boxes
    from .live import boxes_now
    now = boxes_now(name)
    if now is not None:
        return now
    try:
        return in_boxes(_saved_flow(name))
    except (OSError, ValueError, ProjectError):  # a folder whose flow file is broken, [] or gone: nothing is deleted
        raise AgentError(503, f"ยังลบไม่ได้: อ่านผังของ {name} ไม่ได้ (ไฟล์กำลังถูกเขียน หรือเสีย) จึงยังไม่รู้ว่ากล่องไหนใช้ "
                              "Agent ไหน · รอสักครู่แล้วลองใหม่") from None


def _agents_list(name: str) -> dict[str, Any]:
    """Every Agent of the factory without its settings, and the boxes holding each (as the room or the saved flow
    has them). The settings of the ones a screen needs: .../agents/full (phase 7 item 178)."""
    from .agents import list_agents
    lib = _factory_lib(name, create=False)
    return {"factory": name, "agents": list_agents(lib) if lib is not None else [],
            "boxes": _agents_call(_held_now, name)}


def _agents_full(name: str, body: AgentFull) -> dict[str, Any]:
    from .agents import full_agents
    lib = _factory_lib(name, create=False)
    return full_agents(lib, list(body.ids)) if lib is not None else {"agents": [], "missing": list(body.ids)}


def _agents_create(name: str, body: AgentCreate) -> dict[str, Any]:
    from .agents import create
    return _agents_call(create, _factory_lib(name), body)


def _agents_update(name: str, aid: str, body: AgentUpdate) -> dict[str, Any]:
    from .agents import update
    return _agents_call(update, _factory_lib(name), aid, body)


def _agents_copy(name: str, aid: str) -> dict[str, Any]:
    from .agents import copy
    return _agents_call(copy, _factory_lib(name), aid)


def _agents_delete(name: str, body: AgentPick, by: str) -> dict[str, Any]:
    from .agents import delete
    return _agents_call(delete, _factory_lib(name), list(body.ids), lambda: _held_now(name), by)


def _agents_restore(name: str, body: AgentRestore) -> dict[str, Any]:
    from .agents import restore
    return _agents_call(restore, _factory_lib(name), body.undo)


def _agents_take(name: str, body: AgentTake) -> dict[str, Any]:
    from .agents import take
    src = _factory_lib(body.from_, create=False)
    if src is None:
        return {"made": [], "missing": list(body.ids)}
    return _agents_call(take, _factory_lib(name), src, list(body.ids))


def _agents_regroup(name: str, body: AgentRegroup) -> dict[str, Any]:
    from .agents import regroup
    return _agents_call(regroup, _factory_lib(name), list(body.ids), body.category)


def _agents_search(names: list[str], q: AgentSearch) -> dict[str, Any]:
    """The Agents of these factories (the ones the person may open), but the one on the screen."""
    from . import store
    from .agents import search
    libs = [f for n in sorted(set(names)) if n != q.skip and (f := store.for_flow(get_db(), n, create=False)) is not None]
    return search(libs, q.q)


def _owner_factories() -> list[str]:
    """Every factory of this machine (the owner may open them all)."""
    names = set(registry().load()["projects"])
    if FLOW_DIR.exists():
        names |= {p.stem for p in FLOW_DIR.glob("*.json")}
    return sorted(names)


@app.get("/api/flows/{name}/agents", dependencies=[Depends(require_admin)])
def agents_list(name: str) -> dict[str, Any]:
    return _agents_list(name)


@app.post("/api/flows/{name}/agents/full", dependencies=[Depends(require_admin)])
def agents_full(name: str, body: AgentFull) -> dict[str, Any]:
    """These Agents with all their settings (phase 7 item 178) · missing = ids the library does not have."""
    return _agents_full(name, body)


@app.post("/api/flows/{name}/agents", dependencies=[Depends(require_admin)])
def agents_create(name: str, body: AgentCreate) -> dict[str, Any]:
    return _agents_create(name, body)


@app.put("/api/flows/{name}/agents/{aid}", dependencies=[Depends(require_admin)])
def agents_update(name: str, aid: str, body: AgentUpdate) -> dict[str, Any]:
    return _agents_update(name, aid, body)


@app.post("/api/flows/{name}/agents/{aid}/copy", dependencies=[Depends(require_admin)])
def agents_copy(name: str, aid: str) -> dict[str, Any]:
    return _agents_copy(name, aid)


@app.post("/api/flows/{name}/agents/delete", dependencies=[Depends(require_admin)])
def agents_delete(name: str, body: AgentPick) -> dict[str, Any]:
    return _agents_delete(name, body, OWNER_NAME)


@app.post("/api/flows/{name}/agents/restore", dependencies=[Depends(require_admin)])
def agents_restore(name: str, body: AgentRestore) -> dict[str, Any]:
    return _agents_restore(name, body)


@app.post("/api/flows/{name}/agents/take", dependencies=[Depends(require_admin)])
def agents_take(name: str, body: AgentTake) -> dict[str, Any]:
    return _agents_take(name, body)


@app.post("/api/flows/{name}/agents/regroup", dependencies=[Depends(require_admin)])
def agents_regroup(name: str, body: AgentRegroup) -> dict[str, Any]:
    return _agents_regroup(name, body)


@app.get("/api/agents/search", dependencies=[Depends(require_admin)])
def agents_search(q: Annotated[AgentSearch, Query()]) -> dict[str, Any]:
    return _agents_search(_owner_factories(), q)


@app.get("/api/team/flows/{name}/agents")
def team_agents_list(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_list(name)


@app.post("/api/team/flows/{name}/agents/full")
def team_agents_full(name: str, body: AgentFull, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_full(name, body)


@app.post("/api/team/flows/{name}/agents")
def team_agents_create(name: str, body: AgentCreate, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_create(name, body)


@app.put("/api/team/flows/{name}/agents/{aid}")
def team_agents_update(name: str, aid: str, body: AgentUpdate, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_update(name, aid, body)


@app.post("/api/team/flows/{name}/agents/{aid}/copy")
def team_agents_copy(name: str, aid: str, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_copy(name, aid)


@app.post("/api/team/flows/{name}/agents/delete")
def team_agents_delete(name: str, body: AgentPick, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_delete(name, body, _member_name(member))


@app.post("/api/team/flows/{name}/agents/restore")
def team_agents_restore(name: str, body: AgentRestore, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_restore(name, body)


@app.post("/api/team/flows/{name}/agents/take")
def team_agents_take(name: str, body: AgentTake, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """From another factory open to the team only (a factory not open to the team does not exist for a member)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    check_open(get_db(), body.from_)
    return _agents_take(name, body)


@app.post("/api/team/flows/{name}/agents/regroup")
def team_agents_regroup(name: str, body: AgentRegroup, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _agents_regroup(name, body)


@app.get("/api/team/agents/search")
def team_agents_search(q: Annotated[AgentSearch, Query()], member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """Only the factories open to the team."""
    from .teamshare import shared
    return _agents_search(shared(get_db()), q)


# ---------------------------------------------------------------- control panels (phase 4)

@app.get("/api/ai-models", dependencies=[Depends(require_admin)])
def ai_models() -> dict[str, Any]:
    """The models (and thinking levels) the Codex of this PC offers, for "ให้ AI วิเคราะห์" to pick from."""
    from .aimodels import codex_models
    return codex_models()


@app.post("/api/panels/analyze", dependencies=[Depends(require_admin)])
def panel_analyze(body: PanelAnalyze) -> dict[str, Any]:
    """"ให้ AI วิเคราะห์": the AGENTS.md is cut into parts by heading and every part becomes its own job (spread over
    the machines like any job). Each job writes แผงควบคุม.json, which the worker checks; a bad one is done again."""
    return _panel_analyze(body, None)


@app.post("/api/team/panels/analyze")
def team_panel_analyze(body: PanelAnalyze, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"ให้ AI วิเคราะห์" from the team web (owner 10 Nov 2026: "เปิดให้ลูกทีมใช้ได้ด้วย แต่จะใช้โควต้า codex ในเครื่อง
    เขานะ"): every job, the review too, goes to the member's own machine only."""
    return _panel_analyze(body, member)


@app.get("/api/team/panels/analyze/{run_id}")
def team_panel_analyze_result(run_id: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """How a member's own analysis is going (only theirs)."""
    try:
        run = q.on_run(get_db(), run_id).runs.find_one({"_id": run_id}, {"member": 1})
    except q.QueueError:
        run = None
    if not run or run.get("member") != member["_id"]:
        raise HTTPException(404, "ไม่พบงานวิเคราะห์นี้")
    return panel_analyze_result(run_id)


def _panel_analyze(body: PanelAnalyze, member: dict[str, Any] | None) -> dict[str, Any]:
    from .panel import split_parts
    # the AI settings: the model and effort picked in the dialog, or the box's own (PanelAnalyze says which)
    executor = {**_ai_executor(body.box, body), "panel_analyze": {
        # the AI is shown the first 2000 controls the panel has (what fits its instructions), not a guess at the body
        "level": body.level, "existing": [c.model_dump() for c in body.existing[:2000]]}}
    parts = split_parts(executor["agents_md"])
    node = {"id": "วิเคราะห์", "kind": "box", "parent": None, "label": body.box.label or "วิเคราะห์แผง",
            "x": 0, "y": 0, "inputs": [{"id": "in", "name": "ส่วน"}], "outputs": [{"id": "out", "name": "แผง"}],
            "executor": executor, "requires": list(body.box.requires)}
    flow = {"schema": "anvil-flow/1", "name": "วิเคราะห์แผง", "nodes": [node], "edges": []}
    vid = q.publish(get_db(), "วิเคราะห์แผง", flow)["version_id"]
    inputs = [{"box": "วิเคราะห์", "port": "in", "data": {"part": i + 1, "of": len(parts), "from": a, "to": b}}
              for i, (a, b) in enumerate(parts)]
    run = q.start_run(get_db(), vid, inputs, max_attempts=3, member=member, ai=_ai_of(executor))
    # kept for the review step, which runs on the same AI and machines once every part is done
    q.on_run(get_db(), run["run_id"]).runs.update_one({"_id": run["run_id"]}, {"$set": {"panel_box": {
        "label": node["label"], "executor": {k: v for k, v in executor.items() if k != "panel_analyze"},
        "requires": node["requires"]}}})
    return {"run_id": run["run_id"], "parts": [{"part": i + 1, "from": a, "to": b} for i, (a, b) in enumerate(parts)]}


def _sink_json(db, run_id: str, name: str) -> Any:
    """The JSON file called name among a run's results (None when there is none)."""
    from . import blobs
    db = q.on_run(db, run_id)  # its factory's database (phase 7 10D)
    for p in db.packets.find({"run_id": run_id, "sink": True}):
        item = next((it for it in p.get("items") or [] if it.get("name") == name), None)
        if item:
            try:
                return json.loads(blobs.read(db, item["sha256"]).decode("utf-8"))
            except Exception:
                return None
    return None


def _panel_review(db, run_id: str, merged: dict[str, Any]) -> dict[str, Any]:
    """The review step (8 Nov 2026): once every part is analysed, one more job sees the whole panel and keeps or
    removes each control with the owner's rules, like the hand review of the news factory's panel. Started once
    (the first poll that finds the parts done wins); its result is applied to the merged panel."""
    from . import blobs
    from .panel import REVIEW_FILE, REVIEW_INPUT, apply_review
    db = q.on_run(db, run_id)
    run = db.runs.find_one({"_id": run_id}) or {}
    box = run.get("panel_box")
    if not box or not merged["controls"]:
        return {"state": "skipped"}
    rid = run.get("panel_review")
    if not rid:
        if not db.runs.find_one_and_update({"_id": run_id, "panel_review": {"$exists": False}},
                                           {"$set": {"panel_review": "starting"}}):
            return {"state": "running"}
        blob = blobs.put(db, json.dumps(merged, ensure_ascii=False).encode("utf-8"))
        node = {"id": "ตรวจทาน", "kind": "box", "parent": None, "label": f"{box['label']} (ตรวจทาน)", "x": 0, "y": 0,
                "inputs": [{"id": "in", "name": "รายการ"}], "outputs": [{"id": "out", "name": "ผล"}],
                "executor": {**box["executor"], "panel_review": True}, "requires": box.get("requires") or []}
        vid = q.publish(db, "ตรวจทานแผง", {"schema": "anvil-flow/1", "name": "ตรวจทานแผง", "nodes": [node], "edges": []})["version_id"]
        # a member's analysis: its review is theirs too (their machine, their Codex quota)
        who = {"_id": run["member"], "name": run.get("by") or ""} if run.get("member") else None
        rid = q.start_run(db, vid, [{"box": "ตรวจทาน", "port": "in", "items": [{"name": REVIEW_INPUT, **blob}], "data": None}],
                          max_attempts=3, member=who, ai=_ai_of(box["executor"]))["run_id"]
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
    from . import blobs
    from .panel import ANALYSIS_FILE, merge_parts
    st = q.run_status(get_db(), run_id)
    db = q.on_run(get_db(), run_id)
    jobs = list(db.jobs.find({"run_id": run_id}, {"inputs": 1, "status": 1, "error": 1, "attempt": 1, "panel_fails": 1}))
    pkt_part = {p["_id"]: (p.get("data") or {}).get("part")
                for p in db.packets.find({"run_id": run_id, "data.part": {"$exists": True}}, {"data": 1})}
    found: dict[int, dict[str, Any]] = {}
    for p in db.packets.find({"run_id": run_id, "sink": True}):
        job = db.jobs.find_one({"_id": (p.get("origin") or {}).get("job")}, {"inputs": 1})
        part = next((pkt_part.get(i) for ids in (job or {}).get("inputs", {}).values() for i in ids), None)
        item = next((it for it in p.get("items") or [] if it.get("name") == ANALYSIS_FILE), None)
        if part and item:
            try:
                found[part] = json.loads(blobs.read(db, item["sha256"]).decode("utf-8"))
            except Exception:
                pass
    parts = []
    for j in jobs:
        part = next((pkt_part.get(i) for ids in j.get("inputs", {}).values() for i in ids), None)
        parts.append({"part": part, "status": j["status"], "tries": j.get("attempt", 0), "wrong": j.get("panel_fails", 0),
                      "error": (j.get("error") or "")[:500] if j["status"] in ("FAILED", "DEAD") else None,
                      "controls": len((found.get(part) or {}).get("controls") or [])})
    parts.sort(key=lambda x: x["part"] or 0)
    # cancelled after every part was done (9 Nov 2026: box 2's window was closed as the review began): the AI
    # work is paid for, so the result still counts
    complete = bool(jobs) and all(j["status"] == "DONE" for j in jobs) and len(found) == len(jobs)
    if st["state"] == "cancelled" and not complete:
        return {"state": "cancelled", "parts": parts, "panel": merge_parts([found[k] for k in sorted(found)])}
    if st["state"] not in ("finished", "cancelled"):
        return {"state": st["state"], "parts": parts, "panel": None}
    merged = merge_parts([found[k] for k in sorted(found)])
    review = _panel_review(db, run_id, merged)
    if review["state"] == "running":  # the parts are done, the whole-panel review is not yet
        return {"state": "reviewing", "parts": parts, "panel": None, "review": review}
    if review["state"] == "done":
        return {"state": "finished", "parts": parts, "panel": review.pop("panel"), "review": review}
    return {"state": "finished", "parts": parts, "panel": merged, "review": review}  # skipped / failed: unreviewed


@app.post("/api/panels/health", dependencies=[Depends(require_admin)])
def panel_health_check(body: PanelHealth) -> dict[str, Any]:
    """"ปรับปรุงแผง", before any AI: how readable the panel is (free)."""
    from .panel import PanelError, panel_health
    try:
        return panel_health(body.controls)
    except PanelError as e:
        raise HTTPException(422, str(e)) from None


def _ai_executor(box: PanelBox, pick: PanelAnalyze | PanelImprove) -> dict[str, Any]:
    """The AI settings a panel job runs with: the box's AGENTS.md and AI tool, the model / effort picked in the
    dialog ("" = Luna high, phase 7 item 182; not sent = the box's own)."""
    from .ai_rules import bad_choice
    ex = box.executor
    if ex.get("type") not in ("agent", "agent-python") or not isinstance(ex.get("agents_md"), str) or not ex["agents_md"].strip():
        raise HTTPException(422, "ใช้ได้เฉพาะ Agent ที่มี AGENTS.md")
    model, effort = pick.ai(ex)
    if why := bad_choice(model, effort):
        raise HTTPException(422, why)
    return {"type": "agent", "agents_md": ex["agents_md"], "provider": ex.get("provider") or "codex",
            **({"model": model} if model else {}), **({"effort": effort} if effort else {}),
            "timeout": ex.get("timeout") or 1800}


def _ai_of(executor: dict[str, Any]) -> dict[str, Any]:
    """The AI a panel job's executor was given (_ai_executor), as its run's pick. The worker gets the model and effort
    of the run (queue.picked), not the box's: before phase 7 item 182 these runs named none, so the model picked in
    the window was dropped and the job ran on the machine's own default (gpt-6.2-astra on the owner's PC)."""
    return {"provider": executor.get("provider") or "codex", **{k: executor[k] for k in ("model", "effort") if executor.get(k)}}


def _one_box_flow(db, name: str, box_id: str, label: str, executor: dict[str, Any], requires: list[str]) -> str:
    node = {"id": box_id, "kind": "box", "parent": None, "label": label, "x": 0, "y": 0,
            "inputs": [{"id": "in", "name": "รายการ"}], "outputs": [{"id": "out", "name": "ผล"}],
            "executor": executor, "requires": requires}
    return q.publish(db, name, {"schema": "anvil-flow/1", "name": name, "nodes": [node], "edges": []})["version_id"]


@app.post("/api/panels/improve", dependencies=[Depends(require_admin)])
def panel_improve(body: PanelImprove) -> dict[str, Any]:
    """"ปรับปรุงแผง" (owner's request 8 Nov 2026): the panel there is now, made to read better, the way the news
    factory's box 1 panel was fixed by hand. Step 1 (this run): the whole-panel review keeps / removes each
    control and gives it a readable name, group and help. Step 2 (started by the first poll after it): help and
    examples for what still lacks them, cut at groups. The result is offered only when it is better (why_not_better)."""
    from . import blobs
    from .panel import REVIEW_INPUT, PanelError, panel_health, without_examples
    db = get_db()
    executor = _ai_executor(body.box, body)
    doc = body.controls
    try:
        health = panel_health(doc)
    except PanelError as e:
        raise HTTPException(422, str(e)) from None
    if not health["count"]:
        raise HTTPException(422, "แผงนี้ยังไม่มีปุ่ม ใช้ \"ให้ AI วิเคราะห์\" สร้างปุ่มก่อน")
    if health["score"] >= 100 and not body.force:
        return {"state": "fine", "health": health}
    label = body.box.label or "แผง"
    requires = list(body.box.requires)
    before = blobs.put(db, json.dumps(doc, ensure_ascii=False).encode("utf-8"))
    review_in = blobs.put(db, json.dumps(without_examples(doc), ensure_ascii=False).encode("utf-8"))
    vid = _one_box_flow(db, "ปรับปรุงแผง", "ตรวจทาน", f"{label} (ปรับปรุงแผง: ตรวจทาน)",
                        {**executor, "panel_review": "improve"}, requires)
    rid = q.start_run(db, vid, [{"box": "ตรวจทาน", "port": "in", "items": [{"name": REVIEW_INPUT, **review_in}], "data": None}],
                      max_attempts=3, ai=_ai_of(executor))["run_id"]
    q.on_run(db, rid).runs.update_one({"_id": rid}, {"$set": {"improve": {
        "label": label, "executor": executor, "requires": requires, "before": before, "health_before": health}}})
    return {"state": "started", "run_id": rid, "health": health}


def _job_list(db, run_id: str, key: str) -> list[dict[str, Any]]:
    """The jobs of a panel run, each with the number its input carried in data[key] (part / chunk)."""
    db = q.on_run(db, run_id)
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
    db = q.on_run(db, run_id)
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
    from . import blobs
    from .panelstore import load_json
    try:
        db = q.on_run(get_db(), run_id)
    except q.QueueError:
        raise HTTPException(404, "ไม่พบงานปรับปรุงแผงนี้") from None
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
                       "items": [{"name": POLISH_INPUT, **blobs.put(db, json.dumps(ch, ensure_ascii=False).encode("utf-8"))}]}
                      for i, ch in enumerate(chunks)]
            pid = q.start_run(db, vid, inputs, max_attempts=3, ai=_ai_of(imp["executor"]))["run_id"]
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
def panel_fake(body: PanelFake) -> dict[str, Any]:
    """A fake panel of n controls (every type, every place) and the AGENTS.md it fits, stored as blobs:
    for measuring how fast the panel screen is (phase 4 section 7)."""
    from . import blobs
    from .fakepanel import generate
    n = body.count
    md, controls, values = generate(n)
    db = get_db()
    return {"agents_md": md, "count": n,
            "controls": blobs.put(db, json.dumps(controls, ensure_ascii=False).encode("utf-8")),
            "values": blobs.put(db, json.dumps(values, ensure_ascii=False).encode("utf-8"))}


@app.get("/api/panel-main", dependencies=[Depends(require_admin)])
def get_panel_main() -> dict[str, Any]:
    """The Main group (phase 7 10B): one controls file every Agent's panel shows first."""
    from .panelstore import MAIN_SETTING
    doc = get_db()["settings"].find_one({"_id": MAIN_SETTING}) or {}
    return {"controls": doc.get("controls"), "count": int(doc.get("count") or 0), "updated_at": doc.get("updated_at"),
            "updated_by": doc.get("updated_by")}


@app.put("/api/panel-main", dependencies=[Depends(require_admin)])
def put_panel_main(body: PanelMainSet) -> dict[str, Any]:
    """{controls: {sha256, size}}: a stored anvil-panel/1 file. Every Agent changes with it."""
    return _set_panel_main(body, None)


def _set_panel_main(body: PanelMainSet, by: str | None) -> dict[str, Any]:
    """by: the member who changed it from the team web (None = the owner)."""
    from .panel import PanelError, check_panel
    from .panelstore import MAIN_SETTING, load_json
    ref = {"sha256": body.controls.sha256, "size": body.controls.size}
    db = get_db()
    try:
        doc = load_json(db, ref)
        checked = check_panel(doc)
    except PanelError as e:
        raise HTTPException(422, str(e))
    now = datetime.now(timezone.utc)
    db["settings"].update_one({"_id": MAIN_SETTING}, {"$set": {
        "controls": ref, "count": checked["count"], "updated_at": now, "updated_by": by}}, upsert=True)
    return {"controls": ref, "count": checked["count"], "updated_at": now, "updated_by": by}


# one Main group for the whole team (owner 11 Nov 2026: "ใช้ของหัวหน้า น้องแก้ได้ด้วย"): the team web shows
# the owner's, members with "แก้และรันได้" change it, and their runs use it like the owner's
@app.get("/api/team/panel-main")
def team_panel_main(member=Depends(require_member)) -> dict[str, Any]:
    return get_panel_main()


@app.get("/api/team/panel-main/file")
def team_panel_main_file(member=Depends(require_member)) -> Response:
    """The Main group's controls file, so the team web can show and check it."""
    from .panelstore import main_ref, read_blob
    from .panel import PanelError
    ref = main_ref(get_db())
    if not ref:
        raise HTTPException(404, "หมวด Main ยังไม่มีปุ่ม")
    try:
        return Response(read_blob(get_db(), ref["sha256"]), media_type="application/octet-stream")
    except PanelError as e:
        raise HTTPException(404, str(e))


@app.put("/api/team/panel-main")
def team_put_panel_main(body: PanelMainSet, member=Depends(require_member_edit)) -> dict[str, Any]:
    return _set_panel_main(body, str(member.get("name") or "") or None)


@app.post("/api/panels/build", dependencies=[Depends(require_admin)])
def panel_build(body: PanelBuild) -> Response:
    """Preview "AGENTS.md ที่ใช้จริง": {agents_md, controls: {sha256}, values: {sha256} or values_doc (not saved)}.
    The same builder publishing uses."""
    from .panel import PanelError
    from .panelstore import build_box, preview
    ref = lambda f: {"sha256": f.sha256, "size": f.size}  # noqa: E731
    try:
        b = build_box(get_db(), body.agents_md, {"controls": ref(body.controls),
                                                 "values": ref(body.values) if body.values else {"sha256": ""}},
                      values_doc=body.values_doc, summary=not body.with_text)
    except PanelError as e:
        raise HTTPException(422, str(e))
    out = preview(b, body.with_text)
    # sent as it is: FastAPI's own encoder walks every value in Python, slow for 1 MB of text + 20,000 rows
    return Response(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), media_type="application/json")


# ---------------------------------------------------------------- publish / runs

@app.post("/api/flows/{name}/publish", dependencies=[Depends(require_admin)])
def publish_flow(name: str, flow: FlowDoc | None = Body(default=None)) -> dict[str, Any]:
    """A version to run: of the flow sent (as drawn), or with no body of the flow as saved (`anvil publish`)."""
    return q.publish(get_db(), name, flow.doc() if flow is not None else get_flow(name))


# ▶ (the owner): a plain run, "▶" on a box, "ปล่อยออก" on a store, several factories · a route each (phase 7 item 126)
@app.post("/api/runs", dependencies=[Depends(require_admin)])
def start_run(body: RunStart) -> dict[str, Any]:
    """A run of the version (or of a saved flow by name, published first) with the pieces put in."""
    vid = body.version_id or q.publish(get_db(), body.flow, get_flow(body.flow))["version_id"]
    return q.start_run(get_db(), vid, body.plain_inputs(), lease_seconds=body.lease_seconds, inbox=body.inbox,
                       workers=list(body.workers) if body.workers else None,
                       box_workers={k: list(v) for k, v in body.box_workers.items()} if body.box_workers else None,
                       **body.run_kw())


@app.post("/api/runs/box", dependencies=[Depends(require_admin)])
def run_box_route(body: RunBox) -> dict[str, Any]:
    """"▶" on a box: what waits for it (phase 7 10E)."""
    from .stock import run_box
    return run_box(get_db(), body.version_id, body.box)


@app.post("/api/runs/release", dependencies=[Depends(require_admin)])
def run_release(body: RunRelease) -> dict[str, Any]:
    """"ปล่อยออก" on a 📥 กล่องเก็บของ (phase 7 item 49)."""
    from .stock import release_store
    return release_store(get_db(), body.version_id, body.gate, workers=list(body.workers) if body.workers else None,
                         ai=body.ai.model_dump() if body.ai else None)


@app.post("/api/runs/group", dependencies=[Depends(require_admin)])
def run_group(body: RunGroup) -> dict[str, Any]:
    """"หลายโรงงาน / ทุกโรงงาน" (phase 7 10F)."""
    return _start_group(body.version_id, list(body.factories), body.opts(), None)


def _start_group(vid: str, names: list[str], opts: dict[str, Any], member: dict[str, Any] | None,
                 admin: dict[str, Any] | None = None) -> dict[str, Any]:
    from .factories import start_group
    db = get_db()
    return start_group(db, vid, names, opts, member, load=_saved_flow_or_fail,
                       publish=lambda n, f: q.publish(db, n, f)["version_id"], admin=admin)


def _with_group(run_id: str, act: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    """Stop / go on / cancel a run of a group (phase 7 10F): the others of the group too."""
    from .factories import group_of
    r = act(run_id)
    for x in group_of(get_db(), run_id):
        try:
            act(x["run_id"])
        except q.QueueError:
            pass
    return r


# ---------------------------------------------------------------- 🛢 ถังจำ, the memory gate's buckets (phase 7 item 43)

def _memory_call(fn):
    try:
        return fn()
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


@app.get("/api/memory", dependencies=[Depends(require_admin)])
def memory_buckets() -> dict[str, Any]:
    from .memory import buckets
    return {"buckets": buckets(get_db())}


@app.post("/api/memory", dependencies=[Depends(require_admin)])
def memory_create(body: MemoryCreate) -> dict[str, Any]:
    from .memory import create
    return _memory_call(lambda: create(get_db(), body.name, "หัวหน้า"))


@app.get("/api/memory/{bucket}/entries", dependencies=[Depends(require_admin)])
def memory_entries(bucket: str, q: str = "", skip: int = 0, limit: int = 100) -> dict[str, Any]:
    from .memory import entries
    return entries(get_db(), bucket, q, skip, limit)


@app.post("/api/memory/{bucket}/delete", dependencies=[Depends(require_admin)])
def memory_delete(bucket: str, body: MemoryDelete) -> dict[str, Any]:
    """ids = take those out · all: true = empty the bucket (the bucket itself stays)."""
    from .memory import remove
    return remove(get_db(), bucket, body.chosen())


@app.get("/api/team/memory")
def team_memory_buckets(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """the names of the buckets, for a member setting up a memory gate (looking into them is the owner's)"""
    from .memory import buckets
    return {"buckets": buckets(get_db())}


# ---------------------------------------------------------------- pipes to other factories (phase 7 10C)

@app.get("/api/factories", dependencies=[Depends(require_admin)])
def factories_list() -> dict[str, Any]:
    """Every factory with its inboxes (for a send gate to choose from) and which factory sends to which."""
    from .factories import inboxes_of, links
    flows: dict[str, dict[str, Any]] = {}
    for f in list_flows():
        try:
            doc = _saved_flow(f["name"])
        except Exception:  # noqa: BLE001 - a folder that cannot be read is left out
            doc = None
        if doc:
            flows[f["name"]] = doc
    return {"factories": [{"name": n, "inboxes": inboxes_of(d)} for n, d in flows.items()], "links": links(flows)}


@app.get("/api/flows/{name}/inbox", dependencies=[Depends(require_admin)])
def flow_inbox(name: str) -> dict[str, Any]:
    """Pieces from other factories waiting in this factory's inboxes: {waiting: {gate id: n}}."""
    from .factories import waiting
    return {"waiting": waiting(get_db(), name)}


@app.get("/api/flows/{name}/server-run", dependencies=[Depends(require_admin)])
def flow_server_run(name: str) -> dict[str, Any]:
    """A run the Server started by itself for this factory that is still going: {run: {run_id, created_at, why} | None}."""
    return {"run": q.server_started_run(get_db(), name)}


@app.get("/api/flows/{name}/going", dependencies=[Depends(require_admin)])
def flow_going(name: str) -> dict[str, Any]:
    """Every run of this factory that goes now, whoever started it, so every open page draws it (phase 8 item 275)."""
    return {"runs": q.going_runs(get_db(), name)}


@app.get("/api/team/flows/{name}/going")
def team_flow_going(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """The same for the team web, a viewer too: each run is then asked about as before (team_run_status)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return {"runs": q.going_runs(get_db(), name, member["_id"])}


@app.post("/api/flows/{name}/inbox/clear", dependencies=[Depends(require_admin)])
def flow_inbox_clear(name: str, body: InboxClear) -> dict[str, Any]:
    """"ทิ้งของที่รออยู่" of one inbox: kept in the database, marked thrown away."""
    from .factories import clear_waiting
    return {"thrown": clear_waiting(get_db(), name, body.inbox)}


@app.post("/api/flows/{name}/inbox/import", dependencies=[Depends(require_admin)])
def flow_inbox_import(name: str, body: InboxImport) -> dict[str, Any]:
    """"นำเข้าไฟล์ / โฟลเดอร์" on a receive gate: {inbox, pieces: [{items, data}], label?} (the files already
    uploaded as blobs). A going run takes them at once ({taken}), else they wait ({waiting})."""
    return _inbox_import(name, body, None)


@app.post("/api/team/flows/{name}/inbox/import")
def team_flow_inbox_import(name: str, body: InboxImport, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"นำเข้าไฟล์ / โฟลเดอร์" from the team web (phase 7 item 137, owner 18 Nov 2026: "เครื่องนี้ มันมี ให้เลือกไฟล์
    แต่เครื่องน้องๆ แม้จะรีเฟรสแล้ว ก็ไม่มีให้เลือกไฟล์"): a member who may edit and run, a flow open to the team.
    The pieces are the member's: their run takes them, their machine works on them."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _inbox_import(name, body, member)


def _inbox_import(name: str, body: InboxImport, member: dict[str, Any] | None) -> dict[str, Any]:
    from . import blobs
    from .factories import import_pieces
    db = get_db()
    pieces = [p.model_dump() for p in body.pieces]
    refs = [it for p in pieces for it in p["items"]]
    have = blobs.have(db, [it["sha256"] for it in refs])
    lost = [it for it in refs if it["sha256"] not in have]
    if lost:
        raise HTTPException(422, f"ไม่พบไฟล์ {lost[0]['name']} บน Server (อัปโหลดไม่ครบ)")
    return import_pieces(db, name, body.inbox, pieces, body.label or "", member)


@app.post("/api/runs/{run_id}/stop", dependencies=[Depends(require_admin)])
def stop_run(run_id: str, body: RunStop) -> dict[str, Any]:
    return _stop_run(run_id, body)


def _stop_run(run_id: str, body: RunStop) -> dict[str, Any]:
    """"หยุดรับงานใหม่" (how=finish) or "หยุดทันที" (how=now), the run and the rest of its group (the owner and
    the team web): nothing is lost, "รันต่อ" carries on."""
    return _with_group(run_id, lambda r: q.stop_run(get_db(), r, body.how))


@app.post("/api/runs/{run_id}/resume", dependencies=[Depends(require_admin)])
def resume_run(run_id: str) -> dict[str, Any]:
    return _with_group(run_id, lambda r: q.resume_run(get_db(), r))


# saved run settings ("แบบการรัน") per flow, phase 5 E
@app.get("/api/flows/{name}/run-presets", dependencies=[Depends(require_admin)])
def get_run_presets(name: str) -> list[dict[str, Any]]:
    _path(name)
    folder = _project_folder(name)
    if folder is not None:  # a project keeps them in its folder (ชุดค่ารัน/)
        from .projects import list_presets
        return [{"id": x["id"], "name": x["name"], "settings": x["settings"]} for x in list_presets(folder)]
    return [{"id": d["_id"], "name": d["name"], "settings": d["settings"]}
            for d in get_db().run_presets.find({"flow": name}).sort("created_at", 1)]


@app.post("/api/flows/{name}/run-presets", dependencies=[Depends(require_admin)])
def add_run_preset(name: str, body: RunPresetSave) -> dict[str, Any]:
    return _run_preset_add(name, body)


def _run_preset(body: RunPresetSave) -> tuple[str, dict[str, Any]]:
    """The name (cut to 80 letters) and the settings of a แบบการรัน, the settings not too big."""
    settings = dict(body.settings)
    if len(json.dumps(settings)) > 20000:
        raise HTTPException(422, "ค่าตั้งของแบบการรันใหญ่เกินไป")
    return body.name[:80], settings


def _run_preset_add(name: str, body: RunPresetSave) -> dict[str, Any]:
    """A new แบบการรัน (the owner's and the team web's alike)."""
    _path(name)
    title, settings = _run_preset(body)
    folder = _project_folder(name)
    if folder is not None:
        from .projects import add_preset
        return add_preset(folder, title, settings)
    db = get_db()
    if db.run_presets.count_documents({"flow": name}) >= 50:
        raise HTTPException(422, "บันทึกแบบการรันได้ไม่เกิน 50 แบบต่อผัง")
    pid = q.new_id("rp")
    db.run_presets.insert_one({"_id": pid, "flow": name, "name": title, "settings": settings, "created_at": q.now()})
    return {"id": pid, "name": title, "settings": settings}


@app.put("/api/flows/{name}/run-presets/{pid}", dependencies=[Depends(require_admin)])
def update_run_preset(name: str, pid: str, body: RunPresetSave) -> dict[str, Any]:
    """⚙ ปรับแต่ง a saved run setting: save over it (its name and settings), it keeps its id."""
    return _run_preset_update(name, pid, body)


def _run_preset_update(name: str, pid: str, body: RunPresetSave) -> dict[str, Any]:
    _path(name)
    title, settings = _run_preset(body)
    folder = _project_folder(name)
    if folder is not None:
        from .projects import update_preset
        r = update_preset(folder, pid, title, settings)
    else:
        n = get_db().run_presets.update_one({"_id": pid, "flow": name}, {"$set": {"name": title, "settings": settings}}).matched_count
        r = {"id": pid, "name": title, "settings": settings} if n else None
    if r is None:
        raise HTTPException(404, "ไม่พบแบบการรันนี้ (อาจถูกลบไปแล้ว)")
    return r


@app.delete("/api/flows/{name}/run-presets/{pid}", dependencies=[Depends(require_admin)])
def delete_run_preset(name: str, pid: str) -> dict[str, Any]:
    folder = _project_folder(name)
    if folder is not None:
        from .projects import delete_preset
        delete_preset(folder, pid)
        return {"deleted": pid}
    get_db().run_presets.delete_one({"_id": pid, "flow": name})
    return {"deleted": pid}


# 〰 the pipes as the screen last laid them (phase 7 item 165, owner 19 Nov 2026: "เวลาโหลดผังขึ้นมา ... เส้นโยงท่อ
# จะยังไม่ถูกจัด มันจะโยงแบบโค้งๆ มั่วซั่วไปหมด"): kept in the project folder (เส้นท่อ.json) so a flow opened again, in
# any browser or on the team web, draws its pipes at once. Only for drawing: never part of the flow or a run.
@app.get("/api/flows/{name}/routes", dependencies=[Depends(require_admin)])
def get_routes(name: str) -> dict[str, Any]:
    return _routes_get(name)


@app.put("/api/flows/{name}/routes", dependencies=[Depends(require_admin)])
def save_routes(name: str, body: RoutesSave) -> dict[str, Any]:
    return _routes_put(name, body)


def _routes_get(name: str) -> dict[str, Any]:
    """{laid: เส้นท่อ.json | null}: null = none kept (an old-style flow keeps none): the screen lays them."""
    _path(name)
    folder = _project_folder(name)
    if folder is None:
        return {"laid": None}
    from .projects import read_routes
    return {"laid": read_routes(folder)}


def _routes_put(name: str, body: RoutesSave) -> dict[str, Any]:
    _path(name)
    with _project_lock:
        folder = _project_folder(name)
        if folder is None:
            raise ProjectError(409, "ผังนี้ยังไม่อยู่ในโฟลเดอร์โปรเจกต์ จึงเก็บเส้นท่อไว้ไม่ได้", "NOT_PROJECT")
        from .projects import write_routes
        return {"saved": write_routes(folder, body.model_dump())}


@app.get("/api/runs", dependencies=[Depends(require_admin)])
def list_runs(limit: int = 20) -> list[dict[str, Any]]:
    return q.list_runs(get_db(), min(max(limit, 1), 200))


@app.get("/api/runs/{run_id}", dependencies=[Depends(require_admin)])
async def run_status(run_id: str) -> Response:
    return polls.reply((await _run_now(run_id))[1])


async def _run_now(run_id: str) -> tuple[dict[str, Any], bytes]:
    """A run's status and the same as JSON: one answer for the owner's and the team's pages that ask at the same
    time (polls.py). Both are read only."""
    def work() -> tuple[dict[str, Any], bytes]:
        st = q.run_status(get_db(), run_id)
        return st, polls.as_json(st)
    return await polls.ask(("run", run_id), work)


@app.post("/api/runs/{run_id}/cancel", dependencies=[Depends(require_admin)])
def cancel_run(run_id: str) -> dict[str, Any]:
    run = q.on_run(get_db(), run_id).runs.find_one({"_id": run_id}, {"panel_review": 1, "improve.polish": 1}) or {}
    # an analysis being cancelled takes its review step along; an improvement its polish step
    for rid in (run.get("panel_review"), (run.get("improve") or {}).get("polish")):
        if rid and rid not in ("starting", "none"):
            try:
                q.cancel_run(get_db(), rid)
            except q.QueueError:
                pass
    return _with_group(run_id, lambda r: q.cancel_run(get_db(), r))


def _valve_set(flow: str, gate: str, open_: bool) -> dict[str, Any]:
    """The switch a run obeys (gate_controls), from the owner or the team web (owner 30 Nov 2026 "แก้เลย": the team
    web's valve button changed only how the valve is drawn, so its screen said open while the Server, holding a
    switch shut on 26 Nov, kept the news from 1.5 ยิงขึ้นเว็บ)."""
    from .gates import set_valve as sv
    return sv(get_db(), flow, gate, open_)


def _valves(flow: str) -> dict[str, bool]:
    return {d["_id"].split(":", 1)[1]: bool(d["open"])
            for d in get_db().gate_controls.find({"_id": {"$regex": "^" + re.escape(flow) + ":"}})}


@app.post("/api/valves", dependencies=[Depends(require_admin)])
def set_valve(body: ValveSet) -> dict[str, Any]:
    return _valve_set(body.flow, body.gate, body.open)


@app.get("/api/valves", dependencies=[Depends(require_admin)])
def get_valves(flow: str) -> dict[str, bool]:
    return _valves(flow)


@app.post("/api/team/flows/{name}/valves")
def team_set_valve(name: str, body: TeamValveSet, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """A member who may edit and run turns a valve (or a 📥 กล่องเก็บของ's way out) for real, as the owner does."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _valve_set(name, body.gate, body.open)


@app.get("/api/team/flows/{name}/valves")
def team_get_valves(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, bool]:
    """The switches of a flow open to the team: the team web shows what a run obeys, not only how it is drawn."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _valves(name)


# ---------------------------------------------------------------- 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237)
# The owner's screen, and 🛡 แอดมิน on the team web (the twins below). One route each, readlink.py.

@app.get("/api/flows/{name}/read-links", dependencies=[Depends(require_admin)])
def read_links(name: str) -> dict[str, Any]:
    from .readlink import listing
    return listing(get_db(), name)


@app.post("/api/flows/{name}/read-link/make", dependencies=[Depends(require_admin)])
def read_link_make(name: str, body: ReadLinkGate) -> dict[str, Any]:
    from .readlink import make
    return make(get_db(), name, body.gate)


@app.post("/api/flows/{name}/read-link/renew", dependencies=[Depends(require_admin)])
def read_link_renew(name: str, body: ReadLinkGate) -> dict[str, Any]:
    from .readlink import renew
    return renew(get_db(), name, body.gate)


@app.post("/api/flows/{name}/read-link/page", dependencies=[Depends(require_admin)])
def read_link_page(name: str, body: ReadLinkPage) -> dict[str, Any]:
    from .readlink import set_page
    return set_page(get_db(), name, body.gate, body.sha256, body.name)


@app.post("/api/flows/{name}/read-link/plain-page", dependencies=[Depends(require_admin)])
def read_link_plain_page(name: str, body: ReadLinkGate) -> dict[str, Any]:
    from .readlink import plain_page
    return plain_page(get_db(), name, body.gate)


@app.post("/api/flows/{name}/read-link/close", dependencies=[Depends(require_admin)])
def read_link_close(name: str, body: ReadLinkGate) -> dict[str, Any]:
    from .readlink import close
    return close(get_db(), name, body.gate)


# the team web: 🛡 แอดมิน only (owner 30 Nov 2026: "admin ก็ควรเห็นสิ"), of a factory opened to the team; the same
# functions as the owner's routes above

@app.get("/api/team/flows/{name}/read-links")
def team_read_links(name: str, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    from .readlink import listing
    from .teamshare import check_open
    check_open(get_db(), name)
    return listing(get_db(), name)


@app.post("/api/team/flows/{name}/read-link/make")
def team_read_link_make(name: str, body: ReadLinkGate, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    from .readlink import make
    from .teamshare import check_open
    check_open(get_db(), name)
    return make(get_db(), name, body.gate)


@app.post("/api/team/flows/{name}/read-link/renew")
def team_read_link_renew(name: str, body: ReadLinkGate, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    from .readlink import renew
    from .teamshare import check_open
    check_open(get_db(), name)
    return renew(get_db(), name, body.gate)


@app.post("/api/team/flows/{name}/read-link/page")
def team_read_link_page(name: str, body: ReadLinkPage, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    from .readlink import set_page
    from .teamshare import check_open
    check_open(get_db(), name)
    return set_page(get_db(), name, body.gate, body.sha256, body.name)


@app.post("/api/team/flows/{name}/read-link/plain-page")
def team_read_link_plain_page(name: str, body: ReadLinkGate, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    from .readlink import plain_page
    from .teamshare import check_open
    check_open(get_db(), name)
    return plain_page(get_db(), name, body.gate)


@app.post("/api/team/flows/{name}/read-link/close")
def team_read_link_close(name: str, body: ReadLinkGate, member: dict[str, Any] = Depends(require_member_admin)) -> dict[str, Any]:
    from .readlink import close
    from .teamshare import check_open
    check_open(get_db(), name)
    return close(get_db(), name, body.gate)


@app.get("/read/{secret}")
@open_route("🔗 ลิงก์อ่าน: ใครมีลิงก์ก็เปิดได้ (เจ้าของ 30 พ.ย. 2569) · รหัสลับในลิงก์คือกุญแจ · อ่านอย่างเดียว")
def read_link_open(secret: str) -> Response:
    from .readlink import PAGE_CSP, page
    return Response(page(get_db(), secret), media_type="text/html; charset=utf-8",
                    headers={"Content-Security-Policy": PAGE_CSP, "X-Content-Type-Options": "nosniff",
                             "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})


@app.get("/read/{secret}/pieces")
@open_route("🔗 ลิงก์อ่าน: รายการชิ้นในกล่องเก็บของของลิงก์นี้เท่านั้น")
def read_link_pieces(secret: str) -> JSONResponse:
    from .readlink import pieces
    return JSONResponse(pieces(get_db(), secret), headers={"Cache-Control": "no-store"})


@app.get("/read/{secret}/files/{sha}")
@open_route("🔗 ลิงก์อ่าน: ไฟล์ของชิ้นที่อยู่ในกล่องของลิงก์นี้ตอนนี้เท่านั้น")
def read_link_file(secret: str, sha: str) -> Response:
    from .readlink import file
    if not SHA_RE.match(sha):
        raise HTTPException(422, "รหัสไฟล์ต้องเป็น sha256 ตัวเล็ก 64 ตัว")
    # raw bytes, never opened as a page of this Server (the link's page reads them with fetch)
    return Response(file(get_db(), secret, sha), media_type="application/octet-stream",
                    headers={"X-Content-Type-Options": "nosniff", "Content-Disposition": "attachment",
                             "Cache-Control": "private, max-age=3600"})


# ---------------------------------------------------------------- 🏭 the 3D industrial estate (phase 8 item 273)
# Reading only. The owner's and the team's pair share scene.py; the team's first checks the factory is open to it.

def _scene_plan(name: str) -> dict[str, Any]:
    from .scene import plan
    return plan(name, _saved_flow_or_fail(name))


@app.get("/api/flows/{name}/scene", dependencies=[Depends(require_admin)])
def get_scene(name: str) -> dict[str, Any]:
    """The factory's boxes, gates, groups and pipes as drawn, without their work."""
    return _scene_plan(name)


@app.get("/api/flows/{name}/scene/live", dependencies=[Depends(require_admin)])
def get_scene_live(name: str) -> dict[str, Any]:
    """Which boxes have work in hand now, over every run of the factory that goes."""
    from .scene import live
    return live(get_db(), name)


@app.get("/api/team/flows/{name}/scene")
def team_scene(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _scene_plan(name)


@app.get("/api/team/flows/{name}/scene/live")
def team_scene_live(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .scene import live
    from .teamshare import check_open
    check_open(get_db(), name)
    return live(get_db(), name)


@app.get("/api/flows/{name}/stock", dependencies=[Depends(require_admin)])
async def get_stock(name: str) -> Response:
    """Work sitting at each box over every run (phase 7 10E): {boxes: {id: {here, held, ready}}}."""
    return await _stock_now(name)


async def _stock_now(name: str) -> Response:
    """get_stock and team_stock: one answer for every page that asks at the same time (polls.py)."""
    from .stock import summary
    return await polls.answer(("stock", name), lambda: summary(get_db(), name, lambda: _saved_flow(name)))


def _stock_as_drawn(name: str, body: FlowDoc) -> dict[str, Any]:
    """What waits at each box counted with the pipes of the flow as drawn now (the run dialog, before the run
    publishes it); a flow that does not compile is counted as last published (a body that is no flow is refused)."""
    from .compile import compile_flow
    from .stock import summary
    try:
        drawn = compile_flow(body.doc())
    except Exception:  # noqa: BLE001 - not runnable as drawn: the run will say why
        drawn = None
    return summary(get_db(), name, lambda: _saved_flow(name), drawn=drawn)


@app.post("/api/flows/{name}/stock/as-drawn", dependencies=[Depends(require_admin)])
def get_stock_as_drawn(name: str, body: FlowDoc) -> dict[str, Any]:
    return _stock_as_drawn(name, body)


@app.post("/api/team/flows/{name}/stock/as-drawn")
def team_stock_as_drawn(name: str, body: FlowDoc, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _stock_as_drawn(name, body)


@app.get("/api/flows/{name}/stock/{node}", dependencies=[Depends(require_admin)])
def get_stock_pieces(name: str, node: str, waiting: int = 0) -> dict[str, Any]:
    """The pieces sitting at a box, or (waiting=1) the pieces waiting for it ("▶ ทำต่อ"), to look at before running."""
    from .stock import pieces, waiting as waiting_for
    return waiting_for(get_db(), name, node) if waiting else pieces(get_db(), name, node)


@app.post("/api/flows/{name}/stock/order", dependencies=[Depends(require_admin)])
def order_stock(name: str, body: StockOrder) -> dict[str, Any]:
    """"⏳ รอทำ" ↑↓ (phase 7 item 104): {ids: [...]} top first = the order these waiting pieces are worked on."""
    return _stock_order(name, body)


@app.post("/api/flows/{name}/stock/delete", dependencies=[Depends(require_admin)])
def delete_stock(name: str, body: StockDelete) -> dict[str, Any]:
    """Throw away pieces sitting at a box: {ids: [...]} or {node: box id} for all of that box."""
    return _stock_delete(name, body, OWNER_NAME)


@app.post("/api/flows/{name}/stock/to-store", dependencies=[Depends(require_admin)])
def stock_to_store(name: str, body: StockToStore) -> dict[str, Any]:
    """"ดูด" (move: true) / "ก๊อปปี้" (move: false) finished pieces at a node into a 📥 กล่องเก็บของ its pipe leads to,
    without a run: {version_id, node, store, move, ids: [...] or all: true}."""
    return _stock_to_store(name, body, OWNER_NAME)


@app.post("/api/flows/{name}/stock/backup", dependencies=[Depends(require_admin)])
def stock_backup(name: str, body: StockBackup) -> dict[str, Any]:
    """"🗄 แบ็กอัป" (phase 7 item 163): a copy of pieces sitting at a node into a 🗄 กล่อง Backup of the flow, no pipe,
    no run: {version_id, node, backup, ids: [...] or all: true}. The pieces stay where they are."""
    return _stock_backup(name, body, OWNER_NAME)


@app.post("/api/flows/{name}/stock/restore", dependencies=[Depends(require_admin)])
def stock_restore(name: str, body: StockRestore) -> dict[str, Any]:
    """"↩ คืนที่เดิม" (phase 7 item 163): copies in a 🗄 กล่อง Backup go back to the place each was copied from,
    waiting for the boxes it waited for then: {version_id, backup, ids: [...] or all: true}. The copies stay."""
    return _stock_restore(name, body, OWNER_NAME)


@app.post("/api/flows/{name}/stock/redo", dependencies=[Depends(require_admin)])
def stock_redo(name: str, body: StockRedo) -> dict[str, Any]:
    """"↻ ทำใหม่ที่ …" (phase 7 item 173): failed pieces kept in a 📥 กล่องเก็บของ go back to the way in of the box
    that failed, as the job got them, no pipe, no run: {version_id, store, ids: [...] or all: true}."""
    return _stock_redo(name, body, OWNER_NAME)


@app.post("/api/flows/{name}/stock/log/clear", dependencies=[Depends(require_admin)])
def stock_log_clear(name: str, body: StockLogClear) -> dict[str, Any]:
    """🗑 ลบประวัติ (🕘) of one box for good: {node, all: true} · one line stays: who cleared how many."""
    return _stock_log_clear(name, body, OWNER_NAME)


@app.get("/api/flows/{name}/claim-list/{gid}", dependencies=[Depends(require_admin)])
def claim_list_show(name: str, gid: str) -> dict[str, Any]:
    """📋 ดูรายชื่อ of a 🎫 จองคิว gate that keeps its list: each item, handed out already or still free."""
    from .stock import claim_list as view
    return view(get_db(), name, gid)


@app.post("/api/flows/{name}/claim-list/{gid}/clear", dependencies=[Depends(require_admin)])
def claim_list_clear(name: str, gid: str, body: StockListClear) -> dict[str, Any]:
    return _claim_list_clear(name, gid, body, OWNER_NAME)


# ---------------------------------------------------------------- 📝 Note (phase 7 item 17)

def _notes_call(fn):
    from .notes import NoteError
    try:
        return fn()
    except NoteError as e:
        raise HTTPException(e.status, e.message) from None


@app.get("/api/flows/{name}/notes", dependencies=[Depends(require_admin)])
def notes_list(name: str) -> dict[str, Any]:
    """The Notes of a factory: free text the Agents of the boxes they are stuck on read before every job."""
    from .notes import list_notes
    return {"notes": list_notes(get_db(), name)}


@app.post("/api/flows/{name}/notes", dependencies=[Depends(require_admin)])
def notes_create(name: str, body: NoteCreate) -> dict[str, Any]:
    return _note_create(name, body, "หัวหน้า")


def _note_create(name: str, body: NoteCreate, by: str) -> dict[str, Any]:
    """+ Note (the owner's and the team web's alike)."""
    from .notes import create
    return _notes_call(lambda: create(get_db(), name, body.name, body.text, by))


@app.put("/api/flows/{name}/notes/{nid}", dependencies=[Depends(require_admin)])
def notes_save(name: str, nid: str, body: NoteSave) -> dict[str, Any]:
    """Save (or bring back an old version: text = that version's text). The text before is kept."""
    return _note_save(name, nid, body, "หัวหน้า")


def _note_save(name: str, nid: str, body: NoteSave, by: str) -> dict[str, Any]:
    from .notes import save
    return _notes_call(lambda: save(get_db(), name, nid, by, body.name, body.text))


@app.delete("/api/flows/{name}/notes/{nid}", dependencies=[Depends(require_admin)])
def notes_delete(name: str, nid: str) -> dict[str, Any]:
    from .notes import remove
    return _notes_call(lambda: remove(get_db(), name, nid))


@app.get("/api/flows/{name}/notes/{nid}/history", dependencies=[Depends(require_admin)])
def notes_history(name: str, nid: str) -> dict[str, Any]:
    from .notes import history
    return {"versions": history(get_db(), name, nid)}


@app.post("/api/flows/{name}/notes/{nid}/history/clear", dependencies=[Depends(require_admin)])
def notes_history_clear(name: str, nid: str, body: NoteHistClear) -> dict[str, Any]:
    return _note_history_clear(name, nid, body)


def _note_history_clear(name: str, nid: str, body: NoteHistClear) -> dict[str, Any]:
    """🗑 ลบประวัติ of one Note (the owner's and the team web's alike): {all: true} · the Note itself stays."""
    from .notes import clear_history
    return _notes_call(lambda: clear_history(get_db(), name, nid))


@app.get("/api/flows/{name}/stats", dependencies=[Depends(require_admin)])
async def get_flow_stats(name: str) -> Response:
    """Time · tokens · score per box over every run of this flow (the "สะสมทุกรอบ" view)."""
    return await polls.answer(("stats", name), lambda: q.flow_stats(get_db(), name))


@app.get("/api/flows/{name}/stats/{box}", dependencies=[Depends(require_admin)])
def get_box_rounds(name: str, box: str) -> dict[str, Any]:
    """One box's time · tokens · score run by run, with its jobs (phase 7 item 77)."""
    return q.box_rounds(get_db(), name, box)


@app.post("/api/flows/{name}/stats/{box}/clear", dependencies=[Depends(require_admin)])
def post_box_clear(name: str, box: str, body: BoxStatsClear) -> dict[str, Any]:
    return _box_clear(name, box, body)


@app.post("/api/flows/{name}/stats/{box}/restore", dependencies=[Depends(require_admin)])
def post_box_restore(name: str, box: str) -> dict[str, Any]:
    return _box_restore(name, box)


@app.post("/api/flows/{name}/stats/{box}/purge", dependencies=[Depends(require_admin)])
def post_box_purge(name: str, box: str, body: BoxStatsPurge) -> dict[str, Any]:
    return _box_purge(name, box, body)


def _box_clear(name: str, box: str, body: BoxStatsClear) -> dict[str, Any]:
    """Clear a box's numbers: {run_id} = one run, {all: true} = every run (the owner and the team web)."""
    return q.clear_box_stats(get_db(), name, box, body.chosen())


def _box_restore(name: str, box: str) -> dict[str, Any]:
    """Bring back what was cleared from a box (every run)."""
    return q.unclear_box_stats(get_db(), name, box)


def _box_purge(name: str, box: str, body: BoxStatsPurge) -> dict[str, Any]:
    """🗑 Delete for good what was cleared from a box (the owner and the team web); it cannot be brought back."""
    return q.purge_box_stats(get_db(), name, box)


@app.get("/api/flows/{name}/schedule", dependencies=[Depends(require_admin)])
def get_schedule(name: str) -> dict[str, Any]:
    from .gates import schedule_info
    return schedule_info(get_db(), name)


@app.post("/api/flows/{name}/schedule", dependencies=[Depends(require_admin)])
def set_schedule(name: str, body: ScheduleSet) -> dict[str, Any]:
    """Turn clock gates on (publishes the flow as drawn, else as saved, first) or off."""
    from .gates import set_schedule as ss
    active = body.active
    vid = None
    if active:
        vid = q.publish(get_db(), name, body.flow.doc() if body.flow is not None else get_flow(name))["version_id"]
    out = ss(get_db(), name, vid, active)
    folder = _project_folder(name)
    if folder is not None:  # ตารางเวลา.json says it was on (it starts off on another machine)
        from .projects import write_schedule
        write_schedule(folder, active)
    return out


@app.post("/api/clocks/fire", dependencies=[Depends(require_admin)])
def fire_clock_now(body: ClockFire) -> dict[str, Any]:
    """Fire one clock gate right now (the "ทดสอบนาฬิกา" button). Publishes the given/saved flow first."""
    from .gates import fire_clock
    vid = body.version_id
    if vid is None:
        vid = q.publish(get_db(), body.flow, body.flow_doc.doc() if body.flow_doc is not None else get_flow(body.flow))["version_id"]
    v = q._version(get_db(), vid)
    gid = body.gate
    if v["compiled"].get("gates", {}).get(gid, {}).get("type") != "clock":
        raise HTTPException(422, "ไม่พบเกตนาฬิกานี้ในผัง")
    return {"run_id": fire_clock(get_db(), vid, gid), "version_id": vid}


@app.get("/api/workers", dependencies=[Depends(require_admin)])
async def list_workers() -> Response:
    return await polls.answer("workers", _workers_now)


def _workers_now() -> dict[str, Any]:
    return {"workers": q.list_workers(get_db()), "local": _local_worker_state()}


# Machines tab (phase 5 C4): approve / reject a waiting machine, pause / unpause, revoke · a route each
@app.post("/api/workers/{wid}/approve", dependencies=[Depends(require_admin)])
def worker_approve(wid: str) -> dict[str, Any]:
    return q.approve_worker(get_db(), wid)


@app.post("/api/workers/{wid}/reject", dependencies=[Depends(require_admin)])
def worker_reject(wid: str) -> dict[str, Any]:
    return q.reject_worker(get_db(), wid)


@app.post("/api/workers/{wid}/pause", dependencies=[Depends(require_admin)])
def worker_pause(wid: str, body: WorkerPause) -> dict[str, Any]:
    return q.pause_worker(get_db(), wid, body.paused)


@app.post("/api/workers/{wid}/revoke", dependencies=[Depends(require_admin)])
def worker_revoke(wid: str) -> dict[str, Any]:
    return q.revoke_worker(get_db(), wid)


# ⟳ อัพเดท a member's machine (phase 7 item 130): the owner for any member's machine, the member for their own
def _ask_update(wid: str) -> dict[str, Any]:
    from .installer import check_kit, kit_version
    check_kit()  # files that could not make a kit: the machine would stop taking jobs only to fail the update
    return q.ask_update(get_db(), wid, kit_version())


@app.post("/api/workers/{wid}/update", dependencies=[Depends(require_admin)])
def worker_update(wid: str) -> dict[str, Any]:
    return _ask_update(wid)


@app.post("/api/team/worker/update")
def team_worker_update(member: dict = Depends(require_member_edit)) -> dict[str, Any]:
    if not member.get("worker_id"):
        raise HTTPException(404, "ยังไม่ได้ติดตั้งเครื่องรับงาน")
    return _ask_update(member["worker_id"])


@app.post("/api/members/request")
@open_route("anyone with the address may ask to join; only the owner lets them in")
def member_request(body: MemberRequest) -> dict[str, Any]:
    """"ขอสิทธิ์รัน" from the team web (anyone with the address may ask; only the owner lets them in)."""
    from .members import request
    return request(get_db(), body.name)


@app.get("/api/members/me")
@open_route("checks the X-Member-Key itself (members.me): a request still waiting has no approved key yet")
def member_me(x_member_key: str | None = Header(default=None)) -> dict[str, Any]:
    """The member's own state, asked by their web page every few seconds (also counts as online)."""
    from .members import me
    return me(get_db(), x_member_key)


@app.post("/api/members/installer")
@open_route("checks the X-Member-Key itself (members.new_ticket)")
def member_installer(body: MemberInstaller, x_member_key: str | None = Header(default=None)) -> dict[str, Any]:
    """"⬇ โหลดตัวติดตั้ง" on the team web (phase 7 item 4): a .cmd for the member's machine with a fresh one-time
    ticket (the one before stops working). server = the address the web reached this Server at; the installer
    checks it is this Server (server_id) before it sends the ticket anywhere."""
    from .discovery import DiscoveryError, check_url
    from .installer import MAC_FILENAME, check_kit, make, make_mac
    from .members import new_ticket
    try:
        server = check_url(body.server)
    except DiscoveryError as e:
        raise HTTPException(422, e.message)
    check_kit()  # before a new ticket: an installer whose files cannot be fetched would only use up the old one
    m, ticket = new_ticket(get_db(), x_member_key)
    if body.os == "mac":  # a member on a Mac: a bash script they run in Terminal
        text = make_mac(server, server_id(), ticket, m["name"], m["code"], body.sheet)
        return {"filename": MAC_FILENAME, "text": text.decode("utf-8"), "ticket": ticket, "os": "mac"}
    text = make(server, server_id(), ticket, m["name"], m["code"], body.sheet)
    return {"filename": "ติดตั้งเครื่องรับงาน ANVIL.cmd", "text": text.decode("utf-8"), "ticket": ticket, "os": "windows"}


@app.get("/api/members/worker-kit")
@open_route("checks the X-Member-Ticket itself (members.worker_ticket)")
def member_worker_kit(x_member_ticket: str | None = Header(default=None)) -> Response:
    """The Worker's files for the member installer (only with a ticket that still works; it is not used up here)."""
    from .installer import worker_kit
    from .members import worker_ticket
    worker_ticket(get_db(), x_member_ticket)
    return Response(worker_kit(), media_type="application/zip",
                    headers={"Content-Disposition": "attachment; filename=\"anvil-worker.zip\""})


@app.get("/api/members", dependencies=[Depends(require_admin)])
def members_list() -> dict[str, Any]:
    from .members import listing
    return {"members": listing(get_db())}


# ---------------------------------------------------------------- 📢 ประกาศจาก Server (phase 7 item 208)

def _notice_call(fn):
    from .notice import NoticeError
    try:
        return fn()
    except NoticeError as e:
        raise HTTPException(e.status, e.message) from None


@app.get("/api/notice", dependencies=[Depends(require_admin)])
def notice_get() -> dict[str, Any]:
    """the notice up now (null: none), for the 📢 box on the machines tab"""
    from .notice import current
    return {"notice": current(get_db())}


@app.get("/api/team/notice")
def team_notice_get(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """the same notice for an approved member: the team web pops it up in the middle of the screen until รับทราบ"""
    from .notice import current
    return {"notice": current(get_db())}


@app.post("/api/notice", dependencies=[Depends(require_admin)])
def notice_post(body: NoticePost) -> dict[str, Any]:
    """ประกาศ: put this text up for every approved member (takes the place of the notice before it)"""
    from .notice import post
    return {"notice": post(get_db(), body.text)}


@app.post("/api/notice/delete", dependencies=[Depends(require_admin)])
def notice_delete(body: NoticeDelete) -> dict[str, Any]:
    """ลบประกาศ: the one with this id comes down from every member's screen"""
    from .notice import drop
    _notice_call(lambda: drop(get_db(), body.id))
    return {"notice": None}


PULSE_PARTS = {"workers", "valves", "inbox", "server_run", "going"}


@app.get("/api/flows/{name}/pulse", dependencies=[Depends(require_admin)])
async def flow_pulse(name: str, parts: str = "", v: str = "") -> dict[str, Any]:
    """What the owner's board asks every few seconds, in one question (phase 7 item 98, owner 17 Nov 2026: "ลงมือ
    ทุกข้อเลย" on making the app smoother): it asked six things on six clocks (machines, members waiting, valves,
    clocks, inboxes, a run the Server started). `parts` names what this board needs now (workers, valves, inbox,
    server_run, going); `v` is the fingerprint of the last answer it got: when nothing changed only {v, same: true} comes back.
    The answers are the very ones of /api/workers, /api/members, /api/valves, …/schedule, …/inbox, …/server-run, …/going."""
    want = frozenset(p for p in parts.split(",") if p in PULSE_PARTS)
    fp, out = await polls.ask(("pulse", name, want), lambda: _pulse_now(name, want))
    return {"v": fp, "same": True} if v and v == fp else {**out, "v": fp}


def _pulse_now(name: str, want: frozenset[str]) -> tuple[str, dict[str, Any]]:
    """The parts of flow_pulse, and their fingerprint."""
    out: dict[str, Any] = {}
    if "workers" in want:
        out["workers"] = _workers_now()
        from .members import pending
        out["pending_members"] = pending(get_db())
    if "valves" in want:
        out["valves"] = _valves(name)
        out["schedule"] = get_schedule(name)
    if "inbox" in want:
        out["inbox"] = flow_inbox(name)
    if "server_run" in want:
        out["server_run"] = flow_server_run(name)
    if "going" in want:
        out["going"] = flow_going(name)
    return hashlib.sha1(json.dumps(out, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")).hexdigest()[:20], out


@app.get("/api/view-link", dependencies=[Depends(require_admin)])
def view_link_get() -> dict[str, Any]:
    """The team web's view-only link (phase 7 item 76): on or off, its key for the owner to copy."""
    from .members import view_link
    return view_link(get_db())


@app.post("/api/view-link", dependencies=[Depends(require_admin)])
def view_link_set(body: ViewLinkSet) -> dict[str, Any]:
    """"new" a link (the old one stops at once) or "off"."""
    from . import live
    from .members import GUEST_ID, view_link
    r = view_link(get_db(), body.action)
    live.drop(GUEST_ID)  # whoever looks with the old link is out of the boards at once
    return r


# Machines tab: approve (with the role picked) / reject a request, suspend a member, take them off the list
@app.post("/api/members/{mid}/approve", dependencies=[Depends(require_admin)])
def member_approve(mid: str, body: MemberApprove) -> dict[str, Any]:
    from . import members as m
    return m.approve(get_db(), mid, body.role)


@app.post("/api/members/{mid}/role", dependencies=[Depends(require_admin)])
def member_role(mid: str, body: MemberRoleSet) -> dict[str, Any]:
    """🛡 The right of someone already let in (แอดมิน / แก้และรันได้ / ดูอย่างเดียว): the owner only."""
    from . import members as m
    return m.set_role(get_db(), mid, body.role)


@app.post("/api/members/{mid}/reject", dependencies=[Depends(require_admin)])
def member_reject(mid: str) -> dict[str, Any]:
    from . import members as m
    return m.reject(get_db(), mid)


@app.post("/api/members/{mid}/suspend", dependencies=[Depends(require_admin)])
def member_suspend(mid: str) -> dict[str, Any]:
    from . import members as m
    return _member_out(mid, m.suspend(get_db(), mid))


@app.post("/api/members/{mid}/remove", dependencies=[Depends(require_admin)])
def member_remove(mid: str) -> dict[str, Any]:
    from . import members as m
    return _member_out(mid, m.remove(get_db(), mid))


def _member_out(mid: str, r: dict[str, Any]) -> dict[str, Any]:
    """A member suspended or taken off: out of the flows being edited together at once, their locks let go."""
    from . import live
    live.drop(mid)
    return r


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


@app.post("/api/backups/reveal", dependencies=[Depends(require_admin)])
def backups_reveal(request: Request) -> dict[str, Any]:
    """Open data/backups in File Explorer with the newest backup picked (on the Server's machine; owner 11 Nov 2026:
    "ไอปุ่มสำรองเนี่ย พอกดแล้ว มันสำรองที่ไหนอะ น่าจะมีให้กด expoler ได้นะ")."""
    from . import backup
    _local_only(request)
    if os.name != "nt":
        raise HTTPException(501, "เปิดโฟลเดอร์ได้เฉพาะบน Windows")
    folder = backup.backup_dir(DATA_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    newest = backup.list_backups(DATA_DIR)
    target = folder / newest[0]["name"] if newest else None
    if target is not None and target.is_file():
        import subprocess
        subprocess.Popen(["explorer", f"/select,{target}"])  # noqa: S603,S607 (a file in this Server's own folder)
    else:
        os.startfile(str(folder))  # noqa: S606
    return {"opened": str(folder), "picked": target.name if target is not None else None}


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


# ---------------------------------------------------------------- 🧹 stored files nothing names (phase 7 item 166)

_files_lock = threading.Lock()
SWEEP_BACKUP_HOURS = 24  # deleting needs a backup at most this old: a deleted file comes back only from a backup


def _file_places() -> list[Path]:
    """Where flows on disk may name stored files: data/flows and every project folder on the list."""
    folders = [e.get("path") for e in registry().load()["projects"].values() if isinstance(e, dict)]
    return [FLOW_DIR] + [Path(p) for p in folders if isinstance(p, str) and p]


def _files_call(fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    from . import blobs
    if not _files_lock.acquire(blocking=False):
        raise HTTPException(409, "กำลังนับหรือกวาดไฟล์อยู่ รอให้เสร็จก่อน")
    try:
        return fn()
    except blobs.SweepError as e:
        raise HTTPException(503, str(e)) from None
    finally:
        _files_lock.release()


@app.get("/api/files/unused", dependencies=[Depends(require_admin)])
def files_unused() -> dict[str, Any]:
    """How many stored files nothing names and nobody used for 7 days, and what stays (in use · unused but newer).
    Reads only. Reads every file that may name others, so a minute or more on a big database."""
    from . import blobs
    return _files_call(lambda: blobs.unused(get_db(), _file_places()))


@app.post("/api/files/unused/delete", dependencies=[Depends(require_admin)])
def files_unused_delete(body: UnusedFilesDelete) -> dict[str, Any]:
    """Delete the files GET /api/files/unused counts ({"all": true}). Only with a backup from the last day."""
    from . import backup, blobs
    ages = [(datetime.now().timestamp() - os.path.getmtime(b["path"])) / 3600 for b in backup.list_backups(DATA_DIR)]
    if not ages or min(ages) > SWEEP_BACKUP_HOURS:
        raise HTTPException(409, "ต้องมีชุดสำรองข้อมูลที่ใหม่กว่า 1 วันก่อนลบ (ไฟล์ที่ลบแล้วกลับมาได้จากชุดสำรองเท่านั้น) "
                                 "กดสำรองข้อมูลตอนนี้ก่อน แล้วลองใหม่")
    out = _files_call(lambda: blobs.sweep(get_db(), _file_places()))
    print(f"[anvil] 🧹 deleted {out['deleted']} unused files ({out['freed'] // 1024 // 1024} MB), "
          f"{out['kept_now']} used meanwhile kept", flush=True)
    return out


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
def gateway_switch(request: Request, body: GatewaySet) -> dict[str, Any]:
    """Open / close the way in from other houses. Only from this machine: closing it through the tunnel
    itself would cut the caller off mid-answer, and opening needs nothing remote."""
    if not is_local(request):
        raise HTTPException(403, "เปิด/ปิดทางเข้าได้จากเครื่อง Server เท่านั้น")
    try:
        return gateway().open() if body.open else gateway().close()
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


def _local_wanted_file() -> Path:
    # "the owner turned the worker of this machine on": kept across server restarts (9 Nov 2026: a restart
    # took the worker down silently and a real run sat 40 minutes with no machine to take its job)
    return DATA_DIR / "local-worker-wanted.json"


def _local_wanted() -> int | None:
    try:
        return max(1, int(json.loads(_local_wanted_file().read_text(encoding="utf-8"))["slots"]))
    except Exception:
        return None


@app.post("/api/local-worker", dependencies=[Depends(require_admin)])
def local_worker(body: LocalWorkerSet) -> dict[str, Any]:
    if body.action == "start":
        slots = body.slots or _local_wanted() or 2  # no low ceiling (owner 17 Nov 2026)
        _set_local_worker(slots)
        _local_wanted_file().write_text(json.dumps({"slots": slots}), encoding="utf-8")
    else:
        _set_local_worker(None)
        _local_wanted_file().unlink(missing_ok=True)
    return _local_worker_state()


def _set_local_worker(slots: int | None) -> None:
    """Stop the worker of this machine, then start it again with `slots` (None = leave it off)."""
    import subprocess
    import sys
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
        if slots is not None:
            port = os.environ.get("ANVIL_PORT", "8790")
            name = _local_name()
            log = open(DATA_DIR / "local-worker.log", "ab")
            worker_env = {k: v for k, v in os.environ.items() if k.upper() != "OPENAI_API_KEY"}
            proc = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve().parents[1] / "run_worker.py"),
                 "--server", f"http://127.0.0.1:{port}", "--name", name, "--slots", str(slots),
                 "--key-file", str(DATA_DIR / "local-worker.json"), "--parent-pid", str(os.getpid()),
                 # 🔒 the Server's own machine never runs Claude, whatever a job says (phase 7 item 248)
                 "--no-claude"],
                # the join token goes in the environment, not the command line, which any program can list
                stdout=log, stderr=subprocess.STDOUT,
                # the AI sessions of this machine (they take this after the worker) give way to the Server and MongoDB
                # beside them when the CPU is full: 20 at once starved both on 15 Dec 2026 (phase 8 item 278)
                creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0),
                env={**worker_env, "PYTHONIOENCODING": "utf-8", "ANVIL_JOIN_TOKEN": _secret("join_token", "ANVIL_JOIN_TOKEN")})
            _local.update(proc=proc, slots=slots, log=log)


def _stop_local_worker() -> None:
    p = _local["proc"]
    if p and p.poll() is None:
        p.terminate()


@app.get("/api/runs/{run_id}/results", dependencies=[Depends(require_admin)])
def run_results(run_id: str, limit: int = 1000, box: str | None = None) -> list[dict[str, Any]]:
    return q.run_results(get_db(), run_id, min(max(limit, 1), 10000), box)


@app.get("/api/runs/{run_id}/read-checks", dependencies=[Depends(require_admin)])
def run_read_checks(run_id: str) -> list[dict[str, Any]]:
    return q.read_checks(get_db(), run_id)


@app.get("/api/runs/{run_id}/rolls", dependencies=[Depends(require_admin)])
def run_rolls(run_id: str) -> list[dict[str, Any]]:
    """What the control panels' random controls rolled in this run, against what was set."""
    return q.run_rolls(get_db(), run_id)


@app.get("/api/runs/{run_id}/where", dependencies=[Depends(require_admin)])
def run_where(run_id: str) -> dict[str, Any]:
    """📍 where each piece of the run is now (stock.run_where); the team's pair is /api/team/runs/{run_id}/where."""
    from .stock import run_where as where
    return where(get_db(), run_id)


@app.get("/api/runs/{run_id}/logs", dependencies=[Depends(require_admin)])
def run_logs(run_id: str) -> list[dict[str, Any]]:
    return q.job_logs(get_db(), run_id)


@app.get("/api/runs/{run_id}/boxes/{box}/jobs", dependencies=[Depends(require_admin)])
def run_box_jobs(run_id: str, box: str, query: Annotated[BoxJobsQuery, Query()]) -> dict[str, Any]:
    """ตัวอ่านผลกล่อง (item 189): what one box got and made in a run, job by job (q.box_jobs)."""
    return _box_jobs(run_id, box, query)


def _box_jobs(run_id: str, box: str, query: BoxJobsQuery) -> dict[str, Any]:
    """The owner's and the team's ตัวอ่านผลกล่อง: the team route checks the run is open to it first."""
    return q.box_jobs(get_db(), run_id, box, query.trace, query.status, query.limit)


@app.get("/api/runs/{run_id}/path", dependencies=[Depends(require_admin)])
def run_piece_path(run_id: str, query: Annotated[PiecePathQuery, Query()]) -> dict[str, Any]:
    """🧭 ดูเส้นทาง (item 200): the way one piece came, station by station, across factories (lineage.piece_path)."""
    return _piece_path(run_id, query, lambda flow: True)


@app.get("/api/flows/{name}/path", dependencies=[Depends(require_admin)])
def flow_stock_path(name: str, query: Annotated[StockPathQuery, Query()]) -> dict[str, Any]:
    """🧭 ดูเส้นทาง of a row of the 📦 window (lineage.stock_path): found in this factory, whatever run it says."""
    return _stock_path(name, query, lambda flow: True)


@app.get("/api/flows/{name}/tree", dependencies=[Depends(require_admin)])
def flow_family_tree(name: str, query: Annotated[StockPathQuery, Query()]) -> dict[str, Any]:
    """🌳 Family tree (item 270): the family of a piece of this factory, across factories (lineage.family_tree)."""
    return _family_tree(name, query, lambda flow: True)


def _piece_path(run_id: str, query: PiecePathQuery, may_see: Callable[[str], bool]) -> dict[str, Any]:
    """The owner's and the team's 🧭 ดูเส้นทาง: the team route checks the run is open to it and says which factories."""
    from .lineage import piece_path
    return piece_path(get_db(), run_id, query.packet, may_see)


@app.post("/api/scripts/packages", dependencies=[Depends(require_admin)])
def script_packages(body: ScriptPackages) -> dict[str, Any]:
    """Python packages a box's scripts import (not the standard library, not the box's own scripts),
    read from the uploaded files. The editor stores them on the box; compile turns them into py:<name> needs."""
    from . import blobs
    from .pyscan import needed_packages, pip_name
    sources: dict[str, str] = {}
    for ref in body.scripts:
        try:
            sources[ref.name] = blobs.read(get_db(), ref.sha256).decode("utf-8", "replace")
        except blobs.Missing:
            raise HTTPException(404, f"ยังไม่ได้อัปโหลดสคริปต์ {ref.name}")
    packages = needed_packages(sources)
    return {"packages": packages, "pip": {p: pip_name(p) for p in packages}}


@app.post("/api/examples/pdf-text", dependencies=[Depends(require_admin)])
def example_pdf_text(body: ExamplePdf) -> dict[str, Any]:
    """Read the text out of an uploaded example PDF and store it as its own blob, so every agent
    gets the same words (placed next to the PDF as <name>.pdf.txt). words = 0: a scanned PDF."""
    from . import blobs
    from .examples import pdf_text
    try:
        data = blobs.read(get_db(), body.sha256)
    except blobs.Missing:
        raise HTTPException(404, "ยังไม่ได้อัปโหลดไฟล์ PDF นี้")
    try:
        r = pdf_text(data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    text = blobs.put(get_db(), r["text"].encode("utf-8"))
    return {**text, "pages": r["pages"], "words": r["words"]}


READ_TEST = "ทดสอบอ่าน"  # the flow (and its one box) every read test runs in


@app.post("/api/read-test", dependencies=[Depends(require_admin)])
def read_test(body: ReadTest) -> dict[str, Any]:
    """The "ทดสอบอ่าน" button: run one Agent box alone, asking it to summarise its AGENTS.md
    heading by heading instead of doing the real work (read check, layer 4)."""
    return _read_test(body, None)


@app.get("/api/read-test/{run_id}", dependencies=[Depends(require_admin)])
def read_test_view(run_id: str) -> dict[str, Any]:
    return _read_test_view(run_id, None)


@app.post("/api/read-test/{run_id}/cancel", dependencies=[Depends(require_admin)])
def read_test_cancel(run_id: str) -> dict[str, Any]:
    _read_test_run(run_id, None)
    return q.cancel_run(get_db(), run_id)


@app.post("/api/team/read-test")
def team_read_test(body: ReadTest, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """"ทดสอบอ่าน" from the team web (owner 12 Nov 2026: "น้องๆฉันใช้ปุ่มทดลองอ่านไม่ได้"): like "ให้ AI วิเคราะห์",
    the job goes to the member's own machine only, with their own AI quota."""
    return _read_test(body, member)


@app.get("/api/team/read-test/{run_id}")
def team_read_test_view(run_id: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """How a member's own read test is going (only theirs)."""
    return _read_test_view(run_id, member)


@app.post("/api/team/read-test/{run_id}/cancel")
def team_read_test_cancel(run_id: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """Closing the window before the summary is in: the member's own read test only."""
    _read_test_run(run_id, member)
    return q.cancel_run(get_db(), run_id)


def _read_test(body: ReadTest, member: dict[str, Any] | None) -> dict[str, Any]:
    ex = body.box.executor
    if ex.get("type") not in ("agent", "agent-python"):
        raise HTTPException(422, "ทดสอบอ่านได้เฉพาะกล่องที่แปะ Agent")
    node = {"id": READ_TEST, "kind": "box", "parent": None, "label": body.box.label or "กล่อง",
            "x": 0, "y": 0, "inputs": [{"id": "in", "name": "รับ"}], "outputs": [{"id": "out", "name": "สรุป"}],
            "executor": {**ex, "read_test": True}, "requires": list(body.box.requires)}
    flow = {"schema": "anvil-flow/1", "name": READ_TEST, "nodes": [node], "edges": []}
    # library=False: the box as the window sends it (its AGENTS.md as typed now). With the library, a box that holds
    # an Agent of the library got the library's settings in place of these, read_test went with them, and the job
    # did the real work (owner 18 Nov 2026: "ปุ่มทดสอบอ่าน มันกดรันไม่ได้" on 1.1, an Agent that answers as a form)
    vid = q.publish(get_db(), READ_TEST, flow, library=False)["version_id"]
    # the AI the person picked in the window (owner 12 Nov 2026: "ฉันเลือกโมเดลไม่ได้เหรอ"), as in the run
    # dialog: nothing picked = Codex with Luna high (queue.with_default, phase 7 item 182)
    run = q.start_run(get_db(), vid, [{"box": node["id"], "port": "in", "data": {"text": READ_TEST}}], max_attempts=2,
                      member=member, ai=body.ai.model_dump() if body.ai else None)
    return {"run_id": run["run_id"], "version_id": vid}


def _read_test_run(run_id: str, member: dict[str, Any] | None) -> dict[str, Any]:
    try:
        run = q.on_run(get_db(), run_id).runs.find_one({"_id": run_id})
    except q.QueueError:
        run = None
    if not run or run.get("name") != READ_TEST or (member is not None and run.get("member") != member["_id"]):
        raise HTTPException(404, "ไม่พบการทดสอบอ่านนี้")
    return run


def _read_test_view(run_id: str, member: dict[str, Any] | None) -> dict[str, Any]:
    """Everything the read test window shows (owner 12 Nov 2026: "มันขึ้นว่ารอผล ซึ่งฉันไม่รู้เลยว่าต้องรอไปอีกนานแค่ไหน
    และมันค้างหรือเปล่า"): where the job is (waiting and why, worked on by which machine for how long, the model,
    the steps and the latest one as the machine reports them), the time earlier read tests took, and at the
    end the summary itself or why there is none."""
    from . import blobs
    db = get_db()
    run = _read_test_run(run_id, member)
    st = q.run_status(db, run_id)
    f = q.on_run(db, run_id)
    job = f.jobs.find_one({"run_id": run_id}, {"status": 1, "attempt": 1, "max_attempts": 1, "requires": 1, "error": 1}) or {}
    session = next(iter(((st.get("live") or {}).get("claimed") or {}).get(READ_TEST) or []), None)
    if session:
        session = {**session, "name": ((st.get("live") or {}).get("workers") or {}).get(session.get("w")) or "เครื่อง"}
    # the time earlier read tests took (finished ones, on any box, any person)
    avg = ((q.flow_stats(db, READ_TEST).get("stats") or {}).get(READ_TEST) or {}).get("seconds", {}).get("avg")
    out: dict[str, Any] = {"state": st["state"], "status": job.get("status"), "tries": job.get("attempt", 0),
                           "max_tries": job.get("max_attempts") or 2, "session": session, "avg": avg, "ai": run.get("ai"),
                           "waiting": None, "summary": None, "error": None, "rolls": []}
    if job.get("status") == "READY":
        out["waiting"] = _read_test_waiting(db, list(job.get("requires") or []), run.get("member"))
    if st["state"] in ("finished", "cancelled"):
        item = next((it for r in q.run_results(db, run_id) for it in r.get("items") or []), None)
        if item:
            try:
                out["summary"] = blobs.read(f, item["sha256"]).decode("utf-8", "replace")
            except Exception:
                out["error"] = "เปิดไฟล์สรุปไม่ได้"
        else:
            out["error"] = (st.get("errors") or [{}])[0].get("error") or ("ยกเลิกแล้ว" if st["state"] == "cancelled"
                                                                         else "Agent ไม่ได้เขียนสรุปออกมา")
        try:
            out["rolls"] = [f"{c['name']} = {next(iter(c.get('counts') or {}), '—')}"
                            for b in q.run_rolls(db, run_id) for c in b.get("controls") or []]
        except Exception:
            pass
    return out


def _read_test_waiting(db, need: list[str], member: str | None) -> str:
    """Why nobody has taken the read test yet, in plain words."""
    t = q.now()
    online = list(db.workers.find({"member": member, "revoked": {"$ne": True},
                                   "last_seen": {"$gte": t - timedelta(seconds=20)}}, {"tags": 1, "py": 1, "paused": 1, "approved": 1}))
    who = "เครื่องรับงานของคุณ" if member else "เครื่องรับงาน"
    if not online:
        return f"{who}ยังไม่ได้เปิด งานรอในคิวจนกว่าจะเปิด"
    able = [w for w in online if set(need) <= set(q.worker_tags(sorted(set(w.get("tags") or [])), w.get("py") or []))]
    if not able:
        tools = " ".join("Claude Code" if n == "claude" else "Codex" if n == "codex" else n for n in need)
        return f"{who}ที่เปิดอยู่ไม่มี {tools} งานรอในคิวจนกว่าจะมีเครื่องที่มี"
    if not any(w.get("approved", True) for w in able):
        return f"{who}ยังไม่ได้รับอนุมัติ"
    if all(w.get("paused") for w in able):
        return f"{who}หยุดรับงานอยู่ กดรับงานต่อในแท็บเครื่องก่อน"
    return "รอเครื่องหยิบงาน ปกติไม่เกิน 10 วินาที"


# ---------------------------------------------------------------- blobs (files in packets)

# ---------------------------------------------------------------- 📄 คลังเอกสาร, the document store (phase 7 item 81)

def _doc_call(fn):
    try:
        return fn()
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


@app.get("/api/worker/docs")
def worker_doc_lookup(url: str, worker=Depends(require_worker)) -> dict[str, Any]:
    from .docstore import lookup
    return {"doc": lookup(get_db(), url)}


@app.post("/api/worker/docs")
def worker_doc_record(body: DocRecord, worker=Depends(require_worker)) -> dict[str, Any]:
    """The original was uploaded as a blob first (PUT /api/blobs/<sha256>): keep it as the newest version of the URL."""
    from . import blobs
    from .docstore import record
    digest, url = body.sha256, body.url
    if not blobs.have(get_db(), [digest]):
        raise HTTPException(400, "ยังไม่ได้ส่งไฟล์ต้นฉบับขึ้นมา")
    if not re.match(r"^https?://", url, re.I):
        raise HTTPException(400, "URL ต้องขึ้นต้นด้วย http:// หรือ https://")
    return {"doc": _doc_call(lambda: record(get_db(), url, digest, body.content_type, body.final_url or url,
                                            body.last_modified, "fetch", str(worker.get("name") or "")))}


@app.post("/api/worker/docs/wanted")
def worker_doc_wanted(body: DocWanted, worker=Depends(require_worker)) -> dict[str, Any]:
    from .docstore import want
    if not re.match(r"^https?://", body.url, re.I):
        raise HTTPException(400, "URL ต้องขึ้นต้นด้วย http:// หรือ https://")
    # kept short for the list on the screen (what a box's file wrote; the worker passes it on as it is)
    want(get_db(), body.url, body.status, body.note[:500],
         {k: (str(v)[:500] if not isinstance(v, list) else [str(x)[:100] for x in v][:20]) for k, v in body.request.items()},
         (body.flow or "")[:200], (body.run or "")[:80], body.box[:200])
    return {"ok": True}


@app.get("/api/docs", dependencies=[Depends(require_admin)])
def docs_wanted(all: bool = False) -> dict[str, Any]:
    from .docstore import wanted
    return {"wanted": wanted(get_db(), all)}


@app.get("/api/docs/lookup", dependencies=[Depends(require_admin)])
def docs_lookup(url: str) -> dict[str, Any]:
    from .docstore import lookup
    return {"doc": lookup(get_db(), url)}


# The upload routes read the body as it comes (async), then hand the database work, and pypdf reading a 268-page PDF,
# to a thread: done on the event loop it stopped every other request, the workers' heartbeats too (phase 7 item 146)
async def _body_upto(request: Request, limit: int, what: str) -> bytes:
    """The request's body, refused before it is read when it says it is bigger than limit."""
    try:
        said = int(request.headers.get("content-length") or 0)
    except ValueError:
        raise HTTPException(400, "Content-Length ต้องเป็นตัวเลข") from None
    if said > limit:
        raise HTTPException(413, f"{what}ใหญ่เกิน {limit // 1024 // 1024} MB")
    return await request.body()


async def _off_loop(fn: Callable[[], Any]) -> Any:
    return await anyio.to_thread.run_sync(fn)


@app.post("/api/docs/upload", dependencies=[Depends(require_admin)])
async def docs_upload(url: str, request: Request) -> dict[str, Any]:
    from .docstore import FETCH_MAX, upload
    data = await _body_upto(request, FETCH_MAX, "ไฟล์")
    ctype = request.headers.get("content-type") or ""
    return {"doc": await _off_loop(lambda: _doc_call(lambda: upload(get_db(), url, data, ctype, "หัวหน้า")))}


@app.get("/api/team/docs")
def team_docs_wanted(member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .docstore import wanted
    return {"wanted": wanted(get_db())}


@app.post("/api/team/docs/upload")
async def team_docs_upload(url: str, request: Request, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """a member opened the document in their own browser and drops the file in for everyone"""
    from .docstore import FETCH_MAX, upload
    data = await _body_upto(request, FETCH_MAX, "ไฟล์")
    ctype = request.headers.get("content-type") or ""
    return {"doc": await _off_loop(lambda: _doc_call(lambda: upload(get_db(), url, data, ctype, member["name"])))}


# ---- 💬 คำขอคำชี้แจง (phase 7 item 82): the queue the two 💬 boxes work with; people send, ANVIL keeps the record

def _comment_call(fn):
    from .comments import CommentError
    try:
        return fn()
    except CommentError as e:
        raise HTTPException(400, str(e)) from None


def _comment_where(body: CommentsOpen) -> dict[str, Any]:
    """the factory, its version and the box of the job, from the run (not from what the worker says)"""
    run_id = body.run or ""
    where: dict[str, Any] = {"run_id": run_id, "box": body.box[:200], "late_port": body.late_port[:200],
                             "news_version": body.news_version[:200]}
    try:
        f = q.on_run(get_db(), run_id)
        run = f.runs.find_one({"_id": run_id}, {"version_id": 1, "name": 1}) or {}
        where.update(flow=run.get("name") or f.flow, version_id=run.get("version_id") or "")
    except q.QueueError:
        pass
    return where


@app.post("/api/worker/comments/open")
def worker_comments_open(body: CommentsOpen, worker=Depends(require_worker)) -> dict[str, Any]:
    from .comments import open_requests
    return open_requests(get_db(), list(body.requests), body.case_id, _comment_where(body))


@app.post("/api/worker/comments/check")
def worker_comments_check(body: CommentsCheck, worker=Depends(require_worker)) -> dict[str, Any]:
    """💬 เปิดคำขอ (item 83): who the desk assigned in must_ask[] that has no request or deferral yet. Nothing is
    written: the box opens nothing while anything is short."""
    from .comments import must_ask_gaps
    return {"gaps": must_ask_gaps(body.must_ask, list(body.requests), body.deferred, body.case_id, body.file)}


@app.post("/api/worker/comments/collect")
def worker_comments_collect(body: CommentsCollect, worker=Depends(require_worker)) -> dict[str, Any]:
    from .comments import collect, deferred_results, public_results
    return {"results": collect(get_db(), list(body.requests), body.case_id, _comment_where(body))
            + deferred_results(body.deferred, body.case_id) + public_results(body.file, body.case_id)}


def _comment_record(record: Callable[..., dict[str, Any]], cid: str,
                    body: CommentSent | CommentAnswer | CommentUnreachable, by: str) -> dict[str, Any]:
    """The owner's and a member's 💬 routes alike: one record on a request (sent · answer · unreachable) under who
    recorded it. A route each: the action was a free word of the path that picked how the body was read."""
    return {"request": _comment_call(lambda: record(get_db(), cid, body, by))}


@app.get("/api/comments", dependencies=[Depends(require_admin)])
def comments_list(all: bool = False) -> dict[str, Any]:
    from .comments import listing
    return {"requests": listing(get_db(), all)}


@app.post("/api/comments/file", dependencies=[Depends(require_admin)])
async def comments_file(request: Request, name: str = "") -> dict[str, Any]:
    from .comments import FILE_MAX, save_file
    data = await _body_upto(request, FILE_MAX, "ไฟล์")
    ctype = request.headers.get("content-type") or ""
    return {"file": await _off_loop(lambda: _comment_call(lambda: save_file(get_db(), data, name, ctype)))}


@app.post("/api/comments/{cid}/sent", dependencies=[Depends(require_admin)])
def comments_sent(cid: str, body: CommentSent) -> dict[str, Any]:
    from .comments import mark_sent
    return _comment_record(mark_sent, cid, body, "หัวหน้า")


@app.post("/api/comments/{cid}/answer", dependencies=[Depends(require_admin)])
def comments_answer(cid: str, body: CommentAnswer) -> dict[str, Any]:
    from .comments import add_answer
    return _comment_record(add_answer, cid, body, "หัวหน้า")


@app.post("/api/comments/{cid}/unreachable", dependencies=[Depends(require_admin)])
def comments_unreachable(cid: str, body: CommentUnreachable) -> dict[str, Any]:
    from .comments import mark_unreachable
    return _comment_record(mark_unreachable, cid, body, "หัวหน้า")


@app.get("/api/team/comments")
def team_comments_list(all: bool = False, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .comments import listing
    return {"requests": listing(get_db(), all)}


@app.post("/api/team/comments/file")
async def team_comments_file(request: Request, name: str = "", member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .comments import FILE_MAX, save_file
    data = await _body_upto(request, FILE_MAX, "ไฟล์")
    ctype = request.headers.get("content-type") or ""
    return {"file": await _off_loop(lambda: _comment_call(lambda: save_file(get_db(), data, name, ctype)))}


@app.post("/api/team/comments/{cid}/sent")
def team_comments_sent(cid: str, body: CommentSent, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .comments import mark_sent
    return _comment_record(mark_sent, cid, body, member["name"])


@app.post("/api/team/comments/{cid}/answer")
def team_comments_answer(cid: str, body: CommentAnswer, member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .comments import add_answer
    return _comment_record(add_answer, cid, body, member["name"])


@app.post("/api/team/comments/{cid}/unreachable")
def team_comments_unreachable(cid: str, body: CommentUnreachable,
                              member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    from .comments import mark_unreachable
    return _comment_record(mark_unreachable, cid, body, member["name"])


@app.put("/api/blobs/{digest}", dependencies=[Depends(worker_or_admin)])
async def put_blob(digest: str, request: Request) -> dict[str, Any]:
    return await _put_blob(digest, request)


async def _put_blob(digest: str, request: Request, known_too: bool = False) -> dict[str, Any]:
    """known_too: a file stored already is checked too (its bytes against the sha, its size), not only read through:
    the AI tool's upload gives the member the right to name the file (Codex 23 Nov 2026: sending any bytes under a
    known sha got that right). Stored once either way."""
    if not SHA_RE.match(digest):
        raise HTTPException(400, "ชื่อไฟล์ต้องเป็น sha256 ตัวพิมพ์เล็ก")
    from . import blobs
    db = get_db()
    if await _off_loop(lambda: blobs.have(db, [digest])):  # there already: marked used, as a new one would be
        # read the body anyway: answering before it is all in cuts the sender off ("Failed to fetch" through
        # a proxy, 9 Nov 2026: a .anvil file stored twice)
        h, size = hashlib.sha256(), 0
        async for chunk in request.stream():
            if known_too:
                size += len(chunk)
                if size > MAX_BLOB_BYTES:
                    raise HTTPException(413, "ไฟล์ใหญ่เกินกำหนด")
                h.update(chunk)
        if known_too and h.hexdigest() != digest:
            raise HTTPException(422, "เนื้อไฟล์ไม่ตรงกับ sha256 ที่ระบุ")
        return {"sha256": digest, "stored": False}
    h, size = hashlib.sha256(), 0
    up = await _off_loop(lambda: blobs.open_upload(db, digest))
    buf = bytearray()
    try:
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_BLOB_BYTES:
                raise HTTPException(413, "ไฟล์ใหญ่เกินกำหนด")
            h.update(chunk)
            buf += chunk
            if len(buf) >= BLOB_WRITE_BYTES:  # written by a thread, 1 MB at a time (phase 7 item 146)
                part, buf = bytes(buf), bytearray()
                await _off_loop(lambda part=part: up.write(part))
        if h.hexdigest() != digest:
            raise HTTPException(422, "เนื้อไฟล์ไม่ตรงกับ sha256 ที่ระบุ")
        rest = bytes(buf)
        await _off_loop(lambda: (up.write(rest), up.close()))
    except BaseException:
        up.abort()  # here, not in a thread: when the sender is gone this task is cancelled and could not wait for one
        raise
    return {"sha256": digest, "stored": True, "bytes": size}


@app.get("/api/blobs/{digest}", dependencies=[Depends(worker_or_admin)])
def get_blob(digest: str):
    if not SHA_RE.match(digest):
        raise HTTPException(400, "ชื่อไฟล์ต้องเป็น sha256")
    from . import blobs
    try:
        stream = blobs.stream(get_db(), digest)
    except blobs.Missing:
        raise HTTPException(404, "ไม่พบไฟล์")
    return StreamingResponse(iter(lambda: stream.read(1 << 20), b""), media_type="application/octet-stream",
                             headers={"Content-Length": str(stream.length)})


# ---------------------------------------------------------------- workers

@app.post("/api/workers/register")
@open_route("checks the X-Join-Token or X-Member-Ticket itself: a machine has no key before it registers")
def register_worker(request: Request, body: WorkerRegister,
                    x_join_token: str | None = Header(default=None),
                    x_member_ticket: str | None = Header(default=None)) -> dict[str, Any]:
    if x_member_ticket:  # a team member's machine (phase 7 item 2): approved together with the member
        from .members import join_worker
        return join_worker(get_db(), x_member_ticket, body.name, list(body.tags), body.slots)
    if not x_join_token or not secrets.compare_digest(x_join_token, _secret("join_token", "ANVIL_JOIN_TOKEN")):
        raise HTTPException(403, "รหัสเข้าร่วม (join token) ไม่ถูกต้อง")
    # a machine from elsewhere waits for the owner to approve it; this machine itself is trusted
    local = is_local(request)
    return q.register_worker(get_db(), body.name, list(body.tags), body.slots, approved=local, local=local)


@app.post("/api/worker/claim")
def worker_claim(body: WorkerClaim, worker=Depends(require_worker),
                 x_anvil_kit: str | None = Header(default=None)) -> dict[str, Any]:
    from .installer import kit_version
    # a member's machine asked to update (⟳ อัพเดท, phase 7 item 130) takes no new job: it finishes what it holds,
    # loads the new files (/api/worker/kit) and opens itself again
    if x_anvil_kit is not None and q.note_kit(get_db(), worker, x_anvil_kit, kit_version()):
        return {"job": None, "update": True}
    tags = list(body.tags) if body.tags is not None else None
    jobs = q.claim_many(get_db(), worker, tags, q.clean_packages(body.py), body.n)
    # how many at once: follows the work waiting for this machine ("รันพร้อมกัน n ชุด")
    # job = the first, what a worker from before phase 7 item 149 reads; jobs = all of them (n asked for)
    # worked out fresh here (not slots_for): what this machine just took counts at once, so the next claim asks for the
    # rest; a claim is rare next to the beats, which use the answer of a moment ago
    return {"job": jobs[0] if jobs else None, "jobs": jobs,
            "slots": q.want_slots(get_db(), {**worker, **({"tags": tags} if tags is not None else {})})}


@app.get("/api/worker/kit")
def worker_kit_update(worker=Depends(require_worker)) -> Response:
    """The Worker files now, for a machine updating itself (phase 7 item 130): the same zip the installer unpacks."""
    from .installer import worker_kit
    return Response(worker_kit(), media_type="application/zip",
                    headers={"Content-Disposition": "attachment; filename=\"anvil-worker.zip\""})


def require_disclosure_job(job_id: str, x_anvil_job_token: str | None = Header(default=None)):
    """The news index routes (phase 7 item 128): a job still running (its own lease token, which the worker hands
    the box's script) of a box that asks for disclosures.TAG in its "requires"."""
    if not x_anvil_job_token:
        raise HTTPException(403, "ขาดรหัสของงาน (X-Anvil-Job-Token)")
    db = q.on_job(get_db(), job_id)
    owner = q.sha(x_anvil_job_token)
    if not disclosures.checked(db, job_id, owner):
        raise HTTPException(403, "ใบจองงานไม่ถูกต้องหรือหมดอายุ")
    job = db.jobs.find_one({"_id": job_id}, {"requires": 1}) or {}
    if disclosures.TAG not in (job.get("requires") or []):
        raise HTTPException(403, f"กล่องนี้ไม่ได้เปิดใช้ดัชนีประกาศร่วม (ต้องมี {disclosures.TAG} ในเครื่องที่กล่องต้องการ)")
    disclosures.ensure(db.real)
    return db, owner


@app.post("/api/worker/jobs/{job_id}/disclosures/lookup")
def lookup_disclosures(body: DisclosureWindow, access=Depends(require_disclosure_job)) -> dict[str, Any]:
    return disclosures.lookup(access[0], body)


@app.post("/api/worker/jobs/{job_id}/disclosures/reserve")
def reserve_disclosures(job_id: str, body: DisclosureReserve, access=Depends(require_disclosure_job)) -> dict[str, Any]:
    return disclosures.reserve(access[0], body, job_id, access[1])


@app.post("/api/worker/jobs/{job_id}/disclosures/save")
def save_disclosures(job_id: str, body: DisclosureSave, access=Depends(require_disclosure_job)) -> dict[str, Any]:
    return disclosures.save(access[0], body, job_id, access[1])


def require_path_job(job_id: str, x_anvil_job_token: str | None = Header(default=None)):
    """🧭 the way of what a box got (phase 7 item 222), as the news index routes above: a job still running (its own
    lease token, which the worker hands the box's script) of a box that asks for lineage.TAG in its "requires". The
    walk goes into the job's own factory and the factories opened to the team (as a member's 🧭 would)."""
    from .lineage import TAG
    from .teamshare import shared
    if not x_anvil_job_token:
        raise HTTPException(403, "ขาดรหัสของงาน (X-Anvil-Job-Token)")
    db = q.on_job(get_db(), job_id)
    if not disclosures.checked(db, job_id, q.sha(x_anvil_job_token)):
        raise HTTPException(403, "ใบจองงานไม่ถูกต้องหรือหมดอายุ")
    job = db.jobs.find_one({"_id": job_id}, {"requires": 1}) or {}
    if TAG not in (job.get("requires") or []):
        raise HTTPException(403, f"กล่องนี้ไม่ได้เปิดใช้ดูเส้นทางของที่ได้รับ (ต้องมี {TAG} ในเครื่องที่กล่องต้องการ)")
    open_ = set(shared(get_db())) | {db.flow}
    return lambda flow: flow in open_


@app.get("/api/worker/jobs/{job_id}/path")
def job_piece_paths(job_id: str, may_see=Depends(require_path_job)) -> dict[str, Any]:
    from .lineage import job_paths
    return job_paths(get_db(), job_id, may_see)


@app.get("/api/worker/jobs/{job_id}/path/files/{sha}")
def job_piece_path_file(job_id: str, sha: str, may_see=Depends(require_path_job)) -> Response:
    """A file a station on those ways got or made (only those), to show what it wrote."""
    from . import blobs
    from .lineage import job_file_named
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise HTTPException(422, "รหัสไฟล์ต้องเป็น sha256 ตัวเล็ก 64 ตัว")
    if not job_file_named(get_db(), job_id, sha, may_see):
        raise HTTPException(404, "ไฟล์นี้ไม่อยู่บนเส้นทางของของที่กล่องนี้ได้รับ")
    try:
        return Response(blobs.read(get_db(), sha), media_type="application/octet-stream")
    except blobs.Missing:
        raise HTTPException(404, "ไฟล์นี้ไม่อยู่ในคลังแล้ว") from None


@app.post("/api/worker/jobs/{job_id}/chat-answer")
def chat_api_answer(job_id: str, body: ChatLease, worker=Depends(require_worker)) -> dict[str, Any]:
    """🔌 ส่ง API (phase 7 item 250): the worker holding the job asks, the Server asks the AI company with its own key
    and gives back the answer as files ({port, folder, files, tokens})."""
    from .chatbox import api_answer
    return api_answer(DATA_DIR, get_db(), job_id, worker, body.token)


def _chat_factory(name: str, node_id: str, kind: str) -> Any:
    """The factory's database, when its saved flow has this 🔌 box ("api") or 📝 วางคำตอบ gate ("answer") (item 250)."""
    from . import store
    node = next((n for n in _saved_flow_or_fail(name).get("nodes") or [] if isinstance(n, dict) and n.get("id") == node_id), None)
    found = node and ((node.get("executor") or {}).get("type") == "api" if kind == "api"
                      else (node.get("gate") or {}).get("type") == "paste" and (node.get("gate") or {}).get("mode") == "answer")
    if not found:
        what = "กล่อง 🔌 ส่ง API" if kind == "api" else "เกต 📝 วางคำตอบ"
        raise HTTPException(404, f"ไม่พบ{what}นี้ในผังที่บันทึกไว้ (บันทึกผังก่อน)")
    f = store.for_flow(get_db(), name, create=False)
    if f is None:
        raise HTTPException(404, f"โรงงาน {name} ยังไม่เคยรัน")
    return f


def _chat_usage(name: str) -> dict[str, Any]:
    from .chatbox import usage
    _saved_flow_or_fail(name)
    return usage(DATA_DIR, name)


def _paste_waiting(name: str, gate: str) -> dict[str, Any]:
    from .chatbox import paste_seen, paste_waiting
    f = _chat_factory(name, gate, "answer")
    return {"waiting": paste_waiting(f, gate), "seen": paste_seen(f, gate)}


def _paste_zip(name: str, gate: str, held: str) -> Response:
    from urllib.parse import quote
    from .chatbox import paste_zip
    file, data = paste_zip(_chat_factory(name, gate, "answer"), gate, held)
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f"attachment; filename=\"story.zip\"; filename*=UTF-8''{quote(file)}",
                             "Cache-Control": "no-store"})


def _paste_answer(name: str, gate: str, held: str, body: PasteAnswer, by: str) -> dict[str, Any]:
    from .chatbox import paste_answer
    return paste_answer(_chat_factory(name, gate, "answer"), gate, held, body.text, by)


def _paste_drop(name: str, gate: str, body: PasteDrop, by: str) -> dict[str, Any]:
    from .chatbox import paste_drop
    return paste_drop(_chat_factory(name, gate, "answer"), gate, body.chosen(), body.seen, by)


@app.get("/api/flows/{name}/chat-usage", dependencies=[Depends(require_admin)])
def chat_usage(name: str) -> dict[str, Any]:
    """💰 of a factory (item 250): this month's spending of each 🔌 box, the month's total, the budget."""
    return _chat_usage(name)


@app.post("/api/flows/{name}/chat-allow", dependencies=[Depends(require_admin)])
def chat_allow(name: str, body: ChatAllow) -> dict[str, Any]:
    """💰 อนุญาต (item 250): only the owner lets a 🔌 box spend money, or stops it. The team web has no such route."""
    from .chatbox import allow
    _chat_factory(name, body.box, "api")
    return allow(DATA_DIR, name, body.box, body.allow, OWNER_NAME)


@app.get("/api/flows/{name}/paste/{gate}", dependencies=[Depends(require_admin)])
def paste_list(name: str, gate: str) -> dict[str, Any]:
    """📝 วางคำตอบ (item 250): the stories waiting at this gate for someone to paste the AI's answer."""
    return _paste_waiting(name, gate)


@app.get("/api/flows/{name}/paste/{gate}/{held}/zip", dependencies=[Depends(require_admin)])
def paste_zip_file(name: str, gate: str, held: str) -> Response:
    """⬇ ดาวน์โหลด zip: what the story brought (the 📋 box's zip: โจทย์.md + every file, word for word), to drop in the
    AI's chat page."""
    return _paste_zip(name, gate, held)


@app.post("/api/flows/{name}/paste/{gate}/{held}/answer", dependencies=[Depends(require_admin)])
def paste_answer_post(name: str, gate: str, held: str, body: PasteAnswer) -> dict[str, Any]:
    """ส่งคำตอบ: the pasted answer leaves the gate as the same story."""
    return _paste_answer(name, gate, held, body, OWNER_NAME)


@app.post("/api/flows/{name}/paste/{gate}/drop", dependencies=[Depends(require_admin)])
def paste_drop_post(name: str, gate: str, body: PasteDrop) -> dict[str, Any]:
    """🗑 ลบ (item 252): stories waiting at the gate are thrown away ({ids: [...]} or {all: true, seen}), the run no
    longer waits for them."""
    return _paste_drop(name, gate, body, OWNER_NAME)


@app.get("/api/team/flows/{name}/chat-usage")
def team_chat_usage(name: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    """💰 on the team web: the same numbers (who may allow a box stays the owner)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _chat_usage(name)


@app.get("/api/team/flows/{name}/paste/{gate}")
def team_paste_list(name: str, gate: str, member: dict[str, Any] = Depends(require_member)) -> dict[str, Any]:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _paste_waiting(name, gate)


@app.get("/api/team/flows/{name}/paste/{gate}/{held}/zip")
def team_paste_zip(name: str, gate: str, held: str, member: dict[str, Any] = Depends(require_member)) -> Response:
    from .teamshare import check_open
    check_open(get_db(), name)
    return _paste_zip(name, gate, held)


@app.post("/api/team/flows/{name}/paste/{gate}/{held}/answer")
def team_paste_answer(name: str, gate: str, held: str, body: PasteAnswer,
                      member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """ส่งคำตอบ from the team web: a member who may edit and run (the copy-and-paste way uses no money)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _paste_answer(name, gate, held, body, _member_name(member))


@app.post("/api/team/flows/{name}/paste/{gate}/drop")
def team_paste_drop(name: str, gate: str, body: PasteDrop,
                    member: dict[str, Any] = Depends(require_member_edit)) -> dict[str, Any]:
    """🗑 ลบ from the team web: whoever may send the answer may throw the story away (as 📦 ลบ, team_stock_delete)."""
    from .teamshare import check_open
    check_open(get_db(), name)
    return _paste_drop(name, gate, body, _member_name(member))


@app.post("/api/worker/beat")
def worker_beat(body: MachineBeat, worker=Depends(require_worker)) -> dict[str, Any]:
    """Every job of a machine in one beat (phase 7 item 150); the heartbeat of one job below stays for the
    workers from before it."""
    beats = [(j.job_id, j.token, j.progress.model_dump() if j.progress else None) for j in body.jobs]
    return {"jobs": q.machine_beat(get_db(), worker, beats), "slots": q.slots_for(get_db(), worker)}


@app.post("/api/worker/jobs/{job_id}/heartbeat")
def worker_heartbeat(job_id: str, body: JobBeat, worker=Depends(require_worker)) -> dict[str, Any]:
    r = q.heartbeat(get_db(), worker, job_id, body.token, body.progress.model_dump() if body.progress else None)
    return {**r, "slots": q.slots_for(get_db(), worker)}  # a busy machine hears about more work waiting here


@app.post("/api/worker/jobs/{job_id}/complete")
def worker_complete(job_id: str, body: JobComplete, worker=Depends(require_worker)) -> dict[str, Any]:
    d = body.model_dump()  # queue.complete cleans each part as it did (and fingerprints the cleaned parts)
    return q.complete(get_db(), worker, job_id, body.token, body.request_id, d["outputs"], d["read_check"], d["log"],
                      d["metrics"], d["sources"], d["rolls"], d["notes"])


@app.post("/api/worker/jobs/{job_id}/fail")
def worker_fail(job_id: str, body: JobFail, worker=Depends(require_worker)) -> dict[str, Any]:
    d = body.model_dump()
    # the error is kept to its first 4000 letters (it can carry a whole log's end)
    return q.fail(get_db(), worker, job_id, body.token, body.request_id, body.error[:4000], body.retryable, body.kind,
                  d["log"], d["metrics"], d["sources"], d["rolls"])


def main() -> None:
    import uvicorn

    host = os.environ.get("ANVIL_HOST", "127.0.0.1")
    port = int(os.environ.get("ANVIL_PORT", "8790"))
    # the Cloudflare tunnel keeps an idle connection to the Server open far longer than uvicorn's 5 s default; when
    # the Server closed one first, the tunnel's next request on it failed ("server closed idle connection",
    # owner saw the team web drop for ~2 min on 11 Nov 2026). Hold idle connections longer than the tunnel does
    # (90 s), as WCB does. loop: Python's Windows loop shut the Server's door for good when one caller hung up while
    # being let in (24 Nov 2026, Part 1's live run stalled); anvil/winloop.py keeps it open.
    uvicorn.run(app, host=host, port=port, reload=False, log_level=os.environ.get("ANVIL_LOG", "warning"),
                timeout_keep_alive=120, loop="anvil.winloop:loop_factory")


if __name__ == "__main__":
    main()
