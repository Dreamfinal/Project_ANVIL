"""MongoDB connection for ANVIL: single-node replica set (needed for transactions) + indexes."""

from __future__ import annotations

import os
import time
from urllib.parse import urlparse

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import OperationFailure

MONGO_URI = os.environ.get("ANVIL_MONGO_URI", "mongodb://127.0.0.1:27027/?directConnection=true")
DB_NAME = os.environ.get("ANVIL_DB", "anvil")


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
    # 🛢 ถังจำ, the memory gate's buckets (phase 7 item 43)
    from .memory import ensure as memory_ensure
    memory_ensure(db)


def connect(uri: str | None = None, db_name: str | None = None) -> Database:
    uri = uri or MONGO_URI
    # Initialise the replica set with a throw-away client. Connections opened before the node became
    # primary were handshaken without session support and would stay in the pool, failing transactions
    # at random later ("Sessions are not supported by this MongoDB deployment").
    setup = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        ensure_replica_set(setup, uri)
    finally:
        setup.close()
    client = MongoClient(uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    db = client[db_name or DB_NAME]
    ensure_indexes(db)
    from .store import migrate
    migrate(db)  # once, from before every factory had its own database (phase 7 10D)
    return db
