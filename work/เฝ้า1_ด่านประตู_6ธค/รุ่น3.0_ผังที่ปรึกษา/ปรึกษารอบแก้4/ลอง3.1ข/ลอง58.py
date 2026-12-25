"""คำตอบรอบ ก ทั้ง 58 เรื่อง (คำถามรุ่น 1) แปลงเลขตัวเลือกแล้วตัดสินด้วยรุ่น 3 เดิม เทียบกฎ 3.1 (0 โทเคน) ดูว่ากฎใหม่เปิดหรือทิ้งอะไรต่างไป"""
import sys, json, importlib.util
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[1]
sys.path.insert(0, str(H)); import ชุดถาม as Q, โปรแกรม as P
sys.path.append(str(R)); from อ่านข่าว import load119
sp = importlib.util.spec_from_file_location("old", R / "ชุดถาม.py"); O = importlib.util.module_from_spec(sp); sp.loader.exec_module(O)
MAP = {1: 1, 2: 2, 3: 4, 4: 5, 5: 6, 6: 7, 7: 7, 8: 9}
if len(sys.argv) > 1: MAP = json.loads(sys.argv[1], object_hook=lambda d: {int(k): v for k, v in d.items()})
N = {str(x["เลข"]): x for x in load119()}; same = 0; tot = 0
for r in ("ก", "ข", "ค"):
    for x in json.loads((R / f"ผลลูน่า_{r}.json").read_text(encoding="utf-8")):
        if not x.get("รอบแรก"): continue
        num, _, sub = x["รหัส"].partition("."); n = N[str(int(num))]
        s, so = (M.Story(n, P.pieces(n["หัว"], n["ย่อหน้า"], int(sub) if sub else None)) for M in (Q, O))
        a = json.loads(json.dumps(x["รอบแรก"])); a["อะไรเปลี่ยน"]["เลือก"] = MAP[a["อะไรเปลี่ยน"]["เลือก"]]; b = x.get("รอบสอง")
        def run(M, s):
            j = M.judge1(s, a)
            return j if j["ผล"] == "ตก" else M.judge2(s, j, b) if b and (j["สถานะ"] != 3 or "รอ" in b) else {"ผล": "ไม่มีรอบสอง", "เหตุ": ""}
        o, q = run(O, so), run(Q, s); tot += 1; same += o["ผล"] == q["ผล"]
        if o["ผล"] != q["ผล"]: print(r, x["รหัส"], x["หัว"][:60], "|", o["ผล"], o["เหตุ"][:40], "→", q["ผล"], q["เหตุ"][:70])
print("เหมือนกัน", same, "/", tot)
