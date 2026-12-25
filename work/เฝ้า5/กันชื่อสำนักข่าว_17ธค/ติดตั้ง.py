"""4.3 ประกอบ ของเฝ้า 5: w5_desk.py รุ่นตัดแหล่งที่เป็นสำนักข่าว · python ติดตั้ง.py v2|Dev [--go] [--คืน]"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv; SET = next((a for a in sys.argv if a in ("v2", "Dev")), None) or sys.exit("บอกชุด: v2 หรือ Dev")
sha = lambda b: hashlib.sha256(b).hexdigest(); F = "/api/flows/" + urllib.parse.quote(f"เฝ้า 5 รูป-แปล {SET}"); B = "b_74ltn289e"  # noqa: E731,E702


def call(m, p, b=None, raw=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=300).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


old, new = (H / "เดิม/w5_desk_1.py").read_bytes(), (H / "w5_desk.py").read_bytes()
if BACK: old, new = new, old
x = call("GET", f"{F}/boxes/{B}"); s = x["places"]["scripts"]; now = next(f["sha256"] for f in s if f["name"] == "w5_desk.py")
if x["locked_by"] or now != sha(old): sys.exit(f"ไม่ทำ: {x['label']} มีคนเปิดอยู่หรือไม่ใช่รุ่นที่คาด ({now[:10]})")
call("PUT", f"/api/tool/blobs/{sha(new)}", raw=new)
req = {"base": {B: x["base"]}, "changes": [{"do": "set_files", "box": B, "files": {"scripts": [{"name": f["name"], "sha256": sha(new) if f["name"] == "w5_desk.py" else f["sha256"]} for f in s]}}]}
t = call("POST", F + "/changes/try", req); print(x["label"], SET, "· ข้อผิดใหม่", t["new_errors"])
if t["new_errors"] or not GO: sys.exit("ดูอย่างเดียว" if not t["new_errors"] else "ไม่ทำ")
call("POST", F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": [B] if BACK else [], "why": "ตัดแหล่งอ้างอิงที่เป็นสำนักข่าวก่อนขึ้นเว็บ (คุณTop 17 ธ.ค.)"})
time.sleep(1.5); call("POST", f"/api/live/{F.rsplit('/', 1)[1]}/flush", {}); print("ลงแล้ว · ตรวจผัง", call("GET", F + "/check")["counts"])
