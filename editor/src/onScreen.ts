import type { ReactFlowState } from "@xyflow/react";

/** Big factories (phase 7 item 97, owner 16 Nov 2026: "ทำให้แอพของเราลื่นขึ้น เร็วขึ้น"): a box far off the screen is
 *  drawn as its outline and its pipe ends only, so the page has far less to draw while moving around. Its size stays
 *  exactly as measured, and its ports stay where they were, so pipes and the mini map do not change at all.
 *
 *  React Flow's own onlyRenderVisibleElements was not used: it also leaves out a pipe whose two ends are both off the
 *  screen, and a pipe laid around other boxes (a way back ↺) can cross the screen while both its ends are outside.
 *
 *  The answer: 0 = draw it in full (on the screen, near it, or not measured yet) · else the box's measured height. */
const MARGIN = 0.6; // of the screen, on every side: a quick pan does not show an empty frame first

export const awayHeight = (id: string) => (s: ReactFlowState): number => {
  const n = s.nodeLookup.get(id);
  const w = n?.measured?.width, h = n?.measured?.height;
  if (!n || !w || !h || !s.width || !s.height || n.selected || n.dragging) return 0;
  const [tx, ty, z] = s.transform;
  const vw = s.width / z, vh = s.height / z;
  const left = -tx / z - vw * MARGIN, top = -ty / z - vh * MARGIN;
  const right = left + vw * (1 + 2 * MARGIN), bottom = top + vh * (1 + 2 * MARGIN);
  const { x, y } = n.internals.positionAbsolute;
  return x + w < left || x > right || y + h < top || y > bottom ? h : 0;
};
