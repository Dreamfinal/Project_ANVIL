"""Flatten an ANVIL flow (boxes + nested groups + pipes) into box-to-box routes.

Groups only exist for layout and naming. At publish time every pipe that enters or
leaves a group through a boundary port is followed until it reaches a real box port,
so the runtime only ever sees "box output port -> box input port" routes.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import Any

# the 🛢 ถังจำ rules have no database, so this check also runs in the team web (phase 7 item 130)
from . import cabinet_rules
from .ai_rules import lock_problem
from .memory_rules import claim_problem, config_problem as memory_config_problem

SCHEMA = "anvil-flow/1"


# 📝 how a box uses a note (phase 7 items 17 and 186): "r" the Agent reads it before every job · "rw" and may change it ·
# "code" / "code_rw" only the box's programs (its Python, the form's rules, the check) read / change it through
# ports.json, the AI never sees it (owner 20 Nov 2026 on the list of sites the programs cannot open: "ถ้าลิสมันใหญ่มากๆ
# agent จะเจอปัญหาคอนแทคเต็มแทน และจะทำให้คุณภาพการคิดลดลง")
NOTE_MODES = ("r", "rw", "code", "code_rw")
NOTE_WRITES = ("rw", "code_rw")   # the job may send the note back changed
NOTE_TO_AI = ("r", "rw")          # the note goes in the AI's prompt


def clean_box_notes(raw: Any) -> list[dict[str, str]]:
    """📝 Notes stuck on a box (phase 7 item 17) as the flow has them: [{id, mode}] (NOTE_MODES); each note once.
    Plain Python on purpose: this file also runs in the team web."""
    out: list[dict[str, str]] = []
    for x in raw if isinstance(raw, list) else []:
        if isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"] and x["id"] not in {o["id"] for o in out}:
            out.append({"id": x["id"][:64], "mode": x.get("mode") if x.get("mode") in NOTE_MODES else "r"})
    return out[:20]


# what a box can have attached (phase 3): agent = AGENTS.md, python = uploaded .py scripts,
# agent-python = both (the agent runs the scripts itself). "none" = nothing attached yet, the box
# just passes pieces through. passthrough / script / llm-cli are the older kinds: hidden from the
# editor's menu but old flows keep running. docs = 📄 คลังเอกสาร (phase 7 item 81): code only, fetches or finds in the
# store the documents the files ask for in document_requests[]. comments-open / comments-collect = 💬 เปิดคำขอ /
# 💬 รวมคำตอบ (phase 7 item 82): code only, the comment requests of the files into the queue, and what came back.
# docs-watch = 📄 เฝ้าแหล่งแล้วเทียบฉบับ (phase 7 item 140): code only, one anvil-watch/0 sheet per watch_requests[]
# entry (watchdiff.py), each its own piece on the first way out.
# api = 🔌 ส่ง API, combine = 📋 รวมโจทย์ (phase 7 item 250, chatbox.py): the team's prompt from a 📝 โจทย์ทีม gate
# (PASTE_PROMPT) + what came in. api: the Server sends it to another company's AI, the answer goes on as the same story.
# combine: the Server joins them into one file (no machine, no AI), for a person to copy at a 📝 วางคำตอบ gate
EXECUTOR_TYPES = {"none", "agent", "python", "agent-python", "passthrough", "script", "llm-cli", "docs",
                  "docs-watch", "comments-open", "comments-collect", "api", "combine"}
CHAT_TYPES = {"api", "combine"}
# 📝 แปะข้อความ (gate "paste", owner 2 Dec 2026: "เกตที่เอาไว้แปะ prompt จากมนุษย์"), two kinds (config "mode"):
# prompt = 📝 โจทย์ทีม: no way in, one text the team pastes; every story a 🔌 / 📋 box after it gets works with it
# answer = 📝 วางคำตอบ: a story waits here in its run until a person pastes the AI's answer, which leaves by "out"
PASTE_MODES = {"prompt": ([], ["out"]), "answer": (["in"], ["out"])}
PASTE_TEXT_MAX = 400_000  # letters of the team's prompt (chatbox.PROMPT_MAX is the whole prompt with the files)
# what a 🔌 box may ask, and its price: billionths of a USD per token (input, cached input, output). Kept here, not in
# chatbox.py: the team web checks flows with this file alone (team/py.worker.ts), and chatbox needs the database.
# chat-latest: developers.openai.com/api/docs/models/chat-latest, read 2 Dec 2026 ($5 / $0.5 / $30 per 1M tokens)
CHAT_MODELS: dict[str, dict[str, tuple[int, int, int]]] = {"openai": {"chat-latest": (5_000, 500, 30_000)}}
CHAT_PROVIDERS = {"openai": "OpenAI (ChatGPT)"}
CHAT_API_TAG = "chat-api"  # = worker.CHAT_API_TAG: a worker version that knows the 🔌 box
LINK_IDS_TAG = "link-ids"  # phase 7 item 268: a worker version that does 🔗 ANVIL ใส่ลิงก์ให้ (worker.LinkTable)
COMMENTS_LATE = {"late", "คำตอบช้า"}  # 💬 รวมคำตอบ: the way out for an answer after the cutoff (worker.COMMENTS_LATE)
COMMENTS_PENDING = {"pending", "รอคำตอบ"}  # … for a story whose claims still wait for an answer
COMMENTS_SHORT = {"missing", "ขาดผู้รับ"}  # 💬 เปิดคำขอ: a recipient the desk assigned has no request (item 83)
FORMAT_RE = re.compile(r"^[A-Za-z0-9]{1,8}$")  # a port's file format: an extension like md, pdf, jpg
PORT_WHEN_MAX = 300  # characters of an output's "ส่งเมื่อ…": a line or two, not a second AGENTS.md
AGENT_TYPES = {"agent", "agent-python", "llm-cli"}
SCRIPT_TYPES = {"python", "agent-python"}
TOOLS_FORM = "เครื่องมือ"  # where a form box's schema and rules go in the job folder (worker.TOOLS_DIR)
EXTRAS = ("image", "plugins", "subagents")  # what of the machine's Codex a box may use (worker.CODEX_EXTRAS, phase 7 item 73)
ROLES = {None, "work", "qc"}  # box kind: Work makes things, QC checks and gives a score (phase 3 step 5)
AGENTS_MD_LONG = 60_000  # characters; longer files tend to make agents forget the middle
SCRIPT_NAME_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
PACKAGE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,99}")  # an import name, e.g. PIL (installed as pillow)
# example files given to an agent (phase 3 step 4), placed read-only in <job>/ตัวอย่าง/
EXAMPLES_DIR = "ตัวอย่าง"
EXAMPLE_EXT = {".md", ".txt", ".pdf", ".jpg", ".jpeg", ".png"}
IMAGE_EXT = {".jpg", ".jpeg", ".png"}
EXAMPLES_MAX = 50  # files per box
EXAMPLES_MANY = 10  # more than this: a warning (every file goes to the agent on every job)
EXAMPLES_BIG = 10 * 1024 * 1024  # bytes in total: a warning above this
# phase 8 item 271: an Agent box opens its examples itself, and Codex shows the AI about this much of one command's
# output (10,000 tokens, 4 bytes each): the middle of more than that is cut. The form mode has them in the prompt, whole
EXAMPLES_READ = 40 * 1024
TRIGGERS = {"each", "join"}
DEFAULT_MAX_HOPS = 10


class Issues:
    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def add(self, level: str, code: str, message: str, node: str | None = None, edge: str | None = None) -> None:
        self.items.append({"level": level, "code": code, "message": message, "node": node, "edge": edge})

    @property
    def has_error(self) -> bool:
        return any(i["level"] == "error" for i in self.items)


def _key(node: str, port: str) -> str:
    return f"{node}:{port}"


def compile_flow(flow: dict[str, Any]) -> dict[str, Any]:
    issues = Issues()
    empty = {"boxes": {}, "routes": {}, "entries": [], "entry_ports": [], "sinks": [], "issues": issues.items, "ok": False}

    if not isinstance(flow, dict):
        issues.add("error", "NOT_OBJECT", "ไฟล์ผังต้องเป็น JSON object")
        return empty
    if flow.get("schema") != SCHEMA:
        issues.add("error", "SCHEMA", f"schema ต้องเป็น {SCHEMA}")
        return empty

    raw_nodes = flow.get("nodes") or []
    raw_edges = flow.get("edges") or []
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        issues.add("error", "SHAPE", "nodes และ edges ต้องเป็นรายการ")
        return empty

    # ---- nodes -------------------------------------------------------------
    nodes: dict[str, dict[str, Any]] = {}
    stickers: dict[str, str | None] = {}  # 🏷 sticker id → its group (they take no part in the run)
    for n in raw_nodes:
        nid = n.get("id") if isinstance(n, dict) else None
        if not isinstance(nid, str) or not nid:
            issues.add("error", "NODE_ID", "มีโหนดที่ไม่มี id")
            continue
        if nid in nodes or nid in stickers:
            issues.add("error", "NODE_DUP", f"id โหนดซ้ำ: {nid}", node=nid)
            continue
        kind = n.get("kind")
        if kind == "sticker":
            problem = sticker_problem(n)
            if problem:
                issues.add("error", "STICKER", f"สติ๊กเกอร์ {nid}: {problem}", node=nid)
            stickers[nid] = n.get("parent")
            continue
        if kind not in ("box", "group", "gate"):
            issues.add("error", "NODE_KIND", f"โหนด {nid} ต้องเป็น box, gate, group หรือ sticker", node=nid)
            continue
        ports: dict[str, dict[str, dict[str, Any]]] = {"in": {}, "out": {}}
        for side, field in (("in", "inputs"), ("out", "outputs")):
            for p in n.get(field) or []:
                pid = p.get("id") if isinstance(p, dict) else None
                if not isinstance(pid, str) or not pid:
                    issues.add("error", "PORT_ID", f"โหนด {nid} มีพอร์ตที่ไม่มี id", node=nid)
                    continue
                if pid in ports["in"] or pid in ports["out"]:
                    issues.add("error", "PORT_DUP", f"โหนด {nid} มี id พอร์ตซ้ำ: {pid}", node=nid)
                    continue
                ports[side][pid] = p
        nodes[nid] = {"raw": n, "kind": kind, "parent": n.get("parent"), "ports": ports,
                      "label": n.get("label") or nid}

    # parents must be groups and must not form a cycle
    for nid, n in nodes.items():
        parent = n["parent"]
        if parent is None:
            continue
        if parent not in nodes:
            issues.add("error", "PARENT_MISSING", f"โหนด {n['label']} อ้างกรุ๊ปแม่ที่ไม่มี: {parent}", node=nid)
            n["parent"] = None
        elif nodes[parent]["kind"] != "group":
            issues.add("error", "PARENT_NOT_GROUP", f"โหนด {n['label']} อยู่ในโหนดที่ไม่ใช่กรุ๊ป", node=nid)
            n["parent"] = None
    for nid, parent in stickers.items():
        if parent is not None and (parent not in nodes or nodes[parent]["kind"] != "group"):
            issues.add("error", "PARENT_NOT_GROUP", f"สติ๊กเกอร์ {nid} อยู่ในกรุ๊ปที่ไม่มี", node=nid)
    for nid in nodes:
        seen = {nid}
        cur = nodes[nid]["parent"]
        while cur is not None:
            if cur in seen:
                issues.add("error", "PARENT_CYCLE", f"กรุ๊ปซ้อนวนกัน ที่ {nodes[nid]['label']}", node=nid)
                nodes[nid]["parent"] = None
                break
            seen.add(cur)
            cur = nodes[cur]["parent"]

    def path_of(nid: str) -> list[str]:
        out = []
        cur = nodes[nid]["parent"]
        while cur is not None:
            out.append(nodes[cur]["label"])
            cur = nodes[cur]["parent"]
        return list(reversed(out))

    # ---- box settings ------------------------------------------------------
    boxes: dict[str, dict[str, Any]] = {}
    for nid, n in nodes.items():
        if n["kind"] != "box":
            continue
        raw = n["raw"]
        executor = raw.get("executor") or {"type": "passthrough"}
        if executor.get("type") not in EXECUTOR_TYPES:
            issues.add("error", "EXECUTOR", f"กล่อง {n['label']} ใช้ตัวทำงานที่ไม่รู้จัก: {executor.get('type')}", node=nid)
        trigger = raw.get("trigger") or "each"
        if trigger not in TRIGGERS:
            issues.add("error", "TRIGGER", f"กล่อง {n['label']} ตั้งโหมดรับงานผิด: {trigger}", node=nid)
        requires = [str(t) for t in (raw.get("requires") or [])]
        files = _check_executor(executor, n["label"], nid, requires, issues)
        if executor.get("type") == "comments-open" and executor.get("require_must_ask"):  # phase 7 item 83: needs the "ขาดผู้รับ" way out
            outs = {x for p in raw.get("outputs") or [] if isinstance(p, dict) for x in (p.get("id"), p.get("name"))}
            if not outs & COMMENTS_SHORT:
                issues.add("error", "COMMENTS_NO_SHORT",
                           f"กล่อง {n['label']}: ตั้งให้ต้องมีคำมอบหมาย แต่ไม่มีช่องออก \"ขาดผู้รับ\" (missing) "
                           "แฟ้มที่ขาดผู้รับจะไปต่อไม่ได้", node=nid)
        if executor.get("type") == "docs-watch":  # 📄 เฝ้าแหล่งแล้วเทียบฉบับ (phase 7 item 140): sheets go out the first way
            outs = [p for p in raw.get("outputs") or [] if isinstance(p, dict)]
            if not outs:
                issues.add("error", "WATCH_NO_OUT", f"กล่อง {n['label']}: ต้องมีช่องออกหนึ่งช่องสำหรับผลเทียบ", node=nid)
            elif len(outs) > 1:
                issues.add("warning", "WATCH_MANY_OUT",
                           f"กล่อง {n['label']}: ผลเทียบทุกแฟ้มออกช่องแรก ({outs[0].get('name') or outs[0].get('id')}) "
                           "ช่องอื่นจะไม่มีของออก แยกทางด้วยเกตหลังกล่องแทน", node=nid)
        if executor.get("type") in CHAT_TYPES:  # 🔌 / 📋 (item 250): what it makes leaves by the first way that is not ⚠
            outs = [p for p in raw.get("outputs") or [] if isinstance(p, dict) and p.get("id") != raw.get("on_fail")]
            if not outs:
                issues.add("error", "CHAT_NO_OUT", f"กล่อง {n['label']}: ต้องมีช่องออกหนึ่งช่องสำหรับคำตอบ", node=nid)
            if raw.get("concurrency") is not None and executor.get("type") == "combine":
                issues.add("warning", "COMBINE_CONCURRENCY", f"กล่อง {n['label']} (รวมโจทย์): \"พร้อมกันไม่เกิน\" ไม่มีผล "
                           "Server รวมให้ทันที", node=nid)
        if executor.get("type") == "comments-collect":  # 💬 รวมคำตอบ (phase 7 item 82)
            outs = {x for p in raw.get("outputs") or [] if isinstance(p, dict) for x in (p.get("id"), p.get("name"))}
            if not outs & COMMENTS_LATE:
                issues.add("warning", "COMMENTS_NO_LATE",
                           f"กล่อง {n['label']}: ไม่มีช่องออก late · คำตอบที่มาหลังปิดรอบจะอยู่ในหน้าต่าง 💬 เท่านั้น "
                           "ไม่ไปถึงบรรณาธิการ (7.1)", node=nid)
        conc = raw.get("concurrency")
        if conc is not None and (isinstance(conc, bool) or not isinstance(conc, int) or conc < 1):
            issues.add("error", "CONCURRENCY", f"กล่อง {n['label']} ตั้งงานพร้อมกันต้องเป็นจำนวนเต็มตั้งแต่ 1", node=nid)
            conc = None
        # 🔒 ล็อกโมเดลที่กล่อง (phase 7 item 260): this box's AI jobs use this, not the run dialog's pick
        ai_lock, why = lock_problem(raw.get("ai_lock"))
        if why:
            issues.add("error", "AI_LOCK", f"กล่อง {n['label']}: {why}", node=nid)
        elif ai_lock and executor.get("type") not in AGENT_TYPES:
            issues.add("error", "AI_LOCK_NOT_AI", f"กล่อง {n['label']}: ล็อกโมเดลใช้ได้กับกล่อง AI เท่านั้น", node=nid)
            ai_lock = None
        # a port may say what kind of file goes through it (owner 9 Nov 2026): md, pdf, jpg … (no format = any)
        def fmt(p: dict[str, Any], side: str) -> dict[str, str]:
            f = p.get("format")
            if f in (None, ""):
                return {}
            if not isinstance(f, str) or not FORMAT_RE.match(f):
                issues.add("error", "PORT_FORMAT", f"กล่อง {n['label']} พอร์ต{side} \"{p.get('name')}\": รูปแบบไฟล์ต้องเป็นนามสกุลสั้นๆ เช่น md pdf jpg", node=nid)
                return {}
            return {"format": f.lower()}
        # ➡ ส่งเมื่อ… (owner 18 Nov 2026: a desk head picks which reporter gets each story; the team kept the list
        # in a Note): an output says when work goes out this way, and the Agent reads it beside the port's name
        def when(p: dict[str, Any], side: str) -> dict[str, str]:
            w = p.get("when")
            if w is None or (isinstance(w, str) and not w.strip()):
                return {}
            if side == "รับ":
                issues.add("error", "PORT_WHEN_IN", f"กล่อง {n['label']} พอร์ตรับ \"{p.get('name')}\": "
                           "\"ส่งเมื่อ…\" ใช้กับพอร์ตส่งเท่านั้น", node=nid)
                return {}
            if not isinstance(w, str) or len(w.strip()) > PORT_WHEN_MAX:
                issues.add("error", "PORT_WHEN", f"กล่อง {n['label']} พอร์ตส่ง \"{p.get('name')}\": \"ส่งเมื่อ…\" "
                           f"ต้องเป็นข้อความไม่เกิน {PORT_WHEN_MAX} ตัวอักษร", node=nid)
                return {}
            return {"when": w.strip()}
        # ⚠ ทางของงานพัง (phase 7 item 116, owner 17 Nov 2026: "ถ้างานเสร็จไปท่อนี้ ถ้างานพังไปอีกท่อนี้ ฉันจะต้องเห็น
        # ในหน้า uxui จริงๆว่ามันไหลไปไหน"): when the box gives up after its last try, what came in leaves by this output
        on_fail = raw.get("on_fail")
        if on_fail not in (None, "") and on_fail not in n["ports"]["out"]:
            issues.add("error", "ON_FAIL_PORT", f"กล่อง {n['label']}: ทางของงานพังชี้ไปช่องออกที่ไม่มีแล้ว เลือกช่องออกใหม่", node=nid)
        # 🖼 ลบรูปหลัง N ชม. (phase 8 item 283): the pictures in what this box sends out go once used and that old (pictures.py)
        pic_hours = raw.get("picture_hours")
        if pic_hours is not None and (problem := picture_hours_problem(pic_hours)):
            issues.add("error", "PICTURE_HOURS", f"กล่อง {n['label']}: {problem}", node=nid)
            pic_hours = None
        box_notes = clean_box_notes(raw.get("notes"))
        if any(x["mode"] not in NOTE_TO_AI for x in box_notes) and not has_program(executor):
            issues.add("warning", "NOTE_NO_PROGRAM",
                       f"กล่อง {n['label']}: มี Note แบบ \"ให้โปรแกรมใช้\" แต่กล่องนี้ไม่มีโปรแกรม (Python กติกาแบบฟอร์ม หรือตัวตรวจ) "
                       "จะไม่มีใครอ่าน Note นั้น เปลี่ยนเป็นแบบให้ Agent อ่าน หรือถอดออก", node=nid)
            on_fail = None
        boxes[nid] = {
            "label": n["label"],
            "path": path_of(nid),
            "inputs": [{"id": pid, "name": p.get("name") or pid, "required": bool(p.get("required", True)), **fmt(p, "รับ"),
                        **when(p, "รับ")} for pid, p in n["ports"]["in"].items()],
            "outputs": [{"id": pid, "name": p.get("name") or pid, **fmt(p, "ส่ง"), **when(p, "ส่ง")}
                        for pid, p in n["ports"]["out"].items()],
            "executor": executor,
            "trigger": trigger,
            "concurrency": conc,
            **({"ai_lock": ai_lock} if ai_lock else {}),
            "requires": requires,
            # 📝 Notes stuck on the box (phase 7 item 17): sent with every job (NOTE_MODES says who reads and changes it)
            "notes": box_notes,
            # sha256 of every file attached to the box (AGENTS.md, scripts): the version this run uses
            "files": files,
            **({"on_fail": on_fail} if on_fail else {}),
            **({"picture_hours": pic_hours} if pic_hours else {}),
        }

    # ---- gate settings -----------------------------------------------------
    gates: dict[str, dict[str, Any]] = {}
    for nid, n in nodes.items():
        if n["kind"] != "gate":
            continue
        g = n["raw"].get("gate") or {}
        gtype = g.get("type")
        label = n["label"]
        if gtype not in GATE_PORTS:
            issues.add("error", "GATE_TYPE", f"เกต {label} เป็นชนิดที่ไม่รู้จัก: {gtype}", node=nid)
            continue
        need_in, need_out = GATE_PORTS[gtype]
        if gtype == "paste":
            need_in, need_out = PASTE_MODES.get(g.get("mode"), (need_in, need_out))
        ins, outs = list(n["ports"]["in"]), list(n["ports"]["out"])
        if need_in == "many":
            if len(ins) < 2:
                issues.add("error", "GATE_INPUTS", f"เกต {label} ต้องมีขาเข้าอย่างน้อย 2 ขา", node=nid)
        elif sorted(ins) != sorted(need_in):
            issues.add("error", "GATE_PORTS", f"เกต {label} ต้องมีขาเข้า {', '.join(need_in) or '(ไม่มี)'}", node=nid)
        # AND: one way out per way in (phase 7, owner 10 Nov 2026: "AND มันควรกำหนดขาออกได้"): leg "in1" leaves by
        # "o_in1", so text and picture reach their own ports of the next box, still as one job. One "out" = as before.
        split = gtype == "and" and sorted(outs) == sorted(f"o_{i}" for i in ins) and len(ins) >= 2
        if gtype == "switch":
            ways = [str(p.get("name") or "").strip() for pid, p in n["ports"]["out"].items() if pid != "other"]
            twice = sorted({w for w in ways if w and ways.count(w) > 1})
            if "other" not in outs or not ways:
                issues.add("error", "GATE_PORTS", f"เกต {label} ต้องมีขาออก 'ไม่ตรงทางไหน' และทางแยกอย่างน้อย 1 ทาง", node=nid)
            elif "" in ways:
                issues.add("error", "GATE_PORTS", f"เกต {label}: ทุกทางต้องมีชื่อ (ชื่อทาง = ค่าที่จะส่งไปทางนั้น)", node=nid)
            elif twice:
                issues.add("error", "GATE_PORTS", f"เกต {label}: ชื่อทางซ้ำกัน ({', '.join(twice)})", node=nid)
            # phase 7 item 244: a way says when work goes that way ("ส่งเมื่อ…", as a box's output does); the box that
            # sends into the gate is told every way and when (below, p["ways"])
            for p in n["ports"]["out"].values():
                w = p.get("when")
                if w is not None and not (isinstance(w, str) and len(w.strip()) <= PORT_WHEN_MAX):
                    issues.add("error", "PORT_WHEN", f"เกต {label} ทาง \"{p.get('name')}\": \"ส่งเมื่อ…\" "
                               f"ต้องเป็นข้อความไม่เกิน {PORT_WHEN_MAX} ตัวอักษร", node=nid)
        elif sorted(outs) != sorted(need_out) and not split:
            issues.add("error", "GATE_PORTS", f"เกต {label} ต้องมีขาออก {', '.join(need_out)}"
                       + (" หรือขาออกตามขาเข้าทุกขา" if gtype == "and" else ""), node=nid)
        cfg = {k: v for k, v in g.items() if k != "type"}
        problem = _gate_config_problem(gtype, cfg)
        if problem:
            issues.add("error", "GATE_CONFIG", f"เกต {label}: {problem}", node=nid)
        gates[nid] = {"label": label, "path": path_of(nid), "type": gtype, "config": cfg, **({"split": True} if split else {}),
                      "inputs": [{"id": pid, "name": p.get("name") or pid} for pid, p in n["ports"]["in"].items()],
                      "outputs": [{"id": pid, "name": p.get("name") or pid,
                                   **({"when": p["when"].strip()} if gtype == "switch" and isinstance(p.get("when"), str)
                                      and p["when"].strip() else {})} for pid, p in n["ports"]["out"].items()]}

    # ---- edges -------------------------------------------------------------
    # scope of an endpoint: the container (group id or None) in which the pipe is drawn
    def endpoint(ref: Any, role: str, eid: str):
        if not isinstance(ref, dict):
            issues.add("error", "EDGE_REF", f"ท่อ {eid} อ้างปลายไม่ถูกต้อง", edge=eid)
            return None
        nid, pid = ref.get("node"), ref.get("port")
        if nid in stickers:
            issues.add("error", "EDGE_NODE", f"ท่อ {eid} ต่อเข้าสติ๊กเกอร์ไม่ได้ สติ๊กเกอร์เป็นแค่ป้ายแปะ", edge=eid, node=nid)
            return None
        if nid not in nodes:
            issues.add("error", "EDGE_NODE", f"ท่อ {eid} อ้างโหนดที่ไม่มี: {nid}", edge=eid)
            return None
        n = nodes[nid]
        side = "in" if pid in n["ports"]["in"] else "out" if pid in n["ports"]["out"] else None
        if side is None:
            issues.add("error", "EDGE_PORT", f"ท่อ {eid} อ้างพอร์ตที่ไม่มีใน {n['label']}: {pid}", edge=eid, node=nid)
            return None
        if n["kind"] in ("box", "gate"):
            if role == "from" and side != "out":
                issues.add("error", "EDGE_DIRECTION", f"ท่อ {eid} ต้องออกจากพอร์ตส่งของ {n['label']}", edge=eid, node=nid)
                return None
            if role == "to" and side != "in":
                issues.add("error", "EDGE_DIRECTION", f"ท่อ {eid} ต้องเข้าพอร์ตรับของ {n['label']}", edge=eid, node=nid)
                return None
            scope = n["parent"]
        else:
            # group input: outer side when used as "to", inner side when used as "from"
            # group output: inner side when used as "to", outer side when used as "from"
            inner = (side == "in" and role == "from") or (side == "out" and role == "to")
            scope = nid if inner else n["parent"]
        return nid, pid, side, scope

    out_edges: dict[str, list[dict[str, Any]]] = defaultdict(list)
    incoming_box_ports: set[str] = set()
    edge_ids: set[str] = set()
    for e in raw_edges:
        eid = e.get("id") if isinstance(e, dict) else None
        if not isinstance(eid, str) or not eid:
            issues.add("error", "EDGE_ID", "มีท่อที่ไม่มี id")
            continue
        if eid in edge_ids:
            issues.add("error", "EDGE_DUP", f"id ท่อซ้ำ: {eid}", edge=eid)
            continue
        edge_ids.add(eid)
        a = endpoint(e.get("from"), "from", eid)
        b = endpoint(e.get("to"), "to", eid)
        if a is None or b is None:
            continue
        if a[3] != b[3]:
            issues.add("error", "EDGE_SCOPE",
                       f"ท่อ {eid} ทะลุขอบกรุ๊ป ต้องต่อผ่านพอร์ตขอบของกรุ๊ป", edge=eid)
            continue
        hops = e.get("maxHops")
        if hops is not None and (not isinstance(hops, int) or hops < 1):
            issues.add("error", "EDGE_HOPS", f"ท่อ {eid} ตั้งเพดานรอบต้องเป็นจำนวนเต็มตั้งแต่ 1", edge=eid)
            hops = None
        out_edges[_key(a[0], a[1])].append({"id": eid, "to": (b[0], b[1]), "maxHops": hops})

    # ---- resolve routes through group ports --------------------------------
    routes: dict[str, list[dict[str, Any]]] = {}
    sinks: list[str] = []
    reported_dead: set[str] = set()

    def walk(start_key: str):
        found: dict[str, dict[str, Any]] = {}
        # stack entries: (endpoint key, via edges, hop limit, group ports seen)
        stack = [(start_key, [], None, frozenset())]
        while stack:
            key, via, hops, seen = stack.pop()
            for edge in out_edges.get(key, []):
                tn, tp = edge["to"]
                limit = hops
                if edge["maxHops"] is not None:
                    limit = edge["maxHops"] if limit is None else min(limit, edge["maxHops"])
                path = via + [edge["id"]]
                if nodes[tn]["kind"] in ("box", "gate"):
                    tk = _key(tn, tp)
                    if tk in found:
                        issues.add("info", "ROUTE_DUP",
                                   f"มีสองทางไปถึง {nodes[tn]['label']} จากพอร์ตเดียวกัน ระบบส่งครั้งเดียว",
                                   edge=edge["id"])
                        continue
                    found[tk] = {"box": tn, "port": tp, "via": path, "maxHops": limit}
                    incoming_box_ports.add(tk)
                    continue
                gk = _key(tn, tp)
                if gk in seen:
                    issues.add("error", "GROUP_LOOP",
                               f"ท่อวนรอบพอร์ตกรุ๊ป {nodes[tn]['label']} โดยไม่ผ่านกล่องใดเลย", edge=edge["id"], node=tn)
                    continue
                if not out_edges.get(gk):
                    if gk not in reported_dead:
                        reported_dead.add(gk)
                        port = nodes[tn]["ports"]["in"].get(tp) or nodes[tn]["ports"]["out"].get(tp) or {}
                        issues.add("warning", "DEAD_END",
                                   f"ท่อตันที่พอร์ต '{port.get('name') or tp}' ของกรุ๊ป {nodes[tn]['label']} ของที่ไหลมาจะหายไป",
                                   node=tn, edge=edge["id"])
                    continue
                stack.append((gk, path, limit, seen | {gk}))
        return list(found.values())

    for bid, box in [*boxes.items(), *gates.items()]:
        for p in box["outputs"]:
            k = _key(bid, p["id"])
            r = walk(k)
            if r:
                routes[k] = sorted(r, key=lambda x: (x["box"], x["port"]))
            elif not out_edges.get(k):
                sinks.append(k)

    # ➡ where each way out of a box goes, read off the pipes as drawn (owner 18 Nov 2026): the Agent sees the next
    # stop beside "ส่งเมื่อ…", so a new reporter wired in, or a box renamed, needs no list kept by hand
    stop_label = {**{k: b["label"] for k, b in boxes.items()}, **{k: g["label"] for k, g in gates.items()}}
    for bid, box in boxes.items():
        for p in box["outputs"]:
            p["to"] = list(dict.fromkeys(stop_label[r["box"]] for r in routes.get(_key(bid, p["id"]), [])))
            fork = {r["box"] for r in routes.get(_key(bid, p["id"]), []) if gates.get(r["box"], {}).get("type") == "switch"}
            if len(fork) == 1:  # phase 7 item 244: what the box writes on the label picks one of these
                g = gates[fork.pop()]
                p["ways"] = {"gate": g["label"], "field": str(g["config"].get("field") or "").strip(),
                             "ways": [{k: w[k] for k in ("name", "when") if k in w} for w in g["outputs"] if w["id"] != "other"],
                             "other": next((w["name"] for w in g["outputs"] if w["id"] == "other"), "other")}
        if box["executor"].get("type") not in AGENT_TYPES:
            continue
        choices = [p for p in box["outputs"] if p["id"] != box.get("on_fail")]  # the broken-work way is not chosen
        bare = [p["name"] for p in choices if "when" not in p]
        if len(choices) >= 2 and 0 < len(bare) < len(choices):
            issues.add("warning", "PORT_WHEN_MISSING",
                       f"กล่อง {box['label']}: ช่องส่ง {', '.join(bare)} ยังไม่ได้เขียน \"ส่งเมื่อ…\" "
                       "AI จะเลือกช่องนี้จากชื่ออย่างเดียว", node=bid)

    finish_boxes = set()
    for gid, gate in gates.items():
        cfg = gate["config"]
        if gate["type"] != "memory" or "finish_at" not in cfg:
            continue
        final = cfg["finish_at"]
        if not isinstance(final, dict) or not all(isinstance(final.get(k), str) for k in ("box", "in", "out", "hold")):
            issues.add("error", "MEMORY_FINISH", "ต้องระบุกล่องและพอร์ตปิดการจอง", node=gid)
            continue
        box = boxes.get(final["box"]) or {}
        outs = {x["id"] for x in box.get("outputs", [])}
        if (not cfg.get("record", True) or cfg.get("within_days", 30) != 0 or
                cfg.get("keys") != [{"from": "value", "field": "event_key", "match": "exact"}] or
                final["box"] in finish_boxes or final["hold"] == final["out"] or
                not {final["hold"], final["out"]} <= outs or
                [(r["box"], r["port"]) for r in routes.get(_key(gid, "new"), [])] != [(final["box"], final["in"])]):
            issues.add("error", "MEMORY_FINISH", "ถังจองต้องใช้ event_key ตลอดอายุ และต่อขาใหม่กับสถานีปิดงานโดยตรง", node=gid)
        finish_boxes.add(final["box"])

    # ---- entries, unused ports, join readiness ------------------------------
    # a start box: no pipe into any of its ports, or (a box that works on each piece) a port with no pipe into
    # it, e.g. box 1 of a flow takes new leads on one port and pieces sent back to it on another
    def _open(bid: str, b: dict[str, Any]) -> list[str]:
        return [p["id"] for p in b["inputs"] if _key(bid, p["id"]) not in incoming_box_ports]
    entries = [bid for bid, b in boxes.items()
               if len(_open(bid, b)) == len(b["inputs"]) or (b["trigger"] != "join" and _open(bid, b))]
    entry_ports = [_key(bid, pid) for bid in entries for pid in _open(bid, boxes[bid])]
    for bid, b in boxes.items():
        if bid in entries or b["trigger"] != "join":
            continue
        for p in b["inputs"]:
            if p["required"] and _key(bid, p["id"]) not in incoming_box_ports:
                issues.add("warning", "JOIN_NEVER",
                           f"กล่อง {b['label']} รอครบทุกพอร์ต แต่พอร์ต '{p['name']}' ไม่มีท่อเข้า จึงจะไม่ทำงานเลย", node=bid)
    used_group_ports = set()
    for k, lst in out_edges.items():
        used_group_ports.add(k)
        for e in lst:
            used_group_ports.add(_key(*e["to"]))
    for nid, n in nodes.items():
        if n["kind"] != "group":
            continue
        if not any(m["parent"] == nid for m in nodes.values()):
            issues.add("info", "GROUP_EMPTY", f"กรุ๊ป {n['label']} ยังไม่มีกล่องข้างใน", node=nid)
        for side in ("in", "out"):
            for pid, p in n["ports"][side].items():
                if _key(nid, pid) not in used_group_ports:
                    issues.add("info", "PORT_UNUSED", f"พอร์ต '{p.get('name') or pid}' ของกรุ๊ป {n['label']} ยังไม่ได้ต่อ", node=nid)

    # ---- loops between boxes ------------------------------------------------
    graph: dict[str, set[str]] = defaultdict(set)
    limited: dict[tuple[str, str], bool] = {}
    for k, lst in routes.items():
        src = k.split(":", 1)[0]
        for r in lst:
            graph[src].add(r["box"])
            limited[(src, r["box"])] = limited.get((src, r["box"]), False) or r["maxHops"] is not None
    every = {**boxes, **gates}
    for comp in _strongly_connected(list(every), graph):
        cyc = len(comp) > 1 or (comp[0] in graph.get(comp[0], set()))
        if not cyc:
            continue
        cset = set(comp)
        names = ", ".join(sorted(every[c]["label"] for c in comp))
        has_limit = any(limited.get((a, b)) for a in comp for b in graph.get(a, ()) if b in cset)
        if has_limit:
            issues.add("info", "LOOP", f"มีวงวนระหว่าง {names} (มีเพดานรอบแล้ว)", node=comp[0])
        else:
            issues.add("warning", "LOOP_NO_LIMIT",
                       f"มีวงวนระหว่าง {names} แต่ยังไม่ตั้งเพดานรอบ ระบบจะใช้ค่าเริ่มต้น {DEFAULT_MAX_HOPS} รอบ",
                       node=comp[0])

    if not boxes:
        issues.add("warning", "NO_BOX", "ผังยังไม่มีกล่อง")

    # every box/gate that can (directly or indirectly) send something into each gate:
    # "AND, every piece" waits until none of these still has work for the story
    reverse: dict[str, set[str]] = defaultdict(set)
    for a, outs in graph.items():
        for b in outs:
            reverse[b].add(a)
    upstream: dict[str, list[str]] = {}
    for gid in gates:
        seen: set[str] = set()
        todo = list(reverse.get(gid, ()))
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            todo.extend(reverse.get(x, ()))
        seen.discard(gid)
        upstream[gid] = sorted(seen)
    # 📝 โจทย์ทีม → 🔌 / 📋 (item 250): nothing flows along that pipe, the box reads the gate's text for every story
    prompt_gates = {gid for gid, g in gates.items() if g["type"] == "paste" and g["config"].get("mode") == "prompt"}
    # its example files (owner 2 Dec 2026: "ทีมอยากได้แบบ แนบ prompt+ตัวอย่างไปด้วย"): checked as a box's are, and
    # part of each box's files so a new example makes a new box version
    gate_files: dict[str, dict[str, str]] = {}
    pname = {gid: gates[gid]["label"] if gates[gid]["label"].startswith("📝") else f"📝 {gates[gid]['label']}"
             for gid in prompt_gates}  # its name said once with 📝 (a team names it "📝 โจทย์ทีม" too)
    for gid in sorted(prompt_gates):
        gate_files[gid] = {}
        _check_examples(gates[gid]["config"], gates[gid]["label"], gid, gate_files[gid], issues,
                        who=f"เกต {pname[gid]}")
        api_in = [r["box"] for r in routes.get(_key(gid, "out"), [])
                  if (boxes.get(r["box"]) or {}).get("executor", {}).get("type") == "api"]
        unread = [str(x.get("name")) for x in gates[gid]["config"].get("examples") or [] if isinstance(x, dict)
                  and not (str(x.get("name") or "").lower().endswith((".md", ".txt"))
                           or isinstance(x.get("text"), dict) and x["text"].get("words"))]
        if api_in and unread:
            issues.add("warning", "PROMPT_EXAMPLES", f"เกต {pname[gid]}: กล่อง 🔌 ส่ง API ส่งได้แค่ตัวหนังสือ "
                       f"ตัวอย่าง {', '.join(unread)} ไปแค่ใน zip ของ 📋 รวมโจทย์", node=gid)
    for gid in sorted(prompt_gates):
        for r in routes.get(_key(gid, "out"), []):
            if (boxes.get(r["box"]) or {}).get("executor", {}).get("type") not in CHAT_TYPES:
                issues.add("error", "PROMPT_GATE", f"{pname[gid]} ต่อเข้าได้เฉพาะกล่อง 🔌 ส่ง API หรือ 📋 รวมโจทย์ "
                           f"({stop_label[r['box']]} ไม่ใช่)", node=gid)
        if not routes.get(_key(gid, "out")):
            issues.add("warning", "PROMPT_GATE", f"{pname[gid]} ยังไม่ได้ต่อท่อเข้ากล่องไหน", node=gid)
    for bid, b in boxes.items():
        if b["executor"].get("type") not in CHAT_TYPES:
            continue
        given = sorted({gid for gid in prompt_gates for r in routes.get(_key(gid, "out"), []) if r["box"] == bid})
        if len(given) != 1:
            issues.add("error", "PROMPT_GATE", f"กล่อง {b['label']}: ต้องมีท่อจากเกต 📝 โจทย์ทีม เข้ากล่องนี้หนึ่งเส้น "
                       f"(ตอนนี้ {len(given)} เส้น)", node=bid)
        else:
            b["prompt_gate"] = given[0]
            b["files"]["AGENTS.md"] = _md_digest(gates[given[0]]["config"].get("text") or "")
            b["files"].update(gate_files[given[0]])
    for gid, g in gates.items():
        ins = [p["id"] for p in g["inputs"]]
        connected = [p for p in ins if any(r["box"] == gid and r["port"] == p for lst in routes.values() for r in lst)]
        if g["type"] == "not":
            wired = connected or f"{gid}:out" in routes
            if wired:
                issues.add("error", "NOT_UNFINISHED",
                           f"เกต NOT ({g['label']}) ยังทำไม่เสร็จ (ยังหากรณีใช้งานไม่ได้) ผังที่ต่อท่อเข้า NOT จึงยังรันไม่ได้", node=gid)
            else:
                issues.add("info", "NOT_UNFINISHED", f"เกต NOT ({g['label']}) วางไว้ลองไอเดียได้ แต่ยังใช้งานจริงไม่ได้", node=gid)
            continue
        if g["type"] == "store" and g["config"].get("manual") and not connected:
            # ✋ ใช้เก็บสำเนาด้วยมือ (phase 7 item 120, Codex 17 Nov 2026: 26 backup stores, each "ยังไม่มีท่อเข้า"): no
            # pipe in on purpose, said as information; a store that takes work as it runs still warns
            issues.add("info", "STORE_MANUAL", f"📥 {g['label']} ใช้เก็บสำเนาด้วยมือ ไม่ต้องมีท่อเข้า", node=gid)
        elif not (g["type"] in ("clock", "receive", "backup") or (g["type"] == "paste" and g["config"].get("mode") == "prompt"))                 and not connected:
            issues.add("warning", "GATE_UNUSED", f"เกต {g['label']} ยังไม่มีท่อเข้า", node=gid)
        if g.get("split") and connected:
            loose = [p["name"] for p in g["inputs"] if f"{gid}:o_{p['id']}" not in routes]
            if loose:
                issues.add("warning", "AND_OUT_LOOSE", f"เกต {g['label']}: ขาออก {', '.join(loose)} ยังไม่ได้ต่อท่อ "
                                                       "ของที่มาทางขานั้นจะไม่ไปกล่องถัดไป (เป็นผลลัพธ์ที่เกต)", node=gid)
        if g["type"] == "receive" and f"{gid}:out" not in routes:
            issues.add("warning", "GATE_UNUSED", f"ช่องรับ {g['label']} ยังไม่ได้ต่อท่อออกไปกล่องไหน ของที่รับมาจะเป็นผลลัพธ์ทันที", node=gid)
        if g["type"] == "send" and str(g["config"].get("factory") or "").strip() == str(flow.get("name") or "").strip() \
                and flow.get("name"):
            issues.add("error", "SEND_TO_SELF", f"{g['label']} ส่งกลับเข้าโรงงานตัวเอง ใช้ท่อธรรมดาต่อแทน", node=gid)
        if g["type"] == "store" and g["config"].get("mode") == cabinet_rules.MODE:
            # 🗂 ตู้เอกสาร (phase 7 item 256): it sends by itself, only through ONE "ส่งไปโรงงานอื่น" (it counts what that
            # factory has not started of what went there)
            outs = routes.get(f"{gid}:out", [])
            to = {r["box"] for r in outs}
            sends = [d for d in to if (gates.get(d) or {}).get("type") == "send"]
            if not outs:
                issues.add("warning", "CABINET_NO_SEND", f"🗂 {g['label']} ยังไม่ได้ต่อท่อออกไปเกต 'ส่งไปโรงงานอื่น' "
                                                         "ข่าวจะรออยู่ในตู้ ไม่ไปไหน", node=gid)
            elif len(to) != 1 or len(sends) != 1:
                issues.add("error", "CABINET_OUT", f"🗂 {g['label']}: ท่อออกต้องไปเกต 'ส่งไปโรงงานอื่น' เกตเดียวเท่านั้น "
                                                   "(ตู้ส่งเองเมื่อโรงงานปลายทางว่าง จึงต้องรู้ว่าส่งไปโรงงานไหน)", node=gid)
        if g["type"] == "timeout" and len(connected) < 2:
            issues.add("warning", "GATE_TIMEOUT_HALF", f"เกตจับเวลา {g['label']} ต้องต่อทั้งขา 'เริ่มนับ' และ 'มาแล้ว'", node=gid)

    # a 📥 store piped beside the real line to the same box is a backup done the old way (phase 7 item 185: Part 2's
    # 12 "backup" stores kept the pieces waiting at the boxes before them forever): said, with the box made for it
    reach_memo: dict[str, set[str]] = {}

    def reach(node: str, seen: frozenset[str] = frozenset()) -> set[str]:
        """the boxes a piece leaving node gets to, through the gates in between"""
        if node in boxes:
            return {node}
        if node in reach_memo:
            return reach_memo[node]
        if node in seen:
            return set()
        out = {b for k, lst in routes.items() if k.split(":", 1)[0] == node for r in lst for b in reach(r["box"], seen | {node})}
        reach_memo[node] = out
        return out

    for gid, g in gates.items():
        if g["type"] != "store":
            continue
        feeds = reach(gid)
        beside = feeds and any(r["box"] == gid and feeds & {b for o in lst if o["box"] != gid for b in reach(o["box"])}
                               for lst in routes.values() for r in lst)
        if beside:
            issues.add("warning", "STORE_AS_BACKUP",
                       f"📥 {g['label']} ต่อท่อคู่กับทางหลักไปกล่องเดียวกัน (ใช้แบ็กอัปแบบเก่า) งานจะค้างรอส่งเข้ากล่องนี้ · "
                       "แบ็กอัปให้วาง 🗄 กล่อง Backup แทน ไม่ต้องต่อท่อ แล้วกด 🗄 แบ็กอัป ที่ 📦 ของกล่องนั้น", node=gid)

    return {
        "boxes": boxes,
        "gates": gates,
        "routes": routes,
        "upstream": upstream,
        "entries": sorted(entries),
        "entry_ports": sorted(entry_ports),
        "sinks": sorted(sinks),
        "issues": issues.items,
        "ok": not issues.has_error,
    }


def for_editor(r: dict[str, Any]) -> dict[str, Any]:
    """The check as the editor shows it (POST /api/compile, and the team web's own check): each box's name and
    place only, not its whole work. A box's work holds its Agent's AGENTS.md, so a big factory's answer was ~3 MB
    of text on every edit (phase 7 item 87, owner 16 Nov 2026: big factories load slowly on the team web)."""
    return {**r, "boxes": {k: {"label": b["label"], "path": b["path"]} for k, b in r["boxes"].items()}}


_MD_SHA: dict[str, str] = {}


def _md_digest(text: str) -> str:
    """sha256 of an AGENTS.md: the same texts come back on every edit's check (126 of ~50 KB on a big factory)."""
    d = _MD_SHA.get(text)
    if d is None:
        if len(_MD_SHA) > 2000:
            _MD_SHA.clear()
        d = _MD_SHA[text] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return d


def panel_refs(executor: dict[str, Any]) -> list[dict[str, Any]]:
    """The two blobs of a box's control panel (phase 4): the controls, and the values + presets."""
    p = executor.get("panel")
    if not isinstance(p, dict):
        return []
    return [{"name": f"แผงควบคุม/{k}", **p[k]} for k in ("controls", "values") if isinstance(p.get(k), dict)]


def _check_panel_ref(ex: dict[str, Any], label: str, nid: str, files: dict[str, str], issues: Issues) -> None:
    p = ex.get("panel")
    if p is None:
        return
    sha = re.compile(r"[0-9a-f]{64}")
    if not isinstance(p, dict) or not all(isinstance(p.get(k), dict) and isinstance(p[k].get("sha256"), str)
                                          and sha.fullmatch(p[k]["sha256"]) for k in ("controls", "values")):
        issues.add("error", "PANEL_REF", f"กล่อง {label}: แผงควบคุมต้องอ้างไฟล์รายการปุ่มและไฟล์ค่าด้วย sha256", node=nid)
        return
    files["แผงควบคุม/รายการปุ่ม"] = p["controls"]["sha256"]
    files["แผงควบคุม/ค่า"] = p["values"]["sha256"]


def has_program(executor: dict[str, Any]) -> bool:
    """A box with code of its own that reads its job folder (ports.json): its Python, the form's rules, the check."""
    t = executor.get("type")
    return bool(t in SCRIPT_TYPES and executor.get("scripts")
                or t in ("agent", "agent-python") and (executor.get("answer") == "form" and (executor.get("form") or {}).get("rules")
                                                       or isinstance(executor.get("check"), dict)))


def pdf_text_name(name: str) -> str:
    """The text the server read out of an example PDF sits next to it: ข่าว.pdf → ข่าว.pdf.txt"""
    return f"{name}.txt"


def file_refs(executor: dict[str, Any]) -> list[dict[str, Any]]:
    """Uploaded files a box needs (stored by sha256): scripts for python / agent-python, example files
    (and the text read out of example PDFs) for agent / agent-python."""
    t = executor.get("type")
    refs = [f for f in executor.get("scripts") or [] if isinstance(f, dict)] if t in SCRIPT_TYPES else []
    if t in ("agent", "agent-python"):
        refs += panel_refs(executor)
        if executor.get("answer") == "form":  # the form mode's schema and rules (phase 7 item 80)
            refs += [f for f in ((executor.get("form") or {}).get(k) for k in ("schema", "rules")) if isinstance(f, dict)]
        if isinstance(executor.get("check"), dict):  # 🔎 ตัวตรวจหลังงาน (phase 7 item 85)
            refs.append(executor["check"])
        refs += example_refs(executor.get("examples"))
    return refs


def example_refs(examples: Any) -> list[dict[str, Any]]:
    """The stored files of a list of example files: each file, and the text the Server read out of a PDF beside it
    (a box's executor["examples"], a 📝 โจทย์ทีม gate's config["examples"])."""
    refs: list[dict[str, Any]] = []
    for f in examples if isinstance(examples, list) else []:
        if isinstance(f, dict):
            refs.append(f)
            if isinstance(f.get("text"), dict):
                refs.append({"name": pdf_text_name(str(f.get("name"))), **f["text"]})
    return refs


def _check_examples(ex: dict[str, Any], label: str, nid: str, files: dict[str, str], issues: Issues,
                    who: str = "") -> None:
    """The example files of a box (ex = its executor) or of a 📝 โจทย์ทีม gate (ex = its config, who = "เกต …")."""
    who = who or f"กล่อง {label}"
    examples = ex.get("examples")
    if examples is None:
        return
    if not isinstance(examples, list):
        issues.add("error", "EXAMPLE_FILE", f"{who}: ไฟล์ตัวอย่างต้องเป็นรายการ", node=nid)
        return
    if len(examples) > EXAMPLES_MAX:
        issues.add("error", "EXAMPLES_TOO_MANY", f"{who} มีไฟล์ตัวอย่าง {len(examples)} ไฟล์ (ได้ไม่เกิน {EXAMPLES_MAX})", node=nid)
    names: set[str] = set()
    total = words = 0  # bytes of all the files · of the text in them (what the AI reads; a picture is not)
    for f in examples:
        name = f.get("name") if isinstance(f, dict) else None
        digest = f.get("sha256") if isinstance(f, dict) else None
        ext = ("." + name.rsplit(".", 1)[-1].lower()) if isinstance(name, str) and "." in name else ""
        # no comma: Codex takes several images as one comma-separated value
        if not isinstance(name, str) or SCRIPT_NAME_BAD.search(name) or "," in name or name.strip(" .") != name:
            issues.add("error", "EXAMPLE_NAME", f"{who}: ชื่อไฟล์ตัวอย่างไม่ถูกต้อง ห้ามมี / \\ หรือ , ({name})", node=nid)
            continue
        if ext not in EXAMPLE_EXT:
            issues.add("error", "EXAMPLE_TYPE", f"{who}: ไฟล์ตัวอย่าง {name} ต้องเป็น md, txt, pdf, jpg หรือ png", node=nid)
            continue
        if not (isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)):
            issues.add("error", "EXAMPLE_FILE", f"{who}: ไฟล์ตัวอย่าง {name} ไม่มี sha256", node=nid)
            continue
        placed = [name]
        text = f.get("text")
        if ext == ".pdf" and isinstance(text, dict):
            if not (isinstance(text.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", text["sha256"])):
                issues.add("error", "EXAMPLE_FILE", f"{who}: ข้อความของ {name} ไม่มี sha256", node=nid)
                continue
            placed.append(pdf_text_name(name))
        if any(p.lower() in names for p in placed):
            issues.add("error", "EXAMPLE_DUP", f"{who} มีไฟล์ตัวอย่างชื่อซ้ำ: {name}", node=nid)
            continue
        names.update(p.lower() for p in placed)
        files[f"{EXAMPLES_DIR}/{name}"] = digest
        if len(placed) > 1:
            files[f"{EXAMPLES_DIR}/{placed[1]}"] = text["sha256"]
        total += int(f.get("size") or 0) if isinstance(f.get("size"), int) else 0
        read = f if ext in (".md", ".txt") else text if len(placed) > 1 and text.get("words") else {}
        words += read["size"] if isinstance(read.get("size"), int) else 0
    if len(examples) > EXAMPLES_MANY or total > EXAMPLES_BIG:
        issues.add("warning", "EXAMPLES_BIG",
                   f"{who} มีไฟล์ตัวอย่าง {len(examples)} ไฟล์ รวม {total / 1024 / 1024:.1f} MB "
                   "ทุกไฟล์ถูกส่งไปทุกงาน ยิ่งเยอะยิ่งช้าและเปลืองโควตา (แนะนำ 2–5 ไฟล์แบบสั้น)", node=nid)
    if ex.get("type") in ("agent", "agent-python") and ex.get("answer") != "form" and words > EXAMPLES_READ:  # (a gate has no type)
        issues.add("warning", "EXAMPLES_CUT",
                   f"{who}: ไฟล์ตัวอย่างรวม {words / 1024:.0f} KB เกิน {EXAMPLES_READ // 1024} KB AI อาจอ่านไม่ครบ "
                   f"(ถ้าเปิดรวดเดียวจะเห็นราว {100 * EXAMPLES_READ // words}% · ยิ่งเกินมาก ยิ่งเห็นน้อยลง) "
                   "ถ้าอยากให้อ่านครบ ใช้โหมด 🧠 AI คิดอย่างเดียว หรือลดไฟล์ตัวอย่างลง", node=nid)


def _check_executor(ex: dict[str, Any], label: str, nid: str, requires: list[str], issues: Issues) -> dict[str, str]:
    """Check what is attached to a box; add the AI tool to `requires`; return {file name: sha256}."""
    t = ex.get("type")
    files: dict[str, str] = {}
    # Work (makes things, the default) or QC (checks what it gets and gives a score)
    role = ex.get("role", "work")
    if role not in ROLES:
        issues.add("error", "ROLE", f"กล่อง {label}: ชนิดกล่องต้องเป็น work หรือ qc ({role})", node=nid)
    elif role == "qc" and t not in ("agent", "python", "agent-python"):
        issues.add("error", "ROLE", f"กล่อง {label} เป็นกล่อง QC ได้เฉพาะเมื่อแปะ Agent หรือ Python", node=nid)
    # "อนุญาตให้ออกเน็ต" (off by default): web search for the agent of this box only
    internet = ex.get("internet", False)
    if not isinstance(internet, bool):
        issues.add("error", "INTERNET", f"กล่อง {label}: สวิตช์ออกเน็ตต้องเป็นเปิดหรือปิด", node=nid)
    elif internet and t not in ("agent", "agent-python"):
        issues.add("warning", "INTERNET_UNUSED", f"กล่อง {label} เปิดสวิตช์ออกเน็ต แต่ไม่ได้แปะ Agent (สวิตช์ไม่มีผล)", node=nid)
    # "เครื่องมือเสริมของ AI" (phase 7 item 73): absent = everything of the machine (boxes made before), a list = only those
    extras = ex.get("extras")
    if extras is not None and (not isinstance(extras, list) or any(e not in EXTRAS for e in extras)):
        issues.add("error", "EXTRAS", f"กล่อง {label}: เครื่องมือเสริมต้องเป็น {', '.join(EXTRAS)} ({extras})", node=nid)
    # how many KB of the input files go into the prompt (phase 7 item 80; 0 = none)
    kb = ex.get("attach_kb")
    if kb is not None and (not isinstance(kb, (int, float)) or isinstance(kb, bool) or not 0 <= kb <= 2000):
        issues.add("error", "ATTACH_KB", f"กล่อง {label}: งบแนบแฟ้มรับเข้าต้องเป็นตัวเลข 0–2000 KB ({kb})", node=nid)
    # "ตอบเป็นแบบฟอร์ม" (phase 7 item 80, round 2): one answer that fits the box's schema, no tools, files by the worker
    answer = ex.get("answer")
    if answer is not None and answer != "form":
        issues.add("error", "ANSWER", f"กล่อง {label}: วิธีตอบต้องเป็น form หรือไม่ตั้ง ({answer})", node=nid)
    elif answer == "form":
        form = ex.get("form") if isinstance(ex.get("form"), dict) else {}
        if t not in ("agent", "agent-python"):
            issues.add("error", "FORM_KIND", f"กล่อง {label}: AI คิดอย่างเดียว (ตอบเป็นแบบฟอร์ม) ใช้ได้เฉพาะกล่อง Agent", node=nid)
        # (no check of the box's provider: the run picks the AI, and the form mode works with Codex and Claude,
        # phase 7 item 105)
        # with the internet switch the AI may search the web and nothing else (phase 7 item 183, worker._run_form)
        # the example files go with the prompt: text in it, pictures with it (phase 7 item 125, worker.form_examples);
        # only a PDF with no text read out of it (a scan) cannot go. Which files: phase 7 item 120
        names = [str(f.get("name")) for f in ex.get("examples") or [] if isinstance(f, dict) and f.get("name")
                 and str(f["name"]).lower().endswith(".pdf")
                 and not (isinstance(f.get("text"), dict) and f["text"].get("words"))] \
            if isinstance(ex.get("examples"), list) else []
        if names:
            shown = ", ".join(names[:6]) + (f" และอีก {len(names) - 6} ไฟล์" if len(names) > 6 else "")
            issues.add("warning", "FORM_EXAMPLES",
                       f"กล่อง {label} (AI คิดอย่างเดียว): ไฟล์ตัวอย่าง PDF ที่ไม่มีข้อความอ่านออก (อาจเป็นภาพสแกน) "
                       f"ส่งให้ AI ไม่ได้ในโหมดนี้ ไม่ได้ส่งไป {len(names)} ไฟล์: {shown} "
                       "(แปลงเป็นภาพ .png หรือข้อความ .md แล้วแนบแทน)", node=nid)
        for key, ext in (("schema", ".json"), ("rules", ".py")):
            ref = form.get(key)
            if ref is None and key == "rules":
                continue
            name = ref.get("name") if isinstance(ref, dict) else None
            digest = ref.get("sha256") if isinstance(ref, dict) else None
            if not isinstance(name, str) or not name.lower().endswith(ext) or SCRIPT_NAME_BAD.search(name) or name.strip(" .") != name                     or not (isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)):
                issues.add("error", "FORM_FILE", f"กล่อง {label}: AI คิดอย่างเดียว (ตอบเป็นแบบฟอร์ม) ต้องมีไฟล์ {key} ({ext})", node=nid)
            else:
                files[f"{TOOLS_FORM}/{name}"] = digest
    # "🔗 ANVIL ใส่ลิงก์ให้" (phase 7 item 268): absent = the AI types its links as before · "anvil" = it never does,
    # the worker gives it ids and puts the links back (worker.LinkTable) · the form mode only, where the worker builds
    # the prompt from the files; only a worker version that knows it may take the job
    links = ex.get("links")
    if links is not None and links != "anvil":
        issues.add("error", "LINKS", f"กล่อง {label}: 🔗 ANVIL ใส่ลิงก์ให้ ต้องเป็น anvil หรือไม่ตั้ง ({links})", node=nid)
    elif links == "anvil":
        if ex.get("answer") != "form":
            issues.add("error", "LINKS", f"กล่อง {label}: 🔗 ANVIL ใส่ลิงก์ให้ ใช้ได้เฉพาะกล่อง 🧠 AI คิดอย่างเดียว", node=nid)
        elif LINK_IDS_TAG not in requires:
            requires.append(LINK_IDS_TAG)
    if t == "none":
        issues.add("warning", "NOTHING_ATTACHED",
                   f"กล่อง {label} ยังไม่มี Agent (ปืนไม่มีกระสุน) ตอนรันจะส่งของผ่านไปเฉยๆ", node=nid)
    if t in AGENT_TYPES:
        provider = ex.get("provider") or "codex"
        if provider not in ("codex", "claude"):
            issues.add("error", "PROVIDER", f"กล่อง {label} ใช้ AI ที่ไม่รู้จัก: {provider}", node=nid)
        elif provider not in requires:
            requires.append(provider)  # only machines that have this AI tool may take the job
    if t == "llm-cli" and not (ex.get("prompt") or "").strip():
        issues.add("warning", "PROMPT_EMPTY", f"กล่อง AI {label} ยังไม่มีคำสั่งงาน", node=nid)
    if t in ("agent", "agent-python"):
        text = ex.get("agents_md")
        if not isinstance(text, str) or not text.strip():
            issues.add("error", "AGENTS_MD_EMPTY", f"กล่อง {label} ยังไม่มี AGENTS.md", node=nid)
        else:
            files["AGENTS.md"] = _md_digest(text)
            if len(text) > AGENTS_MD_LONG:
                issues.add("warning", "AGENTS_MD_LONG",
                           f"AGENTS.md ของกล่อง {label} ยาว {len(text):,} ตัวอักษร AI อาจลืมช่วงกลาง ลองตัดให้สั้นลง", node=nid)
        _check_examples(ex, label, nid, files, issues)
        _check_panel_ref(ex, label, nid, files, issues)
    if t in CHAT_TYPES:  # the prompt comes from a 📝 โจทย์ทีม gate (checked with the pipes, PROMPT_GATE)
        if t == "api":
            provider, model = ex.get("provider"), ex.get("model")
            if provider not in CHAT_MODELS:
                issues.add("error", "API_PROVIDER", f"กล่อง {label}: ต้องเลือกเจ้าของ AI ({', '.join(CHAT_PROVIDERS.values())})", node=nid)
            elif model not in CHAT_MODELS[provider]:
                issues.add("error", "API_MODEL", f"กล่อง {label}: โมเดล {model} ยังไม่มีราคาใน ANVIL "
                           f"(ใช้ได้: {', '.join(CHAT_MODELS[provider])})", node=nid)
            if CHAT_API_TAG not in requires:
                requires.append(CHAT_API_TAG)  # a worker version that knows the 🔌 box
    if t == "docs":
        if ex.get("refresh") not in (None, "missing", "always"):
            issues.add("error", "DOCS_REFRESH", f"กล่อง {label}: การโหลดซ้ำต้องเป็น missing หรือ always ({ex.get('refresh')})", node=nid)
    if t in SCRIPT_TYPES:
        scripts = ex.get("scripts")
        if not isinstance(scripts, list) or not scripts:
            issues.add("error", "SCRIPTS_EMPTY", f"กล่อง {label} ยังไม่ได้อัปโหลดสคริปต์ .py", node=nid)
            scripts = []
        for f in scripts:
            name = f.get("name") if isinstance(f, dict) else None
            digest = f.get("sha256") if isinstance(f, dict) else None
            if not isinstance(name, str) or not name.lower().endswith(".py") or SCRIPT_NAME_BAD.search(name) \
                    or name.strip(" .") != name:
                issues.add("error", "SCRIPT_NAME", f"กล่อง {label}: ชื่อสคริปต์ต้องเป็นไฟล์ .py ไม่มี / หรือ \\ ({name})", node=nid)
                continue
            if not (isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)):
                issues.add("error", "SCRIPT_FILE", f"กล่อง {label}: สคริปต์ {name} ไม่มี sha256", node=nid)
                continue
            if name.lower() in {k.lower() for k in files}:
                issues.add("error", "SCRIPT_DUP", f"กล่อง {label} มีสคริปต์ชื่อซ้ำ: {name}", node=nid)
                continue
            files[name] = digest
        # packages the scripts import (found by the editor from the import lines, pyscan.needed_packages):
        # only machines that have every one of them may take the job
        packages = ex.get("packages") or []
        if not isinstance(packages, list):
            packages = []
            issues.add("error", "PACKAGE_NAME", f"กล่อง {label}: รายชื่อแพ็กเกจต้องเป็นรายการ", node=nid)
        for p in packages:
            if not (isinstance(p, str) and PACKAGE_NAME.fullmatch(p)):
                issues.add("error", "PACKAGE_NAME", f"กล่อง {label}: ชื่อแพ็กเกจไม่ถูกต้อง ({p})", node=nid)
            elif f"py:{p}" not in requires:
                requires.append(f"py:{p}")
        if t == "python" and scripts:
            main = ex.get("main")
            if not main:
                issues.add("error", "SCRIPT_MAIN", f"กล่อง {label} ยังไม่ได้เลือกไฟล์หลัก", node=nid)
            elif main not in files:
                issues.add("error", "SCRIPT_MAIN", f"กล่อง {label}: ไม่พบไฟล์หลัก {main} ในสคริปต์ที่อัปโหลด", node=nid)
    # 🔎 ตัวตรวจหลังงาน (phase 7 item 85, Codex 16 Nov 2026): code that checks an ordinary Agent box's work before it goes on
    chk = ex.get("check")
    if chk is not None:
        name = chk.get("name") if isinstance(chk, dict) else None
        digest = chk.get("sha256") if isinstance(chk, dict) else None
        if t not in ("agent", "agent-python"):
            issues.add("error", "CHECK_KIND", f"กล่อง {label}: ตัวตรวจหลังงานใช้ได้เฉพาะกล่อง Agent", node=nid)
        elif ex.get("answer") == "form":
            issues.add("error", "CHECK_FORM",
                       f"กล่อง {label} (AI คิดอย่างเดียว): ใช้กติกาของกล่อง (after) ตรวจแทนตัวตรวจหลังงาน", node=nid)
        elif not isinstance(name, str) or not name.lower().endswith(".py") or SCRIPT_NAME_BAD.search(name) \
                or name.strip(" .") != name or not (isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)):
            issues.add("error", "CHECK_FILE", f"กล่อง {label}: ตัวตรวจหลังงานต้องเป็นไฟล์ .py ที่อัปโหลดแล้ว ({name})", node=nid)
        elif name.lower() in {k.lower() for k in files}:
            issues.add("error", "CHECK_DUP", f"กล่อง {label}: ตัวตรวจหลังงานชื่อซ้ำกับสคริปต์ของกล่อง ({name})", node=nid)
        else:
            files[f"{TOOLS_FORM}/{name}"] = digest
    return files


