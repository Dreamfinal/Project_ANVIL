"""🗂 ตู้เอกสาร (phase 7 item 256): the rules of its settings and of its Note, with no database (the compiler checks a
flow with them, cabinet.py works with them).

Owner 3 Dec 2026: "ตั้งชื่อมันว่า "ตู้เอกสาร" … ทางเข้า ใช้เข้ามาค้นเอกสาร ทางออก ใช้ จ่ายเอกสารที่ต้องการออกไป" · "คอนเซปคือ
"ทำก่อน" มันจะทำข่าวติดเทรนก่อน พอทำจนหมด ถึงจะทำข่าวที่ไม่ติดเทรน" · the team: "note จะเรียงลำดับความสำคัญด้วยนะ เช่น 1 ทอง
2 ฟุตบอล 3 ข่าวมันไก่ … ทำทองก่อนจนหมด แล้วค่อยทำฟุตบอล" · "เฝ้า 2 เราจะไม่แตะ ถ้าข่าวส่งไปเฝ้า 2 คือมัน "ต้องทำ" แล้ว" ·
"จังหวะปล่อยข่าวมันหน้าที่คนทำเว็บ หน้าที่เรามีแค่ผลิตข่าว" · picked "ส่งเมื่อเฝ้า 2 ว่าง".

A 📥 กล่องเก็บของ set to this kind (config mode "cabinet", like 📝 โจทย์ทีม / วางคำตอบ are one gate of two kinds):
what comes in waits there; whenever the factory it sends to has fewer than `room` of what it sent not yet started, it
sends the top of its queue through the "ส่งไปโรงงานอื่น" gate its way out goes to. The queue is the Note's order:
every piece whose `field` holds a word of topic 1 (newest first), then topic 2 …, then what matches none.
A piece waiting more than `keep_days` days is thrown away.

The Note, one topic a line ("1 ทอง: ทอง, gold, XAU"): a line that does not start with a number is not read (room
for remarks); the words after ":" are what is looked for, none = the topic's own name.
"""

from __future__ import annotations

import re
from typing import Any

MODE = "cabinet"
ROOM_MAX = 500       # pieces it keeps sent and not started at the other factory
KEEP_DAYS_MAX = 30   # the real factory works on news of the last 7 days (owner: "ok" to throwing away after 7)
TOPICS_MAX = 200
WORDS_MAX = 50       # words of one topic
WORD_MAX = 80        # letters of one word

KEYS = {"mode", "note", "field", "room", "keep_days", "open", "color"}

_LINE = re.compile(r"^\s*(\d{1,4})\s*[.)]?\s*(.*)$")
_SPLIT = re.compile(r"\s*[,，、;]\s*")


def config_problem(cfg: dict[str, Any]) -> str | None:
    """What is wrong with the settings of a cabinet, in Thai; None = right. Nothing is guessed: every setting is
    said in the flow (the editor fills them in when the cabinet is put down)."""
    def whole(v: Any, lo: int, hi: int) -> bool:
        return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
    extra = sorted(set(cfg) - KEYS)
    if extra:
        return f"ตู้เอกสารไม่รู้จักค่า {', '.join(extra)}"
    if not (isinstance(cfg.get("note"), str) and cfg["note"].strip()):
        return "ยังไม่ได้เลือก Note ลำดับ"
    if not (isinstance(cfg.get("field"), str) and cfg["field"].strip()):
        return "ต้องบอกว่าค้นคำในช่องไหนของข่าว (เช่น title = หัวข่าว)"
    if not whole(cfg.get("room"), 1, ROOM_MAX):
        return f"จำนวนข่าวที่ให้โรงงานปลายทางมีรอไว้ ต้องเป็นจำนวนเต็ม 1 ถึง {ROOM_MAX}"
    if not whole(cfg.get("keep_days"), 1, KEEP_DAYS_MAX):
        return f"เก็บข่าวไว้ในตู้ได้ 1 ถึง {KEEP_DAYS_MAX} วัน (จำนวนเต็ม)"
    if not isinstance(cfg.get("open", False), bool):
        return "ช่องออกต้องเป็นเปิดหรือปิด"
    return None


def read_note(text: str) -> tuple[list[dict[str, Any]], list[str]]:
    """The Note's topics in their order, [{rank, name, words}], and what could not be read (Thai lines for the
    screen). The same number twice keeps the order of the lines."""
    topics: list[dict[str, Any]] = []
    problems: list[str] = []
    for i, line in enumerate((text or "").splitlines(), 1):
        m = _LINE.match(line)
        if not m:
            continue
        rest = m.group(2).strip()
        name, _, after = rest.partition(":") if ":" in rest else rest.partition("：")
        name = name.strip()
        if not name:
            problems.append(f"บรรทัด {i}: มีเลขลำดับแต่ไม่มีชื่อเรื่อง")
            continue
        words = [w.strip() for w in _SPLIT.split(after) if w.strip()] if after.strip() else [name]
        words = [w[:WORD_MAX] for w in words[:WORDS_MAX]]
        topics.append({"rank": int(m.group(1)), "line": i, "name": name[:WORD_MAX], "words": words})
        if len(topics) >= TOPICS_MAX:
            problems.append(f"อ่านแค่ {TOPICS_MAX} เรื่องแรก")
            break
    topics.sort(key=lambda t: (t["rank"], t["line"]))
    return [{"rank": t["rank"], "name": t["name"], "words": t["words"]} for t in topics], problems


def matcher(words: list[str]) -> re.Pattern[str]:
    """Any of these words in a text, letter case not counted. A word of Latin letters and digits only must stand on
    its own ("gold" is not found in "golden"); a Thai word is found anywhere (Thai has no spaces between words)."""
    parts = []
    for w in words:
        e = re.escape(w)
        parts.append(rf"(?<![0-9a-z]){e}(?![0-9a-z])" if re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z .&'\-]*", w) else e)
    return re.compile("|".join(parts) or r"(?!x)x", re.IGNORECASE)


def rank_of(text: str, compiled: list[tuple[int, re.Pattern[str]]]) -> int | None:
    """The place in the queue of a piece whose field reads text: the first topic (in the Note's order) with a word
    in it; None = none."""
    for i, rx in compiled:
        if rx.search(text or ""):
            return i
    return None
