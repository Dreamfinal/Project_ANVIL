/** What was typed for an Agent and not saved because the library had a newer version (phase 7 item 189 step 2ก):
 *  the box goes on with the library's version, and what was typed waits here (this window only, until it is copied
 *  or thrown away), shown in the box's AGENTS.md (Inspector). Codex 21 Nov 2026: "ให้รักษาคำที่ผู้ใช้พิมพ์ไว้". */
import { useEffect, useState } from "react";

export type Unsaved = { name: string; agentsMd: string; at: number };

const held = new Map<string, Unsaved>();
const listeners = new Set<() => void>();
const tell = () => { for (const f of listeners) f(); };

/** keep what was typed for this Agent (the newest typing wins: one per Agent) */
export function keepUnsaved(agentId: string, name: string, agentsMd: string | undefined): void {
  if (typeof agentsMd !== "string" || !agentsMd.trim()) return;
  held.set(agentId, { name, agentsMd, at: Date.now() });
  tell();
}

export function dropUnsaved(agentId: string): void {
  if (held.delete(agentId)) tell();
}

export function useUnsaved(agentId: string | undefined): Unsaved | null {
  const [, setN] = useState(0);
  useEffect(() => {
    const f = () => setN((n) => n + 1);
    listeners.add(f);
    return () => { listeners.delete(f); };
  }, []);
  return agentId ? held.get(agentId) ?? null : null;
}
