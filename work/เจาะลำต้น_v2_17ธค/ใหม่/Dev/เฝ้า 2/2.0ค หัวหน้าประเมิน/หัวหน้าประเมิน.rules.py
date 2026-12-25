"""กติกาของกล่อง "2.0ค หัวหน้าประเมิน" (เฝ้า 2 · กรุ๊ป 2 · AI คิดอย่างเดียว · ไม่ออกเน็ต)

8 ธ.ค. 2569 · คุณTop "อนุมัติ เริ่มเลย" (แผน work/เฝ้า2_ด่านขนาด_6ธค/แผนลงผังหัวหน้า.md)
ที่มา: ทดลองเสียงในหัวหัวหน้า รุ่น 2 (หัวหน้า/ลองเสียง.py · ผล2/สรุป.md) ข่าวยากหยุดเจาะ 4/5 · หยุดหรือไปนิ่ง 21/23
รุ่น 3 (8 ธ.ค. 2569 · คุณTop "Ok" รอบปิด): แล็บรุ่น 2 พักข่าวดีผิด 1/2/2 เพราะนักสืบหาตัวเลขเงินใหม่จากศูนย์
  นักสืบเพิ่ม 2 ช่องคำถามปิด (หัวหน้า/ลองเสียง3.py · ผล3/สรุป.md ชิ้นจริง 68 ชิ้น พักผิด 0/0/1)
  ตัวเลขจากด่านขนาด = รหัส M ของตัวเลขที่ 2.0ข นับว่าขยับ ที่เป็นเงินของผู้อ่านหลักเอง · หุ้นตัวเดียวที่ผู้อ่านถือ = true/false
ก่อนสั่งทีมออกไปเจาะ หัวหน้าประเมินข่าว 3 เสียงในแบบฟอร์มเดียว (AI หา โปรแกรมตัดสิน):
  นักสืบ     : ตัวเลขเงินของผู้อ่านหลักคืออะไร เป็นเงินของใคร อยู่ที่ไหน
  คนดูนาฬิกา : ถ้ายังต้องรอ ข่าวบอกวันที่ไหม
  นักเขียน   : ถ้าเจาะไม่ได้อะไรเพิ่ม ข่าวตอบ เกิดอะไรขึ้น / ทำไม / ใครได้ใครเสีย เองได้ไหม
โปรแกรมเช็กคำยกทุกช่องว่าอยู่ในข่าวจริง (ไม่อยู่ = ให้ AI ตอบใหม่) แล้วเลือกทางด้วยตาราง order() ตายตัว

ANVIL รัน `python หัวหน้าประเมิน.rules.py before|after <โฟลเดอร์งาน>`
ขาเข้า: ชิ้นงานจาก 2.0ข ด่านขนาด (ไฟล์เฝ้า 1 ทุกไฟล์ + _กลุ่มผู้อ่าน + _ผู้อ่าน-<รหัส>.json + ใบด่านขนาด)
ขาออก: ชิ้นงานโฟลเดอร์ <รหัส>/ = ไฟล์ขาเข้าทุกไฟล์ (from · values ส่งต่อ) + ใบหัวหน้า-<รหัส>.md (ให้คนอ่าน)
        + _หัวหน้า-<รหัส>.json {"ข่าว", "คำสั่ง", "เหตุผล", "ชนิดที่เก็บ", "ตอบได้เอง", "วันที่รอ", "คำตอบ"}
17 ธ.ค. 2569 (คุณTop ทาง ก): ข่าวที่เคยได้ "เขียนสั้น" ไปทาง ไปเจาะ พร้อม "เจาะลำต้น": true ในไฟล์หัวหน้า
  · เฝ้า 3 เจาะลำต้น แก่นข่าว และตรวจหลักฐานเต็ม แต่ 5.1 5.2 ตอบข่าวสั้นไม่แตกกิ่งเอง (กิ่ง.rules.py) · ทาง เขียนสั้น ไม่มีข่าวไปแล้ว
ทาง: ไปเจาะ → 2.1 (ทางเดิม) · เขียนสั้น → 📥 รอเขียนสั้น · หัวหน้าพัก → 📥 หัวหน้าพัก (ช่องออกปิดทั้งสอง คุณTop ปล่อยเอง)
คำยกไม่อยู่ในข่าว = ให้ AI ตอบใหม่ · ขาเข้าผิด = หยุดก่อนเรียก AI
"""
import json
import re
import sys
from pathlib import Path

