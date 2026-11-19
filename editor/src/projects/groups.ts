import { NO_GROUP, type ProjectGroup } from "../api";

/** 🗂 the project list in groups (phase 7 item 164, owner 19 Nov 2026: "โรงงานA -part1 xxx -part2 yyy … ถ้าคลิกที่
 *  โรงงาน A มันจะ ขยาย/ย่อ part ได้"). The groups are the owner's, saved on the Server; nothing here puts a
 *  project in a group by itself. suggestGroup only proposes, in the arranging page, before the owner saves. */

/** A project's name under its group: the group's name in front is left out ("เขียนข่าว_1 - Part1 เฝ้า" under
 *  "เขียนข่าว_1" → "Part1 เฝ้า"). Only on screen: the project keeps its name. */
export function partLabel(name: string, group: string): string {
  if (!group || !name.startsWith(group)) return name;
  const rest = name.slice(group.length).replace(/^[\s\-–—_:·]+/, "");
  return rest || name;
}

/** The group a name looks like it belongs to: what comes before " - " ("เขียนข่าว_1 - Part2 หาข่าว"), or before
 *  "Part n" ("บทความทั่วไป Part 1"). null = the name says nothing. */
export function suggestGroup(name: string): string | null {
  const dash = /^(.+?)\s+[-–—]\s+\S/.exec(name);
  if (dash) return dash[1].trim();
  const part = /^(.+?)[\s_\-–—:]+part\s*\d/i.exec(name);
  return part ? part[1].trim() : null;
}

/** Natural order: "Part2" before "Part10" */
export const byName = (a: string, b: string) => a.localeCompare(b, "th", { numeric: true, sensitivity: "base" });

/** What the list shows: each group with the rows it has (in the owner's order), then the rows in no group. A group
 *  with no row here is left out (the team sees only what is opened to it). */
export function sections<R extends { name: string }>(rows: R[], groups: ProjectGroup[]): { name: string; grouped: boolean; rows: R[] }[] {
  const by = new Map(rows.map((r) => [r.name, r]));
  const placed = new Set<string>();
  const out: { name: string; grouped: boolean; rows: R[] }[] = [];
  for (const g of groups) {
    const got = g.projects.flatMap((n) => { const r = by.get(n); if (!r || placed.has(n)) return []; placed.add(n); return [r]; });
    if (got.length) out.push({ name: g.name, grouped: true, rows: got });
  }
  const rest = rows.filter((r) => !placed.has(r.name));
  if (rest.length) out.push({ name: NO_GROUP, grouped: false, rows: rest });
  return out;
}
