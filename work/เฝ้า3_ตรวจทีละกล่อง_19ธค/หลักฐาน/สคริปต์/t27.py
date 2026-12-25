# เดินใบงานใหม่ของเฝ้า 2 เข้ากล่องของเฝ้า 3 Dev · ขั้นก่อนถาม AI เท่านั้น · 0 token
import sys,json,hashlib,tempfile,shutil,subprocess,pickle,re
from pathlib import Path
W=Path('C:/Users/win11/Desktop/ANVIL/work'); sys.path.insert(0,str(W/'เฝ้า2_แก้ใหม่_19ธค')); sys.argv=['x','สอบ2']
import ห้องลอง as R
real=R.LU.ask
def only(key,prompt,schema,again=0):
    tag=hashlib.sha256((prompt+json.dumps(schema,ensure_ascii=False)+(f"#{again}" if again else "")).encode()).hexdigest()[:8]
    if not (R.LU.OUT/f"{key}-{tag}"/"meta.json").exists(): return {"พัง":"ไม่มีคำตอบเก่า","tokens":0}
    return {**real(key,prompt,schema,again),"tokens":0}
R.LU.ask=only
F=Path('f3now').resolve(); box=lambda s: next(F.glob(s+'_*')); rule=lambda b: next(b.glob('*.rules.py'))
CAP={**R.CAP,"form_web_search":True}
def go(rules,files,label,stage='before',attempt=1,side=None,notes=None):
    d=Path(tempfile.mkdtemp(prefix='f3w-'))
    try:
        for n,t in files.items(): p=d/'in'/'รับ'/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(t if isinstance(t,bytes) else t.encode())
        if side: (d/'in'/'รับ'/'_data-1.json').write_text(json.dumps(side,ensure_ascii=False),encoding='utf8')
        ins=[str(p.relative_to(d)).replace('\\','/') for p in (d/'in').rglob('*') if p.is_file()]
        (d/'_form_job.json').write_text(json.dumps({"inputs":ins,"box_label":label,"ports_out":[],"ways":{},"attempt":attempt,"capabilities":CAP},ensure_ascii=False),encoding='utf8')
        nt={}
        for k,v in (notes or {}).items(): (d/'note.md').write_text(v,encoding='utf8'); nt[k]={"file":"note.md","editable":True}
        (d/'ports.json').write_text(json.dumps({"notes":nt,"inputs":{"รับ":"in/รับ"},"outputs":{"ข่าว":"out/ข่าว"}},ensure_ascii=False),encoding='utf8')
        if stage=='py':
            r=subprocess.run([sys.executable,'-X','utf8',str(rules)],cwd=d,capture_output=True,text=True,encoding='utf8')
            return r.stdout.strip()[-250:] or r.stderr[-300:], {p.name:p.read_bytes() for p in (d/'out').rglob('*') if p.is_file()} if (d/'out').exists() else {}
        r=subprocess.run([sys.executable,'-X','utf8',str(rules),stage,str(d)],cwd=d,capture_output=True,text=True,encoding='utf8')
        p=d/'_form_before.json'; return (json.loads(p.read_text(encoding='utf8')) if p.exists() else {'error':r.stderr[-400:]}), r.stdout.strip()[-200:]
    finally: shutil.rmtree(d,ignore_errors=True)
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
n=0
for ed,fn in(('สอบ2','ข้อสอบ2.json'),('สอบ1','ข้อสอบ_ชุด1.json')):
    raw=json.load(open(W/'เฝ้า2_แก้ใหม่_19ธค'/fn,encoding='utf8')); cs=sorted(set(re.findall(r'\b[0-9a-f]{10}\b',json.dumps(raw))))
    for c in cs:
        if n>=8: break
        try: x=R.story(c,ed)
        except Exception as e: continue
        if 'b' not in x or 'พัง' in x['b']: continue
        f=x['b']['files']; n+=1; hd=json.loads(f[f'ข้อมูลดิบ/_หัวหน้า-{c}.json'])
        msg,out=go(box('1.1')/'ติดป้ายหัวข้อข่าว.py',f,'1.1 ติดป้ายหัวข้อข่าว','py')
        print('■',ed,c,R.HEAD[c][:70],'| เจาะลำต้น',hd.get('เจาะลำต้น')); print('  1.1',msg[:230])
        f2={**f,**{k:v for k,v in out.items() if k.startswith('_หัวข้อข่าว')}}
        a,_=go(rule(box('1.3')),f2,'1.3 เทียบข่าวซ้ำ',side={"ถังจำ":{"ของเก่าที่ใกล้เคียง":[{"label":"หุ้น X ลดลงเท่าไร","percent":62,"at":"2026-12-18"}]}}); print('  1.3',a.get('error') or ('ถาม AI' if 'prompt' in a else 'ตอบเอง'))
        cat=json.loads(f[f'_หมวดเจาะ-{c}.json'])['หมวดเจาะ']; b=next(F.glob(f'2.*dig_{cat}'))
        a,o=go(rule(b),f,f'2.8 นักค้น · {cat}'); print('  2.x',cat,a.get('error') or (len(a.get('attach',[])),len(a.get('prompt',''))))
        # กล่องหลังลำต้น: ยืมลำต้นกับแก่นของรอบจริง
        if c in S and '_แก่นข่าว' in S[c]:
            d=S[c]; g={**f,f'_ข้อเท็จจริงลำต้น-{c}.json':B[d['_ข้อเท็จจริงลำต้น']],f'_แก่นข่าว-{c}.json':B[d['_แก่นข่าว']],f'ผลเจาะ-{c}.md':B[d['ผลเจาะ']]}
            a,o=go(rule(box('3.1')),g,'3.1 นักข่าวบอกแก่นข่าว'); print('  3.1',a.get('error') or len(a.get('prompt','')))
            a,o=go(rule(box('4.1')),g,'4.1 แตกกิ่ง'); print('  4.1',a.get('error') or ('ตอบเอง: ไม่มีกิ่ง' if 'result' in a else f"ถาม AI {len(a['prompt'])} ตัวอักษร"), o[-120:])
