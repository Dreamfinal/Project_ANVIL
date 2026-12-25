"""5.2 ตัดแต่งกิ่ง ตัดกิ่งรอบแรกที่ทีมเคยทำข่าวแล้ว ก่อนส่งไปขุด (คุณTop 18 ธ.ค. 2569: "ถ้าซ้ำก็ไม่ต้องเสียโทเคนไปแตกกิ่ง" → "ทำเลย")
เดิม52/<v2|Dev>/ → ใหม่52/<v2|Dev>/ · กิ่ง.rules.py ของ 5.1 และ 5.2 (ไฟล์เดียวกัน) · schema และ AGENTS ของ 5.2
  - กติกาอ่าน Note "ข่าวกิ่งที่ทำแล้ว v2" (Note เดียวกับที่ 5.3ฉ เขียน · ติดที่ 5.2 แบบโปรแกรมอ่าน) ย้อน 7 วัน
  - กิ่งละ 3 ข่าวเก่าที่ตัวอักษรคล้ายที่สุด ตั้งแต่ 50% (วิธีเดียวกับเกต 🛢) รวมไม่เกิน 20 ข่าว ยื่นให้ AI เป็น W1…
  - AI ตอบช่องใหม่ "ทำข่าวแล้วใน" ทุกแถวของ ทาง · โปรแกรมตัดกิ่งที่ตอบรหัส W (ทาง ตัด · เหตุตัด "เคยทำข่าวแล้ว")
python สร้าง52.py"""
import json
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
rd = lambda p: p.read_text(encoding="utf-8-sig").replace("\r\n", "\n")  # noqa: E731


def sub(t, pairs, where):
    for a, b in pairs:
        assert t.count(a) == 1, (where, t.count(a), a[:100])
        t = t.replace(a, b)
    return t


BLOCK = '''branches = {b["รหัส"]: b for b in sprout.get("กิ่ง") or []}

# ==== เคยทำข่าวแล้ว (18 ธ.ค. 2569 · คุณTop "ถ้าซ้ำก็ไม่ต้องเสียโทเคนไปแตกกิ่ง") =========================================
# 5.2 เห็นข่าวที่ทีมทำไปแล้ว (Note ที่ 5.3ฉ จดตอนส่งกิ่งไปเขียน) เฉพาะที่ตัวอักษรคล้ายกิ่งของข่าวนี้ · AI บอกรหัส W
# ในช่อง ทำข่าวแล้วใน · โปรแกรมตัดกิ่งนั้นเอง ก่อนส่งไปขุด (กิ่งรอบหลัง 5.3ฉ เช็กอยู่แล้ว)
DONE_NOTE, DONE_DAYS, DONE_FROM, DONE_EACH, DONE_SHOW = "ข่าวกิ่งที่ทำแล้ว v2", 7, 0.5, 3, 20
DONE_LINE = re.compile(r"^- (\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}) \\[([^\\]]+)\\] (.*)$")


def pairs(s: str) -> set:
    """คู่ตัวอักษรติดกัน (แบบเดียวกับเกต 🛢 memory.likeness: ภาษาไทยไม่มีช่องว่างระหว่างคำ)"""
    s = "".join(str(s or "").lower().split())
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def alike(ga: set, b: str) -> float:
    gb = pairs(b)
    return 2 * len(ga & gb) / (len(ga) + len(gb)) if ga and gb else 0.0


done_shown = {}  # {"W1": (เวลา, รหัสข่าว, คำถาม)}
if role == "prune":
    try:
        _notes = json.loads((job / "ports.json").read_text(encoding="utf-8-sig")).get("notes") or {}
    except (OSError, ValueError):
        _notes = {}
    if not (_notes.get(DONE_NOTE) or {}).get("file"):
        stop(f"กล่อง 5.2 ยังไม่ได้ติด Note \\"{DONE_NOTE}\\" (แบบให้โปรแกรมอ่าน) · ไม่มี Note นี้ก็เช็กข่าวที่เคยทำไม่ได้")
    _now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).replace(tzinfo=None)
    _past = []
    for _ln in (job / _notes[DONE_NOTE]["file"]).read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n").splitlines():
        _m = DONE_LINE.match(_ln)
        if _m and _m[2].split("-")[0] != code and \\
                _now - datetime.datetime.strptime(_m[1], "%Y-%m-%d %H:%M") <= datetime.timedelta(days=DONE_DAYS):
            _past.append((_m[1], _m[2], one_line(_m[3].split(" :: ")[0])))
    _pick = []
    for _b in branches.values():
        _ga = pairs(_b.get("คำถาม"))
        _best = sorted(((alike(_ga, t), i) for i, (_, _, t) in enumerate(_past)), reverse=True)[:DONE_EACH]
        _pick += [i for s, i in _best if s >= DONE_FROM]
    done_shown = {f"W{n}": _past[i] for n, i in enumerate(list(dict.fromkeys(_pick))[:DONE_SHOW], 1)}
'''

