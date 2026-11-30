"""Flows the owner opens to the team (phase 7 item 3; design: docs/DESIGN-phase7.md sections 3 and 4).

The owner chooses, flow by flow, which ones approved members may open from the team web (by default: none).
A flow not opened to the team does not exist for a member: listing leaves it out and asking for it by name
answers "not found", the same as a name that is not there at all.

    settings {_id: "team_share", names: [flow name, ...]}

What a member gets for a flow is what a ".anvil" file from the owner holds (phase 6): the flow, the library
Agents its boxes hold, and every stored file they name. The team web makes the same bundle out of it, so a
flow opened from the owner's machine and one opened from a file behave the same from there on.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from typing import Any

from pymongo.database import Database

from . import queue as q

SETTING = "team_share"
RENAMES = "flow_renames"  # a factory's old name → its new one (phase 7 item 84): whoever had it open is told where
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_BYTES = 60 * 1024 * 1024  # what one flow may carry to the team web through the tunnel


class ShareError(q.QueueError):
    pass


def shared(db: Database) -> list[str]:
    doc = db.settings.find_one({"_id": SETTING}) or {}
    return [n for n in doc.get("names") or [] if isinstance(n, str)]


def set_shared(db: Database, name: str, on: bool) -> list[str]:
    """Owner: open a flow to the team, or close it again."""
    if on:
        db.settings.update_one({"_id": SETTING}, {"$addToSet": {"names": name}}, upsert=True)
    else:
        db.settings.update_one({"_id": SETTING}, {"$pull": {"names": name}})
    return shared(db)


def renamed(db: Database, old: str, new: str) -> None:
    """A renamed flow stays open to the team under its new name."""
    if old in shared(db):
        db.settings.update_one({"_id": SETTING}, {"$pull": {"names": old}})
        db.settings.update_one({"_id": SETTING}, {"$addToSet": {"names": new}}, upsert=True)


def forget(db: Database, name: str) -> None:
    db.settings.update_one({"_id": SETTING}, {"$pull": {"names": name}})


def rename_note(db: Database, old: str, new: str, by: str) -> None:
    """Remember where a renamed factory went (names it had before follow along to the newest)."""
    db[RENAMES].delete_many({"_id": new})  # the new name is a factory now, not an old name
    db[RENAMES].update_many({"to": old}, {"$set": {"to": new}})
    db[RENAMES].replace_one({"_id": old}, {"_id": old, "to": new, "by": by, "at": q.now()}, upsert=True)


def renamed_to(db: Database, name: str, session: Any = None) -> str | None:
    d = db[RENAMES].find_one({"_id": name}, session=session)
    return d["to"] if d else None


def name_back(db: Database, name: str) -> None:
    """A factory is made under a name another one had before: the name is that factory's now."""
    db[RENAMES].delete_one({"_id": name})


def check_open(db: Database, name: str) -> None:
    if name not in shared(db):
        d = db[RENAMES].find_one({"_id": name})
        if d and d["to"] in shared(db):
            raise ShareError(404, "RENAMED", f"โรงงานนี้เปลี่ยนชื่อเป็น \"{d['to']}\" แล้ว" + (f" (โดย {d['by']})" if d.get("by") else ""),
                             {"new_name": d["to"]})
        raise ShareError(404, "NOT_SHARED", "ไม่พบผังนี้ (หัวหน้าไม่ได้เปิดให้ทีม หรือปิดไปแล้ว)")


# ---------------------------------------------------------------- what a flow carries (as bundle.ts)

