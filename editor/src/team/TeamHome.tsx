import { fingerprint, fromBase64, makeBundle, type Bundle } from "../share/bundle";
import { bringIn } from "../share/state";
import type { Flow } from "../types";
import { loadMember, teamFlow, type Membership, type TeamPackage } from "./member";
import { remember, withWork } from "./open";
import * as store from "./store";
import TeamJoin from "./TeamJoin";

/** a flow's own fingerprint (positions left out): to tell whether it changed */
export const flowKey = (flow: Flow) => fingerprint({ flow, agents: [] });

/** keep a flow from the owner's machine in this browser: its files and Agents, and the flow itself */
async function keep(b: Bundle): Promise<string> {
  const flow = await bringIn(b, await store.listAgents(), { readPdfs: false, keep: store.putAgent });
  const base = { fingerprint: b.fingerprint, made_at: b.made_at, flow: b.flow, agents: b.agents };
  const t = new Date().toISOString();
  const old = await store.getProject(b.project);
  await store.putProject({ name: b.project, flow: { ...flow, name: b.project }, base,
    from: { by: b.made_by.name, side: b.made_by.side, made_at: b.made_at, live: true },
    created_at: old?.created_at ?? t, saved_at: t, sent_at: null, sent_key: await flowKey({ ...flow, name: b.project }) });
  return b.project;
}

/** a flow the owner opened to the team, straight from their machine (phase 7 item 3). Files and Agents' work this
 *  browser already held were not sent again (phase 7 item 87): they are taken from here */
async function openPackage(p: TeamPackage, m: Membership | null): Promise<{ name: string; missing: number }> {
  let agents = await withWork(p.agents);
  if (!agents && m) { p = await teamFlow(m, p.project, false); agents = await withWork(p.agents); } // gone from here meanwhile
  if (!agents) throw new Error("Agent บางตัวของผังนี้ไม่อยู่ในเบราว์เซอร์นี้แล้ว ลองเปิดใหม่อีกครั้ง");
  const { bundle, missing } = await makeBundle({ flow: p.flow, agents },
    { project: p.project, by: { name: "หัวหน้า", side: "boss" }, base: null },
    async (sha) => (p.blobs[sha] ? fromBase64(p.blobs[sha]) : null));
  const lacking = [];
  for (const sha of missing) if (!(await store.hasBlob(sha))) lacking.push(sha); // held here: not sent, not missing
  const name = await keep(bundle);
  await remember(p.agents);
  return { name, missing: lacking.length + p.missing.length };
}

/** open a flow the owner opened to the team, by name (the left tab's project list, phase 7 10F) */
export async function openTeamFlow(name: string): Promise<{ name: string; missing: number }> {
  const m = loadMember();
  if (!m) throw new Error("ยังไม่ได้เข้าทีม");
  return openPackage(await teamFlow(m, name), m);
}

/** the first page of the team web: ① เข้าทีม ② เครื่องรับงาน ③ ผังของทีม (owner 10 Nov 2026: no files any more,
 *  the team works on the owner's flows through the web) */
export default function TeamHome({ current, onOpen, onClose, say }: {
  current: string | null; onOpen: (name: string) => void; onClose: (() => void) | null; say: (m: string) => void;
}) {
  const fromBoss = async (p: TeamPackage): Promise<boolean> => {
    const { name, missing } = await openPackage(p, loadMember());
    say(`เปิด "${name}" แล้ว${missing ? ` · ไฟล์แนบหาย ${missing} ไฟล์ (ที่เครื่องหัวหน้าหาไม่เจอ)` : ""}`);
    onOpen(name);
    return true;
  };
  return (
    <div className="modal-back">
      <div className="modal proj-home team-home" onClick={(e) => e.stopPropagation()}>
        <div className="proj-head">
          <h3>ANVIL <span className="team-sub">ทีม</span></h3>
          {onClose && <button className="link" onClick={onClose} title="กลับไปที่ผังที่เปิดอยู่">✕</button>}
        </div>
        <TeamJoin say={say} onOpenFlow={fromBoss} current={current} />
      </div>
    </div>
  );
}
