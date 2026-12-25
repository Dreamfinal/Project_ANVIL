"""คำตอบจริงของ Luna ที่ทำให้ Nvidia ถูกทิ้ง (สอบ18/ผล_ช3.json) ผ่านกติกาก่อนแก้และหลังแก้ · 0 โทเคน"""
import json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent; G = H.parent; sys.path.insert(0, str(G / "ทดสอบ"))
import ทดสอบ_210 as t; nv = t.nv
X = json.loads((G / "สอบ18/ชุดสอบ.json").read_text(encoding="utf-8")); flat = lambda s: re.sub(r"\s+", "", s)
def go(rules, c, rec):
    v, po = rec["News Value"], rec["นโยบาย"]; tag = {"ข่าว": c, "title": rec["title"], "เรื่องโดยย่อ": "-", "เหตุการณ์ในข่าว": []}
    f = nv.as_folder_piece({rec["ไฟล์เดิม"]: X[c]["ใบ"].encode(), f"_ป้ายข่าว-{c}.json": json.dumps(tag, ensure_ascii=False).encode()}, {"folder": c, "values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}})
    j = nv.Job(rules, nv.PORTS, f, {"ลำดับเทรนด์": ("# ลำดับเทรนด์\n", False)}); b = j.run("before")
    if "result" in b: j.close(); return b["result"]["port"]
    pc = nv.pieces_of(b["prompt"]); N = lambda q: next((k for k, x in pc.items() if flat(x) == flat(q)), 0) if q else 0
    r = {"การขยับ": [{**{k: m[k] for k in m if k not in ("ยกคำ", "สถานะ", "ขนาด %", "ไม่นับเพราะ")}, "ท่อน": N(m["ยกคำ"])} for m in v["ผลกระทบ"]["การขยับ"]], **{k: N(v[k]["ยกคำ"]) for k in ("โดดเด่น", "ขัดแย้ง", "ผิดจากที่มีคนคาดไว้", "ความสนใจของคน")},
         "มีที่มา": N(rec["มีที่มา"]["ยกคำ"]), "เรื่องหลัก": {"ท่อน": N(po["เรื่องหลัก"]["ยกคำ"]), "ขั้น": po["เรื่องหลัก"]["ขั้น"]}, "ชนิดตามนโยบาย": po["ชนิด"], "ท่อนชนิด": 0, "ท่อนวงเงิน": 0, "สินทรัพย์หลักคือทองคำ": po["ทองคำ"],
         "เหตุกับผู้ใช้": {k: po["เหตุกับผู้ใช้"][k] for k in ("เกิดอะไร", "ผู้ใช้คือใคร", "ท่อน")}}
    if r["ชนิดตามนโยบาย"] in ("เงินรัฐในโครงการ", "บริษัทจดทะเบียนไทยลงทุนหรือขยายกิจการ"): r["ท่อนวงเงิน"] = N(po["วงเงิน"]["ยกคำ"])
    o = j.run("after", {"record": r, "port": "คิวรอ"}); j.close(); return o.get("port") or o.get("error")
for f in ("ช1", "ช2", "ช3", "ซ้ำ"):
    for c, rec in json.loads((G / f"สอบ18/ผล_{f}.json").read_text(encoding="utf-8"))["ผล"].items():
        a, b = go(H / "ด่านประตู.rules.ก่อนแก้.py", c, rec), go(nv.RULES, c, rec); print("เปลี่ยน" if a != b else "เท่าเดิม", a, "→", b, "| เฉลย", X[c]["เฉลย"], "|", X[c]["หัว"][:60])
