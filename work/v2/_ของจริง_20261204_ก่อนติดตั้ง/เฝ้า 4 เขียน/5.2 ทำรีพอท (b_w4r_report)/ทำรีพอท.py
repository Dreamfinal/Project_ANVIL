"""กล่อง ทำรีพอท (เฝ้า 4 · กลุ่ม 5): ของทุกชิ้นที่ไหลเข้ากล่องนี้ → รีพอท HTML ข่าวละไฟล์ ให้ดาวน์โหลดไปอ่าน

ไม่ใช้ AI ไม่ใช้ token. กล่องนี้ต้องมี "piece-path" ในเครื่องที่กล่องต้องการ (ANVIL เฟส 7 ข้อ 222) เพื่อขอ
🧭 เส้นทางของชิ้นที่ได้รับจาก Server: แต่ละสถานีรับอะไรมา ส่งอะไรออก ข้ามโรงงานย้อนถึงต้นข่าว

- ใครส่งมาก็ทำรีพอทเลย ไม่รอสายอื่น (คุณTop 1 ธ.ค. 2569: "ถ้ามีคนอัพข่าว 1 อันมาปุ๊บ ก็ขึ้นเว็บไปเลย … พอคนที่ 2 อัพขึ้นมา
  ข่าวเดียวกัน ก็จะมาเติมในช่องคน2"): เกต AND 5.1 ถูกเอาออก สายนักเขียนต่อตรงเข้ากล่องนี้ หนึ่งชิ้น = หนึ่งสายของหนึ่งข่าว
  (บทความ + ใบประเมินอยู่ในชิ้นเดียวกัน) · หน้าอ่านของ 🔗 ลิงก์อ่าน รวมรีพอทของข่าวเดียวกันจากหลายไฟล์เป็นข่าวเดียว
- ชิ้นนี้ของสายไหน: จากกล่องสุดท้ายที่ชิ้นผ่านมา (กล่องของแต่ละสายอยู่ใน lanes.py ทำจากผังโดย make_lanes.py) · รีพอท
  ที่ทำจากเกต AND รุ่นก่อน (ชิ้นมีชื่อขา) ยังใช้ชื่อขาเหมือนเดิม
- สายที่ยังไม่มาในรีพอทนี้ = "ยังไม่ส่ง": ไม่ไล่ว่าไปติดที่ไหน เพราะสายรันกันคนละรอบ ดูจากรอบเดียวแล้วจะเดาผิด
  (เคยขึ้นว่า "ไม่ได้รัน" ทั้งที่สายนั้นรันในอีกรอบ)
- ไฟล์ทุกไฟล์บนเส้นทาง (.md .json .txt ไม่เกิน 400 KB) ฝังในรีพอท เปิดอ่านได้โดยไม่ต้องต่อเน็ต
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT_PORT = "รีพอท"
TEXT_MAX = 400_000
NEWS_ID = re.compile(r"(?<!\d)(\d{8})(?!\d)")
SCORE = re.compile(r"^\[(\d+(?:\.\d+)?)\]")
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def ask(tail: str = "") -> bytes:
    url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
    if not url or not token:
        sys.exit("กล่องนี้ยังไม่ได้เปิดใช้ดูเส้นทาง: ใส่ piece-path ในเครื่องที่กล่องต้องการ (และเครื่องรับงานต้องเป็นรุ่นที่มีข้อ 222)")
    req = urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่ให้ข้อมูลเส้นทาง ({e.code}): {e.read(500).decode('utf-8', 'replace')}")


def news_ids(items) -> list[str]:
    found = []
    for it in items or []:
        for m in NEWS_ID.findall(it["name"].split("/")[-1]):
            if m not in found:
                found.append(m)
    return found


ARTICLE = re.compile(r"^(\[\d+(?:\.\d+)?\])?\d{8}\.md$")


def has_article(items) -> bool:
    return any(ARTICLE.match(it["name"]) for it in items or [])


def lane_of(steps: list[dict], lanes: dict) -> str | None:
    """the lane (its leg name) whose box this piece came out of last: the boxes of each lane are in lanes.py"""
    for s in reversed(steps):
        if s.get("kind") == "box":
            for leg, (_, L) in lanes.items():
                if s.get("box") in L["boxes"]:
                    return leg
    return None


def main(fetch=ask, out_dir: Path | None = None, made: datetime | None = None) -> list[Path]:
    got = json.loads(fetch())
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from lanes import LANES
    lanes = {L["leg"]: (i, L) for i, L in enumerate(LANES)}
    news: dict[str, dict] = {}
    for pc in got["pieces"]:
        if pc.get("missing"):
            continue
        steps = pc.get("steps") or []
        leg = pc.get("leg") or lane_of(steps, lanes) or pc.get("port") or "ทางเข้า"
        ids = news_ids(pc.get("items")) or ["ไม่ทราบรหัส"]
        last = next((s for s in reversed(steps) if s["kind"] == "box"), None)
        score = next((m.group(1) for it in pc.get("items") or [] for m in [SCORE.match(it["name"].split("/")[-1])] if m), None)
        for nid in ids[:1]:  # a piece is of one news: the first id its files name
            n = news.setdefault(nid, {"id": nid, "lanes": {}})
            this = {"key": "", "name": lanes[leg][1]["name"] if leg in lanes else leg, "leg": leg,
                    "state": "arrived", "piece": pc["packet"], "items": list(pc.get("items") or []), "score": score,
                    "from": (last or {}).get("label") or "จุดเริ่ม", "out_port": (last or {}).get("out_port") or "",
                    "at": (last or {}).get("finished_at"), "path": {"steps": steps, "total": pc.get("total")}}
            had = n["lanes"].get(leg)
            if had is None:
                n["lanes"][leg] = this
                continue
            # a station that writes several files sends each as a piece: one lane, the files together, the way of
            # the piece that holds the article (a review on its own has the same way)
            keep, other = (this, had) if has_article(this["items"]) and not has_article(had["items"]) else (had, this)
            keep["items"] = keep["items"] + [it for it in other["items"] if it not in keep["items"]]
            keep["score"] = keep["score"] or other["score"]
            n["lanes"][leg] = keep
    for n in news.values():
        for leg, (i, lane) in lanes.items():
            if leg not in n["lanes"]:
                n["lanes"][leg] = {"key": f"l{len(n['lanes']) + 1}", "name": lane["name"], "leg": leg, "state": "none",
                                   "path": None, "story": [], "why_kind": "wait",
                                   "why": "ยังไม่ส่งงานของข่าวนี้มา · ส่งมาเมื่อไหร่ ลิงก์อ่านเติมให้เอง"}
        order = {leg: i for leg, (i, _) in lanes.items()}
        n["lanes"] = sorted(n["lanes"].values(), key=lambda L: (order.get(L["leg"], 99), L["leg"]))
        for k, L in enumerate(n["lanes"]):
            L["key"] = f"l{k + 1}"
    # the files on the ways, read once
    shas = {}
    for n in news.values():
        for L in n["lanes"]:
            files = list(L.get("items") or [])
            for s in (L.get("path") or {}).get("steps") or []:
                files += (s.get("items") or []) + (s.get("got_items") or []) + (s.get("file_items") or [])
            for it in files:
                if re.search(r"\.(md|json|txt)$", it["name"]) and (it.get("size") or 0) <= TEXT_MAX and it.get("sha256"):
                    shas[it["sha256"]] = True
    text = {}
    for sha in shas:
        try:
            text[sha] = fetch(f"/files/{sha}").decode("utf-8", "replace")
        except SystemExit:
            text[sha] = None  # no longer kept: the report says so where it is opened
    made = made or datetime.now(timezone.utc)
    # the page: report_page.py (a box takes .py files only), made from template.html by install.py
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from report_page import HTML as template
    out_dir = out_dir or Path(os.environ["ANVIL_OUT"]) / OUT_PORT
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for n in sorted(news.values(), key=lambda x: x["id"]):
        named = json.dumps(n["lanes"])
        mine = {sha: t for sha, t in text.items() if sha in named}
        data = {"flow": got.get("flow") or "", "box": "ทำรีพอท", "made": (made + timedelta(hours=7)).strftime("%d/%m/%Y %H:%M"),
                "news": [n], "text": mine}
        # only the lanes in this report: the others come in their own reports (the reader page joins them)
        tag = " · ".join(f"{L['leg'].removeprefix('ฉบับ')} {L['score'] or L['out_port'] or 'ไม่มีคะแนน'}"
                         for L in n["lanes"] if L["state"] == "arrived")
        title = f"รีพอท {n['id']} · {tag}"
        page = template.replace("__TITLE__", title.replace("&", "&amp;").replace("<", "&lt;")).replace(
            "__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
        f = out_dir / (UNSAFE.sub("-", title)[:180] + ".html")
        f.write_text(page, encoding="utf-8")
        written.append(f)
        print("ทำรีพอท:", f.name)
    if not written:
        sys.exit("ไม่มีชิ้นงานที่อ่านเส้นทางได้ (ชิ้นที่ได้รับถูกลบไปแล้วทั้งหมด)")
    return written


if __name__ == "__main__":
    main()
