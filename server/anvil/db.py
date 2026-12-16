"""MongoDB connection for ANVIL: single-node replica set (needed for transactions) + indexes."""

from __future__ import annotations

import os
import socket
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import OperationFailure

MONGO_CONNECTION_STRING = "mongodb://anvil:Anvil%402026@10.0.0.35:27017/?authSource=admin&directConnection=true"

MONGO_URI = os.environ.get("ANVIL_MONGO_URI", MONGO_CONNECTION_STRING)
DB_NAME = os.environ.get("ANVIL_DB", "anvil")

# ---------- this machine's MongoDB, kept running by the Server ----------
# On 11 Nov 2026 the MongoDB of this machine stopped at 10:41 with no word in its log, and nothing started it
# again: the Server kept answering /api/health while every real request failed, and the team web could not get in.
# So the Server starts it when it is not running (at start and every few seconds after), as its own process
# outside the Server's, so stopping or restarting the Server never takes the database with it.
ROOT = Path(__file__).resolve().parents[2]
MONGOD = ROOT / ".runtime" / "mongodb" / "bin" / "mongod.exe"
LOCAL_PORT = 27027
_start_lock = threading.Lock()


def _address(uri: str) -> tuple[str, int]:
    u = urlparse(uri)
    return u.hostname or "127.0.0.1", u.port or 27017


def reachable(uri: str | None = None, timeout: float = 0.5) -> bool:
    """Something is listening where the database should be (cheap: no login, no query)."""
    try:
        with socket.create_connection(_address(uri or MONGO_URI), timeout=timeout):
            return True
    except OSError:
        return False


# MongoDB's own memory for data (phase 7 item 155): left to itself it takes about half of the machine's RAM, beside
# the Codex / Claude sessions of this machine's worker. ANVIL's data was about 1.3 GB on 19 Nov 2026; 3 GB since 28 Nov 2026,
# when the data had grown to about 2.9 GB and 2 GB kept reading it back from the hard disk (43 GB read in 47 hours).
CACHE_GB = float(os.environ.get("ANVIL_MONGO_CACHE_GB", "3"))


def _ours(uri: str) -> bool:
    """The database is the one this Server looks after: the default one on this machine, with mongod.exe here."""
    return not os.environ.get("ANVIL_MONGO_URI") and uri == MONGO_URI and MONGOD.is_file() \
        and _address(uri) == ("127.0.0.1", LOCAL_PORT)


def ensure_local_mongo(uri: str | None = None, wait: float = 20.0) -> bool:
    """Start this machine's MongoDB when it is not running. True when it had to be started now."""
    uri = uri or MONGO_URI
    if not _ours(uri) or reachable(uri):
        return False
    with _start_lock:
        if reachable(uri):
            return False
        data = Path(os.environ.get("ANVIL_DATA_DIR", ROOT / "data"))
        (data / "db").mkdir(parents=True, exist_ok=True)
        args = [str(MONGOD), "--replSet", "rs0", "--port", str(LOCAL_PORT), "--bind_ip", "127.0.0.1",
                "--dbpath", str(data / "db"), "--logpath", str(data / "mongod.log"), "--logappend",
                "--wiredTigerCacheSizeGB", str(CACHE_GB)]
        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
                 "close_fds": True, "cwd": str(ROOT)}
        detached = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        breakaway = getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0)
        try:  # out of whatever job the Server was started in, so closing that window does not stop the database
            subprocess.Popen(args, creationflags=detached | breakaway, **quiet)  # noqa: S603 (our own mongod.exe)
        except OSError:  # that job does not let a process leave it
            subprocess.Popen(args, creationflags=detached, **quiet)  # noqa: S603
        deadline = time.time() + wait
        while time.time() < deadline:
            if reachable(uri):
                return True
            time.sleep(0.3)
        raise RuntimeError(f"MongoDB ไม่ขึ้นภายใน {wait:.0f} วินาที ดู {data / 'mongod.log'}")


