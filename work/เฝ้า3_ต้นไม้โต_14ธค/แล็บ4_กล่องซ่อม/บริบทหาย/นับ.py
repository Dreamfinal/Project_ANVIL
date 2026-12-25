"""0 token · ขั้น 2 หลังปรึกษา astra: คำยกที่เป็นแถวตาราง มีหัวคอลัมน์ในหน้าที่เก็บไว้ไหม
แหล่ง: แล็บ 3 เดินซ้ำ (งานจริง 14 ธ.ค. + แล็บ 1–2) และแล็บ 4 (5 ข่าว) · นับเฉพาะข้อที่ ตรวจคำยก = ตรง"""
import json, re, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
T = H.parent.parent
flat = lambda s: re.sub(r"[\s|\"'“”‘’…*_#-]+", "", s).casefold()  # noqa: E731
jobs = []
for d in sorted((T / "แล็บ3_ซ่อม/เดินซ้ำ/ซ่อม").iterdir()):
    o = d / "ผล.json"
    if o.exists():
        r = json.loads(o.read_text(encoding="utf-8"))
        if "_ข้อเท็จจริงกิ่ง" in r:
            code = r["_ข้อเท็จจริงกิ่ง"]["ข่าว"]
            jobs.append((d.name, r["_ข้อเท็จจริงกิ่ง"], d / "out" / code / "ต้นฉบับ"))
for d in sorted((T / "แล็บ4_กล่องซ่อม/ผลรัน").iterdir()):
    f = next((d / "b_v2w3_53-out").glob("_ข้อเท็จจริงกิ่ง-*.json"), None)
    if f:
        jobs.append(("แล็บ4_" + d.name, json.loads(f.read_text(encoding="utf-8")), d / "b_v2w3_53-out/ต้นฉบับ"))


def tables(lines):
    """[(หัว, แถวทั้งหมด)] จากบรรทัดที่ขึ้นต้นด้วย |"""
    out, cur = [], []
    for ln in lines + [""]:
        if ln.lstrip().startswith("|"):
            cur.append(ln)
        elif cur:
            out.append(cur)
            cur = []
    return out


cells = lambda ln: [c.strip() for c in ln.strip().strip("|").split("|")]  # noqa: E731
stat, seen, rows = {}, set(), []
for name, doc, pages in jobs:
    if not pages.exists():
        continue
    for f in doc["ข้อเท็จจริง"]:
        if f.get("ตรวจคำยก") != "ตรง":
            continue
        key = (doc["ข่าว"], f["รหัส"], f["คำยก"])
        if key in seen:
            continue
        seen.add(key)
        url = (doc["แหล่ง"].get(f.get("แหล่ง")) or {}).get("url", "")
        files = sorted(pages.glob(f"กิ่ง-{f['รหัส']}-*.md")) or [x for x in sorted(pages.glob("*.md")) if url and f"URL: {url}" in x.read_text(encoding="utf-8", errors="replace")[:3000]]
        kind = "ข้อความธรรมดา"
        for p in files:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            for t in tables(lines):
                hit = [ln for ln in t if any(len(flat(q)) >= 4 and flat(q) in flat(ln) for q in f["คำยก"].split("…"))]
                if not hit:
                    continue
                head = cells(t[0])
                body = [c for ln in t[1:] if not set(ln.strip()) <= set("|-: ") for c in [cells(ln)]]
                width = max(len(c) for c in body) if body else len(head)
                named = sum(1 for c in head if c)
                kind = ("ตาราง หัวครบ" if named >= width else "ตาราง หัวขาด (มี %d จาก %d ช่อง)" % (named, width) if named > 1 else "ตาราง ไม่มีหัวเลย/มีแค่ช่องแรก")
                rows.append((name, f["รหัส"], kind, f["ข้อความ"][:110], p.name, t[0][:140]))
                break
            if kind != "ข้อความธรรมดา":
                break
        if not files:
            kind = "ไม่มีไฟล์หน้า"
        elif kind == "ข้อความธรรมดา" and len(re.findall(r"\d[\d,.]*", f["คำยก"])) >= 4 and len(re.findall(r"[^\W\d_]{3,}", f["คำยก"])) <= 4:
            kind = "ตัวเลขเรียงแบบตาราง (ไม่มีเส้นตาราง)"
            rows.append((name, f["รหัส"], kind, f["ข้อความ"][:110], files[0].name, f["คำยก"][:140]))
        k = kind.split(" (")[0]
        stat[k] = stat.get(k, 0) + 1
print("ข้อที่ผ่าน (ไม่นับซ้ำ):", sum(stat.values()), stat)
for r in rows:
    if "หัวครบ" not in r[2]:
        print("\n·", r[0], r[1], r[2], "\n  ข้อความ:", r[3], "\n  หน้า:", r[4], "\n  หัว:", r[5])
print("\n--- ตารางหัวครบ ---")
for r in rows:
    if "หัวครบ" in r[2]:
        print("·", r[0], r[1], "|", r[5][:100])
