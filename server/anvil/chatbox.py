"""🔌 ส่ง API, 📋 รวมโจทย์ and the 📝 วางคำตอบ gate (phase 7 item 250).

Owner 2 Dec 2026: "เฝ้า 3 ส่งอะไรมา เอามาบวกกับ prompt ที่ทีมจะใส่ แล้วยิงขึ้น api" · then "กล่องอะ มันควรเป็นกล่องแบบเดิม
ป่าว ทีมจะได้ไม่งง … เราก็เพิ่มอีกเกตนึง เกตที่เอาไว้แปะ prompt จากมนุษย์" · "พอได้คำตอบจาก gpt ก็จะเอาคำตอบจาก gpt มาใส่
เกทแปะ prompt แล้วไหลต่อไป แต่ถ้าเป็นกล่อง api ก็จะต่อท่อไหลต่อแทนเกต prompt ไปเลย".

    news ──────┬─► [📋 รวมโจทย์] ─► [📝 วางคำตอบ] ─► …   the team's prompt sits in a 📝 โจทย์ทีม gate (compile.PASTE_MODES)
 [📝 โจทย์ทีม] ┤                                         piped into both boxes; nothing flows on that pipe, the box
               └─► [🔌 ส่ง API] ─────────────────► …    reads the gate's text for every story (prompt())

- api: the Server asks the AI company itself (a worker only asks the Server, the key never leaves it). Money: the paid
  book (ledger()) and its one monthly budget, both set on the Server with chat_api_admin.py; the owner allows each box (allow()); only runs of the
  owner and of a 🛡 แอดมิน may spend (owner 2 Dec 2026: "ให้เฉพาะฉัน(เครื่องนี้) และคนที่เป็น admin เท่านั้น").
- combine: no machine takes the job (by_server, queue._may_take); the Server packs the gate's text and every file
  the box received, byte for byte, into one zip โจทย์/<story>.zip (combine_due, from gates.tick) and it goes on.
  A script, not an AI (owner 2 Dec 2026: "ใช้สคิปทำเลย เพราะอยากให้เป็น word by word ถ้าใช้ ai เดี๋ยวมันย่อคำอีก").
- the gate's example files (owner 2 Dec 2026: "ทีมอยากได้แบบ แนบ prompt+ตัวอย่างไปด้วย"): in the zip as ตัวอย่าง/<name>
  as they are; to the API the text ones (md, txt, the text read out of a PDF) after the prompt (team_examples).
- 📝 วางคำตอบ: a story waits in its run (gate_held, kind "paste") until a person downloads its zip (paste_zip), drops
  it in the AI's chat page and pastes the answer (paste_answer); the answer leaves by "out".

An answer goes on as one piece, the same story: <story>/บทความ/<story>.md (what เฝ้า 5 reads, w5_desk.the_article).
"""
import hashlib
import http.client
import io
import json
import re
import secrets
import sqlite3
import zipfile
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import blobs, queue as q
from .compile import CHAT_MODELS as MODELS, EXAMPLES_DIR, example_refs
from .secretbox import store_get
from .stock import ALL, _Every, _log as stock_log

TEXT_EXT = (".md", ".txt", ".json", ".csv", ".tsv", ".html", ".htm", ".xml", ".yaml", ".yml")
FILE_MAX = 400_000  # bytes of one received file that still goes into the prompt
PROMPT_MAX = 700_000  # bytes of the whole prompt (chat-latest takes 272,000 tokens; Thai is 1 token per 2-3 bytes)
MAX_OUTPUT = 16_000  # tokens of the answer (a Thai article is 3,000-6,000)
ANSWER_MAX = 400_000  # characters a person may paste back
ANSWER_DIR = "บทความ"
PROMPT_DIR = "โจทย์"
PROMPT_NAME = "โจทย์.md"  # the team's prompt inside the zip, first
ZIP_MAX = 100_000_000  # bytes of everything one zip holds (ChatGPT takes files up to 512 MB)
ASK_LINE = (f"ทำตามไฟล์ {PROMPT_NAME} ในไฟล์ zip นี้ทุกข้อ ดูแบบจากโฟลเดอร์ {EXAMPLES_DIR} (ถ้ามี) "
            "ใช้ไฟล์อื่นใน zip เป็นหลักฐาน")  # what a person types with the zip (the editor's ChatBox.ASK_LINE)
STORY_RE = re.compile(r"[A-Za-z0-9._-]{1,80}")
THB_PER_USD = 34.0  # for the 💰 sign only ("≈ บาท"); the bill is in USD
TIMEOUT = 480  # s the Server waits for the AI company (the worker waits 510 for the Server)


