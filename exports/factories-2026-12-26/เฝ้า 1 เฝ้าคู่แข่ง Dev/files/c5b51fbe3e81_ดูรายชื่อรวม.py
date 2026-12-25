"""ดูรายชื่อข่าวรวมทุกเว็บ: สั่งสคริปต์ดูรายชื่อของแต่ละเว็บ (ไฟล์ "ดูรายชื่อ <เว็บ>.py" ชุดเดียวกับกรุ๊ปรายเว็บ ไม่ได้แก้เนื้อใน)
พร้อมกันทุกเว็บ แล้วรวมเป็นรายการเดียว เรียงสลับเว็บ · ไม่เข้าไปอ่านข่าวไหนเลย ไม่ใช้ AI
(คุณTop 14 ธ.ค. 2569 "นายทำรวมเป็นเวอชั่น รวมทุกเว็บ ทำไว้กรุ๊ปนึง … มันจะสะดวกกว่าไหมในการรัน" แล้ว "เริ่มเลย")

· เลือกเว็บที่ Note "เว็บที่เปิด": บรรทัดละเว็บ `BBC: ทั้งหมด` / `BBC: 10` (เอาเฉพาะ 10 ข่าวใหม่สุดของวันนี้และเมื่อวาน) / `BBC: ปิด`
  เว็บไหนไม่มีบรรทัด = ปิด · ชื่อเว็บหรือค่าที่อ่านไม่ออก = งานพังพร้อมเหตุ ไม่เดา
· เรียงสลับเว็บ (ข่าวใหม่สุดของแต่ละเว็บก่อน) สั่งกี่ข่าวก็ได้ครบทุกเว็บ และไม่เปิดเว็บเดียวรัวๆ จนโดนบล็อก (แบบกล่อง 6.1 ของคุณBig)
· เว็บไหนเปิดไม่ได้ จดไว้แล้วใช้เว็บอื่นต่อ · รายการใหม่แทนของเดิมทั้งใบ ข่าวของเว็บนั้นที่ยังไม่ถูกหยิบจึงหายจากคิวจนกว่าจะเปิดได้
  (ลิงก์ของมันถูกลบจาก Note ด้วย รอบหน้าที่เปิดได้จึงนับเป็นข่าวใหม่) · ไม่ได้สักเว็บ = พักงาน
· ไม่มีข่าวใหม่และไม่ได้แก้ Note "เว็บที่เปิด" = พักงาน ไม่ส่งรายการ (กติกาเดียวกับกรุ๊ปรายเว็บ) จดไว้ใน Note "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว"
· ช่อง "หัวข้อกับวัน" ขึ้นต้นด้วยชื่อเว็บ: สองเว็บลงหัวข้อเดียวกันวันเดียวกัน = คนละข่าว (ตัดเรื่องซ้ำข้ามเว็บเป็นงานของโต๊ะ News Value และโต๊ะเทียบเรื่องซ้ำ)

ไฟล์นี้สร้างจาก work/เฝ้า1_กรุ๊ปรวมทุกเว็บ_15ธค/แม่แบบ/"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SITES = ['ryt9', 'BBC', 'CNA', 'CNBC', 'Daily Upside', 'Guardian', 'Kitco', 'Straits Times', 'Yahoo Finance', 'CoinDesk', 'FXStreet', 'investingLive', 'Finance Magnates', 'Mining.com', 'OilPrice.com', 'Rigzone', 'Gold.org', 'Business Standard', 'LiveMint', 'Morningstar', 'Kiplinger', 'The Nation TH', 'ฐานเศรษฐกิจ', 'กรุงเทพธุรกิจ', 'DW', 'Euronews', 'Fox Business', 'Al Jazeera', 'Cointelegraph', 'Decrypt', 'Bitcoin Magazine', 'The Block', 'CryptoSlate', 'CryptoNews', 'Siam Blockchain']
TOOLS = Path(__file__).resolve().parent
OUT = Path(os.environ.get("ANVIL_OUT", "out")).resolve()
LIST, PARK = OUT / "รายการข่าว", OUT / "พักงาน"
PICK_NOTE, SENT_NOTE = "เว็บที่เปิด", "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว"
SENT_HEAD = (f"# {SENT_NOTE}\n\nกล่องดูรายชื่อข่าวเขียนเอง (สคริปต์อ่าน AI ไม่เห็น) · รอบไหนไม่มีลิงก์นอกจากที่จดไว้ = ลงพักงาน ไม่ส่งรายการ · "
             "บรรทัดละข่าว: วันที่ลงข่าว | เว็บ | รหัสลิงก์ · บรรทัดที่เก่ากว่าเมื่อวานลบเอง · ล้างให้ว่าง = รอบหน้าส่งรายการเต็มอีกครั้ง\n")
SENT_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}|ไม่พบข้อมูล) \| ([^|]+) \| (https://\S+|[0-9a-f]{12})$")


def short(url: str) -> str:
    """ลิงก์ → รหัส 12 ตัว · 19 ธ.ค. 2569: จดลิงก์เต็มแล้ว Note ล้น 200,000 ตัวอักษร (1,657 ข่าว) ANVIL ตัดท้ายทิ้ง รอบที่ไม่มีข่าวใหม่จึงไม่ถูกเบรก"""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]


SITE_TIMEOUT = 240  # วินาที ต่อเว็บ (ryt9 เปิดหลายหน้าสุด)
NO_DAY = "ไม่พบข้อมูล"
NOW = datetime.now(timezone(timedelta(hours=7)))
CUT = NOW.date() - timedelta(days=1)  # วันนี้และเมื่อวาน (เหมือนสคริปต์รายเว็บ)

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def note(name, editable):
    """the path of a Note stuck on the box · refuses when it is missing (no guessing)"""
    pj_path = OUT.parent / "ports.json"
    pj = json.loads(pj_path.read_text(encoding="utf-8-sig")) if pj_path.is_file() else {}
    n = (pj.get("notes") or {}).get(name)
    if not isinstance(n, dict) or not n.get("file") or (editable and not n.get("editable")):
        raise SystemExit(f'กล่องนี้ต้องแปะ Note "{name}" แบบโปรแกรม{"อ่าน/เขียน (code_rw)" if editable else "อ่าน (code)"} · ยังไม่ได้แปะ จึงไม่ทำ')
    return OUT.parent / n["file"]


def read_pick(text):
    """{site: how many, None = all of them} of the sites that are on · every line that is not blank, a "#" or a ">" line is
    one site's setting; anything else is refused with the line, never skipped (a mistyped "CNA: ปิด" must not stay on)"""
    known, got, bad = {s.lower(): s for s in SITES}, {}, []
    for raw in text.splitlines():
        line = raw.strip().lstrip("-•* ").strip()
        if not line or raw.strip()[0] in "#>":
            continue
        name, colon, val = (x.strip() for x in line.partition(":"))
        site = known.get(" ".join(name.lower().split()))
        if not colon or site is None:
            bad.append(f'"{raw.strip()}" ไม่ใช่เว็บในกล่องนี้')
        elif site in got:
            bad.append(f'"{raw.strip()}" {site} มีสองบรรทัด')
        elif val in ("ทั้งหมด", "ปิด"):
            got[site] = None if val == "ทั้งหมด" else 0
        elif re.fullmatch(r"[0-9]{1,4}", val) and int(val) > 0:
            got[site] = int(val)
        else:
            bad.append(f'"{raw.strip()}" หลัง : ต้องเป็น ทั้งหมด, ปิด หรือจำนวนข่าว (1 ขึ้นไป)')
    if bad:
        raise SystemExit(f'Note "{PICK_NOTE}" มีบรรทัดที่อ่านไม่ออก จึงไม่ทำ: ' + " · ".join(bad) + f" · เว็บที่มี: {', '.join(SITES)}")
    on = {s: got[s] for s in SITES if got.get(s, 0) != 0}
    if not on:
        raise SystemExit(f'Note "{PICK_NOTE}" ปิดทุกเว็บ จึงไม่มีอะไรให้ดู · เปิดอย่างน้อย 1 เว็บ เช่น "BBC: ทั้งหมด"')
    return on


