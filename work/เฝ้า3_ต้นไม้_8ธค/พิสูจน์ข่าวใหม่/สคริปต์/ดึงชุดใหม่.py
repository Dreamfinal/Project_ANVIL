"""พิสูจน์ข่าวใหม่ ขั้น 1 → 2 (คุณTop 10 ธ.ค. 2569 "อนุญาต เริ่มชุด 1"): ดึงข่าวจาก 📥 "ข่าวใหม่ ryt9 (แล็บ)" ของ "แล็บดึงข่าว ryt9"
(คุณTop 10 ธ.ค. 2569 "สร้างแล็บดึงข่าว": เฝ้า 1 จริงยังไม่มีสายของเรา จึงไม่ใช้กล่อง 1.4 จริงแล้ว · แล็บก๊อปกรุ๊ปดึงข่าวมาทั้งกรุ๊ป
สคริปต์ 1.1 และ 1.4 ตัวเดียวกับของจริง · สร้างด้วย สร้างแล็บดึงข่าว.py · กด ▶ ด้วย รันแล็บดึงข่าว.py)
อ่านอย่างเดียว (ไม่ย้าย ไม่ลบ) แล้วตัดซ้ำชั้น 1 ตามล็อกกติกา ข้อ ก3:
  - เลขข่าว ryt9 หรือรหัสข่าว อยู่ใน รหัสที่เคยเห็น_10ธค.json → ตัด
  - ลิงก์ซ้ำกับชุดก่อนหน้าของงานนี้ (ชุด1 … ชุดN-1) → ตัด (เก็บชิ้นที่มาก่อน)
  - ข่าวที่ไม่ใช่ ryt9 → ไม่เอา (ชุด 147 เป็น ryt9 ล้วน)
ออก: ชุดN/pieces.json (ทุกชิ้น + เหตุที่ตัด) · ชุดN/ข่าว/<รหัส>/ข่าวต้นทาง.md · ชุดN/กรรมการ/รายชื่อข่าว-K.md (ชิ้นที่เหลือ แบ่งให้กรรมการอ่านทีละราว 50)
python ดึงชุดใหม่.py <N>
"""
import hashlib, json, re, sys, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8790"
SRC, SRC_NODE = "แล็บดึงข่าว ryt9", "t_lab_ryt9_out"  # 📥 ข่าวใหม่ ryt9 (แล็บ) · เดิมอ่านกล่อง 1.4 ของเฝ้า 1 จริง
N = int(sys.argv[1]); OUT = H / f"ชุด{N}"
assert not (OUT / "pieces.json").exists(), f"{OUT.name} ดึงไปแล้ว ไม่ทับ"
def get(p):
    with urllib.request.urlopen(API + p, timeout=120) as r: return r.read()
def nid(u): return hashlib.sha256(u.strip().strip("<>").strip().encode("utf-8")).hexdigest()[:10]
seen = json.loads((H / "รหัสที่เคยเห็น_10ธค.json").read_text(encoding="utf-8"))
NUMS, HEX = set(seen["เลขข่าว_ryt9"]), set(seen["รหัสข่าว"])
before = {p["data"]["values"]["url"] for k in range(1, N) for p in json.loads((H / f"ชุด{k}" / "pieces.json").read_text(encoding="utf-8"))}
st = json.loads(get(f"/api/flows/{urllib.parse.quote(SRC)}/stock/{SRC_NODE}"))
assert not st.get("more"), "ชิ้นในที่เก็บมากกว่าที่อ่านได้ในครั้งเดียว (300) · ANVIL อ่านต่อหน้าไม่ได้"
assert st["pieces"], "ที่เก็บว่าง: กด ▶ ด้วย รันแล็บดึงข่าว.py รายชื่อ แล้ว แจกงาน ก่อน"
pieces, keep, urls = [], [], set()
for p in st["pieces"]:
    url, title = p["data"]["values"]["url"], p["data"]["values"]["title"]
    fid, m = nid(url), re.search(r"ryt9\.com/s/\w+/(\d+)$", url)
    why = ("ไม่ใช่ ryt9" if not m else "เคยเห็นแล้ว" if (m[1] in NUMS or fid in HEX)
           else "ซ้ำชุดก่อน" if url in before else "ซ้ำในชุดนี้" if url in urls else None)
    urls.add(url)
    (it,) = p["items"]
    text = get(f"/api/blobs/{it['sha256']}")
    assert hashlib.sha256(text).hexdigest() == it["sha256"]
    if why is None:
        d = OUT / "ข่าว" / fid; d.mkdir(parents=True, exist_ok=True); (d / "ข่าวต้นทาง.md").write_bytes(text)
        keep.append(f"- {fid} · {title[:120]}")
    pieces.append({"รหัส": fid, "ตัดเพราะ": why, "items": p["items"], "data": p["data"]})
OUT.mkdir(exist_ok=True)
(OUT / "pieces.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "กรรมการ").mkdir(exist_ok=True)
keep.sort(); k = max(1, -(-len(keep) // 50))
for i in range(k):
    (OUT / "กรรมการ" / f"รายชื่อข่าว-{i + 1}.md").write_text("\n".join(keep[i::k]) + "\n", encoding="utf-8")
from collections import Counter
print(f"ชุด{N}: ในกล่อง {len(pieces)} · เหลือ {len(keep)} · ตัด {dict(Counter(p['ตัดเพราะ'] for p in pieces if p['ตัดเพราะ']))}")
