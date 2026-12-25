"""ทำ qc_lanes.py (รายชื่อสายของเฝ้า 4 ที่กล่อง 8.1 ตรวจครบ ใช้บอกว่าบทความมาจากสายไหน) จากผังของโรงงาน

ใช้: python ทำรายชื่อสาย.py <ผัง.json> <ไฟล์ปลายทาง qc_lanes.py> [--v2 <รหัสกรุ๊ป> ...] [--v2-polish <รหัสกรุ๊ป> ...]

- สายของทีมเขียนตายตัวไว้ใน TEAM ข้างล่าง (รหัสกรุ๊ปจากผังเฝ้า 4 วันที่ 4 ธ.ค. 2569)
- กรุ๊ปนักเขียน/นักเกลา v2 ของชุด E ยังไม่อยู่ในผัง: ใส่รหัสกรุ๊ปด้วย --v2 / --v2-polish หลังวางกรุ๊ปแล้ว แล้วรันไฟล์นี้ใหม่
- กล่องในกรุ๊ปย่อยนับเป็นของกรุ๊ปใหญ่ (เช่น ทีมนักเขียน 11 โต๊ะ อยู่ใน Nu)
- อย่าแก้ qc_lanes.py ด้วยมือ ให้รันไฟล์นี้ใหม่ทุกครั้งที่ผังเปลี่ยน
"""

import json
import sys
from pathlib import Path

# รหัสกรุ๊ป → (รหัสสายสั้น ใช้ในชื่อไฟล์, ชื่อสายภาษาคน)
TEAM = {
    "g_m884yuohm": ("ทีม-สาย1", "ทีม · สาย 1 เขียนและตรวจต้นฉบับ"),
    "g_w4s2lane": ("ทีม-สูตร2", "ทีม · นักเขียนสูตร2"),
    "g_1wmxkegqf": ("ทีม-Big", "ทีม · Big"),
    "g_88blqt7ao": ("ทีม-Nu", "ทีม · Nu"),
    "g_4v8ugp8gn": ("ทีม-NuV2", "ทีม · Nu V2"),
    "g_gpt": ("ทีม-ChatGPT", "ทีม · นักเขียน ChatGPT"),
}
# นักเกลาที่รับร่างจากหลายสาย: บทความที่ผ่านกรุ๊ปนี้ = สายของนักเขียน + "-เกลา"
TEAM_POLISH = {"g_bh8xdtilk": "นักเกลา ChatGPT"}


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        sys.exit(__doc__)
    flow = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    out = Path(argv[1])
    v2, v2_polish, mode = [], [], None
    for a in argv[2:]:
        if a in ("--v2", "--v2-polish"):
            mode = a
        elif mode == "--v2":
            v2.append(a)
        elif mode == "--v2-polish":
            v2_polish.append(a)
        else:
            sys.exit(f"ไม่รู้จัก {a!r}: ใส่รหัสกรุ๊ปหลัง --v2 หรือ --v2-polish")
    nodes = {n["id"]: n for n in flow["nodes"]}
    for g in [*TEAM, *TEAM_POLISH, *v2, *v2_polish]:
        if g not in nodes or nodes[g]["kind"] != "group":
            sys.exit(f"ไม่พบกรุ๊ป {g} ในผัง (ผังเปลี่ยนแล้ว? แก้ TEAM ในไฟล์นี้ก่อน)")

    def top(nid: str, wanted: set[str]) -> str | None:
        while nid:
            if nid in wanted:
                return nid
            nid = nodes.get(nid, {}).get("parent")
        return None

    wanted = set(TEAM) | set(TEAM_POLISH) | set(v2) | set(v2_polish)
    boxes: dict[str, list[str]] = {g: [] for g in wanted}
    for n in flow["nodes"]:
        if n["kind"] != "box":
            continue
        g = top(n.get("parent") or "", wanted)
        if g:
            boxes[g].append(n["id"])
    lanes = [{"สาย": TEAM[g][0], "ชื่อ": TEAM[g][1], "กรุ๊ป": g, "กล่อง": sorted(boxes[g])} for g in TEAM]
    lanes += [{"สาย": "v2", "ชื่อ": "v2 · " + nodes[g]["label"], "กรุ๊ป": g, "กล่อง": sorted(boxes[g])} for g in v2]
    polish = [{"ชื่อ": TEAM_POLISH[g], "กรุ๊ป": g, "กล่อง": sorted(boxes[g])} for g in TEAM_POLISH]
    polish += [{"ชื่อ": "v2 · " + nodes[g]["label"], "กรุ๊ป": g, "กล่อง": sorted(boxes[g]), "v2": True} for g in v2_polish]
    text = ('"""สายของเฝ้า 4 สำหรับกล่อง 8.1 ตรวจครบ: ทำจากผังโดย ทำรายชื่อสาย.py · อย่าแก้มือ\n\n'
            "LANES = สายนักเขียน (บทความมาจากกล่องสุดท้ายของสายไหน) · POLISHERS = นักเกลาที่รับร่างจากหลายสาย\n"
            'ไม่ตรงสายไหนเลยแต่ชื่อกล่องมีคำว่า v2 = สาย v2 (กติกาสำรองใน ตรวจครบ.py)"""\n'
            f"LANES = {json.dumps(lanes, ensure_ascii=False, indent=1)}\n"
            f"POLISHERS = {json.dumps(polish, ensure_ascii=False, indent=1)}\n")
    out.write_text(text.replace(": true", ": True").replace(": false", ": False"), encoding="utf-8")
    print(f"เขียน {out}: {len(lanes)} สาย · นักเกลา {len(polish)} กรุ๊ป · กล่อง {sum(len(L['กล่อง']) for L in lanes + polish)} กล่อง")


if __name__ == "__main__":
    main(sys.argv[1:])
