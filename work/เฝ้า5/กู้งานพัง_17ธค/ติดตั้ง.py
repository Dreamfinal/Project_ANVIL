"""1.1 บก.แปล เฝ้า 5: w5_desk.py ที่เลือกหมวดเองเมื่อหมวดย่อยอยู่ใต้หมวดเดียว · python ติดตั้ง.py v2|Dev [--go] [--คืน]"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุด: v2 หรือ Dev")
F = "/api/flows/" + urllib.parse.quote(f"เฝ้า 5 รูป-แปล {SET}"); B = "b_fnssc089e"; sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
old, new = (H / "เดิม/dfda9f36_w5_desk.py").read_bytes(), (H / "ใหม่/w5_desk.py").read_bytes()
if BACK: old, new = new, old


def call(m, p, b=None, raw=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=300).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


x = call("GET", f"{F}/boxes/{B}"); now = x["places"]["form_rules"]
if x["locked_by"] or now["sha256"] != sha(old): sys.exit(f"ไม่ทำ: {x['label']} มีคนเปิดอยู่หรือไม่ใช่รุ่นที่คาด ({now['sha256'][:10]})")
call("PUT", f"/api/tool/blobs/{sha(new)}", raw=new)
req = {"base": {B: x["base"]}, "changes": [{"do": "set_files", "box": B, "files": {"form_rules": {"name": "w5_desk.py", "sha256": sha(new)}}}]}
t = call("POST", F + "/changes/try", req); print(x["label"], SET, "· ข้อผิดใหม่", t["new_errors"])
if t["new_errors"] or not GO: sys.exit("ดูอย่างเดียว" if not t["new_errors"] else "ไม่ทำ")
call("POST", F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": [B] if BACK else [], "why": "1.1 เลือกหมวดเองเมื่อหมวดย่อยอยู่ใต้หมวดเดียว (คุณTop 17 ธ.ค.)"})
v = call("POST", F + "/publish", call("GET", F))["version_id"]
print("ลงแล้ว · รุ่น", v, "· กล่องใช้", call("GET", f"{F}/boxes/{B}")["places"]["form_rules"]["sha256"][:8], "· ตรวจผัง", call("GET", F + "/check")["counts"])
