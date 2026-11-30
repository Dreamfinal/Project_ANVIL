/** 🛢 ถังจำ, the memory gate (phase 7 item 43; owner 10 Nov 2026: "อยากเพิ่มเกตตัวนึง คือรูป database (รูปทรงกลมกระบอก)
 *  … เชคข่าวซ้ำ เชคหัวข้อข่าวซ้ำ"): its settings, the bucket's contents, and how to use it with its limits
 *  ("ถ้ามีข้อจำกัดก็ต้องเขียนบอกด้วยนะ" · "ถ้านายแนบภาพ และวิธีใช้ไปด้วยในแอพของเรา จะดีมากๆ"). Server: anvil/memory.py */
import { useCallback, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { ALL, api, type MemoryBucket, type MemoryEntry, type Pick } from "./api";
import { NumInput } from "./NumInput";
import { TEAM } from "./team/mode";
import type { GateConfig, MemoryKey } from "./types";

const MAX_KEYS = 5;
const FROM_WORDS: Record<MemoryKey["from"], string> = { value: "ค่าที่แนบมา", first_line: "บรรทัดแรกของไฟล์", file: "ทั้งไฟล์" };

export function Modal({ onClose, wide, children }: { onClose: () => void; wide?: boolean; children: React.ReactNode }) {
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [onClose]);
  return createPortal(
    <div className="modal-back" onClick={onClose}>
      <div className={`modal mem-modal${wide ? " wide" : ""}`} onClick={(e) => e.stopPropagation()}>
        <button className="icon-btn mem-close" onClick={onClose} aria-label="ปิด">✕</button>
        {children}
      </div>
    </div>, document.body);
}

/** the buckets there are, for a gate that writes into one (🛢 ถังจำ, 🎫 จองคิว) */
export function useBuckets() {
  const [list, setList] = useState<MemoryBucket[] | null>(null);
  const [err, setErr] = useState("");
  const load = useCallback(() => {
    api.buckets().then((r) => { setList(r.buckets); setErr(""); }).catch((e) => setErr((e as Error).message));
  }, []);
  useEffect(load, [load]);
  return { list, err, load };
}

/** "ใช้ถัง": pick a bucket or make a new one · shared by 🛢 ถังจำ and 🎫 จองคิว (the same buckets) */
export function BucketField({ c, cfg, buckets, example }: {
  c: GateConfig; cfg: (p: Partial<GateConfig>) => void; buckets: ReturnType<typeof useBuckets>; example: string;
}) {
  const { list, err, load } = buckets;
  const bucket = c.bucket?.trim() ?? "";
  const known = list?.find((b) => b.name === bucket);
  const newBucket = async () => {
    const n = window.prompt(`ชื่อถังใหม่ (เช่น ${example})\nเกตอื่นหรือโรงงานอื่นที่เลือกถังชื่อเดียวกัน จะใช้ความจำร่วมกัน`);
    if (!n?.trim()) return;
    if (!TEAM) {
      try { await api.createBucket(n.trim()); } catch (e) { window.alert(`สร้างถังไม่ได้: ${(e as Error).message}`); return; }
      load();
    }
    cfg({ bucket: n.trim() });
  };
  return (
    <div className="field"><label>ใช้ถัง</label>
      {list == null && !err ? <div className="muted small">กำลังโหลดรายชื่อถัง…</div> : err ? (
        <input value={c.bucket ?? ""} placeholder={`ชื่อถัง เช่น ${example}`} onChange={(e) => cfg({ bucket: e.target.value })} />
      ) : (
        <div className="mem-bucket-row">
          <select value={bucket} onChange={(e) => cfg({ bucket: e.target.value })}>
            <option value="">— เลือกถัง —</option>
            {bucket && !known && <option value={bucket}>{bucket} (ยังว่าง)</option>}
            {(list ?? []).map((b) => <option key={b.name} value={b.name}>{b.name} · {b.count.toLocaleString()} รายการ</option>)}
          </select>
          <button onClick={newBucket}>+ ถังใหม่</button>
        </div>
      )}
      <div className="muted small">ถังชื่อเดียวกัน = ความจำเดียวกัน ใช้ร่วมกันได้หลายเกตและหลายโรงงาน</div>
    </div>
  );
}