APPLY = '''    if miss:
        a = made_safe(a)
    # เคยทำข่าวแล้ว: AI บอกรหัส W ที่อยู่ในรายการ → โปรแกรมตัดกิ่ง เอาใบค้น ใบราคา และลำดับของกิ่งนั้นออก
    done_cut = {r["กิ่ง"]: w for r in a["ทาง"] if (w := str(r.get("ทำข่าวแล้วใน") or "").strip()) in done_shown and r["ทาง"] != "ตัด"}
    for r in a["ทาง"]:
        if r["กิ่ง"] in done_cut:
            _at, _ref, _q = done_shown[done_cut[r["กิ่ง"]]]
            r.update(ทาง="ตัด", เหตุตัด="เคยทำข่าวแล้ว", เหตุผล=f"เคยทำข่าวแล้ว ({_ref} · {_at[:10]}): {_q[:200]} · {r['เหตุผล']}")
    if done_cut:
        a["ใบค้น"] = [t for t in a["ใบค้น"] if t["กิ่ง"] not in done_cut]
        a["ใบราคา"] = [t for t in a["ใบราคา"] if t["กิ่ง"] not in done_cut]
        a["ลำดับ"] = [k for k in a["ลำดับ"] if k not in done_cut]
        if not a["ใบค้น"] and not a["ใบราคา"]:
            a["ชนิดข่าว"] = "ข่าวสั้น"
            if not one_line((a.get("เหตุผลข่าวสั้น") or {}).get("ลำต้นครบในตัว")):
                a["เหตุผลข่าวสั้น"] = {"ลำต้นครบในตัว": "ระบบตัดสิน: กิ่งที่จะค้นหรือวัดราคา ทีมเคยทำข่าวแล้วทุกกิ่ง",
                                     "ที่เหลือเป็นรายละเอียด": "ระบบตัดสิน: ไม่มีกิ่งใหม่ให้ค้น"}
        print(f"ข่าว {code}: ตัดกิ่งที่เคยทำข่าวแล้ว " + " · ".join(f"{k}={done_shown[w][1]}" for k, w in done_cut.items()))
'''

AGENTS_ADD = '''
## ข่าวที่เว็บเราทำไปแล้ว
แฟ้มมีช่อง `ข่าวที่เว็บเราทำไปแล้ว` (W1 W2 …) คือคำถามของข่าวที่ทีมทำไปแล้วในไม่กี่วันนี้ ที่ตัวอักษรคล้ายกิ่งของข่าวนี้ (ไม่ใช่ทุกข่าว)
- ทุกแถวของ `ทาง` ใส่ `ทำข่าวแล้วใน`
  - รหัส W เมื่อกิ่งนี้ถามสิ่งเดียวกับข่าวนั้นครบสามข้อ: เรื่องเดียวกัน (บริษัท สินทรัพย์ นโยบาย คน หรือเอกสารตัวเดียวกัน) · เหตุการณ์หรือช่วงเวลาเดียวกัน · คำตอบที่ผู้อ่านจะได้เป็นชุดเดียวกัน
  - "" เมื่อไม่ใช่ หรือไม่แน่ใจ · รายการว่าง = "" ทุกแถว
- คำถามที่ใช้แบบเดียวกันแต่คนละเรื่อง (เช่น ราคาหุ้นของคนละบริษัท ค่าธรรมเนียมของคนละที่) ไม่ใช่ข่าวเดียวกัน
- กิ่งที่ใส่รหัส W กติกาจะตัดเองก่อนส่งไปค้น เลือก `ทาง` ของกิ่งนั้นตามปกติได้เลย
'''


