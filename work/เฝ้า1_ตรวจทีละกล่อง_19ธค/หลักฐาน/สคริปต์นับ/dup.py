import sys,glob,os,difflib,collections
for d,base,other in (("b_all_xu84tk63d","ทำใบข่าว DW.py","ทำใบข่าว "),("b_all_p85y4w63d","ดูรายชื่อ DW.py","ดูรายชื่อ ")):
    fs=[f for f in glob.glob(sys.argv[1]+"/"+d+"/*.py") if "รวม" not in f]
    cnt=collections.Counter()
    T={os.path.basename(f):open(f,encoding="utf8").read().splitlines() for f in fs}
    for v in T.values(): cnt.update(set(l for l in v if l.strip()))
    tot=sum(len([l for l in v if l.strip()]) for v in T.values())
    com=sum(len([l for l in v if l.strip() and cnt[l]>=20]) for v in T.values())
    print(d,"files",len(fs),"lines",tot,"shared by >=20 files",com)
    g=[]
    for n,v in sorted(T.items()):
        uniq=[l for l in v if l.strip() and cnt[l]<=3]
        print("  ",n,len(v),"unique",len(uniq))
