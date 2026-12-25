import json,sys,re,datetime as dt
S=sys.argv[1]
# growth of the dup note and the list note in v2
H=[json.loads(l) for l in open(S+"/bk/da093f01_note_hist.jsonl",encoding="utf8")]
for nid,nm in(("nt_aaffa19b663e4136","dup"),("nt_321f6b0c32a94e10","list"),("nt_67c7e5ce7d124701","result")):
    L=sorted([h for h in H if h["note"]==nid],key=lambda h:int(h["rev"]["$numberInt"]) if isinstance(h["rev"],dict) else h["rev"])
    def t(h):
        a=h["at"]["$date"];a=int(a["$numberLong"]) if isinstance(a,dict) else a
        return dt.datetime.fromtimestamp(a/1000).strftime("%d %H:%M") if isinstance(a,int) else a
    print(nm,[(t(h),len(h["text"])) for h in L[::3]][-11:])
    if nm=="list":
        x=L[-1]["text"];u=re.findall(r"https://\S+",x);print("  urls in note",len(u),"tail",repr(x[-120:]))
n=[json.loads(l) for l in open(S+"/bk/da093f01_notes.jsonl",encoding="utf8")];x=next(k for k in n if k["_id"]=="nt_321f6b0c32a94e10")["text"];print("current list",len(x),len(re.findall(r"https://\S+",x)),repr(x[-90:]))
