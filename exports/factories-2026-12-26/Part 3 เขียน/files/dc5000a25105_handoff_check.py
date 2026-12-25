"""ANVIL post-check (🔎 ตัวตรวจหลังงาน) for news formula 1 Part 3, boxes 07 → 12.

Runs after the agent, before anything is sent: checks that what the box wrote carries the IDs the next box needs,
under the agreed file names, and nothing from another story. A failure is sent back to the agent with the reason
(retry). One file for every box; the box is found from its label.

IDs:  รหัสชุดข่าว (story) · ฉบับ (R001…) · รหัสใบงาน = <story>-<NN> · รหัสนักเจาะ NN
      รหัสข่าว (one article) = <story>-A<n>, set by 09, kept to Part 4.
      Format 4 (20 Nov 2026): a story CC-YYYY-NNN (from 05) gives รหัสข่าว CC-<หมวด>-YYYY-NNN-A<n>; 09 picks หมวด
      in its plan field หมวดข่าว (writer port 01–11) and this check writes the code and the file name from it.
      Older stories keep <story>-A<n>.
Called by ANVIL as: python handoff_check.py after <job folder>  → writes _check_result.json
"""
import json
import re
import shutil
import sys
from pathlib import Path

STORY = r"[A-Za-z0-9][A-Za-z0-9._-]{1,63}"
REV = r"R\d{3,}"
NEWS = STORY  # <story>-A<n>; checked with news_ok()
INTERNAL = re.compile(r"^(?:_data(?:-\d+)?b?\.json|ข้อความ(?:-\d+)?\.txt)$")


class Bad(Exception):
    def __init__(self, text, retry=True):
        super().__init__(text)
        self.retry = retry


def clean(text):
    return text.replace("**", "").replace("`", "").replace("﻿", "")


def values(text, label, pattern=STORY):
    return re.findall(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?" + label + r"\s*[:：|]\s*(" + pattern + r")(?=\s|\||$)",
                      clean(text))


def one(text, label, where, pattern=STORY):
    found = set(values(text, label, pattern))
    if len(found) != 1:
        raise Bad(f"{where}: ต้องมีบรรทัด {label}: <รหัส> หนึ่งค่า (พบ {len(found)} ค่า)")
    return found.pop()


def lane_of(text):
    m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?รหัสนักเจาะ\s*[:：|]\s*(?:นักเจาะ\s*)?(\d{1,2})(?=[\s|\-·]|$)",
                  clean(text))
    return m[1].zfill(2) if m else None


def identity_lines(text):
    return bool(values(text, "รหัสชุดข่าว") and values(text, "รหัสใบงาน"))


def news_ok(news, story):
    return re.fullmatch(re.escape(story) + r"-A\d{1,2}", news) is not None


# format 4: story CC-YYYY-NNN from 05 → article CC-<หมวด>-YYYY-NNN-A<n>
NEW_STORY = re.compile(r"([A-Z]{2})-(\d{4})-(\d{3,})")
DESKS = {"01": "FX", "02": "CB", "03": "DATA", "04": "ECO", "05": "IDX", "06": "STK",
         "07": "COM", "08": "CRY", "09": "INV", "10": "GEO", "11": "PPL"}
DESK_NAMES = {"ค่าเงิน": "01", "ธนาคารกลาง": "02", "ตัวเลขเศรษฐกิจ": "03", "เศรษฐกิจรายประเทศ": "04",
              "ตลาดหุ้น": "05", "หุ้นรายบริษัท": "06", "โภคภัณฑ์": "07", "คริปโต": "08", "กองทุน": "09",
              "การเมือง": "10", "บุคคลการเงิน": "11"}


def desk_code(text):
    """FX, CB … from the plan's หมวดข่าว line (a writer port such as 01-ค่าเงิน, or its Thai name)."""
    m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?หมวดข่าว\s*[:：|]\s*(.+)$", clean(text))
    if not m:
        return None
    value = m[1].strip()
    num = re.match(r"(0[1-9]|1[01])\s*-", value)  # CC #5: only at the start (a date later in the line is not a desk)
    if num:
        return DESKS[num[1]]
    hits = {DESKS[n] for name, n in DESK_NAMES.items() if name in value}
    return hits.pop() if len(hits) == 1 else None  # two desks named = unclear: the agent must pick one


