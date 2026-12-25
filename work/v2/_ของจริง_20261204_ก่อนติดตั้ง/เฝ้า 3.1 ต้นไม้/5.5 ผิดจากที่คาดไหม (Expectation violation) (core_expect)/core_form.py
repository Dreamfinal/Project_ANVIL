"""5 · แก่นข่าว of โรงงาน 2.2 ต้นไม้ (owner 27 Nov 2026 "แบบประหยัด+ต้นฉบับเต็ม"): the form rules of its three AI boxes,
one file for the three (a form box gets no other script), the box told by _form_job.json box_id.

    core_direct  5.4 นักข่าวบอกแก่นข่าว      a provisional core, asked plainly
    core_expect  5.5 ผิดจากที่คาดไหม          the expectation lens: abstains when no card says who expected what, when
    core_editor  5.6 บก. ชั่งน้ำหนักแก่นข่าว   one card (ใบแก่นข่าว) from the two, the documents deciding the words

Tried off the factory first: บันไดคิด/แก่นข่าว/ (ห้องทดลอง.py, rounds 1–4, ผลรอบ1–3.md · the arm "ประหยัด" is this).
Same input as the lab's: what 6.1 แตกกิ่ง's rules make from 2.4's file (wide_input, copied from สถานีกว้าง/w1/w1_form.py)
+ `full_text` from 5.3 (Part 2's full_text.py). The rooms are kept apart and this is checkable on the first run:
  · each room gets its own canary word (from the job id) and must send it back
  · 5.5's prompt is made from the file's input only, never from 5.4's answer (5.4's answer rides in packet["core"],
    which no prompt of 5.5 reads)
  · the editor sees the two answers without their canaries
before: the prompt (the input as JSON; the editor: the input + the rooms + the pairs to judge)
after:  checks the answer (quotes word for word in the card's fact or the document's full text · the room's rules ·
        the editor: its support, every pair judged, no "beat expectations" as a fact when 5.5 abstained) · a miss goes
        back to the AI once with the reasons (the worker's retry) · the second answer stands with its misses written
        down · the editor's answer is the card, and the full text is taken off the file then (groups 3, 4 and 6 never
        read it, and it would ride into every prompt of theirs)"""
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

READER = "นักลงทุนไทยทั่วไป"          # = 6.1's w1_form.READER (one desk for now)
BEAT = re.compile(r"(เกิน|ดีกว่า|ต่ำกว่า|สูงกว่า|แย่กว่า)(ที่)?(คาด|ความคาดหมาย|ความคาดหวัง)")
SAID = re.compile(r"(ระบุว่า|รายงานว่า|กล่าวว่า|ระบุ)")
PORT = {"core_direct": "ส่งต่อ", "core_expect": "ส่งต่อ", "core_editor": "ส่งแตกกิ่ง"}
stage, folder = sys.argv[1:3]
root = Path(folder)


def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))


def flat(s):
    return " ".join(str(s or "").split()).casefold()


def wide_input(packet):
    """= สถานีกว้าง/w1/w1_form.py wide_input (the trunk 2.4 approved · the checked documents as cards D# · what the
    trunk searched already)"""
    team = packet.get("evidence_team") or {}
    lead = team.get("follow_lead") or {}
    sources = packet.get("sources") or {}
    original = next((d for d in sources.values() if d.get("role") == "original"), {})
    trunk = []

    def para(text):
        text = " ".join(str(text or "").split())
        if text:
            trunk.append({"id": f"T{len(trunk) + 1}", "text": text})
    para(original.get("title"))
    para(original.get("excerpt"))
    for a in (lead.get("editorial") or {}).get("angles", []):
        para(f"{a.get('finding', '')} (ที่มา: {', '.join(a.get('sources') or [])})")
        para("ผลต่อคนอ่าน: " + a["investor"] if a.get("investor") else "")
        para("ขอบเขตที่ บก. เขียนไว้: " + a["limits"] if a.get("limits") else "")
    cards = [{"id": k, "fact": d.get("excerpt", ""), "title": d.get("title", ""), "issuer": d.get("issuer", ""),
              "published_at": d.get("published_at"), "role": d.get("role")}
             for k, d in sources.items() if d.get("role") in ("original", "supporting")]
    searched = [{"question": s["request"].get("question"), "verified": bool(s.get("review", {}).get("verified")),
                 "source": s.get("review", {}).get("source_id")}
                for s in lead.get("steps", []) if s.get("request")]
    mq = lead.get("market_question")
    if mq:
        searched.append({"question": mq.get("question"), "market": True,
                         "status": (team.get("chart_review") or {}).get("status")})
    run = packet.get("run") or {}
    return {"reader": READER, "cutoff": team.get("cutoff") or run.get("as_of"), "timezone": run.get("timezone"),
            "trunk": trunk, "cards": cards, "searched": searched}