/** which of the two to pick (owner 25 Nov 2026: "อย่าลืมทำคำอธิบายให้แต่ละโหมดด้วยอะ ไม่งั้นคนใช้จะงง") · in both guides */
export function WhichGate() {
  return (<>
    <h4>เลือกกล่องไหนดี</h4>
    <table className="small mem-table"><tbody>
      <tr><td></td><td><b>🛢 ถังจำ (เช็กซ้ำ)</b></td><td><b>🎫 จองคิว</b></td></tr>
      <tr><td>ถามว่า</td><td>"ชิ้นนี้เคยผ่านมาแล้วไหม"</td><td>"ในรายการนี้ ตัวไหนยังไม่มีใครหยิบ"</td></tr>
      <tr><td>ของที่เข้า</td><td>ของ 1 ชิ้น</td><td>ชิ้นที่มีรายการให้เลือก (เรียงตามลำดับที่อยากได้)</td></tr>
      <tr><td>ขาออก</td><td>ใหม่ / ซ้ำ</td><td>ได้คิว (ตัวละชิ้น) / หมดคิว</td></tr>
      <tr><td>ใช้เมื่อ</td><td>กันของเดิมทำซ้ำ เช่น ข่าวที่เคยเขียนแล้ว อีเมลที่ตอบแล้ว</td>
        <td>หลายงานมาหยิบจากรายการเดียวกันพร้อมกัน และไม่อยากให้หยิบชนกัน เช่น แจกหัวข่าวให้หลาย session แจกลูกค้าให้พนักงานขาย แจกหัวข้อให้นักเขียน</td></tr>
    </tbody></table>
    <p className="small">ทั้งสองกล่องจดลงถังแบบเดียวกัน · ใช้ถังเดียวกันและชื่อค่าเดียวกันได้ เช่น จองคิวหยิบ url ไปแล้ว ถังจำที่ดู url ในถังนั้นจะเห็นว่า "ซ้ำ"</p>
  </>);
}

