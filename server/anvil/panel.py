"""Agent control panel (phase 4): the panel format, checking it, and building "AGENTS.md ที่ใช้จริง".

A panel is kept apart from the flow as two blobs (by sha256):
    controls  {"schema": "anvil-panel/1", "controls": [...]}            changes rarely, can be large
    values    {"schema": "anvil-panel-values/1", "values": {id: v},    changes often, small
               "presets": [{"name", "values"}], "preset": name|null}

The original AGENTS.md is never changed. ANVIL builds the version the agent gets from the original and
the values (no AI involved, the same values always give the same text). Random controls (chance /
weighted) leave a slot that the worker fills on every job.

Standard library only: the worker imports roll() from here.
"""

from __future__ import annotations

import bisect
import json
import random
import re
from typing import Any

SCHEMA = "anvil-panel/1"
VALUES_SCHEMA = "anvil-panel-values/1"
TYPES = ("switch", "steps", "number", "chance", "weighted", "select", "multi", "text")
RANDOM_TYPES = ("chance", "weighted")
MAX_CONTROLS = 50_000
MAX_BYTES = 20 * 1024 * 1024
END_HEADING = "ค่าที่ตั้งจากแผงควบคุม"
VALUE_MARK = "{ค่า}"  # where a number / text control puts its value in its text
SLOT = re.compile(r"⟦สุ่ม:(\d+)⟧")  # a random control's place in the built text, filled per job
HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
DEFAULT_GROUP = "ทั่วไป"


class PanelError(ValueError):
    """The panel file as a whole cannot be used (not a panel, too big)."""


# --------------------------------------------------------------------------- checking

def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


def _str(v: Any) -> bool:
    return isinstance(v, str)


def _options(c: dict[str, Any], weights: bool = False) -> str | None:
    opts = c.get("options")
    if not isinstance(opts, list) or len(opts) < 2:
        return "ต้องมีตัวเลือกอย่างน้อย 2 แบบ"
    labels = []
    for o in opts:
        if not isinstance(o, dict) or not _str(o.get("label")) or not o["label"].strip() or not _str(o.get("text", "")):
            return "ตัวเลือกทุกแบบต้องมีป้าย (label) และข้อความ (text)"
        if weights and not (_num(o.get("weight", 1)) and o.get("weight", 1) >= 0):
            return f"น้ำหนักของ {o['label']} ต้องเป็นตัวเลขตั้งแต่ 0"
        labels.append(o["label"])
    if len(set(labels)) != len(labels):
        return "ป้ายของตัวเลือกซ้ำกัน"
    return None


def check_control(c: Any) -> str | None:
    """Why this control cannot be used, or None. (Its type is known; unknown types are not errors.)"""
    if not isinstance(c, dict):
        return "ไม่ใช่ปุ่ม"
    if not _str(c.get("name")) or not c["name"].strip():
        return "ไม่มีชื่อ"
    place = c.get("place") or {}
    if not isinstance(place, dict) or len([k for k in ("replace", "under") if place.get(k) is not None]) > 1:
        return "ตำแหน่งต้องเป็นแบบเดียว: replace (แทนข้อความ) หรือ under (ใต้หัวข้อ) หรือไม่ใส่ (ท้ายไฟล์)"
    if place.get("replace") is not None and (not _str(place["replace"]) or not place["replace"].strip()):
        return "ข้อความที่จะแทน (replace) ว่างอยู่"
    if place.get("under") is not None and (not _str(place["under"]) or not place["under"].strip()):
        return "ชื่อหัวข้อ (under) ว่างอยู่"
    t, d = c["type"], c.get("default")
    if t == "switch":
        if not (isinstance(c.get("off"), dict) and isinstance(c.get("on"), dict)
                and _str(c["off"].get("text", "")) and _str(c["on"].get("text", ""))):
            return "สวิตช์ต้องมีข้อความของฝั่งปิด (off) และฝั่งเปิด (on)"
        if not isinstance(d, bool):
            return "ค่าเริ่มต้นของสวิตช์ต้องเป็น true / false"
    elif t in ("steps", "select"):
        bad = _options(c)
        if bad:
            return bad
        if d not in [o["label"] for o in c["options"]]:
            return "ค่าเริ่มต้นต้องเป็นป้ายของตัวเลือกใดตัวเลือกหนึ่ง"
    elif t == "number":
        lo, hi = c.get("min"), c.get("max")
        if not (_num(lo) and _num(hi) and lo <= hi):
            return "ต้องมี min และ max เป็นตัวเลข (min ไม่เกิน max)"
        if not (_num(d) and lo <= d <= hi):
            return f"ค่าเริ่มต้นต้องอยู่ระหว่าง {lo}–{hi}"
        if c.get("step") is not None and not (_num(c["step"]) and c["step"] > 0):
            return "ขั้น (step) ต้องเป็นตัวเลขมากกว่า 0"
        if not _str(c.get("text")) or VALUE_MARK not in c["text"]:
            return f"ข้อความต้องมีช่อง {VALUE_MARK} ไว้ใส่ตัวเลข"
    elif t == "chance":
        if not (isinstance(c.get("hit"), dict) and isinstance(c.get("miss"), dict)
                and _str(c["hit"].get("text", "")) and _str(c["miss"].get("text", ""))):
            return "ปุ่มสุ่มต้องมีข้อความของตอนติด (hit) และไม่ติด (miss ว่างได้)"
        if not (_num(d) and 0 <= d <= 100):
            return "โอกาสติด (ค่าเริ่มต้น) ต้องเป็น 0–100"
    elif t == "weighted":
        bad = _options(c, weights=True)
        if bad:
            return bad
        if d is not None and not (isinstance(d, dict) and all(_num(w) and w >= 0 for w in d.values())):
            return "ค่าเริ่มต้นต้องเป็นน้ำหนักของแต่ละแบบ"
    elif t == "multi":
        bad = _options(c)
        if bad:
            return bad
        labels = [o["label"] for o in c["options"]]
        if not (isinstance(d, list) and all(x in labels for x in d)):
            return "ค่าเริ่มต้นต้องเป็นรายการป้ายของตัวเลือก"
    elif t == "text":
        if not _str(c.get("text")) or VALUE_MARK not in c["text"]:
            return f"ข้อความต้องมีช่อง {VALUE_MARK} ไว้ใส่สิ่งที่พิมพ์"
        if not _str(d):
            return "ค่าเริ่มต้นต้องเป็นข้อความ"
    return None