# fixed ports per gate type: inputs ("many" = 2 or more, any ids), outputs
GATE_PORTS: dict[str, tuple[Any, list[str]]] = {
    "or": ("many", ["out"]),
    "and": ("many", ["out"]),
    "xor": ("many", ["out"]),
    "timeout": (["start", "arrived"], ["late"]),
    "buffer": (["in", "release"], ["out"]),
    "filter": (["in"], ["pass", "fail"]),
    # phase 7 item 242, ⑂ แยกทาง (owner 1 Dec 2026: "ถ้ามัน output เดียว แล้วไปแยกที่ if เอา ว่า บกเลือกใคร"): one value
    # the piece carries picks the way. Each way out is named after the value it takes (any ids, at least one);
    # "other" takes the rest: no value, two different values, or a value no way is named after (gates.switch_way)
    "switch": (["in"], ["other"]),
    "valve": (["in"], ["out"]),
    "clock": ([], ["tick"]),
    "delay": (["in"], ["out"]),
    "not": (["in"], ["out"]),  # placeholder: can be drawn, cannot run while connected
    # phase 7 10C, pipes to other factories (owner 9 Nov 2026: "ควรมีท่อที่ต่อ input output ไปโรงงานอื่นได้ด้วยนะ"):
    # send = what flows in goes to the inbox of another factory · receive = that inbox, a start of this flow
    "send": (["in"], []),
    "receive": ([], ["out"]),
    # phase 7 item 43, 🛢 ถังจำ: seen before (by the keys set) = "dup", else "new" (memory.py)
    "memory": (["in"], ["new", "dup"]),
    # phase 7 item 191, 🎫 จองคิว (owner 25 Nov 2026: "มันคนละคอนเซปกันนะ แยกกล่องจะดีกว่า"): a list comes in, the first
    # items no one has taken yet leave by "got" one by one (written into the bucket), none left = "none" (memory.claim)
    "claim": (["in"], ["got", "none"]),
    # phase 7 item 49, 📥 กล่องเก็บของ (owner 11 Nov 2026: "พอไหลมา ก็เก็บไว้ที่กล่องนี้ เป็น database ชนิดนึง" ·
    # "ถ้าฉันอยากใช้ของในกล่องนั้นอะ … มันควรไหลออกไปได้นะ"): what comes in stays here over every run; it leaves by
    # "out" only when someone presses "ปล่อยออก" (stock.take with source = this gate)
    "store": (["in"], ["out"]),
    # phase 7 item 163, 🗄 กล่อง Backup (owner 19 Nov 2026: "กล่องเก็บของ ตอนนี้มันทำหลายหน้าที่เกิน … ฉันอยากเพิ่มกล่อง
    # Backup มาต่างหาก" · "โดยไม่ต้องต่อท่อ" · "เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ"): no pipe in or out. A copy of a
    # finished piece is put here by hand (stock.backup) and goes back to where it sat by hand (stock.restore)
    "backup": ([], []),
    # phase 7 item 250, 📝 แปะข้อความ: the ports of each kind are in PASTE_MODES (this is the "answer" kind's)
    "paste": (["in"], ["out"]),
}
# newer / older: how old a date is, in days ("อายุไม่เกิน N วัน" / "เก่ากว่า N วัน", phase 7 item 43)
FILTER_OPS = {"=", "!=", ">", ">=", "<", "<=", "contains", "exists", "newer", "older"}


