import pickle
from pymongo import MongoClient
from collections import Counter,defaultdict
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
d=MongoClient("mongodb://127.0.0.1:27027/?directConnection=true").anvil
L=[p for p in P if lab.get(p['origin'].get('box'),'').startswith('6.2') and 'out' in p['origin']['port']]
names=Counter(); sh=set()
import re
for p in L:
    for i in p['items']: names[re.sub(r'[0-9a-f]{10}(-B\d+)?','ID',i['name'])]+=1; sh.add(i['sha256'])
for n,c in names.most_common(90): print(c,n)
have=sum(1 for _ in d['blobs.files'].find({'filename':{'$in':list(sh)}},{'_id':1}))
print(len(L),'sha',len(sh),'have',have)
print(L[0]['items'][0])
