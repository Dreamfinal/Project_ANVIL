import { copyFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

/** the team web (phase 6) runs the server's Python checks in the browser: Pyodide's own files go along */
const PYODIDE_FILES = ["pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json", "python_stdlib.zip", "pyodide.mjs"];
function copyPyodide(outDir: string): Plugin {
  return {
    name: "anvil-copy-pyodide",
    apply: "build",
    closeBundle() {
      const to = resolve(outDir, "pyodide");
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
    build: { outDir, emptyOutDir: true },
    optimizeDeps: { exclude: ["pyodide"] },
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
