import { ViewportPortal } from "@xyflow/react";
import type { Guide } from "./snap";

/** Inside <ReactFlow>: the lines a soft snap holds to while a piece is dragged (snap.ts). */
export default function SnapGuides({ guides }: { guides: Guide[] }) {
  if (!guides.length) return null;
  return (
    <ViewportPortal>
      <svg className="snap-guides" style={{ position: "absolute", left: 0, top: 0, width: 1, height: 1, overflow: "visible", pointerEvents: "none", zIndex: 1000 }}>
        {guides.map((g, i) => (
          <line key={i} x1={g.x1} y1={g.y1} x2={g.x2} y2={g.y2} className={g.kind === "pipe" ? "snap-pipe" : "snap-line"}
            vectorEffect="non-scaling-stroke" />
        ))}
      </svg>
    </ViewportPortal>
  );
}
