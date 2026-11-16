import type { RunSettings, SavedRun } from "./api";

/** the pieces put into a start box from the run window (kept apart from RunDialog.tsx, which comes in its own file
 *  only when the window opens: phase 7 item 97) */
export type PortInput = { box: string; port: string; lines: string; files: File[]; count: number };

/** what a saved run setting means for the server */
export function toSettings(s: SavedRun, workers?: string[]): RunSettings {
  return {
    series: { conc: s.conc, rounds: s.rounds, forever: s.forever, how: s.how,
      targets: { ...(s.stOut ? { results: s.nOut } : {}), ...(s.stTok ? { tokens: s.nTok } : {}), ...(s.stTime ? { minutes: s.nTime } : {}) } },
    ...(s.from && s.to ? { range: { from: s.from, to: s.to } } : {}),
    ...(workers ? { workers } : {}),
  };
}
