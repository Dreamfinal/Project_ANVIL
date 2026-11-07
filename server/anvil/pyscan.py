"""Which Python packages a box's scripts need, and which ones a machine has.

A box's scripts are scanned for `import` lines: names that are not in Python's standard library and not
one of the box's own scripts are packages the machine must have. Jobs of the box then only go to
machines that have them (tag `py:<name>`, see compile.py and queue.claim).
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import PurePath

STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}
NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
IMPORT_LINE = re.compile(r"^\s*(?:from\s+([A-Za-z_][\w.]*)\s+import|import\s+([A-Za-z_][\w.]*(?:\s*,\s*[A-Za-z_][\w.]*)*))", re.M)

# import name → what to install with pip, for the usual packages whose names differ
PIP_NAMES = {
    "PIL": "pillow", "cv2": "opencv-python", "yaml": "pyyaml", "bs4": "beautifulsoup4", "sklearn": "scikit-learn",
    "docx": "python-docx", "pptx": "python-pptx", "fitz": "pymupdf", "dotenv": "python-dotenv", "dateutil": "python-dateutil",
    "Crypto": "pycryptodome", "googleapiclient": "google-api-python-client", "jwt": "pyjwt", "magic": "python-magic",
    "serial": "pyserial", "usb": "pyusb", "win32api": "pywin32", "win32com": "pywin32", "skimage": "scikit-image",
}


def pip_name(module: str) -> str:
    return PIP_NAMES.get(module, module)


def _catches_import_error(handler: ast.ExceptHandler) -> bool:
    t = handler.type
    if t is None:
        return True
    names = [t] if not isinstance(t, ast.Tuple) else list(t.elts)
    return any(isinstance(n, ast.Name) and n.id in ("ImportError", "ModuleNotFoundError", "Exception", "BaseException")
               for n in names)


def _imports(source: str) -> set[str]:
    """Top-level module names imported for real. Imports guarded by `try: ... except ImportError` are optional
    (the script copes without them) and are skipped."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        found = set()
        for m in IMPORT_LINE.finditer(source):
            for part in (m.group(1) or m.group(2) or "").split(","):
                found.add(part.strip().split(".")[0])
        return found
    optional: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and any(_catches_import_error(h) for h in node.handlers):
            for inner in node.body:
                optional.update(id(n) for n in ast.walk(inner))
    found = set()
    for node in ast.walk(tree):
        if id(node) in optional:
            continue
        if isinstance(node, ast.Import):
            found.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            found.add(node.module.split(".")[0])
    return found


def needed_packages(sources: dict[str, str]) -> list[str]:
    """{script name: source} → sorted package names (import names) the machine must have."""
    local = {PurePath(n).stem for n in sources}
    found: set[str] = set()
    for src in sources.values():
        found |= _imports(src)
    return sorted(n for n in found if n and NAME.match(n) and n not in STDLIB and n not in local)


def installed_packages() -> list[str]:
    """Import names this Python can load that are not part of the standard library (used by the worker)."""
    import pkgutil
    names = {m.name for m in pkgutil.iter_modules()}
    try:
        from importlib.metadata import packages_distributions
        names |= set(packages_distributions())
    except Exception:
        pass
    return sorted(n for n in names if NAME.match(n) and not n.startswith("_") and n not in STDLIB)
