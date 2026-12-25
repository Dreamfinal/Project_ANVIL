"""นับผลลองเร็ว (กล่อง 4.1ข เดียว) เทียบเฉลยชุด 147 และผลรอบ v24-1 ในโรงงานแล็บ · 7 ธ.ค. 2569
รัน: PYTHONIOENCODING=utf-8 python นับ.py v25ก v25ข
"""
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
S = H.parent
J = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
PIECES = [x["รหัส"] for x in J(S / "pieces.json")]


def key() -> dict:
    """เฉลยแบบเดียวกับ นับ147.py: กรรมการเห็นตรงกัน → ผมตัดสิน → นโยบายคุณTop ชนะ"""
    a = {x["รหัส"]: x["ผล"] for i in (1, 2, 3) for x in J(S / "กรรมการ" / f"A-{i}.json")}
    b = {x["รหัส"]: x["ผล"] for i in (1, 2, 3) for x in J(S / "กรรมการ" / f"B-{i}.json")}
    mine = {x["รหัส"]: x["ผล"] for x in J(S / "กรรมการ" / "ผมตัดสิน.json")}
    ans = {}
    for k in PIECES:
        if (a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ"):
            ans[k] = a[k] != "ไม่ทำ"
        elif k in mine:
            ans[k] = mine[k] != "ไม่ทำ"
    for x in J(S / "กรรมการ" / "นโยบายคุณTop.json")["ข่าว"]:
        ans[x["รหัส"]] = x["ผล"] != "ไม่ทำ"
    return ans


SEND = {"คิวก", "คิวข", "คิวรอ"}
ans = key()
v24 = J(S / "รอบv24-1" / "ผล.json")
rounds = sys.argv[1:]
res = {r: {x["fid"]: x for x in J(H / r / "ทั้งหมด.json")} for r in rounds}
ids = sorted(res[rounds[0]], key=lambda k: (not ans[k], k))
print("| รหัส | หัวข่าว | เฉลย | v24 โรงงาน | " + " | ".join(rounds) + " |")
print("|---|---|---|---|" + "---|" * len(rounds))
for k in ids:
    t = res[rounds[0]][k]["title"][:45]
    cells = []
    for r in rounds:
        x = res[r][k]
        kinds = x.get("nv", {}).get("ผลกระทบ", {}).get("ชนิดที่เก็บ", {})
        mark = ",".join(("ก.ล.ต." if n.startswith("กฎ") else "เทค") + ("หลัก" if v.get("เป็นเรื่องหลักของข่าว") else "เอ่ย")
                        for n, v in kinds.items() if v.get("มี"))
        ok = (x["card"] in SEND) == ans[k]
        cells.append(f"{x['card']}{' ' + mark if mark else ''} {'✓' if ok else '✗'}")
    print(f"| {k} | {t} | {'ทำ' if ans[k] else 'ไม่ทำ'} | {v24.get(k)} | " + " | ".join(cells) + " |")
for r in rounds:
    good = sum(ans[k] and res[r][k]["card"] in SEND for k in ids)
    bad = sum(not ans[k] and res[r][k]["card"] in SEND for k in ids)
    right = sum((res[r][k]["card"] in SEND) == ans[k] for k in ids)
    tok = sum(t["tokens"] or 0 for x in res[r].values() for t in x["tries"])
    print(f"\n{r}: ถูก {right}/{len(ids)} · ของดีผ่าน {good}/{sum(ans[k] for k in ids)} · ส่งพลาด {bad} · token {tok:,}")
same = sum(len({res[r][k]['card'] in SEND for r in rounds}) == 1 for k in ids)
print(f"สองรอบตัดสินส่ง/ไม่ส่งตรงกัน {same}/{len(ids)}")
