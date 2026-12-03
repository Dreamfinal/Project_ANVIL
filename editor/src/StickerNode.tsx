import { NodeResizer, type NodeProps } from "@xyflow/react";
import { memo, useEffect, useRef, useState } from "react";
import { useEditor } from "./context";
import { NOTE_TEXT_MAX, isNote, stickerInfo, stickerLimits, stickerSize } from "./model";
import type { StickerMark, StickerNode as StickerNodeType } from "./types";

/** a post-it drawn small: on the shelf, its drag ghost and the right panel */
export const NOTE_SMALL = { w: 66, h: 46 };

/** dark letters on a light colour, white on a dark one (a post-it may take any colour, and แก้อยู่! is a light yellow) */
function inkOn(bg: string): string {
  const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(bg);
  if (!m) return "#2b2a26";
  const [r, g, b] = m.slice(1).map((h) => parseInt(h, 16) / 255);
  return 0.299 * r + 0.587 * g + 0.114 * b > 0.6 ? "#2b2a26" : "#fff";
}

/** 🏷 how a sticker looks, on the canvas and on the sticker shelf: a round badge (✓ ✕ numbers) or a word badge
 *  (Good / Normal / Bad) in the sticker's colour (none = the mark's own), its letters growing with it, or a 📝 post-it
 *  sheet with what is written on it */
export function StickerFace({ mark, color, selected, mini, size, text, empty }: { mark: StickerMark; color?: string; selected?: boolean;
  mini?: boolean; size?: { w: number; h: number }; text?: string; /** shown faint on a post-it with nothing written */ empty?: string }) {
  const info = stickerInfo(mark), bg = color ?? info.color;
  if (isNote(mark)) {
    const s = mini ? { w: 22, h: 22 } : size ?? stickerSize(mark);
    return (
      <div className={`sticker-note${selected ? " selected" : ""}${mini ? " sticker-mini" : ""}`}
        style={{ width: s.w, height: s.h, background: bg, color: inkOn(bg) }}>
        {!mini && (text ? <div className="sticker-note-text">{text}</div> : empty ? <div className="sticker-note-text sticker-note-empty">{empty}</div> : null)}
      </div>
    );
  }
  const word = info.text.length > 1;
  const s = mini ? { w: 22, h: 22 } : size ?? stickerSize(mark);
  return (
    <div className={`sticker${word ? " sticker-word" : ""}${selected ? " selected" : ""}${mini ? " sticker-mini" : ""}`}
      style={{ width: s.w, height: s.h, background: bg, color: inkOn(bg),
        ...(mini ? {} : { fontSize: Math.round(s.h * (word ? 0.44 : 0.5)), borderWidth: Math.max(1.5, Math.round(s.h / 20)) }) }}>
      {info.text}
    </div>
  );
}

/** 📝 writing on a post-it right on the canvas (owner 29 Nov 2026: "แปะแล้ว พิมพ์ข้อความเข้าไปในโพสอิทได้"): a
 *  double-click opens it, the text is kept when the box is left (a click elsewhere, Esc, Ctrl+Enter), one change
 *  for ↶ instead of one per letter */
function NoteEditor({ id, text, size, color, onDone }:
  { id: string; text: string; size: { w: number; h: number }; color: string; onDone: () => void }) {
  const save = useEditor((s) => s.setStickerText);
  const [draft, setDraft] = useState(text);
  const ref = useRef<HTMLTextAreaElement>(null);
  useEffect(() => { const t = ref.current; if (t) { t.focus(); t.setSelectionRange(t.value.length, t.value.length); } }, []);
  const finish = () => { if (draft !== text) save?.(id, draft); onDone(); };
  return (
    <div className="sticker-note selected" style={{ width: size.w, height: size.h, background: color, color: inkOn(color) }}>
      <textarea ref={ref} className="sticker-note-edit nodrag nowheel nopan" value={draft} maxLength={NOTE_TEXT_MAX}
        aria-label="ข้อความบนโพสอิท" placeholder="เขียนอะไรก็ได้"
        onChange={(e) => setDraft(e.target.value)} onBlur={finish}
        onKeyDown={(e) => { e.stopPropagation(); if (e.key === "Escape" || (e.key === "Enter" && (e.ctrlKey || e.metaKey))) ref.current?.blur(); }} />
    </div>
  );
}

/** a sticker on the canvas (owner 27 Nov 2026: "มันไม่มีฟังค์ชั่นอะไร แค่ใช้เป็นเหมือนสติ๊กเกอร์ แปะไว้ในผังเฉยๆ"):
 *  no ports, so no pipe can reach it; it is dragged, selected and deleted like a box. Picked, its corners resize it
 *  (owner 28 Nov 2026: "มันต้องขยาย หดได้"): a badge keeps its shape, a post-it is any size; what it was given is kept
 *  in the flow (model.toFlow sticker.size / width) */
function StickerNodeView({ id, data, selected, width, height }: NodeProps<StickerNodeType>) {
  const canWrite = useEditor((s) => !!s.setStickerText);
  const [writing, setWriting] = useState(false);
  const note = isNote(data.mark), usual = stickerSize(data.mark), lim = stickerLimits(data.mark), ratio = usual.w / usual.h;
  const size = width && height ? { w: width, h: height } : usual;
  const color = data.color ?? stickerInfo(data.mark).color;
  return (
    <>
      <NodeResizer isVisible={!!selected && !writing} keepAspectRatio={!note} minHeight={lim.min} maxHeight={lim.max}
        minWidth={note ? lim.min : Math.round(lim.min * ratio)} maxWidth={note ? lim.max : Math.round(lim.max * ratio)}
        lineClassName="resize-line" handleClassName="resize-handle" />
      {note && writing
        ? <NoteEditor id={id} text={data.text ?? ""} size={size} color={color} onDone={() => setWriting(false)} />
        : <div onDoubleClick={note && canWrite ? (e) => { e.stopPropagation(); setWriting(true); } : undefined}>
            <StickerFace mark={data.mark} color={data.color} selected={selected} size={size} text={data.text}
              empty={canWrite ? "ดับเบิลคลิกเพื่อเขียน" : undefined} />
          </div>}
    </>
  );
}

export default memo(StickerNodeView);