def full_text(packet, cards):
    """5.3's packet["full_text"] {D: {สถานะ, ข้อความ, ความยาวเดิม, ความยาวที่ใส่, ที่ตัดออก, เหตุ}} as the rooms read it ·
    a price card is whole in its fact (5.1 asks no full text for it)"""
    got = packet.get("full_text") or {}
    out = []
    for c in cards:
        if c["issuer"] == "Yahoo Finance":
            continue
        e = got.get(c["id"]) or {}
        if e.get("สถานะ") == "ได้" and e.get("ข้อความ"):
            cut = e.get("ที่ตัดออก")
            out.append({"id": c["id"], "status": "ครบ" if not cut else f"ตัดบางส่วน: {cut}", "text": e["ข้อความ"]})
        else:
            out.append({"id": c["id"], "status": "เปิดไม่ได้", "note": e.get("เหตุ") or e.get("สถานะ") or "ไม่มีต้นฉบับ"})
    return out


def evidence(inp):
    full = {x["id"]: x.get("text", "") for x in inp["full_text"]}
    return {c["id"]: flat(c["fact"] + " " + full.get(c["id"], "")) for c in inp["cards"]}


def canary(box, job):
    return box + "-" + hashlib.sha256(f"{job.get('box_id')}|{folder}".encode()).hexdigest()[:8]


def quote_misses(where, items, facts):
    out = []
    for i, p in enumerate(items):
        if p["source"] not in facts:
            out.append(f"{where}[{i}]: ไม่มีบัตร {p['source']!r}")
        elif not flat(p["quote"]) or flat(p["quote"]) not in facts[p["source"]]:
            out.append(f"{where}[{i}]: quote ไม่อยู่ใน {p['source']} ตรงตัว ({p['quote'][:60]!r})")
    return out


def room_misses(box, a, inp, want):
    facts = evidence(inp)
    out = [] if a.get("canary") == want else [f"canary ต้องเป็น {want}"]
    out += quote_misses("parts", a.get("parts") or [], facts) + quote_misses("extra_facts", a.get("extra_facts") or [], facts)
    abstain = box == "core_expect" and (a.get("work") or {}).get("status") == "ไม่มีหลักฐานความคาดหมาย"
    if abstain and (a.get("core") or a.get("parts")):
        out.append("งดตอบ (ไม่มีหลักฐานความคาดหมาย) ต้องตอบ core เป็น \"\" และ parts เป็น []")
    if not abstain:
        if not a.get("core"):
            out.append("ไม่มี core")
        elif not a.get("parts"):
            out.append("มี core แต่ไม่มี parts")
    return out


def rooms_of(core):
    """the two rooms as the editor sees them: labels in an order from the job, canaries taken off"""
    rooms = [("direct", "ห้องถามตรง"), ("expect", "ห้องความคาดหมาย")]
    shown = []
    for key, _ in rooms:
        a = dict(core.get(key) or {})
        a.pop("canary", None)
        shown.append(a)
    return shown


