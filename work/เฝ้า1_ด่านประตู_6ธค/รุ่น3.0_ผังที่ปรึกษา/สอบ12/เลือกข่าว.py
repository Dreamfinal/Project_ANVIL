"""เลือกผู้สมัครข้อสอบ 12 เรื่อง (14 ธ.ค. 2569 · ก่อนถาม Luna) · กลุ่มข่าวจัดจากหัวข่าวกับเรื่องย่อ · ในกลุ่มหยิบตาม SHA256("ANVIL-C-01"+รหัสข่าว)
เรื่องที่น่าจะเปิดมีไม่กี่เรื่อง จึงใส่ทุกเรื่องที่เจอ · แฮกเกอร์ร้านยากรีซตัดออก เพราะเคยใช้ปรับกฎ 3.1ข"""
import sys, json, re, hashlib, urllib.request, gzip
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent))
from อ่านข่าว import fields
S = Path(sys.argv[1])
A, B = (json.loads((S / d / "rows.json").read_text(encoding="utf-8")) for d in ("รอบ14", "รอบ14b"))
code = lambda u: hashlib.sha256(u.encode()).hexdigest()[:10]
key = lambda c: hashlib.sha256(("ANVIL-C-01" + c).encode()).hexdigest()
def blob(s):
    b = urllib.request.urlopen("http://127.0.0.1:8790/api/blobs/" + s).read(); return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
pool = {code(r["url"]): r["body"] for r in B}; idx = [code(r["url"]) for r in B]
for r in A:
    c = code(r["url"])
    if c in ("e1a60785ac", "4783d61692") and c not in pool:
        pool[c] = blob(next(s for n, s in r["items"].items() if n.endswith(".md") and not n.startswith("_"))).decode()
opens = [idx[i] for i in (215, 33, 97, 206, 211)] + ["e1a60785ac", "4783d61692", idx[1]]
groups = {"อังกฤษ ลูกค้าหรือมาตรการเฉพาะพื้นที่": ([22, 98, 99, 150, 191, 200], 2), "อังกฤษ แผนธุรกิจ": ([29, 42, 101, 110, 119], 1),
          "อังกฤษ ต้องเดาผลส่งผ่าน": ([24, 45, 38, 59, 151, 225, 52, 115], 2), "อังกฤษ ความเห็นหรือคาดการณ์": ([81, 32, 44, 114, 123, 124, 125, 126, 128], 1),
          "ไทย ธุรกิจหรือบริษัท": ([2, 4], 1), "ไทย คาดการณ์": ([10, 12], 1), "ไทย อื่น": ([3, 5, 6, 7, 8, 9, 11, 13, 14, 16, 17], 1)}
used = {i for g, _ in groups.values() for i in g} | {0, 1, 15, 215, 33, 97, 206, 211, 35, 121, 130, 120, 226}
rest = [i for i in range(len(idx)) if i not in used and not re.search("[ก-๙]", B[i]["title"])]
groups["อังกฤษ อื่น"] = (rest, 1)
out = [{"รหัส": c, "กลุ่ม": "ผู้สมัครเปิด"} for c in opens]
for g, (ids, n) in groups.items():
    ok = sorted({idx[i] for i in ids if len(pool[idx[i]]) < 8000}, key=key)
    out += [{"รหัส": c, "กลุ่ม": g, "ลำดับ": k + 1} for k, c in enumerate(ok[:n])]
for x in out:
    f = fields(pool[x["รหัส"]]); x.update({"หัว": f["หัว"], "เวลา": f"{f['เวลา']}", "ย่อหน้า": f["ย่อหน้า"], "ใบ": pool[x["รหัส"]]})
out.sort(key=lambda x: key(x["รหัส"]))
(H / "ผู้สมัคร.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for n, x in enumerate(out, 1): print(n, x["รหัส"], x["กลุ่ม"], x.get("ลำดับ", ""), "|", x["หัว"], x["เวลา"], len(x["ย่อหน้า"]), len(x["ใบ"]))
