"""Check the dispatch queue, then generate handoff files from one approved plan."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter

import pack_checklist as checklist
import revision_guard as guard


INPUT = f"{guard.DISPATCHER}/input"
OUTPUT = f"{guard.DISPATCHER}/output"
CONTEXT = (
    ("หมวดงาน", "หมวดงาน [ลักษณะงาน]"),
    # country only: the language is the one of that country (owner 26 Nov 2026)
    ("ประเทศ", "ประเทศ [ประเทศที่จะให้ผู้อ่านอ่าน หรือประเทศปลายทาง]"),
    ("ผู้อ่าน", "ผู้อ่าน"),
    ("เป้าหมายของบทความ", "เป้าหมายของบทความ"),
    ("คีย์เวิร์ด", "คีย์เวิร์ด"),
)
QUESTIONS = re.compile(r"^## ต้องหาอะไร[^\S\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)
QUESTIONS_H3 = re.compile(r"^### ต้องหาอะไร[^\S\n]*\n(.*?)(?=^##+ |\Z)", re.M | re.S)
CATEGORY_TASK = re.compile(r"^## งาน (H1|H2-[1-9][0-9]*) · (.+)$", re.M)


def inputs(root, names):
    if not names:
        names = sorted(path.name for path in guard.team_path(root, INPUT).iterdir()
                       if path.is_file() and path.suffix.lower() in {".md", ".json"})
    guard.require(len(set(names)) == len(names), "Duplicate Brief in queue")
    return [source_path(name) for name in names]


def source_path(name):
    guard.safe_name(name, "Brief filename")
    guard.require(PurePosixPath(name).suffix.lower() in {".md", ".json"}, f"Invalid Brief extension: {name}")
    return f"{INPUT}/{name}"


def registrations(root):
    current = {}
    for path in guard.team_path(root, OUTPUT).glob("*/ฉบับล่าสุด.json"):
        pointer = guard.read_json(path)
        location = guard.team_path(root, pointer["manifest"])
        data = guard.read_bytes(location, "registered manifest")
        guard.require(guard.sha256(data) == pointer["manifest_sha256"], f"Registered manifest was modified: {location}")
        manifest = json.loads(data)
        source = manifest["source"]
        guard.require(source not in current, f"More than one current registration for {source}")
        current[source] = manifest
    return current


def category_blocks(text):
    """Split a category work order into {topic_id: (title, block)} by its '## งาน H1 · ...' headings."""
    found = list(CATEGORY_TASK.finditer(text))
    return {m[1]: (m[2].strip(), text[m.end():found[i + 1].start() if i + 1 < len(found) else len(text)])
            for i, m in enumerate(found)}


def verify_category_order(root, manifest, path, jobs):
    text = guard.markdown(path, "category work order")
    guard.identity_fields(text, manifest)
    category = checklist.category_of(jobs[0])
    guard.require(guard.field(text, "หมวด") == f"{category} · {guard.CATEGORY_NAMES[category]}", f"Wrong category in work order: {path}")
    blocks = category_blocks(text)
    guard.require(list(blocks) == [job["topic_id"] for job in jobs], f"Category work order lists different topics than the registry: {path}")
    for job in jobs:
        title, block = blocks[job["topic_id"]]
        guard.require(title == job["title"], f"Wrong work-order topic: {path}")
        section = QUESTIONS_H3.search(block)
        questions = re.findall(r"^[0-9]+\. ([^\n]+)$", section[1], re.M) if section else []
        guard.require(questions == job["questions"], f"Work-order questions differ from the registry: {path}")
        guard.require(all(child in block for child in job.get("h3", [])), f"Missing H3 in work order: {path}")
        guard.require(job["result"] in block, f"Work order does not name the registered output: {path}")


def verify_handoff(root, manifest):
    missing = []
    by_category = checklist.full_split(manifest) and manifest["plan"].get("dispatch_format") == guard.CATEGORY_FORMAT
    checked = set()
    for job in manifest["jobs"]:
        path = guard.team_path(root, job["job"])
        if not path.exists():
            if job["job"] not in missing:
                missing.append(job["job"])
            continue
        if by_category:
            if job["job"] not in checked:
                checked.add(job["job"])
                verify_category_order(root, manifest, path, [j for j in manifest["jobs"] if j["job"] == job["job"]])
            continue
        text = guard.markdown(path, "research work order")
        guard.identity_fields(text, manifest)
        guard.require(guard.field(text, "หัวข้อที่ได้รับ") == f"{job['topic_id']} · {job['title']}", f"Wrong work-order topic: {path}")
        section = QUESTIONS.search(text)
        questions = re.findall(r"^[0-9]+\. ([^\n]+)$", section[1], re.M) if section else []
        guard.require(questions == job["questions"], f"Work-order questions differ from the registry: {path}")
        guard.require(all(child in text for child in job.get("h3", [])), f"Missing H3 in work order: {path}")
        guard.require(job["result"] in text, f"Work order does not name the registered output: {path}")
    pair = []
    for key in ("table", "order"):
        path = guard.team_path(root, manifest[key])
        if not path.exists():
            missing.append(manifest[key])
            continue
        data = guard.read_bytes(path, key)
        text = data.decode("utf-8-sig")
        guard.identity_fields(text, manifest)
        checklist.read_order(text, manifest)
        for job in manifest["jobs"]:
            guard.require(job["job"] in text and job["result"] in text, f"Table/order does not name registered paths: {path}")
        pair.append(data)
    guard.require(len(pair) < 2 or pair[0] == pair[1], "Distribution table and pack order differ")
    return missing


def summary(manifest):
    jobs = []
    for job in manifest["jobs"]:
        info = {key: job[key] for key in ("topic_id", "researcher", "job", "result")}
        if checklist.full_split(manifest):
            info["photo_researcher"] = checklist.photo_owner(job)
        jobs.append(info)
    return {key: manifest[key] for key in ("article", "article_code", "revision", "manifest", "table", "order")} | {"jobs": jobs}


def probe(root, sources):
    current = registrations(root)
    rows = []
    for source in sources:
        digest = guard.sha256(guard.read_bytes(guard.team_path(root, source), "input Brief"))
        previous = current.get(source)
        row = {"source": source, "source_sha256": digest, "status": "new"}
        if previous is not None:
            row.update(summary(previous))
            row["status"] = "changed"
            if digest == previous["source_sha256"]:
                manifest = guard.inspect_revision(root, previous["manifest"])
                row["missing"] = verify_handoff(root, manifest)
                row["status"] = "incomplete" if row["missing"] else "ready"
        rows.append(row)
    return rows


def common_lines(manifest):
    return [
        f"- วันที่แจกงาน: {manifest['created_at'][:10]}",
        f"- ชื่อบทความ: {manifest['article']}",
        f"- รหัสบทความ: {manifest['article_code']}",
        f"- ฉบับงาน: {manifest['revision']}",
        f"- SHA-256 เอกสารต้นทาง: {manifest['source_sha256']}",
        f"- เอกสารต้นทางฉบับนี้: `{manifest['source_snapshot']}`",
        f"- ทะเบียนฉบับงาน: `{manifest['manifest']}`",
        f"- ชนิดเอกสารต้นทาง: {manifest['source_type']}",
        f"- เอกสารต้นทาง: `{manifest['source']}`",
    ]


def context_lines(plan, count):
    context = plan.get("job_context", {})
    return [f"- {label}: {context.get(key) or 'ไม่ได้ระบุ'}" for key, label in CONTEXT[:count]]


def job_text(manifest, job, topics):
    plan = manifest["plan"]
    h1 = next((item["title"] for item in topics if item["topic_id"] == "H1"), "ไม่ได้ระบุ")
    number = f"{int(job['researcher'].split('-')[1]):02d}"
    result = PurePosixPath(job["result"])
    related = [f"  - {item['topic_id']} · {item['title']}" for item in topics if item["topic_id"] != job["topic_id"]]
    shared = plan.get("job_context", {}).get("ข้อมูลร่วม", "")
    details = "\n\n".join(item for item in (shared, job.get("provided")) if item)
    photo = [f"- นักเจาะภาพที่รับสำเนาใบงาน: `{checklist.photo_owner(job)}/`"] if checklist.full_split(manifest) else []
    return [
        f"# ใบงานเจาะ: {job['title']}", "", *common_lines(manifest),
        f"- H1 ของบทความ: {h1}", f"- หัวข้อที่ได้รับ: {job['topic_id']} · {job['title']}",
        f"- นักเจาะที่รับผิดชอบ: {number} · `{job['researcher']}/`", *photo, "",
        "## บริบทจากเอกสารต้นทาง", "", *context_lines(plan, len(CONTEXT)),
        "- หัวข้ออื่นในบทความ (ไว้รู้บริบท ไม่ต้องค้น):" if related else "- หัวข้ออื่นในบทความ (ไว้รู้บริบท ไม่ต้องค้น): ไม่มี",
        *related, "", "## หัวข้อย่อยภายใต้หัวข้อที่ได้รับ", "",
        *([f"- {child}" for child in job["h3"]] or ["ไม่มี"]), "", "## ต้องหาอะไร", "",
        *(f"{index}. {question}" for index, question in enumerate(job["questions"], 1)), "",
        "## ข้อมูลหรือข้อจำกัดที่ต้นทางให้มาแล้ว", "", details or "ไม่มี", "", "## ภาพที่ต้องการ", "",
        "- จำนวน: ไม่เกิน 3 ภาพ ใช้สกุลไฟล์ภาพที่ได้มา",
        f"- แนวภาพ: {job.get('image') or 'ไม่ได้ระบุในเอกสารต้นทาง'}", "", "## ส่งผลงานที่", "",
        f"- โฟลเดอร์ (นับจากรากทีม): `{result.parent.as_posix()}/`", f"- ไฟล์ข้อมูล: `{result.name}`",
        f"- พาธผลเจาะที่จองไว้: `{job['result']}`", f"- ไฟล์ภาพ: `{job['topic_id']}_ภาพ-[เลขลำดับ].[นามสกุลเดิม]` เรียงเลข 1 ถึง 3",
    ]


def category_text(manifest, category, jobs, topics):
    """One work order (.md) per category: every H1/H2 of the article that belongs to this category."""
    plan = manifest["plan"]
    h1 = next((item["title"] for item in topics if item["topic_id"] == "H1"), "ไม่ได้ระบุ")
    name = guard.CATEGORY_NAMES[category]
    mine = {job["topic_id"] for job in jobs}
    related = [f"  - {item['topic_id']} · {item['title']}" for item in topics if item["topic_id"] not in mine]
    shared = plan.get("job_context", {}).get("ข้อมูลร่วม", "")
    lines = [
        f"# ใบสั่งงานหมวด {category}: {name}", "", *common_lines(manifest),
        f"- H1 ของบทความ: {h1}", f"- หมวด: {category} · {name}",
        f"- นักเจาะเนื้อหาที่รับผิดชอบ: {category:02d} · `{jobs[0]['researcher']}/`",
        f"- นักเจาะภาพที่รับสำเนาใบสั่งงาน: `{checklist.photo_owner(jobs[0])}/`",
        f"- QC ของหมวดนี้: `{guard.qc_dir(category)}/`", f"- จำนวนหัวข้อในหมวดนี้: {len(jobs)}", "",
        "## บริบทจากเอกสารต้นทาง", "", *context_lines(plan, len(CONTEXT)),
        "- หัวข้ออื่นในบทความ (ไว้รู้บริบท ไม่ต้องค้น):" if related else "- หัวข้ออื่นในบทความ (ไว้รู้บริบท ไม่ต้องค้น): ไม่มี",
        *related, "",
    ]
    for job in jobs:
        result = PurePosixPath(job["result"])
        details = "\n\n".join(item for item in (shared, job.get("provided")) if item)
        lines += [
            f"## งาน {job['topic_id']} · {job['title']}", "",
            f"- ผลเจาะที่จองไว้: `{job['result']}`", f"- โฟลเดอร์ส่งผลงาน (นับจากรากทีม): `{result.parent.as_posix()}/`",
            f"- ไฟล์ข้อมูล: `{result.name}`",
            f"- ไฟล์ภาพ: `{job['topic_id']}_ภาพ-[เลขลำดับ].[นามสกุลเดิม]` เรียงเลข 1 ถึง 3 (ไม่เกิน 3 ภาพ ใช้สกุลไฟล์ภาพที่ได้มา)",
            f"- แนวภาพ: {job.get('image') or 'ไม่ได้ระบุในเอกสารต้นทาง'}", "",
            "### หัวข้อย่อยภายใต้หัวข้อนี้", "", *([f"- {child}" for child in job["h3"]] or ["ไม่มี"]), "",
            "### ต้องหาอะไร", "", *(f"{index}. {question}" for index, question in enumerate(job["questions"], 1)), "",
            "### ข้อมูลหรือข้อจำกัดที่ต้นทางให้มาแล้ว", "", details or "ไม่มี", "",
        ]
    lines += ["## ส่งงานให้ใคร", "",
              f"- ทั้งนักเจาะเนื้อหาและนักเจาะภาพส่งผลของแต่ละงานข้างต้นให้ `{guard.qc_dir(category)}/` เท่านั้น",
              "- QC ตรวจครั้งเดียว ไม่มีรอบแก้ งานที่ไม่ผ่านจะตก QC"]
    return lines


def table_text(manifest, topics):
    jobs = manifest["jobs"]
    h1_count = sum(item["topic_id"] == "H1" for item in topics)
    researcher_counts = Counter(job["researcher"] for job in jobs)
    lines = [
        f"# ตารางแจกงาน: {manifest['article']}", "", *common_lines(manifest), *context_lines(manifest["plan"], 2),
        f"- จำนวนหัวข้อ: {len(topics)} (H1 {h1_count} ข้อ + H2 {len(topics) - h1_count} ข้อ) · ส่งใบงาน: {len(jobs)} ใบ",
        "", "## สรุปการแจกงาน", "",
        *(f"#### {job['topic_id'].split('-')[0]}: {job['title']} ใช้ตัวเจาะ {int(job['researcher'].split('-')[1]):02d}" for job in jobs),
        "", "## รายละเอียด", "",
        "| หัวข้อ | ข้อความ | นักเจาะ | ใบงาน | ผลงานจะอยู่ที่ | เหตุผล (เมื่อคาบเกี่ยว) |", "|---|---|---|---|---|---|",
    ]
    for job in jobs:
        row = (job["topic_id"], job["title"], job["researcher"], f"`{job['job']}`", f"`{job['result']}`", job.get("reason") or "-")
        lines.append("| " + " | ".join(value.replace("|", "\\|") for value in row) + " |")
    children = [f"- {item['topic_id']} · {item['title']} → {child}" for item in topics for child in item.get("h3", [])]
    if children:
        lines += ["", "## H3 ที่แนบกับใบงาน H2", "", *children]
    if manifest["plan"].get("dispatch_format") in checklist.CHECKLIST_FORMATS:
        lines += ["", *checklist.render(checklist.packets(manifest), checklist.heading(manifest))]
    if jobs:
        lines += ["", "## สั่งรันต่อ", ""]
        if checklist.through_qc(manifest):
            code, revision = manifest["article_code"], manifest["revision"]
            lines += ["ผู้ประสานวางสำเนาใบสั่งงานหมวดและทะเบียนชุดเดียวกันใน `input/` ของทั้งคู่ (เนื้อหาและภาพ) แล้วสั่ง `รันโรงงาน` ตามใบสั่งงาน", ""]
            for category in checklist.categories(manifest):
                group = checklist.category_jobs(manifest, category)
                lines.append(f"- หมวด {category}: `{group[0]['researcher']}/` และ `{checklist.photo_owner(group[0])}/` — "
                             f"{len(group)} งาน → ส่งผลให้ `{guard.qc_dir(category)}/`")
            lines += ["", f"แต่ละหมวดวางชุดที่พร้อมใน `input/ส่งเข้า/{code}/{revision}/` ของ QC หมวดนั้น แล้วสั่ง `รันโรงงาน {code} {revision}` ที่โฟลเดอร์ QC หมวดนั้น",
                      "", f"เมื่อ QC หมวดไหนปล่อยชุดผ่านที่ `output/ผ่าน/{code}/{revision}/` ให้วางทั้งโฟลเดอร์ลงใน `input/ส่งเข้า/{code}/{revision}/` ของ 02-10 (รวมทุกหมวดไว้ที่เดียวกัน) "
                      f"เมื่อครบทุกหมวดที่มีงาน ให้สั่ง `รันโรงงาน {code} {revision}` ที่ `{guard.PACKER}/`",
                      "", "หมวดที่ไม่มีงานในบทความนี้ไม่ต้องรัน 02-10 ไม่รอหมวดนั้น หมวดที่ตก QC ทำให้ 02-10 ไม่แพ็คบทความนี้จนกว่าผู้ใช้จะตัดสิน"]
        elif checklist.full_split(manifest):
            lines += ["ผู้ประสานวางสำเนาใบงานและทะเบียนชุดเดียวกันใน `input/` ของทั้งคู่ แล้วสั่ง `รันโรงงาน` ตามใบงาน", ""]
            for name, count in sorted(researcher_counts.items()):
                job = next(job for job in jobs if job["researcher"] == name)
                lines.append(f"- `{name}/` และ `{checklist.photo_owner(job)}/` — {count} ใบงานต่อฝ่าย")
            code, revision = manifest["article_code"], manifest["revision"]
            lines += ["", f"วางชุดที่พร้อมใน `input/ส่งเข้า/{code}/{revision}/` ของ 02-10 ตามรายการ แล้วสั่ง `รันโรงงาน {code} {revision}`"]
        else:
            lines += ["ผู้ใช้หยิบไฟล์จาก `ส่งต่อ/` ไปวางที่ `input/` ของแต่ละปลายทางเอง", "",
                      "สั่ง `รันโรงงาน` ที่นักเจาะต่อไปนี้", "",
                      *(f"- `{name}/` — {count} ใบงาน" for name, count in sorted(researcher_counts.items())),
                      "", f"เมื่อนักเจาะส่งครบ ให้สั่ง `รันโรงงาน {manifest['article_code']}` ที่ `{guard.PACKER}/`"]
    unassigned = manifest["plan"].get("unassigned", [])
    if unassigned or not topics:
        lines += ["", "## หัวข้อที่ไม่ได้แจก", "",
                  *([f"- {item['topic_id']} · {item['title']} — {item['reason']}" for item in unassigned] or ["ไม่พบ H1 หรือ H2 ที่แจกได้จากเอกสารต้นทาง"])]
    return lines


def payloads(manifest):
    topics = [*manifest["jobs"], *manifest["plan"].get("unassigned", [])]
    topics.sort(key=lambda topic: 0 if topic["topic_id"] == "H1" else int(topic["topic_id"].split("-")[1]))
    def encode(lines):
        return ("\n".join(lines) + "\n").encode("utf-8")
    table = encode(table_text(manifest, topics))
    if checklist.through_qc(manifest):
        orders = {}
        for category in checklist.categories(manifest):
            group = checklist.category_jobs(manifest, category)
            orders[group[0]["job"]] = encode(category_text(manifest, category, group, topics))
    else:
        orders = {job["job"]: encode(job_text(manifest, job, topics)) for job in manifest["jobs"]}
    return {**orders, manifest["table"]: table, manifest["order"]: table}


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(data)
            staged.close()
            os.link(temporary, path)
        finally:
            staged.close()
            temporary.unlink()


def repair(root, manifest):
    directory = guard.article_directory(root, manifest["article"])
    with guard.creation_lock(directory):
        manifest = guard.inspect_revision(root, manifest["manifest"])
        missing = verify_handoff(root, manifest)
        if not missing:
            return []
        if manifest["plan"].get("dispatch_format") in (1, *checklist.CHECKLIST_FORMATS):
            data = payloads(manifest)
            for relative, expected in data.items():
                if relative not in missing:
                    guard.require(guard.read_bytes(guard.team_path(root, relative), "existing handoff") == expected,
                                  f"Existing handoff differs from the registered template: {relative}")
        else:
            # Legacy manifests did not store all the wording used in individual work orders.
            table, order = manifest["table"], manifest["order"]
            available = next((path for path in (table, order) if path not in missing), None)
            data = {path: guard.read_bytes(guard.team_path(root, available), "existing table or order")
                    for path in (table, order) if available is not None}
            unknown = [path for path in missing if path not in data]
            guard.require(not unknown, "Original legacy handoff required for: " + ", ".join(unknown))
        for relative in missing:
            write_new(guard.team_path(root, relative), data[relative])
        guard.require(not verify_handoff(root, guard.inspect_revision(root, manifest["manifest"])), "Incomplete handoff after generation")
        return missing


def validate_dispatch_plan(root, plan):
    plan, data = guard.validate_plan(root, plan)
    guard.require(plan.get("source_sha256") == guard.sha256(data), "Use the Brief digest returned by probe")
    guard.require(source_path(PurePosixPath(plan["source"]).name) == plan["source"], "Use a Brief directly inside input/")
    context = plan.get("job_context", {})
    guard.require(isinstance(context, dict) and all(isinstance(value, str) for value in context.values()), "Invalid job context")
    assigned = {job["topic_id"] for job in plan["jobs"]}
    skipped = plan.get("unassigned", [])
    guard.require(isinstance(skipped, list), "unassigned must be a list")
    for item in skipped:
        guard.require(isinstance(item, dict) and all(isinstance(item.get(key), str) and item[key].strip() for key in ("topic_id", "title", "reason")), "Invalid unassigned topic")
        topic = item["topic_id"]
        guard.require(re.fullmatch(r"H1|H2-[1-9][0-9]*", topic) and topic not in assigned, f"Invalid or duplicate topic: {topic}")
        guard.require(isinstance(item.get("h3", []), list) and all(isinstance(child, str) for child in item.get("h3", [])), "Invalid unassigned H3")
        assigned.add(topic)
    for job in plan["jobs"]:
        guard.require(all(isinstance(job.get(key, ""), str) for key in ("provided", "image", "reason")), "Invalid work-order text")
        guard.require(all("\n" not in question and "\r" not in question for question in job["questions"]), "Each question must fit on one line")
    plan["dispatch_format"] = checklist.DISPATCH_FORMAT
    return plan


def generate(root, plans, force_new=False):
    guard.require(isinstance(plans, list) and plans, "Pass a nonempty JSON array of article plans")
    plans = [validate_dispatch_plan(root, plan) for plan in plans]
    for field in ("source", "article", "article_code"):
        guard.require(len({plan[field] for plan in plans}) == len(plans), f"Duplicate {field} in dispatch queue")
    with guard.creation_lock(guard.team_path(root, OUTPUT)):
        current = registrations(root)
        for plan in plans:
            previous = current.get(plan["source"])
            if previous:
                guard.require(all(previous[key] == plan[key] for key in ("article", "article_code")), "Changed Brief must keep its registered name and code")
            guard.ensure_unique_code(root, plan["article"], plan["article_code"])
        for plan in plans:
            previous = current.get(plan["source"])
            if previous and previous["source_sha256"] == plan["source_sha256"] and not force_new:
                manifest = previous
            else:
                manifest = guard.create_revision(root, plan, force_new=force_new)
            written = repair(root, manifest)
            status = "generated" if manifest.get("created") else ("repaired" if written else "ready")
            yield {**summary(manifest), "status": status, "written": written}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("probe", "repair"):
        command = commands.add_parser(name)
        command.add_argument("files", nargs="*", help="Exact filenames in 02-0 input; omit for all")
    command = commands.add_parser("generate")
    command.add_argument("--plan", required=True, help="JSON array in a UTF-8 file, or - for stdin")
    command.add_argument("--force-new", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    start = perf_counter()
    completed = []
    try:
        if args.command == "generate":
            plans = json.loads(sys.stdin.buffer.read().decode("utf-8-sig")) if args.plan == "-" else guard.read_json(Path(args.plan))
            for item in generate(root, plans, force_new=args.force_new):
                completed.append(item)
        else:
            completed = probe(root, inputs(root, args.files))
            if args.command == "repair":
                for row in completed:
                    if row["status"] == "incomplete":
                        row["written"] = repair(root, guard.inspect_revision(root, row["manifest"]))
                        row["missing"] = []
                        row["status"] = "repaired"
    except (guard.GuardError, OSError, ValueError, KeyError) as error:
        print(json.dumps({"completed": completed, "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps({"completed": completed, "elapsed_seconds": round(perf_counter() - start, 3)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
