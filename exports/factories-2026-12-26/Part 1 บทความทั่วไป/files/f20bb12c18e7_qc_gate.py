"""Category QC gate (02-1Q ... 02-9Q, 02-11Q, 02-12Q): check received files, record QC verdicts, release a passed category.

Each category has its own QC station `02-NQ-QCหมวดN/`. This script checks only criteria 1-2 (files and
readiness receipts). Criteria 3-11 are judged by the QC agent, which writes a draft verdict JSON for ONE side
(content or images) of ONE topic; `record` validates it and writes the result.

Rules (owner, 2026-11-11): each side is checked once, as soon as its own files arrive. There is NO fix round,
NO return slip, NO supplement and NO dispute: any criterion that fails sends that topic to `ตกQC/`.
When every topic of the category has passed on both sides, `release` writes the passed set for 02-10.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path, PurePosixPath
import shutil
import sys

import merge_research_images as split
import pack_checklist as checklist
import pack_received as received
import pack_research as pack
import revision_guard as guard


STATE_RULES = 3
ROLES = ("content", "images")
ROLE_ITEMS = {"content": tuple(str(n) for n in range(3, 10)), "images": ("10", "11")}
FILE_ITEMS = ("1", "2")
ROLE_LABEL = {"content": "เนื้อหา", "images": "ภาพ"}
ROLE_ALIAS = {"content": "content", "images": "images", "เนื้อหา": "content", "ภาพ": "images"}
BANGKOK = timezone(timedelta(hours=7))
ERRORS = (OSError, ValueError, KeyError)


def now():
    return datetime.now(BANGKOK).isoformat(timespec="seconds")


def category_number(qc):
    """`02-3Q-QCหมวด3` -> 3. The QC folder name is the only place the category is read from."""
    guard.require(qc in guard.QC_DIRS.values(), f"Not a category QC folder: {qc}")
    return next(number for number, name in guard.QC_DIRS.items() if name == qc)  # two-digit safe: 02-12Q -> 12


def inbox(qc, code, revision):
    return f"{qc}/input/ส่งเข้า/{code}/{revision}"


def state_path(root, qc, code, revision):
    return guard.team_path(root, f"{qc}/output/ทะเบียนQC/{code}/{revision}/สถานะ.json")


def load_state(root, qc, code, revision):
    path = state_path(root, qc, code, revision)
    if path.is_file():
        return guard.read_json(path)
    return {"article_code": code, "revision": revision, "category": category_number(qc), "status": "open",
            "qc_rules": STATE_RULES, "topics": {}}


def open_state(root, qc, code, revision):
    """Recording is allowed while the category is open or already has a failed topic (other topics still get a verdict)."""
    state = load_state(root, qc, code, revision)
    guard.require(state["status"] in ("open", "QC_FAILED"), f"{code} {revision} is {state['status']}; no more QC records")
    return state


def save_state(root, qc, code, revision, state):
    path = state_path(root, qc, code, revision)
    path.parent.mkdir(parents=True, exist_ok=True)
    guard.atomic_json(path, state)


def role_state(state, topic, role):
    topic_state = state["topics"].setdefault(topic, {"roles": {}})
    return topic_state["roles"].setdefault(role, {"last": None, "check": None, "passed_hashes": {}})


def workspace(root, qc):
    folder = guard.team_path(root, f"{qc}/output/.qc-work")
    folder.mkdir(parents=True, exist_ok=True)
    # Same long-path handling as pack_received: staged registries nest deeply.
    if sys.platform == "win32" and not str(folder).startswith("\\\\?\\"):
        text = str(folder)
        folder = Path("\\\\?\\UNC\\" + text[2:] if text.startswith("\\\\") else "\\\\?\\" + text)
    return folder


def item_for(message):
    """Criterion 2 = readiness receipt mismatch; anything else in file intake = criterion 1."""
    lowered = message.lower()
    return "2" if ("แจ้งพร้อมรวม" in message or "readiness" in lowered or "ready" in lowered) else "1"


def role_hashes(root, qc, code, revision, topic, role):
    folder = guard.team_path(root, f"{inbox(qc, code, revision)}/{topic}/{ROLE_LABEL[role]}")
    if not folder.is_dir():
        return {}
    return {path.relative_to(folder.parent.parent).as_posix(): guard.sha256(path.read_bytes())
            for path in sorted(folder.rglob("*")) if path.is_file()}


def check_files(root, qc, code, revision, topics=None):
    """Criteria 1-2 per topic AND per side, so a side that has arrived can be checked at once.
    Only the topics of this QC station's category are looked at.

    status: waiting = no side can be checked yet · partial = some sides still missing ·
    error = every side is here but some have file problems · ready = everything here and fine.
    """
    guard.require(pack.CODE_PATTERN.fullmatch(code) and guard.REVISION_PATTERN.fullmatch(revision),
                  "Use an article code and revision such as GN001 R003")
    category = category_number(qc)
    box = inbox(qc, code, revision)
    base = box + "/ฐานงาน"
    base_wait = [{"topic": "ทั้งบทความ", "from": "02-0", "part": "ฐานงาน"}]
    manifest_file = received.local_path(root, f"{base}/manifest.json")
    if not manifest_file.is_file():
        return {"status": "waiting", "waiting": base_wait, "topics": {}, "checkable": []}
    header = guard.read_json(manifest_file)
    guard.require(isinstance(header, dict) and isinstance(header.get("manifest"), str), "Invalid received manifest")
    if not all(received.local_path(root, f"{box}/{name}").is_file() for name in checklist.base_files(header)):
        return {"status": "waiting", "waiting": base_wait, "topics": {}, "checkable": []}
    manifest = pack.inspect_received(root, header["manifest"], base)
    guard.require(manifest["article_code"] == code and manifest["revision"] == revision,
                  "Inbox code or revision differs from registration")
    table, order = (guard.read_bytes(received.local_path(root, f"{base}/{PurePosixPath(manifest[key]).name}"), key)
                    for key in ("table", "order"))
    guard.require(table == order, "Distribution table and pack order differ")
    text = order.decode("utf-8-sig").replace("\r\n", "\n")
    guard.identity_fields(text, manifest)
    rows = checklist.read_order(text, manifest)
    guard.require(checklist.through_qc(manifest), f"{code} {revision} was not dispatched by category (format 5)")
    own_jobs = checklist.category_jobs(manifest, category)
    wanted = [job for job in own_jobs if topics is None or job["topic_id"] in topics]
    guard.require(topics is None or len(wanted) == len(topics), f"Topic is not in category {category} of {code} {revision}: {topics}")
    guard.require(own_jobs, f"{code} {revision} has no work in category {category}")

    detail, pending = {}, []
    for job in wanted:
        topic = job["topic_id"]
        guard.require(checklist.is_split(manifest, job), f"{topic}: category QC receives content/image pairs only")
        sides = {}
        for role in ROLES:
            label = ROLE_LABEL[role]
            # rows of this side, plus the shared rows (base work order from 02-0) that block both sides
            mine = [row for row in rows if row.topic == topic and row.part in (label, "ใบงาน")]
            missing = [{"topic": row.topic, "from": row.sender, "part": row.part} for row in mine
                       if not received.packet_available(root, box, row)]
            pending += missing
            sides[role] = {"files": "waiting" if missing else "ok", "errors": [], "waiting": missing, "hashes": {}}
        detail[topic] = {"roles": sides}

    with guard.private_tempdir(prefix=f"qc-{code}-", dir=workspace(root, qc)) as directory:
        stage = Path(directory)
        received.stage_registration(root, stage, base, manifest, order, own_jobs)
        guard.require(guard.inspect_revision(stage, manifest["manifest"]) == manifest, "Received registration changed during staging")
        for job in wanted:
            topic = job["topic_id"]
            pair = {item[0]: item for item in checklist.role_paths(manifest, job)}
            staged = {}
            for role in ROLES:
                side = detail[topic]["roles"][role]
                if side["files"] == "waiting":
                    continue
                _, label, worker, relative = pair[role]
                try:
                    received.stage_confirmation(root, stage, box, job, role, label, worker, relative)
                    path = guard.team_path(stage, relative)
                    reader = split.content_files if role == "content" else split.image_files
                    files, _, _ = reader(path, manifest, job)
                    split.verify_ready(stage, manifest, topic, role, path, files)
                    staged[role] = relative
                except ERRORS as error:
                    side["errors"].append({"role": role, "item": item_for(str(error)), "message": str(error)})
            if len(staged) == 2:  # both sides are here and fine: also check that they fit together
                try:
                    split.merge(stage, manifest["manifest"], topic, pair["content"][3], pair["images"][3])
                except ERRORS as error:
                    message = str(error)
                    role = "images" if ("images" in message or "ภาพ" in message) else "content"
                    detail[topic]["roles"][role]["errors"].append({"role": role, "item": item_for(message), "message": message})
            for role in ROLES:
                side = detail[topic]["roles"][role]
                if side["files"] != "waiting":
                    side["files"] = "error" if side["errors"] else "ok"
                    side["hashes"] = role_hashes(root, qc, code, revision, topic, role)

    checkable = []
    for topic, info in detail.items():
        sides = info["roles"]
        info["files"] = ("error" if any(s["files"] == "error" for s in sides.values())
                         else "waiting" if any(s["files"] == "waiting" for s in sides.values()) else "ok")
        info["errors"] = [e for s in sides.values() for e in s["errors"]]
        info["waiting"] = [w for s in sides.values() for w in s["waiting"]]
        info["hashes"] = {k: v for s in sides.values() for k, v in s["hashes"].items()}
        checkable += [{"topic": topic, "role": role} for role in ROLES if sides[role]["files"] != "waiting"]
    total = len(wanted) * len(ROLES)
    status = ("waiting" if not checkable else "partial" if len(checkable) < total
              else "error" if any(i["files"] == "error" for i in detail.values()) else "ready")
    return {"status": status, "article": manifest["article"], "category": category, "jobs": [job["topic_id"] for job in own_jobs],
            "waiting": pending, "checkable": checkable, "topics": detail}


def normalise_items(role, items, file_errors):
    guard.require(isinstance(items, dict), f"{role}: items must be an object")
    expected = set(ROLE_ITEMS[role])
    guard.require(set(items) == expected, f"{role}: draft must judge items {sorted(expected, key=int)} exactly")
    result = {}
    for key in FILE_ITEMS:
        found = [e for e in file_errors if e["role"] == role and e["item"] == key]
        result[key] = ({"result": "return", "where": "ไฟล์รับเข้า", "evidence": "; ".join(e["message"] for e in found),
                        "fix": "ไฟล์ไม่ครบหรือไม่ตรงตามใบสั่ง (ไม่มีรอบแก้ — ตก QC)"} if found else "pass")
    for key in ROLE_ITEMS[role]:
        value = items[key]
        if value == "pass":
            result[key] = "pass"
            continue
        guard.require(isinstance(value, dict) and value.get("result") in ("return", "note"),
                      f"{role} item {key}: use 'pass' or an object with result return/note")
        for field in ("where", "evidence"):
            guard.require(isinstance(value.get(field), str) and value[field].strip(), f"{role} item {key}: '{field}' is required")
        result[key] = value
    return result


def role_verdict(items):
    values = [v["result"] if isinstance(v, dict) else v for v in items.values()]
    return "return" if "return" in values else "pass_with_notes" if "note" in values else "pass"


def render_result(record):
    lines = [f"# ผลตรวจ QC หมวด {record['category']}: {record['article_code']} {record['revision']} {record['topic']} — {ROLE_LABEL[record['role']]}",
             "", f"- ตรวจเมื่อ: {record['checked_at']}", f"- เวลาตรวจ: {record['started_at']} → {record['finished_at']} ({record['minutes']} นาที)",
             f"- ผลฝ่าย{ROLE_LABEL[record['role']]}: **{record['verdict']}**" + (" → ตก QC" if record["verdict"] == "return" else ""),
             f"- ลิงก์ที่เปิด: {record['links_opened']} · ภาพที่เปิด: {record['images_opened']}",
             f"- ลิงก์ที่เปิดไม่ได้: {', '.join(record['links_unreachable']) or 'ไม่มี'}", "",
             "| เกณฑ์ | ผล | จุดในไฟล์ | หลักฐาน | สิ่งที่ผิด |", "|---|---|---|---|---|"]
    for key in sorted(record["items"], key=int):
        value = record["items"][key]
        if isinstance(value, dict):
            lines.append(f"| {key} | {value['result']} | {value['where']} | {value['evidence']} | {value.get('fix', '—')} |")
        else:
            lines.append(f"| {key} | {value} | — | — | — |")
    lines.append("")
    if record["notes"]:
        lines += ["## หมายเหตุ", "", *[f"- {note}" for note in record["notes"]], ""]
    lines += ["## ไฟล์ที่ตรวจ", "", *[f"- `{path}` · {digest}" for path, digest in record["files"].items()], ""]
    return "\n".join(lines)


def write_text(root, relative, text):
    path = guard.team_path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return relative


def fail_topic(root, qc, code, revision, topic, role, state, record, result_md):
    """QC fail: move the topic's received files, with the check result, to ตกQC/. No return slip, no second chance."""
    base = f"{qc}/ตกQC/{code}/{revision}/{topic}"
    target = guard.team_path(root, base)
    guard.require(not target.exists(), f"QC-failed folder already exists: {base}")
    source = guard.team_path(root, f"{inbox(qc, code, revision)}/{topic}")
    target.mkdir(parents=True)
    if source.is_dir():
        shutil.move(str(source), str(target / "รับเข้า"))
    results = guard.team_path(root, f"{qc}/output/ผลตรวจ/{code}/{revision}/{topic}")
    if results.is_dir():
        shutil.copytree(results, target / "ผลตรวจ")
    last = [f"ข้อ {k}" for k, v in record["items"].items() if isinstance(v, dict) and v["result"] == "return"]
    summary = "\n".join([
        f"# ตก QC: {code} {revision} {topic} — ฝ่าย{ROLE_LABEL[role]} (หมวด {record['category']})", "", f"- วันที่: {record['checked_at']}",
        f"- เกณฑ์ที่ไม่ผ่าน: {', '.join(last)}", f"- ผลตรวจฉบับเต็ม: `{result_md}`",
        "- ไม่มีรอบแก้และไม่มีการส่งกลับ — งานนี้จบที่ ตกQC/",
        "- 02-10 ไม่แพ็คบทความนี้จนกว่าผู้ใช้จะตัดสิน (ค้นใหม่ด้วยฉบับใหม่จาก 02-0 หรือตัดหัวข้อ)",
        "- ไฟล์ใน output ของนักเจาะไม่ถูกแตะ", ""])
    write_text(root, f"{base}/สรุปตกQC.md", summary)
    state["status"] = "QC_FAILED"
    state.setdefault("failed", []).append({"topic": topic, "role": role})
    return f"{base}/สรุปตกQC.md"


