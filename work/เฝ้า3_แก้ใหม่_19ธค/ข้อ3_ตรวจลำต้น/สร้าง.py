"""ข้อ 3: กล่องใหม่ 2.15 ตรวจลำต้น (ตรวจข้อ T ก่อนเลือกแก่น) + 5.1 ที่จำผลไว้ ไม่ตรวจซ้ำ · ทั้งสองมาจากกติกา 5.1 ตัวจริงใน Dev 19 ธ.ค. ไฟล์เดียวกัน เพิ่มเฉพาะที่ระบุข้างล่าง
คู่มือและแบบฟอร์มของ 2.15 = ของ 5.1 ทุกตัวอักษร (Terra ตัวเดิม)"""
import hashlib, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; D = next((H.parents[1] / "เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/กล่องของDev_19ธค").glob("5.1_*")); old = next(D.glob("*.rules.py")).read_text(encoding="utf-8"); new = old


def put(a, b):
    global new
    assert new.count(a) == 1, (new.count(a), a[:100]); new = new.replace(a, b)


put('missing = ([f"ผลเจาะ-{code}.md"]', '''# ข้อ 3 (19 ธ.ค. 2569): กล่อง 2.15 ตรวจข้อ T ก่อนเลือกแก่น แก่นจึงไม่ตั้งจากข้อที่จะตกทีหลัง (v2: แก่นถูกถอด 58 จาก 224 ข่าว) · กล่อง 5.1 ตรวจเฉพาะข้อที่ยังไม่เคยตรวจ
EARLY = "ตรวจลำต้น" in str(info.get("box_label") or "")  # กล่อง 2.15
MEMO = f"_ตรวจลำต้น-{code}.เดิม"  # ผลของ 2.15 {"ข้อ": {รหัส: {"ประโยค", "ตัดสิน", "เหตุ"}}, "ระงับ": [...]} · นามสกุลที่คนเขียนไม่อ่าน
_memo_p = pick(re.escape(MEMO)) if not EARLY else None
memo = json.loads((job / _memo_p).read_text(encoding="utf-8-sig")) if _memo_p else {"ข้อ": {}, "ระงับ": []}
if EARLY:
    facts = [f for f in facts if f["ชุด"] == "ลำต้น"]
missing = ([f"ผลเจาะ-{code}.md"]''')
put('''        if f["ชุด"] == "ราคา":
            continue
        if outlet_in''', '''        if f["ชุด"] == "ราคา" or checked(f):
            continue
        if outlet_in''')
put("def plan_rows() -> tuple:", '''def checked(f: dict) -> bool:
    """ข้อที่ 2.15 ตรวจผ่านแล้ว และประโยคยังเหมือนตอนตรวจทุกตัว"""
    return memo["ข้อ"].get(f["รหัส"], {}).get("ประโยค") == f["ข้อความ"]


def plan_rows() -> tuple:''')
put('verdict = {f["รหัส"]: judge(f["รหัส"], got.get(f["รหัส"])) if f["ชุด"] != "ราคา" else', 'verdict = {f["รหัส"]: {**memo["ข้อ"][f["รหัส"]]} if checked(f) else judge(f["รหัส"], got.get(f["รหัส"])) if f["ชุด"] != "ราคา" else')
put('*([f"- {k} · หัวข้อ {topic(k)}" for k in ids if k in gone] or ["- ไม่มี"])', '*([f"- {x}" for x in memo["ระงับ"]] + [f"- {k} · หัวข้อ {topic(k)}" for k in ids if k in gone] or ["- ไม่มี"])')
put('''    leak = [f["name"] for f in files''', '''    if EARLY:  # 2.15: ส่งต่อชิ้นที่ล้างแล้ว + สมุดผลตรวจ · ใบผลตรวจเต็มเป็นงานของ 5.1
        files = [f for f in files if Path(f["name"]).name not in (mine, json_name, f"_QC-{code}.json{HIDE}")]
        files += [{"name": f"{code}/{MEMO}", "text": json.dumps({"ข้อ": {k: {"ประโยค": verdict[k]["ประโยค"], "ตัดสิน": "หมายเหตุ" if verdict[k]["ตัดสิน"] == "หมายเหตุ" else "ใช้ได้", "เหตุ": verdict[k]["เหตุ"] if verdict[k]["ตัดสิน"] == "หมายเหตุ" else ""} for k in ok},
                                                                "ระงับ": [f"ลำต้น · หัวข้อ {topic(k)}" for k in ids if k in gone]}, ensure_ascii=False, indent=1) + "\\n"},
                  {"name": f"{code}/ก่อนตรวจ/_QCลำต้น-{code}.json{HIDE}", "text": json.dumps({k: {**verdict[k], "เดิม": by_id[k]["ข้อความ"], "ส่วน": (got.get(k) or {}).get("ส่วน", [])} for k in ids}, ensure_ascii=False, indent=1) + "\\n"}]
    leak = [f["name"] for f in files''')
put("""{"name": f"{code}/ก่อนตรวจ/{name.replace('/', '_')}{HIDE}", "from": p}]""", """{"name": f"{code}/ก่อนตรวจ/{'ลำต้น_' if EARLY else ''}{name.replace('/', '_')}{HIDE}", "from": p}]  # ลำต้น_ นำหน้า: กล่อง 3 และ 4 หยุดงานเมื่อเจอไฟล์ชื่อขึ้นต้น ผลเจาะ- มากกว่าหนึ่ง""")
compile(new, "5.1", "exec"); o = H / "ใหม่"; o.mkdir(exist_ok=True); (o / "ผู้ตรวจความหมาย.rules.py").write_text(new, encoding="utf-8", newline="\n")
for p in (*D.glob("AGENTS.md"), *D.glob("*.schema.json")): shutil.copyfile(p, o / p.name)
print(len(old.encode()), "→", len(new.encode()), hashlib.sha256(new.encode()).hexdigest()[:12])
