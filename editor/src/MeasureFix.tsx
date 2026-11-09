import { useStore, useUpdateNodeInternals, type ReactFlowState } from "@xyflow/react";
import { useEffect } from "react";

// boxes that know their size but not where their ports are (9 Nov 2026: after a project was opened the nodes
// came back with their size but no port positions, and React Flow did not measure them again, so not one
// pipe was drawn). Their ids, joined, so the selector only changes when the set does
const unmeasured = (s: ReactFlowState) => {
  let ids = "";
  for (const n of s.nodeLookup.values()) {
    if (!n.hidden && n.measured?.width && !n.internals.handleBounds) ids += (ids ? "\n" : "") + n.id;
  }
  return ids;
};

/** Inside <ReactFlow>: measures such boxes again, so their pipes appear. */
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
