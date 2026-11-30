"""ANVIL's own lint (owner 17 Nov 2026: "ออกแบบ API ให้ใช้ผิดได้ยาก" · "Codebase เป็นตัวอย่างที่ Agent จะเลียนแบบ").

Rules that keep the old, easy-to-misuse patterns from spreading. Each rule says what to write instead, so whoever
is told off (a person or an AI agent) can fix it from the message alone. The good examples are named in each rule.

    L1  a route body read by hand (`body: dict = Body(...)`, `body.get(...)`)  → a model in anvil/bodies.py
    L2  a route with no permission check                                       → Depends(require_...) or @open_route
    L3  a team route about one factory / run that never checks it is open     → check_open / open_run / own_run
    L4  a factory's collection read through the central database               → q.on_run / store.for_flow / ...
    L5  a file stored, checked or deleted past anvil/blobs.py                  → blobs.put / have / drop / ...

Code from before these rules is listed in lint_baseline.json. That list may only get shorter: new code that
breaks a rule fails, and so does a list that still counts something already fixed (run --shrink to update it).

    .venv/Scripts/python.exe anvil_lint.py            check (also run by tests/test_lint.py and the pre-commit hook)
    .venv/Scripts/python.exe anvil_lint.py --shrink   after fixing old code: lower the counts in the baseline
"""

from __future__ import annotations

import ast
import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = HERE / "anvil"
BASELINE = HERE / "lint_baseline.json"

HOW = {
    "L1": "read the body with a model from anvil/bodies.py (strict: a wrong, missing or unknown value is refused with "
          "a Thai message, never guessed). Example: the 📦 stock routes (StockDelete, StockToStore, StockRestore) in api.py.",
    "L2": "add a permission check: dependencies=[Depends(require_admin)], or member: dict = Depends(require_member / "
          "require_member_edit / require_member_admin), Depends(require_worker), Depends(worker_or_admin). A route anyone may call says why "
          "with @open_route(\"...\") under the @app line.",
    "L3": "a /api/team/flows/{name} (or /api/team/tool/flows/{name}) route must call teamshare.check_open(db, name) (directly or through a helper that "
          "does); a /api/team/runs/{run_id} route must call open_run or own_run. Example: team_stock_delete in api.py.",
    "L4": "this name is the central database; runs, jobs, packets … live in each factory's own database. Get it with "
          "q.on_run(db, run_id), q.on_job, q.on_version, store.for_flow(db, name) or store.by_key.",
    "L5": "go through anvil/blobs.py: blobs.put(db, data) to store, blobs.have(db, shas) to check, "
          "blobs.open_upload for an upload in parts, blobs.drop when the one user lets go (and blobs.read / "
          "blobs.stream to read). The sweep of unused files keeps a file only when it was marked used there, so a "
          "check of \"blobs.files\" by hand followed by a new reference could lose the file.",
}
# the only files that store, check or delete in the bucket itself: blobs.py, and backup.py (copies it as it is)
L5_ALLOWED = {"anvil/blobs.py", "anvil/backup.py"}
BUCKET_NAMES = {"blobs.files", "blobs.chunks"}
BUCKET_WRITES = {"upload_from_stream", "upload_from_stream_with_id", "open_upload_stream", "open_upload_stream_with_id",
                 "delete", "rename"}

GUARDS = {"require_admin", "require_worker", "require_member", "require_member_edit", "require_member_admin", "worker_or_admin",
          "require_disclosure_job", "require_path_job", "require_tool", "require_tool_edit"}
VERBS = {"get", "post", "put", "delete", "patch"}
# what reaches the central database (store.py's own helpers are where the line between the two is drawn)
CENTRAL_CALLS = {"get_db", "central", "connect"}


@dataclass(frozen=True)
class Hit:
    rule: str
    file: str
    func: str
    line: int
    what: str

    @property
    def key(self) -> str:
        return f"{self.file}::{self.func}"


