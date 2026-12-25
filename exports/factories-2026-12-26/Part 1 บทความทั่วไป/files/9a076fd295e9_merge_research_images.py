"""Confirm a worker's finished files or merge a pair of confirmed results."""
from __future__ import annotations

import argparse
import os
from pathlib import Path, PurePosixPath
import re

import pack_checklist as checklist
import revision_guard as guard


IMAGE_FIELD = "ไฟล์ภาพของฉบับนี้"
IMAGE_SECTION = re.compile(r"^## ภาพ[^\S\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)
MASK_CHECKS = ("ตรวจยอดเงิน", "ตรวจกำไรขาดทุน")


def image_section(text):
    sections = list(IMAGE_SECTION.finditer(text))
    guard.require(len(sections) == 1, "Expected exactly one '## ภาพ' section")
    return sections[0]


def work_scope(root, manifest_path, topic, *, received=None):
    manifest = guard.inspect_revision(root, manifest_path, received=received)
    jobs = [job for job in manifest["jobs"] if job["topic_id"] == topic]
    guard.require(len(jobs) == 1, f"Topic is not in the current manifest: {topic}")
    return manifest, jobs[0], guard.team_path(root, jobs[0]["result"])


def worker_path(root, relative, result):
    path = guard.team_path(root, relative)
    guard.require(
        not path.resolve().is_relative_to(result.parent.resolve()),
        "Keep the worker input outside the final result directory",
    )
    return path


def worker_markdown(path, label, manifest, job):
    data = guard.read_bytes(path, label)
    try:
        text = data.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeError as error:
        raise guard.GuardError(f"{label} is not UTF-8: {path}") from error
    guard.identity_fields(text, manifest)
    guard.require(guard.field(text, "หัวข้อ") == job["topic_id"], f"Worker topic mismatch: {job['topic_id']}")
    return data, text


def content_files(path, manifest, job):
    data, draft = worker_markdown(path, "content draft", manifest, job)
    guard.require(draft.startswith(f"# ผลเจาะ: {job['title']}\n"), "Content draft title mismatch")
    h1 = next((item["title"] for item in manifest["jobs"] if item["topic_id"] == "H1"), None)
    if h1 is not None:
        guard.require(guard.field(draft, "บทความ (H1)") == h1, "Content draft H1 mismatch")
    job_name = PurePosixPath(job["job"]).name
    guard.require(guard.field(draft, "ใบงาน") in (job["job"], job_name),
                  f"Content draft job mismatch: ช่อง '- ใบงาน:' ต้องเป็น {job_name} (ค่า job_name จาก research open)")
    guard.verify_questions(draft, job)
    if checklist.full_split(manifest):
        pending_review = re.search(r"(?m)^- ตรวจการยืนยันก่อนส่ง:[ \t]*ยังไม่ยืนยัน[ \t]*$", draft)
        guard.require(pending_review is None, f"{job['topic_id']}: ยังตรวจงานก่อนส่งไม่เสร็จ ให้เจ้าของตรวจงานและยืนยันใหม่")

    placeholder = image_section(draft)
    guard.require(placeholder[1].strip() == "รอผลภาพ", "Expected 'รอผลภาพ' in the content draft")
    guard.require(guard.field(draft, IMAGE_FIELD) == "ไม่มี", "Content draft must leave the image inventory empty")
    return {path: data}, draft, placeholder


def image_files(path, manifest, job):
    data, report = worker_markdown(path, "image report", manifest, job)
    description = image_section(report)[1].strip()
    guard.require(description and description != "รอผลภาพ", "Image report is not finished")
    names = guard.inventory(report, IMAGE_FIELD)
    guard.require(len(names) <= 3, "At most three images are allowed")
    entries = re.split(r"(?m)(?=^[0-9]+\.[ \t]+)", description)
    images = {}
    for index, name in enumerate(names, 1):
        guard.safe_name(name, "image filename")
        filename = Path(name)
        guard.require(filename.stem == f"{job['topic_id']}_ภาพ-{index}", f"Wrong image topic or sequence: {name}")
        link = f"[{name}]({name})"
        heading = rf"[0-9]+\.[ \t]+{re.escape(link)}[ \t]*"
        matches = [entry for entry in entries if re.fullmatch(heading, entry.split("\n", 1)[0])]
        guard.require(len(matches) == 1, f"Expected one numbered image entry for {name}")
        for label in MASK_CHECKS:
            values = re.findall(rf"^[ \t]*- {label}:[ \t]*([^\n]*)$", matches[0], re.M)
            guard.require(len(values) == 1 and values[0].strip() in {"เบลอแล้ว", "ไม่พบ"},
                          f"{name}: ต้องระบุ '{label}' เป็น 'เบลอแล้ว' หรือ 'ไม่พบ' ก่อนรวมไฟล์")
        source = path.parent / name
        guard.require(source.resolve().parent == path.parent.resolve(), f"Image is outside the worker folder: {name}")
        images[source] = guard.read_bytes(source, "worker image")
    return {path: data, **images}, description, {source.name: data for source, data in images.items()}


def ready_receipt(root, manifest, topic, role, files):
    return {
        "status": "พร้อมรวม", "role": role, "manifest": manifest["manifest"], "topic": topic,
        "files": {path.relative_to(root).as_posix(): guard.sha256(data) for path, data in files.items()},
    }


def receipt_path(root, artifact):
    path = artifact.with_name(artifact.name + ".ready.json")
    return guard.team_path(root, path.relative_to(root).as_posix())


def mark_ready(root, manifest_path, topic, role, relative, *, received=None):
    manifest, job, result = work_scope(root, manifest_path, topic, received=received)
    full_split = checklist.full_split(manifest)
    guard.require(not full_split or received is not None, "Use --received-registry with the worker's own input for formats 3 and 5")
    path = worker_path(root, relative, result)
    reader = content_files if role == "content" else image_files
    lock_directory = guard.article_directory(root, manifest["article"])
    if received is not None:
        guard.require(checklist.is_split(manifest, job), "This topic is not assigned a content/image pair")
        owner = job["researcher"] if role == "content" else checklist.photo_owner(job, legacy=not full_split)
        expected = f"{owner}/input/ทะเบียน/{manifest['article_code']}/{manifest['revision']}"
        guard.require(received == expected, f"Use the registration in the worker's own input: {expected}")
        output = guard.team_path(root, f"{owner}/output")
        guard.require(path.resolve().is_relative_to(output.resolve()), f"Use the worker's own output: {output}")
        if full_split:
            expected_artifact = next(item[3] for item in checklist.role_paths(manifest, job) if item[0] == role)
            guard.require(relative == expected_artifact and path.resolve() == path,
                          f"Use the registered packet path: {expected_artifact}")
        lock_directory = path.parent
    with guard.creation_lock(lock_directory):
        guard.require(guard.inspect_revision(root, manifest_path, received=received) == manifest, "Registration changed during confirmation")
        files, _, _ = reader(path, manifest, job)
        receipt = receipt_path(root, path)
        guard.atomic_json(receipt, ready_receipt(root, manifest, topic, role, files))
    return receipt


def verify_ready(root, manifest, topic, role, artifact, files):
    receipt = receipt_path(root, artifact)
    guard.require(receipt.is_file(), f"รอ {role} แจ้งพร้อมรวม: {receipt}")
    expected = ready_receipt(root, manifest, topic, role, files)
    guard.require(guard.read_json(receipt) == expected, f"{role} เปลี่ยนหลังแจ้งพร้อมรวม ให้ตรวจและยืนยันอีกครั้ง: {artifact}")
    for path, data in files.items():
        guard.require(guard.read_bytes(path, "confirmed worker file") == data, f"{role} เปลี่ยนระหว่างรวม: {path}")


def combine_text(draft, placeholder, description, images):
    """Put the image report into the content draft's '## ภาพ' section (shared by merge and 02-10 format 4)."""
    final = draft[:placeholder.start(1)] + "\n" + description + "\n\n" + draft[placeholder.end(1):]
    final = re.sub(rf"^- {IMAGE_FIELD}:[^\n]*", lambda _: f"- {IMAGE_FIELD}: " + (", ".join(images) or "ไม่มี"), final, flags=re.M)
    return (final.rstrip("\n") + "\n").encode("utf-8")


def merge(root, manifest_path, topic, draft_path, report_path):
    manifest, job, result = work_scope(root, manifest_path, topic)
    draft_path = worker_path(root, draft_path, result)
    report_path = worker_path(root, report_path, result)
    draft_files, draft, placeholder = content_files(draft_path, manifest, job)
    report_files, description, images = image_files(report_path, manifest, job)
    retired = set(guard.inventory(draft, "ภาพที่เลิกใช้จากฉบับก่อน"))
    guard.require(not retired.intersection(images), "Image is marked retired in the content draft")

    result_data = combine_text(draft, placeholder, description, images)

    # Reuse the article lock so this publish cannot race a new dispatch.
    with guard.creation_lock(guard.article_directory(root, manifest["article"])):
        guard.inspect_revision(root, manifest_path)
        verify_ready(root, manifest, topic, "content", draft_path, draft_files)
        verify_ready(root, manifest, topic, "images", report_path, report_files)
        result.parent.mkdir(parents=True, exist_ok=True)
        existing = {path.name for path in result.parent.iterdir()
                    if path.name.startswith(topic + "_") and path.suffix.lower() in guard.IMAGE_EXTENSIONS}
        guard.require(existing.issubset(images), f"Unexpected existing image for {topic}")
        outputs = {**images, result.name: result_data}
        for name, data in outputs.items():
            target = result.parent / name
            if target.exists() or target.is_symlink():
                guard.require(not target.is_symlink() and guard.read_bytes(target, "existing output") == data,
                              f"Existing output differs: {target}")

        # Publish the complete Markdown last. Identical files from a partial run can be reused.
        with guard.private_tempdir(dir=result.parent) as folder:
            for name, data in outputs.items():
                target = result.parent / name
                if not target.exists():
                    staged = Path(folder) / name
                    staged.write_bytes(data)
                    os.link(staged, target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--draft")
    parser.add_argument("--images", help="Image worker's Markdown report")
    parser.add_argument("--ready", choices=("content", "images"), help="Confirm only this worker's checked files")
    parser.add_argument("--received-registry", help="Worker's team-relative input/ทะเบียน folder for this article and revision")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.ready:
            artifact = args.draft if args.ready == "content" else args.images
            if not artifact or (args.draft and args.images):
                parser.error("--ready content takes only --draft; --ready images takes only --images")
            result = mark_ready(root, args.manifest, args.topic, args.ready, artifact, received=args.received_registry)
        else:
            if args.received_registry:
                parser.error("--received-registry is for worker confirmation")
            if not args.draft or not args.images:
                parser.error("merging requires --draft and --images")
            manifest = guard.inspect_revision(root, args.manifest)
            guard.require(not checklist.full_split(manifest), "Use pack_received.py (format 3) or the category QC qc_gate.py (format 5) for content/image packets")
            result = merge(root, args.manifest, args.topic, args.draft, args.images)
    except (guard.GuardError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(result)


if __name__ == "__main__":
    main()
