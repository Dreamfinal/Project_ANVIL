/** The team web: the same editor built with VITE_ANVIL_TEAM=1. A member joins the owner's team, edits the
 *  owner's flows together through the web and runs them on their own machine (phase 7). The editor's own
 *  calls (checks, files, Agents) are answered inside the browser (team/server.ts). */
export const TEAM = import.meta.env.VITE_ANVIL_TEAM === "1";

/** where the files ANVIL keeps in this browser are said to be */
export const TEAM_PLACE = "เบราว์เซอร์นี้";

/** the address of the team web (shown with a copy button in the owner's "เครื่อง" tab) */
const URL_KEY = "anvil.team.url";
const TEAM_WEB = "https://mute-recipe-fe57.toptop666.workers.dev";
export const teamUrl = () => { try { return localStorage.getItem(URL_KEY) || TEAM_WEB; } catch { return TEAM_WEB; } };
export const setTeamUrl = (u: string) => { try { localStorage.setItem(URL_KEY, u.trim()); } catch { /* ignore */ } };

/** the name a team member signs their files with (asked once) */
const ME_KEY = "anvil.team.me";
export const myName = () => { try { return localStorage.getItem(ME_KEY) ?? ""; } catch { return ""; } };
export const setMyName = (n: string) => { try { localStorage.setItem(ME_KEY, n.trim()); } catch { /* ignore */ } };
