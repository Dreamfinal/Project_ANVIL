import pickle,json,re,random
D=pickle.load(open('bk2/dug.pkl','rb'));S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
random.seed(11); sent=[d for d in D if d['sent'] and d['facts']]
print(len(sent))
rows=[]
for lo,hi in((1,1),(2,2),(3,3),(4,4),(5,12)):
    s=[d for d in sent if lo<=d['depth']<=hi]; rows+=random.sample(s,12)
random.shuffle(rows); pickle.dump(rows,open('bk2/judge60.pkl','wb'))
for n,d in enumerate(rows,1):
    x=S[d['id']]; news=B[x['ข่าวต้นทาง']].decode(); h=re.search(r'หัวข้อข่าว:\s*(.*)',news)
    print(f"{n}. หัว: {h[1][:120] if h else ''}\n   ถาม: {d['q'][:200]}\n   ตอบ: {d['ans'][:210]}")
