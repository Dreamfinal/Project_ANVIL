"""02-10 แพ็กจาก Buffer (ทดลอง) — Python only, no AI, no Note.

The Buffer gate keeps every piece (packing orders from 05, research reports) across runs and, when the box
"เช็กครบ" says a story is complete, releases EVERYTHING it holds into one job of this box. This box packs every
complete story, and sends what is not complete yet back to the Buffer (port ส่งกลับ, a loop pipe): ONE sub-folder
per record (one order, or one report with its attachments), so nothing is ever sent back twice.

Each loop-back piece carries `_buffer.json` {"first_seen", "releases"}. A story leaves the loop into พักงาน when
it has waited KEEP_DAYS, has been released MAX_RELEASES times, has two different orders, or a newer revision of
it was packed in this job. So nothing circulates until the pipe's hop cap.

Ports: in ชุดจาก Buffer · out แพ็ก / ส่งกลับ / พักงาน / สถานะรอ
Exit 0 = done · 2 = broken setup.
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import news_pack as P  # noqa: E402  (same ID rules and pack layout as the Note-based 02-10)

IN_PORT = "ชุดจาก Buffer"
OUT_PACK, OUT_BACK, OUT_HOLD, OUT_WAIT = "แพ็ก", "ส่งกลับ", "พักงาน", "สถานะรอ"
META = "_buffer.json"          # this box's own side file in a loop-back piece (not a name the worker writes)
KEEP_DAYS = 3
MAX_RELEASES = 90              # the loop pipe allows 99 hops; hold before that
SIGNAL = re.compile(r"^ปล่อย-.*\.md$")  # the checker's release signal, should the Buffer pass it on


def is_signal(name, data):
    """The checker's own signal file: by name AND by content, so a report that happens to be named ปล่อย-… stays."""
    text = data.decode("utf-8-sig", "replace")
    return bool(SIGNAL.fullmatch(name.rsplit("/", 1)[-1]) and text.startswith("# สั่งปล่อย Buffer")
                and not P.identity(text))


def take_meta(files, now):
    """Remove META from a packet. → (first_seen, releases); a piece seen for the first time counts from now."""
    raw = files.pop(META, None)
    try:
        m = json.loads(raw.decode("utf-8"))
        seen = datetime.fromisoformat(m["first_seen"])
        if seen.tzinfo is None:
            raise ValueError
        return min(seen, now), max(0, int(m["releases"]))
    except (AttributeError, ValueError, KeyError, TypeError):
        return now, 0


def order_digest(rec):
    return json.dumps(rec["assign"], ensure_ascii=False) + "|" + P.source_digest(rec)


def name_of(rec):
    return "ใบสั่งแพ็ก" if rec["t"] == "order" else f"ผลเจาะ-{rec['task']}-นักเจาะ{rec['lane']}"


def hold_recs(out, title, reason, recs):
    """One พักงาน folder; each record in its own sub-folder, exactly as it can be sent into 02-10 again."""
    files = {}
    for i, r in enumerate(recs):
        files.update({f"{i + 1:02d}-{name_of(r)}/{n}": d for n, d in r["raw"].items()})
    P.hold(out, title, reason + "\n\nส่งต่อได้: โฟลเดอร์ย่อยใน ไฟล์ที่ได้รับ/ ส่งเข้า 02-10 ได้ทีละโฟลเดอร์", files)


def send_back(out, n, rec):
    """One record = one sub-folder in out/ส่งกลับ/, files at the same relative paths they came with, plus META."""
    dest = out / f"{n:03d}-{name_of(rec)}"
    meta = {"first_seen": rec["seen"].isoformat(timespec="seconds"), "releases": rec["releases"] + 1}
    for name, data in {**rec["raw"], META: json.dumps(meta).encode("utf-8")}.items():
        f = dest / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)


