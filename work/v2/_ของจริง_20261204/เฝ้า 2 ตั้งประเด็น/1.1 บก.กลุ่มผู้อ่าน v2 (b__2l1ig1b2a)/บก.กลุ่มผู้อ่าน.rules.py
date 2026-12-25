"""กติกาของกล่อง "1.1 บก.กลุ่มผู้อ่าน v2" (เฝ้า 2 ตั้งประเด็น · AI คิดอย่างเดียว)

ANVIL รัน `python บก.กลุ่มผู้อ่าน.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ข่าว ryt9-<เลขข่าว>.md ในขาเข้า แนบให้ AI อ่าน
after:  ตรวจคำตอบของ AI แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <เลขข่าว>/ (ผังเดียวกับที่ 2.2 เคยส่งเฝ้า 3 สำเร็จ 28 พ.ย. 2569)
    <เลขข่าว>/ข้อมูลดิบ/<ไฟล์ขาเข้าทุกไฟล์>   คัดลอกตรงต้นฉบับทุกไบต์ (from)
    <เลขข่าว>/รายละเอียดข่าว-<เลขข่าว>.md     หัวเรื่องจากช่องข้อมูลในไฟล์ข่าว + เนื้อข่าวทั้งหมดตามต้นฉบับทุกตัวอักษร
    <เลขข่าว>/ใบงานผู้อ่าน-<เลขข่าว>.md       จากคำตอบของ AI
คำตอบไม่ครบ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าขาดอะไร · ขาเข้าไม่มีไฟล์ข่าว = หยุด ไม่เรียก AI (ทำซ้ำก็ไม่ดีขึ้น)
"""
import json
import re
import sys
from pathlib import Path

PORT = "ข้อเสนอพร้อมคำถามผู้อ่าน"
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


if len(raws) != 1:
    write("_form_before.json" if stage == "before" else "_form_result.json",
          {"error": f"ขาเข้าต้องมีไฟล์ข่าว ryt9-<เลขข่าว>.md 1 ไฟล์ (ได้ {len(raws)}: {', '.join(inputs[:5])})", "retry": False})
    sys.exit(0)
raw_rel = raws[0]
code = re.fullmatch(r"ryt9-(\d+)\.md", Path(raw_rel).name).group(1)
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")

if stage == "before":
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์")
    write("_form_before.json", {"attach": inputs})
    sys.exit(0)


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer["record"]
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
flat = {k: " ".join(v.split()) if isinstance(v, str) else v for k, v in r.items()}
checks = [("สิ่งที่เกิดขึ้น", 20), ("ผู้อ่านหลัก", 5), ("สถานการณ์และเหตุผลที่เลือก", 20), ("คำถามหลัก", 10), ("คำตอบที่ต้นทางให้แล้ว", 10)]
short = [k for k, n in checks if len(flat.get(k) or "") < n]
todo = [" ".join(x.split()) for x in r.get("สิ่งที่ควรตรวจต่อ") or [] if len(" ".join(x.split())) >= 10]
problems = []
if short:
    problems.append("ช่องที่ว่างหรือสั้นเกินไป: " + ", ".join(short))
if not todo:
    problems.append("สิ่งที่ควรตรวจต่อ ต้องมีอย่างน้อย 1 ข้อ ข้อละหนึ่งเรื่อง")
if flat.get("คำถามหลัก") and not flat["คำถามหลัก"].rstrip("”\"' ").endswith("?"):
    problems.append("คำถามหลัก ต้องเป็นคำถามหนึ่งข้อ ลงท้ายด้วย ?")
i = raw_text.find("## เนื้อข่าว")
body = raw_text[i + len("## เนื้อข่าว"):].strip("\r\n") if i >= 0 else ""
if not body.strip() and r.get("สถานะการอ่าน") == "อ่านจากเนื้อข่าวที่เฝ้า 1 คัดจากลิงก์ต้นทาง":
    problems.append("ไฟล์ข่าวไม่มีเนื้อข่าว แต่สถานะการอ่านบอกว่าอ่านจากเนื้อข่าว ให้เลือก “ไม่มีเนื้อข่าว” และเขียนข้อจำกัด")
if problems:
    write("_form_result.json", {"error": " · ".join(problems), "retry": True})
    sys.exit(0)

