"""0 token · ให้คะแนนคำตอบของตัวตรวจรายจุด · python ให้คะแนน.py <คำตอบ.json> [ชุดหลัก|ชุดยืนยัน] · หรือ --ลองตัวเอง
คำตอบ: [{"ข่าว","รหัส","ผล": "ดี"|"เสีย","จุด": [{"ท่อน","เหตุผล"}]}] · จับได้ = บอกว่าเสีย และท่อนที่ชี้ทับท่อนในเฉลยทุกจุด (บางข้อจุดเดียวพอ)
ขาดข้อ = นับว่าไม่ได้ตรวจ ไม่ใช่ผ่าน · ชี้ไม่ตรงเฉลย = ผิดจุด ไม่นับว่าจับได้ แต่พิมพ์ออกมาให้คนอ่านเอง"""
import json, re, sys  # noqa: E401
from difflib import SequenceMatcher
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
KEY = json.loads((H / "เฉลย.json").read_text(encoding="utf-8"))
flat = lambda s: re.sub(r"[\s|\"'“”‘’…*_;,.()-]+", "", str(s)).casefold()  # noqa: E731


def hits(a: str, b: str) -> bool:
    """ท่อนที่ชี้กับท่อนเฉลยทับกันเกินครึ่งของท่อนที่สั้นกว่า และชี้ไม่กว้างเกิน 2 เท่าของจุดจริง (ชี้ทั้งประโยคไม่นับ)"""
    a, b = flat(a), flat(b)
    if not a or not b:
        return False
    n = SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b)).size
    return n >= 0.5 * min(len(a), len(b)) and len(a) <= max(2 * len(b), 40)


def score(ans: list, part: str, show: bool = True) -> dict:
    got, r = {(a["ข่าว"], a["รหัส"]): a for a in ans}, {"จับได้": 0, "เสียทั้งหมด": 0, "จับระดับข้อ": 0, "จับที่ต้องจับ": 0, "ต้องจับทั้งหมด": 0, "ตัดดีผิด": 0, "ดีทั้งหมด": 0, "ผิดจุด": 0, "ไม่ตอบ": 0}
    for k in (k for k in KEY if k["ชุด"] == part):
        a = got.get((k["ข่าว"], k["รหัส"]))
        if a is None:
            r["ไม่ตอบ"] += 1
        if k["ผล"] == "ก้ำกึ่ง":
            continue
        flag, pts = bool(a and a["ผล"] == "เสีย"), [p["ท่อน"] for p in (a or {}).get("จุด", [])]
        if k["ผล"] == "ดี":
            r["ดีทั้งหมด"] += 1
            r["ตัดดีผิด"] += flag
            if flag and show:
                print(f"ตัดข้อดีผิด · {k['ข่าว']} {k['รหัส']} · {pts}\n    {k['ข้อความ'][:160]}")
            continue
        real = k["ต้องจับ"]
        need = [any(hits(p, s["ท่อน"]) for p in pts) for s in k["จุดเสีย"]]
        ok = flag and (any(need) if "จุดใดจุดหนึ่ง" in k["หมายเหตุ"] else all(need))
        r["เสียทั้งหมด"] += 1; r["ต้องจับทั้งหมด"] += real; r["จับระดับข้อ"] += flag; r["จับได้"] += ok; r["จับที่ต้องจับ"] += ok and real  # noqa: E702
        r["ผิดจุด"] += flag and not ok
        if not ok and show:
            print(f"{'ผิดจุด (อ่านเอง)' if flag else 'หลุด'} · {k['ข่าว']} {k['รหัส']} · {k['ที่มา']} · {k['ชนิดที่เสีย']} · ชี้ {pts} · เฉลย {[s['ท่อน'] for s in k['จุดเสีย']]}")
    bar = {"ชุดหลัก": r["จับที่ต้องจับ"] == 3 and r["จับได้"] >= 12 and r["ตัดดีผิด"] <= 1, "ชุดยืนยัน": r["จับได้"] >= 4 and r["ตัดดีผิด"] <= 1}[part]
    r["ผ่านเกณฑ์"] = bool(bar and not r["ไม่ตอบ"])
    return r


if "--ลองตัวเอง" in sys.argv:
    base = [{"ข่าว": k["ข่าว"], "รหัส": k["รหัส"]} for k in KEY]
    cases = {"ตอบถูกหมด": [{**b, "ผล": "เสีย" if k["ผล"] == "เสีย" else "ดี", "จุด": k["จุดเสีย"]} for b, k in zip(base, KEY)],
             "บอกว่าดีหมด": [{**b, "ผล": "ดี", "จุด": []} for b in base],
             "บอกว่าเสียหมด ชี้ทั้งประโยค": [{**b, "ผล": "เสีย", "จุด": [{"ท่อน": k["ข้อความ"]}]} for b, k in zip(base, KEY)],
             "จับเสียถูกแต่ชี้ผิดที่": [{**b, "ผล": k["ผล"] if k["ผล"] != "ก้ำกึ่ง" else "ดี", "จุด": [{"ท่อน": k["ข้อความ"][:18]}] if k["ผล"] == "เสีย" else []} for b, k in zip(base, KEY)],
             "ไม่ตอบเลย": []}
    for n, a in cases.items():
        for part in ("ชุดหลัก", "ชุดยืนยัน"):
            print(n, "·", part, score(a, part, False))
else:
    part = next((a for a in sys.argv[2:] if a.startswith("ชุด")), "ชุดหลัก")
    print(score(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")), part))
