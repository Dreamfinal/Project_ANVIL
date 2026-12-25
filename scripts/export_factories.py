"""Export every factory's design out of the running Server into plain files, so the work outlives the database.

For each factory on this machine's list: the flow (boxes, gates, pipes), its Agent library with every file an
Agent points to (rules, forms, scripts, examples: fetched from the Server's file store by sha256), its Notes,
and its run presets. No run history, no pieces, no memory buckets, no members, no machines, no keys: what a
person needs to see or rebuild the factory, nothing that belongs to one run or one person.

    server/.venv/Scripts/python.exe -X utf8 scripts/export_factories.py <output folder>

Read only: the Server and the database are not changed. Owner 26 Dec 2026 (before the set-zero and the push).
"""
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8790"
BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def get(path: str, body: dict | None = None):
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
    return raw if path.startswith("/api/blobs/") else json.loads(raw)


def safe(name: str) -> str:
    return BAD.sub("_", name).strip(" .") or "_"


def files_in(x, found: dict) -> None:
    """Every {"sha256": …, "name": …} an Agent's settings point to (rules, schema, scripts, examples …)."""
    if isinstance(x, dict):
        if isinstance(x.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", x["sha256"]):
            found[x["sha256"]] = x.get("name") or x["sha256"]
        for v in x.values():
            files_in(v, found)
    elif isinstance(x, list):
        for v in x:
            files_in(v, found)


def dump(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main(out: Path) -> None:
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty")
    names = sorted(p["name"] for p in get("/api/projects")["projects"])
    summary = []
    for name in names:
        q = urllib.parse.quote(name, safe="")
        d = out / safe(name)
        flow = get(f"/api/flows/{q}")
        dump(d / "flow.json", flow)
        ids = sorted({a["id"] for a in get(f"/api/flows/{q}/agents")["agents"]})
        agents = get(f"/api/flows/{q}/agents/full", {"ids": ids})["agents"] if ids else []
        dump(d / "agents.json", agents)
        found: dict = {}
        files_in(agents, found)
        files_in(flow, found)
        missing = []
        for sha, fname in sorted(found.items()):
            try:
                raw = get(f"/api/blobs/{sha}")
            except Exception:  # noqa: BLE001 — a file the store no longer has is listed, not fatal
                missing.append(sha)
                continue
            assert hashlib.sha256(raw).hexdigest() == sha, (name, sha)
            (d / "files").mkdir(parents=True, exist_ok=True)
            (d / "files" / f"{sha[:12]}_{safe(Path(fname).name)}").write_bytes(raw)
        notes = get(f"/api/flows/{q}/notes")["notes"]
        dump(d / "notes.json", [{k: v for k, v in n.items() if k != "text"} for n in notes])
        for n in notes:
            (d / "notes").mkdir(parents=True, exist_ok=True)
            (d / "notes" / f"{safe(n['name'])}.md").write_text(n.get("text") or "", encoding="utf-8", newline="\n")
        try:
            dump(d / "run-presets.json", get(f"/api/flows/{q}/run-presets"))
        except Exception:  # noqa: BLE001
            pass
        row = {"factory": name, "boxes": len(flow["nodes"]), "pipes": len(flow["edges"]), "agents": len(agents),
               "files": len(found) - len(missing), "files_missing": missing, "notes": len(notes)}
        summary.append(row)
        print(row, flush=True)
    dump(out / "factories.json", summary)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
