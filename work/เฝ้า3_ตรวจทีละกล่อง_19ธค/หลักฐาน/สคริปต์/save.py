import pickle,json,zipfile,sys
W=sys.argv[1]
T=pickle.load(open('bk2/trees.pkl','rb'));D=pickle.load(open('bk2/dug.pkl','rb'));R=pickle.load(open('bk2/judge60.pkl','rb'));S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
yes={8,17,23,29,38,42,43,50,53};part={3,14,15,18,31,34,37,40,45,52,55,56,59}
json.dump([{**{k:d[k] for k in('id','b','depth','round','q','ans','facts')},"ผมอ่านว่า":'เป็นข่าวได้' if n in yes else 'ก้ำกึ่ง' if n in part else 'ไม่ใช่ข่าว'} for n,d in enumerate(R,1)],open(W+'/หลักฐาน/อ่าน60กิ่ง.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
keep=('_แก่นข่าว','_ห้องแก่น','_ห้องคาดหมาย','_ข้อเท็จจริงลำต้น','_กิ่งทั้งหมด','_หลักฐาน','ใบงาน','ข่าวต้นทาง','ผลคัดหลักฐาน','ก่อน__QC','_ผู้อ่าน')
with zipfile.ZipFile(W+'/หลักฐาน/ผลจริง_เฝ้า3v2_16-18ธค.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('สมุดต้นไม้.json',json.dumps(T,ensure_ascii=False)); z.writestr('กิ่งที่เจาะ.json',json.dumps(D,ensure_ascii=False))
    for i,d in S.items():
        for k in keep:
            if k in d: z.writestr(f'{i}/{k}',B[d[k]])
