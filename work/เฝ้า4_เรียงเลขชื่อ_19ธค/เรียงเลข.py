"""เฝ้า 4 เขียน Dev · เรียงเลขกรุ๊ปและกล่องใหม่ (คุณTop 19 ธ.ค. 2569 "เฝ้า 4 dev จัดชื่อเรียงเลขใหม่ด้วย")
แก้แค่ชื่อ คำอธิบาย ชื่อช่องของกรุ๊ป และชื่อ/หมวดของ Agent · ท่อ ตำแหน่ง การตั้งค่า สคริปต์ ไม่แตะ
  python เรียงเลข.py [--go] [--คืน --go]   ไม่ใส่ --go = ดูอย่างเดียว · --คืน = กลับเป็นชื่อเดิมจาก ของเดิม.json"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; SAVE = H / "ของเดิม.json"; CID = "claude-names"
q = urllib.parse.quote("เฝ้า 4 เขียน Dev", safe=""); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
G = {1: "1 · แตกข่าว", 2: "2 · เช็กข่าวซ้ำก่อนเขียน", 3: "3 · วางโครงข่าว", 4: "4 · พี่อรรถ", 5: "5 · เขียนและตรวจต้นฉบับ", 6: "6 · Nu V2",
     7: "7 · นักเกลา ลงทุนแมน", 8: "8 · นักเกลา ต้นฉบับ", 9: "9 · นักเกลา เวตาล"}
TEAM = [("b_02eeck8gn", "ค่าเงิน · Toh"), ("b_m4sc4d8gn", "ธนาคารกลาง · Joey"), ("b_3tobm58gn", "ตัวเลขเศรษฐกิจ · Palmy"), ("b_27jgq88gn", "เศรษฐกิจรายประเทศ · Darjim"), ("b_fr12048gn", "ตลาดหุ้น · Num"),
 ("b_b1h7ol8gn", "หุ้นรายบริษัท · Da"), ("b_5awkux8gn", "โภคภัณฑ์ · Nap"), ("b_n91ipm8gn", "คริปโต · Pup"), ("b_1wz3o28gn", "กองทุน · Parn"), ("b_jesohi8gn", "การเมือง · Pong"), ("b_d3vxhr8gn", "บุคคลการเงิน · Punch")]
POLISH = ["⊘ เปิดทาง · เกลา API", "⊘ เปิดทาง · เกลา วางเอง", "📝 โจทย์เกลา", "🔌 ChatGPT API · เกลา", "📋 รวมโจทย์ · เกลา", "📝 วางคำตอบ · เกลา", "⊘ เกลา API → เฝ้า 5", "⊘ เกลา วางเอง → เฝ้า 5", "📥 เกลาแล้ว · API", "📥 เกลาแล้ว · วางเอง", "📥 พักงาน · เกลา"]
ROWS = {  # กรุ๊ป: (รหัสกรุ๊ป, [(รหัสกล่อง, ชื่อ)] เรียงตามทางเดินของงาน ที่พักของอยู่ท้าย)
 1: ("g_7ccnx29dn", [("b_ja9wjj6e9", "ตัวกรอง · แตกข่าว")]),
 2: ("g_w4dup", [("b_w4dup_label", "ติดป้ายหัวข้อข่าว"), ("t_w4dup_mem", "🛢 จำหัวข้อข่าวที่ส่งไปเขียน"), ("b_w4dup_ai", "เทียบข่าวซ้ำ"), ("t_w4dup_dup", "ข่าวซ้ำ · ไม่ส่งไปเขียน"), ("t_w4dup_park", "พักงาน · เช็กข่าวซ้ำ")]),
 3: ("g_w4plan", [("b_9fa9rffrk", "บก.วางโครง"), ("t_w4planhold", "พักงาน · วางโครง")]),
 4: ("g_dvryti9ft", [("b_xplq258e0", "แจกคิว · พี่อรรถ"), ("b_yr4egu3df", "พี่อรรถ A · ต้นฉบับ"), ("b_7nb2pi288", "พี่อรรถ B · ลงทุนแมน"), ("b_jkj2ld4xg", "พี่อรรถ C · ลงทุนแมน + เวตาล"), ("t_a9xucesfb", "กล่องเก็บของต้นฉบับ"),
   ("t_flx6fxyk8", "กล่องเก็บของลงทุนแมน"), ("t_2d3sh2t7x", "กล่องเก็บของลงทุนแมน+เวตาล"), ("t_zlj00sv1s", "กล่อง Backup พี่อรรถ"), ("t_zs1r0c6s6", "กล่อง Backup ลงทุนแมน+เวตาล"), ("t_8zznr6o5i", "พักงาน · พี่อรรถ")]),
 5: ("g_m884yuohm", [("b_1fvi330e4", "นักเขียนข่าวไทย"), ("b_0czvf90e4", "บก.ภาษา"), ("b_q4ump70e4", "กรรมการข่าว"), ("b_w4keep1", "คัดฉบับดีสุดก่อนพัก"), ("t_rdbwav0e4", "ต้นฉบับผ่านตรวจ"), ("t_rgbz0x0e4", "พักงาน · เขียน")]),
 6: ("g_4v8ugp8gn", [("b_17cd1u8gn", "บก.เขียน"), ("t_4zzmq78gn", "⑂ แยกทาง · นักเขียน"), *[(i, "นักเขียน · " + n) for i, n in TEAM], ("b_0pzh59c63", "รวมงาน · ส่งออก"), ("t_cxtagxcry", "กล่อง Backup นักเขียน"), ("t_dv78c3vl2", "กล่อง Backup ส่งออก"),
   ("t_eqgut18gn", "พักงาน · นักเขียนสูตร 3"), ("t_uqpcsi8gn", "ผลงาน · ร่างข่าวสูตร 3"), ("t_7sw1cd8gn", "กล่อง Backup บก.เขียน"), ("t_m0erts2ny", "พักงาน · บก.เขียน")]),
 7: ("g_bh8xdtilk", list(zip(["t_glp_open_api", "t_glp_open_hand", "t_glp_brief", "b_glp_api", "b_glp_hand", "t_glp_paste", "t_glp_to5_api", "t_glp_to5_hand", "t_glp_done_api", "t_glp_done_hand", "t_glp_rest"], POLISH))),
 8: ("g_ibuzml1yq", list(zip(["t_4150b91yq", "t_5u6kqk1yq", "t_xsjbeu1yq", "b_uwxpfy1yq", "b_valflb1yq", "t_m2wc8s1yq", "t_p4bcmi1yq", "t_lbuwwx1yq", "t_gvbia51yq", "t_gnuxm61yq", "t_u3t1d61yq"], POLISH))),
 9: ("g_vz8h4o6wu", list(zip(["t_hw5s826wu", "t_x9wdk66wu", "t_dvn91e6wu", "b_650cll6wu", "b_83sgeu6wu", "t_rtslfa6wu", "t_0jkkup6wu", "t_c7ockv6wu", "t_lbzvfi6wu", "t_fl8xx36wu", "t_sjc6gk6wu"], POLISH)))}
NAME = {"t_819hwg0e4": "DEV · รับ · ผลเจาะ · เฝ้า 3", "t_v2_in_w4": "DEV · รับ · ผลเจาะ v2", "t_nreud6561": "DEV · ส่งไป เฝ้า 5 · บทความผ่านตรวจ", "s_4vqkhk6yd": "กากบาท",  # นอกกรุ๊ป ไม่มีเลข
 "t_qtsnwm8ru": "⊘ วาล์ว → กรุ๊ป 5", "t_nno3w9g1a": "⊘ วาล์ว → กรุ๊ป 6", "t_lane1_to5": "⊘ กรุ๊ป 5 → เฝ้า 5", "g_ljh21m8gn": "ทีมนักเขียน 11 คน (6.2–6.17)"}
LEADS = {"t_qtsnwm8ru": "g_m884yuohm", "t_nno3w9g1a": "g_4v8ugp8gn"}  # วาล์วไหนไปกรุ๊ปไหน ตรวจกับท่อจริง
PLAIN = {}
for g, (gid, rows) in ROWS.items():
    NAME[gid] = G[g]
    for i, (nid, nm) in enumerate(rows, 1): NAME[nid] = f"{g}.{i} {nm}"; PLAIN[nid] = (nm, G[g])
TEXT = {"t_lane1_to5": [("ของกรุ๊ป 1 ไปเฝ้า 5", "ของกรุ๊ป 5 ไปเฝ้า 5")],
 "g_w4plan": [("ให้นักเขียนทั้งสองทาง (กลุ่ม 1 นักเขียนเฝ้า 4 · กลุ่ม 3 นักเขียนสูตร2)", "ให้นักเขียนทุกสาย (กรุ๊ป 4 พี่อรรถ · กรุ๊ป 5 เขียนและตรวจ · กรุ๊ป 6 Nu V2)")]}
PORT = {"tp_oem1uqffa": "3.1 บก.วางโครง · แผนข่าว", "tp_xqruyoffa": "5.1 นักเขียนข่าวไทย · แผนข่าว", "tp_jboyihffc": "6.1 บก.เขียน · แผนข่าว", "tp_y3u70e8e4": "4.1 แจกคิว · แผนข่าว"}
NUM = re.compile(r"(?<![\d.,])((?:\d|10)\.\d{1,2}[กขคง]?|กรุ๊ป \d+|กลุ่ม \d+)(?![\d%])")
def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
who = [p.get("name") for p in r.get("people") or [] if not str(p.get("cid")).startswith("claude")]
going = call("GET", f"/api/flows/{q}/going")["runs"]
if set(NAME) != set(cur): sys.exit(f"หยุด: ของในผังไม่ตรงกับแผน {set(NAME) ^ set(cur)}")
for v, g in LEADS.items():
    if [e["to"]["node"] for e in doc["edges"] if e["from"]["node"] == v] != [g]: sys.exit(f"หยุด: วาล์ว {v} ไม่ได้ไปกรุ๊ปที่คิดไว้")
SUB = {i for i, n in cur.items() if n.get("parent") == "g_ljh21m8gn"}
if SUB != {i for i, _ in ROWS[6][1][1:17]}: sys.exit("หยุด: ของในทีมนักเขียนไม่ตรงกับ 6.2–6.17")
if bad := [i for g, (gid, rows) in ROWS.items() for i, _ in rows if cur[i].get("parent") not in (gid, "g_ljh21m8gn")]: sys.exit(f"หยุด: อยู่คนละกรุ๊ป {bad}")
AGENT = {n["executor"]["agent"]["id"]: PLAIN[i] for i, n in cur.items() if n["kind"] == "box" and (n.get("executor") or {}).get("agent")}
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
        if d != (n.get("detail") or ""): s["detail"] = d
        for side in ("inputs", "outputs"):
            new = [{**p, "name": PORT.get(p["id"], p.get("name"))} for p in n.get(side) or []]
            if n["kind"] == "group" and new != (n.get(side) or []): s[side] = new
        sets[i] = s
for i in NAME: print(f"{cur[i]['label']}  →  {sets[i]['label']}" + ("   | คำอธิบาย: " + sets[i]["detail"] if "detail" in sets[i] else "") + ("   | ช่อง: " + str([p["name"] for k in ("inputs", "outputs") for p in sets[i].get(k, [])]) if {"inputs", "outputs"} & set(sets[i]) else ""))
print("เลขในคำอธิบายที่เหลือ:", [(sets[i]["label"], m) for i, n in cur.items() for m in NUM.findall(sets[i].get("detail", n.get("detail") or ""))])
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
