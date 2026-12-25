"""Pack the requested current article codes and verify each 02-10 output."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager, nullcontext
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from time import perf_counter
from urllib.parse import unquote

import pack_checklist as checklist
import revision_guard as guard


CODE_PATTERN = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*")
HEADING = re.compile(r"^(#{2,6}) (.*)$", re.M)
LINK = re.compile(r"\[([^\[\]\n]*)\]\((<[^>\n]+>|[^\s()]+)(?=[\s)])")
# A whole link, image mark included, used to drop links to a duplicate image (26 Nov 2026).
FULL_LINK = re.compile(r"!?\[([^\[\]\n]*)\]\((<[^>\n]+>|[^\s()]+)\)")
STAMP = re.compile(r"( · แพ็คเมื่อ )[^\n]*")

# Coverage check (owner approved 2026-11-16, observe mode): the verdict is written into the
# pack header and the result JSON only. It never holds or stops a pack. Thresholds are starting
# values from 3 real packs; adjust only from the replay test, not per article.
COVERAGE_TOPIC_NOT_FOUND = 0.5      # a topic hits the line when not-found >= half of its questions
COVERAGE_ARTICLE_NOT_FOUND = 0.20   # the article hits the line when not-found > 20% of all questions
COVERAGE_ARTICLE_SCORE = 0.60       # ... or when (answered + 0.5 * partial) / all < 60%
COVERAGE_LINE = "ด่านความครบ (ดูอย่างเดียว ไม่พักงาน · ใช้เก็บสถิติให้เจ้าของ ไม่ใช่คำสั่งทีมเขียน)"


def coverage_verdict(topics):
    """Judge question coverage. topics: [(topic_id, Counter of statuses)]. Pure; no side effects."""
    reasons = []
    for topic_id, counts in topics:
        asked = sum(counts.values())
        missing = counts["ยังหาไม่เจอ"]
        if asked and missing >= asked * COVERAGE_TOPIC_NOT_FOUND:
            reasons.append(f"{topic_id} ยังหาไม่เจอ {missing}/{asked}")
    total = Counter()
    for _, counts in topics:
        total.update(counts)
    asked = sum(total.values())
    if not asked:
        return {"verdict": "นับไม่ได้", "score": None, "reasons": ["ไม่มีคำถามให้นับ"]}
    missing = total["ยังหาไม่เจอ"]
    score = (total["ตอบแล้ว"] + 0.5 * total["ตอบได้บางส่วน"]) / asked
    if missing > asked * COVERAGE_ARTICLE_NOT_FOUND:
        reasons.append(f"ทั้งบทความยังหาไม่เจอ {missing}/{asked} ({missing / asked:.1%}) เกิน {COVERAGE_ARTICLE_NOT_FOUND:.0%}")
    if score < COVERAGE_ARTICLE_SCORE:
        reasons.append(f"คะแนนความครบ {score:.1%} ต่ำกว่า {COVERAGE_ARTICLE_SCORE:.0%}")
    return {"verdict": "ถึงเกณฑ์พัก" if reasons else "ผ่าน", "score": round(score, 3), "reasons": reasons}


def coverage_text(result):
    score = "" if result["score"] is None else f" · คะแนนความครบ {result['score']:.1%}"
    return f"- {COVERAGE_LINE}: {result['verdict']}{score}" + "".join(" · " + reason for reason in result["reasons"])


def coverage_observed(directory, article):
    """Read the coverage line back from a written pack (both pack routes report it in their JSON)."""
    found = re.search(r"^- " + re.escape(COVERAGE_LINE) + r": (.*)$",
                      (Path(directory) / (article + ".md")).read_text(encoding="utf-8"), re.M)
    return found[1] if found else None


def current_manifests(root, codes):
    output = root / guard.DISPATCHER / "output"
    manifests = {}
    for pointer in output.glob("*/ฉบับล่าสุด.json"):
        entry = guard.read_json(pointer)
        code = entry.get("article_code")
        if code in codes:
            guard.require(code not in manifests, f"More than one current registration for {code}")
            manifests[code] = entry["manifest"]
    missing = [code for code in codes if code not in manifests]
    guard.require(not missing, f"No current registration for: {', '.join(missing)}")
    return manifests


def selected_order(root, selection):
    registered = guard.team_path(root, selection["order"])
    order = guard.team_path(root, f"{guard.PACKER}/input/{registered.name}")
    data = guard.read_bytes(order, "pack order in 02-10 input")
    guard.require(data == guard.read_bytes(registered, "registered pack order"), f"Input order differs from registration: {order}")
    return data


def canonical_registry(root, article):
    return guard.team_path(root, f"{guard.DISPATCHER}/output/{article}")


def inspect_received(root, manifest_path, base):
    """Use the dispatcher's live registry when it is available to the receiver."""
    received = guard.inspect_revision(root, manifest_path, received=base)
    if canonical_registry(root, received["article"]).exists():
        canonical = guard.inspect_revision(root, manifest_path)
        guard.require(canonical == received, "Received registration differs from the current dispatcher registration")
    return received


