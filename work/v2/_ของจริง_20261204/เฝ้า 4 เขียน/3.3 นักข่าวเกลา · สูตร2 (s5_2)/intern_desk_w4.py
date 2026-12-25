"""เฝ้า 4 copy (29 Nov 2026, owner: "ให้มี บก วางโครงให้ก่อน แล้วค่อยต่อนักเรียนสุตร 2 + เกลา" · "ถ้ามันไม่ผ่านกรรมการ
ให้มันวนกลับมาเกลา ตามเหตุผลที่กรรมการให้มา ... แก้วนได้ 3 รอบ"): the same rules as Part 2's intern_desk.py plus
- the fact file carries `plan` (1.1 บก.วางโครง's plan): the writer and the polisher read it as the story's spine
- a 6.4 REWORK record (3.5 กรรมการข่าว, rules w4_desk.py) after the last manuscript sends 3.2 a fixing round
  that follows the judge's notes; it is checked by 3.3 again, then judged again · since 30 Nov 2026 (owner: "ไม่ว่ามัน
  จะได้กี่คะแนนก็ตาม กรรมการจะส่งกลับ … วนจนครบ 3 รอบ") every story comes back after rounds 1 and 2 to win more points,
  whatever it got; the judge then lets out the best round (ROUNDS here is only for the wording, w4_desk.py decides)
Part 2's own file is not changed by this copy.

Group 3 of Part 2: the trained reporter (owner 25 Nov 2026: "ให้เอานักข่าวคนใหม่ที่ผ่านการเรียนเนี่ย ใช้เป็นของจริงไปเลย
… มันใช้สกิลเดียวกัน ในการ เขียน+เกลา … แยก 2 กล่อง กล่องนึงเขียนก่อน เขียนเสร็จ ก็ส่งไปอีกกล่องให้มันช่วยเกลาคำ").

One rules file for the three boxes, the box id says which:
- s5_1 · 3.1 นักข่าวเขียน   writes once from the fact file with the 100-chapter notebook (Codex's ฉบับ 6, Luna high)
- s5_2 · 3.2 นักข่าวเกลา    the same skill in a second chat: polishes the draft itself, then labels each paragraph
                            with the documents it rests on (the boxes after it check and track by those labels)
- s6_editor · 3.3 ตรวจตัวเลขเทียบแฟ้ม   numbers, names and dates of the polished story against the fact file only
                            ("ต้องเมคชัวว่าข้อมูลมันถูกตั้งแต่ต้นทาง แล้วนักเขียนเอามาเขียนผิด … ให้นักเขียนเขียนใหม่ ให้ตัวเลขตรง
                            กับต้นทาง"): a wrong one goes back to 3.2 with the list, at most 3 times between two judgements of 3.5
                            (owner 30 Nov 2026 "แก้ให้มันตรงสเปค": the count starts again when 3.5 sends the story
                            back · the rules count it, FIXES; the pipe's limit counts the whole story and is only the
                            last guard)

The file's records keep the old step names the boxes after these read: 6.1 the draft, 6.2 the manuscript (headline,
lead, body, refs, as_of, paragraph_map …), 6.3 the check that hands over accepted_story. Writing it once and
polishing it once is the method as learnt: no send-back on style, only on a fact copied wrong.

The writers see the facts the desks before them checked, in the sources' own words (5.5's cards from 2.2 ตรวจบัตร:
the quote, who said it, what kind of item, the document), never the Thai sentences those desks wrote (owner 25 Nov:
"เราจะส่งแบบดั้งเดิมไปจนถึงสถานีเขียน แล้วค่อยให้คนเขียน อ่าน+เขียนใหม่ ที่ตัวเขา"). The checker sees those too.

And the sources themselves (owner 27 Nov 2026: "นักเขียนไม่ได้อ่านข่าวต้นฉบับเลย มันอ่านแค่ฉบับที่ถูกย่อมา อันนี้ผิดคอนเซป
แน่นอน" · "ทาง ก ส่งต้นฉบับเต็ม"): 1.4 put each source's full text in the file (`full_text`, within a budget, the pages
left out said), and 3.1, 3.2 and 3.3 read it under "ต้นฉบับเต็ม" every time. The cards stay the spine of the story;
the full text gives the detail and the context, every number, name and date taken from it copied as it is there, and
3.3 checks against the cards or the full text. 3.2's rounds that fix numbers get it too, with its own labels of the
round before (the first test, 27 Nov 2026: without them a fixing round could not confirm or label a paragraph taken
from the full text, and held the BOT story and failed TILA's).
"""
import json
import re
import sys
from pathlib import Path

STEP = {"s5_1": "6.1", "s5_2": "6.2", "s6_editor": "6.3"}
SEND, HOLD = "ส่งเกลา", "พักงาน"            # 3.1
TO_CHECK = "ส่งตรวจตัวเลข"                  # 3.2
PASS, FIX = "ผ่าน", "แก้ตัวเลข"               # 3.3
FIX_ROUTE = "s6_editor:redo>s5_2:in"
STORY = ("headline", "lead", "body", "refs", "as_of")


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def input_files(root):
    job = read(root / "_form_job.json")
    paths = [(root / p).resolve() for p in job["inputs"]]
    require(all(p.is_file() and p.is_relative_to((root / "in").resolve()) for p in paths), "พาธไม่ตรงกับแฟ้มรับเข้า")
    require(job["box_id"] in STEP, "กติกานี้ใช้กับกล่อง 3.2 3.3 3.4 ของเฝ้า 4 เท่านั้น")
    ds = []
    for p in paths:
        if p.suffix.lower() != ".json" or p.name.startswith("_data") or p.name.endswith(".values.json"):
            continue
        x = read(p)
        if isinstance(x, dict) and isinstance(x.get("history"), list):
            ds.append(x)
    require(len(ds) == 1, "ต้องมีแฟ้มข่าวสะสมหนึ่งชิ้น")
    return STEP[job["box_id"]], ds[0]


