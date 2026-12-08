/** Pyodide for the team web, away from the screen (phase 7 item 87, owner 16 Nov 2026: big factories open slowly
 *  on the team web): starting Python and every check of a big factory took the page's only thread for seconds;
 *  here they run beside it and the canvas stays usable. py.ts talks to this by messages, one call at a time. */
import { loadPyodide } from "pyodide";
import bridge from "./bridge.py?raw";
import agentRefsPy from "../../../server/anvil/agent_refs.py?raw";
import aiRulesPy from "../../../server/anvil/ai_rules.py?raw";
import cabinetRulesPy from "../../../server/anvil/cabinet_rules.py?raw";
import compilePy from "../../../server/anvil/compile.py?raw";
import memoryRulesPy from "../../../server/anvil/memory_rules.py?raw";
import panelPy from "../../../server/anvil/panel.py?raw";
import panelstorePy from "../../../server/anvil/panelstore.py?raw";
import pyscanPy from "../../../server/anvil/pyscan.py?raw";

type Py = {
  FS: { mkdirTree(p: string): void; writeFile(p: string, d: string): void };
  runPython(code: string): unknown;
  globals: { get(name: string): unknown };
};
type Mod = Record<string, (...args: unknown[]) => unknown>;
type Call = { id: number; fn: string; args: unknown[] };

let mod: Mod | null = null;

async function boot(indexURL: string): Promise<Mod> {
  const py = (await loadPyodide({ indexURL })) as unknown as Py;
  py.FS.mkdirTree("/anvilpkg/anvil");
  py.FS.writeFile("/anvilpkg/anvil/__init__.py", "");
  const files: Record<string, string> = { "agent_refs.py": agentRefsPy, "ai_rules.py": aiRulesPy, "cabinet_rules.py": cabinetRulesPy, "compile.py": compilePy, "memory_rules.py": memoryRulesPy, "panel.py": panelPy,
    "panelstore.py": panelstorePy, "pyscan.py": pyscanPy };
  for (const [n, src] of Object.entries(files)) py.FS.writeFile(`/anvilpkg/anvil/${n}`, src);
  py.FS.writeFile("/anvilpkg/anvil_bridge.py", bridge);
  py.runPython("import sys\nsys.path.insert(0, '/anvilpkg')\nimport anvil_bridge");
  return py.globals.get("anvil_bridge") as Mod;
}

async function run({ id, fn, args }: Call) {
  try {
    let value: unknown;
    if (fn === "start") { mod ??= await boot(String(args[0])); value = true; }
    else {
      if (!mod) throw new Error("ตัวตรวจผังในเบราว์เซอร์ยังไม่พร้อม");
      value = mod[fn](...args);
    }
    postMessage({ id, ok: true, value });
  } catch (e) {
    postMessage({ id, ok: false, error: (e as Error)?.message ?? String(e) });
  }
}

// one at a time, in the order asked (a check must not start while Python is still starting)
let chain: Promise<void> = Promise.resolve();
self.onmessage = (e: MessageEvent<Call>) => { chain = chain.then(() => run(e.data)); };
