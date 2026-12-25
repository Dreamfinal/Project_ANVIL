import json,pickle,re,random
from pathlib import Path
H=Path(__file__).parent; S="C:/Users/win11/AppData/Local/Temp/claude/s/673676184554/scratchpad"
rows,B=pickle.load(open(S+"/bk2/rows.pkl","rb")); tk=json.load(open(S+"/bk2/tickets.json",encoding="utf8"))
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
o=[(H/"หัวจดหมาย.md").read_text(encoding="utf8"),"\n## 5. ข่าว 69 ใบที่หัวหน้าพัก (รุ่นปัจจุบัน ทุกใบ)\nหัวข่าว | ผู้อ่านหลักที่ได้ | นักสืบตอบ\n"]
for r in rows:
    if r["กล่อง"]=="1.3" and r["ทาง"]=="p_20c_stop" and r["เวลา"]>="2026-12-17 23:20":
        d=F(r,"_หัวหน้า-")["คำตอบ"]["นักสืบ"]; o.append(f"- {r['หัวข่าว'][:130]} | {F(r,'_ผู้อ่าน-')['ผู้อ่านเป้าหมาย'][:70]} | {d['ตัวเลขเงิน'][:60] or '-'} · {d['เป็นเงินของ'][:22]} · {d['อยู่ที่'][:20]}")
random.seed(19); SAMPLE=random.sample([tuple(x) for x in tk],60)
o.append("\n## 6. ใบงานสุ่ม 60 ใบ (จาก 223)\nหัวข่าว | หมวด | ผู้อ่านหลัก | คำถามหลัก | (ลำต้น = เจาะแค่ลำต้น)\n")
o+=[f"- {'(ลำต้น) ' if x[6] else ''}{(x[1] or '')[:140]} | {x[2]} | {x[3][:80]} | {x[4][:330]}" for x in SAMPLE]
o.append("\n## 7. ตัวอย่างเต็ม\n")
def body(r): t=F(r,"ข่าวต้นทาง-"); return t.split("## เนื้อข่าว")[-1].strip()[:2600]
def one(rx,box): return next(r for r in rows if r["กล่อง"]==box and r["เวลา"]>="2026-12-17 22:15" and re.search(rx,r["หัวข่าว"] or ""))
r=one("^BOJ raises interest rates to 31-year high","1.3"); h=F(r,"_หัวหน้า-"); g=F(r,"_กลุ่มผู้อ่าน-")
o+=[f"### ก. ถูกพัก: {r['หัวข่าว']}\n{body(r)}\n\nกลุ่มจาก 1.1: {json.dumps([(q['กลุ่มคน'],q['ทาง']) for q in g['กลุ่ม']],ensure_ascii=False)}\n\nคำตอบหัวหน้า: {json.dumps(h['คำตอบ'],ensure_ascii=False)}\nเหตุผล: {h['เหตุผล']}\n"]
code={x[0]:x for x in tk}
for nm,rx in (("ข","US caps AI chip sales to China"),("ค","migrant shipwreck"),("ง","1dba7ccaaa"),("จ","Block Inc. fined")):
    c=next(k for k,x in code.items() if k==rx or re.search(rx,x[1] or "")); r=next(q for q in rows if q["กล่อง"]=="1.5" and q["ข่าว"]==c); u=F(r,"ใบงาน-").split("## ไฟล์ที่ส่งต่อ")[0]
    o.append(f"### {nm}. ใบงานจริง: {code[c][1]}\nเนื้อข่าว (ตัดมา):\n{body(r)}\n\nใบงานที่ได้:\n{u}\n")
o.append((H/"ท้ายจดหมาย.md").read_text(encoding="utf8"))
for b,t in (("1.1","คู่มือ 1.1 เต็ม"),("1.3","คู่มือ 1.3 เต็ม"),("1.5","คู่มือ 1.5 เต็ม")): o.append(f"\n## ภาคผนวก · {t}\n```\n"+Path(f"{S}/f2/{b}/AGENTS.md").read_text(encoding="utf8")+"\n```\n")
t="\n".join(o).replace("คุณTop","เจ้าของ").replace("คุณBig","ทีม").replace("ANVIL","ระบบ")
assert not re.search(r"toptop|win11|C:/|C:\\|10\.0\.0\.",t); (H/"โจทย์_รอบ1.md").write_text(t,encoding="utf8"); print(len(t),"ตัวอักษร")
