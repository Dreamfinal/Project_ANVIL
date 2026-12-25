"""5.2 คัดกิ่ง (wide station of Part 1, owner and Codex 26 Nov 2026): the form rules of the AI box. The prompt is the
stand-in (T1's 5.2 after the fix) until Codex's trained 5.2 replaces it; these rules stay with the seam, not the prompt.

before: shows 5.2 what 5.1 read (packet["wide"]["input"]) and 5.1's answer (packet["wide"]["w1"])
after:  checks the answer against the seam agreed in letters 53–55, keeps it in packet["wide"]["w2"]
        · every question of 5.1 gets one way, and only those questions · a card named is in the file (T# or D#)
        · ตัด has its reason from the list · รอตามวัน says what it waits for
        · a question sent to search (ส่งค้น) is in exactly one ticket, a ticket carries only such questions
        · tickets: codes K1…, at most 2 document tickets and 1 market ticket (5.2's own budget rule)
        · kind follows the tickets: none = ข่าวสั้น with its reason · one or more = รอผลค้น
        a miss goes back to the AI once with the reason; the second answer that still misses is made safe the way that
        does less (an extra ticket becomes สำรอง, a question no ticket carries becomes สำรอง) and the change is written
        in packet["wide"]["w2_issues"]"""
import json
import re
import sys
from pathlib import Path

MAX_DOC, MAX_MARKET = 2, 1
stage, folder = sys.argv[1:3]
root = Path(folder)


def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))


def misses(a, inp, w1):
    qids = [q["qid"] for q in w1["questions"]]
    have = {t["id"] for t in inp["trunk"]} | {c["id"] for c in inp["cards"]}
    out = []
    routed = [r["qid"] for r in a["routes"]]
    if sorted(routed) != sorted(qids):
        out.append(f"routes ต้องมีทุกคำถามของ 5.1 ข้อละครั้ง (5.1 มี {', '.join(qids) or 'ไม่มี'} · ได้ {', '.join(routed) or 'ไม่มี'})")
    for r in a["routes"]:
        if any(c not in have for c in r["cards"]):
            out.append(f"{r['qid']}: cards ชี้บัตรที่ไม่มีในแฟ้ม ({', '.join(c for c in r['cards'] if c not in have)})")
        if r["route"] == "ใช้บัตรเดิม" and not r["cards"]:
            out.append(f"{r['qid']}: ใช้บัตรเดิมต้องบอกรหัสบัตร")
        if r["route"] == "ตัด" and not r["cut_reason"]:
            out.append(f"{r['qid']}: ตัดต้องมี cut_reason จากรายการ")
        if r["route"] == "รอตามวัน" and not (r["wait"] or "").strip():
            out.append(f"{r['qid']}: รอตามวันต้องบอกว่ารออะไร และจะรู้เมื่อไร")
    sent = {r["qid"] for r in a["routes"] if r["route"] == "ส่งค้น"}
    codes = [t["ticket"] for t in a["tickets"]]
    if len(set(codes)) != len(codes) or not all(re.fullmatch(r"K\d+", c) for c in codes):
        out.append("ticket ต้องเป็น K1, K2, … ไม่ซ้ำกัน")
    carried = [q for t in a["tickets"] for q in t["qids"]]
    if sorted(carried) != sorted(sent):
        out.append("คำถามที่ให้ทาง ส่งค้น ต้องอยู่ในใบงานใบเดียวพอดี และใบงานมีได้แค่คำถามที่ส่งค้น")
    for t in a["tickets"]:
        if not (t["find"].strip() and t["query"].strip() and t["answered_when"].strip()):
            out.append(f"{t['ticket']}: ต้องมี find query และ answered_when")
    docs = sum(t["desk"] == "ค้นเอกสาร" for t in a["tickets"])
    mkts = sum(t["desk"] == "ตลาด" for t in a["tickets"])
    if docs > MAX_DOC or mkts > MAX_MARKET:
        out.append(f"ใบงานเกินงบ: ค้นเอกสาร {docs} ใบ (ได้ไม่เกิน {MAX_DOC}) · ตลาด {mkts} ใบ (ได้ไม่เกิน {MAX_MARKET})")
    if a["kind"] != ("รอผลค้น" if a["tickets"] else "ข่าวสั้น"):
        out.append("kind ต้องเป็น ข่าวสั้น เมื่อไม่มีใบงาน และ รอผลค้น เมื่อมีใบงาน")
    if not a["tickets"] and not (a["short_reason"] or "").strip():
        out.append("ข่าวสั้นต้องมี short_reason")
    return out