def check_panel(doc: Any, size: int | None = None) -> dict[str, Any]:
    """Check a controls file. Bad controls are listed (and left out when building); controls of a type
    ANVIL does not have yet go to "unsupported"; only a file that is not a panel at all raises."""
    if size is not None and size > MAX_BYTES:
        raise PanelError(f"แผงใหญ่ {size / 1024 / 1024:.1f} MB เกินเพดาน {MAX_BYTES // 1024 // 1024} MB ต่อกล่อง")
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or not isinstance(doc.get("controls"), list):
        raise PanelError(f"ไม่ใช่ไฟล์แผงควบคุม ({SCHEMA})")
    controls = doc["controls"]
    if len(controls) > MAX_CONTROLS:
        raise PanelError(f"แผงมี {len(controls):,} ปุ่ม เกินเพดาน {MAX_CONTROLS:,} ปุ่มต่อกล่อง")
    seen: set[str] = set()
    problems: dict[str, str] = {}
    unsupported: list[dict[str, Any]] = []
    usable: list[dict[str, Any]] = []
    for i, c in enumerate(controls):
        cid = c.get("id") if isinstance(c, dict) else None
        if not _str(cid) or not cid.strip() or len(cid) > 200:
            problems[f"#{i + 1}"] = "ไม่มีรหัสปุ่ม (id)"
            continue
        if cid in seen:
            problems[cid] = "รหัสปุ่ม (id) ซ้ำ"
            continue
        seen.add(cid)
        if c.get("type") not in TYPES:
            unsupported.append({"id": cid, "name": c.get("name"), "type": c.get("type")})
            continue
        bad = check_control(c)
        if bad:
            problems[cid] = bad
        else:
            usable.append(c)
    return {"count": len(controls), "usable": len(usable), "problems": problems, "unsupported": unsupported,
            "_usable": usable}


def default_value(c: dict[str, Any]) -> Any:
    if c["type"] == "weighted":
        return c.get("default") or {o["label"]: o.get("weight", 1) for o in c["options"]}
    return c.get("default")


def clean_value(c: dict[str, Any], v: Any) -> tuple[Any, bool]:
    """(the value to use, whether the given one was usable). A missing or bad value = the default."""
    if v is None:
        return default_value(c), True
    t = c["type"]
    ok = False
    if t == "switch":
        ok = isinstance(v, bool)
    elif t in ("steps", "select"):
        ok = v in [o["label"] for o in c["options"]]
    elif t == "number":
        ok = _num(v) and c["min"] <= v <= c["max"]
    elif t == "chance":
        ok = _num(v) and 0 <= v <= 100
    elif t == "weighted":
        labels = {o["label"] for o in c["options"]}
        ok = isinstance(v, dict) and set(v) <= labels and all(_num(w) and w >= 0 for w in v.values())
        if ok:
            v = {lab: v.get(lab, 0) for lab in (o["label"] for o in c["options"])}
    elif t == "multi":
        labels = [o["label"] for o in c["options"]]
        ok = isinstance(v, list) and all(x in labels for x in v)
        if ok:
            v = [lab for lab in labels if lab in v]  # the order of the options, not of the clicks
    elif t == "text":
        ok = _str(v) and len(v) <= 10_000
    return (v, True) if ok else (default_value(c), False)


