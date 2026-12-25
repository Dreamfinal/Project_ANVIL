"""5.5 รวมกิ่ง (no AI): every question of 5.1 gets its own result, and the writers get three lists (agreed with Codex,
letters 54–55, 26 Nov 2026):
    wide.usable  new facts a writer may use, each with its checked document (only from a ticket that got one)
    wide.open    what we know when to look at again (5.2's รอตามวัน, a market ticket still waiting for its prices)
    wide.gaps    the holes that would let a writer claim more than the evidence: a question 5.2 sent to search (so
                 5.2 judged the reader is misled without it) that came back with no card · a question it cut, kept as
                 a backup (สำรอง) or that was not found after the backup query is no fact and no gap for the writers
A ticket that carries more than one question answers only the questions its document answers: 3.7 was asked (in the
question 5.3 wrote) to start finding and limitation with the question's code ("Q2: …"). A code 5.5 cannot find in a
checked answer gives the reading that claims less: every question of that ticket is "ตอบบางส่วน ไม่ระบุข้อ", no card for
any of them, the document stays in sources (Codex 54 ข้อ 3; letter 55 ข้อ 2 says the risk, measured in step 4).
A ticket with one question needs no code."""
import re

from wide_common import send, take

CODE = re.compile(r"(Q\d+)\s*[:：]\s*")

packet = take()
wide = packet["wide"]
w1 = {q["qid"]: q for q in wide["w1"]["questions"]}
tickets = {t["ticket"]: t for t in wide.get("tickets", [])}
by_q = {q: t for t in tickets.values() for q in t["qids"]}


def parts(text):
    """{code: words} of a text written "Q2: … Q3: …" ({} when it has no code)"""
    marks = list(CODE.finditer(text or ""))
    return {m.group(1): (text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else None]).strip(" ·;,")
            for i, m in enumerate(marks)}


def per_question(t):
    """{qid: result} of one ticket"""
    hit = next((x for x in t["tries"] if x.get("verified")), None)
    if t["desk"] == "ตลาด":
        last = t["tries"][-1] if t["tries"] else {}
        got = t["status"] == "ได้ผลตลาด"
        return {q: {"status": t["status"], "ticket": t["ticket"], **({"cards": last.get("sources", [])} if got else {})}
                for q in t["qids"]}
    if not hit:
        why = "; ".join(x.get("limitation") or x.get("quote_gap") or x.get("fetch_error") or "" for x in t["tries"]).strip("; ")
        return {q: {"status": t["status"], "ticket": t["ticket"], "history": why or "ค้นแล้วไม่ได้เอกสารที่ตรวจผ่าน"}
                for q in t["qids"]}
    card = hit["source_id"]
    if len(t["qids"]) == 1:
        q = t["qids"][0]
        # the code 3.7 was asked to write ("Q1: …") is no part of the fact
        return {q: {"status": "ได้บัตร", "ticket": t["ticket"], "cards": [card],
                    "fact": parts(hit.get("finding")).get(q) or hit.get("finding", "")}}
    said, short = parts(hit.get("finding")), parts(hit.get("limitation"))
    if not said:
        return {q: {"status": "ตอบบางส่วน ไม่ระบุข้อ", "ticket": t["ticket"], "checked": [card],
                    "history": "เอกสารตอบใบนี้ แต่ไม่ได้บอกว่าตอบข้อไหน"} for q in t["qids"]}
    out = {}
    for q in t["qids"]:
        if said.get(q):
            out[q] = {"status": "ได้บัตร", "ticket": t["ticket"], "cards": [card], "fact": said[q]}
        else:
            out[q] = {"status": "ค้นแล้วยังไม่มีคำตอบ", "ticket": t["ticket"], "checked": [card],
                      "history": short.get(q) or f"{card} ไม่ได้ตอบข้อนี้"}
    return out


results = {}
for t in tickets.values():
    pq = per_question(t)
    t["per_question"] = pq
    results.update(pq)

answers, usable, opened, gaps = [], [], [], []
cut = packet.get("evidence_team", {}).get("cutoff") or packet.get("run", {}).get("as_of")
for r in wide["w2"]["routes"]:
    q = w1.get(r["qid"], {})
    row = {"qid": r["qid"], "question": q.get("question"), "route": r["route"], "why": r["why"]}
    if r["route"] == "ใช้บัตรเดิม":
        row.update(status="ตอบแล้วจากบัตรเดิม", cards=r["cards"])
    elif r["route"] == "รอตามวัน":
        row.update(status="รอตามวัน", follow_up=r["wait"])
        opened.append({"qid": r["qid"], "follow_up": r["wait"]})
    elif r["route"] == "ส่งค้น":
        res = results.get(r["qid"]) or {"status": "ไม่มีใบงาน", "history": "5.2 ให้ส่งค้นแต่ไม่มีใบงานที่ถือข้อนี้"}
        row.update(res)
        if res["status"] == "รอตามวัน":
            opened.append({"qid": r["qid"], "follow_up": "ราคาหลังข่าวยังไม่ถึงเวลา (ใบ " + res.get("ticket", "") + ")"})
        elif res.get("cards"):
            src = packet["sources"]
            usable.append({"qid": r["qid"], "question": q.get("question"), "fact": res.get("fact", ""),
                           "cards": res["cards"],
                           "quote": " … ".join(src[c].get("excerpt", "") for c in res["cards"] if c in src),
                           "source": [src[c].get("url") for c in res["cards"] if c in src]})
        else:
            gaps.append({"qid": r["qid"], "question": q.get("question"),
                         "limit": f"เอกสารที่ตรวจถึงเวลาตัดข่าว ({cut}) ยังไม่ตอบข้อนี้" +
                                  (f": {res['history']}" if res.get("history") else ""),
                         "why": "5.2 ให้ส่งค้นเพราะขาดข้อนี้แล้วคนอ่านอาจเข้าใจผิด · ห้ามเขียนเหมือนรู้คำตอบ"})
    elif r["route"] == "ตัด":
        row.update(status="ตัด", cut_reason=r["cut_reason"])
    else:
        row.update(status="สำรอง ไม่ได้ค้น")
    answers.append(row)

wide.update(kind=wide["w2"]["kind"], short_reason=wide["w2"].get("short_reason"), answers=answers, usable=usable, open=opened, gaps=gaps,
            spent={"search_tickets": sum(t["desk"] == "ค้นเอกสาร" for t in tickets.values()),
                   "market_tickets": sum(t["desk"] == "ตลาด" for t in tickets.values()),
                   "document_searches": sum(len(t["tries"]) for t in tickets.values() if t["desk"] == "ค้นเอกสาร")})
for k in ("queue", "queue_last", "current", "stash"):
    wide.pop(k, None)
send("ส่งแฟ้มเข้า Part 2", packet)
