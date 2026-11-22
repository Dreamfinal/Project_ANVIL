"""The installer for a team member's machine (phase 7 item 4; design: docs/DESIGN-phase7.md sections 4 and 8).

One .cmd file, made by the owner's Server for one member (asked from the team web, "⬇ โหลดตัวติดตั้ง"):
  - a few plain lines for cmd.exe that start PowerShell on the rest of the same file (installer.ps1)
  - the owner's address, the Server's id, a fresh one-time worker ticket, the member's name and pairing code
What it does on the member's machine (asking before anything is installed):
  1. Python 3.10+ (winget, from python.org) if there is none
  2. checks the address is the owner's ANVIL Server (/api/health, same server_id) before sending the ticket; when
     it does not answer (the owner's tunnel opened again since), the new address from the signed Sheet (finder)
  3. the Worker's files from the owner's Server (worker_kit) into %LOCALAPPDATA%\\ANVIL-Worker
  4. Codex CLI (Node.js + npm @openai/codex) if missing and wanted, then `codex login` that the member does
     themselves in their own browser (the installer never sees a password)
  5. a desktop shortcut "เปิดเครื่องรับงาน ANVIL" (and starting with Windows, if wanted)
  6. starts the Worker with the ticket: it joins, shows the same pairing code, waits for the owner's approval
"""

from __future__ import annotations

import ast
import base64
import hashlib
import io
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARKER = "##ANVIL-PS##"

# What goes into a kit is found from the files themselves, every time (owner 18 Nov 2026, a member's machine stopped
# at "No module named 'anvil.memory_rules'"): a hand-written list stayed in the Server's memory from when it started
# while the files were read new from disk, so compile.py went out wanting a module the old list did not have. Now the
# kit follows every `from .x import` (and `from . import x`) from its start file, the ones inside functions too
# (docstore.py, which worker.py loads only for 📄 คลังเอกสาร, was never in the old list). A module that is asked
# for but not on disk stops the kit (KitIncomplete): a member gets told why, never files that will not start.
# Only files a module reads beside itself (Path(__file__).with_name(...)) are listed by hand: no import points at them.
KIT_START = "worker.py"                  # what run_worker.py imports
KIT_DATA = ["discovery_keys.json"]       # discovery.KEYS_FILE
FINDER_START = "discovery.py"            # what FINDER_MAIN imports
FINDER_DATA = ["discovery_keys.json"]


class KitIncomplete(RuntimeError):
    """A Worker file asks for a module that is not here: no kit goes out until it is (the message is for people)."""


def _imports(path: Path) -> set[str]:
    """The anvil modules one file imports, by file name (relative imports, and absolute `anvil.x` ones)."""
    names: set[str] = set()
    for n in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
        if isinstance(n, ast.ImportFrom):
            if n.level == 1:
                mods = [n.module] if n.module else [a.name for a in n.names]
            elif n.level == 0 and n.module and n.module.split(".")[0] == "anvil":
                mods = [n.module.split(".", 1)[1]] if "." in n.module else [a.name for a in n.names]
            elif n.level > 1:
                raise KitIncomplete(f"{path.name} บรรทัด {n.lineno} เรียกไฟล์นอกโฟลเดอร์ anvil ซึ่งไม่ได้ไปกับชุดโปรแกรม")
            else:
                continue
        elif isinstance(n, ast.Import):
            mods = [a.name.split(".", 1)[1] for a in n.names if a.name.startswith("anvil.")]
        else:
            continue
        names.update(m.split(".")[0] + ".py" for m in mods)
    return names


def _follow(base: Path, start: str, data: list[str]) -> list[str]:
    """Every file (names in `base`) the start file needs: __init__.py, what it imports and what those import, and
    `data`. Raises KitIncomplete, naming each missing file and who asked for it."""
    missing = [f for f in ("__init__.py", start) if not (base / f).is_file()]
    need = {"__init__.py", start} - set(missing)
    todo = sorted(need)
    while todo:
        name = todo.pop()
        for m in sorted(_imports(base / name)):
            if m in need:
                continue
            if (base / m).is_file():
                need.add(m)
                todo.append(m)
            else:
                missing.append(f"{m} (ที่ {name} เรียกใช้)")
    missing += [f"{d} (ไฟล์ข้อมูลที่ต้องไปด้วย)" for d in data if not (base / d).is_file()]
    if missing:
        raise KitIncomplete("ชุดโปรแกรมเครื่องรับงานยังไม่ครบ ขาดไฟล์ " + ", ".join(missing)
                            + " · ให้หัวหน้าตรวจไฟล์ในโฟลเดอร์ server/anvil ก่อน แล้วค่อยโหลดใหม่")
    return sorted(need) + sorted(set(data))


