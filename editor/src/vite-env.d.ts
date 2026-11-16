/// <reference types="vite/client" />

/** the built team web's Pyodide folder, with its version: "py/0.29.5" (vite.config.ts, phase 7 item 98) */
declare const __PYODIDE_DIR__: string;

interface ImportMetaEnv {
  /** "1" = the team web build (phase 6): design only, everything answered inside the browser */
  readonly VITE_ANVIL_TEAM?: string;
}
