import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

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

export default defineConfig(({ mode }) => {
  const team = mode === "team";
  const outDir = team ? "dist-team" : "dist";
  return {
    plugins: [react(), ...(team ? [copyPyodide(outDir)] : [])],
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
    define: { __PYODIDE_DIR__: JSON.stringify(PYODIDE_DIR) },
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
        : { "/api": "http://127.0.0.1:8790" },
    },
  };
});