title = field("หัวข้อข่าว") or re.sub(r"^#\s*(RYT9\s*—\s*)?", "", raw_text.splitlines()[0]).strip()
link = field("ลิงก์ต้นทาง").strip("<>")
source = field("ผู้ส่ง") or "สำนักข่าวอินโฟเควสท์"
status = r["สถานะการอ่าน"]
raw_names = [Path(p).name for p in inputs]

detail = (f"# {title}\n\n"
          f"- สำนักข่าว: RYT9 · {source}\n"
          f"- ผู้ส่ง: {field('ผู้ส่ง') or 'ไม่พบข้อมูล'}\n"
          f"- เวลาเผยแพร่: {field('เวลา') or 'ไม่พบข้อมูล'}\n"
          f"- หมวดหมู่: {field('หมวดหมู่') or 'ไม่พบข้อมูล'}\n"
          f"- แท็ก: {field('แท็ก') or 'ไม่พบข้อมูล'}\n"
          f"- ลิงก์ต้นทาง: <{link}>\n"
          f"- สถานะการอ่าน: {status}\n"
          f"- ต้นฉบับ: [ข้อมูลดิบ/{Path(raw_rel).name}](ข้อมูลดิบ/{Path(raw_rel).name})\n\n"
          "## เนื้อข่าว\n\n"
          + (body + "\n" if body.strip() else f"ไฟล์ข่าวจากเฝ้า 1 ไม่มีเนื้อข่าว · ลิงก์ต้นทาง <{link}> · ข้อจำกัด: {flat['ข้อจำกัด'] or 'ไม่ได้ระบุ'}\n"))


def para(k: str) -> str:
    return (r.get(k) or "").strip()


sheet = [f"# ใบงานผู้อ่าน — {code}", "", f"รหัสข่าว: {code}", "",
         "## ไฟล์ต้นฉบับที่แนบ", "",
         *[f"- [ข้อมูลดิบ/{n}](ข้อมูลดิบ/{n})" for n in raw_names],
         f"- [รายละเอียดข่าว-{code}.md](รายละเอียดข่าว-{code}.md)", "",
         "## ที่มาและสถานะการอ่าน", "", f"RYT9 · {source} — [ข่าวต้นทาง]({link})", "", status, "",
         "## สิ่งที่เกิดขึ้น", "", para("สิ่งที่เกิดขึ้น"), "",
         "## ผู้อ่านหลัก", "", para("ผู้อ่านหลัก"), "",
         "## สถานการณ์และเหตุผลที่เลือก", "", para("สถานการณ์และเหตุผลที่เลือก"), "",
         "## คำถามหลักของผู้อ่าน", "", f"“{para('คำถามหลัก').strip('“”')}”", "",
         "## คำตอบที่ต้นทางให้แล้ว", "", para("คำตอบที่ต้นทางให้แล้ว"), "",
         "## สิ่งที่ควรตรวจต่อและหลักฐานที่ต้องหา", "", *[f"- {t}" for t in todo], ""]
for k, head in (("ข้อสังเกตเทรดเดอร์", "ข้อสังเกตสำหรับเทรดเดอร์"), ("ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว", "ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว"),
                ("ข้อจำกัด", "ข้อจำกัด")):
    if para(k):
        sheet += [f"## {head}", "", para(k), ""]
sheet += ["## รายการไฟล์ในชิ้นงาน", "",
          "- ข้อมูลดิบ: " + ", ".join(f"[ข้อมูลดิบ/{n}](ข้อมูลดิบ/{n})" for n in raw_names),
          f"- รายละเอียดข่าว: [รายละเอียดข่าว-{code}.md](รายละเอียดข่าว-{code}.md)",
          f"- ใบงานผู้อ่าน: [ใบงานผู้อ่าน-{code}.md](ใบงานผู้อ่าน-{code}.md)",
          "- ผลเจาะ: ยังไม่ถึงขั้นผลิต", ""]

files = [{"name": f"{code}/ข้อมูลดิบ/{Path(p).name}", "from": p} for p in inputs]
files += [{"name": f"{code}/รายละเอียดข่าว-{code}.md", "text": detail},
          {"name": f"{code}/ใบงานผู้อ่าน-{code}.md", "text": "\n".join(sheet)}]
print(f"ข่าว {code}: ผู้อ่าน {flat['ผู้อ่านหลัก'][:60]} · ตรวจต่อ {len(todo)} ข้อ")
write("_form_result.json", {"port": PORT, "files": files})
