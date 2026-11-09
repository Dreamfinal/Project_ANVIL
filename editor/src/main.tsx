import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";
import { TEAM } from "./team/mode";
import { installTeamServer } from "./team/server";

// the team web (phase 6): the server's answers come from inside the browser
if (TEAM) installTeamServer();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
