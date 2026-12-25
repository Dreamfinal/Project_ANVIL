from pymongo import MongoClient
s=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")['anvil']; cd=MongoClient("mongodb://127.0.0.1:27028/?directConnection=true"); d=cd['anvil']
sh=set()
def walk(x):
    if isinstance(x,dict):
        for k,v in x.items():
            if k=='agents_md_ref' and isinstance(v,dict): sh.add(v.get('sha256'))
            walk(v)
    elif isinstance(x,list):
        for v in x: walk(v)
for k in('285147eb','04a15f7a','06852e59','2b9e62c4','7a5db1ac','f54679a7'):
    used=set(cd['anvil_f_'+k].jobs.distinct('version_id',{'status':{'$in':['READY','CLAIMED']}}))
    for v in cd['anvil_f_'+k].flow_versions.find({'_id':{'$in':list(used)}},{'compiled':1}): walk(v)
ids=[f['_id'] for f in s['blobs.files'].find({'filename':{'$in':list(sh)}},{'_id':1})]; n=0
for i in range(0,len(ids),50):
    b=list(s['blobs.chunks'].find({'files_id':{'$in':ids[i:i+50]}}))
    d['blobs.chunks'].delete_many({'_id':{'$in':[x['_id'] for x in b]}}); d['blobs.chunks'].insert_many(b); n+=len(b)
d['blobs.chunks'].create_index([('files_id',1),('n',1)],unique=True); print(len(sh),n)
