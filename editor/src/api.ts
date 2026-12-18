import { TEAM } from "./team/mode";
import type { BlobRef, CompileResult, ExampleRef, Executor, FileRef, Flow, FlowEdge, FlowNode, PanelBuild, PanelDoc, ValuesDoc } from "./types";

/** an Agent in the library: total = units; every box using it takes one; def = all its work settings */
export type PanelMain = { controls: BlobRef | null; count: number; updated_at: string | null };
/** an Agent as the library's list gives it (phase 7 item 178): no settings, so it cannot be used as them by mistake ·
 *  kind = its def.type · the settings: api.agentsFull, kept by the library hook (useLibrary.ts loadFull) */
export type LibAgentInfo = Omit<LibAgent, "def"> & { kind: string };
/** an Agent with all its settings */
export type LibAgent = { id: string; name: string; category: string; total: number; def: Executor; updated_at: string | null;
  /** the version of its name and settings (the owner's Server): sent back as base with a change of them (item 189 step 2ก) */
  rev?: string;
  /** a copy taken from another factory (phase 7 item 203): that factory's name, shown as "จาก …" */
  from?: string };
/** the list's row of a whole Agent (what the team web's own library and the answers to make / change / copy give) */
export const agentInfo = ({ def, ...a }: LibAgent): LibAgentInfo => ({ ...a, kind: def.type });
/** 🔎 an Agent of another factory (ค้นหาข้ามโรงงาน, phase 7 item 203): only factories the person may open */
export type FarAgent = LibAgentInfo & { factory: string };
/** the boxes of the factory holding each Agent, as the Server has them (its room, or as saved) */
export type AgentBoxes = Record<string, { id: string; label: string }[]>;
/** what ลบ did (phase 7 item 203): skipped = put on a box since the screen looked (the Server asks again right before) */
export type AgentsDeleted = { deleted: string[]; skipped: { id: string; name: string; boxes: string[] }[]; missing: string[]; undo: string | null };

/** the kinds of example file an agent box takes (same list as the server's compile.EXAMPLE_EXT) */
export const EXAMPLE_FILE = /\.(md|txt|pdf|jpe?g|png)$/i;
/** an example's name as stored: no / \ : * ? " < > | and no comma (Codex takes pictures as a comma list) */
export const exampleName = (n: string) => n.replace(/[,/\\:*?"<>|\x00-\x1f]/g, "_").replace(/^[ .]+|[ .]+$/g, "") || "ตัวอย่าง";

/** 💰 of a factory's 🔌 ส่ง API boxes (phase 7 item 250): this month's spending per box, the month's total of every
 *  paid call, the budget (USD) · thb_per_usd only for "≈ บาท" on the screen */
export type ChatMoney = { usd: number; calls: number; stories: number; allowed: boolean };
export type ChatCall = { box: string; job: string; run: string; story: string; model: string; at: string; state: string;
  usd: number; tokens_in: number | null; tokens_out: number | null };
export type ChatUsage = { month: string; budget_usd: number; month_usd: number; thb_per_usd: number;
  boxes: Record<string, ChatMoney>; recent: ChatCall[] };
/** 📝 a story waiting at a วางคำตอบ gate for someone to paste the AI's answer (id = what it waits as) */
export type PasteWaiting = { id: string; run_id: string; story: string; since: string };
/** 🗑 ลบ at a 📝 วางคำตอบ gate (item 252): these stories, or every one waiting said out loud with the stamp of the list
 *  the screen showed (seen): a story that came since is not thrown away unseen. No list is never "all". */
export type PasteDrop = { ids: string[] } | { all: true; seen: string };

/** 📢 a notice from the Server (phase 7 item 208): every approved member sees it in the middle of their screen */
export type Notice = { id: string; text: string; at: string };
export const NOTICE_MAX = 4000;

/** a refused call: the Thai message, plus the Server's code and info when it gave them (e.g. RUNNING + the runs in the way) */
export class ApiError extends Error {
  constructor(message: string, readonly code?: string, readonly info?: unknown) { super(message); }
}

async function refused(res: Response): Promise<ApiError> {
  let msg = `${res.status}`;
  let code: string | undefined;
  let info: unknown;
  try {
    const j = await res.json();
    msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail ?? j);
    code = typeof j.code === "string" ? j.code : undefined;
    info = j.info;
  } catch { /* keep status */ }
  return new ApiError(msg, code, info);
}

async function call<T>(method: string, url: string, body?: unknown, raw?: Blob): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: raw ? { "Content-Type": "application/octet-stream" } : body === undefined ? undefined : { "Content-Type": "application/json" },
    body: raw ?? (body === undefined ? undefined : JSON.stringify(body)),
  });
  if (!res.ok) throw await refused(res);
  return res.json() as Promise<T>;
}

/** a file the Server makes (GET), as bytes; a refusal comes back as ApiError like call() */
async function callFile(url: string): Promise<Blob> {
  const res = await fetch(url);
  if (!res.ok) throw await refused(res);
  return res.blob();
}

/** เส้นท่อ.json (phase 7 item 165): every pipe as the screen last laid it, and the boxes it was laid around.
 *  s = what else it was laid from (a box's ports, a pipe's ends …), n = a box's place, size and port positions. */
export type Laid = { laying: number; nodes: { id: string; s: string; n: number[] }[];
  pipes: { id: string; s: string; pts: number[] | null; hops: number[] }[] };

/** 📄 a document a 📄 box could not fetch (a bot-check page, 403, an error) */
export type DocWanted = { url: string; status: string; note: string; reason?: string; box?: string; flow?: string;
  last_at: string | null; asks: number; filled?: string };
/** one stored version of a document */
export type DocStored = { sha256: string; kind: string; pages: number; version: number; source: string; by: string;
  captured_at: string | null; published_at: string | null; published_from: string | null;
  text_quality: { status: string; note: string; words?: number; thai_fixed?: number } | null; error?: string };

/** 💬 a comment request in the queue (phase 7 item 82): what was asked, the send, the answers */
export type CommentFile = { sha256: string; name: string; size?: number | null; content_type?: string; path?: string };
export type CommentAnswer = { answer_id: string; version: number; kind: "full" | "partial" | "declined"; received_at: string | null;
  responder: string; role: string; text: string; file: CommentFile | null; attribution: string; answered_points: string[];
  unanswered_points: string[]; claim_ids: string[]; recorded_by: string; recorded_at: string | null };
export type CommentRequest = {
  id: string; request_id: string; case_id: string; claim_ids: string[]; status: string; status_code: string; waiting: boolean;
  recipient: Record<string, string> | null; question: string; deadline_at: string | null;
  sent_at: string | null; sent_by: string | null; channel: string | null; proof: { note: string; file: CommentFile | null } | null;
  answers: CommentAnswer[]; note: string | null; flow?: string; box?: string; opened_at: string | null; collected_at: string | null;
  request: { claim?: string; sentence?: string; evidence?: unknown; cutoff_at?: string; if_answered?: string; timezone?: string } | null;
  changed_after_send?: unknown; late: { answer_id: string; version: number; to?: string; packet?: string; why?: string; at: string | null }[];
  history: { at: string | null; by: string; what: string }[] };
/** what each 💬 record sends: a route each (server bodies.CommentSent / CommentAnswer / CommentUnreachable, phase 7
 *  item 136); a key the server does not know is refused */
export type CommentBodies = {
  sent: { channel: string; to?: string; by?: string; at?: string; proof_note?: string; proof_file: CommentFile | null };
  answer: { kind: CommentAnswer["kind"]; responder: string; role?: string; received_at?: string; text?: string;
    file: CommentFile | null; attribution?: string; answered_points?: string[]; unanswered_points?: string[];
    answer_id?: string; claim_ids?: string[] };
  unreachable: { note: string };
};

/** Job counts per state; READ_FAILS = wrong AGENTS.md read receipts, TOOL_FAILS = the AI tool's own commands broke
 *  so no receipt could be written (item 210) · each was retried. */
export type Counts = Partial<Record<"READY" | "CLAIMED" | "DONE" | "FAILED" | "DEAD" | "CANCELLED" | "HELD" | "READ_FAILS" | "QC_FAILS" | "TOOL_FAILS", number>>;
/** who works on what right now (phase 5 D): per box the jobs being worked on (machine, seconds so far),
 *  jobs that finished in the last few seconds, and the machines' names */
/** what the machine says about a job it works on, from the AI tool's log: model · effort · steps taken (web
 *  searches, commands) · the latest step · seconds since the log last grew (quiet) · age of this note (s) */
export type JobProgress = { model?: string; effort?: string; steps?: number; last?: string; quiet?: number; age?: number };
export type LiveJobs = {
  claimed: Record<string, { w: string; s: number; p?: JobProgress }[]>;
  /** ports: the ways out its pieces went (only those pipes show a piece flowing) */
  recent: { id: string; box: string; w: string; ago: number; ports?: string[] }[];
  workers: Record<string, string>;
};
/** 🏭 a factory for the 3D estate (server scene.py): where things stand, with none of their work */
export type ScenePlan = { name: string; edges: FlowEdge[];
  nodes: (Omit<FlowNode, "parent" | "kind" | "executor" | "sticker" | "trigger" | "concurrency" | "ai_lock" | "requires" | "notes" | "on_fail" | "picture_hours"> & {
    kind: "box" | "group" | "gate"; parent?: string | null; work?: { type: Executor["type"]; role: "work" | "qc"; agent: string | null } })[] };
/** ready = jobs waiting for a machine · doing = in hand, over every run of the factory that goes */
export type SceneLive = LiveJobs & { boxes: Record<string, { ready: number; doing: number }> };
/** one box's row of "จำนวนและเป้าหยุด" (phase 7 item 190), each on its own: at_once = no more than this many of its jobs
 *  at once ("Session") · good = go on until it sent this many pieces on ("Output"; a failed job, or one that sends
 *  nothing, does not count). Its "Input" (take: start this many jobs, then take no more) is gone since item 207. */
export type BoxLimit = { at_once?: number; good?: number };
/** how much goes into the run (once "Input" / "รับเข้าไม่เกิน"), said out loud: with new pieces, the sets of them
 *  ({ n: 1 } = "ส่งครั้งเดียว", all = "ส่งซ้ำ" on and on until a stop target, phase 7 item 207) · else the waiting pieces
 *  taken (all = every piece that waits now) */
export type Feed = { n: number } | { all: true };
/** failed = jobs that gave up for good (phase 7 item 233) · store = pieces into one 📥 store of the flow (item 239; label
 *  = its name, given back by the Server): ways to stop that may never come, the run goes on until one does */
export type StopTargets = { results?: number; tokens?: number; minutes?: number; failed?: number;
  store?: { gate: string; n: number; label?: string } };
