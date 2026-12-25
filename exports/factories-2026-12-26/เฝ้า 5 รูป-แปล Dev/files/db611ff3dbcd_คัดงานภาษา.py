"""4.2 คัดงานภาษา · เฝ้า 5 รูป-แปล Dev (18 ธ.ค. 2569 · คุณBig "ทาง ก แบบปรับ" กรุ๊ปซ้อนในกรุ๊ป 4 ประกอบ)

ปัญหาที่แก้: ข่าวหนึ่งเรื่องมีรูปเดียว พาดหัวบนรูปเป็นภาษาไทย รูปนี้เดินไปกับบทแปลทุกภาษา
กล่องนี้อยู่หลัง 4.1 จับคู่บทแปลกับรูป รับ "ชุดพร้อม" ทีละชุด (บทแปล 1 ภาษา + รูป) แล้วแยกทาง

รับ "ชุดพร้อม": ชุดละ 1 ชิ้น = บทแปล/<รหัสข่าว>.<ฉบับ>.md · รูป/(<รหัสข่าว>.webp, ข้อมูลภาพ.md, คำบรรยายรูป.json) · จับคู่.json
    ANVIL วางไฟล์ของชิ้นตรงใน in/ชุดพร้อม/ และบอกชื่อชุดใน _data-1.json {"folder": …} (หลายชิ้น = โฟลเดอร์ย่อยละชิ้น)
    ส่งออกเป็น out/<พอร์ต>/<ชื่อชุด>/ = 1 ชิ้นต่อชุด
ส่ง "ส่งตรง": ชุดเดิมทุกไบต์ เมื่อเป็นฉบับไทย หรือฉบับที่อยู่ใน SKIP (ใช้รูปพาดหัวไทยได้เลย)
    หรือบรีฟของข่าวนี้ไม่มีคำว่า Headline เลย (ข่าวก่อน 18 ธ.ค. รูปไม่มีตัวหนังสือ · คุณBig 18 ธ.ค.)
ส่ง "เปลี่ยนพาดหัว": <ชุด>/ ชุดเดิมทุกไบต์ + <ชุด>/งานพาดหัว.json + <ชุด>/ฐาน.png (รูปก่อนวางโลโก้จาก 2.5x ขยายเป็น 1536×864)
ส่ง "พักงาน": ชุดเสีย (ไม่มีบทแปล/รูป รหัสข่าวไม่ตรงกัน) พร้อมเหตุผล
    หรือฉบับภาษาอื่นที่หาบรีฟไม่เจอ / บรีฟพูดถึง Headline แต่อ่านพาดหัวไม่ออก / หารูปก่อนวางโลโก้ไม่เจอ:
    ส่งตรงจะได้รูปพาดหัวไทยไปกับฉบับภาษาอื่น (คุณBig 18 ธ.ค. "ห้ามรูปไทย" → "ส่งพักงาน") ให้คนดู

หาของย้อนเส้นทาง (🧭 แบบเดียวกับ 2.6C หยิบใบสั่งแปล · ต้องมี piece-path ในเครื่องที่กล่องต้องการ):
    - พาดหัวไทย: สถานีที่ชื่อขึ้นต้น 2.1 (2.1 / 2.1B / 2.1C บก.ทำรูป) ไฟล์ .md ที่มีบรรทัด **รหัสข่าว:** ตรงข่าวนี้ และมี `มี Headline "…"`
    - รูปก่อนวางโลโก้: สถานีที่ชื่อขึ้นต้น 2.5 แต่ไม่ใช่ 2.5x-2 (2.5 / 2.5B / 2.5C จัดกรอบและส่ง WebP) รูป <รหัสข่าว>.webp
      ถ้าเส้นทางไม่มีชื่อสถานี ใช้สถานีแรกที่มีทั้ง <รหัสข่าว>.webp และ ดูรูป.jpg (2.4x ไม่มี ดูรูป.jpg · 2.5x มาก่อน 2.5x-2)
รหัสออก: 0 เสร็จ (รวมพักงาน) · 2 ผิดพลาด (on_fail ของกล่องพาไปพักงาน)"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

IN = "ชุดพร้อม"
OUT_DIRECT, OUT_CHANGE, HOLD = "ส่งตรง", "เปลี่ยนพาดหัว", "พักงาน"
SKIP = {"TH"}  # ฉบับที่ใช้รูปพาดหัวไทยต่อ · เพิ่มรหัสฉบับที่ ImageGen เขียนไม่ผ่านได้ที่นี่ (คุณBig ตัดสินหลังเทส)
JOB, BASE = "งานพาดหัว.json", "ฐาน.png"
BASE_SIZE = (1536, 864)  # 16:9 · ขยายให้ ImageGen เห็นตัวหนังสือชัดขึ้น 4.4 ย่อกลับเป็น 1024×576
LANG_FILE = re.compile(r"^(?P<sid>[A-Za-z0-9._-]+?)\.(?P<ed>[A-Z]{2,3})\.md$")
CODE_LINE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?([A-Za-z0-9._-]+)", re.M)
HEADLINE = re.compile(r"มี\s*Headline\s*[\"“”]([^\"“”\n]{2,200})[\"“”]")
BRIEF_STATION = re.compile(r"^2\.1[A-Z]?\s")
FRAME_STATION = re.compile(r"^2\.5[A-Z]?\s")  # "2.5C-2 วางโลโก้เว็บ" does not match: "-" is not a space
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
FRONT = re.compile(r"\A\ufeff?---\r?\n(.*?)\r?\n---", re.S)


def ask(tail: str = "") -> bytes:
    """GET the 🧭 way of what this job got (tail "") or a file on it (tail "/files/<sha>") · same as 2.6C"""
    url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
    if not url or not token:
        raise RuntimeError("กล่องนี้ยังไม่ได้เปิดใช้ดูเส้นทาง: ใส่ piece-path ในเครื่องที่กล่องต้องการ")
    req = urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Server ไม่ให้ข้อมูลเส้นทาง ({e.code}): {e.read(500).decode('utf-8', 'replace')}") from None


class Hold(Exception):
    pass


def side(p: Path) -> bool:
    return p.name.startswith("_") or p.name.endswith(".values.json")


def files_of(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and not side(p)) if folder.is_dir() else []


def safe(text: str) -> str:
    return UNSAFE.sub("_", text).strip(" .")[:100] or "ชุด"


def front(text: str) -> dict:
    """the simple key: value lines of the translation's header (country, language, …)"""
    m = FRONT.match(text)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k, sep, v = line.partition(":")
        if sep and k.strip() and not k.startswith((" ", "\t")):
            out[k.strip()] = v.strip()
    return out


