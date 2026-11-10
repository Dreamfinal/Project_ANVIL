import type { ProjectRow } from "./api";

type Props = {
  rows: ProjectRow[] | null;
  error: string;
  current: string | null;
  /** another project: the flow open now is cleared from the screen first (only one flow is kept at a time) */
  onOpen: (name: string) => void;
  /** the full projects page (new project, open a folder …) / the team web's home */
  onMore: () => void;
  moreLabel: string;
};

/** The left tab's project list (phase 7 10F, owner 10 Nov 2026: "แทปซ้าย มันควรมีโปรเจคให้เลือก ทีมสามารถกดเปลี่ยน
 *  โปรเจคได้ … คนนึงทำโปรเจค A อีกคนทำโปรเจค B"): who has each one open, whether it is running, where it sends. */
export default function ProjectsTab({ rows, error, current, onOpen, onMore, moreLabel }: Props) {
  return (
    <div className="proj-tab">
      {error && <div className="form-error small">{error}</div>}
      {!rows && !error && <div className="muted small">กำลังโหลด…</div>}
      {rows?.length === 0 && <div className="muted small">ยังไม่มีโปรเจกต์</div>}
      {rows?.map((p) => {
        const here = p.name === current;
        return (
          <button key={p.name} className={`proj-row${here ? " here" : ""}${p.missing ? " missing" : ""}`}
            onClick={() => { if (!here) onOpen(p.name); }} disabled={p.missing}
            title={here ? "โปรเจกต์ที่เปิดอยู่" : p.missing ? "หาโฟลเดอร์ไม่เจอ" : `เปิด ${p.name} (ผังที่เปิดอยู่จะถูกปิดก่อน)`}>
            <span className="proj-row-name">
              {p.running ? <i className="proj-dot run" title="มีรอบรันกำลังทำงาน" /> : <i className="proj-dot" />}
              <span>{p.name}</span>
            </span>
            {p.people.length > 0 && (
              <span className="proj-row-people">
                {p.people.map((x) => <span key={x.name + x.color} className="proj-person" style={{ borderColor: x.color, color: x.color }}
                  title={`${x.name} เปิดอยู่`}>{x.name}</span>)}
              </span>
            )}
            {p.sends.length > 0 && <span className="proj-row-sends" title="ส่งของไปโปรเจกต์นี้">→ {p.sends.join(", ")}</span>}
            {p.made_by && <span className="proj-row-sends" title="สมาชิกทีมสร้างโรงงานนี้จากเว็บทีม">สร้างโดย {p.made_by}</span>}
          </button>
        );
      })}
      <button className="link small proj-more" onClick={onMore}>{moreLabel}</button>
    </div>
  );
}
