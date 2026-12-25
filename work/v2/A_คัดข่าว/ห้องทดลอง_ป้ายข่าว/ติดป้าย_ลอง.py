"""ขั้น 2 ของแผนป้ายข่าว: ให้ Luna high ติดป้ายข่าวทุกข่าวในชุดสอบ (ข่าว/<รหัส>/) ด้วยกล่อง 4.1ก อ่านข่าว ติดป้าย ตัวจริง
ไม่แตะโรงงาน · ประกอบคำสั่งและเรียก Codex แบบ worker (ใช้ฟังก์ชันของห้องทดลอง 2 โต๊ะ) · คำตอบที่กติกาให้ตอบใหม่ ถามใหม่ได้อีก 2 ครั้ง
ผล: ป้าย/<รหัส>.json (_ป้ายข่าว ที่กติกาทำ) · ป้าย/_สรุป.json (token เวลา จำนวนครั้ง)
รัน: PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe ติดป้าย_ลอง.py [จำนวนพร้อมกัน] [รหัส ...]
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / "ห้องทดลอง_2โต๊ะ"))
from ลอง import ask_ai, lab_job, rules_run  # noqa: E402

BOX = H.parent / "ใหม่" / "4.1ก อ่านข่าว ติดป้าย"
RULES, SCHEMA = BOX / "ติดป้าย.rules.py", BOX / "ติดป้าย.schema.json"
PORTS = ["ติดป้ายแล้ว", "พักงาน"]
OUT, WORK = H / "ป้าย", H / "งาน"
AT_ONCE = int(sys.argv[1]) if len(sys.argv) > 1 else 8
ONLY = set(sys.argv[2:])


def one(code: str) -> dict:
    files = {f.name: f.read_bytes() for f in sorted((H / "ข่าว" / code).iterdir()) if f.is_file()}
    tries, tokens, secs = 0, 0, 0.0
    for tries in range(1, 4):
        d = WORK / code
        lab_job(d, RULES, SCHEMA, PORTS, files, {})
        b = rules_run(d, RULES, "before")
        if "error" in b:
            return {"code": code, "error": "before: " + b["error"]}
        try:
            _, tok, sec = ask_ai(d, "4.1ก อ่านข่าว ติดป้าย", PORTS, BOX, SCHEMA, b)
        except Exception as e:  # noqa: BLE001 - one news failing should not stop the rest
            last = f"AI: {type(e).__name__}: {e}"
            continue
        tokens += tok or 0
        secs += sec
        r = rules_run(d, RULES, "after")
        if "error" in r:
            last = r["error"]
            if r.get("retry"):
                continue
            return {"code": code, "error": last, "tries": tries}
        tagged = next(x["json"] for x in r["files"] if "/_ป้ายข่าว-" in x["name"])
        (OUT / f"{code}.json").write_text(json.dumps(tagged, ensure_ascii=False, indent=1), encoding="utf-8")
        return {"code": code, "tries": tries, "tokens": tokens, "sec": round(secs, 1)}
    return {"code": code, "error": last, "tries": tries, "tokens": tokens}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    codes = sorted(p.name for p in (H / "ข่าว").iterdir() if p.is_dir() and (not ONLY or p.name in ONLY)
                   and not (OUT / f"{p.name}.json").exists())
    print(f"ติดป้าย {len(codes)} ข่าว · พร้อมกัน {AT_ONCE}")
    with ThreadPoolExecutor(AT_ONCE) as ex:
        rows = []
        for r in ex.map(one, codes):
            rows.append(r)
            print(r["code"], r.get("tries"), r.get("tokens"), r.get("sec"), r.get("error", "")[:200], flush=True)
    old = json.loads((OUT / "_สรุป.json").read_text(encoding="utf-8")) if (OUT / "_สรุป.json").exists() else []
    (OUT / "_สรุป.json").write_text(json.dumps(old + rows, ensure_ascii=False, indent=1), encoding="utf-8")