/** what the run window's "จำนวนและเป้าหยุด" sends (server bodies.RunLimits): at_once = jobs of the run at once, all
 *  boxes together · boxes = box id → its row (a run of one factory only) · stop / how = when the whole run stops */
export type RunLimits = { at_once: number; feed: Feed; boxes?: Record<string, BoxLimit>; stop: StopTargets; how: "finish" | "now";
  /** "ทำงานไปเรื่อยๆ จนกว่าจะกดหยุดเอง" (phase 7 item 234) · gap = the wait before each next round, drawn in min–max minutes */
  loop?: true; gap?: { min: number; max: number };
  /** "⏰ เว้นระยะ" (phase 7 item 243): in every way of running, one piece (or set) goes in, then a wait drawn in min–max
   *  minutes before the next */
  pace?: { min: number; max: number } };
/** a run of "ทำงานไปเรื่อยๆ" as the run bar shows it (queue._loop_view): going = the next round comes by itself ·
 *  next_run = it has started (the bar goes on to it) · end = why the chain ended · error = why a round could not start */
export type LoopView = { chain: string; round: number; going: boolean; gap?: { min: number; max: number }; next_at?: string;
  next_run?: string; end?: string; error?: string; wait_minutes?: number };
/** a run with limits as the run bar shows it (queue._series_view) */
export type SeriesView = { conc: number; total: number | null; launched: number; finished: number;
  targets: StopTargets; how: "finish" | "now"; results: number; tokens: number; minutes: number;
  /** pieces into the store of targets.store so far (phase 7 item 239) */
  stored?: number;
  /** what waited: taken so far, and how many in all (null = all that wait) */
  waiting?: boolean; taken?: number; pieces?: number | null;
  /** "📡 เฝ้ากล่อง" (phase 7 item 172): the run keeps taking what comes to its boxes */
  wait?: boolean;
  /** "⏰ เว้นระยะ" (phase 7 item 243): the wait asked for · next_in = when the next piece goes in (pace_minutes drawn) */
  pace?: { min: number; max: number }; next_in?: string; pace_minutes?: number;
  /** the boxes' rows, with what each did so far: started, sent on (made), being worked on (running) · gave_up = a first
   *  box short of its "Output" stopped trying after this many jobs in a row sent nothing on (phase 7 item 197) */
  boxes?: Record<string, BoxLimit & { label: string; started: number; made: number; running: number; gave_up?: number }> };
export type ViewLink = { on: false } | { on: true; key: string; created_at: string; last_seen: string | null };
/** what the run dialog sends besides the inputs */
export type RunSettings = {
  /** "จำนวนและเป้าหยุด" (phase 7 item 190); missing: one plain run, everything at once (▾ รันเร็ว of an inbox) */
  limits?: RunLimits;
  /** from–to boxes ("กล่องเดียว": from = to), "รันเฉพาะกรุ๊ป" (phase 7 item 101): the boxes of one group with its name,
   *  or "หลายกล่อง" (phase 7 item 131): the boxes ticked, only those run */
  range?: { from: string; to: string } | { boxes: string[]; label: string } | { boxes: string[] };
  workers?: string[];
  /** "เอาของที่รออยู่": take what other factories sent while this one was not running */
  inbox?: boolean;
  /** phase 7 10F "ทำต่อของที่คาอยู่": first = in front of the first box of the range, all = anywhere in the factory */
  take?: "first" | "all";
  /** phase 7 10F "หลายโรงงาน / ทุกโรงงาน": the other factories run with this one, as a group */
  factories?: string[];
  /** the AI model / effort every AI box of this run uses (missing = each box's own setting) */
  ai?: { provider?: string; model?: string; effort?: string };
  /** "กล่องไหนรันเครื่องไหน" (the owner, or a 🛡 แอดมิน on the team web): box id → the machines it runs on (a team
   *  member's machine too) · on the team web, workers or box_workers = the แอดมิน's run on the machines picked */
  box_workers?: Record<string, string[]>;
  /** with take: only these waiting pieces (ids from "⏳ รอทำ"), the run window's "🎯 โหมดโฟกัส" (phase 7 item 104) */
  pick?: string[];
  /** "📡 เฝ้ากล่อง" (was "⏳ รอรับงาน", phase 7 item 172): with take "first" and a stop target, the run waits for what comes to its boxes */
  wait?: true;
};
/** phase 7 10C: a factory and the inboxes (receive gates) other factories can send to */
export type FactoryInfo = { name: string; inboxes: { id: string; label: string; format: string | null; autostart: boolean }[] };
export type FactoryLink = { from: string; gate: string; label: string; to: string; inbox: string; inbox_label: string | null; ok: boolean };
/** a saved run setting ("แบบการรัน") of a flow */
export type RunPreset = { id: string; name: string; settings: SavedRun };
export type SavedRun = { perSet: number;
  /** "จำนวนและเป้าหยุด" (phase 7 item 190): "Session" = jobs of the run at once · caps = the rows of the boxes · stOut =
   *  "Output" of the whole run (screen names since 27 Nov 2026). Part 2 "ของที่จะทำ" (phase 7 item 207, owner 28 Nov 2026:
   *  "งงชิบหาย ตัด input ออก"): repeat = new pieces "ส่งซ้ำไปเรื่อยๆ จนถึงเป้าหยุด" (false = "ส่งครั้งเดียว") · feedOn /
   *  feedN = the waiting pieces taken, "หยิบ n ชิ้น" (feedOn false = all of them) */
  atOnce: number; repeat: boolean; feedOn: boolean; feedN: number; caps?: Record<string, BoxLimit>;
  stOut: boolean; nOut: number; stTok: boolean; nTok: number; stTime: boolean; nTime: number; how: "finish" | "now";
  /** "งานพังครบ n งาน" (phase 7 item 233): missing in a setting saved before = off */
  stFail?: boolean; nFail?: number;
  /** "มีของเข้ากล่องเก็บของ [กล่อง] ครบ n ชิ้น" (phase 7 item 239): missing = off */
  stStore?: boolean; storeGate?: string; nStore?: number;
  /** "ทำงานไปเรื่อยๆ" and its wait between rounds, min–max minutes (phase 7 item 234): missing = off */
  loop?: boolean; gapOn?: boolean; gapMin?: number; gapMax?: number;
  /** "⏰ เว้นระยะ" before each next piece, min–max minutes (phase 7 item 243): missing = off */
  paceOn?: boolean; paceMin?: number; paceMax?: number;
  /** "กล่องเดียว" (from = to); a saved run from before item 131 may have from–to of two boxes (ตั้งแต่…ถึง…) */
  from?: string; to?: string;
  /** "รันเฉพาะกรุ๊ป" (phase 7 item 101): the group node picked; its boxes are worked out when it runs */
  group?: string;
  /** "หลายกล่อง" (phase 7 item 131, owner 18 Nov 2026: "ติ๊กว่า 1 3 5 มันก็จะรันกล่อง 1 3 5"): the boxes ticked */
  boxes?: string[];
  /** what the run works on (phase 7 item 172): what waits · new pieces · both · 📡 เฝ้ากล่อง. Missing (saved before):
   *  new pieces, as ▾ ran them then */
  src?: "stock" | "new" | "both" | "wait";
  /** blank envelopes put into the first box with an in-port, said by hand (phase 7 item 172: never put in by itself) */
  blanks?: number };
/** average / lowest / highest over n values (sum: tokens only) */
export type Stat = { avg: number; min: number; max: number; n: number; sum?: number };
/** golden triangle of one box: time and tokens of finished jobs, scores QC gave to its pieces (score),
 *  scores a QC box gave (given), and what failed tries cost (wasted) */
export type BoxStats = { seconds?: Stat | null; tokens?: Stat | null; score?: Stat | null; given?: Stat | null;
  /** pieces of this box that the next (QC) box checked, and how many it threw out ("งานเสีย": score under 50) */
  checked?: { n: number; failed: number };
  wasted?: { tries: number; seconds: number; tokens: number } };
/** one box's numbers in one run (phase 7 item 77, server queue.box_rounds): n = the run's number in the flow */
export type BoxRoundJob = { id: string; at: string | null; status: string; seconds: number | null; tokens: number | null;
  given: number | null; score: number | null };
export type BoxRound = { run_id: string; n: number | null; at: string | null; jobs: number;
  seconds: number | null; seconds_sum: number | null; tokens: number | null; tokens_sum: number | null;
  score: number | null; given: number | null; wasted?: { tries: number; seconds: number; tokens: number };
  list: BoxRoundJob[]; more: number };
export type Metrics = { seconds: number | null; tokens: number | null };
export type ReadCheck = { box: string; label: string; passed: number; wrong: number; last_wrong: string | null };
/** the read test window's view of its job (server api._read_test_view) */
export type ReadTestView = {
  state: string; status: string | null; tries: number; max_tries: number;
  session: { w: string; s: number; p?: JobProgress; name: string } | null;
  avg: number | null; ai: { provider?: string; model?: string; effort?: string } | null;
  waiting: string | null; summary: string | null; error: string | null; rolls: string[];
};
export type RunStatus = {
  run_id: string; version_id: string; name: string; state: "running" | "waiting" | "finished" | "cancelled" | "stopping" | "stopped";
  live?: LiveJobs; series?: SeriesView; stop?: { why: string; how: "finish" | "now" }; loop?: LoopView;
  range?: { from: string; to: string | null; out_of_range: number; group?: string; boxes?: number }; workers?: string[];
  /** phase 7 10F: the other factories' runs started with this one · pieces taken from what waited */
  group?: { flow: string; run_id: string; state: "running" | "stopped" | "cancelled" | "finished" }[]; taken?: number;
  /** phase 7 item 5: started by a team member (runs only on their machine, their Codex quota) */
  /** machine = that member has set up a receiving machine at all (false: the installer comes first) */
  by?: { member_id: string; name: string; machine?: boolean };
  /** 🛡 started by a แอดมิน on the machines they picked (the machines' quota, not theirs) */
  by_admin?: { member_id: string; name: string };
  /** team web only: the member's own machine, and whether this run is theirs */
  my_worker?: { name: string; online: boolean } | null; mine?: boolean;
  created_at: string; inputs: number; jobs: Counts; boxes: Record<string, Counts & { label: string }>;
  /** seconds from the start of the run to now (still going) or to its last job (older Servers: missing) */
  elapsed?: number;
  gates: Record<string, { label: string; type: string; held: number; light: "green" | "red"; detail: string; open?: boolean }>;
  edges: Record<string, number>; results: number; dropped: number; waiting_joins: number;
  errors?: { box: string; label: string; status: string; error: string; log?: LogRef | null;
    /** phase 7 item 116: after how many tries it gave up, and where its files went (older Servers: missing) */
    job_id?: string; trace?: string; tries?: number; max?: number; went?: FailedWent }[];
  /** jobs that failed a try and go again: the try that comes next and why the last one failed (phase 7 item 116) */
  retrying?: { box: string; label: string; job_id: string; trace?: string; doing: boolean; try: number; max: number; error: string; on_fail?: string }[];
  /** boxes with queued jobs that no machine online can take, and what is missing (py:<name> = a Python package) */
  waiting_for?: { box: string; label: string; missing: string[]; machines: number }[];
  stats?: Record<string, BoxStats>;
};
/** where the files of a job that gave up went (phase 7 item 116): port null = the box has no ⚠ ทางของงานพัง, they
 *  stay with the failed job · to = what the Server has done with each piece: kept in a store (packet = the piece to
 *  open there), sent on to a box or gate, or left at the box for a box outside the run */
