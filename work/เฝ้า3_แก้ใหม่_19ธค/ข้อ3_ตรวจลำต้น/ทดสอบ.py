"""เล่นซ้ำด้วยคำตอบจริงของ Terra ใน v2 (0 token): 2.15 ตัดสินข้อ T เหมือนที่ 5.1 เคยตัดสินไหม · 5.1 ใหม่ไม่ถามข้อ T ซ้ำ ถามข้อ B ครบเท่าเดิม และผลสุดท้ายของทุกข้อเหมือนเดิม"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "วง")); from ห้องวง import *; from collections import Counter; from concurrent.futures import ProcessPoolExecutor
Y = Path(__file__).resolve().parent / "ใหม่/ผู้ตรวจความหมาย.rules.py"; OLD = next(DEV.glob("5.1_*/*.rules.py")); BOX.update({"2.15": "ตรวจลำต้น", "5.1": "ผู้ตรวจความหมาย"}); QZ = W / "เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/ผลจริง_เฝ้า3v2_16-18ธค.zip"
BR = ("_กิ่ง", "กิ่งทั้งหมด", "ตัดแต่งกิ่ง", "_ข้อเท็จจริงกิ่ง", "ผลกิ่ง", "_ต้นไม้", "_ห้อง", "_แก่นข่าว", "ใบแก่นข่าว")
asked = lambda x: re.findall(r"^- รหัส (\S+) · หน้า", x.get("prompt", ""), re.M)  # noqa: E731
say = lambda ids, qc: {"port": "ตรวจแล้ว", "record": {"ข้อ": [{"รหัส": k, "ส่วน": qc[k]["ส่วน"]} for k in ids if k in qc]}}  # noqa: E731


def one(code):
    with zipfile.ZipFile(QZ) as z: qc = json.loads(z.read(f"{code}/ก่อน__QC"))
    f = piece(code); bk = J(f, "_ต้นไม้-"); n = Counter(); f.pop(f"_ต้นไม้-{code}.เดิม"); trunk = {k: v for k, v in f.items() if not k.startswith(BR)}; T = [x["รหัส"] for x in J(f, "_ข้อเท็จจริงลำต้น-")["ข้อเท็จจริง"]]
    if not all(k in qc and (qc[k]["ส่วน"] or qc[k]["ตัดสิน"] == "ระงับ") for k in T): return {"ข้าม": 1}
    x, out, _ = job("2.15", code, trunk, "before", ed=Y); assert "error" not in x, x
    if "prompt" in x:
        assert set(asked(x)) <= set(T); x, out, _ = job("2.15", code, trunk, "after", say(asked(x), qc), attempt=2, ed=Y); assert "error" not in x, x
    assert set(trunk) <= set(out) and not any(k.startswith(("ผลตรวจ", "_ผลตรวจ")) for k in out), set(trunk) - set(out)
    BOX["3.1"] = "บอกแก่นข่าว"; y = job("3.1", code, out, "before", ed=DEV)[0]; assert "prompt" in y, ("3.1", y); n["3.1 รับได้"] = 1  # กล่องถัดไปรับชิ้นนี้ได้จริง
    memo = json.loads(out[f"_ตรวจลำต้น-{code}.เดิม"]); left = {x["รหัส"]: x["ข้อความ"] for x in J(out, "_ข้อเท็จจริงลำต้น-")["ข้อเท็จจริง"]}; assert set(left) == set(memo["ข้อ"]) and all(left[k] == v["ประโยค"] for k, v in memo["ข้อ"].items())
    for k in T:
        bad = qc[k]["ตัดสิน"] == "ระงับ"; n["T"] += 1; n["T ตก"] += k not in left; n["T ตัดสินเหมือนเดิม"] += bad == (k not in left) and (bad or left[k] == qc[k]["ประโยค"])
    assert n["T ตัดสินเหมือนเดิม"] == len(T), (code, [(k, qc[k]["ตัดสิน"], qc[k]["เหตุ"][:80], k in left) for k in T])
    rest = {k: v for k, v in f.items() if k.startswith(BR)}; full = {**out, **rest}  # 5.1 ใหม่ ต่อท้าย
    a, b = job("5.1", code, f, "before", ed=OLD)[0], job("5.1", code, full, "before", ed=Y)[0]; A, B = asked(a), asked(b); assert not [k for k in B if k[0] == "T"] and [k for k in A if k[0] != "T"] == B, (A, B); n["ถามเดิม"], n["ถามใหม่"] = len(A), len(B)
    n["คำสั่งเดิม"], n["คำสั่งใหม่"] = len(a.get("prompt", "")), len(b.get("prompt", ""))
    if all(k in qc for k in B):
        out2 = job("5.1", code, full, "after", say(B, qc), attempt=2, ed=Y)[1] if B else job("5.1", code, full, "before", ed=Y)[1]; doc = json.loads(out2[f"_ผลตรวจตัวเลข-{code}.json"])
        txt = out2[f"ผลตรวจตัวเลข-{code}.md"].decode(); assert all(k in doc for k in left) and all(f"**{k}** {v}" in txt for k, v in left.items()); n["5.1 ท้ายสายครบ"] = 1
    return dict(n)


def safe(c):
    try: return one(c)
    except Exception as e: return {"ผิด": f"{c} {type(e).__name__} {str(e)[:500]}"}  # noqa: BLE001


if __name__ == "__main__":
    with zipfile.ZipFile(QZ) as z: have = {x.split("/")[0] for x in z.namelist() if x.endswith("/ก่อน__QC")}
    cs = [c for c in CODES if c in have][:int(sys.argv[1])]; S = Counter(); bad = []
    with ProcessPoolExecutor(8) as ex:
        for r in ex.map(safe, cs): bad += [r["ผิด"]] if "ผิด" in r else []; S.update({k: v for k, v in r.items() if k != "ผิด"})
    print(len(cs), "ข่าว", dict(S)); print(*bad[:6], sep="\n"); print("ผิด", len(bad))
