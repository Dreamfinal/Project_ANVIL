"""ข่าวที่ v2 เคยถูกถอดแก่นเพราะอ้างข้อ T ที่ตกทีหลัง: ตรวจ T ก่อน (2.15 ด้วยคำตอบจริงของ Terra) แล้วให้ 3.1 3.2 3.3 ตัวจริงใน Dev ตั้งแก่นใหม่ด้วย Luna high · python ลองแก่น.py 1 <ลำดับข่าว> · 0 = นับอย่างเดียว (หนึ่งโปรเซสต่อข่าว กติกาใช้ตัวแปรกลางของโปรเซส)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "วง")); from ทดสอบ import *; import importlib.util
_s = importlib.util.spec_from_file_location("ลูน่า", W / "เฝ้า1_แก้ก้าว3-6_19ธค/ลูน่า.py"); LU = importlib.util.module_from_spec(_s); _s.loader.exec_module(LU); LU.OUT = Path(__file__).resolve().parent / "ผลลูน่า"
BOX.update({"3.1": "บอกแก่นข่าว", "3.2": "ผิดจากที่คาด", "3.3": "ชั่งน้ำหนักแก่นข่าว"}); CORE = ("_กิ่ง", "กิ่งทั้งหมด", "ตัดแต่งกิ่ง", "_ข้อเท็จจริงกิ่ง", "ผลกิ่ง", "_ต้นไม้", "_ห้อง", "_แก่นข่าว", "ใบแก่นข่าว")


def early(code):
    with zipfile.ZipFile(QZ) as z: qc = json.loads(z.read(f"{code}/ก่อน__QC"))
    f = piece(code); trunk = {k: v for k, v in f.items() if not k.startswith(CORE)}; x, out, _ = job("2.15", code, trunk, "before", ed=Y)
    if "prompt" in x: x, out, _ = job("2.15", code, trunk, "after", say(asked(x), qc), attempt=2, ed=Y)
    return f, qc, out


def cited(card): return sorted({p["รหัส"] for p in card.get("ส่วนประกอบ") or [] if p["รหัส"].startswith("T")})


def luna(no, code, files):
    d = next(DEV.glob(f"{no}_*")); sch = json.loads(next(d.glob("*.schema.json")).read_text(encoding="utf-8")); md = (d / "AGENTS.md").read_text(encoding="utf-8"); x = job(no, code, files, "before", ed=DEV)[0]; assert "prompt" in x, (no, x); said, tok = x["prompt"], 0
    for k in (1, 2, 3):
        a = LU.ask(f"{no}-{code}", LU.build(f"{no} {BOX[no]}", sch["properties"]["port"]["enum"], md, said), sch); tok += 0 if a.get("เก่า") else a.get("tokens") or 0
        if "ตอบ" not in a: continue
        r, out, _ = job(no, code, files, "after", a["ตอบ"], attempt=k, ed=DEV)
        if "error" not in r: return out, tok
        said = x["prompt"] + f"\nครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ: {r['error'][:2000]}\nตอบใหม่ให้ครบตามที่บอก\n"
    raise RuntimeError(f"{no} {code}")


def core(code):
    f, qc, t = early(code); old = J(f, "_แก่นข่าว-"); tok = 0
    for no in ("3.1", "3.2", "3.3"): t, n = luna(no, code, t); tok += n
    new = J(t, "_แก่นข่าว-"); return code, old, new, tok, {k for k, v in qc.items() if v["ตัดสิน"] in ("ระงับ", "ตัดท้าย")}


if __name__ == "__main__":
    with zipfile.ZipFile(QZ) as z: have = {x.split("/")[0]: json.loads(z.read(x)) for x in z.namelist() if x.endswith("/ก่อน__QC")}
    hit = [c for c in CODES if c in have and any(have[c].get(k, {}).get("ตัดสิน") in ("ระงับ", "ตัดท้าย") for k in cited(J(piece(c), "_แก่นข่าว-")))]; print("แก่นอ้างข้อ T ที่ตกหรือถูกตัดทีหลัง", len(hit), "จาก", sum(c in have for c in CODES))
    for c in hit[int(sys.argv[2]):int(sys.argv[2]) + 1] if int(sys.argv[1]) else []:
        code, old, new, tok, bad = core(c); print(f"\n{code[:6]} token {tok}\n  เดิม ({cited(old)} ตก {sorted(bad & set(cited(old)))}): {old['แก่น'][:260]}\n  ใหม่ ({cited(new)} ตก {sorted(bad & set(cited(new)))}) ผ่านครบ {new.get('แก่นผ่านตรวจครบ')}: {new['แก่น'][:260]}")
