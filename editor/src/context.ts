import { createContext } from "react";
import type { BoxStats, Counts, NoteDoc, StockBox } from "./api";
import type { NoteRef } from "./types";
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
  /** what sits on a group's frame without being in it, and taking it in (owner 10 Nov 2026: "ควรมีปุ่มที่รวมทุกอย่างเข้ากรุ๊ป") */
  lyingOn?: (groupId: string) => number;
  adoptInto?: (groupId: string) => void;
  live: LiveView;
  /** time / tokens / score per box over every run of the open flow, also with no run open (phase 7 item 74, owner
   *  13 Nov 2026: "ฉันชอบที่มันโชวเวลาเฉลี่ย กับโทเคนที่ใช้นะ พอกดปิด มันดันหายไปเลยนี่สิ โชวค้างไว้เลยไม่ได้เหรอ") */
  boardStats?: Record<string, BoxStats>;
  /** click the box's ⏱ 🪙 ★: its numbers run by run, and clearing them (phase 7 item 77) */
  openBoxStats?: (boxId: string, label: string, qc: boolean) => void;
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
  /** phase 7 10E: the work sitting at each box over every run · open the box's pieces · "▶" on a box
   *  (undefined while a run is being watched, or for someone who may not run) */
  stock?: Record<string, StockBox>;
  openStock?: (boxId: string) => void;
  /** look at what waits for a box before "▶ ทำต่อ" (owner 10 Nov 2026: "กดดูไม่ได้ … มันจะรันโรงงานทันทีเลย") */
  openWaiting?: (boxId: string) => void;
  runBox?: (boxId: string) => void;
  /** "▶ ปล่อยออก" on a 📥 กล่องเก็บของ (phase 7 item 49; undefined like runBox) */
  releaseStore?: (gateId: string) => void;
  /** 📝 phase 7 item 17: the factory's Notes (names for the strip on a box) · the one pointed at in the left tab ·
   *  stick / change / take off a Note on a box (undefined: may not edit) · open one */
  notes?: NoteDoc[];
  noteLit?: string | null;
  notesEdit?: {
    stick: (boxId: string, noteId: string) => void;
    mode: (boxId: string, noteId: string, mode: NoteRef["mode"]) => void;
    off: (boxId: string, noteId: string) => void;
  };
  openNote?: (noteId: string) => void;
  /** a pipe's look: lane = laid by hand (null: back to the auto layout) · color (null: the usual grey);
   *  undefined: may not edit */
  setPipe?: (edgeId: string, look: { lane?: number[] | null; color?: string | null }) => void;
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
