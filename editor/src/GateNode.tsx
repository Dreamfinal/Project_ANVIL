import { Handle, Position, type NodeProps } from "@xyflow/react";
import { memo } from "react";
import { sitting, type CabinetInfo } from "./api";
import { alike, useEditor } from "./context";
import PresenceMark from "./PresenceMark";
import { GATE_HEAD, GATE_INFO, GATE_W, ROW, daysText, gateKey, memoryKeyText, portRows } from "./model";
import type { GateData, GateNode as GateNodeType } from "./types";
import NodeDetail from "./NodeDetail";

/** Logic-gate style symbols, drawn with the current text colour. */
export function GateSymbol({ kind, size = 34 }: { kind: string; size?: number }) {
  const p = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinejoin: "round" as const, strokeLinecap: "round" as const };
  const body: Record<string, JSX.Element> = {
    or: <path {...p} d="M5 4 Q20 4 31 15 Q20 26 5 26 Q12 15 5 4 Z" />,
    and: <path {...p} d="M5 4 H18 A11 11 0 0 1 18 26 H5 Z" />,
    and_all: <><path {...p} d="M5 4 H18 A11 11 0 0 1 18 26 H5 Z" /><text x="15" y="19" fontSize="10" textAnchor="middle" fill="currentColor">∀</text></>,
    xor: <><path {...p} d="M8 4 Q22 4 32 15 Q22 26 8 26 Q15 15 8 4 Z" /><path {...p} d="M3 4 Q10 15 3 26" /></>,
    timeout: <><circle {...p} cx="17" cy="15" r="11" /><path {...p} d="M17 8 V15 L22 18" /><path {...p} d="M3 3 L31 27" /></>,
    not: <><path {...p} d="M4 4 L24 15 L4 26 Z" /><circle {...p} cx="28" cy="15" r="3.5" /></>,
    delay: <><path {...p} d="M9 3 H25 M9 27 H25 M11 3 C11 11 23 11 23 15 C23 19 11 19 11 27 M23 3 C23 11 11 11 11 15 C11 19 23 19 23 27" /></>,
    buffer: <><rect {...p} x="7" y="3" width="20" height="24" rx="3" /><path {...p} d="M7 19 H27 M7 14 H27" opacity="0.6" /></>,
    filter: <path {...p} d="M4 5 H30 L20 16 V25 L14 27 V16 Z" />,
    // ⑂ one way in, forking into three (phase 7 item 242)
    switch: <><path {...p} d="M3 15 H13 M13 15 L30 5 M13 15 H30 M13 15 L30 25" /><circle {...p} cx="13" cy="15" r="2.5" /></>,
    valve: <><path {...p} d="M4 8 L17 15 L4 22 Z M30 8 L17 15 L30 22 Z" /><path {...p} d="M17 15 V5 M12 5 H22" /></>,
    clock: <><circle {...p} cx="17" cy="15" r="11" /><path {...p} d="M17 8 V15 L23 15" /></>,
    // a little factory (roof with a chimney) with an arrow leaving it / coming into it
    send: <><path {...p} d="M3 26 V14 L9 10 V14 L15 10 V26 Z M5 10 V5 H8 V8" /><path {...p} d="M18 18 H31 M26 13 L31 18 L26 23" /></>,
    receive: <><path {...p} d="M19 26 V14 L25 10 V14 L31 10 V26 Z M21 10 V5 H24 V8" /><path {...p} d="M2 18 H15 M10 13 L15 18 L10 23" /></>,
    // a database: a cylinder (owner 10 Nov 2026: "รูป database (รูปทรงกลมกระบอก)")
    memory: <><ellipse {...p} cx="17" cy="7" rx="11" ry="4" /><path {...p} d="M6 7 V23 A11 4 0 0 0 28 23 V7" />
      <path {...p} d="M6 15 A11 4 0 0 0 28 15" opacity="0.6" /></>,
    // 🎫 a ticket with its stub torn along the dots (phase 7 item 191)
    claim: <><path {...p} d="M3 7 H31 V12 A3 3 0 0 0 31 18 V23 H3 V18 A3 3 0 0 0 3 12 Z" />
      <path {...p} d="M22 8 V22" strokeDasharray="2 2" opacity="0.6" /></>,
    // 📥 an open box with something going into it (phase 7 item 49)
    store: <><path {...p} d="M4 13 H30 V27 H4 Z M4 13 L8 8 H26 L30 13" /><path {...p} d="M17 2 V11 M13 7 L17 11 L21 7" />
      <path {...p} d="M12 19 H22" opacity="0.6" /></>,
    // 🗂 three drawers with an arrow leaving the top one (phase 7 item 256): the top of the queue goes out first
    cabinet: <><rect {...p} x="3" y="2" width="20" height="26" rx="2" /><path {...p} d="M3 11 H23 M3 19 H23" />
      <path {...p} d="M10 7 H16 M10 15 H16 M10 23 H16" opacity="0.6" /><path {...p} d="M25 7 H32 M29 4 L32 7 L29 10" /></>,
    // 🗄 a filing cabinet, two drawers (phase 7 item 163): copies kept aside, no pipe
    backup: <><rect {...p} x="7" y="2" width="20" height="26" rx="2" /><path {...p} d="M7 15 H27" />
      <path {...p} d="M14 8 H20 M14 21 H20" /></>,
    // 📝 a sheet with lines (the team's prompt) · a sheet with an arrow coming in (an answer pasted back), item 250
    paste_prompt: <><path {...p} d="M8 2 H22 L28 8 V28 H8 Z M22 2 V8 H28" /><path {...p} d="M12 14 H24 M12 19 H24 M12 24 H20" opacity="0.7" /></>,
    paste_answer: <><path {...p} d="M12 2 H24 L30 8 V28 H12 Z M24 2 V8 H30" /><path {...p} d="M2 17 H19 M15 13 L19 17 L15 21" /></>,
  };
  return <svg width={size} height={size * 0.88} viewBox="0 0 34 30" aria-hidden="true">{body[kind] ?? body.or}</svg>;
}

