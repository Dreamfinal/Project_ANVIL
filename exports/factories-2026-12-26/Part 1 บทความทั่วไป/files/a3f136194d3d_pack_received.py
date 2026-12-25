"""Merge and pack one article from 02-10's received file packets."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import shutil
import sys

import merge_research_images as split
import pack_checklist as checklist
from pack_checklist import role_paths
import pack_research as pack
import revision_guard as guard


WAIT_MESSAGE = "รอไฟล์ตามใบสั่งแพ็ค"
QC_RECEIPT_PREFIX = "ใบผ่านQC.หมวด"  # + category number + ".json", one receipt per category QC
QC_WAIT_MESSAGE = "รอชุดผ่าน QC ของหมวดที่ยังไม่ส่งมา"


def local_path(root, relative):
    path = guard.team_path(root, relative)
    guard.require(path.resolve() == path, f"Received files must be ordinary local paths: {path}")
    return path


def copy_to(source, stage, relative):
    data = guard.read_bytes(source, "received file")
    target = guard.team_path(stage, relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as handle:
        handle.write(data)


def stage_confirmation(root, stage, inbox, job, role, label, worker, relative):
    packet = f"{inbox}/{job['topic_id']}/{label}"
    artifact = PurePosixPath(relative)
    receipt = local_path(root, f"{packet}/{artifact.name}.ready.json")
    confirmation = guard.read_json(receipt)
    guard.require(isinstance(confirmation, dict), f"Invalid readiness receipt from {worker}")
    files = confirmation.get("files", {})
    guard.require(isinstance(files, dict) and relative in files and len(files) <= 4, f"Invalid readiness packet from {worker}")
    for supplied in files:
        name = guard.safe_name(PurePosixPath(supplied).name, "received worker filename")
        guard.require(supplied == (artifact.parent / name).as_posix(), f"Unexpected file path from {worker}: {supplied}")
        guard.require(role == "images" or supplied == relative, "Unexpected file in the content packet")
        copy_to(local_path(root, f"{packet}/{name}"), stage, supplied)
    copy_to(receipt, stage, relative + ".ready.json")


def stage_regular(root, stage, base, job):
    topic = job["topic_id"]
    source = f"{base}/ผลเจาะ/{topic}"
    result = PurePosixPath(job["result"])
    copy_to(local_path(root, f"{source}/{result.name}"), stage, job["result"])
    text = guard.markdown(guard.team_path(stage, job["result"]), "staged work result")
    for name in image_names(text, topic):
        copy_to(local_path(root, f"{source}/{name}"), stage, (result.parent / name).as_posix())


def image_names(text, topic):
    names = guard.inventory(text, split.IMAGE_FIELD)
    for name in names:
        guard.safe_name(name, "received image filename")
        guard.require(name.startswith(topic + "_ภาพ-"), f"Image is not assigned to {topic}: {name}")
    return names


def stage_registration(root, stage, base, manifest, order, jobs=None):
    """Stage the registry files. `jobs` limits which work orders are required (a category QC holds only its own)."""
    jobs = manifest["jobs"] if jobs is None else jobs
    pointer = f"{guard.DISPATCHER}/output/{manifest['article']}/ฉบับล่าสุด.json"
    for name, relative in (("manifest.json", manifest["manifest"]), ("ฉบับล่าสุด.json", pointer)):
        copy_to(local_path(root, f"{base}/{name}"), stage, relative)
    brief = PurePosixPath(manifest["source_snapshot"]).name
    for relative in (manifest["source"], manifest["source_snapshot"]):
        copy_to(local_path(root, f"{base}/ต้นฉบับ/{brief}"), stage, relative)
    for key in ("table", "order"):
        name = PurePosixPath(manifest[key]).name
        copy_to(local_path(root, f"{base}/{name}"), stage, manifest[key])
        guard.require(guard.read_bytes(guard.team_path(stage, manifest[key]), key) == order, "Received order changed during staging")
    name = PurePosixPath(manifest["order"]).name
    copy_to(local_path(root, f"{base}/{name}"), stage, f"{guard.PACKER}/input/{name}")
    for relative in dict.fromkeys(job["job"] for job in jobs):  # a category order is shared by its topics
        copy_to(local_path(root, f"{base}/ใบงาน/{PurePosixPath(relative).name}"), stage, relative)


def waiting(code, revision, pending):
    return {"status": "waiting", "article_code": code, "revision": revision, "message": WAIT_MESSAGE, "waiting": pending}


def packet_available(root, inbox, row):
    if not all(local_path(root, f"{inbox}/{name}").is_file() for name in row.files):
        return False
    if row.inventory is not None:
        report = local_path(root, f"{inbox}/{row.inventory}")
        text = guard.markdown(report, "received image inventory")
        folder = PurePosixPath(row.inventory).parent.as_posix()
        return all(local_path(root, f"{inbox}/{folder}/{name}").is_file() for name in image_names(text, row.topic))
    return True


def pack_article(root, code, revision):
    guard.require(pack.CODE_PATTERN.fullmatch(code) and guard.REVISION_PATTERN.fullmatch(revision), "Use an article code and revision such as GN001 R002")
    inbox = f"{guard.PACKER}/input/ส่งเข้า/{code}/{revision}"
    base = inbox + "/ฐานงาน"
    manifest_file = local_path(root, f"{base}/manifest.json")
    base_wait = [{"topic": "ทั้งบทความ", "from": "02-0", "part": "ฐานงาน"}]
    if not manifest_file.is_file():
        return waiting(code, revision, base_wait)
    header = guard.read_json(manifest_file)
    guard.require(isinstance(header, dict) and isinstance(header.get("manifest"), str), "Invalid received manifest")
    if checklist.through_qc(header):
        return pack_released(root, code, revision, header)
    if not all(local_path(root, f"{inbox}/{name}").is_file() for name in checklist.base_files(header)):
        return waiting(code, revision, base_wait)
    manifest = pack.inspect_received(root, header["manifest"], base)
    guard.require(manifest["article_code"] == code and manifest["revision"] == revision, "Inbox code or revision differs from registration")
    table, order = (guard.read_bytes(local_path(root, f"{base}/{PurePosixPath(manifest[key]).name}"), key)
                    for key in ("table", "order"))
    guard.require(table == order, "Distribution table and pack order differ")
    text = order.decode("utf-8-sig").replace("\r\n", "\n")
    guard.identity_fields(text, manifest)
    rows = checklist.read_order(text, manifest)
    pending = [{"topic": row.topic, "from": row.sender, "part": row.part} for row in rows
               if not packet_available(root, inbox, row)]
    if pending:
        return waiting(code, revision, pending)

    workspace = local_path(root, f"{guard.PACKER}/output/.pack-work")
    workspace.mkdir(parents=True, exist_ok=True)
    # The verified registry layout adds several nested folders under output/.
    if sys.platform == "win32" and not str(workspace).startswith("\\\\?\\"):
        path = str(workspace)
        workspace = Path("\\\\?\\UNC\\" + path[2:] if path.startswith("\\\\") else "\\\\?\\" + path)
    with guard.private_tempdir(prefix=f"received-{code}-", dir=workspace) as directory:
        stage = Path(directory)
        stage_registration(root, stage, base, manifest, order)
        guard.require(guard.inspect_revision(stage, manifest["manifest"]) == manifest, "Received registration changed during staging")
        merged = []
        for job in manifest["jobs"]:
            if checklist.is_split(manifest, job):
                pair = role_paths(manifest, job)
                for role, label, worker, relative in pair:
                    stage_confirmation(root, stage, inbox, job, role, label, worker, relative)
                split.merge(stage, manifest["manifest"], job["topic_id"], pair[0][3], pair[1][3])
                merged.append(job["topic_id"])
            else:
                stage_regular(root, stage, base, job)
        result = pack.pack_one(stage, code, manifest["manifest"], publish_root=root, received_base=base)
        return {**result, "merged_topics": merged}


def long_path(folder):
    # The registry layout nests deeply; use the Windows long-path prefix like pack_article does.
    if sys.platform == "win32" and not str(folder).startswith("\\\\?\\"):
        text = str(folder)
        return Path("\\\\?\\UNC\\" + text[2:] if text.startswith("\\\\") else "\\\\?\\" + text)
    return folder


def raw_copy(root, source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(local_path(root, source), target)


def released_selection(stage_root, manifest):
    """Collect what write_stage needs from the combined results. Reads only; checks nothing."""
    jobs, images = [], []
    for job in manifest["jobs"]:
        data = guard.read_bytes(guard.team_path(stage_root, job["result"]), "combined result")
        text = data.decode("utf-8-sig").replace("\r\n", "\n")
        items = []
        for name in guard.inventory(text, split.IMAGE_FIELD):
            relative = (PurePosixPath(job["result"]).parent / name).as_posix()
            picture = guard.read_bytes(guard.team_path(stage_root, relative), "released image")
            items.append({"topic_id": job["topic_id"], "path": relative, "filename": name,
                          "sha256": guard.sha256(picture), "bytes": len(picture)})
        jobs.append({**job, "result_sha256": guard.sha256(data), "images": items})
        images += items
    keys = ("article", "article_code", "revision", "source", "source_type", "source_sha256", "source_snapshot",
            "manifest", "table", "order")
    return {**{key: manifest[key] for key in keys}, "jobs": jobs, "images": images,
            "picture_count": len(images), "question_count": sum(len(job["questions"]) for job in jobs)}


def pack_released(root, code, revision, manifest):
    """Format 5: pack what the category QC stations released.

    02-10 does not check anything on this route: files, receipts, content and images were checked by each
    category's QC (02-1Q ... 02-9Q, 02-11Q, 02-12Q), and the owner chose no check after packing. Every category that has work
    in this article must have its own receipt `ใบผ่านQC.หมวดN.json` in the inbox, otherwise 02-10 waits
    (a category that failed QC never produces a receipt, so the article is not packed).
    The previous output is still moved aside (not deleted) so it can be restored by hand.
    """
    box = f"{guard.PACKER}/input/ส่งเข้า/{code}/{revision}"
    pending = [{"topic": f"หมวด {category}", "from": guard.qc_dir(category), "part": "ชุดผ่าน QC"}
               for category in checklist.categories(manifest)
               if not local_path(root, f"{box}/{QC_RECEIPT_PREFIX}{category}.json").is_file()]
    if pending:
        return {**waiting(code, revision, pending), "message": QC_WAIT_MESSAGE}
    base = f"{box}/ฐานงาน"
    folder = long_path(guard.team_path(root, f"{guard.PACKER}/output/.pack-work"))
    folder.mkdir(parents=True, exist_ok=True)
    work = Path(guard.private_dir(prefix=f"{code}-qc-", dir=folder))
    stage_root, stage = work / "released", work / "stage"
    brief = PurePosixPath(manifest["source_snapshot"]).name
    raw_copy(root, f"{base}/manifest.json", guard.team_path(stage_root, manifest["manifest"]))
    for relative in (manifest["source"], manifest["source_snapshot"]):
        raw_copy(root, f"{base}/ต้นฉบับ/{brief}", guard.team_path(stage_root, relative))
    for key in ("table", "order"):
        raw_copy(root, f"{base}/{PurePosixPath(manifest[key]).name}", guard.team_path(stage_root, manifest[key]))
    for job in manifest["jobs"]:
        topic = job["topic_id"]
        raw_copy(root, f"{base}/ใบงาน/{PurePosixPath(job['job']).name}", guard.team_path(stage_root, job["job"]))
        draft = guard.read_bytes(local_path(root, f"{box}/{topic}/เนื้อหา/ผลเจาะ.md"), "released content").decode("utf-8-sig").replace("\r\n", "\n")
        report = guard.read_bytes(local_path(root, f"{box}/{topic}/ภาพ/รายงานภาพ.md"), "released image report").decode("utf-8-sig").replace("\r\n", "\n")
        names = guard.inventory(report, split.IMAGE_FIELD)
        description = split.image_section(report)[1].strip()
        result = guard.team_path(stage_root, job["result"])
        result.parent.mkdir(parents=True, exist_ok=True)
        result.write_bytes(split.combine_text(draft, split.image_section(draft), description, names))
        for name in names:
            raw_copy(root, f"{box}/{topic}/ภาพ/{name}", result.parent / name)
    selection = released_selection(stage_root, manifest)
    order = guard.read_bytes(guard.team_path(stage_root, manifest["order"]), "pack order")
    stage.mkdir()
    incomplete = pack.write_stage(stage_root, stage, selection, order)
    coverage = pack.coverage_observed(stage, manifest["article"])
    dest = guard.team_path(root, f"{guard.PACKER}/output/{manifest['article']}")
    backup = work / "previous"
    with pack.pack_lock(root, code):
        if dest.exists():
            dest.rename(backup)
        stage.rename(dest)
    shutil.rmtree(stage_root)
    if not backup.exists():
        work.rmdir()
    return {
        "article_code": code, "revision": revision, "status": "published", "route": "format 5 (ผ่าน QC รายหมวด)",
        "topics": len(selection["jobs"]), "questions": selection["question_count"], "images": selection["picture_count"],
        "topics_with_limits": incomplete, "coverage_observe": coverage,
        "check_pack": "ไม่ตรวจ — ตรวจที่ QC รายหมวดแล้ว",
        "output": str(dest), "backup": str(backup) if backup.exists() else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("code")
    parser.add_argument("revision")
    args = parser.parse_args()
    try:
        result = pack_article(args.root.resolve(), args.code, args.revision)
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"status": "error", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 3 if result["status"] == "waiting" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
