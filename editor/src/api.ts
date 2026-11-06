import type { CompileResult, Flow } from "./types";

async function call<T>(method: string, url: string, body?: unknown): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    let msg = `${res.status}`;
    try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail ?? j); } catch { /* keep status */ }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => call<{ ok: boolean; version: string }>("GET", "/api/health"),
  list: () => call<{ name: string; updated_at: string }[]>("GET", "/api/flows"),
  load: (name: string) => call<Flow>("GET", `/api/flows/${encodeURIComponent(name)}`),
  save: (name: string, flow: Flow) => call<{ saved: string; ok: boolean }>("PUT", `/api/flows/${encodeURIComponent(name)}`, flow),
  compile: (flow: Flow) => call<CompileResult>("POST", "/api/compile", flow),
};
