"""ขั้น 3 ของแผนป้ายข่าว: 4.1ค เทียบเรื่องซ้ำ ตัวจริง (Luna high) กับงานจริงในชุดสอบ เทียบกับคำตัดสินเดิมที่ AI อ่านรายการเต็ม
ไม่แตะโรงงาน · ต่องาน: ชิ้นแบบที่ 4.1ก ติดป้ายส่งมา (ไฟล์ข่าวเดิม + _ป้ายข่าว จาก ป้าย/<รหัส>.json) · Note = รายการที่ AI เห็นจริงตอนนั้น
(ข้อความเดิมทุกตัวอักษร) + ป้ายของแต่ละข่าว · เลือก: ทุกคู่เฉลย + ข่าวอื่นที่เรื่องหลักเดียวกับข่าวในรายการ (ก้ำกึ่งง่าย) จนครบ N
ผล: เทียบ/<รหัส>/ (โฟลเดอร์งาน) · ผล_เทียบ.json · พิมพ์สรุป: ตรงกับเดิมกี่งาน · token เวลา · ยื่นกี่บรรทัดจากกี่บรรทัด
รัน: PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe เทียบ_ลอง.py [N รวม] [พร้อมกัน]
"""
import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "ห้องทดลอง_2โต๊ะ"))
from ลอง import ask_ai, lab_job, rules_run  # noqa: E402

BOX = H.parent / "ใหม่" / "4.1ค เทียบเรื่องซ้ำ"
RULES, SCHEMA = BOX / "เทียบซ้ำ.rules.py", BOX / "เทียบซ้ำ.schema.json"
PORTS = ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"]
SENT, RESULT = "ข่าวที่ส่งต่อแล้ว v2", "ผลคัดข่าว v2"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
AT_ONCE = int(sys.argv[2]) if len(sys.argv) > 2 else 6
TH = timezone(timedelta(hours=7))
OUT = H / "เทียบ"

src = (H.parent / "ใหม่" / "4.1ก อ่านข่าว ติดป้าย" / "ติดป้าย.rules.py").read_text(encoding="utf-8")
ns: dict = {}
exec(compile("import re, unicodedata\n" + src[src.index("# ==== ป้ายกลาง"):src.index("# ==== จบป้ายกลาง ====")], "ป้ายกลาง", "exec"), ns)
tag_text = ns["tag_text"]
data = json.loads((H / "ชุดสอบ.json").read_text(encoding="utf-8"))
tags = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (H / "ป้าย").glob("*.json") if not p.stem.startswith("_")}


