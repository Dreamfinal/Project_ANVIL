import { useStore } from "@xyflow/react";
import { useLayoutEffect } from "react";

/** Zoomed far out (phase 7 item 98, owner 17 Nov 2026: "ลงมือทุกข้อเลย" on making big factories smoother): a box's
 *  badges, port names, notes and stock are too small to read there, yet the page paints every one of them on every
 *  frame of a pan. The board then gets the class "far": those are hidden (they keep their room, so a box keeps its
 *  size and the pipes do not move) and the box's name stands big over it instead, read at a glance like the groups'.
 *
 *  It is set on React Flow's own frame by hand: no box is drawn again for it, only the stylesheet changes, and
 *  --far follows the zoom in steps so the name keeps about the same size on the screen. */
export const BOX_FAR = 0.5;
/** farther than this the boxes' names are not shown either: the groups' names are what is read */
const FARTHEST = 0.2;
const step = (z: number) => (z >= BOX_FAR ? 0 : Math.max(0.05, Math.round(z * 20) / 20));

export default function FarView() {
  const far = useStore((s) => step(s.transform[2]));
  const el = useStore((s) => s.domNode);
  useLayoutEffect(() => {
    if (!el) return;
    el.classList.toggle("far", far > 0);
    el.classList.toggle("farthest", far > 0 && far < FARTHEST);
    if (far) el.style.setProperty("--far", String(far));
    else el.style.removeProperty("--far");
  }, [far, el]);
  return null;
}
