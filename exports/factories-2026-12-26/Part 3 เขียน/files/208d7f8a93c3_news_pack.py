"""02-10 Pack งานส่ง · ข่าวสูตร 1 Part 3 — Python only, no AI.

Pieces of one news story (the packing order from 05 and one report per research assignment) arrive in different
jobs, runs and machines. They wait in a server-side Note ("code_rw": only this program reads and writes it), so any
machine can run this box. When the order and every assigned report of a story+revision are in, one pack goes to
08 and the pieces leave the Note (nothing is kept about stories already sent). Set the box to run one job at a time
(concurrency 1).

ANVIL keeps at most 200,000 characters of a Note and silently cuts the rest (seen 24 Nov 2026: new orders vanished,
stories waited forever). So the Note keeps each file once (same content = one copy), compressed, and never grows
past NOTE_LIMIT: when it would, the oldest waiting stories go to พักงาน with their files and the reason.
Pieces waiting longer than KEEP_DAYS, lines the box cannot read, and older revisions of a story just sent also go
to พักงาน with their files. Only a newer copy of the same piece (or the same order sent again) replaces the
older one without a trace. Files that would take more than KEEP_FILE_WIDTH characters (big images, PDFs) are not
kept across jobs: the pack names them, and they stay in the researcher's own run result.

Ports: in  ผลเจาะ  ·  out  แพ็ก / พักงาน / สถานะรอ
Exit 0 = done (even when only waiting) · 2 = broken setup or input the box cannot read at all.
"""
import base64
import hashlib
import json
import lzma
import os
import re
import sys
import zlib

from datetime import datetime, timedelta, timezone
from pathlib import Path

NOTE_NAME = "ที่เก็บแพ็ก · 02-10"
IN_PORT = "ผลเจาะ"
OUT_PACK, OUT_HOLD, OUT_WAIT = "แพ็ก", "พักงาน", "สถานะรอ"
DATA_MARK = "<!-- ข้อมูลสำหรับโปรแกรม: ห้ามแก้ด้วยมือ -->"
KEEP_DAYS = 3
NOTE_CAP = 200_000            # characters ANVIL keeps of a Note (counted like the web page: UTF-16 units)
NOTE_LIMIT = 190_000          # what this box writes at most, leaving room for the header
MAX_FILE = 1_000_000          # bytes kept per file; bigger files are listed in the pack, not kept
KEEP_FILE_WIDTH = 60_000      # characters one file may take in the Note (a ~45 KB image); bigger = named only
TEXT_EXT = (".md", ".txt", ".json", ".csv", ".tsv", ".html", ".htm", ".xml", ".yaml", ".yml")
BKK = timezone(timedelta(hours=7))

STORY = r"[A-Za-z0-9][A-Za-z0-9._-]{1,63}"
REV = r"R\d{3,}"
LANE = r"(?:0[1-9]|1[0-3])"
INTERNAL = re.compile(r"^(?:_data(?:-\d+)?b?\.json|ข้อความ(?:-\d+)?\.txt)$")


class PackError(Exception):
    pass


# ---------- reading IDs ----------
def clean(text):
    return text.replace("**", "").replace("`", "").replace("﻿", "")


def field(text, label, pattern=STORY):
    m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?" + label + r"\s*[:：|]\s*(" + pattern + r")(?=\s|\||$)",
                  clean(text))
    return m[1] if m else None


def lane_of(text):
    m = re.search(r"(?im)^\s*(?:[-*#>]+\s*)?(?:\|\s*)?รหัสนักเจาะ\s*[:：|]\s*(?:นักเจาะ\s*)?(\d{1,2})(?=[\s|\-·]|$)",
                  clean(text))
    if not m:
        return None
    lane = m[1].zfill(2)
    return lane if re.fullmatch(LANE, lane) else None


def identity(text):
    """(story, rev, task, lane) of a research report or work order, or None when any is missing."""
    story, task = field(text, "รหัสชุดข่าว"), field(text, "รหัสใบงาน")
    rev = (field(text, "ฉบับ", REV) or "").upper() or None
    lane = lane_of(text)
    if story and task and lane:
        return story, rev or "R001", task, lane
    return None


# ---------- files ----------
def width(text):
    """Length as the ANVIL page counts it (UTF-16 units: an emoji is 2)."""
    return len(text.encode("utf-16-le")) // 2


