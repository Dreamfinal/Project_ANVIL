/** 🏭 โหมดนิคม (phase 8 item 273): the whole page is the 3D estate, the board is not there. Looking only: every call
 *  here is a GET, so walking about can never start a run or change a flow. Fetched only when someone goes in
 *  (main.tsx), so the board carries none of three.js. */
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ProjectGroup, type ProjectRow } from "../api";
import { colorMap } from "../machines";
import { every, ifNew } from "../poll";
import { EstateYard, inOrder, type Building } from "./estate";
import { Factory, type StationInfo } from "./factory";
import MiniMap, { type MapView } from "./MiniMap";
import { ESTATES, leavePark } from "./mode";
import { floorOf } from "./plan";
import { World } from "./world";
import "./park.css";

const JOBS_MS = 2000, STOCK_MS = 15000, YARD_MS = 8000, HUD_MS = 200;
const ESTATE = ESTATES[0];
const says = (e: unknown) => (e instanceof Error ? e.message : String(e));
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

/** the factories of the estate: its group's, and the ones outside the group they send work to */
function buildings(projects: ProjectRow[], groups: ProjectGroup[] | undefined): Building[] {
  const row = new Map(projects.filter((p) => !p.missing).map((p) => [p.name, p]));
  const core = (groups?.find((g) => g.name === ESTATE.group)?.projects ?? []).filter((n) => row.has(n));
  const names = [...new Set([...core, ...core.flatMap((n) => row.get(n)!.sends).filter((n) => row.has(n))])];
  const sends = (n: string) => row.get(n)!.sends.filter((t) => names.includes(t));
  return inOrder(names, sends).map((name) => ({ name, sends: sends(name), off: row.get(name)!.off, doing: 0, ready: 0, known: false }));
}

