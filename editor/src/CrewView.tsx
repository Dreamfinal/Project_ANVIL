import type { Crew } from "./machines";
import { colorOf } from "./machines";

const MAX_BARS = 12;

function PcIcon() {
  return (
    <svg width="13" height="11" viewBox="0 0 13 11" aria-hidden="true">
      <rect x="0.6" y="0.6" width="11.8" height="7.4" rx="1.4" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <path d="M4 10.4h5M6.5 8v2.4" stroke="currentColor" strokeWidth="1.2" />
    </svg>
  );
}

/** "🖥 ●● 2 ⚡3": how many machines (a dot in each one's colour) and how many sessions work on a box right now */
export function CrewBadge({ crew, colors, names, inline }: { crew: Crew | undefined; colors: Record<string, string>;
  names: Record<string, string>; inline?: boolean }) {
  const s = crew?.sessions.length ?? 0;
  const title = s ? crew!.machines.map((m) => `${names[m.id] ?? "เครื่อง"}: ${m.n} session`).join("\n")
    : "ไม่มีเครื่องทำอยู่ตอนนี้";
  return (
    <span className={`crew${inline ? " inline" : ""}${s ? "" : " idle"}`} title={title}>
      {s ? <>
        <PcIcon />
        <span className="dots">{crew!.machines.slice(0, 6).map((m) => <i key={m.id} style={{ background: colorOf(colors, m.id) }} />)}</span>
        <b>{crew!.machines.length}</b>
        <span className="s">⚡<b>{s}</b></span>
      </> : "ว่าง"}
    </span>
  );
}

/** How far a job is, like a game's loading bar (owner 10 Nov 2026: "ทำ% เหมือนโหลดเกมส์ จะได้รู้ว่ามันรันอยู่จริงๆหรือ
 *  มันค้าง"): an AI job cannot say how much is left, so it is an estimate from time. With the box's average: up to 90 %
 *  at the average, then slower and slower; without one: quick at first, slower later (about 63 % at 2½ minutes).
 *  Never 100 % until the job is really done; each step the AI takes (search, command) nudges it a little. */
export function estPct(s: number, avg: number | undefined, steps = 0): number {
  const t = s + steps * 6;
  const v = avg ? (t <= avg ? (90 * t) / avg : 90 + 8 * (1 - Math.exp(-(t - avg) / avg))) : 95 * (1 - Math.exp(-t / 150));
  return Math.max(1, Math.min(98, Math.round(v)));
}

/** one bar per session inside the box, in the colour of the machine doing it, filling up like a loading bar
 *  (estPct) · a job that just finished shows as ✓ */
export function SessionBars({ crew, colors, names, avg, ai = true }: { crew: Crew | undefined; colors: Record<string, string>;
  names: Record<string, string>; avg: number | undefined; /** an AI box (its machine reports model / steps) */ ai?: boolean }) {
  const sessions = crew?.sessions ?? [];
  const done = crew?.done ?? [];
  if (!sessions.length && !done.length) return null;
  const shown = sessions.slice(0, MAX_BARS);
  return (<>
    <div className="slots">
      {shown.map((j, i) => {
        const c = colorOf(colors, j.w);
        // the next poll comes in about a second: aim the bar there, the CSS transition moves it smoothly
        const pct = estPct(j.s, avg, j.p?.steps ?? 0); // the same number as the line under it
        return (
          <span key={`${j.w}-${i}`} className="slot" style={{ ["--c" as string]: c }}
            title={`${names[j.w] ?? "เครื่อง"} · ทำมา ${Math.round(j.s)} วินาที · ~${pct}%${avg ? ` (เฉลี่ย ${Math.round(avg)} วินาที)` : " (ประมาณ ยังไม่มีเวลาเฉลี่ย)"}`}>
            <span className="f" style={{ width: `${pct}%` }} />
            <span className="slot-pct">{pct}%</span>
          </span>
        );
      })}
      {sessions.length > MAX_BARS && <span className="more">+{sessions.length - MAX_BARS}</span>}
      {done.slice(0, 6).map((d) => <span key={d.id} className="slot done" title={`เสร็จ · ${names[d.w] ?? "เครื่อง"}`} />)}
    </div>
    {sessions.length > 0 && <JobNow j={sessions.reduce((a, b) => (b.s > a.s ? b : a))} more={sessions.length - 1} avg={avg} ai={ai} />}
  </>);
}

const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const ago = (s: number) => (s < 60 ? `${Math.round(s)} วิ` : `${Math.round(s / 60)} นาที`);

/** The job a box has worked on longest (owner 10 Nov 2026: "มันน่าจะมี % ขยับนะ จะได้รู้ความคืบหน้า … น่าจะบอก
 *  ก็ยังดีนะว่าปัจจุบันรันด้วย Luna high"): time so far and about how far against the box's average, the AI model
 *  and effort, how many steps it took and the latest one, as the machine read them from the AI tool's log. */
function JobNow({ j, more, avg, ai }: { j: { s: number; p?: import("./api").JobProgress }; more: number; avg: number | undefined; ai: boolean }) {
  const p = j.p;
  const pct = estPct(j.s, avg, p?.steps ?? 0);
  // the log has not grown for a while (the note is fresh, so the machine is alive but the AI tool is quiet)
  const quiet = p?.quiet != null ? p.quiet + (p.age ?? 0) : null;
  return (
    <div className="job-now">
      <div className="job-now-line">
        <span title={avg ? `ทำมา ${clock(j.s)} · กล่องนี้ใช้เวลาเฉลี่ย ${clock(avg)} (เปอร์เซ็นต์ประมาณจากเวลาเฉลี่ย)`
          : `ทำมา ${clock(j.s)} · กล่องนี้ยังไม่เคยรันจบ เปอร์เซ็นต์เป็นค่าประมาณ (เร็วตอนแรก ช้าลงตอนท้าย) · ถึง 100% เมื่องานเสร็จจริง`}>
          ⏱ {clock(j.s)} <b className={avg && j.s > avg ? "over" : ""}>· ~{pct}%</b>{avg && j.s > avg ? " (เกินเวลาเฉลี่ย)" : ""}</span>
        {(p?.model || p?.effort) && <span className="job-model" title="โมเดลและ effort ที่ใช้จริง (อ่านจาก log ของ AI)">🤖 {p.model ?? "ค่าเริ่มของเครื่อง"}{p.effort ? ` · ${p.effort}` : ""}</span>}
        {more > 0 && <span className="muted">+{more} งาน</span>}
      </div>
      {p && (p.last || p.steps) ? (
        <div className="job-now-last" title={p.last}>
          {p.steps ? `${p.steps} ขั้น · ` : ""}ล่าสุด: {p.last ?? "เริ่มงาน"}
          {quiet != null && quiet >= 120 ? <span className="lv-warning"> · เงียบมา {ago(quiet)}</span> : quiet != null ? <span className="muted"> · {ago(quiet)}ที่แล้ว</span> : null}
        </div>
      ) : !p && ai && j.s > 15 ? <div className="job-now-last muted">เครื่องรุ่นเก่ายังไม่ส่งรายละเอียด (อัปเดตเครื่องรับงานแล้วจะเห็น)</div> : null}
    </div>
  );
}
