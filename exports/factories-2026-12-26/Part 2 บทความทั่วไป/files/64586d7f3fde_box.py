"""Box mode for stations 05–08: run one station of a language lane alone as an ANVIL box (Agent + Python).

One piece of work = one article in one language lane. It travels as one folder (ANVIL sends a sub-folder
of out/<port>/ as one piece) whose files sit flat next to a manifest ชิ้นงาน.json made by 05 and carried
byte for byte to 08. Every station checks the files it got against the manifest, adds its own file and
sends the piece on under the same folder name <CODE>__<lane>:

  05    split open                      list the passed article a judge sent as one folder (article, Brief, images)
  05    split send --lane L --report R  one piece per passed article for each lane L (port named after the lane)
  06-1  assign open | send --assignment F       add ใบมอบหมาย.md                  (แพ็กสาย → ใบมอบหมาย)
  06-2  translate open | send --translation F   add WCB_article_<CODE>.<XX>.md    (ใบมอบหมาย → บทความแปล)
  07 บก imgbrief open | send --brief F          add บรีฟภาพ.md                     (บทความแปล → บรีฟภาพ)
  07 นัก images open | send --image F [--image F …]  add the WebP images in order  (บรีฟภาพ → ภาพและบทความ)
  08    assemble open | send --article F --yaml F    the final article + ข้อมูลภาพ.yaml (ภาพและบทความ → ผลงาน);
        send swaps the article's header for the 14-field web header (Brief + translation + image 1)
  06-1 · 06-2 · 07 sit in one lane group: their open and send need --lane <lane> and refuse other lanes' pieces.

  any   receipt                         write the read receipt from _prompt.txt
  any   hold --reason TEXT              one short note into the hold port พักงาน

Only this program writes into --out. Exit codes: 0 done · 2 error · 3 waiting (nothing was sent).
Python 3.8+, standard library only.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

MANIFEST = "ชิ้นงาน.json"
SCHEMA = "ชิ้นงาน/1"
REPORT = "ผลจำแนกงาน.md"
ASSIGNMENT = "ใบมอบหมาย.md"
IMAGE_BRIEF = "บรีฟภาพ.md"
IMAGE_DATA = "ข้อมูลภาพ.yaml"
ARTICLE_RE = re.compile(r"WCB_article_([A-Z][A-Z0-9-]*)\.md")
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".avif",
             ".tif", ".tiff", ".heic", ".heif", ".ico"}  # the judge helper's list (04 review_tools.IMAGE_EXT)
BUNDLE_PORT = "ชุดบทความ"

# lane (= output port name of 05 and the piece folder suffix) → (language · area, file code of the translator)
# copied from the registry in 05 AGENTS.md / central AGENTS.md on 13 Nov 2026; change all three together
LANES = {
    "ไทย": ("ไทย · ไทย", "TH"), "เกาหลี": ("เกาหลี · เกาหลีใต้", "KR"), "จีนตัวย่อ": ("จีนตัวย่อ · จีน", "CN"),
    "ญี่ปุ่น": ("ญี่ปุ่น · ญี่ปุ่น", "JP"), "ตุรกี": ("ตุรกี · Türkiye", "TR"), "เบงกาลี": ("เบงกาลี · บังกลาเทศ", "BD"),
    "โปรตุเกสบราซิล": ("โปรตุเกสบราซิล · บราซิล", "BR"), "ฟิลิปิโน": ("ฟิลิปิโน / ตากาล็อก · ฟิลิปปินส์", "PH"),
    "มลายูมาเลเซีย": ("มลายูมาเลเซีย · มาเลเซีย", "MY"), "รัสเซีย": ("รัสเซีย · รัสเซีย", "RU"),
    "สเปนโคลอมเบีย": ("สเปนโคลอมเบีย · โคลอมเบีย", "CO"), "สเปนเม็กซิโก": ("สเปนเม็กซิโก · เม็กซิโก", "MX"),
    "ฮินดี": ("ฮินดี · อินเดีย", "IN"), "อาหรับอียิปต์": ("อาหรับอียิปต์ · อียิปต์", "EG"),
    "อูรดู": ("อูรดู · ปากีสถาน", "PK"), "อินโดนีเซีย": ("อินโดนีเซีย · อินโดนีเซีย", "ID"),
    "สวาฮีลี": ("สวาฮีลี · เคนยา", "KE"), "อาหรับซาอุดี": ("อาหรับซาอุดี · ซาอุดีอาระเบีย", "SA"),
    "อังกฤษไนจีเรีย": ("อังกฤษไนจีเรีย · ไนจีเรีย", "NG"), "อาหรับยูเออี": ("อาหรับยูเออี · สหรัฐอาหรับเอมิเรตส์", "AE"),
    "อังกฤษสหรัฐฯ": ("อังกฤษสหรัฐฯ · สหรัฐอเมริกา", "US"), "อังกฤษแอฟริกาใต้": ("อังกฤษแอฟริกาใต้ · แอฟริกาใต้", "ZA"),
    "สเปนริโอปลาตาอาร์เจนตินา": ("สเปนริโอปลาตาอาร์เจนตินา · อาร์เจนตินา", "AR"),
    "อัมฮาริก": ("อัมฮาริก · เอธิโอเปีย", "ET"),
}

# lane → (registered translator, target language / variant, area): the 06-1 translator register, moved here
# from 06-1 AGENTS.md on 26 Nov 2026 (owner) so each 06-1 box gets only its own row through `assign open`
TRANSLATORS = {
    "จีนตัวย่อ": ("นักแปลภาษาจีนตัวย่อ", "จีนตัวย่อ", "จีน"),
    "เบงกาลี": ("นักแปลภาษาเบงกาลี", "เบงกาลี", "บังกลาเทศ"),
    "ญี่ปุ่น": ("นักแปลภาษาญี่ปุ่น", "ญี่ปุ่น", "ญี่ปุ่น"),
    "สวาฮีลี": ("นักแปลภาษาสวาฮีลี", "สวาฮีลี", "เคนยา"),
    "ตุรกี": ("นักแปลภาษาตุรกี", "ตุรกี", "Türkiye"),
    "ฮินดี": ("นักแปลภาษาฮินดี", "ฮินดี", "อินเดีย"),
    "มลายูมาเลเซีย": ("นักแปลภาษามลายูมาเลเซีย", "มลายูมาเลเซีย", "มาเลเซีย"),
    "อาหรับยูเออี": ("นักแปลภาษาอาหรับยูเออี", "อาหรับแบบยูเออี", "สหรัฐอาหรับเอมิเรตส์"),
    "รัสเซีย": ("นักแปลภาษารัสเซีย", "รัสเซีย", "รัสเซีย"),
    "อังกฤษไนจีเรีย": ("นักแปลภาษาอังกฤษไนจีเรีย", "อังกฤษแบบไนจีเรีย", "ไนจีเรีย"),
    "ฟิลิปิโน": ("นักแปลภาษาฟิลิปิโนตากาล็อก", "ฟิลิปิโน/ตากาล็อก", "ฟิลิปปินส์"),
    "อาหรับอียิปต์": ("นักแปลภาษาอาหรับอียิปต์", "อาหรับแบบอียิปต์", "อียิปต์"),
    "สเปนโคลอมเบีย": ("นักแปลภาษาสเปนโคลอมเบีย", "สเปนแบบโคลอมเบีย", "โคลอมเบีย"),
    "สเปนเม็กซิโก": ("นักแปลภาษาสเปนเม็กซิโก", "สเปนแบบเม็กซิโก", "เม็กซิโก"),
    "โปรตุเกสบราซิล": ("นักแปลภาษาโปรตุเกสบราซิล", "โปรตุเกสแบบบราซิล", "บราซิล"),
    "อินโดนีเซีย": ("นักแปลภาษาอินโดนีเซีย", "อินโดนีเซีย", "อินโดนีเซีย"),
    "อัมฮาริก": ("นักแปลภาษาอัมฮาริก", "อัมฮาริก", "เอธิโอเปีย"),
    "อูรดู": ("นักแปลภาษาอูรดู", "อูรดู", "ปากีสถาน"),
    "อังกฤษแอฟริกาใต้": ("นักแปลภาษาอังกฤษแอฟริกาใต้", "อังกฤษแบบแอฟริกาใต้", "แอฟริกาใต้"),
    "อาหรับซาอุดี": ("นักแปลภาษาอาหรับซาอุดี", "อาหรับแบบซาอุดี", "ซาอุดีอาระเบีย"),
    "สเปนริโอปลาตาอาร์เจนตินา": ("นักแปลภาษาสเปนริโอปลาตาอาร์เจนตินา", "สเปนแบบริโอปลาตา (อาร์เจนตินา)", "อาร์เจนตินา"),
    "เกาหลี": ("นักแปลภาษาเกาหลี", "เกาหลี", "เกาหลีใต้"),
    "ไทย": ("นักแปลภาษาไทย", "ไทย", "ไทย"),
    "อังกฤษสหรัฐฯ": ("นักแปลสหรัฐ", "อังกฤษแบบสหรัฐฯ", "สหรัฐอเมริกา"),
}

# what each station needs in the piece it gets, what it sends on, and its default ports
STATIONS = {
    "assign": {"in": "แพ็กสาย", "out": "ใบมอบหมาย", "need": ("source", "brief", "originals"),
               "carry": ("source", "brief", "originals")},
    "translate": {"in": "ใบมอบหมาย", "out": "บทความแปล", "need": ("source", "brief", "originals", "assignment"),
                  "carry": ("brief", "originals")},
    "imgbrief": {"in": "บทความแปล", "out": "บรีฟภาพ", "need": ("brief", "originals", "translation"),
                 "carry": ("brief", "originals", "translation")},
    "images": {"in": "บรีฟภาพ", "out": "ภาพและบทความ", "need": ("brief", "originals", "translation", "image_brief"),
               "carry": ("brief", "translation", "image_brief")},
    "assemble": {"in": "ภาพและบทความ", "out": "ผลงาน", "need": ("brief", "translation", "image_brief", "webp"),
                 "carry": ("webp",)},
}
OPTIONAL = {"report"}  # may ride along without being needed (05's report reaches 06-1)
# The Brief rides on to 08 as context for cover_caption; the original pictures stop at 07 นักทำรูป, which uses
# them as references, so 08 sees only the finished WebP images.
# Boxes that sit inside one lane group: they must be told their lane (--lane) and refuse pieces of another lane.
# 08 is one box for every lane, so it takes --lane only as an optional check.
LANE_BOUND = {"assign", "translate", "imgbrief", "images"}


class BoxError(Exception):
    pass


class Waiting(Exception):
    pass


def require(condition, message):
    if not condition:
        raise BoxError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def is_signal(path):
    """Gate and worker side files, not work: `_data-N.json` = {"n": 0} for a port fired without a file, and
    {"folder": name} / {"values": …} that ANVIL writes next to a piece sent as a folder."""
    if not path.name.startswith("_data") or path.suffix.lower() != ".json" or path.stat().st_size > 4096:
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(data, dict) and bool(data) and set(data) <= {"n", "folder", "values"}


def files_under(root):
    root = Path(root)
    if not root.is_dir():
        return []
    # `<file>.values.json` is the values ANVIL keeps beside a piece; sent on to another factory it arrives as a
    # file of its own (25 Nov 2026: RSI002 held at 05 on "WCB_article_RSI002.md.values.json"), never work
    return [p for p in sorted(root.rglob("*"))
            if p.is_file() and not p.name.startswith(".") and not p.name.endswith(".values.json") and not is_signal(p)]


def input_root(args, port):
    """The worker makes in/<port>/ for every input port of the box, so a missing folder means a wrong port name
    or a wrong working folder: nothing will ever arrive there, which is an error, not waiting. Files lying on
    another port are refused too."""
    base = Path(args.input)
    require(base.is_dir(), f"no input folder {base.as_posix()}/: run box.py from the job folder")
    root = base / port
    ports = sorted(p.name for p in base.iterdir() if p.is_dir())
    require(root.is_dir(), f"this box has no input port {port} (ports here: {', '.join(ports) or 'none'}); "
            "use --in-port with the port name on the box")
    others = sorted({p.relative_to(base).parts[0] for p in files_under(base)} - {port})
    require(not others, f"files arrived on other ports: {', '.join(others)}")
    return root


def text_of(path, what):
    try:
        text = Path(path).read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BoxError(f"{what} is not UTF-8 text: {Path(path).name}") from None
    require(text.strip(), f"{what} is empty: {Path(path).name}")
    return text.replace("\r\n", "\n")


def heading_lines(lines):
    """[(line index, 1 or 2)] of the H1 and H2 lines, outside ``` fences and outside a leading --- front matter."""
    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                start = i + 1
                break
    found = []
    fence = False
    for i in range(start, len(lines)):
        line = lines[i]
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#\s+\S", line):
            found.append((i, 1))
        elif not fence and re.match(r"##\s+\S", line):
            found.append((i, 2))
    return found


def headings(text):
    """(H1 count, H2 count) outside ``` fences and outside a leading --- front matter block."""
    levels = [level for _, level in heading_lines(text.split("\n"))]
    return levels.count(1), levels.count(2)


REFERENCES_H2 = "แหล่งอ้างอิง"  # the closing H2 of team 03's articles (03-3 AGENTS.md): it gets no image (owner, 13 Nov 2026)
FAQ_H2 = "คำถามที่พบบ่อย"  # team 03's FAQ H2, e.g. "## 8. คำถามที่พบบ่อยเกี่ยวกับ MACD (FAQ)": no image (owner, 23 Nov 2026)
HIGHLIGHT_H2 = "Highlight"  # line 1's "## Highlight บทคัดย่อ" right under the opening: no image (owner, 25 Nov 2026)
H2_NUMBER = re.compile(r"^\d+(?:\.\d+)*\.?\s+")  # the "8. " in front of a numbered H2


def no_image_h2(text):
    """Numbers (1-based, counting H2 only) of the H2 headings that get no image: the references heading, the
    FAQ heading and the Highlight heading, found in the Thai source by 05. The translation keeps the H2 order, so the numbers hold after it
    is renamed."""
    lines = text.split("\n")
    h2 = [lines[i] for i, level in heading_lines(lines) if level == 2]
    titles = [H2_NUMBER.sub("", re.sub(r"^##\s+", "", line).strip()) for line in h2]
    return [n for n, title in enumerate(titles, 1) if title == REFERENCES_H2 or title.startswith((FAQ_H2, HIGHLIGHT_H2))]


def given(path, args, suffixes, what):
    """A file the agent made, outside in/ and out/, with one of the allowed suffixes."""
    require(path, f"--{what} is required")
    path = Path(path).resolve()
    for folder in (args.input, args.out):
        folder = Path(folder).resolve()
        require(folder != path and folder not in path.parents, f"{path.name}: keep working files outside {folder.name}/")
    require(path.is_file(), f"file not found: {path}")
    require(path.suffix.lower() in suffixes, f"{path.name}: expected a {' or '.join(suffixes)} file")
    return path


def out_port_dir(args, port):
    """The worker makes one folder per output port; a missing one means the box has no such port."""
    folder = Path(args.out) / port
    require(folder.is_dir(), f"this box has no output port {port} (no folder {folder.as_posix()})")
    return folder


def send_piece(folder, files):
    """files = [(name, source path or bytes)] written flat into the new piece folder. Refuses to send twice."""
    require(not folder.exists(), f"piece {folder.name} was already sent in this job")
    names = [name for name, _ in files]
    require(len(set(n.casefold() for n in names)) == len(names), "two files of the piece share one name")
    folder.mkdir(parents=True)
    sent = []
    for name, source in files:
        if isinstance(source, bytes):
            (folder / name).write_bytes(source)
        else:
            shutil.copyfile(source, folder / name)
        sent.append((folder / name).as_posix())
    return sent


# --- the manifest ---------------------------------------------------------------------------------
def translation_name(manifest):
    return f"WCB_article_{manifest['รหัสบทความ']}.{manifest['รหัสไฟล์']}.md"


def webp_name(manifest, number):
    return f"WCB_article_{manifest['รหัสบทความ']}.{manifest['รหัสไฟล์']}-ภาพ-{number:02d}.webp"


def kinds(manifest, names):
    """name → kind for every file a piece may hold, from the manifest (and the names derived from it)."""
    known = {MANIFEST: "manifest", manifest["ต้นฉบับ"]: "source", manifest["Brief"]: "brief", REPORT: "report",
             ASSIGNMENT: "assignment", translation_name(manifest): "translation", IMAGE_BRIEF: "image_brief",
             IMAGE_DATA: "image_data"}
    for name in manifest["รูปเดิม"]:
        known[name] = "originals"
    stem = f"WCB_article_{manifest['รหัสบทความ']}.{manifest['รหัสไฟล์']}-ภาพ-"
    webp = re.compile(re.escape(stem) + r"\d{2,3}\.webp")
    return {name: known.get(name) or ("webp" if webp.fullmatch(name) else None) for name in names}


def load_manifest(path):
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise BoxError(f"{MANIFEST} is not readable JSON") from None
    keys = {"schema", "ชิ้นงาน", "รหัสบทความ", "สาย", "ภาษา", "รหัสไฟล์", "ต้นฉบับ", "Brief", "รูปเดิม", "sha256"}
    require(isinstance(manifest, dict), f"{MANIFEST} is not a JSON object")
    require(keys <= set(manifest), f"{MANIFEST} misses {', '.join(sorted(keys - set(manifest)))}")
    require(manifest["schema"] == SCHEMA, f"{MANIFEST}: unknown schema {manifest['schema']!r}")
    lane = manifest["สาย"]
    require(lane in LANES and LANES[lane][1] == manifest["รหัสไฟล์"], f"{MANIFEST}: lane {lane!r} is not in the registry")
    require(manifest["ชิ้นงาน"] == f"{manifest['รหัสบทความ']}__{lane}", f"{MANIFEST}: piece name does not match code and lane")
    require(isinstance(manifest["รูปเดิม"], list) and isinstance(manifest["sha256"], dict), f"{MANIFEST}: bad รูปเดิม or sha256")
    skip = manifest.get(NO_IMAGE_KEY)
    require(isinstance(skip, list) and all(isinstance(n, int) and not isinstance(n, bool) and n >= 1 for n in skip),
            f"{MANIFEST}: {NO_IMAGE_KEY} must be a list of H2 numbers")
    return manifest


NO_IMAGE_KEY = "H2ไม่ทำภาพ"


def image_h2(lines, manifest):
    """Line indexes of the H1 and of the H2 headings that get an image, in order."""
    found = heading_lines(lines)
    h1 = [i for i, level in found if level == 1]
    h2 = [i for i, level in found if level == 2]
    skip = set(manifest[NO_IMAGE_KEY])
    require(not skip or max(skip) <= len(h2), f"the article has {len(h2)} H2 but {MANIFEST} skips H2 number {max(skip or [0])}")
    return h1, [i for n, i in enumerate(h2, 1) if n not in skip]


def read_piece(args, station):
    """The one piece that arrived on the station's input port: (manifest, {kind: [paths]})."""
    spec = STATIONS[station]
    port = args.in_port or spec["in"]
    if station in LANE_BOUND:
        require(args.lane, f"--lane is required: the lane of this {station} box, e.g. --lane อังกฤษสหรัฐฯ")
    if args.lane:
        require(len(args.lane) == 1, "give --lane once")
        require(args.lane[0] in LANES, f"lane {args.lane[0]!r} is not in the registry: copy the lane name exactly")
    root = input_root(args, port)
    found = files_under(root)
    if not found:  # one source upstream fired without a file: nothing is lost
        raise Waiting(f"waiting for a piece on port {port}")
    nested = [p.relative_to(root).as_posix() for p in found if p.parent != root]
    require(not nested, f"port {port} must hold one piece with its files side by side; found {', '.join(nested[:5])}"
            " (several pieces in one job, or a sub-folder)")
    by_name = {p.name: p for p in found}
    require(MANIFEST in by_name, f"no {MANIFEST} on port {port}: this piece did not come from 05")
    manifest = load_manifest(by_name[MANIFEST])
    require(not args.lane or manifest["สาย"] == args.lane[0],
            f"piece {manifest['ชิ้นงาน']} belongs to lane {manifest['สาย']}, this box works lane {args.lane and args.lane[0]}:"
            " pieces never cross lanes")
    kind = kinds(manifest, by_name)
    unknown = sorted(n for n, k in kind.items() if k is None)
    require(not unknown, f"files that do not belong to piece {manifest['ชิ้นงาน']}: {', '.join(unknown)}")
    grouped = {}
    for name, k in kind.items():
        grouped.setdefault(k, []).append(by_name[name])
    for name, digest in manifest["sha256"].items():  # files 05 copied must still be byte for byte the same
        if name in by_name:
            require(sha256(by_name[name].read_bytes()) == digest, f"{name} changed since 05 (SHA-256 differs)")
    allowed = set(spec["need"]) | OPTIONAL | {"manifest"}
    extra = sorted(k for k in grouped if k not in allowed)
    require(not extra, f"station {station} did not expect {', '.join(extra)} in the piece")
    for k in spec["need"]:
        if k == "originals":
            missing = sorted(set(manifest["รูปเดิม"]) - set(by_name))
            require(not missing, f"original images missing: {', '.join(missing)}")
        else:
            require(grouped.get(k), f"piece {manifest['ชิ้นงาน']} has no {k} file")
    return manifest, grouped


