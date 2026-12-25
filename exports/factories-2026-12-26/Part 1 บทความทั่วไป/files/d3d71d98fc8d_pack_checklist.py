"""Shared list of files that a received pack order requires."""
from dataclasses import dataclass
from pathlib import PurePosixPath

import revision_guard as guard


HEADING = "## ไฟล์ที่ 02-10 ต้องรับ"
QC_HEADING = "## ไฟล์ที่ QC หมวดต้องรับ"
# Format 3 = content/image pairs sent straight to 02-10 (kept for orders issued before category QC).
# Format 5 = one work order per category; each category's pairs go to that category's own QC station
# (02-1Q ... 02-9Q, 02-11Q, 02-12Q); 02-10 packs once every category that has work has passed its QC.
# (Format 4 = the retired central 02-11 QC; it is no longer supported.)
PAIR_FORMAT = 3
QC_FORMAT = guard.CATEGORY_FORMAT
DISPATCH_FORMAT = QC_FORMAT
SPLIT_FORMATS = (PAIR_FORMAT, QC_FORMAT)
CHECKLIST_FORMATS = (2, PAIR_FORMAT, QC_FORMAT)


@dataclass(frozen=True)
class Packet:
    topic: str
    sender: str
    part: str
    files: tuple[str, ...]
    inventory: str | None = None


def full_split(manifest):
    return manifest["plan"].get("dispatch_format") in SPLIT_FORMATS


def through_qc(manifest):
    return manifest["plan"].get("dispatch_format") == QC_FORMAT


def category_of(job):
    return guard.researcher_category(job["researcher"])


def categories(manifest):
    """Categories (1-9, 11-12) that have at least one job, in order."""
    return sorted({category_of(job) for job in manifest["jobs"]})


def category_jobs(manifest, category):
    return [job for job in manifest["jobs"] if category_of(job) == category]


def heading(manifest):
    return QC_HEADING if through_qc(manifest) else HEADING


def is_split(manifest, job):
    return full_split(manifest) or job["researcher"].startswith("02-6-")


def content_code(job):
    return f"02-{job['researcher'].split('-')[1]}"


def photo_owner(job, *, legacy=False):
    prefix = f"{content_code(job)}X-นักเจาะภาพ"
    if legacy:
        return prefix
    label = job["researcher"].split("-", 2)[2]
    if label.startswith("นักเจาะ"):
        return prefix + label.removeprefix("นักเจาะ")
    return f"{prefix}-{label}"


def role_paths(manifest, job):
    article, revision, topic = (manifest["article_code"], manifest["revision"], job["topic_id"])
    sender = content_code(job)
    content = f"{job['researcher']}/output/.split/{article}/{revision}/{topic}/เนื้อหา/ผลเจาะ.md"
    images = f"{photo_owner(job, legacy=not full_split(manifest))}/output/{article}/{revision}/{topic}/รายงานภาพ.md"
    return (("content", "เนื้อหา", sender, content), ("images", "ภาพ", sender + "X", images))


def base_files(manifest):
    brief = PurePosixPath(manifest["source_snapshot"]).name
    return (
        "ฐานงาน/manifest.json", "ฐานงาน/ฉบับล่าสุด.json", f"ฐานงาน/ต้นฉบับ/{brief}",
        *(f"ฐานงาน/{PurePosixPath(manifest[key]).name}" for key in ("table", "order")),
    )


def packets(manifest):
    rows = [Packet("ทั้งบทความ", "02-0", "ฐานงาน", base_files(manifest))]
    for job in manifest["jobs"]:
        topic = job["topic_id"]
        rows.append(Packet(topic, "02-0", "ใบงาน", (f"ฐานงาน/ใบงาน/{PurePosixPath(job['job']).name}",)))
        if is_split(manifest, job):
            for role, label, sender, original in role_paths(manifest, job):
                path = f"{topic}/{label}/{PurePosixPath(original).name}"
                rows.append(Packet(topic, sender, label, (path, path + ".ready.json"), path if role == "images" else None))
        else:
            path = f"ฐานงาน/ผลเจาะ/{topic}/{PurePosixPath(job['result']).name}"
            rows.append(Packet(topic, content_code(job), "ผลเจาะ", (path,), path))
    return rows


def render(rows, title=HEADING):
    lines = [title, "", "| หัวข้อ | ผู้ส่ง | ชุด | ไฟล์ที่ต้องรับ | ภาพที่แนบ |", "|---|---|---|---|---|"]
    for row in rows:
        files = "<br>".join(f"`{path}`" for path in row.files)
        images = "ตามรายการภาพในไฟล์หลัก หากระบุว่าไม่มีให้ใช้ไฟล์หลัก" if row.inventory else "—"
        lines.append(f"| {row.topic} | {row.sender} | {row.part} | {files} | {images} |")
    return lines


def read_order(text, manifest):
    """Verify the printed list against the registered routing before using it."""
    rows = packets(manifest)
    title = heading(manifest)
    lines = text.splitlines()
    headings = [index for index, line in enumerate(lines) if line.strip() == title]
    if not headings and manifest["plan"].get("dispatch_format") not in CHECKLIST_FORMATS:
        return rows
    guard.require(len(headings) == 1, f"ใบสั่งแพ็คต้องมีรายการ '{title.removeprefix('## ')}' หนึ่งรายการ")
    start = headings[0] + 1
    end = next((index for index in range(start, len(lines)) if lines[index].startswith("## ")), len(lines))
    actual = "\n".join(lines[start:end]).strip().splitlines()
    guard.require(actual == render(rows, title)[2:], "รายการรับไฟล์ในใบสั่งแพ็คไม่ตรงกับทะเบียน")
    return rows
