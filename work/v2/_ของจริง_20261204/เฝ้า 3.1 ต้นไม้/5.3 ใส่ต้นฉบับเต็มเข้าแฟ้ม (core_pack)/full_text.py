"""1.4 ใส่ต้นฉบับเต็มเข้าแฟ้ม (Part 2 · คุณTop 27 พ.ย. 2026: "นักเขียนไม่ได้อ่านข่าวต้นฉบับเลย มันอ่านแค่ฉบับที่ถูกย่อมา
อันนี้ผิดคอนเซปแน่นอน" · "ทาง ก ส่งต้นฉบับเต็ม"). A program, no AI, no internet.

In: the piece from 1.3 📄 เปิดต้นฉบับเต็ม: packet.json, ขอต้นฉบับ.json (its document_results) and เอกสาร/<D>.txt, the
full text of each source as the store read it, in "[หน้า N]" (PDF) or "[ส่วน N]" (web page) blocks.
Out: packet.json alone, with `full_text` = each source's text for the writers (2.1 writes from it beside the cards,
2.2 labels by it, 2.3 checks against it). The form boxes after this one send JSON only, so the text rides in the file.

Budget, so a 24 MB PDF never goes whole into a prompt (owner's target: Part 2 ≤ 400k tokens a story):
- a source: at most PER characters · a short one whole
- a long one: first the blocks Part 1 pointed at (the page or section its pinned lines are on, and the pages/sections
  its locator names), then the blocks next to those, then the first block, then the rest in order, until PER
- the story: at most TOTAL characters · the news itself (role original) first, then the others in the file's order
What was left out is said in each entry, so a writer never takes a missing page for "the document does not say".
A source the store could not give goes on as "เปิดไม่ได้" with the reason: its cards are still there.
"""
import json
import re
from pathlib import Path

PER = 30_000
TOTAL = 100_000
BLOCK = re.compile(r"^\[(หน้า|ส่วน) (\d+)\]", re.M)
# "หน้า 1, 3, 5–6" · "pages 2 and 4" · "ส่วน 1: …" · "sections 6 and 10"
PAGE_WORDS = re.compile(r"(?:หน้า|pages?|pp?\.)\s*((?:\d+(?:\s*[–—-]\s*\d+)?(?:\s*(?:,|and|และ|&)\s*)?)+)", re.I)
PART_WORDS = re.compile(r"(?:ส่วน|sections?)\s*((?:\d+(?:\s*[–—-]\s*\d+)?(?:\s*(?:,|and|และ|&)\s*)?)+)", re.I)

ports = json.loads(Path("ports.json").read_text(encoding="utf-8-sig"))
root = Path(next(iter(ports["inputs"].values())))
packets = [p for p in root.rglob("packet.json")]
if len(packets) != 1:
    raise ValueError(f"ต้องมีแฟ้มข่าว packet.json หนึ่งชิ้น (ได้ {len(packets)})")
base = packets[0].parent
data = json.loads(packets[0].read_text(encoding="utf-8-sig"))
asked = base / "ขอต้นฉบับ.json"
results = json.loads(asked.read_text(encoding="utf-8-sig")).get("document_results") or [] if asked.exists() else []
by_id = {str(r.get("request_id")): r for r in results if isinstance(r, dict)}


def numbers(found):
    out = set()
    for m in found:
        for a, b in re.findall(r"(\d+)(?:\s*[–—-]\s*(\d+))?", m.group(1)):
            lo, hi = int(a), int(b or a)
            if 0 < lo <= hi and hi - lo <= 50:
                out.update(range(lo, hi + 1))
    return out


def blocks(text):
    """[(kind, number, text of the block)] · a text with no marks is one block"""
    marks = list(BLOCK.finditer(text))
    if not marks:
        return [("", 1, text)]
    out = [("", 0, text[:marks[0].start()])] if text[:marks[0].start()].strip() else []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.append((m.group(1), int(m.group(2)), text[m.start():end]))
    return out


def squash(s):
    return re.sub(r"\s+", "", s or "")


