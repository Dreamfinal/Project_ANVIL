import type { Control, ControlType, PanelDoc, ValuesDoc } from "../types";

export const TYPE_LABEL: Record<ControlType, string> = {
  switch: "สวิตช์ ปิด/เปิด", steps: "ระดับเป็นขั้น", number: "ตัวเลข", chance: "สุ่ม ติด/ไม่ติด",
  weighted: "สุ่มตามสัดส่วน", select: "เลือก 1 แบบ", multi: "เลือกได้หลายอย่าง", text: "ช่องพิมพ์",
};
export const TYPES = Object.keys(TYPE_LABEL) as ControlType[];
export const DEFAULT_GROUP = "ทั่วไป";
/** phase 7 10B: the group every Agent has, the same controls everywhere (server: panelstore.MAIN_GROUP) */
export const MAIN_GROUP = "Main";
export const VALUE_MARK = "{ค่า}";

export const emptyPanel = (): PanelDoc => ({ schema: "anvil-panel/1", controls: [] });

/** Controls sorted by the box's group order (same rule as the server's panel.order_groups): listed groups first,
 *  top = most important; the rest in the order they first appear; the order inside a group is kept. */
export function orderGroups(controls: Control[], order?: string[]): Control[] {
  if (!order?.length) return controls;
  const rank = new Map(order.map((g, k) => [g, k]));
  const first = new Map<string, number>();
  for (const c of controls) { const g = c.group || DEFAULT_GROUP; if (!first.has(g)) first.set(g, first.size); }
  const key = (c: Control) => { const g = c.group || DEFAULT_GROUP; return rank.has(g) ? [rank.get(g)!, 0] : [rank.size, first.get(g)!]; };
  return controls.map((c, i) => ({ c, i, k: key(c) }))
    .sort((a, b) => a.k[0] - b.k[0] || a.k[1] - b.k[1] || a.i - b.i).map((x) => x.c);
}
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

/** chance and weighted controls are rolled again by the Worker on every job */
export const isRandom = (c: Control) => c.type === "chance" || c.type === "weighted";

/** each option's share of a weighted control, in whole percent */
export function shares(c: Control, w: Record<string, number>): [string, number][] {
  const opts = c.options ?? [];
  const sum = opts.reduce((a, o) => a + Math.max(0, w[o.label] ?? 0), 0);
  return opts.map((o) => [o.label, sum ? Math.round((Math.max(0, w[o.label] ?? 0) / sum) * 100) : 0]);
}

/** a short readable form of a value, for the side panel */
export function valueText(c: Control, v: unknown): string {
  switch (c.type) {
    case "switch": return v === true ? "เปิด" : "ปิด";
    case "multi": { const a = (v as string[] | undefined) ?? []; return a.length ? a.join(", ") : "(ไม่เลือก)"; }
    case "number": return `${v ?? ""}${c.unit ? ` ${c.unit}` : ""}`;
    case "chance": return `โอกาสติด ${v ?? 0}%`;
    case "weighted": return shares(c, (v ?? {}) as Record<string, number>).map(([k, p]) => `${k} ${p}%`).join(" / ");
    case "text": return String(v ?? "").trim() ? String(v) : "(ว่าง)";
    default: return String(v ?? "");
  }
}

/** what the Agent gets for this value, in one line ("" = nothing is added) */
export function sayOf(c: Control, v: unknown): string {
  const opts = c.options ?? [];
  switch (c.type) {
    case "switch": return ((v === true ? c.on?.text : c.off?.text) ?? "").trim();
    case "steps": case "select": return (opts.find((o) => o.label === v)?.text ?? "").trim();
    case "number": return (c.text ?? "").replace(VALUE_MARK, String(v ?? "")).trim();
    case "text": return String(v ?? "").trim() ? (c.text || VALUE_MARK).replace(VALUE_MARK, String(v)).trim() : c.place?.replace != null ? "(คงข้อความเดิมของต้นฉบับ)" : "";
    case "multi": { const on = new Set((v as string[] | undefined) ?? []); return opts.filter((o) => on.has(o.label) && o.text.trim()).map((o) => o.text.trim()).join(" · "); }
    case "chance": return `🎲 ติด ${v ?? 0}%:${c.hit?.text?.trim() || "(ไม่ใส่อะไร)"} · ไม่ติด: ${c.miss?.text?.trim() || "(ไม่ใส่อะไร)"}`;
    case "weighted": return "🎲 " + shares(c, (v ?? {}) as Record<string, number>).map(([k, p]) => `${k} ${p}%`).join(" / ");
    default: return "";
  }
}

