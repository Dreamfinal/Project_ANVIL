import { Profiler, StrictMode } from "react";
import { onCanvasRender } from "./perfClock";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";
import { TEAM } from "./team/mode";
import { installTeamServer } from "./team/server";
import OldPageBar from "./team/OldPageBar";

// the team web (phase 6): the server's answers come from inside the browser
if (TEAM) installTeamServer();
// speed checks in the browser console, dev server only (perf.ts)
if (import.meta.env.DEV) import("./perf").then((m) => m.installPerf());

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Profiler id="page" onRender={onCanvasRender}>
      <App />
    </Profiler>
    {TEAM && <OldPageBar />}
  </StrictMode>,
);
