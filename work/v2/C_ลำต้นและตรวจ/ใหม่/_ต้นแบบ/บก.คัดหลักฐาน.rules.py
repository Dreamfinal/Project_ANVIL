"""กติกาของกล่อง "6.2 บก.คัดหลักฐาน" (เฝ้า 3 · กรุ๊ป 6 · ตรวจตัวเลขและหลักฐาน v2 · AI คิดอย่างเดียว · ไม่เปิดเว็บ)
สาย v2 (4 ธ.ค. 2569 · ชุด C) ทำตาม work/v2/สัญญาไฟล์.md ข้อ 2 และ "กรุ๊ป 6"

ANVIL รัน `python บก.คัดหลักฐาน.rules.py before|after <โฟลเดอร์งาน>`
before: แนบไฟล์ข้อความที่ไม่ซ้ำกันให้ AI อ่าน (ต้นฉบับ/ แนบเท่าที่พองบ) และบอกทุกรหัสพร้อมกองที่ใช้ได้ของแต่ละรหัส
after:  ตรวจคำตอบ แล้วทำชิ้นงานเป็นโฟลเดอร์ <id>/ ส่งทาง หลักฐาน (ไปเฝ้า 4 · ผลเจาะ v2) หรือ พักงาน (ไป 6.3)
    <id>/<ทุกไฟล์ขาเข้า>                       ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from)
    <id>/ผลคัดหลักฐาน-<id>.md                  หัวข้อตามสัญญาทุกตัวอักษร (กติกาเขียนหัวข้อและรายการเอง จากการตัดสินของ AI)
    <id>/_หลักฐาน-<id>.json                    {"T3": "ผ่าน", "R1": "ข่าวต้นทางรายงาน", "B1-2": "ใช้โดยมีเงื่อนไข", ...} ทุกรหัสมีกอง
    <id>/_ข้อเท็จจริงข่าวต้นทาง-<id>.json        รหัส R ที่ดึงจากข่าวต้นทาง รูปเดียวกับไฟล์ข้อเท็จจริงอื่น (ชุด C เพิ่ม ให้ QC ตามรหัส R ได้)
กอง: ผ่าน (T) · จากกิ่ง (B และ P ที่ผ่าน) · ข่าวต้นทางรายงาน (R) · ใช้โดยมีเงื่อนไข (ทุกชุด) · ตัดเพราะผิด (T B P ที่ 6.1 ยืนยันว่าไม่ตรงเท่านั้น)
    AI เลือก ผ่าน / ใช้โดยมีเงื่อนไข / ตัดเพราะผิด · กติกาเป็นคนวาง B และ P ที่ผ่านลงกอง จากกิ่ง
กติกา (ไม่ใช่ AI) ตัดสินว่าข้อไหนผ่านได้: คำยกตรงต้นฉบับ หรือ 6.1 ตรง (ยืนยันคำยกได้) · ไม่ใช่ความเห็น/คาดการณ์ · 6.1 ไม่ได้บอกว่าไม่ตรง
    AI ใส่ ผ่าน ให้ข้อที่ผ่านไม่ได้ = กติกาย้ายไป ใช้โดยมีเงื่อนไข เอง พร้อมเหตุ (ทางที่ทำน้อยกว่า ไม่ต้องตอบใหม่)
    AI ตัดข้อที่ 6.1 ไม่ได้ยืนยันว่าผิด = ตีกลับ · ข้อที่ 6.1 ยืนยันว่าไม่ตรงแล้วจะใช้ต่อ ต้องใช้ค่าที่ถูกในถ้อยคำ (ไม่ใช้ค่าที่ผิดแทนเงียบ ๆ)
รหัส R: คำยกต้องอยู่ในข่าวต้นทาง (ข่าวต้นทาง-<id>.md) ตรงตัว (ไม่สนช่องว่าง) · ผู้พูดต้องเป็นคนพูดจริงหรือผู้ออกเอกสาร ห้ามเป็นสำนักข่าว
    ข่าวมาจากเว็บไหนก็ได้: รหัสข่าว ลิงก์ข่าว ชื่อที่ห้ามเอ่ย อ่านจาก _คัดข่าว-<id>.json (ไม่มีหรือผิดรูป = หยุด ไม่ลองซ้ำ)
พักงานเฉพาะเมื่อขาดผลเจาะ ไฟล์ข้อเท็จจริงลำต้น ผลตรวจตัวเลข หรือข่าวต้นทาง (กติกาตัดสินเอง) · AI เลือกพักไม่ได้
    (Claude หลัก 4 ธ.ค. 2569 ตัดสินแบบนี้ให้นักเจาะ ชุด C ใช้แบบเดียวกันที่ 6.2: ข้อขัดกันใส่ใน ช่องว่างที่ห้ามเขียนเกิน)
ไม่มีไฟล์กิ่ง ราคา แก่นข่าว หรือรวมผลกิ่ง = ยังทำงานได้ (แก่นข่าวให้ AI เขียนแทนในช่อง แก่นข่าวสำรอง)
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "หลักฐาน", "พักงาน"
CHOICES = ["ผ่าน", "ใช้โดยมีเงื่อนไข", "ตัดเพราะผิด"]
R_CHOICES = ["ข่าวต้นทางรายงาน", "ใช้โดยมีเงื่อนไข"]
PILES = ["ผ่าน", "ข่าวต้นทางรายงาน", "ใช้โดยมีเงื่อนไข", "จากกิ่ง", "ตัดเพราะผิด"]
R_MAX = 15
SRC_ATTACH_MAX = 450_000  # เหมือน 6.1
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดต ANVIL ของเครื่องนี้ก่อน", "retry": False})
    sys.exit(0)
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    write(OUT, {"error": "ไม่มีไฟล์ขาเข้า", "retry": False}); sys.exit(0)
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def folder_note(p: str) -> bool:
    """ANVIL's own folder note: _data-*.json at the top, or one an earlier AI copied deeper ({"folder": ...} only)."""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    if "/" not in rel[p]:
        return True
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


