import { useState } from "react";
import type { ProjectGroup, ProjectRow } from "./api";
import { partLabel, sections } from "./projects/groups";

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
};

/** Which groups this viewer has opened or closed: kept in this browser only (one person closing a group does not
 *  close it for the others). A group not said yet is open when it has the project open now. */
const OPEN_KEY = "anvil.left.groups.open";
function readOpen(): Record<string, boolean> {
  try { const v = JSON.parse(localStorage.getItem(OPEN_KEY) || "{}"); return v && typeof v === "object" ? v : {}; } catch { return {}; }
}

/** The left tab's project list (phase 7 10F, owner 10 Nov 2026: "แทปซ้าย มันควรมีโปรเจคให้เลือก ทีมสามารถกดเปลี่ยน
 *  โปรเจคได้ … คนนึงทำโปรเจค A อีกคนทำโปรเจค B"): who has each one open, whether it is running, where it sends.
 *  In the owner's groups, each opens and closes with a click on its name (phase 7 item 164). */
export default function ProjectsTab({ rows, groups, error, current, onOpen, onMore, moreLabel, onArrange }: Props) {
  const [open, setOpenState] = useState<Record<string, boolean>>(readOpen);
  const toggle = (name: string, now: boolean) => {
    const next = { ...open, [name]: !now };
    setOpenState(next);
    try { localStorage.setItem(OPEN_KEY, JSON.stringify(next)); } catch { /* private window */ }
  };
  const row = (p: ProjectRow, label: string, inGroup: boolean, section: string | null) => {
    const here = p.name === current;
    return (
      <button key={p.name} className={`proj-row${here ? " here" : ""}${p.missing ? " missing" : ""}${inGroup ? " in-group" : ""}`}
        onClick={() => { if (!here) onOpen(p.name); }} disabled={p.missing}
        title={(here ? "โปรเจกต์ที่เปิดอยู่" : p.missing ? "หาโฟลเดอร์ไม่เจอ" : `เปิด ${p.name} (ผังที่เปิดอยู่จะถูกปิดก่อน)`) + (label !== p.name ? `\nชื่อเต็ม: ${p.name}` : "")}>
        <span className="proj-row-name">
          {p.running ? <i className="proj-dot run" title="มีรอบรันกำลังทำงาน" /> : <i className="proj-dot" />}
          <span>{label}</span>
        </span>
        {p.people.length > 0 && (
          <span className="proj-row-people">
            {p.people.map((x) => <span key={x.name + x.color} className="proj-person" style={{ borderColor: x.color, color: x.color }}
              title={`${x.name} เปิดอยู่`}>{x.name}</span>)}
          </span>
        )}
        {p.sends.length > 0 && <span className="proj-row-sends" title="ส่งของไปโปรเจกต์นี้">→ {p.sends.map((s) => (section && groupOf(s) === section ? partLabel(s, section) : s)).join(", ")}</span>}
        {p.made_by && <span className="proj-row-sends" title="สมาชิกทีมสร้างโรงงานนี้จากเว็บทีม">สร้างโดย {p.made_by}</span>}
      </button>
    );
  };
  const groupOf = (name: string) => groups.find((g) => g.projects.includes(name))?.name ?? "";
  const parts = rows && groups.length ? sections(rows, groups) : null;
  return (
    <div className="proj-tab">
      {error && <div className="form-error small">{error}</div>}
      {!rows && !error && <div className="muted small">กำลังโหลด…</div>}
      {rows?.length === 0 && <div className="muted small">ยังไม่มีโปรเจกต์</div>}
      {!parts && rows?.map((p) => row(p, p.name, false, null))}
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
            {isOpen && <div className="proj-group-rows">{s.rows.map((p) => row(p, s.grouped ? partLabel(p.name, s.name) : p.name, true, s.grouped ? s.name : null))}</div>}
          </div>
        );
      })}
      {onArrange && rows && rows.length > 0 && <button className="link small proj-more" onClick={onArrange}>🗂 จัดกลุ่มโปรเจกต์…</button>}
      <button className="link small proj-more" onClick={onMore}>{moreLabel}</button>
    </div>
  );
}
