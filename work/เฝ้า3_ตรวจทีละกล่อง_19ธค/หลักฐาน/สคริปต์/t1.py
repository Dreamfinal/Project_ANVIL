import pickle,json,statistics as S
from collections import Counter,defaultdict
import sys; sys.argv=['x']
exec(open("C:/Users/win11/Desktop/ANVIL/work/เฝ้า2_ตรวจทีละกล่อง_19ธค/หลักฐาน/สคริปต์/s2a.py",encoding='utf8').read().split('if __name__')[0])
J=L("e9daadbf","jobs")
keep=('_id','run_id','trace','origin','items','to','status','created_at','kind','state','box','job','data','parents','label','from_job')
P=[{k:v for k,v in p.items()} for p in L("e9daadbf","packets")]
print(Counter(k for p in P[:3000] for k in p))
print({k:(v if k!='items' else [i['name'] for i in v][:60]) for k,v in P[5000].items()})
lab={x['id']:x['label'] for x in json.load(open('f3v2.json',encoding='utf8'))['nodes']}
pickle.dump((J,P,lab),open('bk2/w3.pkl','wb'))
g=defaultdict(list)
for j in J: g[j['box']].append(j)
print(min(j['created_at'] for j in J),max(j['created_at'] for j in J))
tot=0
for b,js in sorted(g.items(),key=lambda x:str(lab.get(x[0]))):
    t=[(j.get('metrics')or{}).get('tokens')or 0 for j in js]; w=[j.get('wasted') for j in js if j.get('wasted')]
    s=[(j.get('metrics')or{}).get('seconds')or 0 for j in js]; nz=[x for x in t if x]
    tot+=sum(t)
    print(f"{lab.get(b,'?'+b)[:34]:34} n{len(js):5} tr{len({j['trace'] for j in js}):4} tok {sum(t)/1e6:7.2f}M med {int(S.median(nz)) if nz else 0:7} 0tok {t.count(0):4} วิ med {S.median(s):5.0f} ทำซ้ำ {sum(1 for j in js if j['attempt']>1):4} {dict(Counter(j['status'] for j in js))} wasted {str(w[0])[:80] if w else ''}")
print(tot/1e6)
