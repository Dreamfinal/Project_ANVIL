import { Handle, NodeResizer, Position, useStore, type NodeProps } from "@xyflow/react";
import { memo, useContext } from "react";
import { GROUP_HEAD, IN_HEAD, OUT_HEAD, PORT_HEAD, ROW, groupPortsHeight } from "./model";
import type { GroupNode as GroupNodeType } from "./types";
import { EditorContext } from "./context";
import PresenceMark from "./PresenceMark";
import LiveBadge from "./LiveBadge";
import { CrewBadge } from "./CrewView";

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

/** zoomed far out the head is too small to read: the name then also stands over the frame, as big on the
 *  screen as a heading ("อ่านกวาดละรู้เลยว่าเกี่ยวกับอะไร"); in steps, so zooming does not redraw every group */
const FAR = 0.6;
const farScale = (z: number) => (z >= FAR ? 0 : Math.max(0.05, Math.round(z * 40) / 40));

function GroupNodeView({ id, data, selected }: NodeProps<GroupNodeType>) {
  const ctx = useContext(EditorContext);
  const far = useStore((s) => farScale(s.transform[2]));
  // far label: always 14px on the screen, the same for every group (owner 10 Nov 2026: "ตัวหัวข้อกรุ๊ป มันดันมีขนาด
  // ไม่เท่ากันอะ"); a name longer than a narrow frame goes onto a second line instead of getting smaller
  const farFont = far ? 14 / far : 0;
  const counts = ctx.live?.boxes[id];
  // the port rows start under the head and the fixed "ขาเข้า / ขาออก" heading row
  const COL_TOP = GROUP_HEAD + 8;
  const top = (i: number) => COL_TOP + PORT_HEAD + i * ROW + ROW / 2;
  const open = !data.collapsed;
  return (
    <div className={`group${selected ? " selected" : ""}${data.collapsed ? " collapsed" : ""}`}>
      <PresenceMark id={id} />
      {far > 0 && (
        <div className="group-far" style={{ fontSize: farFont, borderRadius: 8 / far, padding: `${2 / far}px ${8 / far}px`, marginBottom: 4 / far }}>
          <GroupTitle label={data.label} />
        </div>
      )}
      {!data.collapsed && (
        <NodeResizer isVisible={!!selected} minWidth={240} minHeight={groupPortsHeight(data) + 40}
          lineClassName="resize-line" handleClassName="resize-handle" />
      )}
      <div className="group-head" style={{ height: GROUP_HEAD }}>
        <button className="icon-btn nodrag" title={data.collapsed ? "ขยายกรุ๊ป" : "ยุบกรุ๊ป"}
          onClick={(e) => { e.stopPropagation(); ctx.toggleCollapse(id); }}>
          {data.collapsed ? "▸" : "▾"}
        </button>
        <GroupTitle label={data.label} />
        {/* boxes / gates lying on the frame but not in the group (owner 10 Nov 2026: "ควรมีปุ่มที่รวมทุกอย่างเข้ากรุ๊ป") */}
        {open && !!ctx.lyingOn?.(id) && (
          <button className="group-adopt nodrag" onClick={(e) => { e.stopPropagation(); ctx.adoptInto?.(id); }}
            title="กล่องและเกตที่วางทับกรุ๊ปนี้ ยังไม่ได้อยู่ในกรุ๊ป · กดเพื่อรวมเข้ากรุ๊ป (ยุบหรือลากกรุ๊ปแล้วไปด้วยกัน)">
            ⤵ รวมเข้ากรุ๊ป {ctx.lyingOn(id)} ชิ้น</button>
        )}
        {ctx.live
          ? <><CrewBadge crew={ctx.live.crew[id]} colors={ctx.live.colors} names={ctx.live.names} inline /><LiveBadge c={counts} compact /></>
          : <span className="muted small">{data.collapsed ? `${ctx.countInside(id)} กล่องข้างใน` : "กรุ๊ป"}</span>}
      </div>

      {/* the names of the ports, one column per side under a fixed heading. Open, the inner ends of the ports
          sit on the inner side of the column (all at one line), so pipes inside never run over a name
          (owner 9 Nov 2026: "เส้นมันทับคำอธิบาย") */}
      <div className="gport-col in" style={{ top: COL_TOP }}>
        {/* a side with no ports says nothing (owner 10 Nov 2026) */}
        {data.inputs.length > 0 && <div className="gport-head">{IN_HEAD}</div>}
        {data.inputs.map((p) => (
          <div key={p.id} className="gport-row" title={`${p.name}${p.format ? ` .${p.format}` : ""}`}>
            {open ? <>▸ {p.name}</> : p.name}
            {p.format && <span className="port-fmt">.{p.format}</span>}
            {open && <Handle id={`gin:${p.id}:inner`} type="source" position={Position.Right} className="h h-out h-inner" />}
          </div>
        ))}
      </div>
      <div className="gport-col out" style={{ top: COL_TOP }}>
        {data.outputs.length > 0 && <div className="gport-head">{OUT_HEAD}</div>}
        {data.outputs.map((p) => (
          <div key={p.id} className="gport-row" title={`${p.name}${p.format ? ` .${p.format}` : ""}`}>
            {open && <Handle id={`gout:${p.id}:inner`} type="target" position={Position.Left} className="h h-in h-inner" />}
            {p.format && <span className="port-fmt out">.{p.format}</span>}
            {open ? <>{p.name} ▸</> : p.name}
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
