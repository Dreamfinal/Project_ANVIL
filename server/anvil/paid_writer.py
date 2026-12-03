"""Server-only OpenAI writer for an explicitly enabled, published 6.2 flow."""
import hashlib
import http.client
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import blobs, queue
from .secretbox import store_get

MODEL = "gpt-6.2-sol"
FLOW = "นักข่าว Sol API"
BOX = "s5_2"
MAX_OUTPUT = 10_000
# Standard short-context USD in billionths. Reserve the most expensive cache
# retention for every possible input token, including request framing.
RESERVE = 272_000 * 5_000 + MAX_OUTPUT * 10_000
MAX_REQUEST_BYTES = 250_000
KEY_FILE = "openai-writer-key.json"


class WriterError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


class Rejected(WriterError):
    """Provider explicitly declined inference. A later owner action may retry this request."""


@contextmanager
def ledger(directory):
    """Keep the paid-call ledger with the server policy: restoring a factory backup must
    not roll back a charge or erase the evidence that an upstream request already started."""
    with closing(sqlite3.connect(directory / "openai-writer.sqlite", timeout=15)) as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE IF NOT EXISTS policy (
                id INTEGER PRIMARY KEY CHECK(id=1), usd INTEGER NOT NULL DEFAULT 0,
                version TEXT NOT NULL DEFAULT '', project TEXT NOT NULL DEFAULT '');
            INSERT OR IGNORE INTO policy(id) VALUES(1);
            CREATE TABLE IF NOT EXISTS calls (
                digest TEXT PRIMARY KEY, job TEXT NOT NULL, run TEXT NOT NULL, model TEXT NOT NULL,
                started TEXT NOT NULL, state TEXT NOT NULL, amount INTEGER NOT NULL,
                receipt TEXT, usage TEXT, answer TEXT);
        """)
        if "project" not in {row["name"] for row in db.execute("PRAGMA table_info(policy)")}:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if "project" not in {row["name"] for row in db.execute("PRAGMA table_info(policy)")}:
                    db.execute("ALTER TABLE policy ADD COLUMN project TEXT NOT NULL DEFAULT ''")
        # 🔌 ส่ง API boxes (chatbox.py, phase 7 item 250) keep their calls in this same book, so one monthly budget
        # covers every paid call: which factory and box asked, and for which story
        if "box" not in {row["name"] for row in db.execute("PRAGMA table_info(calls)")}:
            with db:
                db.execute("BEGIN IMMEDIATE")
                if "box" not in {row["name"] for row in db.execute("PRAGMA table_info(calls)")}:
                    for col in ("flow", "box", "story"):
                        db.execute(f"ALTER TABLE calls ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
        db.execute("CREATE TABLE IF NOT EXISTS api_boxes (flow TEXT NOT NULL, box TEXT NOT NULL, by TEXT NOT NULL,"
                   " at TEXT NOT NULL, PRIMARY KEY(flow, box))")
        yield db


def usage_report(directory):
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    with ledger(directory) as db:
        policy = db.execute("SELECT usd,version FROM policy").fetchone()
        total, reserved = db.execute(
            "SELECT COALESCE(SUM(CASE WHEN state<>'reserved' AND substr(started,1,7)=? THEN amount END),0),"
            "COALESCE(SUM(CASE WHEN state='reserved' THEN amount END),0) FROM calls", (month,)
        ).fetchone()
        recent = []
        for row in db.execute("SELECT job,run,model,started,state,amount,receipt,usage FROM calls ORDER BY started DESC LIMIT 100"):
            item = dict(row)
            item["reserved_usd" if item["state"] == "reserved" else "cost_usd"] = item.pop("amount") / 1_000_000_000
            item["usage"] = json.loads(item["usage"]) if item["usage"] else None
            recent.append(item)
        return {"month_utc": month, "budget_usd": policy["usd"], "enabled_version": policy["version"],
                "cost_usd": total / 1_000_000_000, "reserved_usd": reserved / 1_000_000_000, "recent": recent}


def source(db, job_id, worker, token, version):
    lease = queue._owned_filter(job_id, worker, token)
    job = db.jobs.find_one({**lease, "box": BOX})
    if not job or job.get("member"):
        raise WriterError(403, "งานนี้ไม่มีสิทธิ์ใช้คีย์ของโรงงาน")
    if version != job["version_id"]:
        # The editor publishes a fresh version id on Run even for an unchanged graph.
        fields = {"_id": 0, "flow": 1, "compiled": 1}
        approved = db.flow_versions.find_one({"_id": version}, fields)
        actual = db.flow_versions.find_one({"_id": job["version_id"]}, fields)
        if not approved or approved != actual:
            raise WriterError(403, "ผังรุ่นนี้ต่างจากรุ่นที่เจ้าของอนุญาต")
    run = db.runs.find_one({"_id": job["run_id"], "version_id": job["version_id"]})
    if not run or run.get("held") or run.get("cancelled") or run.get("member"):
        raise WriterError(403, "รอบนี้ไม่มีสิทธิ์ส่งงานเขียน")
    ids = job["inputs"].get("in", [])
    packet = db.packets.find_one({"_id": ids[0], "run_id": job["run_id"],
                                  "origin.box": "prepare", "origin.port": "out"}) if len(ids) == 1 else None
    if not packet:
        raise WriterError(422, "ไม่พบใบงานจากกล่องเตรียมโจทย์ในรอบนี้")
    values = {}
    for name in ("writer-prompt.txt", "schema.json"):
        refs = [i for i in packet["items"] if i["name"] == name]
        if len(refs) != 1:
            raise WriterError(422, "ใบงานต้องมีไฟล์ " + name + " หนึ่งไฟล์")
        stream = blobs.stream(db, refs[0]["sha256"])
        with closing(stream):
            if stream.length > MAX_REQUEST_BYTES:
                raise WriterError(422, "ไฟล์ในใบงานใหญ่เกินขนาดที่อนุญาต")
            try:
                values[name] = stream.read().decode("utf-8-sig")
            except UnicodeDecodeError:
                raise WriterError(422, "ใบงานต้องเป็นข้อความ UTF-8") from None
    try:
        schema = json.loads(values["schema.json"])
    except ValueError:
        raise WriterError(422, "แบบฟอร์มข่าวไม่ใช่ JSON ที่ถูกต้อง") from None
    if not isinstance(schema, dict) or schema.get("type") != "object" or not values["writer-prompt.txt"].strip():
        raise WriterError(422, "ใบงานขาดโจทย์หรือแบบฟอร์มข่าว")
    return job["run_id"], values["writer-prompt.txt"], schema


def post(key, wire, project):
    client = http.client.HTTPSConnection("api.openai.com", timeout=480)
    try:
        client.request("POST", "/v1/responses", body=wire,
                       headers={"Authorization": "Bearer " + key, "OpenAI-Project": project,
                                "Content-Type": "application/json"})
        response = client.getresponse()
        if response.status in (401, 403, 429):
            raise Rejected(502, f"OpenAI ปฏิเสธคำขอ HTTP {response.status} กรุณาตรวจสิทธิ์หรือโควตา")
        if response.status != 200:
            raise WriterError(502, f"OpenAI ตอบ HTTP {response.status} เก็บรายการไว้ตรวจยอดก่อนส่งใหม่")
        return json.loads(response.read())
    finally:
        client.close()


def charge(usage):
    detail = usage["input_tokens_details"]
    cached = detail["cached_tokens"]
    written = detail.get("cache_write_tokens", 0)
    long_write = detail.get("cache_write_tokens_details", {}).get("ttl_12h_tokens", written)
    fresh = usage["input_tokens"] - cached - written
    counts = (fresh, cached, written - long_write, long_write, usage["output_tokens"])
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("จำนวนโทเคนไม่ถูกต้อง")
    return sum(n * rate for n, rate in zip(counts, (2000, 100, 2500, 5000, 10000)))


def write(directory: Path, factory_db, job_id, worker, token):
    with ledger(directory) as db:
        version, project = db.execute("SELECT version,project FROM policy").fetchone()
        if not version or not project:
            raise WriterError(403, "ยังไม่ได้เปิดใช้นักเขียน API")
        run, prompt, schema = source(factory_db, job_id, worker, token, version)
        payload = {"model": MODEL, "reasoning": {"mode": "standard", "effort": "medium"},
                   "input": prompt, "service_tier": "default", "max_output_tokens": MAX_OUTPUT,
                   "store": False, "text": {"format": {"type": "json_schema", "strict": True,
                                                       "name": "news", "schema": schema}}}
        wire = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        if len(wire) > MAX_REQUEST_BYTES:
            raise WriterError(422, "โจทย์เกินขนาดที่ใช้จองวงเงิน")
        digest = hashlib.sha256(wire).hexdigest()
        stamp = datetime.now(timezone.utc).isoformat()
        with db:
            db.execute("BEGIN IMMEDIATE")
            policy = db.execute("SELECT * FROM policy").fetchone()
            if (version, project) != (policy["version"], policy["project"]):
                raise WriterError(403, "สิทธิ์ของผังเปลี่ยนแล้ว")
            if not factory_db.jobs.find_one(queue._owned_filter(job_id, worker, token), {"_id": 1}):
                raise WriterError(403, "ใบจองงานหมดอายุ")
            prior = db.execute("SELECT state,answer FROM calls WHERE digest=?", (digest,)).fetchone()
            if prior:
                if prior["state"] == "done":
                    return json.loads(prior["answer"])
                raise WriterError(409, "โจทย์นี้เคยเริ่มแล้ว กรุณาตรวจรายการเดิม")
            used = db.execute("SELECT COALESCE(SUM(amount),0) FROM calls WHERE substr(started,1,7)=? OR state='reserved'",
                              (stamp[:7],)).fetchone()[0]
            if used + RESERVE > policy["usd"] * 1_000_000_000:
                raise WriterError(409, "วงเงินเดือนนี้เหลือไม่พอสำหรับงานนี้")
            key = store_get(directory / KEY_FILE, "writer")
            if not key:
                raise WriterError(409, "ยังไม่ได้ใส่คีย์ฝั่ง Server")
            db.execute("INSERT INTO calls(digest,job,run,model,started,state,amount) VALUES(?,?,?,?,?,'reserved',?)",
                       (digest, job_id, run, MODEL, stamp, RESERVE))
        # A crash or an ambiguous network failure keeps the reservation, even across restart.
        try:
            response = post(key, wire, project)
            usage = response["usage"]
            if response["model"] != MODEL or response.get("service_tier") != "default":
                raise ValueError("รุ่นหรือราคาที่ตอบกลับต่างจากที่คาด")
            amount = charge(usage)
            answer = None
            if response.get("status") == "completed":
                text = "".join(i["text"] for msg in response["output"] for i in msg.get("content", [])
                               if i["type"] == "output_text")
                try:
                    result = json.loads(text)
                    if isinstance(result, dict):
                        answer = text
                except ValueError:
                    pass
            with db:
                db.execute("UPDATE calls SET state=?,amount=?,receipt=?,usage=?,answer=? WHERE digest=?",
                           ("done" if answer else "incomplete", amount, response["id"],
                            json.dumps(usage), answer, digest))
        except Rejected:
            with db:
                db.execute("UPDATE calls SET state='rejected',amount=0 WHERE digest=?", (digest,))
            raise
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            raise WriterError(502, "ยังยืนยันผลจาก OpenAI ไม่ได้ เก็บวงเงินและพักการส่งซ้ำ") from None
        if answer is None:
            raise WriterError(502, "OpenAI ส่งแบบฟอร์มไม่ครบ เก็บยอดตามใบรับแล้ว")
        return result
