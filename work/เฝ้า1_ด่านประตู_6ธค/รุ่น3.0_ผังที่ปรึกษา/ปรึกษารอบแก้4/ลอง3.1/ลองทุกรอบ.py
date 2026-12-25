"""ดีเซลกับ TISA: ตัดสินคำตอบเดิมทุกรอบด้วยกฎ 3.1 (0 โทเคน) + ข่าวไทยที่ตัวเช็กใหม่จับไม่ได้แต่ตัวเก่าจับได้"""
import sys, json, glob, importlib.util
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[1]
sys.path.insert(0, str(H)); import ชุดถาม as Q, โปรแกรม as P
sys.path.append(str(R)); from ข่าวเนื้อครบ import load_full
from อ่านข่าว import load119
sp = importlib.util.spec_from_file_location("old", R / "ชุดถาม.py"); O = importlib.util.module_from_spec(sp); sp.loader.exec_module(O)
for load, name in ((load119, "เนื้อเดิม"), (load_full, "เนื้อครบ")):
    N = {str(x["เลข"]): x for x in load()}
    for code, rounds in (("002", "ก ข ค ร3ก"), ("098.16", "ก ข ค ผัง1 ผัง2 ผัง3 ร3ก")):
        for r in rounds.split():
            if (r == "ร3ก") != (name == "เนื้อครบ"): continue
            x = {y["รหัส"]: y for y in json.loads((R / f"ผลลูน่า_{r}.json").read_text(encoding="utf-8"))}[code]
            num, _, sub = code.partition("."); n = N[str(int(num))]
            s = Q.Story(n, P.pieces(n["หัว"], n["ย่อหน้า"], int(sub) if sub else None)); a = dict(x["รอบแรก"]); a.setdefault("ประโยคหลัก", 1)
            j = Q.judge1(s, a); z = j if j["ผล"] == "ตก" else Q.judge2(s, j, x["รอบสอง"])
            print(code, r, x["ผล"], "→", z["ผล"], z["เหตุ"][:90])
for f in glob.glob(sys.argv[1] + "/**/ryt9*.md", recursive=True):
    ps = [p.strip() for p in Path(f).read_text(encoding="utf-8").split("## เนื้อข่าว", 1)[1].splitlines() if p.strip() and not p.startswith("คัดจากหน้า")]
    for k in (1, 3, 5):
        a = [p for p in ps if O.CHECK[k](p)]
        if a and not any(Q.CHECK[k](p) for p in ps): print("หาย C", k, Path(f).stem, a[0][:330])
