"""โรงงานอัพขึ้นเว็บ · 1.2 สแตมป์ชื่อสูตร (owner 26 Nov 2026: "กล่องสแตมป์ชื่อ … เติมว่าใครเป็นคนทำ เติมตรงหัวข้อข่าว ·
น้ำมันราคาลง 2 บาท → (สูตร2) น้ำมันราคาลง 2 บาท · พอเอาขึ้นเว็บจะได้ตรวจการบ้านได้ว่า ข่าวนี้เป็นของใคร").

The news lane has one way in per maker, each piped into its own input port of this box, so the port the piece came in
by says the maker: nothing is guessed from the file. The stamp is the port's name after "·": (เฝ้าคู่แข่ง) …
Since 29 Nov 2026 the only way in is 1.1ง เฝ้าคู่แข่ง (owner: "เพิ่มใหม่ รับจาก โรงงานเฝ้าคู่แข่ง", then "ไอสูตร1 2 3
นั่นไม่ได้ใช้แล้ว เอาออกหน่อย ตามไปเอาออกใน 1.2 ด้วยนะ"): 1.1ก สูตร1 · 1.1ข สูตร2 · 1.1ค สูตร3 and their ports are gone.
A new maker = a new way in, a port "รับข่าว · <maker>" and its name in MAKERS.
The box changes one line of the .md, the front matter's `title:`, and passes every file of the piece on as it came.
- already stamped by the same maker: left as it is (a piece sent twice is not stamped twice)
- another maker's stamp (an old "(สูตรN) …" too), no .md or more than one, no title: held at "สแตมป์ไม่ได้" with เหตุที่พัก.txt
"""
import json
import re
import shutil
from pathlib import Path

MAKERS = ("เฝ้าคู่แข่ง",)  # the stamp of each way in, from the port name "รับข่าว · <maker>"
STAMP = re.compile(r"^\((สูตร\s*\d|เฝ้าคู่แข่ง)\)\s*")
FRONT = re.compile(r"^(﻿?---\r?\n)(.*?)(\r?\n---\r?\n)", re.S)


def stamped(text, maker):
    """the .md with its title stamped "(<maker>) " · ValueError with the reason in Thai when it cannot be"""
    m = FRONT.match(text)
    if not m:
        raise ValueError("ไฟล์ต้องขึ้นต้นด้วยส่วนหัวระหว่างบรรทัด --- สองบรรทัด")
    lines = m.group(2).split("\n")
    at = [i for i, l in enumerate(lines) if re.match(r"title\s*:", l)]
    if len(at) != 1:
        raise ValueError(f"ส่วนหัวต้องมีบรรทัด title: หนึ่งบรรทัด (ได้ {len(at)})")
    key, _, value = lines[at[0]].partition(":")
    end = "\r" if value.endswith("\r") else ""
    value = value.rstrip("\r").strip()
    quote = value[0] if value[:1] in "\"'" and value[-1:] == value[:1] and len(value) > 1 else ""
    title = value[1:-1] if quote else value
    if not title.strip():
        raise ValueError("title: ว่าง")
    old = STAMP.match(title)
    if old and old.group(1).replace(" ", "") != maker:
        raise ValueError(f"หัวข่าวมีสแตมป์ ({old.group(1)}) อยู่แล้ว แต่ข่าวเข้ามาทางของ{maker}")
    if not old:
        title = f"({maker}) {title}"
    lines[at[0]] = f"{key}: {quote}{title}{quote}{end}"
    return m.group(1) + "\n".join(lines) + m.group(3) + text[m.end():]


def run(root):
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    # the port that holds the piece (a job gets the one port its piece came in by)
    came = [(p, root / f) for p, f in ports["inputs"].items()
            if (root / f).is_dir() and any(x.is_file() for x in (root / f).rglob("*"))]
    files = [x for _, f in came for x in f.rglob("*") if x.is_file() and not x.name.startswith("_")]
    out_ok = root / ports["outputs"]["ส่งตรวจไฟล์"] / "ชิ้นงาน"
    out_bad = root / ports["outputs"]["สแตมป์ไม่ได้"] / "ชิ้นงาน"
    try:
        if len(came) != 1:
            raise ValueError(f"ต้องมีของเข้ามาทางเดียว (ได้ {len(came)} ทาง: {', '.join(p for p, _ in came)})")
        port = came[0][0]
        maker = port.split("·")[-1].replace(" ", "")
        if maker not in MAKERS:
            raise ValueError(f"ขาเข้า «{port}» ไม่ได้บอกว่าข่าวมาจากใคร (รู้จัก: {', '.join(MAKERS)})")
        mds = [x for x in files if x.suffix.lower() == ".md"]
        if len(mds) != 1:
            raise ValueError(f"ต้องมีไฟล์ .md หนึ่งไฟล์ (ได้ {len(mds)})")
        text = stamped(mds[0].read_text(encoding="utf-8-sig"), maker)
    except ValueError as e:
        out_bad.mkdir(parents=True, exist_ok=True)
        for x in files:
            shutil.copy2(x, out_bad / x.name)
        (out_bad / "เหตุที่พัก.txt").write_text(f"1.2 สแตมป์ชื่อสูตร\n{e}\n", encoding="utf-8")
        print("HOLD")
        return
    out_ok.mkdir(parents=True, exist_ok=True)
    for x in files:
        if x == mds[0]:
            (out_ok / x.name).write_text(text, encoding="utf-8")
        else:
            shutil.copy2(x, out_ok / x.name)
    print(f"STAMPED {MAKERS.index(maker) + 1}")   # ASCII only, as web_check.py: the worker's console may not take Thai


if __name__ == "__main__":
    run(Path.cwd())
