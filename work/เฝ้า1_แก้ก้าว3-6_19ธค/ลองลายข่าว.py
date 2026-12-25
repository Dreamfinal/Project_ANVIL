"""ตัวจับสำเนา (ก้าว 5) กับข่าวจริงทุกข่าว: จับคู่ไหนบ้างใน 48 ชม. · 0 token"""
import re, sys, hashlib; from datetime import datetime, timedelta; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค")); from โกดัง import load, when  # noqa: E402
H = Path(__file__).resolve().parent; s = (H / "ใหม่45/2.5/เทียบซ้ำ.rules.py").read_text(encoding="utf-8"); exec(s[s.index("# ==== ลายข่าว"):s.index("# ==== จบลายข่าว")])
def pr(a):
    c, head, t = a; f = re.search(r"^- เวลา:\s*(.*)$", t, re.M); L = [x for x in t.partition("## เนื้อข่าว")[2].strip().splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")]
    return c, news_print(head, f[1] if f else "", L)
if __name__ == "__main__":
    z, V, D, card = load()
    with ProcessPoolExecutor(10) as ex: P = dict(ex.map(pr, [(c, t["หัวข่าว"], z.read(card[c]).decode("utf8", "replace")) for c, t in V.items()], chunksize=30))
    print("อ่านวันไม่ออก", sum(p.startswith("-.") for p in P.values()), "เนื้อสั้นไม่มีลาย", sum(p.endswith(".-") for p in P.values())); C = sorted(P, key=lambda c: V[c]["เวลา"]); body = []; head = []
    import collections; by = collections.defaultdict(list)  # (ตำแหน่ง, ค่า) → ข่าวก่อนหน้า: เทียบเฉพาะข่าวที่มีลายร่วมกัน ให้เสร็จเร็ว
    for b in C:
        _, t, _, bd = P[b].split("."); ks = [("h", t)] + ([(k, bd[3 * k:3 * k + 3]) for k in range(PRINT_N)] if bd != "-" else []); n = collections.Counter(a for k in ks for a in by[k])
        for a in sorted([a for a, m in n.items() if m >= PRINT_SAME or P[a].split(".")[1] == t], key=lambda a: V[a]["เวลา"], reverse=True):
            if when(V[b]["เวลา"]) - when(V[a]["เวลา"]) > timedelta(hours=48): break
            w = same_print(P[a], P[b])
            if w: (head if w.startswith("หัว") else body).append((V[a]["เว็บ"], V[b]["เว็บ"], V[a]["หัวข่าว"], V[b]["หัวข่าว"], V[a]["ทางออก"], V[b]["ทางออก"])); break
        for k in ks: by[k].append(b)
    OK = ("คิวก", "คิวข"); print("หัวตรง", len(head), "· ฉบับแรกผ่าน", sum(x[4] in OK for x in head), "| เนื้อเหมือน (หัวต่าง)", len(body), "· ฉบับแรกผ่าน", sum(x[4] in OK for x in body), "· เว็บเดียวกัน", sum(x[0] == x[1] for x in body))
    for x in body: print("  ", x[0][:12], x[1][:12], "|", x[2][:70], "||", x[3][:70], "|", x[4], x[5])