def enc(data):
    """The shorter of plain text and zlib+base64 (Thai text is ~30 % shorter compressed)."""
    packed = {"enc": "z64", "data": base64.b64encode(zlib.compress(data, 9)).decode("ascii")}
    try:
        plain = {"enc": "utf8", "data": data.decode("utf-8")}
    except UnicodeDecodeError:
        return packed
    return plain if width(json.dumps(plain, ensure_ascii=False)) <= len(json.dumps(packed)) else packed


def dec(item):
    kind = item["enc"]
    if kind == "utf8":
        return item["data"].encode("utf-8")
    if kind == "b64":
        return base64.b64decode(item["data"], validate=True)
    if kind == "z64":
        return zlib.decompress(base64.b64decode(item["data"], validate=True))
    raise ValueError(f"unknown encoding {kind}")


def digest(files):
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode("utf-8") + b"\0" + hashlib.sha256(files[name]).digest())
    return h.hexdigest()


def source_digest(order):
    """Fingerprint of the order's source news, the same whether a big file is still here or only named in the Note."""
    shas = {n: hashlib.sha256(d).hexdigest() for n, d in order["files"].items()}
    shas.update(order.get("too_big") or {})
    h = hashlib.sha256()
    for n in sorted(x for x in shas if x.startswith("ข่าวต้นทาง/")):
        h.update(n.encode("utf-8") + b"\0" + shas[n].encode("ascii"))
    return h.hexdigest()


def packets(port):
    """One packet per sender: in/<port>/[<leg>/]<NN-from>/... when several came at once, else the port itself."""
    # ANVIL puts ONE piece straight in the port, SEVERAL each in its own NN-<from> folder (worker _prepare).
    # A piece's own sub-folder may also start with digits (01-หลักฐาน/), so split only when nothing sits at the
    # port root and there are two or more numbered folders.
    files = [f for f in sorted(port.rglob("*")) if f.is_file()]
    top = {f.relative_to(port).parts[0] for f in files}
    loose = any(len(f.relative_to(port).parts) == 1 for f in files)
    many = not loose and len(top) >= 2 and all(re.match(r"^\d{2,}-", x) for x in top)
    groups = {}
    for f in files:
        rel = f.relative_to(port).parts
        cut = 1 if many else 0
        inner = rel[cut:]
        if len(inner) == 1 and INTERNAL.fullmatch(inner[0]):
            continue  # the worker's own side file for this piece, not something the sender wrote
        groups.setdefault(rel[:cut], {})["/".join(inner)] = f.read_bytes()
    return list(groups.values())


def read_packet(files):
    """→ ("order", record) | ("pieces", [records]) ; raises PackError with a reason for the hold."""
    order_name = next((n for n in files if n == "pack-order.json" or n.endswith("/pack-order.json")), None)
    if order_name:
        prefix = order_name[:-len("pack-order.json")]
        try:
            m = json.loads(files[order_name].decode("utf-8-sig"))
            story, rev, pairs = m["story"], m["revision"], m["assignments"]
        except (ValueError, KeyError, TypeError):
            raise PackError("อ่าน pack-order.json ไม่ได้")
        if (m.get("format") != "anvil-news-order/1" or not isinstance(story, str) or not re.fullmatch(STORY, story)
                or not isinstance(rev, str) or not re.fullmatch(REV, rev) or not isinstance(pairs, list) or not pairs
                or any(not isinstance(p, list) or len(p) != 2 or not isinstance(p[0], str)
                       or not isinstance(p[1], str) or not re.fullmatch(STORY, p[0]) or not re.fullmatch(LANE, p[1])
                       for p in pairs)
                or len({p[1] for p in pairs}) != len(pairs) or len({p[0] for p in pairs}) != len(pairs)):
            raise PackError("ใบสั่งแพ็กไม่สมบูรณ์ (รหัสผิดรูป หรือนักเจาะคนเดียวได้หลายใบงาน)")
        outside = sorted(n for n in files if not n.startswith(prefix))
        if outside:  # e.g. a whole พักงาน folder sent at once: reports beside the order would be dropped
            raise PackError("ใบสั่งแพ็กมากับไฟล์อื่นในชิ้นเดียวกัน (" + ", ".join(outside[:5]) + ") "
                            "ให้ส่งโฟลเดอร์ใบสั่งแพ็ก และโฟลเดอร์ผลเจาะแต่ละใบ เข้า 02-10 แยกกันทีละชิ้น")
        kept = {n[len(prefix):]: d for n, d in files.items() if n.startswith(prefix) and n != order_name}
        if not any(n.startswith("ข่าวต้นทาง/") for n in kept):
            raise PackError("ใบสั่งแพ็กไม่มีข่าวต้นทางแนบมา")
        return "order", {"t": "order", "story": story, "rev": rev.upper(), "assign": sorted([list(p) for p in pairs]),
                         "files": kept}
    reports, copies = pick_reports(files)
    for name in reports:
        text = files[name].decode("utf-8-sig", "replace")
        if True:
            body = [ln for ln in clean(text).splitlines() if ln.strip() and not ln.lstrip().startswith("#")
                    and not re.match(r"^\s*(?:[-*>]+\s*)?(?:\|\s*)?(รหัสชุดข่าว|รหัสใบงาน|รหัสนักเจาะ|ฉบับ)\s*[:：|]", ln)]
            if not body:
                raise PackError(f"{name} มีแต่รหัส ไม่มีผลค้น")
    if not reports:
        raise PackError("ไม่พบรายงานที่มี 4 บรรทัด รหัสชุดข่าว / ฉบับ / รหัสใบงาน / รหัสนักเจาะ")
    extras = {n: d for n, d in files.items() if n not in reports and n not in copies}
    out = []
    for name, (story, rev, task, lane) in sorted(reports.items()):
        own = {name: files[name], **extras}
        out.append({"t": "piece", "story": story, "rev": rev, "task": task, "lane": lane, "files": own})
    return "pieces", out


