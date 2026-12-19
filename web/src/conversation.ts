import { pictured } from "./clearing-model.ts";
import type {
  Demonstration, Entry, Hearth, Mark, Proposal, Question, Reading, Receipt, Reply, Sprig, Trace, Turn, TurnId, UndoProof
} from "./contract.ts";

// Where an action came from. The keeper weighs a tap differently from typing.
export type Source = "input" | "button" | "map" | "book" | "echo" | "spirit" | "lookup";

// Drafts set aside by a detour, newest first.
type Resume = readonly string[];
type Detour = { readonly resume?: Resume | undefined };

// One active prompt. A detour carries the player's original input until it
// ends. Only a review has a proposal, and only a preview has a reading.
export type Prompt =
  | { readonly mode: "enter" | "create" | "arriving"; readonly value: string }
  | Detour & { readonly mode: "say"; readonly value: string }
  | Detour & { readonly mode: "place"; readonly value: string; readonly previous: string | null | undefined }
  | Lesson
  | Detour & {
      readonly mode: "confirm"; readonly value: string; readonly question: Question;
      readonly proposal: Proposal | undefined; readonly definition: string | undefined;
      readonly demonstration: Demonstration | undefined; readonly forest_loss: boolean; readonly tries: boolean;
    }
  | Detour & {
      readonly mode: "preview"; readonly value: string; readonly words: string; readonly reading: Reading;
      readonly origin: string | null | undefined; readonly hearth: Hearth | undefined; readonly draft: string | undefined;
      readonly forest_loss: boolean; readonly whole_request: boolean | undefined; readonly command: string | undefined;
      readonly source: Source | undefined;
    };
export type Mode = Prompt["mode"];

// All of a lesson that outlives an interruption: its words, never an approval.
export type Lesson =
  | Detour & { readonly mode: "name"; readonly value: string; readonly definition: string }
  | Detour & { readonly mode: "teach"; readonly value: string; readonly question: Question; readonly definition?: string };

// A trial's private drawing, kept while its cast is pending.
export type Drawing = { readonly mode: "confirm"; readonly question: { readonly mark: Mark }; readonly demonstration: Demonstration };

// What the player asks of the keeper. Each action carries only what it needs.
type Told = { source: Source; about?: string };
export type Request =
  | { readonly action: "enter"; readonly text: string; readonly extra: { source: Source; create: boolean } }
  | { readonly action: "listen" | "preview" | "invent"; readonly text: string; readonly extra: { source: Source } }
  | { readonly action: "say"; readonly text: string; readonly extra: Told | { source: Source | undefined; about?: string; reading: Reading; hearth: Hearth | undefined } }
  | { readonly action: "command"; readonly text: string; readonly extra: Told }
  | { readonly action: "undo"; readonly text: string; readonly extra: { source: Source } & Undo }
  | { readonly action: "name"; readonly text: string; readonly extra: { source: Source; previous: string | null | undefined } }
  | { readonly action: "teach"; readonly text: string; readonly extra: { source: Source; question: Question; definition?: string } }
  | { readonly action: "confirm"; readonly text: string;
      readonly extra: { try_now: boolean; proposal: Proposal; question: Question; definition: string | undefined } };
export type Action = Request["action"];

// The keeper's answer to a request, or word that the answer was lost.
export type Heard = Reply | Exclude<Entry, { readonly reply: string; readonly missing?: never }>;

// A visit's one receipt for its own latest change.
type Undo = { readonly issue: TurnId; readonly undo: UndoProof };

// A turn that settled, as the spirit tells it.
export type Settled = { line: string; spell?: string; learned?: boolean | undefined; sprig?: Sprig | null | undefined };

// What the player's words ask for before anything is sent.
export type Command =
  | { readonly action: "dismiss" }
  | { readonly action: "edit" }
  | { readonly action: "confirm"; readonly tryNow: boolean }
  | { readonly action: "find"; readonly text: string }
  | { readonly action: "enter" | "name" | "invent" | "teach" | "say"; readonly text: string };

// Only a reading or a review can warn that the forest would be lost.
export const warned = (p: Prompt): boolean => (p.mode === "preview" || p.mode === "confirm") && p.forest_loss;

