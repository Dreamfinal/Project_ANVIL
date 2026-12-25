"""Lane ไทย skips translation: 06-1 and 06-2 of lane ไทย run as Python boxes, no AI (owner, 18 Nov 2026).

The articles of team 03 are written in Thai, so the Thai lane has nothing to translate. The two boxes stay in the
flow (no rewiring) and run this one file with no arguments; it tells the station from the input port folder:

  in/แพ็กสาย/    → 06-1: writes a short ใบมอบหมาย.md and sends the piece on (box.py `assign send`)
  in/ใบมอบหมาย/  → 06-2: the Thai source itself becomes the "translation" WCB_article_<CODE>.TH.md, after the
                    checks box.py makes on a real translation (H1/H2 count, `---` header with title and
                    meta_description), and the piece goes on to 07 บก.ทำรูป

A piece of another lane, a missing file or a file changed since 05 goes to the hold port พักงาน (exit 0).
Nothing on the port = exit 0, nothing sent. Exit 2 only when no hold note can be written either.
Python 3.8+, standard library only. Needs box.py next to it.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import traceback

import box

LANE = "ไทย"
WORK = "งาน"
STATION_OF_PORT = {box.STATIONS["assign"]["in"]: "assign", box.STATIONS["translate"]["in"]: "translate"}
NAMES = {"assign": "06-1 บก.แปล · ไทย", "translate": "06-2 นักแปล · ไทย"}


def station_of(job):
    """assign or translate, from the input port folders the worker made for this box."""
    inputs = job / "in"
    ports = sorted(p.name for p in inputs.iterdir() if p.is_dir()) if inputs.is_dir() else []
    found = [STATION_OF_PORT[p] for p in ports if p in STATION_OF_PORT]
    if len(found) != 1:
        raise box.BoxError(f"cannot tell 06-1 from 06-2: input ports here are {', '.join(ports) or 'none'} "
                           f"(expected exactly one of {', '.join(STATION_OF_PORT)})")
    return found[0]


def assignment_text(manifest, title, now):
    return "\n".join([
        f"# ใบมอบหมายงานแปล: {title}", "",
        "## ผู้รับงาน", "",
        f"- สายภาษา: {LANE}",
        "- นักแปล: ไม่ต้องใช้นักแปล (โปรแกรม thai_lane.py ไม่ใช้ AI)",
        "- ภาษาปลายทาง: ไทย",
        "- รูปแบบท้องถิ่น: th-TH (ไทย)", "",
        "## ข้อมูลบทความ", "",
        "- ต้นฉบับเขียนเป็นภาษาไทยอยู่แล้ว ภาษาปลายทางเป็นภาษาเดียวกัน จึงไม่แปลและไม่แก้เนื้อหา",
        f"- 06-2 สายไทยส่งต้นฉบับไบต์เดิมต่อในชื่อบทความแปล `{box.translation_name(manifest)}`", "",
        "## ข้อกำหนดของผู้ใช้", "",
        "ไม่มี (เจ้าของกำหนด 2026-11-18: สายไทยข้ามขั้นแปล)", "",
        "## ต้นฉบับ", "",
        f"- ชื่อไฟล์: {manifest['ต้นฉบับ']}",
        f"- ตำแหน่ง: ในชิ้นงาน `{manifest['ชิ้นงาน']}`", "",
        "## บรีฟ / Angle Plan และข้อมูลประกอบที่ส่งต่อ", "",
        f"- ไฟล์: {manifest['Brief']}" + (f" และรูปเดิม {', '.join(manifest['รูปเดิม'])}" if manifest["รูปเดิม"] else ""),
        f"- ตำแหน่ง: ในชิ้นงาน `{manifest['ชิ้นงาน']}`", "",
        "## ข้อมูลหรือผู้แปลที่ขาด", "",
        "ไม่มี", "",
        f"_เขียนโดยโปรแกรม {now.strftime('%Y-%m-%d %H:%M:%S')} Asia/Bangkok_", ""])


def assign(job, args):
    manifest, grouped = box.read_piece(args, "assign")
    fields, _ = box.split_header(box.text_of(grouped["source"][0], "the source"))
    work = job / WORK
    work.mkdir(exist_ok=True)
    path = work / box.ASSIGNMENT
    path.write_text(assignment_text(manifest, fields.get("title") or manifest["รหัสบทความ"],
                                    datetime.now(box.WEB_TZ)), encoding="utf-8")
    args.assignment = str(path)
    return box.cmd_assign_send(args)


def translate(job, args):
    manifest, grouped = box.read_piece(args, "translate")
    source = grouped["source"][0]
    text = box.text_of(source, "the source")
    h1, h2 = box.headings(text)
    box.require(h1 == 1, f"the Thai source must have one H1, it has {h1}")
    box.translated_header(text)  # 08 builds the web header from title and meta_description
    files = box.forward(grouped, "translate") + [(box.translation_name(manifest), source)]
    result = box.finish(args, "translate", manifest, files)
    result["note"] = f"lane {LANE}: the Thai source goes on unchanged as {box.translation_name(manifest)} (H1 {h1} / H2 {h2})"
    return result


def run(job):
    args = argparse.Namespace(input=str(job / "in"), out=str(job / "out"), in_port=None, out_port=None,
                              lane=[LANE], assignment=None)
    station = None
    try:
        station = station_of(job)
        return (assign if station == "assign" else translate)(job, args), 0
    except box.Waiting as wait:
        return {"status": "waiting", "message": str(wait)}, 0
    except (box.BoxError, OSError, ValueError, KeyError) as error:
        out = Path(args.out)
        # any piece folder in a send port, even an empty one (send_piece makes the folder before copying):
        # the worker would send it as a piece, so fail the job and let nothing leave
        sent = [p for p in out.rglob("*") if len(p.relative_to(out).parts) >= 2
                and p.relative_to(out).parts[0] != box.HOLD_PORT] if out.is_dir() else []
        if sent:
            raise box.BoxError(f"sending stopped midway, out/ is not complete: {error}") from error
        reason = f"{NAMES.get(station, 'สายไทย 06-1/06-2')} (thai_lane.py): ส่งต่อไม่ได้ ยังไม่ได้ส่งอะไรออกไป: {error}"
        note, _ = box.hold_note(job, reason[:2000])
        return {"status": "held", "why": str(error), "file": note}, 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if argv[:1] == ["--job"] and len(argv) == 2:
            job = Path(argv[1])
        elif not argv:
            here = Path.cwd()
            job = here if (here / "in").is_dir() else Path(__file__).resolve().parent.parent
        else:
            raise ValueError("bad command: run thai_lane.py without arguments, or with --job FOLDER")
        result, code = run(job.resolve())
    except (box.BoxError, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        traceback.print_exc()  # into the worker's log.txt
        result, code = {"status": "error", "error": str(error) or type(error).__name__}, 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
