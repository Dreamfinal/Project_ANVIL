"""5.3 ส่งใบกิ่งทีละใบ (no AI): the branch's own way to the search team and the market desk, so a branch's ticket
never eats the trunk's 4 searches and its answer comes back to the branch, not to 2.2 (2.3 sends every answer to 2.2
and counts it in the trunk's notebook: letter 54, owner and Codex agreed 26 Nov 2026).

From 5.2 (port รับใบงานจาก 5.2): 5.2's tickets become the queue, then the first goes out.
Back from group 3 or 4 (port รับผลค้นของกิ่ง, through the IF gate 5.4: the file has wide_ticket at its top):
    the answer is moved off the trunk's places into wide.tickets[K].tries, then
    · document ticket: a checked document = ได้บัตร (5.5 says which question it answers) · only a lead, nothing found,
      or a document that would not open = one more try with spare_query on the same ticket when the story's document
      budget (MAX_DOC_ATTEMPTS) still has room after the tickets waiting, else ได้เบาะแส / ค้นไม่พบ
      (Codex 54 ข้อ 2: a lead is never a fact for the writers)
    · market ticket: the trunk's market slot was put aside before it went out and is put back now · compared /
      partial = ได้ผลตลาด · waiting = รอตามวัน · pass = ตลาดไม่วัด · anything else = วัดไม่ได้
Then the next ticket goes out, or the file goes to 5.5 when none is left.

A ticket goes the way the trunk's do (desk follow_lead: 3.7 may keep a report as a lead, never as evidence), with the
test of an answer written into the question both 3.1 and 3.7 read (Codex 54 ข้อ 1) and no falsifier for an open
question."""
from wide_common import MAX_DOC_ATTEMPTS, send, take

DONE = "ส่งรวมกิ่ง"
PORT = {"ค้นเอกสาร": "ส่งค้นเอกสาร", "ตลาด": "ส่งวัดตลาด"}
# the places of evidence_team / follow_lead a desk reads and writes: the trunk's own values there are put aside
# before a ticket goes out and put back when it returns (2.4 leaves its review in evidence_team.review for Part 2;
# the first off-factory test of 26 Nov lost it)
SEARCH_SLOTS = ("request", "review", "chosen", "alternates", "selection_reason", "hits", "hits_blocked", "document")
TRUNK_MARKET = ("market_question", "market_back")  # in follow_lead
TRUNK_CHART = ("chart_plan", "chart_review", "plan_issues")  # in evidence_team

packet = take()
wide = packet.get("wide")
if not wide or not wide.get("w2"):
    raise ValueError("แฟ้มนี้ยังไม่ผ่าน 5.2 คัดกิ่ง (ไม่มี wide.w2)")
team = packet.setdefault("evidence_team", {})
lead = team.setdefault("follow_lead", {})
team.setdefault("pitches", [])
tickets = {t["ticket"]: t for t in wide.setdefault("tickets", [])}


def question_text(t):
    asks = " · ".join(f"{q}: {wide['w1_q'].get(q, '')}" for q in t["qids"])
    return (f"{t['find']} || คำถามที่ใบนี้ต้องตอบ (ตอบแยกตามรหัส ขึ้นต้น finding และ limitation ด้วยรหัสคำถาม): {asks} || "
            f"ถือว่าตอบได้เมื่อ: {t['answered_when']} (คำตอบทางใดก็ได้ที่เอกสารบอก ไม่ต้องตรงกับที่เดาไว้)")


def doc_attempts():
    return sum(1 for t in tickets.values() if t["desk"] == "ค้นเอกสาร" for _ in t["tries"])


def waiting_docs():
    return sum(1 for k in wide["queue"] if tickets[k]["desk"] == "ค้นเอกสาร")


