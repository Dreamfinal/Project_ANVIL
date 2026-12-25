"""เฝ้า 2 ตั้งประเด็น Dev · เรียงเลขกรุ๊ปและกล่องใหม่ (คุณTop 19 ธ.ค. 2569 "เฝ้า 2 dev จัดชื่อเรียงเลขใหม่ด้วย")
แก้แค่ชื่อ คำอธิบาย และชื่อ/หมวดของ Agent · ท่อ ตำแหน่ง การตั้งค่า สคริปต์ ไม่แตะ
  python เรียงเลข.py [--go] [--คืน --go]   ไม่ใส่ --go = ดูอย่างเดียว · --คืน = กลับเป็นชื่อเดิมจาก ของเดิม.json"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; SAVE = H / "ของเดิม.json"; CID = "claude-names"
q = urllib.parse.quote("เฝ้า 2 ตั้งประเด็น Dev", safe=""); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
G = "1 · ตั้งประเด็น"
SAME = {"t_v2_in_w2": "รับ · ข่าวคัดแล้ว v2", "t_jtbums8ca": "ส่งไป เฝ้า 3 Dev · ใบงาน v2", "t_v2w2_send_short": "ส่งไป เฝ้า 4 Dev · ชุดเขียนสั้น"}  # เกตรับส่งนอกกรุ๊ป ไม่มีเลข
NAME = {**SAME, "g_v2w2_g": G, "b_v2w2_20a": "1.1 คิดผู้อ่าน", "b_v2w2_20b": "1.2 ด่านขนาด", "b_v2w2_20c": "1.3 หัวหน้าประเมิน", "b_v2w2_21": "1.4 บก.กลุ่มผู้อ่าน",
 "b_v2w2_22": "1.5 บก.ตั้งประเด็น", "b_v2w2_24": "1.6 QC ภาษา", "b_v2w2_20d": "1.7 ทำชุดเขียนสั้น", "t_v2w2_stop": "1.8 จอด · ไม่มีทางเงิน",
 "t_v2w2_chiefpark": "1.9 หัวหน้าพัก", "t_v2w2_short": "1.10 รอเขียนสั้น", "t_v2w2_park": "1.11 พักงาน"}
TEXT = {  # คำอธิบาย: (เดิม, ใหม่) ต้องเจอครั้งเดียวพอดี
 "b_v2w2_21": [("ที่ 2.0ข ด่านขนาดเขียน", "ที่ 1.2 ด่านขนาดเขียน")],
 "b_v2w2_22": [("อ่านทุกไฟล์จาก 2.1 ", "อ่านทุกไฟล์จาก 1.4 "), ("งานที่ 2.4 QC ภาษาส่งกลับ", "งานที่ 1.6 QC ภาษาส่งกลับ")],
 "b_v2w2_24": [("ตรวจใบงานของ 2.2 ว่า", "ตรวจใบงานของ 1.5 ว่า"), ("ส่งกลับ 2.2 พร้อม", "ส่งกลับ 1.5 พร้อม"), ("ยังเจอ → 2.3 พักงาน", "ยังเจอ → 1.11 พักงาน")],
 "t_v2w2_park": [("ข่าวที่ 2.2 พักไว้", "ข่าวที่ 1.5 พักไว้"), ("และงานพังของ 2.1 / 2.2 พร้อมเหตุผล", "และงานพังของกล่อง 1.1–1.7 พร้อมเหตุผล")]}
PORT, PORT_OLD = {}, {}
AGENT = {"ag_816272648548b8cc": ("คิดผู้อ่าน", G), "ag_2fbd5d9b1ee836f5": ("ด่านขนาด", G), "ag_11baefe7cb74c60f": ("หัวหน้าประเมิน", G), "ag_7be7b365d9ac7fba": ("ทำชุดเขียนสั้น", G),
 "ag_e53c9a7ad395a5db": ("บก.กลุ่มผู้อ่าน", G), "ag_74e4274c1d3f5aaa": ("บก.ตั้งประเด็น", G), "ag_5b4a1e536b6f6c77": ("QC ภาษา", G)}
def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
who = [p.get("name") for p in r.get("people") or [] if not str(p.get("cid")).startswith("claude")]
going = call("GET", f"/api/flows/{q}/going")["runs"]
if set(NAME) != set(cur): sys.exit(f"หยุด: ของในผังไม่ตรงกับแผน {set(NAME) ^ set(cur)}")
ags = {a["id"]: a for a in call("POST", f"/api/flows/{q}/agents/full", {"ids": list(AGENT)})["agents"]}
if BACK:
    old = json.loads(SAVE.read_text(encoding="utf-8")); sets, names = old["nodes"], old["agents"]
else:
    sets, names = {}, AGENT
    for i, n in cur.items():
        d = n.get("detail") or ""
        for a, b in TEXT.get(i, []):
            if d.count(a) != 1: sys.exit(f"หยุด: {n['label']} หาข้อความนี้ไม่เจอครั้งเดียว: {a}")
            d = d.replace(a, b)
        s = {"label": NAME[i]}
        if i in TEXT: s["detail"] = d
        if n["kind"] == "group":
            for side in ("inputs", "outputs"):
                new = [{**p, "name": PORT.get(p["id"], PORT_OLD.get(p.get("name"), p.get("name")))} for p in n.get(side) or []]
                if new != (n.get(side) or []): s[side] = new
        sets[i] = s
for i, s in sets.items(): print(f"{cur[i]['label']}  →  {s['label']}")
print("Agent:", [(ags[i]["name"], v[0]) for i, v in names.items()]); print("คนในห้อง", who or "ไม่มี", "· ล็อก", r.get("locks") or "ไม่มี", "· รอบที่วิ่ง", len(going))
if not GO: sys.exit("ดูอย่างเดียว")
if who or r.get("locks"): sys.exit("ไม่ทำ: มีคนเปิดหน้านี้อยู่")
if not BACK:
    if SAVE.exists(): sys.exit("มี ของเดิม.json แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"nodes": {i: {k: cur[i].get(k) for k in s} for i, s in sets.items()}, "agents": {i: (a["name"], a.get("category") or "") for i, a in ags.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")
s = sync([{"k": "node", "id": i, "set": v} for i, v in sets.items()], r); print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
call("POST", f"/api/live/{q}/flush", {})
for i, (nm, cat) in names.items(): call("PUT", f"/api/flows/{q}/agents/{i}", {"name": nm, "category": cat, "base": ags[i]["rev"]})
call("POST", f"/api/live/{q}/flush", {})
a = call("GET", f"/api/flows/{q}"); an = {n["id"]: n for n in a["nodes"]}
def bare(n, i): return {k: ({x: y for x, y in v.items() if x != "agent"} if k == "executor" and isinstance(v, dict) else v) for k, v in n.items() if k not in sets[i]}
print("ชื่อตรงแผน:", all(an[i].get(k) == v for i, s in sets.items() for k, v in s.items()), "· อย่างอื่นเหมือนเดิม:", all(bare(an[i], i) == bare(cur[i], i) for i in cur),
      "· ท่อเหมือนเดิม:", sorted(a["edges"], key=lambda e: e["id"]) == sorted(doc["edges"], key=lambda e: e["id"]))
now = {x["id"]: x for x in call("POST", f"/api/flows/{q}/agents/full", {"ids": list(AGENT)})["agents"]}
print("Agent ตั้งค่าเหมือนเดิม:", all(now[i]["def"] == ags[i]["def"] for i in now), [x["name"] for x in now.values()]); print("ตรวจผัง", call("GET", f"/api/flows/{q}/check")["counts"])
rest = [(n["label"], m) for n in a["nodes"] for m in re.findall(r"(?<![\d.])2\.[0-4][กขคง]?(?![\d.])", (n.get("detail") or "") + json.dumps([n.get("inputs"), n.get("outputs")], ensure_ascii=False))]
print("เลขเก่าที่ยังเหลือในคำอธิบาย:", rest)
