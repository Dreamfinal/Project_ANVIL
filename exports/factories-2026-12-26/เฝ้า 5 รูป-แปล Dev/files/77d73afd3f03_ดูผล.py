"""4.3 · ดูผลก่อนส่ง: ทำให้เห็นรูปแบบเดียวกับที่ 4.4 จะทำจริง (ตัดกรอบ 16:9 → 1024×576 + วางโลโก้เว็บ)

ใช้: python -X utf8 เครื่องมือ/ดูผล.py <ที่อยู่เต็มของรูป .png> <ที่อยู่เต็มของ ฐาน.png>
ได้: ไฟล์ <ชื่อเดิม>.ดูผล.jpg ข้างรูปนั้น และพิมพ์ JSON บอกขนาด ส่วนที่ถูกตัด โลโก้ที่เลือก
    และช่องโลโก้ว่างเหมือน ฐาน.png ไหม (4.4 ใช้เกณฑ์เดียวกัน: ล้ำช่องโลโก้ = ไม่ใช้รูปนี้ · คุณBig 18 ธ.ค. ข้อ ค)
    ใส่ ฐาน.png แล้ว .ดูผล.jpg = รูปที่ 4.4 จะส่งจริง: ฐาน.png ทุกจุด + ตัวอักษรที่ยกจากรูปนี้ + โลโก้ (คุณBig 18 ธ.ค. ทาง ข)
    ยกไม่ได้ = 4.4 ส่งรูปนี้ทั้งรูป + โลโก้ (ไม่ถอยเป็นรูปไทย)
ไม่ได้แก้รูปต้นฉบับ ไม่ได้ส่งอะไรออก (4.4 ทำเองจาก พาดหัวใหม่.png)"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

RETRY = "ANVIL_DUPHON_RETRY"  # set on the second Python, so it never loops


def other_pythons() -> list[Path]:
    """Pythons that may have Pillow when this one does not (same idea as 2.4C wcb_image_24.py · run 18 ธ.ค. 2569:
    the sandbox copy of the worker's Python had no PIL, Codex's own runtime does)"""
    runtime = Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "python"
    found = [runtime / "python.exe", runtime / "bin" / "python3"]
    here = Path(sys.executable).resolve()
    return [p for p in found if p.is_file() and p.resolve() != here]


try:
    from PIL import Image
except (ImportError, OSError):
    if os.environ.get(RETRY):
        print(json.dumps({"status": "FAIL", "error": "ไม่มี Pillow ใน Python ตัวไหนเลย ให้ตรวจรูปด้วยตาแทน ห้ามติดตั้งเอง"},
                         ensure_ascii=False))
        sys.exit(1)
    for exe in other_pythons():
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}  # CC round 3 R3-3
        done = subprocess.run([str(exe), "-B", "-X", "utf8", str(Path(__file__).resolve()), *sys.argv[1:]],
                              env={**env, RETRY: "1"})
        sys.exit(done.returncode)
    print(json.dumps({"status": "FAIL", "error": "ไม่มี Pillow และไม่พบ Python ของ Codex ให้ตรวจรูปด้วยตาแทน ห้ามติดตั้งเอง"},
                     ensure_ascii=False))
    sys.exit(1)

from lang_frame import MAX_CHANGED, RATIO, MergeError, NoChange, finish, logo_corner, merge  # noqa: E402 - after the Pillow check
from place_web_logo import place  # noqa: E402


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print(json.dumps({"status": "FAIL", "error": "ใช้: python -X utf8 เครื่องมือ/ดูผล.py <รูป.png> <ฐาน.png>"},
                         ensure_ascii=False))
        return 1
    src = Path(sys.argv[1])
    corner, problems, lifted = "ไม่ได้ตรวจ (ไม่ได้ใส่ ฐาน.png)", [], "ไม่ได้ทำ (ไม่ได้ใส่ ฐาน.png)"
    try:
        with Image.open(src) as im:
            im.load()
            w, h = im.size
            done, logo, score = finish(im)
            if len(sys.argv) == 3:
                with Image.open(sys.argv[2]) as base:
                    base.load()
                    changed, area = logo_corner(im, base)
                    try:
                        merged, lifted = merge(im, base)
                        done, logo, score = place(merged)
                    except NoChange as e:
                        lifted = str(e)
                        problems.append(f"ImageGen ไม่ได้เปลี่ยนตัวอักษรบนรูปเลย 4.4 จะไม่ส่งรูปนี้ (พักงาน): {e}")
                    except MergeError as e:  # 4.4 then sends this whole picture: judge all of it
                        lifted = f"ยกไม่ได้ ({e}) · 4.4 จะใช้รูปนี้ทั้งรูป ตรวจทั้งรูป"
                corner = f"ต่างจาก ฐาน.png {changed} จาก {area} จุด (เกณฑ์ไม่เกิน {MAX_CHANGED})"
                if changed > MAX_CHANGED:
                    problems.insert(0, "ตัวหนังสือหรือของในรูปล้ำเข้าช่องโลโก้มุมขวาบน 4.4 จะไม่ใช้รูปนี้: ทำบรรทัดให้สั้นลงหรือตัวเล็กลง")
    except (OSError, ValueError, SyntaxError) as e:
        print(json.dumps({"status": "FAIL", "error": f"เปิดรูปไม่ได้: {type(e).__name__}: {e}"}, ensure_ascii=False))
        return 1
    cut = "ไม่ตัด"
    if w / h > RATIO + 1e-3:
        cut = f"ตัดซ้ายขวาข้างละ {round((w - h * RATIO) / 2)} px"
    elif w / h < RATIO - 1e-3:
        cut = f"ตัดบนล่างข้างละ {round((h - w / RATIO) / 2)} px"
    out = src.with_name(src.stem + ".ดูผล.jpg")
    done.save(out, "JPEG", quality=90)
    if not (w >= 1000 and 1.3 <= w / h <= 1.95):
        problems.insert(0, "ต้องกว้าง ≥1000 และเป็นภาพแนวนอน 3:2 ถึง 16:9")
    ok = not problems
    print(json.dumps({"status": "PASS" if ok else "FAIL", "ขนาดเดิม": [w, h], "ตัดกรอบ": cut, "โลโก้": logo,
                      "ความต่างโลโก้กับพื้น": round(score, 1), "ช่องโลโก้": corner, "ยกพาดหัว": lifted,
                      "ดูผล": str(out), **({} if ok else {"error": " · ".join(problems)})}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
