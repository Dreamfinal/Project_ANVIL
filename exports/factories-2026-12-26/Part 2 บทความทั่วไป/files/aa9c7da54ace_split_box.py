"""05 บก.จำแนกงานตามสาย as a Python-only ANVIL box: no Agent, no tokens (owner, 18 Nov 2026).

The worker runs `python -X utf8 เครื่องมือ/split_box.py` in the job folder, with no arguments. The program
  1. reads the passed article a judge sent (box.py `bundle`: article, Brief, images),
  2. reads the line `- ประเทศเป้าหมาย: <ประเทศ>[, …]` in section ก of the Brief (form of 01). Owner 26 Nov 2026:
     the Brief names the country only, the language is the one of that country (one lane per country). A Brief
     written before that keeps the old line `- ประเทศ / ภาษาเป้าหมาย: <ประเทศ> · <ชื่อสาย>[, …]`, still read,
  3. matches every entry with the lane registry of box.py, letter for letter,
  4. writes งาน/ผลจำแนกงาน.md and sends one piece per article per lane (box.py `split send`),
  5. writes one hold note (port พักงาน) for everything it could not send.

It never guesses a language: a Brief without that line, an entry that is not a country of the registry (or,
on the old line, `ประเทศ · ชื่อสาย` of the registry), or a lane this box has no port for goes to hold. Lanes that are clear are still sent.

Exit codes: 0 done (sent, held, or both) · 2 nothing could be written (the worker fails the job).
Python 3.8+, standard library only. Needs box.py next to it.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
import traceback

import box

FIELD = "ประเทศเป้าหมาย"
OLD_FIELD = "ประเทศ / ภาษาเป้าหมาย"  # Briefs made before 26 Nov 2026
BOX_NAME = "05 บก.จำแนกงานตามสาย"
WORK = "งาน"


class Unclear(Exception):
    """The Brief cannot be read safely: hold the whole job."""


def country_of(lane):
    """Registry value is `ภาษา · พื้นที่`; the Brief writes `ประเทศ · ชื่อสาย`."""
    return box.LANES[lane][0].split(" · ")[-1]


def target_field(text):
    """The raw value of the target line in section ก of a Brief made by 01, or None when there is no such
    line (an old Angle Plan, a free-form Brief). A placeholder of the form counts as empty (''). Two such
    lines raise Unclear: reading only the first would drop the lanes of the second without a trace."""
    lines = text.replace("\r\n", "\n").split("\n")
    start = next((i for i, line in enumerate(lines) if re.match(r"^## ก\. ", line)), None)
    if start is None:
        return None
    values = []
    for line in lines[start + 1:]:
        if line.startswith("## ") or line.startswith("### "):  # next section, or the short outline
            break
        match = re.match(r"^- ([^:]+?): *(.*?)\s*$", line)
        if match and match.group(1).strip() in (FIELD, OLD_FIELD):
            value = match.group(2).strip()
            values.append("" if box.PLACEHOLDER.fullmatch(value) else value)
    if len(values) > 1:
        raise Unclear(f"ส่วน ก ของ Brief มีบรรทัดเป้าหมาย (`- {FIELD}:` หรือแบบเก่า `- {OLD_FIELD}:`) {len(values)} บรรทัด "
                      "ต้องมีบรรทัดเดียว (หลายประเทศคั่นด้วยจุลภาค)")
    return values[0] if values else None


def match_entry(entry):
    """One entry of the target line → (lane, None) or (None, why not). An entry without `·` is a country and
    must be exactly the country of one lane of the registry (each lane is one country). An entry with `·` (the
    old line) needs both parts: a lane name of the registry and the country of that same lane (01 wrote
    `ประเทศ · ชื่อสาย`; the other order is read too, as the two names of one lane cannot point to another lane)."""
    if "·" not in entry:
        found = [lane for lane in box.LANES if entry == country_of(lane)]
        if len(found) == 1:
            return found[0], None
        if entry in box.LANES:
            return None, f"เป็นชื่อสายภาษา ไม่ใช่ชื่อประเทศ (สาย {entry} ใช้ประเทศ {country_of(entry)})"
        return None, "ไม่ใช่ประเทศในทะเบียน 24 สาย หรือชื่อไม่ตรงทะเบียนทุกตัวอักษร"
    parts = [p.strip() for p in entry.split("·")]
    if len(parts) != 2 or not all(parts):
        return None, "ไม่ใช่รูป `ประเทศ · ชื่อสาย`"
    first, second = parts
    found = [lane for lane in box.LANES
             if (second == lane and first == country_of(lane)) or (first == lane and second == country_of(lane))]
    if len(found) == 1:
        return found[0], None
    if first in box.LANES or second in box.LANES:
        lane = second if second in box.LANES else first
        return None, f"ประเทศไม่ตรงทะเบียน (สาย {lane} คู่กับประเทศ {country_of(lane)})"
    return None, "ไม่อยู่ในทะเบียน 24 สาย หรือชื่อไม่ตรงทะเบียนทุกตัวอักษร"


def read_targets(text, lanes_here):
    """(raw line or None, rows). A row = {"text", "lane", "status", "note"}; status is จัดครบ or ต้องชี้แจง."""
    raw = target_field(text)
    rows, seen = [], set()
    if not raw:
        return raw, rows
    for entry in (e.strip() for e in raw.split(",")):
        if not entry:
            continue
        lane, why = match_entry(entry)
        if lane is None:
            rows.append({"text": entry, "lane": None, "status": "ต้องชี้แจง", "note": why})
        elif lane in seen:
            continue  # the same lane written twice: one pack is enough
        elif lane not in lanes_here:
            seen.add(lane)
            rows.append({"text": entry, "lane": lane, "status": "ต้องชี้แจง",
                         "note": "กล่องนี้ไม่มีพอร์ตส่งของสายนี้"})
        else:
            seen.add(lane)
            rows.append({"text": entry, "lane": lane, "status": "จัดครบ", "note": "ไม่มี"})
    return raw, rows


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def title_of(articles, brief_text):
    for line in brief_text.replace("\r\n", "\n").split("\n"):
        match = re.match(r"^# Brief: *(\S.*?)\s*$", line)
        if match:
            return match.group(1)
    for _, (path, _) in sorted(articles.items()):
        for line in box.text_of(path, "the article").split("\n"):
            if line.startswith("# "):
                return line[2:].strip()
    return "ยังไม่ระบุ"


def report(articles, brief, images, raw, rows, root, now):
    """ผลจำแนกงาน.md after the template in the manual of 05, filled from the files alone."""
    brief_text = box.text_of(brief, "the Brief")
    good = [r for r in rows if r["status"] == "จัดครบ"]
    total = ("ยังไม่มีสายที่จัดครบ" if not good else
             "จัดครบทุกสายที่ Brief กำหนด" if len(good) == len(rows) else "จัดครบบางสาย")
    codes = sorted(articles)
    out = [f"# ผลจำแนกงาน: {title_of(articles, brief_text)}", "",
           f"- วันเวลาจัดงาน: {now.strftime('%Y-%m-%d %H:%M:%S')} Asia/Bangkok",
           f"- ชื่อบทความ: {title_of(articles, brief_text)}",
           f"- รหัสบทความ: {', '.join(codes)}",
           "- รุ่นงาน: ยังไม่ระบุ",
           f"- คลังวัตถุดิบ: in/{root.name}/",
           "- โฟลเดอร์ผลงาน: " + (", ".join(f"{c}__{r['lane']}" for r in good for c in codes) or "ยังไม่ได้จัด"),
           "- อ้างผลงานรอบก่อน: ไม่มี",
           "- ต้นฉบับที่เลือก: " + ", ".join(f"{articles[c][0].name} (ชื่อไฟล์ตรงรูป WCB_article_<รหัส>.md ที่กรรมการ 04 ส่งผ่าน)"
                                              for c in codes),
           f"- ประเทศที่ Brief กำหนด: {raw or 'ไม่ระบุ'}",
           f"- ผลรวม: {total}",
           "- ผู้จัด: โปรแกรม split_box.py (ไม่ใช้ AI) อ่านบรรทัด `" + FIELD + "` ของ Brief แล้วเทียบทะเบียนตรงตัว (ภาษาตามประเทศ)",
           "", "## สรุปรายสาย", "",
           "| ประเทศตาม Brief (ข้อความต้นทาง) | สายที่จับคู่ | สถานะ | โฟลเดอร์แพ็ก | ผลตรวจสำเนา | สิ่งที่ขาดหรือต้องชี้แจง |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        ok = r["status"] == "จัดครบ"
        out.append(f"| {cell(r['text'])} | {r['lane'] or 'จับคู่ไม่ได้'} | {r['status']} | "
                   f"{', '.join(f'{c}__' + r['lane'] for c in codes) if ok else 'ยังไม่ได้จัด'} | "
                   f"{'คัดลอกคงไบต์ (06-1 ตรวจ SHA-256 ซ้ำ)' if ok else 'ยังไม่ได้จัด'} | {cell(r['note'])} |")
    if not rows:
        out.append("| ไม่ระบุ | จับคู่ไม่ได้ | ต้องชี้แจง | ยังไม่ได้จัด | ยังไม่ได้จัด | Brief ไม่มีบรรทัดประเทศเป้าหมายที่อ่านได้ |")
    copies = "คัดลอกคงไบต์ทุกสาย" if good else "ยังไม่ได้จัด"
    out += ["", "## ไฟล์ในแต่ละแพ็ก", "",
            "ทุกสายใช้ไฟล์ชุดเดียวกัน โปรแกรมคัดลอกแบบคงไบต์และจดค่า SHA-256 ลง `ชิ้นงาน.json` ของทุกชิ้นงาน "
            "สถานีถัดไป (06-1) ตรวจ SHA-256 ของสำเนาเทียบค่านี้ก่อนรับงาน",
            "", "| หน้าที่ของไฟล์ | ไฟล์ต้นทาง | SHA-256 ต้นทาง | สำเนาตรงต้นทางในสาย |", "|---|---|---|---|"]
    listing = []
    for code in codes:
        path, digest = articles[code]
        listing.append(("บทความต้นฉบับ", path, digest))
    listing.append(("Brief", brief, box.sha256(brief.read_bytes())))
    for name in sorted(images):
        listing.append(("ภาพ", images[name][0], images[name][1]))
    for role, path, digest in listing:
        out.append(f"| {role} | {cell(path.relative_to(root).as_posix())} | {digest} | {copies} |")
    out += ["", "## ไฟล์ที่ไม่จัดเข้าแพ็ก", "", "ไม่มี", "", "## ข้อมูลสำหรับตรวจการรันซ้ำ", "",
            "- คำชี้แจงที่ใช้รอบนี้: ไม่มี", "",
            "| ไฟล์ในชุด input | ขนาดไบต์ | SHA-256 | บทบาทที่ตรวจได้ |", "|---|---|---|---|"]
    for role, path, digest in listing:
        out.append(f"| {cell(path.relative_to(root).as_posix())} | {path.stat().st_size} | {digest} | {role} |")
    waiting = [f"- `{r['text']}`: {r['note']}" for r in rows if r["status"] != "จัดครบ"]
    if not rows:
        waiting = ["- Brief ไม่มีบรรทัด `" + FIELD + "` ที่อ่านได้ ต้องให้ผู้ใช้ระบุประเทศเป้าหมาย"]
    out += ["", "## ข้อจำกัดและสิ่งที่ต้องดำเนินการต่อ", "", *(waiting or ["- ไม่มี"]), ""]
    return "\n".join(out)


def hold(job, reason):
    note, _ = box.hold_note(job, f"{BOX_NAME}: {reason}"[:2000])
    return note


def run(job):
    """Do the whole job in folder `job`. Returns (result dict, exit code)."""
    args = argparse.Namespace(input=str(job / "in"), out=str(job / "out"), in_port=None, out_port=None)
    try:
        articles, brief, images = box.bundle(args)
        brief_text = box.text_of(brief, "the Brief")
    except (box.BoxError, OSError, ValueError) as error:
        return {"status": "held", "why": str(error), "file": hold(job, f"ของที่เข้ามาใช้จัดสายไม่ได้: {error}")}, 0
    root = Path(args.input) / box.BUNDLE_PORT
    try:
        raw, rows = read_targets(brief_text, box.lanes_on_box(args))
    except Unclear as error:
        return {"status": "held", "why": str(error), "file": hold(job, f"{error} · ยังไม่ได้ส่งอะไรออกไป")}, 0
    good = [r["lane"] for r in rows if r["status"] == "จัดครบ"]
    result = {"status": "sent" if good else "held", "brief_line": raw, "lanes": good, "articles": sorted(articles)}
    if good:
        work = job / WORK
        work.mkdir(exist_ok=True)
        path = work / box.REPORT
        path.write_text(report(articles, brief, images, raw, rows, root, datetime.now(box.WEB_TZ)), encoding="utf-8")
        args.lane, args.report = good, str(path)
        try:
            result["sent"] = box.cmd_split_send(args)["sent"]
        except (box.BoxError, OSError, ValueError) as error:
            # box.py checks before it writes, but a disk error can stop it between two lanes: a half-made
            # piece must not leave, so the job fails (exit 2) and the worker sends nothing at all
            if any(any((Path(args.out) / lane).iterdir()) for lane in good):
                raise box.BoxError(f"sending stopped midway, pieces in out/ are not complete: {error}") from error
            return {"status": "held", "why": str(error), "file": hold(job, f"จัดแพ็กไม่สำเร็จ ยังไม่ได้ส่งอะไรออกไป: {error}")}, 0
    problems = [f"`{r['text']}` {r['note']}" for r in rows if r["status"] != "จัดครบ"]
    if raw is None:
        problems = [f"Brief ({brief.name}) ไม่มีบรรทัด `- {FIELD}:` ในส่วน ก (ไม่ใช่แบบฟอร์มของ 01) จึงไม่รู้ประเทศเป้าหมาย"]
    elif not rows:
        problems = [f"บรรทัด `{FIELD}` ของ Brief ({brief.name}) ยังว่าง"]
    if problems:
        sent = f"ส่งไปแล้ว: สาย {', '.join(good)}" if good else "ยังไม่ได้ส่งอะไรออกไป"
        result["held"] = problems
        result["file"] = hold(job, f"ภาษาที่ส่งต่อไม่ได้ ต้องให้ผู้ใช้ชี้แจง: {' · '.join(problems)} · {sent}")
    return result, 0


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
            raise ValueError("bad command: run split_box.py without arguments, or with --job FOLDER")
        result, code = run(job.resolve())
    except (box.BoxError, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        traceback.print_exc()  # into the worker's log.txt
        result, code = {"status": "error", "error": str(error) or type(error).__name__}, 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
