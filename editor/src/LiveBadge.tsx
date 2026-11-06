import type { Counts } from "./api";

/** Small live counters shown on a box or group while a run is being watched. */
export default function LiveBadge({ c, compact }: { c: Counts | undefined; compact?: boolean }) {
  const ready = c?.READY ?? 0, busy = c?.CLAIMED ?? 0, done = c?.DONE ?? 0;
  const bad = (c?.FAILED ?? 0) + (c?.DEAD ?? 0);
  if (!c || ready + busy + done + bad === 0) return <div className="live idle">ยังไม่มีงาน</div>;
  return (
    <div className="live">
      {ready > 0 && <span className="lc ready" title="รอในคิว">รอ {ready}</span>}
      {busy > 0 && <span className="lc busy" title="มีเครื่องกำลังทำ">ทำ {busy}</span>}
      <span className="lc done" title="เสร็จแล้ว">{compact ? "✓" : "เสร็จ"} {done}</span>
      {bad > 0 && <span className="lc bad" title="พัง (ลองครบแล้ว)">พัง {bad}</span>}
    </div>
  );
}
