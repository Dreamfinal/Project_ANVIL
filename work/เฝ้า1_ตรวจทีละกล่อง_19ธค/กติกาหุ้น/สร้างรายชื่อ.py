"""สร้างรายชื่อหุ้นใหญ่ (เส้น 5%) จากอันดับมูลค่าบริษัท 19 ธ.ค. 2569: โลก 300 อันดับแรก + ไทย 30 อันดับแรก + แบรนด์ที่คนรู้จักแต่ไม่ติดอันดับ
หุ้นที่ไม่อยู่ในรายชื่อ = เส้น 8% · ชื่ออังกฤษเทียบตัวใหญ่เล็กตรง (Visa ไม่ใช่ visa) · ชื่อไทยอยู่ตรงไหนของหัวข่าวก็ได้"""
import json, re
from pathlib import Path
H = Path(__file__).parent
R = json.loads((H / "อันดับมูลค่า_19ธค.json").read_text(encoding="utf8"))
WORLD = [n for u, v in R.items() if "thailand" not in u for n, _ in v]
THAI = [(n, re.sub(r"^\d+", "", c).split(".")[0].split("-")[0]) for u, v in R.items() if "thailand" in u for n, c in v][:30]
BRANDS = ["Nike", "Stellantis", "Adidas", "Nintendo", "Volkswagen", "BMW", "Mercedes-Benz", "Ferrari", "Honda", "Nissan", "Hyundai", "Ford", "General Motors", "Target Corp", "PayPal",
          "FedEx", "Delta Air Lines", "United Airlines", "Lufthansa", "Singapore Airlines", "Heineken", "Danone", "Burberry", "Estee Lauder", "Chipotle", "Electronic Arts",
          "Bayer", "Nokia", "Ericsson", "Panasonic", "Canon", "Baidu", "JD.com", "Meituan", "Grab", "Sea Ltd", "Lenovo", "LG", "Warner Bros", "Paramount", "eBay", "Zoom Communications", "Kraft Heinz",
          "Colgate", "Best Buy", "Gap Inc", "H&M", "Tesco", "Vodafone", "Barclays", "Deutsche Bank", "IndiGo"]
CUT = re.compile(r"\s+(?:Holdings?|Group|Corporation|Corp\.?|Company|Companies|Platforms|Limited|Technology|Technologies|Financial|plc|SE|& Co\.?|Worldwide|International|Motor)\b.*$|,? Inc\.?$", re.I)
KEEP = {"American Express", "General Electric", "Morgan Stanley", "Texas Instruments"}
FIX = {"Alphabet (Google)": ["Alphabet", "Google"], "NVIDIA": ["NVIDIA", "Nvidia"], "Meta Platforms (Facebook)": ["Meta", "Facebook"], "JPMorgan Chase": ["JPMorgan"], "Bank of America": ["Bank of America", "BofA"],
       "Walt Disney": ["Disney"], "McDonald": ["McDonald"], "QUALCOMM": ["Qualcomm", "QUALCOMM"], "General Electric": ["General Electric", "GE Aerospace"], "Samsung": ["Samsung"], "Booking Holdings (Booking.com)": ["Booking"],
       "Lowe's Companies": ["Lowe's", "Lowe’s"], "SoftBank Group Corp.": ["SoftBank"], "BNY Mellon (Bank of New York Mellon)": ["BNY Mellon"], "LVMH": ["LVMH"], "PDD Holdings (Pinduoduo)": ["PDD", "Pinduoduo"],
       "Foxconn (Hon Hai Precision Industry)": ["Foxconn", "Hon Hai"], "Deere & Company (John Deere)": ["John Deere", "Deere"], "NTT (Nippon Telegraph & Telephone)": ["NTT"], "Arm Holdings": ["Arm Holdings"],
       "Southern Company": ["Southern Company"], "Progressive": ["Progressive Corp"], "Safran": ["Safran"], "Eaton": ["Eaton"], "Tata Consultancy Services": ["TCS", "Tata Consultancy"], "Investor AB": ["Investor AB"], "International Holding Company": ["International Holding"], "Exxon Mobil": ["Exxon"], "Procter & Gamble": ["Procter & Gamble", "P&G"], "Hermès": ["Hermès", "Hermes"], "Nestlé": ["Nestlé", "Nestle"], "L'Oréal": ["L'Oréal", "L’Oréal", "L'Oreal"],
       "Thermo Fisher Scientific": ["Thermo Fisher"], "Pepsico": ["PepsiCo", "Pepsi"], "State Bank of India": ["SBI", "State Bank of India"], "Moody's": ["Moody's", "Moody’s"], "Williams Companies": ["Williams Cos"], "United Parcel Service": ["UPS"], "The Travelers Companies": ["Travelers Companies"], "Itōchū Shōji": ["Itochu"], "Mitsui Bussan": ["Mitsui"], "KIOXIA Holdings Corporation": ["Kioxia"], "Bharti Airtel": ["Airtel"],
       "Recruit": ["Recruit Holdings"], "Home Depot": ["Home Depot"], "Union Pacific Corporation": ["Union Pacific"], "Waste Management": ["Waste Management"], "Delta Electronics": ["Delta Electronics"], "Sandisk": ["Sandisk", "SanDisk"],
       "Siemens Energy": ["Siemens Energy"], "Micron Technology": ["Micron"], "Marvell Technology": ["Marvell"], "UnitedHealth": ["UnitedHealth"], "Berkshire Hathaway": ["Berkshire"], "Intercontinental Exchange": ["Intercontinental Exchange"]}
