"""ANVIL Server — phase 1 steps 1-2: save/open flow drafts and validate (compile) them.

Run: python -m anvil.api   (listens on 127.0.0.1:8790)
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException

from . import __version__
from .compile import compile_flow

ROOT = Path(__file__).resolve().parents[2]
FLOW_DIR = Path(os.environ.get("ANVIL_FLOW_DIR", ROOT / "data" / "flows"))
NAME_RE = re.compile(r"^[0-9A-Za-z฀-๿ _.-]{1,64}$")
MAX_FLOW_BYTES = 8 * 1024 * 1024

app = FastAPI(title="ANVIL", version=__version__)


def _path(name: str) -> Path:
    if not NAME_RE.match(name) or name.strip(" .") != name or ".." in name:
        raise HTTPException(400, "ชื่อผังใช้ได้เฉพาะตัวอักษรไทย อังกฤษ ตัวเลข ช่องว่าง - _ . ยาวไม่เกิน 64 ตัว")
    return FLOW_DIR / f"{name}.json"


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "service": "anvil", "version": __version__}


@app.get("/api/flows")
def list_flows() -> list[dict[str, Any]]:
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for p in sorted(FLOW_DIR.glob("*.json"), key=lambda q: q.stat().st_mtime, reverse=True):
        items.append({"name": p.stem,
                      "updated_at": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(),
                      "bytes": p.stat().st_size})
    return items


@app.get("/api/flows/{name}")
def get_flow(name: str) -> dict[str, Any]:
    p = _path(name)
    if not p.exists():
        raise HTTPException(404, "ไม่พบผังนี้")
    return json.loads(p.read_text(encoding="utf-8"))


@app.put("/api/flows/{name}")
def save_flow(name: str, flow: dict[str, Any] = Body(...)) -> dict[str, Any]:
    p = _path(name)
    data = json.dumps(flow, ensure_ascii=False, indent=2).encode("utf-8")
    if len(data) > MAX_FLOW_BYTES:
        raise HTTPException(413, "ผังใหญ่เกิน 8 MB")
    result = compile_flow(flow)
    if any(i["code"] in ("NOT_OBJECT", "SCHEMA", "SHAPE") for i in result["issues"]):
        raise HTTPException(422, "ไฟล์ผังไม่ใช่รูปแบบ anvil-flow/1")
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=FLOW_DIR, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return {"saved": name, "bytes": len(data), "ok": result["ok"], "issues": len(result["issues"])}


@app.post("/api/compile")
def compile_endpoint(flow: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return compile_flow(flow)


def main() -> None:
    import uvicorn

    host = os.environ.get("ANVIL_HOST", "127.0.0.1")
    port = int(os.environ.get("ANVIL_PORT", "8790"))
    uvicorn.run("anvil.api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
