"""🪜 บันไดคิด · เปิดข่าวดิบ: one raw story from 1.8 becomes a ladder file: the headline is source D1, nothing else is
known yet. Refused, not guessed, when the file says too little.

26 Nov 2026 (owner: "อันไหนที่เป็นของเทส … ไปไล่เอาออก"): the test inbox 2.0 and its results 2.5 are gone, so a raw
story must say it is live (run_kind live · mode LIVE · trial false, as 1.8 writes it). It used to default to a test
(HISTORICAL_REVIEW, a trial whose angles went to 2.5) · tries on old news run in the lab factory, not here"""
import json

from angle_common import send, take

raw, _ = take()
need = ("event_key", "title", "issuer", "published_at", "as_of")
missing = [k for k in need if not str(raw.get(k) or "").strip()]
if missing:
    raise ValueError("แฟ้มข่าวดิบขาดช่อง: " + ", ".join(missing) + " (ดูตัวอย่างในโฟลเดอร์ บันไดคิด)")
live = {"run_kind": "live", "mode": "LIVE", "trial": False}
wrong = [f"{k} = {raw.get(k)!r}" for k, v in live.items() if raw.get(k) != v or type(raw.get(k)) is not type(v)]
if wrong:
    raise ValueError("แฟ้มข่าวดิบต้องเป็นข่าวสดจาก 1.8 (run_kind live · mode LIVE · trial false) ได้ " + " · ".join(wrong)
                     + " · ช่องรับข่าวดิบรอบทดสอบเลิกใช้แล้ว ลองข่าวเก่าที่โรงงานทดลอง")
packet = {
    "event_key": raw["event_key"],
    "run_kind": "live",
    "ladder_trial": False,
    "run": {"mode": "LIVE", "as_of": raw["as_of"], "timezone": raw.get("timezone", "Asia/Bangkok")},
    "sources": {"D1": {"role": "original", "issuer": raw["issuer"], "published_at": raw["published_at"],
                       "title": raw["title"], "excerpt": raw.get("excerpt") or raw["title"],
                       **({"url": raw["url"]} if raw.get("url") else {})}},
    "evidence_team": {"cutoff": raw["as_of"], "pitches": [], "selected": [], "follow_lead": {"steps": [], "thinking": []}},
}
send("เริ่มคิด", packet)
print(json.dumps({"event_key": packet["event_key"], "headline": raw["title"]}, ensure_ascii=False))
