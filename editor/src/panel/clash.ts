import type { ClashRule, ClashSide, Control } from "../types";
import { valueText } from "./model";

/** Phase 7 item 204: clash rules on the panel. The server decides which rules hold (panel.check_clashes /
 *  Builder.build "clashes"); this file only names things for the screen and lists what a rule can be made of. */

/** controls with fixed values: the only ones a rule can name (same as the server's panel.CLASH_TYPES) */
export const CLASH_TYPES = ["switch", "steps", "select", "multi"] as const;
export const canClash = (c: Control) => (CLASH_TYPES as readonly string[]).includes(c.type);

/** every value of a control a rule can pick, with its label on the screen */
export function clashChoices(c: Control): { value: string | boolean; label: string }[] {
  if (c.type === "switch") return [{ value: true, label: "เปิด" }, { value: false, label: "ปิด" }];
  return (c.options ?? []).map((o) => ({ value: o.label, label: o.label }));
}

/** "เมื่อข้อมูลขาด = หยุดรอ" (the values of one side, as the owner reads them) */
export function sideText(c: Control | undefined, s: ClashSide): string {
  if (!c) return `ปุ่ม ${s.control} (ไม่มีแล้ว)`;
  const v = s.values.map((x) => (c.type === "switch" ? (x === true ? "เปิด" : "ปิด") : String(x)));
  return `${c.name} = ${v.join(" หรือ ")}`;
}

/** what to set this side to so the rule no longer holds: the control's other values */
export function fixText(c: Control | undefined, s: ClashSide): string {
  if (!c) return "";
  if (c.type === "multi") return `เอา ${s.values.join(", ")} ออก`;
  const rest = clashChoices(c).filter((x) => !s.values.some((v) => v === x.value));
  if (c.type === "switch") return rest.length ? `${rest[0].value ? "เปิด" : "ปิด"}สวิตช์นี้` : "";
  return rest.length ? `เลือก ${rest.map((x) => `“${x.label}”`).join(" หรือ ")}` : "";
}

/** the current value of a side's control, for the clash note on its card */
export const nowText = (c: Control, v: unknown) => valueText(c, v);

/** rules that name a control (to drop them when the control is deleted) */
export const rulesOf = (rules: ClashRule[] | undefined, id: string) =>
  (rules ?? []).filter((r) => r.a.control === id || r.b.control === id);

export function newRuleId(rules: ClashRule[] | undefined): string {
  const have = new Set((rules ?? []).map((r) => r.id));
  for (let n = (rules?.length ?? 0) + 1; ; n++) if (!have.has(`k${n}`)) return `k${n}`;
}
