"""รันส่วนโปรแกรมกับ 119 ข่าว เรียงตามเวลา (0 โทเคน) แล้วเทียบกับ คาดไว้.json ที่ล็อกก่อนรัน"""
import json
import sys
from pathlib import Path

from อ่านข่าว import load119
import โปรแกรม as P

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
news = sorted(load119(), key=lambda x: (x["เวลา"], -x["เลข"]))
book = P.Book()
out = {}
for n in news:
    out[n["เลข"]] = {"หัว": n["หัว"], "เวลา": f"{n['เวลา']:%Y-%m-%d %H:%M}", "เรื่อง": P.stage0(n, book)}
(H / "ผลโปรแกรม119.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
main = {k: v["เรื่อง"][0] for k, v in out.items()}
E_ = json.loads((H / "คาดไว้.json").read_text(encoding="utf-8")) | json.loads((H / "คาดไว้_เกณฑ์2.json").read_text(encoding="utf-8"))
bad = []
chk = lambda ok, msg: bad.append(msg) if not ok else None  # noqa: E731
got = sorted(k for k in main if main[k]["ผล"] == "ดึงใหม่")
chk(got == E_["ดึงใหม่"], f"ดึงใหม่ ขาด {sorted(set(E_['ดึงใหม่']) - set(got))} เกิน {sorted(set(got) - set(E_['ดึงใหม่']))}")
for k, v in E_["เปิดเรื่องเอง_สั้น"].items():
    chk(all(main[i]["ผล"] == "สั้น" for i in v), f"{k}: {[(i, main[i]) for i in v]}")
cb = {k: [s for s in v["เรื่อง"] if s.get("ทาง") == "มติธนาคารกลาง"] for k, v in out.items()}
hit = sorted(k for k in cb if cb[k])
chk(hit == E_["มติเฟด"]["ต้องเจอใน"], f"มติเฟด ขาด {sorted(set(E_['มติเฟด']['ต้องเจอใน']) - set(hit))} เกิน {sorted(set(hit) - set(E_['มติเฟด']['ต้องเจอใน']))}")
op = [k for k in cb for s in cb[k] if s["ผล"] == "สั้น"]
chk(len(op) == 1, f"มติเฟดเปิด {op}")
for d, w in E_["ตลาดหุ้นต่างประเทศ_เปิดวันละ1"].items():
    g = [k for k in main if main[k]["ทาง"] == "หุ้นต่างประเทศ" and main[k]["ผล"] == "เจาะ" and out[k]["เวลา"].startswith(d)]
    chk(len(g) == w, f"หุ้นต่างประเทศ {d}: เปิด {g} คาด {w}")
chk(all(main[i]["ผล"] == "ประกอบ" for i in E_["ประกอบ"]), f"ประกอบ: {[(i, main[i]['ผล'], main[i]['ทาง']) for i in E_['ประกอบ'] if main[i]['ผล'] != 'ประกอบ']}")
chk(main[98]["ผล"] == "ตก", f"98 {main[98]}")
chk(main[86]["ผล"] == "เจาะ", f"86 {main[86]}")
for i, words in E_["เรื่องย่อยที่ต้องแตกได้"].items():
    sub = " ".join(load["ย่อหน้า"][s["ย่อหน้า"] - 1] for load in news if load["เลข"] == int(i) for s in out[int(i)]["เรื่อง"] if s["ทาง"] == "เรื่องย่อย")
    chk(all(w in sub for w in words), f"{i}: แตกไม่ครบ {words}")
chk(all(main[i]["ทาง"] == "ทั่วไป" for i in E_["ไปทางข่าวทั่วไป"]), f"ทางทั่วไป: {[(i, main[i]['ทาง'], main[i]['ผล']) for i in E_['ไปทางข่าวทั่วไป'] if main[i]['ทาง'] != 'ทั่วไป']}")
chk(all(main[i]["ทาง"] == "IPO" for i in E_["ไปทาง_IPO"]), f"IPO: {[(i, main[i]['ทาง']) for i in E_['ไปทาง_IPO']]}")
got = sorted(k for k in main if main[k]["ทาง"] == "รายงานประจำวัน")
chk(got == E_["ตก_รายงานประจำวัน"], f"รายงานประจำวัน ขาด {sorted(set(E_['ตก_รายงานประจำวัน']) - set(got))} เกิน {sorted(set(got) - set(E_['ตก_รายงานประจำวัน']))}")
for k, v in E_["เจาะเพราะเกิน2"].items():
    chk([i for i in main if main[i]["ทาง"] == k and main[i]["ผล"] == "เจาะ"] == v, f"{k} เกิน 2%: {[(i, main[i]) for i in main if main[i]['ทาง'] == k and main[i]['ผล'] == 'เจาะ']}")
print("ไม่ตรงที่คาด:", len(bad)); [print("  ✗", b) for b in bad]
print("เปิดเฟดที่ข่าว", op, "· พักรอวันประชุม", book.cb_wait)
print("อ่านไม่ออก:", *book.notes, sep="\n  ")
if "-v" in sys.argv:
    for k in sorted(out):
        for s in out[k]["เรื่อง"]:
            print(f"{k} [{s['ทาง']}] {s['ผล']} · {out[k]['หัว'][:60] if s['เรื่อง'] == 'เรื่องหลัก' else s['เรื่อง']} · {s['เหตุ'][:110]}{' · ' + s['ป้าย'][:60] if s.get('ป้าย') else ''}")
ai = [(k, s) for k in out for s in out[k]["เรื่อง"] if s["ผล"] == "ถาม AI"]
print("ต้องถาม AI", len(ai), "เรื่อง")
