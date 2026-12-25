"""ประกอบกติกาของสามกล่องในวง: ตัวอ่านชิ้นงานจาก 5.3ข + ต้นไม้.py.part + ส่วนของกล่อง → ใหม่/"""
import json, re, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
src = (H.parents[1] / "แล็บ4_กล่องซ่อม/ใหม่/53ข.rules.py").read_text(encoding="utf-8")
a, b = src.index("# ==== ชิ้นงาน"), src.index("# ==== จบ ชิ้นงาน ====")
head = src[a:b] + "# ==== จบ ชิ้นงาน ====\n"
P = lambda n: (H / n).read_text(encoding="utf-8")  # noqa: E731
DOC = {"ตัด": "เก็บผลเข้าต้นไม้", "แตก": "ตัดและแตกกิ่ง", "ปิด": "ปิดต้นไม้"}
for k, name in DOC.items():
    t = f'"""กติกาของกล่อง "{name}" (กรุ๊ป 5 · กิ่ง v2 · วงวนเจาะกิ่ง 16 ธ.ค. 2569) · ประกอบจาก work/เฝ้า3_ต้นไม้โต_14ธค/วงวน_แผน/กล่อง/ประกอบ.py"""\n' + head + P("ต้นไม้.py.part") + P(f"{k}.py.part")
    assert "งานดิบ" not in t
    compile(t, k, "exec")
    (H / f"ใหม่/{k}.rules.py").write_text(t, encoding="utf-8")
T = {"type": "string"}
E = lambda *x: {"type": "string", "enum": list(x)}  # noqa: E731
obj = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}  # noqa: E731
CUT = {"กิ่ง": T, "ซ้ำกับ": T, "เรื่องของใคร": E("ผู้อ่านของข่าวนี้", "คนกลุ่มอื่น"), "เกี่ยวกับเหตุการณ์ของข่าวนี้": E("ใช่", "ไม่ใช่"), "ถ้าตัดทิ้ง": T, "ขาดแบบไหน": E("ขาดคำตอบหลัก", "ขาดรายละเอียดเสริม", "ไม่ขาดอะไร")}
DIRS = ["ขั้นถัดไปและเงื่อนไขอนาคต", "ผลต่างระหว่างคนที่ได้รับผล", "กรณีเทียบหรือฐานอ้างอิงอื่น", "ฐานเดิมและอดีต", "กติกา สิทธิ และผู้รับผิดชอบ", "ทางเลือกที่ผู้อ่านลงมือได้", "ธุรกิจและกลไกส่งผ่าน", "มุมของอีกฝ่ายหรืออีกคำอธิบาย"]
GROW = {"กิ่ง": T, "ทิศ": E(*DIRS), "หลักฐาน": T, "คำถาม": T, "ผู้อ่านได้อะไร": T, "ใกล้ข่าว": E("ตรง", "อ้อม"), "เอกสารที่มีคำตอบ": T, "โอกาสเจอ": E("สูง", "กลาง", "ต่ำ"), "คำค้น": T, "คำค้นสำรอง": T, "ช่องที่ต้องได้": T, "เหตุที่ไม่แตก": T}
MORE = {"กิ่ง": T, "หลักฐาน": T, "หน้า": T, "คำตอบจากหน้า": T, "คำยกคำตอบ": T, "ผู้อ่านได้อะไร": T}
rec = lambda k, row: {**({"ตัดกิ่ง": {"type": "array", "items": obj(CUT)}, "อ่านเพิ่ม": {"type": "array", "items": obj(MORE)}} if k == "แตก" else {}), "แถว": {"type": "array", "items": obj(row)}}  # noqa: E731
for k, row, ports in (("ตัด", {"ไม่ใช้": T}, ["ตัดแล้ว"]), ("แตก", GROW, ["ยังโต", "สุดกิ่ง"]), ("ปิด", {"ไม่ใช้": T}, ["ไปต่อ", "พักงาน"])):
    (H / f"ใหม่/{k}.schema.json").write_text(json.dumps(obj({"port": E(*ports), "record": obj(rec(k, row))}), ensure_ascii=False, indent=1), encoding="utf-8")
(H / "ใหม่/ตัด.AGENTS.md").write_text("# เก็บผลเข้าต้นไม้\n\nกล่องนี้ไม่ถาม AI โปรแกรมเก็บผลเจาะของรอบนี้เข้าสมุดต้นไม้ แล้วส่งให้กล่องถัดไปตัดและแตกกิ่ง\n", encoding="utf-8")
print("ประกอบแล้ว", [f"{p.name} {len(p.read_text(encoding='utf-8').splitlines())}" for p in sorted((H / "ใหม่").iterdir()) if p.is_file()])
