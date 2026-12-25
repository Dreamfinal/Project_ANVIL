"""4.4 เก็บงานภาษา · เฝ้า 5 รูป-แปล Dev (18 ธ.ค. 2569 · คุณBig "ทาง ก แบบปรับ")

อยู่หลัง 4.3 เปลี่ยนพาดหัว (AI + ImageGen) รับรูปใหม่ แล้วประกอบชุดกลับให้เหมือนที่ 4.1 ส่ง 4.5
    <ชุด>/บทแปล/<รหัสข่าว>.<ฉบับ>.md · <ชุด>/รูป/(<รหัสข่าว>.webp ใหม่, ข้อมูลภาพ.md, คำบรรยายรูป.json) · <ชุด>/จับคู่.json

รับ "รูปใหม่": ชิ้นละชุด = พาดหัวใหม่.png + ผล.json จาก 4.3 (ANVIL วางตรงใน in/รูปใหม่/ + _data-1.json {"folder": <ชื่อชุด>})
    (ถ้า 4.3 พังแล้ว on_fail ส่งแฟ้มที่รับมาต่อ จะได้ชุดของ 4.2 ที่ไม่มี ผล.json = ถอย)
ส่ง "ชุดพร้อม": ชุดที่รูปเป็นพาดหัวภาษาของฉบับนั้น (จัดกรอบ 1024×576 + โลโก้เว็บด้วยโค้ด 2.5C-2 + WebP ≤ 200,000 ไบต์)
    รูปที่ส่ง = รูปฐานทุกจุด ยกเฉพาะแถบพาดหัวจากรูปของ 4.3 มาวาง (คุณBig 18 ธ.ค. ทาง ข: ImageGen วาดใหม่ทั้งรูป ของในรูปขยับ)
    ยกไม่ได้ (ImageGen เปลี่ยนทั้งรูป) หรือไม่มีรูปฐาน = ใช้รูปของ 4.3 ทั้งรูป (ฉบับภาษาอื่นห้ามออกเป็นรูปไทย · คุณBig)
    4.3 ไม่ผ่านหลังครบรอบ / พาดหัวล้ำช่องโลโก้ (เทียบกับรูปฐาน): ยังใช้รูปที่ดีที่สุดของ 4.3 และจด "จุดผิด" ใน จับคู่.json
    (คุณBig 18 ธ.ค. ทาง ค "ใช้รูปที่ดีที่สุดที่ AI ทำได้ แม้ยังมีจุดผิด")
    ถอยเป็นชุดเดิมทุกไบต์ (รูปพาดหัวไทย) เฉพาะเมื่อ 4.3 ไม่ได้ส่งรูปที่เปิดได้เลย และ FALLBACK = "รูปไทย"
ส่ง "พักงาน": หาชุดเดิมไม่เจอ · ImageGen ไม่ได้เปลี่ยนตัวอักษรเลย (รูปของ 4.3 = รูปไทย) · 4.3 ไม่ได้ส่งรูปที่ใช้ได้และ FALLBACK = "พักงาน"

ชุดเดิมมาจากไหน: รายการไฟล์ + sha256 ใน งานพาดหัว.json ของ 4.2 (หยิบจาก 🧭 เส้นทาง) ไฟล์ที่ 4.3 ส่งมาไม่ใช้เลย
    ยกเว้น 4.3 พังแล้ว on_fail ส่งโฟลเดอร์ของ 4.2 ต่อ (ไม่มี ผล.json): ใช้ไฟล์ในเครื่องเฉพาะที่ sha ตรงรายการ
รหัสออก: 0 เสร็จ (รวมพักงาน) · 2 ผิดพลาด (on_fail ของกล่องพาไปพักงาน)"""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

from lang_frame import MAX_CHANGED, MergeError, NoChange, frame, logo_corner, merge
from place_web_logo import CANVAS, MAX_BYTES, place
from wcb_export_webp import ExportError, export_webp