def executor_refs(ex: Any) -> list[str]:
    """sha256 of every stored file one box's work holds (bundle.ts executorRefs)."""
    if not isinstance(ex, dict):
        return []
    out: list[Any] = []
    panel = ex.get("panel")
    if isinstance(panel, dict):
        out += [(panel.get("controls") or {}).get("sha256"), (panel.get("values") or {}).get("sha256")]
    for f in ex.get("examples") or []:
        if isinstance(f, dict):
            out.append(f.get("sha256"))
            if isinstance(f.get("text"), dict):
                out.append(f["text"].get("sha256"))
    for f in ex.get("scripts") or []:
        if isinstance(f, dict):
            out.append(f.get("sha256"))
    # the form mode's schema and rules (phase 7 item 80), the code check after the work (item 85): phase 7 item 91
    form = ex.get("form")
    if isinstance(form, dict):
        out += [(form.get(k) or {}).get("sha256") for k in ("schema", "rules") if isinstance(form.get(k), dict)]
    if isinstance(ex.get("check"), dict):
        out.append(ex["check"].get("sha256"))
    return [s for s in out if isinstance(s, str) and SHA_RE.match(s)]


def flow_agents(db: Database, name: str, flow: dict[str, Any]) -> list[dict[str, Any]]:
    """The library Agents the boxes hold (share/state.ts shareState): the factory library's copy (item 203), or the
    box's own."""
    nodes = [n for n in flow.get("nodes") or [] if isinstance(n, dict)]
    ids: list[str] = []
    for n in nodes:
        aid = ((n.get("executor") or {}).get("agent") or {}).get("id")
        if isinstance(aid, str) and aid not in ids:
            ids.append(aid)
    from . import store
    f = store.for_flow(db, name, create=False)
    lib = {a["_id"]: a for a in f.agents.find({"_id": {"$in": ids}})} if f is not None and ids else {}
    out = []
    for aid in ids:
        a = lib.get(aid)
        if a:
            out.append({"id": aid, "name": a["name"], "category": a.get("category") or "", "total": a["total"], "def": a["def"]})
            continue
        box = next(n for n in nodes if ((n.get("executor") or {}).get("agent") or {}).get("id") == aid)
        ex = dict(box["executor"])
        agent = ex.pop("agent")
        out.append({"id": aid, "name": agent.get("name") or aid, "category": flow.get("name") or "",
                    "total": sum(1 for n in nodes if ((n.get("executor") or {}).get("agent") or {}).get("id") == aid),
                    "def": ex})
    return out


# ---------------------------------------------------------------- a member's run (phase 7 item 5)

def member_flow(db: Database, name: str, flow: Any) -> dict[str, Any]:
    """The flow a member runs, as they drew it in the team web. Its boxes' Agents are not theirs to bring: the run
    takes each one from the factory's own library (queue.publish library=True, phase 7 item 221), as the owner's ▶
    does. Before, the team web sent the copies kept in that browser and they won over the library, so a box fixed
    on the Server ran its old rules from a page that had not reopened the factory (29 Nov 2026: 1.2 1.3 3.1 of
    "เฝ้า 4 เขียนและรูป" ran the old rules 4 times, Ctrl+F5 did not help). Only a flow opened to the team. A pipe to
    another factory is fine when that factory is open to the team too (phase 7 10F, owner 10 Nov 2026: "ใครกด ก็รัน
    ที่เครื่องคนนั้น"): what it sends is worked on there by a run of the same member, on their machine
    (factories._member_runs)."""
    check_open(db, name)
    if not isinstance(flow, dict) or flow.get("schema") != "anvil-flow/1" or not isinstance(flow.get("nodes"), list):
        raise ShareError(422, "NOT_A_FLOW", "ไม่ใช่ผัง ANVIL")
    team = set(shared(db))
    closed = [f"{n.get('label') or n.get('id')} → {(n.get('gate') or {}).get('factory') or '?'}" for n in flow["nodes"]
              if isinstance(n, dict) and (n.get("gate") or {}).get("type") == "send"
              and str((n.get("gate") or {}).get("factory") or "").strip() not in team]
    if closed:
        raise ShareError(422, "MEMBER_SEND", f"ท่อส่งไปโรงงานที่ยังไม่ได้เปิดให้ทีม ({', '.join(closed)}) "
                                             "ให้หัวหน้าเปิดโรงงานปลายทางให้ทีมก่อน แล้วรันได้")
    nodes = []
    for n in flow["nodes"]:
        if isinstance(n, dict) and isinstance(n.get("executor"), dict):
            n = {**n, "executor": _md_back(db, n["executor"], f"กล่อง {n.get('label') or n.get('id')}")}
        nodes.append(n)
    return {**flow, "name": name, "nodes": nodes}


