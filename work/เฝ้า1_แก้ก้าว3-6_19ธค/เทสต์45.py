"""ฉบับก้าว 1–5 ต่อกันทั้งสาย: ของเดิม 9 ข้อ (รันกับ ใหม่45) + สำเนา 6 ข้อ · 0 token"""
import json, re, sys; from pathlib import Path
H = Path(__file__).resolve().parent; P = H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค"; sys.path.insert(0, str(P)); import โกดัง as K; from โกดัง import *  # noqa: E402,F403
K.H = Path(__file__).resolve().parent; ED = sys.argv[1] if len(sys.argv) > 1 else "ใหม่45"
src = (P / "เทสต์ท่อ.py").read_text(encoding="utf-8").replace('"ใหม่"', f'"{ED}"').replace("from โกดัง import *", "").replace("sys.exit(not all(A))", "")
assert src.count(", 12); notes =") == 1
src = src.replace(", 12); notes =", ", 60); S = [c for c in S if passes(c)][:12]; notes =")  # กติกาใหม่ทิ้งบางข่าว เอาเฉพาะที่ยังผ่าน


def passes(c):
    rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); j = Job("2.4", ED, ["คิวก", "คิวข", "คิวรอ", "ทิ้ง"], {"n.md": z.read(card[c]), "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}})}, {"ลำดับเทรนด์": "# x\n"}, when(V[c]["เวลา"]))
    b = j.run("before"); r = b.get("result") or j.answer(nv_answer(rec, pieces_of(b["prompt"]))[0]); j.close(); return r.get("port") in ("คิวก", "คิวข")


exec(src)
PP = P4 + ["ซ้ำ"]; a, b = (next(c for c in V if V[c]["หัวข่าว"].startswith("Japan's core consumer inflation jumps") and w in V[c]["เว็บ"]) for w in ("straits", "channelnews")); B2 = []
def nv(c, notes, ports=PP, body=None, title=None):
    rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); t = title or rec["title"]
    j = Job("2.4", ED, ports, {"n.md": body or z.read(card[c]), "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": t}})}, {"ลำดับเทรนด์": "# x\n", **notes}, when(V[c]["เวลา"])); return j, j.run("before")
R = chain(a, {n: "# x\n" for n in M}); mem = R[6]; line = next(x for t in mem.values() for x in t.splitlines() if a in x)
B2.append(ok("บรรทัดความจำมีลายข่าว และอ่านป้ายกลับได้ครบ", " :: ลาย: 2026-12-18." in line and "| วัน=" in line))
j, r = nv(b, mem); B2.append(ok("สำเนาจากอีกเว็บของข่าวที่รับแล้ว = ซ้ำ ไม่เรียก AI", (r.get("result") or {}).get("port") == "ซ้ำ" and any(f["name"].startswith(f"{b}/ใบเช็กซ้ำ") for f in r["result"]["files"])))
j, r = nv(b, {n: "# x\n" for n in M}); B2.append(ok("ฉบับก่อนถูกทิ้ง (ไม่อยู่ในความจำ) = ได้ถาม AI", "prompt" in r))
j, r = nv(b, mem, ports=P4); B2.append(ok("ไม่มีทางออกซ้ำ = ไม่เช็กที่นี่ ทำงานต่อปกติ", "prompt" in r))
body = z.read(card[b]).decode("utf8"); first = body.partition("## เนื้อข่าว")[2].strip().splitlines(); i = body.index("## เนื้อข่าว"); B2.append(ok("เนื้อเดิมแต่ตัวเลขในหัวเปลี่ยน = ไม่ใช่สำเนา", "prompt" in nv(b, mem, title="Japan's core consumer inflation jumps 3.3% in November, revised")[1]))
rec = json.loads(z.read(f"2.4ตัดสิน/{b}-_คัดข.json")); F = {f"ข่าวต้นทาง-{b}.md": z.read(card[b]), f"_คัดข่าว-{b}.json": json.dumps(rec), f"ใบคะแนนข่าว-{b}.md": "- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว\n", f"_ป้ายข่าว-{b}.json": z.read(TAGS[b]), "_data-1b.json": json.dumps({"folder": b, "values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"], "คิว": "QA2"}})}
j = Job("2.5", ED, P5, F, mem, when(V[b]["เวลา"])); r = j.run("before"); B2.append(ok("สำเนาที่หลุดมาถึงโต๊ะเทียบซ้ำ = ซ้ำ ไม่เรียก AI และไม่จดเพิ่ม", (r.get("result") or {}).get("port") == "ซ้ำ" and not any(b in p.read_text(encoding="utf8") for p in j.notes.values())))
print("สำเนา ผ่าน", sum(B2), "จาก", len(B2)); sys.exit(not all(A + B2))