# ---------------------------------------------------------------- helpers

def _name(node: ast.AST) -> str:
    """The last name of a call target: f(), m.f(), a.b.f() → "f"."""
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _route(fn: ast.FunctionDef) -> tuple[str, str, ast.Call] | None:
    """(verb, path, decorator) when fn is an @app.<verb>("path") route."""
    for d in fn.decorator_list:
        if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in VERBS
                and isinstance(d.func.value, ast.Name) and d.func.value.id == "app"
                and d.args and isinstance(d.args[0], ast.Constant) and isinstance(d.args[0].value, str)):
            return d.func.attr, d.args[0].value, d
    return None


def _functions(tree: ast.AST):
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield n


def _is_raw_dict(ann: ast.AST | None) -> bool:
    if ann is None:
        return True
    text = ast.unparse(ann).replace(" ", "")
    return text in ("Any", "dict") or text.startswith("dict[")


def _defaults(fn: ast.FunctionDef) -> list[tuple[ast.arg, ast.AST | None]]:
    a = fn.args
    pos = a.posonlyargs + a.args
    out = [(arg, None) for arg in pos]
    for i, d in enumerate(a.defaults):
        out[len(pos) - len(a.defaults) + i] = (pos[len(pos) - len(a.defaults) + i], d)
    out += list(zip(a.kwonlyargs, a.kw_defaults))
    return out


def _factory_collections() -> set[str]:
    tree = ast.parse((PACKAGE / "store.py").read_text(encoding="utf-8"))
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FACTORY_COLLECTIONS" for t in n.targets):
            return {e.value for e in ast.walk(n.value) if isinstance(e, ast.Constant) and isinstance(e.value, str)}
    raise RuntimeError("FACTORY_COLLECTIONS not found in anvil/store.py")


# ---------------------------------------------------------------- the rules

def rule_l1(file: str, tree: ast.AST) -> list[Hit]:
    """A body taken as a plain dict, and every read of it by hand."""
    hits = []
    for fn in _functions(tree):
        route = _route(fn)
        raw = set()
        for arg, default in _defaults(fn):
            if (route and isinstance(default, ast.Call) and _name(default) == "Body" and _is_raw_dict(arg.annotation)):
                hits.append(Hit("L1", file, fn.name, arg.lineno, f"route body {arg.arg} is a plain dict"))
                raw.add(arg.arg)
            elif arg.arg in ("body", "payload") and arg.annotation is not None and _is_raw_dict(arg.annotation):
                raw.add(arg.arg)
        for n in ast.walk(fn):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
                    and isinstance(n.func.value, ast.Name) and n.func.value.id in raw):
                hits.append(Hit("L1", file, fn.name, n.lineno, f"{n.func.value.id}.get(...) read by hand"))
            elif isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and n.value.id in raw:
                hits.append(Hit("L1", file, fn.name, n.lineno, f"{n.value.id}[...] read by hand"))
    return hits


def rule_l2(file: str, tree: ast.AST) -> list[Hit]:
    hits = []
    for fn in _functions(tree):
        route = _route(fn)
        if not route:
            continue
        verb, path, dec = route
        if any(_name(d) == "open_route" for d in fn.decorator_list):
            continue
        guarded = False
        for kw in dec.keywords:
            if kw.arg == "dependencies":
                guarded |= any(isinstance(c, ast.Call) and _name(c) == "Depends" and c.args and _name(c.args[0]) in GUARDS
                               for c in ast.walk(kw.value))
        for _arg, default in _defaults(fn):
            if isinstance(default, ast.Call) and _name(default) == "Depends" and default.args and _name(default.args[0]) in GUARDS:
                guarded = True
        if not guarded:
            hits.append(Hit("L2", file, fn.name, fn.lineno, f"{verb.upper()} {path} has no permission check"))
    return hits


