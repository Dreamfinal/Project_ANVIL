"""0 token · อ่านอย่างเดียว · ชิ้นงานที่มีข้อลำต้นของข่าวที่ไม่เคยอยู่ในชุดทดสอบเดิม: แล็บไม้บรรทัด 13 + งานจริง 3"""
import json, re, sys  # noqa: E401
from pathlib import Path
import gridfs, pymongo  # noqa: E401
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
OLD = set("a3d0f8a69d 7596b36dd5 7bfb5e196c b06a6a389e 3e87d7f85f cb2cfbcd97 471a880b57 44adf374bf 48adbd75bb fd3bc9c100 7b46369d8f 2400c1ad09".split())
c = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
b, db = gridfs.GridFSBucket(c.anvil, bucket_name="blobs"), c["anvil_f_486d2e1c"]
blob = lambda sha: b.open_download_stream(c.anvil["blobs.files"].find_one({"$or": [{"filename": sha}, {"metadata.sha256": sha}]})["_id"]).read()  # noqa: E731
best = {}
for p in db.packets.find({}):
    N = {f["name"]: f for f in p.get("items") or []}
    m = next((m for n in N if (m := re.fullmatch(r"_ข้อเท็จจริงลำต้น-([0-9a-f]{10})\.json", n))), None)
    if m and m[1] not in OLD and any(n.startswith("ต้นฉบับ/") for n in N):
        kind = ("B" if f"_ข้อเท็จจริงกิ่ง-{m[1]}.json" in N else "") + "T"
        k = (len(kind), str(p.get("created_at")))
        if m[1] not in best or k > best[m[1]][0]:
            best[m[1]] = (k, p)
for code, (k, p) in best.items():
    N = {f["name"]: f for f in p["items"]}
    T = json.loads(blob(N[f"_ข้อเท็จจริงลำต้น-{code}.json"]["sha256"]).decode("utf-8-sig"))["ข้อเท็จจริง"]
    B = json.loads(blob(N[f"_ข้อเท็จจริงกิ่ง-{code}.json"]["sha256"]).decode("utf-8-sig"))["ข้อเท็จจริง"] if f"_ข้อเท็จจริงกิ่ง-{code}.json" in N else []
    d = H / "ข่าวใหม่" / code / "in"
    for n, f in N.items():
        if not n.startswith("ข้อเสนอเดิม/"):
            (d / n).parent.mkdir(parents=True, exist_ok=True)
            (d / n).write_bytes(blob(f["sha256"]))
    title = next((json.loads(blob(f["sha256"]).decode("utf-8-sig")).get("หัวข่าว") for n, f in N.items() if "_คัดข่าว" in n), "")
    print(code, k[1][:16], "T", len(T), "ตรง", sum(f["ตรวจคำยก"] == "ตรง" for f in T), "B", len(B), "ตรง", sum(f["ตรวจคำยก"] == "ตรง" for f in B), "หน้า KB", sorted((f["size"] // 1000 for n, f in N.items() if n.startswith("ต้นฉบับ/")), reverse=True)[:6], title)