const say = (value = ""): Prompt & { mode: "say" } => ({mode:"say", value});
const setAside = (p: Prompt) => "resume" in p ? p.resume : undefined;
// Comparing previews keeps one way back. Editing between them adds another
// draft, newest first. Only the player's text travels across these detours.
function suspend(p: Prompt): Resume | undefined {
  const original = p.mode === "say" ? p.value : p.mode === "preview" ? p.draft : undefined;
  const resume = setAside(p);
  return original ? [original, ...(resume || [])] : resume;
}

function restore([value, ...earlier]: Resume = []): Prompt {
  return earlier.length ? {...say(value), resume:earlier} : say(value);
}
const answer = (value: string) => value.trim().toLowerCase().replace(/[.!?]+$/, "");

// The spirit's question says what yes does. Typed replies can ask for more or less.
export const APPROVAL = {yes:"Yes", no:"No thanks"};
type Approval = "yes" | "try" | "remember";

function reviewReply(value: string): Approval | "dismiss" | "edit" | null {
  const words = answer(value);
  if (words === "yes") return "yes";
  if (/^(?:yes,? )?(?:and )?(?:try|cast) it(?: here| now)?$/.test(words)) return "try";
  if (/^(?:yes,? )?(?:just|only) remember it$/.test(words) || words === "not here") return "remember";
  if (/^no(?:,?\s+(?:thanks|thank you))?$/.test(words) ||
      ["nope", "not now", "never mind", "nevermind", "cancel"].includes(words)) return "dismiss";
  if (words === "edit") return "edit";
  return null;
}

// Yes tries a lesson unless trying would end the forest. A pattern is always
// tried. Naming past steps never repeats them.
function approval({question, tries}: Prompt & { mode: "confirm" }, reply: Approval = "yes"): Command & { action: "confirm" } {
  if (question?.memory) return {action:"confirm", tryNow:false};
  const tryNow = question?.color_pattern === true || (reply === "yes" ? tries === true : reply === "try");
  return {action:"confirm", tryNow};
}

// Only the words survive an interruption. An approval belongs to the review
// currently on screen.
function draftMeaning(p: Prompt): string | undefined {
  if (p.mode === "teach") return p.value;
  if (p.mode === "confirm" && p.value?.trim() && !reviewReply(p.value)) return p.value;
  return "definition" in p ? p.definition : undefined;
}

function revision(prompt: Prompt & { mode: "teach" | "confirm" }): Lesson {
  const {definition, question, resume} = prompt;
  return {mode:"teach", value:draftMeaning(prompt) ?? "", question, resume,
          ...(definition && {definition})};
}

function lessonDraft(prompt: Prompt): Lesson | null {
  if (prompt.mode === "name") {
    const {mode, value, definition, resume} = prompt;
    return {mode, value, definition, resume};
  }
  return prompt.mode === "teach" || prompt.mode === "confirm" ? revision(prompt) : null;
}

// A saved lesson is whatever an earlier tab left behind. This also reads tabs
// that saved a whole review, a single suspended request, or a conflict.
function savedLesson(mark: Mark | null | undefined, saved: unknown): Lesson | null {
  const kept = (saved ?? {}) as Record<"mode" | "value" | "definition" | "resume" | "mark", unknown> & { question?: Question };
  if (!mark || (kept.mark ?? kept.question?.mark) !== mark) return null;
  // Older tabs kept only the definition when a review expired.
  const draft = kept.mode === "conflict" ? {mode:"name", value:"", definition:kept.value}
    : kept.mode === "name" ? {mode:"name", value:kept.value, definition:kept.definition}
    : kept.mode === "teach" ? {mode:"teach", value:kept.value, definition:kept.definition}
    : kept.mode === "confirm" ? {mode:"teach", definition:kept.definition,
        value:typeof kept.value === "string" && kept.value.trim() && !reviewReply(kept.value) ? kept.value : kept.definition}
    : null;
  if (typeof draft?.value !== "string") return null;
  const {value, definition} = draft;
  // Earlier tabs saved a single suspended request as a string.
  const resume = typeof kept.resume === "string" ? kept.resume ? [kept.resume] : undefined : kept.resume;
  if (resume !== undefined && (!Array.isArray(resume) || !resume.length ||
      !resume.every(text => typeof text === "string" && text))) return null;
  if (draft.mode === "name") return typeof definition === "string" ? {mode:"name", value, definition, resume} : null;
  if (kept.question?.mark !== mark) return null;
  return {mode:"teach", value, question:kept.question, resume,
          ...(typeof definition === "string" && definition && {definition})};
}

