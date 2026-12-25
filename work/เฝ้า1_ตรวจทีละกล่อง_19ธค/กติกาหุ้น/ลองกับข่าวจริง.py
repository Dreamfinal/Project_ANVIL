import sys, json, zipfile; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from เส้นราคา import subject, LINES
z = zipfile.ZipFile(Path(__file__).parent.parent / "หลักฐาน/ผลจริง_v2_16-18ธค.zip"); out = {True: [], False: []}
for l in z.read("ตาราง.jsonl").decode("utf8").splitlines():
    t = json.loads(l)
    if t["กล่อง"] != "2.4ตัดสิน" or t["ทางออก"] not in ("คิวก", "คิวข") or t["เวลา"] < "2026-12-17 22:15": continue
    d = json.loads(z.read(f"2.4ตัดสิน/{t['ข่าว']}-_คัดข.json"))
    M = [m["ขนาด %"] for m in d["News Value"]["ผลกระทบ"]["การขยับ"] if m["ชนิด"] == "ราคาตลาดที่ขึ้นลงทุกวัน" and not m["ไม่นับเพราะ"] and m["ขนาด %"]]
    if d["นโยบาย"]["ชนิด"] == "ราคาตลาดรายวัน" or (M and d["นโยบาย"]["ชนิด"] == "บริษัทเทคระดับโลก"):
        s = subject(t["หัวข่าว"]); out[max(M or [0]) > LINES[s]].append((s, max(M or [0]), t["หัวข่าว"][:100]))
for k, n in ((True, "เก็บ"), (False, "ตก")):
    print(f"== {n} {len(out[k])}"); [print(f"  {s:8} {p:5}  {h}") for s, p, h in sorted(out[k])]
