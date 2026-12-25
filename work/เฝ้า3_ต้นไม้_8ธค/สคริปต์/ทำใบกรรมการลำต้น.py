"""ขั้น ก (แผนวัดเฝ้า3.md): ใบกรรมการปิดตาของผลลำต้น + นับผล (ลอกแบบ เฝ้า2_ด่านขนาด_6ธค/แล็บ/ทำใบกรรมการ41.py)

ทำใบ:  python ทำใบกรรมการลำต้น.py ทำ <ชื่อรอบ> …
  - หยิบผลลำต้นของข่าวดี (เฉลยเฝ้า 2 น่าทำ) จาก ../ผล/รอบ<ชื่อ>/ลำต้น/<รหัส>/ (นับลำต้น.py เก็บไว้)
  - ต่อใบ: หัวข่าว ผู้อ่านหลัก คำถามหลัก (จากใบงาน) + คำตอบสั้น + ข้อเท็จจริงทุกข้อ (_ข้อเท็จจริงลำต้น) + ช่องว่างและข้อขัดกัน
    + ที่อยู่ไฟล์ข่าวเต็ม · ไม่บอกรอบ สลับลำดับด้วย seed คงที่ ให้รหัสใหม่ L01…
  - เขียน ../กรรมการ/ใบกรรมการ.md · ../กรรมการ/_ลับ/รหัส.json (กรรมการห้ามเปิด)
นับ:   python ทำใบกรรมการลำต้น.py นับ
  - ใช้ได้ = ใช่ทั้ง 3 ข้อ (ยืนยันเหตุการณ์ · ตอบคำถามหลัก · ไม่ขัดกับข่าวแบบเงียบ) · เห็นต่าง → ../กรรมการ/ผมตัดสิน.json
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
# --ที่=<โฟลเดอร์> ใช้โฟลเดอร์กรรมการอื่น (ชุดวัดใหม่ไม่ทับของเดิม · 8 ธ.ค. แผนแก้ 1 ฉบับ 2 ใช้ กรรมการ_บัญชี)
_at = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--ที่=")), "กรรมการ")
sys.argv = [a for a in sys.argv if not a.startswith("--ที่=")]
R, G = H.parent / "ผล", H.parent / _at
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
LIST = {r["ข่าว"]: r for r in J(H.parent / "ชุดตั้งต้น" / "_รายการ.json")}
Q = ("ยืนยันเหตุการณ์", "ตอบคำถามหลัก", "ไม่ขัดกับข่าวแบบเงียบ")


def section(text, head):
    m = re.search(rf"^## {re.escape(head)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def card(d: Path, k: str) -> list[str]:
    md = (d / f"ผลเจาะ-{k}.md").read_text(encoding="utf-8")
    facts = J(d / f"_ข้อเท็จจริงลำต้น-{k}.json")
    src = facts.get("แหล่ง") or {}
    title = J(d / "ข้อมูลดิบ" / "_data-1.json")["values"]["title"]
    out = [f"- หัวข่าว: {title}", f"- ข่าวเต็ม: {d / 'ข้อมูลดิบ' / f'ข่าวต้นทาง-{k}.md'}",
           f"- ผู้อ่านหลัก: {LIST[k]['ผู้อ่าน']}", f"- คำถามหลัก: {LIST[k]['คำถามหลัก']}", "",
           "**คำตอบสั้นของลำต้น:** " + (section(md, "คำตอบสั้น") or "(ว่าง)"), "", "**ข้อเท็จจริงที่ลำต้นหาได้:**"]
    for f in facts.get("ข้อเท็จจริง") or []:
        s = src.get(f.get("แหล่ง")) or {}
        out.append(f"- {f.get('รหัส')} [{f.get('หัวข้อ')} · {f.get('ชนิด')}] {f.get('ข้อความ')} — แหล่ง: {s.get('ผู้ออกเอกสาร') or '?'}"
                   f" «{s.get('ชื่อเอกสาร') or ''}» {s.get('วันที่เผยแพร่') or ''} · คำยกตรงกับหน้าเว็บ: {f.get('ตรวจคำยก')}")
    if not facts.get("ข้อเท็จจริง"):
        out.append("- (ไม่มี)")
    out += ["", "**ช่องว่างและข้อขัดกันที่ลำต้นจดไว้:**", section(md, "ช่องว่างและข้อขัดกัน") or "(ไม่มี)", ""]
    return out


def make(rounds):
    rows = [(rnd, d.name) for rnd in rounds for d in sorted((R / f"รอบ{rnd}" / "ลำต้น").iterdir())
            if LIST[d.name]["เฉลยเฝ้า2"] == "น่าทำ"]
    random.Random(20261208).shuffle(rows)
    secret, out = {}, ["# ใบกรรมการ: ผลลำต้นของเฝ้า 3", "",
                       "ลำต้นคือทีมค้นเอกสารต้นทาง รับคำถามหลักจากบรรณาธิการ แล้วส่งข้อเท็จจริงที่ยืนยันแล้วต่อให้ทีมเขียน",
                       "ทุกใบตอบ 3 คำถามปิด (เกณฑ์ในคำสั่งงาน) · บางข่าวมีหลายใบ ให้ตัดสินแต่ละใบแยกกัน", ""]
    for i, (rnd, k) in enumerate(rows, 1):
        rid = f"L{i:02d}"
        secret[rid] = {"รอบ": rnd, "ข่าว": k}
        out += [f"## {rid}", *card(R / f"รอบ{rnd}" / "ลำต้น" / k, k)]
    (G / "_ลับ").mkdir(parents=True, exist_ok=True)
    (G / "ใบกรรมการ.md").write_text("\n".join(out), encoding="utf-8")
    (G / "_ลับ" / "รหัส.json").write_text(json.dumps(secret, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ใบกรรมการ {len(rows)} ใบ ({dict(Counter(r for r, _ in rows))}) → {G / 'ใบกรรมการ.md'}")


def count():
    secret = J(G / "_ลับ" / "รหัส.json")
    a, b = ({x["รหัส"]: x for x in J(G / f"กรรมการ-{n}.json")} for n in (1, 2))
    if set(a) != set(secret) or set(b) != set(secret):
        sys.exit(f"กรรมการตอบไม่ครบ: 1 ได้ {len(a)} · 2 ได้ {len(b)} · ต้อง {len(secret)}")
    mine = {x["รหัส"]: x for x in J(G / "ผมตัดสิน.json")} if (G / "ผมตัดสิน.json").exists() else {}
    use = (lambda x: all(x[q] == "ใช่" for q in Q))  # noqa: E731
    verdict, need, by_q = {}, [], Counter()
    for k in secret:
        if use(a[k]) == use(b[k]):
            verdict[k] = use(a[k])
        elif k in mine:
            verdict[k] = mine[k]["ผล"] == "ใช้ได้"
        else:
            need.append(k)
        for q in Q:
            by_q[q] += (a[k][q] == "ไม่ใช่") + (b[k][q] == "ไม่ใช่")
    agree = sum(use(a[k]) == use(b[k]) for k in secret)
    print(f"กรรมการเห็นตรงกัน {agree}/{len(secret)} · ข้อที่ตอบ ไม่ใช่ (รวม 2 ตัว): {dict(by_q)}")
    if need:
        print("ต้องตัดสินเอง (ใส่ใน ../กรรมการ/ผมตัดสิน.json [{รหัส, ผล: ใช้ได้/ใช้ไม่ได้, เหตุผล}]):")
        for k in need:
            print(f"- {k} {secret[k]} · 1: {a[k]} · 2: {b[k]}")
        return
    per = defaultdict(list)
    for k, v in verdict.items():
        per[secret[k]["รอบ"]].append((k, v))
    for rnd, xs in sorted(per.items()):
        ok = sum(v for _, v in xs)
        print(f"- รอบ {rnd}: ลำต้นใช้ได้ {ok}/{len(xs)} = {100 * ok / len(xs):.0f}% · ใช้ไม่ได้: {sorted(secret[k]['ข่าว'] for k, v in xs if not v)}")
    (G / "ผล.json").write_text(json.dumps({k: {**secret[k], "ใช้ได้": v} for k, v in verdict.items()}, ensure_ascii=False, indent=1),
                                encoding="utf-8")


if __name__ == "__main__":
    {"ทำ": lambda: make(sys.argv[2:]), "นับ": count}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
