"""ANVIL เฝ้า 5 Dev · สาย B · วางโลโก้เว็บ (ลอกจาก 2.5C-2 สาย C · คุณBig 18 ธ.ค. 2569): อยู่ระหว่าง 2.5B จัดกรอบและส่ง WebP กับ 2.6B หยิบใบสั่งแปล

รับ "รับ": ชุดรูปจาก 2.5B คือ <รหัสข่าว>/ <รหัสข่าว>.webp (1024×576) · ดูรูป.jpg · ข้อมูลภาพ.md
ส่ง "รูป": ชุดเดิม ชื่อไฟล์เดิม โดยรูปมีโลโก้ WorldClass Broker มุมขวาบน · ดูรูป.jpg ทำใหม่จากรูปที่มีโลโก้ · ไฟล์อื่นเหมือนเดิมทุกไบต์
ส่ง "พักงาน": รูปไม่มี เปิดไม่ได้ ขนาดไม่ตรง หรือบีบไม่ลง 200,000 ไบต์ พร้อมเหตุผล

เลือกโลโก้: วัดพื้นหลังตรงตัวหนังสือของโลโก้ แล้วใช้แบบที่ตัดกับพื้นมากกว่า = พื้นอ่อนได้โลโก้เข้ม พื้นเข้มได้โลโก้อ่อน
ถ้าชื่อเว็บของแบบที่ได้จมในพื้นเกิน 25% แต่อีกแบบจมไม่ถึง 10% (พื้นครึ่งมืดครึ่งสว่าง) ใช้อีกแบบ
ตำแหน่งมาจากโรงงานบทความ (wcb_factory.json Family B: x 801 y 19 กว้าง 207 บนภาพ 1024×576) ความสูงคิดตามสัดส่วนจริงของไฟล์โลโก้
รหัสออก: 0 เสร็จ (รวมพักงาน) · 2 ผิดพลาด (on_fail ของกล่องพาไปพักงาน)"""
from __future__ import annotations

import base64
import io
import json
import math
import re
import shutil
import sys
import tempfile
from pathlib import Path

from PIL import Image

from wcb_export_webp import ExportError, export_webp
from wcb_logo_data import DARK_LOGO, LIGHT_LOGO

IN, OUT, HOLD = "รับ", "รูป", "พักงาน"
PREVIEW, NOTE = "ดูรูป.jpg", "ข้อมูลภาพ.md"
CANVAS = (1024, 576)
X, Y, WIDTH = 801, 19, 207
NAME_FROM = 0.28  # the name starts here: the globe and its white star say nothing about whether the name can be read
MAX_BYTES = 200_000  # 4.3 ประกอบ takes no more (w5_desk.py); 2.5C's own limit is 204,800
LOST = 1.5  # a pixel of the name with less contrast than this cannot be told from what is behind it
CODE_LINE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?([A-Za-z0-9._-]+)", re.M)
BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class Hold(Exception):
    pass


def logo_image(data: str) -> Image.Image:
    with Image.open(io.BytesIO(base64.b64decode(data))) as source:
        logo = source.convert("RGBA")
    return logo.resize((WIDTH, round(logo.height * WIDTH / logo.width)), Image.Resampling.LANCZOS)


