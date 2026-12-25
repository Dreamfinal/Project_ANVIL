"""2.5 เก่า (Note แผ่นเดียว ANVIL ตัดที่ 200,000) เทียบใหม่ (4 แผ่น) เรียงตามเวลาจริง · 0 token · python เล่นย้อน_ความจำ.py เดิม|ใหม่"""
import collections, json, sys
from โกดัง import *
ED = sys.argv[1]; z, V, D, card = load(); P5 = ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"]; CAP = 200_000
names = ["ข่าวที่ส่งต่อแล้ว v2"] + ([f"ข่าวที่ส่งต่อแล้ว v2 · {n}" for n in (2, 3, 4)] if ED == "ใหม่" else [])
notes = {n: f"# {n}\n\nหัวกระดาษ ห้ามแก้มือ\n" for n in names}; DUP = {"เดิม": "- ข่าวซ้ำ (4.1ค): ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว", "ใหม่": "- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว"}[ED]
accepted, C, out, prompts, gone, seen_same, norm = {}, collections.Counter(), [], [], 0, [], lambda s: re.sub(r"\W", "", s.lower())
head = {}; TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}
for c, d in sorted(D.items(), key=lambda t: t[1]["เวลา"]):
    now = when(d["เวลา"]); rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); tag = json.loads(z.read(TAGS[c]))
    F = {f"ข่าวต้นทาง-{c}.md": z.read(card[c]), f"_คัดข่าว-{c}.json": json.dumps(rec, ensure_ascii=False), f"ใบคะแนนข่าว-{c}.md": f"# ใบ\n{DUP}\n- x\n", f"_ป้ายข่าว-{c}.json": json.dumps(tag, ensure_ascii=False),
         "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}}, ensure_ascii=False), "_data-1b.json": json.dumps({"folder": c, "values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"], "คิว": rec["คิว"]}}, ensure_ascii=False)}
    j = Job("2.5", ED, P5, F, notes, now); b = j.run("before")
    if "error" in b: C["พัก: " + b["error"][:70]] += 1; j.close(); continue
    if "result" in b: r = b["result"]; C["ลิงก์ซ้ำ"] += 1
    else:
        prompts.append((d["เวลา"], len(b["prompt"]))); txt = b["prompt"]; k = norm(d["หัวข่าว"])
        if k in head and (now - head[k][0]).total_seconds() < 48 * 3600: seen_same.append((d["เวลา"], d["หัวข่าว"][:60], f"  {head[k][1]}:" in txt))
        same = d["เรื่องเดียวกับ"]; have = f"  {same}:" in txt if same else True
        if not have: C["ข่าวเดิมที่ AI เคยชี้ ไม่อยู่ในรายการ"] += 1; same, new = "", ""
        else: new = d["มีอะไรใหม่"]
        r = j.answer({"record": {"เรื่องเดียวกับ": same, "ตรงกับเหตุการณ์ข้อ": 1 if same else 0, "มีอะไรใหม่": new if same else ""}, "port": d["ทางออก"]})
    if "error" in r: C["ผิด: " + r["error"][:80]] += 1; j.close(); continue
    C[r["port"]] += 1; ok = r["port"] == d["ทางออก"]; C["ทางออกตรงเดิม"] += ok
    for n, p in j.notes.items(): notes[n] = p.read_text(encoding="utf-8")[:CAP]
    j.close()
    if r["port"] == "ไม่ซ้ำ" and (ED == "เดิม" or rec["บัตรคิว"] in ("คิวก", "คิวข")):
        accepted[c] = now; head.setdefault(norm(d["หัวข่าว"]), (now, c))
        have_ = set(re.findall(r"^- \S+ \S+ \[(\w{10})\]", "\n".join(notes.values()), re.M)); gone = max(gone, sum(x not in have_ and (now - t).total_seconds() <= 48 * 3600 for x, t in accepted.items()))
print(ED, dict(C)); print("จำได้ตอนจบ", sum(t.count("\n- 2026") for t in notes.values()), "ข่าว · ข่าวที่ควรจำแต่หาย (มากสุด)", gone, "· ขนาดแผ่น", [len(t) for t in notes.values()])
print("หัวข่าวเดียวกันที่มาซ้ำ: AI ได้เห็นฉบับก่อน", sum(x[2] for x in seen_same), "จาก", len(seen_same), [x[:2] for x in seen_same if not x[2]][:12])
p = [n for _, n in prompts]; late = [n for t, n in prompts if t >= "2026-12-17 22:44"]; print("คำสั่งยาวเฉลี่ย (ตัวอักษร)", sum(p) // len(p), "· หลัง 17 ธ.ค. 22:44", sum(late) // len(late))
if ED == "ใหม่": print([x for x in notes[names[0]].splitlines() if x.startswith("สถานะ")])
