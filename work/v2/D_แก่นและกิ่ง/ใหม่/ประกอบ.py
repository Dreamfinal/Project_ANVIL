"""ประกอบไฟล์ของกล่องชุด D จากต้นแบบ (ชุด D · 4 ธ.ค. 2569) · รัน: python ใหม่/ประกอบ.py  (รันซ้ำได้ ผลเหมือนเดิมทุกไบต์)

ทำไมต้องประกอบ: กล่องแบบฟอร์มได้สคริปต์ไฟล์เดียว (.rules.py) แต่หลายกล่องต้องใช้โค้ดชุดเดียวกัน
  · ชิ้นงาน.py           ตัวอ่านชิ้นงานตามสัญญาไฟล์ v2 → วางลงทุกไฟล์กติกา (แก้ที่เดียว ประกอบใหม่)
  · ตัวตรวจคำยก ด่านตรวจลิงก์รุ่น 4 และตัวดึงหน้าเว็บ → ส่วนเดียวกับนักเจาะลำต้นของชุด C ตรงตัว (เดิม/ชุดC/)
    ไม่พิมพ์ใหม่ เพื่อให้ 5.3 นักเจาะกิ่งทำงานเหมือนนักเจาะลำต้นทุกตัวอักษร
  · คู่มือ (AGENTS.md) ของ 5.1/5.2 ใช้ส่วนกลาง (9 ทิศ · ตารางสัญญาณ · หลักปิดทิศ · กฎหยุดค้น) จาก 6.1 ของต้นไม้ตรงตัว
  · คู่มือ 5.4 ใช้คู่มือโต๊ะตลาด 4.1 ของต้นไม้ตรงตัว · exact_prices.py verify_prices.py angle_common.py ของ 4.2 ลอกตรงตัว
  · แบบฟอร์ม (*.schema.json) เขียนจากตารางข้างล่าง: ทุกช่องบังคับ ไม่รับช่องที่ไม่รู้จัก
"""
import ast
import hashlib
import json
import shutil
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
SET = HERE.parent
SRC = HERE / "_ต้นแบบ"
TREE = SET / "เดิม" / "ต้นไม้"
W1 = TREE / "6.1 แตกกิ่ง · คำถามที่คนอ่านยังค้าง (wide_w1)" / "AGENTS.md"
MARKET = TREE / "4.1 เลือกหุ้นและตัวเทียบก่อนดูราคา (team_market)"
CHART = TREE / "4.2 ดึงราคาจริงแล้วเทียบ (team_chart)"

