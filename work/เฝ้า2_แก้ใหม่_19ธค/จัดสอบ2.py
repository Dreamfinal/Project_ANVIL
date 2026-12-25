"""ข้อสอบชุด 2: 14 เหตุการณ์ใหม่ที่ไม่อยู่ในชุด 1 และชุดแต่งคู่มือ · 7 ใบแรกเป็นข่าวคำกล่าวของคนหรือเหตุความขัดแย้ง (จุดที่ชุด 1 พลาด) → ข้อสอบ2.json"""
import sys; sys.argv = [sys.argv[0], sys.argv[1]]
from จัดสอบ import *
E1 = json.loads((H / "ข้อสอบ_ชุด1.json").read_text(encoding="utf-8")); seen = [*CODES, *(c for _, c in E1)]; random.seed(71); P2 = []
SAYS = re.compile(r"\bsays?\b|\bsaid\b|claims?|accus|denies|warns|plans?\b|alleg|vows|urges|ระบุ|เตือน|ยัน|เผย", re.I)
for want, n in ((True, 7), (False, 7)):
    for c in random.sample(sorted(new), len(new)):
        if sum(k == want for k, _ in P2) < n and c[:4] not in ("693a",) and bool(SAYS.search(HEAD[c])) == want and not any(same(c, d) for d in (*seen, *(x for _, x in P2))): P2.append((want, c))
(H / "ข้อสอบ2.json").write_text(json.dumps([("คำกล่าว" if a else "อื่น", c) for a, c in P2], ensure_ascii=False), encoding="utf-8"); print("\n=== ชุด 2"); [print(a, c[:4], HEAD[c][:120]) for a, c in P2]
