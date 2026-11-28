"""Agent control panel (phase 4): the panel format, checking it, and building "AGENTS.md ที่ใช้จริง".

A panel is kept apart from the flow as two blobs (by sha256):
    controls  {"schema": "anvil-panel/1", "controls": [...],          changes rarely, can be large
               "group_order": [group, ...], "clashes": [rule, ...]}
    values    {"schema": "anvil-panel-values/1", "values": {id: v},    changes often, small
               "presets": [{"name", "values"}], "preset": name|null,
               "off": [control id, ...], "paused": [group, ...]}

A group is what the panel screen calls a skill (สกิล). Clash rules (phase 7 item 204) name two controls and the
values of each that give opposite instructions; the build says which rules hold now (check_clashes).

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
import threading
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


MAX_EXAMPLE = 2000  # characters per example: a short sample, it goes into AGENTS.md with the value


def _examples_bad(c: dict[str, Any]) -> str | None:
    """Examples (what the work looks like with each value, owner's design 8 Nov 2026) are optional: on / off /
    hit / miss / every option may carry "example"; a number control has "examples": [{"at": n, "text"}]; a
    text control has "example"."""
    holders = [c.get(k) for k in ("on", "off", "hit", "miss") if isinstance(c.get(k), dict)]
    holders += [o for o in c.get("options") or [] if isinstance(o, dict)]
    for h in holders + [c]:
        ex = h.get("example")
        if ex is not None and (not _str(ex) or len(ex) > MAX_EXAMPLE):
            return f"ตัวอย่างต้องเป็นข้อความไม่เกิน {MAX_EXAMPLE:,} ตัวอักษร"
    exs = c.get("examples")
    if exs is not None:
        if not isinstance(exs, list) or not all(isinstance(e, dict) and _num(e.get("at")) and _str(e.get("text"))
                                                and len(e["text"]) <= MAX_EXAMPLE for e in exs):
            return "ตัวอย่างของปุ่มตัวเลขต้องเป็นรายการ {at: ตัวเลข, text: ข้อความ}"
    return None


def check_control(c: Any) -> str | None:
    """Why this control cannot be used, or None. (Its type is known; unknown types are not errors.)"""
    if not isinstance(c, dict):
        return "ไม่ใช่ปุ่ม"
    if not _str(c.get("name")) or not c["name"].strip():
        return "ไม่มีชื่อ"
    bad = _examples_bad(c)
    if bad:
        return bad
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
    rules, clash_problems = check_clashes(doc.get("clashes"), usable)
    return {"count": len(controls), "usable": len(usable), "problems": problems, "unsupported": unsupported,
            "clash_problems": clash_problems, "_usable": usable, "_clashes": rules}


CLASH_TYPES = ("switch", "steps", "select", "multi")  # controls with fixed values a rule can name
CLASH_KEYS = {"id", "a", "b", "why"}
MAX_CLASHES = 500
MAX_WHY = 300


def check_clashes(raw: Any, usable: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """The panel's clash rules (phase 7 item 204, owner 28 Nov 2026: "สกิลไหนให้คำสั่งตรงข้ามกัน ต้องขึ้นแดงทั้งสองแถว").
    A rule: {"id", "a": {"control", "values": [...]}, "b": {...}, "why"}: while control a has one of its values and
    control b one of its values, the two give opposite instructions. A rule that cannot be checked is left out and
    listed with why ({"กฎ <id>": why}), like a control that cannot be used; nothing is guessed (a value not among the
    control's own values, a control that does not exist, keys the format does not have)."""
    if raw is None:
        return [], {}
    if not isinstance(raw, list):
        return [], {"กฎขัดกัน": "clashes ต้องเป็นรายการ"}
    if len(raw) > MAX_CLASHES:
        return [], {"กฎขัดกัน": f"มีกฎ {len(raw):,} ข้อ เกินเพดาน {MAX_CLASHES:,} ข้อต่อกล่อง"}
    by_id = {c["id"]: c for c in usable}
    rules: list[dict[str, Any]] = []
    problems: dict[str, str] = {}
    seen: set[str] = set()

    def side(s: Any) -> str | None:
        if not isinstance(s, dict) or set(s) != {"control", "values"}:
            return "แต่ละฝั่งต้องมี control กับ values เท่านั้น"
        c = by_id.get(s["control"]) if _str(s["control"]) else None
        if c is None:
            return f"ไม่มีปุ่ม {s['control']} บนแผง (หรือปุ่มนั้นใช้ไม่ได้)"
        if c["type"] not in CLASH_TYPES:
            return f"ปุ่ม {c['name']} เป็นชนิดที่ตั้งกฎขัดกันไม่ได้ (ได้เฉพาะ สวิตช์ ระดับเป็นขั้น เลือก 1 แบบ เลือกได้หลายอย่าง)"
        vs = s["values"]
        if not isinstance(vs, list) or not vs:
            return f"ต้องบอกค่าของปุ่ม {c['name']} ที่ขัดกันอย่างน้อย 1 ค่า"
        allowed: list[Any] = [True, False] if c["type"] == "switch" else [o["label"] for o in c["options"]]
        for v in vs:
            # True == 1 in Python: a switch takes only true / false, a list of labels only its own labels
            if not any(type(v) is type(a) and v == a for a in allowed):
                return f"ปุ่ม {c['name']} ไม่มีค่า {json.dumps(v, ensure_ascii=False)}"
        return None

    for k, r in enumerate(raw):
        rid = r.get("id") if isinstance(r, dict) else None
        key = f"กฎ {rid}" if _str(rid) and rid.strip() else f"กฎข้อ {k + 1}"
        if not isinstance(r, dict) or set(r) != CLASH_KEYS:
            problems[key] = "กฎต้องมี id, a, b, why เท่านั้น"
            continue
        if not (_str(rid) and rid.strip() and len(rid) <= 200):
            problems[key] = "กฎไม่มีรหัส (id)"
            continue
        if rid in seen:
            problems[key] = "รหัสกฎซ้ำ"
            continue
        seen.add(rid)
        if not (_str(r["why"]) and r["why"].strip() and len(r["why"]) <= MAX_WHY):
            problems[key] = f"ต้องบอกเหตุผลว่าขัดกันอย่างไร (ไม่เกิน {MAX_WHY} ตัวอักษร)"
            continue
        bad = side(r["a"]) or side(r["b"])
        if bad is None and r["a"]["control"] == r["b"]["control"]:
            bad = "กฎต้องเป็นปุ่มสองปุ่มที่ต่างกัน"
        if bad:
            problems[key] = bad
            continue
        rules.append(r)
    return rules, problems


def _clash_side_on(c: dict[str, Any], v: Any, values: list[Any]) -> bool:
    if c["type"] == "multi":
        return isinstance(v, list) and any(x in values for x in v)
    return any(type(v) is type(x) and v == x for x in values)


def order_groups(doc: Any) -> Any:
    """The controls file with its controls sorted by the box's group order (owner 10 Nov 2026: "เรียงลำดับความสำคัญได้"):
    "group_order" lists group names, top = most important; groups it does not list follow in the order they first
    appear. Controls keep their order inside a group. The end section of AGENTS.md follows this order."""
    if not (isinstance(doc, dict) and isinstance(doc.get("controls"), list) and isinstance(doc.get("group_order"), list)):
        return doc
    rank = {g: k for k, g in enumerate(x for x in doc["group_order"] if isinstance(x, str))}
    first: dict[str, int] = {}
    for c in doc["controls"]:
        if isinstance(c, dict):
            first.setdefault(c.get("group") or DEFAULT_GROUP, len(first))
    def key(c: Any) -> tuple[int, int]:
        g = (c.get("group") if isinstance(c, dict) else None) or DEFAULT_GROUP
        return (rank[g], 0) if g in rank else (len(rank), first.get(g, 0))
    return {**doc, "controls": sorted(doc["controls"], key=key)}


def off_ids(values_doc: Any) -> set[str]:
    """Controls switched off on the card (owner 10 Nov 2026: "ทุกเมนู ควรมีเปิดปิดด้วยนะ"): their value is kept,
    but they add nothing (a replacing control leaves the original text, a random one is not rolled)."""
    off = (values_doc or {}).get("off") if isinstance(values_doc, dict) else None
    return {x for x in off if isinstance(x, str)} if isinstance(off, list) else set()


def paused_groups(values_doc: Any) -> set[str]:
    """Skills (groups) paused on the panel screen (phase 7 item 204): every control of the group adds nothing, as if
    switched off on its card, and each keeps its value and its own on/off for when the skill is used again. Read the
    same way as off_ids (the values file is checked by the screen that writes it)."""
    p = (values_doc or {}).get("paused") if isinstance(values_doc, dict) else None
    return {x for x in p if isinstance(x, str)} if isinstance(p, list) else set()


PRIORITY_LINE = "หมวดด้านล่างเรียงตามความสำคัญ ถ้าค่าในหมวดต่างๆ ขัดกัน ให้ถือหมวดที่อยู่ข้างบนเป็นหลัก\n"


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


EXAMPLE_HEAD = "ตัวอย่างผลที่ต้องการ (เรื่องสมมติ ใช้ดูรูปแบบเท่านั้น ห้ามนำข้อเท็จจริงในตัวอย่างไปใช้):"


def control_example(c: dict[str, Any], v: Any) -> str:
    """The example of the value in use ("" = none). A number control uses the example nearest its value."""
    t = c["type"]
    if t == "switch":
        return c["on" if v else "off"].get("example") or ""
    if t in ("steps", "select"):
        return next((o.get("example") or "" for o in c["options"] if o["label"] == v), "")
    if t == "number":
        exs = [e for e in c.get("examples") or [] if isinstance(e, dict) and _num(e.get("at")) and (e.get("text") or "").strip()]
        return min(exs, key=lambda e: abs(e["at"] - v))["text"] if exs else ""
    if t == "multi":
        return "\n".join(o["example"] for o in c["options"] if o["label"] in v and o.get("example"))
    if t == "text":
        return (c.get("example") or "") if v.strip() else ""
    return ""


def example_block(ex: str, indent: str = "") -> str:
    """An example as Agent text: a heading line, then the example quoted ("> "), so its lines never read as
    headings of AGENTS.md (the read receipt lists the headings)."""
    lines = [ln.rstrip() for ln in ex.replace("\r\n", "\n").strip().split("\n")]
    return "\n".join([indent + EXAMPLE_HEAD] + [f"{indent}> {ln}" if ln else f"{indent}>" for ln in lines])


def with_example(text: str, ex: str, indent: str = "") -> str:
    """A value's text followed by its example (for random slots and placed text)."""
    if not ex.strip():
        return text
    return f"{text}\n{example_block(ex, indent)}" if text.strip() else example_block(ex, indent)


def inline_example(text: str, ex: str) -> str:
    """For a snippet inside a line: the example on the same line, its lines joined."""
    if not ex.strip():
        return text
    one = " / ".join(ln.strip() for ln in ex.strip().split("\n") if ln.strip())
    return f"{text} ({EXAMPLE_HEAD} {one})".strip()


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


class Builder:
    """build() for one original + one controls file, kept between calls: where every control goes is
    worked out once, and each control's text is only made again when its value changed. The panel screen
    asks again after every turn of a knob, so a 20,000-control panel answers in a fraction of the time."""

    def __init__(self, original: str, controls_doc: dict[str, Any], checked: dict[str, Any] | None = None):
        if checked is None:
            controls_doc = order_groups(controls_doc)
        report = dict(checked if checked is not None else check_panel(controls_doc))
        self.controls = report.pop("_usable")
        self.clashes = report.pop("_clashes", [])
        self.report = report
        text = original.replace("\r\n", "\n").replace("\r", "\n")
        if text and not text.endswith("\n"):
            text += "\n"
        self.text = text
        sections = _sections(text)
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
            # a snippet that is a whole line is matched as that line first, so "ปุ่ม 1" does not land
            # inside "ปุ่ม 10"; a place already replaced by another control is skipped
            for at in line_at.get(snip, ()) if "\n" not in snip else ():
                if free(at, at + len(snip)):
                    return at
            at = text.find(snip)
            while at >= 0 and not free(at, at + len(snip)):
                at = text.find(snip, at + 1)
            return at

        self.places: list[tuple] = []  # per usable control: ("r", start, end) / ("u", offset) / ("e", group) / ("x", why)
        for c in self.controls:
            place = c.get("place") or {}
            if place.get("replace") is not None:
                snip = place["replace"].replace("\r\n", "\n")
                at = locate(snip)
                if at < 0:
                    self.places.append(("x", "หาข้อความเดิมไม่เจอในต้นฉบับ"))
                    continue
                k = bisect.bisect_left(taken_s, at)
                taken_s.insert(k, at)
                taken_e.insert(k, at + len(snip))
                self.places.append(("r", at, at + len(snip)))
            elif place.get("under") is not None:
                key = place["under"].lstrip("#").strip()
                self.places.append(("u", sections[key]) if key in sections else ("x", f"หาหัวข้อ \"{key}\" ไม่เจอในต้นฉบับ"))
            else:
                self.places.append(("e", c.get("group") or DEFAULT_GROUP))
        self._lay_out()
        n = len(self.controls)
        self._last: list[Any] = [_MISSING] * n  # the value last given, per control
        self._used: list[Any] = [None] * n      # the value used
        self._bad: set[int] = set()             # controls whose given value could not be used
        self._lock = threading.Lock()           # one Builder is shared by the server's request threads

    def _lay_out(self) -> None:
        """The finished text as a fixed row of pieces: original text between the controls, one piece per
        placed control, then the end section (its heading, a heading per group, the group's controls).
        Places never change, so a build only swaps the pieces of controls whose value changed."""
        text = self.text
        pieces: list[str] = []
        owner: list[str | None] = []  # control id (or "_end") for text from the panel, None for the original
        self._piece: dict[int, int] = {}  # control index → its piece
        self._orig: dict[int, str] = {}   # control index → the snippet it replaces
        self._eol: dict[int, bool] = {}   # control index → its snippet ends a line (an example can go below it)
        reps = [(p[1], 0, p[2], i) for i, p in enumerate(self.places) if p[0] == "r"]
        ins = sorted(((p[1], i) for i, p in enumerate(self.places) if p[0] == "u"))
        edits = sorted(reps + [(at, 1, at, i) for at, i in ins], key=lambda x: (x[0], x[1]))
        pos = 0
        for s, _kind, e, i in edits:
            if s < pos:  # an insertion point inside a replaced snippet (replacements never overlap): after it
                s = e = pos
            pieces.append(text[pos:s])
            owner.append(None)
            self._piece[i] = len(pieces)
            if self.places[i][0] == "r":
                self._orig[i] = text[s:e]
                self._eol[i] = e >= len(text) or text[e] == "\n"
            pieces.append("")
            owner.append(self.controls[i]["id"])
            pos = max(pos, e)
        pieces.append(text[pos:])
        owner.append(None)
        groups: dict[str, list[int]] = {}
        for i, p in enumerate(self.places):
            if p[0] == "e":
                groups.setdefault(p[1], []).append(i)
        self._end_head = self._groups = None
        if groups:  # shown only while one of its controls adds text
            self._end_head = (len(pieces), ("" if text.endswith("\n\n") or not text else "\n") + f"# {END_HEADING}\n")
            pieces.append("")
            owner.append("_end")
            self._groups = []
            for g, idx in groups.items():
                head = len(pieces)
                pieces.append("")
                owner.append("_end")
                for i in idx:
                    self._piece[i] = len(pieces)
                    pieces.append("")
                    owner.append(self.controls[i]["id"])
                self._groups.append((head, f"\n## {g}\n", [self._piece[i] for i in idx]))
        self._pieces, self._owner = pieces, owner
        # random controls: numbered in control order, the number fixed in their piece
        self._slot_no: dict[int, int] = {}
        for i, c in enumerate(self.controls):
            if c["type"] in RANDOM_TYPES and self.places[i][0] != "x":
                k = self._slot_no[i] = len(self._slot_no)
                mark = f"⟦สุ่ม:{k}⟧"
                pieces[self._piece[i]] = mark if self.places[i][0] == "r" else f"- {mark}\n"
        self._slots: list[Any] = [None] * len(self._slot_no)
        self._x = {i for i, p in enumerate(self.places) if p[0] == "x"}  # no place for these in the original

    def _set(self, i: int, given: Any, off: bool = False) -> None:
        c = self.controls[i]
        v, ok = clean_value(c, given)
        self._used[i] = v
        (self._bad.discard if ok else self._bad.add)(i)
        place = self.places[i]
        if place[0] == "x":
            return
        p = self._piece[i]
        if off:  # switched off on its card: nothing from this control (a replaced snippet stays as in the original)
            if place[0] == "r":
                self._pieces[p], self._owner[p] = self._orig[i], None
            else:
                self._pieces[p] = ""
            if i in self._slot_no:  # its mark is gone; the slot stays (numbers are fixed) and says nothing
                self._slots[self._slot_no[i]] = {"control": c["id"], "name": c["name"], "type": "chance", "chance": 0,
                                                 "hit": "", "miss": "", "off": True}
            return
        if i in self._slot_no:  # a slot the worker fills on every job (each result with its example)
            k = self._slot_no[i]
            mark = f"⟦สุ่ม:{k}⟧"
            self._pieces[p] = mark if place[0] == "r" else f"- {mark}\n"
            self._owner[p] = c["id"]
            ind = "" if place[0] == "r" else "  "
            inline = place[0] == "r" and not self._eol.get(i, True)
            wx = lambda h: (inline_example if inline else lambda t, e: with_example(t, e, ind))(  # noqa: E731
                h.get("text", ""), h.get("example") or "")
            self._slots[self._slot_no[i]] = {"control": c["id"], "name": c["name"], "type": c["type"], **(
                {"chance": v, "hit": wx(c["hit"]), "miss": wx(c["miss"])} if c["type"] == "chance"
                else {"options": [{"label": o["label"], "text": wx(o), "weight": v.get(o["label"], 0)}
                                  for o in c["options"]]})}
            return
        new = control_text(c, v)
        ex = control_example(c, v)
        p = self._piece[i]
        if place[0] == "r":
            if new is None:  # an empty text field leaves the original as it is (not marked as panel text)
                self._pieces[p], self._owner[p] = self._orig[i], None
            elif not self._eol.get(i, True):  # a snippet inside a line: the example stays on that line
                self._pieces[p], self._owner[p] = inline_example(new, ex), c["id"]
            else:
                self._pieces[p], self._owner[p] = with_example(new, ex), c["id"]
            return
        lines = "\n".join(f"- {ln}" if not ln.startswith(("- ", "* ")) else ln
                          for ln in (new or "").split("\n") if ln.strip())
        if ex.strip():
            block = example_block(ex, "  ")
            lines = f"{lines}\n{block}" if lines else "- " + block.lstrip()
        self._pieces[p] = lines + "\n" if lines else ""

    def build(self, values_doc: dict[str, Any] | None = None, summary: bool = False) -> dict[str, Any]:
        with self._lock:
            return self._build(values_doc, summary)

    def _build(self, values_doc: dict[str, Any] | None, summary: bool) -> dict[str, Any]:
        given = (values_doc or {}).get("values") or {}
        off = off_ids(values_doc)
        paused = paused_groups(values_doc)
        last = self._last
        for i, c in enumerate(self.controls):
            g = given.get(c["id"])
            o = c["id"] in off or (c.get("group") or DEFAULT_GROUP) in paused
            was = last[i]
            if was is _MISSING or was[0] != o or type(was[1]) is not type(g) or was[1] != g:
                self._set(i, g, o)
                last[i] = (o, g)
        pieces = self._pieces
        if self._groups is not None:
            shown = 0
            for head, title, items in self._groups:
                on = any(pieces[p] for p in items)
                pieces[head] = title if on else ""
                shown += on
            # two or more groups: the order is the priority (the owner sorts them on the panel)
            pieces[self._end_head[0]] = (self._end_head[1] + (PRIORITY_LINE if shown > 1 else "")) if shown else ""
        problems = dict(self.report["problems"])
        for i in sorted(self._bad | self._x):
            cid = self.controls[i]["id"]
            problems[cid] = self.places[i][1] if self.places[i][0] == "x" else "ค่าที่ตั้งไว้ใช้ไม่ได้ ใช้ค่าเริ่มต้นแทน"
        used = {c["id"]: v for c, v in zip(self.controls, self._used)}
        # a rule holds while both its controls give their text (not off, not in a paused skill, placed) with one
        # of the rule's values
        live = {c["id"]: i for i, c in enumerate(self.controls) if not last[i][0] and i not in self._x}
        clashes = [r["id"] for r in self.clashes
                   if all(s["control"] in live and _clash_side_on(self.controls[live[s["control"]]], used[s["control"]], s["values"])
                          for s in (r["a"], r["b"]))]
        out = {"problems": problems, "unsupported": self.report["unsupported"], "count": self.report["count"],
               "usable": self.report["usable"], "values": used, "slots": list(self._slots),
               "off": [c["id"] for c in self.controls if c["id"] in off], "paused": sorted(paused),
               "clashes": clashes, "clash_problems": self.report["clash_problems"]}
        if summary:
            out["chars"] = sum(map(len, pieces))
            return out
        text = "".join(pieces)
        marks: list[list[int]] = []
        line = 1
        for p, cid in zip(pieces, self._owner):
            if not p:
                continue
            n = p.count("\n")
            if cid is not None and p.strip():
                first = line + (1 if p[0] == "\n" else 0)
                end = line + n - (1 if p[-1] == "\n" else 0)
                if marks and marks[-1][1] >= first - 1:
                    marks[-1][1] = max(marks[-1][1], end)
                else:
                    marks.append([first, max(first, end)])
            line += n
        out.update(text=text, marks=marks, chars=len(text))
        return out


_MISSING = object()


def build(original: str, controls_doc: dict[str, Any], values_doc: dict[str, Any] | None = None,
          checked: dict[str, Any] | None = None, summary: bool = False) -> dict[str, Any]:
    """AGENTS.md ที่ใช้จริง: the original plus the panel values (see Builder, which keeps its work between
    calls).

    Returns text (random controls left as ⟦สุ่ม:n⟧ lines), slots (what the worker rolls for each),
    marks (line ranges [from, to], 1-based, that came from the panel), problems {control id: why it is not
    used}, and the values actually used. checked = check_panel(controls_doc) done before. summary = only
    problems, sizes and values, without the text (chars is the same number as len(text))."""
    return Builder(original, controls_doc, checked).build(values_doc, summary)


# --------------------------------------------------------------------------- AI analysis (step 4)

ANALYSIS_FILE = "แผงควบคุม.json"
LEVELS = {"น้อย": "เฉพาะสิ่งสำคัญที่คนอยากปรับบ่อย (ราว 3–10 ปุ่มต่อช่วง)",
          "กลาง": "ทุกความสามารถและเงื่อนไขหลัก (ราว 10–30 ปุ่มต่อช่วง)",
          "มาก": "แตกทุกเงื่อนไขย่อย ทุกตัวเลข ทุกตัวเลือก ทุกข้อห้ามที่ปรับได้ ออกมาเป็นปุ่ม (ไม่จำกัดจำนวน)"}
PART_CHARS = 6000  # about this much of AGENTS.md per analysis job, so no job has to write thousands of controls


def split_parts(text: str, max_chars: int = PART_CHARS) -> list[tuple[int, int]]:
    """Line ranges (1-based, inclusive) to analyse as separate jobs: whole sections (a heading and its
    text) put together up to max_chars; a single section longer than that is cut by lines."""
    lines = text.replace("\r\n", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return []
    starts = [i for i, ln in enumerate(lines) if HEADING.match(ln)]
    if not starts or starts[0] != 0:
        starts = [0] + starts
    sections = [(s, (starts[k + 1] if k + 1 < len(starts) else len(lines)) - 1) for k, s in enumerate(starts)]
    size = lambda a, b: sum(len(lines[i]) + 1 for i in range(a, b + 1))  # noqa: E731
    parts: list[tuple[int, int]] = []
    cur: tuple[int, int] | None = None
    for a, b in sections:
        if size(a, b) > max_chars:  # one long section: cut it
            if cur:
                parts.append(cur)
                cur = None
            s = a
            while s <= b:
                e, n = s, 0
                while e <= b and n + len(lines[e]) + 1 <= max_chars or e == s:
                    n += len(lines[e]) + 1
                    e += 1
                parts.append((s, e - 1))
                s = e
            continue
        if cur and size(cur[0], b) > max_chars:
            parts.append(cur)
            cur = None
        cur = (cur[0], b) if cur else (a, b)
    if cur:
        parts.append(cur)
    return [(a + 1, b + 1) for a, b in parts]


BAD_NAME_START = ("ห้าม", "ไม่", "อย่า")


def owner_words(c: dict[str, Any]) -> list[str]:
    """Names and help are for the owner (8 Nov 2026, after a 375-control panel nobody could read): a name says
    what the control is about without a negative start, a switch's help says what ON and OFF each do."""
    bad = []
    name = str(c.get("name") or "").strip()
    if name.startswith(BAD_NAME_START):
        bad.append(f"ชื่อ \"{name[:40]}\" ขึ้นต้นด้วยคำปฏิเสธ ให้ตั้งเป็นเรื่องที่ปุ่มคุม")
    if c.get("type") == "switch" and not ("เปิด =" in str(c.get("help") or "") and "ปิด =" in str(c.get("help") or "")):
        bad.append("คำอธิบายของสวิตช์ต้องมีรูปแบบ \"เปิด = … · ปิด = …\"")
    return bad


def check_analysis(doc: Any, original: str) -> list[str]:
    """Why an AI's control list cannot be taken (empty = fine): it must be a panel file, its controls
    must be usable, every text it wants to replace must really be in the original, and its names and help
    must be readable for the owner (owner_words)."""
    try:
        report = check_panel(doc)
    except PanelError as e:
        return [str(e)]
    bad = [f"{cid}: {why}" for cid, why in report["problems"].items()]
    text = original.replace("\r\n", "\n")
    for c in report["_usable"]:
        bad += [f"{c['id']}: {why}" for why in owner_words(c)]
        snip = (c.get("place") or {}).get("replace")
        if snip is not None and snip.replace("\r\n", "\n") not in text:
            bad.append(f"{c['id']}: ข้อความที่จะแทนไม่มีในต้นฉบับ (\"{snip[:60]}\")")
        under = (c.get("place") or {}).get("under")
        if under is not None and under.lstrip("#").strip() not in _sections(text if text.endswith("\n") else text + "\n"):
            bad.append(f"{c['id']}: ไม่มีหัวข้อ \"{under[:60]}\" ในต้นฉบับ")
    return bad


REVIEW_INPUT = "รายการปุ่ม.json"
REVIEW_FILE = "ผลตรวจทาน.json"
MAX_GROUPS = 20


def check_review(doc: Any, controls: list[dict[str, Any]]) -> list[str]:
    """Why a review of a whole panel cannot be taken: a list with one entry per control (keep: name, group,
    help that read well · remove: why), at most MAX_GROUPS groups among the kept ones."""
    if not isinstance(doc, list):
        return [f"{REVIEW_FILE} ต้องเป็นรายการ (JSON array)"]
    by_id = {c.get("id"): c for c in controls}
    bad, groups, seen = [], set(), set()
    for r in doc:
        if not isinstance(r, dict) or r.get("id") not in by_id:
            bad.append(f"รายการ {str(r)[:60]}: ไม่มีปุ่มรหัสนี้")
            continue
        seen.add(r["id"])
        if r.get("action") == "remove":
            if not _str(r.get("why")) or not r["why"].strip():
                bad.append(f"{r['id']}: เอาออกต้องมีเหตุผล (why)")
        elif r.get("action") == "keep":
            if not all(_str(r.get(k)) and r[k].strip() for k in ("name", "group", "help")):
                bad.append(f"{r['id']}: เก็บไว้ต้องมี name, group, help")
                continue
            groups.add(r["group"].strip())
            kept = {**by_id[r["id"]], "name": r["name"], "help": r["help"]}
            bad += [f"{r['id']}: {why}" for why in owner_words(kept)]
            if (why := help_problem(kept)) and not why.startswith("สวิตช์"):  # the switch form is in owner_words
                bad.append(f"{r['id']}: คำอธิบาย{why}")
        else:
            bad.append(f"{r['id']}: action ต้องเป็น keep หรือ remove")
    missing = [cid for cid in by_id if cid not in seen]
    if missing:
        bad.append(f"ยังไม่ได้ตัดสิน {len(missing)} ปุ่ม เช่น {', '.join(map(str, missing[:5]))}")
    if len(groups) > MAX_GROUPS:
        bad.append(f"มี {len(groups)} หมวด เกิน {MAX_GROUPS} หมวด ให้รวมหมวดที่เป็นเรื่องเดียวกัน")
    return bad


def apply_review(panel_doc: dict[str, Any], review: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    """The reviewed panel (kept controls with their new name / group / help, grouped in the order the groups
    first appear) and what was removed and why. Values, places and examples are never touched here."""
    by_id = {r.get("id"): r for r in review if isinstance(r, dict)}
    kept, removed, order = [], [], []
    for c in panel_doc.get("controls") or []:
        r = by_id.get(c.get("id"))
        if r and r.get("action") == "remove":
            removed.append({"id": c["id"], "name": c.get("name"), "why": r.get("why", "")})
            continue
        if r and r.get("action") == "keep":
            c = {**c, "name": r["name"].strip(), "group": r["group"].strip(), "help": r["help"].strip()}
        c = tidy_examples(c)
        g = c.get("group") or DEFAULT_GROUP
        if g not in order:
            order.append(g)
        kept.append(c)
    kept.sort(key=lambda c: order.index(c.get("group") or DEFAULT_GROUP))  # stable: keeps the order inside a group
    return {"schema": SCHEMA, "controls": kept}, {"before": len(panel_doc.get("controls") or []), "kept": len(kept),
                                                  "groups": len(order), "removed": removed}


# --------------------------------------------------------------------------- "ปรับปรุงแผง" (owner's request 8 Nov 2026)
# Take a panel that exists and make it read better, the way the news factory's box 1 panel was fixed by hand
# (375 → 199 controls): a free health check, the whole-panel review, then help and examples written for what
# still lacks them. The result is taken only when it is better on every measure and no control says anything
# new to the Agent.

MAX_NAME = 40
# help is one short sentence: a card on the panel shows 2 lines of it (owner 9 Nov 2026: a 33-control panel whose
# help listed every option in 130–250 characters was cut off and nobody could read it)
HELP_MAX = 80
HELP_MAX_SWITCH = 100
LISTING = re.compile(r"\S\s*=\s*\S")  # "ก = …": a help that lists what each option means has two or more
SIMILAR_PREFIX = 6   # names that start with the same 6 characters ("รายละเอียด…", "น้ำหนัก…") …
SIMILAR_MANY = 4     # … 4 or more times on one panel: one control per item where one control would do
FAKE_MARK = re.compile(r"^\s*เรื่องสมมติ\s*[:：]\s*")  # ANVIL says an example is made up itself
POLISH_INPUT = "ปุ่มที่ต้องเติม.json"
POLISH_FILE = "ผลเติม.json"
POLISH_CHUNK = 50  # controls per job (the hand version used 15–70 per piece, cut at groups)
MAX_POLISH_EXAMPLE = 600  # a polish example is a short sample (1–4 lines)
OWNER_KEYS = ("name", "group", "help", "example", "examples")  # what the owner reads; the rest is the Agent's


def _has_example(h: Any) -> bool:
    return isinstance(h, dict) and _str(h.get("example")) and bool(h["example"].strip())


def missing_examples(c: dict[str, Any]) -> list[str]:
    """The values of a control without an example yet: on / off, hit / miss, option:<label>, examples (a number
    needs two, at different values), example (text)."""
    t = c.get("type")
    if t == "switch":
        return [k for k in ("on", "off") if not _has_example(c.get(k))]
    if t == "chance":
        return [k for k in ("hit", "miss") if not _has_example(c.get(k))]
    if t in ("steps", "select", "multi", "weighted"):
        return [f"option:{o.get('label')}" for o in c.get("options") or [] if isinstance(o, dict) and not _has_example(o)]
    if t == "number":
        ats = {e["at"] for e in c.get("examples") or []
               if isinstance(e, dict) and _num(e.get("at")) and _str(e.get("text")) and e["text"].strip()}
        return [] if len(ats) >= 2 else ["examples"]
    if t == "text":
        return [] if _has_example(c) else ["example"]
    return []


def name_ok(c: dict[str, Any]) -> bool:
    n = str(c.get("name") or "").strip()
    return bool(n) and len(n) <= MAX_NAME and not n.startswith(BAD_NAME_START)


def help_problem(c: dict[str, Any]) -> str | None:
    """Why the help does not read well on a card, or None: missing, too long, a switch without "เปิด = … · ปิด = …",
    or (other types) listing what each option means instead of saying what the control is for."""
    h = str(c.get("help") or "").strip()
    if not h:
        return "ไม่มีคำอธิบาย"
    if c.get("type") == "switch":
        if not ("เปิด =" in h and "ปิด =" in h):
            return "สวิตช์ต้องเป็น \"เปิด = … · ปิด = …\""
        return f"ยาวเกิน {HELP_MAX_SWITCH} ตัวอักษร" if len(h) > HELP_MAX_SWITCH else None
    if len(LISTING.findall(h)) >= 2:
        return "ไล่ความหมายทีละตัวเลือก (ก = … · ข = …)"
    return f"ยาวเกิน {HELP_MAX} ตัวอักษร" if len(h) > HELP_MAX else None


def help_ok(c: dict[str, Any]) -> bool:
    return help_problem(c) is None


def similar_names(cs: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Sets of SIMILAR_MANY or more controls whose names start alike ("รายละเอียดฉบับแก้ไข", "รายละเอียดเทียบข่าวเดิม",
    …): usually one control per item where one control would do."""
    by: dict[str, list[dict[str, Any]]] = {}
    for c in cs:
        n = str(c.get("name") or "").strip()
        if len(n) > SIMILAR_PREFIX:
            by.setdefault(n[:SIMILAR_PREFIX], []).append(c)
    return [v for v in by.values() if len(v) >= SIMILAR_MANY]


def tidy_examples(c: dict[str, Any]) -> dict[str, Any]:
    """The control with "เรื่องสมมติ:" taken off the start of its examples (ANVIL already says they are made up)."""
    def fix(h: Any) -> Any:
        if isinstance(h, dict) and _str(h.get("example")) and FAKE_MARK.match(h["example"]):
            return {**h, "example": FAKE_MARK.sub("", h["example"], count=1)}
        return h
    c = fix(c)
    for k in ("on", "off", "hit", "miss"):
        if isinstance(c.get(k), dict):
            c = {**c, k: fix(c[k])}
    if isinstance(c.get("options"), list):
        c = {**c, "options": [fix(o) for o in c["options"]]}
    if isinstance(c.get("examples"), list):
        c = {**c, "examples": [{**e, "text": FAKE_MARK.sub("", e["text"], count=1)} if isinstance(e, dict) and _str(e.get("text")) else e
                               for e in c["examples"]]}
    return c


def polish_needs(c: dict[str, Any]) -> list[str]:
    """What the polish step writes for this control: name / help when they do not read well, every missing example."""
    return (["name"] if not name_ok(c) else []) + (["help"] if not help_ok(c) else []) + missing_examples(c)


def panel_health(doc: Any) -> dict[str, Any]:
    """The free check before "ปรับปรุงแผง" (no AI): how many controls have a readable name, help that says what
    the values do, an example for every value; how many groups; how many cannot be used. score 100 = all of it."""
    report = check_panel(doc)
    cs = [c for c in doc.get("controls") or [] if isinstance(c, dict)]
    n = len(cs)
    names = [c for c in cs if not name_ok(c)]
    helps = [c for c in cs if not help_ok(c)]
    exs = [c for c in cs if missing_examples(c)]
    alike = similar_names(cs)
    alike_n = sum(len(s) for s in alike)
    groups = len({c.get("group") or DEFAULT_GROUP for c in cs})
    problems = len(report["problems"])
    if n:
        parts = [1 - len(names) / n, 1 - len(helps) / n, 1 - len(exs) / n,
                 1.0 if groups <= MAX_GROUPS else MAX_GROUPS / groups, 1 - min(problems, n) / n, 1 - alike_n / n]
        score = int(100 * sum(parts) / len(parts) + 1e-9)  # rounded down: 100 only when nothing is left
    else:
        score = 100

    def sample(bad: list[dict[str, Any]], why) -> list[dict[str, str]]:
        return [{"id": str(c.get("id")), "name": str(c.get("name") or ""), "why": why(c)} for c in bad[:3]]
    return {
        "count": n, "score": score, "groups": groups, "max_groups": MAX_GROUPS, "problems": problems,
        "names_ok": n - len(names), "help_ok": n - len(helps), "examples_ok": n - len(exs), "alike": alike_n,
        "samples": {
            "names": sample(names, lambda c: "ขึ้นต้นด้วยคำปฏิเสธ" if str(c.get("name") or "").strip().startswith(BAD_NAME_START)
                            else f"ยาวเกิน {MAX_NAME} ตัวอักษร" if c.get("name") else "ไม่มีชื่อ"),
            "help": sample(helps, lambda c: f"{help_problem(c)}: {str(c.get('help') or '')[:120]}"),
            "examples": sample(exs, lambda c: f"ขาดตัวอย่าง {len(missing_examples(c))} ค่า"),
            "alike": [{"id": str(s[0].get("id")), "name": str(s[0].get("name") or ""),
                       "why": f"{len(s)} ปุ่มชื่อขึ้นต้นเหมือนกัน \"{str(s[0].get('name'))[:SIMILAR_PREFIX]}…\" ควรรวมเป็นปุ่มเดียว"}
                      for s in alike[:3]],
        },
    }


def agent_part(c: dict[str, Any]) -> dict[str, Any]:
    """A control without what only the owner reads: what the Agent gets, where, and the default."""
    out = {k: v for k, v in c.items() if k not in OWNER_KEYS}
    for k in ("on", "off", "hit", "miss"):
        if isinstance(out.get(k), dict):
            out[k] = {a: b for a, b in out[k].items() if a != "example"}
    if isinstance(out.get("options"), list):
        out["options"] = [{a: b for a, b in o.items() if a != "example"} if isinstance(o, dict) else o for o in out["options"]]
    return out


def without_examples(doc: dict[str, Any]) -> dict[str, Any]:
    """The panel for the review job: examples left out (they are long and the review never changes them)."""
    def strip(c: dict[str, Any]) -> dict[str, Any]:
        keep = {k: v for k, v in agent_part(c).items()}
        return {**keep, **{k: c[k] for k in ("name", "group", "help") if k in c}}
    return {"schema": SCHEMA, "controls": [strip(c) for c in doc.get("controls") or [] if isinstance(c, dict)]}


def polish_chunks(doc: dict[str, Any], size: int = POLISH_CHUNK) -> list[dict[str, Any]]:
    """The controls that still need something, cut into jobs of about `size` at group boundaries (a group much
    bigger than that is cut too). Each: {"controls": [...], "needs": {id: [...]}}."""
    chunks: list[dict[str, Any]] = []
    cur: list[dict[str, Any]] = []
    group = None
    for c in doc.get("controls") or []:
        need = polish_needs(c) if isinstance(c, dict) else []
        if not need:
            continue
        g = c.get("group") or DEFAULT_GROUP
        if cur and ((len(cur) >= size and g != group) or len(cur) >= 2 * size):
            chunks.append(cur)
            cur = []
        cur.append(c)
        group = g
    if cur:
        chunks.append(cur)
    return [{"schema": "anvil-panel-polish/1", "controls": ch, "needs": {c["id"]: polish_needs(c) for c in ch}}
            for ch in chunks]


def _example_bad(ex: Any) -> str | None:
    if not _str(ex) or not ex.strip():
        return "ไม่มีตัวอย่าง"
    if len(ex) > MAX_POLISH_EXAMPLE:
        return f"ตัวอย่างยาวเกิน {MAX_POLISH_EXAMPLE} ตัวอักษร"
    if any(line.lstrip().startswith("#") for line in ex.splitlines()):
        return "ตัวอย่างห้ามมีบรรทัดขึ้นต้นด้วย #"
    return None


def _polish_value(c: dict[str, Any], r: dict[str, Any], need: str) -> tuple[Any, str | None]:
    """The value an answer gives for one need of a control, or why it cannot be used."""
    if need == "name":
        v = str(r.get("name") or "").strip()
        return v, None if name_ok({"name": v}) else f"ชื่อต้องไม่ว่าง ไม่เกิน {MAX_NAME} ตัวอักษร ไม่ขึ้นต้นด้วย ห้าม/ไม่/อย่า"
    if need == "help":
        v = str(r.get("help") or "").strip()
        why = help_problem({**c, "help": v})
        return v, why and f"คำอธิบาย: {why}"
    if need.startswith("option:"):
        v = (r.get("options") or {}).get(need[7:]) if isinstance(r.get("options"), dict) else None
        why = _example_bad(v)
        return v, why and f"ตัวเลือก \"{need[7:]}\": {why}"
    if need == "examples":
        exs = r.get("examples")
        if not isinstance(exs, list) or len(exs) < 2:
            return None, "ปุ่มตัวเลขต้องมีตัวอย่างอย่างน้อย 2 จุด (examples: [{at, text}, …])"
        lo, hi = c.get("min"), c.get("max")
        for e in exs:
            if not isinstance(e, dict) or not _num(e.get("at")) or not (_num(lo) and _num(hi) and lo <= e["at"] <= hi):
                return None, f"ค่า at ของตัวอย่างต้องอยู่ระหว่าง {lo}–{hi}"
            if why := _example_bad(e.get("text")):
                return None, why
        if len({e["at"] for e in exs}) < 2:
            return None, "ตัวอย่าง 2 จุดต้องเป็นค่าต่างกัน (ต่ำและสูง)"
        return [{"at": e["at"], "text": e["text"]} for e in exs], None
    v = r.get(need)  # on / off / hit / miss / example
    why = _example_bad(v)
    return v, why and f"{need}: {why}"


def check_polish(doc: Any, chunk: dict[str, Any]) -> list[str]:
    """Why a polish answer cannot be taken: a list with one entry per control of the job, writing every need."""
    if not isinstance(doc, list):
        return [f"{POLISH_FILE} ต้องเป็นรายการ (JSON array)"]
    by_id = {c["id"]: c for c in chunk.get("controls") or [] if isinstance(c, dict)}
    needs = chunk.get("needs") or {}
    got = {r["id"]: r for r in doc if isinstance(r, dict) and r.get("id") in needs}
    bad = [f"รายการ {str(r)[:60]}: ไม่มีปุ่มรหัสนี้ในงานนี้" for r in doc if not (isinstance(r, dict) and r.get("id") in needs)]
    for cid, need in needs.items():
        r = got.get(cid)
        if r is None:
            bad.append(f"{cid}: ยังไม่ได้เขียน")
            continue
        bad += [f"{cid}: {why}" for k in need if (why := _polish_value(by_id[cid], r, k)[1])]
    return bad


def apply_polish(doc: dict[str, Any], answers: list[Any]) -> tuple[dict[str, Any], dict[str, int]]:
    """Fill what each control still needs from the answers (only what was missing: a name, help or example that
    was there already is never replaced; an answer that does not pass is skipped)."""
    by_id = {r["id"]: r for r in answers if isinstance(r, dict) and r.get("id") is not None}
    count = {"names": 0, "help": 0, "examples": 0}
    out = []
    for c in doc.get("controls") or []:
        r = by_id.get(c.get("id")) if isinstance(c, dict) else None
        if not r:
            out.append(c)
            continue
        c = json.loads(json.dumps(c))  # a copy: the panel given is not changed
        filled = False
        for need in polish_needs(c):
            v, why = _polish_value(c, r, need)
            if why:
                continue
            if need in ("name", "help"):
                c[need] = v
                count["names" if need == "name" else "help"] += 1
            elif need.startswith("option:"):
                next(o for o in c["options"] if isinstance(o, dict) and o.get("label") == need[7:])["example"] = v
                filled = True
            elif need in ("examples", "example"):
                c[need] = v
                filled = True
            else:
                c[need] = {**(c.get(need) or {}), "example": v}
                filled = True
        count["examples"] += filled
        out.append(c)
    return {"schema": SCHEMA, "controls": out}, count


def why_not_better(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """Empty when the improved panel is better: every measure at least as good, the score higher (unless it was
    100 already), and every control that is left says exactly what it said to the Agent before."""
    hb, ha = panel_health(before), panel_health(after)
    bad = []
    nb, na = max(hb["count"], 1), max(ha["count"], 1)
    for k, what in (("names_ok", "ชื่ออ่านรู้เรื่อง"), ("help_ok", "คำอธิบาย"), ("examples_ok", "ตัวอย่าง")):
        if ha[k] / na < hb[k] / nb - 1e-9:
            bad.append(f"{what}แย่ลง ({hb[k]}/{hb['count']} → {ha[k]}/{ha['count']})")
    if ha["groups"] > max(hb["groups"], MAX_GROUPS):
        bad.append(f"หมวดเพิ่มขึ้น ({hb['groups']} → {ha['groups']})")
    if ha["problems"] > hb["problems"]:
        bad.append(f"ปุ่มที่ใช้ไม่ได้เพิ่มขึ้น ({hb['problems']} → {ha['problems']})")
    if ha["alike"] > hb["alike"]:
        bad.append(f"ปุ่มชื่อคล้ายกันเพิ่มขึ้น ({hb['alike']} → {ha['alike']})")
    if ha["score"] < hb["score"] or (hb["score"] < 100 and ha["score"] == hb["score"]):
        bad.append(f"คะแนนไม่ดีขึ้น ({hb['score']}% → {ha['score']}%)")
    old = {c.get("id"): c for c in before.get("controls") or [] if isinstance(c, dict)}
    for c in after.get("controls") or []:
        o = old.get(c.get("id"))
        if o is None:
            bad.append(f"มีปุ่มใหม่ที่แผงเดิมไม่มี ({c.get('id')})")
        elif agent_part(o) != agent_part(c):
            bad.append(f"ข้อความถึง Agent ของ \"{c.get('name')}\" เปลี่ยน")
    return bad


def merge_parts(parts: list[dict[str, Any]]) -> dict[str, Any]:
    """The controls of every analysed part as one panel, in order; an id used twice gets -2, -3 …"""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in parts:
        for c in (p.get("controls") or []) if isinstance(p, dict) else []:
            if not isinstance(c, dict):
                continue
            cid, k = str(c.get("id") or "c"), 2
            base = cid
            while cid in seen:
                cid, k = f"{base}-{k}", k + 1
            seen.add(cid)
            out.append(tidy_examples({**c, "id": cid}))
    return {"schema": SCHEMA, "controls": out}


# --------------------------------------------------------------------------- every job (worker)

def roll(built: dict[str, Any], rng: random.Random | None = None) -> tuple[str, dict[str, str]]:
    """Fill the random slots of a built AGENTS.md for one job: (text, {control id: result}).
    A slot whose result has no text is removed with its line, so the agent only sees what it must do."""
    text, results, _ = roll_full(built, rng)
    return text, results


def roll_full(built: dict[str, Any], rng: random.Random | None = None) -> tuple[str, dict[str, str], set[int]]:
    """roll(), plus the line numbers (1-based, in the rolled text) that came from the panel: the read
    receipt checks at least one of them."""
    rng = rng or random.SystemRandom()
    results: dict[str, str] = {}
    texts: list[str] = []
    for s in built.get("slots") or []:
        if s.get("off"):  # switched off on its card: keeps its number, rolls nothing
            texts.append("")
            continue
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

    marked_old = {k for a, z in built.get("marks") or [] for k in range(a, z + 1)}
    lines: list[str] = []
    marked: set[int] = set()
    for i, ln in enumerate(built["text"].split("\n"), 1):
        if SLOT.search(ln):
            ln = SLOT.sub(fill, ln)
            if not ln.strip(" -*"):
                continue  # nothing to say for this result
        lines.append(ln)
        if i in marked_old:
            marked.add(len(lines))
    return "\n".join(lines), results, marked


def loads(data: bytes) -> Any:
    return json.loads(data.decode("utf-8"))
