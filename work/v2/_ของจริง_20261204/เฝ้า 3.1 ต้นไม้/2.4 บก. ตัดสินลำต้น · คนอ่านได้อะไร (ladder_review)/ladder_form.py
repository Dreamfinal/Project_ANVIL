"""Form rules of the two thinking boxes of 🪜 บันไดคิด (owner 19 Nov 2026: a short headline, then what a professional
reporter asks next, one answer leading to the next question, until it is news a reader can act on).

ladder_plan  reads what is known, says which rung it is on (1 what is it · 2 who is hit · 3 what the numbers say ·
             4 why · 5 what the reader gets), and picks one move: lookup (one search, one source) · market (measure
             the whole group once) · finish
ladder_review the editor: what the reader learns that the headline did not say, only from checked evidence

Every move of the planner is written in follow_lead.thinking (the reporter's notebook), so the editor and the next
round see how one answer led to the next question. Built on Codex's lead_form.py (follow_lead, steps, market_question
are what 02 / 03 of the market desk already read).
"""
import json
import re
import sys
from pathlib import Path

MAX_LOOKUPS = 4
RUNGS = ["1 มันคืออะไร", "2 ใครโดนผลบ้าง", "3 ตัวเลขว่ายังไง", "4 ทำไม", "5 คนอ่านได้อะไร"]
stage, folder = sys.argv[1:3]
root = Path(folder)


def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))


job = read("_form_job.json")
name, = (n for n in job["inputs"]
         if n.endswith(".json") and not Path(n).name.startswith("_") and not n.endswith(".values.json"))
packet = read(name)
team = packet.setdefault("evidence_team", {})
team.setdefault("pitches", [])
team.setdefault("selected", [])
lead = team.setdefault("follow_lead", {"steps": []})
lead.setdefault("thinking", [])
steps = lead["steps"]
sources = packet["sources"]
planning = job["box_id"] == "ladder_plan"
verified = {s["review"]["source_id"] for s in steps
            if s.get("review", {}).get("verified") and s["review"].get("source_id") in sources}
# an original document (primary, its quote checked) that does not say when it came out: the editor's call from clues
# (owner 25 Nov 2026 "แก้มาเลยทั้ง3ข้อ": the Fed's own minutes PDF, monetary20261124a1.pdf, the attachment of the
# 24 Nov release, stayed a lead and the story was held for want of a checked document). Same rule as Part 2's 12.4
# (23 Nov): no date = the editor judges; a date after the cut-off still cuts (source_form never lets that one in)
undated = {s["review"]["source_id"] for s in steps
           if s.get("review", {}).get("lead") and s["review"].get("primary") and s["review"].get("date_note")
           and s["review"].get("source_id") in sources}


def codes(given):
    """the source codes of a list: an item "D9, D10" is the two codes D9 and D10 (round 5 of the ladder test: 12.2 wrote
    it and lost a round to the retry) when every part is a code of the file; any other item stays as it was written,
    and a code the file does not have is refused as before (a range "D9-D12" is never filled in). The Asian commas
    、，； part codes too (round 6: 12.2 wrote "D10、D11" and went back once). One code with a separator left at its end is
    that code (round 7: "D8," went back once); a code with words after it ("D8（調整後価格を含む）") is still refused"""
    out = []
    for g in given:
        g = str(g).strip()
        parts = [x for x in re.split(r"[,;\s、，；]+", g) if x]
        out.extend(parts if parts and all(x in sources for x in parts) else [g])
    return list(dict.fromkeys(out))


market_done = bool(team.get("chart_review"))

if stage == "before":
    fields = ("title", "issuer", "url", "excerpt", "capture_text", "text", "published_at", "date_note", "location", "role")
    docs = {k: {f: d[f] for f in fields if f in d} for k, d in sources.items()}
    visible = dict(
        headline=next((d.get("title") for d in sources.values() if d.get("role") == "original"), ""),
        documents=docs, verified_sources=sorted(verified),
        lead_sources=sorted(k for k, d in sources.items() if d.get("role") == "lead" and k not in undated),
        undated_sources=sorted(undated),
        notebook=lead["thinking"], lookups=[{"rung": s["request"].get("rung"), "question": s["request"]["question"],
                                             "query": s["request"]["query"], "verified": s.get("review", {}).get("verified", False),
                                             "lead": s.get("review", {}).get("lead", False),
                                             "finding": s.get("review", {}).get("finding", ""),
                                             "limitation": s.get("review", {}).get("limitation", ""),
                                             "source_id": s.get("review", {}).get("source_id")} for s in steps],
        lookups_left=max(0, MAX_LOOKUPS - len(steps)), market_left=0 if market_done else 1,
        market_result=team.get("chart_review"), cutoff=team.get("cutoff") or packet["run"]["as_of"],
        rungs=RUNGS,
    )
    if not planning:
        visible["planner_stop"] = lead.get("plan_stop")
    result = {"attach": [], "prompt": json.dumps(visible, ensure_ascii=False)}