def copy_checked(root, relative, destination, digest):
    data = guard.read_bytes(guard.team_path(root, relative), "registered pack input")
    guard.require(guard.sha256(data) == digest, f"Input changed while packing: {relative}")
    destination.write_bytes(data)


def image_target(match):
    target = unquote(match[2].strip("<>"))
    return target.removeprefix("./")


def topic_block(root, stage, selection, job, image_rows, seen=None, dropped=None):
    """seen: image SHA-256 -> (packed name, topic) across the article. The same image file sent for a
    later topic is packed once only (owner choice 26 Nov 2026 after RSI009/RSI010, where 02-4X sent one
    picture for 4-5 topics); its links in the later topic become plain text and it is listed in dropped."""
    seen = {} if seen is None else seen
    dropped = [] if dropped is None else dropped
    result = guard.read_bytes(guard.team_path(root, job["result"]), "selected research")
    guard.require(guard.sha256(result) == job["result_sha256"], f"Research changed: {job['result']}")
    source = result.decode("utf-8-sig").replace("\r\n", "\n")
    body_start = HEADING.search(source)
    guard.require(body_start is not None, f"Research has no sections: {job['result']}")
    metadata, body = source[:body_start.start()], source[body_start.start():]
    fields = dict(re.findall(r"^- ([^:\n]+):[^\S\n]*(.*)$", metadata, re.M))
    children = {title for child in job.get("h3", []) for title in (child, "H3: " + child)}

    def nest(match):
        marks, title = match.groups()
        if marks == "###" and title.rstrip() in children:
            return match[0]
        return f"{'#' * min(len(marks) + 1, 6)} {title}"

    images = {image["filename"]: image for image in job["images"]}
    references = dict.fromkeys(image_target(match) for match in LINK.finditer(body) if image_target(match) in images)
    rename, duplicate = {}, {}
    for filename in [*references, *sorted(images.keys() - references.keys())]:
        image = images[filename]
        if image["sha256"] in seen:
            duplicate[filename] = seen[image["sha256"]]
            dropped.append((image["path"], job["topic_id"], *seen[image["sha256"]]))
            continue
        packed = f"{selection['article_code']}_{len(image_rows) + 1:02d}{PurePosixPath(filename).suffix}"
        copy_checked(root, image["path"], stage / packed, image["sha256"])
        rename[filename] = packed
        seen[image["sha256"]] = (packed, job["topic_id"])
        image_rows.append((packed, image["path"], job["topic_id"], filename in references))

    def rewrite(match):
        packed = rename.get(image_target(match))
        if packed is None:
            return match[0]
        label = packed if match[1] in (image_target(match), match[2].strip("<>")) else match[1]
        return f"[{label}]({packed}"

    def drop(match):
        first = duplicate.get(image_target(match))
        if first is None:
            return match[0]
        return f"(ตัดภาพนี้ออก: เป็นไฟล์เดียวกับ {first[0]} ของหัวข้อ {first[1]} จึงไม่ใส่ซ้ำในแพ็ค)"

    body = LINK.sub(rewrite, FULL_LINK.sub(drop, HEADING.sub(nest, body)))
    heading = "" if job["topic_id"] == "H1" else f"## {job['title']}\n\n"
    stamp = re.search(r"^(?:- )?ตรวจข้อมูลเมื่อ:[^\S\n]*(.+)$", source, re.M)
    checked_at = stamp[1] if stamp else "ต้นทางไม่ได้ระบุ"
    status = guard.field(metadata, "สถานะ")
    introduction = (
        f"> ผลเจาะ {status} · ฉบับงาน {selection['revision']} · "
        f"นักเจาะ {fields.get('ผู้เจาะ', job['researcher'])} · ตรวจข้อมูลเมื่อ {checked_at} · "
        f"ไฟล์ผลเจาะ `{job['result']}`\n\n"
        f"- หัวข้อ: {job['topic_id']}\n- ใบงาน: `{job['job']}`\n"
        f"- จำนวนแหล่งข้อมูล: {fields.get('จำนวนแหล่งข้อมูล', 'ต้นทางไม่ได้ระบุ')}\n"
        f"- ไฟล์ภาพของฉบับนี้ในแพ็ค: {', '.join(rename.values()) or 'ไม่มี'}\n"
        f"- ภาพที่เลิกใช้จากฉบับก่อน: {guard.field(metadata, 'ภาพที่เลิกใช้จากฉบับก่อน')}\n\n"
    )
    question_section = re.search(r"^## ผลตรวจรายคำถาม\s*\n(.*?)(?=^## |\Z)", source, re.M | re.S)
    statuses = re.findall(r"\*\*(ตอบแล้ว|ตอบได้บางส่วน|ยังหาไม่เจอ)\*\*", question_section[1])
    return heading + introduction + body.rstrip() + "\n\n", statuses, status