def forward(grouped, station):
    """(name, path) of the manifest and every kind the station carries on."""
    files = [(MANIFEST, grouped["manifest"][0])]
    for k in STATIONS[station]["carry"]:
        files += [(p.name, p) for p in sorted(grouped.get(k, []), key=lambda p: p.name)]
    return files


def finish(args, station, manifest, files):
    port = args.out_port or STATIONS[station]["out"]
    folder = out_port_dir(args, port) / manifest["ชิ้นงาน"]
    return {"status": "sent", "piece": manifest["ชิ้นงาน"], "port": port, "sent": send_piece(folder, files)}


# --- 05 split -------------------------------------------------------------------------------------
def bundle(args):
    """What a judge sent on its port ผ่าน: one passed article as one folder, laid flat by the worker in
    in/ชุดบทความ/ (WCB_article_<CODE>.md + Brief + images; the worker's _data-1.json is skipped). One job =
    one article: it never waits for the other writing lines (owner, 13 Nov 2026). Files are told apart by
    name: the article by WCB_article_<CODE>.md, images by extension, the one file left is the Brief. Should
    the worker hand over several pieces at once (one sub-folder each), they are read together only when they
    are style lines of the same story (one Brief: copies of it and of the images are dropped by SHA-256);
    pieces of different stories bring different Briefs and end in an error, to be held."""
    port = args.in_port or BUNDLE_PORT
    root = input_root(args, port)
    found = files_under(root)
    # a judge sends a passed article once: an empty port will never fill up in this job
    require(found, f"nothing arrived on port {port}: no passed article from 04")
    articles, rest, pictures = {}, [], []
    for path in found:
        if ARTICLE_RE.fullmatch(path.name):
            digest = sha256(path.read_bytes())
            code = ARTICLE_RE.fullmatch(path.name).group(1)
            require(code not in articles or articles[code][1] == digest, f"two different files named {path.name}")
            articles.setdefault(code, (path, digest))
        elif path.name.startswith("WCB_article_"):
            require(False, f"a file is named like an article but is not WCB_article_<CODE>.md: {path.name}")
        elif path.suffix.lower() in IMAGE_EXT:
            pictures.append(path)
        else:
            rest.append(path)
    require(articles, f"no WCB_article_<CODE>.md arrived on port {port}")
    briefs = {}
    for path in rest:
        briefs.setdefault(sha256(path.read_bytes()), path)
    require(briefs, f"the passed article arrived without a Brief on port {port}")
    pieces = sorted({path.relative_to(root).parts[0] for path in found if len(path.relative_to(root).parts) > 1})
    require(len(briefs) == 1, ("more than one Brief arrived (or Briefs that differ): " if not pieces else
                               f"{len(pieces)} pieces of different stories arrived in one job ({', '.join(pieces)}); hold the job: ")
            + ", ".join(sorted(p.name for p in briefs.values())))
    brief = next(iter(briefs.values()))
    images = {}
    for path in pictures:
        digest = sha256(path.read_bytes())
        if path.name in images:
            require(images[path.name][1] == digest, f"two different images named {path.name}")
            continue
        images[path.name] = (path, digest)
    reserved = {MANIFEST, REPORT, ASSIGNMENT, IMAGE_BRIEF, IMAGE_DATA}
    names = [brief.name, *images]
    clash = sorted(set(names) & reserved)
    require(not clash, f"arrived files use names this lane keeps for itself: {', '.join(clash)}")
    require(brief.name not in images, f"the Brief and an image share the name {brief.name}")
    require(not any(ARTICLE_RE.fullmatch(n) or n.startswith("WCB_article_") for n in names),
            "a Brief or image is named like an article (WCB_article_…)")
    return articles, brief, images


