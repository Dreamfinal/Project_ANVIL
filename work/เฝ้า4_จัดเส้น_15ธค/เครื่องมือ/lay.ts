import { layRoutes } from "./routeCore.mjs";
import { readFileSync, writeFileSync } from "node:fs";
const L = JSON.parse(readFileSync(process.argv[2], "utf8"));
const t = Date.now();
const r = layRoutes(L);
const out: Record<string, unknown> = {};
for (const [k, v] of r) out[k] = v;
writeFileSync(process.argv[3], JSON.stringify(out));
console.log("laid", r.size, "in", Date.now() - t, "ms");
