import { BaseEdge, getBezierPath, useReactFlow, useStore, type EdgeProps, type ReactFlowState } from "@xyflow/react";
import { memo, useCallback, useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react";
import { useEditor, usePulses } from "./context";
import { laneOf, lanePoints, railPath, routeOf, routePending, routesReady, sameRoute } from "./route";

const MAX_DOTS = 10;
const TRAVEL = "0.9s";
const STUB = 14;  // as route.ts: straight out of / into a port
const SNAP = 5;   // a dragged piece lands on a multiple of this
const MIN_GRIP = 14; // pieces shorter than this get no handle

/** A dot that runs once along the pipe (SVG animateMotion), started when it appears. */
function Dot({ path, color }: { path: string; color: string }) {
  const anim = useRef<SVGAnimateMotionElement>(null);
  useEffect(() => { try { anim.current?.beginElement(); } catch { /* old browser: the dot just sits at the start */ } }, []);
  return (
    <circle r={5} className="pkt" fill={color}>
      <animateMotion ref={anim} dur={TRAVEL} path={path} begin="indefinite" fill="freeze" />
    </circle>
  );
}

const BEAD_GAP = 84;   // px between beads (owner's pick in the phase 7 belt demo, removed 8 Dec 2026: ห่างมาก)
const BEAD_SPEED = 32; // px a second (เร็ว)
/** The beads of work in hand (phase 7 item 170): round, drifting along the pipe. Spaced to fit its length, so a
 *  pipe shorter than the gap still always has one on it (a short pipe with none for most of the time looked stuck) */
function Beads({ path }: { path: string }) {
  const ref = useRef<SVGPathElement>(null);
  const [gap, setGap] = useState(BEAD_GAP);
  useLayoutEffect(() => {
    let len = 0;
    try { len = ref.current?.getTotalLength() ?? 0; } catch { /* not drawn yet: the usual gap */ }
    if (len > 0) setGap(len / Math.max(1, Math.round(len / BEAD_GAP)));
  }, [path]);
  const style = { ["--bead-gap" as string]: `${gap}px`, animationDuration: `${gap / BEAD_SPEED}s` };
  return (
    <g className="pipe-beads">
      <path ref={ref} d={path} className="bead-rim" style={style} />
      <path d={path} className="bead" style={style} />
    </g>
  );
}

/** The pieces of a pipe laid by lane (before merging), each with what dragging it changes:
 *  i = that lane value · "first" / "last" = the level piece at a port (dragging it up or down adds a step) */
type Piece = { ax: number; ay: number; bx: number; by: number; level: boolean; what: number | "first" | "last" };
function pieces(sx: number, sy: number, tx: number, ty: number, lane: number[]): Piece[] {
  const raw = [[sx, sy]];
  let x = sx, y = sy;
  lane.forEach((v, i) => { if (i % 2 === 0) x = sx + v; else y = sy + v; raw.push([x, y]); });
  if (lane.length) raw.push([x, ty]);
  raw.push([tx, ty]);
  const out: Piece[] = [];
  for (let k = 0; k + 1 < raw.length; k++) {
    const [[ax, ay], [bx, by]] = [raw[k], raw[k + 1]];
    const what = k === 0 ? "first" : k === raw.length - 2 ? "last" : k - 1;
    out.push({ ax, ay, bx, by, level: Math.abs(ay - by) < 0.5, what });
  }
  return out;
}

/** The usual pipe (right-angled rail, see route.ts; a curve when it runs backwards), label, arrow, plus the
 *  pieces that just left the box flowing along it in the colour of the machine that made them (phase 5 D).
 *  More than 10 at once: the rest as a "+n" bubble.
 *  Selected, it has a handle on each piece: drag it up / down (a level piece) or left / right (an upright one)
 *  and the pipe is laid by hand from then on (owner 10 Nov 2026: "แบบลากขึ้นลากลงได้"). */
function FlowEdgeView(p: EdgeProps) {
  // only this pipe's dots: a dot moving on another pipe does not draw this one again (phase 7 item 97)
  const pulses = usePulses(p.id);
  const setPipe = useEditor((s) => s.setPipe);
  const rf = useReactFlow();
  // laid beside the page (phase 7 item 88): drawn again when they are ready
  const laid = useSyncExternalStore(routesReady.subscribe, routesReady.version);
  const route = useStore(useCallback((s: ReactFlowState) => routeOf(s, p.id), [p.id, laid]), sameRoute);
  // not laid yet: a faint curve, so the page does not look tangled while they are laid (phase 7 item 165)
  const pending = useStore(useCallback((s: ReactFlowState) => routePending(s, p.id), [p.id, laid]));
  const [drag, setDrag] = useState<number[] | null>(null);
  const mine = (p.data as { lane?: number[] } | undefined)?.lane;
  const { sourceX: sx, sourceY: sy, targetX: tx, targetY: ty } = p;
  // the route is planned from the same handle positions; snap its ends to the exact ones given here
  const auto = route && [sx, sy, ...route.pts.slice(2, -2), tx, ty];
  const lane = drag ?? mine ?? null;
  const pts = lane ? lanePoints(sx, sy, tx, ty, lane) : auto;
  const [path, lx, ly] = pts ? railPath(pts, lane ? [] : route?.hops ?? []) : getBezierPath(p);
  const tip = (p.data as { tip?: string } | undefined)?.tip;
  // work it brought is still in hand at its far end (phase 7 item 170, App.tsx / belt.ts): beads drift along it
  const belt = (p.data as { belt?: boolean } | undefined)?.belt;
  const shown = pulses.slice(-MAX_DOTS);
  const extra = pulses.length - shown.length;

  // handles: only on the selected pipe, when it may be edited and is right-angled
  const base = lane ?? (auto ? laneOf(auto) : null);
  const grips = p.selected && setPipe && base ? pieces(sx, sy, tx, ty, base) : [];
  const grab = (e: React.PointerEvent, piece: Piece) => {
    if (!base || !setPipe) return;
    e.stopPropagation(); e.preventDefault();
    // a level piece at a port: lifting it puts a step in (up from just after the start / down to just before the end)
    let start = [...base], idx: number;
    const along = tx - sx;
    if (piece.what === "first" || piece.what === "last") {
      if (!start.length) { start = [Math.min(STUB * 2, along / 3), 0, Math.max(along - STUB * 2, (along * 2) / 3)]; idx = 1; }
      else if (piece.what === "first") { start = [Math.min(STUB * 2, start[0] / 2), 0, ...start]; idx = 1; }
      else {
        const lastX = start[start.length - 1];
        start = [...start, ty - sy, Math.max(along - STUB * 2, (lastX + along) / 2)]; idx = start.length - 2;
      }
    } else idx = piece.what;
    const x0 = sx, y0 = sy;
    let cur = start, moved = false;
    setDrag(start);
    const move = (ev: PointerEvent) => {
      const f = rf.screenToFlowPosition({ x: ev.clientX, y: ev.clientY });
      const v = Math.round((idx % 2 === 0 ? f.x - x0 : f.y - y0) / SNAP) * SNAP;
      if (v === cur[idx]) return;
      moved = true;
      cur = cur.map((x, k) => (k === idx ? v : x));
      setDrag(cur);
    };
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", up);
      setDrag(null);
      if (moved) setPipe(p.id, { lane: cur.map(Math.round) });
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", up);
  };

  // drawn even when Windows has "animation effects" off (prefers-reduced-motion): the moving pieces are how the
  // owner sees that a run is working (owner 10 Nov 2026: "กดรันแล้ว ไม่มีอนิเมชั่นวิ่งๆอะ")
  return (
    <>
      <BaseEdge id={p.id} path={path} markerEnd={p.markerEnd} style={pending && !lane ? { ...p.style, opacity: 0.25 } : p.style} label={p.label} labelX={lx} labelY={ly}
        labelStyle={p.labelStyle} labelShowBg={p.labelShowBg} labelBgStyle={p.labelBgStyle}
        labelBgPadding={p.labelBgPadding} labelBgBorderRadius={p.labelBgBorderRadius} interactionWidth={p.interactionWidth} />
      {/* what this pipe is, when the mouse is on it (phase 7 item 96) */}
      {/* round beads, a light rim under each so they read on a pipe of their own colour (look in styles.css) */}
      {belt && <Beads path={path} />}
      {tip && <path d={path} className="pipe-tip"><title>{tip}</title></path>}
      {shown.map((d) => <Dot key={d.key} path={path} color={d.color} />)}
      {extra > 0 && (
        <g className="pkt-more" transform={`translate(${lx}, ${ly + 16})`}>
          <rect x={-17} y={-8} width={34} height={16} rx={8} />
          <text textAnchor="middle" y={4}>+{extra}</text>
        </g>
      )}
      {grips.map((g, k) => {
        const len = Math.abs(g.bx - g.ax) + Math.abs(g.by - g.ay);
        if (len < MIN_GRIP) return null;
        // the port pieces only go up / down; an upright piece left / right
        const mx = (g.ax + g.bx) / 2, my = (g.ay + g.by) / 2;
        const tip = g.level ? "ลากขึ้น / ลงเพื่อย้ายเส้นช่วงนี้" : "ลากซ้าย / ขวาเพื่อย้ายเส้นช่วงนี้";
        return (
          <g key={k} className={`pipe-grip nodrag nopan ${g.level ? "ns" : "ew"}`} onPointerDown={(e) => grab(e, g)}>
            <title>{tip}</title>
            <line x1={g.ax} y1={g.ay} x2={g.bx} y2={g.by} className="pipe-grip-hit" />
            {g.level
              ? <rect x={mx - 9} y={my - 4} width={18} height={8} rx={4} className="pipe-grip-knob" />
              : <rect x={mx - 4} y={my - 9} width={8} height={18} rx={4} className="pipe-grip-knob" />}
          </g>
        );
      })}
    </>
  );
}

export default memo(FlowEdgeView);
