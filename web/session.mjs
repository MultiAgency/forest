// A bookmark identifies a place. It conveys no authority and is the same for every visitor.
function recall(name) {
  try { return JSON.parse(window.localStorage.getItem(name)); }
  catch { return null; }
}
function remember(name, value) {
  try { window.localStorage.setItem(name, JSON.stringify(value)); return true; }
  catch { return false; }
}
function inTab() {
  try { return window.sessionStorage.getItem("spark-here"); } catch { return null; }
}

// Lesson drafts belong to one clearing in this tab, even when two tabs share a bookmark.
export function loadLesson(mark) {
  if (!mark) return null;
  try { return JSON.parse(window.sessionStorage.getItem("spark-lesson-"+mark)); }
  catch { return null; }
}

export function saveLesson(mark, draft) {
  if (!mark) return;
  try {
    const key = "spark-lesson-"+mark;
    if (draft) window.sessionStorage.setItem(key, JSON.stringify({...draft, mark}));
    else window.sessionStorage.removeItem(key);
  } catch { /* Teaching still works when storage is unavailable. */ }
}

export let here = inTab() || recall("spark-here") || "";
export let seen = recall("spark-seen-"+here) || 0;
// Keep the previous visit fixed for follow-up questions. A restored tab or
// background refresh must not consume a return before the visitor can ask.
let after = recall("spark-visit-"+here);
export let data = null;
export const mine = () => data?.clearings.find(c => c.name === data.you);
function noteVisit(turn) {
  if (!here || here !== data?.mark || data.over || ["open","building"].includes(turn?.status)) return;
  const key = "spark-visit-"+here;
  const previous = recall(key);
  if (previous === null || turn?.id > previous) remember(key, turn?.id ?? 0);
}
export function accept(next) {
  const first = next.mark !== data?.mark && after === null;
  data = next;
  if (first || next.receipt) noteVisit(next.receipt ?? next.last);
}
export function discover(id = seen) {
  seen = id;
  remember("spark-seen-"+here, seen);
}
export function arrive(mark) {
  here = mark;
  after = recall("spark-visit-"+mark);
  // Zero marks a visit even when there has never been an echo.
  const previous = recall("spark-seen-"+mark);
  seen = previous || 0;
  if (previous === null) remember("spark-seen-"+mark, 0);
  try { window.sessionStorage.setItem("spark-here", here); } catch { /* Memory only. */ }
  remember("spark-here", here);
  return previous !== null;
}

export async function snapshot({focus, find, issue}) {
  const params = new URLSearchParams({at:here, since:seen});
  if (Number.isSafeInteger(after)) params.set("after", after);
  if (issue) params.set("issue",issue);
  if (find) params.set("find", find);
  else if (focus) {
    params.set("known", focus);
    params.set("focus", focus);
  }
  try {
    const response = await fetch("/api/forest?" + params, {cache:"no-store", signal:AbortSignal.timeout(15000)});
    const next = response.ok && await response.json();
    return Array.isArray(next?.clearings) ? next : null;
  } catch {
    return null;
  }
}

export async function post(action, text = "", extra = {}) {
  const at = here;
  noteVisit(data?.last);
  try {
    const body = {at, text, ...extra};
    if (action === "say" || action === "command") {
      body.observed = data?.last?.id ?? 0;
      body.arrival = data?.arrival_memory?.trace ?? "";
      if (Number.isSafeInteger(after)) body.after = after;
    }
    if (["say","teach","invent","confirm"].includes(action) && new URLSearchParams(location.search).get("review") === "visual") {
      body.visual = true;
    }
    const response = await fetch("/api/" + action, {
      method:"POST", body:JSON.stringify(body), signal:AbortSignal.timeout(30000)
    });
    const result = await response.json();
    if (!result || typeof result !== "object" || Array.isArray(result)) throw Error();
    if (!response.ok) return {failed:true, reply:result.reply || "I couldn't do that."};
    if (action === "enter" && result.mark || action === "book" && result.pages) return result;
    if (typeof result.reply !== "string") throw Error();
    // A newer poll can reach the tab before an earlier answer arrives.
    if (result.arrival && result.arrival !== data?.arrival_memory?.trace) {
      return {reply:"The clearing has changed. Ask me again."};
    }
    if ((action === "enter" && !result.missing) || (action === "name" && !result.title)) return {...result, failed:true};
    return result;
  } catch {
    return {failed:true, reply:action === "enter"
      ? "I lost the reply. Try the same clearing name again."
      : "I lost the reply. Check the clearing before trying again."};
  }
}
