"""ชุดแช่แข็งลำต้น 42 ใบ (9 ธ.ค. · คุณTop สั่งทำก่อนวางแผนกรุ๊ปแก่นข่าว)

ตัวเลขลำต้นจบที่ 79/86/71 นับจากชิ้น 2 แหล่ง:
  - ผล/รอบเขียนรอบN    (แก้ 2 · กรรมการ_เขียน)
  - ผล/รอบซ่อมเขียนรอบN (แก้ 3 · 3ก · 11 ชิ้นที่ข้อเท็จจริงเปลี่ยน · กรรมการ_ซ่อม) ใช้แทนชิ้นเดียวกันของรอบเขียน
ไม่ใช้ชิ้นจาก รอบด่าน* / รอบค้นเพิ่ม* (ไม่อยู่บนสายหลัก)

ตรวจ (ไม่เรียก AI ไม่แตะแล็บ):
  1. ทุกใบมีชิ้นอยู่จริง ไฟล์หลักครบ
  2. ใบกรรมการที่สร้างใหม่จากไฟล์ตอนนี้ ตรงกับใบที่กรรมการเห็นทุกตัวอักษร (ชิ้นไม่ถูกเขียนทับหลังตัดสิน)
  3. ชิ้นซ่อม 11 ชิ้น ต่างจากชิ้นเดิมเฉพาะไฟล์ที่ควรต่าง
  4. ชิ้นที่ไม่ได้ซ่อม ข้อเท็จจริงไม่เปลี่ยนเมื่อผ่าน 3ก (อ่านจาก ผล/ซ่อมชุดคนเขียน.out.txt)
  5. นับต่อรอบได้ 11/12/10 ตรงกับที่รายงาน
แล้วคัดลอกชิ้นไป ../ชุดแช่แข็ง_ลำต้น/รอบN/<ข่าว>/ พร้อม _รายการ.json (ป้าย ใช้ได้ / เสีย + sha256 ทุกไฟล์)

  python ชุดแช่แข็งลำต้น.py          ตรวจอย่างเดียว
  python ชุดแช่แข็งลำต้น.py --go     ตรวจ แล้วคัดลอก (ไม่ทับ ถ้ามีโฟลเดอร์ปลายทางอยู่แล้วจะหยุด)
"""
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
B = H.parent
GO = "--go" in sys.argv[1:]
sys.argv = [sys.argv[0]]  # โมดูลใบกรรมการอ่าน sys.argv ตอน import: ให้มันใช้ค่าเริ่มต้น
# import ชื่อไทยตรงๆ ไม่ได้ (Python แปลง "ำ" เป็น "ํา" ในชื่อโมดูล) จึงโหลดจากไฟล์
_spec = importlib.util.spec_from_file_location("judge_sheet", H / "ทำใบกรรมการลำต้น.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

J = T.J
LIST = T.LIST
Q = T.Q
OUT = B / "ชุดแช่แข็ง_ลำต้น"
EXPECT = {1: 11, 2: 12, 3: 10}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def files(d: Path) -> dict[str, str]:
    return {p.relative_to(d).as_posix(): sha(p) for p in sorted(d.rglob("*")) if p.is_file()}


def judge(folder: str):
    G = B / folder
    secret = J(G / "_ลับ" / "รหัส.json")
    res = J(G / "ผล.json")
    a, b = ({x["รหัส"]: x for x in J(G / f"กรรมการ-{n}.json")} for n in (1, 2))
    mine = {x["รหัส"]: x for x in J(G / "ผมตัดสิน.json")} if (G / "ผมตัดสิน.json").exists() else {}
    sheet = (G / "ใบกรรมการ.md").read_text(encoding="utf-8")
    by = {}
    for lid, s in secret.items():
        by[(s["รอบ"], s["ข่าว"])] = {"กรรมการ": folder, "รหัส": lid, "ใช้ได้": res[lid]["ใช้ได้"],
                                     "กรรมการ1": a[lid], "กรรมการ2": b[lid], "ผมตัดสิน": mine.get(lid),
                                     "ใบ": T.section(sheet, lid)}
    return by


def unchanged_by_3k() -> dict[int, set]:
    """ชิ้นที่ 3ก ไม่เปลี่ยนข้อเท็จจริง ต่อรอบ (จาก ผล/ซ่อมชุดคนเขียน.out.txt)"""
    txt = (B / "ผล" / "ซ่อมชุดคนเขียน.out.txt").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^## บัญชีรอบ(\d)\n(.*?)(?=^## |\Z)", txt, re.S | re.M):
        same = set()
        for line in m.group(2).splitlines():
            x = re.match(r"- (\w{10}): ข้อเท็จจริง (\d+) → (\d+) · ตัด \d+ → \d+ · ซ่อม (\d+) · ได้เพิ่ม (\d+) · หาย (\d+)", line)
            if x and x.group(2) == x.group(3) and x.group(4) == x.group(5) == x.group(6) == "0":
                same.add(x.group(1))
        out[int(m.group(1))] = same
    return out


def main():
    bad = []
    J1, J2 = judge("กรรมการ_เขียน"), judge("กรรมการ_ซ่อม")
    same3k = unchanged_by_3k()
    want = sorted(k for k, r in LIST.items() if r["เฉลยเฝ้า2"] == "น่าทำ")
    skip = sorted(k for k, r in LIST.items() if r["เฉลยเฝ้า2"] != "น่าทำ")
    rows = []
    for n in (1, 2, 3):
        fixed = B / "ผล" / f"รอบซ่อมเขียนรอบ{n}" / "ลำต้น"
        fixed_ids = {d.name for d in fixed.iterdir()} if fixed.exists() else set()
        for k in want:
            if k in fixed_ids:
                d, j, src = fixed / k, J2.get((f"ซ่อมเขียนรอบ{n}", k)), f"ซ่อมเขียนรอบ{n}"
                old = B / "ผล" / f"รอบเขียนรอบ{n}" / "ลำต้น" / k
                fa, fb = files(old), files(d)
                diff = sorted(p for p in set(fa) | set(fb) if fa.get(p) != fb.get(p))
                allowed = {f"_ข้อเท็จจริงลำต้น-{k}.json", f"ผลเจาะ-{k}.md", f"_ข้อเท็จจริงคัด-{k}.json"}
                # คนเขียนส่งต่อเฉพาะหน้าต้นฉบับที่ข้อเท็จจริงอ้าง: ชิ้นซ่อมได้ข้อเพิ่ม จึงมีหน้าเพิ่ม (ตรวจกับขาเข้าข้างล่าง)
                extra = [p for p in diff if p not in allowed and not p.startswith("ต้นฉบับ/")]
                if extra:
                    bad.append(f"รอบ {n} {k}: ชิ้นซ่อมต่างจากชิ้นเดิมเกินไฟล์ข้อเท็จจริง/ผลเจาะ: {extra[:6]}")
            else:
                d, j, src = B / "ผล" / f"รอบเขียนรอบ{n}" / "ลำต้น" / k, J1.get((f"เขียนรอบ{n}", k)), f"เขียนรอบ{n}"
                if k not in same3k.get(n, set()):
                    bad.append(f"รอบ {n} {k}: ไม่ได้ซ่อม แต่บันทึก 3ก ไม่ได้บอกว่าข้อเท็จจริงเหมือนเดิม")
            inp = B / "ชุดคนเขียน" / (f"ซ่อมบัญชีรอบ{n}" if "ซ่อม" in src else f"บัญชีรอบ{n}") / k
            if not inp.exists():
                bad.append(f"รอบ {n} {k}: ไม่มีขาเข้าของคนเขียน {inp.relative_to(B)}")
            else:
                fi, fo = files(inp), files(d)
                odd = [p for p in fo if p.startswith("ต้นฉบับ/") and fi.get(p) != fo[p]]
                if odd:
                    bad.append(f"รอบ {n} {k}: หน้าต้นฉบับไม่ตรงกับขาเข้าของคนเขียน: {odd[:4]}")
            if j is None:
                bad.append(f"รอบ {n} {k}: ไม่มีคำตัดสินของกรรมการ ({src})")
                continue
            need = [f"ผลเจาะ-{k}.md", f"_ข้อเท็จจริงลำต้น-{k}.json", f"ใบงาน-{k}.md", "ข้อมูลดิบ/_data-1.json"]
            miss = [p for p in need if not (d / p).exists()]
            if miss:
                bad.append(f"รอบ {n} {k}: ไฟล์ขาด {miss}")
                continue
            card = "\n".join(T.card(d, k)).strip()
            if card != j["ใบ"]:
                bad.append(f"รอบ {n} {k}: ใบกรรมการที่สร้างจากไฟล์ตอนนี้ ไม่ตรงกับใบที่กรรมการเห็น ({j['กรรมการ']} {j['รหัส']})")
            no_q = sorted({q for g in ("กรรมการ1", "กรรมการ2") for q in Q if j[g][q] == "ไม่ใช่"})
            rows.append({"รอบ": n, "ข่าว": k, "หัวข่าว": J(d / "ข้อมูลดิบ" / "_data-1.json")["values"]["title"],
                         "ป้าย": "ใช้ได้" if j["ใช้ได้"] else "เสีย", "ที่มา": f"ผล/รอบ{src}/ลำต้น/{k}",
                         "กรรมการ": f"{j['กรรมการ']} {j['รหัส']}",
                         "กรรมการเห็นตรงกัน": all(j["กรรมการ1"][q] == j["กรรมการ2"][q] for q in Q) or
                         (all(j["กรรมการ1"][q] == "ใช่" for q in Q) == all(j["กรรมการ2"][q] == "ใช่" for q in Q)),
                         "ผมตัดสิน": bool(j["ผมตัดสิน"]), "ข้อที่กรรมการตอบไม่ใช่": no_q,
                         "เหตุผลกรรมการ1": j["กรรมการ1"]["เหตุผล"], "เหตุผลกรรมการ2": j["กรรมการ2"]["เหตุผล"],
                         "_d": d})
    print(f"ใบที่นับ {len(rows)} (ข่าวน่าทำ {len(want)} × 3 รอบ) · ข่าวที่เฉลยเฝ้า2 ว่าไม่ทำ ไม่นับ: {skip}")
    for n in (1, 2, 3):
        r = [x for x in rows if x["รอบ"] == n]
        ok = sum(x["ป้าย"] == "ใช้ได้" for x in r)
        flag = "ตรง" if ok == EXPECT[n] else f"ไม่ตรง (รายงานไว้ {EXPECT[n]})"
        print(f"- รอบ {n}: ใช้ได้ {ok}/{len(r)} = {100 * ok / len(r):.0f}% · {flag}")
        if ok != EXPECT[n]:
            bad.append(f"รอบ {n} นับได้ {ok} ไม่ตรงกับที่รายงาน {EXPECT[n]}")
    print(f"- ชิ้นจากรอบซ่อม (3ก): {sum('ซ่อม' in x['ที่มา'] for x in rows)} · ชิ้นจากรอบค้นเพิ่ม/รอบด่าน: "
          f"{sum(('ค้นเพิ่ม' in x['ที่มา']) or ('ด่าน' in x['ที่มา']) for x in rows)}")
    print("\nใบเสีย:")
    for x in rows:
        if x["ป้าย"] == "เสีย":
            print(f"- รอบ {x['รอบ']} {x['ข่าว']} {x['หัวข่าว'][:50]} · ไม่ใช่: {x['ข้อที่กรรมการตอบไม่ใช่']} · {x['กรรมการ']}")
    print("\nผลตรวจ:", "ผ่านทุกข้อ" if not bad else f"เจอ {len(bad)} ข้อ")
    for b in bad:
        print("  !", b)
    if bad or not GO:
        return
    if OUT.exists():
        sys.exit(f"มี {OUT} อยู่แล้ว ไม่ทับ")
    man = []
    for x in rows:
        dst = OUT / f"รอบ{x['รอบ']}" / x["ข่าว"]
        shutil.copytree(x["_d"], dst)
        if files(dst) != files(x["_d"]):
            sys.exit(f"คัดลอกไม่ตรง: {dst}")
        man.append({**{k: v for k, v in x.items() if k != "_d"}, "sha256": files(dst)})
    (OUT / "_รายการ.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nคัดลอก {len(man)} ชิ้น → {OUT} · รายการ + sha256 → {OUT / '_รายการ.json'}")


main()
