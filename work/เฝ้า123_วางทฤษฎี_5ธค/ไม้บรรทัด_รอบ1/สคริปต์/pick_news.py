"""Take the 10 chosen news (as the real เฝ้า 1 v2 sent them to เฝ้า 2) and put them into the lab's inbox."""
import json, sys, urllib.request, urllib.parse
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
IDS = ["d3fe4cb890", "98eba9c723", "b762a07993", "995acd5fea", "a3d0f8a69d",
       "785038c682", "7b46369d8f", "75ccd24908", "1b762f90ce", "471a880b57"]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
ib = c["anvil"]["factory_inbox"]
pieces = []
for i in IDS:
    r = ib.find_one({"flow": "เฝ้า 2 ตั้งประเด็น", "inbox": "t_v2_in_w2", "data.folder": i}, sort=[("at", -1)])
    items = r["items"]
    ok = []
    for it in items:
        try:
            urllib.request.urlopen("http://127.0.0.1:8790/api/blobs/" + it["sha256"], timeout=30).read(64)
            ok.append(True)
        except Exception as e:
            ok.append(False)
    print(i, r["data"]["values"]["title"][:60], "files", len(items), "all there" if all(ok) else f"MISSING {ok.count(False)}",
          [it["name"] for it in items])
    pieces.append({"items": [{"name": it["name"], "sha256": it["sha256"], "size": it["size"]} for it in items], "data": r.get("data")})
json.dump(pieces, open("pieces.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--go" in sys.argv:
    body = {"inbox": "t_v2_in_w2", "pieces": pieces, "label": "ข่าวชุดไม้บรรทัด 10 ข่าว (จากเฝ้า 1 จริง 4–5 ธ.ค.)"}
    req = urllib.request.Request("http://127.0.0.1:8790/api/flows/" + urllib.parse.quote("แล็บไม้บรรทัด เฝ้า 2") + "/inbox/import",
                                 data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    print(json.loads(urllib.request.urlopen(req, timeout=60).read()))