def kit_files() -> list[str]:
    """The files in anvil/ that a Worker needs now (read from disk each time; see KIT_START)."""
    return _follow(HERE, KIT_START, KIT_DATA)


LAUNCHER = """@echo off
rem ANVIL: installer for a team member's machine. The part below the marker is PowerShell (UTF-8).
setlocal
set "ANVIL_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:ANVIL_SELF,[Text.Encoding]::UTF8); $i=$t.IndexOf('##ANVIL-PS'+'##'); iex $t.Substring($i)"
set "ANVIL_RC=%ERRORLEVEL%"
if not defined ANVIL_INSTALL_YES pause
exit /b %ANVIL_RC%
"""


# The kit's version (phase 7 item 130, owner 18 Nov 2026: "ตัวรันในเครื่องน้องๆ ต้องติดตั้งใหม่ทุกครั้งที่มีอัพเดท ... ถ้ามันมี
# แจ้งเตือนว่าต้องอัพเดทก่อน พอกดปุ่มปุ๊บ มันจะอัพเดทได้เลย"): a hash of the files themselves, so it changes whenever
# they do, with no number to remember to raise. It goes into the kit as anvil/kit_version.txt; the member's Worker
# sends it with each claim (X-Anvil-Kit) and the Server tells which machines are behind.
VERSION_FILE = "kit_version.txt"
# (the paths watched, their stamp, the kit's files or why there is no kit, the version): kit_version runs on every
# claim, so the files are read again only when a watched one changed. The folder itself is watched too: a file
# added or removed there changes its time, so a module that was missing is seen when it arrives.
_kit_cache: tuple[list[Path], tuple, list[tuple[Path, str]] | KitIncomplete, str] | None = None


def _stamp(paths: list[Path]) -> tuple:
    out = []
    for p in paths:
        try:
            st = p.stat()
            out.append((st.st_mtime_ns, st.st_size))
        except OSError:
            out.append(None)
    return tuple(out)