function summary(d: GateData): string {
  const c = d.config;
  switch (d.gtype) {
    case "buffer": return `ครบ ${c.size ?? "?"} ชิ้น${c.scope === "flow" ? " · ข้ามรอบ" : ""}`;
    case "timeout": return `รอ ${Math.round((c.seconds ?? 0) / 60)} นาที`;
    case "filter": return c.op === "exists" ? `มีค่า ${c.field}`
      : c.op === "newer" ? `${c.field} อายุไม่เกิน ${c.value ?? "?"} วัน`
      : c.op === "older" ? `${c.field} เก่ากว่า ${c.value ?? "?"} วัน`
      : `${c.field} ${c.op === "contains" ? "มีคำ" : c.op} ${c.value ?? ""}`;
    case "switch": return `ดูป้าย "${c.field ?? "?"}" · ${d.outputs.filter((o) => o.id !== "other").length} ทาง`;
    case "clock": return c.every_minutes
      ? `ทุก ${c.every_minutes} นาที${c.days?.length && c.days.length < 7 ? ` · ${daysText(c.days)}` : ""}`
      : `${daysText(c.days)} ${c.daily}`;
    case "and": return c.mode === "all" ? "ครบทุกชิ้น" : "ขาละ 1 ชิ้น";
    case "delay": return `หน่วง ${Math.max(1, Math.round((c.seconds ?? 60) / 60))} นาที`;
    case "not": return "ยังไม่เปิดใช้";
    case "send": return c.factory ? `→ 🏭 ${c.factory}` : "ยังไม่ได้เลือกโรงงาน";
    case "receive": return [c.format ? `.${c.format}` : "", c.autostart ? "เริ่มรันเองเมื่อมีของเข้า" : ""].filter(Boolean).join(" · ") || "รอของจากโรงงานอื่น / นำเข้าไฟล์";
    case "memory": return c.bucket?.trim()
      ? `🛢 ${c.bucket.trim()} · ${(c.keys ?? []).map(memoryKeyText).join(" / ") || "?"}${c.record === false ? " · เช็กอย่างเดียว" : ""}`
      : "ยังไม่ได้เลือกถัง";
    case "claim": return c.bucket?.trim() && c.list?.trim()
      ? `🎫 ${c.bucket.trim()} · หยิบ ${c.take ?? 1} ตัวจาก ${c.list.trim()}${c.key?.trim() ? ` ตาม ${c.key.trim()}` : ""}`
      : "ยังไม่ได้เลือกถังหรือรายการ";
    case "store": return c.mode === "cabinet"
      ? `ส่งตาม Note · ให้ปลายทางรอไว้ไม่เกิน ${c.room ?? "?"} · เก็บ ${c.keep_days ?? "?"} วัน${c.note ? "" : " · ยังไม่ได้เลือก Note"}`
      : "เก็บไว้ข้ามรอบ · ไม่ไหลเอง";
    case "backup": return "เก็บสำเนา · ไม่ต้องต่อท่อ";
    case "paste": {
      if (c.mode !== "prompt") return "รอคนวางคำตอบจาก ChatGPT";
      const t = (c.text ?? "").trim();
      const first = t.split("\n").find((l) => l.trim())?.replace(/^#+\s*/, "").trim() ?? "";
      return t ? `${first.slice(0, 40)}${first.length > 40 ? "…" : ""} · ${t.length.toLocaleString()} ตัวอักษร` : "ยังไม่ได้แปะโจทย์";
    }
    default: return "";
  }
}

function GateNodeView({ id, data, selected }: NodeProps<GateNodeType>) {
  const kind = gateKey(data);
  const info = GATE_INFO[kind];
  // only this gate's part of the live run: other gates and boxes changing do not draw this one again (phase 7 item 97)
  const live = useEditor((s) => s.live?.gates?.[id], alike);
  const isValve = data.gtype === "valve";
  const isStore = data.gtype === "store";
  const isCabinet = isStore && data.config.mode === "cabinet"; // 🗂 ตู้เอกสาร (item 256): sends by itself
  const hasSwitch = isValve || isStore; // a 📥 กล่องเก็บของ has its own valve on the way out
  const valveOpen = useEditor((s) => (hasSwitch ? s.valveOpen(id) : true));
  const ctx = { setValve: useEditor((s) => s.setValve), openFactory: useEditor((s) => s.openFactory) };
  const inbox = useEditor((s) => s.inboxWaiting?.[id] ?? 0);
  const shut = isStore && !valveOpen ? "🔒 " : "";
  // long names: inputs and outputs on rows of their own instead of side by side (model.portRows)
  const pr = portRows(data.inputs, data.outputs, GATE_W, shut);
  const rows = pr.rows;
  // light: shown while a run is watched; a valve always shows whether it is open
  const light = live ? live.light : isValve ? (valveOpen ? "green" : "red") : null;
  const waiting = data.gtype === "receive" ? inbox : 0;
  const target = data.gtype === "send" ? data.config.factory : undefined;
  // 📥 the colour the owner picked for this box (owner 11 Nov 2026: "กล่องของดีเป็นสีฟ้า กล่องของเสียเป็นสีแดง")
  const tint = (isStore || data.gtype === "backup") && /^#[0-9a-fA-F]{6}$/.test(data.config.color ?? "") ? data.config.color : undefined;
  return (
    <div className={`gate gate-${data.gtype}${tint ? " gate-tinted" : ""}${selected ? " selected" : ""}`}
      style={tint ? { width: GATE_W, ["--gc" as string]: tint } : { width: GATE_W }}
      // a gate with its own 💬 รายละเอียด shows that card instead of the browser's tip about the gate's kind (not both at once)
      title={data.detail?.trim() ? undefined : target ? `${info?.hint}\nดับเบิลคลิกเพื่อเปิดโรงงาน ${target}` : info?.hint}
      onDoubleClick={target && ctx.openFactory ? (e) => { e.stopPropagation(); ctx.openFactory!(target); } : undefined}>
      {waiting > 0 && <span className="inbox-badge" title="ของที่โรงงานอื่นส่งมาตอนโรงงานนี้ไม่ได้รัน · ตอนกดรันเลือกได้ว่าจะเอาไหม">📥 {waiting.toLocaleString()} ชิ้นรออยู่</span>}
      {light && <span className={`lamp ${light}`} title={live?.detail || (light === "green" ? "ทำงาน / เงื่อนไขครบ" : "รอ / เงื่อนไขยังไม่ครบ")} />}
      <PresenceMark id={id} />
      <div className="gate-head" style={{ height: GATE_HEAD }}>
        <span className="gate-sym"><GateSymbol kind={kind} /></span>
        <div className="gate-text">
          <div className="gate-title" title={data.label}>{data.label}</div>
          <div className="gate-sub">{live?.detail || summary(data)}</div>
        </div>
      </div>
      {isValve && (
        <button className={`valve-btn nodrag ${valveOpen ? "on" : "off"}`} onClick={(e) => { e.stopPropagation(); ctx.setValve(id, !valveOpen); }}>
          {valveOpen ? "เปิดอยู่ · กดเพื่อปิด" : "ปิดอยู่ · กดเพื่อเปิด"}
        </button>
      )}
      {isStore && !isCabinet && (
        <button className={`valve-btn nodrag ${valveOpen ? "on" : "off"}`} onClick={(e) => { e.stopPropagation(); ctx.setValve(id, !valveOpen); }}
          title={valveOpen ? "ช่องออกเปิดอยู่ · กด ▶ ปล่อยออก เพื่อส่งของออกไปใช้ · กดเพื่อปิดช่องออก"
            : "ช่องออกปิดอยู่ · ยังไม่เอาของไปใช้ ของเก็บไว้ในกล่อง · กดเพื่อเปิด"}>
          {valveOpen ? "🔓 ช่องออกเปิด · กดปิด" : "🔒 ช่องออกปิด · กดเปิด"}
        </button>
      )}
      {isCabinet && (
        <button className={`valve-btn nodrag ${valveOpen ? "on" : "off"}`} onClick={(e) => { e.stopPropagation(); ctx.setValve(id, !valveOpen); }}
          title={valveOpen ? "ตู้กำลังส่งเอง ตามลำดับใน Note เมื่อโรงงานปลายทางว่าง · กดเพื่อหยุดส่ง (ของยังอยู่ในตู้)"
            : "ตู้หยุดส่งอยู่ ของรออยู่ในตู้ ไม่ถูกทิ้ง · กดเพื่อให้ตู้เริ่มส่งเอง"}>
          {valveOpen ? "🔓 ส่งเองอยู่ · กดหยุด" : "🔒 หยุดส่งอยู่ · กดเริ่มส่ง"}
        </button>
      )}
      <div className="ports" style={{ height: rows * ROW }}>
        {data.inputs.map((p, i) => <div key={p.id} className={`port-label in${pr.inWide(i) ? " wide" : ""}`} style={{ top: pr.inRow(i) * ROW }}
          title={p.name}><span className="port-name">{p.name}</span></div>)}
        {data.outputs.map((p, i) => <div key={p.id} className={`port-label out${pr.outWide(i) ? " wide" : ""}`} style={{ top: pr.outRow(i) * ROW }}
          title={p.name}><span className="port-name">{shut}{p.name}</span></div>)}
      </div>
      {data.inputs.map((p, i) => (
        <Handle key={p.id} id={`in:${p.id}`} type="target" position={Position.Left} className="h h-in"
          style={{ top: GATE_HEAD + (hasSwitch ? 30 : 0) + pr.inRow(i) * ROW + ROW / 2 }} />
      ))}
      {data.outputs.map((p, i) => (
        <Handle key={p.id} id={`out:${p.id}`} type="source" position={Position.Right} className={`h h-out${isStore && !valveOpen ? " h-shut" : ""}`}
          style={{ top: GATE_HEAD + (hasSwitch ? 30 : 0) + pr.outRow(i) * ROW + ROW / 2 }} />
      ))}
      <GateStock id={id} store={isStore} backup={data.gtype === "backup"} open={valveOpen} gtype={data.gtype} cabinet={isCabinet} />
      <NodeDetail text={data.detail} place="below" />
    </div>
  );
}

/** What sits at a gate over every run (phase 7 item 49, owner 11 Nov 2026: "ข้อมูลจะไหลไปทีวาว แล้วเป็นยังต่อ … แล้วจะกดดู
 *  output ได้ไหม"): a gate at the end keeps what came out of the flow; 📦 opens it (read, delete). A 📥 กล่องเก็บของ
 *  with a pipe out of it also has "▶ ปล่อยออก". */
function GateStock({ id, store, backup, open, gtype, cabinet }: { id: string; store: boolean; backup: boolean; open: boolean; gtype: string;
  cabinet: boolean }) {
  const st = useEditor((s) => s.stock?.[id], alike);
  const openStock = useEditor((s) => s.openStock);
  const openWaiting = useEditor((s) => s.openWaiting);
  const releaseStore = useEditor((s) => s.releaseStore);
  const runGate = useEditor((s) => s.runGate);
  const openClaimList = useEditor((s) => s.openClaimList);
  const bakBox = useEditor((s) => s.bakBox);
  const n = sitting(st); // one per piece, however many pipes it waits on (phase 7 item 185)
  // a gate that chooses the way (🛢 ถังจำ / IF, phase 7 item 114): what waits for it to look counts here once, not at
  // the boxes of both ways ("▶" on a box behind it takes it through)
  const check = st?.check ?? 0;
  if (!n && !store && !backup && !check && !st?.list) return null;
  const out = st?.release ?? 0;
  const checkText = gtype === "memory" ? "รอตรวจทะเบียน" : gtype === "claim" ? "รอจองคิว" : gtype === "switch" ? "รอแยกทาง" : "รอคัดกรอง";
  return (
    <div className="box-stock gate-stock nodrag" onDoubleClick={(e) => e.stopPropagation()}>
      {check > 0 && (
        <button className="stock-chip" onClick={(e) => { e.stopPropagation(); openWaiting?.(id); }}
          title="ของที่รอประตูนี้ตรวจ ยังไม่รู้ว่าจะไปทางไหน จึงนับที่นี่จุดเดียว · กดดูได้ ไม่รัน · กด ▶ ที่กล่องหลังประตูนี้ (หรือรันกรุ๊ป) เพื่อให้ตรวจแล้วไปต่อ">
          🔎 {checkText} {check.toLocaleString()} ชิ้น</button>
      )}
      {/* 📋 a 🎫 จองคิว gate that keeps its list (phase 7 item 262): what it has, ▶ hands it out one per job */}
      {st?.list && <button className="stock-chip" onClick={(e) => { e.stopPropagation(); openClaimList?.(id); }}
        title={`รายชื่อที่เกตนี้เก็บไว้ ${st.list.n.toLocaleString()} ตัว · ยังไม่มีใครหยิบ ${st.list.free.toLocaleString()} ตัว`
        + (st.list.at ? ` · อัปเดต ${new Date(st.list.at).toLocaleString("th-TH")}` : "") + " · กดเพื่อดูรายชื่อ (และล้างรายชื่อ) · กด ▶ แจกงาน เพื่อเริ่มรันที่เกตนี้ งานละ 1 ตัว"}>
        📋 ว่าง {st.list.free.toLocaleString()} / {st.list.n.toLocaleString()}</button>}
      {st?.list && st.list.free > 0 && runGate && (
        <button className="stock-run" onClick={(e) => { e.stopPropagation(); runGate(id); }}
          title="เปิดหน้าต่างรัน เริ่มที่เกตนี้: แจกตัวที่ยังว่างจากรายชื่อ งานละ 1 ตัว ตั้งกี่ session ก็ได้ ไม่หยิบซ้ำกัน">▶ แจกงาน</button>
      )}
      {/* phase 7 item 245: what waits here goes on from this gate, until the group it is in ends (App.runGate) */}
      {(check > 0 || (n > 0 && !store && !backup)) && runGate && (
        <button className="stock-run" onClick={(e) => { e.stopPropagation(); runGate(id); }}
          title="เปิดหน้าต่างรัน เริ่มที่ประตูนี้: งานที่คาอยู่ที่นี่ไปต่อตามทางของประตู จนสุดกรุ๊ปที่ประตูนี้อยู่">▶ รันต่อ</button>
      )}
      {n > 0 ? (
        <button className="stock-chip" onClick={(e) => { e.stopPropagation(); openStock?.(id); }}
          title={backup ? "สำเนาที่แบ็กอัปไว้ · กดเพื่อดู อ่านไฟล์ คืนที่เดิม หรือลบ" : "ของที่เก็บอยู่ที่นี่ (รวมทุกรอบ) · กดเพื่อดู อ่านไฟล์ หรือลบ"}>
          {backup ? "🗄 เก็บไว้" : cabinet ? "🗂 ในตู้" : store ? "📦 เก็บไว้" : "📦 คา"} {n.toLocaleString()} ชิ้น</button>
      ) : !check && !st?.list && <span className="muted">ยังว่าง</span>}
      {cabinet && st?.cabinet && <CabinetLine c={st.cabinet} />}
      {store && !cabinet && out > 0 && open && (releaseStore
        ? <button className="stock-run" onClick={(e) => { e.stopPropagation(); releaseStore(id); }}
            title="ส่งของที่เก็บไว้ทั้งหมดออกทางท่อ 'ปล่อยออก' ไหลต่อไปจนสุดผัง (ไม่ผ่านวาล์วที่ปิดอยู่)">▶ ปล่อยออก</button>
        : <span className="stock-wait" title="กดปล่อยได้เมื่อไม่มีรอบที่ดูอยู่กำลังรัน">⏳</span>)}
      {/* a 🗄 กล่อง Backup is the copy itself: no BAK of its own */}
      {n > 0 && !backup && <><span className="grow" />
      {bakBox && <button className="stock-bak" onClick={(e) => { e.stopPropagation(); bakBox(id); }}
        title="แบ็กอัปงานที่คาอยู่ที่นี่: วางกล่อง Backup ชื่อเดียวกับกล่องนี้ไว้ข้างๆ แล้วก๊อปปี้งานเข้าไปให้ (มีชื่อนี้แล้ว = ชื่อเดิมต่อด้วย (2)) · ของเดิมยังอยู่ที่นี่ · ไม่รัน ไม่ใช้ AI">BAK</button>}</>}
    </div>
  );
}

/** 🗂 ตู้เอกสาร (phase 7 item 256): what waits by topic, in the queue's order, and what went to the other factory not
 *  started there yet ("รอเริ่ม 3/10": it sends more when that is below 10) */
function CabinetLine({ c }: { c: CabinetInfo }) {
  const parts = [...c.counts.filter((t) => t.n > 0).map((t) => `${t.name} ${t.n.toLocaleString()}`),
    ...(c.other ? [`ไม่ตรงเรื่องไหน ${c.other.toLocaleString()}`] : []), ...(c.unread ? [`ยังไม่ได้อ่าน ${c.unread.toLocaleString()}`] : [])];
  const problem = c.no_note ? c.problems[0] : c.problems.length ? `Note อ่านไม่ออก ${c.problems.length} บรรทัด` : "";
  return (
    <div className="cabinet-line" title={[...c.counts.map((t, i) => `${i + 1}. ${t.name}: ${t.n} ชิ้น`), `ไม่ตรงเรื่องไหน: ${c.other} ชิ้น`,
      ...c.problems].join("\n")}>
      {parts.length > 0 && <span>{parts.join(" · ")}</span>}
      {c.pending != null && <span className="muted"> · {c.target ? `${c.target} ` : ""}รอเริ่ม {c.pending}/{c.room}</span>}
      {problem && <div className="warn-text">⚠ {problem}</div>}
    </div>
  );
}

export default memo(GateNodeView);
