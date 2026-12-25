"""กติกาของกล่อง 8.2 กรรมการ QC (เฝ้า 4 · กรุ๊ป 8 · QC · AI คิดอย่างเดียว · ไม่ออกเน็ต)

ANVIL รัน `python กรรมการQC.rules.py before|after <โฟลเดอร์งาน>`
before: หา _QCครบ ของ 8.1 · แนบเฉพาะไฟล์ที่กรรมการต้องอ่าน (บทความ ใบข่าวต้นทาง ใบงาน ผลเจาะ ผลตรวจตัวเลข ผลคัดหลักฐาน แผนข่าว
        ของ v2) ไม่แนบ ต้นฉบับ/ ข้อเสนอเดิม/ และใบประเมินของกรรมการข่าว (ยาวและไม่ใช่สิ่งที่ QC ตรวจ)
after:  ตรวจคำตอบ (ข้อความที่ลอกต้องอยู่ในไฟล์จริง · ขั้นที่บอกว่าหายต้องมีไฟล์ในแพ็ก · คะแนนต้องเข้ากับคำตอบ)
        แล้วทำชิ้นงาน <รหัสข่าว>/ = ไฟล์ขาเข้าทุกไฟล์ตรงทุกไบต์ (from) + _QC-<รหัสข่าว>-<สาย>.json + ผลQC-<รหัสข่าว>-<สาย>.md
รหัสข่าว (10 ตัว 0-9a-f) อ่านจาก _QCครบ ช่อง ข่าว · ไฟล์ของขั้นต่าง ๆ หาด้วย รหัสไฟล์ ของสายนั้น (ช่อง รหัสไฟล์)
ใบข่าวต้นทางหาด้วยชื่อไฟล์ที่ 8.1 บอกไว้ (ขั้น ข่าวต้นทาง) · ข่าวมาจากเว็บไหนก็ได้ ไฟล์นี้จึงไม่มีชื่อเว็บหรือรูปชื่อไฟล์ของเว็บใด
คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร · ขาเข้าไม่มี _QCครบ หรือไม่มีบทความ = หยุดก่อนเรียก AI
"""
import json
import re
import sys
from pathlib import Path

PASS, PARK = "ผลQC", "พักงาน"
MIN_QUOTE = 8  # ตัวอักษร (ไม่นับช่องว่าง) ของข้อความที่ลอกมา
# {id} = รหัสไฟล์ของสาย (ชื่อไฟล์ของแพ็ก) · {nid} = รหัสข่าว (ไฟล์ที่ 8.1 ทำเอง) · ใบข่าวต้นทางแนบแยก (ชื่อตามที่ 8.1 หาได้)
ATTACH = [r"_คัดข่าว-{id}\.json", r"ใบงาน-{id}\.md", r"ผลเจาะ-{id}\.md", r"ผลตรวจตัวเลข-{id}\.md",
          r"ผลคัดหลักฐาน-{id}\.md", r"แผนข่าว-{id}\.md", r"ใบแก่นข่าว-{id}\.md", r"รวมผลกิ่ง-{id}\.md",
          r"ผลกิ่ง-{id}\.md", r"ราคา-{id}\.md", r"ร่างแรก-{nid}\.md"]
# ขั้นที่ AI บอกว่าข้อมูลหาย → ไฟล์ของขั้นนั้นต้องมีในแพ็ก (บทความ มีเสมอ)
LOSS_FILE = {"ใบงาน": r"ใบงาน-{id}\.md", "ผลเจาะ": r"ผลเจาะ-{id}\.md", "ผลคัดหลักฐาน": r"ผลคัดหลักฐาน-{id}\.md",
             "แผนข่าว": r"แผนข่าว-{id}\.md", "รวมผลกิ่ง": r"รวมผลกิ่ง-{id}\.md", "ร่างแรก": r"ร่างแรก-{nid}\.md"}
SOURCES = {"ผลเจาะ": r"ผลเจาะ-{id}\.md", "ผลกิ่ง": r"ผลกิ่ง-{id}\.md", "ราคา": r"ราคา-{id}\.md",
           "ผลตรวจตัวเลข": r"ผลตรวจตัวเลข-{id}\.md", "ผลคัดหลักฐาน": r"ผลคัดหลักฐาน-{id}\.md"}
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool) -> None:
    write(OUT, {"error": why, "retry": retry})
    sys.exit(0)


