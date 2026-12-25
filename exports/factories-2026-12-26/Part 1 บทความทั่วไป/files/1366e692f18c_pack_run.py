"""ANVIL Python-mode entry for 02-10 (no AI): keep what arrives, pack an article once all of it is there.

ANVIL's Python box runs `python -X utf8 เครื่องมือ/pack_run.py` with no arguments and marks the job
failed (and tries it again) on any exit code other than 0. `box.py pack` ends with 3 when the article
is not complete yet, which is normal for 02-10, so that case ends with 0 here. A real error (2) stays
an error so the box shows it.

Stash (20 Nov 2026, owner's choice): the sides of one article often arrive in different jobs (separate
runs, or an OR gate in front of the box). Every job first copies what it received into a stash folder
that outlives the job, then runs `box.py pack` once per article this job brought pieces of, over that
article's stashed pieces only. So an article is packed in the job that brings its last missing piece,
whichever run that is, and a bad article never blocks another one. Rules:
- a job whose own pieces are broken (unreadable, not passed by QC, edited after QC, two dispatches of one
  article, two different copies of one side) ends with exit 2 and changes nothing in the stash;
- a side (one topic, content or images) that arrives again replaces the stashed one: the latest wins;
- a newer dispatch of the same article and revision (by its created_at) replaces that revision's pieces;
  pieces of an older dispatch that arrive later are ignored;
- after an article is packed, its pieces of that revision and older are removed and the revision is
  recorded with its dispatch (digest, created_at); pieces of an older revision, or of the packed dispatch or an
  older one, that arrive later are ignored. A NEWER dispatch of the packed revision is a new round (owner 1 Dec
  2026: 02-0 hands out R001 every time, so a re-run of an article was dropped without a word) and packs again.
  A record from before 1 Dec 2026 holds only the revision: rounds handed out from LEGACY_BEFORE on are new;
- a newer dispatch also drops the older dispatch's stashed images of that revision (they would clash with the
  new images of the same name);
- the stash forgets a packed article only after every article of the job is done, so a job that fails half
  way and is tried again packs it again instead of losing it;
- what was ignored as already packed is shown on the board (ข้าม) so a dropped round is never silent;
- stash files untouched for STASH_DAYS days are removed;
- when one article packs and another fails in the same job the job ends with 0 (so the packed article is
  sent) and the failure is listed in `errors` and on the board; with nothing packed a failure ends with 2.
Only sides and images are stashed: `box.py pack` rebuilds the Brief from the dispatch registry.
The stash is on the machine that runs the job (%LOCALAPPDATA%), so the pieces of one article must be
packed on one machine. ANVIL_PACK_STASH overrides the folder (tests).

Status board: when the box carries an editable Note named "สถานะแพ็ค", the result of this round is
written into it, one line per article (`รหัส ฉบับ | สถานะ | รายละเอียด | เวลา`), so the owner sees what
was packed and what is still missing without opening job folders. The board never changes the exit code.
"""
import contextlib
import datetime
import io
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import box  # noqa: E402  (box.py sits next to this file in เครื่องมือ/)

guard = box.guard
WAITING = 3
BOARD = "สถานะแพ็ค"
BOARD_ROWS = 40
ROW = re.compile(r"^([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*) R[0-9]+ \| ")  # the code part is pack_research.CODE_PATTERN
CODE = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*")  # pack_research.CODE_PATTERN
REVISION = re.compile(r"R[0-9]{3,}")  # revision_guard.REVISION_PATTERN
STASH_ENV = "ANVIL_PACK_STASH"
STASH_NAME = "ANVIL-pack-stash-02-10"
STASH_DAYS = 30
LOCK_WAIT = 10 * 60  # seconds a job waits for another job to finish with the stash
DISPATCH = "_dispatch.json"  # per revision folder: which dispatch its pieces belong to
RECORD_TRIES = 5  # os.replace of packed.json, 0.2 s apart
PACK_TZ = datetime.timezone(datetime.timedelta(hours=7))  # the clock 02-0 stamps created_at with
LEGACY_BEFORE = "2026-12-01T00:00:00+07:00"  # packed.json of a bare revision: rounds handed out from then on are new


