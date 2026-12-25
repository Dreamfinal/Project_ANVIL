"""0 token · ให้คะแนนคำตอบที่เก็บไว้ · กิ่งรอดถ้ามีข้อใดข้อหนึ่งในกิ่งรอด · ก = กติกาที่ล็อกก่อนถาม · ข = กติกาลองหลังเห็นผล (ตัดเฉพาะที่ Luna ว่าไม่ขาดอะไร คนละผู้อ่าน คนละเรื่อง) ใช้เป็นเบาะแสเท่านั้น"""
import json, re, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
from ถาม import cut  # noqa: E402
key = json.loads((H / "คีย์.json").read_text(encoding="utf-8"))
cut2 = lambda r: "คนละผู้อ่าน" if r["เรื่องของใคร"] != "ผู้อ่านของข่าวนี้" else "คนละเรื่อง" if r["เกี่ยวกับเหตุการณ์ของข่าวนี้"] != "ใช่" else "ไม่ขาดอะไร" if r["ขาดแบบไหน"] == "ไม่ขาดอะไร" else ""  # noqa: E731
def rows(sheet, rep):
    d = [x for x in (H / "งาน").glob(f"{sheet}{'-ซ้ำ' if rep else ''}-????????")]
    out = {}
    for r in json.loads((d[0] / "ans.json").read_text(encoding="utf-8"))["แถว"]:
        out.setdefault(re.search(r"G\d+", r["กิ่ง"])[0], []).append(r)
    return out
for nm, f in (("ก กติกาที่ล็อก", cut), ("ข กติกาลอง", cut2)):
    got = {}
    for rep in (0, 1):
        for s in dict.fromkeys(k["ใบ"] for k in key):
            if rep and s not in ("AAV-รอบ1", "ญี่ปุ่น-รอบ1"):
                continue
            R = rows(s, rep)
            for k in (k for k in key if k["ใบ"] == s):
                v = [f(r) for r in R.get(k["กิ่ง"], [])]
                got[(s, k["ชื่อเดิม"], rep)] = (k["กลุ่ม"], "" if v and "" in v else (v[0] if v else "ไม่ตอบ"), k["บก"], R.get(k["กิ่ง"], []))
    g = lambda grp, c, rep=0: [a[1] + "@" + a[0] for a, b in got.items() if a[2] == rep and b[0] == grp and bool(b[1]) == c]  # noqa: E731
    print(f"\n== {nm}\nต้องเก็บ {len(g('เก็บ', False))}/7 หลุด {g('เก็บ', True)}\nต้องตัด {len(g('ตัด', True))}/6 ไม่ตัด {g('ตัด', False)}\nแม่ Meta {'เก็บ' if g('แม่', False) else 'ถูกตัด'}\nดูเฉยๆ เก็บ {g('ดู', False)} ตัด {g('ดู', True)}")
    print("ทำซ้ำเปลี่ยน", [(a[0], a[1], got[(a[0], a[1], 0)][1] or "เก็บ", b[1] or "เก็บ") for a, b in got.items() if a[2] and bool(b[1]) != bool(got[(a[0], a[1], 0)][1])])
print("\n== คำตอบรายข้อของกิ่งสำคัญ")
for (s, n, rep), (grp, _, ed, R) in got.items():
    if grp in ("เก็บ", "แม่"):
        for r in R:
            print(f"{s}{' ซ้ำ' if rep else ''} {n} [{ed}] {r['กิ่ง']} · {r['ขาดแบบไหน']} · ซ้ำ: {r['ซ้ำกับ'][:60]} · {r['เรื่องของใคร']} · {r['ถ้าตัดทิ้ง'][:170]}")
