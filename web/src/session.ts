import * as Effect from "effect/Effect";
import { Book, Entry, Forest, Mark, Reply, TurnId, type Clearing, type Receipt, type Turn, type Volume } from "./contract.ts";
import type { Action, Heard, Lesson, Request } from "./conversation.ts";
import { hear, settle } from "./keeper.ts";

// A bookmark identifies a place. It conveys no authority and is the same for every visitor.
function recall(name: string): unknown {
  try { return JSON.parse(window.localStorage.getItem(name) ?? "null"); }
  catch { return null; }
}
function remember(name: string, value: unknown): boolean {
  try { window.localStorage.setItem(name, JSON.stringify(value)); return true; }
  catch { return false; }
}
function inTab(): string | null {
  try { return window.sessionStorage.getItem("spark-here"); } catch { return null; }
}
// Storage is shared with older tabs and other hands. Trust only the right shape.
const mark = (kept: unknown) => typeof kept === "string" ? Mark.make(kept) : null;
const turn = (kept: unknown) => typeof kept === "number" ? TurnId.make(kept) : null;

// Lesson drafts belong to one clearing in this tab, even when two tabs share a bookmark.
export function loadLesson(mark: Mark | null | undefined): unknown {
  if (!mark) return null;
  try { return JSON.parse(window.sessionStorage.getItem("spark-lesson-"+mark) ?? "null"); }
  catch { return null; }
}

export function saveLesson(mark: Mark | null | undefined, draft: Lesson | null) {
  if (!mark) return;
  try {
    const key = "spark-lesson-"+mark;
    if (draft) window.sessionStorage.setItem(key, JSON.stringify({...draft, mark}));
    else window.sessionStorage.removeItem(key);
  } catch { /* Teaching still works when storage is unavailable. */ }
}

export let here: Mark | "" = mark(inTab()) || mark(recall("spark-here")) || "";
export let seen: TurnId | 0 = turn(recall("spark-seen-"+here)) || 0;
// Keep the previous visit fixed for follow-up questions. A restored tab or
// background refresh must not consume a return before the visitor can ask.
let after = turn(recall("spark-visit-"+here));
export let data: Forest | null = null;
export const mine = (): Clearing | undefined => data?.clearings.find(c => c.name === data?.you);
function noteVisit(latest: Turn | Receipt | null | undefined) {
  if (!here || here !== data?.mark || data.over || ["open","building"].includes(latest?.status ?? "")) return;
  const key = "spark-visit-"+here;
  const previous = turn(recall(key));
  if (previous === null || (latest && latest.id > previous)) remember(key, latest?.id ?? 0);
}
export function accept(next: Forest) {
  const first = next.mark !== data?.mark && after === null;
  data = next;
  if (first || next.receipt) noteVisit(next.receipt ?? next.last);
}
export function discover(id: TurnId | 0 = seen) {
  seen = id;
  remember("spark-seen-"+here, seen);
}
export function arrive(mark: Mark): boolean {
  here = mark;
  after = turn(recall("spark-visit-"+mark));
  // Zero marks a visit even when there has never been an echo.
  const previous = turn(recall("spark-seen-"+mark));
  seen = previous || 0;
  if (previous === null) remember("spark-seen-"+mark, 0);
  try { window.sessionStorage.setItem("spark-here", here); } catch { /* Memory only. */ }
  remember("spark-here", here);
  return previous !== null;
}

export type Lookup = { readonly focus?: Mark | null | undefined; readonly find?: string; readonly issue?: TurnId | undefined };

// The forest as the keeper sees it now, or null when it can't be read.
export function snapshot({focus, find, issue}: Lookup): Promise<Forest | null> {
  const params = new URLSearchParams({at:here, since:String(seen)});
  if (Number.isSafeInteger(after)) params.set("after", String(after));
  if (issue) params.set("issue", String(issue));
  if (find) params.set("find", find);
  else if (focus) {
    params.set("known", focus);
    params.set("focus", focus);
  }
  return settle(hear(Forest, "/api/forest?" + params, 15000, {cache:"no-store"}).pipe(
    Effect.orElseSucceed(() => null)));
}

const lost = (action: string) => ({failed:true, reply:action === "enter"
  ? "I lost the reply. Try the same clearing name again."
  : "I lost the reply. Check the clearing before trying again."});

type Extra = Request["extra"] | { readonly lookup?: string } | {};

export function post(action: "book"): Promise<Volume | { readonly reply: string }>;
export function post(action: Action, text: string, extra: Extra): Promise<Heard>;
export async function post(action: Action | "book", text = "", extra: Extra = {}) {
  const at = here;
  noteVisit(data?.last);
  const body: Record<string, unknown> = {at, text, ...extra};
  if (action === "say" || action === "command") {
    body.observed = data?.last?.id ?? 0;
    body.arrival = data?.arrival_memory?.trace ?? "";
    if (Number.isSafeInteger(after)) body.after = after;
  }
  if (["say","teach","invent","confirm"].includes(action) && new URLSearchParams(location.search).get("review") === "visual") {
    body.visual = true;
  }
  // A turn that may have landed is never sent twice. The player decides.
  const ask = <S extends Parameters<typeof hear>[0]>(contract: S) =>
    settle(hear(contract, "/api/" + action, 30000, {method:"POST", body:JSON.stringify(body)}).pipe(
      Effect.catchTag("Refused", ({reply}) => Effect.succeed({failed:true, reply:reply || "I couldn't do that."})),
      Effect.orElseSucceed(() => lost(action))));
  const result = await (action === "enter" ? ask(Entry) : action === "book" ? ask(Book) : ask(Reply));
  if (!result) return lost(action);
  if ("mark" in result || "pages" in result) return result;
  // A newer poll can reach the tab before an earlier answer arrives.
  if ("arrival" in result && result.arrival && result.arrival !== data?.arrival_memory?.trace) {
    return {reply:"The clearing has changed. Ask me again."};
  }
  if ((action === "enter" && !("missing" in result)) || (action === "name" && !("title" in result && result.title))) return {...result, failed:true};
  return result;
}