def pick(src, text, room):
    """(text kept, what was left out or '') within `room` characters"""
    if len(text) <= room:
        return text, ""
    bs = blocks(text)
    kind = next((k for k, _, _ in bs if k), "")
    where = f"{src.get('locator') or ''} {src.get('location') or ''}"
    named = numbers((PAGE_WORDS if kind == "หน้า" else PART_WORDS).finditer(where))
    # the block each pinned line is on (Part 1's excerpt, its parts joined by …)
    flat = [squash(b) for _, _, b in bs]
    for piece in re.split(r"…|\.\.\.", src.get("excerpt") or ""):
        key = squash(piece)[:60]
        if len(key) >= 20:
            named.update(bs[i][1] for i, f in enumerate(flat) if key in f)
    nums = [n for _, n, _ in bs]
    near = {m for n in named for m in (n - 1, n + 1)} - named
    order = [n for n in nums if n in named] + [n for n in nums if n in near] + nums[:1] + nums
    keep, used = [], 0
    for n in dict.fromkeys(order):
        size = len(next(b for _, m, b in bs if m == n))
        if used + size <= room:
            keep.append(n)
            used += size
    if not keep:  # one block alone is bigger than the room: its start
        first = next(n for n in order)
        b = next(b for _, m, b in bs if m == first)
        return b[:room], f"ข้อความยาวเกินงบ เอาเฉพาะ {room:,} ตัวอักษรแรกของ{kind or 'เอกสาร'} {first}"
    kept = [b for _, n, b in bs if n in keep]
    gone = [n for n in nums if n not in keep]
    label = kind or "ช่วง"
    return "".join(kept), (f"ตัด{label}ออก {len(gone)} จาก {len(nums)} {label} เพราะยาวเกินงบ · {label}ที่ตัด: "
                           + spans(gone) + f" · {label}ที่ตัดไม่ได้แปลว่าเอกสารไม่ได้พูดถึง")


def spans(ns):
    out, start = [], None
    for i, n in enumerate(ns):
        if start is None:
            start = n
        if i + 1 == len(ns) or ns[i + 1] != n + 1:
            out.append(str(start) if start == n else f"{start}–{n}")
            start = None
    return ", ".join(out[:40]) + (" …" if len(out) > 40 else "")


sources = data.get("sources") or {}
ids = sorted(sources, key=lambda s: (sources[s].get("role") != "original", list(sources).index(s)))
left, full = TOTAL, {}
for sid in ids:
    s = sources[sid] if isinstance(sources[sid], dict) else {}
    r = by_id.get(sid) or {}
    entry = {"ชื่อ": s.get("title"), "ลิงก์": s.get("url")}
    tf = r.get("text_file")
    quality = (r.get("text_quality") or {}) if isinstance(r.get("text_quality"), dict) else {}
    if r.get("status") != "ok" or not tf or not (base / tf).is_file():
        entry.update(สถานะ="เปิดไม่ได้", เหตุ=r.get("note") or ("ไม่ได้ขอ" if not r else "ไม่มีข้อความ"))
    elif quality.get("status") == "no_text":
        entry.update(สถานะ="ไม่มีข้อความ", เหตุ=quality.get("note") or "อาจเป็นภาพสแกน")
    elif left <= 0:
        entry.update(สถานะ="เกินงบทั้งข่าว", เหตุ=f"ข่าวนี้ใช้งบต้นฉบับ {TOTAL:,} ตัวอักษรหมดแล้ว")
    else:
        text = (base / tf).read_text(encoding="utf-8-sig")
        kept, cut = pick(s, text, min(PER, left))
        left -= len(kept)
        entry.update(สถานะ="ได้", ความยาวเดิม=len(text), ความยาวที่ใส่=len(kept), ข้อความ=kept)
        if cut:
            entry["ที่ตัดออก"] = cut
        if quality.get("status") == "garbled":
            entry["คุณภาพข้อความ"] = quality.get("note")
    full[sid] = {k: v for k, v in entry.items() if v not in (None, "")}
data["full_text"] = full
out = Path(ports["outputs"]["พร้อมเขียน"])
(out / "packet.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"event_key": data.get("event_key"), "used": TOTAL - left,
                  "sources": {k: v.get("สถานะ") for k, v in full.items()}}))
