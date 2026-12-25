"""กล่อง "รวมงาน · ส่งออก" ของกรุ๊ป Nu V2 (เฝ้า 4 เขียน) · สคริปต์ ไม่ใช้ AI

คุณBig 2 ธ.ค. 2569: "ลบ Nu กรรมการข่าว ออก แต่รวมงานออกช่องกรุ๊ป ผลงานแบบเดิม" (เลือกทาง ข)
ร่างของนักเขียน 11 คนเข้าช่อง "ร่าง" ของกล่องนี้ (ท่อละคน) แต่ละงาน = ร่างหนึ่งข่าว ซึ่งนักเขียนส่งมาเป็นชุด
<รหัส>.md + ชุดงานทุกไฟล์ (แผน หลักฐาน ข่าวต้นทาง) + _นักเขียน-<รหัส>.json
กล่องนี้ส่งต่อเฉพาะตัวบทความ <รหัส>/<รหัส>.md ทุกไบต์ ทางช่อง "ผลงาน" เหมือนตอนที่กรรมการส่งงานผ่าน
(ปลายทางไม่ได้แผน หลักฐาน หรือข่าวต้นทางที่มีชื่อสื่อคู่แข่งติดไปด้วย)
หาบทความไม่เจอ หรือเจอหลายข่าวในงานเดียว = ผิดพลาด (exit 2) ไม่เดา
"""
import json
import re
import shutil
import sys
from pathlib import Path

IN_PORT, OUT_PORT = "ร่าง", "ผลงาน"
DATA = re.compile(r"_data(-\d+b?)?\.json")
OWNER = re.compile(r"_นักเขียน-([A-Za-z0-9._-]+)\.json")
CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # never "." or ".." (CC note 5)


def read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def inputs(job: Path, ports: dict) -> tuple[list[tuple[str, Path]], str | None]:
    """(rel, path) of the piece's files and its folder name (ANVIL's _data note is not a file of the piece)"""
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


def story_code(files: list[tuple[str, Path]], folder) -> str:
    """the writer's label _นักเขียน-<code>.json names the story · else the piece's folder name"""
    codes = {m.group(1) for rel, _ in files for m in [OWNER.fullmatch(Path(rel).name)] if m}
    if len(codes) > 1:
        raise RuntimeError(f"มีหลายข่าวในงานเดียว ({sorted(codes)})")
    if codes:
        return codes.pop()
    top = str(folder or "")
    if not top:
        tops = {rel.split("/")[0] for rel, _ in files if "/" in rel}
        top = tops.pop() if len(tops) == 1 else ""
    if CODE.fullmatch(top):
        return top
    raise RuntimeError("หารหัสข่าวไม่ได้ (ไม่มีป้าย _นักเขียน-<รหัส>.json และไม่รู้ชื่อโฟลเดอร์ของงาน)")


def article(files: list[tuple[str, Path]], code: str) -> Path:
    """<code>.md at the top of the piece, or <code>/<code>.md · never an old proposal or a judge's take"""
    hits = [p for rel, p in files if rel in (f"{code}.md", f"{code}/{code}.md")]
    if len(hits) != 1:
        raise RuntimeError(f"ต้องมีร่าง {code}.md หนึ่งไฟล์ในงาน (เจอ {len(hits)})")
    if not hits[0].read_text(encoding="utf-8-sig").strip():
        raise RuntimeError(f"ร่าง {code}.md ว่างเปล่า")
    return hits[0]


def run(job: Path) -> dict:
    ports = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
    if OUT_PORT not in ports["outputs"]:
        raise RuntimeError(f"กล่องนี้ต้องมีพอร์ตส่ง {OUT_PORT} (มี {sorted(ports['outputs'])})")
    files, folder = inputs(job, ports)
    if not files:
        raise RuntimeError("ไม่มีไฟล์ขาเข้า")
    code = story_code(files, folder)
    src = article(files, code)
    dest = job / ports["outputs"][OUT_PORT] / code / f"{code}.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)  # byte for byte: the writer's article is the work
    result = {"ทาง": OUT_PORT, "ข่าว": code, "ไฟล์": f"{code}/{code}.md", "ตัดชุดงานออก": len(files) - 1}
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
