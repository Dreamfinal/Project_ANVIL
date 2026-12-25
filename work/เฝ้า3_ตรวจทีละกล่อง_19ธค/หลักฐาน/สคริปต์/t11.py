# เวลาและ token ต่อรอบของวงกิ่ง + สาเหตุที่ถูกตีกลับ
import pickle,json,re
from collections import Counter,defaultdict
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
loop={'b_v2w3_53','b_v2w3_53k','b_v2w3_53cut','b_v2w3_53grow','b_v2w3_53pick'}
t=sum((j.get('metrics')or{}).get('tokens')or 0 for j in J if j['box'] in loop); print('loop',t/1e6,'ต่อกิ่งที่ส่ง(1087)',t/1087)
w=defaultdict(lambda:[0,0])
for j in J:
    if j.get('wasted'): w[lab[j['box']]][0]+=1; w[lab[j['box']]][1]+=j['wasted'].get('tokens',0)
for k,v in sorted(w.items(),key=lambda x:-x[1][1]): print(k,v)
print('เสียกับการตอบใหม่',sum(v[1] for v in w.values())/1e6)
r=defaultdict(Counter)
for j in J:
    for h in j.get('history') or []:
        e=str(h.get('error') or h.get('why') or h)[:400]; e=re.sub(r'[0-9a-f]{10}','ID',e); e=re.sub(r'\b[A-Z]\d+(-\d+)?\b','#',e); e=e.replace('แบบฟอร์ม: กติกาของกล่อง after: ','')
        r[lab[j['box']]][e[:130]]+=1
for k,c in r.items():
    print('##',k,sum(c.values()))
    for e,n in c.most_common(7): print('   ',n,e)
# เวลารอในคิว
run=defaultdict(list)
for j in J: run[j['trace']].append(j)
import statistics as S
d=[((max(x['finished_at'] for x in v if x.get('finished_at'))-min(x['created_at'] for x in v)).total_seconds()/60) for v in run.values() if any(x.get('finished_at') for x in v)]
print('นาทีต่อข่าว med',S.median(d),'max',max(d))