def _kit() -> tuple[list[tuple[Path, str]] | KitIncomplete, str]:
    """The kit's files (or why there is no kit) and its version, as the files on disk are now: the Server is not
    restarted for a Worker change, so nothing here is kept from when it started."""
    global _kit_cache
    if _kit_cache and _stamp(_kit_cache[0]) == _kit_cache[1]:
        return _kit_cache[2], _kit_cache[3]
    # watched: the folder, and every file that was read (while the kit is incomplete: every .py, as any may be fixed)
    watch = [HERE, HERE.parent / "run_worker.py", *sorted(HERE.glob("*.py")), *(HERE / d for d in KIT_DATA)]
    stamp = _stamp(watch)
    try:
        sources: list[tuple[Path, str]] | KitIncomplete = (
            [(HERE.parent / "run_worker.py", "run_worker.py")] + [(HERE / f, f"anvil/{f}") for f in kit_files()])
    except KitIncomplete as e:
        sources = e
    h = hashlib.sha256()
    if isinstance(sources, KitIncomplete):
        h.update(b"incomplete\0" + str(sources).encode("utf-8"))  # not a version any machine has, nor will get
    else:
        for p, name in sources:
            h.update(name.encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    if not isinstance(sources, KitIncomplete):  # complete: only the folder and the kit's own files can change it
        before = dict(zip(watch, stamp))  # the times from before the files were read: a change since is still seen
        watch = [HERE] + [p for p, _ in sources]
        stamp = tuple(before[p] for p in watch)
    _kit_cache = (watch, stamp, sources, h.hexdigest()[:16])
    return sources, _kit_cache[3]


def check_kit() -> None:
    """Raises KitIncomplete when the Worker files on disk now could not make a kit that starts."""
    sources = _kit()[0]
    if isinstance(sources, KitIncomplete):
        raise sources


def kit_version() -> str:
    """The version of the Worker files on this machine now (a hash of the files, so it changes whenever they do)."""
    return _kit()[1]


def worker_kit() -> bytes:
    """run_worker.py and the anvil files a Worker needs, with their version, as one zip (what the installer unpacks
    and what a Worker updates itself from: /api/worker/kit). Raises KitIncomplete instead of a kit that would not
    start."""
    sources, version = _kit()
    if isinstance(sources, KitIncomplete):
        raise sources
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p, name in sources:
            z.write(p, name)
        z.writestr(f"anvil/{VERSION_FILE}", version)
    return buf.getvalue()


# what finds the owner's machine when the address in an installer no longer answers (phase 7 item 107, owner 17 Nov
# 2026, a member's Mac: "ต่อเครื่องหัวหน้าไม่ได้ (https://mixing-picnic-micro-baker.trycloudflare.com)" — the Server had
# been opened again and its tunnel got a new address after the installer was made): the same signed Sheet a Worker
# follows (discovery.locate: the row's Ed25519 signature, "ready", not expired, then /api/health says it is this
# ANVIL), run with the member's Python as `python finder.zip <server_id>`. It prints the address, or why not.
FINDER_MAIN = """import os, sys
from anvil.discovery import locate
try:
    # ANVIL_INSTALL_PRIMARY: tests, an address asked before the Sheet (checked the same way)
    print(locate(expected_id=sys.argv[1], primary=os.environ.get("ANVIL_INSTALL_PRIMARY") or None)["origin"])
except Exception as e:
    print(getattr(e, "message", None) or str(e), file=sys.stderr)
    sys.exit(1)
"""


def finder() -> str:
    """The finder as a zip Python runs directly (__main__.py inside), base64 to put into an installer."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("__main__.py", FINDER_MAIN)
        for f in _follow(HERE, FINDER_START, FINDER_DATA):  # found like the kit's files (see KIT_START)
            z.write(HERE / f, f"anvil/{f}")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def with_python_finder(script: Path) -> str:
    """A script with the shared part that finds (or installs) Python put in at __FIND_PYTHON__: python_find.ps1
    beside a .ps1, python_find.sh beside a .sh (item 189 step 5: the AI tool's installer finds it the same way)."""
    body = script.read_text(encoding="utf-8")
    part = (HERE / ("python_find.ps1" if script.suffix == ".ps1" else "python_find.sh")).read_text(encoding="utf-8")
    if body.count("__FIND_PYTHON__") != 1:
        raise KitIncomplete(f"{script.name} ต้องมี __FIND_PYTHON__ ที่เดียว")
    return body.replace("__FIND_PYTHON__", part.rstrip("\n"))


def _ps(s: str) -> str:
    """inside a PowerShell single-quoted string: no line breaks or control characters, ' doubled"""
    return "".join(ch for ch in str(s) if ch >= " ").replace("'", "''")


def make(server: str, server_id: str, ticket: str, member: str, code: str, sheet: bool) -> bytes:
    """The .cmd for one member: launcher + installer.ps1 with their values. UTF-8 without BOM, CRLF
    (cmd.exe reads the first lines; a BOM would break "@echo off")."""
    body = with_python_finder(HERE / "installer.ps1")
    for k, v in {"__SERVER__": _ps(server), "__SERVER_ID__": _ps(server_id), "__TICKET__": _ps(ticket),
                 "__MEMBER__": _ps(member), "__CODE__": _ps(code), "__SHEET__": "$true" if sheet else "$false",
                 "__FINDER__": finder()}.items():
        body = body.replace(k, v)
    text = LAUNCHER + MARKER + "\n" + body
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


def _sh(s: str) -> str:
    """inside a bash single-quoted string: no line breaks or control characters, ' closed and reopened"""
    return "".join(ch for ch in str(s) if ch >= " ").replace("'", "'\\''")


MAC_FILENAME = "anvil-worker-install.command"  # plain letters: the member types this name in Terminal


def make_mac(server: str, server_id: str, ticket: str, member: str, code: str, sheet: bool) -> bytes:
    """The Mac installer for one member (phase 7 item 9, a member on a Mac): installer_mac.sh with their values,
    UTF-8, LF only. Run in Terminal with bash (a downloaded file is not executable on a Mac)."""
    body = with_python_finder(HERE / "installer_mac.sh")
    for k, v in {"__SERVER__": _sh(server), "__SERVER_ID__": _sh(server_id), "__TICKET__": _sh(ticket),
                 "__MEMBER__": _sh(member), "__CODE__": _sh(code), "__SHEET__": "1" if sheet else "0",
                 "__FINDER__": finder()}.items():
        body = body.replace(k, v)
    return body.replace("\r\n", "\n").encode("utf-8")