IN = "รูปใหม่"
OUT, HOLD = "ชุดพร้อม", "พักงาน"
FALLBACK = "รูปไทย"  # "รูปไทย" = 4.3 ไม่ผ่านก็ส่งชุดเดิม (ไม่แย่กว่าวันนี้) · "พักงาน" = หยุดให้คนดู (คุณBig เลือก)
JOB, BASE, RESULT, NEW = "งานพาดหัว.json", "ฐาน.png", "ผล.json", "พาดหัวใหม่.png"
WORK_FILES = {JOB, BASE, RESULT, NEW}
LANG_FILE = re.compile(r"^(?P<sid>[A-Za-z0-9._-]+?)\.(?P<ed>[A-Z]{2,3})\.md$")
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
PASS_WORDS = ("ผ่าน",)


def ask(tail: str = "") -> bytes:
    url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
    if not url or not token:
        raise RuntimeError("กล่องนี้ยังไม่ได้เปิดใช้ดูเส้นทาง: ใส่ piece-path ในเครื่องที่กล่องต้องการ")
    req = urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Server ไม่ให้ข้อมูลเส้นทาง ({e.code}): {e.read(500).decode('utf-8', 'replace')}") from None


def side(p: Path) -> bool:
    return p.name.startswith("_") or p.name.endswith(".values.json")


def files_of(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.is_file() and not side(p)) if folder.is_dir() else []


def safe(text: str) -> str:
    return UNSAFE.sub("_", text).strip(" .")[:100] or "ชุด"


def pieces(inp: Path) -> list[tuple[Path, str]]:
    """[(folder of one piece, its name)] as ANVIL lays them out (seen on Dev 18 ธ.ค. 2569): one piece = files
    straight in in/<port>/ + _data-1.json {"folder": "<name>"}; several = in/<port>/<NN-from>/ each with _data.json"""
    found: dict[Path, str] = {}
    for side_file in sorted(inp.rglob("_data*.json")):
        if len(side_file.relative_to(inp).parts) > 3:
            continue
        try:
            data = json.loads(side_file.read_text(encoding="utf-8-sig"))
        except ValueError:
            data = {}
        name = str(data.get("folder") or "") if isinstance(data, dict) else ""
        found.setdefault(side_file.parent, name or side_file.parent.name)
    if not found and files_of(inp):
        found[inp] = inp.name
    return sorted(found.items())


def job_from_way(fetch, name: str) -> dict | None:
    """4.2's งานพาดหัว.json of this set, from the 🧭 way: the OLDEST step that sent งานพาดหัว.json together with
    ฐาน.png in the same folder and no ผล.json (= 4.2, never 4.3 echoing it). Item names are flat on the real way
    (งานพาดหัว.json, บทแปล/…) and may carry a folder in front (…/<name>/งานพาดหัว.json); a step with several sets
    is matched by the set name (CC 18 ธ.ค. ข้อ 2–3 · real way 18 ธ.ค.)"""
    got = json.loads(fetch(""))
    seen: list[dict] = []
    for pc in got.get("pieces") or []:
        for st in pc.get("steps") or []:
            items = st.get("items") or []
            names = {str(it.get("name") or ""): it for it in items}
            heads = [n[: -len(JOB)] for n in names if n == JOB or n.endswith("/" + JOB)]
            fit = [h for h in heads if h + BASE in names and h + RESULT not in names]
            if len(fit) > 1:
                fit = [h for h in fit if h.rstrip("/").split("/")[-1] == name]
            if len(fit) != 1:
                continue
            job = names[fit[0] + JOB]
            if not job.get("sha256"):
                continue
            try:
                data = json.loads(fetch(f"/files/{job['sha256']}").decode("utf-8-sig"))
            except ValueError:
                continue
            if isinstance(data, dict):
                seen.append(data)
    if len(seen) == 1:  # this piece's own way holds one 4.2 set: that is it, whatever 4.3 named its folder
        return seen[0]
    named = [d for d in seen if str(d.get("ชื่อชุด") or "") == name]
    return named[0] if named else None