def ensure_replica_set(client: MongoClient, uri: str) -> None:
    try:
        client.admin.command("replSetGetStatus")
        return
    except OperationFailure as e:
        if e.code != 94:  # NotYetInitialized
            raise
    u = urlparse(uri)
    host = f"{u.hostname or '127.0.0.1'}:{u.port or 27017}"
    try:
        client.admin.command("replSetInitiate", {"_id": "rs0", "members": [{"_id": 0, "host": host}]})
    except OperationFailure as e:
        if e.code != 23:  # AlreadyInitialized (another process won the race)
            raise
    deadline = time.time() + 30
    while time.time() < deadline:
        if client.admin.command("hello").get("isWritablePrimary"):
            return
        time.sleep(0.3)
    raise RuntimeError("MongoDB replica set did not become primary within 30s")


def ensure_indexes(db: Database) -> None:
    """The central database. Runs, jobs, packets … live in each factory's own database (store.py, phase 7 10D)."""
    db.workers.create_index([("key_hash", ASCENDING)], unique=True)
    db.flow_schedules.create_index([("active", ASCENDING)])
    db.run_presets.create_index([("flow", ASCENDING)])
    db.factory_dbs.create_index([("name", ASCENDING)], unique=True)
    db.members.create_index([("key_hash", ASCENDING)])  # team members (phase 7 item 2)
    db.members.create_index([("ticket_hash", ASCENDING)], sparse=True)
    db.members.create_index([("ticket_hashes", ASCENDING)], sparse=True)  # the last installers downloaded
    db.members.create_index([("status", ASCENDING), ("created_at", ASCENDING)])
    # pipes to other factories (phase 7 10C); made here so the collection exists before a transaction writes it
    db.factory_inbox.create_index([("status", ASCENDING), ("flow", ASCENDING), ("inbox", ASCENDING), ("at", ASCENDING)])
    db.factory_inbox.create_index([("from.run", ASCENDING), ("from.gate", ASCENDING)])
    db.factory_inbox.create_index([("run_id", ASCENDING), ("inbox", ASCENDING)])
    db.factory_inbox.create_index([("path_saved.files", ASCENDING)], sparse=True)  # 🧭 a file of a saved way (item 255)
    db.factory_inbox.create_index([("from.flow", ASCENDING), ("from.gate", ASCENDING), ("status", ASCENDING)])  # 🗂 item 256
    # 🛢 ถังจำ, the memory gate's buckets (phase 7 item 43)
    from .memory import ensure as memory_ensure
    memory_ensure(db)


def connect(uri: str | None = None, db_name: str | None = None) -> Database:
    uri = uri or MONGO_URI
    ensure_local_mongo(uri)
    # Initialise the replica set with a throw-away client. Connections opened before the node became
    # primary were handshaken without session support and would stay in the pool, failing transactions
    # at random later ("Sessions are not supported by this MongoDB deployment").
    setup = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        ensure_replica_set(setup, uri)
    finally:
        setup.close()
    client = MongoClient(uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    if _ours(uri):  # a MongoDB started before CACHE_GB was set takes it now, without a restart
        try:
            client.admin.command("setParameter", 1, wiredTigerEngineRuntimeConfig=f"cache_size={int(CACHE_GB * 1024)}M")
        except Exception as e:  # noqa: BLE001 - it still works with its own cache size
            print(f"[anvil] MongoDB cache size: {e}", flush=True)
    from .store import guarded, migrate
    db = guarded(client[db_name or DB_NAME])  # refuses runs, jobs, packets … (they live in each factory's database)
    ensure_indexes(db)
    migrate(db)  # once, from before every factory had its own database (phase 7 10D)
    from .store import move_memory_hits
    move_memory_hits(db)  # 🛢 memory hits from the central database to their factories' (phase 7 item 145)
    return db
