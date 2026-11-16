"""The team web (phase 6) runs the server's own checks inside the browser (Pyodide): the same compile.py,
panel.py, panelstore.py, agents.py and pyscan.py, so a flow that passes here passes on the owner's ANVIL.

What the server keeps in MongoDB comes from the browser instead: stored files are handed in (BLOBS) before
a call, and the Agent library is passed with each flow."""

import json

from anvil import agents as agents_mod
from anvil import panelstore
from anvil.compile import compile_flow, for_editor
from anvil.panel import MAX_BYTES, PanelError, panel_health
from anvil.pyscan import needed_packages, pip_name

BLOBS: dict[str, bytes] = {}


def put_blob(sha: str, data) -> None:
    BLOBS[sha] = bytes(data.to_py() if hasattr(data, "to_py") else data)


def has_blob(sha: str) -> bool:
    return sha in BLOBS


def _read_blob(_db, digest: str) -> bytes:
    data = BLOBS.get(digest)
    if data is None:
        raise PanelError("ยังไม่ได้อัปโหลดไฟล์ของแผงควบคุม")
    if len(data) > MAX_BYTES:
        raise PanelError(f"แผงใหญ่ {len(data) / 1024 / 1024:.1f} MB เกินเพดาน {MAX_BYTES // 1024 // 1024} MB ต่อกล่อง")
    return data


panelstore.read_blob = _read_blob

# the Main group (phase 7 10B): the team web keeps its controls file in the browser and says which one
MAIN: dict = {"ref": None}


def set_main(sha: str) -> None:
    MAIN["ref"] = {"sha256": sha} if sha else None


panelstore.main_ref = lambda _db: MAIN["ref"]


class _Agents:
    def __init__(self, lib):
        self.lib = {a["id"]: a for a in lib}

    def find(self, query, _projection=None):
        ids = query.get("_id", {}).get("$in", [])
        return [{"_id": i, "def": self.lib[i]["def"], "name": self.lib[i]["name"]} for i in ids if i in self.lib]


class _DB:
    def __init__(self, lib):
        self.agents = _Agents(lib)


# the library Agents handed in so far (phase 7 item 87): the page sends only the ones changed since
AGENTS: dict = {}


def compile_json(flow_json: str, agents_json: str, ids_json: str = "null") -> str:
    """POST /api/compile, as api.compile_endpoint does it. `agents_json` = the library Agents changed since the
    last call; `ids_json` = every library Agent the flow holds (one deleted from the library is not used)."""
    flow = json.loads(flow_json)
    for a in json.loads(agents_json):
        AGENTS[a["id"]] = a
    ids = json.loads(ids_json)
    db = _DB([AGENTS[i] for i in ids if i in AGENTS] if isinstance(ids, list) else json.loads(agents_json))
    if any(agents_mod.box_agent(n) for n in flow.get("nodes") or []):
        flow = agents_mod.resolve(db, flow)
    r = compile_flow(flow)
    if any(isinstance((n.get("executor") or {}).get("panel"), dict) for n in flow.get("nodes") or []) or MAIN["ref"]:
        extra = panelstore.panel_issues(db, flow)
        r["issues"] += extra
        r["ok"] = r["ok"] and not any(i["level"] == "error" for i in extra)
    return json.dumps(for_editor(r), ensure_ascii=False)


def build_json(body_json: str) -> str:
    """POST /api/panels/build, as api.panel_build does it ("error:" + message when it cannot)."""
    body = json.loads(body_json)
    controls, values, doc = body.get("controls"), body.get("values"), body.get("values_doc")
    try:
        b = panelstore.build_box(None, str(body.get("agents_md") or ""), {"controls": controls, "values": values or {"sha256": ""}},
                                 values_doc=doc if isinstance(doc, dict) else None, summary=not body.get("with_text", True))
    except PanelError as e:
        return "error:" + str(e)
    keys = ("problems", "unsupported", "count", "usable", "chars") + (("text", "marks") if body.get("with_text", True) else ())
    out = {k: b[k] for k in keys}
    out["random"] = [{"control": s["control"], "name": s["name"], "type": s["type"]} for s in b["slots"] if not s.get("off")]
    return json.dumps(out, ensure_ascii=False)


def health_json(controls_json: str) -> str:
    try:
        return json.dumps(panel_health(json.loads(controls_json)), ensure_ascii=False)
    except PanelError as e:
        return "error:" + str(e)


def packages_json(sources_json: str) -> str:
    packages = needed_packages(json.loads(sources_json))
    return json.dumps({"packages": packages, "pip": {p: pip_name(p) for p in packages}}, ensure_ascii=False)
