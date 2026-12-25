"""0 token · ใบถามของคนตัดกิ่งอ่อน จากใบปิดตาแล็บ 2 และ 3 → ใบ/<ชื่อ>.md + คีย์.json (ห้ามให้ Luna เห็น)"""
import json, re, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
T = H.parent.parent
def split(p):
    out = {}
    for part in p.read_text(encoding="utf-8").split("\n---\n# ข่าว: ")[1:]:
        name, body = part.split("\n", 1)
        head, *sets = re.split(r"\n## ชุด ([A-Z])\n", body)
        out[name.strip()] = (head.strip(), dict(zip(sets[::2], (x.strip() for x in sets[1::2]))))
    return out
L2, L3 = split(T / "แล็บ2/ใบปิดตา.md"), split(T / "แล็บ3_ซ่อม/บก/ใบ.md")
MORE, NO = ("มาก", "มาก"), ("ไม่", "ไม่")
# (ข่าว, ชุดในใบเดิม, รอบ, กิ่ง, บก. สองคน, กลุ่ม)
SETS = [("AAV", 2, "A", 1, "H1-2", "มาก/มาก", "เก็บ"), ("AAV", 2, "B", 1, "H1-1", "มาก/มาก", "เก็บ"), ("AAV", 2, "G", 1, "B3", "มาก/น้อย", "เก็บ"), ("AAV", 2, "C", 1, "B4", "น้อย/น้อย", "ดู"),
        ("AAV", 2, "D", 2, "H2-3", "มาก/มาก", "เก็บ"), ("AAV", 2, "H", 2, "B5", "น้อย/มาก", "เก็บ"), ("AAV", 2, "F", 2, "H2-1", "น้อย/ไม่", "ดู"), ("AAV", 2, "E", 2, "H2-2", "ไม่/ไม่ (ใบเดิมขาด)", "ดู"),
        ("Meta", 3, "A", 1, "H1-1", "น้อย/น้อย", "แม่"), ("Meta", 3, "B", 2, "B4", "มาก/มาก", "เก็บ"), ("Meta", 3, "C", 2, "B5", "มาก/มาก", "เก็บ"),
        ("เคนยา", 2, "A", 1, "B5", "น้อย/น้อย", "ดู"), ("เคนยา", 2, "B", 1, "B1", "ไม่/ไม่", "ตัด"),
        ("Bitcoin", 2, "A", 1, "H1-2", "น้อย/น้อย", "ดู"), ("Bitcoin", 2, "B", 1, "H1-1", "ไม่/ไม่", "ตัด"),
        ("ญี่ปุ่น", 2, "A", 1, "H1-4", "ไม่/น้อย", "ดู"), ("ญี่ปุ่น", 2, "C", 1, "H1-5", "ไม่/ไม่", "ตัด"), ("ญี่ปุ่น", 2, "D", 1, "H1-3", "ไม่/ไม่", "ตัด"), ("ญี่ปุ่น", 2, "F", 1, "H1-2", "ไม่/ไม่", "ตัด"),
        ("ญี่ปุ่น", 2, "E", 1, "H1-1", "น้อย/น้อย", "ดู"), ("ญี่ปุ่น", 3, "D", 1, "B6", "ไม่/ไม่", "ตัด"), ("ญี่ปุ่น", 3, "A", 1, "B5", "ไม่/น้อย", "ดู")]
key, sheets = [], {}
for t in dict.fromkeys(s[0] for s in SETS):
    head = L2[t][0]
    known = []
    for r in sorted({s[3] for s in SETS if s[0] == t}):
        now = [s for s in SETS if s[0] == t and s[3] == r]
        now = now[::-1] if r == 1 else now[1:] + now[:1]  # สลับลำดับ ไม่ให้ของดีอยู่หน้าเสมอ
        blocks = []
        for n, s in enumerate(now, 1):
            body = {2: L2, 3: L3}[s[1]][t][1][s[2]]
            q, facts = body.split("\n", 1)
            gid = f"G{n}"
            facts = re.sub(rf"(?m)^- {s[2]}(\d+) ", rf"- {gid}-\1 ", facts)
            blocks.append(f"### กิ่ง {gid}\n{q}\n{facts}")
            key.append({"ใบ": f"{t}-รอบ{r}", "กิ่ง": gid, "ชื่อเดิม": s[4], "บก": s[5], "กลุ่ม": s[6]})
        sheets[f"{t}-รอบ{r}"] = head + (("\n\n## ได้เพิ่มจากรอบก่อน (รู้แล้ว)\n" + "\n".join(known)) if known else "") + "\n\n# กิ่งที่เพิ่งเจาะได้ · ตัดสินทีละกิ่ง\n\n" + "\n\n".join(blocks)
        for s in now:
            known += [re.sub(r"^- [A-Z]\d+ ", "- ", x) for x in {2: L2, 3: L3}[s[1]][t][1][s[2]].splitlines() if re.match(r"- [A-Z]\d+ ", x)]
(H / "ใบ").mkdir(exist_ok=True)
for n, x in sheets.items():
    (H / "ใบ" / f"{n}.md").write_text(x, encoding="utf-8")
    print(n, f"{len(x):,} ตัวอักษร", [k["กิ่ง"] + "=" + k["ชื่อเดิม"] + ":" + k["กลุ่ม"] for k in key if k["ใบ"] == n])
(H / "คีย์.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
print({g: sum(k["กลุ่ม"] == g for k in key) for g in ("เก็บ", "ตัด", "แม่", "ดู")}, "คำยกถูกตัดที่ 700 ในใบแล็บ 2:", [(t, c) for t, (h, s) in L2.items() for c, b in s.items() if any(len(q) >= 700 for q in re.findall("“(.*?)”", b, re.S))])