def lanes_on_box(args):
    out = Path(args.out)
    return sorted(p.name for p in out.iterdir() if p.is_dir() and p.name in LANES) if out.is_dir() else []


def cmd_split_open(args):
    articles, brief, images = bundle(args)
    return {"status": "ready", "articles": {code: p.as_posix() for code, (p, _) in sorted(articles.items())},
            "brief": brief.as_posix(), "images": sorted(images),
            "lanes_on_this_box": lanes_on_box(args),
            "registry": {lane: info[0] for lane, info in LANES.items()},
            "next": "read the Brief, pick its lanes from the registry, write the report, then "
                    "split send --lane <lane> [--lane …] --report <file>; a lane the Brief asks for that is "
                    "not on this box goes to hold"}


def cmd_split_send(args):
    require(args.lane, "--lane is required (one per lane the Brief asks for)")
    require(len(set(args.lane)) == len(args.lane), "a lane is given twice")
    report = given(args.report, args, (".md",), "report")
    text_of(report, "the report")
    articles, brief, images = bundle(args)
    for lane in args.lane:
        require(lane in LANES, f"lane {lane!r} is not in the registry")
        out_port_dir(args, lane)
        for code in articles:
            require(not (Path(args.out) / lane / f"{code}__{lane}").exists(), f"piece {code}__{lane} was already sent in this job")
    brief_sha = sha256(brief.read_bytes())
    sent = []
    for lane in args.lane:
        language, file_code = LANES[lane]
        for code, (article, digest) in sorted(articles.items()):
            piece = f"{code}__{lane}"
            shas = {article.name: digest, brief.name: brief_sha, **{name: d for name, (_, d) in images.items()}}
            manifest = {"schema": SCHEMA, "ชิ้นงาน": piece, "รหัสบทความ": code, "สาย": lane, "ภาษา": language,
                        "รหัสไฟล์": file_code, "ต้นฉบับ": article.name, "Brief": brief.name,
                        "รูปเดิม": sorted(images), "sha256": shas,
                        NO_IMAGE_KEY: no_image_h2(text_of(article, "the article"))}
            data = json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8")
            files = [(MANIFEST, data), (article.name, article), (brief.name, brief), (REPORT, report)]
            files += [(name, path) for name, (path, _) in sorted(images.items())]
            sent += send_piece(Path(args.out) / lane / piece, files)
    return {"status": "sent", "lanes": args.lane, "articles": sorted(articles), "sent": sent}