# The key and the book kept the names they had under the old Sol API writer (removed 3 Dec 2026, owner: "ลบทิ้งไปเลย
# เขียนใหม่เอาได้"): the files on the Server are these, with this month's spending in them.
KEY_FILE = "openai-writer-key.json"
LEDGER_FILE = "openai-writer.sqlite"


class SendError(Exception):
    """Asking the AI company failed before a clear answer."""
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


class Rejected(SendError):
    """The AI company declined before answering (401, 403, 429): nothing spent; chat_api_admin.py retry-rejected
    lets the same job ask again."""


@contextmanager
def ledger(directory: Path):
    """The book of every paid call and the one monthly budget, on the Server's disk (not in Mongo): restoring a
    factory backup must not roll back a charge or erase the evidence that a request already started."""
    with closing(sqlite3.connect(directory / LEDGER_FILE, timeout=15)) as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE IF NOT EXISTS policy (
                id INTEGER PRIMARY KEY CHECK(id=1), usd INTEGER NOT NULL DEFAULT 0,
                version TEXT NOT NULL DEFAULT '', project TEXT NOT NULL DEFAULT '');
            INSERT OR IGNORE INTO policy(id) VALUES(1);
            CREATE TABLE IF NOT EXISTS calls (
                digest TEXT PRIMARY KEY, job TEXT NOT NULL, run TEXT NOT NULL, model TEXT NOT NULL,
                started TEXT NOT NULL, state TEXT NOT NULL, amount INTEGER NOT NULL,
                receipt TEXT, usage TEXT, answer TEXT,
                flow TEXT NOT NULL DEFAULT '', box TEXT NOT NULL DEFAULT '', story TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS api_boxes (flow TEXT NOT NULL, box TEXT NOT NULL, by TEXT NOT NULL,
                at TEXT NOT NULL, PRIMARY KEY(flow, box));
        """)
        yield db


class ChatError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(message)


def _compiled(f, job: dict[str, Any]) -> dict[str, Any]:
    return q._version(f, job["version_id"])["compiled"]


def _spec(f, job: dict[str, Any]) -> dict[str, Any]:
    return _compiled(f, job)["boxes"].get(job["box"]) or {}


def _packets(f, job: dict[str, Any]) -> list[dict[str, Any]]:
    ids = [pid for ids in job["inputs"].values() for pid in ids]
    found = {p["_id"]: p for p in f.packets.find({"_id": {"$in": ids}})}
    return [found[i] for i in ids if i in found]


def story_of(pkts: list[dict[str, Any]], trace: str) -> str:
    """The story's code: the folder name the piece came in (เฝ้า 3 sends {"folder": "12860144"}), else the trace's end."""
    for p in pkts:
        d = p.get("data") if isinstance(p.get("data"), dict) else {}
        v = d.get("folder")
        if isinstance(v, str) and STORY_RE.fullmatch(v):
            return v
    return (trace or "story")[-12:]


def _texts(f, pkts: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """(every text file of these pieces as "=== ไฟล์: name ===" + its text, what was left out and why)."""
    parts, left = [], []
    for p in pkts:
        for it in p.get("items") or []:
            name = str(it.get("name") or "")
            if not name.lower().endswith(TEXT_EXT):
                left.append(f"{name} (ไม่ใช่ไฟล์ข้อความ)")
                continue
            if int(it.get("size") or 0) > FILE_MAX:
                left.append(f"{name} (ใหญ่เกิน {FILE_MAX // 1000} KB)")
                continue
            try:
                text = blobs.read(f, it["sha256"]).decode("utf-8-sig")
            except blobs.Missing:
                raise ChatError(409, f"ไม่พบไฟล์ {name} ในคลังแล้ว") from None
            except UnicodeDecodeError:
                left.append(f"{name} (อ่านเป็นข้อความ UTF-8 ไม่ได้)")
                continue
            parts.append(f"=== ไฟล์: {name} ===\n{text.strip()}\n")
    return parts, left


def prompt(f, job: dict[str, Any]) -> tuple[str, str]:
    """(the text that goes to the AI, the story's code): the 📝 โจทย์ทีม gate's text, then every received text file
    with its name."""
    team = team_text(f, job).strip()
    pkts = _packets(f, job)
    parts, left = _texts(f, pkts)
    if not parts:
        raise ChatError(422, "ของที่กล่องได้รับไม่มีไฟล์ข้อความให้ส่งไปกับโจทย์")
    text = team
    shown, unsent = _example_texts(f, team_examples(f, job))
    if shown:
        text += f"\n\n---\n\n# ตัวอย่าง ({len(shown)} ไฟล์)\n\n" + "\n".join(shown)
    if unsent:
        text += "\n(ตัวอย่างที่ส่งทาง API ไม่ได้: " + " · ".join(unsent) + ")\n"
    text += f"\n\n---\n\n# ของที่ได้รับ ({len(parts)} ไฟล์)\n\n" + "\n".join(parts)
    if left:
        text += "\n(ไฟล์ที่ไม่ได้แนบ: " + " · ".join(left) + ")\n"
    if len(text.encode("utf-8")) > PROMPT_MAX:
        raise ChatError(422, f"โจทย์รวมของที่ได้รับยาว {len(text.encode('utf-8')) // 1000:,} KB เกิน {PROMPT_MAX // 1000} KB "
                             "ที่ส่งได้ · ตัดไฟล์ที่ไม่ต้องใช้ก่อนเข้ากล่องนี้")
    return text, story_of(pkts, job.get("trace") or "")


def answer_file(story: str, text: str) -> tuple[str, str]:
    """(file name in the piece, its text): the answer as บทความ/<story>.md with its code line, so เฝ้า 5 knows the story."""
    body = text.strip()
    if not re.search(r"^\*\*รหัสข่าว:\*\*", body, re.M):
        body = f"**รหัสข่าว:** {story}\n\n{body}"
    return f"{ANSWER_DIR}/{story}.md", body + "\n"


def answer_port(spec: dict[str, Any]) -> str:
    """The way the answer leaves: the box's first output that is not its ⚠ broken-work way."""
    for p in spec.get("outputs") or []:
        if p["id"] != spec.get("on_fail"):
            return p["id"]
    raise ChatError(422, "กล่องนี้ไม่มีช่องออกสำหรับคำตอบ")


# ---- 🔌 ส่ง API ----------------------------------------------------------------------------------------------------

def may_spend(central, run: dict[str, Any]) -> None:
    """Only the owner's runs and a 🛡 แอดมิน's (still one now) spend money. The person is what counts, not the button:
    an admin's plain ▶ (on their own machine, run["member"]) spends as their 🛡 run on machines picked (run["admin"])
    does (owner 4 Dec 2026: "ถ้าจะทำให้ admin รันได้ โดยที่เราไม่ต้องให้ key" · the key never leaves the Server)."""
    who = run.get("admin") or run.get("member")
    if not who:
        return
    from .members import may
    m = central.members.find_one({"_id": who}, {"status": 1, "role": 1})
    if not m or m.get("status") != "approved" or not may(m.get("role"), "admin"):
        raise ChatError(403, "กล่องนี้ใช้เงินจริง รันได้เฉพาะเจ้าของและแอดมิน · ผู้สั่งรอบนี้ไม่ได้เป็นแอดมิน ไม่ได้ส่งไป")


def allowed(directory: Path, flow: str, box: str) -> bool:
    with ledger(directory) as db:
        return bool(db.execute("SELECT 1 FROM api_boxes WHERE flow=? AND box=?", (flow, box)).fetchone())


def allow(directory: Path, flow: str, box: str, on: bool, by: str) -> dict[str, Any]:
    """The owner allows (or stops) one 🔌 box spending money; the box is the factory's box id."""
    with ledger(directory) as db, db:
        if on:
            db.execute("INSERT OR REPLACE INTO api_boxes(flow,box,by,at) VALUES(?,?,?,?)",
                       (flow, box, by, datetime.now(timezone.utc).isoformat()))
        else:
            db.execute("DELETE FROM api_boxes WHERE flow=? AND box=?", (flow, box))
    return {"box": box, "allowed": on}


def post(provider: str, key: str, wire: bytes, project: str) -> dict[str, Any]:
    """One Chat Completions call (the Responses API answered HTTP 500 twice for chat-latest on 23 Nov 2026)."""
    if provider != "openai":
        raise SendError(422, f"ยังไม่รองรับ {provider}")
    client = http.client.HTTPSConnection("api.openai.com", timeout=TIMEOUT)
    try:
        client.request("POST", "/v1/chat/completions", body=wire,
                       headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                **({"OpenAI-Project": project} if project else {})})
        response = client.getresponse()
        if response.status in (401, 403, 429):
            raise Rejected(502, f"OpenAI ปฏิเสธคำขอ HTTP {response.status} กรุณาตรวจคีย์ สิทธิ์ หรือโควตา")
        if response.status != 200:
            raise SendError(502, f"OpenAI ตอบ HTTP {response.status} เก็บรายการไว้ตรวจยอดก่อนส่งใหม่")
        return json.loads(response.read())
    finally:
        client.close()


def charge(price: tuple[int, int, int], usage: dict[str, Any]) -> int:
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    counts = (usage["prompt_tokens"] - cached, cached, usage["completion_tokens"])
    if any(type(n) is not int or n < 0 for n in counts):
        raise ValueError("จำนวนโทเคนไม่ถูกต้อง")
    return sum(n * rate for n, rate in zip(counts, price))


def api_answer(directory: Path, central, job_id: str, worker: dict[str, Any], token: str) -> dict[str, Any]:
    """What a worker gets for a 🔌 job it holds: {port, folder, files: [{name, text}]}. The Server asks the AI."""
    f = q.on_job(central, job_id)
    job = f.jobs.find_one(q._owned_filter(job_id, worker, token))
    if not job:
        raise ChatError(403, "ใบจองงานหมดอายุ หรือไม่ใช่งานของเครื่องนี้")
    spec = _spec(f, job)
    ex = spec.get("executor") or {}
    if ex.get("type") != "api":
        raise ChatError(403, "งานนี้ไม่ใช่กล่อง 🔌 ส่ง API")
    run = f.runs.find_one({"_id": job["run_id"]}) or {}
    if run.get("held") or run.get("cancelled"):
        raise ChatError(409, "รอบนี้หยุดหรือยกเลิกแล้ว ไม่ได้ส่งไป")
    may_spend(central, run)
    if not allowed(directory, f.flow, job["box"]):
        raise ChatError(403, "เจ้าของยังไม่ได้อนุญาตให้กล่องนี้ใช้เงิน (กด 💰 อนุญาต ที่กล่องบนจอเจ้าของ)")
    provider, model = ex.get("provider"), ex.get("model")
    price = MODELS.get(provider, {}).get(model)
    if not price:
        raise ChatError(422, f"ไม่รู้จักโมเดล {provider} · {model}")
    text, story = prompt(f, job)
    port = answer_port(spec)
    payload = {"model": model, "messages": [{"role": "user", "content": text}], "store": False,
               "max_completion_tokens": MAX_OUTPUT}
    wire = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    # one job asks once: its next try gets the answer already paid for · a new run of the same story asks again
    digest = hashlib.sha256(job_id.encode() + b"\n" + wire).hexdigest()
    reserve = len(wire) * price[0] + MAX_OUTPUT * price[2]  # every byte at most one token
    stamp = datetime.now(timezone.utc).isoformat()
    with ledger(directory) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            policy = db.execute("SELECT * FROM policy").fetchone()
            prior = db.execute("SELECT state,answer FROM calls WHERE digest=?", (digest,)).fetchone()
            if prior:
                if prior["state"] == "done":
                    return {**_files(port, story, prior["answer"]), "tokens": 0}
                raise ChatError(409, "คำขอนี้เคยส่งไปแล้วแต่ยังไม่ได้คำตอบ เก็บไว้ตรวจยอดก่อน ไม่ส่งซ้ำ")
            if not policy["usd"]:
                raise ChatError(409, "ยังไม่ได้ตั้งงบรายเดือนบน Server")
            used = db.execute("SELECT COALESCE(SUM(amount),0) FROM calls WHERE substr(started,1,7)=? OR state='reserved'",
                              (stamp[:7],)).fetchone()[0]
            if used + reserve > policy["usd"] * 1_000_000_000:
                raise ChatError(409, f"งบเดือนนี้ (${policy['usd']}) เหลือไม่พอสำหรับข่าวนี้")
            key = store_get(directory / KEY_FILE, "writer")
            if not key:
                raise ChatError(409, "ยังไม่ได้ใส่คีย์ OpenAI บน Server")
            db.execute("INSERT INTO calls(digest,job,run,model,started,state,amount,flow,box,story)"
                       " VALUES(?,?,?,?,?,'reserved',?,?,?,?)",
                       (digest, job_id, job["run_id"], model, stamp, reserve, f.flow, job["box"], story))
        # a crash or a network failure with no clear answer keeps the reservation, even across a restart
        try:
            response = post(provider, key, wire, policy["project"])
            usage = response["usage"]
            amount = charge(price, usage)
            choice = (response.get("choices") or [{}])[0]
            answer = (choice.get("message") or {}).get("content")
            done = isinstance(answer, str) and answer.strip() and choice.get("finish_reason") == "stop"
            with db:
                db.execute("UPDATE calls SET state=?,amount=?,receipt=?,usage=?,answer=?,model=? WHERE digest=?",
                           ("done" if done else "incomplete", amount, response.get("id"), json.dumps(usage),
                            answer if done else None, str(response.get("model") or model), digest))
        except Rejected as e:
            with db:
                db.execute("UPDATE calls SET state='rejected',amount=0 WHERE digest=?", (digest,))
            raise ChatError(502, str(e)) from None
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, IndexError, SendError):
            raise ChatError(502, "ยังยืนยันผลจาก OpenAI ไม่ได้ เก็บวงเงินไว้และไม่ส่งซ้ำ ให้เจ้าของตรวจยอดก่อน") from None
    if not done:
        why = "ยาวเกิน" if choice.get("finish_reason") == "length" else "ไม่ครบ"
        raise ChatError(502, f"OpenAI ตอบ{why} ({choice.get('finish_reason')}) จดค่าใช้จ่ายตามใบเสร็จแล้ว")
    return {**_files(port, story, answer), "tokens": usage.get("total_tokens")}