PORTS = ("ไปเจาะ", "เขียนสั้น", "หัวหน้าพัก")
OUT_PREFIX, READER_PREFIX = "_หัวหน้า-", "_ผู้อ่าน-"
# ตัวเลือกของแบบฟอร์ม (ต้องตรงกับ หัวหน้าประเมิน.schema.json และคู่มือ)
WHERE = ("อยู่ในข่าวนี้แล้ว", "เป็นราคาที่ซื้อขายในตลาด ดูได้วันนี้", "อยู่ในเอกสารที่ข่าวเอ่ยถึง ซึ่งเผยแพร่แล้ว",
         "ยังไม่มีที่ไหน เพราะเงื่อนไขหรือตัวเลขยังไม่ประกาศ")
OWNER = ("ผู้อ่านหลักโดยตรง", "บริษัท หน่วยงาน หรือประเทศในข่าว ไม่ใช่ผู้อ่านหลัก", "ไม่มีตัวเลขแบบนี้")
WHEN = ("ไม่มีอะไรต้องรอ", "ข่าวบอกวันที่จะประกาศหรือมีผล", "ยังไม่มีกำหนด")
WRITE_ASKS = ("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย")

# ==== ขาเข้าเฝ้า 2 (บล็อกนี้เหมือนกันทุกตัวอักษรใน 2.0ก 2.0ข และ 2.0ค · แก้ต้องแก้พร้อมกัน) ====================
PICK_PREFIX = "_คัดข่าว-"
NEWS_FILE = "ข่าวต้นทาง-{}.md"
NEWS_ID = re.compile(r"[0-9a-f]{10}")
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชุดเดียวกับ 4.1 เฝ้า 1 และ 2.1 (สัญญาไฟล์ข้อ 6)
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool = False) -> None:
    """retry False = ขาเข้าผิด ทำซ้ำก็ไม่ดีขึ้น (ไปทางงานพัง) · True = ให้ AI ตอบใหม่"""
    write(OUT, {"error": why, "retry": retry})
    sys.exit(0)


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน")
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def piece_data(p: str) -> dict | None:
    """ค่าติดชิ้นที่เครื่องรับงานเขียนเอง (_data-N.json ชั้นบนสุด ที่มีช่อง folder) ไม่ใช่ไฟล์ของข่าว · ไม่ส่งต่อเป็นไฟล์
    (ส่งต่อแค่ values ให้เครื่องรับงานเขียนใหม่ · ถ้าส่งไฟล์ต่อ กล่องถัดไปจะได้ _data-1.json ซ้อน _data-1b.json)"""
    if "/" in rel[p] or not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return None
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return None
    return d if isinstance(d, dict) and "folder" in d else None


datas = sorted((p for p in inputs if piece_data(p) is not None), key=lambda p: Path(p).stem.endswith("b"), reverse=True)
VALUES = (piece_data(datas[0]).get("values") if datas else None) or {}  # ชิ้นที่พกไฟล์ชื่อ _data-1.json เอง เครื่องเขียนของตัวเองเป็น …b
VALUES = VALUES if isinstance(VALUES, dict) else {}
inputs = [p for p in inputs if p not in datas]
picks = [p for p in inputs if Path(p).name.startswith(PICK_PREFIX) and p.lower().endswith(".json")]
if len(picks) != 1:
    stop(f"ขาเข้าต้องมีผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json จากเฝ้า 1 1 ไฟล์ (ได้ {len(picks)})")
