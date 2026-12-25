"""กติกาของกล่อง "1.2 บก.ตั้งประเด็น v2" (เฝ้า 2 ตั้งประเด็น · AI คิดอย่างเดียว)

ANVIL รัน `python บก.ตั้งประเด็น.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ข่าว ryt9-<เลขข่าว>.md ในขาเข้า แนบไฟล์ขาเข้าทุกไฟล์ให้ AI อ่าน (ข่าว รายละเอียดข่าว ใบงานผู้อ่าน)
after:  ตรวจคำตอบ (หมวดกับหัวข้อย่อยต้องอยู่ในทะเบียน) แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <เลขข่าว>/ ส่งทางพอร์ตหมวด
        ผังเดียวกับที่ 2.2 ส่งเฝ้า 3 สำเร็จ 28 พ.ย. 2569:
    <เลขข่าว>/ข้อมูลดิบ/<ไฟล์ข้อมูลดิบ>      ryt9-<เลขข่าว>.md และ _data-1.json ตรงต้นฉบับทุกไบต์ (from)
    <เลขข่าว>/ข้อเสนอเดิม/<ไฟล์ขาเข้าทุกไฟล์>  ทุกไฟล์ที่ 1.1 ส่งมา ชื่อและเนื้อหาเดิม (from)
    <เลขข่าว>/ใบงาน-<เลขข่าว>.md               จากคำตอบของ AI (พักงาน: พักงาน-<เลขข่าว>.md)
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร · ขาเข้าไม่มีไฟล์ข่าว = หยุด ไม่เรียก AI
"""
import json
import re
import sys
from pathlib import Path

REGISTRY = {
    "central-bank": "fed, fomc, fed-chair, ecb, boj, boe, pboc, bot, rba, central-banks, interest-rate",
    "economic-data": "cpi, pce, inflation, gdp, non-farm, unemployment, pmi, retail-sales, consumer-confidence, trade-balance",
    "economy": "global-economy, us-economy, china-economy, europe-economy, japan-economy, thailand-economy, india-economy, emerging-markets, recession, us-debt",
    "forex": "usd, eur, jpy, gbp, chf, cad, aud, nzd, thb, cny, sgd, krw, inr, forex-market, currency-war, fx-intervention, reserves",
    "commodity": "gold, silver, oil, natural-gas, opec, copper, agriculture, energy",
    "stock-market": "indices, us-stocks, nasdaq, dow-jones, sp500, china-stocks, hang-seng, japan-stocks, europe-stocks, thai-stocks-news, set-index, india-stocks",
    "stocks": "earnings, ipo, mna, dividend, ai, tech-stocks, semiconductor, ev, energy-stocks, banking-stocks",
    "crypto": "crypto, bitcoin, ethereum, solana, xrp, altcoin, usdt, defi, crypto-regulation",
    "investment": "investing, funds, etf, bond, forex-cfd",
    "geopolitics": "war, trade-war, us, international",
    "people": "trump, warren-buffett, elon-musk, jensen-huang, sam-altman, jamie-dimon, larry-fink, ray-dalio, cathie-wood, michael-saylor",
}
REGISTRY = {k: [s.strip() for s in v.split(",")] for k, v in REGISTRY.items()}
PARK = "พักงาน"
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):  # a worker before ANVIL item 211
    (job / ("_form_before.json" if stage == "before" else "_form_result.json")).write_text(json.dumps(
        {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
                  "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", "retry": False}, ensure_ascii=False), encoding="utf-8")
    sys.exit(0)
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
raws = [p for p in inputs if re.fullmatch(r"ryt9-\d+\.md", Path(p).name)]


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


if not raws or len({Path(p).name for p in raws}) != 1:
    write("_form_before.json" if stage == "before" else "_form_result.json",
          {"error": f"ขาเข้าต้องมีไฟล์ข่าว ryt9-<เลขข่าว>.md ของข่าวเดียว (ได้ {len(raws)}: {', '.join(inputs[:8])})", "retry": False})
    sys.exit(0)
raw_rel = sorted(raws, key=lambda p: ("ข้อมูลดิบ/" not in p, len(p)))[0]  # the copy in ข้อมูลดิบ/ when there is one
code = re.fullmatch(r"ryt9-(\d+)\.md", Path(raw_rel).name).group(1)
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")
port_dir = Path(raw_rel).parts[0:2]  # in/<port>
base = "/".join(port_dir)


def rel_in(p: str) -> str:
    """The path inside the piece, without in/<port>/."""
    return p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name


