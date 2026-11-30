import type { Counts } from "./api";

/** Small live counters shown on a box or group while a run is being watched. */
export default function LiveBadge({ c, compact }: { c: Counts | undefined; compact?: boolean }) {
  const ready = c?.READY ?? 0, busy = c?.CLAIMED ?? 0, done = c?.DONE ?? 0;
  const bad = (c?.FAILED ?? 0) + (c?.DEAD ?? 0);
  const unread = c?.READ_FAILS ?? 0;
  if (!c || ready + busy + done + bad === 0) return <div className="live idle" title="นับเฉพาะรอบที่กำลังดูอยู่ · ของที่คาจากรอบก่อนดูที่ 📦">รอบนี้ยังไม่มีงาน</div>;
  return (
    <div className="live">
      {ready > 0 && <span className="lc ready" title="รอในคิว">รอ {ready}</span>}
      {busy > 0 && <span className="lc busy" title="มีเครื่องกำลังทำ">ทำ {busy}</span>}
      <span className="lc done" title="เสร็จแล้ว">{compact ? "✓" : "เสร็จ"} {done}</span>
      {bad > 0 && <span className="lc bad" title="พัง (ลองครบแล้ว)">พัง {bad}</span>}
      {unread > 0 && <span className="lc warn" title={`ใบยืนยันการอ่านไม่ตรง ${unread} ครั้ง แต่ละครั้งระบบให้ทำใหม่แล้ว ดูรายละเอียดใน "ดูผลลัพธ์"`}>
        ⚠ อ่าน AGENTS.md ไม่ครบ {unread}</span>}
      {(c.TOOL_FAILS ?? 0) > 0 && <span className="lc warn" title={`คำสั่งของ AI ใช้ไม่ได้ระหว่างงาน ${c.TOOL_FAILS} ครั้ง (เช่น Codex เขียนไฟล์ในโฟลเดอร์งานไม่ได้ หรือตัวรันคำสั่งไม่ตอบ) จึงเขียนใบยืนยันการอ่านไม่ได้ · ไม่ใช่ AI อ่านไม่ครบ · แต่ละครั้งระบบให้ทำใหม่แล้ว`}>
        ⚠ เครื่องมือ AI ขัดข้อง {c.TOOL_FAILS}</span>}
      {(c.QC_FAILS ?? 0) > 0 && <span className="lc warn" title={`กล่อง QC ไม่ให้คะแนน (score) ${c.QC_FAILS} ครั้ง แต่ละครั้งระบบให้ทำใหม่แล้ว`}>
        ⚠ QC ไม่ให้คะแนน {c.QC_FAILS}</span>}
    </div>
  );
}
