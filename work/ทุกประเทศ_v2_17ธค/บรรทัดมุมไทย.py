import json, re, sys, gridfs, collections
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
exec(open(H / "สำรวจมุมไทย.py", encoding="utf8").read().split("side =")[0])
side = sys.argv[1] if len(sys.argv) > 1 else "v2"
L = collections.defaultdict(set)
for base in ("เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"):
    n = f"{base} {side}"; p = Path(reg[n]["path"]); f = json.loads((p / "ผัง.anvil.json").read_text(encoding="utf8"))
    for x in f["nodes"]:
        ex = x.get("executor") or {}
        if ex.get("type") not in ("agent", "python"): continue
        texts = {}
        if x.get("folder") and (p / x["folder"] / "AGENTS.md").exists(): texts["AGENTS"] = (p / x["folder"] / "AGENTS.md").read_text(encoding="utf8")
        fm = ex.get("form") or {}
        for k in ("schema", "rules"):
            if fm.get(k): texts[fm[k]["name"]] = g.open_download_stream_by_name(fm[k]["sha256"]).read().decode("utf-8", "replace")
        for i in (ex.get("files") or []) + (ex.get("examples") or []):
            if str(i.get("name", "")).endswith((".py", ".md", ".json", ".txt")) and i.get("sha256"): texts[i["name"]] = g.open_download_stream_by_name(i["sha256"]).read().decode("utf-8", "replace")
        for k, t in texts.items():
            for ln in t.splitlines():
                if LENS.search(ln): L[(k if k != "AGENTS" else "AGENTS", ln.strip()[:330])].add(f"{base[5:6]}:{x['label'][:14]}")
    if base.startswith("เฝ้า 2"):
        t = dbs[n].notes.find_one({"name": "ทะเบียนผู้อ่าน"})["text"]
        for ln in t.splitlines():
            if LENS.search(ln): L[("Note ทะเบียนผู้อ่าน", ln.strip()[:330])].add("2")
for (k, ln), boxes in sorted(L.items(), key=lambda z: sorted(z[1])[0]):
    print(f"[{','.join(sorted(boxes))[:60]}] {k[:28]}: {ln}")