# 🏷 stickers (owner 27 Nov 2026: "มันไม่มีฟังค์ชั่นอะไร แค่ใช้เป็นเหมือนสติ๊กเกอร์ แปะไว้ในผังเฉยๆ"): a mark stuck on the canvas,
# no ports, no pipes, never part of a run. sticker = {"mark": one of these, "color": "#rrggbb" (missing = the mark's own)}
STICKER_MARKS = ("check", "cross", *"0123456789", "good", "normal", "bad", "pass", "fail", "fixing", "note")
STICKER_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
STICKER_SIZE = (20, 400)  # px tall when resized (missing = its usual size), the editor's STICKER_MIN / STICKER_MAX
# 📝 a post-it (owner 29 Nov 2026: "แปะแล้ว พิมพ์ข้อความเข้าไปในโพสอิทได้"): any width and height, and what is written on it
NOTE_SIZE = (60, 800)     # px wide and tall, the editor's NOTE_MIN / NOTE_MAX
NOTE_TEXT_MAX = 2000      # letters, the editor's NOTE_TEXT_MAX
STICKER_KEYS = {"mark", "color", "size", "width", "text"}


def sticker_problem(n: dict[str, Any]) -> str | None:
    """What is wrong with a sticker node, in Thai (None = fine)."""
    s = n.get("sticker")
    if not isinstance(s, dict):
        return "ไม่มีข้อมูลว่าเป็นสติ๊กเกอร์อะไร"
    if set(s) - STICKER_KEYS:
        return f"มีช่องที่ไม่รู้จัก: {', '.join(sorted(set(s) - STICKER_KEYS))}"
    if s.get("mark") not in STICKER_MARKS:
        return f"ไม่รู้จักสติ๊กเกอร์แบบ {s.get('mark')!r}"
    if "color" in s and not (isinstance(s["color"], str) and STICKER_COLOR.fullmatch(s["color"])):
        return "สีต้องเป็นแบบ #rrggbb"
    note = s["mark"] == "note"
    low, high = NOTE_SIZE if note else STICKER_SIZE
    for key in ("size", "width") if note else ("size",):
        v = s.get(key, low)
        if not (isinstance(v, int) and not isinstance(v, bool) and low <= v <= high):
            return f"{'ความกว้าง' if key == 'width' else 'ขนาด'}ต้องเป็นเลขเต็ม {low}–{high}"
    if not note and ("width" in s or "text" in s):
        return "ความกว้างกับข้อความใส่ได้เฉพาะโพสอิท"
    if "text" in s and not (isinstance(s["text"], str) and len(s["text"]) <= NOTE_TEXT_MAX):
        return f"ข้อความบนโพสอิทต้องเป็นตัวหนังสือ ยาวไม่เกิน {NOTE_TEXT_MAX} ตัว"
    if n.get("inputs") or n.get("outputs"):
        return "สติ๊กเกอร์ไม่มีพอร์ต"
    return None