/** the example of the value in use (same rule as the server's panel.control_example) */
export function exampleOf(c: Control, v: unknown): string {
  const opts = c.options ?? [];
  switch (c.type) {
    case "switch": return ((v === true ? c.on?.example : c.off?.example) ?? "").trim();
    case "steps": case "select": return (opts.find((o) => o.label === v)?.example ?? "").trim();
    case "number": {
      const ex = (c.examples ?? []).filter((e) => e.text?.trim());
      if (!ex.length) return "";
      const n = Number(v);
      return ex.reduce((a, b) => (Math.abs(b.at - n) < Math.abs(a.at - n) ? b : a)).text.trim();
    }
    case "multi": { const on = new Set((v as string[] | undefined) ?? []); return opts.filter((o) => on.has(o.label) && o.example?.trim()).map((o) => o.example!.trim()).join("\n"); }
    case "text": return String(v ?? "").trim() ? (c.example ?? "").trim() : "";
    default: return "";
  }
}

/** One example per value, for the side panel (owner's design 8 Nov 2026: see what each value does before
 *  choosing). value = what clicking it sets (undefined: random controls are rolled, not set);
 *  now(v) = this is the example the Agent gets with value v. */
export type ExampleChoice = { key: string; label: string; example: string; value?: unknown; now: (v: unknown) => boolean };
export function exampleChoices(c: Control): ExampleChoice[] {
  const opts = c.options ?? [];
  const out: ExampleChoice[] = [];
  const add = (x: ExampleChoice) => { if (x.example.trim()) out.push(x); };
  switch (c.type) {
    case "switch":
      add({ key: "on", label: "เปิด", example: c.on?.example ?? "", value: true, now: (v) => v === true });
      add({ key: "off", label: "ปิด", example: c.off?.example ?? "", value: false, now: (v) => v !== true });
      break;
    case "steps": case "select":
      opts.forEach((o) => add({ key: o.label, label: o.label, example: o.example ?? "", value: o.label, now: (v) => v === o.label }));
      break;
    case "multi":
      opts.forEach((o) => add({ key: o.label, label: o.label, example: o.example ?? "", now: (v) => ((v as string[] | undefined) ?? []).includes(o.label) }));
      break;
    case "weighted":
      opts.forEach((o) => add({ key: o.label, label: `${o.label} (สุ่มได้)`, example: o.example ?? "", now: () => false }));
      break;
    case "chance":
      add({ key: "hit", label: "ตอนติด", example: c.hit?.example ?? "", now: () => false });
      add({ key: "miss", label: "ตอนไม่ติด", example: c.miss?.example ?? "", now: () => false });
      break;
    case "number": {
      const ex = [...(c.examples ?? [])].filter((e) => e.text?.trim()).sort((a, b) => a.at - b.at);
      const nearest = (v: unknown) => ex.reduce((a, b) => (Math.abs(b.at - Number(v)) < Math.abs(a.at - Number(v)) ? b : a));
      ex.forEach((e) => add({ key: String(e.at), label: `${e.at}${c.unit ? ` ${c.unit}` : ""}`, example: e.text, value: e.at, now: (v) => nearest(v) === e }));
      break;
    }
    case "text":
      add({ key: "text", label: "เมื่อพิมพ์ใส่", example: c.example ?? "", now: (v) => !!String(v ?? "").trim() });
      break;
  }
  return out;
}
export const hasExamples = (c: Control) => exampleChoices(c).length > 0;

/** where the control puts its text in AGENTS.md */
export function whereOf(c: Control): string {
  if (c.place?.replace != null) return `แทนข้อความ "${c.place.replace}"`;
  if (c.place?.under != null) return `ใต้หัวข้อ "${c.place.under}"`;
  return "ท้ายไฟล์ (หัวข้อ ค่าที่ตั้งจากแผงควบคุม)";
}

/** one roll of the random controls, like the Worker does on every job (for "ทอยลองดู") */
export function rollOnce(c: Control, v: unknown): string {
  if (c.type === "chance") return Math.random() * 100 < Number(v ?? 0) ? "ติด" : "ไม่ติด";
  const w = (v ?? {}) as Record<string, number>;
  const opts = (c.options ?? []).filter((o) => (w[o.label] ?? 0) > 0);
  let x = Math.random() * opts.reduce((a, o) => a + w[o.label], 0);
  for (const o of opts) { x -= w[o.label]; if (x < 0) return o.label; }
  return opts[opts.length - 1]?.label ?? "-";
}
