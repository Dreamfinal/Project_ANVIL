from pymongo import MongoClient
c=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true");s=c.admin.command("serverStatus");w=s["wiredTiger"]["cache"];G=1e9
print("uptime h",round(s["uptime"]/3600,1),"· mongod resident",s["mem"]["resident"],"MB · tcmalloc",round((s.get("tcmalloc",{}).get("generic",{}).get("current_allocated_bytes") or 0)/1e6),"MB")
print("cache ตั้งไว้ %.2f GB · ใช้อยู่ %.2f GB · dirty %.0f MB"%(w["maximum bytes configured"]/2**30,w["bytes currently in the cache"]/2**30,w["tracked dirty bytes in the cache"]/1e6))
print("อ่านเข้า cache",w["pages read into cache"],"ขอจาก cache",w["pages requested from the cache"],"· ไล่ออกโดย app",w.get("pages evicted by application threads"),"· เธรดไล่ออก",w.get("eviction worker thread evicting pages"),w.get("modified pages evicted"),w.get("unmodified pages evicted"))
d=[c[x["name"]].command("dbStats") for x in c.list_databases()]
for k in ("dataSize","storageSize","indexSize"): print(k,round(sum(x[k] for x in d)/1e6),"MB")
for x in sorted(d,key=lambda x:-x["storageSize"]-x["indexSize"])[:8]: print("  ",x["db"],"ข้อมูล",round(x["dataSize"]/1e6),"บนดิสก์",round((x["storageSize"]+x["indexSize"])/1e6))
