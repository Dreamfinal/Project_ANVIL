import { createContext, useContext, useLayoutEffect, useReducer, useRef, useSyncExternalStore } from "react";
import type { BoxStats, ChatMoney, Counts, NoteDoc, StockBox } from "./api";
import type { NoteRef } from "./types";
import type { LiveMark } from "./live";
import type { Crew } from "./machines";

export type GateLive = { label: string; type: string; held: number; light: "green" | "red"; detail: string; open?: boolean };
/** stats: time · tokens · score per box, of the run being watched or of every run of the flow ·
 *  crew: which machines work on each box / group right now (phase 5 D) · colors / names: per machine id ·
 *  doneIn: per box, the runs drawn it finished work in ("งานที่เสร็จ" lists the pieces of each, phase 8 item 275) ·
 *  avg: average seconds of a job per box (to fill the session bars) · the dots on the pipes: PulseStore below */
export type LiveView = { runId: string; running: boolean; boxes: Record<string, Counts>; gates: Record<string, GateLive>;
  stats: Record<string, BoxStats>; crew: Record<string, Crew>; colors: Record<string, string>; names: Record<string, string>;
  avg: Record<string, number>; doneIn: Record<string, string[]> } | null;
export type Pulse = { key: string; color: string };

/** The dots running along the pipes (phase 7 item 152): a store of their own, read by each pipe (usePulses). They
 *  were part of the page's state and of `live`: every dot coming and going drew the whole page again (twice per
 *  piece) and worked out the board's live numbers again; now only the pipes it runs on are drawn. */
export type Pulses = Record<string, Pulse[]>;
export type PulseStore = { get: () => Pulses; set: (next: (was: Pulses) => Pulses) => void; listen: (f: () => void) => () => void };
export function pulseStore(): PulseStore {
  let now: Pulses = {};
  const subs = new Set<() => void>();
  return {
    get: () => now,
    set: (next) => { now = next(now); for (const f of [...subs]) f(); },
    listen: (f) => { subs.add(f); return () => { subs.delete(f); }; },
  };
}
export const PulseContext = createContext<PulseStore>(pulseStore());
const NO_DOTS: Pulse[] = [];
/** the dots on this pipe now (the same array while they do not change) */
export function usePulses(edgeId: string): Pulse[] {
  const store = useContext(PulseContext);
  return useSyncExternalStore(store.listen, () => store.get()[edgeId] ?? NO_DOTS);
}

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
  /** 💰 of each 🔌 ส่ง API box this month (phase 7 item 250, owner 2 Dec 2026: "อ่านง่ายๆ ตรงกรุ๊ปเลยได้ยิ่งดี") ·
   *  rate = baht per dollar for "≈ บาท" · undefined: the flow has no 🔌 box (or the Server was not asked yet) */
  chatMoney?: { boxes: Record<string, ChatMoney>; rate: number };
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
  /** "▶ รันต่อ" on a gate that chooses the way, with work waiting in front of it (phase 7 item 245; undefined like runBox) */
  runGate?: (gateId: string) => void;
  /** 📋 on a 🎫 จองคิว gate that keeps its list: open the list (look, and clear it) · phase 7 item 266 */
  openClaimList?: (gateId: string) => void;
  /** 📝 what is written on a post-it sticker, typed on the canvas (undefined: may not edit) */
  setStickerText?: (id: string, text: string) => void;
  /** "BAK" (bak.ts): a 🗄 กล่อง Backup beside the box, named like it, with a copy of what sits there
   *  (undefined: may not, or one is being made) */
  bakBox?: (nodeId: string) => void;
  /** 📝 phase 7 item 17: the factory's Notes (names for the strip on a box) · the one pointed at in the left tab ·
   *  stick / change / take off a Note on a box (undefined: may not edit) · open one */
  notes?: NoteDoc[];
  noteLit?: string | null;
  /** 🎯 ไปดูงาน (WorkFinder.tsx): the box or group the view was just taken to, ringed once per n */
  workLit?: { id: string; n: number } | null;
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

/** What the board reads, kept outside React's props (phase 7 item 97, owner 16 Nov 2026: "ทำให้แอพของเราลื่นขึ้น
 *  เร็วขึ้น"). The context used to hand every box the whole object, made new at every redraw of the page: a message
 *  coming up, a look at the Server every few seconds, one number of a run moving, and all 200 boxes and pipes were
 *  drawn again. Now each one picks what it shows (useEditor) and is drawn again only when that has changed. */