inputs = [p for p in inputs if not folder_note(p)]
sha = {p: hashlib.sha256((job / p).read_bytes()).hexdigest() for p in inputs}
in_old = lambda p: rel[p].startswith(("ข้อเสนอเดิม/", "แนบจากงานก่อน/"))  # noqa: E731
in_src = lambda p: rel[p].startswith("ต้นฉบับ/")  # noqa: E731
depth = lambda p: (in_old(p), rel[p].count("/"), len(rel[p]))  # noqa: E731
pick = lambda pat: next(iter(sorted((p for p in inputs if re.fullmatch(pat, Path(p).name)), key=depth)), None)  # noqa: E731
# @@ข่าวของชิ้น@@
dig = pick(rf"ผลเจาะ-{code}\.md")
check_file = pick(rf"_ผลตรวจตัวเลข-{code}\.json")
core_file = pick(rf"_แก่นข่าว-{code}\.json")
merge_file = pick(rf"รวมผลกิ่ง-{code}\.md")
# @@ของกลางv2@@
# @@อ่านรหัสข้อเท็จจริง@@
facts, fact_files, fact_bad = read_facts(code, pick)
bad = list(fact_bad)
checks = {}
if check_file:
    try:
        checks = json.loads((job / check_file).read_text(encoding="utf-8-sig"))
        if not isinstance(checks, dict) or not all(isinstance(v, dict) for v in checks.values()):
            bad.append(f"{rel[check_file]} ต้องเป็น {{\"T1\": {{\"ผล\": …}}, …}}")
    except ValueError as e:
        bad.append(f"{rel[check_file]} ไม่ใช่ JSON ({e})")
core = None
if core_file:
    try:
        core = json.loads((job / core_file).read_text(encoding="utf-8-sig"))
        if not isinstance(core, dict) or not isinstance(core.get("แก่น"), str) or not core["แก่น"].strip():
            bad.append(f"{rel[core_file]} ต้องมีช่อง แก่น เป็นข้อความ")
    except ValueError as e:
        bad.append(f"{rel[core_file]} ไม่ใช่ JSON ({e})")
if bad:
    write(OUT, {"error": "ไฟล์ของชิ้นผิดรูป (ต้องแก้ที่กล่องที่เขียนไฟล์นั้น ไม่ใช่ให้ AI ตอบใหม่): " + " · ".join(bad[:8]), "retry": False})
    sys.exit(0)
