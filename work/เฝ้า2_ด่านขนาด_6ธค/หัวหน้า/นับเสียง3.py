"""นับผลรุ่น 3 (ลองเสียง3.py) เทียบคำสั่งจริงของ 2.0ค รุ่น 2 ในแล็บ ชิ้นเดียวกัน · เขียน ผล3/สรุป.md
เกณฑ์ (แผนลงผังหัวหน้า.md): ข่าวยากไม่ถูกส่งไปเจาะ ≥ 4/5 ทุกรอบ · ข่าวดีถูกพักผิด ≤ 1 ต่อรอบ
ข่าวยาก 5 ข่าวเดิม · ผลไม้ (6064b568e5) นับแยก เพราะกรรมการให้ใบงานผ่านทุกใบ (หัวหน้าถูกที่ส่งไปเจาะ)
รัน: PYTHONIOENCODING=utf-8 python นับเสียง3.py
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

H = Path(__file__).resolve().parent
S = H.parent / "แล็บ" / "ชุด41"
res = json.loads((H / "ผล3" / "ทั้งหมด.json").read_text(encoding="utf-8"))
KEY = json.loads((S / "เฉลย.json").read_text(encoding="utf-8"))["เฉลย"]
TITLE = {p["data"]["folder"]: p["data"]["values"]["title"] for p in json.loads((S / "pieces.json").read_text(encoding="utf-8"))}
HARD = {"275ff1e9f2", "6a51464666", "c5e6c47ca7", "b84d2c7dbf", "6064b568e5"}
SHORTN = {"ใบงาน": "เจาะ", "2.0ค หัวหน้าพัก": "พัก", "2.0ค เขียนสั้น": "สั้น"}
lab = {f"รอบ{i}": {k: SHORTN.get(v, v) for k, v in json.loads((S / f"รอบหัวหน้ารอบ{i}" / "ผล.json").read_text(encoding="utf-8"))["ที่"].items()}
       for i in (1, 2, 3)}
group = (lambda k: "ยาก" if k in HARD else ("ดี" if KEY[k] else "ทิ้ง"))  # noqa: E731

out = ["# ผลทดลองเสียงในหัวหัวหน้า รุ่น 3 (ชิ้นจริงจากแล็บ 3 รอบ)", "",
       f"- {len(res)} ชิ้น · Luna high · token รวม {sum(r['token'] for r in res):,} · เฉลี่ย {sum(r['token'] for r in res) // len(res):,} ต่อชิ้น",
       f"- ตอบใหม่เพราะคำตอบผิด {sum(r['ครั้ง'] > 1 for r in res)} ชิ้น · ยังผิดหลัง 3 ครั้ง {sum(bool(r['ผิด']) for r in res)}", "",
       "## เกณฑ์ต่อรอบ (รุ่น 3 · ในวงเล็บ = 2.0ค รุ่น 2 ในแล็บ)", "",
       "| รอบ | ข่าวยากไม่ถูกส่งไปเจาะ | ข่าวดีถูกพักผิด | ข่าวทิ้งถูกหยุด |", "|---|---|---|---|"]
by_r = defaultdict(dict)
for r in res:
    by_r[r["รอบ"]][r["ข่าว"]] = r["คำสั่ง"]
for rnd in sorted(by_r):
    now, old = by_r[rnd], lab[rnd]
    hard = [k for k in now if k in HARD]
    good = [k for k in now if group(k) == "ดี"]
    drop = [k for k in now if group(k) == "ทิ้ง"]
    bad_now = [k for k in good if now[k] == "พัก"]
    bad_old = [k for k in good if old.get(k) == "พัก"]
    out.append(f"| {rnd} | {sum(now[k] != 'เจาะ' for k in hard)}/{len(hard)} ({sum(old.get(k) != 'เจาะ' for k in hard)}) "
               f"| {len(bad_now)} {bad_now or ''} ({len(bad_old)}) "
               f"| {sum(now[k] != 'เจาะ' for k in drop)}/{len(drop)} ({sum(old.get(k) != 'เจาะ' for k in drop)}) |")
codes = sorted({r["ข่าว"] for r in res}, key=lambda k: ({"ยาก": 0, "ดี": 1, "ทิ้ง": 2}[group(k)], k))
out += ["", "## รายข่าว (รุ่น 3 · แล็บรุ่น 2)", "", "| ข่าว | กลุ่ม | รุ่น 3 สามรอบ | แล็บรุ่น 2 | ทางที่เจอ (รุ่น 3) |", "|---|---|---|---|---|"]
for k in codes:
    rs = sorted((r for r in res if r["ข่าว"] == k), key=lambda r: r["รอบ"])
    how = []
    for r in rs:
        d = r["ตอบ"]["นักสืบ"]
        how.append(("ด่านขนาด " + d["ตัวเลขจากด่านขนาด"] if d["ตัวเลขจากด่านขนาด"] != "ไม่มี" else "")
                   + (" หุ้น " + d["ชื่อหุ้น"] if d["หุ้นตัวเดียวที่ผู้อ่านถือ"] else "")
                   + (" เดิม" if d["อยู่ที่"] in ("อยู่ในข่าวนี้แล้ว", "เป็นราคาที่ซื้อขายในตลาด ดูได้วันนี้",
                                                "อยู่ในเอกสารที่ข่าวเอ่ยถึง ซึ่งเผยแพร่แล้ว") and d["เป็นเงินของ"] == "ผู้อ่านหลักโดยตรง" else "")
                   or "-")
    out.append(f"| {k} {TITLE[k][:28]} | {group(k)} | {' · '.join(r['คำสั่ง'] for r in rs)} "
               f"| {' · '.join(lab[r['รอบ']].get(k, '?') for r in rs)} | {' / '.join(h.strip() for h in how)} |")
same = sum(len({r["คำสั่ง"] for r in res if r["ข่าว"] == k}) == 1 for k in codes)
out += ["", f"- คำสั่งเหมือนกันทุกรอบ: {same}/{len(codes)} ข่าว (แล็บรุ่น 2 = 18/23)",
        f"- คำสั่งรวม: {dict(Counter(r['คำสั่ง'] for r in res))}"]
(H / "ผล3" / "สรุป.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
