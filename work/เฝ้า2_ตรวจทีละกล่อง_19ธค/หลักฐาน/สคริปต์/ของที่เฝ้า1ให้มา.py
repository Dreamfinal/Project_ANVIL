"""ชิ้นงานที่เฝ้า 1 ฉบับจบส่งเข้าเฝ้า 2 มีเรื่องหลักอะไรให้แล้วบ้าง (0 token) · รันในโฟลเดอร์ เฝ้า1_แก้ก้าว3-6_19ธค"""
import sys, os; sys.path.insert(0, os.path.abspath(".")); sys.argv = [sys.argv[0], "จบ"]
from สอบ6 import *
TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}; R, tok, _ = run_all(list(dict.fromkeys([*RAND, *(c for v in TW for c in v)]))); assert tok == 0; k = 0
for c in [c for c in R if R[c]["port"] in OK]:
    j = job(c, 2); b = j.run("before"); r = b.get("result") or j.answer({"record": R[c]["a"], "port": "ทิ้ง"}); t = Job("2.3", "จบ", ["ติดป้ายแล้ว"], j.folder(r), {}, j.now); t.run("before"); f = t.folder(t.answer(tag_answer(json.loads(z.read(TAGS[c])))))
    P = json.loads(next(v for n, v in f.items() if "_คัดข่าว-" in n)); g = next((json.loads(v) for n, v in f.items() if "ป้าย" in n and n.endswith(".json")), {})
    if not k: print(list(f)); print(json.dumps(P, ensure_ascii=False)[:3500]); print("ป้าย:", json.dumps(g, ensure_ascii=False)[:2500])
    k += 1; e = g.get("เหตุการณ์ในข่าว"); print("-", V[c]["หัวข่าว"][:80], "| ท่อน:", str(P["นโยบาย"]["เรื่องหลัก"]["ยกคำ"])[:90], "|", P["นโยบาย"]["เรื่องหลัก"]["ขั้น"], "| ย่อ:", str(g.get("เรื่องโดยย่อ"))[:130])
