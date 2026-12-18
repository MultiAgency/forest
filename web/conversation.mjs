import { pictured } from "./clearing-model.mjs";

// One active prompt. A detour carries the player's original input until it
// ends. Only a review has a proposal, and only a preview has a reading.
const say = (value = "") => ({mode:"say", value});
// Comparing previews keeps one way back. Editing between them adds another
// draft, newest first. Only the player's text travels across these detours.
function suspend({mode, value, draft, resume}) {
  const original = mode === "say" ? value : draft;
  return original ? [original, ...(resume || [])] : resume;
}

function restore([value, ...earlier] = []) {
  return earlier.length ? {...say(value), resume:earlier} : say(value);
}
const answer = value => value.trim().toLowerCase().replace(/[.!?]+$/, "");

// The spirit's question says what yes does. Typed replies can ask for more or less.
export const APPROVAL = {yes:"Yes", no:"No thanks"};

function reviewReply(value) {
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
function approval({question, tries}, reply = "yes") {
  if (question?.memory) return {action:"confirm", tryNow:false};
  const tryNow = question?.color_pattern === true || (reply === "yes" ? tries === true : reply === "try");
  return {action:"confirm", tryNow};
}

// Only the words survive an interruption. An approval belongs to the review
// currently on screen. This also reads older tabs that saved a whole review.
function draftMeaning(p) {
  if (p.mode === "teach") return p.value;
  if (p.mode === "confirm" && p.value?.trim() && !reviewReply(p.value)) return p.value;
  return p.definition;
}

function lessonDraft(prompt) {
  const {mode, value, definition, question, resume} = prompt;
  if (mode === "name") return {mode, value, definition, resume};
  // Older tabs kept only the definition when a review expired.
  if (mode === "conflict") return {mode:"name", value:"", definition:value, resume};
  if (mode === "teach" || mode === "confirm") {
    return {mode:"teach", value:draftMeaning(prompt), question, resume,
            ...(definition && {definition})};
  }
  return null;
}

// Highlighting and shortcut routing must agree. Only normalize for comparison.
export function familiar(value, phrases) {
  const words = answer(value).trimEnd().replace(/\s+/g, " ").replace(/\bcosy\b/g, "cozy");
  return !!words && !!phrases?.includes(words);
}

const allowed = {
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
function nextPrompt(p, {action, text, extra}, reply) {
  if (action === "undo" || action === "listen") return p;
  if (action === "enter") {
    return reply.missing ? {mode:"create", value:reply.title} : {mode:"arriving", value:""};
  }
  const resume = action === "preview" ? suspend(p) : p.resume;
  const {question, proposal, definition, words, reading, origin, hearth} = reply;
  const meaning = action === "say" ? definition : draftMeaning(p);
  // Keep an expired edit, but never attach it to a different question.
  const expired = reply.stale && (action === "teach" || action === "confirm");
  if (expired || reply.name_needed) {
    return {mode:"name", definition:meaning || "", value:action === "invent" ? p.value : "", resume};
  }
  if (reply.naming !== undefined) return {mode:"place", value:reply.naming, previous:reply.previous, resume};
  if (reply.confirm) return {mode:"confirm", value:"", question, proposal, definition, resume,
                             demonstration:pictured(reply.demonstration), forest_loss:reply.forest_loss === true,
                             tries:reply.forest_loss !== true};
  if (reply.ask) {
    // A compound request may ask about its next clause after learning this one.
    return {mode:"teach", value:reply.learned ? "" : meaning || "", question, resume};
  }
  if (reading) {
    // A direct warning interrupts the player's own draft. Cancel restores it,
    // but casting consumes it, leaving any earlier suspended text intact.
    const direct = action === "say" && p.mode === "say" && reply.forest_loss && text === words;
    const draft = direct ? p.value : action === "say" ? p.draft : undefined;
    return {mode:"preview", value:words, words, reading, origin, hearth, draft,
            forest_loss:reply.forest_loss === true, whole_request:reply.whole_request,
            command:reply.command, source:extra.source, resume};
  }
  return restore(resume);
}

export class Conversation {
  #prompt = {mode:"enter", value:""};
  #request = null;
  #issue = null;
  #undo = null;
  #saveDraft;
  #about = null;

  constructor(saveDraft) {
    this.#saveDraft = saveDraft;
  }

  get prompt() { return this.#prompt; }
  get busy() { return !!(this.#request || this.#issue) || this.prompt.mode === "arriving"; }
  get locked() { return this.busy && this.#request?.action !== "listen"; }
  get issueId() { return this.#issue?.id; }
  get building() { return !!this.#issue; }
  get castingPreview() { return this.#issue?.preview; }
  forgetStaleAttribution(trace) {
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
    const {mode, value, resume} = this.prompt;
    return !this.busy && mode === "say" && !value && !resume;
  }

  reset(enter = false) {
    this.#request = this.#issue = this.#undo = this.#about = null;
    this.#prompt = enter ? {mode:"enter", value:""} : say();
  }

  // Only a lesson transition writes to storage. Resetting the view leaves it intact.
  #setPrompt(next) {
    const previous = this.#prompt;
    this.#prompt = next;
    const draft = lessonDraft(next);
    if (draft || lessonDraft(previous)) this.#saveDraft?.(draft);
  }

  resumeLesson(mark, saved) {
    if (!mark || (saved?.mark ?? saved?.question?.mark) !== mark) return false;
    const draft = lessonDraft(saved);
    if (typeof draft?.value !== "string") return false;
    // Earlier tabs saved a single suspended request as a string.
    if (typeof draft.resume === "string") draft.resume = draft.resume ? [draft.resume] : undefined;
    if (draft.resume !== undefined && (!Array.isArray(draft.resume) || !draft.resume.length ||
        !draft.resume.every(text => typeof text === "string" && text))) return false;
    if (draft.mode === "teach" && draft.question?.mark !== mark) return false;
    if (draft.mode === "name" && typeof draft.definition !== "string") return false;
    this.#setPrompt(draft);
    return true;
  }

  type(value) {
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

  namePlace(value, previous) {
    if (this.canSpeak) this.#setPrompt({mode:"place", value, previous, resume:suspend(this.prompt)});
  }

  edit() {
    const p = this.prompt;
    // Keep a rejected correction. An explicit "Edit" recovers the reviewed definition.
    if (!this.busy && p.mode === "confirm") this.#setPrompt(lessonDraft(p));
  }

  dismiss() {
    if (this.canSpeak || (!this.busy && ["name","place","teach","confirm"].includes(this.prompt.mode))) {
      this.#setPrompt(restore(this.prompt.mode === "preview" ? suspend(this.prompt) : this.prompt.resume));
    }
  }

  // This receipt lives only in the current visit, outside drafts and bookmarks.
  canUndo(last) {
    return !!this.#undo && this.prompt.mode === "say" && last?.undoable === this.#undo.issue;
  }

  hearthChanged() {
    if (this.#request?.action === "listen") {
      this.#request = null;
      return true;
    }
    if (this.busy || !this.prompt.hearth) return false;
    this.dismiss();
    return true;
  }

  // Confirmation needs a deliberate choice. Unfamiliar map shortcuts are checked by the server.
  submit(phrases = []) {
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
      if (find) return {action:"find", text:find[1]};
    }
    const actions = {enter:"enter", create:"enter", place:"name", name:"invent", teach:"teach"};
    return {action:actions[p.mode] || "say", text};
  }

  begin(action, text = "", source = "input", {reply} = {}) {
    const p = this.prompt;
    if (this.busy || !allowed[p.mode].includes(action)) return null;
    const extra = action === "confirm" ? {} : {source};
    if (this.#about && (action === "say" || action === "command")) extra.about = this.#about.words;
    if (action === "confirm") {
      const choice = this.canApprove ? approval(p, reply) : this.submit();
      if (!p.proposal || choice?.action !== "confirm") return null;
      Object.assign(extra, {try_now:choice.tryNow, proposal:p.proposal, question:p.question, definition:p.definition});
    }
    if (action === "undo") {
      if (!this.#undo) return null;
      Object.assign(extra, this.#undo);
    }
    if (action === "name") extra.previous = p.previous;
    if (action === "enter") extra.create = p.mode === "create" && text === p.value;
    if (action === "teach") {
      extra.question = p.question;
      if (p.definition && /^(just|only) /i.test(text)) extra.definition = p.definition;
    }
    if (action === "say" && p.mode === "preview" && p.words === text) {
      Object.assign(extra, {source:p.source, reading:p.reading, hearth:p.hearth});
    }
    // Release the pose as soon as the player acts. Only a fresh reading can restore it.
    if (p.forest_loss) this.#setPrompt({...p, forest_loss:false});
    this.#request = {action, text, extra};
    return this.#request;
  }

  receive(request, reply) {
    if (!request || this.#request !== request) return false;
    this.#request = null;
    if (reply.failed) {
      // The error replaced the warning. Keep drafts, never the old approval.
      if (this.prompt.mode === "preview") this.dismiss();
      else if (this.prompt.mode === "confirm") this.edit();
      return true;
    }
    if (["say", "command", "preview", "confirm"].includes(request.action)) {
      this.#about = reply.about ? {words:reply.about, arrival:reply.arrival} : null;
    }
    const trial = request.action === "confirm" && request.extra.try_now;
    // An accepted trial replaces the previous Undo even if its cast is blocked.
    if (request.action === "undo" || (trial && reply.learned)) this.#undo = null;
    const {demonstration, question} = this.prompt;
    this.#setPrompt(nextPrompt(this.prompt, request, reply));
    if (reply.issue) {
      this.#issue = {id:reply.issue, undo:reply.undo};
      // Keep only the drawing instructions on this turn. The approval and
      // draft are gone, and every poll still supplies the live clearing.
      if (trial && question?.mark && demonstration) {
        this.#issue.preview = {mode:"confirm", question:{mark:question.mark}, demonstration};
      }
    }
    return true;
  }

  complete(receipt, last = receipt) {
    const pending = last?.status === "open" || last?.status === "building";
    if (this.#undo && !pending && last?.undoable !== this.#undo.issue) this.#undo = null;
    if (!this.#issue) return null;
    if (last?.id > this.#issue.id) this.clearCastingPreview();
    if (!receipt?.line || receipt.id < this.#issue.id || receipt.status === "open" || receipt.status === "building") return null;
    const {id, undo} = this.#issue;
    this.#issue = null;
    if (receipt.id !== id) return {line:"The clearing changed again. Check the Chronicle."};
    const merged = receipt.status === "merged";
    if (merged && undo && (last?.undoable === id || (pending && receipt.changed))) {
      this.#undo = {issue:id, undo};
    }
    const result = {line:receipt.line};
    if (merged && receipt.spell) {
      result.spell = receipt.spell;
      result.learned = receipt.learned;
      result.sprig = receipt.sprig;
    }
    return result;
  }
}
