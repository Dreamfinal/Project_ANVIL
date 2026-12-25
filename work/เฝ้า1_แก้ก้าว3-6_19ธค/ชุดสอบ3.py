"""เตรียมงานสอบโต๊ะเทียบซ้ำ: ความจำจำลอง ณ เวลาที่ข่าวนั้นเข้ามา (ข่าว ก/ข ที่ผ่านจริงก่อนหน้า 48 ชม.) → คำสั่งจริงของกล่อง"""
import json, re, sys; from datetime import timedelta; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค")); import โกดัง as K; from โกดัง import *  # noqa
H = K.H = Path(__file__).resolve().parent; z, V, D, card = load(); TAGS = {n.split("/")[1][:10]: n for n in z.namelist() if n.startswith("2.3ป้าย/")}
src = (H / "ใหม่45/2.5/เทียบซ้ำ.rules.py").read_text(encoding="utf-8"); ns = {"re": re}; exec(src[src.index("TAG_KEYS = "):src.index("def tag_parse")], ns)
OK = ("คิวก", "คิวข"); ACC = sorted([c for c in D if D[c]["ทางออก"] == "ไม่ซ้ำ" and V[c]["ทางออก"] in OK], key=lambda c: D[c]["เวลา"])
def row(c): t = json.loads(z.read(TAGS[c])); return f"- {D[c]['เวลา'][:16]} [{c}] {' '.join(V[c]['หัวข่าว'].split())} :: {t['เรื่องโดยย่อ']} :: เหตุการณ์: {' ; '.join(t['เหตุการณ์ในข่าว'])} :: ป้าย: {ns['tag_text'](t['ป้าย'])}"
def memory(c, drop=()):
    now = when(D[c]["เวลา"]) if c in D else when(V[c]["เวลา"]); L = [row(o) for o in ACC if o != c and o not in drop and when(D[o]["เวลา"]) <= now and now - when(D[o]["เวลา"]) <= timedelta(hours=48)]
    M = ["ข่าวที่ส่งต่อแล้ว v2"] + [f"ข่าวที่ส่งต่อแล้ว v2 · {n}" for n in (2, 3, 4)]; return {m: f"# {m}\n" + "\n".join(L[i::4]) + "\n" for i, m in enumerate(M)}, now
def job(c, ed="ใหม่3", drop=()):
    notes, now = memory(c, drop); rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); dl = "- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว"
    F = {f"ข่าวต้นทาง-{c}.md": z.read(card[c]), f"_คัดข่าว-{c}.json": json.dumps(rec, ensure_ascii=False), f"ใบคะแนนข่าว-{c}.md": f"# ใบ\n{dl}\n", f"_ป้ายข่าว-{c}.json": z.read(TAGS[c]),
         "_data-1b.json": json.dumps({"folder": c, "values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"], "คิว": rec["คิว"] or "QB2"}}, ensure_ascii=False)}
    return Job("2.5", ed, ["ไม่ซ้ำ", "ซ้ำ"], F, notes, now)
full = lambda p: next(c for c in D if c.startswith(p))  # noqa: E731
if __name__ == "__main__":
    for p in sys.argv[1:]:
        c = full(p); j = job(c); b = j.run("before"); t = b.get("prompt", ""); sh = re.findall(r"^- (\w{10}) · รับเมื่อ \d{4}-(\S+ \S+) · (.*?) :: ", t, re.M); j.close()
        print(f"### {p} {D[c]['เวลา'][5:16]} {V[c]['หัวข่าว'][:110]} [{D[c]['ทางออก']}{' ต่อ' if D[c]['มีอะไรใหม่'] else ''}] prompt {len(t)}" + ("" if t else f" → {b['result']['port']} {b['result'].get('note', '')[:90]}")); [print("    ", a[:4], x, h[:88]) for a, x, h in sh]
