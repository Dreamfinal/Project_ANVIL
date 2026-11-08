"""Secrets kept on disk (worker keys, the server's join / admin tokens).

The Codex sandbox can read every file on the machine (phase 3, 3.6), so on Windows a secret is kept
DPAPI-protected for the current user: tested 7 Nov 2026, the sandbox can open the file but cannot
unprotect the data. Elsewhere the file is readable by this user only (mode 600).

A Python box (type 2) has no sandbox and runs with the machine's own rights, so it can unprotect these
like any program of this user can (phase 3, 3.5 / 7.10: turning a worker on means trusting the flows).
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any


def dpapi(data: bytes, protect: bool, label: str = "ANVIL") -> bytes:
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    src, out = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    crypt = ctypes.windll.crypt32
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    # 0x1 = CRYPTPROTECT_UI_FORBIDDEN
    ok = fn(ctypes.byref(src), label if protect else None, None, None, None, 0x1, ctypes.byref(out))
    if not ok:
        raise OSError(ctypes.GetLastError(), "DPAPI ใช้ไม่ได้")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def seal(text: str, label: str = "ANVIL") -> dict[str, str]:
    """A secret as it is stored: {"dpapi": ...} on Windows, {"plain": ...} elsewhere (file mode 600)."""
    if os.name == "nt":
        return {"dpapi": base64.b64encode(dpapi(text.encode("utf-8"), True, label)).decode("ascii")}
    return {"plain": text}


def reveal(doc: dict[str, str]) -> str:
    if "dpapi" in doc:
        return dpapi(base64.b64decode(doc["dpapi"]), False).decode("utf-8")
    return doc["plain"]


_store_lock = __import__("threading").Lock()


def store_get(path: Path, name: str) -> str | None:
    """One secret from a store file ({name: sealed}), or None."""
    with _store_lock:
        store = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return reveal(store[name]) if name in store else None


def store_put(path: Path, name: str, value: str | None) -> None:
    """Set (or with None, remove) one secret in a store file, keeping the others."""
    with _store_lock:
        store = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if value is None:
            store.pop(name, None)
        else:
            store[name] = seal(value, f"ANVIL {name}")
        write_private(path, store)


def write_private(path: Path, doc: dict[str, Any]) -> None:
    """Write a JSON file atomically, readable by this user only where the OS allows it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    if os.name != "nt":
        os.chmod(tmp, 0o600)
    os.replace(tmp, path)
