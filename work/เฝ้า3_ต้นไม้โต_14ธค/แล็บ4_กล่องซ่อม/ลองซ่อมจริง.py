"""ใช้ token (ราว 25,000) · 5.3ข ตัวจริงกับใบรอซ่อมของข่าวญี่ปุ่น (แล็บ 2) · ข้อ B6-3 เคยเขียนว่าต้องครบสองเงื่อนไขเกินเอกสาร"""
import importlib.util, json  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location("off", H / "ลองออฟไลน์.py")
O = importlib.util.module_from_spec(s); s.loader.exec_module(O)
s = importlib.util.spec_from_file_location("lab1", H.parent / "แล็บ1/แล็บ.py")
L = importlib.util.module_from_spec(s); s.loader.exec_module(L)
L.H, L.LEDGER = H, H / "บัญชีโทเคน.jsonl"
JOB = "แล็บ_r2_7bfb5e196c-1"
src = H / "ออฟไลน์/53/ซ่อม" / JOB
res = json.loads((src / "_form_result.json").read_text(encoding="utf-8"))


def ask(sheet):
    prompt = (H / "ใหม่/53ข.AGENTS.md").read_text(encoding="utf-8") + "\n\n" + (H / "ออฟไลน์/53ข/ซ่อมจริง/_prompt.txt").read_text(encoding="utf-8")
    return L.luna("ซ่อมจริง-ญี่ปุ่น", prompt, json.loads((H / "ใหม่/53ข.schema.json").read_text(encoding="utf-8")))["record"]["แถว"]


d, b4, af, six, how = O.run5b(src, "7bfb5e196c", res, "ซ่อมจริง", ask)
print(how)
for x in json.loads((H / "ออฟไลน์/56/ซ่อมจริง/in/รับ/_ซ่อมกิ่ง-7bfb5e196c.json").read_text(encoding="utf-8"))["ข้อ"]:
    print(json.dumps(x, ensure_ascii=False, indent=1))
print("token", L.spent())
