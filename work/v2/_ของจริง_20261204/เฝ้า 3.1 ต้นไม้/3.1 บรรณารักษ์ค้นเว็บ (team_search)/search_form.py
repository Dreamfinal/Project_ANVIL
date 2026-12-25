"""11.8 บรรณารักษ์ค้นตามใบงาน in the form mode with web search (phase 7 item 183; owner 20 Nov 2026 "มีทางไหนให้มัน
เร็วขึ้นโดยที่ไม่ต้องปรับโมเดลไหม อย่าตั้งโมเดลในกล่องสิ ให้อิงตามที่รัน").

Round 4 of the ladder test: 11.8 took 5.2 minutes on average, 9.6 at most. In the slowest job the web search itself
was done in 2 minutes; the read receipt took 1.5 and the AI spent 5 more checking the findings.json it had written
with PowerShell commands of 10-35 seconds each (ผลตรวจรอบ4.md, ต้นเหตุ ก). Now the AI searches and answers the hits;
this file puts them in the packet as bind_hits.py did.

before  what to search: the request, the cut-off, the documents the file already has, the sites on the note
after   the hits (8 at most, https, each url once) into evidence_team.hits; a hit on a site of the note is left out
        no hit at all: straight back to 12.3 by "ค้นแล้วไม่พบ" with a review that says so (11.9 and 11.11 skipped)
"""
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

stage, folder = sys.argv[1:3]
root = Path(folder)


def read(name):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))


def write(result):
    (root / ("_form_before.json" if stage == "before" else "_form_result.json")).write_text(
        json.dumps(result, ensure_ascii=False), encoding="utf-8")


job = read("_form_job.json")
name, = (n for n in job["inputs"]
         if n.endswith(".json") and not Path(n).name.startswith("_") and not n.endswith(".values.json"))
packet = read(name)
team = packet["evidence_team"]

# 📝 เว็บที่โปรแกรมเปิดไม่ได้ (owner 20 Nov 2026 "บันทึกเป็นแบล๊กลิสไว้ ai จะได้ไม่เข้าเว็บที่เข้าไม่ได้ซ้ำๆ"): the same
# reading as source_form.py and read_document.py (11.10 writes it): one line stops a site, a government site two pages,
# a line older than KEEP_DAYS no longer counts (the site is tried again). The box has the note as "code" (phase 7
# item 186): the AI never reads it ("ถ้าลิสมันใหญ่มากๆ agent จะเจอปัญหาคอนแทคเต็มแทน"); this file tells it the TOLD
# sites with the most refused pages (the ones searches meet) and leaves the hits of every other one out itself
NOTE = "เว็บที่โปรแกรมเปิดไม่ได้"
GOV = re.compile(r"(^|\.)(gov|mil|int)(\.[a-z]{2})?$|(^|\.)go\.th$|(^|\.)europa\.eu$")
KEEP_DAYS = 90
TOLD = 10
FEW = 3  # fewer usable hits than this after a blocked site's are left out: searched again once, told which sites
NOT_FOUND = "ค้นแล้วไม่พบจากครั้งนี้ (11.8 ได้ผลค้น 0 รายการ · ไม่ได้ส่งต่อ 11.9 และ 11.11)"


def blocked_sites():
    """{site: refused pages} of the sites the note stops"""
    try:
        note = (read("ports.json").get("notes") or {}).get(NOTE)
    except (OSError, ValueError):
        note = None
    if not note:
        return {}
    old = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
    seen = {}
    for line in (root / note["file"]).read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [x.strip() for x in line.split("·")]
        site = parts[0].lower().removeprefix("www.")
        if len(parts) > 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[2]) and parts[2] < old:
            continue
        if site:
            seen.setdefault(site, set()).add(parts[3] if len(parts) > 3 else line)
    return {d: len(pages) for d, pages in seen.items() if len(pages) >= (2 if GOV.search(d) else 1)}


