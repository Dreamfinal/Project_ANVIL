import type { BoxStats, Stat } from "./api";
import { scoreText, secText, tokText } from "./model";

/** ⏱ time · 🪙 tokens · ★ score of one box: average (lowest–highest), shown under the live counters. */
export default function StatsLine({ s, qc }: { s: BoxStats | undefined; qc: boolean }) {
  if (!s) return null;
  // range as (12–95 วิ): the unit once, and no range when both ends read the same
  const range = (st: Stat, fmt: (n: number) => string) => {
    let lo = fmt(st.min);
    const hi = fmt(st.max);
    if (lo === hi) return null;
    const unit = / \S+$/.exec(hi)?.[0];
    if (unit && lo.endsWith(unit)) lo = lo.slice(0, -unit.length);
    return <span className="muted"> ({lo}–{hi})</span>;
  };
  const part = (icon: string, st: Stat | null | undefined, fmt: (n: number) => string, title: string) =>
    st ? (
      <span className="st" title={`${title}: เฉลี่ย ${fmt(st.avg)} · ต่ำสุด ${fmt(st.min)} · สูงสุด ${fmt(st.max)} (จาก ${st.n})`}>
        {icon} {fmt(st.avg)}{range(st, fmt)}
      </span>
    ) : null;
  const tokens = s.tokens && s.tokens.max > 0 ? s.tokens : null; // scripts use no tokens: nothing to show
  const score = qc ? s.given : s.score;
  const w = s.wasted;
  const c = s.checked && s.checked.n > 0 ? s.checked : null;
  if (!s.seconds && !tokens && !score && !w?.tries && !c) return null;
  return (
    <div className="stats-line">
      {part("⏱", s.seconds, secText, "เวลาต่องาน")}
      {part("🪙", tokens, tokText, "token ต่องาน")}
      {part("★", score, scoreText, qc ? "คะแนนที่กล่อง QC นี้ให้" : "คะแนนที่กล่อง QC ให้ชิ้นงานของกล่องนี้")}
      {c && (
        <span className={`st ${c.failed ? "lost" : ""}`}
          title={`งานของกล่องนี้ที่กล่องถัดไปตรวจ ${c.n} ชิ้น ถูกโยนทิ้งเพราะผิด ${c.failed} ชิ้น (เฟลเรท)`}>
          ⛔ เสีย {Math.round((c.failed / c.n) * 100)}% ({c.failed}/{c.n})
        </span>
      )}
      {w && w.tries > 0 && (
        <span className="st lost" title={`รอบที่ล้มเหลว ${w.tries} ครั้ง เสียเวลา ${secText(w.seconds)} และ ${w.tokens.toLocaleString()} token`}>
          ✗ เสีย {w.tokens > 0 ? `${tokText(w.tokens)} token` : secText(w.seconds)}
        </span>
      )}
    </div>
  );
}
