import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { Agent } from "node:http";
import { resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

/** the editor's questions to the Server go down the same few connections (phase 8 item 278): a new one for each question
 *  filled the Server's door when it was slow, and Windows refused the rest (ECONNREFUSED, 15 Dec 2026). An idle one is
 *  let go after 60 s, before the Server closes it (120 s, api.main) */
const toServer = new Agent({ keepAlive: true, maxSockets: 64, timeout: 60_000 });

/** the team web (phase 6) runs the server's Python checks in the browser: Pyodide's own files go along */
const PYODIDE_FILES = ["pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json", "python_stdlib.zip", "pyodide.mjs"];
/** the folder carries Pyodide's version (py/0.29.5/, phase 7 item 98): its 12 MB never change under that name,
 *  so team-public/_headers lets a browser keep them for good (/py/*); a new Pyodide comes in a folder of a new name */
const PYODIDE_DIR = `py/${(JSON.parse(readFileSync(resolve(__dirname, "node_modules/pyodide/package.json"), "utf8")) as { version: string }).version}`;
function copyPyodide(outDir: string): Plugin {
  return {
    name: "anvil-copy-pyodide",
    apply: "build",
    closeBundle() {
      const to = resolve(outDir, PYODIDE_DIR);
      mkdirSync(to, { recursive: true });
      for (const f of PYODIDE_FILES) copyFileSync(resolve(__dirname, "node_modules/pyodide", f), resolve(to, f));
    },
  };
}

/** phase 7 item 162 (owner 19 Nov 2026: Big and Ben's "ก๊อปปี้" did not go and Ben saw "เครื่องหัวหน้าปิด", from a team
 *  web page left open since before the fix of item 156): each team web build has an id of its own, written in the page
 *  and in version.json next to it. An open page asks version.json now and then (team/fresh.ts); a different id = a new
 *  upload, this page is old and says so */
const BUILD_ID = `${new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "")}-${Math.random().toString(36).slice(2, 8)}`;
function writeBuildId(): Plugin {
  return {
    name: "anvil-build-id",
    apply: "build",
    generateBundle() { this.emitFile({ type: "asset", fileName: "version.json", source: JSON.stringify({ build: BUILD_ID }) }); },
  };
}

export default defineConfig(({ mode, command }) => {
  const team = mode === "team";
  const outDir = team ? "dist-team" : "dist";
  return {
    plugins: [react(), ...(team ? [copyPyodide(outDir), writeBuildId()] : [])],
    // team-public/privacy.html: the privacy page Google asks for before the Server's Sheet login can be "in production"
    publicDir: team ? "team-public" : false,
    build: {
      outDir, emptyOutDir: true,
      // React and React Flow in files of their own (phase 7 item 97): they change only when a package is updated, so
      // after a new upload of ANVIL a browser keeps them and fetches only ANVIL's own part again
      rollupOptions: {
        output: {
          manualChunks: (id: string) => (/node_modules[\/](react|react-dom|scheduler)[\/]/.test(id) ? "react"
            : /node_modules[\/](@xyflow|d3-|classcat|zustand|use-sync-external-store)/.test(id) ? "flow" : undefined),
        },
      },
    },
    optimizeDeps: { exclude: ["pyodide"] },
    // "dev": the dev server, nothing to compare with (fresh.ts asks nothing)
    define: { __PYODIDE_DIR__: JSON.stringify(PYODIDE_DIR), __BUILD_ID__: JSON.stringify(command === "build" ? BUILD_ID : "dev") },
    // the team web's Python runs in a Worker (team/py.worker.ts, phase 7 item 87): as a module, like the page
    worker: { format: "es" },
    server: {
      port: team ? 5174 : 5173,
      strictPort: true,
      // the team web reads the server's Python files (../server/anvil) to run them in the browser
      fs: { allow: [resolve(__dirname, ".."), resolve(__dirname)] },
      // the built webs are not source: watching them while a build rewrites them crashed the dev server
      // (EBUSY on Windows, 10 Nov 2026, twice: the owner's screen lost its connection mid-run)
      watch: { ignored: ["**/dist/**", "**/dist-team/**"] },
      // team dev only: /__boss = this machine's server, to try a .anvil file both ways in tests (not in the built web)
      proxy: team ? { "/__boss": { target: "http://127.0.0.1:8790", rewrite: (p) => p.replace(/^\/__boss/, "/api") } }
        : { "/api": { target: "http://127.0.0.1:8790", agent: toServer } },
    },
  };
});