def rebuild(fetch, folder: Path, job: dict, trust_local: bool) -> tuple[dict[str, bytes], str]:
    """(the set exactly as 4.2 listed it, "" | why not) · a local file is used only when 4.3 did not run (no ผล.json)
    and its sha256 matches the list; anything else comes from /files/<sha> (CC 18 ธ.ค. ข้อ 1)"""
    listed = job.get("ชุด")
    if not isinstance(listed, dict) or not listed:
        return {}, f"{JOB} ไม่มีรายการไฟล์ชุด (4.2 รุ่นเก่า?)"
    out = {}
    for rel, sha in listed.items():
        rel, sha = str(rel), str(sha)
        if rel in WORK_FILES or ".." in rel.split("/") or rel.startswith("/"):
            return {}, f"รายการไฟล์ชุดมีชื่อแปลก `{rel}`"
        local = folder / rel
        if trust_local and local.is_file() and hashlib.sha256(local.read_bytes()).hexdigest() == sha:
            out[rel] = local.read_bytes()
            continue
        try:
            data = fetch(f"/files/{sha}")
        except Exception as e:  # noqa: BLE001 - one missing file = no set, said in the hold note
            return {}, f"หยิบไฟล์ `{rel}` จากเส้นทางไม่ได้: {e}"
        if hashlib.sha256(data).hexdigest() != sha:
            return {}, f"ไฟล์ `{rel}` ที่หยิบได้ไม่ตรงรายการ (sha ไม่ตรง)"
        out[rel] = data
    return out, ""


def is_set(files: dict[str, bytes]) -> str:
    """"" when the set is what 4.1 sends (1 translation, รูป/<sid>.webp, ข้อมูลภาพ.md, คำบรรยายรูป.json, จับคู่.json)"""
    texts = [k for k in files if k.startswith("บทแปล/") and k.count("/") == 1 and LANG_FILE.match(k.split("/")[-1])]
    if len(texts) != 1:
        return f"ต้องมีบทแปล 1 ไฟล์ (ได้ {len(texts)})"
    sid = LANG_FILE.match(texts[0].split("/")[-1]).group("sid")
    need = [f"รูป/{sid}.webp", "รูป/ข้อมูลภาพ.md", "รูป/คำบรรยายรูป.json", "จับคู่.json"]
    missing = [n for n in need if n not in files]
    webps = [k for k in files if k.lower().endswith(".webp")]
    if missing:
        return "ชุดขาด " + ", ".join(missing)
    if len(webps) != 1:
        return f"ชุดต้องมีรูป .webp 1 ไฟล์ (ได้ {len(webps)})"
    return ""


def read_result(folder: Path) -> tuple[dict, bytes | None, str, list[str]]:
    """(ผล.json, the new picture, why it cannot be used — "" when it can, what is known to be wrong with it) ·
    4.3 "ไม่ผ่าน" after its rounds is NOT a reason to drop the picture: the best one it made still goes out, with the
    flaw written down (คุณBig 18 ธ.ค. ทาง ค "ใช้รูปที่ดีที่สุดที่ AI ทำได้ แม้ยังมีจุดผิด")"""
    flaws: list[str] = []
    rp, np_ = folder / RESULT, folder / NEW
    if not rp.is_file():
        return {}, None, f"4.3 ไม่ได้ส่ง {RESULT} (4.3 อาจพังหรือหมดเวลา)", flaws
    try:
        res = json.loads(rp.read_text(encoding="utf-8-sig"))
        if not isinstance(res, dict):
            raise ValueError("ไม่ใช่ JSON object")
    except ValueError as e:
        return {}, None, f"อ่าน {RESULT} ไม่ได้: {e}", flaws
    status = str(res.get("สถานะ") or "")
    if status not in PASS_WORDS:
        flaws.append(f"4.3 บอกว่าไม่ผ่าน: {res.get('หมายเหตุ') or status or '(ไม่มีเหตุผล)'}")
    if not np_.is_file():
        return res, None, f"4.3 ไม่ได้ส่ง {NEW}", flaws
    data = np_.read_bytes()
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            w, h = im.size
    except (OSError, ValueError, SyntaxError) as e:
        return res, None, f"เปิด {NEW} ไม่ได้: {type(e).__name__}: {e}", flaws
    if w < 1000 or not 1.3 <= w / h <= 1.95:
        return res, None, f"{NEW} ขนาด {w}×{h} ใช้ไม่ได้ (ต้องกว้าง ≥1000 และเป็นภาพแนวนอน 3:2 ถึง 16:9)", flaws
    return res, data, "", flaws


