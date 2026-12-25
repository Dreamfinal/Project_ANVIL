import pickle,json
from collections import Counter,defaultdict
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
e={x['id']:x for x in json.load(open('f3v2.json',encoding='utf8'))['nodes']}
print('packets',len(P))
c=defaultdict(set);n=Counter()
for p in P:
    o=p['origin']; k=(lab.get(o.get('box'),o.get('box')),str(o.get('port')).split('_')[-1]); c[k].add(p['trace']); n[k]+=1
for k,v in sorted(c.items(),key=lambda x:str(x[0])): print(k,'ชิ้น',n[k],'ข่าว',len(v))
print(Counter((lab.get(p.get('sink')),p.get('sink_port')) for p in P if p.get('sink')))
print(Counter((lab.get(p.get('drop_node')),p.get('drop_reason')) for p in P if p.get('dropped')))
print('sent',len({p['trace'] for p in P if p.get('sent_to')}),Counter(str((p.get('sent_to') or [{}])[0] if isinstance(p.get('sent_to'),list) else p.get('sent_to'))[:80] for p in P if p.get('sent_to')).most_common(3))
D=pickle.load(open('bk2/down.pkl','rb')); print(type(D),len(D)); 
it=list(D.items())[:2] if isinstance(D,dict) else D[:2]; print(str(it)[:2500])
for j in J:
    if j['status']=='FAILED': print('FAILED',lab.get(j['box']),str(j.get('error'))[:300])
