"""Box mode for team 03: run 03-1, 03-2 or 03-3 alone as an ANVIL box (Agent + Python).

A box sees only what arrived on its input ports (`--in`, one sub-folder per port) and writes only to
its output port folders (`--out/<port name>/`). Nothing is kept between runs, so whatever the next
box needs must travel inside the files it receives:

  03-1 plan probe          collect research + Brief + images, give reading copies and SHA-256 ชุดวัตถุดิบ
                           (on three ports, or as one article folder from 02-10 on port ชุดวัตถุดิบ: see bundled())
  03-1 plan send --order   send the writing order with the research embedded at its end (port ใบสั่งเขียน)
                           and the research, Brief and images byte for byte (ports ผลเจาะ, Brief, รูป)
                           to the AND gate in front of 04
  03-2 write open          split the arrived order into the plain order and the research (reading copies)
  03-2 write send --draft  send the finished draft (port ร่าง)
  03-3 polish open         reading copy of the arrived draft, its code and SHA-256
  03-3 polish send --article [--line S2]  send the polished article as WCB_article_[CODE].md,
                           or WCB_article_[CODE]-S2.md for a writing line (port ผลงาน)

Only this program writes into --out. Exit codes: 0 done · 2 error · 3 waiting (nothing was sent).
Python 3.8+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

EMBED_START = "\n<!-- ผลเจาะฝัง03:v1 ".encode("utf-8")
EMBED_END = "<!-- /ผลเจาะฝัง03 -->\n".encode("utf-8")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".avif",
             ".tif", ".tiff", ".heic", ".heif", ".ico"}
CODE_RE = re.compile(r"[A-Z][A-Z0-9-]*")
CODE_LINE = re.compile(r"^- รหัสบทความ:\s*`?([^`\s]+)`?\s*$", re.M)
ARTICLE_START = "<!-- เริ่มบทความ -->"
ARTICLE_END = "<!-- จบบทความ -->"
ORDER_SUFFIX = "_ใบสั่งเขียน.md"
DRAFT_SUFFIX = "_ร่าง.md"
PORTS = {"research": "ข้อมูลเนื้อหา", "brief": "Brief", "images": "รูป",
         "order": "ใบสั่งเขียน", "draft": "ร่าง", "article": "ผลงาน", "bundle": "ชุดวัตถุดิบ",
         "research_out": "ผลเจาะ"}


class BoxError(Exception):
    pass


class Waiting(Exception):
    pass


def require(condition, message):
    if not condition:
        raise BoxError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def signal_data(path):
    """The worker's side file next to a piece, or None: `_data-N.json` / `_data.json` = {"n": 0} when a port
    fires without a file, or {"folder": name[, "values": …]} for a piece sent as a folder. It is not work."""
    if not path.name.startswith("_data") or path.suffix.lower() != ".json" or path.stat().st_size > 4096:
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) and data and set(data) <= {"n", "folder", "values"} else None


def is_empty_signal(path):
    return signal_data(path) is not None


def arrivals(root, skip=()):
    """Files that arrived, by port: {port name: [paths]}; files straight in --in are refused."""
    root = Path(root)
    if not root.is_dir():
        raise Waiting(f"no input folder {root}")
    skip = {Path(p).resolve() for p in skip if p}
    found = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or any(s in path.resolve().parents for s in skip):
            continue
        if is_empty_signal(path):
            continue
        rel = path.relative_to(root)
        require(len(rel.parts) >= 2, f"file is not inside a port folder: {rel.as_posix()}")
        found.setdefault(rel.parts[0], []).append(path)
    return found


def one(paths, what, port):
    if not paths:
        raise Waiting(f"waiting for {what} on port {port}")
    require(len(paths) == 1, f"port {port} has {len(paths)} files, expected one {what}: "
            + ", ".join(p.name for p in paths))
    return paths[0]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path.as_posix()


def out_port(args, key):
    return Path(args.out) / getattr(args, f"{key}_port")


def safe_name(name):
    require(name and "/" not in name and "\\" not in name and name not in (".", ".."), f"bad file name: {name!r}")
    return name


def outside(path, args):
    """Working files given to `send` must not sit on the ports themselves."""
    path = Path(path).resolve()
    for folder in (args.input, args.out):
        folder = Path(folder).resolve()
        require(folder != path and folder not in path.parents, f"{path.name}: keep working files outside {folder.name}/")
    require(path.is_file(), f"file not found: {path}")
    return path


# --- 03-1 -----------------------------------------------------------------------------------
RESEARCH_MARK = "- รหัสบทความ:"
BRIEF_MARK = "# Brief:"  # first line of a Brief written by station 01; it carries the code line too


def bundled(ports, args):
    """One input port (ชุดวัตถุดิบ) carrying one article folder from 02-10: the worker lays the files of a
    piece sent as a folder flat in in/<port>/ and writes {"folder": <article>} into _data-1.json. The combined
    research is <article>.md (02-10 names it after the folder); without that side file it is the one .md
    that carries the line "- รหัสบทความ:" near the top and does not start with "# Brief:". Images go by extension; the one file left is the
    Brief. Returns {port name: [paths]} in the shape of the three old ports."""
    root = Path(args.input) / args.bundle_port
    files = ports[args.bundle_port]
    nested = sorted({p.relative_to(root).parts[0] for p in files if len(p.relative_to(root).parts) > 1})
    require(not nested, f"port {args.bundle_port} got {len(nested)} pieces in one job (sub-folders {', '.join(nested)}): "
            "it takes one article folder from 02-10 per job; hold the job and report it (or the box still sits behind an old AND gate)")
    folders = {data["folder"] for data in map(signal_data, root.glob("_data*.json"))
               if data and isinstance(data.get("folder"), str)}
    require(len(folders) <= 1, f"port {args.bundle_port} names more than one folder: {', '.join(sorted(folders))}")
    images = [p for p in files if p.suffix.lower() in IMAGE_EXT]
    rest = [p for p in files if p not in images]
    if folders:
        research = [p for p in rest if p.name == next(iter(folders)) + ".md"]
        require(research, f"port {args.bundle_port}: folder {next(iter(folders))} has no research {next(iter(folders))}.md")
    else:
        heads = {p: p.read_bytes()[:4096].decode("utf-8-sig", "replace") for p in rest if p.suffix.lower() == ".md"}
        research = [p for p, head in heads.items() if RESEARCH_MARK in head and not head.lstrip().startswith(BRIEF_MARK)]
        require(len(research) == 1, f"port {args.bundle_port}: cannot tell the combined research from the Brief "
                f"({len(research)} .md files carry '{RESEARCH_MARK}')")
    brief = [p for p in rest if p not in research]
    # the folder travels as one piece, so a missing research or Brief will never come in this job
    require(brief, f"port {args.bundle_port} arrived without a Brief")
    return {args.research_port: research, args.brief_port: brief, args.images_port: images}


def material(args):
    ports = arrivals(args.input, (args.read_dir,))
    if args.bundle_port in ports:
        others = sorted(set(ports) - {args.bundle_port})
        require(not others, f"port {args.bundle_port} is used, so nothing may arrive on other ports: " + ", ".join(others))
        ports = bundled(ports, args)
    unknown = sorted(set(ports) - {args.research_port, args.brief_port, args.images_port})
    require(not unknown, "unknown input ports: " + ", ".join(unknown))
    research = one(ports.get(args.research_port, []), "the combined research .md", args.research_port)
    brief = one(ports.get(args.brief_port, []), "the Brief (.md/.json)", args.brief_port)
    images = ports.get(args.images_port, [])
    require(research.suffix.lower() == ".md", f"research must be .md: {research.name}")
    require(brief.suffix.lower() in (".md", ".json"), f"Brief must be .md or .json: {brief.name}")
    bad = [p.name for p in images if p.suffix.lower() not in IMAGE_EXT]
    require(not bad, "not an image on port " + args.images_port + ": " + ", ".join(bad))
    names = [p.name for p in (research, brief, *images)]
    require(len({n.casefold() for n in names}) == len(names), "two arrived files share one name")
    rows = [{"role": "research", "path": research.name, "sha256": sha256(research.read_bytes())},
            {"role": "brief", "path": brief.name, "sha256": sha256(brief.read_bytes())},
            *({"role": "image", "path": p.name, "sha256": sha256(p.read_bytes())} for p in images)]
    rows.sort(key=lambda row: (row["role"], row["path"]))
    digest = sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    return research, brief, images, rows, digest


def cmd_plan_probe(args):
    research, brief, images, rows, digest = material(args)
    article = research.stem
    folder = Path(args.read_dir) / "ชุดวัตถุดิบ" / article
    copies = [write(folder / p.name, p.read_bytes()) for p in (research, brief, *images)]
    return {"status": "ready", "article": article, "material_sha256": digest, "files": rows,
            "reading_copies": copies, "order_name": article + ORDER_SUFFIX}


def require_plan_ports(args):
    """In an ANVIL job the worker makes out/<port>/ for every output port before the run and ships only those:
    a port the box lacks loses its files without any error (the research would never reach 04 and the article
    would wait at the AND gate for ever). So when out/ already holds port folders, all four must be there."""
    out = Path(args.out)
    ports = {p.name for p in out.iterdir() if p.is_dir()} if out.is_dir() else set()
    wanted = [getattr(args, f"{key}_port") for key in ("order", "research_out", "brief", "images")]
    missing = [name for name in wanted if ports and name not in ports]
    require(not missing, f"this box has no output port {', '.join(missing)} (ports here: {', '.join(sorted(ports))}): "
            "add it on ANVIL and wire it to the AND gate in front of 04")


def cmd_plan_send(args):
    require_plan_ports(args)
    research, brief, images, rows, digest = material(args)
    article = research.stem
    order_path = outside(args.order, args)
    order = order_path.read_bytes()
    text = order.decode("utf-8")
    require(digest in text, "the order does not carry SHA-256 ชุดวัตถุดิบ of the arrived set: " + digest)
    require(EMBED_START not in order, "the order already contains embedded research")
    data = research.read_bytes()
    require(EMBED_END not in data and EMBED_START not in data, "research contains an embed marker; cannot embed safely")
    header = json.dumps({"name": research.name, "sha256": sha256(data), "bytes": len(data)}, ensure_ascii=False)
    packed = order + EMBED_START + header.encode("utf-8") + b" -->\n" + data + b"\n" + EMBED_END
    # the research also goes byte for byte to the AND gate (port ผลเจาะ): 04 checks the article's claims
    # against it instead of the web (owner, 17 Nov 2026)
    sent = [write(out_port(args, "order") / (article + ORDER_SUFFIX), packed),
            write(out_port(args, "research_out") / safe_name(research.name), data),
            write(out_port(args, "brief") / safe_name(brief.name), brief.read_bytes()),
            *(write(out_port(args, "images") / safe_name(p.name), p.read_bytes()) for p in images)]
    return {"status": "sent", "article": article, "material_sha256": digest,
            "order_sha256": sha256(order), "sent": sent}


# --- 03-2 -----------------------------------------------------------------------------------
def split_order(packed):
    at = packed.rfind(EMBED_START)
    require(at >= 0, "the order carries no embedded research (was it sent by box.py plan send?)")
    order, rest = packed[:at], packed[at + len(EMBED_START):]
    line_end = rest.find(b" -->\n")
    require(line_end >= 0, "embedded research header is broken")
    info = json.loads(rest[:line_end].decode("utf-8"))
    require(isinstance(info, dict) and isinstance(info.get("name"), str), "embedded research header is broken")
    body = rest[line_end + len(b" -->\n"):]
    require(body.endswith(b"\n" + EMBED_END), "embedded research end marker is missing")
    data = body[:-len(b"\n" + EMBED_END)]
    require(len(data) == info.get("bytes") and sha256(data) == info.get("sha256"),
            "embedded research does not match its SHA-256; the order was changed on the way")
    return order, safe_name(info["name"]), data


def arrived_order(args):
    ports = arrivals(args.input, (args.read_dir,))
    require(set(ports) <= {args.order_port}, "unknown input ports: " + ", ".join(sorted(set(ports) - {args.order_port})))
    path = one(ports.get(args.order_port, []), "the writing order", args.order_port)
    require(path.name.endswith(ORDER_SUFFIX), f"order name must end with {ORDER_SUFFIX}: {path.name}")
    order, name, data = split_order(path.read_bytes())
    return path.name[:-len(ORDER_SUFFIX)], order, name, data


def cmd_write_open(args):
    article, order, name, data = arrived_order(args)
    folder = Path(args.read_dir)
    return {"status": "ready", "article": article,
            "order": write(folder / (article + ORDER_SUFFIX), order), "order_sha256": sha256(order),
            "research": write(folder / "ผลเจาะ" / name, data), "research_sha256": sha256(data),
            "draft_name": article + DRAFT_SUFFIX}


def cmd_write_send(args):
    article, order, _, _ = arrived_order(args)
    draft = outside(args.draft, args).read_bytes()
    text = draft.decode("utf-8")
    require(ARTICLE_START in text and ARTICLE_END in text, "draft lacks the article start/end markers")
    require(sha256(order) in text, "the draft does not carry SHA-256 ใบสั่งเขียนที่ใช้ of the arrived order")
    return {"status": "sent", "article": article,
            "sent": [write(out_port(args, "draft") / (article + DRAFT_SUFFIX), draft)]}


# --- 03-3 -----------------------------------------------------------------------------------
def arrived_draft(args):
    ports = arrivals(args.input, (args.read_dir,))
    require(set(ports) <= {args.draft_port}, "unknown input ports: " + ", ".join(sorted(set(ports) - {args.draft_port})))
    path = one(ports.get(args.draft_port, []), "the draft", args.draft_port)
    require(path.name.endswith(DRAFT_SUFFIX), f"draft name must end with {DRAFT_SUFFIX}: {path.name}")
    data = path.read_bytes()
    text = data.decode("utf-8")
    require(ARTICLE_START in text and ARTICLE_END in text, "draft lacks the article start/end markers")
    found = CODE_LINE.findall(text.split(ARTICLE_START, 1)[0])
    require(len(found) == 1 and CODE_RE.fullmatch(found[0]), "draft header needs one line '- รหัสบทความ: CODE'")
    return path.name[:-len(DRAFT_SUFFIX)], found[0], data


def article_name(code, args):
    """WCB_article_[CODE].md, or WCB_article_[CODE]-[LINE].md when the box belongs to a writing line (--line S2):
    several lines write the same article, so the line code keeps their files apart downstream."""
    line = getattr(args, "line", None)
    require(line is None or re.fullmatch(r"[A-Z][A-Z0-9]{0,7}", line),
            "--line must look like S2: a capital letter, then up to 7 capital letters or digits")
    return f"WCB_article_{code}-{line}.md" if line else f"WCB_article_{code}.md"


def cmd_polish_open(args):
    article, code, data = arrived_draft(args)
    return {"status": "ready", "article": article, "code": code,
            "draft": write(Path(args.read_dir) / (article + DRAFT_SUFFIX), data), "draft_sha256": sha256(data),
            "article_name": article_name(code, args)}


def cmd_polish_send(args):
    _, code, _ = arrived_draft(args)
    data = outside(args.article, args).read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]  # no BOM: 04 and readers expect the YAML front matter at byte 0
    text = data.decode("utf-8")
    require(text.startswith("---"), "the final article must start with its YAML front matter (---)")
    require(ARTICLE_START not in text and ARTICLE_END not in text and "หมายเหตุถึงบรรณาธิการ" not in text,
            "the final article still holds draft markers or notes; send the clean polished copy")
    return {"status": "sent", "code": code,
            "sent": [write(out_port(args, "article") / article_name(code, args), data)]}


# --- command line -----------------------------------------------------------------------------
COMMANDS = {("plan", "probe"): cmd_plan_probe, ("plan", "send"): cmd_plan_send,
            ("write", "open"): cmd_write_open, ("write", "send"): cmd_write_send,
            ("polish", "open"): cmd_polish_open, ("polish", "send"): cmd_polish_send}


class Parser(argparse.ArgumentParser):
    """Argument mistakes become a JSON error (exit 2) like every other failure."""

    def error(self, message):
        raise BoxError(f"bad command: {message}")


def parser():
    top = Parser(description=__doc__.split("\n", 1)[0])
    top.add_argument("--in", dest="input", default=None, help="folder of the input ports (default in/)")
    top.add_argument("--out", default="out", help="folder of the output ports (default out/)")
    top.add_argument("--read-dir", default="อ่าน", help="where reading copies are written (default อ่าน)")
    for key, name in PORTS.items():
        top.add_argument(f"--{key}-port", default=name, help=f"port name (default {name})")
    top.add_argument("station", choices=["plan", "write", "polish"])
    top.add_argument("action", choices=["probe", "open", "send"])
    top.add_argument("--order", help="03-1 send: the finished writing order (outside in/ and out/)")
    top.add_argument("--draft", help="03-2 send: the finished draft (outside in/ and out/)")
    top.add_argument("--article", help="03-3 send: the clean polished article (outside in/ and out/)")
    top.add_argument("--line", help="03-3: writing line code such as S2; the article is then named WCB_article_[CODE]-S2.md")
    return top



# --------------------------------------------------------------------------- read receipt (ANVIL)
# ANVIL asks every job for a read receipt: three lines of AGENTS.md copied exactly and the list of
# headings. Agents kept copying a neighbouring line (12 Nov 2026) and the finished job was thrown away,
# so this command writes the receipt from the job's own _prompt.txt, where AGENTS.md is numbered.

RECEIPT_NAME = "_ยืนยันการอ่าน.json"
PROMPT_NAME = "_prompt.txt"


def read_receipt(job):
    """Build the read receipt for the job folder `job` from its _prompt.txt. Returns (file name, receipt)."""
    import re
    path = job / PROMPT_NAME
    if not path.is_file():
        raise ValueError(f"{PROMPT_NAME} not found in {job}: run this from the job folder, or write the receipt by hand")
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    start = re.search(r"^===== AGENTS\.md เริ่ม =====\n", text, re.M)
    end = start and re.search(r"^===== AGENTS\.md จบ \(บรรทัด (\d+) จาก (\d+)\) =====$", text[start.end():], re.M)
    if not start or not end:
        raise ValueError(f"{PROMPT_NAME} has no numbered AGENTS.md block: write the receipt by hand")
    body = text[start.end():start.end() + end.start()]
    lines = []
    for number, raw in enumerate(body[:-1].split("\n") if body.endswith("\n") else body.split("\n"), 1):
        match = re.match(r" *(\d+) \| ?", raw)
        if not match or int(match.group(1)) != number:
            raise ValueError(f"AGENTS.md line {number} in {PROMPT_NAME} is not numbered as expected: write the receipt by hand")
        lines.append(raw[match.end():])
    if len(lines) != int(end.group(1)):
        raise ValueError(f"{PROMPT_NAME} says AGENTS.md has {end.group(1)} lines but {len(lines)} were found")
    task = text[start.end() + end.end():]
    wanted = re.search(r"คัดลอกข้อความของบรรทัด ([\d, ]+) ของ AGENTS\.md", task)
    if not wanted:
        raise ValueError("this job does not ask for a read receipt (no line numbers in the task text)")
    numbers = [int(n) for n in re.findall(r"\d+", wanted.group(1))]
    if not numbers or any(n < 1 or n > len(lines) for n in numbers):
        raise ValueError(f"the task asks for lines {numbers} but AGENTS.md has {len(lines)} lines")
    headings, fence = [], False
    for line in lines:  # same rule as ANVIL: lines starting with #, not inside a ``` block
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#{1,6}\s+\S", line):
            headings.append(re.sub(r"^#+\s*", "", line).strip())
    named = re.search(r"ให้เขียนไฟล์ (\S+) ไว้ที่โฟลเดอร์งาน", task)
    name = named.group(1) if named and "/" not in named.group(1) and "\\" not in named.group(1) else RECEIPT_NAME
    return name, {"บรรทัด": {str(n): lines[n - 1] for n in numbers}, "หัวข้อ": headings}


def receipt_main(argv):
    """`box.py receipt [--job FOLDER]`: write the read receipt next to ports.json. Exit 0 written · 2 error."""
    import json as _json
    from pathlib import Path as _Path
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if argv and argv[0] == "--job" and len(argv) == 2:
            job = _Path(argv[1])
        elif not argv:
            job = _Path.cwd() if (_Path.cwd() / PROMPT_NAME).is_file() else _Path(__file__).resolve().parent.parent
        else:
            raise ValueError("bad command: use `receipt` or `receipt --job FOLDER`")
        name, receipt = read_receipt(job)
        (job / name).write_text(_json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
        result, code = {"status": "written", "file": name, "lines": [int(n) for n in receipt["บรรทัด"]],
                        "headings": len(receipt["หัวข้อ"])}, 0
    except (OSError, ValueError) as error:
        result, code = {"status": "error", "error": str(error)}, 2
    print(_json.dumps(result, ensure_ascii=False, indent=1))
    return code

# --------------------------------------------------------------------------- hold port (ANVIL)
# What arrived cannot be worked on: `box.py hold --reason "..."` writes one short note into the hold
# port (พักงาน), which the flow wires to the black store of the group. It is the only problem note
# allowed in out/. A box without that port gets an error and reports in its reply text instead.

HOLD_PORT = "พักงาน"


def hold_note(job, reason, now=None):
    """Write the hold note for job folder `job`. Returns (note path relative to the job folder, files this
    job already put into its other output ports)."""
    import datetime
    import hashlib
    import json as _json
    import re
    reason = " ".join(str(reason).split())
    if not reason:
        raise ValueError("--reason is empty: say in one or two sentences what is missing or wrong")
    if len(reason) > 2000:
        raise ValueError("--reason is longer than 2,000 characters: keep it short")
    ports = job / "ports.json"
    if not ports.is_file():
        raise ValueError(f"ports.json not found in {job}: hold only works in an ANVIL job folder; report in your reply instead")
    try:
        outputs = _json.loads(ports.read_text(encoding="utf-8-sig")).get("outputs") or {}
    except (ValueError, AttributeError):
        raise ValueError("ports.json is not readable; report in your reply instead") from None
    if not isinstance(outputs, dict) or not isinstance(outputs.get(HOLD_PORT), str) or not outputs[HOLD_PORT].strip():
        raise ValueError(f"this box has no output port named {HOLD_PORT}: do not write any file, report in your reply instead")
    root = job.resolve()
    folder = lambda value: (root / str(value).replace("\\", "/")).resolve()  # noqa: E731
    target = folder(outputs[HOLD_PORT])
    others = {name: folder(value) for name, value in outputs.items() if name != HOLD_PORT and isinstance(value, str)}
    if (root / "out") not in target.parents or target in others.values():
        raise ValueError(f"port {HOLD_PORT} does not point to its own folder inside out/: report in your reply instead")
    sent = sorted(path.relative_to(root).as_posix() for where in others.values() if where.is_dir() and root in where.parents
                  for path in where.rglob("*") if path.is_file())
    box = ""
    prompt = job / "_prompt.txt"
    if prompt.is_file():
        with prompt.open(encoding="utf-8", errors="replace") as handle:
            found = re.match(r'คุณคือกล่อง "([^"\n]+)"', handle.readline())
        box = found.group(1) if found else ""
    arrived = []
    inputs = root / "in"
    if inputs.is_dir():
        for path in sorted(p for p in inputs.rglob("*") if p.is_file()):
            data = path.read_bytes()
            arrived.append(f"- `{path.relative_to(root).as_posix()}` · {len(data):,} bytes · sha256 {hashlib.sha256(data).hexdigest()[:16]}")
    now = now or datetime.datetime.now()
    label = re.sub(r'[\\/:*?"<>|\s]+', " ", box).strip()[:60]
    name = f"พักงาน_{label + '_' if label else ''}{now.strftime('%Y%m%d-%H%M%S')}.md"
    if (target / name).exists():
        raise ValueError(f"a hold note was already written in this second ({name}): one note per job is enough")
    lines = ["# พักงาน", "", f"- กล่อง: {box or 'ไม่ทราบชื่อ'}", f"- เวลา: {now.strftime('%Y-%m-%d %H:%M:%S')}",
             f"- เหตุผล: {reason}", "", "## ของที่เข้ามา", "", *(arrived or ["- ไม่มีไฟล์"]), "",
             "## ส่งออกไปแล้วในรอบนี้", "", *([f"- `{item}`" for item in sent] or ["- ไม่มี"]), ""]
    target.mkdir(parents=True, exist_ok=True)
    (target / name).write_text("\n".join(lines), encoding="utf-8")
    return (target / name).relative_to(root).as_posix(), sent


def hold_main(argv):
    """`box.py hold --reason TEXT [--job FOLDER]`. Exit 0 held · 2 error (nothing written)."""
    import json as _json
    from pathlib import Path as _Path
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    usage = 'bad command: use `hold --reason "what is missing or wrong"`'
    try:
        options = {}
        rest = list(argv)
        while rest:
            key = rest.pop(0)
            if key not in ("--reason", "--job") or key in options or not rest:
                raise ValueError(usage)
            options[key] = rest.pop(0)
        if "--reason" not in options:
            raise ValueError(usage)
        if "--job" in options:
            job = _Path(options["--job"])
        else:
            job = _Path.cwd() if (_Path.cwd() / "ports.json").is_file() else _Path(__file__).resolve().parent.parent
        note, sent = hold_note(job, options["--reason"])
        result, code = {"status": "held", "file": note, "port": HOLD_PORT, "already_sent": sent}, 0
    except (OSError, ValueError) as error:
        result, code = {"status": "error", "error": str(error)}, 2
    print(_json.dumps(result, ensure_ascii=False, indent=1))
    return code


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["receipt"]:
        return receipt_main(argv[1:])
    if argv[:1] == ["hold"]:
        return hold_main(argv[1:])
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        args = parser().parse_args(argv)
        if args.input is None:
            args.input = "in" if Path("in").is_dir() or not Path("input").is_dir() else "input"
        command = COMMANDS.get((args.station, args.action))
        require(command is not None, f"unknown command: {args.station} {args.action}")
        needed = {"plan send": "order", "write send": "draft", "polish send": "article"}.get(f"{args.station} {args.action}")
        require(needed is None or getattr(args, needed), f"--{needed} is required")
        result, code = command(args), 0
    except Waiting as wait:
        result, code = {"status": "waiting", "message": str(wait)}, 3
    except (BoxError, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        result, code = {"status": "error", "error": str(error)}, 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
