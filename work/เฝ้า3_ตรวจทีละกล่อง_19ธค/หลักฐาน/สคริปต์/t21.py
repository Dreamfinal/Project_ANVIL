import pickle,re,json
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
L=[]
for i,d in S.items():
    n=B[d['ข่าวต้นทาง']].decode(); h=re.search(r'หัวข้อข่าว:\s*(.*)',n); L.append((h[1] if h else n[:80],i))
for h,i in sorted(L): print(i[:6],h[:105])
