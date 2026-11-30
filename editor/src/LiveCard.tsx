import { useEffect, useRef, useState, type RefObject } from "react";
import { createPortal } from "react-dom";
import type { BoxStats, Counts } from "./api";
import { SessionBars, estPct } from "./CrewView";
import LiveBadge from "./LiveBadge";
import { colorOf, type Crew } from "./machines";
import { scoreText, secText, tokText } from "./model";
import StatsLine from "./StatsLine";

// A box keeps its height while a run is watched (phase 7 item 74, owner 13 Nov 2026: "เวลารันงาน มันจะงอกยาวขึ้น แล้วมัน
// ทับซ้อนกับกล่องอื่นๆ"): one line where "รอบนี้ยังไม่มีงาน" stands, and the whole story (a bar per session, the model,
// the latest step, the box's average time / tokens / score) in a card that floats beside the box while it is pointed
// at or selected. Nothing on the board moves.

const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const MINI = 3;

/** the box's averages in a few words: ⏱ time · 🪙 tokens · ★ score (the card has the lowest–highest too) */
function averages(s: BoxStats | undefined, qc: boolean, onStats?: () => void) {
  if (!s) return null;
  const tokens = s.tokens && s.tokens.max > 0 ? s.tokens : null;
  const score = qc ? s.given : s.score;
  if (!s.seconds && !tokens && !score) return null;
  return (
    <span className={`avg${onStats ? " click nodrag" : ""}`} role={onStats ? "button" : undefined}
      onClick={onStats ? (e) => { e.stopPropagation(); onStats(); } : undefined}
      title={`เฉลี่ยต่องาน${s.seconds ? ` · เวลา ${secText(s.seconds.avg)} (${s.seconds.n} งาน)` : ""}`
      + `${tokens ? ` · ${tokText(tokens.avg)} token` : ""}${score ? ` · คะแนน ${scoreText(score.avg)}` : ""}`
      + (onStats ? " · กดเพื่อดูว่าแต่ละรอบใช้เท่าไหร่ / ล้างตัวเลข" : "")}>
      {[s.seconds && `⏱ ${secText(s.seconds.avg)}`, tokens && `🪙 ${tokText(tokens.avg)}`, score && `★ ${scoreText(score.avg)}`]
        .filter(Boolean).join(" · ")}
    </span>
  );
}

/** the one line inside the box, always the same height: while a job runs a small bar per session (up to 3), the
 *  longest job's ~% and time and the counters; otherwise the counters of the run being watched and the box's
 *  averages; with no run open the averages of every run of the flow, so they stay after a run is closed */
export function LiveLine({ c, crew, colors, avg, stats, qc, watching, onStats }: { c: Counts | undefined; crew: Crew | undefined;
  colors: Record<string, string>; avg: number | undefined; stats: BoxStats | undefined; qc: boolean; watching: boolean;
  /** click the averages: the box's numbers run by run (item 77) */ onStats?: () => void }) {
  const sessions = crew?.sessions ?? [];
  const ready = c?.READY ?? 0, busy = c?.CLAIMED ?? 0, done = c?.DONE ?? 0;
  const bad = (c?.FAILED ?? 0) + (c?.DEAD ?? 0);
  const warn = (c?.READ_FAILS ?? 0) + (c?.QC_FAILS ?? 0) + (c?.TOOL_FAILS ?? 0);
  const av = averages(stats, qc, onStats);
  if (!sessions.length && ready + busy + done + bad === 0) {
    if (av) return <div className="live line">{av}</div>;
    return watching ? <LiveBadge c={c} /> : <div className="live idle">ยังไม่เคยรัน</div>;
  }
  const long = sessions.length ? sessions.reduce((a, b) => (b.s > a.s ? b : a)) : null;
  const pct = long ? estPct(long.s, avg, long.p?.steps ?? 0) : 0;
  return (
    <div className="live line" title="ชี้ที่กล่องเพื่อดูรายละเอียดทั้งหมด · ชี้ที่ตัวนับเพื่อดูงานที่เสร็จ">
      {sessions.slice(0, MINI).map((j, i) => (
        <span key={`${j.w}-${i}`} className="mini" style={{ ["--c" as string]: colorOf(colors, j.w) }}>
          <span className="f" style={{ width: `${estPct(j.s, avg, j.p?.steps ?? 0)}%` }} />
        </span>
      ))}
      {sessions.length > MINI && <span className="muted">+{sessions.length - MINI}</span>}
      {long && <span className="now"><b>~{pct}%</b> ⏱ {clock(long.s)}</span>}
      {ready > 0 && <span className="lc ready">รอ {ready}</span>}
      {busy > 0 && <span className="lc busy">ทำ {busy}</span>}
      <span className="lc done">✓ {done}</span>
      {bad > 0 && <span className="lc bad">พัง {bad}</span>}
      {warn > 0 && <span className="lc warn">⚠ {warn}</span>}
      {!long && av}
    </div>
  );
}

/** the floating card beside a box: placed next to it on the screen (right, or left when there is no room), followed
 *  while the board is panned or the box dragged; it takes no clicks, so the board under it works as usual */
export function LiveCard({ anchor, open, label, c, crew, colors, names, avg, ai, stats, qc }: {
  anchor: RefObject<HTMLDivElement>; open: boolean; label: string; c: Counts | undefined; crew: Crew | undefined;
  colors: Record<string, string>; names: Record<string, string>; avg: number | undefined; ai: boolean;
  stats: BoxStats | undefined; qc: boolean;
}) {
  const card = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ left: number; top: number } | null>(null);
  const has = !!(crew?.sessions.length || crew?.done.length || stats
    || (c && (c.READY ?? 0) + (c.CLAIMED ?? 0) + (c.DONE ?? 0) + (c.FAILED ?? 0) + (c.DEAD ?? 0) > 0));
  const show = open && has;
  useEffect(() => {
    if (!show) { setPos(null); return; }
    let frame = 0;
    let last = "";
    const place = () => {
      const r = anchor.current?.getBoundingClientRect();
      if (r) {
        const w = card.current?.offsetWidth ?? 320, h = card.current?.offsetHeight ?? 160;
        const left = r.right + 10 + w <= window.innerWidth - 8 ? r.right + 10 : Math.max(8, r.left - 10 - w);
        const top = Math.max(8, Math.min(r.top, window.innerHeight - h - 8));
        const key = `${Math.round(left)},${Math.round(top)}`;
        if (key !== last) { last = key; setPos({ left, top }); }
      }
      frame = requestAnimationFrame(place);
    };
    place();
    return () => cancelAnimationFrame(frame);
  }, [show, anchor]);
  if (!show) return null;
  return createPortal(
    <div ref={card} className="live-card" style={pos ? { left: pos.left, top: pos.top } : { visibility: "hidden", left: 0, top: 0 }}>
      <div className="live-card-title">{label}</div>
      <SessionBars crew={crew} colors={colors} names={names} avg={avg} ai={ai} />
      <LiveBadge c={c} />
      <StatsLine s={stats} qc={qc} />
    </div>,
    document.body,
  );
}
