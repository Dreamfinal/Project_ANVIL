"""Pipes one at a time, for the AI tool (phase 7 item 189 step 3; plan: data/เครื่องมือAIทีม/แผนขั้น3.md, checked by Codex).

A pipe never crosses a group's frame (compile.py EDGE_SCOPE): from a box inside a group to a box outside it, the way
goes through ports on the group's edge (ช่องขอบกรุ๊ป). บันไดคิด/lay.py emptied every group's ports and laid the
whole flow again, so asking for one pipe could change others (Codex 21 Nov 2026). Here one pipe changes only itself:

    connect     the pieces missing are added; a group port already there is used again only when the ways through
                it stay what they are (a way out fed by this very source alone · a way in leading to this very end
                alone): a port that leads to B and C does not carry a new pipe meant for B only
    disconnect  the pieces only this pipe uses go; a piece another pipe still goes through stays; a pipe that cannot
                be taken apart from the others is refused, with why
    remove      a box or gate and its pipes

A group port the tool added has an id "tp_…"; one that people made is kept, even left with nothing (Codex: keep
what someone made). Everything works on copies of the room's nodes and edges (toolchange._plan writes nothing);
toolchange.py checks afterwards that every other route of the flow is what it was (compile routes, before / after).

A group port: what goes in by its "to" side comes out of its "from" side (an input: from outside, inward · an
output: from inside, outward), so a way is followed edge after edge through group ports to a box or a gate.
"""

from __future__ import annotations

import random
import string
import time
from typing import Any

TOOL_PORT = "tp_"
Nodes = dict[str, dict[str, Any]]
Edges = dict[str, dict[str, Any]]


class PipeError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def uid(prefix: str) -> str:
    """An id as the screen makes them (editor/src/model.ts uid): prefix _ 6 random + 3 of the time."""
    t = format(int(time.time() * 1000), "x")[-3:]
    return f"{prefix}_{''.join(random.choices(string.ascii_lowercase + string.digits, k=6))}{t}"


def label(nodes: Nodes, nid: str) -> str:
    n = nodes.get(nid) or {}
    return str(n.get("label") or nid)


def port_name(node: dict[str, Any], pid: str) -> str:
    for p in [*(node.get("inputs") or []), *(node.get("outputs") or [])]:
        if p.get("id") == pid:
            return str(p.get("name") or pid)
    return pid


def chain(nodes: Nodes, nid: str) -> list[str | None]:
    """The containers of a node, its own group first, the top of the flow (None) last."""
    out: list[str | None] = []
    seen = set()
    g = nodes[nid].get("parent")
    while g and g in nodes and g not in seen:
        out.append(g)
        seen.add(g)
        g = nodes[g].get("parent")
    return out + [None]


def into(edges: Edges, node: str, port: str) -> list[dict[str, Any]]:
    return [e for e in edges.values() if (e.get("to") or {}).get("node") == node and (e.get("to") or {}).get("port") == port]


def out_of(edges: Edges, node: str, port: str) -> list[dict[str, Any]]:
    return [e for e in edges.values() if (e.get("from") or {}).get("node") == node and (e.get("from") or {}).get("port") == port]


def _edge(a: tuple[str, str], b: tuple[str, str], max_hops: int | None = None) -> dict[str, Any]:
    e = {"id": uid("e"), "from": {"node": a[0], "port": a[1]}, "to": {"node": b[0], "port": b[1]}}
    if max_hops is not None:
        e["maxHops"] = max_hops
    return e


def _only(edges: list[dict[str, Any]], end: tuple[str, str], side: str) -> bool:
    """Exactly one edge, to (side "to") / from (side "from") this end, with no ceiling of its own."""
    return (len(edges) == 1 and edges[0].get("maxHops") is None
            and ((edges[0].get(side) or {}).get("node"), (edges[0].get(side) or {}).get("port")) == end)


def _add_port(nodes: Nodes, g: str, side: str, name: str) -> str:
    pid = uid(TOOL_PORT.rstrip("_"))
    key = "inputs" if side == "in" else "outputs"
    nodes[g] = {**nodes[g], key: [*(nodes[g].get(key) or []), {"id": pid, "name": name}]}
    return pid