missing = ([f"ผลเจาะ-{code}.md"] if not dig else []) + ([f"_ข้อเท็จจริงลำต้น-{code}.json"] if "ลำต้น" not in fact_files else []) \
    + ([f"_ผลตรวจตัวเลข-{code}.json"] if not check_file else []) + ([f"{NEWS_FILE.format(code)} (ข่าวต้นทาง)"] if not raw else [])
ids = [f["รหัส"] for f in facts]
by_id = {f["รหัส"]: f for f in facts}
raw_text = (job / raw).read_text(encoding="utf-8-sig") if raw else ""
NO_CHECK = {"ผล": "ตรวจไม่ได้", "ค่าที่ถูก": "", "คำยกต้นทาง": "", "ยืนยันคำยก": "ไม่ยืนยัน", "กติกาย้าย": "ผลตรวจตัวเลขไม่มีรหัสนี้"}
verdict = lambda k: {**NO_CHECK, **checks[k]} if k in checks else NO_CHECK  # noqa: E731


def why_not_pass(k: str) -> str:
    """"" เมื่อข้อนี้ลงกองที่ผ่านได้ · ไม่งั้นเหตุที่ต้องเป็น ใช้โดยมีเงื่อนไข"""
    f, v = by_id[k], verdict(k)
    if f.get("ชนิด", "ข้อเท็จจริง") != "ข้อเท็จจริง":
        return f"เป็น{f['ชนิด']} ต้องบอกว่าใครคิดหรือใครคาด"
    if v["ผล"] == "ไม่ตรง":
        return ""  # ใช้ค่าที่ถูกได้ (ผลตรวจยืนยันด้วยคำยกต้นทางแล้ว) ตรวจถ้อยคำแยกต่างหาก
    if f["ตรวจคำยก"] == "ตรง" or (v["ผล"] == "ตรง" and v["ยืนยันคำยก"] != "ไม่ยืนยัน"):
        return ""
    return (f"คำยกเดิม {f['ตรวจคำยก']} และผลตรวจตัวเลข {v['ผล']}" + (f" ({v['กติกาย้าย']})" if v.get("กติกาย้าย") else "")
            + " จึงยังยืนยันกับต้นฉบับไม่ได้")


def src_url(p: str) -> str:
    m = re.search(r"^URL:\s*(\S+)", (job / p).read_text(encoding="utf-8-sig", errors="replace")[:3000], re.M)
    return m.group(1) if m else "ไม่ระบุ"


