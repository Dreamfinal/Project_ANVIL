import { createContext } from "react";
import type { Counts } from "./api";

export type LiveView = { running: boolean; boxes: Record<string, Counts> } | null;

export type EditorApi = {
  toggleCollapse: (groupId: string) => void;
  countInside: (groupId: string) => number;
  live: LiveView;
};

export const EditorContext = createContext<EditorApi>({
  toggleCollapse: () => {},
  countInside: () => 0,
  live: null,
});

export function sumCounts(list: Counts[]): Counts {
  const out: Counts = {};
  for (const c of list) for (const [k, v] of Object.entries(c)) {
    if (typeof v === "number") out[k as keyof Counts] = (out[k as keyof Counts] ?? 0) + v;
  }
  return out;
}
