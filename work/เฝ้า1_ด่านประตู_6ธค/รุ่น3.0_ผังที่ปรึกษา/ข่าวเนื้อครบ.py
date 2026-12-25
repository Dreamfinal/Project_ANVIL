"""119 ข่าวเดิม แต่เนื้อครบ (ตาราง รายการข้อ หัวข้อย่อย) จากสคริปต์ 1.4 ใหม่ · เลขข่าวเดิม จับคู่ด้วยลิงก์ → ข่าว119_เนื้อครบ.json
python ข่าวเนื้อครบ.py <โฟลเดอร์ที่มี ryt9-*.md>"""
import hashlib, json, re, sys
from pathlib import Path
from อ่านข่าว import H, fields, load119

F = H / "ข่าว119_เนื้อครบ.json"


def load_full() -> list[dict]:
    full = json.loads(F.read_text(encoding="utf-8"))
    return [{**n, "ย่อหน้า": full[n["รหัส"]]} for n in load119()]


if __name__ == "__main__":
    got = {}
    for md in Path(sys.argv[1]).glob("ryt9-*.md"):
        t = md.read_text(encoding="utf-8")
        u = re.search(r"^- ลิงก์ต้นทาง:\s*<?(\S+?)>?\s*$", t, re.M).group(1)
        got[hashlib.sha256(u.encode()).hexdigest()[:10]] = fields(t)["ย่อหน้า"]
    miss = [n["เลข"] for n in load119() if n["รหัส"] not in got]
    F.write_text(json.dumps(got, ensure_ascii=False, indent=0), encoding="utf-8")
    print("จับคู่ได้", len(got), "ขาด", miss)
