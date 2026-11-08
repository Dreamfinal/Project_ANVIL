"""ประกอบผัง "โรงงานหาข่าว" จาก "ผังการหาข่าวที่ดี" (12 ขั้น + พักเรื่อง): 1 ขั้น = 1 กล่อง
ทางแยกของแต่ละขั้นเป็นพอร์ตส่ง ท่อย้อนกลับตามผังในเอกสาร (มีเพดานรอบ)

    server\\.venv\\Scripts\\python examples\\โรงงานหาข่าว\\สร้างผัง.py           # ตรวจผังอย่างเดียว
    server\\.venv\\Scripts\\python examples\\โรงงานหาข่าว\\สร้างผัง.py --save    # สร้าง/เขียนโปรเจกต์ใน Documents\\ANVIL

AGENTS.md ของแต่ละกล่อง = ไฟล์ NN-*.md ของกล่อง + _กติกากลาง.md (แฟ้มเรื่อง รอบย้อนกลับ งานที่ต้องใช้คน ความซื่อตรง)
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "โรงงานหาข่าว"
API = "http://127.0.0.1:8790"
COMMON = (HERE / "_กติกากลาง.md").read_text(encoding="utf-8")
BACK_LIMIT = 3  # เพดานรอบของท่อย้อนกลับแต่ละเส้น (AGENTS.md นับ "รอบย้อนกลับ" รวมทั้งเรื่องไม่เกิน 3 อยู่แล้ว)


def md(n: str) -> str:
    return next(HERE.glob(f"{n}-*.md")).read_text(encoding="utf-8").rstrip() + "\n\n---\n\n" + COMMON


def box(nid, n, label, x, y, ins, outs, internet=True):
    return {"id": nid, "kind": "box", "parent": None, "label": label, "x": x, "y": y,
            "inputs": [{"id": f"i{k}", "name": p, "required": True} for k, p in enumerate(ins)],
            "outputs": [{"id": f"o{k}", "name": p} for k, p in enumerate(outs)],
            "executor": {"type": "agent", "provider": "codex", "agents_md": md(n), "internet": internet,
                         "role": "work", "effort": "medium"},
            "trigger": "each", "concurrency": None, "requires": []}


F = "แฟ้มเรื่อง"
X, Y = 430, 380  # ระยะห่างของกล่อง: แถวละช่วง ซ้ายไปขวาตามขั้น
nodes = [
    # ช่วงที่ 1 · ตั้งประเด็น
    box("s1", "01", "1 บันทึกเบาะแส", 0, 0, ["เบาะแส", "หาเบาะแสเพิ่ม"], ["มีร่องรอยให้ตาม", "ตามต้นทางไม่ได้"]),
    box("s2", "02", "2 เลือกคนอ่านและผลที่มีต่อเขา", X, 0, [F], ["เห็นผลต่อผู้อ่าน", "ต้องฟังกลุ่มที่ได้รับผล", "ยังไม่เห็นประโยชน์"], internet=False),
    box("s3", "03", "3 ตั้งคำถามที่คำตอบเปลี่ยนได้", 2 * X, 0, [F], ["ทดสอบได้", "คำถามกว้างหรือชี้นำ", "พบประเด็นใหม่", "ไม่มีช่องว่างใหม่"]),
    # ช่วงที่ 2 · วางแผนและค้น
    box("s4", "04", "4 เลือกหลักฐานชิ้นถัดไป", 0, Y, [F], ["ค้นจากระยะไกลได้", "ต้องใช้คนหรือหลักฐานเฉพาะ", "มีคำถามแคบกว่าที่ตรวจได้", "ไม่มีทางตรวจ"]),
    box("s5", "05", "5 ค้นการทำงานจริงจากระยะไกล", X, Y, [F], ["ได้หลักฐานใหม่", "ได้ข้อมูลซ้ำต้นทาง", "หาไม่พบหรือเข้าไม่ถึง"]),
    # ช่วงที่ 3 · ตรวจสิ่งที่พบ
    box("s6", "06", "6 ตรวจหลักฐานก่อนนำมาเชื่อม", 0, 2 * Y, [F], ["ตรงกรณี", "ยังตรวจเพิ่มได้", "กันหลักฐานชิ้นนี้ออก"]),
    box("s7", "07", "7 เทียบสิ่งที่พบกับคำอธิบายอื่น", X, 2 * Y, [F], ["รู้ว่าส่วนใดใช้ได้", "ยังมีวิธีชี้ขาด", "ข้อขัดแย้งยังค้าง"]),
    box("s8", "08", "8 เติมบริบทที่เปลี่ยนความหมาย", 2 * X, 2 * Y, [F], ["ขอบเขตชัด", "ขาดฐานที่ยังหาได้"]),
    # ช่วงที่ 4 · ตัดสินทีละประโยค
    box("s9", "09", "9 เลือกประโยคที่หลักฐานพอรองรับ", 0, 3 * Y, [F], ["เขียนตามเดิม", "ลดขอบเขต", "หาเพิ่ม", "พักข้อนี้"], internet=False),
    box("s10", "10", "10 ลองอ่านพาดหัวแล้วทวนความหมาย", X, 3 * Y, [F], ["เข้าใจตรงกัน", "แก้บริบท", "แก้ข้อสรุป"], internet=False),
    # ช่วงที่ 5 · ส่งต่อและติดตาม
    box("s11", "11", "11 ส่งแฟ้มให้คนเขียนและผู้ตรวจ", 0, 4 * Y, [F], ["รับแฟ้ม", "ย้อนตรวจไม่ได้", "ข้อสรุปเปลี่ยน"]),
    box("s12", "12", "12 ติดตามเมื่อข้อมูลเปลี่ยน", X, 4 * Y, [F], ["พบเหตุเปิดตรวจ", "จบรอบงาน"]),
    # ทางพัก
    box("sp", "13", "พักเรื่องหรือพักข้ออ้าง", 3 * X + 80, int(1.5 * Y), [F], ["บันทึกพัก", "ข้ออื่นยังใช้ได้", "มีช่องทางเข้าถึงใหม่", "ได้หลักฐานใหม่"]),
]
by_id = {n["id"]: n for n in nodes}
E = []


def pipe(a, out_name, b, in_name=F, back=False):
    """a's output port named out_name → b's input port named in_name; back = a pipe going back (hop limit)"""
    ap = next(p["id"] for p in by_id[a]["outputs"] if p["name"] == out_name)
    bp = next(p["id"] for p in by_id[b]["inputs"] if p["name"] == in_name)
    E.append({"id": f"e{len(E) + 1}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp},
              **({"maxHops": BACK_LIMIT} if back else {})})


# ช่วงที่ 1
pipe("s1", "มีร่องรอยให้ตาม", "s2")
pipe("s1", "ตามต้นทางไม่ได้", "sp")
pipe("s2", "เห็นผลต่อผู้อ่าน", "s3")
pipe("s2", "ต้องฟังกลุ่มที่ได้รับผล", "s1", "หาเบาะแสเพิ่ม", back=True)
pipe("s2", "ยังไม่เห็นประโยชน์", "sp")
pipe("s3", "ทดสอบได้", "s4")
pipe("s3", "คำถามกว้างหรือชี้นำ", "s3", back=True)
pipe("s3", "พบประเด็นใหม่", "s2", back=True)
pipe("s3", "ไม่มีช่องว่างใหม่", "sp")
# ช่วงที่ 2
pipe("s4", "ค้นจากระยะไกลได้", "s5")
pipe("s4", "ต้องใช้คนหรือหลักฐานเฉพาะ", "s9")
pipe("s4", "มีคำถามแคบกว่าที่ตรวจได้", "s3", back=True)
pipe("s4", "ไม่มีทางตรวจ", "sp")
pipe("s5", "ได้หลักฐานใหม่", "s6")
pipe("s5", "ได้ข้อมูลซ้ำต้นทาง", "s4", back=True)
pipe("s5", "หาไม่พบหรือเข้าไม่ถึง", "s9")
# ช่วงที่ 3
pipe("s6", "ตรงกรณี", "s7")
pipe("s6", "ยังตรวจเพิ่มได้", "s4", back=True)
pipe("s6", "กันหลักฐานชิ้นนี้ออก", "s9")
pipe("s7", "รู้ว่าส่วนใดใช้ได้", "s8")
pipe("s7", "ยังมีวิธีชี้ขาด", "s4", back=True)
pipe("s7", "ข้อขัดแย้งยังค้าง", "s9")
pipe("s8", "ขอบเขตชัด", "s9")
pipe("s8", "ขาดฐานที่ยังหาได้", "s4", back=True)
# ช่วงที่ 4
pipe("s9", "เขียนตามเดิม", "s10")
pipe("s9", "ลดขอบเขต", "s10")
pipe("s9", "หาเพิ่ม", "s4", back=True)
pipe("s9", "พักข้อนี้", "sp")
pipe("s10", "เข้าใจตรงกัน", "s11")
pipe("s10", "แก้บริบท", "s8", back=True)
pipe("s10", "แก้ข้อสรุป", "s9", back=True)
# ช่วงที่ 5
pipe("s11", "รับแฟ้ม", "s12")
pipe("s11", "ย้อนตรวจไม่ได้", "s6", back=True)
pipe("s11", "ข้อสรุปเปลี่ยน", "s9", back=True)
pipe("s12", "พบเหตุเปิดตรวจ", "s6", back=True)
# "จบรอบงาน" ของกล่อง 12 และ "บันทึกพัก" ของกล่องพัก ไม่ต่อท่อ = ผลงานของโรงงาน
# ทางพัก
pipe("sp", "ข้ออื่นยังใช้ได้", "s9", back=True)
pipe("sp", "มีช่องทางเข้าถึงใหม่", "s4", back=True)
pipe("sp", "ได้หลักฐานใหม่", "s6", back=True)

flow = {"schema": "anvil-flow/1", "name": NAME, "nodes": nodes, "edges": E}


def call(method, path, body=None, ok=(200,)):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


s, r = call("POST", "/api/compile", flow)
print("กล่อง", sum(1 for n in nodes if n["kind"] == "box"), "· ท่อ", len(E), "· ตรวจผัง:", "ผ่าน" if r["ok"] else "มีจุดผิด")
for i in r.get("issues", []):
    print(f"  {i['level']}: {i['message']}")
print("จุดเริ่ม:", r.get("entries"), "· ปลายทาง:", r.get("sinks"))
for n in nodes:
    print(f"  {n['label']}: AGENTS.md {len(n['executor']['agents_md']):,} ตัวอักษร")

if "--save" in sys.argv:
    q = urllib.parse.quote(NAME)
    s, p = call("GET", "/api/projects")
    if not any(x["name"] == NAME for x in p["projects"]):
        s, c = call("POST", "/api/projects", {"name": NAME})
        if s != 200:
            sys.exit(f"สร้างโปรเจกต์ไม่ได้: {c}")
        print("สร้างโปรเจกต์:", c["path"])
    s, w = call("PUT", f"/api/flows/{q}", flow)
    if s != 200:
        sys.exit(f"บันทึกไม่ได้: {w}")
    print("บันทึกลงโฟลเดอร์แล้ว:", w["path"])
