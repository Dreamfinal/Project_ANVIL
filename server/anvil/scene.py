"""🏭 The 3D industrial estate (phase 8 item 273, owner 14 Dec 2026: "โหมด 3d เห็นเป็นนิคมอุตสาหกรรม … เห็นสายพานวิ่ง เห็น
agent ประจำสถานีกำลังทำงาน"): what the walk-in view of a factory is drawn from. Reading only, two small answers:

- plan: where the boxes, gates, groups and pipes stand, with none of their work (no AGENTS.md, prompt or file), so the
  team web gets a factory of 1.5 MB as a few tens of KB
- live: which boxes have work in hand now, over every run of the factory that still goes. The run bar watches one run
  (queue.live_view); someone walking in has picked none.
"""

from __future__ import annotations

from typing import Any

from pymongo.database import Database

from . import queue as q
from . import store

# what of a gate's settings the picture shows: which kind it is, open or shut, its colour, where it sends
GATE_SHOWN = ("type", "mode", "open", "color", "factory")
NODE_SHOWN = ("id", "kind", "parent", "label", "detail", "x", "y", "w", "h", "collapsed")
NEWEST_RUNS = 5  # runs looked at besides the ones with work: the last job of a run that just ended still shows


def plan(name: str, doc: dict[str, Any]) -> dict[str, Any]:
    """The factory as drawn: places, names, ports, pipes. 🏷 stickers stay on the board."""
    nodes = []
    for n in doc.get("nodes") or []:
        if n.get("kind") not in ("box", "group", "gate"):
            continue
        out = {k: n[k] for k in NODE_SHOWN if n.get(k) is not None}
        out["inputs"] = [{"id": p["id"], "name": p.get("name") or ""} for p in n.get("inputs") or []]
        out["outputs"] = [{"id": p["id"], "name": p.get("name") or ""} for p in n.get("outputs") or []]
        if n["kind"] == "box":
            ex = n.get("executor") or {}
            out["work"] = {"type": ex.get("type") or "passthrough", "role": ex.get("role") or "work",
                           "agent": (ex.get("agent") or {}).get("name")}
        if n["kind"] == "gate":
            g = n.get("gate") or {}
            out["gate"] = {k: g[k] for k in GATE_SHOWN if g.get(k) is not None}
        nodes.append(out)
    shown = {n["id"] for n in nodes}
    edges = [{"id": e["id"], "from": e["from"], "to": e["to"]} for e in doc.get("edges") or []
             if e["from"]["node"] in shown and e["to"]["node"] in shown]
    return {"name": name, "nodes": nodes, "edges": edges}


def live(db: Database, name: str) -> dict[str, Any]:
    """{boxes: {id: {ready, doing}}, claimed, recent, workers}: the last three as in a run's own live picture."""
    f = store.for_flow(db, name, create=False)
    if f is None:  # a factory nothing ever ran in
        return {"boxes": {}, "claimed": {}, "recent": [], "workers": {}}
    boxes: dict[str, dict[str, int]] = {}
    runs: set[str] = set()
    for row in f.jobs.aggregate([{"$match": {"status": {"$in": ["READY", "CLAIMED"]}}},
                                 {"$group": {"_id": {"box": "$box", "status": "$status"}, "n": {"$sum": 1},
                                             "runs": {"$addToSet": "$run_id"}}}]):
        at = boxes.setdefault(row["_id"]["box"], {"ready": 0, "doing": 0})
        at["ready" if row["_id"]["status"] == "READY" else "doing"] = row["n"]
        runs.update(row["runs"])
    runs.update(r["_id"] for r in f.runs.find({}, {"_id": 1}).sort("created_at", -1).limit(NEWEST_RUNS))
    return {"boxes": boxes, **q.live_of(f, sorted(runs))}
