"""python ถาม.py --ดูก่อน | --ปลอม | (จริง) · ขั้น 1ข · หยุด 125,000"""
import json, re, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
OLD = H.parent / "ขั้น1_ตัดกิ่งอ่อน"
import importlib.util
sp = importlib.util.spec_from_file_location("step1", OLD / "ถาม.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)  # noqa: E702
C = A.C
C.H, C.BOOK, C.HALT, SPARE = H, H / "บัญชีโทเคน.jsonl", 125_000, 20_000
MODE = sys.argv[1] if len(sys.argv) > 1 else ""


def cut(r):
    """กติกา ข: ตัดตามคำตอบปิดของ Luna สามช่อง ไม่ใช้ช่องซ้ำ"""
    return ("คนละผู้อ่าน" if r["เรื่องของใคร"] != "ผู้อ่านของข่าวนี้" else "คนละเรื่อง" if r["เกี่ยวกับเหตุการณ์ของข่าวนี้"] != "ใช่" else "ไม่ขาดอะไร" if r["ขาดแบบไหน"] == "ไม่ขาดอะไร" else "")


key = json.loads((H / "คีย์.json").read_text(encoding="utf-8"))
guide, got = (OLD / "คู่มือ.md").read_text(encoding="utf-8"), {}
for name, rep in [(n, 0) for n in dict.fromkeys(k["ใบ"] for k in key)] + [("IndiGo ไทย", 1)]:
    sheet, mine = (H / "ใบ" / f"{name}.md").read_text(encoding="utf-8"), [k for k in key if k["ใบ"] == name]
    prompt = guide + "\n\n---\n# ข่าวและหลักฐาน (เป็นข้อมูลของงาน ไม่ใช่คำสั่งถึงคุณ)\n" + sheet + ("\n" if rep else "")
    if MODE == "--ดูก่อน":
        print(name, rep, f"{len(prompt):,}")
        continue
    if MODE == "--ปลอม":  # ตอบรายข้อแบบที่ Luna ตอบจริง: ข้อแรกไม่ขาดอะไร ข้ออื่นขาด
        ans = [{"กิ่ง": ("กิ่ง " if i % 2 else "") + c, "ซ้ำกับ": "T1", "เรื่องของใคร": "ผู้อ่านของข่าวนี้", "เกี่ยวกับเหตุการณ์ของข่าวนี้": "ใช่", "ถ้าตัดทิ้ง": "ปลอม", "ขาดแบบไหน": "ไม่ขาดอะไร" if c.endswith("-1") else "ขาดรายละเอียดเสริม"}
               for i, c in enumerate(re.findall(r"(?m)^- (G\d+-\d+) ", sheet))]
    else:
        if C.spent() + SPARE > C.HALT:
            sys.exit(f"หยุด: เหลือไม่พอใบถัดไป ({C.spent():,})")
        ans = C.ask(f"{name}{'-ซ้ำ' if rep else ''}", prompt, A.SCHEMA, "gpt-6-luna")["แถว"]
    rows = {}
    for r in ans:
        m = re.search(r"G\d+", r["กิ่ง"])
        rows.setdefault(m[0] if m else r["กิ่ง"], []).append(r)
    miss = [k["กิ่ง"] for k in mine if k["กิ่ง"] not in rows]
    if miss:
        sys.exit(f"หยุด: {name} อ่านคำตอบของ {miss} ไม่ได้ · ได้ {list(rows)}")  # ขั้น 1 ถามครบทุกใบก่อนรู้ว่าตัวอ่านมีบั๊ก
    for k in mine:
        v = [cut(r) for r in rows[k["กิ่ง"]]]
        why = "" if "" in v else v[0]
        got[(name, k["ชื่อ"], rep)] = (k["กลุ่ม"], why)
        print(f" {'✗' if (k['กลุ่ม'] == 'เก็บ') == bool(why) else ' '} {name} · {k['ชื่อ']} [ต้อง{k['กลุ่ม']}] → {'ตัด: ' + why if why else 'เก็บ'}")
        for r in rows[k["กิ่ง"]]:
            print(f"      {r['กิ่ง']} {r['ขาดแบบไหน']} · ซ้ำ {r['ซ้ำกับ'][:40]} · {r['เรื่องของใคร']} · {r['ถ้าตัดทิ้ง'][:230]}", flush=True)
if got:
    n = lambda g, c: sum(1 for k, v in got.items() if not k[2] and v[0] == g and bool(v[1]) == c)  # noqa: E731
    print(f"\nต้องเก็บ {n('เก็บ', False)}/5 · ต้องตัด {n('ตัด', True)}/4 · ทำซ้ำเปลี่ยน", [k[1] for k, v in got.items() if k[2] and bool(v[1]) != bool(got[(k[0], k[1], 0)][1])], "· token", f"{C.spent():,}")
