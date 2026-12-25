"""bench data folder: copies of the factories' folders + runs of last night going again"""
import json,pathlib,shutil,datetime as D,sys
from pymongo import MongoClient
B=pathlib.Path(__file__).parent; R=pathlib.Path(r"C:/Users/win11/Desktop/ANVIL")
d=json.load(open(R/'data/projects.json',encoding='utf-8')); out={}
for n,p in d['projects'].items():
    src=pathlib.Path(p['path'])
    if not src.is_dir(): continue
    t=B/'projects'/src.name
    if not t.exists(): shutil.copytree(src,t)
    out[n]={**p,'path':str(t)}
(B/'data').mkdir(exist_ok=True); d['projects']=out; d['root']=str(B/'projects')
json.dump(d,open(B/'data/projects.json','w',encoding='utf-8'),ensure_ascii=False)
c=MongoClient("mongodb://127.0.0.1:27028/?directConnection=true",tz_aware=True); now=D.datetime.now(D.timezone.utc)
NIGHT=['868930','7daa66','ac9732','838644','ec8283','19b7f5','518d4c','949137','91bdb3','42964d','c1bb25','23818d','15afc6']
for n in c.list_database_names():
    if not n.startswith('anvil_f_'): continue
    for r in c[n].runs.find({'series.wait':True,'created_at':{'$gte':D.datetime(2026,12,15,4,tzinfo=D.timezone.utc)}},{'name':1}):
        if r['_id'][-6:] not in NIGHT: continue
        c[n].runs.update_one({'_id':r['_id']},{'$unset':{'held':'','stop':'','workers':'','box_workers':''},'$set':{'series.conc':3}})
        ids=[j['_id'] for j in c[n].jobs.find({'run_id':r['_id'],'status':'DONE'},{'_id':1}).sort('finished_at',-1).limit(150)]
        c[n].jobs.update_many({'_id':{'$in':ids}},{'$set':{'status':'READY','run_cap':3,'attempt':0,'not_before':now,'requires':[],'workers':None,'member':None},'$unset':{'finished_at':'','lease':'','worker':''}})
        print(n,r['_id'][-6:],len(ids),c[n].jobs.count_documents({'run_id':r['_id'],'status':'READY'}))
c.anvil.workers.update_many({},{'$set':{'bench':1}})
for n in c.list_database_names():
    if n.startswith('anvil_f_'):
        c[n].box_counters.delete_many({}); c[n].jobs.update_many({'status':'CLAIMED'},{'$set':{'status':'CANCELLED'},'$unset':{'lease':''}})