def read_sent(text):
    """({url: (day, site)}, the settings the last list went out with)"""
    m = re.search(r"^ตั้งค่ารอบก่อน: (.*)$", text, re.M)
    lines = (SENT_LINE.match(x.strip()) for x in text.splitlines())
    return {short(m2.group(3)) if m2.group(3).startswith("http") else m2.group(3): (m2.group(1), m2.group(2).strip()) for m2 in lines if m2}, m.group(1).strip() if m else ""


def write_sent(path, sent, pick):
    keep = sorted(((d, s, u) for u, (d, s) in sent.items() if d == NO_DAY or date.fromisoformat(d) >= CUT), reverse=True)
    path.write_text(f"{SENT_HEAD}\nตั้งค่ารอบก่อน: {pick}\n\n" + "".join(f"{d} | {s} | {u}\n" for d, s, u in keep), encoding="utf-8")


def look(site, tmp):
    """one site's own script, in a job folder of its own with an empty Note (so it always gives its full list):
    (news, its notes on the pages, "") or ([], [], why there is none)"""
    job = tmp / str(SITES.index(site))
    job.mkdir()
    (job / "note.md").write_text("", encoding="utf-8")
    (job / "ports.json").write_text(json.dumps({"notes": {f"ข่าว {site} ที่ส่งในรายการแล้ว": {"file": "note.md", "editable": True}}}, ensure_ascii=False), encoding="utf-8")
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / f"ดูรายชื่อ {site}.py")], cwd=job, capture_output=True, timeout=SITE_TIMEOUT,
                           env={**os.environ, "ANVIL_OUT": str(job / "out"), "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired:
        return [], [], f"ไม่จบใน {SITE_TIMEOUT} วินาที"
    if r.returncode:
        return [], [], "สคริปต์ของเว็บนี้พัง: " + " ".join((r.stdout + r.stderr).decode("utf-8", "replace").split())[-400:]
    vals = list((job / "out/รายการข่าว").glob("*.values.json"))
    md = "\n".join(p.read_text(encoding="utf-8") for p in (job / "out").rglob("*.md"))
    if vals:
        pages = md.partition("- หน้าที่มีปัญหา:")[2].partition("\n\n")[0]
        return json.loads(vals[0].read_text(encoding="utf-8"))["ข่าว"], [x.strip(" -") for x in pages.splitlines()[1:] if x.strip()], ""
    why = re.search(r"^- เหตุผล: (.*)$", md, re.M)
    rest = [x[2:] for x in md.splitlines() if x.startswith("- ") and not x.startswith(("- ดูเมื่อ", "- เหตุผล"))]
    return [], [], " · ".join([why.group(1) if why else "ไม่ได้รายการข่าว และไม่บอกเหตุ", *rest])


def park(name, why, rows):
    PARK.mkdir(parents=True, exist_ok=True)
    (PARK / f"รวมทุกเว็บ-{name}.md").write_text(
        f"# พักงาน — ดูรายชื่อข่าวรวมทุกเว็บ: {name}\n\n- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)\n- เหตุผล: {why}\n" + "".join(f"- {r}\n" for r in rows), encoding="utf-8")
    print(f"{name} → พักงาน")


def main():
    pick = read_pick(note(PICK_NOTE, False).read_text(encoding="utf-8-sig"))  # first: a Note that cannot be read = nothing fetched
    sent_path = note(SENT_NOTE, True)
    sent, before = read_sent(sent_path.read_text(encoding="utf-8-sig"))
    said = " · ".join(f"{s} {'ทั้งหมด' if n is None else n}" for s, n in pick.items())
    with tempfile.TemporaryDirectory(prefix="anvil-sites-", ignore_cleanup_errors=True) as t, ThreadPoolExecutor(len(pick)) as ex:
        got = dict(zip(pick, ex.map(lambda s: look(s, Path(t)), pick)))

    by_site, rows, none = {}, [], []
    for s, (news, pages, why) in got.items():
        if why:
            none.append(s)
            rows.append(f"{s}: ไม่ได้ข่าวรอบนี้ · {why}")
            continue
        use = news[:pick[s]] if pick[s] else news  # each site's list comes newest first
        for n in use:
            n["เว็บ"], n["หัวข้อกับวัน"] = s, f"{s} · {n['หัวข้อกับวัน']}"
        by_site[s] = use
        rows.append(f"{s}: {len(use)} ข่าว" + (f" (จาก {len(news)} เอาใหม่สุด {pick[s]})" if len(use) < len(news) else "") + "".join(f" · ⚠ {p}" for p in pages))
    rows += [f"{s}: ปิดใน Note \"{PICK_NOTE}\"" for s in SITES if s not in pick]
    print("\n".join(rows))
    # one turn per site, newest first
    news = [by_site[s][i] for i in range(max(map(len, by_site.values()), default=0)) for s in by_site if i < len(by_site[s])]
    if not news:
        return park("ไม่ได้ข่าวสักเว็บ", "ไม่มีเว็บไหนให้รายการข่าวของวันนี้และเมื่อวาน", rows)

    urls = {short(n["url"]) for n in news}
    fresh = {s: sum(short(n["url"]) not in sent for n in by_site[s]) for s in by_site}
    # a site with no list this round, or turned off, is forgotten: what it gives next counts as new again
    kept = {u: (d, s) for u, (d, s) in sent.items() if s in by_site and (d != NO_DAY or u in urls)}
    if not any(fresh.values()) and said == before:
        write_sent(sent_path, kept, said)
        return park("ไม่มีข่าวใหม่", f"รายการตอนนี้มี {len(news)} ข่าว ทุกข่าวเคยส่งในรายการแล้ว (Note \"{SENT_NOTE}\") จึงไม่ส่งรายการซ้ำ · รายชื่อที่เกตจองคิวเก็บไว้ไม่เปลี่ยน", rows)
    write_sent(sent_path, {**kept, **{short(n["url"]): (n["วันที่"], n["เว็บ"]) for n in news}}, said)
    LIST.mkdir(parents=True, exist_ok=True)
    lines = ["# รายการข่าวรวมทุกเว็บ", "", f"- ดูเมื่อ: {NOW:%Y-%m-%d %H:%M} (เวลาไทย)", f"- ช่วงข่าว: {CUT.isoformat()} ถึง {NOW.date().isoformat()} (วันนี้และเมื่อวาน)",
             f"- จำนวนข่าว: {len(news)} จาก {len(by_site)} เว็บ · ไม่เคยอยู่ในรายการก่อนนี้ {sum(fresh.values())}",
             *([f"- ⚠ เว็บที่ไม่ได้ข่าวรอบนี้: {', '.join(none)} (ข่าวของเว็บนี้ที่ยังไม่ถูกหยิบ จะกลับเข้าคิวเมื่อเปิดได้)"] if none else []),
             "", "## แต่ละเว็บ", "", *[f"- {r}" for r in rows], "", "## รายการ (สลับเว็บ ข่าวใหม่ก่อน)", ""]
    lines += [f"{i}. {n['เว็บ']} · {n['วันที่']} {n['เวลา']} · {n['หมวด']} · {n['title']} — {n['url']}" for i, n in enumerate(news, 1)]
    (LIST / "รวมทุกเว็บ-รายการข่าว.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (LIST / "รวมทุกเว็บ-รายการข่าว.md.values.json").write_text(json.dumps({"ข่าว": news}, ensure_ascii=False), encoding="utf-8")
    print(f"ส่งรายการ {len(news)} ข่าว · ใหม่ {sum(fresh.values())}")


if __name__ == "__main__":
    main()
