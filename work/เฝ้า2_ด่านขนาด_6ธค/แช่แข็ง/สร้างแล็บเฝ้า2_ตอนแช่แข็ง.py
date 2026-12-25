"""ขั้น 2 (คุณTop 6 ธ.ค. 2569 "จอดได้ เริ่มสร้าง"): ลงกล่องคิดผู้อ่าน + ด่านขนาด ในโรงงานแล็บ "แล็บไม้บรรทัด เฝ้า 2"

- กล่องใหม่ในกรุ๊ป "2 · ตั้งประเด็น v3": 2.0ก คิดผู้อ่าน → 2.0ข ด่านขนาด → 2.1 (เดิม) · ทางจอดทั้งสองกล่อง → 📥 2.0 จอด (ช่องออกปิด)
- 2.1 กับ 2.2 ขึ้นรุ่นใหม่ (อ่านผู้อ่านหลักจาก _ผู้อ่าน-<รหัส>.json แทน _คัดข่าว) · Agent ในคลังของแล็บเท่านั้น
- Note "ทะเบียนผู้อ่าน" ในแล็บ (ตารางจาก work/เฝ้า123_วางทฤษฎี_5ธค/ทะเบียนผู้อ่าน_ร่าง1.md) ติดกับ 2.0ก แบบให้โปรแกรมอ่าน
- ไม่แตะโรงงานจริง · ส่งต่อได้แค่ "แล็บไม้บรรทัด เฝ้า 3" · รันซ้ำได้ (กล่องที่มีแล้วอัปเดต Agent ขึ้นรุ่นใหม่)

8 ธ.ค. (คุณTop "อนุมัติ เริ่มเลย" · แผนลงผังหัวหน้า.md): เพิ่ม 2.0ค หัวหน้าประเมิน ระหว่าง 2.0ข กับ 2.1
- ทาง: ไปเจาะ → 2.1 · เขียนสั้น → 📥 2.0ค รอเขียนสั้น · หัวหน้าพัก → 📥 2.0ค หัวหน้าพัก (ช่องออกปิดทั้งสอง) · พักงาน → 📥 พักงานเดิม
- ครั้งแรกที่ลง สำรองผังแล็บไว้ที่ สำรอง/ก่อนรอบหัวหน้า/ผังแล็บ.json · --คืน = ใส่ผังนั้นคืน (เอา 2.0ค และที่พักสองที่ออก)
  แล้วถ้าจะเอาคู่มือ/กติกาเดิมคืนด้วย คัดไฟล์จาก สำรอง/ก่อนรอบหัวหน้า/ กลับมาที่ ใหม่/ แล้วรันสคริปต์ฉบับในสำรองด้วย --go

8 ธ.ค. รอบปิด (คุณTop "Ok"): 2.0ค ขึ้นรุ่น 3 (นักสืบเห็นตัวเลข M จากด่านขนาด + หุ้นตัวเดียวที่ผู้อ่านถือ) · ผังไม่เปลี่ยน
  รุ่น 2 ของกล่อง 2.0ค อยู่ที่ สำรอง/ก่อนรุ่น3/ (คัดกลับมาที่ ใหม่/ แล้ว --go = คืนรุ่น 2)

python สร้างแล็บเฝ้า2.py (ดูอย่างเดียว) · --go · --คืน · --ปลดแช่แข็ง (คุณTop สั่งเท่านั้น)
"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
NEW = H / "ใหม่"
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 2"
NEXT_LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ"}
GO = "--go" in sys.argv
G, B21, B22, PARK = "g_v2w2_g", "b_v2w2_21", "b_v2w2_22", "t_v2w2_park"
BA, BB, STOP = "b_v2w2_20a", "b_v2w2_20b", "t_v2w2_stop"
BC, SHORT, CPARK = "b_v2w2_20c", "t_v2w2_short", "t_v2w2_chiefpark"
SNAP = H / "สำรอง" / "ก่อนรอบหัวหน้า" / "ผังแล็บ.json"
SHIFT_C = 380  # เลื่อน 2.1 2.2 2.4 และของทางขวาไปอีก ให้มีที่วาง 2.0ค
NOTE_NAME = "ทะเบียนผู้อ่าน"
SHIFT = 780  # เลื่อนกล่องเดิมไปทางขวา ให้มีที่วางสองกล่องใหม่
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:400]}")


def box_files(folder: str) -> tuple[dict, str]:
    d = NEW / folder
    schema, rules = next(d.glob("*.schema.json")), next(d.glob("*.rules.py"))
    blobs = {p.name: p.read_bytes() for p in (schema, rules)}
    ref = {"schema": {"name": schema.name, "sha256": sha(blobs[schema.name]), "size": len(blobs[schema.name])},
           "rules": {"name": rules.name, "sha256": sha(blobs[rules.name]), "size": len(blobs[rules.name])}}
    return {"blobs": blobs, "form": ref}, (d / "AGENTS.md").read_text(encoding="utf-8")


BOXES = {BA: ("2.0ก คิดผู้อ่าน", "2.0ก คิดผู้อ่าน (แล็บ)"), BB: ("2.0ข ด่านขนาด", "2.0ข ด่านขนาด (แล็บ)"),
         BC: ("2.0ค หัวหน้าประเมิน", "2.0ค หัวหน้าประเมิน (แล็บ)"),
         B21: ("2.1 บก.กลุ่มผู้อ่าน", None), B22: ("2.2 บก.ตั้งประเด็น", None)}
files = {k: box_files(f) for k, (f, _) in BOXES.items()}
FROZEN = H / "แช่แข็ง" / "รหัสไฟล์.json"  # แช่แข็งเฝ้า 2 (แบบเฝ้า 1 แช่แข็ง_v2.7) · มีไฟล์นี้ = ไฟล์กล่องใน ใหม่/ ห้ามเปลี่ยน
if FROZEN.exists() and "--ปลดแช่แข็ง" not in sys.argv:
    fz = json.loads(FROZEN.read_text(encoding="utf-8"))
    moved_files = [k for k, v in fz["ไฟล์กล่อง"].items() if not (NEW / k).exists() or sha((NEW / k).read_bytes()) != v]
    if moved_files:
        sys.exit(f"เฝ้า 2 แช่แข็งรุ่น {fz['รุ่น']} แล้ว แต่ไฟล์เหล่านี้ใน ใหม่/ ไม่ตรงรุ่นแช่แข็ง: " + ", ".join(moved_files)
                 + " · คืนไฟล์จาก แช่แข็ง/ หรือใส่ --ปลดแช่แข็ง ถ้าคุณTop สั่งให้แก้เฝ้า 2")
    print(f"ไฟล์กล่องตรงรุ่นแช่แข็ง {fz['รุ่น']} ทุกไฟล์")
d = call("GET", f"/api/flows/{q(LAB)}")
if "--คืน" in sys.argv:
    assert SNAP.exists(), SNAP
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    print("ใส่ผังแล็บคืนจาก", SNAP.name, "·", len(snap["nodes"]), "กล่อง/เกต ·", len(snap["edges"]), "ท่อ")
    if GO:
        call("PUT", f"/api/flows/{q(LAB)}", snap)
        print("คืนแล้ว")
    sys.exit(0 if GO else "ดูอย่างเดียว (ใส่ --go --คืน)")
N = {n["id"]: n for n in d["nodes"]}
assert G in N and B21 in N and B22 in N, "ผังแล็บไม่มีกรุ๊ป 2 หรือกล่อง 2.1 / 2.2"
for k, (f, _) in BOXES.items():
    print(f, {n: v["sha256"][:10] for n, v in files[k][0]["form"].items()}, "· คู่มือ", len(files[k][1]), "ตัวอักษร",
          "· มีในผังแล้ว" if k in N else "· ใหม่")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
if BC not in N and not SNAP.exists():
    SNAP.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("สำรองผังแล็บก่อนลง 2.0ค:", SNAP)

# ---- Note ทะเบียนผู้อ่าน -----------------------------------------------------------------------------------------
reg = (H.parent / "เฝ้า123_วางทฤษฎี_5ธค" / "ทะเบียนผู้อ่าน_ร่าง1.md").read_text(encoding="utf-8")
notes = {n["name"]: n for n in call("GET", f"/api/flows/{q(LAB)}/notes")["notes"]}
if NOTE_NAME in notes:
    call("PUT", f"/api/flows/{q(LAB)}/notes/{notes[NOTE_NAME]['id']}", {"text": reg})
    note_id = notes[NOTE_NAME]["id"]
else:
    r = call("POST", f"/api/flows/{q(LAB)}/notes", {"name": NOTE_NAME, "text": reg})
    note_id = (r.get("note") or r)["id"]
print("Note", NOTE_NAME, note_id)

# ---- Agent ในคลังของแล็บ ----------------------------------------------------------------------------------------
lib = {a["name"]: a for a in call("GET", f"/api/flows/{q(LAB)}/agents")["agents"]}
agents = {}
for k, (f, name) in BOXES.items():
    fx, md = files[k]
    for n, b in fx["blobs"].items():
        call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    adef = {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False, "form": fx["form"]}
    old_id = ((N.get(k) or {}).get("executor") or {}).get("agent", {}).get("id")
    if name is None:  # 2.1 · 2.2: Agent เดิมของกล่องในคลังแล็บ ขึ้นรุ่นใหม่
        cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [old_id]})["agents"][0]
        base = {k2: v for k2, v in cur["def"].items() if k2 not in ("agents_md", "form")}
        ag = call("PUT", f"/api/flows/{q(LAB)}/agents/{cur['id']}", {"def": {**base, **adef}, "base": cur["rev"]})
    elif name in lib:
        cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [lib[name]["id"]]})["agents"][0]
        ag = call("PUT", f"/api/flows/{q(LAB)}/agents/{cur['id']}", {"def": adef, "base": cur["rev"]})
    else:
        cat = next((a.get("category") or "" for a in lib.values() if a["id"] == N[B21]["executor"]["agent"]["id"]), "")
        ag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": name, "category": cat, "total": 1, "def": adef})
    ag = ag.get("agent", ag)
    agents[k] = (adef, {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]})
    print("Agent", f, ag["id"], ag["rev"][:10])

# ---- ผัง --------------------------------------------------------------------------------------------------------
if BA not in N:  # ครั้งแรก: เลื่อนกล่องเดิมไปทางขวา ขยายกรุ๊ป
    for n in d["nodes"]:
        if n.get("parent") == G:
            n["x"] += SHIFT
    N[G]["w"] += SHIFT
    d["nodes"] += [
        {"id": BA, "kind": "box", "parent": G, "label": "2.0ก คิดผู้อ่าน", "x": 60, "y": 99, "trigger": "each", "concurrency": None, "requires": [],
         "inputs": [{"id": "p_20a_in", "name": "ข่าวคัดแล้ว", "required": True}],
         "outputs": [{"id": "p_20a_ok", "name": "กลุ่มผู้อ่าน"}, {"id": "p_20a_stop", "name": "จอด"}, {"id": "p_20a_park", "name": "พักงาน"}],
         "on_fail": "p_20a_park"},
        {"id": BB, "kind": "box", "parent": G, "label": "2.0ข ด่านขนาด", "x": 440, "y": 99, "trigger": "each", "concurrency": None, "requires": [],
         "inputs": [{"id": "p_20b_in", "name": "กลุ่มผู้อ่าน", "required": True}],
         "outputs": [{"id": "p_20b_ok", "name": "ผ่าน"}, {"id": "p_20b_stop", "name": "จอด"}, {"id": "p_20b_park", "name": "พักงาน"}],
         "on_fail": "p_20b_park"},
        {"id": STOP, "kind": "gate", "parent": G, "label": "2.0 จอด · ไม่มีทางเงิน", "x": 440, "y": 362,
         "detail": "ข่าวที่ไม่เหลือกลุ่มผู้อ่านไหนที่เงินขยับพอ (คุณTop 6 ธ.ค. \"จอดได้\") พร้อมใบด่านขนาดบอกเหตุผลทีละกลุ่ม · ช่องออกปิด ปล่อยต่อเองได้",
         "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store", "color": "#3d3b36", "open": False}}]
    N = {n["id"]: n for n in d["nodes"]}
if BC not in N:  # 8 ธ.ค.: ลง 2.0ค หัวหน้าประเมิน ต่อจาก 2.0ข · เลื่อนของที่อยู่ทางขวาของ 2.0ข ออกไป
    for n in d["nodes"]:
        if n.get("parent") == G and n["x"] > N[BB]["x"] + 100:
            n["x"] += SHIFT_C
    N["t_v2_send_w2"]["x"] += SHIFT_C  # เกตส่งอยู่นอกกรุ๊ป ทางขวา · เลื่อนตามให้ผังเหมือนเดิม
    N[G]["w"] += SHIFT_C
    xc = N[BB]["x"] + SHIFT_C
    d["nodes"] += [
        {"id": BC, "kind": "box", "parent": G, "label": "2.0ค หัวหน้าประเมิน", "x": xc, "y": 99, "trigger": "each", "concurrency": None,
         "requires": [], "inputs": [{"id": "p_20c_in", "name": "ผ่านด่านขนาด", "required": True}],
         "outputs": [{"id": "p_20c_dig", "name": "ไปเจาะ"}, {"id": "p_20c_short", "name": "เขียนสั้น"},
                     {"id": "p_20c_stop", "name": "หัวหน้าพัก"}, {"id": "p_20c_park", "name": "พักงาน"}],
         "on_fail": "p_20c_park"},
        {"id": SHORT, "kind": "gate", "parent": G, "label": "2.0ค รอเขียนสั้น", "x": xc, "y": 362,
         "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store", "color": "#3d3b36", "open": False}},
        {"id": CPARK, "kind": "gate", "parent": G, "label": "2.0ค หัวหน้าพัก", "x": xc, "y": 520,
         "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store", "color": "#3d3b36", "open": False}}]
    N = {n["id"]: n for n in d["nodes"]}
N[BC]["detail"] = ("หัวหน้าประเมินก่อนสั่งเจาะ · AI ตอบ 3 เสียงในแบบฟอร์มเดียว ไม่ตัดสิน (นักสืบ: ตัวเลขเงินของผู้อ่านคืออะไร เป็นเงินของใคร อยู่ที่ไหน "
                   "· คนดูนาฬิกา: ต้องรอไหม ข่าวบอกวันที่ไหม · นักเขียน: ข่าวตอบ เกิดอะไร ทำไม ใครได้ใครเสีย เองได้ไหม) · โปรแกรมเช็กคำยก "
                   "แล้วเลือกทางด้วยตารางตายตัว: เจอเงินของผู้อ่าน = ไปเจาะ · ชนิดที่นโยบายเก็บแต่ไม่มีตัวเลข = เขียนสั้น · ที่เหลือ = หัวหน้าพัก "
                   "· AI คิดอย่างเดียว ไม่ออกเน็ต")
N[SHORT]["detail"] = ("ข่าวชนิดที่นโยบายสั่งเก็บ (กฎตลาดหุ้นไทย · บริษัทเทคระดับโลก) ที่ยังไม่มีตัวเลขเงินของผู้อ่านให้เจาะ แต่ข่าวตอบเองได้ ≥ 2 ใน 3 ข้อ "
                      "· รอจนมีทางส่งไปนักเขียนเฝ้า 4 (คุณTop 8 ธ.ค.) · ช่องออกปิด")
N[CPARK]["detail"] = ("ข่าวที่หัวหน้าประเมินว่ายังไม่มีตัวเลขเงินของผู้อ่านให้ถาม พร้อมใบหัวหน้าบอกเหตุผล และวันที่ที่ข่าวบอกว่าจะรู้ผล (ถ้ามี) "
                      "· ไม่ลบ คุณTop ปล่อยต่อเองได้ (คุณTop 8 ธ.ค.) · ช่องออกปิด")
N[BA]["detail"] = ("AI คิดกลุ่มคนไทยที่เงินในกระเป๋าขยับเพราะข่าวนี้ ≤ 6 กลุ่ม (เส้นกระเป๋า ทิศ ทางเงิน ≤ 2 ทอด ยกคำ) โดยมี Note ทะเบียนผู้อ่าน "
                   "เป็นเมนูช่วยคิด · โปรแกรมตัดกลุ่มที่คำยกไม่อยู่ในข่าวหรือกว้างลอยๆ · ไม่มีกลุ่มเหลือ = จอด · AI คิดอย่างเดียว ไม่ออกเน็ต")
N[BB]["detail"] = ("AI ตอบคำถามปิดทีละกลุ่ม (ชนิด · ตัวเลข · % · ช่วงเวลา · เกิดแล้วไหม · ผู้มีอำนาจตัดสินใจทำแล้วไหม · ใหม่ไหม) ไม่ตัดสิน "
                   "· กลุ่มเดียวตอบได้หลายแถว (ตัวเลขเกิดแล้ว + ตัวเลขคาด) โปรแกรมเลือกแถว · โปรแกรมเก็บ/ตัดด้วยเส้น 2% "
                   "(คาดการณ์หรือข้อเสนอ · ตัดสินใจแล้วแต่ไม่บอกขนาด · เรื่องเก่า · ราคาตลาดไม่ถึงเส้น = ตัด) "
                   "· กลุ่มแรกที่ผ่าน = ผู้อ่านหลัก (_ผู้อ่าน-<รหัส>.json) · ไม่เหลือ = จอด")
N[B21]["detail"] = ("อ่านเนื้อข่าวที่เฝ้า 1 คัดมาให้ (ไม่เปิดลิงก์) ผู้อ่านหลักและทางเงินมาจาก _ผู้อ่าน-<รหัส>.json ที่ 2.0ข ด่านขนาดเขียน "
                    "แล้วตอบว่าข่าวนี้สำคัญกับผู้อ่านอย่างไร ใครได้ใครเสีย และผู้อ่านจะอยากรู้อะไรต่อสี่ข้อ · กติกาคัดลอกไฟล์ขาเข้าทุกไฟล์ตรงทุกไบต์")
N[G]["detail"] = ("รับข่าวที่เฝ้า 1 คัดแล้ว คิดกลุ่มผู้อ่านที่เงินขยับ ผ่านด่านขนาด หัวหน้าประเมินว่ามีตัวเลขเงินของผู้อ่านให้เจาะไหม ตั้งคำถามลำต้นสี่ข้อ "
                  "เลือกหมวดเจาะ แล้วส่งใบงานทางเดียวไปเฝ้า 3")
for k in BOXES:
    adef, ref = agents[k]
    N[k]["executor"] = {**adef, "agent": ref}
N[BA]["notes"] = [{"id": note_id, "mode": "code"}]
gin = "p_v2w2_gin"
d["edges"] = [e for e in d["edges"] if not (e["from"]["node"] == G and e["from"]["port"] == gin) and e["from"]["node"] not in (BA, BB, BC)]
d["edges"] += [{"id": f"e_s2_{i}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}} for i, (a, ap, b, bp) in enumerate([
    (G, gin, BA, "p_20a_in"), (BA, "p_20a_ok", BB, "p_20b_in"), (BA, "p_20a_stop", STOP, "in"), (BA, "p_20a_park", PARK, "in"),
    (BB, "p_20b_ok", BC, "p_20c_in"), (BB, "p_20b_stop", STOP, "in"), (BB, "p_20b_park", PARK, "in"),
    (BC, "p_20c_dig", B21, "p_v2w2_21in"), (BC, "p_20c_short", SHORT, "in"), (BC, "p_20c_stop", CPARK, "in"), (BC, "p_20c_park", PARK, "in")])]
d["name"] = LAB
call("PUT", f"/api/flows/{q(LAB)}", d)

d = call("GET", f"/api/flows/{q(LAB)}")
sends = [((n.get("gate") or {}).get("factory"), n["label"]) for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"]
bad = [s for s in sends if s[0] in REAL]
print(LAB, len(d["nodes"]), "กล่อง/เกต ·", len(d["edges"]), "ท่อ · ส่งไป:", sends, "· ไปโรงงานจริง:", bad or "ไม่มี")
sys.path.insert(0, str(H.parents[1] / "server"))
from anvil.compile import compile_flow  # noqa: E402
r = compile_flow(d)
iss = getattr(r, "issues", None) or (r.get("issues") if isinstance(r, dict) else r) or []
print("ตรวจผัง", [(i.get("level"), i.get("message", "")[:120]) if isinstance(i, dict) else str(i)[:120] for i in iss])
if bad:
    sys.exit("หยุด: มีทางไปโรงงานจริง")
