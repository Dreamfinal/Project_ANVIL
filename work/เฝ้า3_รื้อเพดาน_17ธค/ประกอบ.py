"""ทำกติกาใหม่ของวงต้นไม้จากไฟล์ที่ใช้งานจริง (เดิม/) → กล่อง/ · คุณTop 17 ธ.ค. 2569 "มันไม่ควรจำกัดนะ … มันต้องแตกไปเรื่อยๆก่อน แล้วค่อยตัดแต่งกิ่งไม่แข็งแรงทิ้ง"
ห้ามแก้ใน กล่อง/*.rules.py ตรงๆ ยกเว้น คัด.py.part (ส่วนของกล่องใหม่) และ AGENTS.md"""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; D, O = H / "เดิม", H / "กล่อง"
raw = {k: (D / f"{k}.rules.py").read_bytes().decode("utf-8").replace("\r\n", "\n") for k in ("ตัด", "แตก", "ปิด")}


def sub(t, a, b, n=1):
    assert t.count(a) == n, (t.count(a), a[:90])
    return t.replace(a, b)


def common(t):
    t = sub(t, 'DIG_MORE = 3   # เบรก: เจาะเพิ่มได้ไม่เกินนี้ต่อข่าว (ปกติต้องหยุดเองก่อน)\nPER_ROUND = 2  # 5.3 รับได้ไม่เกิน 2 กิ่งต่องาน\n',
            '# ไม่มีเพดานจำนวนรอบหรือจำนวนกิ่ง (คุณTop 17 ธ.ค. 2569) · ต้นไม้หยุดเมื่อไม่เหลือคำถามที่แข็งแรง (กล่อง 5.3ฉ คัดคำถาม)\n'
            'PER_ROUND = 2  # ขนาดงานของ 5.3 หนึ่งงาน ไม่ใช่เพดานของต้นไม้ ที่เหลือรอในคิวรอบถัดไป\n')
    t = sub(t, 'จึงหยุดโตก่อนถึง\n', 'ถึงแล้ว 5.3ฉ ส่งกิ่งชุดนี้ไปเขียนก่อน แล้วโตต่อ (ไม่หยุดโต)\n')
    t = sub(t, '''def final_files(book: dict) -> list:
    """สามไฟล์ที่ 5.4 5.6 6.1 6.2 และเฝ้า 4 อ่าน รูปเดิมทุกช่อง จากสมุด (เฉพาะกิ่งที่ยังอยู่)"""''',
            '''def unsent(book: dict) -> list:
    """กิ่งที่ยังอยู่และยังไม่เคยส่งไปเขียน (ส่งแล้ว = รหัสกิ่งที่ไปเฝ้า 4 แล้ว ยังอยู่ในสมุดให้แตกลูกต่อได้ แต่ไม่ส่งซ้ำ)"""
    done = set(book.get("ส่งแล้ว") or [])
    return [x for x in book["แถว"] if x["รหัส"] not in done]


def final_files(book: dict) -> list:
    """สามไฟล์ที่ 5.4 5.6 6.1 6.2 และเฝ้า 4 อ่าน รูปเดิมทุกช่อง จากสมุด (เฉพาะกิ่งที่ยังอยู่และยังไม่เคยส่ง)"""''')
    t = sub(t, 'rows, alive = book["แถว"], {x["รหัส"] for x in book["แถว"]}\n', 'rows = unsent(book)\n    alive = {x["รหัส"] for x in rows}\n')
    t = sub(t, '''    return [{"name": f"{code}/{PICK_F}", "json": book["เลือก"]}, {"name"''', '''    sheet = book["เลือก"]
    if book.get("ชุด"):  # ชุดที่สองเป็นต้นไป: เฉพาะกิ่งใหม่ · ราคาวัดไปแล้วในชุดแรก
        sheet = {**sheet, "กิ่ง": [b for b in sheet["กิ่ง"] if b["รหัส"] in alive], "ลำดับ": [k for k in sheet["ลำดับ"] if k in alive], "ทางค้นเอกสาร": "ค้น", "ทางวัดราคา": "ข้าม"}
    return [{"name": f"{code}/{PICK_F}", "json": sheet}, {"name"''')
    return t