if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้) · อัปเดต ANVIL ของเครื่องนี้ก่อน", False)
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า", False)
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def folder_note(p: str) -> bool:
    """ข้อมูลข้างชิ้นที่เครื่องรับงานทำเอง (_data-N.json ชั้นบนสุด หรือที่ติดลึกลงไปแต่มีแค่ {"folder"}) ไม่ใช่ไฟล์ของข่าว
    ไม่ส่งต่อ · แบบเดียวกับกติกานักเจาะและ w4_desk.py"""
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
checks = [p for p in inputs if re.fullmatch(r"_QCครบ-[0-9a-f]{10}-.+\.json", Path(p).name)]
if len(checks) != 1:
    stop(f"ต้องมีไฟล์ _QCครบ ของกล่อง 8.1 หนึ่งไฟล์ (เจอ {len(checks)}) · ชิ้นนี้ไม่ได้ผ่าน 8.1 ตรวจครบ หรือมีหลายข่าวปนกัน", False)
qc1 = json.loads((job / checks[0]).read_text(encoding="utf-8"))
NID, LANE, PACK, FID = qc1["ข่าว"], qc1["สาย"], qc1["แพ็ก"], qc1.get("รหัสไฟล์")
if not (isinstance(NID, str) and re.fullmatch(r"[0-9a-f]{10}", NID)) or not (isinstance(FID, str) and FID):
    stop(f"{Path(checks[0]).name} ไม่มีรหัสข่าว 10 ตัว 0-9a-f (ช่อง ข่าว) หรือรหัสไฟล์ (ช่อง รหัสไฟล์) · 8.1 ตรวจครบ ต้องเป็นรุ่น 4 ธ.ค. บ่ายขึ้นไป", False)
art_path = next((p for p in inputs if rel[p] == qc1["บทความ"]["ไฟล์"]), None)
if art_path is None:
    stop(f"ไม่พบบทความ {qc1['บทความ']['ไฟล์']} ที่ 8.1 บอกไว้ในไฟล์ขาเข้า", False)


def find(pat: str, name: str | None = None) -> str | None:
    """ไฟล์ขาเข้าที่ชื่อเข้ารูป pat (หรือชื่อตรง name) · ไม่เอาสำเนาใน ข้อเสนอเดิม/ ต้นฉบับ/ · ติดมากับชิ้นก่อน ทางเดิน/"""
    rx = re.compile("^" + pat.format(id=re.escape(FID), nid=re.escape(NID)) + "$") if name is None else None
    hits = [p for p in inputs if (Path(p).name == name if rx is None else rx.match(Path(p).name))
            and not rel[p].startswith(("ข้อเสนอเดิม/", "ต้นฉบับ/"))]
    hits.sort(key=lambda p: (rel[p].startswith("ทางเดิน/"), rel[p].count("/")))
    return hits[0] if hits else None


def read(p: str | None) -> str:
    return (job / p).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n") if p else ""


card_name = next((Path(s["ไฟล์"]).name for s in qc1.get("ขั้น") or [] if s.get("ขั้น") == "ข่าวต้นทาง" and s.get("ไฟล์")), None)
card_path = find("", name=card_name) if card_name else None
attach = [p for p in [art_path, checks[0], card_path, *[find(x) for x in ATTACH]] if p]
attach = list(dict.fromkeys(attach))
have_stages = [k for k, pat in LOSS_FILE.items() if find(pat)] + ["บทความ"]

if stage == "before":
    ids = [r["รหัส"] for r in (qc1.get("รหัสข้อเท็จจริง") or {}).get("รายการ") or []]
    write("_form_before.json", {"attach": attach, "prompt": "\n".join([
        f"ข่าว {NID} · สาย {qc1['ชื่อสาย']} · แพ็กแบบ{PACK}",
        f"บทความที่ต้องตรวจ: {rel[art_path]}",
        f"ใบข่าวต้นทาง (บอกว่าเกิดอะไรขึ้น): {rel[card_path]}" if card_path else "ไม่มีใบข่าวต้นทางในแพ็กนี้",
        f"ขั้นที่มีไฟล์ในแพ็กนี้ (ใช้ในช่อง ข้อมูลหาย.ขั้น ได้เฉพาะเหล่านี้): {', '.join(have_stages)}",
        "รหัสข้อเท็จจริงที่ใช้ในช่อง รหัส ได้: " + (", ".join(ids[:200]) if ids else "ไม่มี (แพ็กแบบทีม ใส่ - ทุกช่อง)"),
        f"ผลที่โปรแกรม 8.1 ตรวจไว้: {qc1.get('สรุปสั้น', '')}",
        ("ร่างแรกของนักเขียน (ก่อนเกลา/ก่อนรอบแก้): " + rel[find(LOSS_FILE['ร่างแรก'])]) if find(LOSS_FILE["ร่างแรก"]) else "ไม่มีร่างแรกบนเส้นทาง",
    ])})
    sys.exit(0)

