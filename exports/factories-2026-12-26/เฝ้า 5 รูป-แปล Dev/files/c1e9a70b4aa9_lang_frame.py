"""ภาษาบนรูป · ตัวจัดกรอบที่ 4.3 (ดูผลก่อนส่ง) และ 4.4 (เก็บงาน) ใช้ร่วมกัน (18 ธ.ค. 2569 · คุณBig ทาง ก แบบปรับ)

4.3 เปิดรูปที่ ImageGen ทำ ผ่านฟังก์ชันเดียวกับที่ 4.4 ใช้จริง จึงเห็นก่อนว่าตัดขอบตรงไหนและโลโก้ทับอะไร
frame(): ตัดกลางภาพให้เป็น 16:9 แล้วย่อเป็น 1024×576 (แบบเดียวกับที่ 2.4C/2.5C ทำ)
finish(): frame() + วางโลโก้เว็บด้วยโค้ดของ 2.5C-2 (place_web_logo.place)
merge(): รูปฐานทุกจุด ยกเฉพาะแถบพาดหัวจากรูปของ ImageGen มาวาง (คุณBig 18 ธ.ค. ทาง ข)
logo_corner(): ช่องโลโก้ของรูปใหม่ต่างจากรูปฐานกี่จุด (คุณBig 18 ธ.ค. ข้อ ค: พาดหัวยาวล้ำเข้าช่องโลโก้ = ไม่ใช้รูปนี้)"""
from __future__ import annotations

from PIL import Image, ImageChops, ImageFilter

from place_web_logo import CANVAS, WIDTH, X, Y, logo_image, place
from wcb_logo_data import LIGHT_LOGO

RATIO = CANVAS[0] / CANVAS[1]
MARGIN = 7  # px around the logo on 1024×576 · with SHIFT 3 letters are caught from 4 px before the logo on
#   (run 18 ธ.ค. GL 7bfb5e196c0107: "%" ended at x 795, 6 px left of the logo at 801 = OK)
SHIFT = 3  # ImageGen redraws the whole picture and may move it 1–2 px: compare at every shift up to this, keep the
#   smallest count (CC round 4 R4-1: an edged or face corner moved 2 px gave 314–3240 "changed" pixels without it)
STEP = 40  # a pixel changed when its grey level moved more than this · same run: the empty corner moved ≤ 4
MAX_CHANGED = 30  # more changed pixels than this in the box = letters (or something else) came into the logo's place


def frame(picture: Image.Image) -> Image.Image:
    picture = picture.convert("RGB")
    w, h = picture.size
    if w / h > RATIO + 1e-3:  # wider: cut left and right
        nw = round(h * RATIO)
        left = (w - nw) // 2
        picture = picture.crop((left, 0, left + nw, h))
    elif w / h < RATIO - 1e-3:  # taller: cut top and bottom
        nh = round(w / RATIO)
        top = (h - nh) // 2
        picture = picture.crop((0, top, w, top + nh))
    if picture.size != CANVAS:
        picture = picture.resize(CANVAS, Image.Resampling.LANCZOS)
    return picture


def finish(picture: Image.Image) -> tuple[Image.Image, str, float]:
    """(1024×576 with the web logo, which logo, its contrast)"""
    return place(frame(picture))


ROW_HIT = 0.02  # a row is part of a text line when more than this share of it changed
ROW_GAP = 12  # changed rows this close together are one group
FLOOR = 1.5  # a group this heavy (sum of its rows' changed share) is text to lift · real run: headline 39–43, the
#   food ImageGen redrew 0.69 (CC round 5 R5-1)
DENSE = 0.15  # ... or any group whose box is this full of changed pixels (a small kicker): letters ≥ 0.28, the food
#   ImageGen redrew ≤ 0.04 (CC round 5 recheck R5R-3)
PAD = 12  # px kept round each group's changed area
GROW = 6  # each changed pixel takes this many px round it (letter edges, glow, shadow)
FEATHER = 3  # soft edge of what is taken, so no seam shows
MAX_OUTSIDE = 0.03  # more of the picture than this changed outside what is lifted = ImageGen moved the picture
MAX_LIFTED = 0.35  # lifting more of the picture than this = ImageGen changed big things, not only the letters


class MergeError(Exception):
    pass


class NoChange(MergeError):
    """ImageGen gave the picture back without changing any letters: its "whole picture" would be the Thai one"""


def changed(new: Image.Image, base: Image.Image) -> Image.Image:
    """1024×576 L: 255 where the framed new picture differs from the framed base by more than STEP in any of R, G, B
    (colour, not only brightness: a coloured letter as bright as its background still counts · CC round 5 R5-3)"""
    a, b = (frame(p).filter(ImageFilter.GaussianBlur(1)) for p in (new, base))
    r, g, bl = ImageChops.difference(a, b).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), bl).point(lambda v: 255 if v > STEP else 0)