def pick_reports(files):
    """{name: identity} of the reports in one piece, and the names of work-order copies kept beside them.
    A file with the 4 ID lines is a report; when two carry the same IDs, one starting `# ใบสั่งงาน` is the copy.
    Same rule as handoff_check (07), so what passes 07 is what 02-10 reads."""
    found = {}
    for name, data in files.items():
        if name.lower().endswith((".md", ".txt")):
            ident = identity(data.decode("utf-8-sig", "replace"))
            if ident:
                found[name] = ident
    reports, copies = {}, set()
    for ident in set(found.values()):
        names = sorted(n for n, i in found.items() if i == ident)
        real = [n for n in names if not re.match(r"^\s*#\s*ใบสั่งงาน", files[n].decode("utf-8-sig", "replace"))]
        keep = real or names
        if len(keep) > 1:
            raise PackError(f"มีรายงานรหัสเดียวกันหลายไฟล์: {', '.join(keep)}")
        reports[keep[0]] = ident
        copies |= set(names) - set(keep)
    return reports, copies


# ---------- the Note ----------
# Data lines after DATA_MARK, one JSON object each:
#   {"t":"store","n","sha","data"}                     one compact line per story (since 24 Nov evening)
#   {"t":"blob","sha":…,"enc":…,"data":…}             one file's bytes, kept once (older format, still read)
#   {"t":"order"|"piece", …,"files":{name:{"ref":sha}}} a waiting record (older Notes may hold files inline)
#   {"t":"sent",…}                                       written by the old box; read once to clear what it covers
def _files_ok(files, blobs):
    for item in files.values():
        if isinstance(item, dict) and "ref" in item:
            if item["ref"] not in blobs:
                return False
        else:
            dec(item)
    return True


def valid(rec, blobs):
    try:
        if not isinstance(rec, dict) or rec.get("t") not in ("order", "piece", "sent"):
            return False
        if not (isinstance(rec["story"], str) and isinstance(rec["rev"], str)):
            return False
        if datetime.fromisoformat(rec["at"]).tzinfo is None:
            return False
        if rec["t"] == "piece" and not (isinstance(rec["task"], str) and isinstance(rec["lane"], str)):
            return False
        if rec["t"] == "order" and not isinstance(rec["assign"], list):
            return False
        if rec["t"] != "sent":
            if not isinstance(rec["files"], dict) or not _files_ok(rec["files"], blobs):
                return False
            if not isinstance(rec.get("too_big", {}), dict):
                return False
        return True
    except (KeyError, TypeError, ValueError, AttributeError, zlib.error):
        return False