export type EditorStore = { get: () => EditorApi; put: (v: EditorApi) => void; tell: () => void; listen: (f: () => void) => () => void };
export function editorStore(first: EditorApi): EditorStore {
  let now = first;
  const subs = new Set<() => void>();
  return {
    get: () => now,
    put: (v) => { now = v; },
    tell: () => { for (const f of [...subs]) f(); },
    listen: (f) => { subs.add(f); return () => { subs.delete(f); }; },
  };
}
export const EditorContext = createContext<EditorStore>(editorStore({
  toggleCollapse: () => {},
  countInside: () => 0,
  live: null,
  valveOpen: () => true,
  setValve: () => {},
}));

/** the part of the board's data this box / pipe shows; drawn again only when `same` says it changed */
export function useEditor<T>(pick: (s: EditorApi) => T, same: (a: T, b: T) => boolean = Object.is): T {
  const store = useContext(EditorContext);
  const [, redraw] = useReducer((x: number) => x + 1, 0);
  const value = pick(store.get());
  const mine = useRef({ pick, same, value });
  mine.current = { pick, same, value };
  useLayoutEffect(() => store.listen(() => {
    const m = mine.current;
    if (!m.same(m.value, m.pick(store.get()))) redraw();
  }), [store]);
  return value;
}

/** equal by what is in them (small objects: a box's counts, a machine list) */
export function alike(a: unknown, b: unknown): boolean {
  if (Object.is(a, b)) return true;
  if (!a || !b || typeof a !== "object" || typeof b !== "object") return false;
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  const ka = Object.keys(a), kb = Object.keys(b);
  if (ka.length !== kb.length) return false;
  for (const k of ka) if (!alike((a as Record<string, unknown>)[k], (b as Record<string, unknown>)[k])) return false;
  return true;
}

/** The page's handlers as stable functions: the same function every time (it calls the newest one), so a box that
 *  holds one is not drawn again because the page was. One that is not given (may not edit, a run is watched) stays
 *  undefined, so a box still sees that it is gone. */
export function useSteadyApi(api: EditorApi): EditorApi {
  const latest = useRef(api);
  latest.current = api;
  const fns = useRef(new Map<string, (...a: unknown[]) => unknown>());
  const steady = (key: string, get: () => unknown) => {
    let f = fns.current.get(key);
    if (!f) { f = (...a: unknown[]) => (get() as ((...x: unknown[]) => unknown) | undefined)?.(...a); fns.current.set(key, f); }
    return f;
  };
  const notes = useRef<EditorApi["notesEdit"]>(undefined);
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(api)) {
    if (typeof v === "function") out[k] = steady(k, () => (latest.current as Record<string, unknown>)[k]);
    else if (k === "notesEdit" && v) {
      notes.current ??= {
        stick: steady("notes.stick", () => latest.current.notesEdit?.stick) as NonNullable<EditorApi["notesEdit"]>["stick"],
        mode: steady("notes.mode", () => latest.current.notesEdit?.mode) as NonNullable<EditorApi["notesEdit"]>["mode"],
        off: steady("notes.off", () => latest.current.notesEdit?.off) as NonNullable<EditorApi["notesEdit"]>["off"],
      };
      out[k] = notes.current;
    } else out[k] = v;
  }
  return out as EditorApi;
}

/** A side panel's props, the same object while nothing it shows changed (phase 7 item 152): its functions become
 *  steady ones (the same function every time, calling the newest), and when every other value is what it was the
 *  object of last time comes back, so a panel in memo() is not drawn again because the page was (a run's poll, a
 *  sync of the flow edited together, a message). What a function gives back (a label) is read when the panel is
 *  drawn for another reason. */
export function useSteadyProps<T extends object>(props: T): T {
  const latest = useRef(props);
  latest.current = props;
  const fns = useRef(new Map<string, (...a: unknown[]) => unknown>());
  const last = useRef<Record<string, unknown> | null>(null);
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(props)) {
    if (typeof v !== "function") { out[k] = v; continue; }
    let f = fns.current.get(k);
    if (!f) {
      f = (...a: unknown[]) => ((latest.current as Record<string, unknown>)[k] as ((...x: unknown[]) => unknown) | undefined)?.(...a);
      fns.current.set(k, f);
    }
    out[k] = f;
  }
  const prev = last.current;
  const keys = Object.keys(out);
  if (prev && Object.keys(prev).length === keys.length && keys.every((k) => Object.is(prev[k], out[k]))) return prev as T;
  last.current = out;
  return out as T;
}

export function sumCounts(list: Counts[]): Counts {
  const out: Counts = {};
  for (const c of list) for (const [k, v] of Object.entries(c)) {
    if (typeof v === "number") out[k as keyof Counts] = (out[k as keyof Counts] ?? 0) + v;
  }
  return out;
}