if stage == "before":
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์: {', '.join(rel_in(p) for p in inputs)}")
    write("_form_before.json", {"attach": [p for p in inputs if p.endswith((".md", ".json", ".txt"))]})
    sys.exit(0)


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
WEB_LINKS = False
# --- links (29 Nov 2026, คุณTop "ใส่เลย" ด่านเดียวกับเฝ้า 3 2.1/2.2): an AI does not copy a link, it types it again, and long links that
# spell Thai in %E0%B8%.. come out bent (12860013: 2.1 typed the report's download link with Thai letters inside the
# code, 2.2 typed it again bent another way, and every box after carried it to the articles). So every link in the
# answer is checked here, where it is born: a bent or cut link becomes the link of the files it came from; no clear
# match = answer again. WEB_LINKS False (a box with no internet): a link must be in its files.
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
THAI = re.compile(r"[\u0E00-\u0E7F]")
bent = lambda u: bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))
good = {u.rstrip(".,;:") for p in inputs if p.endswith((".md", ".txt", ".json"))
        for u in LINK.findall((job / p).read_text(encoding="utf-8-sig", errors="replace")) if not bent(u.rstrip(".,;:"))}
slash = {g.rstrip("/"): g for g in good}


def mend(u: str) -> str | None:
    if u in good:
        return u
    if u.rstrip("/") in slash:
        return slash[u.rstrip("/")]
    longer = [g for g in good if g.startswith(u) and len(g) > len(u)]
    if len(longer) == 1 and not bent(u) and u.split("://", 1)[-1].strip("/").count("/"):
        return longer[0]
    if not bent(u):
        return u if WEB_LINKS else None
    import difflib
    near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in good
                   if g.split("?", 1)[0] == u.split("?", 1)[0]), reverse=True)
    if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
        return near[0][1]
    return None


wrong = []


def mended(x):
    if isinstance(x, str):
        def one(m):
            u = m.group(0).rstrip(".,;:")
            g = mend(u)
            if g is None:
                wrong.append(u)
                return m.group(0)
            return g + m.group(0)[len(u):]
        return LINK.sub(one, x)
    if isinstance(x, list):
        return [mended(v) for v in x]
    if isinstance(x, dict):
        return {k: mended(v) for k, v in x.items()}
    return x


r = mended(r)
if wrong:
    u = wrong[0]
    why = ("ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในไฟล์ที่แนบ" if bent(u) else
           "กล่องนี้ไม่ได้เปิดเว็บ ลิงก์ต้องคัดจากไฟล์ที่แนบ แต่ลิงก์นี้ไม่มีในไฟล์ใดเลย")
    write("_form_result.json", {"error": f"{why}: {u[:300]} · คัดลอกลิงก์จากไฟล์ที่แนบทุกตัวอักษร"
                                         + (" หรือใช้ลิงก์ของหน้าที่เปิดอ่านจริง ห้ามพิมพ์ลิงก์ดาวน์โหลดยาวๆ ที่เห็นในหน้าเอง"
                                            " ถ้าลิงก์ยาวมาก ให้อ้างหน้าที่มีเอกสารนั้นแทน" if WEB_LINKS else
                                            " ถ้าหาไม่เจอ ให้อ้างชื่อไฟล์หรือหน้าที่มีอยู่แทน ห้ามพิมพ์ลิงก์ขึ้นเอง")
                                         + (f" (มีลิงก์แบบนี้ {len(set(wrong))} ลิงก์)" if len(set(wrong)) > 1 else ""), "retry": True})
    sys.exit(0)
s = lambda k: " ".join((r.get(k) or "").split())
items = lambda k: [" ".join(x.split()) for x in r.get(k) or [] if len(" ".join(x.split())) >= 10]
problems = []
if port == PARK:
    if len(s("เหตุผลที่พักงาน")) < 20:
        problems.append("พักงาน ต้องบอกเหตุผลและสิ่งที่ขาดในช่อง เหตุผลที่พักงาน")
else:
    if r.get("subcat") not in REGISTRY[port]:
        problems.append(f"subcat {r.get('subcat')!r} ไม่ใช่หัวข้อย่อยของ {port} (ใช้ได้: {', '.join(REGISTRY[port])})")
    short = [k for k, n in (("ผู้อ่านหลัก", 5), ("คำถามหลัก", 10), ("ข้อมูลตั้งต้นจากข้อเสนอ", 20), ("วันที่ข่าว", 4)) if len(s(k)) < n]
    if short:
        problems.append("ช่องที่ว่างหรือสั้นเกินไป: " + ", ".join(short))
    if s("คำถามหลัก") and not s("คำถามหลัก").rstrip("”\"' ").endswith("?"):
        problems.append("คำถามหลัก ต้องเป็นคำถามหนึ่งข้อ ลงท้ายด้วย ?")
    if not items("สิ่งที่นักเจาะต้องตรวจ"):
        problems.append("สิ่งที่นักเจาะต้องตรวจ ต้องมีอย่างน้อย 1 ข้อ")
    if not items("เกณฑ์ตอบคำถาม"):
        problems.append("เกณฑ์ตอบคำถาม ต้องมีอย่างน้อย 1 ข้อ")
    if s("เหตุผลที่พักงาน"):
        problems.append("ไม่ได้พักงาน แต่ช่อง เหตุผลที่พักงาน มีข้อความ ให้ใส่ \"\" หรือเลือก port พักงาน")
