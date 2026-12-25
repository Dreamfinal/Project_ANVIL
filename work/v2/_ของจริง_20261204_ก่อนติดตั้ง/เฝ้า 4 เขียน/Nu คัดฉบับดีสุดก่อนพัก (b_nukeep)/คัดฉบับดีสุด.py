"""กล่อง "คัดฉบับดีสุดก่อนพัก" (เฝ้า 4 · 1.7 ในกลุ่ม 1 และ 3.8 ในกลุ่ม 3) · สคริปต์ ไม่ใช้ AI

คุณTop 30 พ.ย. 2569: กรรมการส่งทุกข่าวกลับให้เกลาจนครบ 3 รอบ แล้ว "เอาอันที่ได้คะแนนสูงสุด ปล่อยงานออกไป (แต่ถ้าต่ำกว่า 60
ก็จะใส่ถังพัง)" · 1 ธ.ค. 2569 เย็น: ไม่มีขั้นต่ำแล้ว ("ได้กี่คะแนนก็ตีผ่านหมด") · "ทำแบบเต็ม": งานที่ถูกพักกลางทางหลังกรรมการตัดสินไปแล้ว ต้องไม่ทำฉบับดีที่ได้ไปแล้วหายตามไปด้วย

ทางพักงานของกล่องเกลา ตรวจตัวเลข และกรรมการ (รวมทางที่ ANVIL ส่งเมื่อกล่องพังจนหมดสิทธิ์ลองใหม่) เข้ากล่องนี้:
- กรรมการเคยตัดสินแล้ว ได้กี่คะแนนก็ตาม → ปล่อยฉบับคะแนนสูงสุด (เท่ากัน = รอบหลัง) ทาง "ปล่อยฉบับดีสุด" หน้าตาเหมือนงานที่ผ่าน
  กรรมการทุกไบต์ ([คะแนน]<รหัส>/[คะแนน]<รหัส>.md + ใบคะแนนทุกรอบ + _แฟ้มสูตร2.json ของทางสูตร2) และบอกว่าพักเพราะอะไร
  ใน _ปล่อยก่อนพัก-<รหัส>.md (ขึ้นต้นด้วย _ จึงไม่ถูกส่งต่อไปเฝ้า 5)
- ยังไม่เคยตัดสิน หรือไม่มีฉบับที่ตัดสินติดมา → ทาง "พักงาน" ของที่มาเหมือนเดิมทุกไฟล์ (มีคะแนนแล้ว: เพิ่ม _คะแนนทุกรอบ-<รหัส>.md)
ฉบับที่ตัดสินแต่ละรอบอ่านด้วยฟังก์ชันของ w4_desk.py (ไฟล์กติกาของกรรมการ ติดมากับกล่องนี้ด้วย)
"""
import json
import re
import shutil
import sys
from pathlib import Path

import w4_desk as W

OUT_PASS, OUT_HOLD = "ปล่อยฉบับดีสุด", "พักงาน"
DATA = re.compile(r"_data(-\d+b?)?\.json")


def read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def inputs(job: Path, ports: dict) -> tuple[list[tuple[str, Path]], str | None]:
    """(rel, path) of the piece's files and its folder name (ANVIL's _data note, not a file of the piece)"""
    files, folder = [], None
    for sub in ports["inputs"].values():
        base = job / sub
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.name.endswith(".values.json"):
                continue
            rel = p.relative_to(base).as_posix()
            if DATA.fullmatch(p.name):
                d = read_json(p)
                if "/" not in rel:
                    folder = folder or (d or {}).get("folder")
                    continue
                if isinstance(d, dict) and set(d) == {"folder"}:
                    continue
            files.append((rel, p))
    return files, folder


def packet(files):
    for rel, p in files:
        if p.suffix.lower() == ".json":
            d = read_json(p)
            if isinstance(d, dict) and isinstance(d.get("history"), list) and isinstance(d.get("w4"), dict):
                return d
    return None


def write(dest: Path, items: list[dict]) -> None:
    for it in items:
        f = dest / it["name"]
        f.parent.mkdir(parents=True, exist_ok=True)
        if "json" in it:
            f.write_text(json.dumps(it["json"], ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        else:
            f.write_text(it["text"], encoding="utf-8", newline="\n")


def run(job: Path) -> dict:
    ports = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
    out = {k: job / v for k, v in ports["outputs"].items()}
    files, folder = inputs(job, ports)
    if not files:
        raise RuntimeError("ไม่มีไฟล์ขาเข้า")
    d = packet(files)
    if d:
        sid = f"{d['w4']['code']}-s2"
        takes = W.s2_takes(d)
    else:
        takes = W.w4_takes([(rel, (lambda p=p: p.read_text(encoding="utf-8-sig"))) for rel, p in files])
        names = {W.SHEET_NAME.fullmatch(Path(t["sheet_name"]).name).group(2) for t in takes}
        sid = names.pop() if len(names) == 1 else re.sub(r"^\[[0-9.]+\]", "", folder or "") or "ข่าว"
    why = next((p.read_text(encoding="utf-8-sig").strip() for rel, p in files if re.fullmatch(r"พักงาน-.+\.md", Path(rel).name)), "")
    best = W.best_take(takes)
    every = W.every_round(takes)
    if best:  # any score goes out (owner 1 Dec 2026 evening: no story is held for a low score)
        name, items = W.take_files(best, takes, sid)
        if d:
            items.append({"name": f"{name}/_แฟ้มสูตร2.json", "json": d})
        items.append({"name": f"{name}/_ปล่อยก่อนพัก-{sid}.md", "text":
                      f"# ปล่อยฉบับดีสุดก่อนพัก — {sid}\n\nงานนี้ถูกส่งไปพักงานกลางทาง หลังกรรมการตัดสินไปแล้ว {len(takes)} รอบ "
                      f"จึงปล่อยฉบับรอบที่ {best['round']} ({best['final']} คะแนน) ซึ่งได้คะแนนสูงสุด\n\n"
                      f"คะแนนทุกรอบ: {every}\n\n## เหตุที่ถูกพัก\n\n{why or 'ไม่มีไฟล์ พักงาน-… ติดมา (กล่องก่อนหน้าอาจพังจนหมดสิทธิ์ลองใหม่)'}\n"})
        write(out[OUT_PASS], items)
        result = {"ทาง": OUT_PASS, "ข่าว": sid, "รอบที่ปล่อย": best["round"], "คะแนน": best["final"], "ทุกรอบ": every}
    else:
        # held as it came, file by file · a piece with scores gets one more file, so it goes as a folder
        dest = out[OUT_HOLD] / folder if folder else out[OUT_HOLD] / sid if takes else out[OUT_HOLD]
        for rel, p in files:
            f = dest / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, f)
        if takes:
            write(dest, [{"name": f"_คะแนนทุกรอบ-{sid}.md", "text":
                          f"# คะแนนทุกรอบ — {sid}\n\n{every}\n\nไม่มีฉบับที่กรรมการตัดสินแล้วติดมา จึงพักงาน\n"}])
        result = {"ทาง": OUT_HOLD, "ข่าว": sid, "ทุกรอบ": every or "ยังไม่ได้ตัดสิน"}
    print(json.dumps(result, ensure_ascii=False))
    return result


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        run(Path.cwd())
        return 0
    except Exception as error:  # noqa: BLE001
        print(f"ผิดพลาด: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