def merge(new: Image.Image, base: Image.Image) -> tuple[Image.Image, dict]:
    """(the base picture with only the letters taken from ImageGen's picture, what was taken) · คุณBig 18 ธ.ค. ทาง ข:
    ImageGen redraws the whole picture (food, buildings move a little) so 4.3's AI judged it changed; the letters are
    still ImageGen's, everything else stays the base's pixels · every group of changed rows heavy enough (FLOOR) or
    dense enough (DENSE) to be text is lifted, each in its own box (all headline lines, a kicker; CC round 5 R5-1,
    R5R-1, R5R-3) · raises NoChange when no letters changed at all, MergeError when lifting cannot be done cleanly · 4.3's preview merges onto ฐาน.png (the same picture upscaled), 4.4 onto the 2.5x webp itself:
    only resampling noise differs (CC round 5 R5-4)"""
    w, h = CANVAS
    d = changed(new, base)
    col = d.resize((1, h), Image.Resampling.BOX)
    prof = [col.getpixel((0, y)) / 255 for y in range(h)]
    groups: list[list[int]] = []
    for y, v in enumerate(prof):
        if v <= ROW_HIT:
            continue
        if groups and y - groups[-1][1] <= ROW_GAP:
            groups[-1][1] = y
        else:
            groups.append([y, y])
    weights = [sum(prof[g0:g1 + 1]) for g0, g1 in groups]
    if not groups or max(weights) < FLOOR:
        raise NoChange("ไม่เห็นตัวอักษรที่เปลี่ยนจากรูปฐานเลย (ImageGen ไม่ได้เปลี่ยนพาดหัว)")
    boxes = []
    for (g0, g1), wt in zip(groups, weights):
        bb = d.crop((0, g0, w, g1 + 1)).getbbox()
        if not bb:
            continue
        area = (bb[2] - bb[0]) * (bb[3] - bb[1])
        dense = d.crop((bb[0], g0 + bb[1], bb[2], g0 + bb[3])).histogram()[255] / area if area else 0
        if wt < FLOOR and dense < DENSE:  # a fixed floor, never raised by a heavier group (CC round 5 recheck R5R-1)
            continue
        y0, y1 = max(0, g0 - PAD), min(h, g1 + PAD + 1)
        boxes.append((max(0, bb[0] - PAD), y0, min(w, bb[2] + PAD), y1))
    rest = d.copy()
    for box in boxes:
        rest.paste(0, box)
    outside = rest.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)) / 255
    lifted = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in boxes) / (w * h)
    info = {"แถบพาดหัว": [list(b) for b in boxes], "ยก_%": round(lifted * 100, 1), "นอกแถบเปลี่ยน_%": round(outside * 100, 2)}
    if any(y1 - y0 > h // 2 for _, y0, _, y1 in boxes):
        raise MergeError("ส่วนที่เปลี่ยนสูงเกินครึ่งรูป ไม่ใช่แค่ตัวอักษร")
    if lifted > MAX_LIFTED:
        raise MergeError(f"ส่วนที่เปลี่ยนกินพื้นที่ {lifted:.0%} ของรูป (เกณฑ์ไม่เกิน {MAX_LIFTED:.0%}) ImageGen เปลี่ยนของชิ้นใหญ่ด้วย")
    if outside > MAX_OUTSIDE:
        raise MergeError(f"รูปนอกแถบพาดหัวเปลี่ยน {outside:.1%} (เกณฑ์ไม่เกิน {MAX_OUTSIDE:.0%}) ImageGen ขยับรูป ยกพาดหัวไม่ได้")
    mask = Image.new("L", (w, h), 0)
    for box in boxes:
        part = d.crop(box).filter(ImageFilter.MaxFilter(2 * GROW + 1)).filter(ImageFilter.GaussianBlur(FEATHER))
        mask.paste(ImageChops.lighter(mask.crop(box), part), box[:2])
    return Image.composite(frame(new), frame(base), mask), info


def logo_box() -> tuple[int, int, int, int]:
    """where the logo goes on 1024×576 (2.5C-2's X, Y, WIDTH and the logo's own height) + MARGIN all round"""
    h = logo_image(LIGHT_LOGO).height
    return (max(0, X - MARGIN), max(0, Y - MARGIN), min(CANVAS[0], X + WIDTH + MARGIN), min(CANVAS[1], Y + h + MARGIN))


def logo_corner(new: Image.Image, base: Image.Image) -> tuple[int, int]:
    """(pixels of the logo box that changed from the base picture, all pixels of the box) · both pictures are framed
    the same way first, so ImageGen's other size (e.g. 1672×941 against 1536×864) does not matter · the new picture
    is tried at every shift up to SHIFT px and the smallest count is kept, so a small drift is not read as letters"""
    box = logo_box()
    a, b = (frame(p).convert("L").filter(ImageFilter.GaussianBlur(1)) for p in (new, base))
    want = b.crop(box)
    best = None
    for dy in range(-SHIFT, SHIFT + 1):
        for dx in range(-SHIFT, SHIFT + 1):
            got = a.crop((box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy))
            n = sum(ImageChops.difference(got, want).histogram()[STEP + 1:])
            best = n if best is None else min(best, n)
    return best, (box[2] - box[0]) * (box[3] - box[1])