job = read("_form_job.json")
box = job.get("box_id")
if box not in PORT:
    raise SystemExit(f"core_form.py ใช้กับกล่อง core_direct / core_expect / core_editor เท่านั้น (ได้ {box!r})")
name, = (n for n in job["inputs"] if n.endswith(".json") and not Path(n).name.startswith("_")
         and not n.endswith(".values.json"))
packet = read(name)
core = packet.get("core") or {}
inp = core.get("input")
if inp is None:   # 5.4 makes it once; 5.5 and 5.6 read the same (5.6 takes the full text off the file after)
    inp = wide_input(packet)
    inp["full_text"] = full_text(packet, inp["cards"])

if stage == "before":
    if not inp["trunk"]:
        result = {"error": "แฟ้มไม่มีลำต้นที่ บก. รับรอง (ไม่มีข่าวต้นทางหรือมุมจาก 2.4)", "retry": False}
    elif box == "core_editor":
        shown = rooms_of(core)
        labels = ["ห้อง 1", "ห้อง 2"]
        if int(hashlib.sha256(folder.encode()).hexdigest(), 16) % 2:
            shown.reverse()
        rooms = [{"room": lab, "role": "เสนอแก่น", "proposal": a} for lab, a in zip(labels, shown)]
        voters = [r["room"] for r in rooms if r["proposal"].get("core")]
        body = {"file": inp, "rooms": rooms, "pairs_to_judge": [{"a": x, "b": y} for x, y in itertools.combinations(voters, 2)]}
        result = {"attach": [], "prompt": "## ข้อเสนอและแฟ้ม\n" + json.dumps(body, ensure_ascii=False)}
    else:
        result = {"attach": [], "prompt": f"## รหัสห้อง\n{canary(box, job)}\n\n## แฟ้มของงานนี้\n" + json.dumps(inp, ensure_ascii=False)}
else:
    a = read("_form_answer.json")["record"]
    if box == "core_editor":
        shown = rooms_of(core)
        facts = evidence(inp)
        bad = quote_misses("parts", a["parts"], facts)
        abstained = ((core.get("expect") or {}).get("work") or {}).get("status") == "ไม่มีหลักฐานความคาดหมาย"
        if abstained and BEAT.search(a["core"]) and not SAID.search(a["core"]):
            bad.append("ห้องความคาดหมายงดตอบ: ห้ามเขียนว่าเกิน/ต่ำกว่าคาดเป็นข้อเท็จจริง ให้บอกว่าใครเป็นคนพูด")
        n_voters = sum(1 for x in shown if x.get("core"))
        if n_voters == 2 and len(a["pairs"]) < 1:
            bad.append("ต้องตัดสินคู่ ห้อง 1 กับ ห้อง 2")
        if any(s not in ("ห้อง 1", "ห้อง 2") for s in a["support"]):
            bad.append("support ต้องเป็น ห้อง 1 หรือ ห้อง 2")
    else:
        bad = room_misses(box, a, inp, canary(box, job))
    if bad and job.get("attempt") == 1:
        result = {"retry": True, "error": "คำตอบไม่ผ่านการตรวจ: " + " · ".join(bad[:12])}
    else:
        key = {"core_direct": "direct", "core_expect": "expect", "core_editor": "card"}[box]
        core = {**core, "input": inp, key: a, **({f"{key}_issues": bad} if bad else {})}
        if box == "core_editor":
            core.pop("input", None)   # the full text goes no further (groups 3, 4, 6 never read it)
            core["full_text_read"] = [{"id": x["id"], "status": x["status"], "chars": len(x.get("text", ""))} for x in inp["full_text"]]
        packet.pop("full_text", None)   # from here the rooms' input in packet["core"] holds it (once, not twice)
        packet["core"] = core
        result = {"port": PORT[box], "files": [{"name": "packet.json", "json": packet}]}

(root / ("_form_before.json" if stage == "before" else "_form_result.json")).write_text(
    json.dumps(result, ensure_ascii=False), encoding="utf-8")