def mine(d):
    """(index, record, row) of this run, story and case, in the file's order"""
    run, case = d["run"]["id"], d["active_case"]
    out = []
    for i, h in enumerate(d["history"]):
        if h.get("run_id", run) != run or h.get("event_key", d.get("event_key")) != d.get("event_key"):
            continue
        rows = [r for r in h.get("rows") or [] if isinstance(r, dict) and r.get("case", case) == case]
        if h.get("rows") and not rows:
            continue
        out.append((i, h, rows[0] if rows else {}))
    return out


def latest(d, step):
    found = [x for x in mine(d) if str(x[1].get("step")) == step]
    return found[-1] if found else None


def passed(d, step):
    x = latest(d, step)
    return x if x and x[1].get("status") == "PASS" and x[2] else None


NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
ROUNDS = 2  # 3.5's judgements of one story (w4_desk.py ROUNDS): the polisher is told which one it answers · คุณTop 1 ธ.ค. 2569 บ่าย: "1 รอบ" = ส่งกลับให้เขียนใหม่ 1 ครั้ง กรรมการจึงตัดสิน 2 ครั้ง แล้วเลือกฉบับดีสุด
FIXES = 3  # 3.4's send-backs to 3.3 between two judgements of 3.5: the next wrong check goes to พักงาน with its list
CHECKS = 3  # 3.4's checks between two judgements: from this one on, a card left out is not sent back (the story passes and says so)
UNUSED = "ข่าวยังไม่ได้ใช้ข้อเท็จจริงนี้ ซึ่งผลคัดหลักฐานของเฝ้า 3 ให้ใช้ได้ · เติมลงในข่าว"


def numbers(s):
    return {n.replace(",", "") for n in NUMBER.findall(s if isinstance(s, str) else "")}


def unused_cards(d, story):
    """the cards 2.2 let this story use that it leaves out (owner 25 Nov 2026 night, "อุดรูที่ 1": a rerun of the
    energy story dropped Ofgem's electricity +19% card, which the run before had used) · a card with numbers is used
    when all its numbers are in the story (a year also as its Buddhist-era year, +543) · a card with none, when 3.2
    labelled a paragraph with it · only the cards of writing_scope.claim_ids when 2.2 named them"""
    row = passed(d, "5.5")[2]
    allowed = [a for a in row.get("allowed") or [] if isinstance(a, dict) and a.get("id")]
    scope = (row.get("writing_scope") or {}).get("claim_ids") or []
    if scope:
        allowed = [a for a in allowed if a["id"] in scope]
    have = numbers(story_text(story))
    labelled = {c for x in story.get("paragraph_map") or [] for c in x.get("claim_ids") or []}
    out = []
    for a in allowed:
        if headline_card(d, a):
            continue  # only a source's own headline: never sent back as a fact the story left out
        need = numbers(a.get("phrase"))
        if need:
            used = all(n in have or (re.fullmatch(r"\d{4}", n) and str(int(n) + 543) in have) for n in need)
        else:
            used = a["id"] in labelled
        if not used:
            out.append(a)
    return out


def headline_card(d, a):
    """a card whose quote is only the headline of its own source ("ข่าวหุ้นธุรกิจออนไลน์ใช้พาดหัวว่า …"): the run of
    27 Nov 2026 sent the BOT story back for leaving it out, and the writers copied the outlet's headline into the story
    (owner: "แก้ต่อทั้ง 3 จุด") · not a fact of the story, so never forced in and never to be copied"""
    q = re.sub(r"\s+", "", str(a.get("quote") or ""))
    sid = str(a.get("source_id") or (a.get("refs") or [""])[0] or "").split(" ")[0]
    title = re.sub(r"\s+", "", str(((d.get("sources") or {}).get(sid) or {}).get("title") or ""))
    return bool(q) and q == title


def card_ids(row):
    return {i for a in row.get("allowed") or [] if isinstance(a, dict) for i in (a.get("ids") or [a.get("id")]) if i}