def format4(root, p, t, story):
    """Write the format-4 code into the plan (รหัสข่าว line + file name). Returns (new path, code)."""
    cc, yy, nn = NEW_STORY.fullmatch(story).groups()
    news = one(t, "รหัสข่าว", p)
    a = re.search(r"-A(\d{1,2})$", news)
    if not a:
        raise Bad(f"{p}: รหัสข่าวต้องลงท้ายด้วย -A1, -A2 … ตามลำดับบทความ (ได้ {news})")
    cat = desk_code(t)
    if not cat:
        raise Bad(f"{p}: ช่อง หมวดข่าว: ต้องเป็นพอร์ตนักเขียนหนึ่งข้อ เช่น 01-ค่าเงิน (ใช้ทำรหัสหมวดในรหัสข่าว)")
    want = f"{cc}-{cat}-{yy}-{nn}-A{int(a[1])}"
    f = root / p
    if news != want:
        # the รหัสข่าว line, however it is dressed (**, `label`, list, table): found on the cleaned text, changed in place
        label = re.compile(r"^\s*(?:[-*#>]+\s*)?(?:\|\s*)?รหัสข่าว\s*[:：|]")
        code = re.compile(r"(?<![A-Za-z0-9._-])" + re.escape(news) + r"(?![A-Za-z0-9_])")
        t = "\n".join(code.sub(want, l) if label.match(clean(l)) else l for l in t.split("\n"))
        if one(t, "รหัสข่าว", p) != want:  # CC #4: never rename a file whose content still has the old code
            raise Bad(f"{p}: แก้บรรทัด รหัสข่าว: เป็น {want} ไม่ได้ ให้เขียนบรรทัดนี้ตามแม่แบบ `**รหัสข่าว:** <รหัส>`")
        f.write_text(t, encoding="utf-8")
    target = f.with_name(f"{want}.md")
    if f.name != target.name:
        if target.exists():
            raise Bad(f"{p}: มีแผนชื่อ {target.name} อยู่แล้ว รหัสข่าวซ้ำกัน")
        f.rename(target)
    return Path(p).with_name(target.name).as_posix(), want


def read(root, rel):
    return (root / rel).read_text(encoding="utf-8-sig", errors="replace")


def texts(root, paths):
    return {p: read(root, p) for p in paths if p.lower().endswith((".md", ".txt")) and not INTERNAL.fullmatch(Path(p).name)}


def outs(job, port):
    return [p for p in job["outputs"].get(port, []) if not INTERNAL.fullmatch(Path(p).name)]


def named(code, text):
    """The code itself is in the text, not as the start of a longer code (A1 is not A10)."""
    return re.search(r"(?<![A-Za-z0-9._-])" + re.escape(code) + r"(?![A-Za-z0-9_])", text) is not None


def held(job):
    return bool(outs(job, "พักงาน"))


def hold_text(root, job):
    return "\n".join(texts(root, outs(job, "พักงาน")).values())


