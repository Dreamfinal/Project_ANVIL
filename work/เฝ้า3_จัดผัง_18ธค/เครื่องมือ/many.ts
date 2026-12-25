import { layRoutes } from "./routeCore.mjs";
import { createInterface } from "node:readline";
const rl = createInterface({ input: process.stdin });
rl.on("line", (s) => { const o: Record<string, unknown> = {}; for (const [k, v] of layRoutes(JSON.parse(s))) o[k] = v; process.stdout.write(JSON.stringify(o) + "\n"); });
