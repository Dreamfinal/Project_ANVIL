"""ใส่บล็อกตรวจปี พ.ศ. ลงกติกา 2.1 และ 2.2 ในโฟลเดอร์ ใหม่/ (บล็อกเดียวกันทุกตัวอักษร) · รันครั้งเดียว ถ้าใส่แล้วจะหยุด"""
import sys
from pathlib import Path

H = Path(__file__).resolve().parent / "ใหม่"
BLOCK = '''
# --- ปี พ.ศ. (5 ธ.ค. 2569 คุณTop ตรวจ 2.1: ใบงานเขียน "4 ธ.ค. 2026" คู่กับ "ปี 2593" ในใบเดียว เพราะเวลาเผยแพร่บนหัวใบข่าว
# เป็น ค.ศ. ภาษาอังกฤษ "December 5, 2026") · บล็อกนี้เหมือนกันทุกตัวอักษรในกติกา 2.1 และ 2.2
# ปี 20xx ที่ต่อจากชื่อเดือนไทย คำว่า ปี หรือ ค.ศ. = ตอบใหม่ · เว้นปีที่เนื้อข่าว (ใต้ ## เนื้อข่าว) เขียนไว้เอง เช่น "Vision 2030"
# ไม่นับหัวใบข่าว (ที่มาของปีผิด) และไม่นับในลิงก์ · ปีที่อยู่เดี่ยว ๆ ไม่จับ เพราะเป็นชื่อแผนหรือรุ่นได้
CE_YEAR = re.compile(r"(?:(?:ม\.ค|ก\.พ|มี\.ค|เม\.ย|พ\.ค|มิ\.ย|ก\.ค|ส\.ค|ก\.ย|ต\.ค|พ\.ย|ธ\.ค)\.?|มกราคม|กุมภาพันธ์|มีนาคม"
                     r"|เมษายน|พฤษภาคม|มิถุนายน|กรกฎาคม|สิงหาคม|กันยายน|ตุลาคม|พฤศจิกายน|ธันวาคม|ปี|ค\.ศ\.)\s*(20\d\d)(?!\d)")
_at = raw_text.find("## เนื้อข่าว")
BODY_YEARS = set(re.findall(r"(?<!\d)20\d\d(?!\d)", raw_text[_at:] if _at >= 0 else ""))


def ce_years(x, key: str = "") -> list:
    """[(ช่อง, ข้อความ)] ปี ค.ศ. ในทุกช่องข้อความของคำตอบ ที่เนื้อข่าวไม่ได้เขียนไว้เอง"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in ce_years(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for v in x for hit in ce_years(v, key)]
    if not isinstance(x, str):
        return []
    return [(key, m.group(0)) for m in CE_YEAR.finditer(LINK.sub(" ", x)) if m.group(1) not in BODY_YEARS]


ce = ce_years(r)
if ce:
    problems.append("ปีต้องเขียนเป็น พ.ศ. (ค.ศ. + 543 เช่น 4 ธ.ค. 2569): "
                    + " · ".join(f"{k} มี \\"{t}\\"" for k, t in ce[:8])
                    + " · ถ้าเนื้อข่าวไม่บอกปี ใช้ปีของเวลาเผยแพร่แล้วแปลงเป็น พ.ศ.")
'''
ANCHOR = 'if problems:\n    write("_form_result.json", {"error": " · ".join(problems), "retry": True})'
for f in (H / "2.1 บก.กลุ่มผู้อ่าน/บก.กลุ่มผู้อ่าน.rules.py", H / "2.2 บก.ตั้งประเด็น/บก.ตั้งประเด็น.rules.py"):
    t = f.read_text(encoding="utf-8")
    if "CE_YEAR" in t:
        sys.exit(f"{f.name}: ใส่แล้ว")
    assert t.count(ANCHOR) == 1, (f.name, t.count(ANCHOR))
    f.write_text(t.replace(ANCHOR, BLOCK.lstrip("\n") + ANCHOR), encoding="utf-8", newline="\n")
    print("ใส่แล้ว", f.name)
