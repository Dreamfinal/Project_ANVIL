import { lazy, Profiler, StrictMode, Suspense, type ComponentType } from "react";
import { onCanvasRender } from "./perfClock";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";
import { TEAM } from "./team/mode";
import { installTeamServer } from "./team/server";
import OldPageBar from "./team/OldPageBar";
import { inPark, leavePark } from "./park/mode";

// 🏭 the 3D estate in place of the board (phase 8 item 273): fetched only by the page that goes there
// · could not be fetched (an old page after a new upload, no net): back to the board, never a blank page
const ParkApp = lazy((): Promise<{ default: ComponentType }> => import("./park/ParkApp").catch(() => { leavePark(); return { default: () => null }; }));

// the team web (phase 6): the server's answers come from inside the browser
if (TEAM) installTeamServer();
// speed checks in the browser console, dev server only (perf.ts)
if (import.meta.env.DEV) import("./perf").then((m) => m.installPerf());

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Profiler id="page" onRender={onCanvasRender}>
      {inPark() ? <Suspense fallback={null}><ParkApp /></Suspense> : <App />}
    </Profiler>
    {TEAM && <OldPageBar />}
  </StrictMode>,
);