# --- 06-1 · 06-2 · 07 · 08 ------------------------------------------------------------------------
def image_count(text):
    """บรีฟภาพ.md: first line `จำนวนภาพที่ต้องทำ: N`, then `ภาพที่ 1 — …` … `ภาพที่ N — …` in order."""
    first = next(line for line in text.split("\n") if line.strip())
    match = re.fullmatch(r"\s*จำนวนภาพที่ต้องทำ:\s*(\d+)\s*", first)
    require(match, f"{IMAGE_BRIEF} must start with `จำนวนภาพที่ต้องทำ: N`")
    count = int(match.group(1))
    numbers = [int(n) for n in re.findall(r"^ภาพที่\s+(\d+)\s+—", text, re.M)]
    require(count >= 1 and numbers == list(range(1, count + 1)),
            f"{IMAGE_BRIEF} says {count} images but lists {numbers}: number them `ภาพที่ 1 — …` in order")
    return count


def cmd_open(args):
    manifest, grouped = read_piece(args, args.station)
    result = {"status": "ready", "piece": manifest["ชิ้นงาน"], "lane": manifest["สาย"], "language": manifest["ภาษา"],
              "article_code": manifest["รหัสบทความ"], "file_code": manifest["รหัสไฟล์"],
              "files": {k: [p.as_posix() for p in v] for k, v in sorted(grouped.items())}}
    if args.station == "assign" and manifest["สาย"] in TRANSLATORS:  # no row = no `translator`: 06-1 holds
        name, variant, area = TRANSLATORS[manifest["สาย"]]
        result["translator"] = {"name": name, "language_variant": variant, "area": area}
    if args.station == "translate":
        result["translation_name"] = translation_name(manifest)
    if args.station == "imgbrief":
        lines = text_of(grouped["translation"][0], "the translation").split("\n")
        h1, h2 = image_h2(lines, manifest)
        all_h2 = [i for i, level in heading_lines(lines) if level == 2]
        result["images_needed"] = len(h1) + len(h2)
        result["image_headings"] = [lines[i].strip() for i in h1 + h2]
        result["no_image_headings"] = [lines[i].strip() for i in all_h2 if i not in h2]
    if args.station in ("images", "assemble"):
        result["images_needed"] = image_count(text_of(grouped["image_brief"][0], IMAGE_BRIEF))
    return result