def luminance(rgb) -> float:
    """WCAG relative luminance, 0 black … 1 white"""
    r, g, b = (c / 3294.6 if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(picture: Image.Image, logo: Image.Image) -> tuple[float, float]:
    """(how far the logo's name stands off what is behind it: 1 = the same brightness, 21 = black on white, the geometric
    mean over the name's pixels · the share of the name that is lost in the background, 0–1)"""
    total = count = lost = 0
    back, front = picture.load(), logo.load()
    for y in range(logo.height):
        for x in range(int(logo.width * NAME_FROM), logo.width):
            pixel = front[x, y]
            if pixel[3] < 128:
                continue
            a, b = luminance(pixel), luminance(back[X + x, Y + y])
            apart = abs(math.log((a + 0.05) / (b + 0.05)))
            total += apart
            lost += apart < math.log(LOST)
            count += 1
    return math.exp(total / count), lost / count


def place(picture: Image.Image) -> tuple[Image.Image, str, float]:
    """(the picture with the logo, which logo, its contrast)"""
    picture = picture.convert("RGB")
    choices = [(contrast(picture, logo), name, logo)
               for name, logo in (("โลโก้อ่อน", logo_image(LIGHT_LOGO)), ("โลโก้เข้ม", logo_image(DARK_LOGO)))]
    best, other = sorted(choices, key=lambda c: c[0][0], reverse=True)
    if best[0][1] > 0.25 and other[0][1] < 0.10:  # a mean hides a half that cannot be read behind one that stands out
        best = other
    (score, _), name, logo = best
    done = picture.convert("RGBA")
    done.alpha_composite(logo, (X, Y))
    return done.convert("RGB"), name, score


def files_of(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not p.name.startswith("_") and not p.name.endswith(".values.json"))


def story_code(files: list[Path]) -> str:
    for p in files:
        if p.name == NOTE:
            m = CODE_LINE.search(p.read_text(encoding="utf-8-sig"))
            if m:
                return m.group(1)
    webps = [p for p in files if p.suffix.lower() == ".webp"]
    return webps[0].stem if len(webps) == 1 else ""


def finish(inp: Path, out: Path, work: Path) -> str:
    files = files_of(inp)
    webps = [p for p in files if p.suffix.lower() == ".webp"]
    if len(webps) != 1:
        raise Hold(f"ต้องมีรูป .webp 1 ไฟล์จาก 2.5B จัดกรอบและส่ง WebP แต่ได้ {len(webps)} ไฟล์")
    names = [p.name for p in files]
    if len(set(names)) != len(names):
        raise Hold("มีไฟล์ชื่อซ้ำกันในชุดรูป: " + ", ".join(sorted({n for n in names if names.count(n) > 1})))
    source = webps[0]
    try:
        with Image.open(source) as check:
            check.load()
            if check.size != CANVAS:
                raise Hold(f"รูปขนาด {check.width}×{check.height} ไม่ใช่ {CANVAS[0]}×{CANVAS[1]}")
            picture, which, score = place(check)
    except (OSError, ValueError, SyntaxError) as error:
        raise Hold(f"เปิดรูปไม่ได้: {type(error).__name__}: {error}") from None

    code = story_code(files) or source.stem
    with tempfile.TemporaryDirectory(dir=work) as temp:
        png = Path(temp) / "logo.png"
        picture.save(png, "PNG")
        folder = Path(temp) / "set"
        folder.mkdir()
        target = folder / source.name
        try:
            export_webp(png, target, canvas=CANVAS, quality=90, max_bytes=MAX_BYTES)
        except ExportError as error:
            raise Hold(f"ส่งออก WebP ไม่ได้: {error}") from None
        with Image.open(target) as check:
            check.convert("RGB").save(folder / PREVIEW, "JPEG", quality=80)
        for p in files:
            if p != source and p.name != PREVIEW:
                shutil.copyfile(p, folder / p.name)
        out.mkdir(parents=True, exist_ok=True)
        dest = out / (BAD_NAME.sub("_", code).strip(" .")[:100] or "ภาพข่าว")
        if dest.exists():  # shutil.move would put the set inside it
            raise RuntimeError(f"มีชุดรูปของข่าว {code} ใน out อยู่แล้ว")
        shutil.move(str(folder), dest)
    return f"ข่าว {code}: วาง{which} (ความต่างกับพื้นหลัง {score:.1f} เท่า)"


def main(root: Path | None = None) -> int:
    root = root or Path.cwd()
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    inp = root / ports["inputs"][IN]
    try:
        print(finish(inp, root / ports["outputs"][OUT], root))
    except Hold as why:
        files = files_of(inp)
        code = story_code(files)
        seen = "\n".join(f"- `{p.relative_to(inp).as_posix()}`" for p in files) or "- (ไม่มีไฟล์)"
        hold = root / ports["outputs"][HOLD]
        hold.mkdir(parents=True, exist_ok=True)
        (hold / f"{BAD_NAME.sub('_', code).strip(' .')[:100] or 'ภาพข่าว'}.md").write_text(
            f"# พักงาน — วางโลโก้เว็บ (สาย B)\n\n**รหัสข่าว:** {code or 'ไม่พบ'}\n\n- เหตุผล: {why}\n\nไฟล์ที่ได้รับ:\n{seen}\n",
            encoding="utf-8")
        print(f"HOLD: {why}")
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
