"""กติกาของกรุ๊ป Nu ของเฝ้า 4 แบบ AI คิดอย่างเดียว (คุณTop 30 พ.ย. 2569 "ปรับให้เป็นซิ่งด้วย")

ไฟล์เดียวใช้กับ 12 กล่อง รหัสกล่องบอกว่ากล่องไหนทำอะไร (BOXES):
- 10 บก.เขียน      แผนข่าว + หลักฐาน → เลือกนักเขียนหนึ่งคน (ช่อง โต๊ะ = ชื่อทางหนึ่งของเกต ⑂ ที่ ANVIL บอกในคำสั่งพร้อม
                   "ส่งเมื่อ" ของทาง และใส่ใน _form_job.json "ways" · คุณTop 1 ธ.ค. 2569 "ทำตามแผน") → ใบสั่งงาน
                   · กติกาคัดลอกชุดงานทุกไฟล์ทุกไบต์
                   ติดป้าย _นักเขียน-<รหัส>.json ของโต๊ะนั้น และเขียน โน้ตปรับมุม-<รหัส>.md ให้เมื่อ บก. ปรับมุม
                   (คุณTop 1 ธ.ค. 2569 "ถ้ามัน output เดียว แล้วไปแยกที่ if เอา ว่า บกเลือกใคร": ขาออกเดียว · เกต ⑂ แยกทาง
                   อ่านช่อง นักเขียน ในป้ายแล้วส่งให้นักเขียนคนนั้น · เดิมมีขาออก 11 ขา ขาละโต๊ะ)
- 10 นักเขียน ×11   ชุดงาน (แผน หลักฐาน โน้ตปรับมุม) → <รหัส>/<รหัส>.md + ชุดงานทุกไฟล์ + _นักเขียน-<รหัส>.json
ไม่มีพักงานทั้ง บก. และนักเขียน (คุณTop 1 ธ.ค. 2569: "เอาเงื่อนไขการพิจารณาออก เพราะถ้าข่าวมันมาถึงเฝ้า4 แล้วเนี้ย ยังไงมันก็ต้อง
เขียน" · บก. ยังปรับมุมได้ · หลักฐานน้อยเขียนข่าวสั้น) · ข่าวยังไปพักงานได้ทางเดียว: กรรมการตัดสินครบ 2 ครั้งแล้วไม่มีฉบับถึงเกณฑ์
เดิมทั้ง 12 กล่องเป็นโหมด Agent (AI เปิดไฟล์ คัดลอกเอง 2–6 ครั้งต่องาน · ราว 105 วินาทีต่อกล่อง)

กรรมการวน 3 รอบแบบสายอื่น (คุณTop 30 พ.ย. 2569: "ใส่ให้ Nu ด้วย จะได้อยู่กติกาเดียวกัน … นุเขียนแล้ว นุส่งงานเลย ไม่มีตัวเกลา"):
  นักเขียน → Nu กรรมการข่าว (กติกา judge_w4_desk.py = w4_desk.py ของกลุ่ม 1 + รหัสกล่อง Nu) → รอบ 1–2 ตกQC →
  ⑂ แยกทาง ตามป้าย (เกตเดียวกับที่รับใบสั่งงานของ บก.เขียน อ่าน _นักเขียน-<รหัส>.json · เดิมเป็นกล่อง
  Nu ส่งกลับนักเขียนเจ้าของร่าง) → นักเขียนคนเดิมแก้เอง → กรรมการ …
  · ไม่มีคนเกลา นักเขียนจึงเป็นผู้แก้ตามใบคะแนน · ร่างชื่อ <รหัส>.md (ไม่มีชื่อสั้นต่อท้ายแล้ว: กรรมการหาบทความจากชื่อนี้
  แบบเดียวกับกลุ่ม 1) · คำในช่อง ชื่อไฟล์ ของ AI เก็บไว้ใน _นักเขียน-<รหัส>.json
  · ไฟล์ _ผลประเมิน-รอบN / _ฉบับรอบN ของกรรมการติดไปกับชุดงานทุกรอบ (กล่องคัดฉบับดีสุดก่อนพักใช้เลือกฉบับ)
"""
import difflib
import json
import re
import sys
from pathlib import Path