def cmd_assign_send(args):
    manifest, grouped = read_piece(args, "assign")
    assignment = given(args.assignment, args, (".md",), "assignment")
    require(manifest["ต้นฉบับ"] in text_of(assignment, "the assignment"),
            f"the assignment must name the source file {manifest['ต้นฉบับ']}")
    return finish(args, "assign", manifest, forward(grouped, "assign") + [(ASSIGNMENT, assignment)])


def cmd_translate_send(args):
    manifest, grouped = read_piece(args, "translate")
    translation = given(args.translation, args, (".md",), "translation")
    text = text_of(translation, "the translation")
    source = grouped["source"][0]
    require(translation.read_bytes() != source.read_bytes(), "the translation is the source file unchanged")
    want, got = headings(text_of(source, "the source")), headings(text)
    require(want == got, f"headings differ from the source: source H1/H2 = {want[0]}/{want[1]}, "
            f"translation = {got[0]}/{got[1]}")
    translated_header(text)  # 08 builds the web header from it: catch a lost header here, not after the images
    files = forward(grouped, "translate") + [(translation_name(manifest), translation)]
    return finish(args, "translate", manifest, files)


def cmd_imgbrief_send(args):
    manifest, grouped = read_piece(args, "imgbrief")
    brief = given(args.brief, args, (".md",), "brief")
    count = image_count(text_of(brief, IMAGE_BRIEF))
    lines = text_of(grouped["translation"][0], "the translation").split("\n")
    h1, h2 = image_h2(lines, manifest)
    require(len(h1) == 1, f"the translation must have one H1, it has {len(h1)}")
    skipped = [lines[i].strip() for i, level in heading_lines(lines) if level == 2 and i not in h2]
    require(count == 1 + len(h2), f"{IMAGE_BRIEF} asks for {count} images; the article needs H1 1 + H2 {len(h2)} = "
            f"{1 + len(h2)} (one image per H1 and per H2"
            + (f"; no image for the references, FAQ or Highlight heading {', '.join(skipped)})" if skipped else ")"))
    return finish(args, "imgbrief", manifest, forward(grouped, "imgbrief") + [(IMAGE_BRIEF, brief)])


def is_webp(path):
    with open(path, "rb") as handle:
        head = handle.read(12)
    return len(head) == 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP"


def cmd_images_send(args):
    manifest, grouped = read_piece(args, "images")
    require(args.image, "--image is required, once per image in the order of บรีฟภาพ.md")
    count = image_count(text_of(grouped["image_brief"][0], IMAGE_BRIEF))
    require(len(args.image) == count, f"{IMAGE_BRIEF} asks for {count} images, got {len(args.image)}")
    paths = [given(p, args, (".webp",), "image") for p in args.image]
    require(len(set(paths)) == len(paths), "the same image file is given twice")
    for path in paths:
        require(is_webp(path), f"{path.name} is not a WebP file")
    files = forward(grouped, "images") + [(webp_name(manifest, i), p) for i, p in enumerate(paths, 1)]
    return finish(args, "images", manifest, files)


MARKER = re.compile(r"<!-- IMAGE (\d+) -->")
YAML_KEYS = ("file", "position", "cover_alt", "cover_caption")
YAML_LINE = re.compile(r"(?P<indent> *)(?P<dash>- )?(?P<key>[a-z_]+): (?P<value>\".*\")[ \t]*")


