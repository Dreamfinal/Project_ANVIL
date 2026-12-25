import zipfile,json,re
z=zipfile.ZipFile("C:/Users/win11/Desktop/ANVIL/work/เฝ้า1_ตรวจทีละกล่อง_19ธค/หลักฐาน/ผลจริง_v2_16-18ธค.zip")
T=[json.loads(l) for l in z.read("ตาราง.jsonl").decode("utf8").splitlines()]
V=[t for t in T if t["กล่อง"]=="2.4ตัดสิน" and t["เวลา"]>="2026-12-17 22:15"]
card={re.search(r"([0-9a-f]{10})",n).group(1):n for n in z.namelist() if n.startswith("ใบข่าว/")}
W=re.compile(r"\b(?:highest|lowest|record(?:[- ](?:high|low))?|all[- ]time|(?:\d+|one|two|three|multi)[- ](?:year|month|decade)s?[- ](?:high|low)s?|(?:largest|biggest|fastest|slowest|weakest|strongest|steepest|most|worst|best)\b.{0,40}\b(?:in|since)\b.{0,25}\b(?:year|month|decade|record|\d{4}))|สูงสุด|ต่ำสุด|ประวัติการณ์|มากที่สุดในรอบ|น้อยที่สุดในรอบ",re.I)
E=[]
for v in V:
    d=json.loads(z.read(f"2.4ตัดสิน/{v['ข่าว']}-_คัดข.json"));M=d["News Value"]["ผลกระทบ"]["การขยับ"]
    if any(m["ชนิด"]=="ตัวเลขเศรษฐกิจที่ทางการรายงาน" and (m.get("ตรงหัวข่าว") or m is M[0]) for m in M): E.append(v)
print("econ stories",len(E))
A=[];B=[];C=[]
for v in E:
    L=[l.strip() for l in z.read(card[v["ข่าว"]]).decode("utf8","replace").split("## เนื้อข่าว",1)[-1].splitlines() if l.strip() and not l.startswith("คัดจากหน้า")]
    h=W.search(v["หัวข่าว"]);b=next((l for l in L[:4] if W.search(l)),None)
    (A if h else B if b else C).append((v,b))
for nm,X in(("HEADLINE",A),("LEAD ONLY",B),("NONE",C)):
    print("==",nm,len(X))
    for v,b in X:
        m=W.search(b) if b else None;print(" ",v["ทางออก"],"|",v["หัวข่าว"][:105],"|",(b[max(0,m.start()-60):m.end()+50] if m and nm!="HEADLINE" else ""))
