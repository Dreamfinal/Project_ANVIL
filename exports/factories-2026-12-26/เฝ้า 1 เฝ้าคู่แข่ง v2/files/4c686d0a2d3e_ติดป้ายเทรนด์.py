"""3.2 ติดป้ายเทรนด์ (โรงงาน เฝ้า 1 เฝ้าคู่แข่ง · กลุ่ม "Google Trends")

คุณBig 4 ธ.ค. 2569: คนอ่านไฟล์ข่าว .md ต้องรู้ว่า ข่าวนี้ติดเทรนด์หรือไม่ และติดเพราะอะไร
🗂 ตู้เอกสาร ทำได้แค่เรียงคิวและปล่อยไฟล์ แก้ไฟล์ไม่ได้ กล่องนี้จึงอยู่ "ก่อน" ตู้:
  1.4 ทำใบข่าว ryt9 / วาล์ว 2.20 → [3.2 ติดป้ายเทรนด์] → 🗂 ตู้เอกสาร → เฝ้า 2
ข่าวเข้าทีละข่าว กล่องนี้เทียบหัวข่าวกับ Note "คะแนนเทรนด์" (Note เดียวกับที่ตู้ของเราใช้เรียงคิว กติกาเดียวกับตู้ทุกข้อ)
(คุณBig 4 ธ.ค. รอบ 3: Note "ลำดับเทรนด์" แบบเดิมเป็นของกรุ๊ปหัวหน้า 4 · คัดข่าว v2 กล่องนี้ไม่อ่านแล้ว)
แล้วเติม 2 บรรทัดในหัวไฟล์ ใต้บรรทัด "- แท็ก:" (แบบ 1 ที่คุณBig เลือก):

  - เทรนด์: 🔥 ติดเทรนด์ · อันดับ 1001 bitcoin (Google ค้น 14 ประเทศ · 5 คะแนน) · คำที่ตรงในหัวข่าว: bitcoin
  - สาเหตุการติดเทรนด์: ผลกระทบ 3/3 (ค้นสูงสุด 50,000+ ครั้งที่บราซิล) · ความโดดเด่น 0/2 · ความสด 2/2 (…) · ความผิดคาด 0/2

  เรื่องที่คนใส่เอง (ไม่มีบรรทัด "↳ สาเหตุ:" ใต้เรื่องใน Note):
  - เทรนด์: 🔥 ติดเทรนด์ · อันดับ 1 ทอง (เรื่องที่คนใส่เอง) · คำที่ตรงในหัวข่าว: ทองคำ
  - สาเหตุการติดเทรนด์: คนในทีมใส่เรื่องนี้ไว้ใน Note "คะแนนเทรนด์" (ไม่มีคะแนน)

  ไม่ติดเทรนด์ (คุณBig: "มีช่องสาเหตุ แต่เขียนว่า ไม่ติดเทรนด์"):
  - เทรนด์: ไม่ติดเทรนด์ · คำที่ตรงในหัวข่าว: ไม่มี
  - สาเหตุการติดเทรนด์: ไม่ติดเทรนด์

กติกาเทียบ = ของตู้ (anvil/cabinet_rules.py): บรรทัดที่ขึ้นต้นด้วยเลข = 1 เรื่อง "เลข ชื่อ: คำ, คำ" · 200 เรื่องแรก
· คำอังกฤษ/ตัวเลขต้องตรงทั้งคำ ไม่สนตัวพิมพ์ · คำไทยอยู่ตรงไหนก็นับ · เรื่องเลขน้อยชนะ · หัวข่าว = ช่อง title ที่ตู้ใช้
(values ของข่าว) ถ้าไม่มีจึงใช้บรรทัด "- หัวข้อข่าว:" / "# …" ในไฟล์
สาเหตุ = บรรทัด "  ↳ สาเหตุ: …" ที่กล่อง 3.1 เขียนไว้ใต้เรื่องนั้น (ตู้ไม่อ่านบรรทัดนี้ เพราะไม่ขึ้นต้นด้วยเลข)

ข่าวต้องไม่หายและไม่ค้างที่กล่องนี้: ไฟล์แปลก / ตัดสินไม่ได้ → ส่งไฟล์ต่อแบบเดิมทุกไบต์ (ไม่ติดป้าย) และกล่องจบแบบปกติ
· Note ไม่ได้แปะ / อ่านไม่ได้ → ติดป้าย "⚠ ตรวจไม่ได้" ให้คนเห็น (CC O7) ข่าวไปต่อตามเดิม · ชื่อไฟล์เดิมเสมอ (เฝ้า 2 รับเฉพาะ ryt9-<เลข>.md) · values เดิม (url / title ที่ถังจำ และตู้ใช้)
ไฟล์ที่ไม่ใช่ข่าว .md ส่งต่อแบบเดิม · รันซ้ำกับไฟล์ที่ติดป้ายแล้ว = เขียนป้ายใหม่ทับ ไม่ซ้อน
CC 4 ธ.ค.: ป้ายอยู่ในหัวไฟล์เท่านั้น (หัวไฟล์ = "# …" แล้ว "- …" ที่ติดกัน · ดู head_end) เนื้อข่าวไม่ถูกแตะ
· values อยู่ชั้นบนสุดของช่องเสมอ (ที่ worker อ่าน) · ไม่มีไฟล์ให้ส่งต่อเลย = งานแดง (ท่อผิด) ไม่หายเงียบ
· หัวข่าวที่ใช้ตัดสินมาจากไฟล์ (values ไม่มี title) = เขียน title นั้นลง values ด้วย ตู้จะเรียงจากหัวเดียวกัน
ทำไม Python ไม่ใช่ AI: ข่าวเข้าทีละข่าวหลายร้อยข่าวต่อรอบ งานเทียบคำล้วน ไม่ต้องคิด ไม่เสีย token"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

NOTE_NAME = "คะแนนเทรนด์"  # คุณBig 4 ธ.ค. รอบ 3 (เดิม "ลำดับเทรนด์" ตอนนี้เป็นของกรุ๊ปหัวหน้า)
PORT = "ข่าว"            # ช่องเข้า
PORT_OUT = "ข่าวติดป้าย"  # ช่องออก (ANVIL ไม่ให้ช่องเข้าและช่องออกของกล่องเดียวกันชื่อซ้ำกัน)
TOPICS_MAX = 200        # cabinet_rules.TOPICS_MAX
WORDS_MAX = 50          # cabinet_rules.WORDS_MAX
WORD_MAX = 80           # cabinet_rules.WORD_MAX
LINE = re.compile(r"^\s*(\d{1,4})\s*[.)]?\s*(.*)$")   # cabinet_rules._LINE
SPLIT = re.compile(r"\s*[,，、;]\s*")                   # cabinet_rules._SPLIT
WHY = re.compile(r"^\s*↳ สาเหตุ:\s*(.+?)\s*$")         # กล่อง 3.1 เขียนใต้เรื่องของมัน (ดึงเทรนด์.py ORDER_WHY)
LATIN_WORD = re.compile(r"[0-9A-Za-z][0-9A-Za-z .&'\-]*")
HOT = "🔥 ติดเทรนด์"
COLD = "ไม่ติดเทรนด์"
L1, L2 = "- เทรนด์: ", "- สาเหตุการติดเทรนด์: "
BY_PEOPLE = f"คนในทีมใส่เรื่องนี้ไว้ใน Note \"{NOTE_NAME}\" (ไม่มีคะแนน)"
# CC O7: Note ไม่ได้แปะ / อ่านไม่ได้ → ข่าวยังไปต่อ แต่หัวไฟล์บอกให้คนเห็นว่ากล่องตรวจไม่ได้ (ไม่ใช่ "ไม่ติดเทรนด์")
NO_NOTE = [f"{L1}⚠ ตรวจไม่ได้ (กล่อง 3.2 อ่าน Note \"{NOTE_NAME}\" ไม่ได้ หรือยังไม่ได้แปะ)",
           f"{L2}ตรวจไม่ได้"]


def read_topics(text):
    """the Note's topics in the cabinet's order: [{rank, name, words, why}] · why = the reason line box 3.1 wrote
    under the topic ("" = a topic a person typed) · same reading as cabinet_rules.read_note"""
    lines = (text or "").splitlines()
    topics = []
    for i, line in enumerate(lines):
        m = LINE.match(line)
        if not m:
            continue
        rest = m.group(2).strip()
        name, _, after = rest.partition(":") if ":" in rest else rest.partition("：")
        name = name.strip()
        if not name:
            continue
        words = [w.strip() for w in SPLIT.split(after) if w.strip()] if after.strip() else [name]
        words = [w[:WORD_MAX] for w in words[:WORDS_MAX]]
        w = WHY.match(lines[i + 1]) if i + 1 < len(lines) else None
        topics.append({"rank": int(m.group(1)), "line": i, "name": name, "words": words, "why": w.group(1) if w else ""})
        if len(topics) >= TOPICS_MAX:
            break
    topics.sort(key=lambda t: (t["rank"], t["line"]))
    return topics


def matcher(words):
    """cabinet_rules.matcher: a word of Latin letters and digits must stand on its own, a Thai word is found anywhere"""
    parts = []
    for w in words:
        e = re.escape(w)
        parts.append(rf"(?<![0-9a-z]){e}(?![0-9a-z])" if LATIN_WORD.fullmatch(w) else e)
    return re.compile("|".join(parts) or r"(?!x)x", re.IGNORECASE)


def compile_topics(topics):
    return [(t, matcher(t["words"])) for t in topics]


def judge(title, compiled):
    """(topic, the words of the headline that matched) of the first topic with a word in the headline, or None"""
    for t, rx in compiled:
        m = rx.search(title or "")
        if m:
            return t, m.group(0)
    return None


DATA_ONLY = re.compile(r"[`<>{}\[\]|\*_#~]")  # CC O9: text from Google / Yahoo goes into a file an AI reads


def one_line(s, limit=600):
    """one plain line of data: no markdown or markup marks, no line breaks (CC O9)"""
    return " ".join(DATA_ONLY.sub("", str(s or "")).split())[:limit]


def label(title, compiled):
    """the two header lines for this headline"""
    hit = judge(title, compiled)
    if not hit:
        return [f"{L1}{COLD} · คำที่ตรงในหัวข่าว: ไม่มี", f"{L2}{COLD}"]
    t, word = hit
    name = one_line(t["name"], 200) + ("" if t["why"] else " (เรื่องที่คนใส่เอง)")
    return [f"{L1}{HOT} · อันดับ {t['rank']} {name} · คำที่ตรงในหัวข่าว: {one_line(word, WORD_MAX)}",
            f"{L2}{one_line(t['why']) or BY_PEOPLE}"]


def title_in_file(md):
    m = re.search(r"^- หัวข้อข่าว:[ \t]*(.+)$", md, re.M)
    if m:
        return m.group(1).strip()
    h = re.search(r"^# (.+)$", md, re.M)
    return h.group(1).split(" — ", 1)[-1].strip() if h else ""


def head_end(lines):
    """how many lines at the top are the file's header (CC M1): "# …" titles and blank lines, then one unbroken run of
    "- …" lines · stops at "## ", at the first other line, or at the first line after the run of "- …" lines"""
    n, bullets = 0, False
    for line in lines:
        t = line.rstrip("\r\n")
        if t.startswith("## "):
            break
        if t.startswith("- "):
            bullets = True
        elif bullets or not (t == "" or t.startswith("# ")):
            break
        n += 1
    return n


def put_label(md, two):
    """md with the two lines in its header: under "- แท็ก:", else under the last "- …" header line, else under the
    "# …" title, else at the top · lines of an earlier run are taken out of the header only (never the body) ·
    every line keeps its own line ending, the new lines take the ending of the line above them"""
    lines = md.splitlines(keepends=True)
    end = head_end(lines)
    head = [l for l in lines[:end] if not (l.startswith(L1) or l.startswith(L2))]
    rest = lines[end:]
    first_end = next((l[len(l.rstrip("\r\n")):] for l in lines if l.endswith(("\n", "\r"))), "\n")
    at = next((i for i, l in enumerate(head) if l.startswith("- แท็ก:")), None)
    if at is None:
        bullets = [i for i, l in enumerate(head) if l.startswith("- ")]
        titles = [i for i, l in enumerate(head) if l.startswith("# ")]
        at = bullets[-1] if bullets else titles[0] if titles else None
    if at is None:  # no header at all: the label is the first thing in the file
        nl = first_end
        blank = [nl] if lines and lines[0].strip() else []
        return "".join([two[0] + nl, two[1] + nl] + blank + lines)
    nl = head[at][len(head[at].rstrip("\r\n")):]
    if not nl:  # the line above is the file's last line, with no line ending
        nl = first_end
        head[at] += nl
        new = [two[0] + nl, two[1]]
    else:
        new = [two[0] + nl, two[1] + nl]
    head[at + 1:at + 1] = new
    return "".join(head + rest)



def read_note(root):
    """text of Note "คะแนนเทรนด์" or None (not attached / unreadable: news still go on, with no label)"""
    try:
        notes = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))["notes"]
        path = root / notes[NOTE_NAME]["file"]
    except (OSError, ValueError, KeyError, TypeError):
        print(f"⚠ กล่องนี้ยังไม่ได้แปะ Note \"{NOTE_NAME}\" (ให้โปรแกรมอ่าน): ส่งข่าวต่อโดยไม่ติดป้าย")
        return None
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace") if path.exists() else ""
    except OSError as e:
        print(f"⚠ อ่าน Note \"{NOTE_NAME}\" ไม่ได้ ({type(e).__name__}): ส่งข่าวต่อโดยไม่ติดป้าย")
        return None


def read_values(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def folder_values(folder):
    """values of a piece from ANVIL's _data*.json in this folder (url / title: what the dedupe buckets and the cabinet
    use) · None = none"""
    for f in sorted(folder.glob("_data*.json")):
        d = read_values(f)
        if d and isinstance(d.get("values"), dict) and d["values"]:
            return d["values"]
    return None


def is_meta(f, news_name=None):
    """ANVIL's record of a piece (_data*.json) or a news file's values (<news>.values.json)"""
    return (f.name.startswith("_data") and f.suffix.lower() == ".json") or (
        news_name is not None and f.name == news_name + ".values.json")


def run(root, inp, out):
    """([(file name, first label line or why not labelled)], files in, files written)
    Every file goes on under its own name. Values (url / title) always go on at the top of the port, the place the
    worker reads them (CC M3): a flat news → <news>.values.json · a news in folder X/ → X.values.json.
    A folder holding one news and nothing else but its values is sent flat, like the old 3.2 did."""
    text = read_note(root)
    compiled = None
    if text is not None:
        try:
            compiled = compile_topics(read_topics(text))
            print(f"อ่าน Note \"{NOTE_NAME}\": {len(compiled)} เรื่อง")
        except Exception as e:  # noqa: BLE001 - an odd Note must never stop the news
            print(f"⚠ อ่านเรื่องใน Note \"{NOTE_NAME}\" ไม่ได้ ({type(e).__name__}): ส่งข่าวต่อโดยไม่ติดป้าย")
    src, dst = inp / PORT, out / PORT_OUT
    files = sorted(p for p in src.rglob("*") if p.is_file()) if src.exists() else []
    is_news = lambda f: f.suffix.lower() == ".md" and not f.name.startswith("_")
    news = [f for f in files if is_news(f)]
    top_values = folder_values(src) if len(news) == 1 else None
    tops = {f.relative_to(src).parts[0] for f in files}
    done, written, values_out = [], 0, {}

    flat_dirs = set()  # top folders sent flat: one news and nothing else but its values / ANVIL's records
    for top in tops:
        inside = [g for g in files if len(g.relative_to(src).parts) > 1 and g.relative_to(src).parts[0] == top]
        one = [g for g in inside if is_news(g)]
        if (len(one) == 1 and all(g == one[0] or is_meta(g, one[0].name) for g in inside)
                and one[0].name not in tops and not (src / (one[0].name + ".values.json")).exists()):
            flat_dirs.add(top)
    flat_names = [next(g.name for g in news if g.relative_to(src).parts[0] == t) for t in flat_dirs]
    if len(set(flat_names)) != len(flat_names):  # two folders hold a news of the same name: keep every folder
        flat_dirs = set()
    flat_folder = lambda f: len(f.relative_to(src).parts) > 1 and f.relative_to(src).parts[0] in flat_dirs

    for f in files:
        rel = f.relative_to(src)
        flat = flat_folder(f)
        if is_meta(f) or (flat and f not in news):
            continue  # records and the values of a flattened folder: their values go out below
        if not is_news(f):
            twin = f.with_name(f.name[:-len(".values.json")]) if f.name.endswith(".values.json") else None
            if twin is not None and twin.is_file() and is_news(twin) and read_values(f) is not None:
                continue  # a news's own values: they go out with the news, at the top of the port
            to = dst / rel
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, to)
            written += 1
            continue
        to = dst / (Path(f.name) if flat else rel)
        to.parent.mkdir(parents=True, exist_ok=True)
        side = f.with_name(f.name + ".values.json")
        vals = read_values(side) if side.exists() else None
        if not vals and f.parent != src:
            vals = folder_values(f.parent)
        if not vals:
            vals = top_values
        vals = dict(vals) if vals else None
        if side.exists() and read_values(side) is None:  # values we cannot read: send them on as they came
            shutil.copyfile(side, dst / (Path(side.name) if flat else side.relative_to(src)))
            written += 1
        try:
            raw = f.read_bytes()
            bom = raw.startswith(b"\xef\xbb\xbf")
            md = raw.decode("utf-8-sig")
            title = vals.get("title") if vals and isinstance(vals.get("title"), str) and vals["title"].strip() else ""
            if not title:  # CC O8: the cabinet must see the headline the label was made from
                title = title_in_file(md)
                if title and vals is not None:
                    vals["title"] = title
            two = label(title, compiled) if compiled is not None else NO_NOTE
            to.write_bytes((b"\xef\xbb\xbf" if bom else b"") + put_label(md, two).encode("utf-8"))
            done.append((f.name, two[0][len(L1):]))
        except Exception as e:  # noqa: BLE001 - never lose a news: send it on as it came
            shutil.copyfile(f, to)
            done.append((f.name, f"⚠ ติดป้ายไม่ได้ ({type(e).__name__}) ส่งต่อแบบเดิม"))
        written += 1
        if vals is not None:
            top = f.name if flat or len(rel.parts) == 1 else rel.parts[0]
            if len(rel.parts) > 1 and not flat and (src / (top + ".values.json")).is_file():
                continue  # the folder already came with its own values at the top: copied as it is
            values_out.setdefault(top, vals)
    for top, vals in values_out.items():
        (dst / (top + ".values.json")).write_text(json.dumps(vals, ensure_ascii=False), encoding="utf-8")
        written += 1
    return done, len(files), written


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows console is cp874: '·' and some Thai would crash the print
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    done, n, written = run(Path.cwd(), Path(os.environ.get("ANVIL_IN", "in")), Path(os.environ.get("ANVIL_OUT", "out")))
    for name, what in done:
        print(f"{name}: {what}")
    if not written:  # CC M2: nothing went out = the piece would vanish with the job green: make it red instead
        print(f"ชิ้นงานนี้ไม่มีไฟล์ให้ส่งต่อ (ไฟล์เข้า {n} ไฟล์ ไม่มีข่าว .md หรือไฟล์อื่น): ตรวจท่อที่ต่อเข้ากล่องนี้",
              file=sys.stderr)
        return 1
    if not done:
        print(f"ไม่มีไฟล์ข่าว .md: ส่งไฟล์อื่น {written} ไฟล์ต่อแบบเดิม")
    return 0


if __name__ == "__main__":
    sys.exit(main())
