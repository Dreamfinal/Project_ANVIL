import { Handle, NodeResizer, Position, type NodeProps } from "@xyflow/react";
import { memo, useContext } from "react";
import { GROUP_HEAD, ROW, groupPortsHeight } from "./model";
import type { GroupNode as GroupNodeType } from "./types";
import { EditorContext } from "./context";
import LiveBadge from "./LiveBadge";
import { CrewBadge } from "./CrewView";

function GroupNodeView({ id, data, selected }: NodeProps<GroupNodeType>) {
  const ctx = useContext(EditorContext);
  const counts = ctx.live?.boxes[id];
  const top = (i: number) => GROUP_HEAD + 8 + i * ROW + ROW / 2;
  return (
    <div className={`group${selected ? " selected" : ""}${data.collapsed ? " collapsed" : ""}`}>
      {!data.collapsed && (
        <NodeResizer isVisible={!!selected} minWidth={240} minHeight={groupPortsHeight(data) + 40}
          lineClassName="resize-line" handleClassName="resize-handle" />
      )}
      <div className="group-head" style={{ height: GROUP_HEAD }}>
        <button className="icon-btn nodrag" title={data.collapsed ? "ขยายกรุ๊ป" : "ยุบกรุ๊ป"}
          onClick={(e) => { e.stopPropagation(); ctx.toggleCollapse(id); }}>
          {data.collapsed ? "▸" : "▾"}
        </button>
        <span className="group-title" title={data.label}>{data.label}</span>
        {ctx.live
          ? <><CrewBadge crew={ctx.live.crew[id]} colors={ctx.live.colors} names={ctx.live.names} inline /><LiveBadge c={counts} compact /></>
          : <span className="muted small">{data.collapsed ? `${ctx.countInside(id)} กล่องข้างใน` : "กรุ๊ป"}</span>}
      </div>

      {data.inputs.map((p, i) => (
        <div key={p.id} className="gport-label in" style={{ top: top(i) }}>
          {data.collapsed ? p.name : <>▸ {p.name}</>}
        </div>
      ))}
      {data.outputs.map((p, i) => (
        <div key={p.id} className="gport-label out" style={{ top: top(i) }}>
          {data.collapsed ? p.name : <>{p.name} ▸</>}
        </div>
      ))}

      {/* group input: outside pipes arrive on the left edge, inside pipes leave just inside it */}
      {data.inputs.map((p, i) => (
        <Handle key={`o${p.id}`} id={`gin:${p.id}`} type="target" position={Position.Left}
          className="h h-in h-group" style={{ top: top(i) }} />
      ))}
      {!data.collapsed && data.inputs.map((p, i) => (
        <Handle key={`i${p.id}`} id={`gin:${p.id}:inner`} type="source" position={Position.Right}
          className="h h-out h-inner" style={{ top: top(i), left: 12, right: "auto" }} />
      ))}
      {/* group output: inside pipes arrive just inside the right edge, outside pipes leave from the edge */}
      {!data.collapsed && data.outputs.map((p, i) => (
        <Handle key={`i${p.id}`} id={`gout:${p.id}:inner`} type="target" position={Position.Left}
          className="h h-in h-inner" style={{ top: top(i), right: 12, left: "auto" }} />
      ))}
      {data.outputs.map((p, i) => (
        <Handle key={`o${p.id}`} id={`gout:${p.id}`} type="source" position={Position.Right}
          className="h h-out h-group" style={{ top: top(i) }} />
      ))}
    </div>
  );
}

export default memo(GroupNodeView);
