import pickle,json,re,sys
from collections import Counter,defaultdict
exec(open("C:/Users/win11/Desktop/ANVIL/work/เฝ้า2_ตรวจทีละกล่อง_19ธค/หลักฐาน/สคริปต์/s2a.py",encoding='utf8').read().split('if __name__')[0])
J=L("8371ccf2","jobs");P=L("8371ccf2","packets")
import os
fl=[f for f in os.listdir('f4now')]; print(fl[:60])
m={}
for f in fl:
    x=re.match(r'([\d.]+)_(.*)',f)
    if x: m[x[2]]=f
try:
    n=json.load(open('f4now/flow.json',encoding='utf8')); n=n.get('flow',n); m={x['id']:x['label'] for x in n['nodes']}
except Exception as e: print(e)
pickle.dump((J,P,m),open('bk2/w4.pkl','wb'))
code=lambda p: next((y[1] for i in p['items'] if (y:=re.search(r'ใบงาน-([0-9a-f]{10}(?:-B\d+)?)\.md$',i['name']))),None) or next((y[1] for i in p['items'] if (y:=re.search(r'([0-9a-f]{10}-B\d+)',i['name']))),None) or next((y[1] for i in p['items'] if (y:=re.search(r'([0-9a-f]{10})',i['name']))),None)
c=defaultdict(set);n=Counter()
for p in P:
    o=p['origin'];k=(m.get(o.get('box'),o.get('box')),str(o.get('port')));n[k]+=1;c[k].add(code(p))
for k,v in sorted(c.items(),key=str): print(k,n[k],'เรื่อง',len(v),'กิ่ง',sum('-B' in str(x) for x in v))
tok=Counter()
for j in J: tok[m.get(j['box'],j['box'])]+=(j.get('metrics')or{}).get('tokens')or 0
print(tok.most_common(30),sum(tok.values())/1e6)