def facts(d, checker=False, full=False):
    """the fact file: 5.5's cards in the sources' own words, the documents, the date the story is told at · full =
    with the sources' full text (1.4's `full_text`)"""
    got = passed(d, "5.5")
    require(got, "ยังไม่มีบัตรข้อเท็จจริงที่ผ่านผลคัดหลักฐานของเฝ้า 3")
    row = got[2]
    docs = {}
    for sid, s in (d.get("sources") or {}).items():
        if not isinstance(s, dict):
            continue
        doc = {k: s[k] for k in ("title", "issuer", "url") if s.get(k)}
        if s.get("editor_dating"):
            # no date of its own: the 12.4 editor judged it current from clues (owner 23 Nov), so no date is told
            doc["วันที่"] = "ไม่มีวันเผยแพร่ · บก. ตัดสินว่าเป็นเรื่องปัจจุบัน · ห้ามบอกวันที่ของเอกสารนี้"
        elif s.get("published_at"):
            doc["วันที่เผยแพร่"] = s["published_at"]
        docs[sid] = doc
    cards = []
    for a in row.get("allowed") or []:
        if not isinstance(a, dict):
            continue
        c = {"id": a.get("id"), "ผู้พูด": a.get("owner"), "ชนิดของข้อ": a.get("kind"),
             "เอกสาร": a.get("source_id") or (a.get("refs") or [None])[0], "พิกัด": a.get("refs")}
        if isinstance(a.get("quote"), str) and a["quote"].strip():
            c["ต้นฉบับ"] = a["quote"]
        if checker or not c.get("ต้นฉบับ"):
            # the checker reads what 2.2 approved the item to mean beside the quote; a writer only when there is no quote
            c["ความหมายที่ตรวจแล้ว"] = a.get("phrase")
            if checker:
                for k, label in (("applies_to", "ใช้กับใคร"), ("condition", "เงื่อนไข")):
                    if isinstance(a.get(k), str) and a[k].strip():
                        c[label] = a[k]
        if headline_card(d, a):
            c["หมายเหตุ"] = "เป็นแค่พาดหัวของแหล่ง ไม่ใช่ข้อเท็จจริงของเรื่อง · ไม่ต้องใช้ และห้ามลอกพาดหัวนี้ลงในข่าว"
        cards.append({k: v for k, v in c.items() if v})
    ws = row.get("writing_scope") or {}
    # what Part 1's wide station (group 5) searched for this reader and found no answer to (owner and Codex 26 Nov 2026,
    # letters 54–55: "บอกฝ่ายเขียนเฉพาะช่องว่างที่อาจทำให้เขียนฟันธงผิด") · the door (2.1) keeps it in news_assignment.wide
    wide = (d.get("news_assignment") or {}).get("wide") or {}
    gaps = [{"คำถาม": g.get("question"), "ขอบเขตที่ยืนยันได้": g.get("limit")}
            for g in wide.get("gaps") or [] if isinstance(g, dict)]
    # a wide question whose claim 2.2 cut (the first end-to-end run, 26 Nov 2026: TILA's consumer-leasing question was
    # answered by the 2026 notice, 2.2 omitted C4 as the wrong year, and the writers were never told it was still open)
    kept = card_ids(row) | {str(c) for c in ws.get("claim_ids") or []}
    why = {str(o.get("id")): str(o.get("reason") or "") for o in row.get("omit") or [] if isinstance(o, dict)}
    for a in wide.get("answered") or []:
        cid = str(a.get("claim_id") or "")
        if cid and not any(k == cid or k.startswith(cid + ".") for k in kept):
            gaps.append({"คำถาม": a.get("question"),
                         "ขอบเขตที่ยืนยันได้": "หลักฐานที่ค้นมาไม่ผ่านผลคัดหลักฐานของเฝ้า 3" + (f": {why[cid]}" if why.get(cid) else "")})
    # who the story touches (Part 1's 12.4 editor, news_assignment.investor) and how 2.2 wants the headline: the
    # writers never saw either, and no story of 26 Nov said who is affected (owner 26 Nov 2026, after the map of what
    # each station reads on 2.3's raw-news page: "ส่งให้นักเขียนเห็น") · desks' Thai sentences, so labelled as the
    # angle, not as checked facts: the cards above stay the only facts · a guide to which facts to tell, never words
    # to copy (the stories of 27 Nov 2026 ended on the editor's "ผู้ลงทุน…ควรดูต่อว่า…" as the writer's own advice;
    # owner: "ปรับตามนี้", the closing told by status, next step and what is still unknown)
    out = {"รายงาน ณ": d["run"]["as_of"], "เขตเวลา": d["run"].get("timezone"), "ชนิดข่าว": ws.get("kind"),
           "คำถามของผู้อ่าน": (d.get("news_assignment") or {}).get("reader_question"),
           "ใครได้รับผล (มุมที่ใบงานและผลคัดหลักฐานของเฝ้า 3 ตั้งไว้ · ใช้เลือกว่าจะเล่าข้อเท็จจริงข้อไหน ห้ามลอกเป็นคำแนะนำหรือรายการที่ควรติดตาม"
           " · เขียนได้เท่าที่ข้อเท็จจริงที่ตรวจแล้วรองรับ)":
               (d.get("news_assignment") or {}).get("investor"),
           # for the headline and the lead together (27 Nov 2026: TILA's condition asked for the exceptions, and the
           # headline grew to 132 characters; owner "แก้ต่อทั้ง 3 จุด")
           "เงื่อนไขพาดหัวและความนำ (จากผลคัดหลักฐานของเฝ้า 3 · ทำให้ครบในพาดหัวกับความนำรวมกัน · พาดหัวไม่เกินราว 90 ตัวอักษร"
           " มีแค่สิ่งที่เปลี่ยนกับตัวเลขหลัก ข้อยกเว้นและเงื่อนไขยาวอยู่ในความนำ)": row.get("headline_condition"),
           "ข้อเท็จจริงที่ตรวจแล้ว": cards, "เอกสาร": docs,
           "ข้อที่ค้นแล้วยังไม่มีคำตอบ (ห้ามเขียนเหมือนรู้คำตอบ ถ้าผู้อ่านต้องรู้ให้บอกว่ายังไม่มีข้อมูล)": gaps}
    if d.get("plan") and not checker:
        out["โครงข่าวจาก บก.วางโครง (แกนข่าว คำถาม ประเด็นบังคับ และลำดับที่เสนอ · ถ้อยคำ พาดหัว และลำดับรายละเอียดเลือกเองได้"
            " · ข้อเท็จจริงทุกข้อยังต้องมาจากบัตรหรือต้นฉบับเต็ม)"] = d["plan"]
    if full:
        # each source as 1.4 put it in: its text, or why there is none, and what was cut to fit
        out["ต้นฉบับเต็ม (ข้อความของแหล่งตามรหัสเอกสาร · ใช้เติมรายละเอียดและบริบท · ตัวเลข ชื่อ วันที่ ต้องตรงตามนี้)"] = {
            sid: {k: v for k, v in s.items() if k in ("ชื่อ", "สถานะ", "เหตุ", "ที่ตัดออก", "คุณภาพข้อความ", "ข้อความ")}
            for sid, s in (d.get("full_text") or {}).items() if isinstance(s, dict)}
    return {k: v for k, v in out.items() if v}