def piece(code: str) -> dict[str, bytes]:
    files = {f.name: f.read_bytes() for f in sorted((H / "ข่าว" / code).iterdir()) if f.is_file()}
    values = json.loads(files["_data-1.json"])["values"] if "_data-1.json" in files else {}
    files[f"_ป้ายข่าว-{code}.json"] = (json.dumps(tags[code], ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    side = "_data-1b.json" if "_data-1.json" in files else "_data-1.json"
    files[side] = json.dumps({"folder": code, "values": {**values, "title": values.get("title") or tags[code]["title"],
                                                         "url": values.get("url") or tags[code]["ลิงก์ข่าว"]}},
                             ensure_ascii=False, indent=2).encode("utf-8")
    return files


def note_of(case: dict) -> str:
    now = datetime.now(TH)
    out = ["# ข่าวที่ส่งต่อแล้ว v2", "", "(ห้องทดลอง: รายการ ณ ตอนที่ 4.1 คัดข่าวนี้ · ป้ายจาก ป้าย/)", ""]
    n = len(case["recent"])
    for i, (code, text) in enumerate(case["recent"].items()):
        at = now - timedelta(minutes=n - i + 5)
        tag = f" :: ป้าย: {tag_text(tags[code]['ป้าย'])}" if code in tags else ""
        out.append(f"- {at:%Y-%m-%d %H:%M} [{code}] {text}{tag}")
    return "\n".join(out) + "\n"


def one(case: dict) -> dict:
    d = OUT / case["code"]
    base = {"code": case["code"], "title": case["title"], "old_same": case["same"], "old_new": case["new"],
            "old_dup": bool(case["same"]) and not case["new"], "of": len(case["recent"])}
    for attempt in range(1, 4):
        lab_job(d, RULES, SCHEMA, PORTS, piece(case["code"]), {SENT: (note_of(case), True), RESULT: ("", True)})
        b = rules_run(d, RULES, "before")
        if "error" in b:
            return {**base, "error": "before: " + b["error"]}
        shown = (d / "_พิมพ์_before.txt").read_text(encoding="utf-8", errors="replace")
        try:
            a, tok, sec = ask_ai(d, "4.1ค เทียบเรื่องซ้ำ", PORTS, BOX, SCHEMA, b)
        except Exception as e:  # noqa: BLE001
            last = f"AI: {e}"
            continue
        r = rules_run(d, RULES, "after")
        if "error" in r and r.get("retry"):
            last = r["error"]
            continue
        if "error" in r:
            return {**base, "error": r["error"]}
        return {**base, "attempt": attempt, "shown": shown.strip(), "same": a["record"]["เรื่องเดียวกับ"], "new": a["record"]["มีอะไรใหม่"],
                "dup": r["port"] == "ซ้ำ", "tokens": tok, "sec": round(sec, 1)}
    return {**base, "error": last}


if __name__ == "__main__":
    cases = [c for c in data["cases"] if c["code"] in tags and all(k in tags or True for k in c["recent"])]
    pairs = [c for c in cases if c["same"]]
    pair_topics = {tags[c["code"]]["ป้าย"]["เรื่องอะไร"][0] for c in pairs}
    others = [c for c in cases if not c["same"] and tags[c["code"]]["ป้าย"]["เรื่องอะไร"][0] in pair_topics and len(c["recent"]) >= 10]
    others = sorted(others, key=lambda c: c["at"])[::max(1, len(others) // max(1, N - len(pairs)))][:max(0, N - len(pairs))]
    todo = pairs + others
    print(f"ลอง {len(todo)} งาน: คู่เฉลย {len(pairs)} · ข่าวอื่นเรื่องหลักเดียวกัน {len(others)} · พร้อมกัน {AT_ONCE}", flush=True)
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(AT_ONCE) as ex:
        rows = []
        for r in ex.map(one, todo):
            rows.append(r)
            print(r["code"], "เดิม", "ซ้ำ" if r["old_dup"] else ("ต่อเนื่อง" if r["old_same"] else "ไม่ซ้ำ"), r["old_same"],
                  "→ ใหม่", ("ซ้ำ" if r.get("dup") else ("ต่อเนื่อง" if r.get("same") else "ไม่ซ้ำ")), r.get("same"), r.get("error", ""), flush=True)
    (H / "ผล_เทียบ.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = [r for r in rows if "error" not in r]
    same_dup = sum(1 for r in ok if r["dup"] == r["old_dup"])
    same_link = sum(1 for r in ok if r["same"] == r["old_same"])
    print(f"\nตอบได้ {len(ok)}/{len(rows)} · ซ้ำ/ไม่ซ้ำ ตรงกับเดิม {same_dup}/{len(ok)} · เรื่องเดียวกับ ตรงกับเดิม {same_link}/{len(ok)}")
    pr = [r for r in ok if r["old_same"]]
    print(f"คู่เฉลย: เดิมบอกเรื่องเดียวกับ {len(pr)} · ใหม่ชี้ข่าวเดียวกัน {sum(1 for r in pr if r['same'] == r['old_same'])} · "
          f"ใหม่บอกไม่ซ้ำ {sum(1 for r in pr if not r['same'])}")
    print(f"token เฉลี่ย {statistics.mean(r['tokens'] or 0 for r in ok):,.0f} · เวลาเฉลี่ย {statistics.mean(r['sec'] for r in ok):.1f} วิ")
