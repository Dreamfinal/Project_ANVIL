import { useCallback, useEffect, useRef, useState } from "react";
import type { AnvilEdge, AnvilNode } from "./types";

/** Ctrl+Z / Ctrl+Y on the board (phase 7: owner 9 Nov 2026 "เราขาด undo นะ ctrl+z แล้วย้อนได้").
 *  The board is remembered a moment after each change (not while a box is being dragged), up to 100 steps
 *  per flow. Selecting things is not a change. Opening another flow starts the history again. */

type Snap = { nodes: AnvilNode[]; edges: AnvilEdge[] };
const MAX = 100;
const WAIT_MS = 350;

/** the same value: a key whose value is undefined counts as not there (as it would in JSON) */
export function same(a: unknown, b: unknown): boolean {
  if (Object.is(a, b)) return true;
  if (!a || !b || typeof a !== "object" || typeof b !== "object" || Array.isArray(a) !== Array.isArray(b)) return false;
  const A = a as Record<string, unknown>, B = b as Record<string, unknown>;
  if (Array.isArray(a) && a.length !== (b as unknown[]).length) return false;
  for (const k in A) if (A[k] !== undefined && !same(A[k], B[k])) return false;
  for (const k in B) if (B[k] !== undefined && A[k] === undefined) return false;
  return true;
}
// what counts as a change: where things are and what they hold, not which one is selected.
// Compared piece by piece: what did not change is the very same object, so a big factory is no longer turned into
// text a moment after every click (phase 7 item 98: 171 boxes, about 40 ms each time)
const sameNode = (a: AnvilNode, b: AnvilNode) => a === b || (a.id === b.id && a.type === b.type
  && a.position.x === b.position.x && a.position.y === b.position.y && (a.parentId ?? null) === (b.parentId ?? null)
  && (a.width ?? null) === (b.width ?? null) && (a.height ?? null) === (b.height ?? null)
  && same(a.data, b.data) && same(a.style ?? null, b.style ?? null));
const sameEdge = (a: AnvilEdge, b: AnvilEdge) => a === b || (a.id === b.id && a.source === b.source && a.target === b.target
  && (a.sourceHandle ?? null) === (b.sourceHandle ?? null) && (a.targetHandle ?? null) === (b.targetHandle ?? null)
  && same(a.data ?? null, b.data ?? null));
const sameBoard = (s: Snap, nodes: AnvilNode[], edges: AnvilEdge[]) =>
  s.nodes.length === nodes.length && s.edges.length === edges.length
  && nodes.every((n, i) => sameNode(s.nodes[i], n)) && edges.every((e, i) => sameEdge(s.edges[i], e));
const plain = <T extends { selected?: boolean; dragging?: boolean }>(x: T): T => ({ ...x, selected: false, dragging: false });

/** a few words on what one step changed, for the note at the bottom */
function whatChanged(a: Snap, b: Snap): string {
  const an = new Map(a.nodes.map((n) => [n.id, n])), bn = new Map(b.nodes.map((n) => [n.id, n]));
  const added = b.nodes.filter((n) => !an.has(n.id)).length, removed = a.nodes.filter((n) => !bn.has(n.id)).length;
  const ae = new Set(a.edges.map((e) => e.id)), be = new Set(b.edges.map((e) => e.id));
  const pipesAdded = b.edges.filter((e) => !ae.has(e.id)).length, pipesRemoved = a.edges.filter((e) => !be.has(e.id)).length;
  const words: string[] = [];
  if (added) words.push(`เพิ่ม ${added} ชิ้น`);
  if (removed) words.push(`ลบ ${removed} ชิ้น`);
  if (pipesAdded) words.push(`ต่อท่อ ${pipesAdded} เส้น`);
  if (pipesRemoved) words.push(`ลบท่อ ${pipesRemoved} เส้น`);
  if (!words.length) {
    let moved = 0, edited = 0;
    for (const n of b.nodes) {
      const o = an.get(n.id);
      if (!o) continue;
      if (o.position.x !== n.position.x || o.position.y !== n.position.y) moved++;
      if (!same(o.data, n.data)) edited++;
    }
    if (moved) words.push(`ย้าย ${moved} ชิ้น`);
    if (edited) words.push(`แก้ ${edited} ชิ้น`);
  }
  return words.join(" · ") || "แก้ผัง";
}

export function useUndo({ nodes, edges, setNodes, setEdges, resetKey, say, shared }: {
  nodes: AnvilNode[]; edges: AnvilEdge[];
  setNodes: (ns: AnvilNode[]) => void; setEdges: (es: AnvilEdge[]) => void;
  /** changes when another flow is opened: the history starts again */
  resetKey: unknown;
  say: (m: string) => void;
  /** a flow edited together (phase 7 item 6): Ctrl+Z undoes only this person's changes (live.ts does it) */
  shared?: React.MutableRefObject<{ undo: () => void; redo: () => void } | null>;
}) {
  const h = useRef<{ past: Snap[]; future: Snap[]; last: Snap | null; applying: boolean }>({ past: [], future: [], last: null, applying: false });
  const [, bump] = useState(0);

  // a flow was opened: what is on the board now is the starting point
  useEffect(() => { h.current = { past: [], future: [], last: null, applying: false }; bump((x) => x + 1); }, [resetKey]);

  useEffect(() => {
    const s = h.current;
    if (s.applying) { s.applying = false; return; }
    if (nodes.some((n) => n.dragging)) return; // remembered when the box is let go
    const t = window.setTimeout(() => {
      if (s.last && sameBoard(s.last, nodes, edges)) return;
      const snap: Snap = { nodes: nodes.map(plain), edges: edges.map(plain) };
      if (s.last) {
        s.past.push(s.last);
        if (s.past.length > MAX) s.past.shift();
        s.future = [];
      }
      s.last = snap;
      bump((x) => x + 1);
    }, WAIT_MS);
    return () => window.clearTimeout(t);
  }, [nodes, edges]);

  const go = useCallback((back: boolean) => {
    const s = h.current;
    const from = back ? s.past : s.future;
    const to = from.pop();
    if (!to || !s.last) { say(back ? "ไม่มีอะไรให้ย้อนแล้ว" : "ไม่มีอะไรให้ทำซ้ำ"); return; }
    (back ? s.future : s.past).push(s.last);
    say(`${back ? "↶ ย้อน" : "↷ ทำซ้ำ"}: ${whatChanged(back ? to : s.last, back ? s.last : to)}`);
    s.last = to;
    s.applying = true;
    setNodes(to.nodes);
    setEdges(to.edges);
    bump((x) => x + 1);
  }, [setNodes, setEdges, say]);
  const undo = useCallback(() => { if (shared?.current) shared.current.undo(); else go(true); }, [go, shared]);
  const redo = useCallback(() => { if (shared?.current) shared.current.redo(); else go(false); }, [go, shared]);

  // the keys: only on the board, never while typing in a field (there Ctrl+Z undoes letters, as usual)
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
      const k = e.key.toLowerCase();
      if (k !== "z" && k !== "y") return;
      const t = e.target as HTMLElement | null;
      if (t && (t.closest("input, textarea, select, [contenteditable=''], [contenteditable='true']"))) return;
      if (document.querySelector(".panel-screen, .modal-back, .agent-editor")) return;
      e.preventDefault();
      if (k === "y" || e.shiftKey) redo(); else undo();
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [undo, redo]);

  return { undo, redo, canUndo: h.current.past.length > 0, canRedo: h.current.future.length > 0 };
}
