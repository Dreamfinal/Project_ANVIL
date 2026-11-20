import { useEffect, useMemo, useRef, useState } from "react";
import { useReactFlow } from "@xyflow/react";
import type { Counts } from "./api";
import type { LiveView } from "./context";
import { parseHandle } from "./model";
import type { AnvilEdge, AnvilNode } from "./types";

/** "🎯 ไปดูงาน" (owner 20 Nov 2026: "พอผังมันใหญ่มากๆ พอกดรันแล้ว user ไม่รู้ว่าจะต้องโฟกัสตรงกล่องไหน"): the boxes
 *  at work in the run being watched, in the order the work flows; a press takes the view to the next one, and
 *  "📌 ตามงาน" stays on the work being looked at and goes with it down the pipes, box by box. */

/** a place to take the view to: a box, or the folded group it sits in (one place for every box folded in it) */
type Spot = { at: string; boxes: string[]; label: string; folded: boolean };

/** the boxes in the order work goes through them: the boxes with no pipe in first, then down the pipes; once only
 *  loops are left (a pipe going back), the one furthest left (then highest) goes next. A group is not one step: each
 *  of its ports is (its way in leads to the boxes inside, its way out to what comes after the group). */
export function flowOrder(nodes: AnvilNode[], edges: AnvilEdge[]): string[] {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const at = (id: string) => {
    let x = 0, y = 0;
    for (let n = byId.get(id); n; n = n.parentId ? byId.get(n.parentId) : undefined) { x += n.position.x; y += n.position.y; }
    return { x, y };
  };
  const place = new Map<string, { x: number; y: number }>();
  for (const n of nodes) if (n.type !== "group") place.set(n.id, at(n.id));
  // a pipe's end: a box or gate, or one port of a group (a key of its own, placed on the group's left or right side)
  const end = (node: string, handle: string | null | undefined) => {
    const n = byId.get(node);
    if (!n) return null;
    if (n.type !== "group") return node;
    const h = parseHandle(handle);
    if (!h) return null;
    const key = `${node}|${h.kind}:${h.port}`;
    if (!place.has(key)) { const p = at(node); place.set(key, { x: p.x + (h.kind === "gout" ? n.measured?.width ?? n.width ?? 0 : 0), y: p.y }); }
    return key;
  };
  const into = new Map<string, number>();
  const next = new Map<string, string[]>();
  for (const e of edges) {
    const s = end(e.source, e.sourceHandle), t = end(e.target, e.targetHandle);
    if (!s || !t || s === t) continue;
    into.set(t, (into.get(t) ?? 0) + 1);
    next.set(s, [...(next.get(s) ?? []), t]);
  }
  const ids = [...place.keys()];
  const byPlace = (a: string, b: string) => { const p = place.get(a)!, q = place.get(b)!; return p.x - q.x || p.y - q.y; };
  const out: string[] = [];
  const left = new Set(ids);
  let ready = ids.filter((id) => !into.get(id)).sort(byPlace);
  while (left.size) {
    if (!ready.length) ready = [[...left].sort(byPlace)[0]];
    const id = ready.shift()!;
    if (!left.delete(id)) continue;
    if (byId.has(id)) out.push(id);
    const freed: string[] = [];
    for (const t of next.get(id) ?? []) {
      into.set(t, into.get(t)! - 1);
      if (into.get(t) === 0 && left.has(t)) freed.push(t);
    }
    ready = [...ready, ...freed].sort(byPlace);
  }
  return out;
}

/** the boxes (in flow order) with work of this kind, each at its outermost folded group when it is folded away */
function spotsOf(order: string[], byId: Map<string, AnvilNode>, counts: Record<string, Counts>, kind: "CLAIMED" | "READY"): Spot[] {
  const spots = new Map<string, Spot>();
  for (const id of order) {
    const n = byId.get(id);
    if (n?.type !== "box" || !(counts[id]?.[kind] ?? 0)) continue;
    let at: AnvilNode = n;
    for (let p = n.parentId ? byId.get(n.parentId) : undefined; p; p = p.parentId ? byId.get(p.parentId) : undefined)
      if (p.type === "group" && p.data.collapsed) at = p;
    const was = spots.get(at.id);
    if (was) was.boxes.push(id);
    else spots.set(at.id, { at: at.id, boxes: [id], label: at.data.label, folded: at.id !== id });
  }
  return [...spots.values()];
}

/** at most one move of the view this often while "📌 ตามงาน" is on, so it can be followed with the eyes */
const FOLLOW_GAP_MS = 2500;
/** the work looked at is over and nothing further down has started for this long: go to other work */
const LOST_MS = 4000;

type Props = {
  live: NonNullable<LiveView>; nodes: AnvilNode[]; edges: AnvilEdge[];
  /** "📌 ตามงาน" is kept by the page: a pan or zoom by hand turns it off there */
  follow: boolean; setFollow: (on: boolean) => void;
  /** ring the box (or group) the view went to */
  flash: (id: string) => void;
};

