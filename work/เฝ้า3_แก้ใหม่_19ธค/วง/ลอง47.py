"""4.7 ใหม่กับ Luna จริง: กิ่งที่เป็นข่าวแท้ → ดูช่องที่ขาด (เติม) และแตกลูก (ข่าวใหม่) → 4.8 ใหม่คัด · ดูคุณภาพคำถามด้วยตา"""
import สอบ; from สอบ import *
PICKS = [("4ed865", "B5"), ("d9dd47", "B19"), ("b00be3", "B2")]


def one_branch(x):
    c = next(k for k in TREES if k.startswith(x[0])); b = x[1]; f = scene(c, [b]); bk = J(f, "_ต้นไม้-"); tok = 0
    bk["คิว"] = []; bk["เลือก"]["กิ่ง"] = [g for g in bk["เลือก"]["กิ่ง"] if g["รหัส"] != b] + [{"รหัส": b, "คำถาม": one(DUG[c, b]["q"]), "ทาง": "ค้นเอกสาร", "แม่": mother(c, b)}]; bk["แถว"].append({"รหัส": b, "คำถาม": one(DUG[c, b]["q"]), "ความต้องการแฝง": "", "ผล": "ได้คำตอบ", "สถานะหลักฐาน": "ตรวจผ่าน", "คำตอบสั้น": one(DUG[c, b]["ans"]), "ข้อเท็จจริง": [], "คำค้นที่ใช้": [], "ช่องว่าง": ""})
    bk["ข้อเท็จจริง"] += [{**y, "รอบ": bk["รอบ"]} for y in facts_of(c, b)]; out = []
    for stage in ("ใหม่", "เติมแล้ว"):
        bk["สถานะ"][b] = {"ขั้น": stage, "ช่อง": {}, "ชั้น": DUG[c, b]["depth"], "เห็นแล้ว": [], "อ่านหน้าแล้ว": []}; g = {**f, f"_ต้นไม้-{c}.เดิม": dump(bk)}
        nb, a, n, _ = luna("4.7", c, g, NEW); tok += n; q = nb["คิว"]; res = {}
        if q: nb2, a2, n, _ = luna("4.8", c, {**f, f"_ต้นไม้-{c}.เดิม": dump(nb)}, NEW); tok += n; left = {t["รหัส"]: t for t in nb2["คิว"] + nb2["กำลังเจาะ"]}; log = nb2["บันทึก"]; res = {t["รหัส"]: (("เติม " + left[t["รหัส"]]["เติมให้"]) if left[t["รหัส"]]["เติมให้"] else "ข่าวใหม่") if t["รหัส"] in left else next((l.split("(", 1)[1].split("):")[0] for l in log if f"ไม่เจาะ {t['รหัส']} " in l), "?") for t in q}
        out.append((stage, [(r["ช่อง"], r["สถานะ"]) for r in a["record"]["ช่องว่าง"]], [one(r["คำตอบจากหน้า"])[:150] for r in a["record"]["อ่านเพิ่ม"]], [(t["ทิศ"], t["คำถาม"], res.get(t["รหัส"])) for t in q], sum(not one(r["คำถาม"]) for r in a["record"]["แถว"]), [l for l in nb["บันทึก"] if "ไม่ตาม" in l or "ไม่หยิบ" in l]))
    return c, b, out, tok


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as สอบ._PP, ThreadPoolExecutor(3) as ex:
        for c, b, out, tok in ex.map(one_branch, PICKS):
            print(f"\n■ {c[:6]}-{b} {one(DUG[c, b]['q'])[:150]} · token {tok}")
            for st, gaps, more, qs, empty, logs in out:
                print(f"  [{st}] ช่อง {gaps} · หยิบจากหน้า {len(more)} · ทิศว่าง {empty}"); [print("     หยิบ", m) for m in more]; [print(f"     {w} → {v} | {q}") for w, q, v in qs]; [print("     x", l[:170]) for l in logs]
