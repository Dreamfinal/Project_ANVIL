/** The team web finding the owner's machine by itself (phase 7 item 3, design section 8), the same way a
 *  Worker does (server/anvil/discovery.py, phase 5 C6): the owner's Server writes its current https address
 *  into a Google Sheet with an Ed25519 signature. Anyone can edit that Sheet, so the address is only followed
 *  when the signature checks out against the public key shipped with ANVIL, the row says "ready" and has not
 *  expired; then the address's /api/health must say it is that same ANVIL Server. Never an old address. */
import keysJson from "../../../server/anvil/discovery_keys.json?raw";

/** the same Sheet as discovery.py SHEET_ID (ANVIL's own columns S:Y) */
const SHEET_ID = "1Klzqnv1QvON2j3l2O2ysrR0cFQXSFdA2wHST7Fxl9vk";
const CSV_URL = `https://docs.google.com/spreadsheets/d/${SHEET_ID}/export?format=csv&gid=0`;
const COLUMNS = ["anvil_url", "anvil_status", "anvil_checked_at", "anvil_expires_at", "anvil_key_id", "anvil_server_id",
  "anvil_signature"] as const;
const DOMAIN = "anvil-discovery/1\0";
const CLOCK_SKEW = 120_000;
const TRUSTED: Record<string, string> = JSON.parse(keysJson);

export type Found = { origin: string; server_id: string };
/** the fixed address (owner 16 Nov 2026: "ใช้ของทีม dev เสมอ แต่ถ้าของ dev ล่มระบบ google sheet จะเป็นระบบสำรอง ดังนั้น
 *  อย่าให้ client อ่านระบบสำรอง ถ้าระบบหลักมันไม่ล่ม"): asked first, the Sheet only when it does not answer
 *  (the same as discovery.PRIMARY_URL) */
// paused 16 Nov 2026 (Cloudflare error 1010 turned the Worker away), on again 18 Nov 2026 once the dev team let
// this host's /api/* skip that check; "" = the Sheet alone
export const PRIMARY: string = "https://anvil-api.suptewa.com";
const PRIMARY_MS = 8000;
export class FindError extends Error {
  constructor(message: string, public code: string) { super(message); }
}

/** RFC 4180 rows (quoted fields, "" inside quotes, CRLF) */
export function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else quoted = false; }
      else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i++;
      row.push(cell); rows.push(row); row = []; cell = "";
    } else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows;
}

type Row = Record<(typeof COLUMNS)[number], string>;

/** the one ANVIL row of the Sheet (discovery.read_row) */
export function pickRow(rows: string[][]): Row {
  const head = rows[0] ?? [];
  if (!rows.length || COLUMNS.some((c) => head.filter((h) => h === c).length !== 1)) {
    throw new FindError("ใน Sheet ยังไม่มีที่อยู่ของ ANVIL (เครื่องหัวหน้ายังไม่เคยเปิดทางเข้าจากบ้านอื่น)", "NO_ROW");
  }
  const idx = COLUMNS.map((c) => head.indexOf(c));
  const found = rows.slice(1).map((r) => Object.fromEntries(COLUMNS.map((c, k) => [c, r[idx[k]] ?? ""])) as Row)
    .filter((r) => Object.values(r).some(Boolean));
  if (found.length !== 1 || !Object.values(found[0]).every(Boolean)) throw new FindError("แถวที่อยู่ของ ANVIL ใน Sheet ไม่ครบ", "NO_ROW");
  return found[0];
}

