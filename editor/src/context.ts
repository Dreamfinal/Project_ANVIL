import { createContext } from "react";
import type { BoxStats, Counts } from "./api";

export type GateLive = { label: string; type: string; held: number; light: "green" | "red"; detail: string; open?: boolean };
/** stats: time · tokens · score per box, of the run being watched or of every run of the flow */
export type LiveView = { running: boolean; boxes: Record<string, Counts>; gates: Record<string, GateLive>;
  stats: Record<string, BoxStats> } | null;

export type EditorApi = {
  toggleCollapse: (groupId: string) => void;
  countInside: (groupId: string) => number;
  live: LiveView;
  valveOpen: (gateId: string) => boolean;
  setValve: (gateId: string, open: boolean) => void;
  /** start dragging the Agent out of a box (to another box, or back to the library) */
  startAgentDrag?: (e: React.PointerEvent, boxId: string) => void;
};

export const EditorContext = createContext<EditorApi>({
  toggleCollapse: () => {},
  countInside: () => 0,
  live: null,
  valveOpen: () => true,
  setValve: () => {},
});

export function sumCounts(list: Counts[]): Counts {
  const out: Counts = {};
  for (const c of list) for (const [k, v] of Object.entries(c)) {
    if (typeof v === "number") out[k as keyof Counts] = (out[k as keyof Counts] ?? 0) + v;
  }
  return out;
}