def pieces(inp: Path) -> list[tuple[Path, str]]:
    """[(folder of one piece, its name)] as ANVIL lays them out (seen on Dev 18 ธ.ค. 2569, run_1f158fea_6edfa64c…):
    one piece = its files straight in in/<port>/ + _data-1.json {"folder": "<name>"};
    several pieces = in/<port>/<NN-from>/ (+ <leg>/ before it for an AND gate) each with _data.json
    the name comes from {"folder": …}; no side file = the folder's own name"""
    found: dict[Path, str] = {}
    for side_file in sorted(inp.rglob("_data*.json")):
        if len(side_file.relative_to(inp).parts) > 3:
            continue
        try:
            data = json.loads(side_file.read_text(encoding="utf-8-sig"))
        except ValueError:
            data = {}
        name = str(data.get("folder") or "") if isinstance(data, dict) else ""
        found.setdefault(side_file.parent, name or side_file.parent.name)
    if not found and files_of(inp):
        found[inp] = inp.name
    return sorted(found.items())


def sets_of(inp: Path) -> list[tuple[Path, str]]:
    """every set: a piece that holds บทแปล/ (4.1 sends <set>/บทแปล/ + <set>/รูป/ as one folder piece)"""
    return [(d, n) for d, n in pieces(inp) if (d / "บทแปล").is_dir()]


