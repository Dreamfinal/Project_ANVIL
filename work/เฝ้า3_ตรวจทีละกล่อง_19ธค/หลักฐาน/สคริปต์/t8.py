import pickle,random,json
from collections import defaultdict
D=pickle.load(open('bk2/dug.pkl','rb')); sel,B=pickle.load(open('bk2/files3.pkl','rb'))
core={}
for r in sel:
    for n,s in r['it'].items():
        if n.startswith('_แก่นข่าว-') and n.endswith('.json'):
            core[n[10:20]]=json.loads(B[s]).get('แก่น','')
        if n.startswith('ใบงาน-'): core.setdefault('h'+n[6:16],B[s].decode('utf8')[:200])
        if n.startswith('ข้อมูลดิบ/ข่าวต้นทาง'): core.setdefault('n'+n[21:31] if False else 'n'+n.split('ต้นทาง-')[1][:10],B[s].decode('utf8')[:400])
ids=sorted({d['id'] for d in D if d['sent']}); random.seed(7); pick=random.sample(ids,14)
for i in pick:
    h=[l for l in core.get('n'+i,'').splitlines() if 'หัวข้อ' in l or l.startswith('#')][:2]
    print('=====',i,' | '.join(h)[:170]); print('แก่น:',core.get(i,'')[:220])
    for d in sorted([d for d in D if d['id']==i],key=lambda d:d['round']):
        print(f"  ร{d['round']} ชั้น{d['depth']} {d['b']} {'ส่ง' if d['sent'] else 'ตัด:'+str(d['cut'])[:22]} {d['facts']}ข้อ | {d['q'][:170]}")
