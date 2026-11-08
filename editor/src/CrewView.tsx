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

/** one bar per session inside the box, in the colour of the machine doing it, filling up against the box's
 *  average time (no average yet: a moving stripe) · a job that just finished shows as ✓ */
export function SessionBars({ crew, colors, names, avg }: { crew: Crew | undefined; colors: Record<string, string>;
  names: Record<string, string>; avg: number | undefined }) {
  const sessions = crew?.sessions ?? [];
  const done = crew?.done ?? [];
  if (!sessions.length && !done.length) return null;
  const shown = sessions.slice(0, MAX_BARS);
  return (
    <div className="slots">
      {shown.map((j, i) => {
        const c = colorOf(colors, j.w);
        // the next poll comes in about a second: aim the bar there, the CSS transition moves it smoothly
        const pct = avg ? Math.min(95, ((j.s + 1) / avg) * 100) : null;
        return (
          <span key={`${j.w}-${i}`} className={`slot${pct == null ? " unknown" : ""}`} style={{ ["--c" as string]: c }}
            title={`${names[j.w] ?? "เครื่อง"} · ทำมา ${Math.round(j.s)} วินาที${avg ? ` (เฉลี่ย ${Math.round(avg)} วินาที)` : ""}`}>
            <span className="f" style={pct == null ? undefined : { width: `${pct}%` }} />
          </span>
        );
      })}
      {sessions.length > MAX_BARS && <span className="more">+{sessions.length - MAX_BARS}</span>}
      {done.slice(0, 6).map((d) => <span key={d.id} className="slot done" title={`เสร็จ · ${names[d.w] ?? "เครื่อง"}`} />)}
    </div>
  );
}