def parse_times(draft):
    times = {}
    for key in ("started_at", "finished_at"):
        try:
            times[key] = datetime.fromisoformat(draft[key])
        except (KeyError, TypeError, ValueError):
            raise guard.GuardError(f"Draft needs '{key}' as an ISO time with offset, e.g. 2026-11-10T10:00:00+07:00") from None
        guard.require(times[key].tzinfo is not None, f"'{key}' needs a time-zone offset")
    guard.require(times["finished_at"] >= times["started_at"], "finished_at is before started_at")
    return round((times["finished_at"] - times["started_at"]).total_seconds() / 60, 1)


def record_verdict(root, qc, code, revision, topic, role, draft):
    role = ROLE_ALIAS.get(role)
    guard.require(role is not None, "Role must be content or images (เนื้อหา / ภาพ)")
    state = open_state(root, qc, code, revision)
    files = check_files(root, qc, code, revision, [topic])
    detail = files["topics"][topic]["roles"][role]
    guard.require(detail["files"] != "waiting", f"{topic} {ROLE_LABEL[role]}: its files have not arrived yet (waiting) — nothing to record")
    side = role_state(state, topic, role)
    guard.require(side["last"] is None, f"{topic} {ROLE_LABEL[role]} was already checked ({side['last']}); there is no recheck")
    for key in ("links_opened", "images_opened"):
        wanted = (key == "links_opened") == (role == "content")
        if wanted or key in draft:
            guard.require(isinstance(draft.get(key), int) and draft[key] >= 0, f"Draft needs a whole number '{key}'")
    minutes = parse_times(draft)
    guard.require(isinstance(draft.get("links_unreachable", []), list), "links_unreachable must be a list")
    items = normalise_items(role, draft.get("items"), detail["errors"])
    verdict = role_verdict(items)
    record = {"article_code": code, "revision": revision, "category": category_number(qc), "topic": topic, "role": role,
              "checked_at": now(), "started_at": draft["started_at"], "finished_at": draft["finished_at"], "minutes": minutes,
              "files": detail["hashes"], "items": items, "verdict": verdict, "links_opened": draft.get("links_opened", 0),
              "links_unreachable": draft.get("links_unreachable", []), "images_opened": draft.get("images_opened", 0),
              "notes": draft.get("notes", [])}
    folder = f"{qc}/output/ผลตรวจ/{code}/{revision}/{topic}/{ROLE_LABEL[role]}"
    guard.require(not guard.team_path(root, folder).exists(), f"Result folder already exists: {folder}")
    result_md = write_text(root, f"{folder}/ผลตรวจQC.md", render_result(record))
    write_text(root, f"{folder}/ผลตรวจQC.qc.json", json.dumps(record, ensure_ascii=False, indent=2) + "\n")

    outcome = {"topic": topic, "role": role, "verdict": verdict, "result": result_md}
    if verdict == "return":
        outcome.update(next="ตกQC", summary=fail_topic(root, qc, code, revision, topic, role, state, record, result_md))
        side["last"] = "qc_failed"
    else:
        outcome["next"] = "ผ่าน"
        side["last"] = verdict
        side["passed_hashes"] = record["files"]
    side["check"] = {"verdict": verdict, "result": result_md}
    save_state(root, qc, code, revision, state)
    return outcome