def base_picture(fetch, job: dict) -> tuple[bytes | None, str]:
    """(the 2.5x picture before the logo that 4.2 gave ImageGen, "" | why not) · fetched from the 🧭 way by 4.2's
    รูปฐาน_sha256 and checked against it · no base = the new picture is not used (cannot check the corner, cannot lift
    the headline onto it)"""
    want = str(job.get("รูปฐาน_sha256") or "")
    if not want:
        return None, f"{JOB} ไม่มี รูปฐาน_sha256 ตรวจมุมโลโก้ไม่ได้"
    try:
        data = fetch(f"/files/{want}")
    except Exception as e:  # noqa: BLE001 - said in the note, the Thai picture goes out instead
        return None, f"หยิบรูปฐานจากเส้นทางไม่ได้ ตรวจมุมโลโก้ไม่ได้: {e}"
    if hashlib.sha256(data).hexdigest() != want:
        return None, "รูปฐานที่หยิบได้ไม่ตรง รูปฐาน_sha256 ตรวจมุมโลโก้ไม่ได้"
    return data, ""


def corner_clear(base: bytes, png: bytes) -> str:
    """"" when the logo's corner of the new picture is as empty as on the base picture; else why not
    (คุณBig 18 ธ.ค. ข้อ ค: a long headline must not run under the logo)"""
    with Image.open(io.BytesIO(base)) as b, Image.open(io.BytesIO(png)) as new:
        b.load()
        new.load()
        count, area = logo_corner(new, b)
    if count > MAX_CHANGED:
        return f"พาดหัวหรือของในรูปล้ำเข้าช่องโลโก้ ({count} จาก {area} จุดต่างจากรูปฐาน เกณฑ์ไม่เกิน {MAX_CHANGED})"
    return ""


def new_webp(png: bytes, base: bytes | None, work: Path, no_base: str = "") -> tuple[bytes, dict]:
    """(the WebP to send, what was lifted) · the base picture with only ImageGen's letters on it (คุณBig 18 ธ.ค.
    ทาง ข), then the web logo by 2.5C-2's code · when the letters cannot be lifted cleanly, ImageGen's whole picture
    goes out instead: its objects moved a little but its headline is in the edition's language (คุณBig: never the
    Thai picture on another edition)"""
    with Image.open(io.BytesIO(png)) as im:
        im.load()
        if base is None:
            merged, info = frame(im), {"ยกไม่ได้": no_base, "ใช้": "รูปทั้งรูปจาก ImageGen"}
        else:
            with Image.open(io.BytesIO(base)) as b:
                b.load()
                try:
                    merged, info = merge(im, b)
                except NoChange:
                    raise  # its whole picture is the Thai one: never sent as "changed" (CC round 5 R5C-1)
                except MergeError as e:
                    merged, info = frame(im), {"ยกไม่ได้": str(e), "ใช้": "รูปทั้งรูปจาก ImageGen"}
    done, _, _ = place(merged)
    with tempfile.TemporaryDirectory(dir=work) as t:
        p, w = Path(t) / "x.png", Path(t) / "x.webp"
        done.save(p, "PNG")
        export_webp(p, w, canvas=CANVAS, quality=90, max_bytes=MAX_BYTES)
        return w.read_bytes(), info


