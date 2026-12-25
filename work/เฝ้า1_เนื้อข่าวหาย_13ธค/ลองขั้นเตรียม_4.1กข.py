import json,sys,subprocess,shutil,hashlib
from pathlib import Path
S=Path(sys.argv[1]); R=Path("work/เฝ้า1_ด่านประตู_6ธค/ใหม่/4.1ข News Value/ด่านประตู.rules.py").resolve()
src=(S/"boxes/b_v2w1_41.txt").read_text(encoding="utf-8")
import re
parts=re.split(r"\n@@(?=[^\n]+\.(?:py|json)\n)",src); rk=[p for p in parts if p.split("\n",1)[0].endswith(".rules.py")][0]
ra=S/"rules41a.py"; ra.write_text(rk.split("\n",1)[1],encoding="utf-8")
def job(name,news,extra,ports,label):
    d=S/"jobs"/(name+news.stem); shutil.rmtree(d,ignore_errors=True); (d/"in"/label).mkdir(parents=True)
    shutil.copy(news,d/"in"/label/news.name); v=json.loads((news.parent/(news.name+".values.json")).read_text(encoding="utf-8"))
    fs={ "_data-1.json":{"values":v},**extra(v)}
    for k,x in fs.items(): (d/"in"/label/k).write_text(json.dumps(x,ensure_ascii=False),encoding="utf-8")
    inp=[p.relative_to(d).as_posix() for p in (d/"in").rglob("*") if p.is_file()]
    (d/"_form_job.json").write_text(json.dumps({"inputs":inp,"ports_out":ports,"capabilities":{"form_result_folders":True,"form_result_from":True},"notes":{}},ensure_ascii=False),encoding="utf-8")
    (d/"note.md").write_text("# ลำดับเทรนด์\n",encoding="utf-8")
    (d/"ports.json").write_text(json.dumps({"notes":{k:{"file":"note.md","editable":True} for k in("ลำดับเทรนด์","ผลคัดข่าว v2")}},ensure_ascii=False),encoding="utf-8")
    return d
import glob
bad=0
for i in [Path(p).stem.split("-")[1] for p in glob.glob(str(S/"t1/new/ข่าว/*.md"))]:
    n=S/f"t1/new/ข่าว/ryt9-{i}.md"
    for nm,rule,ports,ex in(("a",ra,["ติดป้ายแล้ว","พักงาน"],lambda v:{}),("b",R,["คิวก","คิวข","คิวรอ","ทิ้ง","พักงาน"],lambda v:{f"_ป้ายข่าว-{hashlib.sha256(v['url'].encode()).hexdigest()[:10]}.json":{"ข่าว":hashlib.sha256(v['url'].encode()).hexdigest()[:10],"เรื่องโดยย่อ":"ทดสอบ","เหตุการณ์ในข่าว":["ทดสอบ"]}})):
        d=job(nm,n,ex,ports,"ข่าว"); r=subprocess.run([sys.executable,str(rule),"before",str(d)],cwd=d,capture_output=True,text=True,encoding="utf-8",timeout=60)
        fb=d/"_form_before.json"; j=json.loads(fb.read_text(encoding="utf-8")) if fb.exists() else None
        bad+= r.returncode!=0 or not j or 'error' in j
        if i in('12862420','12862724') or not j or 'error' in (j or {}): print(i,"4.1"+{"a":"ก","b":"ข"}[nm],"exit",r.returncode,r.stdout.strip()[:160],r.stderr.strip()[-300:],"|",{k:(len(str(x)) if len(str(x))>200 else x) for k,x in (j or {}).items()})

print("ไม่ผ่าน",bad)