else:
    answer = read("_form_answer.json")["record"]
    if planning:
        action, rung = answer["action"], answer["rung"]
        question, because = answer["question"].strip(), answer["because"].strip()
        basis = codes(answer["sources"])
        # Round 4 of the ladder test (owner 20 Nov 2026 "แก้ ก ข ค เลย"): a move this box cannot make goes back once with
        # the reason (the worker's retry), and the second answer that still cannot is stopped with the reason kept.
        # Round 3: eggs asked one more search with no source named (nothing had passed the check yet) and went to the
        # editor at rung 2 with 3 searches left, and no one could tell why (ผลตรวจรอบ3.md, ต้นเหตุ ค). A question needs
        # no proof (11.11 checks the answer): a lookup may name no source, but a source it names must be in the file.
        # Measuring the group still stands on a checked document or the original story.
        unknown = [k for k in basis if k not in sources]
        said = question and because
        if action == "lookup":
            why = (f"ค้นครบ {MAX_LOOKUPS} ครั้งแล้ว เลือก market หรือ finish" if len(steps) >= MAX_LOOKUPS
                   else f"sources มีรหัสที่ไม่มีในแฟ้ม {unknown} (ใช้ได้: {', '.join(sources)} หรือเว้นว่าง)" if unknown
                   else "lookup ต้องมี question because และ query" if not (said and answer["query"].strip()) else "")
        elif action == "market":
            base = verified | {k for k, d in sources.items() if d.get("role") == "original"}
            why = ("วัดตลาดไปแล้ว 1 ครั้ง เลือก lookup หรือ finish" if market_done
                   else f"sources มีรหัสที่ไม่มีในแฟ้ม {unknown}" if unknown
                   else "market ต้องมี question because และ cohort" if not (said and answer["cohort"])
                   else f"market ต้องอ้างเอกสารที่ตรวจแล้วหรือข่าวต้นทางใน sources อย่างน้อย 1 ฉบับ ({', '.join(sorted(base))})"
                   if not set(basis) & base else "")
        else:
            # finish names its sources too (round 5, owner 20 Nov 2026 "แก้ไขหน่อย": round 4's OPEC+ wrote "D9וק")
            why = f"sources มีรหัสที่ไม่มีในแฟ้ม {unknown} (ใช้ได้: {', '.join(sources)})" if unknown else ""
        # Round 7 (owner 20 Nov 2026 "เริ่มตามแผน", with Codex on round 6: the whale story spent its searches going back
        # to one report): a lookup says what the source it is after knows that the file and the searches before do
        # not (new_route). Left empty it goes back once; the second answer searches anyway, the gap kept in the notebook
        # (a reason left out is a flaw of the notebook, not a reason to stop the story).
        route = answer["new_route"].strip()
        gap = "lookup ต้องบอก new_route ว่าแหล่งที่จะไปเจอรู้อะไรที่เอกสารในแฟ้มและการค้นครั้งก่อนไม่รู้" \
            if action == "lookup" and not why and not route else ""
        if (why or gap) and job.get("attempt") == 1:
            (root / "_form_result.json").write_text(json.dumps({"retry": True, "error": "ทำตามที่ขอไม่ได้: " + (why or gap)},
                                                               ensure_ascii=False), encoding="utf8")
            sys.exit(0)
        dropped = []
        if action == "finish" and why:
            # the second answer still names a code the file does not have: it finishes, without that code
            dropped, basis, why = unknown, [k for k in basis if k in sources], ""
        lead["thinking"].append({"round": len(lead["thinking"]) + 1, "rung": rung, "known": answer["known"].strip(),
                                 "action": action, "question": question, "because": because, "sources": basis,
                                 **({"sources_dropped": dropped} if dropped else {}),
                                 "falsifier": answer["falsifier"].strip(), "new_route": route,
                                 **({"gap": gap} if gap else {}), "investor": answer["investor"].strip()})
        if action == "lookup" and not why:
            team["request"] = dict(desk="follow_lead", rung=rung, question=question, query=answer["query"].strip(),
                                   falsifier=answer["falsifier"], new_route=route, because=because, sources=basis,
                                   investor=answer["investor"])
            port = "ค้นตามคำถาม"
        elif action == "market" and not why:
            # 02 reads the question as it read it before round 7 (new_route is the planner's, for a lookup)
            lead["market_question"] = {**{k: v for k, v in answer.items() if k != "new_route"}, "sources": basis}
            port = "วัดตลาดทั้งกลุ่ม"
        else:
            # finish, or a move still not open on the second answer (why says what)
            lead["plan_stop"] = dict(rung=rung, reason=because, question=question, requested=action,
                                     lookups_left=max(0, MAX_LOOKUPS - len(steps)), market_done=market_done,
                                     **({"refused": why} if why else {}))
            port = "ส่ง บก. ตัดสิน"
    else:
        # an angle stands on something the digging checked, not on the headline alone. Round 3 of the ladder test
        # (owner 20 Nov 2026 "ทำมา กขคง"): a price move counts only when it is out of the stock's usual range
        # (03's unusual, |z| >= 2); a move in the usual range with no checked document is not an angle (round 2's
        # WWDC: Unity -1.94 points, usual ±7.4, kept as an angle though the editor wrote it was normal)
        review = team.get("chart_review") or {}
        rows = review.get("rows", [])
        odd = {c["target"] for c in review.get("comparisons", []) if c.get("unusual")}
        moved = {r["source_id"] for r in rows if r.get("state") == "matched" and r.get("source_id") in sources}
        unusual = {r["source_id"] for r in rows if r.get("source_id") in moved and r.get("symbol") in odd}

        def why_not(a):
            if not (a["finding"].strip() and a["investor"].strip() and a["sources"]):
                return "มุมไม่ครบ (ข้อค้นพบ สิ่งที่คนอ่านต้องคิด หรือที่มา)"
            if not all(k in sources for k in a["sources"] + a["basis_sources"]):
                return "อ้างรหัสเอกสารที่ไม่มีในแฟ้ม"
            # what the angle says it stands on must be that: a document the digging checked, or a move out of range
            base = set(a["basis_sources"])
            if a["basis"] == "ราคาขยับผิดปกติ":
                if base & unusual:
                    return None
                return "ราคาที่อ้างขยับในเกณฑ์ปกติของหุ้นตัวนั้น" if base & moved else "ไม่ได้อ้างราคาที่วัดได้"
            if base & (verified | dated(a)):
                return None
            if base & undated:
                return "เอกสารต้นทางที่ไม่บอกวันเผยแพร่ ต้องเขียนเบาะแสใน date_clues ว่ารู้ได้อย่างไรว่าออกก่อนวันตัดข้อมูล"
            return ("อ้างราคาเป็นเอกสาร: ราคาบอกแค่การขยับ" if base & moved
                    else "ไม่มีเอกสารที่ตรวจแล้วยืนยันผลกระทบ (ต้นฉบับข่าวหรือเบาะแสอย่างเดียวไม่พอ)")

        def dated(a):
            """the undated originals the editor dated from a clue in this angle (a clue for any other code is ignored)"""
            return {c["source"].strip() for c in a.get("date_clues") or []
                    if c["source"].strip() in undated and c["clue"].strip()}
        angles, rejected = [], []
        for a in answer["angles"]:
            a = {**a, "sources": codes(a["sources"]), "basis_sources": codes(a["basis_sources"])}
            why = why_not(a)
            if why:
                rejected.append({"finding": a["finding"], "sources": a["sources"], "reason": why})
            else:
                angles.append(a)
        # an undated original an angle stands on is evidence from here on: the writers and checkers of Part 2 follow
        # the editor (role supporting), and its clue goes with it so a writer can say how its date is known
        clued = {}
        for a in angles:
            for c in a.get("date_clues") or []:
                if c["source"].strip() in dated(a) and c["source"].strip() in a["sources"] + a["basis_sources"]:
                    clued.setdefault(c["source"].strip(), c["clue"].strip())
        for k, clue in clued.items():
            sources[k] = {**sources[k], "role": "supporting", "date_clue": clue}
        for s in steps:
            if s.get("review", {}).get("source_id") in clued:
                s["review"] = {**s["review"], "verified": True, "dated_by_editor": clued[s["review"]["source_id"]]}
        lead["editorial"] = dict(angles=angles, groups=answer["groups"], missing=answer["missing"],
                                 rungs_reached=answer["rungs_reached"], rejected_angles=len(rejected), rejected=rejected,
                                 lookups=len(steps), market=market_done)
        # what 7.1 and สูตร2 read from a team file: the checked source the angle stands on, and the questions asked
        used = {k for a in angles for k in a["sources"]}
        stood = [s for s in steps if s.get("review", {}).get("verified") and s["review"].get("source_id") in used]
        if stood:
            team["review"] = stood[0]["review"]
            team["pitches"].extend({"desk": "follow_lead", "pursue": False, "question": s["request"]["question"],
                                    "source": s["review"]["source_id"], "falsifier": s["request"]["falsifier"],
                                    "investor": s["request"]["investor"], "decision": s["review"].get("finding", ""),
                                    "query": ""} for s in stood)
        # 26 Nov 2026: no trial way out any more (2.5 ผลทดลองบันไดคิด is gone; 2.1 takes live stories only)
        if angles:
            port = "ส่งมุมที่เขียนได้"
        else:
            port = "พักมุมที่หลักฐานยังไม่พอ"
    result = {"port": port, "files": [{"name": "packet.json", "json": packet}]}

(root / ("_form_before.json" if stage == "before" else "_form_result.json")).write_text(
    json.dumps(result, ensure_ascii=False), encoding="utf-8")