BOX = {"4.1": "4.1 นักข่าวบอกแก่นข่าว", "4.2": "4.2 ผิดจากที่คาดไหม", "4.3": "4.3 บก.ชั่งน้ำหนักแก่นข่าว",
       "5.1": "5.1 แตกกิ่ง", "5.2": "5.2 ตัดแต่งกิ่ง", "5.3": "5.3 นักเจาะกิ่ง", "5.4": "5.4 เลือกหุ้นก่อนดูราคา",
       "5.5": "5.5 ดึงราคาจริง", "5.6": "5.6 รวมผลกิ่ง"}


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def put(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


# ---------------------------------------------------------------- ส่วนที่ใช้ร่วมกับนักเจาะลำต้นของชุด C (ตรงตัว)
# สำเนาตรงทุกไบต์จาก work/v2/C_ลำต้นและตรวจ/ใหม่/_ต้นแบบ/ อยู่ใน เดิม/ชุดC/ (เทสต์เตือนถ้าของชุด C เปลี่ยนแล้วสำเนายังเก่า)
#   ของกลางv2.py.part        ตัวตรวจคำยก (flat · quote_gap) + รายชื่อสำนักข่าวที่ห้ามเอ่ย (outlet_in)
#   ตรวจลิงก์รุ่น4.py.part    ด่านตรวจลิงก์รุ่น 4 (ตัดจากกติกาจริงบน Server) ทั้งส่วน รวมการตีกลับเมื่อลิงก์ผิด
#   เนื้อหาหลักของหน้า.py.part ตัวเลือกเนื้อหาหลักของหน้า + ตัวดึงที่ฝังไว้
#   นักเจาะ.rules.py          ต้นแบบกติกานักเจาะของชุด C: ลอกฟังก์ชัน read กับ pick_pdfs (อยู่ใน if fetch:) ด้วย ast
CSET = SET / "เดิม" / "ชุดC"
c_rules = read(CSET / "นักเจาะ.rules.py")
c_lines = c_rules.splitlines(keepends=True)
c_tree = ast.parse(c_rules)
fetch_if = next(n for n in c_tree.body if isinstance(n, ast.If) and isinstance(n.test, ast.Name) and n.test.id == "fetch")
nested = {n.name: n for n in fetch_if.body if isinstance(n, ast.FunctionDef)}
read_block = "\n\n".join(textwrap.dedent("".join(c_lines[nested[k].lineno - 1: nested[k].end_lineno])) for k in ("read", "pick_pdfs"))
C_PARTS = {name: read(CSET / f"{name}.py.part") for name in ("ของกลางv2", "ตรวจลิงก์รุ่น4", "เนื้อหาหลักของหน้า")}


def stamp(name: str, src: str) -> str:
    return f"# ---- (วางจากชุด C: {name} sha256 {hashlib.sha256(src.encode()).hexdigest()[:16]}… ด้วย ใหม่/ประกอบ.py · ห้ามแก้ตรงนี้)\n"


def c_part(name: str) -> str:
    return stamp(name, C_PARTS[name]) + C_PARTS[name].rstrip("\n") + "\n"


shared = read(HERE / "ชิ้นงาน.py").replace("#@วาง ของกลางv2\n", c_part("ของกลางv2"))


def build_rules(name: str) -> str:
    t = read(SRC / name)
    t = t.replace("#@วาง ชิ้นงาน\n", shared)
    t = t.replace("#@วาง ลิงก์\n", c_part("ตรวจลิงก์รุ่น4"))
    t = t.replace("#@วาง ดึงหน้า\n", c_part("เนื้อหาหลักของหน้า"))
    t = t.replace("#@วาง อ่านหน้า\n", stamp("read / pick_pdfs ของนักเจาะ.rules.py", c_rules) + read_block + "\n")
    assert "#@วาง" not in t, name
    compile(t, name, "exec")
    return t


# ---------------------------------------------------------------- คู่มือ
w1 = read(W1)
w1_mid = w1[w1.index("## 9 ทิศที่นักข่าวมนุษย์ใช้ขยายเรื่อง"): w1.index("## งานของคุณ")]
core_common = read(SRC / "คู่มือกลาง-แก่น.md")
guides = {
    "4.1": core_common + "\n\n" + read(SRC / "ห้อง-ถามตรง.md"),
    "4.2": core_common + "\n\n" + read(SRC / "ห้อง-คาดหมาย.md"),
    "4.3": core_common + "\n\n" + read(SRC / "ห้อง-บก.md"),
    "5.1": read(SRC / "แตกกิ่ง-หัว.md") + "\n" + w1_mid + read(SRC / "แตกกิ่ง-ท้าย.md"),
    "5.2": read(SRC / "ตัดแต่งกิ่ง-หัว.md") + "\n" + w1_mid + read(SRC / "ตัดแต่งกิ่ง-ท้าย.md"),
    "5.3": read(SRC / "นักเจาะกิ่ง.md"),
    "5.4": read(SRC / "เลือกหุ้น-หัว.md") + "\n" + read(MARKET / "AGENTS.md").strip() + "\n\n"
           "**ตอบตามแบบฟอร์มของระบบ:** ช่อง `port` ใส่ `ล็อกรายชื่อ` · ช่อง `record` ใส่ใบล็อกตามแบบฟอร์ม\n",
}

# ---------------------------------------------------------------- แบบฟอร์ม
S, NULLS, BOOL = {"type": "string"}, {"type": ["string", "null"]}, {"type": "boolean"}


def arr(x):
    return {"type": "array", "items": x}


def enum(xs):
    return {"type": "string", "enum": list(xs)}


def thai(k: str) -> str:
    """ชื่อช่องที่เขียนเป็นชื่อพารามิเตอร์ Python ถูกแปลงแบบ NFKC: สระอำ (U+0E33) กลายเป็น นิคหิต+สระอา (U+0E4D U+0E32)
    ซึ่งดูเหมือนกันแต่เป็นคนละตัวอักษร (เจอตอนเทสต์: "คำยก" ในแบบฟอร์มไม่ตรงกับ "คำยก" ในกติกา) · แปลงกลับเป็นสระอำ"""
    return k.replace("ํา", "ำ")


def obj(**props):
    props = {thai(k): v for k, v in props.items()}
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


def envelope(ports, record):
    return obj(port=enum(ports), record=record)


STAGES = ["มีคนเสนอหรือคาดการณ์", "ประกาศหรือตัดสินแล้ว", "เริ่มใช้หรือลงมือแล้ว", "เกิดผลที่วัดได้แล้ว"]
PARTS = ["เหตุการณ์", "ตัวเลข", "สาเหตุ", "ผลต่อคนอ่าน", "เงื่อนไข"]
DIRS = ["ขั้นถัดไปและเงื่อนไขอนาคต", "ผลต่างระหว่างคนที่ได้รับผล", "กรณีเทียบหรือฐานอ้างอิงอื่น", "ฐานเดิมและอดีต",
        "กติกา สิทธิ และผู้รับผิดชอบ", "ทางเลือกที่ผู้อ่านลงมือได้", "ธุรกิจและกลไกส่งผ่าน",
        "มุมของอีกฝ่ายหรืออีกคำอธิบาย", "ราคาและตลาดทุน"]
ROUTES = ["ใช้ข้อมูลที่มี", "ค้นเอกสาร", "วัดราคา", "รอวันข้อมูลออก", "สำรอง", "ตัด"]
CUTS = ["", "ไม่มีสัญญาณในลำต้น", "เดาอนาคตหรือราคาในอนาคต", "กว้างเกินจนตอบไม่ได้", "ตั้งธงก่อนโดยไม่มีหลักฐาน",
        "กระโดดข้ามห่วงโซ่", "คำแนะนำเฉพาะรายบุคคล", "ต้องลงพื้นที่หรือตามเส้นเงิน",
        "ไม่เปลี่ยนการตัดสินใจของคนอ่านกลุ่มนี้", "ซ้ำกับคำถามอื่นหรือซ้ำกับลำต้น"]
part = obj(ส่วน=enum(PARTS), ข้อความ=S, รหัส=S, คำยก=S)
extra = obj(ข้อความ=S, รหัส=S, คำยก=S)
room_common = dict(แก่น=S, ตัวเรื่อง=S, เปลี่ยนอะไร=S, ขั้น=enum(STAGES), ณเมื่อไร=S, เทียบกับ=S, ให้ใคร=S,
                   ส่วนประกอบ=arr(part), ถ้าเจอต้องเปลี่ยน=S, ยังไม่รู้=S, ข้อเท็จจริงเสริม=arr(extra))
market = json.loads(read(MARKET / "form.json"))
market["properties"]["port"]["enum"] = ["ล็อกรายชื่อ"]
schemas = {
    "4.1": ("แก่น.schema.json", envelope(["ส่งต่อ"], obj(รหัสห้อง=S, **room_common, เหตุผลที่เลือก=S))),
    "4.2": ("คาดหมาย.schema.json", envelope(["ส่งต่อ"], obj(
        รหัสห้อง=S, สถานะ=enum(["เกินคาด", "ต่ำกว่าคาด", "ตามคาด", "งดตอบ"]), ใครคาด=S, คาดเมื่อไร=S, คาดอะไร=S, ผลจริง=S,
        เทียบกันได้ไหม=S, รหัสฝั่งคาด=S, คำยกฝั่งคาด=S, รหัสฝั่งจริง=S, คำยกฝั่งจริง=S, **room_common))),
    "4.3": ("บก.schema.json", envelope(["แก่นข่าว"], obj(
        คู่ที่ตัดสิน=arr(obj(ก=S, ข=S, ความสัมพันธ์=enum(["ข้อเดียวกัน", "เสริมกัน", "ขัดกัน", "คนละเรื่อง"]), คำที่ชี้=S)),
        จุดขัดกัน=arr(obj(เรื่อง=S, ห้อง=arr(S), รหัส=S, คำยก=S, เอกสารบอกว่า=S, ตัดสิน=S)),
        เปลี่ยนอะไรณวันนี้=S, คำอธิบายอื่นที่ยังตัดไม่ได้=S, แก่น=S, เปลี่ยนอะไร=S, ให้ใคร=S, ขั้น=enum(STAGES), ณเมื่อไร=S,
        เทียบกับ=S, ส่วนประกอบ=arr(part), ตัดออกจากแก่น=S, ห้องที่หนุน=arr(S), แก่นรอง=arr(obj(แก่น=S, รหัส=S, คำยก=S)),
        ที่มาร่วม=S, ข้อที่ห้องส่วนน้อยเห็น=arr(obj(ข้อเท็จจริง=S, รหัส=S, คำยก=S, ห้อง=S, ใช้ไหม=S)),
        คำถามชวนอ่าน=S, ฉากเปิด=S, ถ้าเจอต้องเปลี่ยน=S, ยังไม่รู้=S))),
    "5.1": ("แตกกิ่ง.schema.json", envelope(["ส่งตัดแต่งกิ่ง"], obj(
        สัญญาณ=arr(obj(รหัส=S, พบ=BOOL, คำยก=S, ที่=S, หมายเหตุ=S)),
        กิ่ง=arr(obj(รหัส=S, ผู้อ่าน=S, คำถาม=S, ทิศ=enum(DIRS), ทิศรอง=arr(enum(DIRS)), ความต้องการแฝง=S,
                     ฐาน=enum(["อนุมาน", "มีเสียงผู้อ่าน"]), เสียงผู้อ่าน=S, สัญญาณ=S, คำจากลำต้น=S, ที่=S, ใช้ทำอะไร=S,
                     ต้นทางที่น่าจะตอบ=S, คำค้น=S, คำใบ้=S, ข้อเท็จจริงเดียวกับ=NULLS)),
        ทิศที่เปิด=arr(enum(DIRS)), ทิศที่ปิด=arr(obj(ทิศ=enum(DIRS), เหตุผล=S)),
        คำใบ้=arr(obj(รหัส=S, กิ่ง=arr(S), เหตุผลที่ไม่แตก=S))))),
    "5.2": ("ตัดแต่งกิ่ง.schema.json", envelope(["ส่งค้นกิ่ง"], obj(
        ลำดับ=arr(S), ทาง=arr(obj(กิ่ง=S, ทาง=enum(ROUTES), เหตุผล=S, ใช้ข้อมูล=arr(S), เหตุตัด=enum(CUTS), รออะไร=S, รู้ได้เมื่อ=S)),
        ใบค้น=arr(obj(กิ่ง=S, หาอะไร=S, คำค้น=S, คำค้นสำรอง=S, ตอบแล้วเมื่อ=S, ต้นทางแบบไหน=S, คนอ่านจะทำอะไรต่างไป=S)),
        ใบราคา=arr(obj(กิ่ง=S, คำถามราคา=S, ทำไมต้องวัด=S, คาดว่าจะเห็นอะไร=S)),
        ชนิดข่าว=enum(["มีกิ่ง", "ข่าวสั้น"]), เหตุผลข่าวสั้น=obj(ลำต้นครบในตัว=S, ที่เหลือเป็นรายละเอียด=S), ตกหล่น=arr(S)))),
    "5.3": ("นักเจาะกิ่ง.schema.json", envelope(["ผลกิ่ง"], obj(
        กิ่ง=arr(obj(รหัส=S, ผล=enum(["ได้คำตอบ", "ได้บางส่วน", "ไม่พบ"]), คำตอบสั้น=S,
                     ข้อเท็จจริง=arr(obj(หัวข้อ=S, ข้อความ=S, url=S, คำยก=S, ชนิด=enum(["ข้อเท็จจริง", "ความเห็น", "คาดการณ์"]))),
                     คำค้นที่ใช้=arr(S), ช่องว่าง=S)),
        ต้นฉบับ=arr(obj(กิ่ง=S, url=S, แหล่ง=S, ชื่อเอกสาร=S, วันที่เผยแพร่=S, ชนิดแหล่ง=enum(["ปฐมภูมิ", "ทุติยภูมิ", "ตติยภูมิ"]),
                        คำขึ้นต้น=S, คำปิดท้าย=S))))),
    "5.4": ("เลือกหุ้น.schema.json", market),
}
RULES = {"4.1": "แก่นข่าว.rules.py", "4.2": "แก่นข่าว.rules.py", "4.3": "แก่นข่าว.rules.py", "5.1": "กิ่ง.rules.py",
         "5.2": "กิ่ง.rules.py", "5.3": "นักเจาะกิ่ง.rules.py", "5.4": "กิ่ง.rules.py"}


def main() -> None:
    built = {name: build_rules(name) for name in set(RULES.values())}
    for k, rules in RULES.items():
        d = HERE / BOX[k]
        put(d / rules, built[rules])
        put(d / "AGENTS.md", guides[k])
        name, schema = schemas[k]
        put(d / name, json.dumps(schema, ensure_ascii=False, indent=1) + "\n")
    # กล่องโปรแกรม: สคริปต์ของกล่องวางคู่กันได้หลายไฟล์ (ไม่ต้องประกอบ) · exact_prices.py ลอกตรงตัวจาก 4.2 ของต้นไม้
    for k in ("5.5", "5.6"):
        put(HERE / BOX[k] / "ชิ้นงาน_โปรแกรม.py", read(SRC / "ชิ้นงาน_โปรแกรม.py"))
    # ตัวตรวจคำยกของชุด C ให้กล่องโปรแกรม 5.5 (ตรวจคำยกของราคา P แบบเดียวกับ T/B)
    # NEWS_BANNED = ชื่อที่ห้ามเอ่ยของข่าว (ของกลางของชุด C รุ่นหลัง 4 ธ.ค. บ่าย อ่านชื่อนี้) · 5.5 ใช้แค่ตัวตรวจคำยกของราคา จึงว่าง
    put(HERE / BOX["5.5"] / "quote_check.py", '"""ของกลางv2.py.part ของชุด C เป็นโมดูล (ประกอบ.py ทำให้ · ห้ามแก้ตรงนี้)"""\nimport re\n\n'
        'NEWS_BANNED = []  # 5.5 ใช้แค่ quote_gap ตรวจคำยกของราคา ไม่ได้ตรวจชื่อสำนักข่าว\n\n' + C_PARTS["ของกลางv2"])
    for f in ("exact_prices.py", "verify_prices.py", "angle_common.py"):
        shutil.copyfile(CHART / f, HERE / BOX["5.5"] / f)
    shutil.copyfile(SRC / "ดึงราคา.py", HERE / BOX["5.5"] / "ดึงราคา.py")
    shutil.copyfile(SRC / "รวมผลกิ่ง.py", HERE / BOX["5.6"] / "รวมผลกิ่ง.py")
    for k in sorted(BOX):
        for f in sorted((HERE / BOX[k]).iterdir()):
            print(f"{BOX[k]}/{f.name}  {f.stat().st_size:,} ไบต์  sha256 {hashlib.sha256(f.read_bytes()).hexdigest()[:12]}")


if __name__ == "__main__":
    main()
