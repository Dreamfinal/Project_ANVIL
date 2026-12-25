"""5.1 แตกกิ่ง (wide station of Part 1, owner and Codex 26 Nov 2026): the form rules of the AI box.

before: builds what 5.1 reads from the file 2.4 approved (the trunk, the checked documents, what the trunk searched)
        and keeps nothing (the after stage builds the same again: a form box gets no other script, so the input is
        made here and written into packet["wide"]["input"] for 5.2, 5.3 and 5.5)
after:  checks 5.1's answer against the shape of T1 (T1/คำสั่ง/W1.md) and keeps it in packet["wide"]["w1"]
        · S1–S15 each once · every question: a code Q1…, one of the 9 directions, a trunk paragraph that exists, and
          its signal quote in that paragraph word for word · every direction open or closed, never both
        · a miss goes back to the AI once with the reason (the worker's retry); the second answer stands, its misses
          written in packet["wide"]["w1_issues"]
The prompt is T1's 5.1 after the fix (T1 ผล2), so a run here can be read against T1."""
import json
import re
import sys
from pathlib import Path

READER = "นักลงทุนไทยทั่วไป"  # the reader T1 was run for (T1/รันT1.py) · one desk for now
DIRS = ["ขั้นถัดไปและเงื่อนไขอนาคต", "ผลต่างระหว่างคนที่ได้รับผล", "กรณีเทียบหรือฐานอ้างอิงอื่น", "ฐานเดิมและอดีต",
        "กติกา สิทธิ และผู้รับผิดชอบ", "ทางเลือกที่ผู้อ่านลงมือได้", "ธุรกิจและกลไกส่งผ่าน",
        "มุมของอีกฝ่ายหรืออีกคำอธิบาย", "ราคาและตลาดทุน"]  # T1/รันT1.py DIRS, spelled as the prompt's table
SIGNALS = [f"S{i}" for i in range(1, 16)]
stage, folder = sys.argv[1:3]
root = Path(folder)


def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))


def flat(s):
    return " ".join(str(s or "").split()).casefold()


def wide_input(packet):
    """the trunk 2.4 approved (T1 headline · T2 the original story · then each angle, what it means for the reader and
    the limit the editor wrote), the checked documents as cards D# (T1 used the trunk's paragraphs as cards; here a
    card is evidence a writer can cite), and what the trunk searched already (so no ticket asks it again)"""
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


def misses(a, inp):
    trunk = {t["id"]: flat(t["text"]) for t in inp["trunk"]}
    out = []
    got = [s.get("signal_id") for s in a["signals"]]
    if sorted(got, key=lambda x: (len(x), x)) != SIGNALS:
        out.append(f"signals ต้องมี S1–S15 ข้อละครั้ง (ได้ {', '.join(got)})")
    for s in a["signals"]:
        if s["found"] and (s["at"] not in trunk or not flat(s["quote"]) or flat(s["quote"]) not in trunk[s["at"]]):
            out.append(f"{s['signal_id']}: quote ต้องคัดจากย่อหน้า {s['at'] or '(ว่าง)'} ของ trunk ตรงตัว")
    qids = [q["qid"] for q in a["questions"]]
    if len(set(qids)) != len(qids) or not all(re.fullmatch(r"Q\d+", q) for q in qids):
        out.append("qid ต้องเป็น Q1, Q2, … ไม่ซ้ำกัน")
    for q in a["questions"]:
        if q["direction"] not in DIRS:
            out.append(f"{q['qid']}: direction ต้องเป็นหนึ่งใน 9 ทิศ สะกดตามตาราง (ได้ {q['direction']})")
        if any(x not in DIRS for x in q["also"]):
            out.append(f"{q['qid']}: also ต้องเป็นทิศในตาราง")
        if q["at"] not in trunk or not flat(q["signal_quote"]) or flat(q["signal_quote"]) not in trunk[q["at"]]:
            out.append(f"{q['qid']}: signal_quote ต้องคัดจากย่อหน้า {q['at'] or '(ว่าง)'} ของ trunk ตรงตัว")
        if q["same_fact_as"] is not None and q["same_fact_as"] not in qids:
            out.append(f"{q['qid']}: same_fact_as ชี้คำถามที่ไม่มี ({q['same_fact_as']})")
    opened, closed = set(a["directions_open"]), {d["direction"] for d in a["directions_closed"]}
    if opened & closed or (opened | closed) != set(DIRS):
        out.append("ทั้ง 9 ทิศต้องอยู่ใน directions_open หรือ directions_closed อย่างใดอย่างหนึ่ง ไม่ซ้ำกัน")
    return out


job = read("_form_job.json")
name, = (n for n in job["inputs"] if n.endswith(".json") and not Path(n).name.startswith("_")
         and not n.endswith(".values.json"))
packet = read(name)
inp = wide_input(packet)
if stage == "before":
    if not inp["trunk"]:
        result = {"error": "แฟ้มไม่มีลำต้นที่ บก. รับรอง (ไม่มีข่าวต้นทางหรือมุมจาก 2.4)", "retry": False}
    else:
        result = {"attach": [], "prompt": json.dumps(inp, ensure_ascii=False)}
else:
    answer = read("_form_answer.json")["record"]
    bad = misses(answer, inp)
    if bad and job.get("attempt") == 1:
        result = {"retry": True, "error": "คำตอบไม่ผ่านการตรวจ: " + " · ".join(bad[:12])}
    else:
        answer["count_questions"] = len(answer["questions"])
        wide = packet.setdefault("wide", {})
        wide.update(input=inp, w1=answer, **({"w1_issues": bad} if bad else {}))
        result = {"port": "ส่งคัดกิ่ง", "files": [{"name": "packet.json", "json": packet}]}

(root / ("_form_before.json" if stage == "before" else "_form_result.json")).write_text(
    json.dumps(result, ensure_ascii=False), encoding="utf-8")