export type FailedWent = { port: string | null; port_name?: string;
  to?: { kind: "store" | "box" | "gate" | "here"; node: string; label: string; packet: string }[] };
/** log.txt of one try of a job: what the script or agent printed */
export type LogRef = { attempt: number; ok: boolean; sha256: string; size: number; truncated: boolean; at: string | null };
/** what each random control of a box's panel rolled in a run (counts), against what was set (% shares) */
export type BoxRolls = { box: string; label: string; jobs: number;
  controls: { id: string; name: string; type: string; set: Record<string, number>; counts: Record<string, number> }[] };
/** 📍 where a piece of a run is now (owner 26 Nov 2026: "ตอนที่รันจบ ชิ้นงานแต่ละชิ้นคาอยู่กล่องไหน"), one row per story and
 *  place: n = ชิ้นที่ (0 = not known) · groups = the groups the box sits in, outermost first · to = the boxes it waits for */
export type WhereKind = "failed" | "held" | "cancelled" | "doing" | "queued" | "join" | "gate" | "parked" | "sent" | "store" | "result";
export type WherePiece = { n: number; trace: string | null; flow: string; run_id: string; node: string; label: string;
  groups: { id: string; label: string }[]; kind: WhereKind; count: number; to: string[]; why?: string; port?: string };
export type RunWhere = { pieces: WherePiece[]; more: number };
/** a place on the board to go to: a box (node) of a factory, from a run of it (📍 ชิ้นงานอยู่ที่ไหน, 🧭 ดูเส้นทาง) */
export type PieceAt = { flow: string; run_id: string; node: string; label: string };
type FileItem = { name: string; sha256: string; size: number };
/** 🧭 ดูเส้นทาง (phase 7 item 200, server lineage.py): the way one piece came, first station first. data = the
 *  piece's data as JSON text (cut at 4000 characters: data_cut) · blob_run = the run its files are read through */
export type PathStep =
  | { kind: "start"; flow: string; run_id: string | null; gate: string | null; items: FileItem[]; data: string; data_cut: boolean;
      blob_run: string | null; trace: string | null; packet: string; saved?: boolean }
  | { kind: "box"; flow: string; run_id: string; run_at: string | null; box: string; label: string; job_id: string; trace: string | null;
      status: string; attempt: number; max_attempts: number; round: number; metrics: Metrics | null; finished_at: string | null;
      error: string | null; log: LogRef | null; packet: string; out_port: string | null; on_fail: boolean;
      items: FileItem[]; data: string; data_cut: boolean; got_items: FileItem[]; got_port: string | null;
      side: { packet: string; port: string; missing: boolean; from?: string; items?: FileItem[] }[]; side_more: number; blob_run: string;
      /** item 255: read from the way kept with a 🗄 Backup / 📥 กล่องเก็บของ copy (its run was cleared away) */
      saved?: boolean }
  /** came from another factory (found: which piece is known · hidden: not opened to you) or imported by hand */
  | { kind: "cross"; flow: string; inbox: string; from_flow: string; send_gate: string; imported: boolean; by?: string;
      file_items: FileItem[]; blob_run: string | null; found: boolean; hidden?: boolean; saved?: boolean }
  | { kind: "gone"; flow: string; why: string }
  /** item 258: an answer a person pasted at a 📝 วางคำตอบ gate (by), made from the piece that waited there (the step before) */
  | { kind: "paste"; flow: string; run_id: string | null; gate: string; by: string; items: FileItem[]; data: string; data_cut: boolean;
      blob_run: string | null; packet: string; saved?: boolean }
  /** item 255: the steps before this one are the way saved when the piece went into label (at), its runs cleared since */
  | { kind: "saved"; flow: string; label: string; at: string | null };
export type PiecePath = { run_id: string; packet: string; steps: PathStep[]; cut: boolean;
  total: { stations: number; factories: number; again: number; tokens: number; seconds: number };
  /** from the 📦 window, a job not done yet: the walk is of the piece it got (server lineage.stock_path) */
  note?: string };
/** 🌳 Family tree (phase 7 item 270, server lineage.family_tree): a piece's family from where it started, every piece
 *  made of it, across factories. A node = one piece as a station made it (copies counted in `copies`); `children` are
 *  node ids (a pair's piece is under each parent: also_from) · places = where its copies stopped / the job not done
 *  with it · again > 0 = the station did it again (a redo), not a split · here = the piece the tree was asked from */
export type TreeState = "wait" | "work" | "fail" | "end" | "stop" | "gone" | "sent";
export type TreeNode = { id: number; parent: number | null; also_from: number[]; children: number[]; flow: string;
  run_id: string | null; packet: string; label: string; port: string; title: string; copies: number;
  places: { text: string; state: TreeState; n: number }[]; made_by: string; again: number; here: boolean };
export type FamilyTree = { root: number; nodes: TreeNode[]; cut: boolean;
  summary: { nodes: number; factories: number; splits: number; again: number; states: Partial<Record<TreeState, number>> } };
export type BoxLogs = { box: string; label: string; total: number; jobs: { job_id: string; trace: string; status: string; logs: LogRef[] }[] };
export type BoxPiece = ResultItem & { box: string; out_port: string; scored_by: string | null; at: string | null;
  /** the files the job that made this piece got (to show what the box itself added) */
  input_items: { name: string; sha256: string; size: number }[] };
/** blank: a blank envelope on purpose (no file, no text); the Server refuses one that does not say so (phase 7 item 172) */
export type RunInput = { box: string; port: string; items?: { name: string; sha256: string; size: number }[]; data?: unknown; blank?: true };
/** phase 7 10F: a row of the left tab's project list */
/** what deleting a factory takes away (the question before it) */
export type DeleteInfo = { name: string; running: number; in_the_way: RunInTheWay[]; pieces: number; runs: number; notes: number; waiting: number;
  people: string[]; team: boolean; senders: string[]; scheduled: boolean; folder: string };
/** phase 7 item 161: a run that keeps a factory from being deleted or renamed, and whose it is ("รอบของ Big (ลบออกจากทีมแล้ว …)") */
export type RunInTheWay = { run_id: string; jobs: number; who: string; created_at: string };
/** the runs in the way, from a refused delete / rename (code RUNNING) */
export const runsInTheWay = (e: unknown): RunInTheWay[] =>
  e instanceof ApiError && e.code === "RUNNING" ? ((e.info as { in_the_way?: RunInTheWay[] } | null)?.in_the_way ?? []) : [];
export type ProjectRow = { name: string; missing: boolean; team: boolean; running: boolean;
  /** ⏸ switched off (phase 7 item 251): no run of it starts, its jobs are not taken, the Server does not look at it */
  off: boolean;
  people: { name: string; side: string; color: string }[]; sends: string[];
  /** a member made it from the team web (+ โรงงานใหม่) */
  made_by?: string | null };
/** 🗂 a group of the left tab's project list (phase 7 item 164): its projects top first. A project in no group is
 *  listed under NO_GROUP. The owner arranges them; the team sees the groups of what is opened to it. */
export type ProjectGroup = { name: string; projects: string[] };
export const NO_GROUP = "ไม่มีกลุ่ม";
/** phase 7 10E: work sitting at a box over every run · here = finished pieces / results sitting there ·
 *  held = pieces of a stopped run not worked on yet · ready = what "▶" on the box would work on now */
/** release: 📥 กล่องเก็บของ only, what "ปล่อยออก" sends along its pipe (phase 7 item 49) */
/** here = one per pipe copy · files (phase 7 item 185) = one per piece, however many pipes it waits on: what the screen
 *  counts (Big 20 Nov 2026: "งานมันมี 7งาน แต่มันแบ๊คอัพไปได้แค่ 4งาน" was 4 pieces, 3 of them on 2 pipes) */
/** 🗂 ตู้เอกสาร (phase 7 item 256, cabinet.shown): what waits in it by topic of its Note, what matches none, what it
 *  sent that the other factory has not started (null = not counted: its way out closed or not piped to a send gate) */
export type CabinetInfo = { counts: { name: string; n: number }[]; other: number; kept: number; pending: number | null;
  /** pieces whose field the Server has not read yet: they stand last until it has */
  unread?: number;
  room: number; open?: boolean; target?: string; problems: string[]; no_note: boolean };
export type StockBox = { here: number; files?: number; held: number; ready: number; release?: number; short?: number;
  cabinet?: CabinetInfo;
  /** 📋 a 🎫 จองคิว gate that keeps its list (phase 7 item 262): how many it has, how many no one took yet, since when */
  list?: { n: number; free: number; at: string | null };
  /** behind an AND gate ready counts one per story (one job): the pieces those are, sent only when more than ready
   *  (owner 1 Dec 2026: "รอ 2 ชิ้น" at 5.2 ทำรีพอท, 3 pieces in its list) */
  ready_pieces?: number;
  /** at a gate that chooses the way (🛢 ถังจำ / IF): pieces waiting for it to look, counted here once */
  check?: number;
  /** at a box behind such a gate: {gate: n} that may come through it ("▶" here takes them through the gate) */
  checks?: Record<string, number> };
/** what sits at a box, one per piece (a Server before item 185 sends no files: one per pipe copy) */
export const sitting = (b?: StockBox) => (b ? (b.files ?? b.here) + b.held : 0);
/** what "▶" on this box would take: ready, and what waits at a check in front of it (phase 7 item 114) */
export const runnable = (b?: StockBox) => (b?.ready ?? 0) + Object.values(b?.checks ?? {}).reduce((a, x) => a + x, 0);
/** what a group's run would take: ready at its boxes, and what waits at each check in front of them once */
export const runnableAll = (bs: (StockBox | undefined)[]) => {
  const at: Record<string, number> = {};
  for (const b of bs) for (const [g, n] of Object.entries(b?.checks ?? {})) at[g] = Math.max(at[g] ?? 0, n);
  return bs.reduce((a, b) => a + (b?.ready ?? 0), 0) + Object.values(at).reduce((a, x) => a + x, 0);
};
/** 📝 a Note of a factory (phase 7 item 17): free text the Agents of the boxes it is stuck on read before every job */
export type NoteDoc = { id: string; name: string; text: string; rev: number; at: string | null; by: string };
export type NoteVersion = { id: string; rev: number; text: string; by: string; at: string | null };
/** kind: on = finished, waits for the boxes in `to` · result = came out of the flow's end · held = not worked on yet ·
 *  inbox = another factory sent it, it waits in this 📥 ช่องรับ (trace "": it gets its story id when a run takes it) */