# ------------------------------------------------------------------------------------------------- after
answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
problems: list[str] = []


def squash(t: str) -> str:
    t = re.sub(r"[\s*_`#>|\"'“”‘’«»​﻿]", "", t or "")
    return t.replace("\\", "")


art_text = read(art_path)
art_sq = squash(art_text)
files_sq = {p: squash(read(p)) for p in attach if p != art_path}
all_src_sq = "".join(files_sq.values())


def quoted(field: str, q: str, where: str, need: bool) -> None:
    """ข้อความที่ลอกมาต้องอยู่ในไฟล์จริง (ไม่สนช่องว่างและเครื่องหมาย markdown)"""
    s = squash(q)
    if not s:
        if need:
            problems.append(f"{field}: ต้องลอกข้อความตรงตัวจาก{'บทความ' if where == 'art' else 'ไฟล์ขั้นก่อนหน้า'} (ว่างอยู่)")
        return
    if len(s) < MIN_QUOTE:
        problems.append(f"{field}: ข้อความที่ลอกสั้นเกินไป ({q!r}) ลอกให้ยาวพอรู้ว่าเป็นประโยคไหน")
        return
    hay = art_sq if where == "art" else all_src_sq if where == "src" else files_sq.get(where, "")
    if s not in hay:
        name = "บทความ" if where == "art" else "ไฟล์ขั้นก่อนหน้า" if where == "src" else rel.get(where, where)
        problems.append(f"{field}: หาข้อความ «{q[:80]}» ใน{name}ไม่เจอ ต้องลอกตรงตัวทุกตัวอักษร")


def one_line(field: str, t: str, need: bool = True) -> None:
    if need and not (t or "").strip():
        problems.append(f"{field}: ว่างอยู่")
    elif "\n" in (t or "").strip():
        problems.append(f"{field}: ต้องเป็นบรรทัดเดียว")
    elif len(t or "") > 300:
        problems.append(f"{field}: ยาวเกินไป ({len(t)} ตัวอักษร ให้ไม่เกิน 300)")


if port == PARK:
    why = str(r.get("เหตุผลที่พักงาน") or "").strip()
    if len(why) < 20:
        problems.append("พักงานต้องบอกเหตุผลอย่างน้อยหนึ่งประโยค")
    if qc1["บทความ"].get("ตัวอักษร", 0) >= 300:
        problems.append(f"บทความมีเนื้อ ({qc1['บทความ']['ตัวอักษร']} ตัวอักษร) ต้องตรวจ ไม่พักงาน · พักงานได้เฉพาะบทความว่างหรือไม่ใช่ข่าว")
