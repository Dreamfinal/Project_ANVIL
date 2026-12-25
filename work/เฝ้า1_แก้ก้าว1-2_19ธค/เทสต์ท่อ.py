"""ทางเดินใหม่ต่อกันจริง 2.3 News Value → 2.4 ติดป้าย → 2.5 เทียบซ้ำ ด้วยชิ้นงานจริง และทางที่ต้องหยุด (0 token)"""
import json, random, sys
from โกดัง import *
z, V, D, card = load(); TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}; ok = lambda n, t: print("ผ่าน" if t else "✗ ตก", "·", n) or t  # noqa: E731
P4, P3, P5 = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง"], ["ติดป้ายแล้ว"], ["ไม่ซ้ำ", "ซ้ำ"]; M = ["ข่าวที่ส่งต่อแล้ว v2"] + [f"ข่าวที่ส่งต่อแล้ว v2 · {n}" for n in (2, 3, 4)]; allok = []
random.seed(3); S = random.sample([c for c in D if V[c]["ทางออก"] in ("คิวก", "คิวข") and V[c]["เวลา"] > "2026-12-17 22:20"], 12); notes = {n: "# หัว\n" for n in M}
def chain(c, notes, same="", new=""):
    now = when(V[c]["เวลา"]); rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); tag = json.loads(z.read(TAGS[c]))
    a = Job("2.4", "ใหม่", P4, {"dw-1.md": z.read(card[c]), "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"], "เว็บ": "x"}})}, {"ลำดับเทรนด์": "# x\n"}, now); b = a.run("before"); r = b["result"] if "result" in b else a.answer(nv_answer(rec, pieces_of(b["prompt"]))[0]); F = a.folder(r)
    t = Job("2.3", "ใหม่", P3, F, {}, now); t.run("before"); r2 = t.answer(tag_answer(tag)); G = t.folder(r2)
    d = Job("2.5", "ใหม่", P5, G, notes, now); b = d.run("before"); same = re.search(r"^  (\w{10}): ", b.get("prompt", ""), re.M).group(1) if same == "*" else same; r3 = b.get("result") or d.answer({"record": {"เรื่องเดียวกับ": same, "ตรงกับเหตุการณ์ข้อ": 1 if same else 0, "มีอะไรใหม่": new}, "port": "ซ้ำ" if same and not new else "ไม่ซ้ำ"})
    return r, F, r2, G, r3, (d.folder(r3) if "files" in r3 else {}), {n: p.read_text(encoding="utf-8") for n, p in d.notes.items()}, b
for c in S:
    r, F, r2, G, r3, O, notes, _ = chain(c, notes); s = O.get(f"ใบคะแนนข่าว-{c}.md", b"").decode("utf8") if isinstance(O.get(f"ใบคะแนนข่าว-{c}.md"), bytes) else O.get(f"ใบคะแนนข่าว-{c}.md", "")
    allok.append(r3.get("port") == "ไม่ซ้ำ" and bool(r3["values"].get("คิว")) and r3["values"].get("เว็บ") == "x" and {f"ข่าวต้นทาง-{c}.md", f"_คัดข่าว-{c}.json", f"ใบคะแนนข่าว-{c}.md"} <= set(O) and not any(k.startswith("_ป้าย") for k in O) and "รอโต๊ะติดป้าย" not in s and "- เรื่องโดยย่อ: " in s)
A = [ok(f"12 ข่าวจริงเดินครบสามโต๊ะ ชิ้นที่เข้าตู้ครบ ({sum(allok)}/12)", all(allok)), ok("ความจำมีครบ 12 ข่าว กระจายหลายแผ่น", sum(t.count("\n- 2026") for t in notes.values()) == 12)]
*_, r3, O, n2, b = chain(S[0], notes); A.append(ok("ลิงก์เดิมมาอีก = ซ้ำ ไม่เรียก AI", "result" in b and r3["port"] == "ซ้ำ"))
BIG = {M[0]: "# x\n" + "\n".join(x for t in notes.values() for x in t.splitlines() if x.startswith("- 2026") and S[1] not in x) + "\n"}; NEARBY = next(x for x in S[1:] if "  " in chain(x, {k: "\n".join(y for y in t.splitlines() if x not in y) + "\n" for k, t in notes.items()})[-1]["prompt"].split("ทุกข่าว:")[-1] and re.search(r"^  (\w{10}): ", chain(x, {k: "\n".join(y for y in t.splitlines() if x not in y) + "\n" for k, t in notes.items()})[-1]["prompt"], re.M)); S[1] = NEARBY
*_, r3, O, n2, b = chain(S[1], {k: "\n".join(x for x in t.splitlines() if S[1] not in x) + "\n" for k, t in notes.items()}, same="*"); A.append(ok("เรื่องเดียวกัน ไม่มีอะไรใหม่ = ซ้ำ และไม่จดลงความจำ", r3.get("port") == "ซ้ำ" and not any(S[1] in t for t in n2.values())))
c = next(c for c in V if V[c]["ทางออก"] == "คิวรอ" and V[c]["เวลา"] > "2026-12-17 22:20"); rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); now = when(V[c]["เวลา"])
F = {f"ข่าวต้นทาง-{c}.md": z.read(card[c]), f"_คัดข่าว-{c}.json": json.dumps(rec), f"ใบคะแนนข่าว-{c}.md": "- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว\n", f"_ป้ายข่าว-{c}.json": z.read(TAGS[c]), "_data-1b.json": json.dumps({"folder": c, "values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"], "คิว": rec["คิว"]}})}
j = Job("2.5", "ใหม่", P5, F, {n: "# x\n" for n in M}, now); j.run("before"); r = j.answer({"record": {"เรื่องเดียวกับ": "", "ตรงกับเหตุการณ์ข้อ": 0, "มีอะไรใหม่": ""}, "port": "ไม่ซ้ำ"}); A.append(ok("คิวรอ (ถ้าหลงเข้ามา) ไม่จดลงความจำ", r["port"] == "ไม่ซ้ำ" and not any(c in p.read_text(encoding="utf8") for p in j.notes.values())))
j = Job("2.5", "ใหม่", P5, F, {M[1]: "# x\n"}, now); A.append(ok("ไม่มีแผ่นแรก = หยุดพร้อมเหตุ", "error" in j.run("before")))
j = Job("2.5", "ใหม่", P5, F, {M[0]: "# x\n"}, now); A.append(ok("มีแผ่นเดียวก็ทำงานได้", "prompt" in j.run("before")))
j = Job("2.3", "ใหม่", P3, {"news.md": z.read(card[c])}, {}, now); A.append(ok("ใบข่าวที่ยังไม่คัดเข้าโต๊ะติดป้าย = หยุด ไม่เสีย token", "error" in j.run("before")))
j = Job("2.4", "ใหม่", P4, {"news.md": z.read(card[c]), f"_ป้ายข่าว-{c}.json": "{}"}, {"ลำดับเทรนด์": "# x\n"}, now); A.append(ok("ต่อท่อแบบลำดับเดิม = หยุดพร้อมเหตุ", "error" in j.run("before")))
print("ผ่าน", sum(A), "จาก", len(A)); sys.exit(not all(A))
