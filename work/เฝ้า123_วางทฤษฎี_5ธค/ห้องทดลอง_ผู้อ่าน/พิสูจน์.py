"""พิสูจน์กติกา "เก็บเฉพาะกลุ่มที่ Terra และ Luna รุมว่าตรงทั้งคู่" กับข่าวชุดใหม่ (6 ธ.ค. 2569 · คุณTop: "พิสูจน์สิ")

กติกานี้คิดจากข่าวชุดแรก จึงต้องลองกับข่าวที่ไม่เคยใช้:
1. สุ่มข่าว 20 ข่าวจากข่าวต้นทางในฐานข้อมูลเฝ้า 1 จริง (อ่านอย่างเดียว · สุ่มด้วย seed คงที่ ไม่เลือกเอง · ตัดข่าว 20 ข่าวของชุดแรก)
2. Luna คิดผู้อ่านแบบ ค (AI + เมนูทะเบียน) · ด่านโปรแกรม
3. Terra ตัวเดียวตัดสินทั้งลิสต์ · Luna ผู้เชี่ยวชาญ 5 ตัวตามเส้นเงินตัดสิน (คำเกณฑ์เดียวกันทุกคำ)
4. เขียน ผล_พิสูจน์/ใบกรรมการ.md ให้กรรมการภายนอก 2 ตัวตัดสินทุกกลุ่มแบบไม่เห็นความเห็นของใคร
5. `--score`: นับเทียบกับกรรมการ (ใช้เฉพาะกลุ่มที่กรรมการ 2 ตัวเห็นตรงกันเป็นคำตอบ)
รัน: cd work/เฝ้า123_วางทฤษฎี_5ธค/ห้องทดลอง_ผู้อ่าน && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe พิสูจน์.py [--score]
"""
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ลอง
from ลอง import LUNA, RULER, TERRA, WIDE, arm_bc, ask, blob, cl
from รุม import EXPERTS, SCHEMA, expert_prompt

H = Path(__file__).resolve().parent
OUT = H / "ผล_พิสูจน์"
N = 60  # 20 ข่าวแรกได้แค่ 19 กลุ่ม (ส่วนใหญ่เป็นข่าวสรุปตลาด) จึงสุ่มต่อ · 20 ข่าวแรกเหมือนเดิมเพราะ seed เดิม
SEED = 20261206
TERRA_PROMPT = expert_prompt("รายจ่าย").split("\n", 1)[1]  # เกณฑ์เดียวกับผู้เชี่ยวชาญ ไม่มีบรรทัดความเชี่ยวชาญ


def pick() -> list[tuple[str, str, str]]:
    db = cl[cl["anvil"].factory_dbs.find_one({"name": "เฝ้า 1 เฝ้าคู่แข่ง"})["db"]]
    pat = re.compile(r"(?:^|/)ข่าวต้นทาง-([0-9a-f]{10})\.md$")
    seen = {}
    for p in db.packets.find({"items.name": {"$regex": r"ข่าวต้นทาง-[0-9a-f]{10}[.]md"}}, {"items": 1, "data": 1}).sort("created_at", -1).limit(3000):
        for it in p["items"]:
            m = pat.search(it["name"])
            if m and m.group(1) not in seen:
                seen[m.group(1)] = (it["sha256"], (((p.get("data") or {}).get("values") or {}).get("title") or ""))
    pool = sorted(k for k in seen if k not in set(RULER + WIDE))
    first = random.Random(SEED).sample(pool, 20)  # ชุดแรกที่รันไปแล้ว
    more = random.Random(SEED + 1).sample([k for k in pool if k not in first], N - 20)
    return [(k, *seen[k]) for k in first + more]


