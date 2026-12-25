import zipfile,sys,json
S=sys.argv[1]
z=zipfile.ZipFile("../data/backups/anvil-auto-20261219-002133.zip")
for k in("da093f01","3a9475c3"):
    for t in("jobs","packets","receipts","runs","claim_lists","memory_hits","notes","note_hist"):
        open(f"{S}/bk/{k}_{t}.jsonl","wb").write(z.read(f"factories/{k}/{t}.jsonl"))
for k in("da093f01","3a9475c3"):
    for t in("jobs","packets","receipts","claim_lists","memory_hits"):
        L=open(f"{S}/bk/{k}_{t}.jsonl",encoding="utf8").read().splitlines();print("=====",k,t,len(L))
        if k=="da093f01" and L: print(L[-1][:1800])
