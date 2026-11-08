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
    db.jobs.create_index([("status", ASCENDING), ("created_at", ASCENDING)])
    db.jobs.create_index([("status", ASCENDING), ("lease.expires_at", ASCENDING)])
    db.jobs.create_index([("run_id", ASCENDING), ("box", ASCENDING), ("status", ASCENDING)])
    db.packets.create_index([("run_id", ASCENDING), ("sink", ASCENDING)])
    db.packets.create_index([("run_id", ASCENDING), ("dropped", ASCENDING)])
    db.join_buffers.create_index([("run_id", ASCENDING)])
    db.workers.create_index([("key_hash", ASCENDING)], unique=True)
    db.flow_versions.create_index([("name", ASCENDING), ("created_at", ASCENDING)])
    db.packets.create_index([("run_id", ASCENDING), ("drop_reason", ASCENDING)])
    db.gate_held.create_index([("run_id", ASCENDING), ("kind", ASCENDING), ("trace", ASCENDING)])
    db.gate_held.create_index([("gate", ASCENDING), ("traces", ASCENDING)])
    db.gate_held.create_index([("runs", ASCENDING)])
    db.gate_held.create_index([("kind", ASCENDING), ("flow", ASCENDING), ("gate", ASCENDING)])
    db.gate_timers.create_index([("due_at", ASCENDING)])
    db.gate_timers.create_index([("run_id", ASCENDING), ("gate", ASCENDING), ("trace", ASCENDING)])
    db.flow_schedules.create_index([("active", ASCENDING)])
    db.jobs.create_index([("run_id", ASCENDING), ("trace", ASCENDING), ("status", ASCENDING)])
    db.jobs.create_index([("run_id", ASCENDING), ("status", ASCENDING), ("finished_at", ASCENDING)])  # live picture
    db.jobs.create_index([("status", ASCENDING), ("lease.worker", ASCENDING)])
    db.runs.create_index([("series.until", ASCENDING)], sparse=True)
    db.run_presets.create_index([("flow", ASCENDING)])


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
    return db
