"""ลดเพดานกันวนของวงต้นไม้ (คุณTop 17 ธ.ค. 2569 "ลดเลย") · ท่อ "ยังโต" 300 → 20 · ท่อส่งเขียนก่อนแล้วโตต่อ 100 → 10
ต้นไม้ที่ชนเพดานออกทาง "พักงาน" ของ 5.3ฉ พร้อมเหตุผล ไม่หาย · python ลดเพดาน.py v2|Dev [--go] [--คืน]"""
import json, sys, time, urllib.error, urllib.parse, urllib.request
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุดโรงงาน: v2 หรือ Dev")
F3 = urllib.parse.quote(f"เฝ้า 3 เจาะข้อมูล {SET}")
NEW = {"e_tree_2": (300, 20), "e_tree_4": (100, 10)}
if "--คืน" in sys.argv: NEW = {k: (b, a) for k, (a, b) in NEW.items()}


def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=180).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


def room(ops=(), r=None): return call("POST", f"/api/live/{F3}/sync", {"cid": "claude-hops", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})


r = room(); E = {e["id"]: e for e in r["doc"]["edges"]}
for i, (old, new) in NEW.items():
    if E.get(i, {}).get("maxHops") != old: sys.exit(f"ไม่ทำ: ท่อ {i} ไม่ใช่ {old} (เจอ {E.get(i, {}).get('maxHops')})")
print("รอบที่กำลังรัน", len(call("GET", f"/api/flows/{F3}/going")["runs"]), "ใช้เพดานเดิมจนจบ (รอบที่เปิดแล้วใช้ผังรุ่นของตัวเอง)")
print("ก่อน", {i: E[i]["maxHops"] for i in NEW}, "· ตรวจผัง", call("GET", f"/api/flows/{F3}/check")["counts"])
if "--go" not in sys.argv: sys.exit("ดูอย่างเดียว")
s = room([{"k": "edge", "id": i, "v": {**{k: v for k, v in E[i].items() if k != "id"}, "maxHops": new}} for i, (_, new) in NEW.items()], r)
print("ห้องไม่รับ", s.get("fix") or "ไม่มี"); time.sleep(1.5); call("POST", f"/api/live/{F3}/flush", {})
call("POST", f"/api/flows/{F3}/publish", call("GET", f"/api/flows/{F3}"))
E2 = {e["id"]: e for e in room()["doc"]["edges"]}
print("หลัง", {i: E2[i].get("maxHops") for i in NEW}, "· ท่อที่ต่างอื่น", [i for i in E if i not in NEW and E[i] != E2.get(i)] or "ไม่มี", "· ตรวจผัง", call("GET", f"/api/flows/{F3}/check")["counts"])