// Highlighting and shortcut routing must agree. Only normalize for comparison.
export function familiar(value: string, phrases: readonly string[] | undefined): boolean {
  const words = answer(value).trimEnd().replace(/\s+/g, " ").replace(/\bcosy\b/g, "cozy");
  return !!words && !!phrases?.includes(words);
}

const allowed: Partial<Record<Mode, readonly Action[]>> = {
  enter: ["enter"],
  create: ["enter"],
  say: ["enter", "listen", "preview", "say", "command", "undo"],
  preview: ["preview", "say", "command"],
  place: ["name"],
  name: ["invent"],
  teach: ["teach"],
  confirm: ["teach", "confirm"]
};

// Decide what the player can do next, independently of requests and storage.
function nextPrompt(p: Prompt, {action, text, extra}: Request, reply: Reply): Prompt {
  if (action === "undo" || action === "listen") return p;
  const resume = action === "preview" ? suspend(p) : setAside(p);
  const {proposal, definition, words, reading, origin, hearth} = reply;
  // A question or reading whose words were withdrawn is not one to act on.
  const question = reply.question?.words === null ? undefined : reply.question;
  const meaning = action === "say" ? definition : draftMeaning(p);
  // Keep an expired edit, but never attach it to a different question.
  const expired = reply.stale && (action === "teach" || action === "confirm");
  if (expired || reply.name_needed) {
    return {mode:"name", definition:meaning || "", value:action === "invent" ? p.value : "", resume};
  }
  if (reply.naming !== undefined) return {mode:"place", value:reply.naming, previous:reply.previous, resume};
  if (reply.confirm && question) return {mode:"confirm", value:"", question, proposal, definition, resume,
                             demonstration:pictured(reply.demonstration), forest_loss:reply.forest_loss === true,
                             tries:reply.forest_loss !== true};
  if (reply.ask && question) {
    // A compound request may ask about its next clause after learning this one.
    return {mode:"teach", value:reply.learned ? "" : meaning || "", question, resume};
  }
  if (reading && typeof words === "string") {
    // A direct warning interrupts the player's own draft. Cancel restores it,
    // but casting consumes it, leaving any earlier suspended text intact.
    const direct = action === "say" && p.mode === "say" && reply.forest_loss && text === words;
    const draft = direct ? p.value : action === "say" && p.mode === "preview" ? p.draft : undefined;
    return {mode:"preview", value:words, words, reading, origin, hearth, draft,
            forest_loss:reply.forest_loss === true, whole_request:reply.whole_request,
            command:reply.command, source:"source" in extra ? extra.source : undefined, resume};
  }
  return restore(resume);
}

export class Conversation {
  #prompt: Prompt = {mode:"enter", value:""};
  #request: Request | null = null;
  #issue: { readonly id: TurnId; readonly undo: UndoProof | undefined; preview?: Drawing } | null = null;
  #undo: Undo | null = null;
  #saveDraft;
  #about: { readonly words: string; readonly arrival: Trace | undefined } | null = null;

  constructor(saveDraft?: (draft: Lesson | null) => void) {
    this.#saveDraft = saveDraft;
  }

