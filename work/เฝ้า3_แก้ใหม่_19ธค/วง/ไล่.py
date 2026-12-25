"""ไล่คำตอบดิบของ Luna ต่อกิ่งในชุดสอบ: ช่องไหนทำให้ตัด"""
from สอบ import *
def rows(no):
    out = []
    for d in (H / "ผลลูน่า").glob(f"{no}-*"):
        if not (d / "meta.json").exists(): continue
        p = (d / "prompt.txt").read_text(encoding="utf-8"); a = json.loads((d / "meta.json").read_text(encoding="utf-8"))["ตอบ"]["record"]; out.append((d.name.split("-")[1], p, a, (d / "meta.json").stat().st_mtime))
    return sorted(out, key=lambda x: x[3])
R8, R6 = rows("4.8"), rows("4.6")
def look(c, b):
    q = one(DUG[c, b]["q"]); r8 = r6 = None
    for k, p, a, _ in R8:
        if k == c and (m := re.search(r"^- (Q\d+) " + re.escape(q), p, re.M)): r8 = next((r for r in a["แถว"] if r["รหัส"] == m[1]), None)
    for k, p, a, _ in R6:
        if k == c and (m := re.search(r"^### กิ่ง (G\d+)\nคำถาม: " + re.escape(q), p, re.M)): r6 = (next((r for r in a["แถว"] if r["กิ่ง"] == m[1]), None), [r for r in a["ข้อ"] if r["รหัส"].startswith(m[1] + "-")])
    return r8, r6
if __name__ == "__main__":
    for x in sets()[sys.argv[1]]:
        t = truth(x)
        if t not in sys.argv[2].split(","): continue
        r8, r6 = look(x["id"], x["b"]); print(f"\n{t} {x['id'][:6]}-{x['b']} {one(DUG[x['id'], x['b']]['q'])[:120]}")
        if r8: print("  4.8", " | ".join(str(v)[:28] for k, v in r8.items() if k != "รหัส"))
        if r6 and r6[0]: print("  4.6", " | ".join(str(v)[:60] for k, v in r6[0].items() if k != "กิ่ง")); [print("     ", r["รหัส"], r["ซ้ำกับ"][:14], r["ช่อง"], r["ขาดแบบไหน"]) for r in r6[1]]
