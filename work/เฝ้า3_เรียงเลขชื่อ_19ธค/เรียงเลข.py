"""เฝ้า 3 เจาะข้อมูล Dev · เรียงเลขกรุ๊ปและกล่องใหม่ (คุณTop 19 ธ.ค. 2569 "เฝ้า 3 dev จัดชื่อเรียงเลขใหม่ด้วย")
แก้แค่ชื่อ คำอธิบาย และชื่อ/หมวดของ Agent · ท่อ ตำแหน่ง การตั้งค่า สคริปต์ ไม่แตะ
  python เรียงเลข.py [--go] [--คืน --go]   ไม่ใส่ --go = ดูอย่างเดียว · --คืน = กลับเป็นชื่อเดิมจาก ของเดิม.json"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; SAVE = H / "ของเดิม.json"; CID = "claude-names"
q = urllib.parse.quote("เฝ้า 3 เจาะข้อมูล Dev", safe=""); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
G = {1: "1 · เช็กข่าวซ้ำก่อนเจาะ", 2: "2 · ลำต้น · นักเจาะ 11 หมวด", 3: "3 · แก่นข่าว", 4: "4 · กิ่ง", 5: "5 · ตรวจตัวเลขและหลักฐาน"}
CAT = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment", "geopolitics", "people"]
ROWS = {  # กรุ๊ป: (รหัสกรุ๊ป, [(รหัสกล่อง, ชื่อ)] เรียงตามทางเดินของงาน ที่พักของอยู่ท้าย)
 1: ("g_w3dup", [("b_w3dup_label", "ติดป้ายหัวข้อข่าว"), ("t_w3dup_mem", "🛢 จำหัวข้อข่าวที่เข้าเจาะ"), ("b_w3dup_ai", "เทียบข่าวซ้ำ"), ("t_w3dup_dup", "ข่าวซ้ำ · ไม่เจาะ"), ("t_w3dup_park", "พักงาน · เช็กข่าวซ้ำ")]),
 2: ("g_v2w3_trunk", [("t_v2w3_cat", "⑂ แยกหมวด"), *[("b_v2w3_dig_" + c, "นักค้น · " + c) for c in CAT], ("b_v2w3_quote", "คนยกคำ"), ("b_v2w3_write", "คนเขียนลำต้น"), ("t_v2w3_unconf", "จอด · ยืนยันไม่ได้"), ("t_v2w3_hold3", "พักงาน · ลำต้น")]),
 3: ("g_v2w3_core", [("b_v2w3_41", "นักข่าวบอกแก่นข่าว"), ("b_v2w3_42", "ผิดจากที่คาดไหม"), ("b_v2w3_43", "บก.ชั่งน้ำหนักแก่นข่าว"), ("t_v2w3_hold4", "พักงาน · แก่นข่าว")]),
 4: ("g_v2w3_branch", [("b_v2w3_51", "แตกกิ่ง"), ("b_v2w3_52", "ตัดแต่งกิ่ง"), ("t_v2w3_docway", "⑂ มีกิ่งค้นเอกสารไหม"), ("b_v2w3_53", "นักเจาะกิ่ง"), ("b_v2w3_53k", "ซ่อมรายข้อ"), ("b_v2w3_53cut", "ตัดกิ่งอ่อน"), ("b_v2w3_53grow", "แตกกิ่งในกิ่ง"),
   ("b_v2w3_53pick", "คัดคำถาม"), ("b_v2w3_53end", "ปิดต้นไม้"), ("t_v2w3_priceway", "⑂ มีกิ่งวัดราคาไหม"), ("b_v2w3_54", "เลือกหุ้นก่อนดูราคา"), ("b_v2w3_55", "ดึงราคาจริง"), ("b_v2w3_56", "รวมผลกิ่ง"), ("t_v2w3_treedone", "ต้นไม้หยุดโตแล้ว"), ("t_v2w3_hold5", "พักงาน · กิ่ง")]),
 5: ("g_v2w3_check", [("b_v2w3_61", "ผู้ตรวจความหมาย"), ("b_v2w3_62", "บก.คัดหลักฐาน"), ("t_v2w3_hold6", "พักงาน · ตรวจ")])}
NAME = {"t_v2_in_w3": "DEV · รับ · ใบงาน v2", "t_v2_send_w3": "DEV · ส่งไป เฝ้า 4 · ผลเจาะ v2"}  # เกตรับส่งนอกกรุ๊ป ไม่มีเลข
PLAIN = {}
for g, (gid, rows) in ROWS.items():
    NAME[gid] = G[g]
    for i, (nid, nm) in enumerate(rows, 1): NAME[nid] = f"{g}.{i} {nm}"; PLAIN[nid] = (nm, G[g])
CUT = [(" (ขั้น 3.5 ก)", ""), ("ขั้น 3.5 ข ", ""), ("ขั้น 3.5 ค ", ""), ("(ขั้น 3 · 6 ธ.ค.)", "(6 ธ.ค.)")]  # เลขขั้นของแผนเก่า ไม่ใช่เลขกล่อง
NUM = re.compile(r"(?<![\d.,])([3-6]\.\d{1,2}[กขคงจฉช]?)(?![\d%])")
def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
who = [p.get("name") for p in r.get("people") or [] if not str(p.get("cid")).startswith("claude")]
going = call("GET", f"/api/flows/{q}/going")["runs"]
if set(NAME) != set(cur): sys.exit(f"หยุด: ของในผังไม่ตรงกับแผน {set(NAME) ^ set(cur)}")
OLDNUM = {m.group(1): NAME[i].split(" ")[0] for i, n in cur.items() if n["kind"] != "group" and (m := re.match(r"([3-6]\.\d{1,2}[กขคงจฉช]?) ", n["label"]))}
AGENT = {n["executor"]["agent"]["id"]: PLAIN[i] for i, n in cur.items() if n["kind"] == "box"}
ags = {a["id"]: a for a in call("POST", f"/api/flows/{q}/agents/full", {"ids": list(AGENT)})["agents"]}
if BACK:
    old = json.loads(SAVE.read_text(encoding="utf-8")); sets, names = old["nodes"], old["agents"]
else:
    sets, names = {}, AGENT
    for i, n in cur.items():
        d = n.get("detail") or ""
        for a, b in CUT: d = d.replace(a, b)
        d = NUM.sub(lambda m: OLDNUM[m.group(1)], d)  # เลขที่ไม่มีในผัง = หยุด (KeyError)
        s = {"label": NAME[i]}
        if d != (n.get("detail") or ""): s["detail"] = d
        sets[i] = s
for i in NAME: print(f"{cur[i]['label']}  →  {sets[i]['label']}" + (f"   | เลขในคำอธิบาย {NUM.findall(cur[i].get('detail') or '')} → {NUM.findall(re.sub('', '', sets[i]['detail'])) or re.findall(r'[1-5][.][0-9]+', sets[i]['detail'])}" if "detail" in sets[i] else ""))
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
