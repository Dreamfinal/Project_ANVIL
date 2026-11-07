import type { Control, ControlType, PanelDoc, ValuesDoc } from "../types";

export const TYPE_LABEL: Record<ControlType, string> = {
  switch: "สวิตช์ ปิด/เปิด", steps: "ปุ่มหมุนเป็นขั้น", number: "ปุ่มหมุนตัวเลข", chance: "สุ่ม ติด/ไม่ติด",
  weighted: "สุ่มเลือกตามน้ำหนัก", select: "เลือก 1 แบบ", multi: "เลือกได้หลายอย่าง", text: "ช่องพิมพ์",
};
export const TYPES = Object.keys(TYPE_LABEL) as ControlType[];
export const DEFAULT_GROUP = "ทั่วไป";
export const VALUE_MARK = "{ค่า}";

export const emptyPanel = (): PanelDoc => ({ schema: "anvil-panel/1", controls: [] });
export const emptyValues = (): ValuesDoc => ({ schema: "anvil-panel-values/1", values: {}, presets: [], preset: null });

/** the value a control has when nobody changed it (same rule as the server's panel.default_value) */
export function defaultValue(c: Control): unknown {
  if (c.type === "weighted") {
    return (c.default as Record<string, number> | undefined) ?? Object.fromEntries((c.options ?? []).map((o) => [o.label, o.weight ?? 1]));
  }
  return c.default;
}

export function valueOf(c: Control, values: Record<string, unknown>): unknown {
  return c.id in values ? values[c.id] : defaultValue(c);
}

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);
/** a control whose value is not its default gets a light on the panel */
export const isChanged = (c: Control, values: Record<string, unknown>) => c.id in values && !same(values[c.id], defaultValue(c));

export function newId(): string {
  return `c${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
}

export const knownType = (t: string): t is ControlType => (TYPES as string[]).includes(t);