EDITOR = "b_ez0l1m9f0"
WRITERS = {"b_w8ys688b5": "Toh — ค่าเงิน & Forex", "b_qcu1jl8b6": "Joey — ธนาคารกลาง & ดอกเบี้ย",
           "b_i3i00h8b6": "Palmy — ตัวเลขเศรษฐกิจ", "b_7w2n9saa5": "Darjim — เศรษฐกิจรายประเทศ",
           "b_vqgkyv8b6": "Num — ตลาดหุ้น & ดัชนี", "b_8vimiiaa5": "Da — หุ้นรายกลุ่ม & บริษัท",
           "b_nc8yx4aa5": "Nap — โภคภัณฑ์ & พลังงาน", "b_tv80da9f1": "Pup — คริปโต",
           "b_2tneb19f1": "Parn — กองทุน & ผลิตภัณฑ์ลงทุน", "b_pwgdv19f1": "Pong — การเมือง & ภูมิรัฐศาสตร์",
           "b_743gsraa5": "Punch — บุคคลในแวดวงการเงิน"}
# กรุ๊ป Nu V2 (สำเนาของกรุ๊ป Nu · คุณBig 2 ธ.ค. 2569 "ลบ Nu กรรมการข่าว ออก รวมงานออกช่องกรุ๊ป ผลงานแบบเดิม"):
# บก.เขียน + นักเขียน 11 คนรหัสกล่องใหม่ · ไม่มีกรรมการ ร่างของนักเขียนไปกล่อง "รวมงาน · ส่งออก" แล้วออกช่องกรุ๊ป ผลงาน
EDITOR_V2 = "b_17cd1u8gn"
WRITERS_V2 = {"b_02eeck8gn": "Toh — ค่าเงิน & Forex", "b_m4sc4d8gn": "Joey — ธนาคารกลาง & ดอกเบี้ย",
              "b_3tobm58gn": "Palmy — ตัวเลขเศรษฐกิจ", "b_27jgq88gn": "Darjim — เศรษฐกิจรายประเทศ",
              "b_fr12048gn": "Num — ตลาดหุ้น & ดัชนี", "b_b1h7ol8gn": "Da — หุ้นรายกลุ่ม & บริษัท",
              "b_5awkux8gn": "Nap — โภคภัณฑ์ & พลังงาน", "b_n91ipm8gn": "Pup — คริปโต",
              "b_1wz3o28gn": "Parn — กองทุน & ผลิตภัณฑ์ลงทุน", "b_jesohi8gn": "Pong — การเมือง & ภูมิรัฐศาสตร์",
              "b_d3vxhr8gn": "Punch — บุคคลในแวดวงการเงิน"}
DESKS = {EDITOR: dict(WRITERS), EDITOR_V2: WRITERS_V2}  # บก. แต่ละกรุ๊ปติดป้ายรหัสกล่องของนักเขียนในกรุ๊ปตัวเองเท่านั้น
WRITERS = {**WRITERS, **WRITERS_V2}
WRITERS["b_7nb2pi288"] = "Nap — โภคภัณฑ์ & พลังงาน"  # สำเนากล่อง Nap ในกรุ๊ป พี่อรรถ (คุณBig 9 ธ.ค. 2569 ทาง ก.)
WRITERS["b_yr4egu3df"] = WRITERS["b_jkj2ld4xg"] = "Nap — โภคภัณฑ์ & พลังงาน"  # พี่อรรถ A · ต้นฉบับ และ พี่อรรถ C · ลงทุนแมน + เวตาล (เฝ้า 4 เขียน Dev · คุณBig 15 ธ.ค. 2569 โหมดซิ่ง)
ROUNDS = 2  # the judge's rounds of one story (judge_w4_desk.py ROUNDS): the writer is told which one it answers · คุณTop 1 ธ.ค. 2569 บ่าย: "1 รอบ" = ส่งกลับให้เขียนใหม่ 1 ครั้ง กรรมการจึงตัดสิน 2 ครั้ง แล้วเลือกฉบับดีสุด
SHEET = re.compile(r"_ผลประเมิน-รอบ(\d+)-.+\.md")
OWNER = "_นักเขียน-{}.json"  # whose story it is: the ⑂ แยกทาง gate reads its "นักเขียน" and hands the piece to that writer
ORDER = "ใบสั่งงาน"  # the editor's one way out to the writers (into the ⑂ แยกทาง gate, whose ways are the writers)
# what the AI reads, in this order (the older proposals in ข้อเสนอเดิม/ are copied on, not read again)
READ_ORDER = ("โน้ตปรับมุม-", "แผนข่าว-", "ใบงาน-", "ผลคัดหลักฐาน-", "ผลตรวจตัวเลข-", "ผลเจาะ-", "ryt9-")


