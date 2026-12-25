"""copy the real databases (read only) into the test mongod on 27028, without the stored files' bytes"""
import sys,time
from pymongo import MongoClient
src=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); dst=MongoClient("mongodb://127.0.0.1:27028/?directConnection=true")
from pymongo.errors import OperationFailure
try: dst.admin.command("replSetInitiate",{"_id":"rs0","members":[{"_id":0,"host":"127.0.0.1:27028"}]})
except OperationFailure as e: print(e.code)
while not dst.admin.command("hello").get("isWritablePrimary"): time.sleep(.3)
for n in src.list_database_names():
    if n!='anvil' and not n.startswith('anvil_f_'): continue
    dst.drop_database(n)
    for info in src[n].list_collections():
        k=info['name']
        if info.get('type')=='view' or k in('blobs.chunks',) or k.startswith('system.'): continue
        dst[n].create_collection(k) if k not in dst[n].list_collection_names() else None
        for nm,ix in src[n][k].index_information().items():
            if nm=='_id_': continue
            o={a:b for a,b in ix.items() if a not in('key','v','ns')}
            dst[n][k].create_index(list(ix['key']) if not isinstance(ix['key'],list) else ix['key'],name=nm,**o)
        b=[]
        for d in src[n][k].find(batch_size=500):
            b.append(d)
            if len(b)>=300: dst[n][k].insert_many(b,ordered=False); b=[]
        if b: dst[n][k].insert_many(b,ordered=False)
print('copied',sum(dst[n].command('dbstats')['objects'] for n in dst.list_database_names() if n.startswith('anvil')))