def connect(nodes: Nodes, edges: Edges, a: tuple[str, str], b: tuple[str, str], max_hops: int | None,
            looked: list[tuple]) -> list[str]:
    """One pipe from box/gate output a to box/gate input b (nodes and edges are changed in place). Returns the ids of
    the edges added. looked = what was read to decide (toolchange puts it in the scope)."""
    up = chain(nodes, a[0])
    down = chain(nodes, b[0])
    top = next(c for c in up if c in down)
    ups = up[:up.index(top)]  # groups a is inside of and b is not: innermost first
    downs = down[:down.index(top)]  # groups b is inside of and a is not: innermost first
    looked += [("at", *a), ("at", *b)]
    added: list[str] = []
    cur = a
    for g in ups:  # outward: a way out of g fed by cur alone
        looked.append(("ports", g))
        reuse = None
        for p in nodes[g].get("outputs") or []:
            looked.append(("at", g, p["id"]))
            if _only(into(edges, g, p["id"]), cur, "from"):
                reuse = p["id"]
                break
        if reuse is None:
            reuse = _add_port(nodes, g, "out", f"{label(nodes, a[0])} · {port_name(nodes[a[0]], a[1])}")
            e = _edge(cur, (g, reuse))
            edges[e["id"]] = e
            added.append(e["id"])
        cur = (g, reuse)
    nxt = b
    for g in downs:  # inward, from b's own group out: a way into g leading to nxt alone
        looked.append(("ports", g))
        reuse = None
        for p in nodes[g].get("inputs") or []:
            looked.append(("at", g, p["id"]))
            if _only(out_of(edges, g, p["id"]), nxt, "to"):
                reuse = p["id"]
                break
        if reuse is None:
            reuse = _add_port(nodes, g, "in", f"{label(nodes, b[0])} · {port_name(nodes[b[0]], b[1])}")
            e = _edge((g, reuse), nxt)
            edges[e["id"]] = e
            added.append(e["id"])
        nxt = (g, reuse)
    if any(((e.get("to") or {}).get("node"), (e.get("to") or {}).get("port")) == nxt for e in out_of(edges, *cur)):
        raise PipeError(409, "PIPE_EXISTS", f"มีท่อจาก {label(nodes, a[0])} ไป {label(nodes, b[0])} ทางนี้อยู่แล้ว")
    e = _edge(cur, nxt, max_hops)
    edges[e["id"]] = e
    added.append(e["id"])
    return added


def _ways(nodes: Nodes, edges: Edges) -> dict[str, set[tuple[str, str]]]:
    """{edge id: the (from box:port, to box:port) ways that go through it}, every way of the flow."""
    outs: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for e in edges.values():
        f = e.get("from") or {}
        outs.setdefault((f.get("node"), f.get("port")), []).append(e)
    used: dict[str, set[tuple[str, str]]] = {}
    for nid, n in nodes.items():
        if n.get("kind") not in ("box", "gate"):
            continue
        for p in n.get("outputs") or []:
            start = f"{nid}:{p.get('id')}"
            stack = [((nid, p.get("id")), [], frozenset())]
            while stack:
                end, via, seen = stack.pop()
                for e in outs.get(end, []):
                    t = e.get("to") or {}
                    tk = (t.get("node"), t.get("port"))
                    path = via + [e["id"]]
                    if (nodes.get(tk[0]) or {}).get("kind") in ("box", "gate"):
                        for eid in path:
                            used.setdefault(eid, set()).add((start, f"{tk[0]}:{tk[1]}"))
                    elif tk[0] in nodes and tk not in seen:
                        stack.append((tk, path, seen | {tk}))
    return used


def ways(nodes: Nodes, edges: Edges) -> dict[tuple[str, str], set[str]]:
    """{(from box:port, to box:port): the edges of every way between them}, every way of the flow."""
    out: dict[tuple[str, str], set[str]] = {}
    for eid, ws in _ways(nodes, edges).items():
        for w in ws:
            out.setdefault(w, set()).add(eid)
    return out