else:
    if str(r.get("เหตุผลที่พักงาน") or "").strip():
        problems.append("ไม่ได้พักงาน: เหตุผลที่พักงาน ต้องเป็น \"\"")
    core = r["แกนข่าว"]
    for k in ("เกิดอะไรขึ้น", "ทำไม", "ใครได้รับผลกระทบ"):
        c = core[k]
        quoted(f"แกนข่าว.{k}.ต้นทางว่า", c["ต้นทางว่า"], "src", need=(k == "เกิดอะไรขึ้น"))
        if c["ผล"] == "ไม่มี":
            if squash(c["บทความว่า"]):
                problems.append(f"แกนข่าว.{k}: ผลเป็น ไม่มี แต่ลอกข้อความจากบทความมา ให้เลือกอย่างใดอย่างหนึ่ง")
        else:
            quoted(f"แกนข่าว.{k}.บทความว่า", c["บทความว่า"], "art", need=True)
        one_line(f"แกนข่าว.{k}.เหตุผล", c["เหตุผล"])
    known = {x["รหัส"] for x in (qc1.get("รหัสข้อเท็จจริง") or {}).get("รายการ") or []}
    for i, x in enumerate(r["ข้อมูลใหม่ที่ใช้"], 1):
        f = f"ข้อมูลใหม่ที่ใช้ข้อ {i}"
        if not x["ข้อมูล"].strip():
            problems.append(f"{f}.ข้อมูล: ว่างอยู่")
        if x["รหัส"] != "-" and x["รหัส"] not in known:
            problems.append(f"{f}.รหัส: {x['รหัส']!r} ไม่มีในรายชื่อรหัสของข่าวนี้ (ใส่ - ถ้าไม่มีรหัส)")
        if not find(SOURCES[x["มาจาก"]]):
            problems.append(f"{f}.มาจาก: แพ็กนี้ไม่มีไฟล์ {x['มาจาก']}")
        quoted(f"{f}.บทความว่า", x["บทความว่า"], "art", need=True)
        one_line(f"{f}.เหตุผล", x["เหตุผล"])
    for k in ("เบื้องหลัง", "ผลกระทบ"):
        c = r[k]
        if c["ผล"] == "ไม่มี":
            if squash(c["บทความว่า"]):
                problems.append(f"{k}: ผลเป็น ไม่มี แต่ลอกข้อความจากบทความมา ให้เลือกอย่างใดอย่างหนึ่ง")
        else:
            quoted(f"{k}.บทความว่า", c["บทความว่า"], "art", need=True)
        one_line(f"{k}.เหตุผล", c["เหตุผล"])
    for i, x in enumerate(r["ข้อมูลหาย"], 1):
        f = f"ข้อมูลหายข้อ {i}"
        if x["ขั้น"] not in have_stages:
            problems.append(f"{f}.ขั้น: แพ็กนี้ไม่มีไฟล์ของขั้น {x['ขั้น']} (ใช้ได้: {', '.join(have_stages)})")
        if x["รหัส"] != "-" and x["รหัส"] not in known:
            problems.append(f"{f}.รหัส: {x['รหัส']!r} ไม่มีในรายชื่อรหัสของข่าวนี้ (ใส่ - ถ้าไม่มีรหัส)")
        if not x["ข้อมูล"].strip():
            problems.append(f"{f}.ข้อมูล: ว่างอยู่")
        quoted(f"{f}.ไฟล์ก่อนหน้าว่า", x["ไฟล์ก่อนหน้าว่า"], "src", need=True)
        one_line(f"{f}.ผลต่อข่าว", x["ผลต่อข่าว"])
    if len(r["ข้อมูลหาย"]) > 12:
        problems.append(f"ข้อมูลหาย: ใส่ไม่เกิน 12 ข้อ (ได้ {len(r['ข้อมูลหาย'])}) เลือกข้อที่เสียหายต่อข่าวมากที่สุด")
    sc = {k: v["คะแนน"] for k, v in r["คะแนน"].items()}
    for k, v in r["คะแนน"].items():
        one_line(f"คะแนน.{k}.เหตุผล", v["เหตุผล"])
    res = [core[k]["ผล"] for k in ("เกิดอะไรขึ้น", "ทำไม", "ใครได้รับผลกระทบ")]
    if res[0] == "ไม่มี" and sc["แกนข่าว"] > 1:
        problems.append("คะแนน.แกนข่าว: บทความไม่มีเรื่องที่เกิดขึ้น ได้ไม่เกิน 1")
    elif "ไม่มี" in res and sc["แกนข่าว"] > 3:
        problems.append("คะแนน.แกนข่าว: แกนข่าวขาดไปหนึ่งข้อขึ้นไป ได้ไม่เกิน 3")
    if all(x == "ครบ" for x in res) and sc["แกนข่าว"] < 3:
        problems.append("คะแนน.แกนข่าว: แกนข่าวครบทั้งสามข้อ ได้อย่างน้อย 3")
    for k in ("เบื้องหลัง", "ผลกระทบ"):
        if r[k]["ผล"] == "ไม่มี" and sc[k] > 1:
            problems.append(f"คะแนน.{k}: บอกว่าไม่มี{k} ได้ไม่เกิน 1")
        if r[k]["ผล"] == "มี" and sc[k] < 2:
            problems.append(f"คะแนน.{k}: บอกว่ามี{k} ได้อย่างน้อย 2")
    if not r["ข้อมูลใหม่ที่ใช้"] and sc["ข้อมูลใหม่"] > 1:
        problems.append("คะแนน.ข้อมูลใหม่: ไม่มีข้อมูลใหม่ที่ใช้ ได้ไม่เกิน 1")
    if not r["ข้อมูลหาย"] and sc["ไม่หายระหว่างทาง"] < 3:
        problems.append("คะแนน.ไม่หายระหว่างทาง: ไม่มีข้อมูลหาย ได้อย่างน้อย 3")
    if not r["สรุป"].strip() or len(r["สรุป"]) > 600:
        problems.append("สรุป: ต้องมีหนึ่งถึงสองประโยค ไม่เกิน 600 ตัวอักษร")

