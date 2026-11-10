"""The installer for a team member's machine (phase 7 item 4; design: docs/DESIGN-phase7.md sections 4 and 8).

One .cmd file, made by the owner's Server for one member (asked from the team web, "⬇ โหลดตัวติดตั้ง"):
  - a few plain lines for cmd.exe that start PowerShell on the rest of the same file (installer.ps1)
  - the owner's address, the Server's id, a fresh one-time worker ticket, the member's name and pairing code
What it does on the member's machine (asking before anything is installed):
  1. checks the address is the owner's ANVIL Server (/api/health, same server_id) before sending the ticket
  2. Python 3.10+ (winget, from python.org) if there is none
  3. the Worker's files from the owner's Server (worker_kit) into %LOCALAPPDATA%\\ANVIL-Worker
  4. Codex CLI (Node.js + npm @openai/codex) if missing and wanted, then `codex login` that the member does
     themselves in their own browser (the installer never sees a password)
  5. a desktop shortcut "เปิดเครื่องรับงาน ANVIL" (and starting with Windows, if wanted)
  6. starts the Worker with the ticket: it joins, shows the same pairing code, waits for the owner's approval
"""

from __future__ import annotations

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


def _ps(s: str) -> str:
    """inside a PowerShell single-quoted string: no line breaks or control characters, ' doubled"""
    return "".join(ch for ch in str(s) if ch >= " ").replace("'", "''")


def make(server: str, server_id: str, ticket: str, member: str, code: str, sheet: bool) -> bytes:
    """The .cmd for one member: launcher + installer.ps1 with their values. UTF-8 without BOM, CRLF
    (cmd.exe reads the first lines; a BOM would break "@echo off")."""
    body = (HERE / "installer.ps1").read_text(encoding="utf-8")
    for k, v in {"__SERVER__": _ps(server), "__SERVER_ID__": _ps(server_id), "__TICKET__": _ps(ticket),
                 "__MEMBER__": _ps(member), "__CODE__": _ps(code), "__SHEET__": "$true" if sheet else "$false"}.items():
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
                 "__MEMBER__": _sh(member), "__CODE__": _sh(code), "__SHEET__": "1" if sheet else "0"}.items():
        body = body.replace(k, v)
    return body.replace("\r\n", "\n").encode("utf-8")
