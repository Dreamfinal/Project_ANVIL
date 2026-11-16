"""ตัวอย่างตัวตรวจหลังงานของ 5.4 (ANVIL ข้อ 85) · Claude เขียนเพื่อลองย้อนหลัง · Codex ปรับเป็นของจริงได้
ANVIL รัน: python <ไฟล์นี้> after <โฟลเดอร์งาน> · เขียน _check_result.json = {} ผ่าน หรือ {error, retry: true}
กติกา (สเปก Codex 16 พ.ย. 2569): ข้อหลักใน 5.1 critical ที่มีตัวเลขใน 5.3 number_checks
ต้องมีตัวเลขนั้นใน 5.4 rows[i].attributed ของรุ่นล่าสุด (รูปแบบมี/ไม่มีจุลภาคถือว่าตรงกัน)"""
import json
import re
import sys
from pathlib import Path

NUM = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+")


def latest(history, step):
    return next((h for h in reversed(history) if str(h.get("step")) == step), None)


def plain(s):
    return s.replace(",", "")


def check_doc(doc):
    h = doc.get("history") or []
    s51, s53, s54 = latest(h, "5.1"), latest(h, "5.3"), latest(h, "5.4")
    if not (s51 and s53 and s54):
        return []
    bad = []
    for i, row in enumerate(s54.get("rows") or []):
        r51 = next((r for r in s51.get("rows") or [] if r.get("case") == row.get("case")), None) or {}
        r53 = next((r for r in s53.get("rows") or [] if r.get("case") == row.get("case")), None) or {}
        critical = set(r51.get("critical") or [])
        text = plain(json.dumps(row.get("attributed"), ensure_ascii=False))
        for nc in r53.get("number_checks") or []:
            if nc.get("id") not in critical:
                continue
            for n in NUM.findall(str(nc.get("phrase") or "")):
                if plain(n) not in text:
                    bad.append(f"rows[{i}].attributed ขาด {n} ของข้อหลัก {nc['id']} ({nc.get('phrase')})")
    return bad


def main(job):
    bad = []
    for f in sorted((job / "out").rglob("*.json")):
        if f.name.endswith(".values.json"):
            continue
        bad += [f"{f.name}: {b}" for b in check_doc(json.loads(f.read_text(encoding="utf-8-sig")))]
    res = {"error": " · ".join(bad), "retry": True} if bad else {"note": "ข้อหลักที่มีตัวเลขอยู่ใน attributed ครบ"}
    (job / "_check_result.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    print("ไม่ผ่าน" if bad else "ผ่าน", len(bad), "จุด")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "after":
        main(Path(sys.argv[2]))
    else:  # ลองย้อนหลังกับแฟ้มตรงๆ: python check54_example.py <แฟ้ม.json> [ตัดประวัติถึงข้อที่]
        sys.stdout.reconfigure(encoding="utf-8")
        d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
        if len(sys.argv) > 2:
            d["history"] = d["history"][: int(sys.argv[2])]
        print(check_doc(d) or "ผ่าน")
