"""ให้กรรมการสองตัวตรวจใบงานใหม่คละกับใบงานเดิมของข่าวเดียวกัน (ไม่บอกรุ่น) → python ตรวจ.py <ฉบับ>"""
from สอบ import *
def report(ED):
    X, Y = produce(); D = {x["ข่าว"]: x for x in X}; SH = {}
    for c in CS:
        if "b" in D[c] and "พัง" not in D[c]["b"]: SH["ใหม่" + c] = (c, D[c]["b"]["files"][f"ใบงาน-{c}.md"].decode("utf-8"))
        if (o := old(c)) and "--ไม่เทียบเดิม" not in sys.argv: SH["เดิม" + c] = (c, o)
    G, tok, bad = grade(SH, ED); K, _, _ = keys(); print("ตรวจ", len(SH), "ใบ token", tok, "พัง", bad[:1], "ไม่มีคำตัดสิน", sum(G[m].get(i) is None for m in G for i in SH))
    n_old = sum(i.startswith("เดิม") for i in SH); n_new = len(SH) - n_old; ok = lambda i, k: [bool((G[m].get(i) or {}).get(k)) for m in JUDGES]  # noqa: E731
    print(f"{'เกณฑ์':32} ใหม่ทั้งสองผ่าน/{n_new}  ขัดกัน  ตกทั้งคู่ | เดิม/{n_old}")
    for k in CRIT:
        a = [ok(i, k) for i in SH if i.startswith("ใหม่")]; b = [ok(i, k) for i in SH if i.startswith("เดิม")]; print(f"{k:32} {sum(map(all, a)):3} {sum(x != y for x, y in a):6} {sum(not any(v) for v in a):6}     | {sum(map(all, b)):3} {sum(x != y for x, y in b):4} {sum(not any(v) for v in b):4}")
    big = [c for c in CS if all(K[m][c[:4]]["มติหรือกฎใหญ่ที่ตัดสินใจแล้ว"] for m in JUDGES)]; head = lambda c: json.loads(D[c]["b"]["files"][f"ข้อมูลดิบ/_หัวหน้า-{c}.json"])  # noqa: E731
    print("มติหรือกฎใหญ่ (กรรมการเห็นตรงกัน)", len(big), "ได้แตกกิ่ง", sum(not head(c)["เจาะลำต้น"] for c in big), [(HEAD[c][:60], head(c)["เหตุผล"]) for c in big if head(c)["เจาะลำต้น"]]); print("แตกกิ่งทั้งหมด", sum(not head(c)["เจาะลำต้น"] for c in CS if "b" in D[c]), "/", len(CS), {r: sum(head(c)["กติกา"] == r for c in CS) for r in "ABC"})
    print("\nข้อที่กรรมการตัวใดตัวหนึ่งให้ตก (ใบใหม่)")
    for i in SH:
        if i.startswith("ใหม่"):
            f = [(m[-5:], [k for k in CRIT if not (G[m].get(i) or {}).get(k)], (G[m].get(i) or {}).get("เหตุผลข้อที่ไม่ผ่าน", "")) for m in JUDGES if not all((G[m].get(i) or {}).get(k) for k in CRIT)]
            if f: print(f"■ {SH[i][0][:4]} {HEAD[SH[i][0]][:90]}"); [print("    ", m, ks, w[:420]) for m, ks, w in f]
if __name__ == "__main__": report(ED)
