"""กติกาของกล่อง "6.1 นักตรวจตัวเลข" (เฝ้า 3 · กรุ๊ป 6 · ตรวจตัวเลขและหลักฐาน v2 · AI คิดอย่างเดียว · เปิดเว็บได้)
สาย v2 (4 ธ.ค. 2569 · ชุด C) ทำตาม work/v2/สัญญาไฟล์.md ข้อ 2 และ "กรุ๊ป 6"

ANVIL รัน `python นักตรวจตัวเลข.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ของข่าว (ชิ้นจากกรุ๊ป 5 กิ่ง) แนบไฟล์ข้อความที่ไม่ซ้ำกันให้ AI อ่าน (ต้นฉบับ/ แนบเท่าที่พองบ) และบอกรหัสที่ต้องตรวจ
after:  ตรวจคำตอบ แล้วทำชิ้นงานเป็นโฟลเดอร์ <id>/ ส่งทาง ตรวจแล้ว (ไป 6.2) หรือ พักงาน (ไป 6.3)
    <id>/<ทุกไฟล์ขาเข้า>                 ชื่อ โฟลเดอร์ และเนื้อหาเดิมทุกไบต์ (from) · ไม่จัดโฟลเดอร์ใหม่ (สัญญาไฟล์ข้อ 1.2)
    <id>/ผลตรวจตัวเลข-<id>.md            ตารางผลตรวจรายรหัส (คนอ่าน)
    <id>/_ผลตรวจตัวเลข-<id>.json         {"T3": {"ผล", "ค่าที่ถูก", "คำยกต้นทาง", "ตำแหน่งต้นทาง", "ยืนยันคำยก", "กติกาย้าย"}, ...}
รหัสที่ตรวจ: ทุกรหัสใน _ข้อเท็จจริงลำต้น (T) _ข้อเท็จจริงกิ่ง (B) _ราคา (P) · ไฟล์กิ่งและราคาไม่มีก็ได้ (ไม่มีกิ่งให้ค้น)
ยืนยันคำยก (กติกาใส่เอง): คำยกต้นทางที่ AI คัดมา อยู่ในไฟล์ ต้นฉบับ/ ของชิ้น (พบในไฟล์) · หรือ AI อ้างหน้าเว็บที่เครื่องมือ
    เปิดอ่านจริง (หน้าเว็บที่เปิด) · ไม่งั้น ไม่ยืนยัน
กติกาย้ายผล (ไม่ให้ 6.2 ตัดข้อที่ไม่ได้ผิดจริง และไม่ให้ค่าผิดกลายเป็นค่าที่ใช้):
    "ไม่ตรง" ที่คำยกต้นทางไม่ยืนยัน · ที่อ้างหน้าเว็บเดียวกับแหล่งของข้อนั้นโดยไม่มีในไฟล์ · หรือค่าที่ถูกไม่อยู่ในคำยกต้นทาง → "ตรวจไม่ได้"
    "ตรง" ของข้อที่คำยกเดิมไม่พบในต้นฉบับ แต่คำยกต้นทางของ 6.1 ก็ยืนยันไม่ได้ → "ตรวจไม่ได้"
พักงานเฉพาะเมื่อไม่มีผลเจาะหรือ _ข้อเท็จจริงลำต้น หรือไม่มีข่าวต้นทาง (กติกาตัดสินเอง) · ไฟล์ข้อเท็จจริงผิดรูป = หยุด ไม่ลองซ้ำ
ข่าวมาจากเว็บไหนก็ได้: รหัสข่าวอ่านจาก _คัดข่าว-<id>.json (ไม่มีหรือผิดรูป = หยุด ไม่ลองซ้ำ) · ใบข่าว = ข่าวต้นทาง-<id>.md
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย
"""
import hashlib
import json
import re
import sys
from pathlib import Path

PASS, PARK = "ตรวจแล้ว", "พักงาน"
RESULTS = ["ตรง", "ไม่ตรง", "ตรวจไม่ได้"]
SRC_ATTACH_MAX = 450_000  # ไบต์รวมของไฟล์ที่แนบ: ต้นฉบับ/ แนบเท่าที่พอ (งบแนบของโหมดแบบฟอร์มคือ 600 KB เกินแล้วงานตกทันที)
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


