"""ห้องทดลองผู้อ่าน: Luna ผู้เชี่ยวชาญรุมตรวจ vs Terra ตัวเดียว (6 ธ.ค. 2569 · คุณTop: "ลองทำแล็บที Luna รุม vs terra ตัวเดียว ใครตรวจได้ดีกว่ากัน")

ของที่ตรวจ: กลุ่มผู้อ่านที่แบบ ข และ ค คิดไว้แล้วใน ผล/<ข่าว>/ (ไม่คิดใหม่) · Terra ตัดสินไว้แล้วในรอบแรก (ผู้ตรวจ.answer.json)
Luna รุม: ผู้เชี่ยวชาญ 5 ตัวตามเส้นเงิน โปรแกรมส่งแต่ละกลุ่มให้ผู้เชี่ยวชาญของเส้นนั้น · เกณฑ์ ตรง/ไกล/ขยะ คำเดียวกับ Terra ทุกคำ
กรรมการ: ข้อที่สองฝั่งตอบตรงกัน = น่าจะถูก · ข้อที่ไม่ตรงกัน เขียนลง ใบตัดสิน_คุณTop.md ให้คุณTop ตัดสิน
(ใช้ Terra เป็นกรรมการแล้วให้ Terra แข่งเองด้วยไม่ได้ ผลจะเข้าข้าง Terra เสมอ)
รัน: cd work/เฝ้า123_วางทฤษฎี_5ธค/ห้องทดลอง_ผู้อ่าน && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe รุม.py
"""
import json
from concurrent.futures import ThreadPoolExecutor

from ลอง import JUDGE, LUNA, OUT, ask  # noqa: E402

EXPERTS = {
    "รายจ่าย": "ค่าครองชีพของครัวเรือนไทย: ราคาสินค้า อาหาร พลังงาน ค่าเดินทาง ค่าบริการ และการส่งผ่านต้นทุนไปถึงราคาขายปลีก",
    "รายได้": "รายได้ของคนทำงานและกิจการไทย: ค่าจ้าง การจ้างงาน SME เกษตรกร ผู้ส่งออก ท่องเที่ยว และห่วงโซ่ผู้ขายวัตถุดิบ",
    "ทรัพย์สิน": "การลงทุนของคนไทย: หุ้นไทยและต่างประเทศ กองทุนรวม ทอง พันธบัตร หุ้นกู้ คริปโต อสังหาฯ และอัตราแลกเปลี่ยนที่กระทบมูลค่า",
    "หนี้": "หนี้ครัวเรือนและธุรกิจ: ดอกเบี้ยเงินกู้ ค่างวด บัตรเครดิต เช่าซื้อ และนโยบายดอกเบี้ย",
    "รัฐ": "เงินที่ผ่านรัฐ: ภาษี สวัสดิการ เงินช่วยเหลือ ประกันสังคม งบประมาณ และค่าเวนคืน",
}


def expert_prompt(line: str) -> str:
    return (f"คุณเป็นผู้เชี่ยวชาญเฉพาะด้าน {EXPERTS[line]} ตรวจเฉพาะกลุ่มที่อยู่ในด้านของคุณ ใช้ความรู้ด้านนี้ดูว่าทางเงินที่เสนอเป็นจริงแค่ไหน\n"
            + JUDGE.replace("3 ลิสต์ (X Y Z) ที่ทำมาคนละวิธี", "หลายกลุ่ม")
            .split("แล้วตอบ:")[0]
            + "ตอบ \"ตัดสิน\" ครบทุกรหัสที่ได้รับ ไม่ต้องตอบเรื่องอื่น\n")


SCHEMA = {"type": "object", "additionalProperties": False, "required": ["ตัดสิน"], "properties": {"ตัดสิน": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["รหัส", "ผล", "เหตุผล"], "properties": {
        "รหัส": {"type": "string"}, "ผล": {"type": "string", "enum": ["ตรง", "ไกล", "ขยะ"]}, "เหตุผล": {"type": "string"}}}}}}