def release(root, qc, code, revision):
    state = open_state(root, qc, code, revision)
    guard.require(state["status"] == "open", f"{code} {revision} category {category_number(qc)} has a QC-failed topic; it cannot be released")
    files = check_files(root, qc, code, revision)
    guard.require(files["status"] == "ready", f"{code} {revision}: files are {files['status']}")
    topics, notes = {}, {}
    for topic in files["jobs"]:
        sides = {}
        for role in ROLES:
            side = state["topics"].get(topic, {}).get("roles", {}).get(role, {})
            guard.require(side.get("last") in ("pass", "pass_with_notes"), f"{topic} {ROLE_LABEL[role]} has not passed QC")
            guard.require(side.get("passed_hashes") == files["topics"][topic]["roles"][role]["hashes"],
                          f"{topic} {ROLE_LABEL[role]}: files changed after QC passed")
            sides[role] = {"verdict": side["last"], "result": side["check"]["result"]}
            if side["last"] == "pass_with_notes":
                notes[f"{topic}/{ROLE_LABEL[role]}"] = side["check"]["result"]
        topics[topic] = sides
    source = guard.team_path(root, inbox(qc, code, revision))
    target_relative = f"{qc}/output/ผ่าน/{code}/{revision}"
    target = guard.team_path(root, target_relative)
    guard.require(not target.exists(), f"Already released: {target_relative}")
    category = category_number(qc)
    shutil.copytree(source, target)
    bundle = {path.relative_to(target).as_posix(): guard.sha256(path.read_bytes())
              for path in sorted(target.rglob("*")) if path.is_file()}
    guard.atomic_json(target / f"{received.QC_RECEIPT_PREFIX}{category}.json",
                      {"article_code": code, "revision": revision, "category": category, "released_at": now(),
                       "topics": topics, "notes": notes, "files": bundle})
    state["status"] = "released"
    save_state(root, qc, code, revision, state)
    return {"status": "released", "category": category, "path": target_relative, "topics": len(topics), "files": len(bundle)}