def run(root, now=None):
    now = now or datetime.now(timezone.utc)
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    try:
        inp = root / ports["inputs"][IN_PORT]
        out = {k: root / ports["outputs"][k] for k in (OUT_PACK, OUT_BACK, OUT_HOLD, OUT_WAIT)}
    except KeyError as e:
        raise P.PackError(f"ไม่พบพอร์ต {e} ในกล่อง")
    for d in out.values():
        d.mkdir(parents=True, exist_ok=True)

    groups = {}  # (story, rev) -> {"orders": [rec, ...distinct], "pieces": {(task, lane): rec}}
    for files in P.packets(inp):
        seen, releases = take_meta(files, now)
        if not files or all(is_signal(n, d) for n, d in files.items()):
            continue
        try:
            kind, got = P.read_packet(files)
        except P.PackError as e:
            P.hold(out[OUT_HOLD], "อ่านไม่ได้", f"{e}\n\nไฟล์: {', '.join(sorted(files))}", files)
            continue
        for rec in [got] if kind == "order" else got:
            rec.update(seen=seen, releases=releases, raw=files if kind == "order" else rec["files"])
            g = groups.setdefault((rec["story"], rec["rev"]), {"orders": [], "pieces": {}})
            title = f"{rec['story']} {rec['rev']}"
            if rec["t"] == "order":
                same = next((o for o in g["orders"] if order_digest(o) == order_digest(rec)), None)
                if same:  # the same order twice: keep one, with the older clock
                    same["seen"], same["releases"] = min(same["seen"], seen), max(same["releases"], releases)
                else:
                    g["orders"].append(rec)
                continue
            pair = (rec["task"], rec["lane"])
            old = g["pieces"].get(pair)
            if old and P.digest(old["raw"]) != P.digest(rec["raw"]):
                hold_recs(out[OUT_HOLD], f"ผลเจาะซ้ำ_{title}_{rec['task']}",
                          f"{title}: ผลเจาะ {rec['task']} นักเจาะ {rec['lane']} มาสองฉบับเนื้อไม่ตรงกัน "
                          "ใช้ฉบับที่อ่านเจอทีหลัง ฉบับนี้พักไว้", [old])
            if old:
                rec["seen"], rec["releases"] = min(old["seen"], seen), max(old["releases"], releases)
            g["pieces"][pair] = rec

    waits, packed, pending = [], {}, []
    for key in sorted(groups):
        g, title = groups[key], f"{key[0]} {key[1]}"
        pieces = list(g["pieces"].values())
        if len(g["orders"]) > 1:
            hold_recs(out[OUT_HOLD], f"ใบสั่งไม่ตรง_{key[0]}_{key[1]}",
                      f"{title}: ใบสั่งแพ็กรหัสเดียวกันมา {len(g['orders'])} ใบ เนื้อไม่ตรงกัน จึงไม่แพ็ก "
                      "ให้ 05 ออกฉบับใหม่ (เลขฉบับถัดไป) แทนการส่งใบสั่งรหัสเดิมซ้ำ", g["orders"] + pieces)
            waits.append(f"{title} · ใบสั่งแพ็กไม่ตรงกัน → พักงาน")
            continue
        order = g["orders"][0] if g["orders"] else None
        if order:
            want = {tuple(p) for p in order["assign"]}
            for p in [p for p in pieces if (p["task"], p["lane"]) not in want]:
                hold_recs(out[OUT_HOLD], f"นอกใบสั่ง_{title}_{p['task']}",
                          f"{title}: ผลเจาะ {p['task']} นักเจาะ {p['lane']} ไม่อยู่ในใบสั่งแพ็กของ 05", [p])
                pieces.remove(p)
            if want <= {(p["task"], p["lane"]) for p in pieces}:
                P.write_pack(out[OUT_PACK] / f"ข่าว-{key[0]}-{key[1]}", order,
                             sorted(pieces, key=lambda p: (p["lane"], p["task"])))
                packed[key[0]] = max(packed.get(key[0], 0), P.rev_no(key[1]))
                waits.append(f"{title} · ครบ แพ็กแล้ว")
                continue
        pending.append((key, ([order] if order else []) + pieces))

    limit, back = now - timedelta(days=KEEP_DAYS), 0
    for key, recs in pending:
        if not recs:
            continue
        title, state = f"{key[0]} {key[1]}", P.status_line(recs)
        why = None
        if packed.get(key[0], 0) > P.rev_no(key[1]):
            why = ("มีฉบับใหม่กว่า", "มีฉบับใหม่กว่าของข่าวนี้แพ็กไปแล้วในรอบนี้")
        elif min(r["seen"] for r in recs) < limit:
            why = ("รอเกินกำหนด", f"รอใน Buffer เกิน {KEEP_DAYS} วันแล้วยังไม่ครบ")
        elif max(r["releases"] for r in recs) >= MAX_RELEASES:
            why = ("วนเกินกำหนด", f"ถูกปล่อยจาก Buffer {MAX_RELEASES} รอบแล้วยังไม่ครบ")
        if why:
            hold_recs(out[OUT_HOLD], f"{why[0]}_{key[0]}_{key[1]}", f"{title}: {why[1]}\n\nสถานะตอนพัก: {state}", recs)
            waits.append(f"{title} · {why[0]} → พักงาน")
            continue
        for rec in recs:
            back += 1
            send_back(out[OUT_BACK], back, rec)
        waits.append(f"{title} · {state} · ส่งกลับ Buffer")
    if waits:
        (out[OUT_WAIT] / "สถานะแพ็ก.md").write_text("# สถานะแพ็ก (Buffer)\n\n" + "\n".join(f"- {w}" for w in waits)
                                                    + "\n", encoding="utf-8")


def main():
    try:
        run(Path.cwd())
    except (P.PackError, OSError, ValueError) as e:
        print(f"02-10 แพ็กจาก Buffer ทำงานไม่ได้: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