TH = {"Apple": ["แอปเปิล"], "Alphabet (Google)": ["อัลฟาเบท", "กูเกิล"], "NVIDIA": ["เอ็นวิเดีย", "อินวิเดีย"], "Microsoft": ["ไมโครซอฟท์"], "Amazon": ["แอมะซอน", "อเมซอน"], "Tesla": ["เทสลา"],
      "Meta Platforms (Facebook)": ["เมตา"], "Samsung": ["ซัมซุง"], "Toyota": ["โตโยต้า"], "Alibaba": ["อาลีบาบา"], "Tencent": ["เทนเซ็นต์"], "Boeing": ["โบอิ้ง"], "Starbucks": ["สตาร์บัคส์"], "Coca-Cola": ["โคคา-โคลา"],
      "Walt Disney": ["ดิสนีย์"], "McDonald": ["แมคโดนัลด์"], "Intel": ["อินเทล"], "Micron Technology": ["ไมครอน"], "Nike": ["ไนกี้"], "Sony": ["โซนี่"], "SoftBank Group Corp.": ["ซอฟต์แบงก์"], "BYD": ["บีวายดี"]}


def base(n):
    if n in KEEP: return n
    s = re.sub(r"\s*\(.*?\)", "", n).strip()
    c = CUT.sub("", s).strip()
    return c if len(c) >= 3 and c.lower() not in ("china", "general", "american", "bank", "national", "southern", "palo alto", "applied", "thermo") else s


NOT_EN = {"TRUE", "OR", "THAI", "TOP", "BAY", "BH", "SCB", "MINT", "DELTA", "GULF"}  # ชื่อย่อหุ้นไทยที่เป็นคำอังกฤษ ใช้เฉพาะหัวข่าวภาษาไทย
names = {}
for n in [*WORLD, *BRANDS]: names[n] = list(dict.fromkeys([*FIX.get(n, [base(n)]), *TH.get(n, [])]))
thai = {n: list(dict.fromkeys([c if c != "PTT" else "PTT", re.sub(r"\s*\(.*?\)| PCL", "", n).strip()])) for n, c in THAI}
(H / "รายชื่อหุ้นใหญ่.json").write_text(json.dumps({"โลกและแบรนด์": names, "ไทย": thai, "ชื่อย่อที่ใช้เฉพาะหัวข่าวไทย": sorted(NOT_EN)}, ensure_ascii=False, indent=1), encoding="utf8")
print(len(names), len(thai))
