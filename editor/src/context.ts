import { createContext } from "react";
import type { BoxStats, Counts } from "./api";
import type { LiveMark } from "./live";
import type { Crew } from "./machines";

export type GateLive = { label: string; type: string; held: number; light: "green" | "red"; detail: string; open?: boolean };
/** stats: time · tokens · score per box, of the run being watched or of every run of the flow ·
 *  crew: which machines work on each box / group right now (phase 5 D) · colors / names: per machine id ·
 *  avg: average seconds of a job per box (to fill the session bars) · pulses: dots running along each drawn pipe */
export type LiveView = { runId: string; running: boolean; boxes: Record<string, Counts>; gates: Record<string, GateLive>;
  stats: Record<string, BoxStats>; crew: Record<string, Crew>; colors: Record<string, string>; names: Record<string, string>;
  avg: Record<string, number>; pulses: Record<string, Pulse[]> } | null;
export type Pulse = { key: string; color: string };

export type EditorApi = {
  toggleCollapse: (groupId: string) => void;
  countInside: (groupId: string) => number;
  live: LiveView;
  valveOpen: (gateId: string) => boolean;
  setValve: (gateId: string, open: boolean) => void;
  /** start dragging the Agent out of a box (to another box, or back to the library) */
  startAgentDrag?: (e: React.PointerEvent, boxId: string) => void;
  /** phase 7 10C: pieces from other factories waiting in each inbox (receive gate) of this flow */
  inboxWaiting?: Record<string, number>;
  /** double-click on "ส่งไปโรงงานอื่น": open that factory */
  openFactory?: (name: string) => void;
  /** editing together (phase 7 item 6): per box, who else has it selected and who holds its lock */
  marks?: Record<string, LiveMark>;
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
