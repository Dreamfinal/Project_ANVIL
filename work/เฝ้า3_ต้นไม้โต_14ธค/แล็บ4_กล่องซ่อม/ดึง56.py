import json, urllib.request, urllib.parse, gridfs  # noqa: E401
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
b = gridfs.GridFSBucket(MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")["anvil"], bucket_name="blobs")
f = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/flows/" + urllib.parse.quote("เฝ้า 3 เจาะข้อมูล")))
for n in f["nodes"]:
    if n["id"] == "b_v2w3_56":
        (H / "กล่อง56/กล่อง.json").write_text(json.dumps(n, ensure_ascii=False, indent=1), encoding="utf-8")
        for s in n["executor"]["scripts"]:
            (H / "กล่อง56" / s["name"]).write_bytes(b.open_download_stream_by_name(s["sha256"]).read())
    if n["id"] == "b_v2w3_53":
        (H / "กล่อง53_จริง.json").write_text(json.dumps(n, ensure_ascii=False, indent=1), encoding="utf-8")
        now = b.open_download_stream_by_name(n["executor"]["form"]["rules"]["sha256"]).read()
        print("กติกา 5.3 จริงตรงกับสำเนา:", now == (H.parent / "แล็บ2/53.rules").read_bytes(), "· schema:", b.open_download_stream_by_name(n["executor"]["form"]["schema"]["sha256"]).read() == (H.parent / "แล็บ2/53.schema").read_bytes())