# ---------- 07 นักเจาะ ----------
def researcher(root, job, label):
    lane = re.search(r"·\s*(\d{2})\b", label)[1]
    port = next((p for p in job["ports_out"] if p.startswith(lane + "-")), None)
    if port is None:
        raise Bad(f"ไม่พบพอร์ตผลเจาะ {lane}- ในกล่อง", retry=False)
    orders = set()
    for p, t in texts(root, job["inputs"]).items():
        story, task = values(t, "รหัสชุดข่าว"), values(t, "รหัสใบงาน")
        if story and task:
            rev = (values(t, "ฉบับ", REV) or ["R001"])[0].upper()
            orders.add((story[0], rev, task[0]))
    reports = {p: t for p, t in texts(root, outs(job, port)).items() if identity_lines(t)}
    if not reports:
        if held(job):
            return "พักงาน"
        raise Bad(f"ไม่มีรายงานที่มี 4 บรรทัดรหัสใน out/{port}/ ถ้าค้นไม่พบให้ส่งรายงานผลค้นและข้อจำกัดทางพอร์ตนี้ "
                  "ใช้พักงานเฉพาะเมื่อใบสั่งงานเสีย")
    top = {Path(p).relative_to(job["ports_out"][port]).parts[0] for p in outs(job, port)}
    if len(top) != 1:
        raise Bad(f"out/{port}/ ต้องมีของชิ้นเดียว: รายงาน .md ไฟล์เดียว หรือโฟลเดอร์ <รหัสใบงาน>/ ที่มีรายงานและไฟล์แนบ "
                  f"(ตอนนี้มี {len(top)} ชิ้น: {', '.join(sorted(top))})")
    if len(reports) > 1:  # same rule as 02-10: a copy of the work order beside the report is not a second report
        reports = {p: t for p, t in reports.items() if not re.match(r"^\s*#\s*ใบสั่งงาน", t)} or reports
    if len(reports) != 1:
        raise Bad(f"out/{port}/ ต้องมีรายงานที่มีรหัสไฟล์เดียว (พบ {len(reports)})")
    for p, t in reports.items():
        story, task = one(t, "รหัสชุดข่าว", p), one(t, "รหัสใบงาน", p)
        rev = one(t, "ฉบับ", p, REV).upper()
        if lane_of(t) != lane:
            raise Bad(f"{p}: บรรทัด รหัสนักเจาะ: ต้องเป็น {lane}")
        if (story, rev, task) not in orders:
            raise Bad(f"{p}: รหัส {story} {rev} {task} ไม่ตรงกับใบสั่งงานที่ได้รับ ให้คัดลอก 4 บรรทัดจากใบสั่งงานตรงตัว")
    return f"รายงาน {len(reports)} ไฟล์ รหัสตรงใบสั่ง"


# ---------- 08 Fact Check ----------
def factcheck(root, job):
    packs = [p for p in job["inputs"] if Path(p).name == "แพ็กข่าว.md"]
    stories = {one(read(root, p), "รหัสชุดข่าว", p) for p in packs}
    if len(stories) != 1:
        raise Bad(f"ต้องได้แพ็กข่าวเดียวต่องาน (พบ {len(stories)} ข่าว) ส่งงานนี้เข้าพักงานด้วยตัวตรวจ", retry=False)
    story = stories.pop()
    port = root / job["ports_out"]["ตรวจแล้ว"]
    bundle = port / f"ตรวจแล้ว-{story}"
    reports = {p: t for p, t in texts(root, outs(job, "ตรวจแล้ว")).items()
               if not (root / p).is_relative_to(bundle / "แพ็ก")}
    if not reports:
        if held(job):
            return "พักงาน"
        raise Bad("ไม่มีผลตรวจใน out/ตรวจแล้ว/")
    for p, t in reports.items():
        if set(values(t, "รหัสชุดข่าว")) != {story}:
            raise Bad(f"{p}: ต้องมีบรรทัด รหัสชุดข่าว: {story} และไม่มีรหัสข่าวอื่น")
    # ONE piece for 09 (one file or folder in a port = one piece): the fact-check report(s) and the pack itself,
    # byte for byte, so 09 gets the source news, research and evidence files
    stage = root / "_handoff_08"
    if stage.exists():
        shutil.rmtree(stage)
    mine = [p for p in outs(job, "ตรวจแล้ว") if not (root / p).is_relative_to(bundle / "แพ็ก")]
    for p in sorted(mine):  # every file the agent wrote, pictures included
        f = root / p
        target = stage / f.relative_to(bundle if f.is_relative_to(bundle) else port)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    base = root / job["ports_in"]["แพ็ก"]
    for p in job["inputs"]:
        f = root / p
        if INTERNAL.fullmatch(f.name) or not f.is_relative_to(base):
            continue
        target = stage / "แพ็ก" / f.relative_to(base)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    shutil.rmtree(port)
    port.mkdir(parents=True)
    stage.rename(bundle)
    return f"{story} ผลตรวจ {len(reports)} ไฟล์ + แพ็ก เป็นชิ้นเดียว"


