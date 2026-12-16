import { useState } from "react";
import type { Issue } from "./types";

/** what a row of many issues of one kind says (phase 7 item 120); any other kind: its first message and how many more */
const KIND_TITLE: Record<string, string> = {
  GATE_UNUSED: "เกตหรือกล่องเก็บของที่ยังไม่มีท่อเข้า",
  STORE_MANUAL: "กล่องเก็บของที่ใช้เก็บสำเนาด้วยมือ (ตั้งใจไม่มีท่อเข้า)",
  FORM_EXAMPLES: "กล่อง AI คิดอย่างเดียว (ตอบเป็นแบบฟอร์ม) ที่มีไฟล์ตัวอย่าง PDF ที่ไม่มีข้อความอ่านออก (ส่งให้ AI ไม่ได้)",
  EXAMPLES_CUT: "กล่อง Agent ที่ไฟล์ตัวอย่างรวมเกิน 40 KB (AI อาจอ่านไม่ครบ ยิ่งเกินมากยิ่งเห็นน้อยลง)",
  LOOP: "วงวนที่มีเพดานรอบแล้ว",
  LOOP_NO_LIMIT: "วงวนที่ยังไม่มีเพดานรอบ",
  DEAD_END: "ทางที่ไปไม่ถึงไหน",
  PORT_UNUSED: "พอร์ตที่ยังไม่ได้ต่อ",
  GROUP_EMPTY: "กรุ๊ปที่ยังไม่มีกล่องข้างใน",
  PROMPT_EMPTY: "กล่อง AI ที่ยังไม่มีคำสั่งงาน",
  NOTHING_ATTACHED: "กล่องที่ยังไม่ได้แปะอะไร",
  AND_OUT_LOOSE: "เกต AND ที่ขาออกยังไม่ได้ต่อท่อ",
};
const LEVEL: Record<Issue["level"], string> = { error: "ผิด", warning: "เตือน", info: "ข้อมูล" };

/** The flow check's list (owner via Codex 17 Nov 2026: "รวมคำเตือนชนิดเดียวกันเป็นแถวเดียวแล้วกดดูรายกล่องได้"): issues
 *  of one kind and level are one row with how many; it opens to each one, which takes you to its box as before. */
export default function IssueList({ issues, focusOn }: { issues: Issue[]; focusOn: (node: string | null, edge: string | null) => void }) {
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const groups: { key: string; items: Issue[] }[] = [];
  const at = new Map<string, number>();
  for (const i of issues) {
    const key = `${i.level}:${i.code}`;
    if (!at.has(key)) { at.set(key, groups.length); groups.push({ key, items: [] }); }
    groups[at.get(key)!].items.push(i);
  }
  return <>
    {groups.map(({ key, items }) => {
      const first = items[0];
      if (items.length === 1) {
        return (
          <button key={key} className={`issue lv-${first.level}`} onClick={() => focusOn(first.node, first.edge)}>
            <span className="lv">{LEVEL[first.level]}</span> {first.message}
          </button>
        );
      }
      const on = !!open[key];
      const title = KIND_TITLE[first.code] ?? `${first.message} · และอีก ${items.length - 1} จุดแบบเดียวกัน`;
      return (
        <div key={key} className={`issue-group${on ? " open" : ""}`}>
          <button className={`issue lv-${first.level}`} aria-expanded={on} onClick={() => setOpen((o) => ({ ...o, [key]: !on }))}>
            <span className="lv">{LEVEL[first.level]}</span> <span className="issue-caret">{on ? "▾" : "▸"}</span>{" "}
            {title} <b>{items.length.toLocaleString()} จุด</b>
            <span className="muted small"> · {on ? "กดเพื่อย่อ" : "กดดูรายกล่อง"}</span>
          </button>
          {on && items.map((i, k) => (
            <button key={k} className={`issue issue-sub lv-${i.level}`} onClick={() => focusOn(i.node, i.edge)}>
              {i.message}
            </button>
          ))}
        </div>
      );
    })}
  </>;
}