export default function ParkApp() {
  const box = useRef<HTMLDivElement>(null);
  const world = useRef<World | null>(null);
  const place = useRef<EstateYard | Factory | null>(null);
  const list = useRef<Building[]>([]);
  const colors = useRef<Record<string, string>>({});
  const stopAsking = useRef<() => void>(() => undefined);
  const trip = useRef(0); // which way one set out last: an answer for a place already left is dropped
  const [where, setWhere] = useState<string | null>(null); // the factory one is in · null = outside
  const [busy, setBusy] = useState<string | null>("กำลังเปิดนิคม…");
  const [error, setError] = useState<string | null>(null);
  const [fault, setFault] = useState<string | null>(null); // the Server does not answer for now: what is shown is old
  const [near, setNear] = useState<StationInfo | null>(null);
  const [working, setWorking] = useState<StationInfo[]>([]);
  const [houses, setHouses] = useState<Building[]>([]);
  const [map, setMap] = useState<MapView | null>(null);
  const [help, setHelp] = useState(true);

  /** ask again and again, one answer at a time */
  const ask = useCallback((mine: number, tick: () => Promise<void>, ms: number) => {
    let going = false;
    const once = () => {
      if (going || trip.current !== mine) return;
      going = true;
      tick().then(() => { if (trip.current === mine) setFault(null); }, (e) => { if (trip.current === mine) setFault(says(e)); }).finally(() => { going = false; });
    };
    once();
    return every(once, ms);
  }, []);

  const outside = useCallback((cameFrom: string | null) => {
    const w = world.current;
    if (!w) return;
    const mine = ++trip.current;
    stopAsking.current();
    const yard = new EstateYard(ESTATE.name, list.current, cameFrom);
    place.current = yard; w.enter(yard);
    setWhere(null); setNear(null); setWorking([]); setBusy(null); setHouses([...list.current]);
    stopAsking.current = ask(mine, async () => {
      for (const b of list.current) {
        if (b.off) continue;
        const r = await api.sceneLive(b.name);
        if (trip.current !== mine) return;
        const sum = Object.values(r.boxes).reduce((a, x) => ({ doing: a.doing + x.doing, ready: a.ready + x.ready }), { doing: 0, ready: 0 });
        yard.set(b.name, sum);
      }
      setHouses(list.current.map((b) => ({ ...b })));
    }, YARD_MS);
  }, [ask]);

  const inside = useCallback(async (name: string) => {
    const w = world.current;
    if (!w) return;
    const mine = ++trip.current;
    stopAsking.current();
    setBusy(`กำลังเข้า ${name}…`); setNear(null);
    try {
      const floor = await floorOf(name);
      if (trip.current !== mine) return;
      const f = new Factory(floor, colors.current);
      place.current = f; w.enter(f);
      setWhere(name); setBusy(null);
      const stops = [
        ask(mine, async () => { const r = await api.sceneLive(name); if (trip.current === mine) { f.setLive(r); setWorking(f.working().map((i) => ({ ...i }))); } }, JOBS_MS),
        ask(mine, async () => {
          const [s, v] = await Promise.all([api.stock(name), api.valves(name)]);
          if (trip.current === mine) { f.setStock(s.boxes); f.setValves(v); }
        }, STOCK_MS)];
      stopAsking.current = () => stops.forEach((x) => x());
    } catch (e) {
      if (trip.current !== mine) return;
      outside(name);
      setFault(`เข้า ${name} ไม่ได้: ${says(e)}`);
    }
  }, [ask, outside]);
  const go = useRef({ inside, outside });
  go.current = { inside, outside };

  useEffect(() => {
    let gone = false;
    let w: World;
    try { w = new World(box.current!); }
    catch { setBusy(null); setError("เบราว์เซอร์นี้เปิดภาพ 3D ไม่ได้ (WebGL ปิดอยู่) · ลองเปิดด้วย Chrome หรือ Edge รุ่นใหม่"); return; }
    world.current = w;
    // the doors: standing in one goes through it, once
    w.onStep = (x, z) => {
      const p = place.current;
      if (p instanceof EstateYard) { const n = p.doorway(x, z); if (n && going !== n) { going = n; void go.current.inside(n); } else if (!n) going = null; }
      else if (p && x < p.door.x + p.door.w && Math.abs(z - p.door.z) < p.door.d / 2) go.current.outside(p.name);
    };
    let going: string | null = null;
    void (async () => {
      try {
        const o = await api.projectsOverview();
        if (gone) return;
        list.current = buildings(o.projects, o.groups);
        if (!list.current.length) { setBusy(null); setError(`ไม่พบโรงงานในกลุ่ม "${ESTATE.group}" ที่คุณเปิดดูได้`); return; }
        go.current.outside(null);
        // each machine keeps the colour it has on the board; without the list, one from its id
        const m = await api.workers().catch(() => null);
        if (m && !gone) { colors.current = colorMap(m.workers); if (place.current instanceof Factory) place.current.setColors(colors.current); }
      } catch (e) { if (!gone) { setBusy(null); setError(says(e)); } }
    })();
    const hud = window.setInterval(() => {
      const p = place.current;
      if (!p) return;
      const me = w.where();
      const info = p instanceof Factory ? p.facing(me.x, me.z, me.yaw, me.high) : null;
      setNear(ifNew(info ? { ...info } : null));
      setMap({ edge: p.edge, zones: p.zones, me, dots: p instanceof Factory ? p.stations.map((s) => ({ x: s.x, z: s.z, w: s.w, d: s.d, on: s.info.doing > 0, wait: s.info.ready > 0 }))
        : p.houses.map((h) => ({ x: h.x, z: h.z, w: h.w * 0.8, d: h.d * 0.8, on: h.b.doing > 0, wait: h.b.ready > 0 })) });
    }, HUD_MS);
    return () => { gone = true; trip.current++; stopAsking.current(); window.clearInterval(hud); world.current = null; place.current = null; w.dispose(); };
  }, []);

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.code === "KeyH" && !e.ctrlKey && !e.metaKey) setHelp((x) => !x);
      if (e.key !== "Escape") return;
      const p = place.current;
      if (p instanceof Factory) outside(p.name); else leavePark();
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [outside]);

  const jump = (id: string) => { const p = place.current, at = p instanceof Factory ? p.before(id) : null; if (at) world.current?.goTo(at); };
  return (
    <div className="park" ref={box}>
      <header className="park-top">
        <b>{where ?? ESTATE.name}</b>
        {where && <button onClick={() => outside(where)}>🚪 ออกไปนิคม</button>}
        <button onClick={leavePark}>กลับหน้าผัง</button>
        {fault && <span className="park-fault" role="status">ยังดูของสดไม่ได้ ภาพที่เห็นอาจเก่า · {fault}</span>}
      </header>

      {!error && !busy && <i className="park-aim" aria-hidden />}
      {where && (
        <aside className="park-side">
          <b>{working.length ? "กำลังมีงานอยู่ (กดเพื่อไปดู)" : "ตอนนี้ไม่มีสถานีไหนมีงาน"}</b>
          {working.slice(0, 9).map((i) => (
            <button key={i.id} onClick={() => jump(i.id)}>
              <span>{i.label}</span><em className={i.doing ? "on" : "wait"}>{i.doing ? `ทำ ${i.doing}` : `รอ ${i.ready}`}</em>
            </button>
          ))}
          {working.length > 9 && <small>และอีก {working.length - 9} สถานี</small>}
        </aside>
      )}
      {!where && !busy && !error && (
        <aside className="park-side">
          <b>โรงงานในนิคม (กดเพื่อไปหน้าประตู)</b>
          {houses.map((b, i) => (
            <button key={b.name} onClick={() => { const p = place.current, at = p instanceof EstateYard ? p.front(b.name) : null; if (at) world.current?.goTo(at); }}>
              <span>{i + 1}. {b.name}</span>
              <em className={b.doing ? "on" : b.ready ? "wait" : ""}>{b.off ? "ปิดอยู่" : !b.known ? "…" : b.doing ? `ทำ ${b.doing}` : b.ready ? `รอ ${b.ready}` : "ว่าง"}</em>
            </button>
          ))}
        </aside>
      )}

      {near && (
        <section className="park-card">
          <small>{[near.kind, near.qc ? "QC" : "", near.group].filter(Boolean).join(" · ")}</small>
          <h2>{near.label}</h2>
          {near.agent && near.agent !== near.label && <p>Agent: {near.agent}</p>}
          <p className="park-nums">
            {near.open !== undefined ? (near.open ? "🟢 วาล์วเปิดอยู่" : "🔴 วาล์วปิดอยู่")
              : <>กำลังทำ <b>{near.doing}</b> · รอ <b>{near.ready}</b>{near.counted && <> · ของอยู่ที่นี่ <b>{near.kept}</b></>}</>}
          </p>
          {near.sessions.slice(0, 4).map((s, i) => (
            <div className="park-job" key={i} style={{ borderColor: s.color }}>
              <span>{s.machine} · {clock(s.s)}{s.model ? ` · ${s.model}${s.effort ? ` ${s.effort}` : ""}` : ""}</span>
              {s.last && <small>{s.last}</small>}
            </div>
          ))}
          {near.sessions.length > 4 && <small>และอีก {near.sessions.length - 4} งาน</small>}
          {near.detail && <p className="park-detail">{near.detail}</p>}
        </section>
      )}

      {map && !error && <MiniMap view={map} onGo={(x, z) => world.current?.goTo({ x, z, yaw: map.me.yaw })} />}
      {!error && (help
        ? <footer className="park-help"><kbd>W A S D</kbd> เดิน <kbd>Shift</kbd> วิ่ง <kbd>ลากเมาส์</kbd> หันมอง (หรือปุ่มลูกศร ← →) <kbd>V</kbd> มุมสูง <kbd>Space</kbd> กระโดด <kbd>Esc</kbd> ออก <kbd>H</kbd> ซ่อนแถบนี้</footer>
        : null)}
      {busy && <div className="park-wait">{busy}</div>}
      {error && <div className="park-wait"><p>{error}</p><button className="primary" onClick={leavePark}>กลับหน้าผัง</button></div>}
    </div>
  );
}