/** what was signed: as Python json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=True) */
export function canonical(row: Row): Uint8Array {
  const keys = COLUMNS.slice(0, -1).slice().sort();
  const esc = (s: string) => JSON.stringify(s).replace(/[\u0080-￿]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, "0")}`);
  return new TextEncoder().encode(DOMAIN + `{${keys.map((k) => `${esc(k)}:${esc(row[k])}`).join(",")}}`);
}

const unb64 = (s: string) => {
  const b = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (s.length % 4)) % 4));
  return Uint8Array.from(b, (c) => c.charCodeAt(0));
};

/** an https origin on the public internet only (discovery.public_origin) */
export function publicOrigin(value: string): string {
  let u: URL;
  try { u = new URL(value); } catch { throw new FindError("ที่อยู่ใน Sheet อ่านไม่ได้", "UNSAFE_URL"); }
  const host = u.hostname;
  const labels = host.split(".");
  if (u.protocol !== "https:" || u.username || u.password || u.search || u.hash || (u.pathname !== "/" && u.pathname !== "")
    || u.port || /^[\d.]+$/.test(host) || host.includes(":") || labels.length < 2
    || ["localhost", "local", "internal", "lan", "home", "test", "invalid"].includes(labels[labels.length - 1])
    || labels.some((x) => !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(x))) {
    throw new FindError(`ที่อยู่ใน Sheet ใช้ไม่ได้: ${value}`, "UNSAFE_URL");
  }
  return value.replace(/\/+$/, "");
}

export async function checkRow(row: Row, trusted = TRUSTED, now = Date.now()): Promise<Found> {
  const pub = trusted[row.anvil_key_id];
  if (!pub) throw new FindError("แถวใน Sheet ลงนามด้วยกุญแจที่ ANVIL ไม่รู้จัก ไม่ตาม", "UNTRUSTED_KEY");
  let ok = false;
  try {
    const key = await crypto.subtle.importKey("raw", unb64(pub), { name: "Ed25519" }, false, ["verify"]);
    ok = await crypto.subtle.verify({ name: "Ed25519" }, key, unb64(row.anvil_signature), canonical(row));
  } catch (e) {
    if ((e as Error).name === "NotSupportedError") {
      throw new FindError("เบราว์เซอร์นี้ตรวจลายเซ็นไม่ได้ (ใช้ Chrome หรือ Edge รุ่นใหม่) หรือใส่ที่อยู่เครื่องหัวหน้าเอง", "NO_ED25519");
    }
    ok = false;
  }
  if (!ok) throw new FindError("ลายเซ็นในแถว Sheet ไม่ถูกต้อง (มีคนแก้ Sheet?) ไม่ตาม", "BAD_SIGNATURE");
  if (row.anvil_status !== "ready") throw new FindError("หัวหน้าปิดทางเข้าจากบ้านอื่นอยู่", "PAUSED");
  const expires = Date.parse(row.anvil_expires_at), checked = Date.parse(row.anvil_checked_at);
  if (Number.isNaN(expires) || Number.isNaN(checked)) throw new FindError("เวลาในแถว Sheet อ่านไม่ได้", "BAD_TIME");
  if (expires < now - CLOCK_SKEW || checked > now + CLOCK_SKEW) {
    throw new FindError("เครื่องหัวหน้าปิดอยู่ หรือปิดทางเข้าจากบ้านอื่น (ที่อยู่ล่าสุดหมดอายุแล้ว)", "EXPIRED");
  }
  return { origin: publicOrigin(row.anvil_url), server_id: row.anvil_server_id };
}

/** "is this address the owner's ANVIL?" before any key goes there */
export async function health(origin: string, expectedId?: string, ms?: number): Promise<{ server_id: string }> {
  let h: { service?: string; server_id?: string } | null = null;
  try {
    const r = await fetch(`${origin}/api/health`, { cache: "no-store", redirect: "error", ...(ms ? { signal: AbortSignal.timeout(ms) } : {}) });
    h = await r.json().catch(() => null);
  } catch {
    throw new FindError("ต่อเครื่องหัวหน้าไม่ได้ (เครื่องหัวหน้าปิดอยู่ ทางเข้าปิดอยู่ หรือที่อยู่ผิด)", "UNREACHABLE");
  }
  if (h?.service !== "anvil" || !h.server_id) throw new FindError("ที่อยู่นี้ไม่ใช่เครื่อง ANVIL ของหัวหน้า", "NOT_ANVIL");
  if (expectedId && h.server_id !== expectedId) throw new FindError("ที่อยู่นี้เป็นเครื่อง ANVIL อื่น ไม่ใช่เครื่องหัวหน้าที่คุณขอสิทธิ์ไว้", "OTHER_SERVER");
  return { server_id: h.server_id };
}

/** the owner's machine now: the fixed address when it answers as that machine, else the signed Sheet */
export async function findBoss(expectedId?: string): Promise<Found> {
  const p = await atPrimary(expectedId);
  return p ?? fromSheet(expectedId);
}
/** the fixed address, when it answers as the owner's ANVIL (null when it does not) */
export async function atPrimary(expectedId?: string): Promise<Found | null> {
  if (!PRIMARY) return null;
  try { return { origin: PRIMARY, server_id: (await health(PRIMARY, expectedId, PRIMARY_MS)).server_id }; }
  catch { return null; }
}
/** the owner's machine now, from the signed Sheet, checked end to end */
async function fromSheet(expectedId?: string): Promise<Found> {
  let text: string;
  try {
    const r = await fetch(`${CSV_URL}&_anvil=${crypto.randomUUID().replace(/-/g, "")}`, { cache: "no-store" });
    if (!r.ok) throw new Error(String(r.status));
    text = await r.text();
  } catch {
    throw new FindError("อ่าน Google Sheet ที่เก็บที่อยู่เครื่องหัวหน้าไม่ได้ (เน็ตหลุด?) ลองใหม่ หรือใส่ที่อยู่เอง", "SHEET_UNREACHABLE");
  }
  const found = await checkRow(pickRow(parseCsv(text.replace(/^﻿/, ""))));
  if (expectedId && found.server_id !== expectedId) {
    throw new FindError("Sheet ประกาศเครื่อง ANVIL อื่น ไม่ใช่เครื่องหัวหน้าที่คุณขอสิทธิ์ไว้", "OTHER_SERVER");
  }
  await health(found.origin, found.server_id);
  return found;
}
