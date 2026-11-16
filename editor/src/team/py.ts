/** Pyodide for the team web: the server's Python checks, run in this browser (team/bridge.py).
 *  Loaded once, on first use; the files come with the web (no other site is asked). It runs in a Worker
 *  (py.worker.ts, phase 7 item 87): every call here answers later, the page is never held while Python works. */

export type Bridge = {
  /** `agents` = only the library Agents changed since the last call; `ids` = every library Agent the flow holds */
  compile_json(flow: string, agents: string, ids: string): Promise<string>;
  build_json(body: string): Promise<string>;
  health_json(controls: string): Promise<string>;
  packages_json(sources: string): Promise<string>;
  put_blob(sha: string, data: Uint8Array): Promise<void>;
  has_blob(sha: string): Promise<boolean>;
  set_main(sha: string): Promise<void>;
};

let ready: Promise<Bridge> | null = null;

/** where the Pyodide files are: node_modules while developing, /py/<version>/ in the built web (vite.config.ts) */
const INDEX_URL = import.meta.env.DEV ? "/node_modules/pyodide/" : `${import.meta.env.BASE_URL}${__PYODIDE_DIR__}/`;

export function python(): Promise<Bridge> {
  ready ??= (async () => {
    const w = new Worker(new URL("./py.worker.ts", import.meta.url), { type: "module" });
    const waiting = new Map<number, { ok: (v: unknown) => void; no: (e: Error) => void }>();
    let seq = 0;
    let dead: Error | null = null;
    const fail = (e: Error) => {
      dead = e;
      for (const p of waiting.values()) p.no(e);
      waiting.clear();
      ready = null; // the next call starts a new one
      w.terminate();
    };
    w.onmessage = (e: MessageEvent<{ id: number; ok: boolean; value?: unknown; error?: string }>) => {
      const p = waiting.get(e.data.id);
      if (!p) return;
      waiting.delete(e.data.id);
      if (e.data.ok) p.ok(e.data.value); else p.no(new Error(e.data.error || "ตัวตรวจผังในเบราว์เซอร์ตอบผิดพลาด"));
    };
    w.onerror = (e) => { e.preventDefault(); fail(new Error(e.message || "ตัวตรวจผังในเบราว์เซอร์หยุดทำงาน")); };
    const call = <T,>(fn: string, ...args: unknown[]) => new Promise<T>((ok, no) => {
      if (dead) { no(dead); return; }
      const id = ++seq;
      waiting.set(id, { ok: ok as (v: unknown) => void, no });
      w.postMessage({ id, fn, args });
    });
    try { await call<boolean>("start", new URL(INDEX_URL, location.href).href); }
    catch (e) { fail(e as Error); throw e; }
    const bridge: Bridge = {
      compile_json: (flow, agents, ids) => call("compile_json", flow, agents, ids),
      build_json: (body) => call("build_json", body),
      health_json: (controls) => call("health_json", controls),
      packages_json: (sources) => call("packages_json", sources),
      put_blob: (sha, data) => call("put_blob", sha, data),
      has_blob: (sha) => call("has_blob", sha),
      set_main: (sha) => call("set_main", sha),
    };
    return bridge;
  })();
  ready.catch(() => { ready = null; });
  return ready;
}
