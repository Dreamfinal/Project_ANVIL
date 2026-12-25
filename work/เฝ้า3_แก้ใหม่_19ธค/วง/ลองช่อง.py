"""โหมดดูช่องของ 4.7 กับกิ่งบางจริง 10 กิ่ง (ได้ 1–2 ข้อ): Luna บอกว่าขาดช่องไหน และตั้งคำถามเติมไหม"""
import สอบ; from สอบ import *
def one_branch(k):
    c, b = k; f = scene(c, [b]); bk = J(f, "_ต้นไม้-"); bk["คิว"] = []
    bk["เลือก"]["กิ่ง"] = [g for g in bk["เลือก"]["กิ่ง"] if g["รหัส"] != b] + [{"รหัส": b, "คำถาม": one(DUG[c, b]["q"]), "ทาง": "ค้นเอกสาร", "แม่": mother(c, b)}]; bk["แถว"].append({"รหัส": b, "คำถาม": one(DUG[c, b]["q"]), "ความต้องการแฝง": "", "ผล": "ได้คำตอบ", "สถานะหลักฐาน": "ตรวจผ่าน", "คำตอบสั้น": one(DUG[c, b]["ans"]), "ข้อเท็จจริง": [], "คำค้นที่ใช้": [], "ช่องว่าง": ""})
    bk["ข้อเท็จจริง"] += [{**y, "รอบ": bk["รอบ"]} for y in facts_of(c, b)]; bk["สถานะ"][b] = {"ขั้น": "ใหม่", "ช่อง": {}, "ชั้น": DUG[c, b]["depth"], "เห็นแล้ว": [], "อ่านหน้าแล้ว": []}
    nb, a, n, _ = luna("4.7", c, {**f, f"_ต้นไม้-{c}.เดิม": dump(bk)}, NEW); return c, b, a["record"], [t for t in nb["คิว"]], n
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    thin = [(x["id"], x["b"]) for x in KEYS if truth(x) in ("ข่าวใหม่", "ก้ำกึ่ง", "เติม") and len(facts_of(x["id"], x["b"])) <= 2]; thin.sort(key=lambda k: hashlib.sha256(str(k).encode()).hexdigest()); S, tok = Counter(), 0
    with ProcessPoolExecutor(5) as สอบ._PP, ThreadPoolExecutor(10) as ex:
        for c, b, r, q, n in ex.map(one_branch, thin[:10]):
            tok += n; S.update(g["สถานะ"] for g in r["ช่องว่าง"]); print(f"\n{c[:6]}-{b} {one(DUG[c, b]['q'])[:110]} · ข้อ {len(facts_of(c, b))} · หยิบเพิ่ม {len(r['อ่านเพิ่ม'])}\n   {' · '.join(g['ช่อง'] + '=' + g['สถานะ'] for g in r['ช่องว่าง'])}"); [print("   เติม", t["ช่อง"], "|", t["คำถาม"][:150]) for t in q]
    print("\n", dict(S), "token", tok)
