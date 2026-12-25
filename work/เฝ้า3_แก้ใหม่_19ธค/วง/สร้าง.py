"""ประกอบกล่อง 4.6 4.7 4.8 4.9 ฉบับวงใหม่ (ข้อ 1 + 2 ของ แผน.md) → ใหม่/ · หัวไฟล์ (ชิ้นงาน) ยกจากกล่องจริงใน Dev 19 ธ.ค. ตรงทุกตัวอักษร
ส่วน/ต้นไม้.py วางเหมือนกันทั้งสี่กล่อง · 4.8 รวมสมุดจำหลายแผ่นของข้อ 4 แล้ว"""
import hashlib, sys
from pathlib import Path
H = Path(__file__).resolve().parent; D = H.parents[1] / "เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/กล่องของDev_19ธค"; END = "# ==== จบ ชิ้นงาน ===="
BOX = {"46": ("4.6", "ตัดกิ่งอ่อน"), "47": ("4.7", "แตกกิ่งในกิ่ง"), "48": ("4.8", "คัดคำถาม"), "49": ("4.9", "ปิดต้นไม้")}
part = lambda n: (H / "ส่วน" / n).read_text(encoding="utf-8")  # noqa: E731
heads = {}
for k, (no, name) in BOX.items():
    old = next(D.glob(f"{no}_*/*.rules.py")).read_text(encoding="utf-8"); assert old.count("\n" + END) == 1
    heads[k] = old[old.index("\n") + 1:old.index("\n" + END)] + "\n" + END + "\n\n"
    text = f'"""กติกาของกล่อง "{name}" (วงวนเจาะกิ่ง แบบ 2 · 19 ธ.ค. 2569) · ประกอบจาก work/เฝ้า3_แก้ใหม่_19ธค/วง/สร้าง.py"""\n' + heads[k] + part("ต้นไม้.py") + part(f"{k}.py")
    compile(text, name, "exec"); o = H / "ใหม่" / no; o.mkdir(parents=True, exist_ok=True); (o / f"{name}.rules.py").write_text(text, encoding="utf-8", newline="\n")
    if k != "49":
        (o / "AGENTS.md").write_text(part(f"{k}.md"), encoding="utf-8", newline="\n"); (o / f"{name}.schema.json").write_text(part(f"{k}.schema.json"), encoding="utf-8", newline="\n")
    print(no, name, len(text.encode()), hashlib.sha256(text.encode()).hexdigest()[:12])
assert len(set(heads.values())) == 1

# 4.4 นักเจาะกิ่ง: ใช้บัญชีเว็บที่ดึงไม่ได้เล่มเดียวกับนักค้นลำต้น (อ่านก่อนค้น จดหลังดึง) · ส่วนบัญชียกจากกติกาลำต้นตรงทุกตัวอักษร
old = next(D.glob("4.4_*/*.rules.py")).read_text(encoding="utf-8"); trunk = next(D.glob("2.10_*/ลำต้นย่อย.rules.py")).read_text(encoding="utf-8")
block = trunk[trunk.index("# ---- บัญชีเว็บดึงไม่ได้ (แผนแก้ลำต้น 1 ฉบับ 2"):trunk.index('if stage == "before" and MODE == SEARCH:')].rstrip() + "\n"


def put(text, a, b):
    assert text.count(a) == 1, (text.count(a), a[:80]); return text.replace(a, b)


new = put(old, 'if stage == "before":\n    if not chosen:', "host = lambda u: u.split(\"/\")[2].lower() if u.count(\"/\") >= 2 else \"\"  # noqa: E731\n" + block + '\n\nif stage == "before":\n    if not chosen:')
new = put(new, '    answer({"attach": [], "prompt": "## งานของรอบนี้\\n" + json.dumps(body, ensure_ascii=False)})\n', '''    listed = block_listed(block_read(), datetime.datetime.now(ICT))
    tip = ("\\n\\n## เว็บที่ตัวดึงหน้าของเครื่องนี้เข้าไม่ได้\\n" + ", ".join(sorted(listed, key=lambda k: (-int(listed[k].get("ล้มรวม") or 0), k))[:BLOCK_SHOW])
           + "\\nหน้าบนเว็บเหล่านี้อ้างแล้วเสียเปล่า ให้หาหน้าอื่นที่ลงข้อเท็จจริงเดียวกัน เช่น หน้าของหน่วยงานหรือบริษัทเจ้าของเรื่อง") if listed else ""
    answer({"attach": [], "prompt": "## งานของรอบนี้\\n" + json.dumps(body, ensure_ascii=False) + tip})
''')
new = put(new, "# ---- ข้อเท็จจริงกิ่ง (รหัส B<กิ่ง>-<n>) ·", '''# ---- บัญชีเว็บดึงไม่ได้: จดผลดึงของงานนี้ทีละเว็บ (เว็บเดียวกันหลายหน้า: ได้สักหน้า = ได้) · จดไม่ได้ไม่ทำให้งานพัง
block_seen = {}
for x in registry.values():
    err, k = (None if x["ดึง"] == "ได้" else x["ดึง"]), site_of(x["url"])
    if k and (err is None or err.startswith(SOFT)) and (k not in block_seen or (block_seen[k][0] is not None and (err is None or HARD.search(err)))):
        block_seen[k] = (err, x["url"])
try:
    if block_seen:
        block_write(block_seen, datetime.datetime.now(ICT))
except Exception as e:  # noqa: BLE001
    print(f"จดบัญชีเว็บดึงไม่ได้ไม่สำเร็จ ({type(e).__name__}: {str(e)[:150]})")
# ---- ข้อเท็จจริงกิ่ง (รหัส B<กิ่ง>-<n>) ·''')
compile(new, "4.4", "exec"); (H / "ใหม่/4.4").mkdir(parents=True, exist_ok=True); (H / "ใหม่/4.4/นักเจาะกิ่ง.rules.py").write_text(new, encoding="utf-8", newline="\n"); print("4.4 นักเจาะกิ่ง", len(new.encode()))