if stage == "before":
    seen, attach, big, used = set(), [], [], 0
    for p in sorted(inputs, key=lambda p: (in_src(p), in_old(p), rel[p].count("/"), len(rel[p]))):
        if p.endswith((".md", ".json", ".txt")) and sha[p] not in seen:
            seen.add(sha[p])
            size = (job / p).stat().st_size
            if in_src(p) and used + size > SRC_ATTACH_MAX:
                big.append(p); continue
            used += size; attach.append(p)
    print(f"ข่าว {code} · แนบให้ AI {len(attach)} ไฟล์ · รหัส {len(ids)} ({', '.join(fact_files) or 'ไม่มี'})"
          + (" · มีแก่นข่าว" if core else " · ไม่มีแก่นข่าว") + (f" · ขาด {', '.join(missing)} (จะพักงาน)" if missing else ""))
    lines = []
    for f in facts:
        v = verdict(f["รหัส"])
        why = why_not_pass(f["รหัส"])
        can = ("ตัดเพราะผิด หรือใช้ต่อด้วยค่าที่ถูก " + v["ค่าที่ถูก"]) if v["ผล"] == "ไม่ตรง" else \
            ("ใช้โดยมีเงื่อนไข เท่านั้น (" + why + ")") if why else ("ผ่าน หรือ ใช้โดยมีเงื่อนไข")
        lines.append(f"- {f['รหัส']} ({f['ชุด']}) · ชนิด {f.get('ชนิด', 'ไม่ระบุ')} · คำยกเดิม {f['ตรวจคำยก']} · ผลตรวจตัวเลข {v['ผล']} "
                     f"({v['ยืนยันคำยก']}) · กองที่ใช้ได้: {can}")
    prompt = ("ทุกรหัสต้องมีหนึ่งรายการในช่อง คัด กองที่ใช้ได้ของแต่ละรหัสตามกติกา:\n" + "\n".join(lines)) if facts else ""
    prompt += ("\nชิ้นนี้มีใบแก่นข่าวแล้ว: ช่อง แก่นข่าวสำรอง ใส่ \"\"" if core else
               "\nชิ้นนี้ไม่มีใบแก่นข่าว: เขียนแก่นข่าวหนึ่งถึงสองประโยคในช่อง แก่นข่าวสำรอง")
    if missing:
        prompt = (f"ขาเข้าขาด {', '.join(missing)} กติกาของกล่องจะพักงานข่าวนี้เอง ให้ตอบแบบฟอร์มสั้น ๆ "
                  "ช่องข้อความใส่ \"\" และรายการใส่ []")
    if big:
        prompt += ("\nไฟล์ต้นฉบับต่อไปนี้ยาวเกินงบแนบจึงไม่ได้แนบมา (กล่องนี้ไม่เปิดเว็บ ใช้ผลตรวจตัวเลขแทน): "
                   + " | ".join(f"{rel[p]} (URL {src_url(p)})" for p in big))
    write("_form_before.json", {"attach": attach, **({"prompt": prompt.strip()} if prompt.strip() else {})})
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer["record"]
WEB_LINKS = False
# @@ตรวจลิงก์รุ่น4@@
s = lambda x: " ".join(str(x or "").split())  # noqa: E731
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
nums = lambda x: re.findall(r"\d+(?:\.\d+)?", str(x or "").replace(",", ""))  # noqa: E731
problems = []
picks = [x for x in (r.get("คัด") or []) if isinstance(x, dict)]
news = [x for x in (r.get("ข่าวต้นทาง") or []) if isinstance(x, dict)]
gaps = [s(x) for x in (r.get("ช่องว่างที่ห้ามเขียนเกิน") or []) if s(x)]
decided = {}  # รหัส → (กอง, ถ้อยคำ, เงื่อนไข, เหตุผล, เหตุที่กติกาย้าย)
if not missing:
    if answer.get("port") != PASS:
        problems.append(f"port ต้องเป็น {PASS} ข่าวที่มาถึงต้องทำ ข้อที่ขัดกันใส่ในช่อง ช่องว่างที่ห้ามเขียนเกิน")
    got = [s(x.get("รหัส")) for x in picks]
    dup = sorted({k for k in got if got.count(k) > 1})
    if dup:
        problems.append(f"รหัส {', '.join(dup)} มีมากกว่าหนึ่งรายการในช่อง คัด")
    lack = [k for k in ids if k not in got]
    if lack:
        problems.append(f"ยังไม่ได้คัดรหัส {', '.join(lack[:12])} ทุกรหัสต้องมีกอง")
    extra = [k for k in got if k not in by_id]
    if extra:
        problems.append(f"รหัส {', '.join(extra[:8])} ไม่มีในไฟล์ข้อเท็จจริง (รหัส R ใส่ในช่อง ข่าวต้นทาง)")
    for x in picks:
        k, pile = s(x.get("รหัส")), x.get("กอง")
        if k not in by_id:
            continue
        v, words, cond, reason = verdict(k), s(x.get("ถ้อยคำที่ใช้ได้")), s(x.get("เงื่อนไข")), s(x.get("เหตุผล"))
        if pile not in CHOICES:
            problems.append(f"{k}: กอง ต้องเป็นหนึ่งใน {' | '.join(CHOICES)}"); continue
        if pile == "ตัดเพราะผิด":
            if v["ผล"] != "ไม่ตรง":
                problems.append(f"{k}: ตัดได้เฉพาะข้อที่ผลตรวจตัวเลขยืนยันว่าไม่ตรง (ข้อนี้ผลตรวจ {v['ผล']}) "
                                "ให้จัดเป็น ใช้โดยมีเงื่อนไข พร้อมถ้อยคำที่ใช้ได้และเงื่อนไข")
            if size(reason) < 10:
                problems.append(f"{k}: ตัดเพราะผิด ต้องบอกเหตุผล (ผิดอะไร ค่าที่ถูกคืออะไร)")
            decided[k] = (pile, words, cond, reason, "")
            continue
        if size(words) < 10:
            problems.append(f"{k}: ถ้อยคำที่ใช้ได้ ว่างหรือสั้นเกินไป (เขียนประโยคที่นักเขียนใช้ได้ พร้อมคนพูดหรือผู้ออกเอกสาร)")
        if v["ผล"] == "ไม่ตรง" and [n for n in nums(v["ค่าที่ถูก"]) if n not in nums(words)]:
            problems.append(f"{k}: ผลตรวจตัวเลขยืนยันว่าค่าที่ถูกคือ {v['ค่าที่ถูก']} ถ้าจะใช้ต่อ ถ้อยคำต้องใช้ค่าที่ถูก ไม่งั้นให้ ตัดเพราะผิด")
        moved = ""
        if pile == "ผ่าน" and why_not_pass(k):
            pile, moved = "ใช้โดยมีเงื่อนไข", why_not_pass(k)
        elif pile == "ใช้โดยมีเงื่อนไข" and size(cond) < 5:
            problems.append(f"{k}: ใช้โดยมีเงื่อนไข ต้องบอกเงื่อนไข (สิ่งที่ผู้อ่านต้องรู้เมื่อใช้ข้อนี้)")
        if pile == "ผ่าน" and by_id[k]["ชุด"] != "ลำต้น":
            pile = "จากกิ่ง"
        decided[k] = (pile, words, cond, reason, moved)
    # รหัส R
    rids = [s(x.get("รหัส")) for x in news]
    if rids != [f"R{k}" for k in range(1, len(news) + 1)]:
        problems.append(f"รหัสในช่อง ข่าวต้นทาง ต้องเรียง R1, R2, R3 … ไม่ข้ามไม่ซ้ำ (ได้ {', '.join(rids) or 'ไม่มี'})")
    if not 1 <= len(news) <= R_MAX:
        problems.append(f"ช่อง ข่าวต้นทาง ต้องมี 1–{R_MAX} ข้อ (แกนข่าวจากข่าวต้นทาง: เกิดอะไรขึ้น ใครพูด ตัวเลขหลัก)")
    for x in news:
        k = s(x.get("รหัส"))
        if x.get("กอง") not in R_CHOICES:
            problems.append(f"{k}: กอง ต้องเป็น {' | '.join(R_CHOICES)}")
        if x.get("ชนิด") not in KINDS:
            problems.append(f"{k}: ชนิด ต้องเป็น {' | '.join(KINDS)}")
        for fld in ("ข้อความ", "ถ้อยคำที่ใช้ได้"):
            if size(x.get(fld)) < 10:
                problems.append(f"{k}: ช่อง {fld} ว่างหรือสั้นเกินไป")
        if size(x.get("ผู้พูด")) < 2:
            problems.append(f"{k}: ต้องบอกผู้พูด (คนพูดจริงหรือผู้ออกเอกสารที่ข่าวอ้าง)")
        gap = quote_gap(x.get("คำยก"), [raw_text])
        if gap:
            problems.append(f"{k}: คำยกต้องคัดจากข่าวต้นทาง {rel[raw]} ตรงตัว ({gap})")
        if x.get("กอง") == "ใช้โดยมีเงื่อนไข" and size(x.get("เงื่อนไข")) < 5:
            problems.append(f"{k}: ใช้โดยมีเงื่อนไข ต้องบอกเงื่อนไข")
    # นับหลังกติกาย้ายความเห็นและคาดการณ์ไป ใช้โดยมีเงื่อนไข (r_pile ข้างล่าง): ถ้านับก่อนย้าย ข่าวที่ R ทุกข้อเป็นเป้าหรือคำคาดของผู้บริหาร
    # จะผ่านไปโดยหัวข้อ ข่าวต้นทางรายงาน ว่าง (เทสต์ทั้งสาย ชุด G 4 ธ.ค. 2569 ข่าว 12860144)
    if not any(x.get("กอง") == "ข่าวต้นทางรายงาน" and x.get("ชนิด") == "ข้อเท็จจริง" for x in news) and news:
        problems.append("ต้องมีรหัส R ชนิด ข้อเท็จจริง ในกอง ข่าวต้นทางรายงาน อย่างน้อยหนึ่งข้อ (ข่าวต้องมีแกนว่าเกิดอะไรขึ้นจากข่าวต้นทาง"
                        " · ความเห็นและคาดการณ์ กติกาย้ายไป ใช้โดยมีเงื่อนไข เสมอ จึงนับไม่ได้)")
    # ชื่อสำนักข่าว: ทุกอย่างที่ไปถึงนักเขียน
    for where, t in ([("แก่นข่าวสำรอง", r.get("แก่นข่าวสำรอง"))]
                     + [(f"{s(x.get('รหัส'))} {fld}", x.get(fld)) for x in picks for fld in ("ถ้อยคำที่ใช้ได้", "เงื่อนไข", "เหตุผล")]
                     + [(f"{s(x.get('รหัส'))} {fld}", x.get(fld)) for x in news for fld in ("ข้อความ", "ผู้พูด", "ถ้อยคำที่ใช้ได้", "เงื่อนไข")]
                     + [("ช่องว่างที่ห้ามเขียนเกิน", g) for g in gaps]):
        if outlet_in(t):
            problems.append(f"{where}: เอ่ยชื่อสำนักข่าว \"{outlet_in(t)}\" ให้อ้างคนพูดจริงหรือผู้ออกเอกสาร (ข่าวต้นทางเรียกว่า ข่าวต้นทาง)")
            break
    if core and s(r.get("แก่นข่าวสำรอง")):
        problems.append("ชิ้นนี้มีใบแก่นข่าวแล้ว ช่อง แก่นข่าวสำรอง ต้องเป็น \"\" (กติกาคัดแก่นข่าวจากใบแก่นข่าวเอง)")
    if not core and size(r.get("แก่นข่าวสำรอง")) < 20:
        problems.append("ชิ้นนี้ไม่มีใบแก่นข่าว ต้องเขียนแก่นข่าวหนึ่งถึงสองประโยคในช่อง แก่นข่าวสำรอง")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]) + (f" (และอีก {len(problems) - 12} ข้อ)" if len(problems) > 12 else ""),
                                "retry": True})
    sys.exit(0)

