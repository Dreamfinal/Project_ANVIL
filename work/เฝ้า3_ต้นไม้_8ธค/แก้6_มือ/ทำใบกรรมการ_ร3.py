"""แก้ลำต้น 6 · ทองรอบ 3 · ใบกรรมการปิดตา 12 ใบ ใบละ 3 ใบ (กฎล็อก.md ภาคต่อ) · ลอกจาก ทำใบกรรมการ.py (ทองโลก ร1) · ใช้ card() ของ สคริปต์/ทำใบกรรมการลำต้น.py ไม่แก้สคริปต์

ทำ:  python ทำใบกรรมการ.py ทำ   → กรรมการ/G01…G12/ใบกรรมการ.md · _ลับ/รหัส.json (กรรมการห้ามเปิด)
นับ: python ทำใบกรรมการ.py นับ  → ผลตามเส้นตัดสินที่ล็อกไว้
"""
import hashlib
import importlib.util
import json
import random
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
W = H.parent
FZ = W / "ชุดแช่แข็ง_ลำต้น"
N = W / "กรรมการ_ปิดตา9ธค_2"  # ชื่อกลาง ไม่บอกว่าเป็นงานแก้
GOLD, SOLAR = "767159b5f1", "7596b36dd5"
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
Q = ("ยืนยันเหตุการณ์", "ตอบคำถามหลัก", "ไม่ขัดกับข่าวแบบเงียบ")