class Refuse(Exception):
    """The AI's answer cannot be used: it answers again, told why (retry)."""


class Stop(Exception):
    """The job itself cannot go on (wrong inputs): no retry."""


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def folder_note(job: Path, p: str, rel: str) -> bool:
    """ANVIL's own folder note: _data-*.json at the top of a port, or one copied deeper ({"folder": ...} only)."""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    if "/" not in rel:
        return True
    try:
        d = read_json(job / p)
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


class Job:
    def __init__(self, job: Path):
        self.dir = job
        self.info = read_json(job / "_form_job.json")
        self.box = self.info.get("box_id")
        if self.box not in DESKS and self.box not in WRITERS:
            raise Stop(f"กติกานี้ใช้กับกล่องของกรุ๊ป Nu เฝ้า 4 เท่านั้น (ได้ {self.box})")
        self.folder = None
        self.files = []  # (port dir, rel, path)
        for p in self.info["inputs"]:
            if p.endswith(".values.json"):
                continue
            parts = Path(p).parts
            port, rel = parts[1], "/".join(parts[2:])
            if folder_note(job, p, rel):
                if "/" not in rel:
                    try:
                        self.folder = self.folder or read_json(job / p).get("folder")
                    except (ValueError, AttributeError):
                        pass
                continue
            self.files.append((port, rel, p))
        if not self.files:
            raise Stop("ไม่มีไฟล์ขาเข้า")

    def text(self, p: str) -> str:
        return (self.dir / p).read_text(encoding="utf-8-sig")

    def has(self, prefix: str, code: str) -> bool:
        return any(Path(rel).name == f"{prefix}{code}.md" and not rel.startswith("ข้อเสนอเดิม/") for _, rel, _ in self.files)


def story_code(job: Job) -> str:
    names = [Path(rel).name for _, rel, _ in job.files if not rel.startswith("ข้อเสนอเดิม/")]
    codes = {m.group(1) for n in names
             for m in [re.fullmatch(r"(?:ใบงาน|ผลคัดหลักฐาน|ผลเจาะ|ผลตรวจตัวเลข|แผนข่าว|ryt9)-([A-Za-z0-9._-]+)\.md", n)] if m}
    if len(codes) == 1:
        return codes.pop()
    folder = str(job.folder or "")
    if folder and re.fullmatch(r"[A-Za-z0-9._-]+", folder):
        return folder
    raise Stop(f"หารหัสข่าวไม่ได้ หรือมีหลายข่าวในงานเดียว ({sorted(codes) or 'ไม่มี'})")


def reading(job: Job) -> list[str]:
    """the text files the AI reads, in READ_ORDER, one copy each"""
    def rank(item):
        name = Path(item[1]).name
        return next((i for i, pre in enumerate(READ_ORDER) if name.startswith(pre)), len(READ_ORDER)), item[1]
    seen, out = set(), []
    for _, rel, p in sorted(job.files, key=rank):
        if rel.startswith("ข้อเสนอเดิม/") or not rel.endswith((".md", ".txt")) or Path(rel).name.startswith("_"):
            continue
        b = (job.dir / p).read_bytes()
        if b not in seen:
            seen.add(b)
            out.append(p)
    return out


def the_pack(job: Job, code: str) -> list[dict]:
    """every file that came in, byte for byte, under the story's folder (the path inside kept)"""
    return [{"name": f"{code}/{rel}", "from": p} for _, rel, p in job.files]