def stale_boxes(db: Database, name: str, flow: dict[str, Any], agents: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The boxes whose Agent, as the team web sent it, is not the factory library's now: what that page would have
    run before phase 7 item 221. The run takes the library's anyway; the page is told (and reads those Agents
    again) so what it shows is what ran. agents = the copies a team web from before item 221 still sends (the same
    Agent in a box when none is sent)."""
    from . import store
    from .agent_refs import agent_rev, box_agent
    f = store.for_flow(db, name, create=False)
    ids = {aid for n in flow.get("nodes") or [] if (aid := box_agent(n))}
    if f is None or not ids:
        return []
    lib = {a["_id"]: agent_rev(a["name"], a["def"]) for a in f.agents.find({"_id": {"$in": list(ids)}}, {"name": 1, "def": 1})}
    sent = {a["id"]: agent_rev(a["name"], _md_back(db, a["def"], f"Agent {a['name']}")) for a in agents}
    out = []
    for n in flow.get("nodes") or []:
        aid = box_agent(n)
        if aid not in lib:
            continue  # not in the library: the box runs the copy it holds, as ever
        ex = {k: v for k, v in n["executor"].items() if k != "agent"}
        had = sent.get(aid) or agent_rev(n["executor"]["agent"].get("name") or aid, ex)
        if had != lib[aid]:
            out.append({"box": str(n.get("label") or n.get("id")), "agent": aid})
    return out


MD_SHA = re.compile(r"^[0-9a-f]{64}$")


def _md_back(db: Database, ex: dict[str, Any], where: str) -> dict[str, Any]:
    """Phase 7 item 156: the team web sends AGENTS.md as a file reference {sha256, size} (its text uploaded once,
    like any file of the flow), not as text: "เขียนข่าว_1 - Part2 หาข่าว" (126 boxes) sent it twice, 15 MB, past the
    10 MB the team's fixed address takes, and ▶ รัน did nothing (19 Nov 2026). The text comes back here, checked
    against its sha256 and size; a reference that is wrong or not uploaded is refused, never run as an empty box.
    The text itself (a team web from before this) is taken as it always was."""
    if "agents_md_ref" not in ex:
        return ex
    if "agents_md" in ex:
        raise ShareError(422, "AGENTS_MD_BOTH", f"{where}: ส่ง AGENTS.md มาทั้งข้อความและรหัสไฟล์ ต้องเป็นอย่างใดอย่างหนึ่ง")
    ref = ex["agents_md_ref"]
    if not (isinstance(ref, dict) and set(ref) == {"sha256", "size"} and isinstance(ref["sha256"], str)
            and MD_SHA.match(ref["sha256"]) and type(ref["size"]) is int and ref["size"] > 0):
        raise ShareError(422, "AGENTS_MD_REF", f"{where}: รหัสไฟล์ AGENTS.md ไม่ถูกต้อง (ต้องมี sha256 กับขนาด)")
    try:
        text = q.agents_text(db, {"agents_md_ref": ref})
    except q.QueueError:
        raise ShareError(422, "AGENTS_MD_MISSING", f"AGENTS.md ของ{where} ยังไม่ถึงเครื่องหัวหน้า ลองกดรันอีกครั้ง") from None
    if len(text.encode("utf-8")) != ref["size"]:
        raise ShareError(422, "AGENTS_MD_REF", f"{where}: ขนาด AGENTS.md ไม่ตรงกับที่ระบุ")
    return {**{k: v for k, v in ex.items() if k != "agents_md_ref"}, "agents_md": text}


def open_run(db: Database, run_id: str) -> dict[str, Any]:
    """A run a member may look at: any run of a flow opened to the team (the design: everyone sees them)."""
    try:
        f = q.on_run(db, run_id)
        run = f.runs.find_one({"_id": run_id})
    except q.QueueError:
        run = None
    if not run or run.get("name") not in shared(db):
        raise ShareError(404, "RUN_NOT_FOUND", "ไม่พบรอบรันนี้")
    return run


def own_run(db: Database, run_id: str, member: dict[str, Any]) -> dict[str, Any]:
    """Stopping / going on / cancelling: only the member's own runs (the owner stops any run on their ANVIL), on
    their machine or 🛡 on the machines they picked as แอดมิน (still theirs once they are no longer one)."""
    run = open_run(db, run_id)
    if member["_id"] not in (run.get("member"), run.get("admin")):
        raise ShareError(403, "NOT_YOUR_RUN", "หยุดได้เฉพาะรอบที่คุณสั่งเอง รอบนี้ให้คนที่สั่งหรือหัวหน้าหยุด")
    return run


def run_has_blob(db: Database, run_id: str, sha: str) -> bool:
    """A stored file a member may download from a run: what its pieces carry, or a log of one of its jobs."""
    f = q.on_run(db, run_id)
    return bool(f.packets.find_one({"run_id": run_id, "items.sha256": sha}, {"_id": 1})
                or f.jobs.find_one({"run_id": run_id, "logs.sha256": sha}, {"_id": 1}))


def def_digest(d: Any) -> str:
    """An Agent's work as one sha256 (the team web keeps it, to say "I have this one" next time)."""
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def package(db: Database, name: str, flow: dict[str, Any], saved_at: str | None,
            have: dict[str, Any] | None = None) -> dict[str, Any]:
    """Everything the team web needs to open a flow: as a ".anvil" file from the owner, before it is signed.

    `have` (phase 7 item 87, POST .../open): what the browser already holds from the last time, so it is not sent
    again through the owner's home internet: {"blobs": [sha256, ...], "agents": {id: def_digest}}. An Agent whose
    work is the same comes as {id, name, category, total, digest, same: true} without its work; every Agent says
    its digest. Stored files the browser has are left out of "blobs" (and are not "missing")."""
    from .blobs import Missing, read as read_blob
    agents = flow_agents(db, name, flow)
    have_blobs: set[str] = set()
    if have is not None:
        have_blobs = {s for s in have.get("blobs") or [] if isinstance(s, str) and SHA_RE.match(s)}
        for a in agents:
            a["digest"] = def_digest(a["def"])
    refs: list[str] = []
    for ex in [n.get("executor") for n in flow.get("nodes") or [] if isinstance(n, dict)] + [a["def"] for a in agents]:
        for s in executor_refs(ex):
            if s not in refs:
                refs.append(s)
    blobs: dict[str, str] = {}
    missing: list[str] = []
    total = 0
    for sha in refs:
        if sha in have_blobs:
            continue
        try:
            data = read_blob(db, sha)
        except Missing:
            missing.append(sha)
            continue
        total += len(data)
        if total > MAX_BYTES:
            raise ShareError(413, "TOO_BIG", f"ผังนี้มีไฟล์แนบรวมเกิน {MAX_BYTES // 1024 // 1024} MB ส่งผ่านทางเข้าจากบ้านอื่นไม่ไหว "
                                             "ให้หัวหน้าส่งเป็นไฟล์ .anvil แทน")
        blobs[sha] = base64.b64encode(data).decode("ascii")
    if have is not None:
        known = have.get("agents") if isinstance(have.get("agents"), dict) else {}
        agents = [a if known.get(a["id"]) != a["digest"] else {k: v for k, v in a.items() if k != "def"} | {"same": True}
                  for a in agents]
    return {"project": name, "saved_at": saved_at, "flow": {**flow, "name": name}, "agents": agents,
            "blobs": blobs, "missing": missing}