def write_set(out: Path, files: dict[str, bytes]) -> None:
    if out.exists():
        raise RuntimeError(f"มีชุด {out.name} ใน out อยู่แล้ว")
    for rel, data in files.items():
        t = out / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(data)


def hold(outs: dict, name: str, text: str) -> None:
    d = outs[HOLD]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{safe(name)}.md").write_bytes(text.encode("utf-8"))


def main(fetch=ask, root: Path | None = None) -> int:
    root = root or Path.cwd()
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    inp = root / ports["inputs"][IN]
    outs = {k: root / v for k, v in (ports.get("outputs") or {}).items()}
    if any(n not in outs for n in (OUT, HOLD)):
        raise RuntimeError("ชื่อพอร์ตของกล่องไม่ตรงกับสคริปต์ ต้องมี ชุดพร้อม และ พักงาน")
    found = pieces(inp)
    if not found:
        hold(outs, "ไม่มีชุด", "# พักงาน: 4.4 เก็บงานภาษา\n\nไม่มีของจาก 4.3 เลย\n")
        return 0
    for folder, piece_name in found:
        name = safe(piece_name)
        ran = (folder / RESULT).is_file()  # 4.3 ran its manual · no ผล.json = on_fail pass-through of 4.2's folder
        job = None
        if not ran and (folder / JOB).is_file() and not (folder / BASE).is_file():
            # a real on_fail pass-through carries 4.2's whole folder incl. ฐาน.png; a lone งานพาดหัว.json is a stray
            # copy 4.3 left in out/ (CC round 3 recheck R3R-1)
            print(f"{name}: ข้าม (มี งานพาดหัว.json แต่ไม่มี ฐาน.png = ไม่ใช่ของที่ส่งต่อจาก 4.2)")
            continue
        if not ran and (folder / JOB).is_file():
            try:
                job = json.loads((folder / JOB).read_text(encoding="utf-8-sig"))
            except ValueError:
                job = None
        if not ran and not isinstance(job, dict):
            # neither ผล.json nor งานพาดหัว.json: a stray folder/file 4.3 left in out/ (run 18 ธ.ค. made "ตรวจ/") —
            # never a set; looking it up on the way would send the edition twice (CC round 3 R3-1)
            print(f"{name}: ข้าม (ไม่มี ผล.json และ งานพาดหัว.json = ไม่ใช่ชุด)")
            continue
        if not isinstance(job, dict):
            job = job_from_way(fetch, name)
        if isinstance(job, dict) and job.get("ชื่อชุด"):
            name = safe(str(job["ชื่อชุด"]))  # the set's own name from 4.2, not what 4.3 called its folder
        files, bad = rebuild(fetch, folder, job, trust_local=not ran) if isinstance(job, dict) else ({}, "หา งานพาดหัว.json ของ 4.2 ไม่เจอ")
        bad = bad or is_set(files)
        if bad:
            hold(outs, f"ไม่มีชุดเดิม-{name}", f"# พักงาน: 4.4 เก็บงานภาษา · ชุด {name}\n\n"
                 f"ประกอบชุดเดิมจากรายการของ 4.2 ไม่ได้ ไม่ส่งต่อ\n\n- {bad}\n")
            print(f"{name}: พักงาน ({bad})")
            continue
        res, png, why, flaws = read_result(folder)
        new = None
        base, lifted, no_base = None, {}, ""
        if not why:
            base, no_base = base_picture(fetch, job)  # no base: ImageGen's whole picture goes out (ทาง ค)
            if no_base:
                flaws.append(no_base)
        if not why and base is not None:
            try:
                corner = corner_clear(base, png)
            except Exception as e:  # noqa: BLE001 - written down, the picture still goes out (ทาง ค)
                corner = f"ตรวจมุมโลโก้ไม่ได้: {type(e).__name__}: {e}"
            if corner:
                flaws.append(corner)  # the logo may sit on letters: still better than the Thai picture (คุณBig ทาง ค)
        if not why:
            try:
                new, lifted = new_webp(png, base, root, no_base)
            except NoChange as e:
                # ImageGen did not change the letters: sending its picture = the Thai picture labelled as changed,
                # sending the set's own = the Thai picture on another edition; neither (คุณBig "ห้ามรูปไทย") → a person looks
                hold(outs, f"ไม่เปลี่ยน-{name}", f"# พักงาน: 4.4 เก็บงานภาษา · ชุด {name}\n\n- {e}\n"
                     f"- 4.3: {res.get('สถานะ') or '-'} · {res.get('หมายเหตุ') or '-'}\n"
                     "- รูปของ 4.3 ยังเป็นพาดหัวไทย ไม่ส่งต่อ ให้คนทำรูปภาษานี้แล้วส่งเข้า 4.5 เอง\n")
                print(f"{name}: พักงาน ({e})")
                continue
            except ExportError as e:
                why = f"ส่งออก WebP ไม่ได้: {e}"
            except Exception as e:  # noqa: BLE001 - only the new picture failed: fall back, do not hold the set (CC ข้อ 4)
                why = f"ทำรูปใหม่ไม่ได้: {type(e).__name__}: {e}"
        text_name = next(k for k in files if k.startswith("บทแปล/") and LANG_FILE.match(k.split("/")[-1]))
        sid = LANG_FILE.match(text_name.split("/")[-1]).group("sid")
        pic = next(k for k in files if k.startswith("รูป/") and k.endswith(".webp"))
        if new is None:
            if FALLBACK == "พักงาน":
                hold(outs, f"ไม่ผ่าน-{name}", f"# พักงาน: 4.4 เก็บงานภาษา · ชุด {name}\n\n- {why}\n")
                print(f"{name}: พักงาน ({why})")
                continue
            note = {"รูป": "พาดหัวไทยเดิม (ถอย)", "เหตุ": why}
        else:
            files[pic] = new
            note = {"รูป": "เปลี่ยนพาดหัวเป็นภาษาของฉบับ" + (" (รูปที่ดีที่สุด มีจุดผิด)" if flaws else ""),
                    "พาดหัวบนรูป": str(res.get("พาดหัวบนรูป") or ""), "รอบ": res.get("รอบ"),
                    "หมายเหตุ": str(res.get("หมายเหตุ") or ""), "ยกพาดหัว": lifted, **({"จุดผิด": flaws} if flaws else {})}
        try:
            pair = json.loads(files.get("จับคู่.json", b"{}").decode("utf-8-sig"))
            if not isinstance(pair, dict):
                pair = {}
        except ValueError:
            pair = {}
        pair["ภาษาบนรูป"] = {**note, "เมื่อ": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
        files["จับคู่.json"] = json.dumps(pair, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
        try:
            write_set(outs[OUT] / safe(name), files)
        except RuntimeError as e:  # two pieces with one set name: hold this one, not the job (CC round 3 R3-2)
            hold(outs, f"ชุดซ้ำ-{name}", f"# พักงาน: 4.4 เก็บงานภาษา · ชุด {name}\n\n- {e} (ชุดชื่อเดียวกันมาในงานเดียว 2 ชิ้น)\n")
            print(f"{name}: พักงาน ({e})")
            continue
        print(f"{name} (ข่าว {sid}): {note['รูป']}" + (f" · {why}" if new is None else f" · \"{note['พาดหัวบนรูป']}\""))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001 - the box's on_fail takes the job to พักงาน
        print(f"ผิดพลาด: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