def check_image_data(text, names):
    """ข้อมูลภาพ.yaml exactly in the station's template: `images:`, then per image, in order,
      - file: "…"
        position: "…"
        cover_alt: "…"
        cover_caption: "…"   (not for picture 1, the cover: the web header has no caption field)
    one line per key, every value one double-quoted string (read with JSON rules), no block scalars or comments."""
    lines = [(n, line) for n, line in enumerate(text.split("\n"), 1) if line.strip()]
    require(lines and lines[0][1].rstrip() == "images:", f"{IMAGE_DATA} must start with the line `images:`")
    entries = []
    dash_indent = 0
    for number, line in lines[1:]:
        match = YAML_LINE.fullmatch(line)
        require(match, f"{IMAGE_DATA} line {number}: write `key: \"text\"` on one line, as in the template: {line.strip()[:60]}")
        try:
            value = json.loads(match.group("value"))
        except ValueError:
            raise BoxError(f"{IMAGE_DATA} line {number}: the quoted text is not closed or has a bad escape") from None
        key = match.group("key")
        require(key in YAML_KEYS, f"{IMAGE_DATA} line {number}: unknown key {key}")
        indent = len(match.group("indent"))
        if match.group("dash"):
            require(key == "file", f"{IMAGE_DATA} line {number}: each image starts with `- file:`")
            if not entries:
                dash_indent = indent
            require(indent == dash_indent, f"{IMAGE_DATA} line {number}: `- file:` must be indented like the first one "
                    f"({dash_indent} spaces)")
            entries.append({})
        else:
            require(entries and indent == dash_indent + 2,
                    f"{IMAGE_DATA} line {number}: {key} must be indented {dash_indent + 2 if entries else 2} spaces, "
                    "under its `- file:`")
        require(entries, f"{IMAGE_DATA} line {number}: a key before the first `- file:`")
        require(key not in entries[-1], f"{IMAGE_DATA} line {number}: {key} given twice for one image")
        entries[-1][key] = value.strip()
    require(len(entries) == len(names), f"{IMAGE_DATA} has {len(entries)} entries for {len(names)} images")
    for at, (name, entry) in enumerate(zip(names, entries)):
        require(entry.get("file") == name,
                f"{IMAGE_DATA}: entries must follow the images in order; expected {name}, got {entry.get('file')!r}")
        # picture 1 is the cover: the web header has no caption field, so it takes none (owner 1 Dec 2026)
        needed = [key for key in YAML_KEYS if not (at == 0 and key == "cover_caption")]
        empty = [key for key in needed if not entry.get(key)]
        require(not empty, f"{IMAGE_DATA}: {name} needs {', '.join(empty)}")
        require(at == 0 or entry["cover_alt"] != entry.get("cover_caption"),  # picture 1's caption is never read
                f"{IMAGE_DATA}: {name} has the same text in cover_alt and cover_caption")
    return entries


def paragraphs(lines):
    """Lines with every run of blank lines folded to one blank line, and none at the ends: keeps where
    paragraphs break while letting 08 add blank lines around its markers."""
    folded = []
    for line in lines:
        if line.strip():
            folded.append(line)
        elif folded and folded[-1] != "":
            folded.append("")
    while folded and folded[-1] == "":
        folded.pop()
    return folded


def check_placement(lines, count, manifest):
    """IMAGE 1 right under the H1, IMAGE k (k ≥ 2) right before the (k−1)th H2 that gets an image (the references
    heading gets none): only blank lines may sit between a marker and its heading."""
    h1, h2 = image_h2(lines, manifest)
    require(len(h1) == 1, f"the article must have one H1, it has {len(h1)}")
    require(count == 1 + len(h2), f"{IMAGE_BRIEF} asks for {count} images but the article needs H1 1 + H2 {len(h2)}")
    marks = {int(MARKER.fullmatch(line.strip()).group(1)): i for i, line in enumerate(lines) if MARKER.fullmatch(line.strip())}

    def neighbour(start, step):
        i = start + step
        while 0 <= i < len(lines) and not lines[i].strip():
            i += step
        return i

    require(neighbour(marks[1], -1) == h1[0], "<!-- IMAGE 1 --> must come right under the H1")
    for k in range(2, count + 1):
        require(neighbour(marks[k], 1) == h2[k - 2],
                f"<!-- IMAGE {k} --> must come right before the H2 {lines[h2[k - 2]].strip()[:60]}")


def web_picture(entry):
    """`![cover_alt](file "cover_caption")`, the picture line the web import reads (wcb rules 1.7; web_check.py's
    PICTURE pattern): it uploads the named .webp and swaps in its URL. That pattern stops at the first `]` and allows
    no `"` inside the caption even when escaped, so those become look-alikes; line breaks become spaces."""
    def one_line(text):
        return " ".join(text.split())
    alt = one_line(entry["cover_alt"]).replace("\\", "/").replace("[", "(").replace("]", ")")  # `a\]` would escape
    caption = (one_line(entry["cover_caption"]).replace("\\", "/").replace('"', "”")
               .replace("[", "(").replace("]", ")"))  # no link-like text a looser importer could read (CC B3)
    return f'![{alt}]({entry["file"]} "{caption}")'


def place_pictures(lines, entries):
    """The checked markers made into what the web shows (owner 1 Dec 2026, after RSI010 went up with its cover only:
    the site drops `<!-- IMAGE n -->` comments): picture 1 is the cover in the header (the page shows it on top), so
    its marker line goes; marker k (k ≥ 2) becomes picture k's `![…](…)` line, with blank lines around it."""
    out = []  # (line, soft): a soft blank line is one this function adds where a marker sat
    for line in lines:
        match = MARKER.fullmatch(line.strip())
        if not match:
            out.append((line, False))
            continue
        k = int(match.group(1))
        if k == 1:
            out.append(("", True))
        else:
            out += [("", True), (web_picture(entries[k - 1]), False), ("", True)]
    folded, run = [], []
    for line, soft in out + [("end", False)]:
        if not line.strip():
            run.append((line, soft))
            continue
        # a run of blank lines touching a marker becomes one blank line; any other run (in a code block, say) is
        # kept as the agent wrote it
        folded += [""] if any(s for _, s in run) else [text for text, _ in run]
        run = []
        folded.append(line)
    return folded[:-1]


