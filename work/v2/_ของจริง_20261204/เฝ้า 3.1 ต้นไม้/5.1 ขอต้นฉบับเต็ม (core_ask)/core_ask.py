"""5.1 ขอต้นฉบับเต็ม (โรงงาน 2.2 ต้นไม้ · owner 27 Nov 2026 "แบบประหยัด+ต้นฉบับเต็ม"). A program, no AI, no internet.

The file 2.4 บก. ตัดสินลำต้น let through goes on as it came, in one folder with ขอต้นฉบับ.json: a request for the full
text of each document a card stands on (role original / supporting), for 5.2 📄 เปิดต้นฉบับเต็ม. Copied from Part 2's
1.2 ตรวจรับแฟ้มพร้อมเขียน (intake.py), without its checks (a 7-day news and Part 1's 6.3, which are not this place's):
the same request shape, so 5.3 can be Part 2's 1.4 full_text.py byte for byte.
Not asked: a price card (its fact is the whole data already) and a lead (not a card the rooms may quote)."""
import json
from pathlib import Path

ports = json.loads(Path("ports.json").read_text(encoding="utf-8-sig"))
files = [p for folder in ports["inputs"].values() for p in Path(folder).rglob("*.json")
         if not p.name.startswith("_") and not p.name.endswith(".values.json")]
if len(files) != 1:
    raise ValueError(f"ต้องรับแฟ้มข่าวครั้งละหนึ่งชิ้น (ได้ {len(files)})")
raw = files[0].read_bytes()
data = json.loads(raw.decode("utf-8-sig"))
if not isinstance(data, dict) or not isinstance(data.get("sources"), dict):
    raise ValueError("แฟ้มไม่มีรายการเอกสาร (sources)")


def asked(s):
    url = str(s.get("url") or "").strip()
    return (s.get("role") in ("original", "supporting") and url.lower().startswith(("https://", "http://"))
            and "finance.yahoo.com" not in url.lower())


asks = [{"request_id": sid, "source_id": sid, "url": s["url"].strip()}
        for sid, s in data["sources"].items() if isinstance(s, dict) and asked(s)]
out = Path(ports["outputs"]["ส่งเปิดต้นฉบับ"]) / "แฟ้ม"   # one piece = one folder (the file and its request go on together)
out.mkdir(parents=True, exist_ok=True)
(out / "packet.json").write_bytes(raw)
(out / "ขอต้นฉบับ.json").write_text(json.dumps({"document_requests": asks}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"event_key": data.get("event_key"), "full_text_asked": [a["source_id"] for a in asks]}, ensure_ascii=False))
