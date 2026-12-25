"""แบบฟอร์มโต๊ะตลาด เห็นเฉพาะต้นทางจนกว่าจะจดแผนเสร็จ"""
import hashlib
import json
import re
import sys
from datetime import date, datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

stage, folder = sys.argv[1:3]
root = Path(folder)
def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))

job = read("_form_job.json")
name, = [n for n in job["inputs"] if n.endswith(".json") and not Path(n).name.startswith("_") and not n.endswith(".values.json")]
p = read(name)
fields = ("title", "issuer", "published_at", "date_precision", "excerpt", "text", "capture_text", "location")
sources = {k: {f: v[f] for f in fields if v.get(f)} for k,v in p["sources"].items()}
team = p.setdefault("evidence_team", {})
def normal(v):
    return " ".join(str(v).casefold().split())

# Round 6 of the ladder test (owner 20 Nov 2026 "เริ่มตามแผน", the plan worked out with Codex on round 5's result,
# ชุดทดสอบ-รอบ5/ผลตรวจรอบ5.md ก ข):
# - a daily close is the close of a trading day, whatever the market's closing auction: the AI names the day, this
#   file locks 23:59:59 of it in the market's zone (round 5 locked Eni at 17:30 Milan and Hammond at 16:00 Toronto,
#   both refused by 03, which knew only New York's and Bangkok's closes; Milan's close is set in an auction to ~17:35)
# - the event date comes from a source named for it (date_source), its publication day or a line of it that gives the
#   day (date_quote); round 5's SpaceX quoted D2 (9 Oct) for an announcement made on 8 Oct (D1) and was refused
# - the window has the event inside it: the close of a trading day before the event and of one after it (the hour of
#   the announcement is not known; one made after the close of the event day is not in that day's close)
# - every target has a control it can be compared with (the same kind, currency and instants): round 5's Hammond
#   (CAD) had only SPY (USD) and could not have been compared even if its price had been read
# A gap of the whole lock (source, quote, event date, roles) keeps 03 from measuring any of it, as before; a gap of one
# instrument stops only that one (lock_gaps), and the others are measured.
DAY_KINDS = ("daily_close", "daily_yield")
MONTHS = {m: i for i, names in enumerate((
    ("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",), ("june", "jun"),
    ("july", "jul"), ("august", "aug"), ("september", "sep", "sept"), ("october", "oct"), ("november", "nov"),
    ("december", "dec")), 1) for m in names}
