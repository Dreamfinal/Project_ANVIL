"""แยกหมวด — Python box (no AI) at the head of factory "3 เจาะ".

Why: factory "2 บกตั้งประเดน แมททริค" sends every ใบงาน through ONE send gate (owner chose this so new
categories are easy to add). The category port name is lost on the way, so this box reads the category
from the piece and passes the whole piece, unchanged, to the out port named after that category.

How the category is found (in this order):
  1. a file named `หมวด.txt` anywhere in the piece: its first non-empty line (บก.ตั้งประเด็น writes it);
  2. lines like `category: forex` / `หมวด: forex` / `category forex` in .md/.txt/.json files —
     used only when exactly one known category is found.
Anything else (no category, or more than one) goes to พักงาน with a short note, so nothing is guessed.

Ports (must match the box on ANVIL): in "ใบงาน" · out = one port per category name + "พักงาน".
The category list is the box's out ports (from ports.json), so adding a category = add an out port.
Exit code: 0 done, 2 error.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

IN_PORT = "ใบงาน"
OUT_HOLD = "พักงาน"
MARKER = "หมวด.txt"
TEXT_EXT = {".md", ".txt", ".json"}
LINE = re.compile(r"(?im)^[\s>*_#|-]*(?:category|หมวด)[\s*_`]*[:：=]?[\s*_`]*([a-z][a-z-]+)")


class RouteError(Exception):
    pass


def read_ports(job: Path) -> tuple[Path, dict]:
    try:
        ports = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise RouteError(f"อ่าน ports.json ไม่ได้: {error}")
    ins, outs = ports.get("inputs") or {}, ports.get("outputs") or {}
    if IN_PORT not in ins or OUT_HOLD not in outs:
        raise RouteError(f"ชื่อพอร์ตของกล่องไม่ตรงกับสคริปต์ ต้องมีขาเข้า {IN_PORT} และขาออก {OUT_HOLD}")
    return job / ins[IN_PORT], {k: job / v for k, v in outs.items()}


def piece_files(folder: Path) -> list[Path]:
    """Keep nested attachments, including the metadata received inside the news folder."""
    if not folder.is_dir():
        return []
    # At the port root ANVIL materializes its own per-input sidecars.
    return sorted(p for p in folder.rglob("*") if p.is_file()
                  and not (p.parent == folder and is_sidecar(p)))


def is_sidecar(path: Path) -> bool:
    return bool(re.fullmatch(r"_data(-\d+)?\.json", path.name) or path.name.endswith(".values.json"))


def bundle_name(src: Path, files: list[Path]) -> str:
    # Preserve the story identifier when its editorial plan is present at the port root.
    for path in files:
        if path.parent == src and path.suffix == ".md" and path.stem.startswith("แผนข่าว-"):
            name = path.stem[len("แผนข่าว-"):]
            if name and name not in {".", ".."} and not name.startswith("."):
                return name
    return "ชิ้นงาน"


def find_category(files: list[Path], known: set[str]) -> tuple[str | None, str]:
    for path in files:
        if path.name == MARKER:
            for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                word = line.strip().strip("`*").strip().lower()
                if word:
                    if word in known:
                        return word, f"จาก {MARKER}"
                    return None, f"{MARKER} เขียนว่า '{word}' ซึ่งไม่ใช่หมวดที่มี ({', '.join(sorted(known))})"
    found = []
    for path in files:
        if is_sidecar(path) or path.suffix.lower() not in TEXT_EXT:
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        for m in LINE.finditer(text):
            word = m.group(1).lower()
            if word in known and word not in found:
                found.append(word)
    if len(found) == 1:
        return found[0], "จากบรรทัด category ในไฟล์"
    if not found:
        return None, f"ไม่พบไฟล์ {MARKER} และไม่พบบรรทัด category ที่ตรงหมวดใด"
    return None, "พบหลายหมวดในชิ้นเดียว: " + ", ".join(found)


def copy_piece(src_root: Path, files: list[Path], dest: Path) -> None:
    for path in files:
        target = dest / path.relative_to(src_root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def run(job: Path) -> dict:
    src, outs = read_ports(job)
    known = {name for name in outs if name != OUT_HOLD}
    files = piece_files(src)
    if not files:
        print("ไม่มีชิ้นงานเข้า (มีแต่ไฟล์ของระบบ) — ไม่ส่งอะไรออก")
        return {"ส่งไป": None, "เหตุ": "ไม่มีชิ้นงาน"}
    category, why = find_category(files, known)
    if category:
        copy_piece(src, files, outs[category] / bundle_name(src, files))
        print(f"ส่งไปหมวด {category} ({why}) · {len(files)} ไฟล์")
        return {"ส่งไป": category, "เหตุ": why, "ไฟล์": len(files)}
    hold = outs[OUT_HOLD]
    bundle = hold / bundle_name(src, files)
    copy_piece(src, files, bundle)
    names = "\n".join(f"- `{p.relative_to(src).as_posix()}`" for p in files[:40])
    (bundle / "เหตุพักงาน-แยกหมวด.md").write_text(
        "# พักงาน: แยกหมวดไม่ได้\n\n"
        f"- เหตุ: {why}\n"
        f"- หมวดที่กล่องนี้ส่งได้: {', '.join(sorted(known))}\n"
        f"- วิธีแก้: ใส่ไฟล์ `{MARKER}` ที่มีชื่อหมวดบรรทัดเดียวในชิ้นงาน แล้วส่งเข้ากล่องนี้ใหม่\n\n"
        f"## ไฟล์ในชิ้นงาน\n\n{names}\n", encoding="utf-8")
    print(f"พักงาน: {why}")
    return {"ส่งไป": OUT_HOLD, "เหตุ": why}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        run(Path.cwd())
        return 0
    except (RouteError, OSError) as error:
        print(f"ผิดพลาด: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
