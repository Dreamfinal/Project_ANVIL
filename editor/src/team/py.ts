/** Pyodide for the team web: the server's Python checks, run in this browser (team/bridge.py).
 *  Loaded once, on first use; the files come with the web (no other site is asked). */
import bridge from "./bridge.py?raw";
import agentsPy from "../../../server/anvil/agents.py?raw";
import compilePy from "../../../server/anvil/compile.py?raw";
import panelPy from "../../../server/anvil/panel.py?raw";
import panelstorePy from "../../../server/anvil/panelstore.py?raw";
import pyscanPy from "../../../server/anvil/pyscan.py?raw";

type Py = {
  FS: { mkdirTree(p: string): void; writeFile(p: string, d: string): void };
  runPython(code: string): unknown;
  globals: { get(name: string): unknown };
};
type Bridge = {
  compile_json(flow: string, agents: string): string;
  build_json(body: string): string;
  health_json(controls: string): string;
  packages_json(sources: string): string;
  put_blob(sha: string, data: Uint8Array): void;
  has_blob(sha: string): boolean;
  set_main(sha: string): void;
};

let ready: Promise<Bridge> | null = null;

/** where the Pyodide files are: node_modules while developing, /pyodide/ in the built web */
const INDEX_URL = import.meta.env.DEV ? "/node_modules/pyodide/" : `${import.meta.env.BASE_URL}pyodide/`;

export function python(): Promise<Bridge> {
  ready ??= (async () => {
    const { loadPyodide } = await import("pyodide");
    const py = (await loadPyodide({ indexURL: INDEX_URL })) as unknown as Py;
    py.FS.mkdirTree("/anvilpkg/anvil");
    py.FS.writeFile("/anvilpkg/anvil/__init__.py", "");
    const files: Record<string, string> = { "agents.py": agentsPy, "compile.py": compilePy, "panel.py": panelPy,
      "panelstore.py": panelstorePy, "pyscan.py": pyscanPy };
    for (const [n, src] of Object.entries(files)) py.FS.writeFile(`/anvilpkg/anvil/${n}`, src);
    py.FS.writeFile("/anvilpkg/anvil_bridge.py", bridge);
    py.runPython("import sys\nsys.path.insert(0, '/anvilpkg')\nimport anvil_bridge");
    const mod = py.globals.get("anvil_bridge") as Bridge;
    return mod;
  })();
  ready.catch(() => { ready = null; });
  return ready;
}
