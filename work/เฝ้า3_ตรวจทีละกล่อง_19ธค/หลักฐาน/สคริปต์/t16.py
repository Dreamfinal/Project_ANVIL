# หน้าที่ดึงไม่ได้: ลำต้นและกิ่ง แยกโดเมน
import pickle,json,re
from collections import Counter,defaultdict
from urllib.parse import urlparse
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'));T=pickle.load(open('bk2/trees.pkl','rb'))
tr=Counter();bad=Counter();why=Counter();b2=Counter();n=0;nb=0
for i,d in S.items():
    x=json.loads(B[d['_ข้อเท็จจริงลำต้น']])
    n+=len(x.get('แหล่ง') or {}); 
    for u in x.get('ดึงไม่ได้') or []: bad[urlparse(u['url']).netloc]+=1; why[u.get('เหตุ','')[:40]]+=1
print('ลำต้น ดึงได้',n,'ดึงไม่ได้',sum(bad.values()),bad.most_common(15),why.most_common(8)); print(list(json.loads(B[d['_ข้อเท็จจริงลำต้น']])))
for t in T.values():
    nb+=sum(1 for s in t['แหล่ง'].values() if s.get('ดึง')=='ได้')
    for u in t['ดึงไม่ได้']: b2[urlparse(u['url']).netloc]+=1
print('กิ่ง ดึงได้',nb,'ไม่ได้',sum(b2.values()),b2.most_common(20))
