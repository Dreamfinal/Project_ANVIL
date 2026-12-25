"""ข่าวที่ผ่านในข้อสอบก้าว 6 (คำตอบจริงของ Luna) → ชิ้นงานที่เข้าตู้ → กล่อง 1.1 คิดผู้อ่าน ของเฝ้า 2 Dev ขั้นเตรียม (0 token): รับได้ไหม"""
import sys; sys.argv = [sys.argv[0], "จบ"] + sys.argv[1:]; F2 = sys.argv[2]; NOTE = open(sys.argv[3], encoding="utf8").read()
from สอบ6 import *
import สอบ6 as X; from collections import Counter
TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}; R, tok, _ = run_all(list(dict.fromkeys([*RAND, *(c for v in TW for c in v)]))); assert tok == 0
CODE = compile(open(F2, encoding="utf8").read(), F2, "exec"); n = Counter(); bad = []
for c in [c for c in R if R[c]["port"] in OK]:
    j = job(c, 2); b = j.run("before"); r = b.get("result") or j.answer({"record": R[c]["a"], "port": "ทิ้ง"}); t = Job("2.3", "จบ", ["ติดป้ายแล้ว"], j.folder(r), {}, j.now); t.run("before"); r2 = t.answer(tag_answer(json.loads(z.read(TAGS[c])))); d = Job("2.5", "จบ", ["ไม่ซ้ำ", "ซ้ำ"], t.folder(r2), {"ข่าวที่ส่งต่อแล้ว v2": "# x\n"}, j.now); r3 = d.run("before")["result"]
    k = Job("2.3", "จบ", ["กลุ่มผู้อ่าน", "จอด", "พักงาน"], d.folder(r3), {"ทะเบียนผู้อ่าน": NOTE}, j.now); k.code = CODE; x = k.run("before"); s = "รับ ถาม AI ต่อ" if "prompt" in x else "จบเอง " + x["result"]["port"] if "result" in x else "หยุด"; n[s] += 1
    if "prompt" not in x: bad.append((V[c]["หัวข่าว"][:70], str(x.get("error") or x["result"].get("note"))[:160]))
print(dict(n)); [print("  ", *b) for b in bad]
