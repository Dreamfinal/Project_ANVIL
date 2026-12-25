"""เช็กความแม่นของกล่อง 4.1ข รุ่น 2.2 (แยกคำถาม สถานะ เป็น เกิดแล้ว · ตัดสินใจทำแล้ว) กับข่าวชุด 2 และชุด 3 (6 ธ.ค. 2569)

รันใหม่เฉพาะข่าวที่คำตอบรอบก่อนมีการขยับที่สถานะไม่ใช่ "เกิดแล้ว" (ข่าวที่การแยกคำถามเปลี่ยนผลได้) · Luna high
เทียบกับกรรมการภายนอก 2 ตัวชุดเดิม บนข่าวชุดเดียวกัน: กล่องรอบก่อน (ชุด2 = รุ่น 2 · ชุด3 = รุ่น 2.1) กับรุ่น 2.2
ออก: ชุด2/ผล_แยกสถานะ/ · ชุด3/ผล_แยกสถานะ/ · ตารางพิมพ์ออกจอ
รัน: cd work/เฝ้า1_ด่านประตู_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองแยกสถานะ.py
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.argv = [sys.argv[0], "ชุด2"]
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import ลองด่าน as nv  # noqa: E402

J = (lambda p: json.loads(p.read_text(encoding="utf-8")))


def borderline(s: str) -> list[str]:
    out = []
    for d in sorted((H / s / "ผล").iterdir()):
        ks = sorted(d.glob("ด่าน-*.answer.json")) if d.is_dir() else []
        if ks and any(m["สถานะ"] != "เกิดแล้ว" for m in json.loads(ks[-1].read_text(encoding="utf-8-sig"))["record"]["การขยับ"]):
            out.append(d.name)
    return out


def judged(s: str) -> tuple[list[str], set[str]]:
    a = {x["รหัส"]: x["ผล"] for x in J(H / s / "กรรมการ" / "กรรมการ-1.json")}
    b = {x["รหัส"]: x["ผล"] for x in J(H / s / "กรรมการ" / "กรรมการ-2.json")}
    agree = [k for k in a if (a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ")]
    return agree, {k for k in agree if a[k] != "ไม่ทำ"}


SEND = ("คิวก", "คิวข", "คิวรอ")
if __name__ == "__main__":
    print("| ชุด | กล่อง | ข่าว | ส่งต่อ | ในที่ส่ง น่าทำ | ของดีที่ส่งได้ | ตัดสินถูก |\n|---|---|---|---|---|---|---|")
    for s in ("ชุด2", "ชุด3"):
        nv.NEWS, nv.OUT = H / s / "ข่าว", H / s / "ผล_แยกสถานะ"
        nv.OUT.mkdir(exist_ok=True)
        trend = (H / s / "ผล" / "_ลำดับเทรนด์ตอนรัน.md").read_text(encoding="utf-8")  # Note ตัวเดียวกับรอบก่อน
        fids = borderline(s)
        with ThreadPoolExecutor(8) as ex:
            rows = list(ex.map(lambda f: nv.one(f, trend), fids))
        (nv.OUT / "ทั้งหมด.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        old = {r["fid"]: r["card"] for r in J(H / s / "ผล" / "ทั้งหมด.json")}
        new = {r["fid"]: r["card"] for r in rows}
        agree, good = judged(s)
        keys = [k for k in agree if k in new]
        for name, cards in (("ก่อน", old), ("2.2", new)):
            kept = [k for k in keys if cards[k] in SEND]
            right = sum((cards[k] in SEND) == (k in good) for k in keys)
            print(f"| {s} | {name} | {len(keys)} | {len(kept)} | {sum(k in good for k in kept)} | "
                  f"{sum(k in good for k in kept)}/{sum(k in good for k in keys)} | {right}/{len(keys)} |")
        changed = [(k, old[k], new[k], "น่าทำ" if k in good else "ไม่ทำ" if k in agree else "กรรมการไม่ตรงกัน")
                   for k in new if old[k] != new[k]]
        (nv.OUT / "_บัตรที่เปลี่ยน.json").write_text(json.dumps(changed, ensure_ascii=False, indent=1), encoding="utf-8")
        for c in changed:
            print("  เปลี่ยน", *c)
    print("token", sum(t["tokens"] or 0 for s in ("ชุด2", "ชุด3") for r in J(H / s / "ผล_แยกสถานะ" / "ทั้งหมด.json") for t in r["tries"]))