export function MemoryFields({ c, cfg }: { c: GateConfig; cfg: (p: Partial<GateConfig>) => void }) {
  const buckets = useBuckets();
  const [guide, setGuide] = useState(false);
  const [look, setLook] = useState(false);
  const keys = c.keys ?? [];
  const setKeys = (k: MemoryKey[]) => cfg({ keys: k });
  const bucket = c.bucket?.trim() ?? "";
  return (<>
    <div className="row-btns">
      <button className="primary" onClick={() => setGuide(true)}>📖 วิธีใช้</button>
      {!TEAM && bucket && <button onClick={() => setLook(true)}>🛢 เปิดดูในถัง</button>}
    </div>
    <div className="muted small">เช็กของทีละชิ้นว่าเคยเห็นไหม · อยากแจกของจากรายการให้หลายงานไม่ให้ชนกัน ใช้ 🎫 จองคิว</div>

    <BucketField c={c} cfg={cfg} buckets={buckets} example="ข่าวที่เคยทำแล้ว" />

    <div className="field">
      <div className="field-head"><span>ดูว่าซ้ำจาก ({keys.length}/{MAX_KEYS})</span>
        {keys.length < MAX_KEYS && <button className="link" onClick={() => setKeys([...keys, { from: "value", field: "title", match: "similar", percent: 85 }])}>+ เพิ่ม</button>}
      </div>
      {keys.length === 0 && <div className="muted small">ยังไม่ได้เลือก ต้องมีอย่างน้อย 1 อย่าง</div>}
      {keys.map((k, i) => {
        const put = (p: Partial<MemoryKey>) => setKeys(keys.map((x, j) => j === i ? { ...x, ...p } : x));
        return (
          <div key={i} className="mem-key">
            <select value={k.from} onChange={(e) => put({ from: e.target.value as MemoryKey["from"] })} title="เอาอะไรของชิ้นงานมาเทียบ">
              {(Object.keys(FROM_WORDS) as MemoryKey["from"][]).map((f) => <option key={f} value={f}>{FROM_WORDS[f]}</option>)}
            </select>
            {k.from === "value" && <input value={k.field ?? ""} placeholder="ชื่อค่า เช่น url" onChange={(e) => put({ field: e.target.value })}
              title="ชื่อค่าในไฟล์ .values.json หรือในไฟล์ .json ของชิ้นงาน เช่น url, title, หัวข้อ" />}
            <select value={k.match ?? "exact"} onChange={(e) => put({ match: e.target.value as "exact" | "similar", ...(e.target.value === "similar" && !k.percent ? { percent: 85 } : {}) })}>
              <option value="exact">ตรงกัน</option>
              <option value="similar">คล้ายกัน</option>
            </select>
            {k.match === "similar" && <span className="mem-pct"><NumInput min={50} max={100} value={k.percent ?? 85}
              onChange={(n) => put({ percent: n })} />%</span>}
            <button className="icon-btn" title="เอาออก" onClick={() => setKeys(keys.filter((_, j) => j !== i))}>✕</button>
          </div>
        );
      })}
      <div className="muted small">ซ้ำอย่างใดอย่างหนึ่ง = ซ้ำ · ลิงก์เทียบแบบไม่สน https:// www. และ utm_ · ตัวหนังสือไม่สนตัวพิมพ์เล็กใหญ่และช่องว่าง</div>
    </div>

    <div className="field"><label>นับเฉพาะที่จดไว้ภายในกี่วัน</label>
      <div className="mem-bucket-row">
        <NumInput min={0} value={c.within_days ?? 30} onChange={(n) => cfg({ within_days: n })} />
        <span className="small">{(c.within_days ?? 30) === 0 ? "ตลอด (ไม่มีวันหมดอายุ)" : "วันล่าสุด"}</span>
      </div>
      <div className="muted small">เก่ากว่านี้ถือว่าไม่เคยเห็น (0 = จำตลอด)</div>
    </div>

    <div className="field">
      <label className="small" style={{ display: "block" }}>
        <input type="checkbox" style={{ width: "auto" }} checked={c.record !== false} onChange={(e) => cfg({ record: e.target.checked })} /> ของใหม่ จดลงถังทันทีที่ผ่าน
      </label>
      <div className="muted small">{c.record === false
        ? "เช็กอย่างเดียว ไม่จด · ใช้ต้นสาย แล้ววางเกตถังเดียวกันที่จดไว้ท้ายสาย (จดเมื่องานสำเร็จจริง)"
        : "จดทันที · ถ้ากล่องหลังจากนี้พัง ของนั้นถูกนับว่าเคยเห็นแล้ว (ดู 📖 วิธีใช้ ข้อ 'จดตอนไหนดี')"}</div>
    </div>

    <div className="field"><label>แนบของเก่าที่ใกล้เคียงไปด้วยกี่ชิ้น</label>
      <NumInput min={0} max={10} value={c.near ?? 3} onChange={(n) => cfg({ near: n })} />
      <div className="muted small">ให้ Agent กล่องถัดไปอ่านใน <code>_data.json</code> แล้วตัดสินเองว่าเป็นเรื่องเดียวกันไหม (0 = ไม่แนบ)</div>
    </div>

    {guide && <MemoryGuide onClose={() => setGuide(false)} />}
    {look && bucket && <BucketView bucket={bucket} onClose={() => { setLook(false); buckets.load(); }} />}
  </>);
}