def default_qc():
    """The QC station is the folder the agent is running in: 02-3Q-QCหมวด3 -> category 3."""
    name = Path.cwd().name
    return name if name in guard.QC_DIRS.values() else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--category", type=int, choices=sorted(guard.CATEGORY_NAMES), help="category 1-9 or 11-12; default: the QC folder you run from")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "status", "release"):
        child = commands.add_parser(name)
        child.add_argument("code")
        child.add_argument("revision")
    child = commands.add_parser("record")
    child.add_argument("code")
    child.add_argument("revision")
    child.add_argument("topic")
    child.add_argument("role", choices=sorted(ROLE_ALIAS), help="the side being recorded: content / images (เนื้อหา / ภาพ)")
    child.add_argument("draft", type=Path, help="draft verdict JSON for this side, written by the QC agent")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    qc = guard.qc_dir(args.category) if args.category else default_qc()
    if qc is None:
        print(json.dumps({"status": "error", "error": "Run from a category QC folder (02-NQ-QCหมวดN) or pass --category N"}, ensure_ascii=False))
        return 2
    try:
        if args.command == "inspect":
            result = check_files(root, qc, args.code, args.revision)
        elif args.command == "status":
            result = load_state(root, qc, args.code, args.revision)
        elif args.command == "release":
            result = release(root, qc, args.code, args.revision)
        else:
            draft = guard.read_json(args.draft.resolve())
            result = record_verdict(root, qc, args.code, args.revision, args.topic, args.role, draft)
    except ERRORS as error:
        print(json.dumps({"status": "error", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 3 if result.get("status") == "waiting" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
