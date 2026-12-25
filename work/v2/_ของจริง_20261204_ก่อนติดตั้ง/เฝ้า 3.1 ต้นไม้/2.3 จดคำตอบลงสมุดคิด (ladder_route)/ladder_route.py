"""🪜 บันไดคิด · จัดทางกลับ: what came back from the search desk (11.11) or the market desk (03) goes back to the
reporter with the answer written into the notebook. Built on Codex's lead_route.py. Since 19 Nov 2026 (the old desks
of team 11 gone, owner: "ลบและต่อเลย") every file through 11.11 / 03 is a ladder file: one that is not stops here
with the reason (to พักงาน · กรุ๊ป 12) instead of going on by a way nobody uses."""
from angle_common import send, take

packet, _ = take()
team = packet.get("evidence_team") or {}
lead = team.get("follow_lead")
if lead is None or "thinking" not in lead:
    raise ValueError("แฟ้มนี้ไม่ใช่งานของบันไดคิด (ไม่มีสมุดคิด follow_lead.thinking) · ทีม 11 แบบเดิมเลิกใช้แล้ว")
else:
    request = team.pop("request", None)
    review = team.pop("review", None)
    if request and review:  # one lookup answered: the step the next question is built on
        lead["steps"].append({"request": request, "chosen": team.pop("chosen", {}),
                              "selection_reason": team.pop("selection_reason", ""), "review": review})
    elif lead.get("market_question") and team.get("chart_review") and not lead.get("market_back"):
        lead["market_back"] = True  # the group measured once: the reporter reads the numbers next
    send("คิดต่อ", packet)