def one(d) -> list[dict]:
    res = json.loads((d / "ผล.json").read_text(encoding="utf-8"))
    text = (d / "ข่าวต้นทาง.md").read_text(encoding="utf-8")
    tag = res["judge"]["tag"]
    terra = {v["รหัส"].strip(): v for v in res["judge"]["ans"]["ตัดสิน"]}
    items = []  # รหัสเดียวกับที่ Terra เห็น
    for arm in ("ข", "ค"):
        ok = [g for g in res["arms"][arm]["groups"] if g["โปรแกรม"] == "ผ่าน"]
        items += [(f"{tag[arm]}{i}", arm, g) for i, g in enumerate(ok, 1)]
    rows, tokens = [], 0
    for line in EXPERTS:
        mine = [(k, a, g) for k, a, g in items if g["เส้น"] == line]
        if not mine:
            continue
        lst = "\n".join(f"- {k} · {g['กลุ่มคน']} · เส้น {g['เส้น']} · ทิศ {g['ทิศ']} · ทาง: {g['ทาง']} · วัดด้วย: {g['ตัวเลขที่วัดได้']}"
                        for k, a, g in mine)
        ans, tok, _ = ask(d, f"รุม-{line}", expert_prompt(line) + "\n----- ข่าวต้นทาง -----\n" + text + "\n----- จบข่าว -----\n\nกลุ่มที่ต้องตรวจ:\n" + lst,
                          SCHEMA, LUNA)
        tokens += tok or 0
        got = {x["รหัส"].strip(): x for x in ans["ตัดสิน"]}
        for k, a, g in mine:
            lv, tv = got.get(k), terra.get(k)
            rows.append({"news": res["title"][:60], "fid": res["fid"], "id": k, "arm": a, "line": line, "group": g["กลุ่มคน"], "way": g["ทาง"],
                         "luna": lv["ผล"] if lv else "?", "luna_why": lv["เหตุผล"] if lv else "", "terra": tv["ผล"] if tv else "?",
                         "terra_why": tv["เหตุผล"] if tv else ""})
    for r in rows:
        r["tokens_news"] = tokens
    return rows


if __name__ == "__main__":
    dirs = [p for p in sorted(OUT.iterdir()) if (p / "ผล.json").exists()]
    with ThreadPoolExecutor(6) as ex:
        rows = [r for rs in ex.map(one, dirs) for r in rs]
    (OUT / "รุม.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    same = [r for r in rows if r["luna"] == r["terra"]]
    diff = [r for r in rows if r["luna"] != r["terra"]]
    tok = sum({r["fid"]: r["tokens_news"] for r in rows}.values())
    md = [f"# Luna ผู้เชี่ยวชาญ 5 ตัวรุมตรวจ vs Terra ตัวเดียว ({len(rows)} กลุ่มจาก 20 ข่าว)", "",
          f"- ตอบตรงกัน {len(same)} · ไม่ตรงกัน {len(diff)} · token Luna รุม {tok:,}", "",
          "| Terra \\ Luna รุม | ตรง | ไกล | ขยะ |", "|---|---|---|---|"]
    for t in ("ตรง", "ไกล", "ขยะ"):
        md.append(f"| **{t}** | " + " | ".join(str(sum(1 for r in rows if r["terra"] == t and r["luna"] == lv)) for lv in ("ตรง", "ไกล", "ขยะ")) + " |")
    md += ["", "| เส้น (ผู้เชี่ยวชาญ) | กลุ่ม | ตรงกับ Terra |", "|---|---|---|"]
    for line in EXPERTS:
        rs = [r for r in rows if r["line"] == line]
        if rs:
            md.append(f"| {line} | {len(rs)} | {sum(r['luna'] == r['terra'] for r in rs)} |")
    (OUT / "สรุป_รุม.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    # ใบตัดสินให้คุณTop: เฉพาะข้อที่ไม่ตรงกัน ไม่บอกว่าความเห็นไหนของใคร (สลับด้วยลำดับคงที่)
    sheet = ["# ใบตัดสิน: ข้อที่ผู้ตรวจ 2 ฝั่งเห็นไม่ตรงกัน", "",
             "อ่านข่าวกับกลุ่มคนแล้วเลือกว่า **ตรง** (เงินเขาขยับจริงจากข่าวนี้ และคุ้มเขียนบทความให้เขา) · **ไกล** (โยงได้แต่เล็กหรือห่างเกินไป) · "
             "**ขยะ** (ไม่ขยับ หรือเดา) · ความเห็น ก กับ ข มาจากผู้ตรวจคนละฝั่ง สลับกันแบบสุ่ม ไม่บอกว่าใครเป็นใคร", "",
             "| # | ข่าว | กลุ่มคน · ทางเงิน | ความเห็น ก | ความเห็น ข | คุณTop ว่า |", "|---|---|---|---|---|---|"]
    key = []
    for n, r in enumerate(diff, 1):
        a_is_luna = sum(map(ord, r["id"] + r["fid"])) % 2 == 0
        a, b = ((r["luna"], r["luna_why"]), (r["terra"], r["terra_why"])) if a_is_luna else ((r["terra"], r["terra_why"]), (r["luna"], r["luna_why"]))
        sheet.append(f"| {n} | {r['news'][:45]} | {r['group'][:60]} · {r['way'][:90]} | {a[0]}: {a[1][:110]} | {b[0]}: {b[1][:110]} |  |")
        key.append({"n": n, "id": r["id"], "fid": r["fid"], "ก": "Luna" if a_is_luna else "Terra"})
    (H := OUT.parent / "ใบตัดสิน_คุณTop.md").write_text("\n".join(sheet).replace("\\|", "/") + "\n", encoding="utf-8")
    (OUT / "ใบตัดสิน_เฉลย.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md))
    print(f"\nใบตัดสิน {len(diff)} ข้อ → {H}")