if problems:
    write("_form_result.json", {"error": " · ".join(problems), "retry": True})
    sys.exit(0)

link = field("ลิงก์ต้นทาง").strip("<>")
source = field("ผู้ส่ง") or "สำนักข่าวอินโฟเควสท์"
raw_files = [p for p in inputs if rel_in(p).startswith("ข้อมูลดิบ/")] or raws
old = [p for p in inputs if not re.fullmatch(r"_data(-\d+b?)?\.json", rel_in(p))]  # the piece's own folder note stays out
reader_sheet = next((rel_in(p) for p in inputs if Path(p).name.startswith("ใบงานผู้อ่าน-")), None)
links = ["## ไฟล์ที่ส่งต่อ", "",
         *[f"- ข้อมูลดิบฉบับเต็ม: [ข้อมูลดิบ/{Path(p).name}](ข้อมูลดิบ/{Path(p).name})" for p in raw_files],
         "- ข้อเสนอและเอกสารต้นฉบับ: [ข้อเสนอเดิม/](ข้อเสนอเดิม/)",
         *([f"- ใบงานผู้อ่านเดิม: [ข้อเสนอเดิม/{reader_sheet}](ข้อเสนอเดิม/{reader_sheet})"] if reader_sheet else []),
         "- ผลตรวจเดิม: ไม่มีไฟล์ผลตรวจในชุดรับเข้า", "- ผลเจาะ: ยังไม่ถึงขั้นผลิต", ""]
if port == PARK:
    name = f"พักงาน-{code}.md"
    text = "\n".join([f"# พักงาน — {code}", "", f"- รหัสข่าว: {code}", f"- แหล่งหลัก: RYT9 / {source}, {link}", "",
                      "## เหตุผลที่พักงาน", "", (r.get("เหตุผลที่พักงาน") or "").strip(), "",
                      *(["## ข้อจำกัดและสถานะ", "", r["ข้อจำกัดและสถานะ"].strip(), ""] if s("ข้อจำกัดและสถานะ") else []), *links])
else:
    name = f"ใบงาน-{code}.md"
    lines = [f"# ใบงานตั้งประเด็น — {code}", "",
             f"- รหัสข่าว: {code}", f"- category: {port}", f"- subcat: {r['subcat']}", f"- วันที่ข่าว: {s('วันที่ข่าว')}",
             f"- แหล่งหลัก: RYT9 / {source}, {link}", f"- หลักฐานที่ใช้ตั้งประเด็น: {s('หลักฐานที่ใช้ตั้งประเด็น')}",
             f"- tags: {', '.join(t.strip() for t in r.get('tags') or [] if t.strip()) or 'ไม่มี'}", "",
             "## ผู้อ่านหลัก", "", r["ผู้อ่านหลัก"].strip(), "", "## คำถามหลัก", "", r["คำถามหลัก"].strip(), ""]
    if s("เหตุผลที่เปลี่ยนผู้อ่านหรือคำถาม"):
        lines += ["## เหตุผลที่เปลี่ยนผู้อ่านหรือคำถาม", "", r["เหตุผลที่เปลี่ยนผู้อ่านหรือคำถาม"].strip(), ""]
    lines += ["## ข้อมูลตั้งต้นจากข้อเสนอ", "", r["ข้อมูลตั้งต้นจากข้อเสนอ"].strip(), "",
              "## สิ่งที่นักเจาะต้องตรวจ", "", *[f"{k}. {t}" for k, t in enumerate(items("สิ่งที่นักเจาะต้องตรวจ"), 1)], "",
              "## เกณฑ์ตอบคำถาม", "", *[f"- {t}" for t in items("เกณฑ์ตอบคำถาม")], "",
              "## ข้อจำกัดและสถานะ", "", (r.get("ข้อจำกัดและสถานะ") or "").strip() or "ไม่ได้ระบุ", "", *links]
    text = "\n".join(lines)
files = [{"name": f"{code}/ข้อมูลดิบ/{Path(p).name}", "from": p} for p in raw_files]
files += [{"name": f"{code}/ข้อเสนอเดิม/{rel_in(p)}", "from": p} for p in old]
files.append({"name": f"{code}/{name}", "text": text})
print(f"ข่าว {code} → {port}" + (f" / {r.get('subcat')}" if port != PARK else ""))
write("_form_result.json", {"port": port, "files": files})
