"""รอให้กวาดไฟล์และเทสต์จบ และทุกเครื่องว่าง แล้วบีบ collection ที่มีที่ว่างเกิน 20% และเกิน 2 MB (ไม่แตะ local/oplog)
คุณTop 19 ธ.ค. 2569: "กวาดล้างแล้วก็คอมแพคด้วย" · รวมโรงงาน Dev ด้วย · บีบสองรอบห่างกัน 3 นาที เพราะรอบแรกหลังลบมักได้คืนไม่ครบ"""
import json, subprocess, sys, time, urllib.request
from pymongo import MongoClient
MB = 1e6
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
def blocked():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "$ErrorActionPreference='Stop'; @(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { $_.CommandLine -match 'unittest|\\\\u0e01\\\\u0e27\\\\u0e32\\\\u0e14' -or $_.CommandLine -like '*' + [char]0xE01 + [char]0xE27 + [char]0xE32 + [char]0xE14 + '*' }).Count"], capture_output=True, text=True).stdout.strip()
    try:
        w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=60))["workers"]
    except OSError as e:
        return True, repr(e)  # Server ไม่ตอบ = ถือว่าไม่ว่าง
    return r != "0" or any(x.get("busy") for x in w), r
end = time.time() + 3 * 3600; ok = 0
while ok < 2:  # ว่างสองครั้งติดกัน
    b, r = blocked(); ok = 0 if b else ok + 1
    if time.time() > end: sys.exit("ยังไม่ว่าง ไม่ได้บีบ")
    if ok < 2: time.sleep(20)
print("เริ่มบีบ", time.strftime("%H:%M:%S"), flush=True)
reg = {d["db"]: d["name"] for d in c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}})}
for lap in (1, 2):
    if lap == 2: time.sleep(180)
    print('รอบ', lap, flush=True)
    A = B = 0
    for n in ["anvil", *reg]:
        for k in c[n].list_collection_names():
            if k.startswith("system."): continue
            s = c[n].command("collStats", k); free = s["wiredTiger"]["block-manager"]["file bytes available for reuse"]
            if free < 2 * MB or free < .2 * s["storageSize"]: continue
            if blocked()[0]: sys.exit("มีงานหรือเทสต์เริ่มใหม่ หยุดบีบกลางทาง (ข้อมูลไม่เสีย)")
            b = s["storageSize"] + s["totalIndexSize"]; t = time.time()
            c[n].command("compact", k, force=True)
            s = c[n].command("collStats", k); z = s["storageSize"] + s["totalIndexSize"]; A += b; B += z
            print(reg.get(n, n), k, f"{b/MB:.0f} → {z/MB:.0f} MB · {time.time()-t:.0f} วิ", flush=True)
    print(f"บีบเสร็จ รวม {A/MB:.0f} → {B/MB:.0f} MB", time.strftime("%H:%M:%S"))
