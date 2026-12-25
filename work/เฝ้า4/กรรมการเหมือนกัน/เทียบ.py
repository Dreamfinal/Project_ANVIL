"""เทียบกรรมการทุกกล่องในเฝ้า 4 (อ่านอย่างเดียว) · เก็บของแต่ละกล่องลง เดิม/<กล่อง>/"""
import hashlib, json, urllib.request
from pathlib import Path
from api import doc, API
H = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()[:10]
blob = lambda h: urllib.request.urlopen(f"{API}/api/blobs/{h}", timeout=60).read()
N = doc()["doc"]["nodes"]
J = [n for n in N if "กรรมการ" in (n.get("label") or "") and isinstance(n.get("executor"), dict) and n["executor"].get("agents_md")]
for n in J:
    ex = n["executor"]
    d = H / "เดิม" / n["id"]; d.mkdir(parents=True, exist_ok=True)
    (d / "AGENTS.md").write_bytes(ex["agents_md"].encode("utf-8"))
    (d / "rules.py").write_bytes(blob(ex["form"]["rules"]["sha256"]))
    (d / "schema.json").write_bytes(blob(ex["form"]["schema"]["sha256"]))
    keys = {k: ex.get(k) for k in ("provider", "model", "effort", "internet", "attach_kb", "answer", "role", "type", "extras")}
    print(n["id"], n["label"], "| md", sha(ex["agents_md"].encode()), len(ex["agents_md"]), "| rules", ex["form"]["rules"]["sha256"][:10],
          "| schema", ex["form"]["schema"]["sha256"][:10], "| ex", [(e["name"], e["sha256"][:8]) for e in ex.get("examples") or []], "|", json.dumps(keys, ensure_ascii=False))
    print("    ins", [(p["id"], p["name"]) for p in n["inputs"]], "outs", [(p["id"], p["name"]) for p in n["outputs"]])
