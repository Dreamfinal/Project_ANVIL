"""0 token: กติกา "มีแต่ข้อที่บอกว่าเอกสารไม่ได้ระบุ" กับใบเก่าทุกใบของขั้น 1 และ 1ข"""
import json, re  # noqa: E401
from pathlib import Path
W = Path(__file__).resolve().parents[1]
R = re.search(r'_ABSENT = re.compile\(r"(.+?)"\)', (W / "กล่อง/ต้นไม้.py.part").read_text(encoding="utf-8"))[1]
for step in ("ขั้น1_ตัดกิ่งอ่อน", "ขั้น1ข_ยืนยัน"):
    for k in json.loads((W / step / "คีย์.json").read_text(encoding="utf-8")):
        t = next((W / step / "ใบ").glob(f"{k['ใบ']}*")).read_text(encoding="utf-8")
        blk = re.split(r"\n### ", t)
        b = next((x for x in blk if re.match(rf"กิ่ง {k['กิ่ง']}\b", x)), "")
        fs = re.findall(rf"^- (?:{k['กิ่ง']}-\d+ )?(.+)$", b, re.M)
        hit = [bool(re.search(R, f)) for f in fs]
        print(step[:5], k.get("ใบ"), k["กิ่ง"], k.get("ชื่อ") or k.get("ชื่อเดิม"), k["กลุ่ม"], "→", "ตัด" if hit and all(hit) else "-", f"{sum(hit)}/{len(hit)}")
