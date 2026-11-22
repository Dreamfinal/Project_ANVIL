"""🧰 The AI tool's zip for one team member (phase 7 item 189 step 5 · plan: data/เครื่องมือAIทีม/แผนขั้น5.md, Codex
passed it 22 Nov 2026). The team web's "โหลดชุดเครื่องมือ AI" (POST /api/team/tool/kit).

One zip for Windows and Mac. Every file is the same for everyone except เริ่ม.json, which carries this member's
one-time tool ticket (members.new_tool_ticket, 7 days) with the owner's address and Server id: the scripts never
change per member (unlike the worker installer, installer.py, whose values are written into the script), so what is
tested is what goes out. The scripts only find Python (python_find.ps1 / .sh, shared with the worker installer) and
hand over to `anvil_mcp.py --setup` / `--uninstall`, which does the rest the same way on both systems.
"""

from __future__ import annotations

import base64
import io
import json
import zipfile
from pathlib import Path

from .installer import LAUNCHER, MARKER, KitIncomplete, finder, with_python_finder

TOOL_DIR = Path(__file__).resolve().parent.parent / "aitool"
KIT_NAME = "ANVIL-AI-tool"  # the zip and the folder in it: plain letters, a Mac member types it in Terminal
START_FILE = "เริ่ม.json"
# (name in the zip, file in aitool/): the same for every member
PLAIN = [("anvil_mcp.py", "anvil_mcp.py"), ("คู่มือ-AI.md", "คู่มือ-AI.md"), ("อ่านก่อน-สำหรับคน.md", "อ่านก่อน-สำหรับคน.md")]
WINDOWS = {"setup": "ติดตั้ง-Windows.cmd", "uninstall": "ถอนการติดตั้ง-Windows.cmd"}
MAC = {"setup": "ติดตั้ง-Mac.command", "uninstall": "ถอนการติดตั้ง-Mac.command"}


def check_files() -> None:
    """Raises KitIncomplete when a file of the zip is not on disk (before a ticket is made for it)."""
    need = [TOOL_DIR / f for _, f in PLAIN] + [TOOL_DIR / "install.ps1", TOOL_DIR / "install_mac.sh"]
    missing = [p.name for p in need if not p.is_file()]
    if missing:
        raise KitIncomplete("ชุดเครื่องมือ AI ยังไม่ครบ ขาดไฟล์ " + ", ".join(missing)
                            + " · ให้หัวหน้าตรวจโฟลเดอร์ server/aitool ก่อน แล้วค่อยโหลดใหม่")


def windows_script(mode: str) -> bytes:
    """ติดตั้ง / ถอนการติดตั้ง for Windows: the worker installer's launcher (cmd.exe runs PowerShell on the rest of the
    same file) + install.ps1. UTF-8 without BOM, CRLF (a BOM would break "@echo off")."""
    body = with_python_finder(TOOL_DIR / "install.ps1").replace("__MODE__", mode)
    text = LAUNCHER.replace("installer for a team member's machine", "the AI tool's installer") + MARKER + "\n" + body
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


def mac_script(mode: str) -> bytes:
    """ติดตั้ง / ถอนการติดตั้ง for a Mac (bash, LF only)."""
    return with_python_finder(TOOL_DIR / "install_mac.sh").replace("__MODE__", mode).replace("\r\n", "\n").encode("utf-8")


def make_kit(server: str, server_id: str, sheet: bool, ticket: str, member: str, member_id: str) -> bytes:
    """The zip: one folder KIT_NAME with the scripts, the tool, its two guides, the finder and เริ่ม.json · member_id
    (it never changes, unlike the name): the installer goes on with a key on the machine only when it is this
    member's (Codex 22 Nov 2026: a kit of B on a machine with A's key installed A)."""
    check_files()
    start = {"server": server, "server_id": server_id, "sheet": sheet, "ticket": ticket, "member": member,
             "member_id": member_id}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        def put(name: str, data: bytes, run: bool = False) -> None:
            info = zipfile.ZipInfo(f"{KIT_NAME}/{name}", date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100755 if run else 0o100644) << 16  # a Mac keeps the scripts runnable
            z.writestr(info, data)
        for mode in ("setup", "uninstall"):
            put(WINDOWS[mode], windows_script(mode))
            put(MAC[mode], mac_script(mode), run=True)
        for name, src in PLAIN:
            put(name, (TOOL_DIR / src).read_bytes())
        put("finder.zip", base64.b64decode(finder()))
        put(START_FILE, json.dumps(start, ensure_ascii=False, indent=2).encode("utf-8"))
    return buf.getvalue()
