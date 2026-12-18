// One active prompt. A detour carries the player's original input until it
// ends. Only a review has a proposal, and only a preview has a reading.
const say = (value = "") => ({mode:"say", value});
// A preview's suggested words are never a draft of the player's own.
const suspend = prompt => prompt.resume || (prompt.mode === "say" ? prompt.value : "");
const answer = value => value.trim().toLowerCase().replace(/[.!?]+$/, "");

function reviewReply(value) {
  const words = answer(value);
  if (words === "yes") return "save";
  if (/^yes,? (?:and )?(?:try|cast) it$/.test(words)) return "input";
  if (/^no(?:,?\s+(?:thanks|thank you))?$/.test(words) ||
      ["nope", "not now", "never mind", "nevermind", "cancel"].includes(words)) return "dismiss";
  if (words === "edit") return "edit";
  return null;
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
function nextPrompt(p, {action, extra}, reply) {
  if (action === "undo" || action === "listen") return p;
  if (action === "enter") {
    return reply.missing ? {mode:"create", value:reply.title} : {mode:"arriving", value:""};
  }
  const resume = action === "preview" ? suspend(p) : p.resume || "";
  const {question, proposal, definition, words, reading, origin, hearth} = reply;
  const meaning = action === "say" ? definition : draftMeaning(p);
  // Keep an expired edit, but never attach it to a different question.
  const expired = reply.stale && (action === "teach" || action === "confirm");
  if (expired || reply.name_needed) {
    return {mode:"name", definition:meaning || "", value:action === "invent" ? p.value : "", resume};
  }
  if (reply.naming !== undefined) return {mode:"place", value:reply.naming, previous:reply.previous, resume};
  if (reply.confirm) return {mode:"confirm", value:"", question, proposal, definition, resume,
                             demonstration:reply.demonstration};
  if (reply.ask) {
    // A compound request may ask about its next clause after learning this one.
    return {mode:"teach", value:reply.learned ? "" : meaning || "", question, resume};
  }
  if (reading) return {mode:"preview", value:words, words, reading, origin, hearth,
                       command:reply.command, source:extra.source, resume};
  return say(resume);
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
  get canSpeak() { return !this.busy && ["say", "preview"].includes(this.prompt.mode); }
  get idle() { return !this.busy && this.prompt.mode === "say" && !this.prompt.value; }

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
    if (typeof draft?.value !== "string" || typeof (draft.resume ?? "") !== "string") return false;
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
    if (!this.busy && p.mode === "confirm") this.#setPrompt(lessonDraft({...p, value:""}));
  }

  dismiss() {
    if (this.canSpeak || (!this.busy && ["name","place","teach","confirm"].includes(this.prompt.mode))) {
      this.#setPrompt(say(this.prompt.resume));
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
      if (reply && p.question?.color_pattern) return {action:"confirm", source:"input"};
      if (reply) return {action:"confirm", source:p.question?.memory ? "save" : reply};
      return {action:"teach", text};
    }
    if (p.mode === "say" && !familiar(text, phrases)) {
      const find = text.match(/^find (.+)$/i) || text.match(/^how(?:’s|'s| is) the fire at (.+?)\??$/i);
      if (find) return {action:"find", text:find[1]};
    }
    const actions = {enter:"enter", create:"enter", place:"name", name:"invent", teach:"teach"};
    return {action:actions[p.mode] || "say", text};
  }

  begin(action, text = "", source = "input") {
    const p = this.prompt;
    if (this.busy || !allowed[p.mode].includes(action)) return null;
    const extra = {source};
    if (this.#about && (action === "say" || action === "command")) extra.about = this.#about;
    if (action === "confirm" && p.value.trim()) {
      const reply = this.submit();
      if (reply?.action !== "confirm") return null;
      extra.source = reply.source;
    }
    if (action === "undo") {
      if (!this.#undo) return null;
      Object.assign(extra, this.#undo);
    }
    if (action === "name") extra.previous = p.previous;
    if (action === "enter") extra.create = p.mode === "create" && text === p.value;
    if (action === "confirm") Object.assign(extra, {proposal:p.proposal, question:p.question, definition:p.definition});
    if (action === "teach") {
      extra.question = p.question;
      if (p.definition && /^(just|only) /i.test(text)) extra.definition = p.definition;
    }
    if (action === "say" && p.mode === "preview" && p.words === text) {
      Object.assign(extra, {source:p.source, reading:p.reading, hearth:p.hearth});
    }
    this.#request = {action, text, extra};
    return this.#request;
  }

  receive(request, reply) {
    if (!request || this.#request !== request) return false;
    this.#request = null;
    if (reply.failed) {
      // A lost confirmation may already have taught the words. Never replay it.
      if (request.action === "confirm") this.#setPrompt(lessonDraft(this.prompt));
      return true;
    }
    if (["say", "command", "preview", "confirm"].includes(request.action)) {
      this.#about = reply.about || null;
    }
    if (request.action === "undo") this.#undo = null;
    this.#setPrompt(nextPrompt(this.prompt, request, reply));
    if (reply.issue) this.#issue = {id:reply.issue, undo:reply.undo};
    return true;
  }

  complete(receipt, last = receipt) {
    const pending = last?.status === "open" || last?.status === "building";
    if (this.#undo && !pending && last?.undoable !== this.#undo.issue) this.#undo = null;
    if (!this.#issue || !receipt?.line || receipt.id < this.#issue.id) return null;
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