/** what is in a bucket: newest first, look one up, take some out, empty it */
export function BucketView({ bucket, onClose }: { bucket: string; onClose: () => void }) {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<MemoryEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [pick, setPick] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const load = useCallback(async (more = false) => {
    setBusy(true);
    try {
      const r = await api.bucketEntries(bucket, q, more ? rows.length : 0);
      setRows(more ? [...rows, ...r.entries] : r.entries); setTotal(r.total); setErr("");
      if (!more) setPick(new Set());
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  }, [bucket, q, rows]);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { const t = window.setTimeout(() => load(), 250); return () => window.clearTimeout(t); }, [bucket, q]);
  const del = async (what: Pick, ask: string) => {
    if (!window.confirm(ask)) return;
    try { await api.bucketDelete(bucket, what); await load(); } catch (e) { setErr((e as Error).message); }
  };
  const when = (s: string | null) => s ? new Date(s).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : "";
  return (
    <Modal onClose={onClose} wide>
      <h3>🛢 ถัง "{bucket}" · {total.toLocaleString()} รายการ</h3>
      <div className="muted small">สิ่งที่เกตถังจดไว้ ใหม่สุดอยู่บน · เอารายการออก = เกตจะลืมว่าเคยเห็น (ของนั้นมาอีกจะไปทาง "ใหม่")</div>
      <div className="mem-bucket-row" style={{ margin: "10px 0" }}>
        <input value={q} placeholder="ค้นหา (คำในลิงก์ หัวข้อ หรือชื่อโรงงาน)" onChange={(e) => setQ(e.target.value)} />
        <button className="danger" disabled={!pick.size} onClick={() => del({ ids: [...pick] }, `เอา ${pick.size} รายการที่เลือกออกจากถัง?`)}>เอาที่เลือกออก ({pick.size})</button>
        <button className="link danger" disabled={!total} onClick={() => del(ALL, `ล้างถัง "${bucket}" ทั้งหมด ${total.toLocaleString()} รายการ?\nเกตทุกตัวที่ใช้ถังนี้จะลืมทุกอย่าง ย้อนกลับไม่ได้`)}>ล้างถัง</button>
      </div>
      {err && <div className="error small">{err}</div>}
      <div className="mem-list">
        {rows.length === 0 && !busy && <div className="muted small">{q ? "ไม่พบ" : "ถังยังว่าง · จะมีของเมื่อรันผ่านเกตที่ติ๊ก 'จดลงถัง'"}</div>}
        {rows.map((r) => (
          <label key={r.id} className="mem-row">
            <input type="checkbox" checked={pick.has(r.id)} onChange={(e) => {
              const n = new Set(pick); if (e.target.checked) n.add(r.id); else n.delete(r.id); setPick(n);
            }} />
            <span className="mem-row-main">
              <span className="mem-row-label">{r.label || "(ไม่มีชื่อ)"}</span>
              <span className="muted small">{Object.entries(r.fields).filter(([, v]) => v !== r.label).map(([k, v]) => `${k.replace(/^value:/, "").replace("first_line", "บรรทัดแรก").replace("file", "ไฟล์")}: ${v}`).join(" · ")}</span>
            </span>
            <span className="muted small mem-row-when">{when(r.at)}<br />{r.flow}</span>
          </label>
        ))}
      </div>
      {rows.length < total && <button disabled={busy} onClick={() => load(true)}>โหลดเพิ่ม ({(total - rows.length).toLocaleString()} รายการ)</button>}
    </Modal>
  );
}

/** the picture of a flow with a memory gate (the same one the owner saw in the chat, 10 Nov 2026) */
function GuidePicture() {
  return (
    <svg viewBox="0 0 520 250" className="mem-pic" role="img" aria-label="ภาพตัวอย่าง: กล่องเก็บข่าว ส่งเข้าเกตถังจำ ออกได้สองทาง ใหม่ไปกล่องเขียนข่าว ซ้ำไปกล่องข่าวซ้ำ">
      <defs><marker id="mem-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#888780" /></marker></defs>
      <rect x="10" y="98" width="130" height="58" rx="8" className="mem-pic-box" />
      <text x="75" y="122" textAnchor="middle" className="mem-pic-t">เก็บข่าวจากเว็บ</text>
      <text x="75" y="142" textAnchor="middle" className="mem-pic-s">ส่ง .json (url, title)</text>
      <path d="M140 127 H190" stroke="#888780" strokeWidth="1.6" fill="none" markerEnd="url(#mem-ar)" />
      <path d="M194 92 V166 A50 13 0 0 0 294 166 V92" className="mem-pic-can" />
      <ellipse cx="244" cy="92" rx="50" ry="13" className="mem-pic-can" />
      <text x="244" y="128" textAnchor="middle" className="mem-pic-t">ถังจำข่าว</text>
      <text x="244" y="148" textAnchor="middle" className="mem-pic-s">url ตรงกัน</text>
      <text x="244" y="164" textAnchor="middle" className="mem-pic-s">title คล้าย 85%</text>
      <text x="304" y="104" className="mem-pic-s">ใหม่</text>
      <text x="304" y="176" className="mem-pic-s">ซ้ำ</text>
      <path d="M294 110 H322 V62 H352" stroke="#1D9E75" strokeWidth="1.8" fill="none" markerEnd="url(#mem-ar)" />
      <path d="M294 150 H322 V196 H352" stroke="#D85A30" strokeWidth="1.8" fill="none" markerEnd="url(#mem-ar)" />
      <rect x="356" y="36" width="150" height="54" rx="8" className="mem-pic-box" />
      <text x="431" y="59" textAnchor="middle" className="mem-pic-t">เขียนข่าว</text>
      <text x="431" y="78" textAnchor="middle" className="mem-pic-s">ข่าวที่ยังไม่เคยทำ</text>
      <rect x="356" y="170" width="150" height="54" rx="8" className="mem-pic-box dup" />
      <text x="431" y="193" textAnchor="middle" className="mem-pic-t">ข่าวซ้ำ</text>
      <text x="431" y="212" textAnchor="middle" className="mem-pic-s">แนบข่าวเก่าที่ชนกัน</text>
    </svg>
  );
}

