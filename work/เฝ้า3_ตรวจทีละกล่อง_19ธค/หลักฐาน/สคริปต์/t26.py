import pickle,json,re
from collections import Counter
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'));T=pickle.load(open('bk2/trees.pkl','rb'))
c=Counter()
for p in P:
    if p['origin'].get('port')=='p_v2w3_53end_park': c[(str((p.get('data')or{}).get('failed'))[-160:])]+=1
print(c)
code=lambda p: next((m[1] for i in p['items'] if (m:=re.search(r'([0-9a-f]{10})',i['name']))),None)
ended={code(p) for p in P if str(p['origin'].get('port')).startswith('p_v2w3_53end')}
print('ต้นที่ชนเพดาน',len(ended),'คำถามในคิวที่ทิ้ง',sum(len(T[i]['คิว'])+len(T[i]['กำลังเจาะ']) for i in ended if i in T))
d=json.load(open('f3dev.json',encoding='utf8'))
print([ (e['from'],e['to'],e.get('maxHops')) for e in d['edges'] if '53' in str(e['from']) ][:12])