def paths(nodes: Nodes, edges: Edges, a: tuple[str, str], b: tuple[str, str]) -> list[list[str]]:
    """Every way from a to b, as its edge ids."""
    out = []
    stack = [(a, [], frozenset())]
    while stack:
        end, via, seen = stack.pop()
        for e in out_of(edges, *end):
            t = e.get("to") or {}
            tk = (t.get("node"), t.get("port"))
            if tk == b:
                out.append(via + [e["id"]])
            elif (nodes.get(tk[0]) or {}).get("kind") == "group" and tk not in seen:
                stack.append((tk, via + [e["id"]], seen | {tk}))
    return out


def _ends(e: dict[str, Any]) -> list[tuple[str, str]]:
    return [((e.get(s) or {}).get("node"), (e.get(s) or {}).get("port")) for s in ("from", "to")]


def disconnect(nodes: Nodes, edges: Edges, a: tuple[str, str], b: tuple[str, str], looked: list[tuple]) -> list[str]:
    """That one way from a to b goes; the pieces other ways use stay. Returns the ids of the edges removed.
    Which piece another way uses is decided from every pipe at every port on the way: all of them are read (a pipe
    put into one of those ports after ลอง changes what may go, Codex 21 Nov 2026: then ลองใหม่)."""
    ways = paths(nodes, edges, a, b)
    if not ways:
        raise PipeError(404, "PIPE_NOT_FOUND", f"ไม่มีท่อจาก {label(nodes, a[0])} · {port_name(nodes[a[0]], a[1])} "
                                               f"ไป {label(nodes, b[0])} · {port_name(nodes[b[0]], b[1])}")
    mine = (f"{a[0]}:{a[1]}", f"{b[0]}:{b[1]}")
    used = _ways(nodes, edges)
    gone: set[str] = set()
    for way in ways:
        for eid in way:
            looked.append(("edge", eid))
            looked += [("at", *end) for end in _ends(edges[eid])]
        only = [eid for eid in way if used.get(eid) == {mine}]
        if not only:
            raise PipeError(409, "PIPE_SHARED", f"ถอดท่อ {label(nodes, a[0])} → {label(nodes, b[0])} ไม่ได้โดยไม่ตัดทางอื่น "
                                                "(ทุกช่วงของท่อนี้มีทางอื่นผ่านด้วย) · ให้หัวหน้าแยกท่อบนจอ")
        gone.update(only)
    return _drop(nodes, edges, sorted(gone))


def remove(nodes: Nodes, edges: Edges, nid: str) -> list[str]:
    """A box or a gate, and every pipe at it. Returns the ids of the edges removed."""
    gone = [eid for eid, e in edges.items() if (e.get("from") or {}).get("node") == nid or (e.get("to") or {}).get("node") == nid]
    out = _drop(nodes, edges, gone)
    del nodes[nid]
    return out


def _drop(nodes: Nodes, edges: Edges, gone: list[str]) -> list[str]:
    """These pipes go; then the group ports the tool added that they leave carrying nothing (nothing comes in, or
    nothing goes on) go too, with the pieces left at them, and so on from there: only from what was just taken
    away (Codex 21 Nov 2026: a sweep of the whole flow took a pipe someone left half done in another group).
    People's ports stay."""
    out = list(gone)
    todo = []
    for eid in gone:
        todo += _ends(edges.pop(eid))
    while todo:
        gid, pid = todo.pop()
        g = nodes.get(gid)
        if not g or g.get("kind") != "group" or not str(pid).startswith(TOOL_PORT):
            continue
        key = next((k for k in ("inputs", "outputs") if any(p.get("id") == pid for p in g.get(k) or [])), None)
        if key is None:
            continue
        feeds, leads = into(edges, gid, pid), out_of(edges, gid, pid)
        if feeds and leads:
            continue
        for e in feeds + leads:
            edges.pop(e["id"], None)
            out.append(e["id"])
            todo += [end for end in _ends(e) if end != (gid, pid)]
        nodes[gid] = {**g, key: [x for x in g.get(key) or [] if x.get("id") != pid]}
    return out
