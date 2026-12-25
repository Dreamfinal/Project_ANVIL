import pickle,json,re,random
from collections import Counter
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
jd=lambda d,k: json.loads(B[d[k]]) if k in d else {}
rows=pickle.load(open('bk2/judge60.pkl','rb'))
yes={8,17,23,29,38,42,43,50,53};part={3,14,15,18,31,34,37,40,45,52,55,56,59}
g=Counter()
for n,d in enumerate(rows,1): g[(min(d['depth'],5),'เป็นข่าวได้' if n in yes else 'ก้ำกึ่ง' if n in part else 'ไม่ใช่ข่าว')]+=1
for k in sorted(g): print(k,g[k])
# 62 เทียบกองที่กติกาคำนวณ
c=Counter(); cond=Counter()
for d in S.values():
    h=jd(d,'_หลักฐาน'); v=jd(d,'_ผลตรวจตัวเลข'); f={}
    for k in('_ข้อเท็จจริงลำต้น','_ข้อเท็จจริงกิ่ง'):
        for x in jd(d,k).get('ข้อเท็จจริง') or []: f[x['รหัส']]=x
    for k,p in h.items():
        if k[0] in 'TB' and k in f:
            x=f[k]; okk = x.get('ชนิด')=='ข้อเท็จจริง' and (x.get('ตรวจคำยก')=='ตรง' or (v.get(k)or{}).get('ผล')=='ตรง')
            c[('กติกาให้ผ่าน' if okk else 'กติกาให้มีเงื่อนไข', p if isinstance(p,str) else str(p))]+=1
for k,n in c.most_common(): print(k,n)
random.seed(5)
ids=[i for i in S if '_ห้องแก่น' in S[i]]
for i in random.sample(ids,14):
    d=S[i]; a=(jd(d,'_ห้องแก่น').get('คำตอบ')or{}).get('แก่น'); print('-',i,'\n   3.1:',a,'\n   3.3:',jd(d,'_แก่นข่าว').get('แก่น'))
