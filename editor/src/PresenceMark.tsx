import { useContext } from "react";
import { EditorContext } from "./context";

/** Editing together (phase 7 item 6): on a box someone else has selected, a ring in their colour with their
 *  name; on a box someone else is working on, 🔒 and their name. */
export default function PresenceMark({ id }: { id: string }) {
  const m = useContext(EditorContext).marks?.[id];
  if (!m) return null;
  const color = m.lock?.color ?? m.people[0]?.color;
  if (!color) return null;
  return (
    <>
      <div className="live-ring" style={{ borderColor: color }} />
      <div className="live-tag" style={{ background: color }}>{m.lock ? `🔒 ${m.lock.name} กำลังแก้` : m.people.map((p) => p.name).join(", ")}</div>
    </>
  );
}