def load_note(path):
    """→ (records with files as bytes, lines it could not read). A non-empty Note without the data mark is
    refused: rewriting it would wipe every waiting piece."""
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    if not text.strip():
        return [], []
    if DATA_MARK not in text and not any(ln.lstrip().startswith("{") for ln in text.splitlines()):
        return [], []  # a Note someone just created with a few words: nothing of ours in it yet
    if DATA_MARK not in text:
        raise PackError(f"Note \"{NOTE_NAME}\" ไม่มีบรรทัดเครื่องหมายข้อมูล (อาจถูกแก้ด้วยมือ) จึงไม่เขียนทับ "
                        "ให้กู้จากประวัติ Note หรือลบ Note ทั้งอันแล้วสร้างใหม่ว่าง")
    # split on "\n" only: splitlines() also breaks at U+2028/U+2029/U+0085, which json.dumps leaves in text
    lines = [ln for ln in text.split(DATA_MARK, 1)[1].split("\n") if ln.strip()]
    parsed, bad, blobs = [], [], {}
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            rec = None
        if isinstance(rec, dict) and rec.get("t") == "store":
            try:
                recs, files = unpack_store(rec)
                blobs.update(files)
                parsed += [(line, r) for r in recs]
            except (KeyError, TypeError, ValueError, AttributeError, OverflowError, lzma.LZMAError):
                bad.append(line)
            continue
        if isinstance(rec, dict) and rec.get("t") == "blob":  # written by the box before 24 Nov evening
            try:
                data = dec(rec)
                if hashlib.sha256(data).hexdigest() != rec["sha"]:
                    raise ValueError
                blobs[rec["sha"]] = data
            except (KeyError, TypeError, ValueError, AttributeError, zlib.error):
                bad.append(line)
            continue
        parsed.append((line, rec))
    records = []
    for line, rec in parsed:
        if not valid(rec, blobs):
            bad.append(line if not line.startswith('{"t": "store"') else json.dumps(rec, ensure_ascii=False))
            continue
        if "files" in rec:
            rec = {**rec, "files": {n: blobs[i["ref"]] if "ref" in i else dec(i) for n, i in rec["files"].items()}}
        records.append(rec)
    return records, bad


# ---------- compact store ----------
# Each waiting story (its records and files) is ONE data line: lzma of [4-byte header length][JSON header][file bytes],
# written 14 bits per character (CJK block U+4E00–U+8DFF). The Note limit counts characters, not bytes, so this
# takes ~1/3 of the characters of zlib+base64 lines (measured on Thai text, 24 Nov 2026).
X14_BASE, X14_BITS = 0x4E00, 14


def x14_encode(data):
    out, acc, bits = [], 0, 0
    for byte in data:
        acc, bits = (acc << 8) | byte, bits + 8
        while bits >= X14_BITS:
            bits -= X14_BITS
            out.append(chr(X14_BASE + ((acc >> bits) & 0x3FFF)))
        acc &= (1 << bits) - 1
    if bits:
        out.append(chr(X14_BASE + ((acc << (X14_BITS - bits)) & 0x3FFF)))
    return "".join(out)


def x14_decode(text, n):
    out, acc, bits = bytearray(), 0, 0
    for ch in text:
        v = ord(ch) - X14_BASE
        if not 0 <= v < 1 << X14_BITS:
            raise ValueError("อักขระนอกช่วงข้อมูล")
        acc, bits = (acc << X14_BITS) | v, bits + X14_BITS
        while bits >= 8:
            bits -= 8
            out.append((acc >> bits) & 0xFF)
        acc &= (1 << bits) - 1
    if len(out) < n or len(out) - n > 1:
        raise ValueError("ความยาวข้อมูลไม่ตรง")
    return bytes(out[:n])


def squeeze(data):
    # dictionary sized to the input: preset 9's default 64 MiB dictionary reserves ~670 MiB per call (CC R3-1)
    ds = max(1 << 16, 1 << max(0, len(data) - 1).bit_length())
    return lzma.compress(data, filters=[{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME,
                                         "dict_size": ds}])


def pack_store(records, blobs):
    """records (files as {"ref": sha}) + {sha: bytes} → the data line."""
    order = sorted(blobs)
    head = json.dumps({"records": records, "blobs": [[sha, len(blobs[sha])] for sha in order]},
                      ensure_ascii=False, sort_keys=True).encode("utf-8")
    raw = len(head).to_bytes(4, "big") + head + b"".join(blobs[sha] for sha in order)
    z = squeeze(raw)
    return json.dumps({"t": "store", "n": len(z), "sha": hashlib.sha256(z).hexdigest(), "data": x14_encode(z)},
                      ensure_ascii=False)


def unpack_store(rec):
    """the data line → (records, {sha: bytes}); raises on any damage."""
    z = x14_decode(rec["data"], int(rec["n"]))
    if hashlib.sha256(z).hexdigest() != rec["sha"]:
        raise ValueError("ข้อมูลเสีย (sha ไม่ตรง)")
    raw = lzma.decompress(z)
    size = int.from_bytes(raw[:4], "big")
    head = json.loads(raw[4:4 + size].decode("utf-8"))
    blobs, at = {}, 4 + size
    for sha, length in head["blobs"]:
        data = raw[at:at + length]
        if len(data) != length or hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("ไฟล์ในที่เก็บเสีย")
        blobs[sha], at = data, at + length
    if not isinstance(head["records"], list):
        raise ValueError("รายการเสีย")
    return head["records"], blobs