THAI = {m: i for i, names in enumerate((
    ("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ."), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."),
    ("มิถุนายน", "มิ.ย."), ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."),
    ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")), 1) for m in names}


def says_day(text, d):
    """the line gives day d: 2026-10-08, "Oct. 8", "October 8", "8 October", "8 ต.ค." (the year may be left out)"""
    t = normal(text)
    if d.isoformat() in t:
        return True
    for m, n in MONTHS.items():
        if n == d.month and re.search(rf"\b{m}\.?\s+0?{d.day}\b|\b0?{d.day}(st|nd|rd|th)?\s+(of\s+)?{m}\b", t):
            return True
    return any(n == d.month and re.search(rf"(?<!\d)0?{d.day}\s*{re.escape(m)}", t) for m, n in THAI.items())


def day_only(s):
    """a source's publication day, or None when it gives a month or a year only"""
    v = str(s.get("published_at") or "")
    if s.get("date_precision") or not re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", v):
        return None
    return date.fromisoformat(v[:10])


def event_gaps(a):
    """what keeps the event date from standing (none: the date and how it is known)"""
    try:
        event = date.fromisoformat(a["event_date"])
    except ValueError:
        return None, [f"event_date ต้องเป็น YYYY-MM-DD ได้ {a['event_date']!r}"]
    k, line = a["date_source"].strip(), a["date_quote"].strip()
    if k not in sources:
        return event, [f"date_source ต้องเป็นรหัสต้นฉบับรหัสเดียวที่บอกวันเกิดเหตุ ({', '.join(sources)}) ได้ {k!r}"]
    pub = day_only(sources[k])
    if not line:
        if pub is None:
            return event, [f"ต้นฉบับ {k} ไม่มีวันเผยแพร่ที่ครบวัน (มีแค่เดือนหรือปี หรือไม่มีเลย) ใช้วันเผยแพร่เป็นวันเกิดเหตุไม่ได้ "
                           "ให้ยก date_quote ท่อนที่บอกวันเกิดเหตุ หรือใช้ต้นฉบับอื่นที่มีวันครบ"]
        if pub != event:
            return event, [f"event_date {event} ไม่ตรงกับวันเผยแพร่ของ {k} ({pub}) ถ้าวันเกิดเหตุมาจากเนื้อความ ให้ยก date_quote ท่อนที่บอกวันนั้น"]
        return event, []
    if len(normal(line)) < 8 or not any(normal(line) in normal(v) for v in sources[k].values()):
        return event, [f"หา date_quote ในต้นฉบับ {k} ไม่ได้ (คัดตรงตัวท่อนเดียว ไม่ใส่เครื่องหมายคำพูดครอบ)"]
    if not says_day(line, event):
        return event, [f"date_quote ไม่ได้บอกวันที่ {event} (ต้องมีวันกับเดือน เช่น October 8 หรือ 8 ต.ค.)"]
    if pub and event > pub:
        return event, [f"วันเกิดเหตุ {event} อยู่หลังวันเผยแพร่ของ {k} ({pub})"]
    return event, []


def zone_of(w):
    try:
        return ZoneInfo(str(w["zone"]).strip())
    except (ZoneInfoNotFoundError, ValueError):
        return None


def locked_window(u, event):
    """(the window with the instants this lock stands on, what stops this instrument)"""
    w = dict(u["window"])
    sym = u["symbol"]
    unit = str(w["unit"]).strip()
    gaps = []
    if (u["feed"] == "chart" and not re.fullmatch(r"[A-Z]{3}", unit)) or (u["feed"] == "fred_yield" and unit != "PERCENT"):
        gaps.append(f"unit ของ {sym} ต้องเป็นสกุลเงินของใบเสนอราคา 3 ตัวอักษร เช่น USD CAD EUR (yield ใช้ PERCENT) ได้ {unit!r}")
    if not all(str(w[k]).strip() for k in ("zone", "unit", "basis")):
        gaps.append(f"window ของ {sym} ต้องมี zone unit และ basis")
    zone = zone_of(w)
    if zone is None:
        return w, gaps + [f"zone ของ {sym} ต้องเป็นชื่อเขตเวลา IANA ของตลาด เช่น America/New_York Europe/Rome ได้ {w['zone']!r}"]
    day = w["kind"] in DAY_KINDS
    ats = []
    for k in ("before_at", "after_at"):
        v = str(w[k]).strip()
        try:
            if day and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                at = datetime.combine(date.fromisoformat(v), time(23, 59, 59), zone)
            else:
                at = datetime.fromisoformat(v.replace("Z", "+00:00"))
                if at.tzinfo is None or (w["kind"] == "minute_close" and (at.second or at.microsecond)):
                    raise ValueError
                if day:  # an instant is read as the trading day it is in, in the market's zone
                    at = datetime.combine(at.astimezone(zone).date(), time(23, 59, 59), zone)
            w[k] = at.isoformat()
            ats.append(at)
        except (ValueError, TypeError):
            gaps.append(f"{k} ของ {sym} ใช้ไม่ได้ {v!r} (ราคาปิดรายวันใส่วันซื้อขาย YYYY-MM-DD · ราคารายนาทีใส่เวลา ISO 8601 มี UTC offset)")
    if len(ats) == 2:
        days = [x.astimezone(zone).date() for x in ats]
        if not ats[0] < ats[1] or (day and days[0] == days[1]):
            gaps.append(f"วันเวลาก่อนกับหลังของ {sym} ต้องเรียงกัน (ราคาปิดรายวันต้องเป็นคนละวัน)")
        elif event and (not days[0] < event < days[1] if day else w["kind"] == "minute_close" and not days[0] <= event <= days[1]):
            gaps.append(f"ช่วง {days[0]} → {days[1]} ไม่ครอบวันเกิดเหตุ {event}")
    return w, gaps


def pair_of(t, c):
    return (t["window"]["kind"] == c["window"]["kind"] and str(t["window"]["unit"]).strip() == str(c["window"]["unit"]).strip()
            and all(datetime.fromisoformat(t["window"][k].replace("Z", "+00:00")) == datetime.fromisoformat(c["window"][k].replace("Z", "+00:00"))
                    for k in ("before_at", "after_at")))


if stage == "before":
    result = {"attach": [], "prompt": json.dumps({"ต้นฉบับ": sources, "กลุ่มและเหตุผลจากโต๊ะค้น": team.get("follow_lead", {}).get("market_question"), "ตัดข้อมูล": team.get("chart_as_of") or p.get("run", {}).get("as_of")}, ensure_ascii=False)}
else:
    a = read("_form_answer.json")["record"]
    # Round 4 of the ladder test (owner 20 Nov 2026 "แก้ ก ข ค เลย"): round 3 (Luna) wrote unit "USD per share" and
    # source "D" / "D1; D2", and 03 measured none of the 4 stories sent (ผลตรวจรอบ3.md, ต้นเหตุ ข). A lock with a gap
    # goes back once with what to fix (the worker's retry); the second answer stands with its gaps, and 03 measures
    # what it can (round 6: an instrument with a gap is left out, a gap of the whole lock relocks it).
    src = sources.get(a["source"], {})
    quote = normal(a["quote"])
    whole, gaps = [], []
    if a["measure"]:
        if a["source"] not in sources:
            whole.append(f"source ต้องเป็นรหัสต้นฉบับรหัสเดียว ({', '.join(sources)}) ได้ {a['source']!r}")
        elif len(quote) < 8 or not any(quote in normal(v) for v in src.values()):
            whole.append(f"หาเนื้อความที่ใช้อ้างเหตุในต้นฉบับ {a['source']} ไม่ได้ (quote คัดตรงตัวท่อนเดียว ไม่ใส่เครื่องหมายคำพูดครอบ)")
        event, why = event_gaps(a)
        whole += why
        event = None if why else event
        roles = [u["role"] for u in a["universe"]]
        keys = [(u["feed"], u["symbol"].upper().strip()) for u in a["universe"]]
        if set(roles) != {"target", "control"} or len(keys) != len(set(keys)):
            whole.append("รายชื่อซ้ำหรือขาดตัวศึกษาหรือตัวเปรียบเทียบ")
        outside = []
        for u in a["universe"]:
            u["window"], mine = locked_window(u, event)
            if mine:
                u["lock_gaps"] = mine
            gaps += [g for g in mine if "ไม่ครอบวันเกิดเหตุ" not in g]
            outside += [u["symbol"]] if any("ไม่ครอบวันเกิดเหตุ" in g for g in mine) else []
        if outside:  # one line for all of them (the window is most often the same for the whole list)
            gaps.insert(0, f"ช่วงของ {', '.join(outside)} ไม่ครอบวันเกิดเหตุ {event}: ใช้ราคาปิดของวันซื้อขายก่อนวันเกิดเหตุ "
                           "และของวันซื้อขายหลังวันเกิดเหตุ (ไม่รู้ชั่วโมงที่ประกาศ ข่าวที่ออกหลังตลาดปิดจะไม่อยู่ในราคาปิดของวันนั้น)")
        good = [u for u in a["universe"] if not u.get("lock_gaps")]
        for t in good:
            if t["role"] == "target" and not any(c["role"] == "control" and pair_of(t, c) for c in good):
                gaps.append(f"{t['symbol']} ({t['window']['unit']}) ไม่มีตัวเปรียบเทียบที่ชนิดราคา สกุลเงิน และวันเวลาตรงกัน "
                            "เพิ่มตัวเทียบของตลาดเดียวกัน เช่น ดัชนีหลักหรือกองทุนดัชนีของตลาดนั้น")
                t["unpaired"] = True
    if (whole or gaps) and job.get("attempt") == 1:
        (root / "_form_result.json").write_text(json.dumps({"retry": True, "error": "ใบล็อกยังใช้ไม่ได้: " + " · ".join((whole + gaps)[:6])}, ensure_ascii=False), encoding="utf8")
        sys.exit(0)
    a["published_at"] = src.get("published_at")
    a["window_rule"] = "exact-window/1"
    a["lock_sha256"] = hashlib.sha256(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    a["locked_at"] = datetime.now(timezone.utc).isoformat()
    team["chart_plan"] = a
    team["plan_issues"] = whole
    if gaps:
        team["plan_gaps"] = gaps  # one instrument each: 03 leaves those out (lock_gaps) or says it has no control
    result = {"port": "ตรวจตามรายชื่อ", "files": [{"name":"packet.json","json":p}]}
(root / ("_form_before.json" if stage=="before" else "_form_result.json")).write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")