def rules(t):
    return sub(t, [
        ('branches = {b["รหัส"]: b for b in sprout.get("กิ่ง") or []}\n', BLOCK),
        ('{**wide_in, "กิ่งจาก51": {k: sprout.get(k) for k in ("กิ่ง", "ทิศที่เปิด", "ทิศที่ปิด", "คำใบ้")}}',
         '{**wide_in, "กิ่งจาก51": {k: sprout.get(k) for k in ("กิ่ง", "ทิศที่เปิด", "ทิศที่ปิด", "คำใบ้")},\n'
         '             "ข่าวที่เว็บเราทำไปแล้ว": [{"รหัส": w, "ข่าว": q, "ส่งเมื่อ": at[:10]} for w, (at, _, q) in done_shown.items()]}'),
        ('    miss = prune_misses(a)\n',
         '    miss = prune_misses(a)\n'
         '    miss += [f"{r[\'กิ่ง\']}: ทำข่าวแล้วใน ต้องเป็นรหัส W ในรายการ ข่าวที่เว็บเราทำไปแล้ว หรือ \\"\\""\n'
         '             for r in a["ทาง"] if str(r.get("ทำข่าวแล้วใน") or "").strip() not in ("", *done_shown)]\n'),
        ('    if miss:\n        a = made_safe(a)\n    route = {r["กิ่ง"]: r for r in a["ทาง"]}\n',
         APPLY + '    route = {r["กิ่ง"]: r for r in a["ทาง"]}\n'),
        ('"ตกหล่น": a["ตกหล่น"], **({"ข้อที่ตรวจไม่ผ่าน": miss} if miss else {})}',
         '"ตกหล่น": a["ตกหล่น"], **({"ข้อที่ตรวจไม่ผ่าน": miss} if miss else {}),\n'
         '           **({"ตัดเพราะเคยทำข่าวแล้ว": {k: done_shown[w][1] for k, w in done_cut.items()}} if done_cut else {})}'),
    ], "กิ่ง.rules.py")


def schema(t):
    s = json.loads(t)
    row = s["properties"]["record"]["properties"]["ทาง"]["items"]
    assert "ทำข่าวแล้วใน" not in row["properties"]
    row["properties"]["ทำข่าวแล้วใน"] = {"type": "string"}
    row["required"].append("ทำข่าวแล้วใน")
    return json.dumps(s, ensure_ascii=False, indent=1) + "\n"


def agents(t):
    return sub(t, [("\n## คำตอบ\n", AGENTS_ADD + "\n## คำตอบ\n")], "AGENTS 5.2")


def main():
    shutil.rmtree(H / "ใหม่52", ignore_errors=True)
    for side in ("v2", "Dev"):
        for box in ("5.1 แตกกิ่ง", "5.2 ตัดแต่งกิ่ง"):
            S, O = H / "เดิม52" / side / box, H / "ใหม่52" / side / box
            O.mkdir(parents=True)
            shutil.copy(S / "_กล่อง.json", O / "_กล่อง.json")
            (O / "กิ่ง.rules.py").write_text(rules(rd(S / "กิ่ง.rules.py")), encoding="utf-8", newline="\n")
            if box.startswith("5.2"):
                (O / "ตัดแต่งกิ่ง.schema.json").write_text(schema(rd(S / "ตัดแต่งกิ่ง.schema.json")), encoding="utf-8", newline="\n")
                (O / "AGENTS.md").write_text(agents(rd(S / "AGENTS.md")), encoding="utf-8", newline="\n")
            print(side, box, "สร้างแล้ว")


if __name__ == "__main__":
    main()