def write_stage(root, stage, selection, order_data):
    article = selection["article"]
    code = selection["article_code"]
    revision = selection["revision"]
    combined = article + ".md"
    source_name = PurePosixPath(selection["source_snapshot"]).name
    packed_source = source_name
    while packed_source.casefold() == combined.casefold():
        packed_source = "ต้นฉบับ_" + packed_source
    copy_checked(root, selection["source_snapshot"], stage / packed_source, selection["source_sha256"])
    image_rows, blocks, incomplete = [], [], []
    seen, dropped = {}, []
    questions = Counter()
    per_topic = []
    for job in selection["jobs"]:
        block, statuses, status = topic_block(root, stage, selection, job, image_rows, seen, dropped)
        blocks.append(block)
        questions.update(statuses)
        per_topic.append((job["topic_id"], Counter(statuses)))
        if status != "พบ":
            incomplete.append({"topic": job["topic_id"], "status": status})

    order = order_data.decode("utf-8-sig")
    context = {}
    for field in ("หมวดงาน", "ประเทศ"):
        match = re.search(rf"^- {field}(?: \[[^\n]*?\])?:[^\S\n]*(.*)$", order, re.M)
        context[field] = (match[1].strip() if match else "") or "ไม่ได้ระบุ"
    h1 = next((job["title"] for job in selection["jobs"] if job["topic_id"] == "H1"), article)
    stamp = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M:%S Asia/Bangkok")
    count = len(selection["jobs"])
    header = f"""# {h1}

> ฉบับงาน {revision} · ส่งแล้ว {count} จาก {count} หัวข้อ · ภาพ {len(image_rows)} ภาพ · เอกสารต้นทาง แนบแล้ว · แพ็คเมื่อ {stamp}

- รหัสบทความ: {code}
- ฉบับงาน: {revision}
- SHA-256 เอกสารต้นทาง: {selection['source_sha256']}
- เอกสารต้นทางฉบับนี้: `{selection['source_snapshot']}`
- ทะเบียนฉบับงาน: `{selection['manifest']}`
- หมวดงาน: {context['หมวดงาน']}
- ประเทศ: {context['ประเทศ']}
- ชนิดเอกสารต้นทาง: {selection['source_type']}
- เอกสารต้นทาง: `{selection['source']}`
- เอกสารต้นทางในชุดส่งต่อ: [{packed_source}](<{packed_source}>)
- ชื่อไฟล์ต้นฉบับ: {source_name}
- ความครบของชุดส่งต่อ: ครบ {count}/{count} หัวข้อ ภาพ {len(image_rows)} ไฟล์ และเอกสารต้นทาง 1 ไฟล์
- ผลตรวจรายคำถามรวม: ตอบแล้ว {questions['ตอบแล้ว']} ข้อ · ตอบได้บางส่วน {questions['ตอบได้บางส่วน']} ข้อ · ยังหาไม่เจอ {questions['ยังหาไม่เจอ']} ข้อ
{coverage_text(coverage_verdict(per_topic))}

"""
    inventory = ["## รายการภาพของแพ็ค", ""]
    if image_rows:
        inventory += [
            "| ไฟล์ในแพ็ค | ไฟล์ต้นทาง | หัวข้อ/ฉบับที่ใช้ | การอ้างในเนื้อหา | ที่มา |",
            "|---|---|---|---|---|",
        ]
        for packed, original, topic, referenced in image_rows:
            usage = "อ้างใต้หัวข้อ" if referenced else "ไม่ได้อ้างในเนื้อหา"
            inventory.append(f"| [{packed}]({packed}) | `{original}` | {topic} · {revision} | {usage} | ดูรายละเอียดใต้หัวข้อ {topic} |")
    else:
        inventory.append("ไม่มีภาพของฉบับนี้ รายละเอียดอยู่ในส่วนภาพของแต่ละหัวข้อ")
    if dropped:
        inventory += ["", "ภาพที่ตัดออกเพราะเป็นไฟล์เดียวกับภาพของหัวข้อก่อนหน้า (ใส่ในแพ็คครั้งเดียว):", ""]
        inventory.extend(f"- `{original}` ({topic}) = {packed} ของหัวข้อ {first}" for original, topic, packed, first in dropped)
    if incomplete:
        inventory += ["", "## หมายเหตุการแพ็ค", "", "ผลเจาะที่ยังมีข้อจำกัดตามที่นักเจาะระบุ"]
        inventory.extend(f"- {item['topic']}: {item['status']}" for item in incomplete)
    (stage / combined).write_text(header + "".join(blocks) + "\n".join(inventory) + "\n", encoding="utf-8", newline="\n")
    return incomplete


