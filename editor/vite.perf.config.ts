/** The editor for speed checks only (anvilPerf in the browser console, src/perf.ts), phase 7 item 152: the same as
 *  `npm run dev`, but on its own address (its own browser storage: no draft of a real factory comes back) and with
 *  /api going nowhere, so nothing done on the page can reach the Server and change a real flow.
 *  .claude/launch.json "anvil-editor-perf": http://127.0.0.1:5177 */
import { defineConfig, mergeConfig, type UserConfig } from "vite";
import base from "./vite.config";

export default defineConfig((env) => {
  const b = (typeof base === "function" ? base(env) : base) as UserConfig;
  return mergeConfig({ ...b, server: { ...b.server, proxy: undefined } }, {
    server: { host: "127.0.0.1", port: 5177, strictPort: true, proxy: { "/api": { target: "http://127.0.0.1:9", changeOrigin: true } } },
  });
});
