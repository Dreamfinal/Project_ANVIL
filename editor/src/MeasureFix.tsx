import { useStore, useUpdateNodeInternals, type ReactFlowState } from "@xyflow/react";
import { useEffect } from "react";

// boxes React Flow has not measured as they are now, so they are measured again (their ids, joined, so the
// selector only changes when the set does):
// - they know their size but not where their ports are (9 Nov 2026: after a project was opened the nodes came
//   back with their size but no port positions, and React Flow did not measure them again, so not one pipe was
//   drawn)
// - they have no measured size at all (18 Nov 2026, owner: "พอซูมมมมม ซักพักจะเด้งมาแบบ all"): a flow opened over
//   one whose boxes have the same ids (g1, g2, … in every news factory) keeps the same elements on the page, so
//   nothing tells React Flow to measure them. It then counts the board as not ready, and the "show the whole
//   flow" asked for when the flow was opened waits; the first box that changes size later (a count, a badge)
//   lets it happen, and the view the person zoomed into jumps back out to the whole flow
const unmeasured = (s: ReactFlowState) => {
  let ids = "";
  for (const n of s.nodeLookup.values()) {
    if (!n.hidden && (!n.measured?.width || !n.measured?.height || !n.internals.handleBounds)) ids += (ids ? "\n" : "") + n.id;
  }
  return ids;
};

/** Inside <ReactFlow>: measures such boxes again, so their pipes appear and a fit asked for happens at once. */
export default function MeasureFix() {
  const ids = useStore(unmeasured);
  const update = useUpdateNodeInternals();
  useEffect(() => {
    if (!ids) return;
    const t = window.requestAnimationFrame(() => update(ids.split("\n")));
    return () => window.cancelAnimationFrame(t);
  }, [ids, update]);
  return null;
}
