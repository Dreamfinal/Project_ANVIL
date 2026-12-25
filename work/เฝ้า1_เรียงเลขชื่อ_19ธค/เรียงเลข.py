"""เฝ้า 1 เฝ้าคู่แข่ง Dev · เรียงเลขกรุ๊ปและกล่องใหม่ (คุณTop 19 ธ.ค. 2569 "กรุ๊ป 1 ตามด้วยกล่อง 1 ให้มันเรียงเลขสวยๆ")
แก้แค่ชื่อ คำอธิบาย ชื่อช่องของกรุ๊ป และชื่อ/หมวดของ Agent · ท่อ ตำแหน่ง การตั้งค่า สคริปต์ ไม่แตะ
  python เรียงเลข.py [--go] [--คืน --go]   ไม่ใส่ --go = ดูอย่างเดียว · --คืน = กลับเป็นชื่อเดิมจาก ของเดิม.json"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; SAVE = H / "ของเดิม.json"; CID = "claude-names"
q = urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง Dev", safe=""); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
G1, G2 = "1 · เฝ้าคู่แข่ง รวมทุกเว็บ", "2 · คัดข่าว"
NAME = {"b_plizpnt7z": "ดึงเทรนด์ Google", "g_all_337ha563d": G1, "g_all_ryt9_list": "อัปเดตรายชื่อ (1.1–1.2)", "g_all_ryt9_make": "ทำใบข่าว (1.3–1.6)",
 "b_all_p85y4w63d": "1.1 ดูรายชื่อข่าว", "t_all_94utiq63d": "1.2 พักงาน · อัปเดตรายชื่อ", "t_all_z4q3r263d": "1.3 จองคิว · แจกข่าว",
 "t_all_vo5weh63d": "1.4 เช็กซ้ำ · หัวข้อ", "b_all_xu84tk63d": "1.5 ทำใบข่าว", "t_all_ryt9_make_park": "1.6 พักงาน · ทำใบข่าว",
 "g_v2w1_cut": G2, "t_v2w1_valve": "2.1 วาล์ว · รับข่าวเข้าคัด", "t_v2w1_mem": "2.2 🛢 เช็กซ้ำก่อนคัด", "b_v2w1_41": "2.3 อ่านข่าว ติดป้าย",
 "b_v2w1_41b": "2.4 News Value · บก.ตัดสิน", "b_v2w1_41c": "2.5 เทียบเรื่องซ้ำ", "t_v2w1_cab": "2.6 🗂 ตู้เอกสาร",
 "t_v2_send_w1": "2.7 ส่งไป เฝ้า 2 Dev · ข่าวคัดแล้ว v2", "t_v2w1_cut": "2.8 ข่าวตกรอบ", "t_v2w1_dup": "2.9 ข่าวซ้ำ", "t_v2w1_park": "2.10 พักงาน"}
TEXT = {  # คำอธิบาย: (เดิม, ใหม่) ต้องเจอครั้งเดียวพอดี · แก้เฉพาะประโยคที่อ้างเลขหรือของที่ไม่มีแล้ว
 "g_v2w1_cut": [(" · ข่าวจาก 1.4 ยังไปตู้ของทีมตามเดิม (ท่อเดิมไม่แตะ) · วาล์วปิดไว้ก่อน", " · รับข่าวจาก 1.5 ทำใบข่าว ผ่านวาล์ว 2.1")],
 "t_v2w1_valve": [("ปิดไว้ก่อน: เปิดเมื่อจะลองสาย v2 · เปิดแล้วข่าวทุกข่าวจาก 1.4 ได้สำเนาเข้า บก.คัดข่าวด้วย สายทีมยังได้ข่าวเหมือนเดิม", "เปิด = ข่าวจาก 1.5 ทำใบข่าว เข้ามาคัดต่อ · ปิด = ข่าวไม่เข้ากรุ๊ปคัดข่าว")],
 "t_v2w1_mem": [("ไปถัง 4.5 ข่าวซ้ำ", "ไปถัง 2.9 ข่าวซ้ำ"), ("ให้ 4.1 อ่านเนื้อแล้วตัดสิน", "ให้ 2.3 อ่านเนื้อ แล้ว 2.5 ตัดสิน")],
 "b_v2w1_41": [("ให้ 4.1ค ใช้ดึงข่าวเก่า", "ให้ 2.5 ใช้ดึงข่าวเก่า")],
 "b_v2w1_41c": [("อยู่หลัง 4.1ข เห็น", "อยู่หลัง 2.4 เห็น")],
 "t_v2w1_dup": [("4.0 (ลิงก์เดียวกัน) และ 4.1 (เรื่อง", "2.2 (ลิงก์เดียวกัน) และ 2.5 (เรื่อง"), ("แล้วย้ายไป 4.1 (", "แล้วย้ายไป 2.3 (")],
 "g_all_337ha563d": [("ซ้าย 10ก อัปเดตรายชื่อ", "ซ้าย อัปเดตรายชื่อ"), ("ขวา 10ข ทำใบข่าว", "ขวา ทำใบข่าว"),
   (" · อย่ารันพร้อมกรุ๊ปรายเว็บ (1 และ 11–19) เพราะจำข่าวคนละชุด อาจหยิบข่าวเดียวกัน กรุ๊ปรายเว็บมีไว้ลองหรือซ่อมทีละเว็บ (25 เว็บที่เพิ่ม 18 ธ.ค. ไม่มีกรุ๊ปรายเว็บ อยู่ในกรุ๊ปนี้ที่เดียว)", "")],
 "g_all_ryt9_list": [("ของเกต 10.2 (", "ของเกต 1.3 (")], "g_all_ryt9_make": [("ที่เกต 10.2:", "ที่เกต 1.3:")],
 "b_all_xu84tk63d": [(" (10 เว็บเดิมชุดเดียวกับกรุ๊ปรายเว็บ · 25 เว็บที่เพิ่ม 18 ธ.ค. มาจากข้อเสนอของทีม)", "")]}
PORT = {"tp_v2w1_in": "ใบข่าวจากกรุ๊ป 1"}
PORT_OLD = {"10.4 ทำใบข่าว รวมทุกเว็บ · ข่าว": "1.5 ทำใบข่าว · ข่าว", "10.1 ดูรายชื่อข่าว รวมทุกเว็บ · รายการข่าว": "1.1 ดูรายชื่อข่าว · รายการข่าว"}
AGENT = {"ag_7c4c7d558bd94fbc": ("อ่านข่าว ติดป้าย", G2), "ag_277292536557f507": ("News Value · บก.ตัดสิน รุ่น 2.10", G2), "ag_b5f4abe6c5036c4f": ("เทียบเรื่องซ้ำ", G2),
 "ag_79bf20737f7ded1a": ("ดูรายชื่อข่าว รวมทุกเว็บ", G1), "ag_c5e06961f30d1636": ("ทำใบข่าว รวมทุกเว็บ", G1), "ag_c8e4bdac483658c8": ("ดึงเทรนด์ Google (ตัวที่ใช้อยู่)", "")}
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
rest = [(n["label"], m) for n in a["nodes"] for m in re.findall(r"(?<![\d.])(?:4\.[0-5][กขค]?|10\.[1-6]|10[กข]|1\.4)(?![\d.])", (n.get("detail") or "") + json.dumps([n.get("inputs"), n.get("outputs")], ensure_ascii=False))]
print("เลขเก่าที่ยังเหลือในคำอธิบาย:", rest)
