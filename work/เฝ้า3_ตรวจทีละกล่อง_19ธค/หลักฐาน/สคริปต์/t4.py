import pickle,zipfile,re,json
from collections import defaultdict,Counter
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
Z=zipfile.ZipFile("C:/Users/win11/Desktop/ANVIL/data/backups/anvil-auto-20261219-002133.zip")
want=re.compile(r'(^|/)(_กิ่งทั้งหมด|_กิ่งที่เลือก|_ข้อเท็จจริงข่าวต้นทาง|_ข้อเท็จจริงลำต้น|_ข้อเท็จจริงกิ่ง|_รวมผลกิ่ง|_หลักฐาน|_แก่นข่าว|_ห้องแก่น|_ห้องคาดหมาย|_ต้นไม้|_QC|_ราคา|_ล็อกราคา|_หัวหน้า|_ผู้อ่าน|_หมวดเจาะ|ใบงาน|ผลเจาะ|ผลคัดหลักฐาน|ข่าวต้นทาง|_ผลตรวจตัวเลข)-[0-9a-f]{10}(\.json|\.md|\.เดิม|\.json\.เดิม)$')
B={};rows=[]
bx={'b_v2w3_62':'62','b_v2w3_53pick':'pick','b_v2w3_53end':'end','b_v2w3_53grow':'grow','b_v2w3_52':'52','b_v2w3_write':'write','b_v2w3_43':'43','b_v2w3_61':'61'}
sel=[]
for p in P:
    b=bx.get(p['origin'].get('box'))
    if not b: continue
    its={i['name']:i['sha256'] for i in p['items'] if want.search(i['name']) and 'ข้อเสนอเดิม' not in i['name']}
    sel.append({'t':p['trace'],'b':b,'port':p['origin']['port'].split('_')[-1],'at':p['created_at'],'it':its,'all':[i['name'] for i in p['items']],'size':sum(i['size'] for i in p['items'])})
# keep every ship/out; for loop boxes only last per trace and port
sha={s for r in sel for n,s in r['it'].items()}
print(len(sel),len(sha))
miss=0
for s in sha:
    try: B[s]=Z.read('blobs/'+s)
    except KeyError: miss+=1
print('missing',miss,sum(map(len,B.values()))/1e6)
pickle.dump((sel,B),open('bk2/files3.pkl','wb'))