mine = f"ผลคัดหลักฐาน-{code}.md" if not missing else f"พักงาน-{code}.md"
piles_name, r_name = f"_หลักฐาน-{code}.json", f"_ข้อเท็จจริงข่าวต้นทาง-{code}.json"
files = []
for p in inputs:
    name = rel[p]
    if name in (mine, piles_name, r_name):
        name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
    files.append({"name": f"{code}/{name}", "from": p})
links = ["## ไฟล์ในแพ็ก", "",
         *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else []),
         *([f"- ผลเจาะ (ลำต้น): [{rel[dig]}]({rel[dig]})"] if dig else []),
         *([f"- ผลตรวจตัวเลข: [{rel[p]}]({rel[p]})" for p in [pick(rf"ผลตรวจตัวเลข-{code}\.md")] if p]),
         *([f"- ใบแก่นข่าว: [{rel[p]}]({rel[p]})" for p in [pick(rf"ใบแก่นข่าว-{code}\.md")] if p]),
         *([f"- รวมผลกิ่ง: [{rel[merge_file]}]({rel[merge_file]})"] if merge_file else []),
         *[f"- ข้อเท็จจริง{k} (โปรแกรมอ่าน): [{rel[p]}]({rel[p]})" for k, p in fact_files.items()],
         *([f"- กองของทุกรหัส (โปรแกรมอ่าน): [{piles_name}]({piles_name})", f"- รหัส R จากข่าวต้นทาง (โปรแกรมอ่าน): [{r_name}]({r_name})"]
           if not missing else []),
         *(["- ต้นฉบับจากเว็บ (ดึงตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/)"] if any(in_src(p) for p in inputs) else []), ""]
