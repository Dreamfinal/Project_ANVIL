import json, random, re  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
L2 = H.parent / "แล็บ2"
J = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
sheet = (L2 / "ใบปิดตา.md").read_text(encoding="utf-8")
head = sheet[:sheet.index("\n---\n")].replace("5 ข่าว", "2 ข่าว")
fixed = J(H / "ผลซ่อมรายข้อ.json")
rnd, key, out = random.Random(1512), {}, [head]
for nid, name, job in (("be66bfcf77", "Meta", "แล็บ_r2_be66bfcf77-1"), ("7bfb5e196c", "ญี่ปุ่น", "แล็บ_r2_7bfb5e196c-1")):
    part = next(x for x in re.split(r"(?m)^(?=# ข่าว: )", sheet) if x.startswith(f"# ข่าว: {name}"))
    out.append("\n---\n" + part[:part.index("## ชุด")].rstrip())
    d = J(H / "เดินซ้ำ/ซ่อม" / job / "ผล.json")["_ข้อเท็จจริงกิ่ง"]
    issuer = {s["url"]: s["ผู้ออกเอกสาร"] for s in d["แหล่ง"].values()}
    rows = [(f["รหัส"], f["กิ่ง"], f["ข้อความ"], f["คำยก"], d["แหล่ง"][f["แหล่ง"]]["ผู้ออกเอกสาร"]) for f in d["ข้อเท็จจริง"] if f["ตรวจคำยก"] == "ตรง"]
    for h in fixed[job]:
        assert h["ตรวจ"] == "ผ่าน"
        rows.append((h["รหัส"], h["กิ่ง"], h["ตอบ"]["ข้อความใหม่"], h["ตอบ"]["คำยกใหม่"] or h["คำยก"], issuer[h["url"]]))
    sets = [({"กิ่ง": b["รหัส"], "ชนิด": "เจาะรอบ 2 หลังซ่อม"}, b["คำถาม"], sorted(r for r in rows if r[1] == b["รหัส"])) for b in d["กิ่ง"]]
    old = {"Meta": {"H1-1"}, "ญี่ปุ่น": {"H1-1", "H1-5"}}[name]
    sets += [({"กิ่ง": f["รหัส"], "ชนิด": "ชุดเช็ก"}, f["คำถาม"], [(f["รหัส"], "", f["ข้อความ"], f["คำยก"], "")]) for f in J(L2 / "รอบ1" / nid / "หยิบ.json") if f["รหัส"] in old]
    rnd.shuffle(sets)
    for a, (k, q, rs) in zip("ABCDEFG", sets):
        key[f"{name}/{a}"] = k
        out.append(f"\n## ชุด {a}\nคำถาม: {q}")
        for n, (_, _, txt, quote, who) in enumerate(rs, 1):
            src = "" if not who or name == "Meta" else f" (ผู้ออกเอกสาร: {who})"  # Meta: ไม่บอกผู้ออก เพราะเป็นชื่อสื่อ
            out.append(f"- {a}{n} {txt}{src}\n  คำยก: “{quote}”")
(H / "บก/ใบ.md").write_text("\n".join(out), encoding="utf-8")
(H / "กุญแจ_บก.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
print(len("\n".join(out)), len(key))