def _files(port: str, story: str, answer: str) -> dict[str, Any]:
    name, text = answer_file(story, answer)
    return {"port": port, "folder": story, "files": [{"name": name, "text": text}]}


def usage(directory: Path, flow: str) -> dict[str, Any]:
    """💰 of a factory: this month's spending of each 🔌 box, the month's total of every paid call, the budget."""
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    with ledger(directory) as db:
        budget = db.execute("SELECT usd FROM policy").fetchone()["usd"]
        total = db.execute("SELECT COALESCE(SUM(amount),0) FROM calls WHERE substr(started,1,7)=? OR state='reserved'",
                           (month,)).fetchone()[0]
        boxes: dict[str, dict[str, Any]] = {b: {"usd": 0.0, "calls": 0, "stories": 0, "allowed": True}
                                           for (b,) in db.execute("SELECT box FROM api_boxes WHERE flow=?", (flow,))}
        for row in db.execute("SELECT box, COALESCE(SUM(amount),0) AS amount, COUNT(*) AS calls,"
                              " COUNT(DISTINCT story) AS stories FROM calls WHERE flow=? AND substr(started,1,7)=?"
                              " GROUP BY box", (flow, month)):
            boxes.setdefault(row["box"], {"allowed": False}).update(
                usd=row["amount"] / 1e9, calls=row["calls"], stories=row["stories"])
        recent = []
        for row in db.execute("SELECT box,job,run,story,model,started,state,amount,usage FROM calls WHERE flow=?"
                              " ORDER BY started DESC LIMIT 100", (flow,)):
            u = json.loads(row["usage"]) if row["usage"] else {}
            recent.append({"box": row["box"], "job": row["job"], "run": row["run"], "story": row["story"],
                           "model": row["model"], "at": row["started"], "state": row["state"], "usd": row["amount"] / 1e9,
                           "tokens_in": u.get("prompt_tokens"), "tokens_out": u.get("completion_tokens")})
    return {"month": month, "budget_usd": budget, "month_usd": total / 1e9, "thb_per_usd": THB_PER_USD,
            "boxes": boxes, "recent": recent}