if missing:
    text = "\n".join([f"# พักงาน — {code}", "", "## เหตุผลที่พักงาน", "",
                      f"ขาเข้าขาด {', '.join(missing)} บก.คัดหลักฐานจึงคัดไม่ได้ ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)", "", *links])
    files.append({"name": f"{code}/{mine}", "text": text})
    print(f"ข่าว {code} → พักงาน · ขาด {', '.join(missing)}")
    write("_form_result.json", {"port": PARK, "files": files})
    sys.exit(0)


def where_from(k: str) -> str:
    f, v = by_id[k], verdict(k)
    names = [rel[p] for p in source_files(f["_แหล่ง"])]
    return (f" · แหล่ง: {src_name(f)}" + (f" · ต้นฉบับ: {', '.join(names)}" if names else "")
            + f" · ตรวจ: คำยก{f['ตรวจคำยก']} / ตัวเลข{v['ผล']}" + (" (ใช้ค่าที่ถูกจากผลตรวจตัวเลข)" if v["ผล"] == "ไม่ตรง" else ""))


def line(k: str) -> str:
    pile, words, cond, reason, moved = decided[k]
    return (f"- **{k}** {words}" + (f" · เงื่อนไข: {cond}" if cond and pile == "ใช้โดยมีเงื่อนไข" else "")
            + (f" · เงื่อนไข (กติกาย้ายจากผ่าน): {moved}" if moved else "") + where_from(k))