OUT = "_form_before.json" if stage == "before" else "_form_result.json"
if not (caps.get("form_result_folders") and caps.get("form_result_from") and caps.get("form_web_search")):
    write(OUT, {"error": "เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ค้นเว็บในโหมดนี้หรือส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดต ANVIL ของเครื่องนี้ก่อน "
                         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", "retry": False})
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
# @@ของกลางv2@@
# @@อ่านรหัสข้อเท็จจริง@@
facts, fact_files, fact_bad = read_facts(code, pick)
if fact_bad:
    write(OUT, {"error": "ไฟล์ข้อเท็จจริงของชิ้นผิดรูป (ต้องแก้ที่กล่องที่เขียนไฟล์นั้น ไม่ใช่ให้ AI ตอบใหม่): " + " · ".join(fact_bad[:8]),
                "retry": False})
    sys.exit(0)
missing = ([f"ผลเจาะ-{code}.md"] if not dig else []) + ([f"_ข้อเท็จจริงลำต้น-{code}.json"] if "ลำต้น" not in fact_files else []) \
    + ([f"{NEWS_FILE.format(code)} (ข่าวต้นทาง)"] if not raw else [])
ids = [f["รหัส"] for f in facts]
by_id = {f["รหัส"]: f for f in facts}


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
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · แนบให้ AI {len(attach)} ไฟล์ · รหัสที่ต้องตรวจ {len(ids)} ({', '.join(fact_files) or 'ไม่มีไฟล์ข้อเท็จจริง'})"
          + (f" · ขาด {', '.join(missing)} (จะพักงาน)" if missing else ""))
    lines = []
    for f in facts:
        files = [rel[p] for p in source_files(f["_แหล่ง"])]
        lines.append(f"- {f['รหัส']} · ตรวจคำยกเดิม: {f['ตรวจคำยก']} · แหล่ง: {src_name(f)} · ต้นฉบับ: {', '.join(files) or 'ไม่มี'}"
                     f" · {' '.join(f['ข้อความ'].split())[:160]}")
    prompt = ("รหัสที่ต้องตรวจ ตอบหนึ่งแถวต่อหนึ่งรหัส ครบทุกรหัส ไม่เพิ่มรหัสใหม่ (ตรวจกับไฟล์ต้นฉบับก่อน ข้อที่ตรวจคำยกเดิมไม่ใช่ ตรง ต้องคัดคำยกต้นทางเอง):\n"
              + "\n".join(lines)) if facts else ""
    if missing:
        prompt = (f"ขาเข้าขาด {', '.join(missing)} กติกาของกล่องจะพักงานข่าวนี้เอง ให้ตอบแบบฟอร์มสั้น ๆ ไม่ต้องค้นเว็บ "
                  "ผลตรวจใส่ [] ข้อสรุปเขียนว่าขาดอะไร")
    if big:
        prompt += ("\nไฟล์ต้นฉบับต่อไปนี้ยาวเกินงบแนบจึงไม่ได้แนบมา ถ้าต้องใช้ ให้เปิดหน้าเว็บตาม URL แทน: "
                   + " | ".join(f"{rel[p]} (URL {src_url(p)})" for p in big))
    write("_form_before.json", {"attach": attach, **({"prompt": prompt} if prompt else {})})
    sys.exit(0)

answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer["record"]
WEB_LINKS = True
# @@ตรวจลิงก์รุ่น4@@
s = lambda x: " ".join(str(x or "").split())  # noqa: E731
size = lambda x: len(re.sub(r"\s+", "", str(x or "")))  # noqa: E731
nums = lambda x: re.findall(r"\d+(?:\.\d+)?", str(x or "").replace(",", ""))  # noqa: E731
opened = {plain(p["url"]) for p in pages if p.get("seen") == "เปิดอ่าน"}
src_texts = {rel[p]: (job / p).read_text(encoding="utf-8-sig", errors="replace") for p in inputs if in_src(p) and p.endswith((".md", ".txt"))}
rows = [x for x in (r.get("ผลตรวจ") or []) if isinstance(x, dict)]
problems = []
if not missing:
    got = [s(x.get("รหัส")) for x in rows]
    dup = sorted({k for k in got if got.count(k) > 1})
    if dup:
        problems.append(f"รหัส {', '.join(dup)} ตอบซ้ำ ตอบรหัสละหนึ่งแถว")
    lack = [k for k in ids if k not in got]
    if lack:
        problems.append(f"ยังไม่ได้ตรวจรหัส {', '.join(lack[:12])} ต้องตอบครบทุกรหัส (ตรวจไม่ได้ก็ตอบ ตรวจไม่ได้ พร้อมเหตุผล)")
    extra = [k for k in got if k not in by_id]
    if extra:
        problems.append(f"รหัส {', '.join(extra[:8])} ไม่มีในไฟล์ข้อเท็จจริง ห้ามเพิ่มรหัสใหม่")
    for x in rows:
        k, res = s(x.get("รหัส")), x.get("ผล")
        if res not in RESULTS:
            problems.append(f"{k}: ผล ต้องเป็นหนึ่งใน {' | '.join(RESULTS)}"); continue
        if res in ("ตรง", "ไม่ตรง"):
            if size(x.get("คำยกต้นทาง")) < QUOTE_PART_MIN:
                problems.append(f"{k}: ผล {res} ต้องคัดคำยกต้นทางตรงตัวอย่างน้อย {QUOTE_PART_MIN} ตัวอักษร")
            if size(x.get("ตำแหน่งต้นทาง")) < 3:
                problems.append(f"{k}: ต้องบอกตำแหน่งต้นทาง (ไฟล์ ต้นฉบับ/… หรือ URL ที่เปิดจริง พร้อมหัวข้อ แถว หรือหน้า)")
        if res == "ไม่ตรง" and size(x.get("ค่าที่ถูก")) < 1:
            problems.append(f"{k}: ผล ไม่ตรง ต้องบอกค่าที่ถูกตามต้นทาง")
        if res == "ตรวจไม่ได้" and size(x.get("หมายเหตุ")) < 5:
            problems.append(f"{k}: ผล ตรวจไม่ได้ ต้องบอกในหมายเหตุว่าขาดอะไรหรือเปิดหน้าไหนไม่ได้")
    if size(r.get("ข้อสรุป")) < 20:
        problems.append("ข้อสรุป ว่างหรือสั้นเกินไป")
if problems:
    write("_form_result.json", {"error": " · ".join(problems[:12]) + (f" (และอีก {len(problems) - 12} ข้อ)" if len(problems) > 12 else ""),
                                "retry": True})
    sys.exit(0)


def judge(x: dict) -> dict:
    """ผลของรหัสหนึ่งหลังกติกาตรวจคำยกต้นทาง: ผลที่ใช้ได้ + ยืนยันคำยก + เหตุที่ย้าย"""
    k, res = s(x.get("รหัส")), x.get("ผล")
    f = by_id[k]
    quote, where = s(x.get("คำยกต้นทาง")), s(x.get("ตำแหน่งต้นทาง"))
    own = {plain(s(f["_แหล่ง"].get("url")))} - {""}
    urls = [plain(u.rstrip(".,;:")) for u in LINK.findall(where)]
    proof = ""
    if quote and src_texts and not quote_gap(quote, list(src_texts.values())):
        proof = "พบในไฟล์"
    elif any(u in opened and u not in own for u in urls):
        proof = "หน้าเว็บที่เปิด"
    moved = ""
    if res == "ไม่ตรง":
        if not proof:
            moved = ("อ้างหน้าเดียวกับแหล่งของข้อนี้ แต่คำยกต้นทางไม่อยู่ในไฟล์ต้นฉบับ (อ่านหน้าเดียวกันได้ไม่ตรงกัน)"
                     if any(u in own for u in urls) else "คำยกต้นทางไม่พบในไฟล์ต้นฉบับ และไม่ได้อ้างหน้าเว็บที่เครื่องมือเปิดอ่าน")
        elif [n for n in nums(x.get("ค่าที่ถูก")) if n not in nums(quote)]:
            moved = "ค่าที่ถูกไม่อยู่ในคำยกต้นทางที่คัดมา"
    elif res == "ตรง" and f["ตรวจคำยก"] != "ตรง" and not proof:
        moved = f"คำยกเดิมของข้อนี้ {f['ตรวจคำยก']} และคำยกต้นทางที่ 6.1 คัดมาก็ยืนยันไม่ได้"
    return {"ผล": "ตรวจไม่ได้" if moved else res, "ค่าที่ถูก": s(x.get("ค่าที่ถูก")), "คำยกต้นทาง": quote, "ตำแหน่งต้นทาง": where,
            "ยืนยันคำยก": proof or "ไม่ยืนยัน", "ผลของ AI": res, "กติกาย้าย": moved, "วิธีตรวจ": s(x.get("วิธีตรวจ")),
            "หมายเหตุ": s(x.get("หมายเหตุ"))}


verdict = {s(x.get("รหัส")): judge(x) for x in rows} if not missing else {}
mine = f"ผลตรวจตัวเลข-{code}.md" if not missing else f"พักงาน-{code}.md"
json_name = f"_ผลตรวจตัวเลข-{code}.json"
files = []
for p in inputs:
    name = rel[p]
    if name in (mine, json_name):
        name = f"แนบจากงานก่อน/{Path(name).stem}-ฉบับก่อนหน้า{Path(name).suffix}"
    files.append({"name": f"{code}/{name}", "from": p})
cell = lambda x: s(x).replace("|", "/") or "-"  # noqa: E731
links = ["## ไฟล์ในแพ็ก", "",
         *([f"- ข่าวต้นทาง: [{rel[raw]}]({rel[raw]})"] if raw else []),
         *([f"- ผลเจาะ: [{rel[dig]}]({rel[dig]})"] if dig else []),
         *[f"- ข้อเท็จจริง{k}: [{rel[p]}]({rel[p]})" for k, p in fact_files.items()],
         *([f"- ผลตรวจรายรหัสสำหรับโปรแกรม: [{json_name}]({json_name})"] if not missing else []),
         *(["- ต้นฉบับจากเว็บ (ดึงตรงตัว ไม่ผ่าน AI): [ต้นฉบับ/](ต้นฉบับ/)"] if src_texts else []), ""]
if missing:
    text = "\n".join([f"# พักงาน — {code}", "", "## เหตุผลที่พักงาน", "",
                      f"ขาเข้าขาด {', '.join(missing)} นักตรวจตัวเลขจึงตรวจไม่ได้ ต้องส่งไฟล์ที่ขาดมาก่อน (กด ↻ หลังใส่ไฟล์ที่ขาด)", "", *links])
    files.append({"name": f"{code}/{mine}", "text": text})
    print(f"ข่าว {code} → พักงาน · ขาด {', '.join(missing)}")
    write("_form_result.json", {"port": PARK, "files": files})
    sys.exit(0)
tally = {k: sum(1 for v in verdict.values() if v["ผล"] == k) for k in RESULTS}
table = ["| รหัส | ข้อความ | ตรวจคำยกเดิม | ผล | ค่าที่ถูก | ตำแหน่งต้นทาง | ยืนยันคำยก | หมายเหตุ |", "|---|---|---|---|---|---|---|---|"]
for k in ids:
    v, f = verdict[k], by_id[k]
    note = " · ".join(x for x in [v["หมายเหตุ"], f"กติกาย้ายจาก {v['ผลของ AI']}: {v['กติกาย้าย']}" if v["กติกาย้าย"] else ""] if x)
    table.append(f"| {k} | {cell(f['ข้อความ'])[:200]} | {f['ตรวจคำยก']} | {v['ผล']} | {cell(v['ค่าที่ถูก'])} | {cell(v['ตำแหน่งต้นทาง'])[:200]} | "
                 f"{v['ยืนยันคำยก']} | {cell(note)} |")
wrong = [k for k in ids if verdict[k]["ผล"] == "ไม่ตรง"]
per_part = ", ".join(f"{part} {sum(1 for f in facts if f['ชุด'] == part)}" for part in fact_files)
moved = [k for k in ids if verdict[k]["กติกาย้าย"]]
text = "\n".join([f"# ผลตรวจตัวเลข v2 — {code}", "",
                  f"- รหัสข่าว: {code}", f"- ตรวจ {len(ids)} รหัส ({per_part})",
                  f"- ผล: ตรง {tally['ตรง']} · ไม่ตรง {tally['ไม่ตรง']} · ตรวจไม่ได้ {tally['ตรวจไม่ได้']} · กติกาย้าย {len(moved)}", "",
                  "## ผลตรวจรายรหัส", "", *table, "",
                  "## ข้อที่ไม่ตรง (ยืนยันด้วยคำยกต้นทาง)", "",
                  *([f"- {k}: ข้อเท็จจริงเขียน \"{s(by_id[k]['ข้อความ'])[:160]}\" · ค่าที่ถูก {verdict[k]['ค่าที่ถูก']} · {verdict[k]['ตำแหน่งต้นทาง'][:200]}"
                     f" · คำยกต้นทาง: “{verdict[k]['คำยกต้นทาง'][:300]}” ({verdict[k]['ยืนยันคำยก']})" for k in wrong] or ["- ไม่มี"]), "",
                  "## ข้อที่ตรวจไม่ได้", "",
                  *([f"- {k}: {verdict[k]['หมายเหตุ'] or verdict[k]['กติกาย้าย']}" + (f" (กติกาย้ายจาก {verdict[k]['ผลของ AI']}: {verdict[k]['กติกาย้าย']})"
                                                                                   if verdict[k]["กติกาย้าย"] else "")
                     for k in ids if verdict[k]["ผล"] == "ตรวจไม่ได้"] or ["- ไม่มี"]), "",
                  "## ข้อสรุป", "", (r.get("ข้อสรุป") or "").strip(), "", *links])
doc = {k: {f: verdict[k][f] for f in ("ผล", "ค่าที่ถูก", "คำยกต้นทาง", "ตำแหน่งต้นทาง", "ยืนยันคำยก", "กติกาย้าย")} for k in ids}
files.append({"name": f"{code}/{mine}", "text": text + "\n"})
files.append({"name": f"{code}/{json_name}", "text": json.dumps(doc, ensure_ascii=False, indent=1) + "\n"})
print(f"ข่าว {code} → ตรวจแล้ว · {len(ids)} รหัส · ตรง {tally['ตรง']} · ไม่ตรง {tally['ไม่ตรง']} · ตรวจไม่ได้ {tally['ตรวจไม่ได้']} "
      f"(กติกาย้าย {len(moved)}) · ส่ง {len(files)} ไฟล์")
write("_form_result.json", {"port": PASS, "files": files})
