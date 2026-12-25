"""ผมจัด 60 กิ่งเองก่อนเปิดคำตอบ astra (19 ธ.ค.) · ใหม่ = ข่าวใหม่ · เติม · ตัด"""
import json; from pathlib import Path; from collections import Counter
N={8,23,29,38,40,42,43,50,53}; F={2,3,7,12,14,15,17,18,30,31,34,37,39,45,49,52,54,55,56,59}
X=json.loads((Path(__file__).resolve().parents[2]/"เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/อ่าน60กิ่ง.json").read_text(encoding="utf8"))
R=[{"ข้อ":i,"id":x["id"],"b":x["b"],"ชั้น":x["depth"],"เดิม":x["ผมอ่านว่า"],"ทาง":"ใหม่" if i in N else "เติม" if i in F else "ตัด"} for i,x in enumerate(X,1)]
if __name__=="__main__":
    Path("ผมจัด60.json").write_text(json.dumps(R,ensure_ascii=False,indent=1),encoding="utf8"); print(Counter(r["ทาง"] for r in R)); print(sorted(Counter((min(r["ชั้น"],3),r["ทาง"]) for r in R).items()))