def _reaches(trees: dict[str, ast.AST]) -> dict[str, set[str]]:
    """Function name → every function name it calls, directly or through functions of the package (by name)."""
    calls: dict[str, set[str]] = {}
    for tree in trees.values():
        for fn in _functions(tree):
            calls.setdefault(fn.name, set()).update(_name(n) for n in ast.walk(fn) if isinstance(n, ast.Call))
    seen: dict[str, set[str]] = {}

    def walk(f: str) -> set[str]:
        if f in seen:
            return seen[f]
        seen[f] = set()
        out = set(calls.get(f, ()))
        for g in list(out):
            if g in calls and g != f:
                out |= walk(g)
        seen[f] = out
        return out

    for f in calls:
        walk(f)
    return seen


def rule_l3(file: str, tree: ast.AST, reach: dict[str, set[str]]) -> list[Hit]:
    hits = []
    for fn in _functions(tree):
        route = _route(fn)
        if not route:
            continue
        verb, path, _ = route
        if path.startswith(("/api/team/flows/{name}", "/api/team/tool/flows/{name}")):
            need = {"check_open"}
        elif path.startswith("/api/team/runs/{run_id}"):
            need = {"open_run", "own_run"}
        else:
            continue
        if not (reach.get(fn.name, set()) & need):
            hits.append(Hit("L3", file, fn.name, fn.lineno, f"{verb.upper()} {path} never calls {' or '.join(sorted(need))}"))
    return hits


def rule_l4(file: str, tree: ast.AST, factory: set[str]) -> list[Hit]:
    """name = get_db() / central(db) / connect() … then name.jobs, name["packets"] (in line order)."""
    hits = []
    for fn in _functions(tree):
        binds: list[tuple[int, str, bool]] = []  # (line, name, is_central)
        for n in ast.walk(fn):
            if isinstance(n, ast.Assign):
                central = isinstance(n.value, ast.Call) and _name(n.value) in CENTRAL_CALLS or (
                    isinstance(n.value, ast.Attribute) and n.value.attr == "central")
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        binds.append((n.lineno, t.id, central))
        for arg, _d in _defaults(fn):
            binds.append((fn.lineno, arg.arg, False))

        def central_at(name: str, line: int) -> bool:
            last = [b for b in binds if b[1] == name and b[0] < line]
            return bool(last) and max(last)[2]

        for n in ast.walk(fn):
            coll, base = None, None
            if isinstance(n, ast.Attribute) and n.attr in factory:
                coll, base = n.attr, n.value
            elif (isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and n.slice.value in factory):
                coll, base = n.slice.value, n.value
            if coll is None:
                continue
            if (isinstance(base, ast.Call) and _name(base) in CENTRAL_CALLS) or (
                    isinstance(base, ast.Name) and central_at(base.id, n.lineno)):
                hits.append(Hit("L4", file, fn.name, n.lineno, f"{ast.unparse(base)}.{coll} is the central database"))
    return hits


def rule_l5(file: str, tree: ast.AST) -> list[Hit]:
    """Anywhere but blobs.py / backup.py: the bucket's collections by name ("blobs.files"), an upload into the
    bucket, or a GridFSBucket(...) that deletes / renames. Reading through a GridFSBucket is not caught (it cannot
    lose a file); blobs.read is still the usual way."""
    if file in L5_ALLOWED:
        return []
    hits = []
    buckets = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
               and _name(n.value) == "GridFSBucket" for t in n.targets if isinstance(t, ast.Name)}

    def is_bucket(e: ast.AST) -> bool:
        return (isinstance(e, ast.Call) and _name(e) == "GridFSBucket") or (isinstance(e, ast.Name) and e.id in buckets)

    def walk(node: ast.AST, func: str) -> None:
        for n in ast.iter_child_nodes(node):
            inner = n.name if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) else func
            if isinstance(n, ast.Constant) and n.value in BUCKET_NAMES:
                hits.append(Hit("L5", file, func, n.lineno, f"\"{n.value}\" used directly"))
            elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in BUCKET_WRITES
                  and (n.func.attr.startswith(("upload", "open_upload")) or is_bucket(n.func.value))):
                hits.append(Hit("L5", file, func, n.lineno, f".{n.func.attr}(...) on the bucket directly"))
            walk(n, inner)

    walk(tree, "<module>")
    return hits


