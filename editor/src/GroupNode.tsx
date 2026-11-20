import { Handle, NodeResizer, Position, useReactFlow, useStore, type NodeProps } from "@xyflow/react";
import { memo, useMemo, type PointerEvent as ReactPointerEvent } from "react";
import { GROUP_HEAD, IN_HEAD, OUT_HEAD, PORT_HEAD, ROW, gportColWidth, groupPortsHeight } from "./model";
import type { GroupNode as GroupNodeType } from "./types";
import { alike, useEditor } from "./context";
import PresenceMark from "./PresenceMark";
import LiveBadge from "./LiveBadge";
import { CrewBadge } from "./CrewView";
import NodeDetail from "./NodeDetail";

/** "ช่วงที่ 1 · ตั้งประเด็น": the part before "·" (or ":") is a small tag, what the group is about is big */
function GroupTitle({ label }: { label: string }) {
  const m = /^\s*([^·:]{1,24}?)\s*[·:]\s*(.+)$/.exec(label);
  return (
    <span className="group-title" title={label}>
      {m && <span className="group-tag">{m[1]}</span>}
      <span className="group-name">{m ? m[2] : label}</span>
    </span>
  );
}

/** what moves an open group: its head, and its name over the frame when zoomed far out (phase 7 item 95) */
export const GROUP_DRAG = "group-drag";

/** zoomed far out the head is too small to read: the name then also stands over the frame, as big on the
 *  screen as a heading ("อ่านกวาดละรู้เลยว่าเกี่ยวกับอะไร"); in steps, so zooming does not redraw every group */
const FAR = 0.6;
const farScale = (z: number) => (z >= FAR ? 0 : Math.max(0.05, Math.round(z * 40) / 40));

