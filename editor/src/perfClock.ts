/** The small part of the speed checks (perf.ts) that is in every build: React's render timer (does nothing outside
 *  the dev server, where React does not time) and where the board hands its controls over. perf.ts itself is fetched
 *  only by the dev server (main.tsx). */
import type { ProfilerOnRenderCallback } from "react";
import type { NodeChange, ReactFlowInstance } from "@xyflow/react";
import type { RunStatus } from "./api";
import type { AnvilEdge, AnvilNode, Flow } from "./types";

type Hooks = {
  show: (f: Flow) => void;
  change: (c: NodeChange<AnvilNode>[]) => void;
  rf: ReactFlowInstance<AnvilNode, AnvilEdge>;
  say: (m: string) => void;
  setRun: (r: RunStatus | null) => void;
  name: () => string;
};
let hooked: Hooks | null = null;
let count = { commits: 0, ms: 0, pageMs: 0 };
export const drawn = () => count;
export const resetDrawn = () => { count = { commits: 0, ms: 0, pageMs: 0 }; };
/** around the canvas (App.tsx) and around the whole page (main.tsx) */
export const onCanvasRender: ProfilerOnRenderCallback = (id, _phase, actual) => {
  if (id === "page") { count.pageMs += actual; return; }
  count.commits++; count.ms += actual;
};
export function perfHooks(h: Hooks) { hooked = h; }
export const hooks = () => hooked;