# --- lock ----------------------------------------------------------------------------------------
if sys.platform == "win32":
    import msvcrt

    def try_lock(fd):
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)  # OSError when another handle holds it

    def unlock(fd):
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def try_lock(fd):
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def unlock(fd):
        fcntl.flock(fd, fcntl.LOCK_UN)


# --- stash ---------------------------------------------------------------------------------------
class Stash:
    """<root>/in/packets/<code>/<revision>/<kind>__<topic>.md (+ _dispatch.json), <root>/in/files/<image>,
    <root>/packed.json, <root>/.lock (an OS file lock: freed by the OS when a job dies)."""

    def __init__(self, root):
        self.root = box.long_path(root)
        self.inbox = self.root / "in"
        self.packets = self.inbox / "packets"
        self.files = self.inbox / "files"
        self.record = self.root / "packed.json"
        self.views = self.root / "view"
        for folder in (self.packets, self.files):
            folder.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def default():
        base = os.environ.get(STASH_ENV)
        if base:
            return Path(base)
        return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / STASH_NAME

    @contextlib.contextmanager
    def locked(self, wait=None):
        """One job at a time reads and changes the stash."""
        fd = os.open(self.root / ".lock", os.O_RDWR | os.O_CREAT)
        try:
            start, wait = time.monotonic(), LOCK_WAIT if wait is None else wait
            while True:
                try:
                    try_lock(fd)
                    break
                except OSError:
                    if time.monotonic() - start > wait:
                        raise guard.GuardError(f"the stash is in use by another job for over {wait} seconds: {box.plain(self.root)}")
                    time.sleep(0.2)
            try:
                yield self
            finally:
                unlock(fd)
        finally:
            os.close(fd)

    def packed(self):
        if not self.record.is_file():
            return {}
        try:
            data = json.loads(self.record.read_text(encoding="utf-8"))
        except ValueError as error:
            raise guard.GuardError(f"{box.plain(self.record)} cannot be read ({error}): fix or delete it") from error
        guard.require(isinstance(data, dict), f"{box.plain(self.record)} is not a JSON object: fix or delete it")
        return data

    def expire(self, now=None):
        """Remove stash files untouched for STASH_DAYS days, then empty folders."""
        limit = (now or time.time()) - STASH_DAYS * 86400
        for path in sorted(self.inbox.rglob("*"), reverse=True):
            with contextlib.suppress(OSError):
                if path.is_file() and path.stat().st_mtime < limit:
                    path.unlink()
                elif path.is_dir() and path not in (self.packets, self.files) and not any(path.iterdir()):
                    path.rmdir()
        for folder in (self.packets / code for code in os.listdir(self.packets)):  # a revision left with only its marker
            for revision in (folder.iterdir() if folder.is_dir() else []):
                if revision.is_dir() and [p.name for p in revision.iterdir()] == [DISPATCH]:
                    shutil.rmtree(revision, ignore_errors=True)

    def revisions(self, code):
        folder = self.packets / code
        return sorted((p.name for p in folder.iterdir() if p.is_dir()), key=number) if folder.is_dir() else []

    def drop_images(self, code, revision):
        """Remove the stashed images of one revision of an article (its dispatch was replaced)."""
        for path in self.files.iterdir():
            if image_revision(code, path.name) == number(revision):
                with contextlib.suppress(OSError):
                    path.unlink()

    def forget(self, code, revision):
        """An article was packed: drop its pieces of that revision and older, remember the revision and the dispatch
        its pieces came from."""
        marker = self.packets / code / revision / DISPATCH
        try:
            dispatch = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else {}
        except (OSError, ValueError):
            dispatch = {}
        if not isinstance(dispatch, dict) or not dispatch.get("created_at"):
            # no readable marker: date the pack now, so only rounds handed out after it count as new
            dispatch = {"digest": "", "created_at": datetime.datetime.now(PACK_TZ).isoformat(timespec="seconds")}
        # the record first (retried: on Windows an antivirus or indexer can hold packed.json for a moment), then the
        # pieces, which go EVEN IF the record could not be written: a straggler then lands in an empty stash and
        # waits ("รอ") instead of completing a second pack of an article that was sent (CC 1 Dec 2026, A2)
        try:
            packed = self.packed()
            if number(packed_revision(packed.get(code))) <= number(revision):
                packed[code] = {"revision": revision, "digest": str(dispatch.get("digest", "")),
                                "created_at": str(dispatch.get("created_at", ""))}
            temp = self.record.with_name(self.record.name + ".tmp")
            temp.write_text(json.dumps(packed, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
            for attempt in range(RECORD_TRIES):
                try:
                    os.replace(temp, self.record)
                    break
                except PermissionError:
                    if attempt == RECORD_TRIES - 1:
                        raise
                    time.sleep(0.2)
        finally:
            for name in self.revisions(code):
                if number(name) <= number(revision):
                    shutil.rmtree(self.packets / code / name, ignore_errors=True)
            with contextlib.suppress(OSError):
                if not any((self.packets / code).iterdir()):
                    (self.packets / code).rmdir()
            for path in self.files.iterdir():
                found = image_revision(code, path.name)
                if found is not None and found <= number(revision):
                    with contextlib.suppress(OSError):
                        path.unlink()

    def view(self, code):
        """A fresh input folder that holds only this article's pieces, for `box.py pack`."""
        shutil.rmtree(self.views, ignore_errors=True)
        target = self.views / "in"
        for name in self.revisions(code):
            for path in (self.packets / code / name).iterdir():
                if path.is_file() and path.name != DISPATCH:
                    write(target / "packets" / name / path.name, path.read_bytes(), touch=False)
        for path in self.files.iterdir():
            if image_revision(code, path.name) is not None:
                write(target / "files" / path.name, path.read_bytes(), touch=False)
        target.mkdir(parents=True, exist_ok=True)
        return target


def number(revision):
    try:
        return int(str(revision)[1:])
    except (TypeError, ValueError):
        return 0


def packed_revision(entry):
    """The revision of a packed.json entry: {"revision", "digest", "created_at"}, or a bare "R001" (before 1 Dec 2026)."""
    return entry.get("revision") if isinstance(entry, dict) else entry


def already_packed(entry, revision, dispatch):
    """True when a piece of this revision and dispatch belongs to what was packed already (or to something older).
    created_at values are ISO seconds of one +07:00 clock, so they compare as text; a tie with another digest counts
    as a new round, as in take_in."""
    if entry is None:
        return False
    done = number(packed_revision(entry))
    if number(revision) != done:
        return number(revision) < done
    if not isinstance(entry, dict):  # a bare "R001" from before 1 Dec 2026 names no dispatch: a round handed out
        return dispatch["created_at"] < LEGACY_BEFORE  # since then is new, an older one is a straggler of the pack
    if entry.get("digest") and dispatch["digest"] == entry["digest"]:
        return True  # a late piece of the round that was packed
    return dispatch["created_at"] < str(entry.get("created_at", ""))  # newer (or a tie) = a new round


def image_revision(code, name):
    """The revision number of a port image `<code>_R###_…` of this article, else None."""
    found = re.match(rf"{re.escape(code)}_R([0-9]{{3,}})_", name)
    return int(found.group(1)) if found else None


def write(path, data, touch=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == data:
        if touch:
            os.utime(path)  # still wanted: keep it from expiring
        return False
    path.write_bytes(data)
    return True


# --- what this job brought -----------------------------------------------------------------------
def check_side(registry, packet, body, name):
    """The checks `box.py pack` makes on a side, made before it may enter the stash."""
    code, revision, topic = registry.code, registry.revision, packet.get("topic")
    label = f"{code} {revision} {topic} {box.LABEL[packet['kind']]}"
    check = packet.get("qc")
    guard.require(isinstance(check, dict), "02-10 accepts only sides released by a category QC")
    guard.require(check.get("verdict") in ("pass", "pass_with_notes"), f"{label} did not pass QC")
    category = box.checklist.category_of(box.job_of(registry, topic))
    guard.require(check.get("category") == category, f"{label}: released by the wrong QC station")
    artifact = PurePosixPath(packet.get("artifact", "")).name
    files = (packet.get("ready") or {}).get("files") or {}
    digests = [digest for path, digest in files.items() if PurePosixPath(path).name == artifact]
    guard.require(len(digests) == 1 and digests[0] == guard.sha256(body), f"{label}: file differs from what QC passed ({name})")


def read_job(folder):
    """What this job received: ({(code, revision, kind, topic): row}, {image name: bytes}). Anything broken raises
    before the stash is touched."""
    rows, images, dispatches = {}, {}, {}
    for path in box.input_files(folder):
        data = path.read_bytes()
        if path.suffix.lower() in guard.IMAGE_EXTENSIONS:
            code = path.name.split("_", 1)[0]
            if not (CODE.fullmatch(code) and image_revision(code, path.name) is not None):
                continue  # not a port image of a side: nothing in the packer asks for it
            guard.require(images.setdefault(path.name, data) == data, f"Two different files named {path.name} arrived")
            continue
        found = box.detach(data)
        if found is None:
            continue  # a Brief, a port's _data.json, …: the packer takes the Brief from the registry
        body, payload = found
        registry = box.Registry(payload.get("registry"))
        guard.require(CODE.fullmatch(registry.code) and REVISION.fullmatch(registry.revision),
                      f"odd article code or revision: {registry.code} {registry.revision}")
        known = dispatches.setdefault(registry.key(), registry.digest)
        guard.require(known == registry.digest,
                      f"{registry.code} {registry.revision}: files from two different dispatches arrived; send only the current one")
        packet = payload.get("packet", {})
        guard.require(isinstance(packet, dict) and packet.get("kind") in box.SIDES,
                      f"02-10 takes only content and image sides: {path.name}")
        check_side(registry, packet, body, path.name)
        key = (registry.code, registry.revision, packet["kind"], str(packet.get("topic")))
        rows.setdefault(key, []).append({"path": path, "body": body, "packet": packet, "registry": registry,
                                         "sha": guard.sha256(data), "data": data})
    return {key: box.pick_duplicates(group) for key, group in rows.items()}, images


def take_in(stash, rows, images):
    """Copy this job's pieces into the stash. Returns (codes this job brought pieces of,
    {"added", "ignored", "skipped"}): skipped = [{article_code, revision, why}] for the board."""
    packed, added, ignored, touched, decided, skipped = stash.packed(), 0, [], set(), {}, {}
    for (code, revision, kind, topic), row in sorted(rows.items()):
        label = f"{code} {revision} {topic} {box.LABEL[kind]}"
        mine = {"digest": row["registry"].digest, "created_at": str(row["registry"].manifest.get("created_at", ""))}
        if already_packed(packed.get(code), revision, mine):
            ignored.append(f"{label}: แพ็คไปแล้ว ({packed_revision(packed[code])})")
            skipped.setdefault(code, {"article_code": code, "revision": revision,
                                      "why": f"แพ็คไปแล้ว ({packed_revision(packed[code])} ชุดแจกเดิมหรือเก่ากว่า) "
                                             "ถ้าจะทำใหม่ให้แจกงานรอบใหม่ที่ 02-0"})
            # the job's images of this revision belong to the packed round too (read_job refuses two dispatches of
            # one revision in a job): keep them from overwriting a newer round's images (CC 1 Dec 2026, A1)
            decided[(code, revision)] = False
            continue
        folder = stash.packets / code / revision
        if (code, revision) not in decided:
            marker = folder / DISPATCH
            try:
                held = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else None
            except (OSError, ValueError):
                held = {"digest": "unreadable", "created_at": ""}  # a cut marker: treat the stashed pieces as an older dispatch
            if held and held.get("digest") != mine["digest"]:
                if mine["created_at"] < str(held.get("created_at", "")):  # ISO times of one +07:00 clock compare as text
                    decided[(code, revision)] = False  # an older dispatch than the one in the stash
                else:
                    shutil.rmtree(folder)  # a newer dispatch of this revision: the old pieces do not belong to it
                    stash.drop_images(code, revision)  # nor its images (same names, other bytes)
                    held = None
            if decided.get((code, revision)) is not False:
                decided[(code, revision)] = True
                if held is None:
                    folder.mkdir(parents=True, exist_ok=True)
                    temp = marker.with_name(DISPATCH + ".tmp")
                    temp.write_bytes(json.dumps(mine, ensure_ascii=False).encode("utf-8"))
                    os.replace(temp, marker)
        if not decided[(code, revision)]:
            ignored.append(f"{label}: ชุดแจกเก่ากว่าที่มีในคลัง")
            continue
        os.utime(folder / DISPATCH)
        added += write(folder / f"{kind}__{re.sub(r'[^0-9A-Za-z-]', '_', topic)}.md", row["data"])
        touched.add(code)
    for name, data in sorted(images.items()):
        code = name.split("_", 1)[0]
        found = image_revision(code, name) if CODE.fullmatch(code) else None
        if found is None:
            continue  # not a port image of a side: nothing in the packer asks for it
        state = decided.get((code, f"R{found:03d}"))
        if state is False:
            ignored.append(f"{name}: ชุดแจกเก่ากว่าที่มีในคลัง")  # its side came from an older dispatch too
            continue
        # an image names no dispatch: a side of a new round taken in this job (state True) vouches for it, and so
        # does a round of that revision waiting in the stash (its marker exists only until the round is packed);
        # otherwise the packed revision decides
        marker = stash.packets / code / f"R{found:03d}" / DISPATCH
        try:  # a marker left behind by a packed round (a locked file on Windows) is not a waiting round
            held = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else None
            waiting = isinstance(held, dict) and not already_packed(
                packed.get(code), f"R{found:03d}", {"digest": str(held.get("digest", "")),
                                                     "created_at": str(held.get("created_at", ""))})
        except (OSError, ValueError):
            waiting = False
        if state is not True and not waiting and found <= number(packed_revision(packed.get(code))):
            ignored.append(f"{name}: แพ็คไปแล้ว ({packed_revision(packed[code])})")
            continue
        added += write(stash.files / guard.safe_name(name, "file name"), data)
        touched.add(code)
    return touched, {"added": added, "ignored": ignored, "skipped": list(skipped.values())}


# --- status board --------------------------------------------------------------------------------
def board_file(job):
    """The editable Note of this job named BOARD (a file inside _note/), or None."""
    ports = json.loads((job / "ports.json").read_text(encoding="utf-8"))
    note = (ports.get("notes") or {}).get(BOARD)
    if not note or not note.get("editable"):
        return None
    path = (job / note["file"]).resolve()
    return path if (job / "_note").resolve() in path.parents else None


def board_rows(result, now):
    """{article code: board line} for what this round packed, still waits for, or could not pack."""
    rows = {}
    for item in result.get("waiting") or []:
        code, revision = item.get("article_code"), item.get("revision")
        if code and revision:
            rows.setdefault(code, [revision, []])[1].append(f"{item.get('topic', '?')} {item.get('side', '?')}")
    rows = {code: f"{code} {revision} | รอ | ขาด {len(parts)} ชิ้น: {', '.join(parts[:12])}{' …' if len(parts) > 12 else ''} | {now}"
            for code, (revision, parts) in rows.items()}
    for item in result.get("errors") or []:
        if item.get("article_code") and item.get("revision"):
            text = " ".join(str(item.get("error", "")).split())[:160]
            rows[item["article_code"]] = f"{item['article_code']} {item['revision']} | ผิดพลาด | {text} | {now}"
    for item in result.get("articles") or []:
        code = item["article_code"]
        rows[code] = (f"{code} {item['revision']} | แพ็คแล้ว | {item.get('topics')} หัวข้อ {item.get('images')} ภาพ "
                      f"ส่งออก {len(item.get('sent') or [])} ไฟล์ | {now}")
    for item in result.get("warnings") or []:  # packed, but its record could not be written: show it
        text = " ".join(str(item.get("warning", "")).split())[:160]
        rows[item["article_code"]] = f"{item['article_code']} {item['revision']} | เตือน | {text} | {now}"
    for item in (result.get("stash") or {}).get("skipped") or []:  # only when nothing else of the article happened
        if item.get("article_code") and item["article_code"] not in rows:
            rows[item["article_code"]] = f"{item['article_code']} {item['revision']} | ข้าม | {item['why']} | {now}"
    return rows


def update_board(path, result, now):
    """Put this round's lines on the board: an article's line is replaced where it stands (and left alone when only
    the time would change), new articles go under the last line, everything else in the Note stays as it is."""
    rows = board_rows(result, now)
    if not rows:
        return
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    out, seen = [], set()
    for line in text.split("\n"):
        code = line.split(" ", 1)[0] if ROW.match(line) else None
        if code not in rows:
            out.append(line)
        elif code not in seen:  # a second line of the same article is dropped
            seen.add(code)
            out.append(line if line.rsplit(" | ", 1)[0] == rows[code].rsplit(" | ", 1)[0] else rows[code])
    new = [row for code, row in rows.items() if code not in seen]
    marks = [at for at, line in enumerate(out) if ROW.match(line)]
    if marks:
        out[marks[-1] + 1:marks[-1] + 1] = new
    else:
        while out and not out[-1].strip():
            out.pop()
        out += new + [""]
    marks = [at for at, line in enumerate(out) if ROW.match(line)]
    for at in marks[:max(len(marks) - BOARD_ROWS, 0)][::-1]:
        del out[at]  # over the limit: the lines highest on the board go first
    if "\n".join(out) != text or path.read_bytes() != text.encode("utf-8"):
        path.write_bytes("\n".join(out).encode("utf-8"))


# --- run -----------------------------------------------------------------------------------------
def pack_one(stash, code, job):
    """`box.py pack` over one article's stashed pieces: (exit code, result)."""
    view = stash.view(code)
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            got = box.main(["pack", "--in", str(view), "--out", str(job / "out")])
        return got, json.loads(out.getvalue())
    finally:
        shutil.rmtree(stash.views, ignore_errors=True)


def pack(job, stash_root):
    """(exit code, result dict)."""
    job_in = job / "in"  # the ANVIL worker always puts the input ports in <job>/in/
    try:
        box.require_box_port(job / "out", box.PORT_DEFAULTS["bundle"], "nothing was taken in")
        stash = Stash(stash_root)
        rows, images = read_job(job_in) if box.long_path(job_in).is_dir() else ({}, {})
        result = {"status": "waiting", "articles": [], "waiting": [], "superseded": [], "errors": []}
        with stash.locked():
            stash.expire()
            touched, taken = take_in(stash, rows, images)
            for code in sorted(touched):
                got, one = pack_one(stash, code, job)
                if got == 2:
                    revisions = stash.revisions(code)
                    result["errors"].append({"article_code": code, "revision": revisions[-1] if revisions else None,
                                             "error": one.get("error", "")})
                    continue
                result["articles"] += one.get("articles") or []
                result["waiting"] += one.get("waiting") or []
                result["superseded"] += one.get("superseded") or []
            # forget only once every article of the job is through: a failure above ends the job with 2, ANVIL
            # throws its out/ away and tries again, and the stash still holds what that retry has to pack
            for item in result["articles"]:
                try:
                    stash.forget(item["article_code"], item["revision"])
                except Exception as error:  # the article is packed and goes out: a stash that could not be tidied
                    result.setdefault("warnings", []).append({  # must not fail the job and lose it
                        "article_code": item["article_code"], "revision": item["revision"],
                        "warning": f"แพ็คแล้วแต่จดบันทึกไม่สำเร็จ ({type(error).__name__}: {error})"})
    except Exception as error:  # like box.py: every failure is JSON with exit 2, never a traceback
        text = str(error) if isinstance(error, box.ERRORS) else f"{type(error).__name__}: {error}"
        return 2, {"status": "error", "error": text}
    result["stash"] = {"folder": box.plain(stash.root), **taken}
    if result["articles"]:
        result["status"] = "published"
        return 0, result
    if result["errors"]:
        result["status"] = "error"
        result["error"] = "; ".join(f"{item['article_code']}: {item['error']}" for item in result["errors"])
        return 2, result
    result["message"] = box.received.QC_WAIT_MESSAGE
    return WAITING, result


def main(job=None, now=None, stash=None):
    job = Path(job or ".")
    code, result = pack(job, stash or Stash.default())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    try:
        path = board_file(job)
        if path is not None:
            update_board(path, result, now or datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"))
    except Exception as error:  # the board is a convenience: it must never fail or change a pack
        print(f"board not updated: {type(error).__name__}: {error}", file=sys.stderr)
    return 0 if code == WAITING else code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
