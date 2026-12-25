"""เช็กความแม่นของด่านขนาดรุ่นแยกสถานะ (เกิดแล้ว · ตัดสินใจทำแล้ว · ตอบหลายแถวต่อกลุ่มได้) กับ 13 ข่าวที่ไปถึงด่านขนาดในแล็บขั้น 2

ขาเข้าล็อกไว้แบบเดียวกับลองTerra.py (คำตอบ 4.1ข และ 2.0ก รอบก่อน) · ถาม 2.0ข ใหม่ 1 รอบ · Luna high
เทียบกรรมการภายนอก 2 ตัวชุดเดิม (กรรมการ/กรรมการ-1/2.json · 27 กลุ่ม) กับผลด่านขนาดรอบก่อน (ผล/<รหัส>/ผล.json)
ออก: ผล_แยกสถานะ_ทั้งชุด/ · ตารางพิมพ์ออกจอ
รัน: cd work/เฝ้า2_ด่านขนาด_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองด่านขนาด_แยกสถานะ.py
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.argv = [sys.argv[0], "แยกสถานะ"]
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import ลองTerra as L  # noqa: E402

J = (lambda p: json.loads(p.read_text(encoding="utf-8")))
L.OUT = H / "ผล_แยกสถานะ_ทั้งชุด"
old = {r["fid"]: r for r in J(H / "ผล" / "ทั้งหมด.json")}
L.NEWS = {fid: nv_dir.parent.parent.name for fid, _, nv_dir in L.w2.news_list() if old[fid]["ผล"] in ("ผ่าน", "จอด")}

a = {x["รหัส"]: x["ผล"] for x in J(H / "กรรมการ" / "กรรมการ-1.json")}
b = {x["รหัส"]: x["ผล"] for x in J(H / "กรรมการ" / "กรรมการ-2.json")}
agree = [k for k in a if (a[k] == "ตรง") == (b[k] == "ตรง")]
good = {k for k in agree if a[k] == "ตรง"}


def score(name: str, keep) -> None:
    kept = [k for k in agree if keep(k)]
    right = sum(keep(k) == (k in good) for k in agree)
    print(f"| {name} | {len(kept)} | {sum(k in good for k in kept)} | {sum(k not in good for k in kept)} | "
          f"{sum(keep(k) for k in good)}/{len(good)} | {right}/{len(agree)} ({100 * right / len(agree):.0f}%) |")


if __name__ == "__main__":
    L.OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(lambda f: L.job(("gate", f, "Luna", 1)), list(L.NEWS)))
    (L.OUT / "ทั้งหมด.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    new = {r["fid"]: set(r.get("ผ่าน") or []) for r in rows}
    was = {f: set(r.get("ผ่าน") or []) for f, r in old.items()}
    print(f"กรรมการเห็นตรงกัน {len(agree)}/{len(a)} กลุ่ม · ตรง {len(good)}")
    print("| ด่าน | เก็บ | ในที่เก็บ ตรง | ในที่เก็บ ไกล/ขยะ | ของดีที่เก็บได้ | ตัดสินถูก |\n|---|---|---|---|---|---|")
    score("ไม่มีด่าน", lambda k: True)
    score("ด่านขนาด รอบก่อน", lambda k: k.split(":")[1] in was.get(k.split(":")[0], set()))
    score("ด่านขนาด แยกสถานะ", lambda k: k.split(":")[1] in new.get(k.split(":")[0], set()))
    for k in agree:
        f, g = k.split(":")
        if (g in was.get(f, set())) != (g in new.get(f, set())):
            print("  เปลี่ยน", k, "รอบก่อน", "เก็บ" if g in was.get(f, set()) else "ตัด", "→", "เก็บ" if g in new.get(f, set()) else "ตัด",
                  "· กรรมการ", "ตรง" if k in good else "ไม่ตรง")
    print("token", sum(r.get("tokens", 0) for r in rows), "· ตอบใหม่", sum(r.get("ตอบใหม่", 0) for r in rows))
