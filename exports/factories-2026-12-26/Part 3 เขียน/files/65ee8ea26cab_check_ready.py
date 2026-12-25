"""เช็กครบ · 02-10 (ทดลอง Buffer) — Python only, no AI.

Every piece of a news story (the packing order from 05, one report per research assignment) is copied to TWO
places: the Buffer gate (which keeps the real files across runs) and this box. This box keeps only a small table
in the Note "สถานะเช็กครบ · 02-10": which (assignment, researcher) pairs each story needs and which have arrived,
the same test the packer uses. When a story is complete, it writes one signal piece to port ปล่อย, which goes into
the Buffer's "สั่งปล่อย" leg: the Buffer then sends everything it holds to the packer in one job.

What the packer sends back to the Buffer (port ส่งกลับ) also comes through this box, so a story that was released
too early gets its row again and is released again once all its pieces are back. Two different orders for one
story + revision: never released; the packer moves that story to พักงาน.

Ports: in ผลเจาะ · out ปล่อย / สถานะรอ / พักงาน · needs Note "สถานะเช็กครบ · 02-10" (โปรแกรมอ่าน + จด), concurrency 1.
Exit 0 = done · 2 = broken setup.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import news_pack as P  # noqa: E402  (same ID rules as the packer)

NOTE_NAME = "สถานะเช็กครบ · 02-10"
IN_PORT = "ผลเจาะ"
OUT_RELEASE, OUT_WAIT, OUT_HOLD = "ปล่อย", "สถานะรอ", "พักงาน"
DATA_MARK = "<!-- ข้อมูลสำหรับโปรแกรม: ห้ามแก้ด้วยมือ -->"
KEEP_DAYS = 3
META = "_buffer.json"  # the packer's side file in a loop-back piece: {"first_seen", "releases"}


class Stop(Exception):
    pass


def load(path):
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    if DATA_MARK not in text:
        if text.strip() and "{" in text:
            raise Stop(f"Note \"{NOTE_NAME}\" ไม่มีบรรทัดเครื่องหมายข้อมูล จึงไม่เขียนทับ")
        return {}
    data = text.split(DATA_MARK, 1)[1].strip()
    stories = json.loads(data) if data else {}
    for s in stories.values():  # rows of the first version kept task IDs only; a pair is what counts now
        s["got"] = [g for g in s.get("got") or [] if isinstance(g, list) and len(g) == 2]
    return stories


def pairs(items):
    return {tuple(p) for p in items or []}


def first_seen(files, now):
    """Remove META from a packet. → when the packer first saw the piece, or now for a new piece."""
    raw = files.pop(META, None)
    try:
        seen = datetime.fromisoformat(json.loads(raw.decode("utf-8"))["first_seen"])
        return min(seen, now) if seen.tzinfo else now
    except (AttributeError, ValueError, KeyError, TypeError):
        return now


def save(path, stories, now):
    rows = []
    for key in sorted(stories):
        s = stories[key]
        want, got = pairs(s.get("assign")), pairs(s.get("got"))
        if s.get("conflict"):
            state = "ใบสั่งแพ็กมาสองใบไม่ตรงกัน · ไม่ปล่อย · รอ 05 ออกฉบับใหม่"
        elif s.get("assign"):
            miss = sorted(want - got)
            state = f"ได้ {len(want) - len(miss)}/{len(want)}" + (
                " · รอ " + " / ".join(f"{t} นักเจาะ {a}" for t, a in miss) if miss else "")
        else:
            state = f"รอใบสั่งแพ็กจาก 05 · ได้ผลเจาะ {len(got)} ใบ"
        rows.append(f"| {key.replace('|', ' · ')} | {state} |")
    text = "\n".join([f"# {NOTE_NAME}", "",
                      "โปรแกรมของกล่องเช็กครบจดเอง (ทดลอง Buffer) ห้ามแก้ด้วยมือ · เก็บแค่สถานะ ไฟล์จริงอยู่ใน Buffer", "",
                      f"อัปเดต {now.astimezone(P.BKK):%Y-%m-%d %H:%M} (เวลาไทย) · รอ {len(stories)} ข่าว · "
                      f"รอเกิน {KEEP_DAYS} วันลบจากตาราง", "",
                      "| รหัสชุดข่าว · ฉบับ | สถานะ |", "|---|---|", *(rows or ["| — | ไม่มีข่าวค้าง |"]), "",
                      DATA_MARK, json.dumps(stories, ensure_ascii=False, sort_keys=True)]) + "\n"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def run(root, now=None):
    now = now or datetime.now(timezone.utc)
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    try:
        info = ports["notes"][NOTE_NAME]
        if not info.get("editable"):
            raise KeyError
        note = root / info["file"]
    except (KeyError, TypeError):
        raise Stop(f"กล่องนี้ต้องแปะ Note ชื่อ \"{NOTE_NAME}\" แบบ \"ให้โปรแกรมอ่าน + จด\"")
    try:
        inp = root / ports["inputs"][IN_PORT]
        out = {k: root / ports["outputs"][k] for k in (OUT_RELEASE, OUT_WAIT, OUT_HOLD)}
    except KeyError as e:
        raise Stop(f"ไม่พบพอร์ต {e} ในกล่อง")
    for d in out.values():
        d.mkdir(parents=True, exist_ok=True)
    stories = load(note)
    stamp = now.isoformat(timespec="seconds")
    if any("at" not in s for s in stories.values()):
        raise Stop(f"Note \"{NOTE_NAME}\" มีแถวที่ไม่มีเวลา จึงไม่เขียนทับ")
    waits, touched = [], set()
    limit = now - timedelta(days=KEEP_DAYS)
    for key in [k for k, s in stories.items() if datetime.fromisoformat(s["at"]) < limit]:
        waits.append(f"{key.replace('|', ' ')} · รอเกิน {KEEP_DAYS} วัน ลบจากตาราง (ไฟล์ยังอยู่ใน Buffer)")
        del stories[key]
    for files in P.packets(inp):
        seen = first_seen(files, now).isoformat(timespec="seconds")
        if not files:
            continue
        try:
            kind, got = P.read_packet(files)
        except P.PackError as e:
            P.hold(out[OUT_HOLD], "อ่านไม่ได้", f"{e}\n\nไฟล์: {', '.join(sorted(files))}", files)
            continue
        for rec in [got] if kind == "order" else got:
            key = f"{rec['story']}|{rec['rev']}"
            s = stories.setdefault(key, {"assign": None, "got": [], "at": seen})
            if datetime.fromisoformat(seen) < datetime.fromisoformat(s["at"]):
                s["at"] = seen  # the age of a story = its oldest piece; a loop-back never makes it younger
            if rec["t"] == "order":
                od = hashlib.sha256((json.dumps(rec["assign"], ensure_ascii=False) + "|"
                                     + P.source_digest(rec)).encode("utf-8")).hexdigest()[:16]
                if s.get("od") not in (None, od):
                    s["conflict"] = True  # same rule as the packer: two different orders = nobody packs
                else:
                    s["assign"], s["od"] = rec["assign"], od
            elif [rec["task"], rec["lane"]] not in s["got"]:
                s["got"].append([rec["task"], rec["lane"]])
            touched.add(key)
    for key in sorted(touched & set(stories)):
        s = stories[key]
        want, got = pairs(s["assign"]), pairs(s["got"])
        story, rev = key.split("|")
        if s.get("conflict"):
            waits.append(f"{story} {rev} · ใบสั่งแพ็กมาสองใบไม่ตรงกัน ไม่ปล่อย")
        elif s["assign"] and want <= got:
            sig = out[OUT_RELEASE] / f"ปล่อย-{story}-{rev}.md"
            sig.write_text(f"# สั่งปล่อย Buffer\n\n{story} {rev} ครบ {len(want)}/{len(want)} · {stamp}\n", encoding="utf-8")
            waits.append(f"{story} {rev} · ครบ → สั่งปล่อย Buffer")
            del stories[key]
        else:
            waits.append(f"{story} {rev} · ได้ {len(got & want) if want else len(got)}"
                         + (f"/{len(want)}" if want else " (ยังไม่มีใบสั่งแพ็ก)"))
    if waits:
        (out[OUT_WAIT] / "สถานะเช็กครบ.md").write_text(
            "# สถานะเช็กครบ\n\n" + "\n".join(f"- {w}" for w in waits) + "\n", encoding="utf-8")
    save(note, stories, now)


def main():
    try:
        run(Path.cwd())
    except (Stop, P.PackError, OSError, ValueError) as e:
        print(f"เช็กครบทำงานไม่ได้: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