# --- 08 web header ----------------------------------------------------------------------------------
# The web wants 14 header fields (template บทความ.md from พี่หวาน, owner choice 18 Nov 2026: 08 builds it,
# no AI). The agent keeps the translation's own header (title, meta_description) untouched; send swaps it
# for the web header. Fields the Brief does not give (an old Angle Plan has no section ก) are left "" and
# reported in header_missing: the piece is still sent. A category/subcat/slug the web import would refuse
# (not in WEB_CATEGORIES, subcat of another category, slug = a category code) stops the send.
AUTHOR_SLUG = "worldclassbroker-team"  # owner 18 Nov 2026: one team name for every language
WEB_TZ = timezone(timedelta(hours=7))  # date/updated = the day 08 assembles, Thai time (owner 18 Nov 2026)
# lane → (country, language) as the web writes them (owner confirmed all 24 on 1 Dec 2026).
WEB_LOCALE = {
    "ไทย": ("thailand", "th"), "เกาหลี": ("south-korea", "ko"), "จีนตัวย่อ": ("china", "zh"),
    "ญี่ปุ่น": ("japan", "ja"), "ตุรกี": ("turkiye", "tr"), "เบงกาลี": ("bangladesh", "bn"),
    "โปรตุเกสบราซิล": ("brazil", "pt-BR"), "ฟิลิปิโน": ("philippines", "fil"),
    "มลายูมาเลเซีย": ("malaysia", "ms"), "รัสเซีย": ("russia", "ru"),
    "สเปนโคลอมเบีย": ("colombia", "es-CO"), "สเปนเม็กซิโก": ("mexico", "es-MX"),
    "ฮินดี": ("india", "hi"), "อาหรับอียิปต์": ("egypt", "ar-EG"),
    "อูรดู": ("pakistan", "ur"), "อินโดนีเซีย": ("indonesia", "id"),
    "สวาฮีลี": ("kenya", "sw"), "อาหรับซาอุดี": ("saudi-arabia", "ar-SA"),
    "อังกฤษไนจีเรีย": ("nigeria", "en-NG"), "อาหรับยูเออี": ("united-arab-emirates", "ar-AE"),
    "อังกฤษสหรัฐฯ": ("united-states", "en-US"), "อังกฤษแอฟริกาใต้": ("south-africa", "en-ZA"),
    "สเปนริโอปลาตาอาร์เจนตินา": ("argentina", "es-AR"), "อัมฮาริก": ("ethiopia", "am"),
}
# Web categories (พี่หวาน, หมวดหมู่บทความ-WCB-ส่งโรงงาน.md, 18 Nov 2026): category -> its subcats.
# Same table as CATEGORIES in the 01 box.py (its test compares them).
WEB_CATEGORIES = {
    "basics": ("what-is-forex", "trading-terms", "market-hours", "leverage-margin"),
    "gold": ("start-gold", "gold-drivers", "gold-vs-bullion", "commodities"),
    "market-analysis": ("candlestick-patterns", "indicators", "support-resistance", "smart-money", "economic-news"),
    "strategy-risk": ("price-action", "scalping-swing", "backtest", "risk-sizing", "psychology"),
    "broker-guide": ("regulation-safety", "account-types", "trading-costs", "deposit-withdrawal", "scam-check"),
    "trading-tools": ("metatrader", "tradingview", "vps", "ea", "copy-trade"),
    "stocks-crypto": ("us-stocks-indices", "crypto"),
    "prop-firm": ("prop-basics", "choose-prop-firm"),
    "tax-legal": ("trading-tax", "legality"),
}
WEB_FIELDS = ("title", "category", "subcat", "country", "language", "slug", "excerpt", "level",
              "date", "updated", "author_slug", "tags", "cover", "cover_alt")
WEB_QUOTED = {"title", "excerpt", "cover_alt"}  # free text: always in double quotes, as in the template
BRIEF_WEB = ("category", "subcat", "level", "slug", "tags")  # copied from section ก of the Brief (form of 01)
PLAIN_VALUE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]*")
# words a YAML 1.1 reader turns into true/false/null: always quoted
YAML_WORDS = {"y", "n", "yes", "no", "true", "false", "on", "off", "null", "~"}
TAG_VALUE = re.compile(r"[A-Za-z][A-Za-z0-9._-]*:[A-Za-z0-9][A-Za-z0-9._-]*")
BLOCK_SCALAR = {">", "|", ">-", "|-", ">+", "|+"}
PLACEHOLDER = re.compile(r"\[[^\[\]]*\]|\([^()]*\)")  # `[…]` of the form or `(รอรายการหมวดของเว็บ)`


def today():
    return datetime.now(WEB_TZ).strftime("%Y-%m-%d")


def split_header(text):
    """(fields, body) of a Markdown file that opens with a `---` header of `key: value` lines."""
    lines = text.split("\n")
    require(lines and lines[0].strip() == "---", "the article must start with a `---` header that keeps the fields title and meta_description")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    require(end is not None, "the article's `---` header is not closed")
    fields = {}
    for line in lines[1:end]:
        require(not (line[:1].isspace() and line.strip()),
                f"the `---` header has an indented line ({line.strip()[:40]}): write every value on one line")
        match = re.fullmatch(r"([A-Za-z_]+):\s*(.*?)\s*", line)
        if not match:
            continue
        value = match.group(2)
        require(value not in BLOCK_SCALAR, f"header field {match.group(1)}: write the value on one line in double quotes,"
                " not as a `>` or `|` block")
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                value = value.strip('"')
        elif value.startswith("'") and value.endswith("'") and len(value) > 1:
            value = value[1:-1].replace("''", "'")
        fields.setdefault(match.group(1), str(value).strip())
    return fields, "\n".join(lines[end + 1:])


def brief_web_fields(text):
    """category, subcat, level, slug, tags from `- name: value` lines of section ก of a Brief made by 01.
    An old Angle Plan without section ก gives nothing. Placeholders count as empty."""
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines) if re.match(r"^## ก\. ", line)), None)
    if start is None:
        return {}
    found = {}
    for line in lines[start + 1:]:
        if line.startswith("## ") or line.startswith("### "):  # next section, or the short outline
            break
        match = re.match(r"^- ([^:]+?): *(.*?)\s*$", line)
        if match and match.group(1) in BRIEF_WEB and match.group(1) not in found:
            value = match.group(2)
            found[match.group(1)] = "" if PLACEHOLDER.fullmatch(value) else value
    return found


def plain(value, colon_ok=False):
    """True when YAML reads the bare value back as the same string."""
    if colon_ok and ":" in value:  # a tag `ชนิด:ค่า`: both sides plain words
        return bool(TAG_VALUE.fullmatch(value))
    return (bool(PLAIN_VALUE.fullmatch(value)) and value.lower() not in YAML_WORDS
            and not re.fullmatch(r"[0-9._:-]+", value) and ":" not in value
            and not re.fullmatch(r"0[xXoObB][0-9A-Fa-f_]+", value))


def translated_header(text):
    """title and meta_description of an article's `---` header; both must be there (06-2 and 08)."""
    fields, body = split_header(text)
    require(fields.get("title") and fields.get("meta_description"),
            "the `---` header must keep the fields title and meta_description (names in English, values translated)")
    return fields, body