# ---------- 09 Angle ----------
def angle(root, job):
    stories = set()
    for p, t in texts(root, job["inputs"]).items():
        stories |= set(values(t, "รหัสชุดข่าว"))
    if len(stories) != 1:
        raise Bad(f"ของที่ได้รับต้องเป็นข่าวเดียว (พบรหัสชุดข่าว {sorted(stories) or 'ไม่มี'})", retry=False)
    story = stories.pop()
    revs = {v.upper() for t in texts(root, job["inputs"]).values() for v in values(t, "ฉบับ", REV)} or {"R001"}
    plans = texts(root, outs(job, "แผนข่าว"))
    if not plans:
        if held(job):
            return "พักงาน"
        raise Bad("ไม่มีแผนข่าวใน out/แผนข่าว/")
    seen = set()
    new_format = NEW_STORY.fullmatch(story) is not None
    for p, t in plans.items():
        if one(t, "รหัสชุดข่าว", p) != story or one(t, "ฉบับ", p, REV).upper() not in revs:
            raise Bad(f"{p}: บรรทัด รหัสชุดข่าว / ฉบับ ต้องตรงกับแพ็ก ({story})")
        if new_format:
            p, news = format4(root, p, t, story)
        else:
            news = one(t, "รหัสข่าว", p)
            if not news_ok(news, story) or Path(p).name != f"{news}.md":
                raise Bad(f"{p}: รหัสข่าวต้องเป็น {story}-A1, {story}-A2 … และชื่อไฟล์ต้องเป็น <รหัสข่าว>.md")
        order = news.rsplit("-A", 1)[1]
        if news in seen or (new_format and order in {s.rsplit("-A", 1)[1] for s in seen}):
            raise Bad(f"รหัสข่าว {news} ซ้ำ (เลข A ต้องไม่ซ้ำกันในข่าวเดียว แม้คนละหมวด)")
        seen.add(news)
    return f"{story} แผน {len(plans)} ไฟล์" + (f" · {', '.join(sorted(seen))}" if new_format else "")


# ---------- 10 บก.เขียน ----------
def desk(root, job):
    plans = {}
    for p, t in texts(root, job["inputs"]).items():
        for news in set(values(t, "รหัสข่าว")):
            plans[news] = one(t, "รหัสชุดข่าว", p)
    if not plans:
        raise Bad("แผนข่าวที่ได้รับไม่มีบรรทัด รหัสข่าว: ส่งงานนี้เข้าพักงาน", retry=False)
    given = {}
    for port in job["ports_out"]:
        if not re.match(r"^\d{2}-", port):
            continue
        for p, t in texts(root, outs(job, port)).items():
            news = one(t, "รหัสข่าว", p)
            if news not in plans:
                raise Bad(f"{p}: รหัสข่าว {news} ไม่ใช่แผนที่ได้รับ ({', '.join(sorted(plans))})")
            if Path(p).name != f"{news}.md":
                raise Bad(f"{p}: ชื่อไฟล์ใบสั่งต้องเป็น {news}.md")
            if one(t, "รหัสชุดข่าว", p) != plans[news]:
                raise Bad(f"{p}: รหัสชุดข่าวต้องเป็น {plans[news]}")
            if news in given:
                raise Bad(f"{news} ถูกส่งให้นักเขียนสองคน ({given[news]} และ {port}) ให้เลือกคนเดียว")
            given[news] = port
    note = hold_text(root, job)
    missing = [n for n in plans if n not in given and not named(n, note)]
    if missing:
        raise Bad(f"แผน {', '.join(missing)} ยังไม่ได้ส่งให้นักเขียนและไม่ได้ระบุในพักงาน")
    return f"ส่งนักเขียน {len(given)} แผน"


