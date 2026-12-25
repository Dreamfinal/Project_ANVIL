"""ANVIL เฝ้า 5 · 2.5 จัดกรอบและส่ง WebP (was เฝ้า 4 13.5): the picture 2.4 made (in/รับ/…) → 1024×576 WebP ≤ 200 KiB in out/รูป/<id>/

29 Nov 2026 (owner: "แก้ให้ข่าวไม่ค้าง"): it used to raise unless there was exactly one PNG, and the box had no hold
port, so a story's article waited at the pair gate for ever with nothing to say why. Now:
- the picture may be .png / .webp / .jpg / .jpeg (13.4's older rule text asked for WebP); side files (_*) are skipped
- more than one picture: the one named after the story id wins (id from **รหัสข่าว:** in ข้อมูลภาพ.md, else the folder
  name in _data*.json); still unclear → hold
- anything wrong → out/พักงาน/<id>.md with the reason, exit 0 (the box's on_fail catches the rest)
29 Nov 2026 (owner "ok" to the เฝ้า 4 fix list): a see-through picture is laid on white before it is framed (it came out on
black: the framing turns it to RGB without a background) · two pictures of one name (X.png beside X.webp) take the .png
(it was held as "cannot choose")
30 Nov 2026 (owner: the picture line moved to เฝ้า 5 as group 2 · "ก เพิ่มกล่องคำบรรยาย"): ดูรูป.jpg, the same picture as
a small JPEG, beside the WebP for 2.6 คำบรรยายรูป to look at
1 Dec 2026 (owner "แก้เลย"): ข้อมูลภาพ.md always has the line "**รหัสข่าว:** <id>" (2.4 sent a PNG alone, the old
fallback line "รหัสข่าว <id>" stopped 2.6)
"""
import json
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from wcb_export_webp import export_webp
from wcb_resize_reframe import render

PREVIEW = "ดูรูป.jpg"  # for 2.6 คำบรรยายรูป only

PICTURE = {".png", ".webp", ".jpg", ".jpeg"}
FIRST = [".png", ".webp", ".jpg", ".jpeg"]  # same name in two kinds: this order
BAD_NAME = re.compile(r'[<>:"/\|?*\x00-\x1f]')


class Hold(Exception):
    pass


ID_LINE = re.compile(r"^\*\*รหัสข่าว:\*\*\s*`?[A-Za-z0-9._-]+", re.M)  # the line 2.6 and 3.2 read the story code from


def story_id(inputs):
    for note in inputs.rglob("ข้อมูลภาพ.md"):
        m = re.search(r"\*\*รหัสข่าว:\*\*\s*`?([^\s`*]+)", note.read_text(encoding="utf-8-sig"))
        if m:
            return m.group(1).strip()
    for data in inputs.rglob("_data*.json"):
        try:
            folder = json.loads(data.read_text(encoding="utf-8-sig")).get("folder")
        except (ValueError, AttributeError):
            continue
        if folder:
            return str(folder).strip()
    return ""


def pick(inputs):
    pictures = sorted(p for p in inputs.rglob("*") if p.is_file() and p.suffix.lower() in PICTURE
                      and not p.name.startswith("_"))
    if not pictures:
        raise Hold("ไม่มีไฟล์ภาพ (.png .webp .jpg) จาก 2.4 นักทำรูป")
    sid = story_id(inputs)
    if len(pictures) == 1:
        return pictures[0], sid or pictures[0].stem
    named = [p for p in pictures if sid and p.stem == sid]
    if len(named) == 1:
        return named[0], sid
    stems = {p.stem for p in (named or pictures)}
    if len(stems) == 1:  # one picture in several kinds
        best = min(named or pictures, key=lambda p: FIRST.index(p.suffix.lower()))
        return best, sid or best.stem
    raise Hold(f"มีภาพ {len(pictures)} ไฟล์ และเลือกไม่ได้ว่าไฟล์ไหนเป็นภาพข่าว (รหัสข่าวที่หาได้: {sid or 'ไม่พบ'}): "
               + ", ".join(p.name for p in pictures))


def on_white(image):
    """RGB, a see-through picture laid on white"""
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        white = Image.new("RGB", rgba.size, (255, 255, 255))
        white.paste(rgba, mask=rgba.getchannel("A"))
        return white
    return image.convert("RGB")


def finish():
    inputs = Path("in")
    sid = story_id(inputs)
    try:
        source, sid = pick(inputs)
        story = BAD_NAME.sub("_", sid).strip(" .")[:100] or "ภาพข่าว"
        with Image.open(source) as check:
            check.load()
            if min(check.size) < 256 or check.width * check.height > 40_000_000:
                raise Hold(f"ขนาดภาพ {check.width}×{check.height} ไม่ตรงเกณฑ์ (ด้านสั้นต้องไม่ต่ำกว่า 256 พิกเซล)")
            png = on_white(check)
    except Hold as why:
        hold(sid, str(why))
        return
    except (OSError, ValueError) as error:
        hold(sid, f"เปิดภาพไม่ได้: {type(error).__name__}: {error}")
        return
    canvas = (1024, 576)
    with tempfile.TemporaryDirectory(dir=".") as temp:
        temporary = Path(temp)
        original = temporary / "original.png"
        png.save(original, "PNG")
        folder = temporary / story
        folder.mkdir()
        resized = temporary / "resized.png"
        render(original, resized, canvas)
        target = folder / (story + ".webp")
        result = export_webp(resized, target, canvas=canvas, quality=85, max_bytes=200 * 1024)
        with Image.open(target) as check:
            check.load()
            # 30 Nov 2026: 2.6 คำบรรยายรูป looks at the picture, and a form box can attach .jpg / .png only (not .webp):
            # the same picture as a small JPEG beside it, for 2.6 to look at (2.6 sends only the .webp on)
            check.convert("RGB").save(folder / PREVIEW, "JPEG", quality=80)
        metadata = next(inputs.rglob("ข้อมูลภาพ.md"), None)
        info = metadata.read_text(encoding="utf-8-sig").strip() if metadata else ""
        if not ID_LINE.search(info):
            # 1 Dec 2026: 2.4 sent only its PNG, and this line used to read "รหัสข่าว X": 2.6 and 3.2 read the story
            # code from "**รหัสข่าว:** X" only, so 2.6 stopped the job. The code line is this box's to write, always.
            info = f"**รหัสข่าว:** {story}" + (f"\n\n{info}" if info else "")
        info += f"\n\nภาพประกอบสร้างโดย 2.4 นักทำรูป · WebP 1024×576 · {result['bytes']:,} ไบต์\n"
        (folder / "ข้อมูลภาพ.md").write_text(info, encoding="utf-8")
        dest = Path("out/รูป")
        dest.mkdir(parents=True, exist_ok=True)
        shutil.move(str(folder), dest / story)


def hold(sid, why):
    out = Path("out/พักงาน")
    out.mkdir(parents=True, exist_ok=True)
    name = BAD_NAME.sub("_", sid).strip(" .")[:100] or "ภาพข่าว"
    seen = "\n".join(f"- `{p.as_posix()}`" for p in sorted(Path("in").rglob("*")) if p.is_file()) or "- (ไม่มีไฟล์)"
    (out / f"{name}.md").write_text(f"# พักงาน — 2.5 จัดกรอบและส่ง WebP\n\n**รหัสข่าว:** {sid or 'ไม่พบ'}\n\n"
                                    f"- เหตุผล: {why}\n\nไฟล์ที่ได้รับ:\n{seen}\n", encoding="utf-8")
    print("HOLD")


if __name__ == "__main__":
    finish()