  get prompt() { return this.#prompt; }
  get busy() { return !!(this.#request || this.#issue) || this.prompt.mode === "arriving"; }
  get locked() { return this.busy && this.#request?.action !== "listen"; }
  get issueId() { return this.#issue?.id; }
  get building() { return !!this.#issue; }
  get castingPreview() { return this.#issue?.preview; }
  forgetStaleAttribution(trace: Trace | undefined) {
    if (this.#about?.arrival && this.#about.arrival !== trace) this.#about = null;
  }
  clearCastingPreview() {
    if (this.#issue) delete this.#issue.preview;
  }
  get canSpeak() { return !this.busy && ["say", "preview"].includes(this.prompt.mode); }
  get canApprove() {
    const p = this.prompt;
    return !this.busy && p.mode === "confirm" && !!p.proposal && !p.value.trim();
  }
  get idle() {
    const p = this.prompt;
    return !this.busy && p.mode === "say" && !p.value && !p.resume;
  }

  reset(enter = false) {
    this.#request = this.#issue = this.#undo = this.#about = null;
    this.#prompt = enter ? {mode:"enter", value:""} : say();
  }

  // Only a lesson transition writes to storage. Resetting the view leaves it intact.
  #setPrompt(next: Prompt) {
    const previous = this.#prompt;
    this.#prompt = next;
    const draft = lessonDraft(next);
    if (draft || lessonDraft(previous)) this.#saveDraft?.(draft);
  }

  resumeLesson(mark: Mark | null | undefined, saved: unknown): boolean {
    const draft = savedLesson(mark, saved);
    if (draft) this.#setPrompt(draft);
    return !!draft;
  }

  type(value: string) {
    // Even if the new text is deleted, a late hint must not take over.
    if (this.#request?.action === "listen") this.#request = null;
    if (this.busy) return;
    const p = this.prompt;
    if (p.mode === "create") {
      this.#setPrompt({mode:"enter", value});
    } else if (p.mode === "preview") {
      this.#setPrompt({...say(value), resume:p.resume});
    } else {
      this.#setPrompt({...p, value});
    }
  }

  namePlace(value: string, previous: string | undefined) {
    if (this.canSpeak) this.#setPrompt({mode:"place", value, previous, resume:suspend(this.prompt)});
  }

  edit() {
    const p = this.prompt;
    // Keep a rejected correction. An explicit "Edit" recovers the reviewed definition.
    if (!this.busy && p.mode === "confirm") this.#setPrompt(revision(p));
  }

  dismiss() {
    if (this.canSpeak || (!this.busy && ["name","place","teach","confirm"].includes(this.prompt.mode))) {
      this.#setPrompt(restore(this.prompt.mode === "preview" ? suspend(this.prompt) : setAside(this.prompt)));
    }
  }

  // This receipt lives only in the current visit, outside drafts and bookmarks.
  canUndo(last: Turn | null | undefined): boolean {
    return !!this.#undo && this.prompt.mode === "say" && last?.undoable === this.#undo.issue;
  }

  hearthChanged(): boolean {
    if (this.#request?.action === "listen") {
      this.#request = null;
      return true;
    }
    if (this.busy || this.prompt.mode !== "preview" || !this.prompt.hearth) return false;
    this.dismiss();
    return true;
  }

  // Confirmation needs a deliberate choice. Unfamiliar map shortcuts are checked by the server.
  submit(phrases: readonly string[] = []): Command | null {
    const p = this.prompt;
    const text = p.value.replace(/[\r\n]+/g, " ").trim();
    if (this.busy || !text) return null;
    if (p.mode === "teach" && reviewReply(text) === "dismiss") return {action:"dismiss"};
    if (p.mode === "confirm") {
      const reply = reviewReply(text);
      if (reply === "edit" || reply === "dismiss") return {action:reply};
      if (reply) return approval(p, reply);
      return {action:"teach", text};
    }
    if (p.mode === "say" && !familiar(text, phrases)) {
      const find = text.match(/^find (.+)$/i) || text.match(/^how(?:’s|'s| is) the fire at (.+?)\??$/i);
      if (find) return {action:"find", text:find[1]!};
    }
    const actions = {enter:"enter", create:"enter", place:"name", name:"invent", teach:"teach"} as const;
    return {action:p.mode in actions ? actions[p.mode as keyof typeof actions] : "say", text};
  }

  begin(action: Action, text = "", source: Source = "input", {reply}: { reply?: Approval } = {}): Request | null {
    const p = this.prompt;
    if (this.busy || !allowed[p.mode]?.includes(action)) return null;
    const about = this.#about && (action === "say" || action === "command") ? {about:this.#about.words} : {};
    let request: Request;
    if (action === "confirm") {
      if (p.mode !== "confirm") return null;
      const choice = this.canApprove ? approval(p, reply) : this.submit();
      if (!p.proposal || choice?.action !== "confirm") return null;
      request = {action, text, extra:{try_now:choice.tryNow, proposal:p.proposal, question:p.question, definition:p.definition}};
    } else if (action === "undo") {
      if (!this.#undo) return null;
      request = {action, text, extra:{source, ...this.#undo}};
    } else if (action === "name") {
      if (p.mode !== "place") return null;
      request = {action, text, extra:{source, previous:p.previous}};
    } else if (action === "enter") {
      request = {action, text, extra:{source, create:p.mode === "create" && text === p.value}};
    } else if (action === "teach") {
      if (p.mode !== "teach" && p.mode !== "confirm") return null;
      const definition = p.definition && /^(just|only) /i.test(text) ? {definition:p.definition} : {};
      request = {action, text, extra:{source, question:p.question, ...definition}};
    } else if (action === "say" && p.mode === "preview" && p.words === text) {
      request = {action, text, extra:{...about, source:p.source, reading:p.reading, hearth:p.hearth}};
    } else {
      request = {action, text, extra:{source, ...about}};
    }
    // Release the pose as soon as the player acts. Only a fresh reading can restore it.
    if ((p.mode === "preview" || p.mode === "confirm") && p.forest_loss) this.#setPrompt({...p, forest_loss:false});
    this.#request = request;
    return request;
  }

  receive(request: Request | null, reply: Heard): boolean {
    if (!request || this.#request !== request) return false;
    this.#request = null;
    if ("failed" in reply && reply.failed) {
      // Words the keeper will not hear are not carried into the next request.
      if ("about" in request.extra) this.#about = null;
      // The error replaced the warning. Keep drafts, never the old approval.
      if (this.prompt.mode === "preview") this.dismiss();
      else if (this.prompt.mode === "confirm") this.edit();
      return true;
    }
    if (request.action === "enter" || "mark" in reply || "missing" in reply) {
      this.#setPrompt("missing" in reply ? {mode:"create", value:reply.title} : {mode:"arriving", value:""});
      return true;
    }
    if (["say", "command", "preview", "confirm"].includes(request.action)) {
      this.#about = reply.about ? {words:reply.about, arrival:reply.arrival} : null;
    }
    const trial = request.action === "confirm" && request.extra.try_now;
    // An accepted trial replaces the previous Undo even if its cast is blocked.
    if (request.action === "undo" || (trial && reply.learned)) this.#undo = null;
    const reviewed = this.prompt;
    this.#setPrompt(nextPrompt(this.prompt, request, reply));
    if (reply.issue) {
      this.#issue = {id:reply.issue, undo:reply.undo};
      // Keep only the drawing instructions on this turn. The approval and
      // draft are gone, and every poll still supplies the live clearing.
      if (trial && reviewed.mode === "confirm" && reviewed.question?.mark && reviewed.demonstration) {
        this.#issue.preview = {mode:"confirm", question:{mark:reviewed.question.mark}, demonstration:reviewed.demonstration};
      }
    }
    return true;
  }

  complete(receipt: Receipt | Turn | null | undefined, last: Receipt | Turn | null | undefined = receipt): Settled | null {
    const pending = last?.status === "open" || last?.status === "building";
    const undoable = last && "undoable" in last ? last.undoable : undefined;
    if (this.#undo && !pending && undoable !== this.#undo.issue) this.#undo = null;
    if (!this.#issue) return null;
    if (last && last.id > this.#issue.id) this.clearCastingPreview();
    if (!receipt?.line || receipt.id < this.#issue.id || receipt.status === "open" || receipt.status === "building") return null;
    const {id, undo} = this.#issue;
    this.#issue = null;
    if (receipt.id !== id) return {line:"The clearing changed again. Check the Chronicle."};
    const merged = receipt.status === "merged";
    const told = "changed" in receipt || "spell" in receipt ? receipt as Receipt : undefined;
    if (merged && undo && (undoable === id || (pending && told?.changed))) {
      this.#undo = {issue:id, undo};
    }
    const result: Settled = {line:receipt.line};
    if (merged && told?.spell) {
      result.spell = told.spell;
      result.learned = told.learned;
      result.sprig = told.sprig;
    }
    return result;
  }
}
