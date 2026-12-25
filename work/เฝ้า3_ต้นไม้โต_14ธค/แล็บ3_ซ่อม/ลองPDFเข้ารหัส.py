import types,tempfile,re,html,html.parser,urllib.parse,os,datetime
from pathlib import Path
t=Path("53.rules.ซ่อม").read_text(encoding="utf8")
ft=types.ModuleType("ft"); exec(compile(Path("fetch_text_ฝังอยู่.py").read_text(encoding="utf8"),"ft","exec"),ft.__dict__)
for src,name in ((Path("../แล็บ2/53.rules.แล็บ").read_text(encoding="utf8"),"เดิม"),(t,"ซ่อม")):
    ns={"ft":ft,"re":re,"html":html,"tempfile":tempfile,"os":os,"Path":Path,"urllib":urllib,"plain":lambda u:u,"locked":set()}
    i=src.index("def read(url: str)"); exec(src[i:src.index("def pick_pdfs(")],ns)
    x=ns["read"]("https://www.city.sendai.jp/zese-kanri/kurashi/tetsuzuki/zekin/oshirase/documents/shohizeihikisage2.pdf")
    print(name,x[1] or "อ่านได้",x[2],len(x[0] or ""),repr((x[0] or "")[:120]))
