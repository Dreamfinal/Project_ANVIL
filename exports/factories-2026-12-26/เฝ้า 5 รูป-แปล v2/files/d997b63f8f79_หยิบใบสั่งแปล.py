"""2.6 หยิบใบสั่งแปล (เดิม 2.5ข) · เฝ้า 5 (3 ธ.ค. 2569 · คุณTop "อยากให้การแก้ไขเราเป็นแบบ USB type C ที่ไม่ว่าจะเสียบด้านไหน มันก็ใช้ได้")

ผังสายเดียว: รับจาก เฝ้า 4 → 1.1 บก.แปล → 2.1 … 2.5 → กล่องนี้ → 2.7 คำบรรยายรูป → 3.1 แจกใบมอบหมาย → นักแปล → 4.1 → 4.3
(เลขกล่องเรียงใหม่ตามลำดับงาน 3 ธ.ค. 2569: 1 บก.แปล สั่งงาน · 2 ทำรูป · 3 แปล · 4 ประกอบ)
ใบสั่งแปลของ 1.1 ไม่ต้องเดินผ่านกล่อง AI ของกลุ่มทำรูป (2.4 เป็น Agent คัดไฟล์ต่อให้ไม่ได้แน่นอน) กล่องนี้หยิบเองจาก 🧭 เส้นทาง
ของรูปที่ได้รับ ซึ่ง Server เก็บไว้แล้วทุกสถานี ไม่ต้องมีประตูจับคู่ จึงไม่มีขาให้รอค้าง และจับคู่รูปผิดข่าวไม่ได้

รับ "รับ": ชุดรูปจาก 2.5 (.webp · ดูรูป.jpg · ข้อมูลภาพ.md)
ส่ง "รูปกับใบสั่งแปล": <รหัสข่าว>/ ไฟล์ชุดรูปเดิมทุกไบต์ + ใบสั่งแปล.json + บทความ/<ไฟล์> (ตามที่ 1.1 เขียน) เป็นชิ้นเดียวให้ 2.7
ส่ง "พักงาน": เมื่อหาใบสั่งแปลของข่าวนี้บนเส้นทางไม่เจอ (เช่น ใส่ข่าวเข้า 2.1 ตรง ๆ) พร้อมบอกว่าต้องทำอะไร
ใบสั่งแปลที่มากับชุดรูปแล้ว (มีคนใส่มาด้วยกัน) ใช้อันนั้นเลย ไม่ต้องถามเส้นทาง
ต้องมี piece-path ในเครื่องที่กล่องต้องการ (Server ให้ทางเดินของของที่งานนี้ได้รับ และไฟล์บนทางนั้น)
รหัสออก: 0 เสร็จ (รวมพักงาน) · 2 ผิดพลาด (on_fail ของกล่องพาไปพักงาน)"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

IN, OUT, HOLD = "รับ", "รูปกับใบสั่งแปล", "พักงาน"
SHEET, NOTE = "ใบสั่งแปล.json", "ข้อมูลภาพ.md"
CODE_LINE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?([A-Za-z0-9._-]+)", re.M)
SAFE_CODE = re.compile(r"[A-Za-z0-9._-]+")


def ask(tail: str = "") -> bytes:
    """GET the 🧭 way of what this job got (tail "") or a file on it (tail "/files/<sha>")"""
    url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
    if not url or not token:
        raise RuntimeError("กล่องนี้ยังไม่ได้เปิดใช้ดูเส้นทาง: ใส่ piece-path ในเครื่องที่กล่องต้องการ (เครื่องรับงานต้องเป็นรุ่นที่มีข้อ 222)")
    req = urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Server ไม่ให้ข้อมูลเส้นทาง ({e.code}): {e.read(500).decode('utf-8', 'replace')}") from None


def files_of(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith("_") and not p.name.endswith(".values.json"))


def story_code(folder: Path, files: list[Path]) -> str:
    """the code in ข้อมูลภาพ.md (2.5 writes it) · else the picture's name, when the piece's folder says the same"""
    for p in files:
        if p.name == NOTE:
            m = CODE_LINE.search(p.read_text(encoding="utf-8-sig"))
            if m:
                return m.group(1)
    webps = [p for p in files if p.suffix.lower() == ".webp"]
    folders = set()
    for side in folder.rglob("_data*.json"):
        try:
            folders.add(str(json.loads(side.read_text(encoding="utf-8-sig")).get("folder") or ""))
        except (ValueError, AttributeError):
            continue
    if len(webps) == 1 and SAFE_CODE.fullmatch(webps[0].stem) and (webps[0].stem in folders or webps[0].parent.name == webps[0].stem):
        return webps[0].stem
    raise RuntimeError(f"หารหัสข่าวของรูปไม่ได้ ({NOTE} ไม่มีบรรทัด **รหัสข่าว:** และชื่อรูปไม่บอก)")


def on_the_way(fetch, sid: str) -> tuple[bytes, list[tuple[str, bytes]]] | str:
    """(the sheet, [(article name, bytes)]) that 1.1 บก.แปล made for this story, from the stations on the way of
    what this job got, nearest first · a text = why there is none"""
    got = json.loads(fetch(""))
    other = None
    for pc in got.get("pieces") or []:
        for st in reversed(pc.get("steps") or []):
            items = st.get("items") or []
            sheets = [it for it in items if it.get("name", "").split("/")[-1] == SHEET and it.get("sha256")]
            if len(sheets) != 1:
                continue
            raw = fetch(f"/files/{sheets[0]['sha256']}")
            code = str(json.loads(raw.decode("utf-8-sig")).get("รหัสข่าว") or "")
            if code != sid:
                other = other or f"ใบสั่งแปลบนเส้นทางเป็นของข่าว {code} แต่รูปเป็นของข่าว {sid} ไม่ส่งต่อ (กันรูปไปผิดข่าว)"
                continue
            arts = [(it["name"].split("/")[-1], fetch(f"/files/{it['sha256']}")) for it in items
                    if "/บทความ/" in "/" + it.get("name", "") and it["name"].lower().endswith(".md") and it.get("sha256")]
            return raw, arts
    return other or (f"ไม่พบใบสั่งแปลของข่าว {sid} บนเส้นทางของรูปนี้ · ข่าวต้องเข้าทาง รับจาก เฝ้า 4 → 1.1 บก.แปล ก่อนทำรูป "
                     "(ถ้าใส่ข่าวเข้า 2.1 ตรง ๆ จะไม่มีใบสั่งแปล) ให้ใส่ข่าวที่ รับจาก เฝ้า 4 แล้วรันใหม่")


def hold(outs: dict, name: str, text: str) -> None:
    d = outs[HOLD]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.md").write_bytes(text.encode("utf-8"))


def main(fetch=ask, root: Path | None = None) -> int:
    root = root or Path.cwd()
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    inp = root / ports["inputs"][IN]
    outs = {k: root / v for k, v in (ports.get("outputs") or {}).items()}
    files = files_of(inp)
    if not [p for p in files if p.suffix.lower() == ".webp"]:
        hold(outs, "ไม่มีรูป", "# พักงาน: 2.6 หยิบใบสั่งแปล\n\nไม่มีรูป .webp จาก 2.5 จัดกรอบและส่ง WebP · ดูที่ 2.8 พักงาน · ทำรูป\n")
        return 0
    sid = story_code(inp, files)
    have = [p for p in files if p.name == SHEET]
    if len(have) == 1:
        sheet, arts = have[0].read_bytes(), [(p.name, p.read_bytes()) for p in files if p.parent.name == "บทความ" and p.suffix.lower() == ".md"]
        if str(json.loads(sheet.decode("utf-8-sig")).get("รหัสข่าว") or "") != sid:
            hold(outs, f"ผิดข่าว-{sid}", f"# พักงาน: 2.6 หยิบใบสั่งแปล · ข่าว {sid}\n\nใบสั่งแปลที่มากับรูปเป็นของข่าวอื่น ไม่ส่งต่อ\n")
            return 0
    else:
        found = on_the_way(fetch, sid)
        if isinstance(found, str):
            hold(outs, f"ไม่มีใบสั่งแปล-{sid}", f"# พักงาน: 2.6 หยิบใบสั่งแปล · ข่าว {sid}\n\n{found}\n")
            return 0
        sheet, arts = found
    d = outs[OUT] / sid
    d.mkdir(parents=True, exist_ok=True)
    for p in files:
        if p.name != SHEET and p.parent.name != "บทความ":
            shutil.copyfile(p, d / p.name)
    (d / SHEET).write_bytes(sheet)
    if arts:
        (d / "บทความ").mkdir(exist_ok=True)
        for name, data in arts[:1]:
            (d / "บทความ" / name).write_bytes(data)
    print(f"ข่าว {sid}: รูป + ใบสั่งแปล" + (f" + บทความ {arts[0][0]}" if arts else " (ไม่มีบทความบนทาง)"))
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