@contextmanager
def pack_lock(root, code):
    folder = guard.team_path(root, f"{guard.PACKER}/.pack-locks")
    folder.mkdir(exist_ok=True)
    lock = folder / (code + ".lock")
    try:
        handle = lock.open("x", encoding="utf-8")
    except FileExistsError as error:
        raise guard.GuardError(f"Another pack run holds {lock}") from error
    try:
        with handle:
            handle.write(str(os.getpid()))
        yield
    finally:
        lock.unlink()


def publish(root, selection, order, work, stage, checked, *, publish_root=None, received_base=None):
    article = selection["article"]
    code = selection["article_code"]
    manifest = selection["manifest"]
    combined = article + ".md"
    owner_root = root if publish_root is None else publish_root
    dest = guard.team_path(owner_root, f"{guard.PACKER}/output/{article}")
    backup = work / "previous"
    registry = canonical_registry(owner_root, article) if received_base is not None else None
    registration_lock = guard.creation_lock(registry) if registry is not None and registry.exists() else nullcontext()

    def verify_received():
        if received_base is not None:
            staged = guard.inspect_revision(root, manifest)
            received = inspect_received(owner_root, manifest, received_base)
            guard.require(staged == received, "Received registration changed after staging")

    with pack_lock(owner_root, code), registration_lock:
        verify_received()
        guard.require(selected_order(root, selection) == order, "Pack order changed before publication")
        guard.require(guard.check_pack(root, manifest, stage) == checked, "Research or staging changed before publication")
        existing = dest.exists()
        if existing:
            guard.require(dest.is_dir() and not dest.is_symlink() and not dest.is_junction(), f"Invalid existing pack directory: {dest}")
            old_text = guard.markdown(dest / combined, "existing combined research")
            old_codes = re.findall(r"^- รหัสบทความ:[^\S\n]*(.*)$", old_text, re.M)
            guard.require(not old_codes or old_codes == [code], f"Existing output belongs to another article: {dest}")
            old_revision = re.search(r"^- ฉบับงาน:[^\S\n]*R([0-9]+)\s*$", old_text, re.M)
            guard.require(old_revision is None or int(old_revision[1]) <= int(selection["revision"][1:]),
                          f"Existing pack is newer than the requested revision: {dest}")
            new_text = guard.markdown(stage / combined, "staged combined research")
            if STAMP.sub(r"\1", old_text, count=1) == STAMP.sub(r"\1", new_text, count=1):
                try:
                    current = guard.check_pack(root, manifest, dest)
                except guard.GuardError:
                    pass  # The verified stage can replace the damaged current pack.
                else:
                    other_hashes = {name: digest for name, digest in checked["file_hashes"].items() if name != combined}
                    if all(current["file_hashes"].get(name) == digest for name, digest in other_hashes.items()):
                        verify_received()
                        return dest, None, "already-current"
        published = False
        try:
            if existing:
                dest.rename(backup)
            stage.rename(dest)
            published = True
            final = guard.check_pack(root, manifest, dest)
            guard.require(final["file_hashes"] == checked["file_hashes"], "Published files differ from staging")
            guard.require(selected_order(root, selection) == order, "Pack order changed during publication")
            verify_received()
        except BaseException:
            if published:
                dest.rename(work / "failed")
            if backup.exists():
                backup.rename(dest)
            raise
    return dest, backup if backup.exists() else None, "published"


