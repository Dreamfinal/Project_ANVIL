from pymongo import MongoClient
from collections import Counter,defaultdict
import json,gridfs,datetime as dt,re
c=MongoClient("mongodb://localhost:27027",directConnection=True);cen=c.anvil
g=gridfs.GridFSBucket(cen,bucket_name="blobs")
DB={1:c.anvil_f_da093f01,2:c.anvil_f_1af28754,3:c.anvil_f_e9daadbf,4:c.anvil_f_8371ccf2,5:c.anvil_f_e9d4b416,6:c.anvil_f_f54679a7}
def blob(sha):
    return g.open_download_stream_by_name(sha).read().decode("utf-8","replace")
def files(p,pat):
    return {i["name"]:blob(i["sha256"]) for i in p["items"] if re.search(pat,i["name"])}
def show(x,n=1500): print((x if isinstance(x,str) else json.dumps(x,default=str,ensure_ascii=False))[:n])
def uniq(d,box,port):
    seen={}
    for p in d.packets.find({"origin.box":box,"origin.port":port}).sort("created_at",1): seen.setdefault((p["trace"],(p.get("data")or{}).get("folder")),p)
    return list(seen.values())