export default function WorkFinder({ live, nodes, edges, follow, setFollow, flash }: Props) {
  const rf = useReactFlow<AnvilNode, AnvilEdge>();
  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const order = useMemo(() => flowOrder(nodes, edges), [nodes, edges]);
  const working = useMemo(() => spotsOf(order, byId, live.boxes, "CLAIMED"), [order, byId, live.boxes]);
  // nothing at work: the work waiting in line for a machine
  const waiting = useMemo(() => (working.length ? [] : spotsOf(order, byId, live.boxes, "READY")), [working, order, byId, live.boxes]);
  const spots = working.length ? working : waiting;
  const [at, setAt] = useState<string | null>(null);
  // where the place gone to is in the flow: its last box (a folded group's work goes on after the group)
  const atPlace = useRef(-1);
  const lastMove = useRef(0);

  const go = (s: Spot) => {
    const n = rf.getInternalNode(s.at);
    if (!n) return;
    const { x, y } = n.internals.positionAbsolute;
    rf.setCenter(x + (n.measured.width ?? 200) / 2, y + (n.measured.height ?? 100) / 2, { zoom: Math.max(rf.getZoom(), 0.9), duration: 500 });
    lastMove.current = Date.now();
    atPlace.current = Math.max(...s.boxes.map((b) => order.indexOf(b)));
    setAt(s.at);
    flash(s.at);
  };
  const idx = spots.findIndex((s) => s.at === at);
  const step = (d: 1 | -1) => {
    if (!spots.length) return;
    setFollow(false); // chosen by hand: the view stays where it was taken
    const i = idx < 0 ? (d > 0 ? 0 : spots.length - 1) : (idx + d + spots.length) % spots.length;
    go(spots[i]);
  };

  // 📌 ตามงาน (owner 20 Nov 2026, the demo: with many pieces at work the view jumped between them): stay while the
  // place looked at has work; once it has none, the nearest work further down the flow (where that piece went on to);
  // nothing further down for a while (it came out at the end): the first work in the flow
  const lostSince = useRef<number | null>(null);
  const [nudge, setNudge] = useState(0);
  useEffect(() => {
    if (!follow) { lostSince.current = null; return; }
    if (working.some((s) => s.at === at)) { lostSince.current = null; return; }
    const ahead = working.find((s) => order.indexOf(s.boxes[0]) > atPlace.current);
    const since = lostSince.current ??= Date.now();
    const lostLong = at === null || Date.now() - since >= LOST_MS;
    const pick = ahead ?? (lostLong ? working[0] ?? waiting[0] ?? null : null);
    const t = pick
      ? window.setTimeout(() => go(pick), Math.max(0, lastMove.current + FOLLOW_GAP_MS - Date.now()))
      : lostLong ? 0 : window.setTimeout(() => setNudge((n) => n + 1), since + LOST_MS - Date.now()); // look again then
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [working, waiting, follow, at, nudge]);
  // the run over: nothing left to follow
  useEffect(() => { if (!live.running && follow) setFollow(false); }, [live.running, follow, setFollow]);

  const boxCount = spots.reduce((s, x) => s + x.boxes.length, 0);
  const nextOne = spots.length ? spots[idx < 0 ? 0 : (idx + 1) % spots.length] : null;
  const here = idx >= 0 ? spots[idx] : null;
  const text = working.length ? `🎯 ไปดูงาน: กำลังทำ ${boxCount} กล่อง`
    : waiting.length ? `⏳ งานรอเครื่อง ${boxCount} กล่อง`
    : live.running ? "ไม่มีกล่องกำลังทำ" : "✓ จบรอบแล้ว";
  return (
    <div className="work-find">
      <div className="wf-row">
        {spots.length > 1 && <button className="help-btn wf-step" onClick={() => step(-1)} title="ไปจุดที่ทำงานก่อนหน้า" aria-label="จุดก่อนหน้า">‹</button>}
        <button className={`help-btn${working.length ? " wf-go" : ""}`} disabled={!spots.length} onClick={() => step(1)}
          title={nextOne ? `ไปที่ ${nextOne.folded ? `กรุ๊ป ${nextOne.label} (ยุบไว้)` : nextOne.label} · กดซ้ำเพื่อไปจุดถัดไป เรียงจากต้นผังไปปลายผัง` : undefined}>
          {text}{spots.length > 1 && idx >= 0 ? ` (${idx + 1}/${spots.length})` : ""}</button>
        {spots.length > 1 && <button className="help-btn wf-step" onClick={() => step(1)} title="ไปจุดที่ทำงานถัดไป" aria-label="จุดถัดไป">›</button>}
        <button className={`help-btn${follow ? " on" : ""}`} aria-pressed={follow} disabled={!live.running && !follow} onClick={() => setFollow(!follow)}
          title={follow ? "กำลังเลื่อนผังตามงานให้เอง · ลากหรือซูมผังเองเมื่อไร จะหยุดตาม" : "ให้ผังเลื่อนตามงานไปเอง: งานที่ดูอยู่ไปกล่องไหนต่อ ผังตามไปกล่องนั้น · ลากหรือซูมผังเองเมื่อไร จะหยุดตาม"}>
          📌 ตามงาน{follow ? " · เปิด" : ""}</button>
      </div>
      {/* under the buttons, not a message on the page: that one comes up at the same place and would cover them */}
      {here?.folded && <div className="wf-note">งานอยู่ในกรุ๊ป <b>{here.label}</b> ที่ยุบไว้ ({here.boxes.length} กล่อง) · กด ▸ บนหัวกรุ๊ปเพื่อดูกล่องข้างใน</div>}
    </div>
  );
}