PICTURE_HOURS = (3, 720)  # 🖼 ลบรูปหลัง N ชม. (phase 8 item 283): more than blobs.DROP_IDLE, at most 30 days


def picture_hours_problem(v: Any) -> str | None:
    low, high = PICTURE_HOURS
    if isinstance(v, int) and not isinstance(v, bool) and low <= v <= high:
        return None
    return f"ลบรูปหลังกี่ชั่วโมง ต้องเป็นเลขเต็ม {low}–{high} (ไม่ตั้ง = เก็บรูปไว้)"


def _gate_config_problem(gtype: str, cfg: dict[str, Any]) -> str | None:
    def pos_int(v):
        return isinstance(v, int) and not isinstance(v, bool) and v >= 1
    if "picture_hours" in cfg and cfg["picture_hours"] is not None:
        if gtype != "store":
            return "ลบรูปหลังกี่ชั่วโมง ตั้งได้เฉพาะ 📥 กล่องเก็บของ"
        if problem := picture_hours_problem(cfg["picture_hours"]):
            return problem
    if gtype == "store" and cfg.get("mode") is not None:
        # 🗂 ตู้เอกสาร (phase 7 item 256): a store of the other kind, its settings in cabinet_rules
        if cfg["mode"] != cabinet_rules.MODE:
            return "กล่องเก็บของมีแบบเดียวที่ตั้งได้: cabinet (🗂 ตู้เอกสาร)"
        return cabinet_rules.config_problem(cfg)
    if gtype == "store" and not isinstance(cfg.get("manual", False), bool):
        return "ใช้เก็บสำเนาด้วยมือ ต้องเป็นใช่หรือไม่ใช่"
    if gtype == "and" and cfg.get("mode", "pair") not in ("pair", "all"):
        return "โหมดต้องเป็น pair (คู่) หรือ all (ครบทุกชิ้น)"
    if gtype in ("timeout", "delay") and not pos_int(cfg.get("seconds")):
        return "ต้องตั้งเวลาเป็นวินาที (จำนวนเต็มตั้งแต่ 1)"
    if gtype == "buffer":
        if not pos_int(cfg.get("size")):
            return "ต้องตั้งจำนวนที่สะสม (ตั้งแต่ 1)"
        if cfg.get("scope", "run") not in ("run", "flow"):
            return "ขอบเขตต้องเป็น run (ในรอบ) หรือ flow (ข้ามรอบ)"
    if gtype == "switch" and not (isinstance(cfg.get("field"), str) and cfg["field"].strip()):
        return "ต้องระบุชื่อป้ายที่จะดู (ชื่อช่องในไฟล์ .json ของชิ้นงาน)"
    if gtype == "filter":
        if not str(cfg.get("field") or "").strip():
            return "ต้องระบุชื่อค่าที่จะตรวจ"
        if cfg.get("op", "=") not in FILTER_OPS:
            return "ตัวเปรียบเทียบไม่ถูกต้อง"
        if cfg.get("op") in ("newer", "older"):
            v = cfg.get("value")
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                return "จำนวนวันต้องเป็นเลข 0 ขึ้นไป"
    if gtype == "paste":
        if cfg.get("mode") not in PASTE_MODES:
            return "ต้องเลือกว่าเป็น 📝 โจทย์ทีม (prompt) หรือ 📝 วางคำตอบ (answer)"
        if cfg["mode"] == "prompt":
            text = cfg.get("text")
            if not isinstance(text, str) or not text.strip():
                return "ยังไม่ได้แปะโจทย์ของทีม"
            if len(text) > PASTE_TEXT_MAX:
                return f"โจทย์ยาว {len(text):,} ตัวอักษร เกิน {PASTE_TEXT_MAX:,}"
        elif "text" in cfg:
            return "📝 วางคำตอบ ไม่ต้องใส่ข้อความ (คำตอบวางทีละข่าวตอนรัน)"
        elif "examples" in cfg:
            return "📝 วางคำตอบ ไม่มีไฟล์ตัวอย่าง (แนบตัวอย่างที่เกต 📝 โจทย์ทีม)"
    if gtype == "valve" and not isinstance(cfg.get("open", True), bool):
        return "สถานะเริ่มต้นต้องเป็นเปิดหรือปิด"
    if gtype == "clock":
        every, daily = cfg.get("every_minutes"), cfg.get("daily")
        if every is None and not daily:
            return "ต้องตั้ง 'ทุก N นาที' หรือ 'ตามเวลา HH:MM'"
        if every is not None and not pos_int(every):
            return "ทุก N นาที ต้องเป็นจำนวนเต็มตั้งแต่ 1"
        if daily and not (isinstance(daily, str) and len(daily) == 5 and daily[2] == ":"
                          and daily[:2].isdigit() and daily[3:].isdigit()
                          and int(daily[:2]) < 24 and int(daily[3:]) < 60):
            return "เวลาประจำวันต้องเป็น HH:MM เช่น 06:00"
        days = cfg.get("days")
        if days is not None:
            if not isinstance(days, list) or not all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 6
                                                      for x in days):
                return "วันที่ทำงานต้องเป็นเลข 0 (จันทร์) ถึง 6 (อาทิตย์)"
            if not days:
                return "ต้องเลือกวันที่ทำงานอย่างน้อย 1 วัน (หรือไม่ระบุเลย = ทุกวัน)"
    if gtype == "send":
        if not (isinstance(cfg.get("factory"), str) and cfg["factory"].strip()):
            return "ยังไม่ได้เลือกโรงงานปลายทาง"
        if not (isinstance(cfg.get("inbox"), str) and cfg["inbox"].strip()):
            return "ยังไม่ได้เลือกช่องรับของโรงงานปลายทาง"
    if gtype == "receive":
        if not isinstance(cfg.get("autostart", False), bool):
            return "เริ่มรันเองต้องเป็นเปิดหรือปิด"
        f = cfg.get("format")
        if f not in (None, "") and not (isinstance(f, str) and FORMAT_RE.match(f)):
            return "รูปแบบไฟล์ต้องเป็นนามสกุลสั้นๆ เช่น md pdf jpg"
    if gtype == "memory":
        return memory_config_problem(cfg)
    if gtype == "claim":
        return claim_problem(cfg)
    return None


def _strongly_connected(vertices: list[str], graph: dict[str, set[str]]) -> list[list[str]]:
    """Tarjan's algorithm, iterative so very large flows do not hit the recursion limit."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    result: list[list[str]] = []
    counter = 0
    for root in vertices:
        if root in index:
            continue
        work = [(root, iter(sorted(graph.get(root, ()))))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on_stack.add(w)
                    work.append((w, iter(sorted(graph.get(w, ())))))
                    advanced = True
                    break
                if w in on_stack:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                result.append(comp)
    return result