pick_rel = picks[0]
try:
    pick = json.loads((job / pick_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel[pick_rel]} ไม่ใช่ JSON ที่ถูกต้อง")
code = pick.get("ข่าว") if isinstance(pick, dict) else None
if not isinstance(code, str) or not NEWS_ID.fullmatch(code) or Path(pick_rel).name != f"{PICK_PREFIX}{code}.json":
    stop(f"{rel[pick_rel]} ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัวที่ตรงกับชื่อไฟล์ (ได้ {code!r})")
said = pick.get("ชื่อที่ห้ามเอ่ย")
if not isinstance(said, list) or not all(isinstance(w, str) for w in said):
    stop(f"{rel[pick_rel]} ช่อง ชื่อที่ห้ามเอ่ย ต้องเป็นรายการข้อความ (ได้ {said!r})")
BANNED: list = []
for w in (*OUTLET_WORDS, *said):
    w = " ".join(w.split())
    if w and w.lower() not in [b.lower() for b in BANNED]:
        BANNED.append(w)
CHECKED = [w for w in BANNED if len(w) >= (3 if w.isascii() else 5)]  # คำสั้นเกินไปจะไปตรงคำธรรมดา (แบบ 2.1)
raws = [p for p in inputs if Path(p).name == NEWS_FILE.format(code)]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ข่าว {NEWS_FILE.format(code)} 1 ไฟล์ (ได้ {len(raws)})")
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")
DIR = f"{code}/"  # ชิ้นงานหนึ่งชิ้น = โฟลเดอร์บนสุดโฟลเดอร์เดียว (worker._form_write) · ไฟล์ในชิ้นถึงกล่องถัดไปโดยไม่มีชื่อโฟลเดอร์นี้
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")


def flat(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


BODY = flat(raw_text)


def outlet_names(x, key: str = "") -> list:
    """[(ช่อง, [ชื่อที่เจอ])] ไม่นับในลิงก์ · ชื่ออังกฤษต้องตรงทั้งคำ (แบบ 2.1)"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in outlet_names(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for i, v in enumerate(x, 1) for hit in outlet_names(v, f"{key}[{i}]")]
    if not isinstance(x, str):
        return []
    t = LINK.sub(" ", x).lower()
    found = [w for w in CHECKED if (re.search(rf"(?<![a-z0-9]){re.escape(w.lower())}(?![a-z0-9])", t)
                                   if re.fullmatch(r"[a-z0-9 .\-]+", w.lower()) else w.lower() in t)]
    return [(key, found)] if found else []


carry = [{"name": f"{DIR}{rel[p]}", "from": p} for p in inputs]
# ==== จบบล็อกขาเข้า ===================================================================================================
if any(Path(p).name.startswith(OUT_PREFIX) for p in inputs):
    stop(f"ขาเข้ามี {OUT_PREFIX}… อยู่แล้ว (ข่าวนี้ผ่านหัวหน้าไปแล้ว) · ส่งข่าวจากเฝ้า 1 ใหม่")
readers = [p for p in inputs if Path(p).name == f"{READER_PREFIX}{code}.json"]
if len(readers) != 1:
    stop(f"ขาเข้าต้องมี {READER_PREFIX}{code}.json จากกล่อง 2.0ข ด่านขนาด 1 ไฟล์ (ได้ {len(readers)})")
try:
    rd = json.loads((job / readers[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel[readers[0]]} ไม่ใช่ JSON ที่ถูกต้อง")
READER = rd.get("ผู้อ่านเป้าหมาย") if isinstance(rd, dict) and rd.get("ข่าว") == code else None
if not isinstance(READER, str) or not READER.strip():
    stop(f"{rel[readers[0]]} ต้องมี ข่าว = {code} และ ผู้อ่านเป้าหมาย เป็นข้อความ")
PATHS = rd.get("ทางเงิน")
if not isinstance(PATHS, list) or not all(isinstance(g, dict) and isinstance(g.get("ขยับแล้ว"), bool) for g in PATHS):
    stop(f"{rel[readers[0]]} ต้องมี ทางเงิน เป็นรายการ และทุกข้อมี ขยับแล้ว เป็น true/false")


def moved() -> list:
    """[(รหัส, ข้อความ)] ตัวเลขที่ด่านขนาดนับว่าขยับ (ทางเงินที่ ขยับแล้ว true) · ยกคำซ้ำกันนับข้อเดียว (แบบ ลองเสียง3.py)"""
    out, seen = [], set()
    for g in PATHS:
        q = " ".join(str(g.get("ยกคำตัวเลข") or "").split())
        if g["ขยับแล้ว"] and q and q not in seen:
            seen.add(q)
            size = g.get("ขนาด %")
            out.append((f"M{len(out) + 1}", q + (f" (ขยับ {size}%)" if isinstance(size, (int, float)) else "")))
    return out


FIGS = moved()
FIG_IDS = {i for i, _ in FIGS}
NO_FIG = "ไม่มี"


def keep_kinds(p: dict) -> list:
    """ชนิดที่นโยบายสั่งเก็บที่เป็นเรื่องหลักของข่าว (คำตัดสินของ 4.1ข News Value เฝ้า 1) · ช่องผิด = หยุด ห้ามเดา"""
    imp = (p.get("News Value") or {}).get("ผลกระทบ") if isinstance(p.get("News Value"), dict) else None
    kinds = (imp or {}).get("ชนิดที่เก็บ")
    if not isinstance(kinds, dict):
        stop(f"{rel[pick_rel]} ต้องมี News Value.ผลกระทบ.ชนิดที่เก็บ (ตาราง)")
    out = []
    for k, v in kinds.items():
        if not isinstance(v, dict) or not isinstance(v.get("มี"), bool) or not isinstance(v.get("เป็นเรื่องหลักของข่าว"), bool):
            stop(f"{rel[pick_rel]} ชนิดที่เก็บ {k} ต้องมี มี และ เป็นเรื่องหลักของข่าว เป็น true/false")
        if v["มี"] and v["เป็นเรื่องหลักของข่าว"]:
            out.append(k)
    return out


KEEP = keep_kinds(pick)

if stage == "before":
    print(f"ข่าว {code} · ผู้อ่านหลัก {READER}")
    figs = "\n".join(f"- {i} · {q}" for i, q in FIGS) or "- (ว่าง · ด่านขนาดไม่พบตัวเลขที่ขยับ)"
    write("_form_before.json", {"attach": [raw_rel], "prompt": f"ไฟล์ข่าวของชิ้นนี้: {rel[raw_rel]}\n\nผู้อ่านหลักของข่าวนี้: {READER}"
                                f"\n\nตัวเลขที่ด่านขนาดนับว่าขยับ:\n{figs}"})
    sys.exit(0)

# ---- after ------------------------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
rec = (answer.get("record") or {}) if isinstance(answer, dict) else {}
det, clock, writer = rec.get("นักสืบ"), rec.get("คนดูนาฬิกา"), rec.get("นักเขียน")
if not (isinstance(det, dict) and isinstance(clock, dict) and isinstance(writer, dict)):
    stop("คำตอบต้องมี record.นักสืบ คนดูนาฬิกา นักเขียน", True)
if det.get("อยู่ที่") not in WHERE or det.get("เป็นเงินของ") not in OWNER or clock.get("รอ") not in WHEN \
        or not all(isinstance(writer.get(k), dict) and isinstance(writer[k].get("ตอบได้"), bool) for k in WRITE_ASKS) \
        or not isinstance(det.get("หุ้นตัวเดียวที่ผู้อ่านถือ"), bool):
    stop("ตัวเลือกในคำตอบไม่ตรงกับแบบฟอร์ม · เลือกจากตัวเลือกที่ให้ไว้ตรงตัว", True)
if det.get("ตัวเลขจากด่านขนาด") not in FIG_IDS | {NO_FIG}:
    stop(f"นักสืบ.ตัวเลขจากด่านขนาด ต้องเป็นรหัสในรายการ ({' '.join(sorted(FIG_IDS)) or 'รายการว่าง'}) หรือ {NO_FIG}"
         f" (ได้ {det.get('ตัวเลขจากด่านขนาด')!r})", True)


def quote_ok(q: str) -> bool:
    """คำยกที่ AI ต่อหลายท่อนด้วย ... ให้เช็กทีละท่อน (แบบ 2.0ข และห้องทดลอง)"""
    return all(flat(x) in BODY for x in re.split(r"\s*(?:\.\.\.|…)\s*", q) if x.strip())


bad = ["นักสืบ.ยกคำ"] if (det.get("ยกคำ") or "").strip() and not quote_ok(det["ยกคำ"]) else []
bad += ["คนดูนาฬิกา.ยกคำ"] if (clock.get("ยกคำ") or "").strip() and not quote_ok(clock["ยกคำ"]) else []
bad += [f"นักเขียน.{k}.ยกคำ" for k in WRITE_ASKS if writer[k]["ตอบได้"] and not quote_ok(writer[k].get("ยกคำ") or "")]
if bad:
    stop(f"คำยกไม่อยู่ในข่าวที่ {', '.join(bad)} · คัดลอกท่อนจากเนื้อข่าวตรงตัว แล้วตอบใหม่ทั้งแบบฟอร์ม", True)
hit = outlet_names(rec)
if hit:
    stop("ห้ามเอ่ยชื่อสำนักข่าวในคำตอบ: " + " · ".join(f"{k} ({', '.join(w)})" for k, w in hit), True)

WRITABLE = sum(writer[k]["ตอบได้"] for k in WRITE_ASKS)
FIG = dict(FIGS).get(det["ตัวเลขจากด่านขนาด"], "")
STOCK = " ".join(str(det.get("ชื่อหุ้น") or "").split()) if det["หุ้นตัวเดียวที่ผู้อ่านถือ"] else ""
FOUND = (det["อยู่ที่"] in WHERE[:3] and det["เป็นเงินของ"] == OWNER[0]) or bool(FIG) or det["หุ้นตัวเดียวที่ผู้อ่านถือ"]


def order() -> tuple[str, str, bool]:
    """ตารางตายตัว (รุ่น 3 ของห้องทดลอง) · AI ไม่ได้เลือกทางเอง
    1. เจอตัวเลขเงินของผู้อ่านหลัก (ในข่าว ราคาตลาด เอกสารที่ออกแล้ว ตัวเลขที่ด่านขนาดนับว่าขยับ
       หรือราคาหุ้นตัวเดียวที่ผู้อ่านถือ) → ไปเจาะ
    ค่าที่สาม = เจาะแค่ลำต้น (17 ธ.ค. 2569: ข้อ 2 ที่เคยไป เขียนสั้น ตอนนี้ไปเจาะลำต้นแทน ไม่แตกกิ่ง)
    2. ไม่เจอ แต่เป็นชนิดที่นโยบายสั่งเก็บ → เขียนสั้น ถ้าข่าวตอบเองได้ ≥ 2 ใน 3 ข้อ ไม่งั้นไปเจาะ (ไม่หยุดด้วยการรอ)
    3. ไม่เจอ และไม่ใช่ชนิดที่เก็บ → หัวหน้าพัก (จดวันที่ที่ข่าวบอกไว้ในใบ)"""
    money = f"{det.get('ตัวเลขเงิน') or '-'} ({det['เป็นเงินของ']} · {det['อยู่ที่']})"
    if FOUND:
        how = [f"ตัวเลขที่ด่านขนาดนับว่าขยับ {det['ตัวเลขจากด่านขนาด']}: {FIG}"] if FIG else []
        how += [f"หุ้นตัวเดียวที่ผู้อ่านถือ: {STOCK or '-'} (ราคาดูได้วันนี้)"] if det["หุ้นตัวเดียวที่ผู้อ่านถือ"] else []
        return PORTS[0], f"ตัวเลขเงินของผู้อ่านหลัก: {money}" + "".join(f" · {h}" for h in how), False
    if KEEP:
        if WRITABLE >= 2:  # 17 ธ.ค. 2569: เดิม เขียนสั้น (ไม่ผ่านเฝ้า 3) · ตอนนี้ไปเจาะแค่ลำต้น
            return PORTS[0], (f"ชนิดที่นโยบายสั่งเก็บ ({' · '.join(KEEP)}) แต่ยังไม่มีตัวเลขเงินของผู้อ่านหลักให้เจาะ ({money})"
                              f" · ข่าวตอบเองได้ {WRITABLE}/3 ข้อ · เจาะแค่ลำต้น ไม่แตกกิ่ง"), True
        return PORTS[0], (f"ชนิดที่นโยบายสั่งเก็บ ({' · '.join(KEEP)}) · ยังไม่มีตัวเลขเงินของผู้อ่านหลัก ({money})"
                          f" แต่ข่าวตอบเองได้แค่ {WRITABLE}/3 ข้อ จึงต้องเจาะ"), False
    return PORTS[2], f"ยังไม่มีตัวเลขเงินของผู้อ่านหลักให้ถาม ({money})", False


PORT, WHY, TRUNK_ONLY = order()
WAIT = (clock.get("วันที่") or "").strip() if clock["รอ"] == WHEN[1] else ""
title = " ".join(str(pick.get("title") or "").split())
sheet = [f"# ใบหัวหน้า — {code}", "", f"- หัวข่าว: {title}", f"- ผู้อ่านหลัก: {READER}", f"- คำสั่ง: **{PORT}**" + (" (เจาะแค่ลำต้น ไม่แตกกิ่ง)" if TRUNK_ONLY else ""), f"- เพราะ: {WHY}"]
if WAIT:
    sheet.append(f"- ข่าวบอกวันที่จะรู้ผล: {WAIT} (\"{clock.get('ยกคำ') or ''}\")")
sheet += ["", "## เสียงในหัว (AI ตอบ · โปรแกรมตัดสินด้วยตาราง)", "",
          f"- นักสืบ: {det.get('ตัวเลขเงิน') or '-'} · เป็นเงินของ {det['เป็นเงินของ']} · {det['อยู่ที่']}"
          + (f" · \"{det['ยกคำ']}\"" if (det.get("ยกคำ") or "").strip() else ""),
          f"- นักสืบ (ตัวเลขจากด่านขนาด): {det['ตัวเลขจากด่านขนาด']}" + (f" · {FIG}" if FIG else "")
          + f" · หุ้นตัวเดียวที่ผู้อ่านถือ: " + (f"ใช่ ({STOCK or '-'})" if det["หุ้นตัวเดียวที่ผู้อ่านถือ"] else "ไม่ใช่"),
          f"- คนดูนาฬิกา: {clock['รอ']}" + (f" · {clock.get('วันที่')}" if (clock.get("วันที่") or "").strip() else ""),
          f"- นักเขียน: ข่าวตอบเองได้ {WRITABLE}/3 ข้อ"]
sheet += [f"  - {k}: " + ("ได้ · \"" + writer[k]["ยกคำ"] + "\"" if writer[k]["ตอบได้"] else "ไม่ได้") for k in WRITE_ASKS]
if KEEP:
    sheet += ["", f"- ชนิดที่นโยบายสั่งเก็บ (เฝ้า 1): {' · '.join(KEEP)}"]
files = carry + [{"name": f"{DIR}ใบหัวหน้า-{code}.md", "text": "\n".join(sheet) + "\n"},
                 {"name": f"{DIR}{OUT_PREFIX}{code}.json", "json": {
                     "ข่าว": code, "คำสั่ง": PORT, "เจาะลำต้น": TRUNK_ONLY, "เหตุผล": WHY, "ชนิดที่เก็บ": KEEP, "ตอบได้เอง": WRITABLE,
                     "วันที่รอ": WAIT, "คำตอบ": rec}}]
print(f"ข่าว {code}: {PORT} · {WHY[:120]}")
write("_form_result.json", {"port": PORT, "files": files, "values": VALUES, "note": f"หัวหน้า: {PORT} · {WHY}"[:500]})