def site_of(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def is_blocked(url, sites):
    h = site_of(url)
    return any(h == d or h.endswith("." + d) for d in sites)


blocked = blocked_sites()
if stage == "before":
    if not (job.get("capabilities") or {}).get("form_web_search"):
        # a worker before phase 7 item 183 runs this box with no web search: its AI would answer from nothing. Tried
        # again (another machine may take it); round 4 ran all its 241 jobs on this PC's own worker
        write({"error": "เครื่องนี้ยังค้นเว็บในโหมดแบบฟอร์มไม่ได้ (ต้องอัปเดต ANVIL บนเครื่องรับงาน)", "retry": True})
        sys.exit(0)
    req = team["request"]
    write({"attach": [], "prompt": json.dumps({
        "request": {k: req.get(k) for k in ("question", "query", "rung", "because", "falsifier") if req.get(k)},
        "cutoff": (team.get("cutoff") or packet["run"]["as_of"])[:10],
        "already": [s.get("url") for s in packet["sources"].values() if s.get("url")],
        "blocked_sites": sorted(sorted(blocked), key=lambda d: -blocked[d])[:TOLD],
    }, ensure_ascii=False)})
else:
    answer = read("_form_answer.json")["record"]
    bad, hits, dropped, seen = [], [], [], set()
    for h in answer["hits"]:
        url = h["url"].strip()
        if not (url.startswith("https://") and site_of(url) and h["title"].strip()):
            bad.append(url or "(ว่าง)")
        elif is_blocked(url, blocked):
            dropped.append(url)
        elif url not in seen:
            seen.add(url)
            hits.append({"title": h["title"].strip(), "url": url, "snippet": h["snippet"].strip()})
    # what the answer that stands gave and what was left out, kept with the request (it goes into the step with
    # 11.10's and 11.11's result; an answer sent back is in the job's log): round 5 had 2.7 hits a search (round 4:
    # 4.0) and no way to tell where they were lost (owner 20 Nov 2026 "เริ่มตามแผน", with Codex: count first)
    team["request"]["search"] = {
        "attempt": job.get("attempt"), "answered": len(answer["hits"]), "bad": len(bad), "blocked": len(dropped),
        "repeated": len(answer["hits"]) - len(bad) - len(dropped) - len(hits), "kept": len(hits)}
    if bad and job.get("attempt") == 1:
        write({"retry": True, "error": f"ผลค้นใช้ไม่ได้ {len(bad)} รายการ: {', '.join(bad[:4])} · ทุกรายการต้องมี title "
                                       "และ url ที่ขึ้นต้นด้วย https:// ของหน้าที่มีอยู่จริง"})
        sys.exit(0)
    if dropped and len(hits) < FEW and job.get("attempt") == 1:
        # told only the sites of this answer (never the whole note): a few lines, however long the note grows
        sites = list(dict.fromkeys(site_of(u) for u in dropped))[:8]
        write({"retry": True, "error": f"ผลค้นใช้ได้เหลือ {len(hits)} รายการ เพราะโปรแกรมของ ANVIL เปิดเว็บเหล่านี้ไม่ได้: "
                                       f"{', '.join(sites)} · ค้นใหม่ หาเอกสารเดียวกันหรือที่ตอบคำถามได้จากเว็บอื่น"})
        sys.exit(0)
    if not answer["hits"]:
        # ค้นแล้วไม่พบจากครั้งนี้ (owner 22 Nov 2026 goal 5, "พังเร็ว ไม่ใช่พังปลายสาย"; Codex letter 27 answer, item 2): the
        # search ran and answered no hit at all, so 11.9 has nothing to choose and 11.11 nothing to check (round 7, the
        # 4th search of DOE: 38,219 tokens to say there was none). The step goes straight back to the notebook (12.3) once,
        # in the shape 11.11 gives a review with no document; the reporter still has the question and may search again
        # another way. A search whose hits were all left out (bad, blocked) keeps the way it had: its reason is there
        team["hits"] = []
        team["chosen"] = {}
        team["selection_reason"] = NOT_FOUND
        team["review"] = {
            "supports": False, "primary": False, "issuer": "", "published_date": "", "date_quote": "", "quote": "",
            "locator": "", "verified": False, "lead": False, "sha256": None, "url": None,
            "cutoff": team.get("cutoff") or packet["run"]["as_of"],
            "finding": f"ค้นแล้วไม่พบจากครั้งนี้: คำค้น «{team['request'].get('query', '')}» ไม่ได้ผลค้นสักรายการ "
                       "จึงยังตอบคำถามนี้ไม่ได้",
            "limitation": "ค้นไม่พบในครั้งนี้ไม่ได้แปลว่าไม่มีเอกสาร · ถ้าคำถามนี้ยังสำคัญ ตั้งคำค้นใหม่หรือถามจากอีกด้าน",
            "fetch_error": NOT_FOUND}
        write({"port": "ค้นแล้วไม่พบ", "files": [{"name": "packet.json", "json": packet}]})
        sys.exit(0)
    team["hits"] = hits
    if dropped:
        team["hits_blocked"] = dropped
    write({"port": "ผลค้น", "files": [{"name": "packet.json", "json": packet}]})
