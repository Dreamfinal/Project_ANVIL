import { BaseEdge, getBezierPath, useStore, type EdgeProps, type ReactFlowState } from "@xyflow/react";
import { memo, useCallback, useContext, useEffect, useRef } from "react";
import { EditorContext } from "./context";
import { railPath, routeOf, sameRoute } from "./route";

const MAX_DOTS = 10;
const TRAVEL = "0.9s";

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

/** The usual pipe (right-angled rail, see route.ts; a curve when it runs backwards), label, arrow, plus the
 *  pieces that just left the box flowing along it in the colour of the machine that made them (phase 5 D).
 *  More than 10 at once: the rest as a "+n" bubble. */
function FlowEdgeView(p: EdgeProps) {
  const { live } = useContext(EditorContext);
  const route = useStore(useCallback((s: ReactFlowState) => routeOf(s, p.id), [p.id]), sameRoute);
  // the route is planned from the same handle positions; snap its ends to the exact ones given here
  const pts = route && [p.sourceX, p.sourceY, ...route.pts.slice(2, -2), p.targetX, p.targetY];
  const [path, lx, ly] = pts && route ? railPath(pts, route.hops) : getBezierPath(p);
  const pulses = live?.pulses[p.id] ?? [];
  const shown = pulses.slice(-MAX_DOTS);
  const extra = pulses.length - shown.length;
  // drawn even when Windows has "animation effects" off (prefers-reduced-motion): the moving pieces are how the
  // owner sees that a run is working (owner 10 Nov 2026: "กดรันแล้ว ไม่มีอนิเมชั่นวิ่งๆอะ")
  return (
    <>
      <BaseEdge id={p.id} path={path} markerEnd={p.markerEnd} style={p.style} label={p.label} labelX={lx} labelY={ly}
        labelStyle={p.labelStyle} labelShowBg={p.labelShowBg} labelBgStyle={p.labelBgStyle}
        labelBgPadding={p.labelBgPadding} labelBgBorderRadius={p.labelBgBorderRadius} interactionWidth={p.interactionWidth} />
      {shown.map((d) => <Dot key={d.key} path={path} color={d.color} />)}
      {extra > 0 && (
        <g className="pkt-more" transform={`translate(${lx}, ${ly + 16})`}>
          <rect x={-17} y={-8} width={34} height={16} rx={8} />
          <text textAnchor="middle" y={4}>+{extra}</text>
        </g>
      )}
    </>
  );
}

export default memo(FlowEdgeView);
