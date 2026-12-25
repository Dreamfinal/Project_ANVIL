"""ตัววัด ข (ใบงานใช้ได้) ของ แผน_วัดและแช่แข็งเฝ้า2.md ข้อ 3: ทำใบกรรมการแบบปิดตา + นับผล

ทำใบ:  python ทำใบกรรมการ41.py ทำ <ชื่อรอบ> …
  - หยิบใบงานของข่าวที่เฉลยว่าน่าทำ จาก ชุด41/รอบ<ชื่อ>/ใบงาน/ (นับ41.py สำรองไว้) · คัดแค่ หมวด ผู้อ่านหลัก ทำไมต้องรู้ คำถามหลัก
  - สลับลำดับ (seed คงที่) ให้รหัสใหม่ J01… ไม่บอกรอบหรือรุ่น · ใบเดียวกันส่งกรรมการทั้ง 2 ตัว
  - เขียน กรรมการ41/ใบกรรมการ.md (กรรมการอ่าน) · กรรมการ41/_ลับ/รหัส.json (รหัส → รอบ ข่าว · กรรมการห้ามเปิด)
นับ:   python ทำใบกรรมการ41.py นับ
  - อ่าน กรรมการ41/กรรมการ-1.json กับ กรรมการ-2.json (+ ผมตัดสิน.json ถ้ามี) · ใช้ได้ = ใช่ทั้ง 3 ข้อ
  - เห็นต่างกันว่าใช้ได้ไหม → ต้องอยู่ใน ผมตัดสิน.json ไม่งั้นพิมพ์รายการให้ตัดสิน
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
S = H / "ชุด41"
ARGS = sys.argv[1:]
G = H / "กรรมการ41"  # --ที่ <โฟลเดอร์> = ใบกรรมการชุดอื่น (รอบแก้ 1: กรรมการ41_แก้1) · ไม่ใส่ = ชุดตั้งต้น
if "--ที่" in ARGS:
    i = ARGS.index("--ที่")
    G = H / ARGS[i + 1]
    del ARGS[i:i + 2]
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
KEY = J(S / "เฉลย.json")["เฉลย"]
TITLE = {p["data"]["folder"]: p["data"]["values"]["title"] for p in J(S / "pieces.json")}
CATS = ("central-bank · economic-data · economy · forex · commodity · stock-market · stocks · crypto · investment · "
        "geopolitics · people")


def section(text, head):
    m = re.search(rf"^## {re.escape(head)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def card(path):
    t = path.read_text(encoding="utf-8")
    cat = re.search(r"^- category: *(.+)$", t, re.M)
    reader = section(t, "ผู้อ่านหลัก")
    who = next((ln.strip() for ln in reader.splitlines() if ln.strip() and not ln.startswith("(")), "")
    why = re.search(r"^ทำไมผู้อ่านหลักต้องรู้: *(.+)$", reader, re.M)
    main = re.search(r"^คำถามหลัก: *(.+)$", t, re.M)
    if not (cat and who and why and main):
        sys.exit(f"อ่านใบงานไม่ได้ครบ: {path}")
    return {"หมวด": cat.group(1).strip(), "ผู้อ่านหลัก": who, "ทำไม": why.group(1).strip(), "คำถามหลัก": main.group(1).strip()}


def make(rounds):
    rows = []
    for rnd in rounds:
        for d in sorted((S / f"รอบ{rnd}" / "ใบงาน").iterdir()):
            if KEY.get(d.name):
                rows.append({"รอบ": rnd, "ข่าว": d.name, **card(d / f"ใบงาน-{d.name}.md")})
    random.Random(20261207).shuffle(rows)
    secret, out = {}, ["# ใบกรรมการ: ใบงานของเฝ้า 2 (ตัววัด ข)", "",
                       f"ทุกใบตอบ 3 คำถามปิด (เกณฑ์ในคำสั่งงาน) · หมวดที่เลือกได้ 11 หมวด: {CATS}",
                       "ข่าวเต็มอยู่ที่ไฟล์ที่บอกใต้หัวข่าว · บางข่าวมีหลายใบ ให้ตัดสินแต่ละใบแยกกัน ไม่ต้องเทียบกัน", ""]
    for i, r in enumerate(rows, 1):
        rid = f"J{i:02d}"
        secret[rid] = {"รอบ": r["รอบ"], "ข่าว": r["ข่าว"]}
        out += [f"## {rid} · {TITLE[r['ข่าว']]}", f"ข่าวเต็ม: {S / 'ชิ้น' / r['ข่าว'] / ('ข่าวต้นทาง-' + r['ข่าว'] + '.md')}",
                f"- หมวด: {r['หมวด']}", f"- ผู้อ่านหลัก: {r['ผู้อ่านหลัก']}", f"- ทำไมผู้อ่านหลักต้องรู้: {r['ทำไม']}",
                f"- คำถามหลัก: {r['คำถามหลัก']}", ""]
    (G / "_ลับ").mkdir(parents=True, exist_ok=True)
    (G / "ใบกรรมการ.md").write_text("\n".join(out), encoding="utf-8")
    (G / "_ลับ" / "รหัส.json").write_text(json.dumps(secret, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ใบกรรมการ {len(rows)} ใบ ({dict(Counter(r['รอบ'] for r in rows))}) → {G / 'ใบกรรมการ.md'}")


def count():
    secret = J(G / "_ลับ" / "รหัส.json")
    a, b = ({x["รหัส"]: x for x in J(G / f"กรรมการ-{n}.json")} for n in (1, 2))
    if set(a) != set(secret) or set(b) != set(secret):
        sys.exit(f"กรรมการตอบไม่ครบ: 1 ได้ {len(a)} · 2 ได้ {len(b)} · ต้อง {len(secret)}")
    mine = {x["รหัส"]: x for x in J(G / "ผมตัดสิน.json")} if (G / "ผมตัดสิน.json").exists() else {}
    use = (lambda x: all(x[q] == "ใช่" for q in ("ผู้อ่านจริง", "คำถามตรงเงิน", "หมวดถูก")))  # noqa: E731
    verdict, need, by_q = {}, [], Counter()
    for k in secret:
        if use(a[k]) == use(b[k]):
            verdict[k] = use(a[k])
        elif k in mine:
            verdict[k] = mine[k]["ผล"] == "ใช้ได้"
        else:
            need.append(k)
        for q in ("ผู้อ่านจริง", "คำถามตรงเงิน", "หมวดถูก"):
            by_q[q] += (a[k][q] == "ไม่ใช่") + (b[k][q] == "ไม่ใช่")
    agree = sum(use(a[k]) == use(b[k]) for k in secret)
    print(f"กรรมการเห็นตรงกัน {agree}/{len(secret)} · ข้อที่ตอบ ไม่ใช่ (รวม 2 ตัว): {dict(by_q)}")
    if need:
        print("ต้องตัดสินเอง (ใส่ใน กรรมการ41/ผมตัดสิน.json [{รหัส, ผล: ใช้ได้/ใช้ไม่ได้, เหตุผล}]):")
        for k in need:
            print(f"- {k} {secret[k]} · 1: {a[k]} · 2: {b[k]}")
        return
    per = defaultdict(list)
    for k, v in verdict.items():
        per[secret[k]["รอบ"]].append((k, v))
    for rnd, xs in sorted(per.items()):
        ok = sum(v for _, v in xs)
        print(f"- รอบ {rnd}: ใบงานใช้ได้ {ok}/{len(xs)} = {100 * ok / len(xs):.0f}%"
              f" · ใช้ไม่ได้: {[secret[k]['ข่าว'] for k, v in xs if not v]}")
    (G / "ผล.json").write_text(json.dumps({k: {**secret[k], "ใช้ได้": v} for k, v in verdict.items()}, ensure_ascii=False, indent=1),
                                encoding="utf-8")


if __name__ == "__main__":
    if ARGS[:1] == ["ทำ"]:
        make(ARGS[1:])
    elif ARGS[:1] == ["นับ"]:
        count()
    else:
        sys.exit("python ทำใบกรรมการ41.py [--ที่ <โฟลเดอร์>] ทำ <รอบ> … | นับ")