def made_safe(a, w1):
    """the second answer that still misses: what does less stands (never a ticket the rules could not check)"""
    qids = [q["qid"] for q in w1["questions"]]
    routes = {}
    for r in a["routes"]:
        if r["qid"] in qids and r["qid"] not in routes:
            routes[r["qid"]] = r
    for q in [q for q in qids if q not in routes]:
        routes[q] = {"qid": q, "route": "สำรอง", "cards": [], "cut_reason": None, "wait": None,
                     "why": "5.2 ไม่ได้จัดทางให้ข้อนี้ (ระบบใส่สำรองให้)"}
    kept, seen, docs, mkts = [], set(), 0, 0
    for t in a["tickets"]:
        qs = [q for q in t["qids"] if routes.get(q, {}).get("route") == "ส่งค้น" and q not in seen]
        over = (t["desk"] == "ค้นเอกสาร" and docs >= MAX_DOC) or (t["desk"] == "ตลาด" and mkts >= MAX_MARKET)
        if qs and not over and t["find"].strip() and t["query"].strip() and t["answered_when"].strip():
            kept.append({**t, "qids": qs})
            seen.update(qs)
            docs += t["desk"] == "ค้นเอกสาร"
            mkts += t["desk"] == "ตลาด"
    for q, r in routes.items():
        if r["route"] == "ส่งค้น" and q not in seen:
            routes[q] = {**r, "route": "สำรอง", "why": r["why"] + " (ระบบย้ายเป็นสำรอง: ไม่มีใบงานที่ใช้ได้ หรือเกินงบ)"}
    kind = "รอผลค้น" if kept else "ข่าวสั้น"
    return {**a, "routes": [routes[q["qid"]] for q in w1["questions"]], "tickets": kept, "kind": kind,
            "short_reason": a["short_reason"] if kind == "ข่าวสั้น" and a["short_reason"] else
            (None if kind == "รอผลค้น" else "ไม่มีใบงานที่ใช้ได้หลังตรวจ (ระบบตัดสิน)")}


job = read("_form_job.json")
name, = (n for n in job["inputs"] if n.endswith(".json") and not Path(n).name.startswith("_")
         and not n.endswith(".values.json"))
packet = read(name)
wide = packet.get("wide") or {}
if stage == "before":
    if not wide.get("input") or not wide.get("w1"):
        result = {"error": "แฟ้มยังไม่ผ่าน 5.1 แตกกิ่ง (ไม่มี wide.input / wide.w1)", "retry": False}
    else:
        result = {"attach": [], "prompt": json.dumps({**wide["input"], "w1": wide["w1"]}, ensure_ascii=False)}
else:
    answer = read("_form_answer.json")["record"]
    bad = misses(answer, wide["input"], wide["w1"])
    if bad and job.get("attempt") == 1:
        result = {"retry": True, "error": "คำตอบไม่ผ่านการตรวจ: " + " · ".join(bad[:12])}
    else:
        if bad:
            answer = made_safe(answer, wide["w1"])
            wide["w2_issues"] = bad
        wide["w2"] = answer
        packet["wide"] = wide
        result = {"port": "ส่งจัดใบงาน", "files": [{"name": "packet.json", "json": packet}]}

(root / ("_form_before.json" if stage == "before" else "_form_result.json")).write_text(
    json.dumps(result, ensure_ascii=False), encoding="utf-8")