def pack_one(root, code, manifest, *, publish_root=None, received_base=None):
    start = perf_counter()
    selection = guard.check_revision(root, manifest)
    guard.require(selection["article_code"] == code, f"Registration does not match requested code: {code}")
    order = selected_order(root, selection)
    folder = guard.team_path(root if publish_root is None else publish_root, f"{guard.PACKER}/output/.pack-work")
    folder.mkdir(parents=True, exist_ok=True)
    work = Path(guard.private_dir(prefix=code + "-", dir=folder))
    stage = work / "stage"
    stage.mkdir()
    incomplete = write_stage(root, stage, selection, order)
    checked = guard.check_pack(root, manifest, stage)
    guard.require(all(checked[key] == value for key, value in selection.items()), "Selected research changed during staging")
    coverage = coverage_observed(stage, selection["article"])
    dest, backup, status = publish(
        root, selection, order, work, stage, checked, publish_root=publish_root, received_base=received_base,
    )
    return {
        "article_code": code, "revision": selection["revision"], "status": status,
        "topics": len(selection["jobs"]), "questions": selection["question_count"], "images": selection["picture_count"],
        "topics_with_limits": incomplete, "coverage_observe": coverage,
        "check_pack": "PASS", "source_copy_identical": True,
        "output": str(dest), "backup": str(backup) if backup else None, "elapsed_seconds": round(perf_counter() - start, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("codes", nargs="+", help="Explicit article queue, e.g. FX001 GN001 CR001")
    args = parser.parse_args()
    root = args.root.resolve()
    start = perf_counter()
    completed = []
    code = None
    try:
        guard.require(all(CODE_PATTERN.fullmatch(code) for code in args.codes), "Invalid article code")
        guard.require(len(set(args.codes)) == len(args.codes), "Duplicate article code in queue")
        manifests = current_manifests(root, args.codes)
        for code in args.codes:
            manifest = guard.inspect_revision(root, manifests[code])
            guard.require(not checklist.full_split(manifest), f"{code} {manifest['revision']}: use pack_received.py with the packets in 02-10 input")
            completed.append(pack_one(root, code, manifests[code]))
    except (guard.GuardError, OSError) as error:
        print(json.dumps({"completed": completed, "failed_code": code, "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps({"completed": completed, "elapsed_seconds": round(perf_counter() - start, 3)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