# ---------- 10 นักเขียน ----------
def writer(root, job):
    wanted = {n for t in texts(root, job["inputs"]).values() for n in values(t, "รหัสข่าว")}
    if not wanted:
        raise Bad("ใบสั่งงานไม่มีบรรทัด รหัสข่าว: ส่งงานนี้เข้าพักงาน", retry=False)
    drafts = texts(root, outs(job, "ร่าง"))
    done = set()
    for p, t in drafts.items():
        news = one(t, "รหัสข่าว", p)
        if news not in wanted or Path(p).name != f"{news}.md":
            raise Bad(f"{p}: ต้องชื่อ <รหัสข่าวจากใบสั่ง>.md และมีบรรทัด รหัสข่าว: ใต้พาดหัว ({', '.join(sorted(wanted))})")
        if values(t, "รหัสชุดข่าว") or values(t, "ฉบับ", REV):
            raise Bad(f"{p}: ในบทความใส่เฉพาะบรรทัด รหัสข่าว: ไม่ใส่ รหัสชุดข่าว หรือ ฉบับ")
        done.add(news)
    note = hold_text(root, job)
    missing = [n for n in wanted if n not in done and not named(n, note)]
    if missing:
        raise Bad(f"ยังไม่มีบทความของ {', '.join(missing)} ใน out/ร่าง/ และไม่ได้ระบุในพักงาน")
    return f"ร่าง {len(done)} ไฟล์"


# ---------- 12 กรรมการข่าว ----------
def judge(root, job):
    wanted = {n for t in texts(root, job["inputs"]).values() for n in values(t, "รหัสข่าว")}
    if not wanted:
        raise Bad("ร่างที่ได้รับไม่มีบรรทัด รหัสข่าว: ส่งงานนี้เข้าพักงาน", retry=False)
    decided = {}
    for port, low, high in (("ผ่าน", 60, 100), ("ตกQC", 0, 60)):
        for p, t in texts(root, outs(job, port)).items():
            m = re.fullmatch(r"\[(\d{1,3}(?:\.\d+)?)\](.+)\.md", Path(p).name)
            if not m or m[2] not in wanted:
                raise Bad(f"{p}: ชื่อไฟล์ต้องเป็น [คะแนน]<รหัสข่าว>.md เช่น [72.5]{sorted(wanted)[0]}.md")
            score = float(m[1])
            if not (low <= score <= high) or (port == "ตกQC" and score >= 60):
                raise Bad(f"{p}: คะแนน {score} ไม่ตรงกับพอร์ต {port} (ผ่าน ≥ 60)")
            if one(t, "รหัสข่าว", p) != m[2]:
                raise Bad(f"{p}: บรรทัด รหัสข่าว: ในบทความต้องตรงกับชื่อไฟล์")
            if m[2] in decided:
                raise Bad(f"{m[2]} อยู่ทั้ง {decided[m[2]]} และ {port}")
            decided[m[2]] = port
    note = hold_text(root, job)
    missing = [n for n in wanted if n not in decided and not named(n, note)]
    if missing:
        raise Bad(f"ยังไม่ได้ตัดสิน {', '.join(missing)} (ผ่าน / ตกQC / พักงาน)")
    return " · ".join(f"{n} → {decided.get(n, 'พักงาน')}" for n in sorted(wanted))


def check(root):
    job = json.loads((root / "_check_job.json").read_text(encoding="utf-8-sig"))
    label = job.get("box_label", "")
    if label.startswith("07 นักเจาะ"):
        return researcher(root, job, label)
    if label.startswith("08"):
        return factcheck(root, job)
    if label.startswith("09"):
        return angle(root, job)
    if label.startswith("10 บก"):
        return desk(root, job)
    if label.startswith("10 นักเขียน"):
        return writer(root, job)
    if label.startswith("12"):
        return judge(root, job)
    raise Bad(f"ตัวตรวจนี้ไม่รู้จักกล่อง {label}", retry=False)


if __name__ == "__main__":
    base = Path(sys.argv[2])
    try:
        result = {"note": check(base)}
    except Bad as exc:
        result = {"error": str(exc), "retry": exc.retry}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result = {"error": f"ตัวตรวจอ่านงานไม่ได้: {exc}", "retry": True}
    (base / "_check_result.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
