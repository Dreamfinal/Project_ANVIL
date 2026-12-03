import type { ProjectGroup, ProjectRow } from "./api";
import { partLabel, sections, useGroupsOpen } from "./projects/groups";

type Props = {
  rows: ProjectRow[] | null;
  /** 🗂 the owner's groups (phase 7 item 164); [] = none, the list is flat as before */
  groups: ProjectGroup[];
  error: string;
  current: string | null;
  /** another project: the flow open now is cleared from the screen first (only one flow is kept at a time) */
  onOpen: (name: string) => void;
  /** the full projects page (new project, open a folder …) / the team web's home */
  onMore: () => void;
  moreLabel: string;
  /** 🗂 จัดกลุ่ม… (the owner only; the team sees the groups, it does not arrange them) */
  onArrange?: () => void;
  /** ⏸ / ▶ the project open now (phase 7 item 251); none = this page may not switch it */
  onPower?: (name: string, on: boolean) => void;
};

/** The left tab's project list (phase 7 10F, owner 10 Nov 2026: "แทปซ้าย มันควรมีโปรเจคให้เลือก ทีมสามารถกดเปลี่ยน
 *  โปรเจคได้ … คนนึงทำโปรเจค A อีกคนทำโปรเจค B"): who has each one open, whether it is running (owner 29 Nov 2026: the "→ sends to" and
 *  "สร้างโดย" lines were dropped from the rows, they were of no use there).
 *  In the owner's groups, each opens and closes with a click on its name (phase 7 item 164). */
export default function ProjectsTab({ rows, groups, error, current, onOpen, onMore, moreLabel, onArrange, onPower }: Props) {
  // a group not opened or closed yet is open when it has the project open now
  const [open, toggle] = useGroupsOpen("anvil.left.groups.open");
  const row = (p: ProjectRow, label: string, inGroup: boolean) => {
    const here = p.name === current;
    const row = (
      <button key={p.name} className={`proj-row${here ? " here" : ""}${p.missing ? " missing" : ""}${inGroup ? " in-group" : ""}${p.off ? " off" : ""}`}
        onClick={() => { if (!here) onOpen(p.name); }} disabled={p.missing}
        title={(here ? "โปรเจกต์ที่เปิดอยู่" : p.missing ? "หาโฟลเดอร์ไม่เจอ" : `เปิด ${p.name} (ผังที่เปิดอยู่จะถูกปิดก่อน)`) + (label !== p.name ? `\nชื่อเต็ม: ${p.name}` : "")}>
        <span className="proj-row-name">
          {p.running ? <i className="proj-dot run" title="มีรอบรันกำลังทำงาน" /> : <i className="proj-dot" />}
          <span>{label}</span>
          {p.off && <span className="proj-off" title="ปิดโรงงานอยู่: รันไม่ได้ เครื่องไม่หยิบงาน Server ไม่เข้าไปตรวจ จนกว่าจะเปิด">⏸ ปิดอยู่</span>}
        </span>
        {p.people.length > 0 && (
          <span className="proj-row-people">
            {p.people.map((x) => <span key={x.name + x.color} className="proj-person" style={{ borderColor: x.color, color: x.color }}
              title={`${x.name} เปิดอยู่`}>{x.name}</span>)}
          </span>
        )}
      </button>
    );
    // ⏸ / ▶ under the project open now (phase 7 item 251, owner 2 Dec 2026: "บางโรงงานไม่ได้ใช้เลย แค่เก็บไว้ดูเฉยๆ")
    if (!here || !onPower || p.missing) return row;
    return (
      <div key={p.name} className="proj-row-with-power">
        {row}
        <button className="link small proj-power" onClick={() => onPower(p.name, !!p.off)}
          title={p.off ? "เปิดโรงงานให้รันได้อีก" : "ปิดโรงงานที่ไม่ได้ใช้: รันไม่ได้ เครื่องไม่หยิบงาน Server ไม่เข้าไปตรวจ (งานที่รอเครื่องรออยู่ เปิดแล้วทำต่อ · ปิดไม่ได้ตอนมีเครื่องกำลังทำงานอยู่)"}>
          {p.off ? "▶ เปิดโรงงาน" : "⏸ ปิดโรงงาน"}
        </button>
      </div>
    );
  };
  const parts = rows && groups.length ? sections(rows, groups) : null;
  return (
    <div className="proj-tab">
      {error && <div className="form-error small">{error}</div>}
      {!rows && !error && <div className="muted small">กำลังโหลด…</div>}
      {rows?.length === 0 && <div className="muted small">ยังไม่มีโปรเจกต์</div>}
      {!parts && rows?.map((p) => row(p, p.name, false))}
      {parts?.map((s) => {
        const isOpen = open[s.name] ?? (!s.grouped || s.rows.some((p) => p.name === current));
        const people = [...new Map(s.rows.flatMap((p) => p.people).map((x) => [x.name + x.color, x])).values()];
        const running = s.rows.filter((p) => p.running).length;
        return (
          <div key={(s.grouped ? "g:" : "n:") + s.name} className={`proj-group${isOpen ? " open" : ""}${s.grouped ? "" : " none"}`}>
            <button className="proj-group-head" onClick={() => toggle(s.name, isOpen)} aria-expanded={isOpen}
              title={isOpen ? "กดเพื่อย่อ" : "กดเพื่อขยาย"}>
              <span className="proj-row-name">
                <span className="proj-caret">{isOpen ? "▾" : "▸"}</span>
                <span>{s.name}</span>
                <span className="proj-count">{s.rows.length}</span>
                {running > 0 && <i className="proj-dot run" title={`กำลังรัน ${running} โปรเจกต์`} />}
              </span>
              {!isOpen && people.length > 0 && (
                <span className="proj-row-people">
                  {people.map((x) => <span key={x.name + x.color} className="proj-person" style={{ borderColor: x.color, color: x.color }}
                    title={`${x.name} เปิดอยู่ในกลุ่มนี้`}>{x.name}</span>)}
                </span>
              )}
            </button>
            {isOpen && <div className="proj-group-rows">{s.rows.map((p) => row(p, s.grouped ? partLabel(p.name, s.name) : p.name, true))}</div>}
          </div>
        );
      })}
      {onArrange && rows && rows.length > 0 && <button className="link small proj-more" onClick={onArrange}>🗂 จัดกลุ่มโปรเจกต์…</button>}
      <button className="link small proj-more" onClick={onMore}>{moreLabel}</button>
    </div>
  );
}