export function MemoryGuide({ onClose }: { onClose: () => void }) {
  return (
    <Modal onClose={onClose} wide>
      <h3>📖 วิธีใช้เกตถังจำ (เช็กซ้ำ)</h3>
      <p className="small">เกตนี้เป็น <b>ความจำ</b> ของโรงงาน: จำของที่เคยผ่านมาแล้ว พอของชิ้นใหม่มาถึงก็เทียบกับที่จำไว้ เคยเห็นแล้วออกขา <b>ซ้ำ</b> ไม่เคยเห็นออกขา <b>ใหม่</b> (แล้วจดไว้) · ทำที่ Server ทันที ไม่ใช้ AI ไม่เสียโควตา</p>
      <GuidePicture />
      <WhichGate />

      <h4>ตั้งค่า 4 ขั้น</h4>
      <ol className="small mem-steps">
        <li><b>ลากเกต "ถังจำ"</b> จากแถบชิ้นส่วน หมวด "ข้อมูล" มาวาง แล้วต่อท่อจากกล่องที่ส่งข่าวเข้าขา "เข้า"</li>
        <li><b>เลือกถัง</b> หรือกด "+ ถังใหม่" · ถังชื่อเดียวกัน = ความจำเดียวกัน (สูตร 1 กับสูตร 2 ใช้ถังเดียวกัน ก็กันข่าวซ้ำกันเองได้)</li>
        <li><b>เลือกว่าดูซ้ำจากอะไร</b> (ได้ถึง 5 อย่าง ซ้ำอย่างใดอย่างหนึ่ง = ซ้ำ):
          <ul>
            <li><b>ค่าที่แนบมา</b> เช่น <code>url</code> หรือ <code>title</code> · อ่านจากไฟล์คู่ <code>ชื่อไฟล์.values.json</code> ก่อน ถ้าไม่มี อ่านจากช่องในไฟล์ <code>.json</code> ของชิ้นนั้น</li>
            <li><b>บรรทัดแรกของไฟล์</b> เช่น หัวข้อข่าวบรรทัดแรกของไฟล์ <code>.md</code> (ตัด # ออกให้)</li>
            <li><b>ทั้งไฟล์</b> ไฟล์เหมือนกันทุกตัวอักษร (หรือคล้ายกันกี่ %)</li>
          </ul>
          แต่ละอย่างเลือก <b>ตรงกัน</b> หรือ <b>คล้ายกัน</b> กี่ % (85% คือเกือบเหมือน ต่างกันไม่กี่คำ)</li>
        <li><b>ต่อขาออก</b> "ใหม่" ไปกล่องที่ทำงานต่อ · "ซ้ำ" ไปกล่องเก็บข่าวซ้ำ หรือไม่ต่อเลยก็ได้ (ของซ้ำหยุดอยู่ที่เกต ไม่ไปต่อ)</li>
      </ol>

      <h4>ตัวอย่าง</h4>
      <table className="small mem-table"><tbody>
        <tr><td>เช็กข่าวซ้ำ</td><td><code>url</code> ตรงกัน · นับ 30 วัน</td></tr>
        <tr><td>เช็กหัวข้อข่าวซ้ำ</td><td><code>title</code> คล้ายกัน 85% · แนบของเก่าที่ใกล้เคียง 3 ชิ้น</td></tr>
        <tr><td>ไม่ทำเรื่องเดิมซ้ำเลย</td><td><code>url</code> ตรงกัน + <code>title</code> คล้ายกัน 85% · นับ 0 วัน (จำตลอด)</td></tr>
      </tbody></table>

      <h4>จดตอนไหนดี</h4>
      <p className="small">ติ๊ก "จดลงถังทันทีที่ผ่าน" ง่ายสุด แต่ถ้ากล่องหลังเกตพัง ข่าวนั้นถูกนับว่าเคยเห็นแล้วทั้งที่ยังไม่ได้ทำ ·
        อยากให้แม่น: วางเกตถังที่ <b>ไม่ติ๊ก</b> ไว้ต้นสาย (เช็กอย่างเดียว) และวางอีกตัว <b>ถังเดียวกัน ติ๊กจด</b> ไว้ท้ายสายหลังงานสำเร็จ</p>

      <h4>กล่องถัดไปได้อะไร</h4>
      <p className="small">ของที่ออกจากเกตมีไฟล์ <code>_data.json</code> ติดไปด้วย บอกผลให้ Agent อ่านได้ เช่น</p>
      <pre className="mem-code">{`"ถังจำ": {
  "ถัง": "ข่าวที่เคยทำแล้ว",
  "ผล": "ซ้ำ",
  "ซ้ำเพราะ": "title คล้ายกัน 91%",
  "ชนกับ": { "label": "น้ำท่วมเชียงใหม่ ทหารเร่งช่วย", "at": "…", "flow": "โรงงานหาข่าว" },
  "ของเก่าที่ใกล้เคียง": [ … ]
}`}</pre>
      <p className="small">เขียนใน AGENTS.md ของกล่องถัดไปได้ เช่น "อ่าน _data.json ถ้ามี 'ของเก่าที่ใกล้เคียง' ที่เป็นเหตุการณ์เดียวกัน ให้ส่งไปพอร์ตข่าวซ้ำ"</p>

      <h4>เปิดดูในถัง</h4>
      <p className="small">กด "🛢 เปิดดูในถัง" ดูทุกรายการที่จดไว้ ค้นหาได้ เอาออกทีละรายการ หรือล้างทั้งถัง (เช่น หลังรันทดสอบ) · เอาออกแล้ว ของนั้นมาอีกจะไปทาง "ใหม่"</p>

      <h4 className="mem-limit-title">⚠ ข้อจำกัด</h4>
      <ul className="small mem-limits">
        <li><b>ข่าวเดียวกันที่เขียนคนละแบบ</b> (คนละสำนัก คนละถ้อยคำ) การเทียบตัวหนังสือจับไม่ได้ · ใช้ "แนบของเก่าที่ใกล้เคียง" แล้วให้ Agent กล่องถัดไปตัดสิน</li>
        <li><b>ชิ้นที่ไม่มีค่าที่ตั้งไว้</b> (เช่น ตั้งดูจาก url แต่ชิ้นนั้นไม่มี url) ไปทาง "ใหม่" และ <b>ไม่ถูกจด</b> · ใน _data.json มีคำเตือน และแถบรันนับ "ไม่มีค่า"</li>
        <li><b>ไฟล์ .md / .txt</b> ใช้ได้แค่ "บรรทัดแรก" กับ "ทั้งไฟล์" · อยากเทียบช่องอื่น ให้กล่องก่อนหน้าเขียนไฟล์คู่ <code>.values.json</code> หรือส่งออกเป็น <code>.json</code></li>
        <li><b>ไฟล์ใหญ่เกิน 2 MB</b> ไม่อ่านเนื้อหา (ใช้ได้แค่ค่าที่แนบมา) · อ่านได้แค่ 3 ไฟล์แรกของชิ้นงาน</li>
        <li><b>"คล้ายกัน"</b> เทียบกับรายการใหม่สุดไม่เกิน 20,000 รายการในช่วงวันที่ตั้ง · ของสองชิ้นที่คล้ายกันแต่เข้าเกตพร้อมกันเป๊ะ อาจผ่านทาง "ใหม่" ทั้งคู่ ("ตรงกัน" ไม่มีปัญหานี้ ผ่านไปชิ้นเดียวเสมอ)</li>
        <li><b>ยังต่อฐานข้อมูลภายนอกไม่ได้</b> (MySQL, Google Sheet ฯลฯ) · ถังอยู่ในฐานข้อมูลของ ANVIL บนเครื่องหัวหน้าเท่านั้น</li>
        <li><b>เช็กวันที่ข่าว</b> (ข่าวเก่าเกินไปไหม) ไม่ใช่งานของถัง · "นับภายในกี่วัน" คือวันที่ <i>จดลงถัง</i> ไม่ใช่วันที่ของข่าว · เช็กอายุข่าวใช้เกต <b>IF</b> แบบ "อายุไม่เกิน (วัน)"</li>
        <li>เปิดดูและลบของในถังได้เฉพาะ ANVIL ของหัวหน้า · สมาชิกทีมเลือกถังและตั้งค่าเกตได้</li>
      </ul>
      <div className="row-btns"><button className="primary" onClick={onClose}>เข้าใจแล้ว</button></div>
    </Modal>
  );
}