def one(fid: str, sha: str, title: str) -> dict:
    d = OUT / fid
    d.mkdir(parents=True, exist_ok=True)
    text = blob(sha).decode("utf-8")
    (d / "ข่าวต้นทาง.md").write_text(text, encoding="utf-8")
    groups, _ = arm_bc(d, text, "ค")
    ok = [g for g in groups if g["โปรแกรม"] == "ผ่าน"]
    items = [(f"G{i}", g) for i, g in enumerate(ok, 1)]
    out = {"fid": fid, "title": title or text.splitlines()[0][:80], "groups": [{"id": k, **g} for k, g in items], "terra": {}, "luna": {}}
    if not items:
        return out
    line_of = lambda k, g: f"- {k} · {g['กลุ่มคน']} · เส้น {g['เส้น']} · ทิศ {g['ทิศ']} · ทาง: {g['ทาง']} · วัดด้วย: {g['ตัวเลขที่วัดได้']}"  # noqa: E731
    news = "\n----- ข่าวต้นทาง -----\n" + text + "\n----- จบข่าว -----\n\nกลุ่มที่ต้องตรวจ:\n"
    ans, _, _ = ask(d, "Terra", TERRA_PROMPT + news + "\n".join(line_of(k, g) for k, g in items), SCHEMA, TERRA)
    out["terra"] = {x["รหัส"].strip(): x["ผล"] for x in ans["ตัดสิน"]}
    for line in EXPERTS:
        mine = [(k, g) for k, g in items if g["เส้น"] == line]
        if mine:
            ans, _, _ = ask(d, f"รุม-{line}", expert_prompt(line) + news + "\n".join(line_of(k, g) for k, g in mine), SCHEMA, LUNA)
            out["luna"].update({x["รหัส"].strip(): x["ผล"] for x in ans["ตัดสิน"]})
    (d / "ผล.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("เสร็จ", fid, out["title"][:50], len(items), "กลุ่ม", flush=True)
    return out


def sheet(results: list[dict]) -> None:
    md = ["# ใบกรรมการ: ข่าวชุดใหม่ 20 ข่าว", "", "ตัดสินทุกกลุ่ม: ตรง · ไกล · ขยะ (เกณฑ์ในคำสั่งงาน) · ข่าวเต็มอยู่ที่ `ผล_พิสูจน์/<รหัสข่าว>/ข่าวต้นทาง.md`", ""]
    for r in results:
        md.append(f"## {r['fid']} · {r['title'][:90]}")
        if not r["groups"]:
            md.append("- (ไม่มีกลุ่ม: คนคิดบอกว่าไม่มีใครเงินขยับ)")
        for g in r["groups"]:
            md.append(f"- {r['fid']}:{g['id']} · {g['กลุ่มคน']} · เส้น {g['เส้น']} · ทิศ {g['ทิศ']} · ทาง: {g['ทาง']}")
        md.append("")
    (OUT / "ใบกรรมการ.md").write_text("\n".join(md), encoding="utf-8")


def score() -> None:
    rows = []
    judges = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("กรรมการ-*.json"))]
    assert len(judges) == 2, "ต้องมีกรรมการ 2 ไฟล์"
    ref = [{x["รหัส"]: x["ผล"] for x in j} for j in judges]
    for p in sorted(OUT.glob("*/ผล.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        for g in r["groups"]:
            k = f"{r['fid']}:{g['id']}"
            rows.append({"k": k, "t": r["terra"].get(g["id"], "?"), "l": r["luna"].get(g["id"], "?"), "j1": ref[0].get(k), "j2": ref[1].get(k)})
    agree = [x for x in rows if x["j1"] and x["j1"] == x["j2"]]
    keep = {"Terra ตัวเดียว": lambda x: x["t"] == "ตรง", "Luna รุม": lambda x: x["l"] == "ตรง",
            "ตรงทั้งคู่ (Terra และ Luna รุม)": lambda x: x["t"] == "ตรง" and x["l"] == "ตรง",
            "ตรงอย่างน้อยหนึ่ง": lambda x: x["t"] == "ตรง" or x["l"] == "ตรง", "ไม่มีด่าน (เก็บหมด)": lambda x: True}
    good = [x for x in agree if x["j1"] == "ตรง"]
    md = [f"# ผลพิสูจน์: ข่าวชุดใหม่ 60 ข่าว · {len(rows)} กลุ่ม", "",
          f"- กรรมการ 2 ตัวเห็นตรงกัน {len(agree)} / {len(rows)} กลุ่ม (ใช้เฉพาะชุดนี้เป็นคำตอบ) · ในนั้นกรรมการว่า ตรง {len(good)} · "
          f"ไกล {sum(x['j1'] == 'ไกล' for x in agree)} · ขยะ {sum(x['j1'] == 'ขยะ' for x in agree)}", "",
          "| ด่าน | เก็บไว้ | ในที่เก็บ ตรงจริง | ในที่เก็บ ไกล/ขยะ | ของดีที่เก็บได้ (จาก " + str(len(good)) + ") | ตัดสินเก็บ/ไม่เก็บถูก |",
          "|---|---|---|---|---|---|"]
    for name, f in keep.items():
        kept = [x for x in agree if f(x)]
        right = sum(f(x) == (x["j1"] == "ตรง") for x in agree)
        md.append(f"| {name} | {len(kept)} | {sum(x['j1'] == 'ตรง' for x in kept)} | {sum(x['j1'] != 'ตรง' for x in kept)} | "
                  f"{sum(f(x) for x in good)} | {right} / {len(agree)} ({100 * right / len(agree):.0f}%) |")
    (OUT / "สรุป.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    if "--score" in sys.argv:
        score()
        sys.exit(0)
    OUT.mkdir(exist_ok=True)
    news = pick()
    print("ข่าวชุดใหม่:", [n[0] for n in news])
    with ThreadPoolExecutor(4) as ex:
        results = list(ex.map(lambda n: one(*n), news))
    sheet(results)
    print("กลุ่มรวม", sum(len(r["groups"]) for r in results))
    _ = ลอง  # noqa
