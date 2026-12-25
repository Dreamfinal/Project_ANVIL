import pickle,json,re
from collections import Counter,defaultdict
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'));T=pickle.load(open('bk2/trees.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
code=lambda p: next((m[1] for i in p['items'] if (m:=re.search(r'([0-9a-f]{10})',i['name']))),None)
byid={p['_id']:p for p in P}
park=[p for p in P if p['origin'].get('port') in('p_v2w3_53_park','p_v2w3_53cut_park','p_v2w3_53grow_park')]
print({k:str(v)[:300] for k,v in park[3].items() if k!='items'})
# งานที่พ่นทางพัก
je={}
for j in J:
    if j.get('failed_to') or j.get('error'): je.setdefault(j['trace'],[]).append((lab[j['box']],j['attempt'],str(j.get('error'))[:170]))
why=Counter();ex=[]
for p in park:
    jid=p['origin'].get('job') or p['origin'].get('job_id'); d=p.get('data') or {}
    s=json.dumps({k:v for k,v in p.items() if k not in('items',)},default=str,ensure_ascii=False)
    m=re.search(r'(เกิน|วนครบ|MAX|hop|ลองครบ|ยังไม่มีข้อเท็จจริง|ดึง|limit)[^"]{0,60}',s); why[(p['origin']['port'][7:],m[0][:60] if m else 'ไม่บอก')]+=1
print(why.most_common(20))
h=Counter((lab[j['box']],j['attempt'],j['status']) for j in J if j['box']=='b_v2w3_53'); print(h)
end=defaultdict(list)
for p in P:
    c=code(p)
    if p['origin'].get('port') in('p_pick_done','p_v2w3_53end_out','p_v2w3_53end_park','p_v2w3_53grow_out'): end[c].append((str(p['created_at'])[5:16],p['origin']['port']))
x=Counter()
for i,t in T.items():
    k=tuple(sorted({a[1].replace('p_v2w3_','').replace('p_','') for a in end.get(i,[])})) or ('ไม่มีจุดจบ (ค้างตอนหยุด)',)
    x[(k,'คิวเหลือ' if t['คิว'] or t['กำลังเจาะ'] else 'คิวหมด')]+=1
for k,n in x.most_common(): print(n,k)
print('รอบ 10:',Counter(tuple(sorted({a[1] for a in end.get(i,[])})) for i,t in T.items() if t['รอบ']==10))
i=next(i for i,t in T.items() if t['รอบ']==10); print(i,T[i]['บันทึก'][-5:],len(T[i]['คิว']),end.get(i))
