"""ประกอบกติกาของสองกล่องจาก ส่วน/ → ใหม่/1.1 และ ใหม่/1.2 (กติกา คู่มือ แบบฟอร์ม)"""
import ast, json, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; P = H / "ส่วน"; T = lambda n: (P / n).read_text(encoding="utf-8")  # noqa: E731
S = {"type": "string"}; E = lambda *v: {"type": "string", "enum": list(v)}; O = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}; A = lambda i: {"type": "array", "items": i}  # noqa: E731,E741
CATS = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment", "geopolitics", "people"]
FORM = {"1.1": ("ผู้อ่านและทางเงิน", "กลุ่มผู้อ่าน", "หนึ่ง", {
            "ผู้อ่านหลัก": S, "เกี่ยวข้องโดย": E("จ่ายหรือได้รับ", "ถือครอง", "มีสัญญา", "อยู่ใต้กติกา", "ใช้บริการ", "ทำงานหรือประกอบกิจการ", "ได้รับผลจากเหตุ", "ติดตามเหตุที่เกี่ยวข้อง"),
            "ระดับเงิน": E("M1", "M2", "M3"), "ทางเงิน": E("รายได้", "รายจ่าย", "ทรัพย์สิน", "หนี้", "สิทธิทางเศรษฐกิจ", "ยังต้องพิสูจน์"), "ทำไมต้องรู้": S, "ตัววัดเงิน": S, "ใครบอก": S, "หลักฐานตั้งต้น": A({"type": "integer"})}),
        "1.2": ("บก.ตั้งประเด็น", "ใบงาน", "สอง", {
            "คำถามหลัก": S, "เกิดอะไรขึ้น": S, "ทำไม": S, "ใครได้ใครเสีย": S, "ต่อไปต้องจับตาอะไร": S, "ยืนยันเพิ่มเติม": A(S),
            "ทิศกิ่ง": A(O({"ด้าน": E("กลไก", "ขนาด", "ขอบเขต", "ทางเลือก", "ต่อเนื่อง", "ความเสี่ยง"), "ประเด็น": S, "ประโยชน์": S, "ท่อน": {"type": "integer"}})),
            "หมวดเจาะ": E(*CATS), "subcat": S})}
for box, (name, port, part, rec) in FORM.items():
    D = H / "ใหม่" / box; shutil.rmtree(D, ignore_errors=True); D.mkdir(parents=True)
    code = T(f"{part}.py") + T("กลาง.py") + T(f"{part}_ท้าย.py"); ast.parse(code); (D / f"{name}.rules.py").write_text(code, encoding="utf-8", newline="\n")
    (D / f"{name}.schema.json").write_text(json.dumps(O({"record": O(rec), "port": E(port)}), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (D / "AGENTS.md").write_text(T(f"{part}_คู่มือ.md"), encoding="utf-8", newline="\n"); print(box, name, len(code), "คู่มือ", len(T(f"{part}_คู่มือ.md")))