def read_set(folder: Path) -> dict:
    texts = [p for p in files_of(folder / "บทแปล") if LANG_FILE.match(p.name)]
    if len(texts) != 1:
        raise Hold(f"ชุดต้องมีบทแปล `<รหัสข่าว>.<ฉบับ>.md` 1 ไฟล์ (ได้ {len(texts)})")
    m = LANG_FILE.match(texts[0].name)
    webps = [p for p in files_of(folder / "รูป") if p.suffix.lower() == ".webp"]
    if len(webps) != 1:
        raise Hold(f"ชุดต้องมีรูป .webp 1 ไฟล์ (ได้ {len(webps)})")
    sid = m.group("sid")
    if webps[0].stem != sid:
        raise Hold(f"ชื่อรูป `{webps[0].name}` ไม่ใช่ `{sid}.webp`")
    text = texts[0].read_text(encoding="utf-8-sig", errors="replace")
    head = front(text)
    title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), "")
    return {"sid": sid, "ed": m.group("ed"), "text": texts[0], "webp": webps[0], "head": head, "title": title}


class NoText(str):
    """the story's brief was found and does not ask for any headline on the picture (briefs before 18 ธ.ค. 2569:
    pictures without letters) → the set's picture can go on as it is"""


def on_the_way(fetch, sid: str, set_sha: str) -> tuple[str, bytes] | str:
    """(Thai headline from 2.1x, the pre-logo .webp from 2.5x) of this story · a text = what is missing
    the base only counts when a LATER station on the same way carries the set's own picture (set_sha) = same picture line
    (CC 18 ธ.ค. ข้อ 6)"""
    got = json.loads(fetch(""))
    headline = picture = None
    seen = set()
    briefs = asks = 0  # this story's briefs found · of them, how many mention a Headline at all
    for pc in got.get("pieces") or []:
        steps = pc.get("steps") or []
        labelled = any(st.get("label") for st in steps)
        candidate = None
        for st in steps:
            label = str(st.get("label") or "")
            items = st.get("items") or []
            if headline is None and (BRIEF_STATION.match(label) or not labelled):
                for it in items:
                    name, sha = str(it.get("name") or ""), it.get("sha256")
                    if not sha or not name.lower().endswith(".md") or sha in seen or (it.get("size") or 0) > 200_000:
                        continue
                    if not labelled and sid not in name.split("/")[-1]:
                        continue
                    seen.add(sha)
                    text = fetch(f"/files/{sha}").decode("utf-8-sig", errors="replace")
                    code = CODE_LINE.search(text)
                    hm = HEADLINE.search(text)
                    if code and code.group(1) == sid and text.lstrip().startswith("# บรีฟภาพ"):
                        # only a real brief counts (both 2.1 forms start so); a translation with the code line on an
                        # unlabelled way must not make NoText (CC round 7 R7-1)
                        briefs += 1
                        asks += bool(re.search(r"headline", text, re.I))
                    if code and code.group(1) == sid and hm:
                        headline = hm.group(1).strip()
                        break
            if picture is None:
                names = {str(it.get("name") or "").split("/")[-1]: it for it in items}
                if candidate and candidate != "no" and f"{sid}.webp" in names:
                    # the FIRST later station carrying <sid>.webp (2.5x-2) decides (CC recheck R1)
                    if names[f"{sid}.webp"].get("sha256") == set_sha:
                        picture = fetch(f"/files/{candidate}")
                    else:
                        candidate = "no"
                    continue
                webp = names.get(f"{sid}.webp")
                hit = FRAME_STATION.match(label) if labelled else ("ดูรูป.jpg" in names)
                if hit and webp and webp.get("sha256") and candidate is None:
                    candidate = webp["sha256"]
        if headline is not None and picture is not None:
            return headline, picture
    if headline is None and briefs and not asks:
        # the brief never mentions a Headline: the picture has no letters, nothing Thai to replace (คุณBig 18 ธ.ค.
        # "ข่าวเก่าไม่มี Headline ให้ส่งตรง") · a brief that says Headline in a way we cannot read still holds
        return NoText(f"บรีฟของข่าวนี้ ({briefs} ไฟล์) ไม่มี Headline = รูปไม่มีตัวหนังสือ")
    missing = ([] if headline else ["พาดหัวไทยบนรูป (บรีฟของ 2.1x ที่มี `มี Headline \"…\"`)"]) + \
              ([] if picture else ["รูปก่อนวางโลโก้ (สถานี 2.5x จัดกรอบและส่ง WebP ที่สถานีหลังจากนั้นส่งรูปเดียวกับในชุดนี้)"])
    return "หาไม่เจอบนเส้นทาง: " + " · ".join(missing)


