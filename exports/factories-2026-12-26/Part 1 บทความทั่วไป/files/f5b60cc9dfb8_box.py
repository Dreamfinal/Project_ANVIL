"""Box mode for 04: run the judge alone as an ANVIL box (Agent + Python).

The box sees only the set that the AND gate delivered on its input ports (`--in/ผลงาน/`, `--in/Brief/`,
`--in/รูป/`, `--in/ผลเจาะ/`) and writes only to its output port folders (`--out/<port>/`). The helper
`review_tools.py` needs a team layout, so `prepare` builds a private one under `--work`:

  prepare   copy AGENTS.md and the arrived set into WORK/input/[set]/ and print the ROOT and set path
            to use with review_tools.py (rules / begin / mark / check / finalize) and render_record.py.
            The combined research from 03-1 (port ผลเจาะ) goes to WORK/ผลเจาะ/, outside the set: the judge
            checks the article's claims against it (no web), and it never travels on to 05
            ANVIL gives no AGENTS.md file: it is then rebuilt from the numbered copy in _prompt.txt
  send      after `finalize --report-delivered`: passed set → port ผ่าน as one folder named after the
            article code (WCB_article_[CODE].md + Brief + images side by side, one piece for 05);
            failed set → port ตกQC (whole set + เหตุผลที่ตก.md + the review report, file by file).
            Every sent piece gets `<piece>.values.json` {"score": final score} next to it (the folder's
            name, or the file's name): the judge is a QC box and ANVIL fails the job when a piece has no score.
            A `*.values.json` found inside the set (hand-written by the agent) is never sent: send writes the
            only score file, beside the piece (25 Nov 2026, RSI002 held at 05)

Revision rounds (line 4 only, owner 1 Dec 2026; off unless `send --max-rounds N` is given):
  send      a score below --revise-below (default 85) while fewer than N revisions were asked → one folder named
            after the article code goes to port ใบสั่งแก้: the article, Brief, images, research, the review report
            as ใบสั่งแก้.md, the best earlier version (if better) and _รอบแก้.json (round, scores, file roles and
            digests). After N revisions the best version scoring 70+ passes, else the set fails as usual.
  revise-open / revise-send   used by the revision box (03 เขียนแก้): open copies the article to งาน/แก้/ for
            editing; send checks the untouched files against _รอบแก้.json and sends the folder back on port ฉบับแก้.
  prepare   also accepts that folder on port ฉบับแก้ (instead of the AND set) and judges the revised article.

Only this program writes into --out. Exit codes: 0 done · 2 error · 3 waiting (nothing was sent).
Python 3.8+, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re
import shutil
import sys

import review_tools as rt

PORTS = {"article": "ผลงาน", "brief": "Brief", "images": "รูป", "research": "ผลเจาะ", "pass": "ผ่าน", "fail": "ตกQC",
         "revise": "ใบสั่งแก้", "revised": "ฉบับแก้"}
RESEARCH_DIR = "ผลเจาะ"  # inside ROOT, beside input/: reference only, never part of the set
ROUND_DIR = "_รอบแก้"  # inside ROOT: file roles of this set and, in a revision job, the arrived round record
MANIFEST = "_รอบแก้.json"  # travels inside the revision folder: round, scores, roles and digests
ORDER_NAME = "ใบสั่งแก้.md"  # the review report, sent to the revision box as its order
BEST_NAME = "_ฉบับดีที่สุด.md"  # the best earlier version, kept while a later version scores lower
REVISE_WORK = "งาน/แก้"  # where the revision box edits the article
KEY_MODULE = "round_key"  # round_key.py with KEY = "...": only in the judge box, never in the revision box


def round_key():
    """The judge's signing key (bytes) from round_key.py beside this program, or None where it is absent (the
    revision box). The judge signs _รอบแก้.json so the revision box cannot rewrite rounds, scores or the best version."""
    try:
        module = __import__(KEY_MODULE)
    except ImportError:
        return None
    key = getattr(module, "KEY", "")
    return key.encode("utf-8") if isinstance(key, str) and len(key) >= 32 else None


def signature(record, key):
    body = json.dumps({k: v for k, v in record.items() if k != "signature"}, ensure_ascii=True, sort_keys=True)
    return hmac.new(key, body.encode("ascii"), hashlib.sha256).hexdigest()


class BoxError(Exception):
    pass


class Waiting(Exception):
    pass


def require(condition, message):
    if not condition:
        raise BoxError(message)


def is_empty_signal(path):
    """ANVIL sends `_data-N.json` = {"n": 0} when a port fires without a file; it is not work."""
    if path.suffix.lower() != ".json" or path.stat().st_size > 64:
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(data, dict) and set(data) == {"n"}


def arrivals(args):
    root = Path(args.input)
    if not root.is_dir():
        raise Waiting(f"no input folder {root}")
    found = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or is_empty_signal(path):
            continue
        rel = path.relative_to(root)
        require(len(rel.parts) >= 2, f"file is not inside a port folder: {rel.as_posix()}")
        found.setdefault(rel.parts[0], []).append(path)
    unknown = sorted(set(found) - {args.article_port, args.brief_port, args.images_port, args.research_port,
                                   args.revised_port})
    require(not unknown, "unknown input ports: " + ", ".join(unknown))
    if found.get(args.revised_port):
        together = [port for port in (args.article_port, args.brief_port, args.images_port, args.research_port) if found.get(port)]
        require(not together, f"a revised folder (port {args.revised_port}) arrived together with port(s) {', '.join(together)}")
        key = round_key()
        require(key is not None, f"a revised folder arrived but this box has no {KEY_MODULE}.py (the judge's signing key)")
        folder, record, paths = revision_piece(found[args.revised_port], f"port {args.revised_port}", key)
        return paths["article"], paths["brief"], paths["images"], paths["research"], (folder, record)
    article = found.get(args.article_port, [])
    brief = found.get(args.brief_port, [])
    research = found.get(args.research_port, [])
    if not article or not brief or not research:
        raise Waiting("waiting for " + " and ".join(
            name for name, files in (("the article (port " + args.article_port + ")", article),
                                     ("the Brief (port " + args.brief_port + ")", brief),
                                     ("the combined research (port " + args.research_port + ")", research)) if not files))
    require(len(article) == 1 and rt.ARTICLE_RE.fullmatch(article[0].name),
            "port " + args.article_port + " needs exactly one WCB_article_[CODE].md: " + ", ".join(p.name for p in article))
    require(len(brief) == 1, "port " + args.brief_port + " needs exactly one Brief: " + ", ".join(p.name for p in brief))
    require(len(research) == 1 and research[0].suffix.lower() == ".md",
            "port " + args.research_port + " needs exactly one combined research .md: " + ", ".join(p.name for p in research))
    return article[0], brief[0], found.get(args.images_port, []), research[0], None


# --------------------------------------------------------------------------- revision folder (line 4)

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def revision_piece(files, where, key=None):
    """The one revision folder among `files` (all under one port): (folder, record, paths by role). The record
    (_รอบแก้.json) names every file's role; the Brief, research, images and best version must match its digests."""
    files = [path for path in files if not is_score_file(path)]  # a score beside the folder is the worker's, not work
    manifests = [path for path in files if path.name == MANIFEST]
    require(len(manifests) == 1, f"{where} needs exactly one revision folder with {MANIFEST}")
    folder = manifests[0].parent
    require(all(path.parent == folder for path in files), f"{where} holds files outside the revision folder {folder.name}")
    try:
        record = json.loads(manifests[0].read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise BoxError(f"{MANIFEST} in {where} is not readable JSON") from None
    require(isinstance(record, dict) and record.get("schema") == "judge-revision/1", f"{MANIFEST} in {where} is not a revision record")
    if key is not None:  # the judge: trust rounds, scores, digests and the best version only under its own signature
        require(isinstance(record.get("signature"), str) and hmac.compare_digest(record["signature"], signature(record, key)),
                f"{MANIFEST} in {where} is not signed by this judge (it was changed after the judge sent it)")
    roles = record.get("files") or {}
    names = [roles.get("article"), roles.get("brief"), roles.get("research"), *(roles.get("images") or []), BEST_NAME]
    require(all(isinstance(name, str) and name and "/" not in name and "\\" not in name for name in names),
            f"{MANIFEST} in {where} lists a bad file name")
    match = rt.ARTICLE_RE.fullmatch(roles["article"])
    require(match and match.group(1) == record.get("code") == folder.name, f"{MANIFEST} in {where}: article, code and folder do not match")
    present = {path.name for path in files}
    missing = [name for name in names if name not in present]
    require(not missing, f"{where} lacks " + ", ".join(missing))
    extra = sorted(present - set(names) - {MANIFEST, ORDER_NAME})
    require(not extra, f"{where} holds files the record does not list: " + ", ".join(extra))
    digests = record.get("sha256") or {}
    for name in names[1:]:
        require(digests.get(name) == sha256(folder / name), f"{name} in {where} is not the file the judge sent (digest differs)")
    require(isinstance(record.get("round"), int) and isinstance(record.get("max_rounds"), int)
            and 1 <= record["round"] <= record["max_rounds"], f"{MANIFEST} in {where} has a bad round")
    paths = {"article": folder / roles["article"], "brief": folder / roles["brief"], "research": folder / roles["research"],
             "images": [folder / name for name in roles.get("images") or []], "best": folder / BEST_NAME}
    return folder, record, paths


def set_name(article, brief):
    """The set folder is named after the Brief (the article name used upstream); else the article code."""
    try:
        return rt.component(brief.stem)
    except rt.ReviewError:
        return rt.ARTICLE_RE.fullmatch(article.name).group(1)


def require_box_ports(args):
    """In an ANVIL job the worker makes out/<port>/ for every output port before the run and sends only what lies
    there; a passed folder written to a port the box lacks is lost (the worker then says the QC gave no score).
    So when out/ already holds port folders, ผ่าน and ตกQC must be among them: checked before judging."""
    out = Path(args.out)
    ports = {path.name for path in out.iterdir() if path.is_dir()} if out.is_dir() else set()
    missing = [name for name in (args.pass_port, args.fail_port) if ports and name not in ports]
    require(not missing, f"this box has no output port {', '.join(missing)} (ports here: {', '.join(sorted(ports))}): "
            "add it on ANVIL before judging")


def cmd_prepare(args):
    require_box_ports(args)
    article, brief, images, research, revision = arrivals(args)
    agents = Path(args.agents)
    if agents.is_file():
        manual = agents.read_bytes()
    else:  # an ANVIL job folder: the manual is only inside _prompt.txt, every line numbered
        try:
            manual = ("\n".join(prompt_agents(job_folder())[0]) + "\n").encode("utf-8")
        except (OSError, ValueError) as error:
            raise BoxError(f"AGENTS.md not found at {agents} and not readable from {PROMPT_NAME} ({error}); pass --agents") from None
    work = Path(args.work)
    if work.exists():
        require(work.is_dir() and not any(work.iterdir()), f"{work} must be new or empty")
    name = set_name(article, brief)
    stage = work / rt.INPUT_DIR / name
    stage.mkdir(parents=True)
    for folder in (rt.PASS_DIR, rt.FAIL_DIR, rt.REPORT_DIR, RESEARCH_DIR):
        (work / folder).mkdir()
    shutil.copyfile(research, work / RESEARCH_DIR / research.name)
    (work / rt.RULES[0]).write_bytes(manual)
    names = set()
    for path in (article, brief, *images):
        require(path.name.casefold() not in names, f"two arrived files share one name: {path.name}")
        names.add(path.name.casefold())
        shutil.copyfile(path, stage / path.name)
    # the file roles of this set, for send to build a revision folder (line 4); harmless where rounds are off
    rounds = work / ROUND_DIR
    rounds.mkdir()
    roles = {"article": article.name, "brief": brief.name, "research": research.name, "images": [p.name for p in images]}
    (rounds / "roles.json").write_text(json.dumps(roles, ensure_ascii=False, indent=1), encoding="utf-8")
    root = work.resolve()
    result = {"status": "ready", "root": root.as_posix(), "set": (root / rt.INPUT_DIR / name).as_posix(),
              "article": article.name, "brief": brief.name, "images": [p.name for p in images],
              "research": (root / RESEARCH_DIR / research.name).as_posix()}
    if revision:
        folder, record = revision
        (rounds / MANIFEST).write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        shutil.copyfile(folder / BEST_NAME, rounds / BEST_NAME)
        result["revision"] = {"round": record["round"], "max_rounds": record["max_rounds"],
                              "earlier_scores": [entry.get("score") for entry in record.get("scores") or []]}
    return result


def is_score_file(path):
    """A `<file>.values.json` in the set is a score file the agent wrote by hand (ANVIL's QC prompt asks for one
    beside every file): inside the passed folder it would travel on as a real file and stop 05 (25 Nov 2026:
    RSI002 held at 05 on "WCB_article_RSI002.md.values.json"). Only send writes the score, beside the piece."""
    return path.name.endswith(".values.json")


def cmd_send(args):
    root = Path(args.work).resolve()
    sets = [p for p in (root / rt.INPUT_DIR).iterdir()] if (root / rt.INPUT_DIR).is_dir() else []
    require(not sets, "the set is still in input/: run review_tools.py finalize --report-delivered first")
    passed = [p for p in (root / rt.PASS_DIR).iterdir() if p.is_dir()]
    failed = [p for p in (root / rt.FAIL_DIR).iterdir() if p.is_dir()]
    require(len(passed) + len(failed) == 1, "expected exactly one finalized set in output/ or ตกQC/")
    reports = sorted((root / rt.REPORT_DIR).glob("*_review.md"))
    require(len(reports) == 1, "expected exactly one review report")
    found = re.findall(r"^- ตรวจคะแนนครบ 10 ข้อ: .*? สุดท้าย (\d+(?:\.\d+)?) \(", reports[0].read_text(encoding="utf-8-sig").rpartition(rt.TIMING_HEADING)[2], re.M)
    require(len(found) == 1 and 0 <= float(found[0]) <= 100, "the review report has no final score line written by finalize")
    score = float(found[0])
    out = Path(args.out)
    if args.max_rounds > 0:
        return send_with_rounds(args, root, (passed or failed)[0], bool(passed), reports[0], score)
    return send_verdict(args, (passed or failed)[0], bool(passed), reports[0], score)


def send_verdict(args, folder, passed, report, score, article_bytes=None):
    """Pass → one folder piece on port ผ่าน · fail → the set file by file on port ตกQC (with the report).
    `article_bytes` replaces the article's content (a better earlier version chosen after the last round)."""
    out = Path(args.out)
    sent = []
    if passed:
        # one passed article = one piece: the folder travels to 05 with its Brief and images and never waits
        # for the other writing lines (owner, 13 Nov 2026); files sit flat (ANVIL turns "/" in a name into "_")
        files = [path for path in sorted(folder.iterdir()) if not is_score_file(path) and path.name != rt.FAIL_REASON]
        require(all(path.is_file() for path in files), f"the passed set {folder.name} holds a sub-folder")
        codes = [rt.ARTICLE_RE.fullmatch(path.name).group(1) for path in files if rt.ARTICLE_RE.fullmatch(path.name)]
        require(len(codes) == 1, f"the passed set {folder.name} must hold exactly one WCB_article_[CODE].md")
        piece = out / args.pass_port / codes[0]
        require(not piece.exists(), f"{piece.as_posix()} was already sent in this job")
        piece.mkdir(parents=True)
        for path in files:
            if article_bytes is not None and rt.ARTICLE_RE.fullmatch(path.name):
                (piece / path.name).write_bytes(article_bytes)
            else:
                shutil.copyfile(path, piece / path.name)
            sent.append((piece / path.name).as_posix())
        pieces = [piece.as_posix()]
        verdict = "pass"
    else:
        target_dir = out / args.fail_port
        target_dir.mkdir(parents=True, exist_ok=True)
        for path in [*(p for p in sorted(folder.iterdir()) if not is_score_file(p)), report]:
            shutil.copyfile(path, target_dir / path.name)
            sent.append((target_dir / path.name).as_posix())
        pieces = list(sent)
        verdict = "fail"
    write_scores(pieces, score)
    return {"status": "sent", "verdict": verdict, "score": score, "set": folder.name, "report": report.name, "sent": sent}


def write_scores(pieces, score):
    for path in pieces:  # read by the worker as the piece's score, never passed on as a file
        Path(str(path) + ".values.json").write_text(json.dumps({"score": int(score) if score.is_integer() else score}), encoding="utf-8")


def send_with_rounds(args, root, folder, passed, report, score):
    """Line 4 (owner 1 Dec 2026): below --revise-below, ask for a revision while rounds remain; after the last
    round send the best version: it passes when it scored 70+, else the current set fails as usual."""
    rounds = root / ROUND_DIR
    roles = json.loads((rounds / "roles.json").read_text(encoding="utf-8"))
    record = json.loads((rounds / MANIFEST).read_text(encoding="utf-8")) if (rounds / MANIFEST).is_file() else None
    done = record["round"] if record else 0
    require(done <= args.max_rounds, f"this article was already revised {done} times, more than --max-rounds {args.max_rounds}")
    scores = [*(record.get("scores") or []), {"round": done, "score": score}] if record else [{"round": 0, "score": score}]
    article = folder / roles["article"]
    require(article.is_file(), f"the finalized set {folder.name} has no {roles['article']}")
    earlier = record.get("best") if record else None
    if earlier is None or score >= float(earlier["score"]):
        best = {"round": done, "score": score}
        best_bytes = article.read_bytes()
    else:
        best = {"round": earlier["round"], "score": float(earlier["score"])}
        best_bytes = (rounds / BEST_NAME).read_bytes()
    if score >= args.revise_below:
        result = send_verdict(args, folder, passed, report, score)
    elif done < args.max_rounds:
        result = send_revision(args, root, folder, report, roles, record, done + 1, scores, best, best_bytes, score)
    elif best["round"] != done and best["score"] >= float(rt.PASS_SCORE):
        # the last revision scored lower than an earlier version that passes: that earlier version goes on
        result = send_verdict(args, folder, True, report, best["score"], article_bytes=best_bytes)
        result["chosen"] = f"version from round {best['round']} (score {best['score']:g}) instead of the last ({score:g})"
    else:
        result = send_verdict(args, folder, passed, report, score)
    result["rounds"] = {"revisions_done": done, "max_rounds": args.max_rounds, "scores": [s["score"] for s in scores],
                        "best": best}
    return result


def send_revision(args, root, folder, report, roles, record, round_no, scores, best, best_bytes, score):
    out = Path(args.out)
    ports = {path.name for path in out.iterdir() if path.is_dir()} if out.is_dir() else set()
    require(not ports or args.revise_port in ports,
            f"this box has no output port {args.revise_port} (ports here: {', '.join(sorted(ports))}): add it on ANVIL")
    code = rt.ARTICLE_RE.fullmatch(roles["article"]).group(1)
    piece = out / args.revise_port / code
    require(not piece.exists(), f"{piece.as_posix()} was already sent in this job")
    sources = {roles["article"]: folder / roles["article"], roles["brief"]: folder / roles["brief"],
               roles["research"]: root / RESEARCH_DIR / roles["research"],
               **{name: folder / name for name in roles["images"]}}
    reserved = {MANIFEST, ORDER_NAME, BEST_NAME}
    require(len(sources) == 3 + len(roles["images"]) and not reserved & set(sources),
            "two files of this set share a name, or a file uses a reserved name (" + ", ".join(sorted(reserved)) + ")")
    piece.mkdir(parents=True)
    for name, path in sources.items():
        require(path.is_file(), f"{path.as_posix()} is missing")
        shutil.copyfile(path, piece / name)
    shutil.copyfile(report, piece / ORDER_NAME)
    (piece / BEST_NAME).write_bytes(best_bytes)
    passthrough = [roles["brief"], roles["research"], *roles["images"], BEST_NAME]
    manifest = {"schema": "judge-revision/1", "code": code, "round": round_no, "max_rounds": args.max_rounds,
                "revise_below": args.revise_below, "files": {k: roles[k] for k in ("article", "brief", "research", "images")},
                "sha256": {name: sha256(piece / name) for name in passthrough}, "scores": scores, "best": best}
    key = round_key()
    require(key is not None, f"this box has no {KEY_MODULE}.py (the judge's signing key): add it before using --max-rounds")
    manifest["signature"] = signature(manifest, key)
    (piece / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    write_scores([piece], score)
    return {"status": "sent", "verdict": "revise", "score": score, "set": folder.name, "report": report.name,
            "round": round_no, "sent": sorted(path.as_posix() for path in piece.iterdir())}


# --------------------------------------------------------------------------- revision box (03 เขียนแก้ · สาย 4)

def revision_arrival(args):
    root = Path(args.input)
    if not root.is_dir():
        raise Waiting(f"no input folder {root}")
    files = [path for path in sorted((root / args.revise_port).rglob("*")) if path.is_file()
             and not path.name.startswith(".") and not is_empty_signal(path)] if (root / args.revise_port).is_dir() else []
    if not files:
        raise Waiting(f"waiting for a revision order (port {args.revise_port})")
    others = sorted(p.name for p in root.iterdir() if p.is_dir() and p.name != args.revise_port
                    and any(f.is_file() and not is_empty_signal(f) for f in p.rglob("*")))
    require(not others, "unknown input ports: " + ", ".join(others))
    return revision_piece(files, f"port {args.revise_port}")


def cmd_revise_open(args):
    folder, record, paths = revision_arrival(args)
    require((folder / ORDER_NAME).is_file(), f"the revision folder has no {ORDER_NAME}")
    work = Path(REVISE_WORK)
    target = work / paths["article"].name
    marker = work / (target.name + ".รับมา")  # which arrival the copy came from: a reused folder never keeps a stale copy
    arrived = sha256(paths["article"])
    if not (target.is_file() and marker.is_file() and marker.read_text(encoding="utf-8").strip() == arrived):
        work.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paths["article"], target)
        marker.write_text(arrived, encoding="utf-8")
    return {"status": "ready", "round": record["round"], "max_rounds": record["max_rounds"],
            "scores_so_far": [entry.get("score") for entry in record.get("scores") or []],
            "order": (folder / ORDER_NAME).as_posix(), "research": paths["research"].as_posix(),
            "brief": paths["brief"].as_posix(), "edit_this": target.as_posix()}


ARTICLE_LEFTOVERS = re.compile(r"^#{1,6}\s.*(ผลเจาะฉบับเต็ม|บันทึกถึง Editor|บันทึกภายใน)", re.M)


def check_revised(text):
    """The revised article must still be one clean article: SEO header first, one H1, no working notes."""
    text = text.replace("\r\n", "\n").lstrip("﻿")
    header = re.match(r"---\n(.*?)\n---\n", text, re.S)
    require(header, "the article must start with the SEO header (--- title / meta_description ---)")
    for key in ("title", "meta_description"):
        require(re.search(rf"^{key}:\s*\S", header.group(1), re.M), f"the SEO header has no {key}")
    body = text[header.end():]
    h1 = [line for line in body.split("\n") if re.match(r"#\s+\S", line)]
    require(len(h1) == 1, f"the article must have exactly one H1 (found {len(h1)})")
    leftover = ARTICLE_LEFTOVERS.search(body)
    require(not leftover, f"the article still holds a working section: {leftover.group(0) if leftover else ''}")


def cmd_revise_send(args):
    folder, record, paths = revision_arrival(args)
    edited = Path(REVISE_WORK) / paths["article"].name
    require(edited.is_file(), f"{edited.as_posix()} not found: run revise-open and edit that file")
    data = edited.read_bytes()
    require(data != paths["article"].read_bytes(), "the article was not changed: fix the points in " + ORDER_NAME)
    try:
        check_revised(data.decode("utf-8"))
    except UnicodeDecodeError:
        raise BoxError(f"{edited.as_posix()} is not UTF-8 text") from None
    out = Path(args.out)
    ports = {path.name for path in out.iterdir() if path.is_dir()} if out.is_dir() else set()
    require(not ports or args.revised_port in ports,
            f"this box has no output port {args.revised_port} (ports here: {', '.join(sorted(ports))}): add it on ANVIL")
    piece = out / args.revised_port / folder.name
    require(not piece.exists(), f"{piece.as_posix()} was already sent in this job")
    piece.mkdir(parents=True)
    (piece / paths["article"].name).write_bytes(data)
    for path in (paths["brief"], paths["research"], *paths["images"], paths["best"], folder / MANIFEST):
        shutil.copyfile(path, piece / path.name)
    return {"status": "sent", "round": record["round"], "sent": sorted(path.as_posix() for path in piece.iterdir())}


class Parser(argparse.ArgumentParser):
    """Argument mistakes become a JSON error (exit 2) like every other failure."""

    def error(self, message):
        raise BoxError(f"bad command: {message}")


def parser():
    top = Parser(description=__doc__.split("\n", 1)[0])
    top.add_argument("--in", dest="input", default=None, help="folder of the input ports (default in/)")
    top.add_argument("--out", default="out", help="folder of the output ports (default out/)")
    top.add_argument("--work", default="งาน/04", help="private team layout for review_tools.py (default งาน/04)")
    top.add_argument("--agents", default="AGENTS.md", help="this station's AGENTS.md (default ./AGENTS.md)")
    for key, name in PORTS.items():
        top.add_argument(f"--{key}-port", default=name, help=f"port name (default {name})")
    top.add_argument("--max-rounds", type=int, default=0, choices=range(0, 4),
                     help="send: revisions the judge may ask for (line 4: 2; default 0 = never)")
    top.add_argument("--revise-below", type=float, default=85.0,
                     help="send with --max-rounds: ask for a revision below this final score (default 85)")
    top.add_argument("action", choices=["prepare", "send", "revise-open", "revise-send"])
    return top



# --------------------------------------------------------------------------- read receipt (ANVIL)
# ANVIL asks every job for a read receipt: three lines of AGENTS.md copied exactly and the list of
# headings. Agents kept copying a neighbouring line (12 Nov 2026) and the finished job was thrown away,
# so this command writes the receipt from the job's own _prompt.txt, where AGENTS.md is numbered.

RECEIPT_NAME = "_ยืนยันการอ่าน.json"
PROMPT_NAME = "_prompt.txt"


def job_folder():
    """The ANVIL job folder: where _prompt.txt is (the current folder, else the parent of เครื่องมือ/)."""
    return Path.cwd() if (Path.cwd() / PROMPT_NAME).is_file() else Path(__file__).resolve().parent.parent


def prompt_agents(job):
    """AGENTS.md as this job got it: (its lines, the task text after it), read from the numbered copy in _prompt.txt."""
    path = job / PROMPT_NAME
    if not path.is_file():
        raise ValueError(f"{PROMPT_NAME} not found in {job}: run this from the job folder")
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
    return lines, text[start.end() + end.end():]


def read_receipt(job):
    """Build the read receipt for the job folder `job` from its _prompt.txt. Returns (file name, receipt)."""
    lines, task = prompt_agents(job)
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
    # the judge is a QC box: ANVIL redoes a job whose piece has no score, so the note carries score 0
    # beside it (read by the worker, not sent as a file; the hold store keeps it whatever the score)
    (target / f"{name}.values.json").write_text(_json.dumps({"score": 0}), encoding="utf-8")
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
        commands = {"prepare": cmd_prepare, "send": cmd_send, "revise-open": cmd_revise_open, "revise-send": cmd_revise_send}
        result, code = commands[args.action](args), 0
    except Waiting as wait:
        result, code = {"status": "waiting", "message": str(wait)}, 3
    except (BoxError, rt.ReviewError, OSError, ValueError) as error:
        result, code = {"status": "error", "error": str(error)}, 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
