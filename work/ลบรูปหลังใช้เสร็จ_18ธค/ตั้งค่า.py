"""ตั้ง 🖼 ลบรูปหลัง 24 ชม. ที่กล่องดาวน์โหลดรูปอ้างอิง (2.3*) และนักทำรูป (2.4*) ของเฝ้า 5 (คุณTop 18 ธ.ค. 2569 "v2 และ dev")
python ตั้งค่า.py v2|Dev = ดูอย่างเดียว · --go = ทำจริง · --คืน --go = เอาค่าออก (เก็บรูปไว้ตามเดิม)
ค่ามีผลกับรอบที่รันหลังจากนี้ (Server อ่านจากรุ่นล่าสุดที่รัน) · ทำผ่านห้องแก้ร่วม ไม่ต้องดีดใครออก"""
import json, sys, urllib.error, urllib.parse, urllib.request
API = "http://127.0.0.1:8790"; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุดโรงงาน: v2 หรือ Dev")
NAME = f"เฝ้า 5 รูป-แปล {SET}"; Q = urllib.parse.quote(NAME); HOURS = 24; CID = "claude-pictures"


def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                               headers={"Content-Type": "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:800]}")


def room(ops=(), r=None):
    return call("POST", f"/api/live/{Q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [],
                                                 **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})


r = room()
print(NAME, "· คนในห้อง", [p["name"] for p in r.get("people", []) if p["cid"] != CID], "· ล็อก", r.get("locks") or "ไม่มี")
# ยึดรหัสกล่อง ไม่ยึดเลขชื่อ: 19 ธ.ค. 03:01 อีกแชตเรียงเลขชื่อใหม่ระหว่างทาง ค่าเลยไปติดผิดกล่อง
IDS = {"b_l69bj826b": "ดาวน์โหลดและตรวจภาพอ้างอิง", "b_j6nle83uz": "ดาวน์โหลดและตรวจภาพอ้างอิง", "b_05bq8826b": "นักทำรูป", "b_ceavles52": "นักทำรูป",
       **({"b_zwzhitzvs": "ดาวน์โหลดและตรวจภาพอ้างอิง", "b_xnppipk0c": "นักทำรูป"} if SET == "Dev" else {})}
by = {n["id"]: n for n in r["doc"]["nodes"]}
wrong = [i for i, w in IDS.items() if w not in (by.get(i) or {}).get("label", "")]
if wrong: sys.exit(f"ไม่ทำ: กล่องเหล่านี้ไม่มีหรือไม่ใช่กล่องที่คาด {wrong}")
extra = [n for n in r["doc"]["nodes"] if n.get("kind") == "box" and n.get("picture_hours") and n["id"] not in IDS]
boxes = [by[i] for i in IDS]
for n in boxes:
    print(f"  {n['label']}: ตอนนี้ {n.get('picture_hours') or 'เก็บไว้'} → {'เก็บไว้' if BACK else f'{HOURS} ชม.'}")
for n in extra: print(f"  {n['label']}: มีค่าทั้งที่ไม่ใช่กล่องเป้าหมาย → เอาออก")
if any(l for l in (r.get("locks") or {}) if l in {n["id"] for n in boxes}):
    sys.exit("ไม่ทำ: มีคนเปิดตั้งค่ากล่องเหล่านี้อยู่")
if not GO:
    sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
r2 = room([{"k": "node", "id": n["id"], "set": {"picture_hours": None if BACK else HOURS}} for n in boxes]
          + [{"k": "node", "id": n["id"], "set": {"picture_hours": None}} for n in extra], r)
after = {n["id"]: n.get("picture_hours") for n in room()["doc"]["nodes"]}
bad = [n["label"] for n in boxes if after.get(n["id"]) != (None if BACK else HOURS)] + [n["label"] for n in extra if after.get(n["id"])]
print("ไม่ติด:", bad) if bad else print("ตั้งแล้ว", len(boxes), "กล่อง")
c = call("GET", f"/api/flows/{Q}/check"); print("ตัวตรวจผัง", c["counts"], [i["code"] for i in c.get("issues", []) if i.get("code") == "PICTURE_HOURS"])