def r_line(x: dict) -> str:
    return (f"- **{s(x.get('รหัส'))}** {s(x.get('ถ้อยคำที่ใช้ได้'))} · ผู้พูด: {s(x.get('ผู้พูด'))}"
            + (f" · เงื่อนไข: {s(x.get('เงื่อนไข'))}" if x.get("กอง") == "ใช้โดยมีเงื่อนไข" else "")
            + f" · คำยกจากข่าวต้นทาง: “{s(x.get('คำยก'))}”")


of = lambda pile: [k for k in ids if decided[k][0] == pile]  # noqa: E731
r_pile = {s(x.get("รหัส")): (x.get("กอง") if x.get("ชนิด") == "ข้อเท็จจริง" else "ใช้โดยมีเงื่อนไข") for x in news}
r_moved = {s(x.get("รหัส")) for x in news if x.get("ชนิด") != "ข้อเท็จจริง" and x.get("กอง") != "ใช้โดยมีเงื่อนไข"}
if core:
    exp = core.get("ผิดจากที่คาด") if isinstance(core.get("ผิดจากที่คาด"), dict) else {}
    core_lines = [f"- แก่น: {s(core['แก่น'])}", *([f"- เปลี่ยนอะไร: {s(core['เปลี่ยนอะไร'])}"] if s(core.get("เปลี่ยนอะไร")) else []),
                  *([f"- ให้ใคร: {s(core['ให้ใคร'])}"] if s(core.get("ให้ใคร")) else []),
                  *([f"- ผิดจากที่คาด: {s(exp.get('สถานะ'))}" + (" · ไม่มีหลักฐานว่าใครคาดอะไร ห้ามเขียนว่าเกินคาดหรือต่ำกว่าคาด"
                                                               if s(exp.get("สถานะ")) == "งดตอบ" else
                                                               f" · ใครคาด: {s(exp.get('ใครคาด'))} · คาดอะไร: {s(exp.get('คาดอะไร'))}")]
                    if s(exp.get("สถานะ")) else []),
                  f"- ที่มา: [{rel[core_file]}]({rel[core_file]})"]
else:
    core_lines = [f"- แก่น: {s(r.get('แก่นข่าวสำรอง'))}", "- ที่มา: ไม่มีใบแก่นข่าวในชิ้นนี้ บก.คัดหลักฐานเขียนแทน"]
branch_gaps = []
if merge_file:
    mt = (job / merge_file).read_text(encoding="utf-8-sig", errors="replace")
    for title in ("ช่องว่างที่ห้ามเขียนเกิน", "รอดูเมื่อถึงวัน"):
        m = re.search(rf"^#+[^\n]*{title}[^\n]*\n(.*?)(?=^#|\Z)", mt, re.M | re.S)
        branch_gaps += [f"{ln.strip()} (จากรวมผลกิ่ง · {title})" for ln in (m.group(1).splitlines() if m else []) if ln.strip().startswith("- ")]
groups = {}
for k in of("จากกิ่ง"):
    m = re.match(r"B(\d+)-", k)
    groups.setdefault(f"กิ่ง {m.group(1)}" if m else "ราคา", []).append(k)
