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

import base64
import io
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# everything a Worker imports (standard library only; tests/test_projects.py checks this list is enough)
KIT_FILES = ["__init__.py", "worker.py", "aimodels.py", "compile.py", "panel.py", "secretbox.py", "discovery.py",
             "ed25519.py", "pyscan.py", "discovery_keys.json"]
MARKER = "##ANVIL-PS##"

LAUNCHER = """@echo off
rem ANVIL: installer for a team member's machine. The part below the marker is PowerShell (UTF-8).
setlocal
set "ANVIL_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:ANVIL_SELF,[Text.Encoding]::UTF8); $i=$t.IndexOf('##ANVIL-PS'+'##'); iex $t.Substring($i)"
set "ANVIL_RC=%ERRORLEVEL%"
if not defined ANVIL_INSTALL_YES pause
exit /b %ANVIL_RC%
"""


def worker_kit() -> bytes:
    """run_worker.py and the anvil files a Worker needs, as one zip (what the installer unpacks)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(HERE.parent / "run_worker.py", "run_worker.py")
        for f in KIT_FILES:
            z.write(HERE / f, f"anvil/{f}")
    return buf.getvalue()


# what finds the owner's machine when the address in an installer no longer answers (phase 7 item 107, owner 17 Nov
# 2026, a member's Mac: "ต่อเครื่องหัวหน้าไม่ได้ (https://mixing-picnic-micro-baker.trycloudflare.com)" — the Server had
# been opened again and its tunnel got a new address after the installer was made): the same signed Sheet a Worker
# follows (discovery.locate: the row's Ed25519 signature, "ready", not expired, then /api/health says it is this
# ANVIL), run with the member's Python as `python finder.zip <server_id>`. It prints the address, or why not.
FINDER_FILES = ["__init__.py", "discovery.py", "ed25519.py", "discovery_keys.json"]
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
        for f in FINDER_FILES:
            z.write(HERE / f, f"anvil/{f}")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _ps(s: str) -> str:
    """inside a PowerShell single-quoted string: no line breaks or control characters, ' doubled"""
    return "".join(ch for ch in str(s) if ch >= " ").replace("'", "''")


def make(server: str, server_id: str, ticket: str, member: str, code: str, sheet: bool) -> bytes:
    """The .cmd for one member: launcher + installer.ps1 with their values. UTF-8 without BOM, CRLF
    (cmd.exe reads the first lines; a BOM would break "@echo off")."""
    body = (HERE / "installer.ps1").read_text(encoding="utf-8")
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
    body = (HERE / "installer_mac.sh").read_text(encoding="utf-8")
    for k, v in {"__SERVER__": _sh(server), "__SERVER_ID__": _sh(server_id), "__TICKET__": _sh(ticket),
                 "__MEMBER__": _sh(member), "__CODE__": _sh(code), "__SHEET__": "1" if sheet else "0",
                 "__FINDER__": finder()}.items():
        body = body.replace(k, v)
    return body.replace("\r\n", "\n").encode("utf-8")