_argv = sys.argv
sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("judge_sheet", W / "สคริปต์" / "ทำใบกรรมการลำต้น.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
sys.argv = _argv

NY = "e4359b0b98"
PIECES = {"แก้:ทองโลก": (H / "ฉบับแก้_ร3" / GOLD, GOLD), "แก้:ทองนิวยอร์ก": (H / "ฉบับแก้_ร3" / NY, NY),
          "เดิม:ทองโลก": (FZ / "รอบ3" / GOLD, GOLD), "เดิม:ทองนิวยอร์ก": (FZ / "รอบ3" / NY, NY),
          "คุมทองโลกร2": (FZ / "รอบ2" / GOLD, GOLD), "คุมโซลาร์ร2": (FZ / "รอบ2" / SOLAR, SOLAR)}
HEAD = ["# ใบกรรมการ: ผลลำต้นของเฝ้า 3", "",
        "ลำต้นคือทีมค้นเอกสารต้นทาง รับคำถามหลักจากบรรณาธิการ แล้วส่งข้อเท็จจริงที่ยืนยันแล้วต่อให้ทีมเขียน",
        "ทุกใบตอบ 3 คำถามปิด (เกณฑ์ในคำสั่งงาน) · บางข่าวมีหลายใบ ให้ตัดสินแต่ละใบแยกกัน", ""]


def news_copy(d: Path, k: str) -> Path:
    """ข่าวเต็มสำเนากลาง ชื่อไม่บอกรุ่น · ข่าวเดียวกันต้องเนื้อเดียวกันทุกรอบ"""
    s = d / "ข้อมูลดิบ" / f"ข่าวต้นทาง-{k}.md"
    t = N / "ข่าว" / s.name
    t.parent.mkdir(parents=True, exist_ok=True)
    if t.exists():
        if hashlib.sha256(t.read_bytes()).digest() != hashlib.sha256(s.read_bytes()).digest():
            sys.exit(f"ข่าวเต็มของ {k} ไม่เหมือนกันระหว่างรอบ: {s}")
    else:
        shutil.copyfile(s, t)
    return t


def one_card(name: str) -> list:
    d, k = PIECES[name]
    out = T.card(d, k)
    i = next(i for i, x in enumerate(out) if x.startswith("- ข่าวเต็ม: "))
    out[i] = f"- ข่าวเต็ม: {news_copy(d, k)}"
    return out


def make():
    if (N).exists():
        sys.exit("มีโฟลเดอร์กรรมการแล้ว · ไม่ทับ")
    rng = random.Random(202612093)
    plan = []  # (ชุด, รุ่น, กรรมการคนที่, ใบควบคุม)
    for st in (1, 2, 3):
        plan += [(st, "แก้", 1, "คุมทองโลกร2"), (st, "แก้", 2, "คุมโซลาร์ร2"),
                 (st, "เดิม", 1, "คุมโซลาร์ร2"), (st, "เดิม", 2, "คุมทองโลกร2")]
    names = [f"H{i:02d}" for i in range(1, 13)]
    rng.shuffle(names)
    secret = {}
    for (st, ver, who, ctl), g in zip(plan, names):
        pair = [f"{ver}:ทองโลก", f"{ver}:ทองนิวยอร์ก", ctl]
        rng.shuffle(pair)
        lines = list(HEAD)
        for i, p in enumerate(pair, 1):
            lines += [f"## L{i:02d}", *one_card(p)]
        (N / g).mkdir(parents=True)
        (N / g / "ใบกรรมการ.md").write_text("\n".join(lines), encoding="utf-8")
        secret[g] = {"ชุด": st, "รุ่น": ver, "คนที่": who, **{f"L{i:02d}": p for i, p in enumerate(pair, 1)}}
    (H / "_ลับ").mkdir(exist_ok=True)
    (H / "_ลับ" / "รหัส_ร3.json").write_text(json.dumps(secret, ensure_ascii=False, indent=1), encoding="utf-8")
    for st in (1, 2, 3):
        print(f"ชุด {st}: " + " · ".join(f"{g}={v['รุ่น']}/คน{v['คนที่']}" for g, v in sorted(secret.items()) if v["ชุด"] == st))


def count():
    secret = J(H / "_ลับ" / "รหัส_ร3.json")
    ok = (lambda x: all(x[q] == "ใช่" for q in Q))  # noqa: E731
    res, ctl = {}, []
    for g, v in sorted(secret.items()):
        f = N / g / "กรรมการ.json"
        if not f.exists():
            continue
        ans = {x["รหัส"]: x for x in J(f)}
        for lid in ("L01", "L02", "L03"):
            who = v[lid]
            x = ans[lid]
            row = (g, who, ok(x), [q for q in Q if x[q] != "ใช่"], x.get("เหตุผล", ""))
            if who.startswith("คุม"):
                ctl.append(row)
            else:
                ver, story = who.split(":")
                res.setdefault((story, v["ชุด"]), {}).setdefault(ver, []).append(row)
    better = {}
    for st in sorted(res):
        fx, og = res[st].get("แก้", []), res[st].get("เดิม", [])
        full = len(fx) == 2 and len(og) == 2
        up = full and all(r[2] for r in fx) and not any(r[2] for r in og)
        better[st[0]] = better.get(st[0], 0) + up
        print(f"{st[0]} ชุด {st[1]}: แก้ {[('ผ่าน' if r[2] else 'ตก ' + ','.join(r[3])) for r in fx]} · เดิม {[('ผ่าน' if r[2] else 'ตก ' + ','.join(r[3])) for r in og]}"
              f" → {'ดีขึ้น' if up else ('ยังไม่ครบ' if not full else 'ไม่ดีขึ้น')}")
    print(f"ใบควบคุม: ผ่าน {sum(r[2] for r in ctl)}/{len(ctl)} · ตก: {[(r[0], r[1], r[3]) for r in ctl if not r[2]]}")
    print(f"ชุดที่ดีขึ้นรายใบ {better} (เส้น: ≥2 จาก 3 ต่อใบ และใบควบคุมผ่านเหมือนเดิม)")
    for st in sorted(res):
        for who in ("แก้", "เดิม"):
            for r in res[st].get(who, []):
                print(f"  {st[0]} ชุด{st[1]} {who} {r[0]}: {r[4]}")


if __name__ == "__main__":
    {"ทำ": make, "นับ": count}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