cut_lines = [f"- **{k}** ข้อเท็จจริงเขียน \"{s(by_id[k]['ข้อความ'])[:200]}\" · ค่าที่ถูก: {verdict(k)['ค่าที่ถูก']} · คำยกต้นทาง: "
             f"“{s(verdict(k)['คำยกต้นทาง'])[:300]}” ({verdict(k)['ยืนยันคำยก']}) · เหตุผล: {decided[k][3]}" for k in of("ตัดเพราะผิด")]
cond = [line(k) for k in of("ใช้โดยมีเงื่อนไข")] + [r_line(x) + (" · (กติกาย้าย: เป็นความเห็นหรือคาดการณ์)" if s(x.get("รหัส")) in r_moved else "")
                                                   for x in news if r_pile[s(x.get("รหัส"))] == "ใช้โดยมีเงื่อนไข"]
text = "\n".join([f"# ผลคัดหลักฐาน v2 — {code}", "",
                  "## แก่นข่าว", "", *core_lines, "",
                  "## ผ่าน", "", *([line(k) for k in of("ผ่าน")] or ["- ไม่มีข้อจากลำต้นที่ผ่านโดยไม่มีเงื่อนไข"]), "",
                  "## ข่าวต้นทางรายงาน", "", "อ้างคนพูดจริงตามช่อง ผู้พูด ห้ามเอ่ยชื่อสำนักข่าว", "",
                  *([r_line(x) for x in news if r_pile[s(x.get("รหัส"))] == "ข่าวต้นทางรายงาน"]), "",
                  "## ใช้โดยมีเงื่อนไข", "", *(cond or ["- ไม่มี"]), "",
                  "## จากกิ่ง", "", *([y for g, ks in groups.items() for y in [f"{g}:", *[line(k) for k in ks]]]
                                      or ["- ไม่มีข้อเท็จจริงใหม่จากกิ่งที่ผ่าน (กิ่งไม่ได้ค้นเพิ่ม หรือไม่มีไฟล์กิ่ง)"]), "",
                  "## ตัดเพราะผิด", "", *(cut_lines or ["- ไม่มี"]), "",
                  "## ช่องว่างที่ห้ามเขียนเกิน", "", *([f"- {g}" for g in gaps] + branch_gaps or ["- ไม่ได้บันทึกช่องว่าง"]), "",
                  *links])
piles = {**{k: decided[k][0] for k in ids}, **r_pile}
assert all(v in PILES for v in piles.values())
r_doc = {"ข่าว": code, "แหล่ง": {"S1": {"url": NEWS_LINK,
                                       "ผู้ออกเอกสาร": "ข่าวต้นทาง (ไม่เอ่ยชื่อ)", "ชื่อเอกสาร": s((re.search(r"^- หัวข้อข่าว:\s*(.+)$", raw_text, re.M) or [None, ""])[1]),
                                       "วันที่เผยแพร่": s((re.search(r"^- เวลา:\s*(.+)$", raw_text, re.M) or [None, ""])[1]),
                                       "ไฟล์ต้นฉบับ": [rel[raw]]}},
         "ข้อเท็จจริง": [{"รหัส": s(x.get("รหัส")), "หัวข้อ": "เกิดอะไรขึ้น", "ข้อความ": s(x.get("ข้อความ")), "ผู้พูด": s(x.get("ผู้พูด")),
                         "แหล่ง": "S1", "คำยก": s(x.get("คำยก")), "ตรวจคำยก": "ตรง", "ชนิด": x.get("ชนิด"),
                         "ถ้อยคำที่ใช้ได้": s(x.get("ถ้อยคำที่ใช้ได้"))} for x in news]}
files.append({"name": f"{code}/{mine}", "text": text + "\n"})
files.append({"name": f"{code}/{piles_name}", "text": json.dumps(piles, ensure_ascii=False, indent=1) + "\n"})
files.append({"name": f"{code}/{r_name}", "text": json.dumps(r_doc, ensure_ascii=False, indent=1) + "\n"})
count = {p: sum(1 for v in piles.values() if v == p) for p in PILES}
print(f"ข่าว {code} → หลักฐาน · " + " · ".join(f"{p} {n}" for p, n in count.items())
      + f" · กติกาย้าย {sum(1 for k in ids if decided[k][4]) + len(r_moved)} · ส่ง {len(files)} ไฟล์")
write("_form_result.json", {"port": PASS, "files": files})