def story_text(row):
    return row["headline"] + "\n\n" + "\n\n".join(row["body"])


KEEP = 0.85  # 3.2's polish keeps at least this much of what it was given (headline + paragraphs, characters)
TRIES = 3  # the box's tries: the last one is not sent back for being short
ATTEMPT = 1  # this job's try (from _form_job.json, set in after)


def length(row):
    return len(row.get("headline") or "") + sum(len(p) for p in row.get("body") or [])


def parse_story(text):
    """'พาดหัวหนึ่งบรรทัด เว้นบรรทัดแล้วตามด้วยเนื้อข่าว' (the skill's own answer) → headline, paragraphs"""
    require(isinstance(text, str) and text.strip(), "ไม่มีข่าวในคำตอบ")
    lines = text.strip().replace("\r\n", "\n").split("\n")
    headline = lines[0].strip().lstrip("#").strip()
    paras, cur = [], []
    for line in lines[1:]:
        if line.strip():
            cur.append(line.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    require(headline and len(headline) <= 200, "บรรทัดแรกต้องเป็นพาดหัวหนึ่งบรรทัด ไม่เกิน 200 ตัวอักษร")
    require(len(paras) >= 2, "เนื้อข่าวต้องมีอย่างน้อยสองย่อหน้า เว้นบรรทัดระหว่างย่อหน้า")
    return headline, paras


def record(d, step, status, nxt, row, issues):
    prev = latest(d, step)
    rev = int((prev[1].get("revision") if prev else 0) or 0) + 1
    return {"run_id": d["run"]["id"], "step": step, "revision": rev, "status": status, "next": nxt,
            "rows": [{**row, "case": d["active_case"]}], "issues": issues}


def judging(d):
    """3.5 กรรมการข่าว's notes when it sent the story back (6.4 REWORK) and 3.2 has not answered it yet (เฝ้า 4)"""
    judge, manuscript = latest(d, "6.4"), latest(d, "6.2")
    if judge and manuscript and judge[0] > manuscript[0] and judge[1].get("status") == "REWORK":
        return judge[2].get("notes") or {}
    return None


def this_round(d, step):
    """records of this step since 3.5 last sent the story back (all of them before its first judgement)"""
    judge = latest(d, "6.4")
    return [x for x in mine(d) if str(x[1].get("step")) == step and (judge is None or x[0] > judge[0])]


def fixing(d):
    """3.3's list when it sent the manuscript back and 3.2 has not answered it yet"""
    check, manuscript = latest(d, "6.3"), latest(d, "6.2")
    if check and manuscript and check[0] > manuscript[0] and check[1].get("status") == "REWORK":
        return check[2].get("mismatches") or []
    return None


# ------------------------------------------------------------------ before: what the AI reads after AGENTS.md
def before(root):
    step, d = input_files(root)
    fix = fixing(d) if step == "6.2" else None
    # the full text: the writer, every polish (it labels each paragraph by the source it rests on) and the checker
    data = {"แฟ้มข้อเท็จจริง": facts(d, checker=step == "6.3", full=True)}
    if step in ("6.1", "6.2"):
        data["ข้อกำหนดของฉบับเผยแพร่"] = 'สำนักข่าวทุกแห่งเราไม่เอ่ยถึงเลย (คุณTop 1 ธ.ค. 2569) ทั้งไทยและต่างประเทศ ทั้งชื่อเต็ม ชื่อย่อ ชื่อเว็บ และลิงก์ เช่น RYT9 อินโฟเควสท์ Thai PBS รอยเตอร์ บลูมเบิร์ก CNA ใช้กับพาดหัว ทุกย่อหน้า คำโปรย และทุกรอบแก้ ห้ามใช้คำเลี่ยงอย่าง “สื่อรายงานว่า” “มีรายงานว่า” “ตามรายงานข่าว” ส่วนป้ายแหล่งในแฟ้มภายในให้เก็บไว้ตามเดิม · ข้อเท็จจริง ตัวเลข และคำกล่าวที่สำนักข่าวรายงาน ใช้เขียนข่าวได้ เมื่อข่าวนั้นระบุว่าใครพูด ใครทำ หรือมาจากเอกสารใด ให้เล่าเหตุการณ์ตรง ๆ แล้วอ้างผู้พูด หน่วยงาน บริษัท หรือเอกสารนั้น เช่น “นาย ก. ผู้ว่าการ รฟท. กล่าวว่า…” ไม่ใช่ “RYT9 รายงานว่า นาย ก. กล่าว…” · คำให้สัมภาษณ์ที่สื่อนำมาลง เขียนว่าผู้พูด “กล่าว” หรือ “ระบุ” ได้ แต่ห้ามบอกว่าให้สัมภาษณ์กับใคร และห้ามเขียนให้เข้าใจว่าเราไปสัมภาษณ์ ลงพื้นที่ หรือได้เอกสารมาเอง คงสถานะของคำกล่าวไว้ คำกล่าวอ้าง ข้อกล่าวหา และคำปฏิเสธยังเป็นของผู้พูด ไม่ใช่ข้อเท็จจริง · ข้อมูลสาธารณะที่ข่าวรายงาน เช่น ราคาหุ้น รายการซื้อขาย BIG LOT ผลประกอบการ หรือสถิติทางการ ให้เล่าเป็นข้อเท็จจริง และบอกเจ้าของข้อมูลตามที่ข่าวระบุ เช่น ข้อมูลตลาดหลักทรัพย์ฯ หรืองบการเงินของบริษัท ไม่ต้องรอเอกสารอื่นมายืนยันซ้ำ · ข้อที่บอกเจ้าของไม่ได้นอกจากสำนักข่าวเอง เช่น สิ่งที่นักข่าวของสำนักนั้นสังเกตหรือค้นพบเอง ให้ตัดข้อนั้น · การที่มีแหล่งเป็นข่าวของสำนักข่าวแห่งเดียว ไม่ใช่เหตุให้พักงาน · ถ้าเฉพาะประเด็นเสริมในแผนยังเล่าไม่ได้ ให้เปลี่ยนมุมเป็นข้อที่เล่าได้และเขียนต่อ ใช้ประกาศกำหนดการเป็นข่าวกำหนดการได้แม้เหตุการณ์ยังไม่เกิด คำพูดประกอบและเป้าความยาวใช้เท่าที่หลักฐานรองรับ'
    if step == "6.2":
        if fix is not None:
            data["งานรอบนี้"] = "แก้ตัวเลขตามใบแก้จาก 3.4 ให้ตรงแฟ้มข้อเท็จจริง ส่วนอื่นของข่าวคงไว้ตามฉบับที่เกลาแล้ว"
            if any(w.get("unused") for w in fix):
                data["งานรอบนี้"] += (" · ใบแก้ที่บอกว่ายังไม่ได้ใช้ ให้เติมข้อเท็จจริงนั้นลงในข่าวตามบัตรของมัน"
                                     " (ใส่ในย่อหน้าที่เข้ากันหรือเพิ่มย่อหน้า) และติดป้ายรหัสบัตรนั้นที่ย่อหน้านั้น")
            data["ใบแก้ตัวเลขจาก 3.4"] = fix
            # what it labelled each paragraph last time: kept for the paragraphs it does not change
            data["ป้ายแหล่งของฉบับที่เกลาแล้ว (ย่อหน้าที่ไม่ได้แก้ให้คงป้ายเดิม)"] = [
                {k: x.get(k) for k in ("paragraph", "source_refs", "claim_ids")}
                for x in latest(d, "6.2")[2].get("paragraph_map") or []]
            text ="ฉบับที่เกลาแล้ว (ส่งกลับมาแก้ตัวเลข)\n" + story_text(latest(d, "6.2")[2])
        elif judging(d) is not None:
            notes = judging(d)
            judged = len([x for x in mine(d) if str(x[1].get("step")) == "6.4"])
            data["งานรอบนี้"] = (f"กรรมการข่าวให้ฉบับที่เกลาแล้ว {notes.get('Final Score', '?')} คะแนน (ตัดสินแล้ว {judged} จาก {ROUNDS} รอบ)"
                                 f" และส่งกลับมาให้ทำคะแนนเพิ่ม · กรรมการส่งทุกข่าวกลับจนครบ {ROUNDS} รอบไม่ว่าจะได้กี่คะแนน"
                                 " แล้วเลือกฉบับคะแนนสูงสุด · แก้ตาม Priority Fix, Gatekeeper ที่ทำให้ถูกเพดาน และวิธีแก้ของเกณฑ์"
                                 "ที่ยังเก็บคะแนนเพิ่มได้มากที่สุด เท่าที่แฟ้มข้อเท็จจริงและต้นฉบับเต็มรองรับ · คงส่วนที่ได้คะแนนดีอยู่แล้วไว้"
                                 " · ห้ามเติมข้อเท็จจริงนอกแฟ้ม · ติดป้ายแหล่งใหม่ทั้งชิ้น")
            data["ผลประเมินจากกรรมการข่าว"] = notes
            data["ป้ายแหล่งของฉบับที่เกลาแล้ว (ย่อหน้าที่ไม่ได้แก้ให้คงป้ายเดิม)"] = [
                {k: x.get(k) for k in ("paragraph", "source_refs", "claim_ids")}
                for x in latest(d, "6.2")[2].get("paragraph_map") or []]
            text = "ฉบับที่เกลาแล้ว (กรรมการข่าวส่งกลับให้แก้)\n" + story_text(latest(d, "6.2")[2])
        else:
            draft = passed(d, "6.1")
            require(draft, "ยังไม่มีร่างจาก 3.2 นักข่าวเขียน")
            text = "ร่างที่ต้องเกลา\n" + story_text(draft[2])
    elif step == "6.3":
        m = passed(d, "6.2")
        require(m, "ยังไม่มีข่าวที่เกลาแล้วจาก 3.3")
        row = m[2]
        data["ข่าวที่ต้องตรวจ"] = {"ฉบับ": m[1]["revision"], "พาดหัว (ที่ 0)": row["headline"],
                                  "ย่อหน้า": [{"ที่": i, "ข้อความ": p} for i, p in enumerate(row["body"], 1)],
                                  "ป้ายแหล่งของคนเกลา": [{k: x[k] for k in ("paragraph", "claim_ids", "source_refs")}
                                                        for x in row.get("paragraph_map") or []]}
        text = ""
    else:
        text = ""
    prompt = json.dumps(data, ensure_ascii=False, indent=1) + ("\n\n" + text if text else "")
    # 700 KB: 1.4's full text is at most 100,000 characters, ~300 KB of Thai, beside the cards (was 300 KB before it)
    require(len(prompt.encode()) <= 700 * 1024, "ข้อมูลเกินงบ 700 KB")
    return {"attach": [], "facts": {"step": step}, "prompt": prompt}


# ------------------------------------------------------------------ after: check the answer, write the record
def hold_reason(a):
    why = str((a.get("record") or {}).get("hold_reason") or "").strip()
    require(why, "ส่งพักงานต้องบอกเหตุผล")
    return why


# ตรวจเฉพาะข้อความที่จะเผยแพร่ เก็บบัตร ป้ายแหล่ง และต้นฉบับไว้ตรวจย้อนหลัง
def relay_credit(d, text):
    import unicodedata
    text = re.sub(r"[\u200b\ufeff]", "", unicodedata.normalize("NFKC", text))
    names = [r"ryt\s*9(?:\.com)?", r"อาร์วายที\s*(?:9|ไนน์)", r"อินโฟเควส(?:ท์|ท)?", r"infoquest",
             r"CNN", r"ซีเอ็นเอ็น", r"Reuters", r"รอยเตอร์(?:ส)?", r"Bloomberg", r"บลูมเบิร์ก",
             r"Associated\s+Press", r"เอพี", r"CNBC", r"BBC", r"บีบีซี", r"Newsquawk"]
    origin = (d.get("sources") or {}).get("D1") or {}
    for part in re.split(r"\s*[/|·]\s*", origin.get("issuer") or ""):
        name = re.sub(r"^(?:ข่าวต้นทาง\s*|สำนักข่าว\s*)", "", part).strip()
        if part.strip().startswith("สำนักข่าว") and 3 <= len(name) <= 60:
            names.append(re.escape(name))
    media = r"(?<![A-Za-z0-9])(?:สำนักข่าว\s*)?(?:" + "|".join(names) + r")(?![A-Za-z0-9])"
    attributing = r"(?:ได้\s*)?(?:รายงาน|ระบุ|เผย(?:แพร่)?|เปิดเผย|นำเสนอ|อ้าง|สัมภาษณ์)"
    credit = re.search(media + r"\s*" + attributing
                       + r"|(?:ตามรายงาน(?:ข่าว)?(?:ของ|จาก)?|(?:ข่าว|รายงาน|ข้อมูล)(?:ของ|จาก)|กล่าว(?:กับ|ผ่าน)|ให้สัมภาษณ์(?:กับ|แก่|ผ่าน)?|กล่าวในข่าว)\s*" + media
                       + r"|(?:สำนักข่าว|สื่อต่างประเทศ|สำนักข่าวต่างประเทศ|สื่อหลายสำนัก|สื่อ)\s*รายงานว่า", text, re.I)
    if credit:
        return credit.group()
    # the outlets the packs bring in most, named with no credit verb at all (owner 1 Dec 2026: "เราจะไม่เอ่ยถึงเลย")
    bare = re.search(r"(?<![A-Za-z0-9])(?:ryt\s*9(?:\.com)?|อาร์วายที\s*(?:9|ไนน์)|อินโฟเควส(?:ท์|ท)?|infoquest)(?![A-Za-z0-9])", text, re.I)
    return bare.group() if bare else None

def check_public_credit(step, d, a):
    record = a.get("record") or {}
    headline, paragraphs = parse_story(record.get("story"))
    fields = [("พาดหัว", headline), *[(f"ย่อหน้า {i}", p) for i, p in enumerate(paragraphs, 1)]]
    if step == "6.2":
        fields.append(("คำโปรย", str((record.get("labels") or {}).get("seo_description") or "")))
    for field, text in fields:
        phrase = relay_credit(d, text)
        if phrase:
            # owner 1 Dec 2026 evening: news outlets are never named, what they report is told by its own speaker
            return (f"{field} ยังเอ่ยถึงสื่อ «{phrase}» เราไม่เอ่ยถึงสำนักข่าวเลย เอาชื่อสื่อออก แล้วเล่าเหตุการณ์ตรง ๆ "
                    "โดยอ้างผู้พูด หน่วยงาน บริษัท หรือเอกสารที่ข่าวนั้นระบุ คงสถานะคำกล่าว (คำกล่าวอ้างยังเป็นของผู้พูด) "
                    "ห้ามเขียนให้เหมือนเราสัมภาษณ์เอง ข้อที่บอกเจ้าของไม่ได้นอกจากสื่อเองให้ตัด")
    return None


def write_draft(d, a):
    if a["port"] == HOLD:
        return HOLD, record(d, "6.1", "HOLD", "HOLD", {}, [hold_reason(a)])
    if not passed(d, "5.5"):
        return HOLD, record(d, "6.1", "HOLD", "HOLD", {}, ["ไม่มีบัตรข้อเท็จจริงที่ผ่านของเรื่องนี้"])
    headline, body = parse_story(a["record"]["story"])
    return SEND, record(d, "6.1", "PASS", "6.2", {"headline": headline, "body": body, "as_of": d["run"]["as_of"]}, [])


def write_manuscript(d, a):
    if a["port"] == HOLD:
        return HOLD, record(d, "6.2", "HOLD", "HOLD", {}, [hold_reason(a)])
    if fixing(d) is None and not passed(d, "6.1"):
        return HOLD, record(d, "6.2", "HOLD", "HOLD", {}, ["ไม่มีร่างที่ผ่านจาก 3.2"])
    rec = a["record"]
    headline, body = parse_story(rec["story"])
    # polishing is not cutting (27 Nov 2026: 3.2's first polish cut 3.1's draft by 20–35% on every story, e.g. the BOT
    # story 2,270 → 1,482 characters, after 3.1 was taught to write deep from the full text; owner "กัน 2.2 ตัดเนื้อ")
    # · against the draft, or the polished story a fixing round starts from · the last try the box allows passes with
    # its length said, so a story is never lost for being short
    again = fixing(d) is not None or judging(d) is not None  # a round that starts from the polished story
    base = latest(d, "6.2")[2] if again else passed(d, "6.1")[2]
    was, now = length(base), len(headline) + sum(len(p) for p in body)
    if now < was * KEEP:
        require(ATTEMPT >= TRIES, f"ฉบับเกลายาว {now:,} ตัวอักษร สั้นกว่า{'ฉบับก่อน' if again else 'ร่าง'} "
                                  f"{was:,} ตัวอักษรเกิน {round((1 - KEEP) * 100)}% · เกลาคำ ไม่ตัดเนื้อ: คงข้อเท็จจริง ตัวเลข "
                                  "คำพูด และรายละเอียดทุกข้อของร่างไว้ ตัดได้แค่ข้อที่ซ้ำ ข้อที่ผิดจากแฟ้มหรือต้นฉบับ และความเห็นของคนเขียน "
                                  "ส่งข่าวทั้งชิ้นใหม่ในคำตอบเดียว")
    labels = rec.get("labels") or {}
    marks = labels.get("paragraphs") or []
    require([m.get("paragraph") for m in marks] == list(range(1, len(body) + 1)),
            f"ป้ายแหล่งต้องมีครบทุกย่อหน้า 1 ถึง {len(body)} ตามลำดับ ย่อหน้าละหนึ่งป้าย")
    sources, ids = d.get("sources") or {}, card_ids(passed(d, "5.5")[2])
    refs = []
    for m in marks:
        require(m.get("source_refs") and all(isinstance(r, str) and r.split(" ")[0] in sources for r in m["source_refs"]),
                f"ย่อหน้า {m['paragraph']}: ป้ายแหล่งต้องเป็นรหัสเอกสารในแฟ้ม เช่น D2 หรือ D2 หน้า 4")
        require(set(m.get("claim_ids") or []) <= ids, f"ย่อหน้า {m['paragraph']}: รหัสข้อเท็จจริงไม่อยู่ในบัตรที่ตรวจแล้ว")
        refs += [r.split(" ")[0] for r in m["source_refs"]]
    seo = str(labels.get("seo_description") or "").strip()
    require(seo and len(seo) <= 300, "คำอธิบายหน้าเว็บหนึ่งประโยค ไม่เกิน 300 ตัวอักษร")
    row = {"headline": headline, "lead": body[0], "body": body, "refs": list(dict.fromkeys(refs)), "as_of": d["run"]["as_of"],
           "paragraph_map": [{"paragraph": m["paragraph"], "text": body[m["paragraph"] - 1], "claim_ids": m.get("claim_ids") or [],
                              "source_refs": m["source_refs"]} for m in marks],
           "headline_edit": None, "callout": None, "sections": [], "seo_description": seo, "summary_paragraph": len(body)}
    return TO_CHECK, record(d, "6.2", "PASS", "6.3", row, [])


def write_check(d, a):
    m = passed(d, "6.2")
    if a["port"] == HOLD or not m:
        why = hold_reason(a) if a["port"] == HOLD else "ไม่มีข่าวที่เกลาแล้วให้ตรวจ"
        return HOLD, record(d, "6.3", "HOLD", "HOLD", {"verdict": "HOLD", "reason": why}, [why])
    story, rec = m[2], a["record"]
    wrong = rec.get("mismatches") or []
    for w in wrong:
        n = w.get("paragraph")
        require(type(n) is int and 0 <= n <= len(story["body"]), "ใบแก้ชี้ย่อหน้าที่ไม่มี (0 คือพาดหัว)")
        part = story["headline"] if n == 0 else story["body"][n - 1]
        require(isinstance(w.get("text"), str) and w["text"].strip() and w["text"] in part,
                f"ใบแก้ต้องคัดข้อความที่ผิดมาตรงตัวจาก{'พาดหัว' if n == 0 else 'ย่อหน้า ' + str(n)}")
        require(str(w.get("file_says") or "").strip(), "ใบแก้ต้องบอกว่าแฟ้มเขียนไว้ว่าอะไร")
    reason = str(rec.get("reason") or "").strip()
    require(reason, "บอกเหตุผลของผลตรวจ")
    if a["port"] == PASS:
        require(not wrong, "ส่งผ่านไม่ได้เมื่อยังมีจุดที่ไม่ตรงแฟ้ม")
    else:
        require(wrong, "ส่งกลับแก้ต้องมีจุดที่ไม่ตรงแฟ้มอย่างน้อยหนึ่งจุด")
    port, limits = a["port"], ""
    checks = this_round(d, "6.3")
    sent_back = sum(1 for x in checks if x[1].get("status") == "REWORK")
    if port == PASS:
        # every card 2.2 checked is in the story (owner 25 Nov 2026 night, "อุดรูที่ 1") · a left-out one goes back to
        # 3.2 like a wrong number, but not from the CHECKS-th check of the round on: then the story passes and says so
        left = unused_cards(d, story)
        if left and len(checks) + 1 < CHECKS and sent_back < FIXES:
            port, reason = FIX, "ข่าวยังไม่ได้ใช้ข้อเท็จจริงที่ผลคัดหลักฐานของเฝ้า 3 ให้ใช้ได้: " + ", ".join(x["id"] for x in left)
            wrong = [{"paragraph": None, "text": "", "file_says": f"{x.get('phrase') or x.get('quote')} ({x['id']})",
                      "card_id": x["id"], "unused": True, "why": UNUSED} for x in left]
        elif left:
            limits = "ข้อเท็จจริงที่ผลคัดหลักฐานของเฝ้า 3 ให้ใช้ได้แต่ข่าวไม่ได้ใช้: " + ", ".join(x["id"] for x in left)
    status = "PASS" if port == PASS else "REWORK"
    row = {"verdict": status, "reviewed_revision": m[1]["revision"], "reason": reason, "limits": limits, "mismatches": wrong}
    if status == "PASS":
        row["accepted_story"] = {k: story[k] for k in (*STORY, "sections", "summary_paragraph", "seo_description", "callout")}
    issues = [f"ยังไม่ได้ใช้ {w['card_id']}: {w['file_says']}" if w.get("unused") else
              f"{'พาดหัว' if w['paragraph'] == 0 else 'ย่อหน้า ' + str(w['paragraph'])}: «{w['text']}» แฟ้มว่า {w['file_says']}"
              for w in wrong]
    if status == "REWORK" and sent_back >= FIXES:
        rnd = len([x for x in mine(d) if str(x[1].get("step")) == "6.4"]) + 1
        why = (f"3.4 ส่งกลับให้ 3.3 แก้ตัวเลขครบ {FIXES} ครั้งแล้ว (ก่อนกรรมการตัดสินครั้งที่ {rnd}) ยังไม่ตรงแฟ้ม: "
               + " · ".join(issues))
        return HOLD, record(d, "6.3", "HOLD", "HOLD", {**row, "verdict": "HOLD", "reason": why}, [why])
    rec_out = record(d, "6.3", status, "7.1" if status == "PASS" else "6.2", row, issues)
    if status == "REWORK":
        rec_out["rework_route"] = FIX_ROUTE
    return port, rec_out


def after(root):
    global ATTEMPT
    step, d = input_files(root)
    ATTEMPT = int(read(root / "_form_job.json").get("attempt") or 1)
    a = read(root / "_form_answer.json")
    if step in ("6.1", "6.2") and a["port"] != HOLD:
        problem = check_public_credit(step, d, a)
        if problem:
            require(ATTEMPT >= TRIES, problem)
            a = {"port": HOLD, "record": {"hold_reason": problem}}
    port, rec = {"6.1": write_draft, "6.2": write_manuscript, "6.3": write_check}[step](d, a)
    out = {**d, "history": [*d["history"], rec]}
    values = {"event_key": d["event_key"]}
    if step == "6.3":
        # 3.3 is a QC box: ANVIL wants a score on every answer (25 Nov 2026 evening, the first live story to reach it
        # failed on "QC ไม่ให้คะแนน") · pass 100 · each figure copied wrong takes 20 · held 0
        wrong = (rec.get("rows") or [{}])[0].get("mismatches") or []
        values["score"] = {"PASS": 100, "REWORK": max(0, 100 - 20 * len(wrong))}.get(rec["status"], 0)
    return {"port": port, "files": [{"name": "packet.json", "json": out}], "values": values,
            "note": "ตรวจคำตอบและเขียนลงแฟ้มข่าว"}


def main():
    phase, folder = sys.argv[1:]
    root = Path(folder).resolve()
    try:
        result = before(root) if phase == "before" else after(root)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        result = {"error": str(exc), "retry": phase == "after"}
    (root / ("_form_before.json" if phase == "before" else "_form_result.json")).write_text(
        json.dumps(result, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