# ---- 📋 รวมโจทย์ ---------------------------------------------------------------------------------------------------

def _server_claim(f, job: dict[str, Any], who: str) -> tuple[dict[str, Any], str] | None:
    """Hold a job no machine takes, as a machine would (None = someone else got it first)."""
    token = secrets.token_urlsafe(32)
    t = q.now()
    lease = {"worker": who, "token_hash": q.sha(token), "expires_at": t + timedelta(minutes=10), "claimed_at": t}
    if not f.jobs.find_one_and_update({"_id": job["_id"], "status": "READY"},
                                      {"$set": {"status": "CLAIMED", "lease": lease, "updated_at": t}, "$inc": {"attempt": 1}}):
        return None
    if job.get("concurrency"):  # complete() / fail() give back the box's running count a claim took
        f.box_counters.update_one({"_id": q.box_counter(job)}, {"$inc": {"running": 1}}, upsert=True)
    return {"_id": who}, token


def _team_gate(f, job: dict[str, Any]) -> dict[str, Any]:
    """The settings of the 📝 โจทย์ทีม gate piped into this job's box, as the run's version has them."""
    compiled = _compiled(f, job)
    gate = (compiled.get("gates") or {}).get((compiled["boxes"].get(job["box"]) or {}).get("prompt_gate") or "") or {}
    return gate.get("config") or {}


