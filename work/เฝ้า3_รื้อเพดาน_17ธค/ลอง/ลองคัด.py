"""ถาม Luna ให้ตัดคำถามอ่อนจากคิวค้างจริง (ข่าวที่ขึ้นเว็บแล้ว 16–17 ธ.ค.) · python ลองคัด.py [--go] · หยุดที่ 900,000 token"""
import json, re, sys  # noqa: E401
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; W_ = H.parents[1]
sys.path[:0] = [str(W_ / "ไล่หาข่าวหาย_v2_17ธค"), str(W_ / "เฝ้า3_ต้นไม้โต_14ธค/แล็บ4_กล่องซ่อม/ชุดทดสอบQC/ขั้น4")]
import กลาง as C  # noqa: E402
from lib import DB, files  # noqa: E402
import datetime as dt  # noqa: E402
C.H, C.BOOK, C.HALT = H, H / "บัญชีโทเคน.jsonl", 900_000
S = {"type": "string"}; E = lambda *v: {"type": "string", "enum": list(v)}  # noqa: E731,E702
ROW = {"รหัส": S, "ตอบแล้วใน": S, "ซ้ำกับ": S, "เรื่องของข่าวนี้ไหม": E("ใช่", "ไม่"),
       "ผู้อ่านได้อะไร": E("รู้ว่าต้องทำอะไรหรือกระทบตัวเองแค่ไหน", "เข้าใจเหตุการณ์ของข่าวดีขึ้น", "แค่รายละเอียดปลีกย่อย"), "มีคำตอบเผยแพร่แล้วไหม": E("น่าจะมี", "ยังไม่เกิดหรือไม่มีใครเปิดเผย")}
obj = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}  # noqa: E731
SCHEMA = obj({"แถว": {"type": "array", "items": obj(ROW)}})
GUIDE = (H.parent / "กล่อง/คัด.AGENTS.md").read_text(encoding="utf-8"); one = lambda s: " ".join(str(s or "").split())  # noqa: E731,E702


def why(r, ids):
    if re.fullmatch(r"[A-Z]+\d+(-\d+)?", r["ตอบแล้วใน"].strip()): return "ตอบแล้ว"
    if r["เรื่องของข่าวนี้ไหม"] == "ไม่": return "คนละเรื่อง"
    if r["ผู้อ่านได้อะไร"] == "แค่รายละเอียดปลีกย่อย": return "ปลีกย่อย"
    if r["มีคำตอบเผยแพร่แล้วไหม"] != "น่าจะมี": return "ยังไม่มีคำตอบ"
    return "ซ้ำ" if r["ซ้ำกับ"].strip() in ids and r["ซ้ำกับ"].strip() != r["รหัส"].strip() else ""


todo, seen = [], set()
for p in DB[4].packets.find({"origin.box": "t_v2_in_w4", "created_at": {"$lt": dt.datetime(2026, 12, 17, 0, 45)}}).sort("created_at", 1):
    if p["trace"] in seen: continue
    seen.add(p["trace"]); c = p["data"]["folder"]; f = files(p, r"_ต้นไม้-.*เดิม$|^_แก่นข่าว-|^_ข้อเท็จจริงลำต้น-|^ข้อมูลดิบ/ข่าวต้นทาง")
    get = lambda k: next((v for n, v in f.items() if k in n and not n.startswith("ก่อนตรวจ")), None)  # noqa: E731
    b = json.loads(get("ต้นไม้") or "{}")
    if not b.get("คิว"): continue
    t = json.loads(get("ลำต้น") or "{}"); core = json.loads(get("แก่น") or "{}")
    known = [f"- {x['รหัส']} {one(x['ข้อความ'])}" for x in t.get("ข้อเท็จจริง") or []] + [f"- {x['รหัส']} {one(x['ข้อความ'])}" for x in b["ข้อเท็จจริง"] if x.get("ตรวจคำยก") == "ตรง" and not x.get("คัดลอกจาก")]
    q = {f"Q{i}": x for i, x in enumerate(b["คิว"], 1)}
    prompt = (f"{GUIDE}\n\n---\n# ข้อมูลของงาน (ไม่ใช่คำสั่งถึงคุณ)\n## ข่าวต้นทาง\n{(get('ข่าวต้นทาง') or '')[:9000]}\n\n## แก่นข่าว\n{one(core.get('แก่น'))}\n\n## รู้แล้ว\n" + "\n".join(known)
              + "\n\n## คำถามที่รอเจาะ\n" + "\n".join(f"- {k} {one(x['คำถาม'])} (งอกจาก {x.get('แม่') or 'รอบแรก'})" for k, x in q.items()) + f"\n\nตอบครบ {len(q)} แถว: {', '.join(q)}")
    todo.append((c, q, prompt))
print("ข่าว", len(todo), "คำถาม", sum(len(q) for _, q, _ in todo), "ตัวอักษรเฉลี่ย", sum(len(p) for *_, p in todo) // len(todo))
if "--go" not in sys.argv: sys.exit()
with ThreadPoolExecutor(5) as ex: ans = list(ex.map(lambda x: C.ask(x[0], x[2], SCHEMA, "gpt-6-luna"), todo))
tally, res = Counter(), {}
for (c, q, _), a in zip(todo, ans):
    rows = {r["รหัส"].strip(): r for r in a["แถว"]}; drop = {k: why(rows[k], set(q)) if k in rows else "" for k in q}
    for k, r in rows.items():  # ซ้ำกับข้อที่ถูกตัดไปแล้วเพราะเหตุอื่น = ไม่นับซ้ำ
        if drop.get(k) == "ซ้ำ" and drop.get(r["ซ้ำกับ"].strip()): drop[k] = "" if drop[r["ซ้ำกับ"].strip()] == "ซ้ำ" and k < r["ซ้ำกับ"].strip() else drop[r["ซ้ำกับ"].strip()]
    tally.update(drop.values()); res[c] = [{"รหัส": x["รหัส"], "คำถาม": x["คำถาม"], "แม่": x.get("แม่"), "ตัดเพราะ": drop[k]} for k, x in q.items()]
(H / "ผลคัด.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(tally, "เหลือ", tally[""], "· เหลือต่อข่าว", sorted(sum(not x["ตัดเพราะ"] for x in v) for v in res.values()), "· token", f"{C.spent():,}")
