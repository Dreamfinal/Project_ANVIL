"""ขั้น 0ค: วัดตัวอ่านกับเฉลยมือ (0ค_เฉลยมือ.json · ทำก่อนเขียนตัวอ่าน)

ทุกแถวของเฉลย → ตัวชี้แบบที่ AI จะส่ง (หน้า บรรทัด ค่า บทบาทจากชุดปิด สินทรัพย์ของข่าว วันที่อ้าง)
  เฉลย "อ่าน"   → ต้องรับ ค่าตรง วันตรง (ถ้าเฉลยมีวัน)
  เฉลย "ปฏิเสธ" → ต้องไม่รับ (ตัวชี้อ้างว่าเป็นราคา/บทบาทที่ผิด แบบที่ AI อาจพลาด)
เส้นผ่าน (ล็อกในแผน): อ่านถูก ≥ 95% · อ่านผิดแล้วไม่รู้ตัว = 0

python ลองตัวอ่าน.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import ตัวอ่าน as R  # noqa: E402

KEY = json.loads((H / ("0ค_เฉลยทดสอบ.json" if "ทดสอบ" in sys.argv[1:] else "0ค_เฉลยมือ.json")).read_text(encoding="utf-8"))
CLS = json.loads((H / "0ข_แยกประเภท.json").read_text(encoding="utf-8"))["ท่อน"]
WORDS = {}
for r in CLS:
    for n in r["ตัวเลข"]:
        WORDS.setdefault(r["ข่าว"], set()).update(n["คำหา"])
ORDER = [("ทั้งแถว", "เปิด"), ("ต่ำสุด", "ต่ำสุด"), ("รับซื้อ", "รับซื้อ"), ("ขายออก", "ขายออก"), ("เดิม", "เดิม"),
         ("สูงสุด", "สูงสุด"), ("เปิด", "เปิด"), ("ปิด", "ปิด"), ("ราคา ณ เวลา", "ราคา ณ เวลา"), ("เดิม", "เดิม"), ("เปลี่ยน", "เปลี่ยน"),
         ("แนวรับ", "ราคา ณ เวลา"), ("Pivot", "ราคา ณ เวลา"), ("แนวต้าน", "ราคา ณ เวลา"), ("ระดับที่คาด", "ราคา ณ เวลา"),
         ("ราคาหุ้น", "ปิด"), ("ราคา", "ราคา ณ เวลา")]


def role_of(text: str) -> str:
    return next((r for w, r in ORDER if w in text), "ค่า")


def pointer(k: dict) -> dict:
    page = f"บัญชีรอบ{k['รอบ']}/{k['ข่าว']}/ต้นฉบับ/{k['หน้า']}"
    val = k["ค่า"]
    if val is None:  # ทั้งแถวเสีย: ชี้ตัวเลขตัวแรกของแถวว่าเป็นราคาเปิด
        line = (R.Path(H.parent / "ชุดคนเขียน" / page)).read_text(encoding="utf-8").splitlines()[k["บรรทัด"] - 1]
        val = re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", line.split("|", 2)[2])[0]
    val = str(val).replace("–", "-").split("-")[0]
    m = re.match(r"(20\d\d-\d\d-\d\d)", k["เมื่อ"] or "")
    return {"หน้า": page, "บรรทัด": k["บรรทัด"], "ค่า": val, "บทบาท": role_of(k["บทบาท"]),
            "สินทรัพย์": sorted(WORDS.get(k["ข่าว"], [])), "วัน": m.group(1) if m else None}


R.ROLE["ค่า"] = []  # บทบาท "ค่า" (เงินอุดหนุน ค่าธรรมเนียม ฯลฯ) ตรวจแค่สินทรัพย์และวัน
_orig = R.read


def read(ptr):
    if ptr["บทบาท"] == "ค่า":
        R.ROLE["ค่า"] = [""]  # คำว่างเจอเสมอ = ไม่บังคับคำของบทบาท
    return _orig(ptr, H.parent / "ชุดคนเขียน")


tally, rows = Counter(), []
for k in KEY:
    p = pointer(k)
    try:
        r = read(p)
    except Exception as e:  # noqa: BLE001
        r = {"รับ": False, "เหตุ": f"ตัวอ่านล้ม: {type(e).__name__} {e}"}
    if k["ผล"] == "อ่าน":
        ok = r["รับ"] and abs(r["ค่า"] - float(p["ค่า"].replace(",", ""))) < 1e-9 and (p["วัน"] is None or r["วัน"] == p["วัน"])
        kind = "อ่านถูก" if ok else ("อ่านผิดไม่รู้ตัว" if r["รับ"] else "พลาด (ปฏิเสธทั้งที่ควรอ่าน)")
    else:
        kind = "ปฏิเสธถูก" if not r["รับ"] else "อ่านผิดไม่รู้ตัว"
    tally[kind] += 1
    rows.append((kind, k, p, r))
n_read = sum(k["ผล"] == "อ่าน" for k in KEY)
print(f"เฉลย {len(KEY)} ค่า (ต้องอ่าน {n_read} · ต้องปฏิเสธ {len(KEY) - n_read}) · {dict(tally)}")
print(f"อ่านถูก {tally['อ่านถูก']}/{n_read} = {tally['อ่านถูก'] / n_read:.1%} (เส้น ≥ 95%) · อ่านผิดไม่รู้ตัว {tally['อ่านผิดไม่รู้ตัว']} (เส้น 0)")
for kind, k, p, r in rows:
    if kind not in ("อ่านถูก", "ปฏิเสธถูก"):
        print(f"- {kind}: ร{k['รอบ']} {k['ข่าว'][:4]} {k['หน้า'][:40]} บ.{k['บรรทัด']} {k['ค่า']} [{k['บทบาท']}→{p['บทบาท']}] "
              f"{k['เมื่อ']} · {r.get('เหตุ') or (r.get('วัน'), r.get('ที่มาของวัน'))}")