# ---------------------------------------------------------------- 10 บก.เขียน
def ways_or_stop(job: Job) -> dict:
    """the ⑂ แยกทาง after the editor's way out, as ANVIL puts it in _form_job.json (phase 7 item 244): the writers
    to choose from live on the canvas, not in these rules · an older ANVIL on the machine sends none: stop before the AI
    is asked (it would have no list to choose from), never guess"""
    if not (job.info.get("capabilities") or {}).get("form_ways"):
        raise Stop("เครื่องที่รับงานนี้ใช้ ANVIL รุ่นก่อน 1 ธ.ค. 2569 ไม่ส่งรายชื่อทางของเกต ⑂ แยกทาง "
                   "ให้รันกล่องนี้บนเครื่องที่อัปเดตแล้ว (หรือให้เครื่องนั้นโหลดตัวติดตั้งใหม่)")
    ways = (job.info.get("ways") or {}).get(ORDER) or {}
    if not ways.get("ways"):
        raise Stop(f"ขาออก {ORDER} ของ บก.เขียน ไม่ได้ต่อเข้าเกต ⑂ แยกทาง จึงไม่มีรายชื่อนักเขียนให้เลือก")
    return ways


def editor_before(job: Job, code: str) -> dict:
    ways_or_stop(job)
    plan = "" if job.has("แผนข่าว-", code) else " (ชุดนี้ไม่มีแผนข่าวจาก บก.วางโครง: ปรับมุมจากหลักฐานที่แนบ แล้วส่งเขียนตามปกติ)"
    return {"attach": reading(job), "prompt": f"งานรอบนี้: ข่าว {code}{plan} · เลือกนักเขียนหนึ่งคนจากรายการทางของเกต ⑂ ในข้อ 4 "
                                              "แล้วส่งเขียน ข่าวที่มาถึงเฝ้า 4 ต้องได้เขียนทุกข่าว"}


def editor_after(job: Job, code: str, a: dict) -> dict:
    r = a["record"]
    if a["port"] != ORDER:
        raise Refuse(f"บก.เขียน ไม่มีช่องพักงาน ส่งทุกข่าวทาง {ORDER} ให้นักเขียนหนึ่งคน (ได้ {a['port']!r})")
    ways = ways_or_stop(job)
    names = [w["name"] for w in ways["ways"]]
    desk = pick_way(r.get("โต๊ะ"), names)
    if desk is None:
        raise Refuse(f"ช่อง โต๊ะ ต้องเป็นชื่อทางหนึ่งของเกต ⑂ ตามรายการในคำสั่ง ({' · '.join(names)}) ได้ {r.get('โต๊ะ')!r}")
    owner = f"{code}/{OWNER.format(code)}"
    files = [f for f in the_pack(job, code) if f["name"] != owner]  # the label is this editor's choice, never an old one
    if r.get("มุม") == "ปรับมุม":
        note = str(r.get("โน้ตปรับมุม") or "").strip()
        if len(note) < 30:
            raise Refuse("ปรับมุมต้องมีโน้ตปรับมุมสามบรรทัด: มุมที่จะเขียน ข้อที่ยืนยันได้พร้อมจุดอ้างอิง และข้อที่ตัดจากแผนเดิม")
        taken = {f["name"] for f in files}
        name, n = f"{code}/โน้ตปรับมุม-{code}.md", 2
        while name in taken:  # never over a file that came in
            name, n = f"{code}/โน้ตปรับมุม-{code}-{n}.md", n + 1
        files.append({"name": name, "text": f"# โน้ตปรับมุม — ข่าว {code}\n\n{note}\n"})
    elif r.get("มุม") != "มุมเดิม":
        raise Refuse("ช่อง มุม ต้องเป็น มุมเดิม หรือ ปรับมุม")
    box = {v: k for k, v in DESKS[job.box].items()}.get(desk)
    files.append({"name": owner, "json": {ways.get("field") or "นักเขียน": desk, **({"box": box} if box else {})}})
    return {"port": ORDER, "files": files, "note": f"มอบให้ {desk} · {r.get('มุม')}"}


def pick_way(said, names: list[str]) -> str | None:
    """the way the AI named: as written, or the same with other dashes or spaces, or only the writer's name
    ("Toh" for "Toh — ค่าเงิน & Forex") when exactly one way starts with it · None = not one of them (answer again)"""
    s = str(said or "").strip()
    if s in names:
        return s
    flat = lambda x: re.sub(r"[\s–—-]+", " ", x).strip().casefold()  # noqa: E731
    same = [n for n in names if flat(n) == flat(s)]
    if len(same) == 1:
        return same[0]
    head = flat(s).split(" ")[0] if flat(s) else ""
    by_name = [n for n in names if head and flat(n).split(" ")[0] == head]
    return by_name[0] if len(by_name) == 1 else None


