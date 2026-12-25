"""ฉบับจบ/ : ใบข่าว → News Value (14 ช่อง) → ติดป้าย → เทียบซ้ำ (5 ช่อง) ต่อกันจริง · 0 token (คำตอบสมมุติ)"""
import json, sys; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค")); import โกดัง as K; from โกดัง import *  # noqa
K.H = Path(__file__).resolve().parent; ED = "จบ"; z, V, D, card = load(); TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}
M = ["ข่าวที่ส่งต่อแล้ว v2"] + [f"ข่าวที่ส่งต่อแล้ว v2 · {n}" for n in (2, 3, 4)]; A = []; ok = lambda n, t: (A.append(bool(t)), print("ผ่าน" if t else "✗ ตก", "·", n))  # noqa: E731
P4 = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน", "ซ้ำ"]
def nv(c, notes, **kw):
    rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); j = Job("2.4", ED, P4, {"n.md": z.read(card[c]), "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"], "เว็บ": "x"}})}, {"ลำดับเทรนด์": "# x\n", **notes}, when(V[c]["เวลา"])); b = j.run("before")
    a = {"ชนิดเหตุหลัก": "กฎหมาย ภาษี หรือมาตรการรัฐ", "ท่อนเหตุหลัก": 1, "ขั้น": "เกิดหรือประกาศผลแล้ว", "ผู้ได้รับผล": "ประชาชนหรือผู้ใช้บริการ", "ลักษณะพิเศษ": [], "ท่อนวงเงิน": 0, "เปอร์เซ็นต์": None, "ช่วงเวลา": "ข่าวไม่บอก", "ท่อนสถิติ": 0, "มีที่มา": 2, "โดดเด่น": 1, "ขัดแย้ง": 0, "ผิดจากที่มีคนคาดไว้": 0, "ความสนใจของคน": 1, **kw}
    return j, b, (b.get("result") or j.answer({"record": a, "port": "ทิ้ง"}))
def rest(c, j, r, notes, **kw):
    now = when(V[c]["เวลา"]); t = Job("2.3", ED, ["ติดป้ายแล้ว", "พักงาน"], j.folder(r), {}, now); t.run("before"); r2 = t.answer(tag_answer(json.loads(z.read(TAGS[c])))); d = Job("2.5", ED, ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"], t.folder(r2), notes, now); b = d.run("before")
    a = {"ข่าวเก่า": "ไม่มี", "ความสัมพันธ์": "คนละเหตุ", "ข่าวเก่าเล่าไว้แค่ไหน": "ไม่แน่ใจ", "สิ่งที่เปลี่ยน": "ไม่แน่ใจ", "ท่อนที่พิสูจน์": 0, **kw}
    r3 = b.get("result") or d.answer({"record": a, "port": "ไม่ซ้ำ"}); return d, b, r3, (d.folder(r3) if "files" in r3 else {}), {n: p.read_text(encoding="utf8") for n, p in d.notes.items()}
C = [c for c in sorted(V, key=lambda c: V[c]["เวลา"]) if V[c]["เวลา"] > "2026-12-18 06" and V[c]["เว็บ"] != "ryt9.com"]; empty = {n: "# x\n" for n in M}
a = C[0]; j, b, r = nv(a, empty); ok("News Value ตอบ 14 ช่อง → ได้บัตรคิว", r.get("port") in ("คิวก", "คิวข")); d, b, r3, O, mem = rest(a, j, r, empty)
ok("ความจำว่าง = ผ่านเอง ไม่เรียก AI และจดลงความจำ", "result" in b and r3["port"] == "ไม่ซ้ำ" and any(a in t for t in mem.values()))
J = json.loads(O[f"_คัดข่าว-{a}.json"]); ok("ใบคัดข่าวมีช่องที่เฝ้า 2 อ่านครบ", J["บัตรคิว"] in ("คิวก", "คิวข") and all({"ชนิด", "ยกคำ", "ไม่นับเพราะ"} <= set(m) for m in J["News Value"]["ผลกระทบ"]["การขยับ"]) and all({"มี", "เป็นเรื่องหลักของข่าว"} <= set(x) for x in J["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"].values()) and r3["values"].get("คิว"))
c2 = C[1]; j, _, r = nv(c2, mem); d, b, r3, O, m2 = rest(c2, j, r, mem, ข่าวเก่า=a, ความสัมพันธ์="เหตุเดียวกัน", ข่าวเก่าเล่าไว้แค่ไหน="เป็นเรื่องหลัก", สิ่งที่เปลี่ยน="มุมเล่าหรือรายละเอียดเพิ่ม"); ok("เหตุเดิม มุมใหม่ = ซ้ำ ไม่จดเพิ่ม มีใบเช็กซ้ำ", r3["port"] == "ซ้ำ" and not any(c2 in t for t in m2.values()) and f"ใบเช็กซ้ำ-{c2}.md" in O)
d, b, r3, O, m2 = rest(c2, j, r, mem, ข่าวเก่า=a, ความสัมพันธ์="เหตุเดินต่อ", ข่าวเก่าเล่าไว้แค่ไหน="เป็นเรื่องหลัก", สิ่งที่เปลี่ยน="ตัดสินใจหรือลงมือขั้นใหม่", ท่อนที่พิสูจน์=2); J = json.loads(O[f"_คัดข่าว-{c2}.json"]); ok("เหตุเดินต่อ = ผ่าน บอกว่าใหม่ตรงไหนให้เฝ้า 2", r3["port"] == "ไม่ซ้ำ" and J["เรื่องเดียวกับ"] == a and J["มีอะไรใหม่"].startswith("ตัดสินใจ") and any(c2 in t for t in m2.values()))
d, b, r3, *_ = rest(c2, j, r, mem, ข่าวเก่า="ffffffffff"); ok("รหัสที่ไม่มีในรายการ = ให้ตอบใหม่", r3.get("retry") is True)
d, b, r3, O, m2 = rest(c2, j, r, mem, ข่าวเก่า=a, ความสัมพันธ์="เหตุเดียวกัน", ข่าวเก่าเล่าไว้แค่ไหน="แค่เอ่ยถึง", สิ่งที่เปลี่ยน="ไม่มี"); ok("ข่าวเก่าแค่เอ่ยถึง = ผ่าน", r3["port"] == "ไม่ซ้ำ")
print("ผ่าน", sum(A), "จาก", len(A)); sys.exit(not all(A))
