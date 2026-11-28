/** ชั่วคราว (phase 7 item 204): a page with the tuning screen alone (tune-harness.html), for checking it without
 *  opening a factory. /api goes to a test Server on 8801 with its own database, never to the real one. */
import { defineConfig, mergeConfig, type UserConfig } from "vite";
import base from "./vite.config";

export default defineConfig((env) => {
  const b = (typeof base === "function" ? base(env) : base) as UserConfig;
  return mergeConfig({ ...b, server: { ...b.server, proxy: undefined } }, {
    server: { host: "127.0.0.1", port: 5179, strictPort: true, proxy: { "/api": { target: "http://127.0.0.1:8801", changeOrigin: true } } },
  });
});