def stored_width(data, cache):
    """(sha, characters this file alone would take in the store), once per content."""
    sha = hashlib.sha256(data).hexdigest()
    if sha not in cache:
        cache[sha] = -(-len(squeeze(data)) * 8 // X14_BITS)
    return sha, cache[sha]


def keep_files(rec, cache):
    """({name: sha} kept in the Note, {name: sha} too big to keep across jobs: only named in the pack)."""
    kept, big = {}, dict(rec.get("too_big") or {})
    for name, data in rec["files"].items():
        sha, size = stored_width(data, cache)
        if len(data) <= MAX_FILE and size <= KEEP_FILE_WIDTH:
            kept[name] = sha
        else:
            big[name] = sha
    return kept, big


def note_text(records, now, cache=None):
    """The whole Note. `records` hold only waiting orders and pieces (files as bytes)."""
    cache = {} if cache is None else cache
    pending = {}
    for r in records:
        pending.setdefault((r["story"], r["rev"]), []).append(r)
    rows = [f"| {story} · {rev} | {status_line(recs)} |" for (story, rev), recs in sorted(pending.items())]
    # one store line per story, oldest first: damage to one line (or a cut tail) costs one story, not all
    first = {k: min(datetime.fromisoformat(r["at"]) for r in recs) for k, recs in pending.items()}
    lines = []
    for key in sorted(pending, key=lambda k: (first[k], k)):
        blobs, body = {}, []
        for r in pending[key]:
            kept, big = keep_files(r, cache)
            for name, sha in kept.items():
                blobs[sha] = r["files"][name]
            r = {**r, "files": {n: {"ref": sha} for n, sha in kept.items()}}
            r.pop("too_big", None)
            if big:
                r["too_big"] = big
            body.append(r)
        lines.append(pack_store(body, blobs))
    data_text = "\n".join(lines)

    def head(pct):
        return [f"# {NOTE_NAME}", "",
                "โปรแกรมของกล่อง 02-10 จดเอง ห้ามแก้ด้วยมือ ถ้าต้องล้างให้ลบทั้ง Note แล้วสร้างใหม่ชื่อเดิม "
                "(บรรทัดข้อมูลท้าย Note เป็นตัวอักษรจีนเพราะบีบอัดไว้ ไม่ใช่ข้อความ)", "",
                f"อัปเดต {now.astimezone(BKK):%Y-%m-%d %H:%M} (เวลาไทย) · รอแพ็ก {len(pending)} ข่าว · "
                f"ใช้ที่ {pct}% ของ Note (เกิน {NOTE_LIMIT * 100 // NOTE_CAP}% ข่าวที่รอนานสุดไปพักงาน) · "
                f"รอเกิน {KEEP_DAYS} วันไปพักงาน", "",
                "| รหัสชุดข่าว · ฉบับ | สถานะ |", "|---|---|", *(rows or ["| — | ไม่มีข่าวค้าง |"]), "", DATA_MARK]

    def whole(pct):
        return "\n".join(head(pct) + ([data_text] if data_text else [])) + "\n"
    return whole(width(whole(100)) * 100 // NOTE_CAP)


def status_line(recs):
    order = next((r for r in recs if r["t"] == "order"), None)
    got = sorted({(r["task"], r["lane"]) for r in recs if r["t"] == "piece"})
    if not order:
        return f"รอใบสั่งแพ็กจาก 05 · ได้ผลเจาะ {len(got)} ใบ " + " / ".join(f"{t} นักเจาะ {a}" for t, a in got)
    want = {tuple(p) for p in order["assign"]}
    miss = sorted(want - set(got))
    return (f"ได้ {len(want) - len(miss)}/{len(want)} · รอ " + " / ".join(f"{t} นักเจาะ {a}" for t, a in miss)
            if miss else f"ครบ {len(want)}/{len(want)}")


# ---------- the pack ----------
def demote(text, by=2):
    out, fence = [], False
    # not splitlines(): keep U+2028 and friends as they were; CRLF/CR still become one line break
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        out.append(("#" * by + line) if not fence and re.match(r"^#{1,6}\s", line) else line)
    return "\n".join(out)


def write_pack(folder, order, pieces):
    folder.mkdir(parents=True, exist_ok=True)
    story, rev = order["story"], order["rev"]
    parts = [f"# แพ็กข่าว {story} · {rev}", "", f"**รหัสชุดข่าว:** {story}", f"**ฉบับ:** {rev}", "",
             f"ครบตามใบสั่งแพ็กของ 05: {len(pieces)} ใบงาน", "", "## รายการใบงาน", ""]
    parts += [f"- {p['task']} · นักเจาะ {p['lane']}" for p in pieces]

    def add(title, files, where):
        nonlocal parts
        parts += ["", f"## {title}"]
        for name, data in sorted(files.items()):
            if name.lower().endswith(TEXT_EXT):
                parts += ["", f"### ไฟล์ {name}", "", demote(data.decode("utf-8-sig", "replace"), 3)]
            else:
                dest = folder / "หลักฐาน" / where / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                parts += ["", f"- ไฟล์แนบ `{dest.relative_to(folder).as_posix()}`"]

    source = {n[len("ข่าวต้นทาง/"):]: d for n, d in order["files"].items() if n.startswith("ข่าวต้นทาง/")}
    add("ข่าวต้นทาง", source, "ข่าวต้นทาง")
    rest = {n: d for n, d in order["files"].items() if not n.startswith("ข่าวต้นทาง/")}
    if rest:
        add("ใบงานที่ 05 ส่งจริง", rest, "ใบงาน")
    for p in pieces:
        add(f"ผลเจาะ {p['task']} · นักเจาะ {p['lane']}", p["files"], f"{p['task']}-{p['lane']}")
    for p in pieces:
        for skipped in sorted(p.get("too_big") or {}):
            parts += ["", f"- ไฟล์ {skipped} ของ {p['task']} ใหญ่เกินเก็บข้ามรอบ ไม่ได้แนบมา"]
    for skipped in sorted(order.get("too_big") or {}):
        parts += ["", f"- ไฟล์ {skipped} ของใบสั่งแพ็ก (ข่าวต้นทาง/ใบงาน) ใหญ่เกินเก็บข้ามรอบ ไม่ได้แนบมา"]
    (folder / "แพ็กข่าว.md").write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")


def hold(out, title, reason, files=None):
    safe = re.sub(r"[\\/:*?\"<>|\s]+", "_", title)[:80] or "งาน"
    dest = out / safe
    n = 2
    while dest.exists():
        dest, n = out / f"{safe}_{n}", n + 1
    dest.mkdir(parents=True)
    (dest / "เหตุผลที่พัก.md").write_text(f"# พักงาน 02-10\n\n{reason}\n", encoding="utf-8")
    for name, data in (files or {}).items():
        f = dest / "ไฟล์ที่ได้รับ" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)


# ---------- one job ----------
def rev_no(rev):
    return int(rev[1:])


def key_of(rec):
    return rec["story"], rec["rev"]


def release(records, keys, out, title, reason):
    """Take every waiting record of `keys` out of the Note into พักงาน (one folder per story+revision, with all
    its files). → (records left, wait lines)."""
    waits = []
    for key in sorted(keys):
        recs = [r for r in records if key_of(r) == key]
        if not recs:
            continue
        files, big = {}, []
        for r in recs:
            where = "ใบสั่งแพ็ก" if r["t"] == "order" else f"ผลเจาะ-{r['task']}-นักเจาะ{r['lane']}"
            files.update({f"{where}/{n}": d for n, d in r["files"].items()})
            if r["t"] == "order":  # so the folder can be sent into 02-10 again as it is
                files[f"{where}/pack-order.json"] = json.dumps(
                    {"format": "anvil-news-order/1", "story": r["story"], "revision": r["rev"],
                     "assignments": r["assign"]}, ensure_ascii=False, indent=2).encode("utf-8")
            big += [f"{where}/{n}" for n in sorted(r.get("too_big") or {})]
        text = (f"{key[0]} {key[1]}: {reason}\n\nสถานะตอนพัก: {status_line(recs)}\n\n"
                "ส่งต่อได้: โฟลเดอร์ย่อยใน ไฟล์ที่ได้รับ/ (ใบสั่งแพ็ก, ผลเจาะ-…) ส่งเข้า 02-10 ได้ทีละโฟลเดอร์ตามเดิม"
                + (f"\n\nไฟล์ใหญ่เกินเก็บข้ามรอบ (ไม่ได้แนบ): {', '.join(big)}" if big else ""))
        hold(out, f"{title}_{key[0]}_{key[1]}", text, files)
        waits.append(f"{key[0]} {key[1]} · {title} (ย้ายไปพักงานพร้อมไฟล์)")
        records = [r for r in records if key_of(r) != key]
    return records, waits


def run(root, now=None):
    now = now or datetime.now(timezone.utc)
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    try:
        note = root / ports["notes"][NOTE_NAME]["file"]
        if not ports["notes"][NOTE_NAME].get("editable"):
            raise KeyError
    except (KeyError, TypeError):
        raise PackError(f"กล่องนี้ต้องแปะ Note ชื่อ \"{NOTE_NAME}\" แบบ \"ให้โปรแกรมอ่าน + จด\"")
    try:
        inp = root / ports["inputs"][IN_PORT]
        out = {k: root / ports["outputs"][k] for k in (OUT_PACK, OUT_HOLD, OUT_WAIT)}
    except KeyError as e:
        raise PackError(f"ไม่พบพอร์ต {e} ในกล่อง")
    for d in out.values():
        d.mkdir(parents=True, exist_ok=True)
    stamp = now.isoformat(timespec="seconds")
    job = os.environ.get("ANVIL_JOB", "")
    waits = []

    raw, bad = load_note(note)
    if bad:  # e.g. a line the 200,000-character cap cut in half: keep it in พักงาน, not in the Note
        hold(out[OUT_HOLD], "บรรทัดเสียใน_Note",
             f"Note มี {len(bad)} บรรทัดที่อ่านไม่ได้ (อาจถูกตัดเพราะ Note เต็ม) เก็บไว้ในไฟล์แนบแล้วเอาออกจาก Note",
             {"บรรทัดที่อ่านไม่ได้.txt": "\n".join(bad).encode("utf-8")})
        waits.append(f"บรรทัดที่อ่านไม่ได้ {len(bad)} บรรทัด · ย้ายไปพักงาน")
    old_sent = [(r["story"], rev_no(r["rev"])) for r in raw if r["t"] == "sent" and re.fullmatch(REV, r["rev"])]
    records = [r for r in raw if r["t"] != "sent"]  # the old box's sent list is not kept any more

    done = {key_of(r) for r in records
            if re.fullmatch(REV, r["rev"]) and any(s == r["story"] and n >= rev_no(r["rev"]) for s, n in old_sent)}
    records, w = release(records, done, out[OUT_HOLD], "ส่งแล้ว",
                         "ฉบับนี้หรือฉบับใหม่กว่าของข่าวนี้แพ็กส่งไปแล้ว ชิ้นที่ค้างอยู่จึงไม่ต้องรอต่อ")
    waits += w
    limit = now - timedelta(days=KEEP_DAYS)
    last = {}
    for r in records:
        at = datetime.fromisoformat(r["at"])
        last[key_of(r)] = max(last.get(key_of(r), at), at)
    stale = {k for k, at in last.items() if at < limit}
    records, w = release(records, stale, out[OUT_HOLD], f"รอเกิน{KEEP_DAYS}วัน",
                         f"รอชิ้นที่ขาดนานเกิน {KEEP_DAYS} วัน ถ้ายังต้องการข่าวนี้ ให้ส่งโฟลเดอร์ในนี้กับชิ้นที่ขาด"
                         "เข้า 02-10 อีกครั้ง (หรือให้ 05 ออกฉบับถัดไป)")
    waits += w
    touched = set()

    for files in packets(inp):
        try:
            kind, got = read_packet(files)
        except PackError as e:
            hold(out[OUT_HOLD], "อ่านไม่ได้", f"{e}\n\nไฟล์: {', '.join(sorted(files))}", files)
            continue
        items = [got] if kind == "order" else got
        for rec in items:
            key = key_of(rec)
            label = (f"{rec['story']} {rec['rev']} " + ("ใบสั่งแพ็ก" if rec["t"] == "order"
                                                         else f"{rec['task']} นักเจาะ {rec['lane']}"))
            if rec["t"] == "order":
                old = next((r for r in records if r["t"] == "order" and key_of(r) == key), None)
                if old and (old["assign"] != rec["assign"] or source_digest(old) != source_digest(rec)):
                    hold(out[OUT_HOLD], f"ใบสั่งไม่ตรง_{label}",
                         f"ใบสั่งแพ็กของ {rec['story']} {rec['rev']} ที่มาใหม่มีใบงานหรือข่าวต้นทางไม่ตรงกับใบเดิม "
                         "(อาจเป็นคนละข่าวที่ได้รหัสซ้ำ) ใช้ใบเดิมต่อ "
                         "ถ้าตั้งใจแก้ใบงานให้ 05 ออกฉบับถัดไป", rec["files"])
                    continue
                records = [r for r in records if not (r["t"] == "order" and key_of(r) == key)]
            else:
                same = [r for r in records if r["t"] == "piece" and (r["story"], r["rev"], r["task"], r["lane"])
                        == (rec["story"], rec["rev"], rec["task"], rec["lane"])]
                if same and digest(same[0]["files"]) != digest(rec["files"]):
                    waits.append(f"{label} · ได้ฉบับใหม่ แทนฉบับก่อน")
                records = [r for r in records if r not in same]
            rec.update(at=stamp, job=job)
            records.append(rec)
            touched.add(key)

    for key in sorted(touched):
        recs = [r for r in records if key_of(r) == key]
        if not recs:
            continue  # released above as an older revision of a story packed in this job
        order = next((r for r in recs if r["t"] == "order"), None)
        pieces = [r for r in recs if r["t"] == "piece"]
        title = f"{key[0]} {key[1]}"
        if order:
            want = {tuple(p) for p in order["assign"]}
            for p in [p for p in pieces if (p["task"], p["lane"]) not in want]:
                hold(out[OUT_HOLD], f"นอกใบสั่ง_{title}_{p['task']}",
                     f"{title}: ผลเจาะ {p['task']} นักเจาะ {p['lane']} ไม่อยู่ในใบสั่งแพ็กของ 05", p["files"])
                records.remove(p)
                pieces.remove(p)
            if want <= {(p["task"], p["lane"]) for p in pieces}:
                ordered = sorted(pieces, key=lambda p: (p["lane"], p["task"]))
                write_pack(out[OUT_PACK] / f"ข่าว-{key[0]}-{key[1]}", order, ordered)
                records = [r for r in records if key_of(r) != key]  # nothing kept about a story once sent
                older = {key_of(r) for r in records if r["story"] == key[0]
                         and re.fullmatch(REV, r["rev"]) and rev_no(r["rev"]) < rev_no(key[1])}
                records, w = release(records, older, out[OUT_HOLD], "มีฉบับใหม่กว่าส่งแล้ว",
                                     f"ฉบับ {key[1]} ของข่าวนี้แพ็กส่งไปแล้ว ฉบับเก่าที่ยังรออยู่จึงไม่ต้องรอต่อ")
                waits += w
                continue
        waits.append(f"{title} · {status_line(recs)}")

    cache = {}
    text = note_text(records, now, cache)
    while width(text) > NOTE_LIMIT and records:  # never let the server cut the Note
        # a story that alone takes over half the Note goes first (else it would push out every other story) …
        huge = {k for k in {key_of(r) for r in records}
                if width(note_text([r for r in records if key_of(r) == k], now, cache)) > NOTE_LIMIT // 2}
        if huge:
            records, w = release(records, huge, out[OUT_HOLD], "ใหญ่เกินเก็บใน_Note",
                                 f"Note \"{NOTE_NAME}\" ใกล้เต็ม และข่าวนี้ข่าวเดียวใช้ที่เกินครึ่งของ Note "
                                 f"(ANVIL เก็บได้ {NOTE_CAP:,} ตัวอักษร) ให้ส่งโฟลเดอร์ในนี้กับชิ้นที่ขาดเข้า 02-10 "
                                 "ในรอบเดียวกัน")
            waits += w
            text = note_text(records, now, cache)
            continue
        # … else the story waiting longest
        first = {}
        for r in records:
            at = datetime.fromisoformat(r["at"])
            first[key_of(r)] = min(first.get(key_of(r), at), at)
        oldest = min(first, key=lambda k: (first[k], k))
        records, w = release(records, {oldest}, out[OUT_HOLD], "Note เต็ม",
                             f"Note \"{NOTE_NAME}\" ใกล้เต็ม (ANVIL เก็บได้ {NOTE_CAP:,} ตัวอักษร เกินแล้วตัดทิ้งเงียบ ๆ) "
                             "ข่าวนี้รอนานที่สุดจึงย้ายมาพักพร้อมไฟล์ ถ้ายังต้องการ ให้ส่งโฟลเดอร์ในนี้เข้า 02-10 อีกครั้ง"
                             "เมื่อข่าวอื่นแพ็กออกไปแล้ว")
        waits += w
        text = note_text(records, now, cache)
    if waits:
        (out[OUT_WAIT] / "สถานะแพ็ก.md").write_text("# สถานะแพ็ก 02-10\n\n" + "\n".join(f"- {w}" for w in waits) + "\n",
                                                    encoding="utf-8")
    tmp = note.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, note)


def main():
    try:
        run(Path.cwd())
    except (PackError, OSError, ValueError) as e:
        print(f"02-10 ทำงานไม่ได้: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