/** a piece's name on screen: its folder, then its story id ("ข่าว 12860144 · เรื่อง b284ea"). Owner 3 Dec 2026: what
 *  ↩ คืนที่เดิม put back must be seen to be "ข่าวเดิม" in 🎯 โหมดโฟกัส. A folder that is a number is the news factories'
 *  news number (ANVIL itself knows no news): any other folder name shows as 📁. A piece another factory sent has no
 *  story id here until a run takes it. */
export const pieceName = (p: StockPiece) => [p.folder ? (/^\d+$/.test(p.folder) ? `ข่าว ${p.folder}` : `📁 ${p.folder}`) : "",
  p.trace ? `เรื่อง ${p.trace.slice(-6)}` : ""].filter(Boolean).join(" · ");

export type StockPiece = { id: string; kind: "on" | "result" | "held" | "waiting" | "kept" | "backup" | "inbox"; run_id: string; trace: string;
  /** waiting for a box: the box it came from */
  from?: string | null;
  /** sent by another factory (or imported by hand): which factory · which send gate, or how it was imported */
  sender?: string | null;
  items: { name: string; sha256: string; size: number }[]; data: unknown; metrics?: Metrics | null; score?: number | null;
  out_port: string | null; to: string[]; input_items: { name: string; sha256: string; size: number }[]; at: string | null; by?: string;
  /** 🧭 ดูเส้นทาง (phase 7 item 200) is asked through this run: a copy kept in a store has no run of its own */
  path_run?: string | null;
  /** in a 📥 กล่องเก็บของ by "ดูด" / "ก๊อปปี้" (phase 7 item 53), not by a run */
  copy?: boolean;
  /** a copy: the story it was copied from (the copy has a story id of its own) */
  copy_of?: string;
  /** a copy in a 🗄 กล่อง Backup (phase 7 item 163): where it was copied from, where "↩ คืนที่เดิม" puts it back
   *  (none: that box or its way out is no longer in the flow) */
  home?: { node: string; label: string; port: string };
  /** a failed piece kept in a 📥 กล่องเก็บของ (phase 7 item 173): the box "↻ ทำใหม่" sends it back to, or why it cannot ·
   *  a piece held there on purpose (item 196): the boxes its story passed before the one it came out of, for the owner
   *  to pick (suggest = the one that box already sends back to) */
  redo?: { box: string; label: string } | { why: string } | { choices: { box: string; label: string }[]; suggest: string | null };
  /** phase 7 item 185: the ids of this piece (one per pipe it waits on: one row, every action takes all of them) */
  ids?: string[];
  /** how many pipes it waits on (ids.length) */
  ways?: number;
  /** the backup boxes that keep a copy of it (none: deleting it leaves no copy anywhere) */
  backed_up?: string[];
  /** put back from a backup box: from which, by whom, when */
  restored?: { from: string; by: string; at: string | null };
  /** the folder its files go in (data.folder: เฝ้า 3 sends the news number, "12860144") */
  folder?: string;
  /** a copy in a backup box: ready = ↩ puts it back · there = its piece still sits at home (waits_for: the boxes it
   *  still waits for) · gone = that place is no longer in the flow · leaving = put back with "ลบสำเนา": goes once
   *  that piece went on · kept_back: put back, then that piece was thrown away, so this copy stayed */
  state?: "ready" | "there" | "gone" | "leaving"; waits_for?: string[]; kept_back?: boolean;
  /** why a gate sent it this way, in words from the Server (stock.claim_none_why: a 🎫 จองคิว's "หมดคิว") */
  why?: string };
/** the ids an action on this row takes (every pipe copy of the piece) */
export const idsOf = (p: StockPiece) => p.ids ?? [p.id];
/** 🕘 one line of what was done at a box (phase 7 item 185): act by whom, how many, with which other box ·
 *  here = done to this box's pieces (else: something put into or taken from it elsewhere) */
/** 📋 the list a 🎫 จองคิว gate keeps (phase 7 item 266): n = how many, free = not handed out within the days set ·
 *  items in order (the first LIST_SHOWN), more = how many past those · no_key = the item has no value to tell it by */
export type ClaimListView = { n: number; free: number; at: string | null; more: number;
  items: { n: number; label: string; key: string; taken: boolean; no_key: boolean }[] };
export type StockLog = { at: string; by: string; act: "backup" | "restore" | "delete" | "copy" | "pull" | "redo" | "clear" | "list_clear"; n: number;
  other?: string; here: boolean };
export type ResultItem = { packet: string; trace: string; port: string; items: { name: string; sha256: string; size: number }[]; data: unknown;
  metrics?: Metrics | null; score?: number | null;
  /** from a box with the internet switch on: the links its agent used (null = it wrote none) */
  internet?: boolean; sources?: { sha256: string; size: number } | null };
/** py = Python packages (import names) the machine has, e.g. PIL */
export type WorkerInfo = { worker_id: string; name: string; tags: string[]; py: string[]; slots: number; busy: number; online: boolean; last_seen: string | null;
  /** approved = may take work (false: waiting for the owner); local = registered from the server's own machine */
  approved: boolean; paused: boolean; local: boolean; created_at: string | null;
  /** a team member's machine (phase 7 item 2): it only works on runs that member starts */
  member?: { member_id: string; name: string } };
/** a member's right, set by the owner only: 🛡 admin = edit + ▶ รัน on the machines picked (the Server's too) */
export type MemberRole = "admin" | "edit" | "view";
export const ROLE_LABEL: Record<MemberRole, string> = { admin: "🛡 แอดมิน (เลือกเครื่องที่รันได้)", edit: "แก้และรันได้", view: "ดูอย่างเดียว" };
/** the role takes in "edit" (admin does too) */
export const canEdit = (role: string | null | undefined) => role === "edit" || role === "admin";
/** phase 7 item 2: a request from the team web, or a member the owner let in */
export type MemberInfo = { member_id: string; name: string; code: string; status: "pending" | "approved" | "suspended";
  role: MemberRole; created_at: string; approved_at: string | null; last_seen: string | null; online: boolean;
  worker: { worker_id: string; name: string; online: boolean; slots: number; tools: string[];
    /** phase 7 item 130: "old" = ⟳ อัพเดท loads the newer files · "reinstall" = the member installs once more */
    kit?: "current" | "old" | "reinstall"; updating?: boolean } | null;
  /** phase 7 item 5: the runs they started from the team web, newest first (up to 3) */
  runs?: { run_id: string; name: string; created_at: string; cancelled: boolean }[];
  /** phase 7 item 161: their runs not finished, cancelled when they are taken off the list */
  open_runs?: number;
  /** 🧰 phase 7 item 189 step 5ข: their AI tool, one key per machine (old = below latest) */
  tool?: { latest: string; old: boolean;
    keys: { id: string; version: string | null; old: boolean; last_seen: string | null; created_at: string | null }[] } };
export type WorkersState = { workers: WorkerInfo[]; local: { running: boolean; slots: number; pid: number | null; name: string };
  /** team web, 🛡 แอดมิน only (/api/team/workers): the member's own machine */
  mine?: string | null };
/** phase 5 B: a backup zip in data/backups (auto = once a day, manual = the button, before-restore = made by a restore) */
export type BackupInfo = { name: string; path: string; size: number; kind: "auto" | "manual" | "before-restore" | "?";
  created_at: string | null; flows: number | null; blobs: number | null; runs: number | null };
/** 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237): base + secret = the link anyone who has it may open ·
 *  page = the factory's own .html it shows (null: ANVIL's plain list of files) */
export type ReadLink = { gate: string; secret: string; page: { name: string; sha256: string } | null; made_at: string | null };
export type ReadLinks = { base: string; links: ReadLink[] };
/** phase 5 C1/C6: the Cloudflare tunnel and the signed address row in the Google Sheet */
export type Gateway = { open: boolean; status: "off" | "starting" | "ready" | "unreachable" | "error"; url: string | null;
  since: string | null; error: string | null; google: boolean; cloudflared: boolean;
  sheet: { ok: boolean | null; at: string | null; error: string | null; status?: string; expires_at?: string } };
export type Backups = { dir: string; every_hours: number; keep_auto: number; backups: BackupInfo[] };
/** how readable a panel is (server panel.panel_health): score 100 = every control readable, explained, with examples */
export type PanelHealth = { count: number; score: number; groups: number; max_groups: number; problems: number;
  names_ok: number; help_ok: number; examples_ok: number; alike?: number;
  samples: Record<"names" | "help" | "examples", { id: string; name: string; why: string }[]>
    & { alike?: { id: string; name: string; why: string }[] } };
export type ImproveJob = { status: string; tries: number; wrong: number; error: string | null };

/** a project = one folder (server projects.py): this machine's list, and what a folder holds */
export type ProjectItem = { name: string; path: string; opened_at: string | null; missing: boolean; boxes: number | null;
  saved_at: string | null; error?: string; /** opened to the team (phase 7 item 3) */ team?: boolean };
export type ProjectsList = { root: string; projects: ProjectItem[]; legacy: string[]; local: boolean };
/** the folder's fingerprint: files ANVIL keeps there (path → last change), to notice other programs' edits */
export type FolderStamp = { stamp: string; files: Record<string, string> };
export type ProjectLoad = FolderStamp & { flow: Flow; path: string; warnings: string[]; changed: string[]; synced: number;
  /** phase 7 item 6: edited together with the team (owner's ANVIL) · opened from the owner's machine (team web) */
  team?: boolean; live?: boolean; live_base?: Flow | null };
export type ProjectCheck = { name: string; id: string | null; saved_at: string | null; path: string; boxes: number; edges: number;
  agents: number; panels: { box: string; count: number }[]; presets: number; schedule_active: boolean; clocks: number;
  missing: string[]; known: string | null; other_machine: boolean; name_ok: boolean;
  conflict: { path: string; same_id: boolean; missing: boolean; legacy?: boolean } | null };
export type FsList = { path: string; parent: string | null; is_project: boolean; places: { label: string; path: string }[];
  dirs: { name: string; path: string; project: { name: string; boxes: number | null } | null }[] };