def team_text(f, job: dict[str, Any]) -> str:
    """The 📝 โจทย์ทีม gate's text exactly as the team pasted it."""
    text = str(_team_gate(f, job).get("text") or "")
    if not text.strip():
        raise ChatError(422, "กล่องนี้ยังไม่มีโจทย์ของทีม (ต่อท่อจากเกต 📝 โจทย์ทีม)")
    return text


def team_examples(f, job: dict[str, Any]) -> list[dict[str, Any]]:
    """The 📝 โจทย์ทีม gate's example files as stored: each file, and the text read out of a PDF beside it
    (compile.example_refs); [] when the team attached none."""
    return example_refs(_team_gate(f, job).get("examples"))


def _example_texts(f, refs: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """(the text examples as "=== ตัวอย่าง: name ===" + text, the ones the API cannot take): md and txt, and a PDF by
    the text read out of it."""
    names = {str(r.get("name")) for r in refs}
    shown, unsent = [], []
    for r in refs:
        name = str(r.get("name") or "")
        low = name.lower()
        if low.endswith(".pdf"):
            if f"{name}.txt" not in names:
                unsent.append(f"{name} (ไม่มีข้อความที่อ่านออก)")
            continue
        if not low.endswith((".md", ".txt")):
            unsent.append(f"{name} (รูป)")
            continue
        try:
            body = blobs.read(f, r["sha256"]).decode("utf-8-sig", "replace")
        except blobs.Missing:
            raise ChatError(409, f"ไม่พบไฟล์ตัวอย่าง {name} ในคลังแล้ว") from None
        shown.append(f"=== ตัวอย่าง: {name} ===\n{body.strip()}\n")
    return shown, unsent


def team_head(f, job: dict[str, Any]) -> list[tuple[str, bytes]]:
    """What a 📋 zip starts with: โจทย์.md exactly as the team pasted it, then ตัวอย่าง/<name> for each example file."""
    head = [(PROMPT_NAME, team_text(f, job).encode("utf-8"))]
    for r in team_examples(f, job):
        try:
            head.append((f"{EXAMPLES_DIR}/{r['name']}", blobs.read(f, r["sha256"])))
        except blobs.Missing:
            raise ChatError(409, f"ไม่พบไฟล์ตัวอย่าง {r.get('name')} ในคลังแล้ว") from None
    return head


def make_zip(f, pkts: list[dict[str, Any]], head: list[tuple[str, bytes]] | None = None) -> bytes:
    """One zip: `head` (the team's prompt and examples) then every file of these pieces under its own name, byte for
    byte, nothing read or cut. The same files make the same zip (fixed dates)."""
    entries: list[tuple[str, bytes]] = list(head or [])
    total = sum(len(d) for _, d in entries)
    for p in pkts:
        for it in p.get("items") or []:
            name = str(it.get("name") or "").replace("\\", "/").lstrip("/") or "ไฟล์"
            try:
                data = blobs.read(f, it["sha256"])
            except blobs.Missing:
                raise ChatError(409, f"ไม่พบไฟล์ {name} ในคลังแล้ว") from None
            total += len(data)
            if total > ZIP_MAX:
                raise ChatError(422, f"ไฟล์ที่ได้รับรวมกันเกิน {ZIP_MAX // 1_000_000} MB · ตัดไฟล์ที่ไม่ต้องใช้ก่อนเข้ากล่องนี้")
            entries.append((name, data))
    if not entries:
        raise ChatError(422, "ไม่มีไฟล์ให้ใส่ zip")
    seen: set[str] = set()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            stem, dot, ext = name.rpartition(".") if "." in name.rsplit("/", 1)[-1] else (name, "", "")
            n, i = name, 1
            while n.lower() in seen:  # two pieces with a file of the same name: both go in
                i += 1
                n = f"{stem} ({i}){dot}{ext}"
            seen.add(n.lower())
            z.writestr(zipfile.ZipInfo(n, date_time=(2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def combine_one(f, job: dict[str, Any]) -> bool:
    """One 📋 job: the team's prompt and what came in as one zip, on as the same story; a story with nothing to pack
    fails at once."""
    held = _server_claim(f, job, "server:รวมโจทย์")
    if not held:
        return False
    worker, token = held
    try:
        pkts = _packets(f, job)
        story = story_of(pkts, job.get("trace") or "")
        if not any(p.get("items") for p in pkts):
            raise ChatError(422, "ของที่กล่องได้รับไม่มีไฟล์ให้รวมกับโจทย์")
        data = make_zip(f, pkts, team_head(f, job))
        port = answer_port(_spec(f, job))
    except ChatError as e:
        q.fail(f, worker, job["_id"], token, secrets.token_hex(8), str(e), retryable=False)
        return True
    ref = blobs.put(f, data)
    outputs = {port: [{"items": [{"name": f"{PROMPT_DIR}/{story}.zip", **ref}], "data": {"folder": story}}]}
    q.complete(f, worker, job["_id"], token, secrets.token_hex(8), outputs, metrics={"seconds": 0, "tokens": None})
    return True


def combine_due(central) -> int:
    """Every 📋 job waiting, in the factories that have work (gates.tick, every few seconds)."""
    from .store import busy_factories
    n = 0
    for f in busy_factories(central):
        for job in list(f.jobs.find({"by_server": True, "status": "READY"}).sort("created_at", 1).limit(50)):
            try:
                n += combine_one(f, job)
            except Exception as e:  # one story going wrong never stops the others
                print(f"[anvil] รวมโจทย์ {job['_id']}: {e!r}", flush=True)
    return n


# ---- 📝 วางคำตอบ ---------------------------------------------------------------------------------------------------

def paste_arrive(db, s, run: dict[str, Any], gid: str, pkt: dict[str, Any]) -> None:
    """A story reaches a 📝 วางคำตอบ gate: it waits here in its run (the run shows "รอ") for a person."""
    db.gate_held.insert_one({"_id": f"p:{pkt['_id']}", "run_id": run["_id"], "gate": gid, "kind": "paste",
                             "trace": pkt["trace"], "traces": [pkt["trace"]], "items": [pkt["_id"]],
                             "story": story_of([pkt], pkt["trace"]), "at": q.now()}, session=s)


def paste_waiting(f, gid: str) -> list[dict[str, Any]]:
    """The stories waiting at a 📝 วางคำตอบ gate, oldest first."""
    return [{"id": h["_id"], "run_id": h["run_id"], "story": h.get("story") or "", "since": h["at"].isoformat()}
            for h in f.gate_held.find({"gate": gid, "kind": "paste"}).sort("at", 1).limit(200)]


def paste_seen(f, gid: str) -> str:
    """Every story waiting at the gate as one short stamp (not only the 200 listed): the list the screen shows carries
    it and "🗑 ลบทั้งหมด" sends it back, so a story that came or went since is not thrown away unseen (as stock._seen)."""
    ids = sorted(str(h["_id"]) for h in f.gate_held.find({"gate": gid, "kind": "paste"}, {"_id": 1}))
    return hashlib.sha1("\n".join(ids).encode("utf-8")).hexdigest()[:16]


def _gone(f, held_id: str) -> ChatError:
    """Why a story is not waiting here (any more): thrown away by 🗑 ลบ (its piece is marked deleted), or otherwise."""
    pid = held_id[2:] if held_id.startswith("p:") else None
    if pid and f.packets.find_one({"_id": pid, "deleted": True}, {"_id": 1}):
        return ChatError(404, "ข่าวนี้ถูกลบออกจากเกตนี้แล้ว ส่งคำตอบไม่ได้ (ถ้ายังต้องการ ให้รันข่าวนี้ใหม่)")
    return ChatError(404, "ไม่พบข่าวนี้ที่เกตนี้แล้ว (มีคนวางคำตอบไปแล้ว ถูกลบ หรือรอบถูกยกเลิก)")


def _held(f, gid: str, held_id: str) -> dict[str, Any]:
    h = f.gate_held.find_one({"_id": held_id, "gate": gid, "kind": "paste"})
    if not h:
        raise _gone(f, held_id)
    return h


def paste_zip(f, gid: str, held_id: str) -> tuple[str, bytes]:
    """(file name, bytes) a person downloads: the 📋 box's zip as it is; a piece of other files, zipped as they are."""
    h = _held(f, gid, held_id)
    pkts = list(f.packets.find({"_id": {"$in": h["items"]}}))
    items = [it for p in pkts for it in p.get("items") or []]
    story = h.get("story") or "ข่าว"
    if len(items) == 1 and str(items[0].get("name") or "").lower().endswith(".zip"):
        try:
            return f"{story}.zip", blobs.read(f, items[0]["sha256"])
        except blobs.Missing:
            raise ChatError(409, "ไม่พบไฟล์ zip ของข่าวนี้ในคลังแล้ว") from None
    return f"{story}.zip", make_zip(f, pkts)


def paste_answer(f, gid: str, held_id: str, answer: str, by: str) -> dict[str, Any]:
    """A person's pasted answer leaves the gate by "out" as the same story; the piece that waited is used up."""
    if not answer.strip():
        raise ChatError(422, "ยังไม่ได้วางคำตอบ")
    if len(answer) > ANSWER_MAX:
        raise ChatError(422, f"คำตอบยาวเกิน {ANSWER_MAX:,} ตัวอักษร")
    h = _held(f, gid, held_id)
    story = h.get("story") or ""
    name, text = answer_file(story, answer)
    ref = blobs.put(f, text.encode("utf-8"))

    def txn(s):
        cur = f.gate_held.find_one_and_delete({"_id": held_id, "gate": gid, "kind": "paste"}, session=s)
        if not cur:  # answered or thrown away (🗑 ลบ, item 252) while this answer was on its way
            raise _gone(f, held_id)
        run = f.runs.find_one({"_id": cur["run_id"]}, session=s)
        if not run or run.get("cancelled"):
            raise ChatError(409, "รอบของข่าวนี้ถูกยกเลิกแล้ว")
        compiled = q._version(f, run["version_id"], s)["compiled"]
        g = (compiled.get("gates") or {}).get(gid) or {}
        if g.get("type") != "paste" or (g.get("config") or {}).get("mode") != "answer":
            raise ChatError(409, "เกตนี้ไม่ใช่ 📝 วางคำตอบ ในรอบนี้")
        pkt = f.packets.find_one({"_id": cur["items"][0]}, session=s) or {}
        # origin.packet = the piece that waited here (the 📋 box made it): 🧭 ดูเส้นทาง walks on through it to the
        # stations before (item 258), else the way stopped at this gate and QC could not find the files before it
        q.send(f, s, run, compiled, gid, "out", [{
            "items": [{"name": name, **ref}], "data": {"folder": story}, "trace": cur["trace"],
            "hops": pkt.get("hops") or {},
            "origin": {"gate": gid, "pasted_by": by[:80], "port": "out", "packet": cur["items"][0]}}])
    q.in_txn(f, txn)
    return {"id": held_id, "story": story, "file": name}


def paste_drop(f, gid: str, which: list[str] | _Every, seen: str | None, by: str) -> dict[str, Any]:
    """🗑 ลบ (phase 7 item 252, owner 3 Dec 2026: "ฉันไม่สามารถลบออกได้เลย ถ้าทีมไม่ยอมมาส่งงาน ฉันอยากให้มันลบออกได้"):
    stories waiting at a 📝 วางคำตอบ gate are thrown away, as 📦 ลบ throws away a piece (stock.delete): its piece is
    marked deleted (the run's history keeps its shape, the caretaker removes it later and the file sweep, blobs.sweep,
    then takes the zip nobody names), and the run no longer waits for it. which = these held ids (every one must still
    be waiting, or nothing is thrown away), or stock.ALL with seen = paste_seen of the list the screen showed.
    An answer pasted for a story thrown away is refused (_gone)."""
    from .gates import sweep
    if which is ALL:
        if seen != paste_seen(f, gid):
            raise ChatError(409, "มีข่าวเข้ามาหรือออกไปจากเกตนี้ตั้งแต่เปิดหน้าต่าง · กดโหลดใหม่ก่อน แล้วค่อยกดลบทั้งหมด")
        ids = [h["_id"] for h in f.gate_held.find({"gate": gid, "kind": "paste"}, {"_id": 1})]
    else:
        ids = list(dict.fromkeys(which))

    def txn(s):
        t = q.now()
        stories = []
        for hid in ids:
            cur = f.gate_held.find_one_and_delete({"_id": hid, "gate": gid, "kind": "paste"}, session=s)
            if not cur:
                raise _gone(f, hid)
            f.packets.update_many({"_id": {"$in": cur["items"]}, "deleted": {"$ne": True}},
                                  {"$set": {"deleted": True, "deleted_at": t}}, session=s)
            run = f.runs.find_one({"_id": cur["run_id"]}, session=s)
            if run:  # an "AND (all pieces)" gate after this one may have waited for this story (as queue._after_terminal)
                sweep(f, s, run, q._version(f, run["version_id"], s)["compiled"], [cur["trace"]])
            stories.append(cur.get("story") or "")
        return stories
    stories = q.in_txn(f, txn) if ids else []
    stock_log(f, by, "delete", gid, len(stories))
    return {"deleted": len(stories), "stories": stories}
