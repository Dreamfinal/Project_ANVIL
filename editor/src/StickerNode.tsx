import type { NodeProps } from "@xyflow/react";
import { memo } from "react";
import { stickerInfo, stickerSize } from "./model";
import type { StickerMark, StickerNode as StickerNodeType } from "./types";

/** 🏷 how a sticker looks, on the canvas and on the sticker shelf: a round badge (✓ ✕ numbers) or a word badge
 *  (Good / Normal / Bad) in the sticker's colour (none = the mark's own) */
export function StickerFace({ mark, color, selected, mini }: { mark: StickerMark; color?: string; selected?: boolean; mini?: boolean }) {
  const info = stickerInfo(mark), size = mini ? { w: 22, h: 22 } : stickerSize(mark);
  return (
    <div className={`sticker${info.text.length > 1 ? " sticker-word" : ""}${selected ? " selected" : ""}${mini ? " sticker-mini" : ""}`}
      style={{ width: size.w, height: size.h, background: color ?? info.color }}>
      {info.text}
    </div>
  );
}

/** a sticker on the canvas (owner 27 Nov 2026: "มันไม่มีฟังค์ชั่นอะไร แค่ใช้เป็นเหมือนสติ๊กเกอร์ แปะไว้ในผังเฉยๆ"):
 *  no ports, so no pipe can reach it; it is dragged, selected and deleted like a box */
function StickerNodeView({ data, selected }: NodeProps<StickerNodeType>) {
  return <StickerFace mark={data.mark} color={data.color} selected={selected} />;
}

export default memo(StickerNodeView);