export type SaveResult = { saved: string; ok: boolean; stamp?: string; files?: Record<string, string>; path?: string };
/** a save refused because another program changed the folder since we read it */
export class ChangedOutside extends Error {
  constructor(public now: FolderStamp) { super("ไฟล์ในโฟลเดอร์ถูกแก้จากข้างนอก"); }
}
const q = encodeURIComponent;
/** which pieces (server anvil/bodies.py Pick, phase 7 item 122): these ids, or every one that can go said out loud.
 *  There is no "left out = all": the Server refuses a body with neither (owner 17 Nov 2026: "ออกแบบ API ให้ใช้ผิดได้ยาก"). */
export type Pick = { ids: string[] } | { all: true };
export const ALL: Pick = { all: true };
/** ⏸ / ▶ many factories at once (phase 7 item 251): these names (a 🗂 group is its names), or every factory the
 *  page lists, said as ALL_FACTORIES. Never "all" by leaving the names out. */
export type FactoryPick = { names: string[] } | { all: true };
export const ALL_FACTORIES: FactoryPick = { all: true };
/** what was switched, and what was not (a run of it still going: stop it first) */
export type PowerResult = { on: boolean; done: string[]; refused: { name: string; message: string; runs: string[] }[] };

export const projectsApi = {
  list: () => call<ProjectsList>("GET", "/api/projects"),
  /** 🗂 จัดกลุ่มโปรเจกต์: the whole layout at once ([] = no groups); the owner only */
  saveGroups: (groups: ProjectGroup[]) => call<{ groups: ProjectGroup[] }>("POST", "/api/projects/groups", { groups }),
  create: (name: string, root: string, copy_from?: string) =>
    call<{ name: string; path: string }>("POST", "/api/projects", { name, ...(root ? { root } : {}), ...(copy_from ? { copy_from } : {}) }),
  inspect: (path: string) => call<{ project: ProjectCheck | null; path: string }>("POST", "/api/projects/inspect", { path }),
  open: (path: string, mode: "open" | "replace" | "new", new_name?: string) =>
    call<{ name: string; other_machine: boolean }>("POST", "/api/projects/open", { path, mode, new_name }),
  load: (name: string) => call<ProjectLoad>("GET", `/api/projects/${q(name)}/load`),
  stamp: (name: string) => call<FolderStamp & { team?: boolean }>("GET", `/api/projects/${q(name)}/stamp`),
  rename: (name: string, new_name: string, folder: boolean) =>
    call<FolderStamp & { name: string; path: string }>("POST", `/api/projects/${q(name)}/rename`, { new_name, folder }),
  /** ⏸ ปิดโรงงาน (on false) / ▶ เปิดโรงงาน (on true), phase 7 item 251. Off is refused while a run of it goes. */
  power: (name: string, on: boolean) => call<{ name: string; on: boolean }>("POST", `/api/projects/${q(name)}/power`, { on }),
  /** ⏸ / ▶ เปิดปิดโรงงาน: every one, a group, or these, at once (each with a run still going stays on: refused) */
  powerMany: (pick: FactoryPick, on: boolean) => call<PowerResult>("POST", "/api/projects/power", { on, ...pick }),
  reveal: (name: string) => call<{ opened: string }>("POST", `/api/projects/${q(name)}/reveal`),
  forget: (name: string) => call<{ removed: string }>("DELETE", `/api/projects/${q(name)}`),
  /** ลบโรงงาน: dry = only what it would take away; else the folder goes to the Recycle Bin. dry is said both ways
   *  (phase 7 item 134): an empty body is refused, it no longer deletes */
  deleteInfo: (name: string) => call<DeleteInfo>("POST", `/api/projects/${q(name)}/delete`, { dry: true }),
  deleteProject: (name: string) => call<{ deleted: string; trash: string; inbox_dropped: number }>("POST", `/api/projects/${q(name)}/delete`, { dry: false }),
  /** phase 7 item 7: ประวัติการแก้, and going back to a point (dry = only what would change) */
  edits: (name: string) => call<{ entries: EditEntry[]; points: EditPoint[]; slots?: number }>("GET", `/api/projects/${q(name)}/edits`),
  restore: (name: string, point: string, dry: boolean) =>
    call<{ changes: string[]; n: number; restored: boolean; before?: string; live?: boolean }>("POST", `/api/projects/${q(name)}/edits/${point}/restore`, { dry }),
  /** 💾 ช่องบันทึก (phase 7 item 107): kept until a person deletes it */
  saveSlot: (name: string, n: number, label: string) =>
    call<{ slot: number; id: string; at: string; label: string }>("POST", `/api/projects/${q(name)}/slots/${n}`, { label }),
  deleteSlot: (name: string, n: number) => call<{ slot: number; deleted: boolean }>("DELETE", `/api/projects/${q(name)}/slots/${n}`),
  /** phase 7 item 3: open a flow to approved team members (or close it) */
  setTeam: (name: string, open: boolean) => call<{ name: string; team: boolean }>("POST", `/api/projects/${q(name)}/team`, { open }),
  migrate: () => call<{ moved: { name: string; path: string }[]; failed: { name: string; error: string }[]; root: string }>("POST", "/api/projects/migrate", {}),
  fs: (path?: string) => call<FsList>("GET", `/api/fs${path ? `?path=${q(path)}` : ""}`),
  zipUrl: (name: string) => `/api/projects/${q(name)}/zip`,
  /** a control panel's own autosave, straight into the folder (was = the fingerprint before writing) */
  savePanel: (name: string, box: string, panel: unknown) =>
    call<FolderStamp & { was: FolderStamp; written: string[] }>("POST", `/api/projects/${q(name)}/panel`, { box, panel }),
  /** save into the folder; stamp = what we last read or wrote (refused with ChangedOutside if it moved on) */
  save: async (name: string, flow: Flow, stamp: string | null, force = false): Promise<SaveResult> => {
    const res = await fetch(`/api/flows/${q(name)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json", ...(stamp ? { "X-Anvil-Stamp": stamp } : {}), ...(force ? { "X-Anvil-Force": "1" } : {}) },
      body: JSON.stringify(flow),
    });
    if (res.status === 409) {
      const j = await res.json().catch(() => ({}));
      if (j.code === "CHANGED_OUTSIDE") throw new ChangedOutside(j.info as FolderStamp);
      throw new Error(typeof j.detail === "string" ? j.detail : "409");
    }
    if (!res.ok) {
      let msg = `${res.status}`;
      try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail ?? j); } catch { /* keep */ }
      throw new Error(msg);
    }
    return res.json();
  },
};

/** a project's name = its folder's name: what Windows allows and the server takes (projects.NAME_RE) */
export const PROJECT_NAME = /^[0-9A-Za-z฀-๿ _.-]{1,64}$/;
export function projectNameProblem(v: string, taken: string[]): string | null {
  const s = v.trim();
  if (!s) return "ตั้งชื่อก่อน";
  if (/[\\/:*?"<>|]/.test(s)) return 'ชื่อโฟลเดอร์ใช้ตัวเหล่านี้ไม่ได้: \\ / : * ? " < > |';
  if (s.length > 64) return "ยาวเกิน 64 ตัวอักษร";
  if (!PROJECT_NAME.test(s) || s.replace(/^[ .]+|[ .]+$/g, "") !== s || s.includes("..")) return "ใช้ได้เฉพาะตัวอักษรไทย อังกฤษ ตัวเลข ช่องว่าง - _ .";
  if (taken.some((t) => t.toLowerCase() === s.toLowerCase())) return "มีโปรเจกต์ชื่อนี้ในเครื่องแล้ว";
  return null;
}

async function sha256(file: Blob): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// ---- 🛢 ถังจำ, the memory gate's buckets (phase 7 item 43)
export type MemoryBucket = { name: string; count: number; last: string | null };
/** fields: what was written for each key ("value:url", "first_line", "file") */
export type MemoryEntry = { id: string; label: string; at: string | null; flow: string; fields: Record<string, string> };

// ---- ประวัติการแก้ (phase 7 item 7, server anvil/history.py)
export type EditEntry = { id: string; at: string; who: string; side: string; text: string; n: number };
export type EditPoint = { id: string; at: string; why: string; why_text: string; by: string; boxes: number; edges: number;
  /** 💾 in this save slot (phase 7 item 107) · mine: the one asking saved it (item 109: a member saves over or deletes only theirs) */
  slot?: number; label?: string; mine?: boolean };

// ---- editing a flow together (phase 7 item 6, server anvil/live.py)
export type LiveOp = { k: "node" | "edge"; id: string; set?: Record<string, unknown>; unset?: string[]; new?: boolean; del?: boolean; v?: unknown; rev?: number; who?: string };
export type LivePerson = { cid: string; name: string; side: "boss" | "team"; color: string; selected: string[] };
export type LiveLock = { key: string; cid: string; name: string; color: string };
export type LiveReply = { epoch: string; rev: number; ops?: LiveOp[]; doc?: { nodes: Flow["nodes"]; edges: Flow["edges"] }; fix: { k: "node" | "edge"; id: string; v: unknown; why?: string; keep?: true;
    /** made from an older version of the box's library Agent (item 189 step 2ก): v is the library's, what was typed is kept (unsaved.ts) */
    stale?: true }[];
  notes: { type: string; key?: string; text: string }[]; me: { color: string }; people: LivePerson[]; locks: LiveLock[]; can_edit: boolean; error?: string; stamp?: string };
/** the flow is not open to the team any more (or this person may not come in): stop trying */
export class LiveGone extends Error {
  /** the factory got a new name (phase 7 item 84): the editor goes along with it */
  constructor(message: string, public renamedTo?: string) { super(message); }
}

export type PulsePart = "workers" | "valves" | "inbox" | "server_run" | "going";
export type ServerRun = { run_id: string; created_at: string; why: "inbox" | "clock" | "other" } | null;
/** a run of the factory that goes now, whoever pressed ▶ (phase 8 item 275, server queue.going_runs): who = the member's
 *  name, "Server" or "หัวหน้า" · mine = pressed by the one looking */
export type GoingRun = { run_id: string; created_at: string; who: string; mine: boolean };
export type BoardPulse = { v: string; same?: boolean; workers?: WorkersState; pending_members?: number;
  valves?: Record<string, boolean>; schedule?: { active: boolean; next: Record<string, string> };
  inbox?: { waiting: Record<string, number> }; server_run?: { run: ServerRun }; going?: { runs: GoingRun[] } };

export const api = {
  liveSync: async (name: string, body: unknown): Promise<LiveReply> => {
    const res = await fetch(`/api/live/${encodeURIComponent(name)}/sync`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (res.ok) return res.json();
    const j = await res.json().catch(() => null);
    const msg = typeof j?.detail === "string" ? j.detail : `${res.status}`;
    const to = typeof j?.issues?.new_name === "string" ? j.issues.new_name : undefined;
    throw [401, 403, 404, 409].includes(res.status) ? new LiveGone(msg, to) : new Error(msg);
  },
  liveFlush: (name: string) => call<{ stamp: string | null; error: string | null }>("POST", `/api/live/${encodeURIComponent(name)}/flush`, {}),
  /** team web: what the owner's Server had, for next time (kept in this browser) */
  liveBase: (name: string, flow: Flow) => call<{ ok: boolean }>("POST", `/api/live/${encodeURIComponent(name)}/base`, flow),
  health: () => call<{ ok: boolean; version: string }>("GET", "/api/health"),
  list: () => call<{ name: string; updated_at: string }[]>("GET", "/api/flows"),
  load: (name: string) => call<Flow>("GET", `/api/flows/${encodeURIComponent(name)}`),
  save: (name: string, flow: Flow) => call<{ saved: string; ok: boolean }>("PUT", `/api/flows/${encodeURIComponent(name)}`, flow),
  compile: (flow: Flow) => call<CompileResult>("POST", "/api/compile", flow),
  publish: (name: string, flow: Flow) => call<{ version_id: string }>("POST", `/api/flows/${encodeURIComponent(name)}/publish`, flow),
  /** ▶ รัน: a plain run, or with factories a run of several factories as a group (a route of its own, phase 7
   *  item 126). A group run has no range, no pick and no inbox: each factory runs whole; take "all" = each also
   *  works on what waits in it ("first" means nothing there) */
  startRun: (version_id: string, inputs: RunInput[], settings: RunSettings = {}) => {
    const { factories, range: _range, pick: _pick, inbox: _inbox, take, ...rest } = settings;
    return call<{ run_id: string; inputs: number; sets?: number | null; from_inbox?: number; taken?: number;
      group?: string; runs?: { flow: string; run_id: string; taken: number }[] }>("POST", factories?.length ? "/api/runs/group" : "/api/runs",
      factories?.length ? { version_id, inputs, factories, ...rest, ...(take === "all" ? { take } : {}) } : { version_id, inputs, ...settings });
  },
  /** the left tab's project list: who has each open, running, sends to (phase 7 10F) */
  projectsOverview: () => call<{ projects: ProjectRow[]; groups?: ProjectGroup[] }>("GET", "/api/projects/overview"),
  /** "▶" on a box: a run of that box alone with what waits for it (phase 7 10E) */
  runBox: (version_id: string, box: string) => call<{ run_id: string; inputs: number; box: string }>("POST", "/api/runs/box", { version_id, box }),
  /** "ปล่อยออก" on a 📥 กล่องเก็บของ: what is kept there goes along its pipe, on through the rest of the flow */
  releaseStore: (version_id: string, gate: string) => call<{ run_id: string; inputs: number; gate: string }>("POST", "/api/runs/release", { version_id, gate }),
  stock: (flow: string) => call<{ boxes: Record<string, StockBox> }>("GET", `/api/flows/${encodeURIComponent(flow)}/stock`),
  /** the same, counted with the pipes as drawn now (not yet published): what the run about to start will take */
  stockAsDrawn: (name: string, flow: Flow) =>
    call<{ boxes: Record<string, StockBox> }>("POST", `/api/flows/${encodeURIComponent(name)}/stock/as-drawn`, flow),
  /** waiting = what waits for the box ("▶ ทำต่อ"), to look at before running, in the order it is worked on (top
   *  first, phase 7 item 104); else what sits at it, newest first */
  stockPieces: (flow: string, node: string, waiting = false) =>
    call<{ pieces: StockPiece[]; more: number; seen?: string; log?: StockLog[] }>("GET", `/api/flows/${encodeURIComponent(flow)}/stock/${encodeURIComponent(node)}${waiting ? "?waiting=1" : ""}`),
  /** "⏳ รอทำ" ↑↓ (phase 7 item 104): these waiting pieces, top first, are worked on in this order */
  stockOrder: (flow: string, ids: string[]) =>
    call<{ ordered: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/stock/order`, { ids }),
  /** 🗑 ลบประวัติ: every 🕘 line of this box, for good (one line stays: who cleared how many) */
  /** 📋 ดูรายชื่อ of a 🎫 จองคิว gate that keeps its list: each item, handed out already or still free */
  claimList: (flow: string, gate: string) =>
    call<ClaimListView>("GET", `/api/flows/${encodeURIComponent(flow)}/claim-list/${encodeURIComponent(gate)}`),
  /** 🗑 ล้างรายชื่อ: the gate forgets its whole list (the bucket of who took what stays) */
  claimListClear: (flow: string, gate: string) =>
    call<{ deleted: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/claim-list/${encodeURIComponent(gate)}/clear`, { all: true }),
  stockLogClear: (flow: string, node: string) =>
    call<{ deleted: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/stock/log/clear`, { node, all: true }),
  notes: (flow: string) => call<{ notes: NoteDoc[] }>("GET", `/api/flows/${encodeURIComponent(flow)}/notes`),
  createNote: (flow: string, name: string, text = "") => call<NoteDoc>("POST", `/api/flows/${encodeURIComponent(flow)}/notes`, { name, text }),
  saveNote: (flow: string, id: string, patch: { name?: string; text?: string }) =>
    call<NoteDoc>("PUT", `/api/flows/${encodeURIComponent(flow)}/notes/${encodeURIComponent(id)}`, patch),
  deleteNote: (flow: string, id: string) => call<{ deleted: string }>("DELETE", `/api/flows/${encodeURIComponent(flow)}/notes/${encodeURIComponent(id)}`),
  noteHistory: (flow: string, id: string) =>
    call<{ versions: NoteVersion[] }>("GET", `/api/flows/${encodeURIComponent(flow)}/notes/${encodeURIComponent(id)}/history`),
  /** 🗑 ลบประวัติ: every older version of one Note, for good (the Note stays) */
  noteHistoryClear: (flow: string, id: string) =>
    call<{ deleted: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/notes/${encodeURIComponent(id)}/history/clear`, { all: true }),
  /** "ดูด" (move) / "ก๊อปปี้" finished pieces at a node into a 📥 กล่องเก็บของ its pipe leads to, no run (phase 7 item 53) */
  stockToStore: (flow: string, body: { version_id: string; node: string; store: string; move: boolean } & Pick) =>
    call<{ moved?: number; copied?: number; store: string }>("POST", `/api/flows/${encodeURIComponent(flow)}/stock/to-store`, body),
  /** "🗄 แบ็กอัป" (phase 7 item 163): a copy of pieces sitting at node into a 🗄 กล่อง Backup, no pipe, no run · the
   *  pieces stay where they are · already = the backup had them */
  stockBackup: (flow: string, body: { version_id: string; node: string; backup: string } & Pick) =>
    call<{ backed_up: number; already: number; backup: string }>("POST", `/api/flows/${encodeURIComponent(flow)}/stock/backup`, body),
  /** "↩ คืนที่เดิม": copies in a 🗄 กล่อง Backup go back to where each one sat · move (phase 7 item 167, always
   *  sent): a copy that went back goes from the backup once that piece went on ("drop_later", item 185), false: it
   *  stays there too · already = still sitting there · stayed = that place is no longer in the flow · took_before =
   *  the boxes that took that piece since the backup, and get it again */
  stockRestore: (flow: string, body: { version_id: string; backup: string; move: boolean } & Pick) =>
    call<{ restored: number; already: number; stayed: number; drop_later: number; took_before: Record<string, number> }>(
      "POST", `/api/flows/${encodeURIComponent(flow)}/stock/restore`, body),
  /** "↻ ทำใหม่ที่ …" (phase 7 item 173): failed pieces kept in a 📥 กล่องเก็บของ go back to the way in of the box that
   *  failed, as the job got them, waiting for "▶" there · to = jobs sent per box · already = sent a moment ago ·
   *  stayed = left in the store, with why */
  stockRedo: (flow: string, body: { version_id: string; store: string; box?: string } & Pick) =>
    call<{ jobs: number; to: Record<string, number>; already: number; stayed: { piece: string; why: string }[] }>(
      "POST", `/api/flows/${encodeURIComponent(flow)}/stock/redo`, body),
  /** these pieces, or everything sitting at one box as the list showed it (seen = the stamp the list came with:
   *  anything that came since and the delete is refused, 409 CHANGED, phase 7 item 185) */
  stockDelete: (flow: string, what: { ids: string[] } | { node: string; seen: string }) =>
    call<{ deleted: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/stock/delete`, what),
  stopRun: (id: string, how: "finish" | "now") => call<{ held: number; taken_back: number }>("POST", `/api/runs/${id}/stop`, { how }),
  resumeRun: (id: string) => call<{ resumed_jobs: number }>("POST", `/api/runs/${id}/resume`),
  runPresets: (flow: string) => call<RunPreset[]>("GET", `/api/flows/${encodeURIComponent(flow)}/run-presets`),
  addRunPreset: (flow: string, name: string, settings: SavedRun) =>
    call<RunPreset>("POST", `/api/flows/${encodeURIComponent(flow)}/run-presets`, { name, settings }),
  /** ⚙ ปรับแต่ง: save over a saved run setting (same id) */
  updateRunPreset: (flow: string, id: string, name: string, settings: SavedRun) =>
    call<RunPreset>("PUT", `/api/flows/${encodeURIComponent(flow)}/run-presets/${id}`, { name, settings }),
  deleteRunPreset: (flow: string, id: string) => call<{ deleted: string }>("DELETE", `/api/flows/${encodeURIComponent(flow)}/run-presets/${id}`),
  /** 〰 the pipes as last laid, kept in the project folder (phase 7 item 165; route.ts uses them) */
  routes: (flow: string) => call<{ laid: Laid | null }>("GET", `/api/flows/${encodeURIComponent(flow)}/routes`),
  saveRoutes: (flow: string, laid: Laid) => call<{ saved: number }>("PUT", `/api/flows/${encodeURIComponent(flow)}/routes`, laid),
  manageWorker: (id: string, action: "approve" | "reject" | "revoke") =>
    call<Record<string, unknown>>("POST", `/api/workers/${id}/${action}`),
  /** ⏸ / ▶ a machine: paused is said every time (true = takes no new work) */
  pauseWorker: (id: string, paused: boolean) => call<Record<string, unknown>>("POST", `/api/workers/${id}/pause`, { paused }),
  members: () => call<{ members: MemberInfo[] }>("GET", "/api/members"),
  /** let a member in (or give back what was suspended) with the role picked: never left to the Server to guess */
  approveMember: (id: string, role: MemberRole) => call<Record<string, unknown>>("POST", `/api/members/${id}/approve`, { role }),
  /** 🛡 the right of someone already let in, changed (their machine stays as it is) */
  setMemberRole: (id: string, role: MemberRole) => call<Record<string, unknown>>("POST", `/api/members/${id}/role`, { role }),
  manageMember: (id: string, action: "reject" | "suspend" | "remove") =>
    call<Record<string, unknown>>("POST", `/api/members/${id}/${action}`),
  /** ⟳ อัพเดท a member's machine (phase 7 item 130): it finishes what it holds, loads the new files, opens again */
  updateWorker: (wid: string) => call<{ updating: boolean }>("POST", `/api/workers/${wid}/update`),
  /** the team web's view-only link (phase 7 item 76): anyone with it sees the factories opened to the team */
  viewLink: () => call<ViewLink>("GET", "/api/view-link"),
  setViewLink: (action: "new" | "off") => call<ViewLink>("POST", "/api/view-link", { action }),
  joinToken: () => call<{ join_token: string }>("GET", "/api/join-token"),
  newJoinToken: () => call<{ join_token: string }>("POST", "/api/join-token"),
  gateway: () => call<Gateway>("GET", "/api/gateway"),
  setGateway: (open: boolean) => call<Gateway>("POST", "/api/gateway", { open }),
  /** 📢 ประกาศจาก Server (phase 7 item 208): the one notice up now (null: none) · put one up (takes the place of the
   *  one before) · take down the one seen (its id: a newer one stays) */
  notice: () => call<{ notice: Notice | null }>("GET", "/api/notice"),
  postNotice: (text: string) => call<{ notice: Notice }>("POST", "/api/notice", { text }),
  deleteNotice: (id: string) => call<{ notice: null }>("POST", "/api/notice/delete", { id }),
  backups: () => call<Backups>("GET", "/api/backups"),
  backupNow: () => call<BackupInfo>("POST", "/api/backups"),
  revealBackups: () => call<{ opened: string; picked: string | null }>("POST", "/api/backups/reveal"),
  runStatus: (id: string) => call<RunStatus>("GET", `/api/runs/${id}`),
  runResults: (id: string) => call<ResultItem[]>("GET", `/api/runs/${id}/results`),
  /** everything one box made in a run, wherever it went: port, files, the score the next box gave */
  boxResults: (id: string, box: string) => call<BoxPiece[]>("GET", `/api/runs/${id}/results?box=${encodeURIComponent(box)}`),
  cancelRun: (id: string) => call<{ cancelled_jobs: number }>("POST", `/api/runs/${id}/cancel`),
  readChecks: (id: string) => call<ReadCheck[]>("GET", `/api/runs/${id}/read-checks`),
  runLogs: (id: string) => call<BoxLogs[]>("GET", `/api/runs/${id}/logs`),
  runRolls: (id: string) => call<BoxRolls[]>("GET", `/api/runs/${id}/rolls`),
  runWhere: (id: string) => call<RunWhere>("GET", `/api/runs/${id}/where`),
  /** 🧭 ดูเส้นทาง of one piece of a run (phase 7 item 200) */
  piecePath: (runId: string, packet: string) => call<PiecePath>("GET", `/api/runs/${runId}/path?packet=${encodeURIComponent(packet)}`),
  /** 🧭 ดูเส้นทาง of any row of the 📦 window, found in that factory: a 🗄 Backup's copy or what waits in a 📥 ช่องรับ too
   *  (owner 29 Nov 2026: "ควรดูได้หมดนะไม่ว่าจะกล่องไหน") · piece = the row's id (pk_ / ib_ / job_) */
  stockPath: (flow: string, piece: string) =>
    call<PiecePath>("GET", `/api/flows/${encodeURIComponent(flow)}/path?piece=${encodeURIComponent(piece)}`),
  /** 🌳 Family tree of a piece of this factory (pk_ / ib_ / job_, as stockPath), item 270 */
  familyTree: (flow: string, piece: string) =>
    call<FamilyTree>("GET", `/api/flows/${encodeURIComponent(flow)}/tree?piece=${encodeURIComponent(piece)}`),
  scriptPackages: (scripts: FileRef[]) =>
    call<{ packages: string[]; pip: Record<string, string> }>("POST", "/api/scripts/packages",
      { scripts: scripts.map(({ name, sha256, size }) => ({ name, sha256, size })) }),  // server bodies.ScriptFile
  readTest: (box: { label: string; executor: unknown; requires: string[] }, ai?: { provider?: string; model?: string; effort?: string }) =>
    call<{ run_id: string }>("POST", "/api/read-test", { box, ...(ai ? { ai } : {}) }),
  /** where a read test is (owner 12 Nov 2026: "ไม่รู้เลยว่าต้องรอไปอีกนานแค่ไหน และมันค้างหรือเปล่า") */
  readTestView: (runId: string) => call<ReadTestView>("GET", `/api/read-test/${encodeURIComponent(runId)}`),
  readTestCancel: (runId: string) => call<{ cancelled_jobs: number }>("POST", `/api/read-test/${encodeURIComponent(runId)}/cancel`),
  text: async (sha256: string) => { const r = await fetch(`/api/blobs/${sha256}`); if (!r.ok) throw new Error(`${r.status}`); return r.text(); },
  workers: () => call<WorkersState>("GET", "/api/workers"),
  /** 🏭 the 3D estate (phase 8 item 273, server scene.py): the factory as drawn, and what is in hand over every run */
  scene: (flow: string) => call<ScenePlan>("GET", `/api/flows/${encodeURIComponent(flow)}/scene`),
  sceneLive: (flow: string) => call<SceneLive>("GET", `/api/flows/${encodeURIComponent(flow)}/scene/live`),
  valves: (flow: string) => call<Record<string, boolean>>("GET", `/api/valves?flow=${encodeURIComponent(flow)}`),
  setValve: (flow: string, gate: string, open: boolean) =>
    call<{ released: number }>("POST", "/api/valves", { flow, gate, open }),
  // ---- 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237, server readlink.py): the owner's screen only, one call each
  readLinks: (flow: string) => call<ReadLinks>("GET", `/api/flows/${encodeURIComponent(flow)}/read-links`),
  readLink: (flow: string, what: "make" | "renew" | "plain-page" | "close", gate: string) =>
    call<ReadLink | { closed: true }>("POST", `/api/flows/${encodeURIComponent(flow)}/read-link/${what}`, { gate }),
  /** the factory's own .html as the page of the link (uploaded first) */
  readLinkPage: async (flow: string, gate: string, file: File) => {
    const up = await api.upload(file);
    return call<ReadLink>("POST", `/api/flows/${encodeURIComponent(flow)}/read-link/page`, { gate, sha256: up.sha256, name: up.name });
  },
  boxRounds: (flow: string, box: string) =>
    call<{ box: string; runs: BoxRound[]; cleared: number; removed?: number }>("GET", `/api/flows/${encodeURIComponent(flow)}/stats/${encodeURIComponent(box)}`),
  /** clear a box's numbers: one run, or every run said out loud ({all: true}); the pieces always stay */
  clearBoxStats: (flow: string, box: string, which: { run_id: string } | { all: true }) =>
    call<{ cleared: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/stats/${encodeURIComponent(box)}/clear`, which),
  /** bring back what was cleared from a box (every run) */
  restoreBoxStats: (flow: string, box: string) =>
    call<{ restored: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/stats/${encodeURIComponent(box)}/restore`),
  /** 🗑 delete for good what was cleared from a box (cannot be brought back); "every" is said out loud */
  purgeBoxStats: (flow: string, box: string) =>
    call<{ deleted: number; left: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/stats/${encodeURIComponent(box)}/purge`, { all: true }),
  /** 💰 🔌 ส่ง API (item 250): the spending, and the owner allowing a box (no such call on the team web) */
  chatUsage: (flow: string) => call<ChatUsage>("GET", `/api/flows/${encodeURIComponent(flow)}/chat-usage`),
  chatAllow: (flow: string, box: string, allow: boolean) =>
    call<{ box: string; allowed: boolean }>("POST", `/api/flows/${encodeURIComponent(flow)}/chat-allow`, { box, allow }),
  /** 📝 วางคำตอบ (item 250): what waits at the gate, its zip to drop in the AI's chat page, the answer pasted back */
  pasteList: (flow: string, gate: string) =>
    call<{ waiting: PasteWaiting[]; seen: string }>("GET", `/api/flows/${encodeURIComponent(flow)}/paste/${encodeURIComponent(gate)}`),
  pasteZip: (flow: string, gate: string, id: string) =>
    callFile(`/api/flows/${encodeURIComponent(flow)}/paste/${encodeURIComponent(gate)}/${encodeURIComponent(id)}/zip`),
  pasteAnswer: (flow: string, gate: string, id: string, text: string) =>
    call<{ id: string; story: string; file: string }>("POST", `/api/flows/${encodeURIComponent(flow)}/paste/${encodeURIComponent(gate)}/${encodeURIComponent(id)}/answer`, { text }),
  pasteDrop: (flow: string, gate: string, what: PasteDrop) =>
    call<{ deleted: number; stories: string[] }>("POST", `/api/flows/${encodeURIComponent(flow)}/paste/${encodeURIComponent(gate)}/drop`, what),
  flowStats: (flow: string) => call<{ name: string; runs: number; stats: Record<string, BoxStats> }>("GET", `/api/flows/${encodeURIComponent(flow)}/stats`),
  factories: () => call<{ factories: FactoryInfo[]; links: FactoryLink[] }>("GET", "/api/factories"),
  /** 🛢 ถังจำ (phase 7 item 43, server anvil/memory.py) */
  buckets: () => call<{ buckets: MemoryBucket[] }>("GET", "/api/memory"),
  /** 📄 คลังเอกสาร (phase 7 item 81): what boxes asked for and could not fetch, for someone to bring in by hand */
  docsWanted: () => call<{ wanted: DocWanted[] }>("GET", "/api/docs"),
  docsUpload: (url: string, file: Blob) =>
    call<{ doc: DocStored }>("POST", `/api/docs/upload?url=${encodeURIComponent(url)}`, undefined, file),
  /** 💬 คำขอคำชี้แจง (phase 7 item 82, server anvil/comments.py): people send, ANVIL keeps the record */
  comments: (all = false) => call<{ requests: CommentRequest[] }>("GET", `/api/comments${all ? "?all=true" : ""}`),
  commentFile: (file: File) =>
    call<{ file: CommentFile }>("POST", `/api/comments/file?name=${encodeURIComponent(file.name)}`, undefined, file),
  commentAction: <A extends keyof CommentBodies>(id: string, action: A, body: CommentBodies[A]) =>
    call<{ request: CommentRequest & { late?: CommentRequest["late"][number] | null } }>("POST", `/api/comments/${encodeURIComponent(id)}/${action}`, body),
  createBucket: (name: string) => call<{ name: string }>("POST", "/api/memory", { name }),
  bucketEntries: (bucket: string, q = "", skip = 0) =>
    call<{ total: number; entries: MemoryEntry[] }>("GET", `/api/memory/${encodeURIComponent(bucket)}/entries?q=${encodeURIComponent(q)}&skip=${skip}&limit=100`),
  /** take these entries out, or ALL = empty the bucket (server bodies.MemoryDelete, phase 7 item 135) */
  bucketDelete: (bucket: string, what: Pick) =>
    call<{ deleted: number }>("POST", `/api/memory/${encodeURIComponent(bucket)}/delete`, what),
  inbox: (flow: string) => call<{ waiting: Record<string, number> }>("GET", `/api/flows/${encodeURIComponent(flow)}/inbox`),
  /** what the owner's board asks every few seconds, in one question (phase 7 item 98): only the parts asked for;
   *  {v, same: true} when nothing changed since the answer whose fingerprint is v */
  pulse: (flow: string, parts: PulsePart[], v: string) => call<BoardPulse>("GET",
    `/api/flows/${encodeURIComponent(flow)}/pulse?parts=${parts.join(",")}&v=${encodeURIComponent(v)}`),
  /** a run the Server started by itself for this factory (pieces from another factory · the clock) that is still going */
  serverRun: (flow: string) => call<{ run: { run_id: string; created_at: string; why: "inbox" | "clock" | "other" } | null }>(
    "GET", `/api/flows/${encodeURIComponent(flow)}/server-run`),
  /** every run of this factory that goes now (a Server from before item 275 answers 404) */
  going: (flow: string) => call<{ runs: GoingRun[] }>("GET", `/api/flows/${encodeURIComponent(flow)}/going`),
  /** "ทิ้งของที่รออยู่" of one 📥 ช่องรับ */
  clearInbox: (flow: string, inbox: string) =>
    call<{ thrown: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/inbox/clear`, { inbox }),
  /** "นำเข้าไฟล์ / โฟลเดอร์" on a receive gate: pieces of files already uploaded */
  importInbox: (flow: string, inbox: string, pieces: { items: { name: string; sha256: string; size: number }[]; data?: unknown }[], label?: string) =>
    call<{ waiting: number; taken: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/inbox/import`, { inbox, pieces, label }),
  schedule: (flow: string) => call<{ active: boolean; next: Record<string, string> }>("GET", `/api/flows/${encodeURIComponent(flow)}/schedule`),
  setSchedule: (flow: string, active: boolean, doc?: Flow) =>
    call<{ active: boolean; next: Record<string, string> }>("POST", `/api/flows/${encodeURIComponent(flow)}/schedule`, { active, flow: doc }),
  fireClock: (flow: string, gate: string, doc: Flow) =>
    call<{ run_id: string }>("POST", "/api/clocks/fire", { flow, gate, flow_doc: doc }),
  /** start (slots missing: the number last set, else 2) or stop (server bodies.LocalWorkerSet, phase 7 item 136:
   *  there was never a "slots" action; the server took any other word as stop) */
  localWorker: (action: "start" | "stop", slots?: number) =>
    call<WorkersState["local"]>("POST", "/api/local-worker", { action, ...(action === "start" && slots ? { slots } : {}) }),
  upload: async (file: File) => {
    const digest = await sha256(file);
    await call("PUT", `/api/blobs/${digest}`, undefined, file);
    return { name: file.name, sha256: digest, size: file.size };
  },
  // ---- 📚 the Agent library of each factory (phase 7 item 203): a box is the gun, the Agent is the bullet. Every call
  // names the factory: its library is the same for everyone who opens it (the team web's go to /api/team/..., team/server.ts)
  agents: (flow: string) => call<{ factory: string; agents: LibAgentInfo[]; boxes: AgentBoxes }>("GET", `/api/flows/${encodeURIComponent(flow)}/agents`),
  /** these Agents with all their settings (phase 7 item 178): at least one id, at most 1000 a call (the Server refuses
   *  an empty list: there is no "every Agent") · missing = not in the library */
  agentsFull: (flow: string, ids: [string, ...string[]]) => call<{ agents: LibAgent[]; missing: string[] }>("POST", `/api/flows/${encodeURIComponent(flow)}/agents/full`, { ids }),
  createAgent: (flow: string, body: { id?: string; name: string; category: string; total: number; def: Executor }) =>
    call<LibAgent>("POST", `/api/flows/${encodeURIComponent(flow)}/agents`, body),
  updateAgent: (flow: string, id: string, body: Partial<{ name: string; category: string; total: number; def: Executor; base: string }>) =>
    call<LibAgent>("PUT", `/api/flows/${encodeURIComponent(flow)}/agents/${encodeURIComponent(id)}`, body),
  copyAgent: (flow: string, id: string) => call<LibAgent>("POST", `/api/flows/${encodeURIComponent(flow)}/agents/${encodeURIComponent(id)}/copy`),
  /** ลบ: which ones, always by id (there is no "every Agent"); undo = the key for เลิกทำ */
  deleteAgents: (flow: string, ids: [string, ...string[]]) => call<AgentsDeleted>("POST", `/api/flows/${encodeURIComponent(flow)}/agents/delete`, { ids }),
  restoreAgents: (flow: string, undo: string) => call<{ restored: string[]; kept: string[] }>("POST", `/api/flows/${encodeURIComponent(flow)}/agents/restore`, { undo }),
  /** คัดลอกมาโรงงานนี้: copies of these Agents of another factory, ids of their own */
  takeAgents: (flow: string, from: string, ids: [string, ...string[]]) =>
    call<{ made: LibAgent[]; missing: string[] }>("POST", `/api/flows/${encodeURIComponent(flow)}/agents/take`, { from, ids }),
  regroupAgents: (flow: string, ids: [string, ...string[]], category: string) =>
    call<{ moved: number }>("POST", `/api/flows/${encodeURIComponent(flow)}/agents/regroup`, { ids, category }),
  /** 🔎 the Agents of the other factories this person may open (skip = the one on the screen) */
  searchAgents: (q: string, skip: string) =>
    call<{ agents: FarAgent[]; more: boolean }>("GET", `/api/agents/search?q=${encodeURIComponent(q)}&skip=${encodeURIComponent(skip)}`),
  /** a stored JSON file (panel controls / values) by sha256 */
  json: async <T,>(sha256: string): Promise<T> => {
    const r = await fetch(`/api/blobs/${sha256}`);
    if (!r.ok) throw new Error(`${r.status}`);
    return r.json() as Promise<T>;
  },
  /** store a JSON document as a blob; returns its reference */
  putJson: async (doc: unknown): Promise<BlobRef> => {
    const blob = new Blob([JSON.stringify(doc)], { type: "application/json" });
    const digest = await sha256(blob);
    await call("PUT", `/api/blobs/${digest}`, undefined, blob);
    return { sha256: digest, size: blob.size };
  },
  /** "AGENTS.md ที่ใช้จริง" built on the server from the original + the panel (values not saved yet allowed) */
  panelBuild: (agents_md: string, controls: BlobRef, values_doc: ValuesDoc, with_text = true) =>
    call<PanelBuild>("POST", "/api/panels/build", { agents_md, controls, values_doc, with_text }),
  /** the Main group (phase 7 10B): one controls file every Agent's panel has */
  panelMain: () => call<PanelMain>("GET", "/api/panel-main"),
  setPanelMain: (controls: BlobRef) => call<PanelMain>("PUT", "/api/panel-main", { controls }),
  /** "ให้ AI วิเคราะห์": the Agent's AGENTS.md cut into parts, one AI job each */
  panelAnalyze: (box: { label: string; executor: Executor; requires: string[] }, level: string, existing: { id: string; name: string; type: string }[],
                 model: string, effort: string) =>
    call<{ run_id: string; parts: { part: number; from: number; to: number }[] }>("POST", "/api/panels/analyze", { box, level, existing, model, effort }),
  /** "ปรับปรุงแผง" (8 Nov 2026): the free health check, the improvement, and how it goes */
  panelHealth: (controls: PanelDoc) => call<PanelHealth>("POST", "/api/panels/health", { controls }),
  panelImprove: (box: { label: string; executor: Executor; requires: string[] }, controls: PanelDoc, model: string, effort: string,
                 force = false) =>
    call<{ state: "started" | "fine"; run_id?: string; health: PanelHealth }>("POST", "/api/panels/improve",
      { box, controls, model, effort, force }),
  panelImproveResult: (runId: string) => call<{
    state: "reviewing" | "polishing" | "finished" | "failed" | "cancelled"; error?: string;
    health_before: PanelHealth; health_after?: PanelHealth; panel?: PanelDoc; better?: boolean; why_not?: string[];
    review_jobs: ImproveJob[]; polish_jobs?: (ImproveJob & { chunk: number | null })[];
    review?: { before: number; kept: number; groups: number; removed: { id: string; name: string; why: string }[] };
    filled?: { names: number; help: number; examples: number };
  }>("GET", `/api/panels/improve/${encodeURIComponent(runId)}`),
  /** the models the Codex of this PC offers (owner's request 8 Nov 2026: the analysis asks which one) */
  aiModels: () => call<{ models: { id: string; name: string; efforts: string[]; default_effort: string | null }[];
    default_model: string | null; default_effort: string | null }>("GET", "/api/ai-models"),
  panelAnalyzeResult: (runId: string) => call<{ state: string; panel: PanelDoc | null;
    parts: { part: number; status: string; tries: number; wrong: number; error: string | null; controls: number }[];
    /** the whole-panel review after the parts (8 Nov 2026): keeps or removes each control by the owner's rules */
    review?: { state: "running" | "done" | "failed" | "skipped"; run_id?: string; error?: string;
      before?: number; kept?: number; groups?: number; removed?: { id: string; name: string; why: string }[] } }>("GET", `/api/panels/analyze/${runId}`),
  /** a fake panel for measuring speed (n controls of every type) with the AGENTS.md it fits */
  panelFake: (count: number) =>
    call<{ agents_md: string; controls: BlobRef; values: BlobRef; count: number }>("POST", "/api/panels/fake", { count }),
  pdfText: (sha256: string) => call<NonNullable<ExampleRef["text"]>>("POST", "/api/examples/pdf-text", { sha256 }),
  /** an uploaded file as an example: a PDF also gets its text read out on the server */
  toExample: async (ref: FileRef): Promise<ExampleRef> => {
    const ex: ExampleRef = { name: exampleName(ref.name), sha256: ref.sha256, size: ref.size };
    if (/\.pdf$/i.test(ex.name)) {
      // the team web cannot read PDFs: the owner's ANVIL reads it when the work is brought in (phase 6)
      try { ex.text = await api.pdfText(ref.sha256); } catch (e) { if (!TEAM) throw e; }
    }
    return ex;
  },
};
