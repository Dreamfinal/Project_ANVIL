"""ลงกติกา 6.2 ฉบับซ่อมจุดเล็กเอง (คุณTop 17 ธ.ค. 2569 "แก้เลย") · python ติดตั้ง.py v2|Dev [--go] [--คืน]
ตรวจว่ากล่องยังเป็นรุ่นเดิมก่อนเปลี่ยน · รอบที่รันอยู่ได้กติกาใหม่ตอนงานถัดไปของกล่อง (ไฟล์กติกาอ่านจากผังรุ่นของรอบ = ดูข้อความท้าย)"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุดโรงงาน: v2 หรือ Dev")
F3 = urllib.parse.quote(f"เฝ้า 3 เจาะข้อมูล {SET}"); BOX = "b_v2w3_62"; NAME = "บก.คัดหลักฐาน.rules.py"
old, new = (H / "เดิม" / NAME).read_bytes(), (H / "ใหม่" / NAME).read_bytes()
if BACK: old, new = new, old
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                               headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=180).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


x = call("GET", f"/api/flows/{F3}/boxes/{BOX}"); now = x["places"]["form_rules"]
print(SET, x["label"], "รุ่นที่ลงอยู่", now["sha256"][:12], "· ล็อก", x["locked_by"] or "ไม่มี")
if x["locked_by"] or now["sha256"] != sha(old): sys.exit("ไม่ทำ: มีคนเปิดกล่องอยู่ หรือไม่ใช่รุ่นที่คาด")
call("PUT", f"/api/tool/blobs/{sha(new)}", raw=new)
req = {"base": {BOX: x["base"]}, "changes": [{"do": "set_files", "box": BOX, "files": {"form_rules": {"name": NAME, "sha256": sha(new)}}}]}
t = call("POST", f"/api/flows/{F3}/changes/try", req)
if t["new_errors"]: sys.exit(f"ไม่ทำ: {t['new_errors']}")
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
c = call("POST", f"/api/flows/{F3}/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": [BOX] if BACK else [],
                                               "why": "6.2 ซ่อมจุดเล็กเอง ไม่ทิ้งทั้งคำตอบ (คุณTop 17 ธ.ค.)"})
print("ลงแล้ว", {k: c[k] for k in c if k in ("version_id", "said", "ok")} or c)
y = call("GET", f"/api/flows/{F3}/boxes/{BOX}")["places"]["form_rules"]["sha256"]
print("ตรวจ: กล่องใช้รุ่น", y[:12], "ตรงฉบับใหม่" if y == sha(new) else "ไม่ตรง!", "· ตรวจผัง", call("GET", f"/api/flows/{F3}/check")["counts"])