function GroupNodeView({ id, data, selected }: NodeProps<GroupNodeType>) {
  // only this group's part (phase 7 item 97); counted inside the selector, so it follows the boxes
  const live = useEditor((s) => s.live && { c: s.live.boxes[id], crew: s.live.crew[id], colors: s.live.colors, names: s.live.names }, alike);
  const inside = useEditor((s) => (data.collapsed ? s.countInside(id) : 0));
  // 🎯 ไปดูงาน took the view here (work inside it, folded): a ring, drawn again at every move (WorkFinder.tsx)
  const flash = useEditor((s) => (s.workLit?.id === id ? s.workLit.n : 0));
  const lying = useEditor((s) => (data.collapsed ? 0 : s.lyingOn?.(id) ?? 0));
  const ctx = { toggleCollapse: useEditor((s) => s.toggleCollapse), adoptInto: useEditor((s) => s.adoptInto) };
  const far = useStore((s) => farScale(s.transform[2]));
  // far label: always 14px on the screen, the same for every group (owner 10 Nov 2026: "ตัวหัวข้อกรุ๊ป มันดันมีขนาด
  // ไม่เท่ากันอะ"); a name longer than a narrow frame goes onto a second line instead of getting smaller
  const farFont = far ? 14 / far : 0;
  const counts = live?.c;
  // the port rows start under the head and the fixed "ขาเข้า / ขาออก" heading row
  const COL_TOP = GROUP_HEAD + 8;
  const top = (i: number) => COL_TOP + PORT_HEAD + i * ROW + ROW / 2;
  const open = !data.collapsed;
  const colW = useMemo(() => ({ in: gportColWidth(data.inputs, IN_HEAD), out: gportColWidth(data.outputs, OUT_HEAD) }),
    [data.inputs, data.outputs]);
  const rf = useReactFlow();
  // the empty room of an open group moves the view, as the empty canvas does (phase 7 item 95, owner 16 Nov 2026:
  // "คลิกที่กรุ๊ปจะแพนกล้องไม่ได้ ต้องซูมเอ้าออกมาแล้วหาที่ว่างเพื่อแพนกล้อง"): the group itself moves by its head
  // (App gives open groups dragHandle GROUP_DRAG). A click without moving still picks the group
  const pan = (e: ReactPointerEvent<HTMLDivElement>) => {
    const t = e.target as HTMLElement;
    if (!open || e.button !== 0 || e.shiftKey || e.ctrlKey || e.metaKey
      || t.closest(`.${GROUP_DRAG}, .nodrag, .react-flow__handle, .react-flow__resize-control`)) return;
    // a group that cannot be dragged (view only) is no "nopan": the canvas moves the view itself there
    if (!e.currentTarget.closest(".react-flow__node")?.classList.contains("nopan")) return;
    const el = e.currentTarget, pid = e.pointerId, x0 = e.clientX, y0 = e.clientY, v = rf.getViewport();
    let moved = false;
    el.setPointerCapture(pid);
    el.classList.add("panning");
    const move = (ev: PointerEvent) => {
      if (!moved && Math.hypot(ev.clientX - x0, ev.clientY - y0) < 3) return;
      moved = true;
      rf.setViewport({ x: v.x + ev.clientX - x0, y: v.y + ev.clientY - y0, zoom: v.zoom });
    };
    const up = () => {
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", up);
      el.classList.remove("panning");
      if (el.hasPointerCapture(pid)) el.releasePointerCapture(pid);
      // moved: the click that follows is not a click on the group
      // (only that click: it comes in the same turn as the pointerup, so the catch goes right after)
      if (moved) {
        const eat = (c: MouseEvent) => { c.stopPropagation(); c.preventDefault(); };
        window.addEventListener("click", eat, { capture: true, once: true });
        window.setTimeout(() => window.removeEventListener("click", eat, { capture: true }), 0);
      }
    };
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
  };
  return (
    <div className={`group${selected ? " selected" : ""}${data.collapsed ? " collapsed" : ""}`} onPointerDown={pan}>
      <PresenceMark id={id} />
      {flash > 0 && <span key={flash} className="work-flash" />}
      {far > 0 && (
        <div className={`group-far ${GROUP_DRAG}`} title="ลากเพื่อย้ายกรุ๊ป" style={{ fontSize: farFont, borderRadius: 8 / far, padding: `${2 / far}px ${8 / far}px`, marginBottom: 4 / far }}>
          <GroupTitle label={data.label} />
        </div>
      )}
      {!data.collapsed && (
        <NodeResizer isVisible={!!selected} minWidth={240} minHeight={groupPortsHeight(data) + 40}
          lineClassName="resize-line" handleClassName="resize-handle" />
      )}
      <div className={`group-head ${GROUP_DRAG}`} style={{ height: GROUP_HEAD }} title={open ? "ลากหัวกรุ๊ปเพื่อย้ายกรุ๊ป · ลากที่ว่างในกรุ๊ปเพื่อเลื่อนผัง" : undefined}>
        <button className="icon-btn nodrag" title={data.collapsed ? "ขยายกรุ๊ป" : "ยุบกรุ๊ป"}
          onClick={(e) => { e.stopPropagation(); ctx.toggleCollapse(id); }}>
          {data.collapsed ? "▸" : "▾"}
        </button>
        <GroupTitle label={data.label} />
        {/* boxes / gates lying on the frame but not in the group (owner 10 Nov 2026: "ควรมีปุ่มที่รวมทุกอย่างเข้ากรุ๊ป") */}
        {open && lying > 0 && (
          <button className="group-adopt nodrag" onClick={(e) => { e.stopPropagation(); ctx.adoptInto?.(id); }}
            title="กล่องและเกตที่วางทับกรุ๊ปนี้ ยังไม่ได้อยู่ในกรุ๊ป · กดเพื่อรวมเข้ากรุ๊ป (ยุบหรือลากกรุ๊ปแล้วไปด้วยกัน)">
            ⤵ รวมเข้ากรุ๊ป {lying} ชิ้น</button>
        )}
        {live
          ? <><CrewBadge crew={live.crew} colors={live.colors} names={live.names} inline /><LiveBadge c={counts} compact /></>
          : <span className="muted small">{data.collapsed ? `${inside} กล่องข้างใน` : "กรุ๊ป"}</span>}
      </div>
      {/* 💬 over the group's head: the mouse resting on the head shows it, not the mouse on a box inside (phase 7 item 129) */}
      <NodeDetail text={data.detail} place="above" />

      {/* the names of the ports, one column per side under a fixed heading. Open, the inner ends of the ports
          sit on the inner side of the column (all at one line), so pipes inside never run over a name
          (owner 9 Nov 2026: "เส้นมันทับคำอธิบาย") */}
      {/* Open, each column is exactly as wide as model.ts counts it (gportColWidth): where boxes may stand beside it
          is worked out from the same number (item 141). A name longer than GPORT_MAX ends in "…", whole on the mouse */}
      <div className="gport-col in" style={{ top: COL_TOP, ...(open && colW.in ? { width: colW.in } : {}) }}>
        {/* a side with no ports says nothing (owner 10 Nov 2026) */}
        {data.inputs.length > 0 && <div className="gport-head">{IN_HEAD}</div>}
        {data.inputs.map((p) => (
          <div key={p.id} className="gport-row" title={`${p.name}${p.format ? ` .${p.format}` : ""}`}>
            {open && <span className="gport-arrow">▸</span>}
            <span className="gport-name">{p.name}</span>
            {p.format && <span className="port-fmt">.{p.format}</span>}
            {open && <Handle id={`gin:${p.id}:inner`} type="source" position={Position.Right} className="h h-out h-inner" />}
          </div>
        ))}
      </div>
      <div className="gport-col out" style={{ top: COL_TOP, ...(open && colW.out ? { width: colW.out } : {}) }}>
        {data.outputs.length > 0 && <div className="gport-head">{OUT_HEAD}</div>}
        {data.outputs.map((p) => (
          <div key={p.id} className="gport-row" title={`${p.name}${p.format ? ` .${p.format}` : ""}`}>
            {open && <Handle id={`gout:${p.id}:inner`} type="target" position={Position.Left} className="h h-in h-inner" />}
            {p.format && <span className="port-fmt out">.{p.format}</span>}
            <span className="gport-name">{p.name}</span>
            {open && <span className="gport-arrow">▸</span>}
          </div>
        ))}
      </div>

      {/* outside pipes arrive on the left edge and leave from the right edge, level with the names */}
      {data.inputs.map((p, i) => (
        <Handle key={`o${p.id}`} id={`gin:${p.id}`} type="target" position={Position.Left}
          className="h h-in h-group" style={{ top: top(i) }} />
      ))}
      {data.outputs.map((p, i) => (
        <Handle key={`o${p.id}`} id={`gout:${p.id}`} type="source" position={Position.Right}
          className="h h-out h-group" style={{ top: top(i) }} />
      ))}
    </div>
  );
}

export default memo(GroupNodeView);