# ---------------------------------------------------------------- running them

def check(root: Path = PACKAGE) -> list[Hit]:
    trees = {}
    for p in sorted(root.glob("*.py")):
        trees[f"anvil/{p.name}"] = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    reach = _reaches(trees)
    factory = _factory_collections()
    hits: list[Hit] = []
    for file, tree in trees.items():
        hits += rule_l1(file, tree)
        hits += rule_l2(file, tree)
        hits += rule_l3(file, tree, reach)
        hits += rule_l5(file, tree)
        if file != "anvil/store.py":  # where the central / factory line is drawn
            hits += rule_l4(file, tree, factory)
    # one hit per place: a nested function is walked from its parent too
    return sorted(set(hits), key=lambda h: (h.rule, h.file, h.line, h.func))


def counts(hits: list[Hit]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for (rule, key), n in sorted(Counter((h.rule, h.key) for h in hits).items()):
        out.setdefault(rule, {})[key] = n
    return out


def load_baseline() -> dict[str, dict[str, int]]:
    return json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}


def compare(hits: list[Hit], baseline: dict[str, dict[str, int]]) -> tuple[list[str], list[str]]:
    """(new problems, places the baseline still counts but are fixed)."""
    now = counts(hits)
    new, stale = [], []
    for rule, keys in now.items():
        for key, n in keys.items():
            allowed = baseline.get(rule, {}).get(key, 0)
            if n > allowed:
                where = [h for h in hits if h.rule == rule and h.key == key]
                lines = "\n".join(f"    {h.file}:{h.line}  {h.what}" for h in where)
                new.append(f"{rule} {key}: {n} (the baseline allows {allowed})\n{lines}\n  → fix: {HOW[rule]}")
    for rule, keys in baseline.items():
        for key, allowed in keys.items():
            n = now.get(rule, {}).get(key, 0)
            if n < allowed:
                stale.append(f"{rule} {key}: {n} now, the baseline still says {allowed}")
    return new, stale


def shrink(hits: list[Hit], baseline: dict[str, dict[str, int]]) -> dict[str, dict[str, int]]:
    """Lower the baseline to what is left. It never goes up: a count above it stays a problem."""
    now = counts(hits)
    out: dict[str, dict[str, int]] = {}
    for rule, keys in baseline.items():
        for key, allowed in keys.items():
            n = min(allowed, now.get(rule, {}).get(key, 0))
            if n:
                out.setdefault(rule, {})[key] = n
    return out


def _write(baseline: dict[str, dict[str, int]]) -> None:
    BASELINE.write_text(json.dumps(baseline, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    hits = check()
    baseline = load_baseline()
    if "--init" in argv:  # once, when the rules came in (17 Nov 2026); never again
        if BASELINE.exists():
            print("lint_baseline.json already exists: the baseline may only shrink (--shrink)")
            return 2
        _write(counts(hits))
        print(f"baseline written: {len(hits)} old places")
        return 0
    if "--shrink" in argv:
        _write(shrink(hits, baseline))
        print("baseline lowered to what is left")
    new, stale = compare(hits, load_baseline())
    for m in new:
        print(m)
    if stale:
        print("lint_baseline.json counts places that are fixed now (good). Lower it: "
              ".venv/Scripts/python.exe anvil_lint.py --shrink")
        for m in stale:
            print("  " + m)
    total = sum(sum(k.values()) for k in load_baseline().values())
    if new or stale:
        return 1
    print(f"anvil lint: ok ({total} old places left in lint_baseline.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