# ---------------------------------------------------------------- 10 นักเขียน
URL = re.compile(r"https?://[^\s<>\"'\]\[)]+")
THAI = re.compile(r"[฀-๿]")
INSIDE = re.compile(r"\]\((?!https?://)[^)]*\)|หลักฐาน/|ข้อมูลดิบ/|ข้อเสนอเดิม/|ผลเจาะ-|ผลคัดหลักฐาน-|ผลตรวจตัวเลข-|แผนข่าว-|ใบงาน-|โน้ตปรับมุม-")
RIVAL = re.compile(r"ryt9|อินโฟเควสท์|InfoQuest", re.I)  # named in every writer's own manual


def bent(u: str) -> bool:
    """a % without two hex digits after it, or raw Thai inside a link that spells Thai in %E0%B8 / %E0%B9"""
    return bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))


def fix_links(body: str, job: Job) -> str:
    """put back a bent link as the evidence spells it (the same repair as group 1's w4_desk.py) · Refuse when none fits"""
    good = set()
    for _, rel, p in job.files:
        if rel.endswith((".md", ".txt", ".json")):
            good |= {u.rstrip(".,;:") for u in URL.findall(job.text(p)) if not bent(u.rstrip(".,;:"))}

    def mend(m):
        u = m.group(0).rstrip(".,;:")
        if u in good or not bent(u):
            return m.group(0)
        head = u.split("?", 1)[0]
        near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in good
                       if g.split("?", 1)[0] == head), reverse=True)
        if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
            return near[0][1] + m.group(0)[len(u):]
        raise Refuse(f"ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในหลักฐาน: {u[:160]}"
                     " · คัดลอกลิงก์จากไฟล์หลักฐานทุกตัวอักษร หรือใช้ลิงก์หน้าต้นทางที่สั้นกว่า")
    return URL.sub(mend, body)


def slug(s: str) -> str:
    s = re.sub(r"[\\/:*?\"<>|#\[\]\s]+", "-", str(s or "")).strip("-.")
    s = re.sub(r"^[A-Za-z0-9._-]*?\d{6,}-?", "", s)  # the story code is put in front by the rules
    s = re.sub(r"\.md$", "", s, flags=re.I)
    return s[:60].strip("-.") or "ร่าง"


def sheets_in(job: Job) -> list[tuple[int, str, str]]:
    """(round, rel, path) of the judge's score sheets that came with the job, oldest first"""
    return sorted((int(m.group(1)), rel, p) for _, rel, p in job.files for m in [SHEET.fullmatch(Path(rel).name)] if m)


def draft_in(job: Job, code: str) -> str | None:
    """this writer's own draft the judge sent back: <code>.md at the top of the job"""
    hits = [p for _, rel, p in job.files if rel == f"{code}.md"]
    return hits[0] if len(hits) == 1 else None


def writer_before(job: Job, code: str) -> dict:
    sheets = sheets_in(job)
    if sheets:
        n, rel, sheet = sheets[-1]
        draft = draft_in(job, code)
        if not draft:
            raise Stop(f"กรรมการส่งกลับมาแต่ไม่มีร่างเดิม {code}.md")
        m = re.search(r"Final Score ([0-9.]+)/100", job.text(sheet))
        return {"attach": [sheet, draft, *[p for p in reading(job) if p != draft]],
                "prompt": (f"งานรอบนี้: คุณคือ {WRITERS[job.box]} · แก้ร่างข่าว {code} ของคุณตามผลประเมินของกรรมการข่าวรอบที่ {n} จาก {ROUNDS} "
                           f"(ไฟล์ {rel} แนบไว้ไฟล์แรก ร่างเดิมแนบไว้ไฟล์ที่สอง) ซึ่งให้ {m.group(1) if m else '?'} คะแนน · กรรมการส่งทุกข่าวกลับมา"
                           f"จนครบ {ROUNDS} รอบไม่ว่าจะได้กี่คะแนน รอบนี้ทำให้ได้คะแนนเพิ่ม ดูหัวข้อ \"แก้ตามกรรมการ\" ในคู่มือ "
                           "และ \"ทางเพิ่มคะแนนรอบหน้า\" ในใบคะแนน · ส่งบทความทั้งชิ้นใหม่")}
    note = " (มีโน้ตปรับมุมของ บก.เขียน แนบไว้ไฟล์แรก)" if job.has("โน้ตปรับมุม-", code) else " (บก.เขียน ใช้มุมเดิมของแผน)"
    return {"attach": reading(job), "prompt": f"งานรอบนี้: คุณคือ {WRITERS[job.box]} · เขียนข่าว {code}{note}"}