# ---- 5.3ค ตัดกิ่งอ่อน
t = common(raw["ตัด"])
t = sub(t, '.append({"กิ่ง": k, "คำถาม": b.get("คำถาม"), "เหตุ": why,', '.append({"กิ่ง": k, "แม่": b.get("แม่") or "", "คำถาม": b.get("คำถาม"), "เหตุ": why,')
out = {"ตัด": t}
# ---- 5.3ง แตกกิ่งในกิ่ง: แตกอย่างเดียว ส่งให้ 5.3ฉ ทุกครั้ง
t = common(raw["แตก"])
i, k = t.index("def close(why: str) -> dict:"), t.index('if stage == "before":\n    if dug >=')
t = t[:i] + '''def grow() -> dict:
    """แตกเสร็จ ส่งต่อทั้งคิวให้ 5.3ฉ ตัดข้อที่อ่อนและเลือกข้อที่จะเจาะ (17 ธ.ค. · เดิมกล่องนี้เลือกเองและหยุดที่ 3 รอบ)"""
    print(f"ข่าว {code} → {GROW} · คิว {len(book['คิว'])} ข้อ")
    return {"port": GROW, "files": rest() + final_files(book) + [book_file(book)]}


''' + t[k:]
t = sub(t, "    if dug >= DIG_MORE or facts_size() > FACTS_FULL or not base:  # ครบเบรก หรือรอบนี้ไม่มีข้อใหม่ให้แตก: ไม่เรียก AI · คิวเดิมยังเดินต่อได้",
        "    if not base:  # รอบนี้ไม่มีข้อใหม่ให้แตก: ไม่เรียก AI · คิวเดิมยังเดินต่อได้")
t = sub(t, 'dug = book["รอบ"] - 1  # รอบแรกคือรอบของ 5.2\n', "")
out["แตก"] = t
# ---- 5.3จ ปิดต้นไม้: ชุดหลังที่ไม่มีกิ่งใหม่ ไม่ส่งไปเขียน
t = common(raw["ปิด"])
t = sub(t, '''    answer({"result": {"port": "ไปต่อ", "files": rest() + final_files(book) + [book_file(book)], "note": "วงล้มกลางทาง ใช้ของที่เก็บไว้"}})''',
        '''    new = [x["รหัส"] for x in unsent(book) if any(f["กิ่ง"] == x["รหัส"] for f in book["ข้อเท็จจริง"])]
    files = rest() + final_files(book)
    if new or not book.get("ชุด"):
        book["ส่งแล้ว"], book["ชุด"] = (book.get("ส่งแล้ว") or []) + [x["รหัส"] for x in unsent(book)], (book.get("ชุด") or 0) + 1
        answer({"result": {"port": "ไปต่อ", "files": files + [book_file(book)], "note": f"วงล้มกลางทาง ใช้ของที่เก็บไว้ · คิวที่ไม่ได้เจาะ {len(book['คิว'])}"}})
    else:
        answer({"result": {"port": "พักงาน", "files": files + [book_file(book)], "note": f"วงล้มกลางทาง กิ่งที่ได้ส่งไปเขียนหมดแล้ว · คิวที่ไม่ได้เจาะ {len(book['คิว'])}"}})''')
out["ปิด"] = t
# ---- 5.3ฉ คัดคำถาม (กล่องใหม่)
t = out["แตก"]
head = t[t.index("# ==== ชิ้นงาน"):t.index('# ==== กล่อง "แตกกิ่งในกิ่ง"')]
out["คัด"] = '"""กติกาของกล่อง "5.3ฉ คัดคำถาม" (กรุ๊ป 5 · กิ่ง v2 · 17 ธ.ค. 2569) · ประกอบจาก work/เฝ้า3_รื้อเพดาน_17ธค/ประกอบ.py"""\n' + head + (H / "คัด.py.part").read_text(encoding="utf-8").replace("\r\n", "\n")
for k, t in out.items():
    assert "DIG_MORE" not in t, k
    compile(t, k, "exec"); (O / f"{k}.rules.py").write_text(t, encoding="utf-8", newline="\n")
S = {"type": "string"}; E = lambda *v: {"type": "string", "enum": list(v)}  # noqa: E731,E702
obj = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}  # noqa: E731
ROW = {"รหัส": S, "ทำข่าวแล้วใน": S, "ตอบแล้วใน": S, "ซ้ำกับ": S, "เรื่องของข่าวนี้ไหม": E("ใช่", "ไม่"),
       "ผู้อ่านได้อะไร": E("รู้ว่าต้องทำอะไรหรือกระทบตัวเองแค่ไหน", "เข้าใจเหตุการณ์ของข่าวดีขึ้น", "แค่รายละเอียดปลีกย่อย"), "มีคำตอบเผยแพร่แล้วไหม": E("น่าจะมี", "ยังไม่เกิดหรือไม่มีใครเปิดเผย")}
(O / "คัด.schema.json").write_text(json.dumps(obj({"port": E("ยังโต"), "record": obj({"แถว": {"type": "array", "items": obj(ROW)}})}), ensure_ascii=False, indent=1), encoding="utf-8")
print({k: len(t.splitlines()) for k, t in out.items()})
