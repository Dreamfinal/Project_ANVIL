"""0 token: คำยกที่หลุดรอบ 2 หลุดเพราะอะไร ลองทีละวิธีกับหน้าที่เก็บไว้"""
import json, re, sys, unicodedata as U  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sp = lambda s: re.sub(r"\s+", "", s)  # noqa: E731
mark = lambda s: re.sub(r"[|*]", "", s)  # noqa: E731
thai = lambda s: sp(U.normalize("NFKC", s)).replace("ํา", "ำ")  # noqa: E731
bare = lambda s: re.sub(r"[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e\uf700-\uf7ff]", "", thai(s))  # noqa: E731
WAYS = {"ไม่สนช่องว่าง": sp, "+ตัดเครื่องหมายตาราง": lambda s: sp(mark(s)), "+NFKC": lambda s: thai(mark(s)), "+ตัดสระวรรณยุกต์บนล่าง": lambda s: bare(mark(s))}
for nid, code in (("cb2cfbcd97", "B5-1"), ("cb2cfbcd97", "B5-2"), ("cb2cfbcd97", "B5-3"), ("7bfb5e196c", "B6-2")):
    d = H / "รอบ2" / nid
    x = json.loads((d / "ผล.json").read_text(encoding="utf-8"))
    f = next(f for f in x["ข้อเท็จจริง"] if f["รหัส"] == code)
    t = "".join((d / g).read_text(encoding="utf-8") for g in x["แหล่ง"][f["แหล่ง"]]["ไฟล์ต้นฉบับ"])
    print("\n", nid, code)
    for q in re.split(r"…", f["คำยก"]):
        print("  ", repr(q.strip()[:70]), {n: w(q) in w(t) for n, w in WAYS.items()})
t = next((H / "รอบ2/cb2cfbcd97/ต้นฉบับ").glob("กิ่ง-B5-1*")).read_text(encoding="utf-8")
for n in ("1,277.8", "3,380.9", "1,141.3"):
    for m in list(re.finditer(re.escape(n), t))[:2]:
        print(n, repr(t[max(0, m.start() - 160):m.end() + 20]))
t = next((H / "รอบ2/7bfb5e196c/ต้นฉบับ").glob("กิ่ง-B6-1*")).read_text(encoding="utf-8")
print(repr(t[t.find("４万円程度") - 250:t.find("１０万円程度") + 120]))

print("\n=== เทียบโดยไม่สนสระบน/ล่าง วรรณยุกต์ และตัวอักษรที่ PDF ทำหาย (เลขและพยัญชนะต้องตรงทุกตัว) ===")
soft = lambda s: re.sub(r"[\x00\ufffd\u0e31\u0e34-\u0e3a\u0e47-\u0e4e\uf700-\uf7ff]", "", sp(mark(U.normalize("NFKC", s))).replace("\u0e4d\u0e32", "\u0e32").replace("\u0e33", "\u0e32"))  # noqa: E731
for nid, code in (("cb2cfbcd97", "B5-1"), ("cb2cfbcd97", "B5-2"), ("cb2cfbcd97", "B5-3"), ("7bfb5e196c", "B6-2")):
    d = H / "รอบ2" / nid
    x = json.loads((d / "ผล.json").read_text(encoding="utf-8"))
    f = next(f for f in x["ข้อเท็จจริง"] if f["รหัส"] == code)
    t = soft("".join((d / g).read_text(encoding="utf-8") for g in x["แหล่ง"][f["แหล่ง"]]["ไฟล์ต้นฉบับ"]))
    parts = [q for q in f["คำยก"].split("…") if q.strip()]
    wrong = [re.sub(r"\d(?=\D*$)", lambda m: str((int(m[0]) + 1) % 10), q) for q in parts]
    print(code, "ผ่าน", sum(soft(q) in t for q in parts), "/", len(parts), "· แก้เลขให้ผิดแล้วยังผ่าน", sum(soft(q) in t for q, w in zip(wrong, parts) if q != w))
    for q in parts:
        if soft(q) not in t:
            print("   ไม่ตรง:", q.strip()[:80])