def out(t, attempt):
    """the ticket into the places the trunk's desks read, and the file out to that desk"""
    wide["current"] = {"ticket": t["ticket"], "attempt": attempt}
    packet["wide_ticket"] = t["ticket"]
    wide["stash"] = {"follow_lead": {k: lead.pop(k) for k in TRUNK_MARKET if k in lead},
                     "evidence_team": {k: team.pop(k) for k in SEARCH_SLOTS + TRUNK_CHART if k in team},
                     "pitches": len(team["pitches"])}
    if t["desk"] == "ค้นเอกสาร":
        team["request"] = {"desk": "follow_lead", "rung": "wide", "question": question_text(t),
                           "query": t["query"] if attempt == 1 else t["spare_query"], "because": t["who_changes"],
                           "investor": t["who_changes"], "sources": [],
                           "wide": {"ticket": t["ticket"], "qids": t["qids"], "attempt": attempt,
                                    "answered_when": t["answered_when"], "source_type": t["source_type"]}}
    else:
        base = [k for k, d in packet.get("sources", {}).items() if d.get("role") in ("original", "supporting")]
        lead["market_question"] = {"rung": "wide", "known": "", "action": "market", "question": question_text(t),
                                   "because": t["who_changes"], "sources": base, "query": "", "falsifier": "",
                                   "investor": t["who_changes"], "cohort": []}
    send(PORT[t["desk"]], packet)


def back():
    """the answer of the ticket that was out, off the trunk's places and into its tries · True = try it again"""
    cur = wide.pop("current")
    t = tickets[cur["ticket"]]
    packet.pop("wide_ticket", None)
    got = {k: team.pop(k) for k in SEARCH_SLOTS + TRUNK_CHART if k in team}
    got.update({k: lead.pop(k) for k in TRUNK_MARKET if k in lead})
    stash = wide.pop("stash", {})
    made = team["pitches"][stash.get("pitches", len(team["pitches"])):]
    del team["pitches"][stash.get("pitches", len(team["pitches"])):]
    lead.update(stash.get("follow_lead", {}))
    team.update(stash.get("evidence_team", {}))
    if t["desk"] == "ค้นเอกสาร":
        req, rv = got.get("request") or {}, got.get("review") or {}
        # 3.7's review whole (Part 2's door reads a branch's checked document the way it reads the trunk's lookups)
        t["tries"].append({"attempt": cur["attempt"], "query": req.get("query"), "search": req.get("search"),
                           "found": bool(rv), "pitches": made, **rv})
        if rv.get("verified"):
            t["status"] = "ได้บัตร"
            return False
        room = doc_attempts() + waiting_docs() < MAX_DOC_ATTEMPTS
        if cur["attempt"] == 1 and t["spare_query"].strip() and room:
            return True
        t["status"] = "ได้เบาะแส" if any(x.get("lead") for x in t["tries"]) else "ค้นไม่พบ"
        return False
    review, plan = got.get("chart_review") or {}, got.get("chart_plan")
    status = review.get("status")
    t["tries"].append({"attempt": 1, "chart_status": status, "chart_review": review, "chart_plan": plan, "pitches": made,
                       "sources": [r["source_id"] for r in review.get("rows", []) if r.get("source_id")]})
    t["status"] = {"compared": "ได้ผลตลาด", "partial": "ได้ผลตลาด", "waiting": "รอตามวัน",
                   "pass": "ตลาดไม่วัด"}.get(status, "วัดไม่ได้")
    return False


if packet.get("wide_ticket"):
    if not wide.get("current") or wide["current"]["ticket"] != packet["wide_ticket"]:
        raise ValueError(f"ผลที่กลับมา ({packet['wide_ticket']}) ไม่ใช่ใบที่ส่งออกไป ({(wide.get('current') or {}).get('ticket')})")
    again = back()
    if again:
        k = wide["queue_last"]
        out(tickets[k], 2)
        raise SystemExit
elif "queue" not in wide:
    w2 = wide["w2"]
    wide["w1_q"] = {q["qid"]: q["question"] for q in wide["w1"]["questions"]}
    wide["tickets"] = [{**t, "status": "รอส่ง", "tries": []} for t in w2["tickets"]]
    tickets = {t["ticket"]: t for t in wide["tickets"]}
    wide["queue"] = [t["ticket"] for t in wide["tickets"]]
else:
    raise ValueError("แฟ้มนี้ผ่าน 5.3 มาแล้ว และไม่ได้มีใบที่ส่งออกไปกลับมา (ส่งซ้ำ?)")

if wide["queue"]:
    k = wide["queue"].pop(0)
    wide["queue_last"] = k
    tickets[k]["status"] = "ส่งแล้ว"
    out(tickets[k], 1)
else:
    send(DONE, packet)
