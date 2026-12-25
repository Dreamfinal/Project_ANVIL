"""0 token · ใบของขั้น 1ข → ใบ/ คีย์.json"""
import json, re, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
T = H.parent.parent
news = {}
for part in (T / "แล็บ1/ใบปิดตา.md").read_text(encoding="utf-8").split("\n---\n# ข่าว: ")[1:]:
    name, body = part.split("\n", 1)
    head, *s = re.split(r"\n## ชุด ([XY])\n", body)
    news[name.strip()] = [head.strip(), dict(zip(s[::2], s[1::2]))]


def block(n, text, tag):
    q = re.search(r"^คำถามที่ค้น: (.*)$", text, re.M)[1]
    facts = "\n".join(ln for ln in text.splitlines() if re.match(rf"- {tag}\d+ |  คำยก: ", ln))
    return f"### กิ่ง G{n}\nคำถาม: {q}\n" + re.sub(rf"(?m)^- {tag}(\d+) ", rf"- G{n}-\1 ", facts)


# PCC B2-1 เดิมอยู่ใน "หลักฐานที่มีแล้ว" → ย้ายมาเป็นกิ่งที่ต้องตัดสิน
W = T / "แล็บ4_กล่องซ่อม/กล่องQC/งานจริง"
J = lambda c, n: json.loads((W / c / "in" / f"{n}-{c}.json").read_text(encoding="utf-8-sig"))  # noqa: E731
real = lambda c, b: (next(x["คำถาม"] for x in J(c, "_ข้อเท็จจริงกิ่ง")["กิ่ง"] if x["รหัส"] == b), [f for f in J(c, "_ข้อเท็จจริงกิ่ง")["ข้อเท็จจริง"] if f["กิ่ง"] == b])  # noqa: E731
rb = lambda n, qf: f"### กิ่ง G{n}\nคำถาม: {qf[0]}\n" + "\n".join(f"- G{n}-{i} {f['ข้อความ']}\n  คำยก: “{f['คำยก']}”" for i, f in enumerate(qf[1], 1))  # noqa: E731
news["PCC"][0] = re.sub(r"(?m)^- B2-1 .*\n?", "", news["PCC"][0]).strip()
EN = "069649ec88"
raw = re.sub(r"https?://\S+", "", (W / EN / "in/ข้อมูลดิบ" / f"ข่าวต้นทาง-{EN}.md").read_text(encoding="utf-8-sig"))
news["IndiGo อังกฤษ"] = [f"ผู้อ่าน: {J(EN, '_กิ่งทั้งหมด')['ผู้อ่าน']}\n\n## ข่าวต้นทาง\n{raw}\n\n## หลักฐานที่มีแล้ว\nแก่นที่ตั้งใจเขียน: {J(EN, '_แก่นข่าว')['แก่น']}\n"
                         + "\n".join(f"- {f['รหัส']} {f['ข้อความ']}" for f in J(EN, "_ข้อเท็จจริงลำต้น")["ข้อเท็จจริง"]), {}]
ORDER = {"IndiGo ไทย": [("X", "ติดต่อใคร", "เก็บ"), ("Y", "สิทธิอาหาร", "เก็บ")], "Nvidia": [("Y", "คำสั่งซื้อ", "เก็บ"), ("X", "กระทบรายได้", "เก็บ")], "MGC": [("X", "ทำไมยอดต่าง", "ตัด"), ("Y", "กติกานับยอด", "เก็บ")],
         "PCC": [("Y", "ส่งมอบไม่ทัน", "ตัด"), ("B2", "งวดงาน", "ตัด")], "IndiGo อังกฤษ": [("B1", "คืนเงินไหม", "ตัด")]}
key = []
(H / "ใบ").mkdir(exist_ok=True)
for t, sets in ORDER.items():
    code = {"PCC": "2400c1ad09", "IndiGo อังกฤษ": EN}.get(t)
    bl = [block(n, news[t][1][s], s) if s in "XY" else rb(n, real(code, s)) for n, (s, _, _) in enumerate(sets, 1)]
    x = news[t][0] + "\n\n# กิ่งที่เพิ่งเจาะได้ · ตัดสินทีละกิ่ง\n\n" + "\n\n".join(bl)
    (H / "ใบ" / f"{t}.md").write_text(x, encoding="utf-8")
    key += [{"ใบ": t, "กิ่ง": f"G{n}", "ชื่อ": nm, "กลุ่ม": g} for n, (_, nm, g) in enumerate(sets, 1)]
    print(t, f"{len(x):,} ตัวอักษร · กิ่ง", len(bl), "ข้อ", [len(re.findall(r"(?m)^- G", b)) for b in bl])
(H / "คีย์.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
