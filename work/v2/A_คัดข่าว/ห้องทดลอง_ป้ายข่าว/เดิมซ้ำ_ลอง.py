"""ขั้น 3 (ฐานเทียบ): ถาม 4.1ก เช็กเรื่องซ้ำ ตัวที่ใช้อยู่ (AI อ่านรายการเต็ม) ซ้ำอีกครั้ง กับงานเดียวกับ เทียบ_ลอง.py
เพื่อดูว่าวิธีเดิมเองตอบแกว่งแค่ไหนกับข่าวชุดนี้ (ถ้าวิธีเดิมก็แกว่งเท่ากัน = ต่างที่ AI ไม่ใช่ที่ตัวดึง)
งาน: คู่เฉลยทุกคู่ + งานที่ 4.1ค ตอบต่างจากเดิม (จาก ผล_เทียบ.json) · Note = รายการเดิมที่ AI เห็นตอนนั้นทุกตัวอักษร (ไม่มีป้าย)
ผล: เดิมซ้ำ/<รหัส>/ · ผล_เดิมซ้ำ.json
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "ห้องทดลอง_2โต๊ะ"))
from ลอง import ask_ai, lab_job, rules_run  # noqa: E402

BOX = H.parent / "ใหม่" / "4.1ก เช็กเรื่องซ้ำ"
RULES, SCHEMA = BOX / "เช็กซ้ำ.rules.py", BOX / "เช็กซ้ำ.schema.json"
PORTS = ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"]
TH = timezone(timedelta(hours=7))
OUT = H / "เดิมซ้ำ"
data = json.loads((H / "ชุดสอบ.json").read_text(encoding="utf-8"))
new = {r["code"]: r for r in json.loads((H / "ผล_เทียบ.json").read_text(encoding="utf-8"))}


def one(case: dict) -> dict:
    files = {f.name: f.read_bytes() for f in sorted((H / "ข่าว" / case["code"]).iterdir()) if f.is_file()}
    now = datetime.now(TH)
    n = len(case["recent"])
    sent = "# ข่าวที่ส่งต่อแล้ว v2\n\n(ห้องทดลอง)\n\n" + "".join(
        f"- {now - timedelta(minutes=n - i + 5):%Y-%m-%d %H:%M} [{c}] {t}\n" for i, (c, t) in enumerate(case["recent"].items()))
    d = OUT / case["code"]
    for _ in range(3):
        lab_job(d, RULES, SCHEMA, PORTS, files, {"ข่าวที่ส่งต่อแล้ว v2": (sent, True), "ผลคัดข่าว v2": ("", True)})
        b = rules_run(d, RULES, "before")
        if "error" in b:
            return {"code": case["code"], "error": b["error"]}
        try:
            a, tok, sec = ask_ai(d, "4.1ก เช็กเรื่องซ้ำ", PORTS, BOX, SCHEMA, b)
        except Exception as e:  # noqa: BLE001
            last = str(e)
            continue
        r = rules_run(d, RULES, "after")
        if "error" in r and r.get("retry"):
            last = r["error"]
            continue
        rec = a["record"]
        return {"code": case["code"], "same": rec["เรื่องเดียวกับ"], "new": rec["มีอะไรใหม่"], "dup": r.get("port") == "ซ้ำ",
                "tokens": tok, "sec": round(sec, 1)}
    return {"code": case["code"], "error": last}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    differ = {c for c, r in new.items() if "error" not in r and (r["dup"] != r["old_dup"] or r["same"] != r["old_same"])}
    todo = [c for c in data["cases"] if c["same"] or c["code"] in differ]
    print(f"ถามวิธีเดิมซ้ำ {len(todo)} งาน", flush=True)
    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(one, todo))
    (H / "ผล_เดิมซ้ำ.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    kind = lambda dup, same: "ซ้ำ" if dup else ("ต่อเนื่อง" if same else "ไม่ซ้ำ")  # noqa: E731
    flip_old = flip_new = 0
    for c, r in zip(todo, rows):
        nr = new[c["code"]]
        first = kind(bool(c["same"]) and not c["new"], c["same"])
        again = kind(r.get("dup"), r.get("same")) if "error" not in r else "พัง"
        tag = kind(nr.get("dup"), nr.get("same"))
        flip_old += (again, r.get("same")) != (first, c["same"])
        flip_new += (tag, nr.get("same")) != (first, c["same"])
        print(f"{c['code']} ครั้งแรก {first} {c['same']} · เดิมถามซ้ำ {again} {r.get('same')} · ป้ายข่าว {tag} {nr.get('same')} · {c['title'][:45]}")
    print(f"\nต่างจากครั้งแรก: วิธีเดิมถามซ้ำ {flip_old}/{len(todo)} · วิธีป้ายข่าว {flip_new}/{len(todo)}")
    ok = [r for r in rows if "error" not in r]
    print(f"วิธีเดิม token เฉลี่ย {sum(r['tokens'] or 0 for r in ok) / max(1, len(ok)):,.0f} · เวลาเฉลี่ย {sum(r['sec'] for r in ok) / max(1, len(ok)):.1f} วิ")