def web_value(key, value):
    if key == "tags":  # `ชนิด:ค่า` like asset:xauusd stays bare as in the template; anything odd is quoted
        return "[" + ", ".join(t if plain(t, colon_ok=True) else json.dumps(t, ensure_ascii=False) for t in value) + "]"
    if key in ("date", "updated"):  # YYYY-MM-DD bare, as in the template
        return value
    if key in WEB_QUOTED or not plain(value):
        return json.dumps(value, ensure_ascii=False)
    return value


def check_web_category(brief):
    """Refuse what the web import would bounce. Empty values are allowed here (reported as missing)."""
    category, subcat, slug = brief.get("category", ""), brief.get("subcat", ""), brief.get("slug", "")
    if category:
        require(category in WEB_CATEGORIES, f"the Brief's category `{category}` is not in the web list (WEB_CATEGORIES)")
    if subcat:
        home = [name for name, subs in WEB_CATEGORIES.items() if subcat in subs]
        require(home, f"the Brief's subcat `{subcat}` is not in the web list (WEB_CATEGORIES)")
        require(category, f"the Brief has subcat `{subcat}` but no category: the web would refuse it")
        require(category in home, f"the Brief's subcat `{subcat}` belongs to `{home[0]}`, not `{category}`: the web would refuse it")
    require(slug not in WEB_CATEGORIES, f"the Brief's slug `{slug}` is a category code: the web would refuse it")


def web_header(manifest, translated, brief_text, cover, cover_alt):
    """(header text, values, missing field names)."""
    brief = brief_web_fields(brief_text)
    check_web_category(brief)
    country, language = WEB_LOCALE[manifest["สาย"]]
    tags = [t.strip() for t in brief.get("tags", "").split(",") if t.strip()]
    values = {"title": translated.get("title", ""), "category": brief.get("category", ""),
              "subcat": brief.get("subcat", ""), "country": country, "language": language,
              "slug": brief.get("slug", ""), "excerpt": translated.get("meta_description", ""),
              "level": brief.get("level", ""), "date": today(), "updated": today(), "author_slug": AUTHOR_SLUG,
              "tags": tags, "cover": cover, "cover_alt": cover_alt}
    missing = [key for key in WEB_FIELDS if key != "tags" and not values[key]]
    lines = ["---"] + [f"{key}: {web_value(key, values[key])}" for key in WEB_FIELDS] + ["---"]
    return "\n".join(lines), values, missing


def cmd_assemble_send(args):
    manifest, grouped = read_piece(args, "assemble")
    count = image_count(text_of(grouped["image_brief"][0], IMAGE_BRIEF))
    webps = sorted(p.name for p in grouped["webp"])
    require(webps == [webp_name(manifest, i) for i in range(1, count + 1)],
            f"{IMAGE_BRIEF} asks for {count} images numbered 01…; the piece holds {', '.join(webps)}")
    article = given(args.article, args, (".md",), "article")
    lines = text_of(article, "the article").split("\n")
    markers = [int(m.group(1)) for m in (MARKER.fullmatch(line.strip()) for line in lines) if m]
    require(markers == list(range(1, count + 1)), f"markers <!-- IMAGE n --> must be 1…{count} in order, found {markers}")
    # a marker line counts as a blank line, so `# H1` / marker / `Intro` with no blank line still matches
    text_lines = paragraphs(["" if MARKER.fullmatch(line.strip()) else line for line in lines])
    translation = paragraphs(text_of(grouped["translation"][0], "the translation").split("\n"))
    require(text_lines == translation, "the article text differs from the translation: only add <!-- IMAGE n --> lines "
            "(blank lines around them are fine; do not join or split paragraphs)")
    check_placement(lines, count, manifest)
    data = given(args.yaml, args, (".yaml", ".yml"), "yaml")
    entries = check_image_data(text_of(data, IMAGE_DATA), webps)
    translated, body = translated_header("\n".join(lines))
    header, values, missing = web_header(manifest, translated, text_of(grouped["brief"][0], "the Brief"),
                                         webps[0], entries[0]["cover_alt"])
    body = "\n".join(place_pictures(body.split("\n"), entries))
    final = (header + "\n" + body).encode("utf-8")
    files = forward(grouped, "assemble") + [(translation_name(manifest), final), (IMAGE_DATA, data)]
    result = finish(args, "assemble", manifest, files)
    result.update({"header": values, "header_missing": missing})
    return result


# --- command line -----------------------------------------------------------------------------------
COMMANDS = {("split", "open"): cmd_split_open, ("split", "send"): cmd_split_send,
            ("assign", "send"): cmd_assign_send, ("translate", "send"): cmd_translate_send,
            ("imgbrief", "send"): cmd_imgbrief_send, ("images", "send"): cmd_images_send,
            ("assemble", "send"): cmd_assemble_send}
COMMANDS.update({(station, "open"): cmd_open for station in STATIONS})


class Parser(argparse.ArgumentParser):
    """Argument mistakes become a JSON error (exit 2) like every other failure."""

    def error(self, message):
        raise BoxError(f"bad command: {message}")


def parser():
    top = Parser(description=__doc__.split("\n", 1)[0])
    top.add_argument("--in", dest="input", default="in", help="folder of the input ports (default in/)")
    top.add_argument("--out", default="out", help="folder of the output ports (default out/)")
    top.add_argument("--in-port", help="input port name, when the box uses another name than the default")
    top.add_argument("--out-port", help="output port name, when the box uses another name than the default")
    top.add_argument("station", choices=["split", *STATIONS])
    top.add_argument("action", choices=["open", "send"])
    top.add_argument("--lane", action="append", help="05 send: a lane the Brief asks for (repeat for each) · 06-1/06-2/07: the lane of this box · 08: optional check")
    top.add_argument("--report", help="05 send: the report ผลจำแนกงาน (outside in/ and out/)")
    top.add_argument("--assignment", help="06-1 send: the assignment")
    top.add_argument("--translation", help="06-2 send: the full translation")
    top.add_argument("--brief", help="07 บก send: the image brief")
    top.add_argument("--image", action="append", help="07 นัก send: one WebP image, in order (repeat)")
    top.add_argument("--article", help="08 send: the article with <!-- IMAGE n --> markers")
    top.add_argument("--yaml", help="08 send: ข้อมูลภาพ.yaml")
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
        command = COMMANDS.get((args.station, args.action))
        require(command is not None, f"unknown command: {args.station} {args.action}")
        result, code = command(args), 0
    except Waiting as wait:
        result, code = {"status": "waiting", "message": str(wait)}, 3
    except (BoxError, OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration) as error:
        result, code = {"status": "error", "error": str(error) or type(error).__name__}, 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