def writer_after(job: Job, code: str, a: dict) -> dict:
    r = a["record"]
    who = WRITERS[job.box].split(" — ")[0]
    if a["port"] != "ร่าง":
        raise Refuse(f"นักเขียนไม่มีช่องพักงาน ส่งร่างทุกข่าว หลักฐานน้อยก็เขียนข่าวสั้นจากข้อที่ยืนยันได้ (ได้ {a['port']!r})")
    body = str(r.get("บทความ") or "").replace("\r\n", "\n").lstrip("﻿").strip()
    body = re.sub(r"\A```(?:markdown|md)?\n(.*)\n```\Z", r"\1", body, flags=re.S).strip()
    bad = []
    if not body.startswith("# ") or body.startswith("## "):
        bad.append("บทความต้องขึ้นต้นด้วยพาดหัว H1 บรรทัดเดียว (# ...)")
    if len(re.findall(r"^# ", body, flags=re.M)) > 1:
        bad.append("บทความมีพาดหัว H1 ได้บรรทัดเดียว หัวข้อย่อยใช้ ##")
    if not re.search(r"^##\s*ที่มา\s*$", body, flags=re.M):
        bad.append("ต้องมีหัวข้อ ## ที่มา ท้ายข่าว ตามรูปแบบส่งมอบ")
    if INSIDE.search(body):
        bad.append("บทความห้ามมีชื่อไฟล์หรือลิงก์แฟ้มภายใน (เช่น ผลเจาะ-… แผนข่าว-… หลักฐาน/…) ใช้ได้เฉพาะลิงก์ https ของแหล่งสาธารณะ")
    rival = sorted({m.group(0) for m in RIVAL.finditer(body)})
    if rival:
        bad.append("ห้ามชื่อหรือลิงก์สื่อคู่แข่งในบทความ (" + ", ".join(rival) + ") ตามรูปแบบส่งมอบ")
    if len(body) < 500:
        bad.append(f"บทความสั้นผิดปกติ ({len(body)} ตัวอักษร) ตรวจว่าเนื้อข่าวครบ")
    if bad:
        raise Refuse(" · ".join(bad))
    body = fix_links(body, job)
    # the draft + the whole pack (the judge and a fixing round need the plan and the evidence) + who wrote it
    owner = OWNER.format(code)
    pack = [f for f in the_pack(job, code) if f["name"] not in (f"{code}/{code}.md", f"{code}/{owner}")]
    sheets = sheets_in(job)
    return {"port": "ร่าง", "files": [{"name": f"{code}/{code}.md", "text": body + "\n"}, *pack,
                                       {"name": f"{code}/{owner}", "json": {"box": job.box, "นักเขียน": WRITERS[job.box],
                                                                            "ชื่อไฟล์": slug(r.get("ชื่อไฟล์"))}}],
            "note": f"ร่างของ {who}" + (f" · แก้ตามกรรมการรอบที่ {sheets[-1][0]}" if sheets else "")}


# ---------------------------------------------------------------- main
def main() -> None:
    stage, root = sys.argv[1], Path(sys.argv[2]).resolve()
    out = root / ("_form_before.json" if stage == "before" else "_form_result.json")
    try:
        job = Job(root)
        code = story_code(job)
        before, after = (editor_before, editor_after) if job.box in DESKS else (writer_before, writer_after)
        if stage == "before":
            result = before(job, code)
            print(f"{job.box} · ข่าว {code} · แนบ {len(result.get('attach') or [])} ไฟล์")
        else:
            a = read_json(root / "_form_answer.json")
            result = after(job, code, a)
            print(f"{job.box} · ข่าว {code} → {result['port']} · {len(result['files'])} ไฟล์ · {result.get('note', '')}")
    except Refuse as e:
        result = {"error": str(e), "retry": True}
    except Stop as e:
        result = {"error": str(e), "retry": False}
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        result = {"error": f"{type(e).__name__}: {e}", "retry": stage == "after"}
    out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
