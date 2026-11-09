/** The team web (phase 6): the same editor built with VITE_ANVIL_TEAM=1 — design only, no runs, no
 *  server. Everything the editor asks the server for is answered inside the browser (team/server.ts). */
export const TEAM = import.meta.env.VITE_ANVIL_TEAM === "1";

/** where the files ANVIL keeps in this browser are said to be */
export const TEAM_PLACE = "เบราว์เซอร์นี้";

/** the address of the team web, set by the owner once it is online (shown in "ส่งผังให้ทีม") */
const URL_KEY = "anvil.team.url";
export const teamUrl = () => { try { return localStorage.getItem(URL_KEY) ?? ""; } catch { return ""; } };
export const setTeamUrl = (u: string) => { try { localStorage.setItem(URL_KEY, u.trim()); } catch { /* ignore */ } };

/** the name a team member signs their files with (asked once) */
const ME_KEY = "anvil.team.me";
export const myName = () => { try { return localStorage.getItem(ME_KEY) ?? ""; } catch { return ""; } };
export const setMyName = (n: string) => { try { localStorage.setItem(ME_KEY, n.trim()); } catch { /* ignore */ } };