def copy_set(src: Path, dst: Path) -> None:
    for p in files_of(src):
        t = dst / p.relative_to(src)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, t)


def base_png(webp: bytes) -> bytes:
    with Image.open(io.BytesIO(webp)) as im:
        im.load()
        big = im.convert("RGB").resize(BASE_SIZE, Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    big.save(buf, "PNG")
    return buf.getvalue()


def hold(outs: dict, name: str, text: str) -> None:
    d = outs[HOLD]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{safe(name)}.md").write_bytes(text.encode("utf-8"))


def main(fetch=ask, root: Path | None = None) -> int:
    root = root or Path.cwd()
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    inp = root / ports["inputs"][IN]
    outs = {k: root / v for k, v in (ports.get("outputs") or {}).items()}
    missing = [n for n in (OUT_DIRECT, OUT_CHANGE, HOLD) if n not in outs]
    if missing:
        raise RuntimeError("ชื่อพอร์ตของกล่องไม่ตรงกับสคริปต์ ขาด: " + ", ".join(missing))
    sets = sets_of(inp)
    if not sets:
        hold(outs, "ไม่มีชุด", "# พักงาน: 4.2 คัดงานภาษา\n\nไม่มีชุดจาก 4.1 (ต้องมี <ชุด>/บทแปล/<รหัสข่าว>.<ฉบับ>.md)\n")
        return 0
    for folder, piece_name in sets:
        name = safe(piece_name)
        try:
            s = read_set(folder)
        except Hold as why:
            hold(outs, f"ชุดเสีย-{name}", f"# พักงาน: 4.2 คัดงานภาษา · ชุด {name}\n\n- {why}\n")
            print(f"{name}: พักงาน ({why})")
            continue
        if s["ed"] in SKIP:
            copy_set(folder, outs[OUT_DIRECT] / name)
            print(f"{name}: ฉบับ {s['ed']} ใช้รูปเดิม → ส่งตรง")
            continue
        found = on_the_way(fetch, s["sid"], hashlib.sha256(s["webp"].read_bytes()).hexdigest())
        if isinstance(found, NoText):
            copy_set(folder, outs[OUT_DIRECT] / name)
            print(f"{name}: {found} → ส่งตรง")
            continue
        if isinstance(found, str):
            # sending it on = the Thai picture on another edition (คุณBig 18 ธ.ค. "ส่งพักงาน")
            hold(outs, f"ไม่มีพาดหัว-{name}", f"# พักงาน: 4.2 คัดงานภาษา · ชุด {name}\n\n- {found}\n"
                 f"- ฉบับ {s['ed']} จะได้รูปพาดหัวไทยถ้าส่งต่อ จึงหยุดไว้ให้คนดู (รูปไม่มีตัวหนังสือ = ส่งชุดนี้เข้า 4.5 เองได้)\n")
            print(f"{name}: {found} → พักงาน")
            continue
        headline, pre = found
        d = outs[OUT_CHANGE] / name
        copy_set(folder, d)
        (d / BASE).write_bytes(base_png(pre))
        job = {
            "ชื่อชุด": name, "รหัสข่าว": s["sid"], "ฉบับ": s["ed"],
            "ภาษา": s["head"].get("language", ""), "ประเทศ": s["head"].get("country", ""),
            "พาดหัวไทยบนรูป": headline, "พาดหัวบทแปล": s["title"], "excerpt": s["head"].get("excerpt", ""),
            "บทแปล": s["text"].relative_to(folder).as_posix(), "รูปฐาน": BASE,
            "รูปฐาน_sha256": hashlib.sha256(pre).hexdigest(),
            # every set file with its sha256: 4.4 rebuilds the set ONLY from these (CC 18 ธ.ค. ข้อ 1)
            "ชุด": {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files_of(folder)},
        }
        (d / JOB).write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{name}: ฉบับ {s['ed']} พาดหัวไทย \"{headline}\" → เปลี่ยนพาดหัว")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001 - the box's on_fail takes the job to พักงาน
        print(f"ผิดพลาด: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