# --------------------------------------------------------------------------- building

def _fmt_number(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def control_text(c: dict[str, Any], v: Any) -> str | None:
    """The text a non-random control adds for value v ("" = nothing; None = keep the original, for an
    empty text field that replaces a snippet)."""
    t = c["type"]
    if t == "switch":
        return c["on" if v else "off"].get("text", "")
    if t in ("steps", "select"):
        return next(o.get("text", "") for o in c["options"] if o["label"] == v)
    if t == "number":
        return c["text"].replace(VALUE_MARK, _fmt_number(v))
    if t == "multi":
        return "\n".join(o.get("text", "") for o in c["options"] if o["label"] in v and o.get("text"))
    if t == "text":
        return c["text"].replace(VALUE_MARK, v) if v.strip() else None
    raise ValueError(t)


def _sections(text: str) -> dict[str, int]:
    """Heading text → character offset where new lines go: the end of that heading's own text (before the
    next heading of any level, so before its sub-headings, and before blank lines)."""
    lines = text.split("\n")
    starts, pos = [], 0
    for ln in lines:
        starts.append(pos)
        pos += len(ln) + 1
    heads = [(i, len(m.group(1)), m.group(2).strip()) for i, ln in enumerate(lines) if (m := HEADING.match(ln))]
    out: dict[str, int] = {}
    for k, (i, _level, title) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        last = end - 1
        while last > i and not lines[last].strip():
            last -= 1
        # the start of the line after the section's last non-blank line (the text always ends with \n)
        out.setdefault(title.lstrip("#").strip(), min(starts[last] + len(lines[last]) + 1, len(text)))
    return out


def build(original: str, controls_doc: dict[str, Any], values_doc: dict[str, Any] | None = None,
          checked: dict[str, Any] | None = None) -> dict[str, Any]:
    """AGENTS.md ที่ใช้จริง: the original plus the panel values.

    Returns text (random controls left as ⟦สุ่ม:n⟧ lines), slots (what the worker rolls for each),
    marks (line ranges [from, to], 1-based, that came from the panel), problems {control id: why it is not
    used}, and the values actually used. checked = check_panel(controls_doc) done before (controls change
    rarely, values often)."""
    report = dict(checked if checked is not None else check_panel(controls_doc))
    controls = report.pop("_usable")
    problems = dict(report["problems"])
    given = (values_doc or {}).get("values") or {}
    text = original.replace("\r\n", "\n").replace("\r", "\n")
    if text and not text.endswith("\n"):
        text += "\n"
    sections = _sections(text)
    # where each whole line starts: a snippet that is a whole line is matched as that line first, so
    # "ปุ่ม 1" does not land inside "ปุ่ม 10" (and lookups stay fast with thousands of controls)
    line_at: dict[str, list[int]] = {}
    off = 0
    for ln in text.split("\n"):
        line_at.setdefault(ln, []).append(off)
        off += len(ln) + 1
    taken_s: list[int] = []  # replaced spans, sorted by start (never overlap)
    taken_e: list[int] = []

    def free(s: int, e: int) -> bool:
        k = bisect.bisect_right(taken_s, s)
        return not ((k > 0 and taken_e[k - 1] > s) or (k < len(taken_s) and taken_s[k] < e))

    def locate(snip: str) -> int:
        for at in line_at.get(snip, ()) if "\n" not in snip else ():
            if free(at, at + len(snip)):
                return at
        at = text.find(snip)
        while at >= 0 and not free(at, at + len(snip)):
            at = text.find(snip, at + 1)  # this place was already replaced by another control: try the next one
        return at

    replaces: list[tuple[int, int, str, str]] = []  # (start, end, new text, control id)
    inserts: list[tuple[int, int, str, str]] = []   # (offset, order, new lines, control id)
    end_lines: dict[str, list[tuple[str, str]]] = {}  # group → [(line, control id)]
    slots: list[dict[str, Any]] = []
    used: dict[str, Any] = {}
    for order, c in enumerate(controls):
        v, ok = clean_value(c, given.get(c["id"]))
        if not ok:
            problems[c["id"]] = "ค่าที่ตั้งไว้ใช้ไม่ได้ ใช้ค่าเริ่มต้นแทน"
        used[c["id"]] = v
        if c["type"] in RANDOM_TYPES:
            slots.append({"control": c["id"], "name": c["name"], "type": c["type"], **(
                {"chance": v, "hit": c["hit"].get("text", ""), "miss": c["miss"].get("text", "")} if c["type"] == "chance"
                else {"options": [{"label": o["label"], "text": o.get("text", ""), "weight": v.get(o["label"], 0)}
                                  for o in c["options"]]})})
            new = f"⟦สุ่ม:{len(slots) - 1}⟧"
        else:
            new = control_text(c, v)
        place = c.get("place") or {}
        if place.get("replace") is not None:
            if new is None:
                continue  # an empty text field leaves the original as it is
            snip = place["replace"].replace("\r\n", "\n")
            at = locate(snip)
            if at < 0:
                problems[c["id"]] = "หาข้อความเดิมไม่เจอในต้นฉบับ"
                continue
            k = bisect.bisect_left(taken_s, at)
            taken_s.insert(k, at)
            taken_e.insert(k, at + len(snip))
            replaces.append((at, at + len(snip), new, c["id"]))
        elif new:  # under a heading, or the end section; nothing to add for an empty text
            lines = "\n".join(f"- {ln}" if not ln.startswith(("- ", "* ")) else ln for ln in new.split("\n") if ln.strip())
            if not lines:
                continue
            if place.get("under") is not None:
                key = place["under"].lstrip("#").strip()
                if key not in sections:
                    problems[c["id"]] = f"หาหัวข้อ \"{key}\" ไม่เจอในต้นฉบับ"
                    continue
                inserts.append((sections[key], order, lines + "\n", c["id"]))
            else:
                end_lines.setdefault(c.get("group") or DEFAULT_GROUP, []).append((lines, c["id"]))

    # put the pieces together in one pass over the original
    edits = sorted([(s, 0, e, new, cid) for s, e, new, cid in replaces] +
                   [(at, 1, at, new, cid) for at, _, new, cid in sorted(inserts, key=lambda x: (x[0], x[1]))],
                   key=lambda x: (x[0], x[1]))
    parts: list[tuple[str, str | None]] = []  # (text, control id or None for the original)
    pos = 0
    for s, kind, e, new, cid in edits:
        if s < pos:  # an insertion point inside a replaced snippet (replacements never overlap): after it
            s = e = pos
        parts.append((text[pos:s], None))
        parts.append((new, cid))
        pos = max(pos, e)
    parts.append((text[pos:], None))
    if end_lines:
        tail = [] if text.endswith("\n\n") or not text else ["\n"]
        parts.append(("".join(tail) + f"# {END_HEADING}\n", "_end"))
        for group, items in end_lines.items():
            parts.append((f"\n## {group}\n", "_end"))
            for lines, cid in items:
                parts.append((lines + "\n", cid))

    out = "".join(p for p, _ in parts)
    marks: list[list[int]] = []
    line = 1
    for p, cid in parts:
        n = p.count("\n")
        if cid is not None and p.strip():
            first = line + (1 if p.startswith("\n") else 0)
            last = line + n - (1 if p.endswith("\n") else 0)
            if marks and marks[-1][1] >= first - 1:
                marks[-1][1] = max(marks[-1][1], last)
            else:
                marks.append([first, max(first, last)])
        line += n
    return {"text": out, "slots": slots, "marks": marks, "problems": problems,
            "unsupported": report["unsupported"], "count": report["count"], "usable": report["usable"],
            "values": used, "chars": len(out)}


# --------------------------------------------------------------------------- every job (worker)

def roll(built: dict[str, Any], rng: random.Random | None = None) -> tuple[str, dict[str, str]]:
    """Fill the random slots of a built AGENTS.md for one job: (text, {control id: result}).
    A slot whose result has no text is removed with its line, so the agent only sees what it must do."""
    rng = rng or random.SystemRandom()
    results: dict[str, str] = {}
    texts: list[str] = []
    for s in built.get("slots") or []:
        if s["type"] == "chance":
            hit = rng.random() * 100 < float(s["chance"])
            results[s["control"]] = "ติด" if hit else "ไม่ติด"
            texts.append(s["hit"] if hit else s["miss"])
        else:
            opts = [o for o in s["options"] if o["weight"] > 0] or s["options"]
            pick = rng.choices(opts, weights=[o["weight"] for o in opts] if any(o["weight"] for o in opts) else None)[0]
            results[s["control"]] = pick["label"]
            texts.append(pick["text"])

    def fill(m: re.Match) -> str:
        return texts[int(m.group(1))]

    lines = []
    for ln in built["text"].split("\n"):
        if SLOT.search(ln):
            ln = SLOT.sub(fill, ln)
            if not ln.strip(" -*"):
                continue  # nothing to say for this result
        lines.append(ln)
    return "\n".join(lines), results


def loads(data: bytes) -> Any:
    return json.loads(data.decode("utf-8"))
