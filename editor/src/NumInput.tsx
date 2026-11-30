import { useState } from "react";

/** A number box that can be cleared while typing (owner 28 Nov 2026: "ฉันไม่สามารถกด ลบ 1 ได้ มันบังคับ ทำให้ต้องลากเม้าท์
 *  คลุมเลข1 แล้วใส่เลข 5"). Every number box that keeps a number uses this one, never a plain <input type="number"> whose
 *  onChange clamps the text: deleting the last digit would turn the box back into the lowest number at once
 *  (a box that keeps its text as it is, like ControlEditor's, or one where empty means "no limit", may stay plain).
 *  While typing, the text is the box's own; onChange gets only a number within min–max. On leaving the box, a number
 *  out of range is pulled into it, and an empty or broken box shows the last good number again (nothing is guessed). */
type Props = Omit<React.InputHTMLAttributes<HTMLInputElement>, "type" | "value" | "onChange" | "min" | "max"> & {
  value: number;
  onChange: (n: number) => void;
  min?: number;
  max?: number;
  /** allow 1.5 (default: whole numbers only) */
  float?: boolean;
};

export function NumInput({ value, onChange, min = -Infinity, max = Infinity, float, onBlur, ...rest }: Props) {
  const [text, setText] = useState<string | null>(null); // null = show `value`
  const read = (t: string) => {
    if (t.trim() === "") return NaN;
    const n = Number(t);
    return float ? n : Number.isInteger(n) ? n : NaN;
  };
  return (
    <input {...rest} type="number" min={Number.isFinite(min) ? min : undefined} max={Number.isFinite(max) ? max : undefined}
      value={text ?? String(value)}
      onChange={(e) => {
        setText(e.target.value);
        const n = read(e.target.value);
        if (Number.isFinite(n) && n >= min && n <= max && n !== value) onChange(n);
      }}
      onBlur={(e) => {
        if (text !== null) {
          const n = read(text);
          if (Number.isFinite(n)) {
            const c = Math.min(max, Math.max(min, n));
            if (c !== value) onChange(c);
          }
          setText(null);
        }
        onBlur?.(e);
      }} />
  );
}
