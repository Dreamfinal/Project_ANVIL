"""แจกคิว · ทำรูป (เฝ้า 5) — กติกาของกล่อง 🧠 AI คิดอย่างเดียว ที่จบงานเองตั้งแต่ before (ไม่เรียก AI, 0 token)

คุณBig 16 ธ.ค. 2569: กลุ่ม 2 ทำรูป มี 2 สาย (A · B) ให้ข่าวสลับสายกันทำรูป จะได้รูปหลายชุดภาพ · หนึ่งข่าวยังได้ 1 รูป
และสายไหนปิดอยู่ ให้กดปิดที่ปุ่มบนกล่องนี้ กล่องจะข้ามสายนั้นเอง (โค้ดชุดเดียวกับ แจกคิว · พี่อรรถ ของเฝ้า 4)
คุณBig 17 ธ.ค. 2569: เพิ่มสาย C (ก๊อปจากสาย B) วนคิว A → B → C

- รับ: ชุดของ 1.1 บก.แปล (ใบสั่งแปล.json + บทความ/<ไฟล์>.md) · รหัสข่าวอ่านจาก ใบสั่งแปล.json เท่านั้น
  ไม่มีใบสั่งแปล = หยุดตรงนี้ ไม่ปล่อยไปเสียโควตาทำรูป เพราะ 2.6 หยิบใบสั่งแปล จะพักงานข่าวนั้นอยู่ดี
- ปุ่มเปิด/ปิด: แผงควบคุมของกล่อง (สวิตช์ lane_a / lane_b / lane_c) · ANVIL เขียนค่าลง ค่าตั้ง.json ในโฟลเดอร์งาน
- จำคิว: Note แบบ code_rw ที่แปะบนกล่อง (บรรทัด "ล่าสุด: B" + "<รหัสข่าว>: A" เก็บ 3,000 ข่าวล่าสุด)
- ข่าวเดิมรันซ้ำ = ได้สายเดิม (ถ้าสายนั้นยังเปิด) · ปิดหมด / ยังไม่ได้ตั้งแผง = ส่งทาง พักงาน พร้อมเหตุผล
- ไฟล์ทุกไฟล์ที่รับมาส่งต่อแบบไบต์เดิมใต้โฟลเดอร์รหัสข่าว (แบบเดียวกับที่ 1.1 ส่ง)
- กล่องต้องตั้ง "ทำพร้อมกันได้ไม่เกิน 1" เพื่อไม่ให้สองงานอ่านคิวพร้อมกัน
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

LANES = ("A", "B", "C")                       # ลำดับวนคิว
SWITCH = {"A": "lane_a", "B": "lane_b", "C": "lane_c"}  # id ของสวิตช์บนแผง
HOLD = "พักงาน"
SETTINGS = "ค่าตั้ง.json"
KEEP = 3000                                   # จำกี่ข่าวล่าสุด (บรรทัดละราว 20 ตัวอักษร · Note รับได้ 200,000)
CODE_RE = re.compile(r"[A-Za-z0-9._-]+")
SHEET = "ใบสั่งแปล.json"                       # 1.1 บก.แปล เขียน


class Stop(Exception):
    """งานนี้ไปต่อไม่ได้ (ข้อมูลเข้าไม่ถูก / กล่องตั้งไม่ครบ): ทำใหม่ก็ได้ผลเดิม"""


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


# ---------------------------------------------------------------- อ่านงาน
def folder_note(job: Path, p: str, rel: str) -> bool:
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    if "/" not in rel:
        return True
    try:
        d = read_json(job / p)
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


def read_inputs(job: Path, info: dict) -> list[tuple[str, str]]:
    files = []
    for p in info.get("inputs") or []:
        parts = Path(p).parts
        if p.endswith(".values.json") or len(parts) < 3:
            continue
        rel = "/".join(parts[2:])
        if not folder_note(job, p, rel):
            files.append((rel, p))
    if not files:
        raise Stop("ไม่มีไฟล์ขาเข้า")
    return files


def story_code(job: Path, files: list[tuple[str, str]]) -> str:
    sheets = [p for _, p in files if Path(p).name == SHEET]
    if len(sheets) != 1:
        raise Stop(f"ต้องมี {SHEET} จาก 1.1 บก.แปล หนึ่งใบพอดี (ได้ {len(sheets)}) ให้ใส่ข่าวที่ รับจาก เฝ้า 4 แล้วผ่าน 1.1 มา")
    sheet = read_json(job / sheets[0])
    code = str(sheet.get("รหัสข่าว") or "").strip() if isinstance(sheet, dict) else ""
    if not CODE_RE.fullmatch(code) or not code.strip("."):
        raise Stop(f"{SHEET} ไม่มีรหัสข่าวที่ใช้ได้ ({code!r})")
    return code


# ---------------------------------------------------------------- ปุ่มเปิด/ปิด
def lanes_open(job: Path) -> dict[str, bool] | None:
    """{A: True, ...} จากแผงควบคุม · None = กล่องยังไม่มีแผง หรือแผงไม่มีสวิตช์ของสาย"""
    p = job / SETTINGS
    if not p.exists():
        return None
    try:
        values = (read_json(p) or {}).get("ค่า") or {}
    except (ValueError, AttributeError):
        return None
    if not isinstance(values, dict) or not any(SWITCH[k] in values for k in LANES):
        return None
    return {k: values.get(SWITCH[k]) is True for k in LANES}


# ---------------------------------------------------------------- Note จำคิว
def find_note(job: Path) -> Path:
    try:
        notes = (read_json(job / "ports.json") or {}).get("notes") or {}
    except (OSError, ValueError, AttributeError):
        notes = {}
    rw = [v for v in notes.values() if isinstance(v, dict) and v.get("editable") and v.get("file")]
    if len(rw) != 1:
        raise Stop("กล่องนี้ต้องแปะ Note จำคิวแบบ 'โปรแกรมอ่าน + แก้ได้' (code_rw) หนึ่งใบพอดี "
                   f"(ตอนนี้มี {len(rw)} ใบที่แก้ได้)")
    return job / rw[0]["file"]


def read_queue(text: str) -> tuple[str | None, dict[str, str]]:
    last, done = None, {}
    for line in text.replace("\r\n", "\n").split("\n"):
        m = re.fullmatch(r"\s*([^:#=]+?)\s*[:=]\s*([A-Za-z])\s*", line)
        if not m:
            continue
        key, lane = m.group(1), m.group(2).upper()
        if lane not in LANES:
            continue
        if key == "ล่าสุด":
            last = lane
        elif CODE_RE.fullmatch(key):
            done.pop(key, None)
            done[key] = lane
    return last, done


def write_queue(last: str | None, done: dict[str, str]) -> str:
    keep = list(done.items())[-KEEP:]
    return "\n".join(["# คิวแจกงาน ทำรูป เฝ้า 5 — กล่อง 'แจกคิว' เขียนเอง ไม่ต้องแก้มือ",
                      "# เปิด/ปิดสายที่แผงปุ่มของกล่อง ไม่ใช่ที่ Note นี้", "",
                      f"ล่าสุด: {last or '-'}", "", *[f"{c}: {w}" for c, w in keep], ""])


def pick(last: str | None, opened: dict[str, bool]) -> str | None:
    start = LANES.index(last) + 1 if last in LANES else 0
    for i in range(len(LANES)):
        lane = LANES[(start + i) % len(LANES)]
        if opened.get(lane):
            return lane
    return None


# ---------------------------------------------------------------- before
def port_of(lane: str, ports: list[str]) -> str:
    hits = [p for p in ports if p == lane or p.startswith(f"{lane} ") or p.startswith(f"{lane}·")]
    if len(hits) != 1:
        raise Stop(f"กล่องต้องมีช่องส่งที่ขึ้นต้นด้วย '{lane} ' หนึ่งช่องพอดี (ช่องส่งตอนนี้: {', '.join(ports)})")
    return hits[0]


def before(job: Path) -> dict:
    info = read_json(job / "_form_job.json")
    ports = [str(p) for p in info.get("ports_out") or []]
    if HOLD not in ports:
        raise Stop(f"กล่องต้องมีช่องส่งชื่อ '{HOLD}'")
    for lane in LANES:
        port_of(lane, ports)
    files = read_inputs(job, info)
    code = story_code(job, files)
    pack = [{"name": f"{code}/{rel}", "from": p} for rel, p in files]

    def hold(why: str) -> dict:
        return {"result": {"port": HOLD, "note": why,
                           "files": pack + [{"name": f"{code}/พักงาน-แจกคิว-{code}.md",
                                             "text": f"# พักงาน — แจกคิว — ข่าว {code}\n\n{why}\n"}]}}

    opened = lanes_open(job)
    if opened is None:
        return hold("กล่องแจกคิวยังไม่มีแผงปุ่มเปิด/ปิดสาย (lane_a / lane_b / lane_c) จึงไม่รู้ว่าสายไหนเปิดอยู่ "
                    "ตั้งแผงแล้วปล่อยข่าวนี้กลับเข้ากล่องแจกคิว")
    note = find_note(job)
    last, done = read_queue(note.read_text(encoding="utf-8-sig") if note.exists() else "")
    before_lane = done.get(code)
    if before_lane and opened.get(before_lane):
        lane, why = before_lane, "รันซ้ำ ได้สายเดิม"
    else:
        lane = pick(last, opened)
        if lane is None:
            return hold("ปิดครบทุกสาย (A · B · C) ที่แผงปุ่มของกล่องแจกคิว "
                        "เปิดอย่างน้อยหนึ่งสายแล้วปล่อยข่าวนี้กลับเข้ากล่องแจกคิว")
        why = (f"คิวเดิมไป {before_lane} แต่ {before_lane} ปิดอยู่ ย้ายไปสายถัดไป" if before_lane else "ตามคิว")
        last = lane
    done.pop(code, None)
    done[code] = lane
    note.write_text(write_queue(last, done), encoding="utf-8", newline="\n")
    closed = [k for k in LANES if not opened[k]]
    return {"result": {"port": port_of(lane, ports), "files": pack,
                       "note": f"ข่าว {code} → {lane} ({why})" + (f" · ปิดอยู่: {', '.join(closed)}" if closed else "")}}


def main() -> None:
    stage, root = sys.argv[1], Path(sys.argv[2]).resolve()
    out = root / ("_form_before.json" if stage == "before" else "_form_result.json")
    try:
        if stage != "before":
            raise Stop("กล่องแจกคิวจบงานเองตั้งแต่ before ไม่ควรมีขั้น after")
        result = before(root)
        print(result["result"]["note"])
    except Stop as e:
        result = {"error": str(e), "retry": False}
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        result = {"error": f"{type(e).__name__}: {e}", "retry": False}
    out.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
