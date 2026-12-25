"""run.py doc.json routes.json [moves.json|-] [nolane] → score"""
import json, sys, subprocess, os
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import build, score
def lay(doc, laid, moves=None, nolane=(), tag="x"):
    L = build.build(doc, laid, moves, nolane)
    a, b = f"{S}/L_{tag}.json", f"{S}/o_{tag}.json"
    json.dump(L, open(a, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run(["node", f"{S}/lay.mjs", a, b], check=True, capture_output=True)
    return L, json.load(open(b))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.load(open(sys.argv[1], encoding="utf-8")); d = d.get("doc", d)
    laid = json.load(open(sys.argv[2], encoding="utf-8"))["laid"]
    mv = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 and sys.argv[3] != "-" else {}
    nl = tuple(sys.argv[4].split(",")) if len(sys.argv) > 4 else ()
    L, R = lay(d, laid, mv, nl)
    print(score.score(L, R, True))