if problems:
    stop(" · ".join(problems[:12]), True)

# ------------------------------------------------------------------------------------------------- ไฟล์ผล
total = sum(v["คะแนน"] for v in r["คะแนน"].values()) if port == PASS else None
doc = {"ข่าว": NID, "สาย": LANE, "ชื่อสาย": qc1["ชื่อสาย"], "แพ็ก": PACK, "ผล": port,
       **({k: r[k] for k in ("แกนข่าว", "ข้อมูลใหม่ที่ใช้", "เบื้องหลัง", "ผลกระทบ", "ข้อมูลหาย", "คะแนน", "สรุป")} if port == PASS
          else {"เหตุผลที่พักงาน": r["เหตุผลที่พักงาน"]}),
       "คะแนนรวม": total, "คะแนนเต็ม": 25, "ผลตรวจโปรแกรม": qc1.get("สรุปสั้น")}
tag = UNSAFE.sub("-", f"{NID}-{LANE}")
lines = [f"# ผล QC — ข่าว {NID} · {qc1['ชื่อสาย']}", "", f"- แพ็ก: แบบ{PACK}", f"- พาดหัว: {qc1.get('พาดหัว') or '-'}",
         f"- ผลตรวจโปรแกรม (8.1): {qc1.get('สรุปสั้น')}", ""]
if port == PASS:
    lines += [f"## คะแนน {total}/25", ""] + [f"- {k}: {v['คะแนน']}/5 · {v['เหตุผล']}" for k, v in r["คะแนน"].items()]
    lines += ["", "## แกนข่าว", ""] + [f"- {k}: **{c['ผล']}** · {c['เหตุผล']}" + (f"\n  - บทความว่า: «{c['บทความว่า']}»" if c["บทความว่า"] else "")
                                         for k, c in r["แกนข่าว"].items()]
    lines += ["", "## ข้อมูลใหม่ที่ใช้", ""] + ([f"- {x['ข้อมูล']} ({x['รหัส']} · จาก{x['มาจาก']}) · ประโยชน์{x['มีประโยชน์']} · {x['เหตุผล']}"
                                               for x in r["ข้อมูลใหม่ที่ใช้"]] or ["- ไม่มี"])
    lines += ["", "## เบื้องหลัง / ผลกระทบ", "", f"- เบื้องหลัง: **{r['เบื้องหลัง']['ผล']}** · {r['เบื้องหลัง']['เหตุผล']}",
              f"- ผลกระทบ: **{r['ผลกระทบ']['ผล']}** · {r['ผลกระทบ']['เหตุผล']}"]
    lines += ["", "## ข้อมูลหาย", ""] + ([f"- หายที่ **{x['ขั้น']}**: {x['ข้อมูล']} ({x['รหัส']}) · {x['ผลต่อข่าว']}" for x in r["ข้อมูลหาย"]] or ["- ไม่มี"])
    lines += ["", "## สรุป", "", r["สรุป"], ""]
else:
    lines += ["## พักงาน", "", r["เหตุผลที่พักงาน"], ""]
files = [{"name": f"{NID}/{rel[p]}", "from": p} for p in inputs]
files += [{"name": f"{NID}/_QC-{tag}.json", "json": doc}, {"name": f"{NID}/ผลQC-{tag}.md", "text": "\n".join(lines)}]
write("_form_result.json", {"port": port, "files": files, **({"values": {"score": total}} if total is not None else {}),
                            "note": f"QC {NID} {LANE}: " + (f"{total}/25" if port == PASS else "พักงาน")})
