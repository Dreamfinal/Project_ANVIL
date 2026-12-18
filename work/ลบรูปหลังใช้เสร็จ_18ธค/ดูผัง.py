"""ดูอย่างเดียว: กล่องและที่ตั้งลบรูป ของเฝ้า 5 Dev จากห้องแก้ร่วมตอนนี้"""
import json, time, urllib.parse, urllib.request
Q = urllib.parse.quote("เฝ้า 5 รูป-แปล Dev")
b = json.dumps({"cid": "claude-pictures", "ops": [], "selected": [], "want": []}).encode()
r = json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:8790/api/live/{Q}/sync", data=b, headers={"Content-Type": "application/json"}), timeout=60).read())
N = {n["id"]: n for n in r["doc"]["nodes"]}
print(time.strftime("%H:%M:%S"), "rev", r["rev"], "คน", [(p["name"], p["cid"][:14]) for p in r.get("people", [])], "ล็อก", r.get("locks"))
for n in sorted(N.values(), key=lambda n: n["label"]):
    if n.get("kind") == "box" and (n["label"][:2] in ("2.", "4.") or n.get("picture_hours")):
        g = N.get(n.get("parent") or "", {}).get("label", "-"); s = [x["name"] for x in ((n.get("executor") or {}).get("scripts") or []) if isinstance(x, dict)]
        print(f"  {n['id']} | {n['label']} | {(n.get('executor') or {}).get('type')} | กรุ๊ป {g[:40]} | ออก {[o['name'] for o in n['outputs']]} | {s[:2]} | ลบรูป {n.get('picture_hours')}")
