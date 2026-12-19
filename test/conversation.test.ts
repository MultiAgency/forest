import { test, type TestContext } from "node:test";
import assert from "node:assert/strict";
import { APPROVAL, Conversation } from "../web/src/conversation.ts";
import type { Action, Heard, Lesson, Request, Source } from "../web/src/conversation.ts";
import { Mark, TurnId } from "../web/src/contract.ts";
import type { Forest, Turn } from "../web/src/contract.ts";
import { arrive, discover, loadLesson as storedLesson, saveLesson, seen } from "../web/src/session.ts";

const cue = {cue:"observe"};
const reading = {words:"wake the coals", reading:"before", origin:"Silver Fold"};
const review = {confirm:true, proposal:"p1", question:"q1", definition:"I mean gather wood"};

// These tests write only the fields a reply needs, and tokens the conversation
// never reads. Each loose value is given its type here, once.
type Loose = Readonly<Record<string, unknown>>;
const heard = (reply: Loose) => reply as Heard;
const told = (turn: Loose) => turn as Turn;
const forest = (snapshot: Loose) => snapshot as Forest;
const act = (name: string) => name as Action;
const markOf = (name: string) => Mark.make(name);
const loadLesson = (name: string) => storedLesson(markOf(name)) as Loose | null;
// A field that only some prompts, requests or drafts carry.
const read = (from: unknown, key: string) => (from as Loose)[key];
const extra = (request: Request | null) => request!.extra as Loose;

function settled(name?: string) {
  const c = new Conversation(name ? draft => saveLesson(markOf(name), draft) : undefined);
  c.reset();
  return c;
}

function reply(c: Conversation, action: string, response: Loose, text?: string, source?: string) {
  const request = c.begin(act(action), text, source as Source | undefined);
  assert.ok(request, action + " is available");
  assert.ok(c.receive(request, heard(response)));
  return extra(request);
}

// The page's window, as a test may replace it.
type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;
const page: { window?: { sessionStorage: Store } } = globalThis;

function tabStorage(t: TestContext) {
  const items = new Map<string, string>();
  const sessionStorage: Store = {
    getItem: key => items.get(key) ?? null,
    setItem: (key, value) => items.set(key,value),
    removeItem: key => items.delete(key)
  };
  const previous = page.window;
  page.window = {sessionStorage};
  t.after(() => {
    if (previous) page.window = previous;
    else delete page.window;
  });
  return items;
}

test("entry waits for its clearing, and reset invalidates earlier replies", () => {
  const c = new Conversation();
  c.type("Ash");
  reply(c, "enter", {mark:"local"}, "Ash");
  assert.equal(c.begin("enter","Ash"), null);
  assert.equal(c.submit(), null);
  c.reset();
  const pending = c.begin("say", "twilight");
  c.reset(true);
  assert.equal(c.receive(pending, heard(review)), false);
  assert.deepEqual(c.prompt, {mode:"enter", value:""});
});

test("late ideas cannot replace typing, even after erasing the text", () => {
  const c = settled();
  const hint = c.begin("listen");
  assert.ok(!c.locked);
  c.type("h");
  c.type("");
  const next = c.begin("preview", reading.words);
  assert.equal(c.receive(hint, heard(cue)), false);
  assert.ok(c.busy);
  assert.ok(c.receive(next, heard(reading)));
  assert.equal(c.prompt.mode, "preview");
});

test("listening leaves ordinary speech available and rejects late observations", () => {
  const c = settled();
  for (const text of ["yes", "no", "Yes!", "No, thanks."]) {
    reply(c, "listen", cue);
    assert.ok(c.idle);
    c.type(text);
    assert.deepEqual(c.submit(), {action:"say", text});
    c.type("");
  }
  reply(c, "listen", cue);
  assert.equal(c.hearthChanged(), false);
  assert.ok(c.idle);
  const delayed = c.begin("listen");
  assert.ok(c.hearthChanged());
  assert.equal(c.receive(delayed, heard(cue)), false);
});

test("a change in the hearth invalidates a preview that would spend wood", () => {
  const c = settled();
  const hearth = [1, "embers", 2, 3, 0];
  reply(c, "preview", {...reading, hearth}, reading.words, "map");
  assert.ok(c.hearthChanged());
  assert.ok(c.idle);
  reply(c, "preview", {...reading, hearth}, reading.words, "map");
  assert.deepEqual(extra(c.begin("say", reading.words)).hearth, hearth);
});

test("forest loss belongs only to the active reading and never travels with a cast", () => {
  const c = settled();
  const risk = {...reading, forest_loss:true, hearth:[1,"embers",2,3,0]};
  function preview() {
    reply(c, "preview", risk, reading.words, "book");
    assert.equal(read(c.prompt, "forest_loss"), true);
  }
  c.type("unfinished");
  preview();
  c.dismiss();
  assert.deepEqual(c.prompt, {mode:"say", value:"unfinished"});
  preview();
  c.type("a different spell");
  assert.equal(read(c.prompt, "forest_loss"), undefined);
  preview();
  assert.ok(c.hearthChanged());
  assert.equal(read(c.prompt, "forest_loss"), undefined);
  preview();
  reply(c, "preview", {...reading, forest_loss:false}, reading.words, "book");
  assert.equal(read(c.prompt, "forest_loss"), false);
  preview();
  const cast = c.begin("say", reading.words);
  assert.equal(read(c.prompt, "forest_loss"), false);
  assert.deepEqual(extra(cast), {source:"book", reading:reading.reading, hearth:risk.hearth});
  assert.equal(c.begin("say", reading.words), null);
  c.receive(cast, heard({failed:true}));
  assert.deepEqual(c.prompt, {mode:"say", value:"a different spell", resume:["unfinished"]});
  reply(c, "say", {...risk, reading:"revised"}, reading.words);
  assert.equal(read(c.prompt, "forest_loss"), true);
  reply(c, "say", {issue:10}, reading.words);
  assert.equal(read(c.prompt, "forest_loss"), undefined);
  assert.equal(c.castingPreview, undefined);
});

test("a lost replacement preview drops the old reading and restores the player's draft", () => {
  const c = settled();
  for (const draft of ["", "gather wood, then "]) {
    c.type(draft);
    reply(c, "preview", {...reading, forest_loss:true}, reading.words, "book");
    reply(c, "preview", {failed:true}, "evening mist", "book");
    assert.deepEqual(c.prompt, {mode:"say", value:draft});
    assert.deepEqual(c.submit(), draft ? {action:"say", text:draft.trim()} : null);
  }
  c.type(reading.words);
  assert.deepEqual(reply(c, "say", {}, reading.words), {source:"input"});
});

test("a failed lesson edit stays editable and erasing it cannot approve the old review", t => {
  tabStorage(t);
  const c = settled("pine");
  const question = {mark:"pine"};
  reply(c, "say", {...review, question, forest_loss:true, definition:"build a fire pit"});
  c.type("wear copper");
  reply(c, "teach", {failed:true}, c.prompt.value);
  assert.equal(c.prompt.mode, "teach");
  assert.equal(c.prompt.value, "wear copper");
  assert.equal(read(loadLesson("pine"), "value"), "wear copper");
  c.type("");
  assert.equal(c.canApprove, false);
  assert.equal(c.begin("confirm"), null);
  c.type("wear silver");
  assert.deepEqual(c.submit(), {action:"teach", text:"wear silver"});
  assert.equal(reply(c, "teach", {...review, question, proposal:"p2", definition:c.prompt.value},
                     c.prompt.value).question, question);
  assert.equal(extra(c.begin("confirm")).proposal, "p2");
});

test("trial risk belongs to the review, never to a draft or approval", t => {
  tabStorage(t);
  const c = settled("pine");
  const risky = {...review, forest_loss:true, question:{mark:"pine"}, definition:"build a fire pit"};
  reply(c, "say", risky);
  assert.equal(read(c.prompt, "forest_loss"), true);
  assert.equal(read(loadLesson("pine"), "forest_loss"), undefined);
  c.edit();
  assert.equal(read(c.prompt, "forest_loss"), undefined);
  reply(c, "teach", risky);
  c.dismiss();
  assert.ok(c.idle);
  assert.equal(read(c.prompt, "forest_loss"), undefined);
  // Where trying would end the forest, yes only remembers. Trying must be asked for.
  for (const [words, tryNow] of [["", false], [APPROVAL.yes, false], ["Yes, try it", true], ["Yes, cast it", true],
                                 ["Try it here.", true], ["Just remember it", false], ["Not here.", false]] as const) {
    reply(c, "say", risky);
    c.type(words);
    const approval = c.begin("confirm");
    assert.equal(extra(approval).try_now, tryNow);
    assert.ok(!("forest_loss" in extra(approval)));
    assert.equal(read(c.prompt, "forest_loss"), false);
    c.receive(approval, heard({learned:true}));
    assert.ok(c.idle);
  }
});

test("a new subject or a known expression overrides a shortcut", () => {
  const c = settled();
  reply(c, "listen", cue);
  c.type("hang a lantern");
  assert.deepEqual(c.submit(), {action:"say", text:"hang a lantern"});
  c.type("find the moon");
  assert.equal(c.submit()!.action, "find");
  assert.equal(c.submit(["find the moon"])!.action, "say");
});

test("a saved lesson and a command with the same words have separate approvals", () => {
  const c = settled();
  const words = "bring flowers from Rowan";
  const choice = {...reading, words, command:"Bring flowers"};
  c.type(words);
  reply(c, "say", choice, words);
  assert.equal(read(c.prompt, "command"), "Bring flowers");
  assert.deepEqual(reply(c, "command", {failed:true}, words), {source:"input"});
  assert.ok(c.idle);
  assert.equal(c.submit(), null);
  reply(c, "say", choice, words);
  assert.deepEqual(c.submit(), {action:"say", text:words});
  const revised = {...reading, words, reading:"after"};
  assert.equal(reply(c, "say", revised, words).reading, "before");
  assert.equal(read(c.prompt, "reading"), "after");
  assert.equal(read(c.prompt, "command"), undefined);
  c.type(words + " instead");
  assert.deepEqual(reply(c, "say", {}, c.prompt.value), {source:"input"});
  reply(c, "say", choice, words);
  c.dismiss();
  assert.ok(c.idle);
});

test("familiar words take precedence over shortcuts without rewriting the utterance", () => {
  const c = settled();
  for (const [words, phrase, shortcut] of [
    ["find a cosy   place!", "find a cozy place", "find"],
    ["How is the fire at Moss?", "how is the fire at moss", "find"]
  ] as const) {
    c.type(words);
    assert.equal(c.submit()!.action, shortcut);
    assert.deepEqual(c.submit([phrase]), {action:"say", text:words});
  }
});

test("a draft survives a book preview, a name collision, a revision and cancellation", () => {
  const c = settled();
  c.type("before the last light ");
  reply(c, "preview", reading, reading.words, "book");
  assert.equal(c.hearthChanged(), false);
  c.type("warm welcome means "+reading.words);
  reply(c, "say", {name_needed:true,definition:reading.words}, c.prompt.value);
  c.type("warm welcome");
  reply(c, "invent", {name_needed:true}, c.prompt.value);
  assert.equal(c.prompt.value, "warm welcome");
  c.type("welcome home");
  reply(c, "invent", {ask:true, question:"q0"}, c.prompt.value);
  assert.equal(c.prompt.value, reading.words);
  c.type("sing starlight");
  const first = reply(c, "teach", {ask:true, question:"retry"}, c.prompt.value);
  assert.equal(first.question, "q0");
  assert.equal(c.prompt.value, "sing starlight");
  c.type(review.definition);
  assert.equal(reply(c, "teach", review, c.prompt.value).question, "retry");
  assert.equal(c.submit(), null);
  c.edit();
  assert.equal(c.prompt.value, review.definition);
  assert.equal(c.begin("confirm"), null);
  c.dismiss();
  assert.deepEqual(c.prompt, {mode:"say", value:"before the last light "});
});

test("erasing an edited preview still leaves the original draft waiting", () => {
  const c = settled();
  const draft = "silver reeds means wear silver, then ";
  c.type(draft);
  reply(c, "preview", reading, reading.words, "book");
  c.type("wake the coals, then ");
  c.type("");
  assert.equal(c.idle, false);
  assert.equal(c.submit(), null);
  c.dismiss();
  assert.deepEqual(c.prompt, {mode:"say", value:draft});
  c.type("");
  assert.ok(c.idle);
});

test("comparing spells only suspends the player's own words, including edits between previews", t => {
  tabStorage(t);
  const c = settled("fern");
  const original = "keep copper means wear copper, then ";
  const edit = "mist light means glow hour, then ";
  const second = {...reading, words:"reed bed"};
  c.type(original);
  reply(c, "preview", reading);
  c.type(edit);
  reply(c, "preview", second);
  reply(c, "preview", reading);
  c.dismiss();
  assert.equal(c.prompt.value, edit);
  assert.equal(read(c.prompt, "reading"), undefined);
  c.dismiss();
  assert.deepEqual(c.prompt, {mode:"say", value:original});

  reply(c, "preview", reading);
  c.type(edit);
  reply(c, "preview", second);
  c.type("a new lesson");
  reply(c, "say", {...review, question:{mark:"fern"}});
  const saved = loadLesson("fern");
  const back = settled("fern");
  assert.equal(back.resumeLesson(markOf("fern"), {...saved, resume:[{proposal:"old"}]}), false);
  assert.ok(back.resumeLesson(markOf("fern"), saved));
  assert.equal(back.begin("confirm"), null);
  back.dismiss();
  assert.equal(back.prompt.value, edit);
  back.dismiss();
  assert.deepEqual(back.prompt, {mode:"say", value:original});
});

test("a preview carries its reading and source through re-review, only until edited", () => {
  const c = settled();
  reply(c, "preview", reading, reading.words, "map");
  const request = reply(c, "say", {...reading, reading:"after"}, reading.words);
  assert.equal(request.source, "map");
  assert.equal(request.reading, "before");
  assert.equal(read(c.prompt, "reading"), "after");
  assert.equal(read(c.prompt, "source"), "map");
  c.type("something else");
  assert.deepEqual(reply(c, "say", {}, c.prompt.value), {source:"input"});
});

test("naming a place from a suggestion restores a separate draft on success or cancel", () => {
  for (const save of [false, true]) {
    const c = settled();
    c.type("unfinished");
    reply(c, "preview", reading, reading.words, "suggestion");
    c.namePlace("Wake the Coals", undefined);
    reply(c, "name", {failed:true}, c.prompt.value);
    assert.equal(c.prompt.value, "Wake the Coals");
    if (save) reply(c, "name", {title:c.prompt.value}, c.prompt.value);
    else c.dismiss();
    assert.equal(c.prompt.value, "unfinished");
  }
});

test("typing a revision retires approval and a stale edit cannot attach to another lesson", () => {
  const c = settled();
  reply(c, "say", review);
  c.type("wear copper");
  assert.equal(c.begin("confirm"), null);
  assert.equal(c.submit()!.action, "teach");
  const request = reply(c, "teach", {...review, stale:true, proposal:"p2"}, c.prompt.value);
  assert.equal(request.question, "q1");
  assert.equal(c.prompt.mode, "name");
  assert.equal(read(c.prompt, "definition"), "wear copper");
  assert.equal(c.begin("confirm"), null);
  c.type("sunset");
  reply(c, "invent", {ask:true, question:"q3"}, c.prompt.value);
  assert.equal(c.prompt.value, "wear copper");
  assert.equal(read(c.prompt, "question"), "q3");
  assert.equal(c.begin("confirm"), null);
});

test("only lesson edits and exits save drafts, independently of rendering", () => {
  const writes: (Lesson | null)[] = [];
  const c = new Conversation(draft => writes.push(draft));
  c.reset();
  c.type("an ordinary request");
  reply(c, "preview", reading);
  c.dismiss();
  assert.deepEqual(writes, []);

  reply(c, "preview", reading);
  c.type("greeting means wake the coals");
  reply(c, "say", {name_needed:true,definition:"wake the coals"}, c.prompt.value);
  c.type("wake the woods");
  assert.deepEqual(writes.at(-1), {
    mode:"name", value:"wake the woods", definition:"wake the coals", resume:["an ordinary request"]
  });
  c.dismiss();
  assert.equal(writes.at(-1), null);
  assert.equal(writes.length, 3);
  c.type("another request");
  assert.equal(writes.length, 3);
});

test("missing or unreadable tab storage leaves the conversation usable", t => {
  const store = tabStorage(t);
  store.set("spark-lesson-fern", "{");
  const c = settled("fern");
  assert.equal(c.resumeLesson(markOf("fern"), loadLesson("fern")), false);
  Object.defineProperty(window, "sessionStorage", {get() { throw Error("disabled"); }});
  assert.equal(loadLesson("fern"), null);
  reply(c, "say", {name_needed:true,definition:"wear copper"}, "morning means wear copper");
  c.type("quiet woods");
  assert.deepEqual(c.submit(), {action:"invent", text:"quiet woods"});
  c.dismiss();
  assert.ok(c.idle);
});

test("collisions during editing or confirmation preserve the whole definition through renaming", t => {
  tabStorage(t);
  for (const collision of ["teach", "confirm"]) {
    const c = settled("fern"), question = {mark:"fern",words:"moon rise",inventing:true};
    const meaning = "wake the coals, then hang a lantern";
    c.type("my unfinished request");
    reply(c, "preview", reading);
    c.type("greeting means wake the coals");
    reply(c, "say", {name_needed:true,definition:"wake the coals"}, c.prompt.value);
    c.type(question.words);
    reply(c, "invent", {ask:true,question}, c.prompt.value);
    c.type(meaning);
    if (collision === "confirm") reply(c, "teach", {...review,question,definition:meaning}, meaning);
    reply(c, collision, {name_needed:true}, c.prompt.value);
    assert.equal(c.prompt.mode,"name");
    c.type("moon glow");
    reply(c, "invent", {name_needed:true}, c.prompt.value);
    const restored = settled("fern");
    assert.equal(restored.resumeLesson(markOf("ash"), loadLesson("fern")),false);
    assert.ok(restored.resumeLesson(markOf("fern"), loadLesson("fern")));
    assert.equal(restored.prompt.value,"moon glow");
    const next = {...question, words:"moon bloom"};
    restored.type(next.words);
    reply(restored, "invent", {ask:true, question:next}, next.words);
    assert.equal(restored.prompt.value,meaning);
    assert.equal(restored.begin("confirm"),null);
    assert.equal(restored.begin(act("cancel")),null);
    restored.reset();
    assert.ok(restored.resumeLesson(markOf("fern"), loadLesson("fern")));
    assert.equal(restored.prompt.value, meaning);
    assert.deepEqual(read(restored.prompt, "question"), next);
    restored.dismiss();
    assert.equal(restored.prompt.value,"my unfinished request");
    assert.equal(loadLesson("fern"),null);
  }
});

test("saved reviews contain editable text only and disappear as soon as teaching succeeds", t => {
  const store = tabStorage(t);
  const c = settled("fern"), question = {mark:"fern",words:"glow"};
  reply(c, "say", {...review,question});
  const key = "spark-lesson-fern";
  assert(!("proposal" in JSON.parse(store.get(key)!)));
  const fresh = settled("fern");
  assert.ok(fresh.resumeLesson(markOf("fern"), loadLesson("fern")));
  assert.equal(fresh.prompt.value, review.definition);
  assert.equal(fresh.begin("confirm"),null);
  // Older tabs may have saved the full approval before an update.
  store.set(key, JSON.stringify(c.prompt));
  assert.ok(fresh.resumeLesson(markOf("fern"), loadLesson("fern")));
  assert.equal(fresh.prompt.mode,"teach");
  assert(!("proposal" in fresh.prompt));
  reply(c, "confirm", {learned:true,issue:7});
  assert.ok(c.building);
  assert.equal(loadLesson("fern"),null);
});

test("a rejected review keeps its wording without filling in the next lesson", t => {
  tabStorage(t);
  const c = settled("fern"), question = {mark:"fern", words:"glow"};
  reply(c, "say", {...review,question});
  reply(c, "confirm", {ask:true,question});
  assert.equal(c.prompt.value,review.definition);
  reply(c, "teach", {...review,question}, c.prompt.value);
  reply(c, "confirm", {stale:true});
  c.reset();
  assert.ok(c.resumeLesson(markOf("fern"), loadLesson("fern")));
  assert.equal(c.prompt.mode,"name");
  assert.equal(read(c.prompt, "definition"),review.definition);
  assert.equal(c.prompt.value,"");
  assert.equal(c.begin("confirm"),null);
  c.dismiss();
  reply(c, "say", {...review,question});
  reply(c, "confirm", {learned:true,ask:true,question:{mark:"fern",words:"twilight"}});
  assert.equal(c.prompt.value,"");
});

test("interrupted confirmation requires a fresh review and actions settle only once", () => {
  const c = settled();
  reply(c, "say", review);
  const first = c.begin("confirm");
  assert.equal(extra(first).proposal, "p1");
  assert.equal(c.begin("confirm"), null);
  c.receive(first, heard({failed:true}));
  assert.equal(c.prompt.mode, "teach");
  assert.equal(c.prompt.value, review.definition);
  assert.equal(c.begin("confirm"), null);
  reply(c, "teach", {...review,proposal:"p2"}, c.prompt.value);
  const retry = c.begin("confirm");
  assert.equal(extra(retry).proposal, "p2");
  assert.equal(c.receive(first, heard({issue:1})), false);
  c.receive(retry, heard({issue:2}));
  assert.equal(c.begin("say", "more"), null);
  assert.equal(c.complete(told({id:1, line:"earlier"})), null);
  assert.equal(c.complete(told({id:2})), null);
  const last = {id:2, status:"merged", line:"done"};
  assert.deepEqual(c.complete(told(last)), {line:"done"});
  assert.equal(c.complete(told(last)), null);
  assert.ok(c.idle);
  reply(c, "say", {issue:3}, "more");
  assert.equal(c.issueId, 3);
  const newer = c.complete(told({...last, id:4}))!;
  assert.notEqual(newer.line, last.line);
  assert.equal(c.issueId, undefined);
});

test("a spell bloom describes only the matching settled turn", () => {
  const c = settled();
  const receipt = {id:1, status:"merged", line:"Mist gathered.",
    spell:"evening veil", learned:false, sprig:[1,2]};
  const later = {...receipt,id:2,spell:"other words"};
  reply(c,"say",{issue:1},"evening veil");
  assert.deepEqual(c.complete(told(receipt), told(later)),{line:"Mist gathered.", spell:"evening veil",
    learned:false, sprig:[1,2]});
  for (const other of [later, {...receipt,status:"undone"}, {...receipt,status:"refused"}]) {
    reply(c,"say",{issue:1},"evening veil");
    const result = c.complete(told(other))!;
    assert.equal(result.spell, undefined);
    assert.equal(result.sprig, undefined);
  }
});

test("only a local change carries a single Undo, which preserves typed words", () => {
  const c = settled(), peer = settled();
  const wood = {id:1, undoable:1, status:"merged", line:"I stacked the wood.", change:"Someone stacked firewood."};
  reply(c,"say",{issue:wood.id, undo:"first"},"gather wood");
  assert.ok(!c.canUndo(told(wood)));
  c.complete(told(wood));
  peer.complete(told(wood));
  assert.ok(c.canUndo(told(wood)));
  assert.ok(!peer.canUndo(told(wood)));
  assert.equal(peer.begin("undo"),null);
  for (const status of ["merged", "refused"]) {
    const unchanged = {id:2, status, line:"No change.", undoable:1};
    reply(c, "say", {issue:2, undo:"second"}, "gather wood");
    c.complete(told(unchanged));
    assert.ok(c.canUndo(told(unchanged)));
  }
  c.type("not like that!");
  assert.deepEqual(c.submit(), {action:"say", text:"not like that!"});
  reply(c,"preview",reading,reading.words,"book");
  assert.ok(!c.canUndo(told(wood)));
  c.type("a half-written idea");
  assert.deepEqual(reply(c,"undo",{failed:true}), {issue:1, undo:"first", source:"input"});
  assert.equal(c.prompt.value,"a half-written idea");
  assert.ok(c.canUndo(told(wood)));
  reply(c,"undo",{});
  assert.equal(c.prompt.value,"a half-written idea");
  assert.deepEqual(read(c.prompt, "resume"),["not like that!"]);
  assert.equal(c.begin("undo"), null);
});

test("a new trial retires the older Undo even when nothing changes", () => {
  for (const status of ["refused", "merged"]) {
    const c = settled();
    const first = {id:1, status:"merged", line:"Flowers.", undoable:1};
    reply(c, "say", {issue:1, undo:"first"}, "dewbell");
    c.complete(told(first));
    assert(c.canUndo(told(first)));
    reply(c, "say", review);
    const trial = c.begin("confirm", "", "button", {reply:"try"});
    assert.equal(extra(trial).try_now, true);
    c.receive(trial, heard({learned:true, issue:2, undo:"second"}));
    const last = {id:2, status, line:"No change.", undoable:1};
    c.complete(told(last));
    assert(!c.canUndo(told(last)));
    assert.equal(c.begin("undo"), null);
  }
});

test("late receipts, no changes, refusals and a new visit give no Undo", () => {
  const first = {id:3, status:"merged", line:"Done.", change:"Added a bench."};
  for (const [receipt,last] of [
    [first, {...first, id:4}], [{...first, change:""}], [{...first, status:"refused"}]
  ] satisfies [Loose, Loose?][]) {
    const c = settled();
    reply(c, "say", {issue:3, undo:"mine"}, "build a bench");
    c.complete(told(receipt), last && told(last));
    assert.equal(c.begin("undo"),null);
  }
  const c = settled();
  reply(c,"say",{issue:3, undo:"old"});
  c.complete(told({...first,undoable:3}));
  c.complete(told({...first,id:4,undoable:4}));
  assert.equal(c.begin("undo"),null);
  reply(c,"say",{issue:5,undo:"later"});
  c.complete(told({...first,id:5,undoable:5}));
  c.reset();
  assert.equal(c.begin("undo"),null);
  assert.equal(c.begin(act("refuse")),null);
});

test("a rename binds to the name on the sign when editing began", () => {
  const c = settled();
  reply(c, "say", {naming:"Fog", previous:"Mist"}, "call this place Fog");
  c.type("Fog Bank");
  assert.equal(reply(c, "name", {failed:true}, c.prompt.value).previous, "Mist");
  assert.equal(c.prompt.value, "Fog Bank");
  c.dismiss();
  c.namePlace("Cloud", "Cloud");
  c.type("Dawn");
  assert.equal(reply(c, "name", {title:"Dawn"}, c.prompt.value).previous, "Cloud");
});

test("the visual lesson lives only in a review, never in the draft or approval", () => {
  const drafts: (Lesson | null)[] = [];
  const c = new Conversation(draft => drafts.push(draft));
  c.reset();
  reply(c, "say", {ask:true, question:"q1"}, "moonlichen");
  const shown = {...review, definition:"wear silver", demonstration:{lichen:"silver"}};
  reply(c, "teach", shown, shown.definition);
  assert.equal(read(read(c.prompt, "demonstration"), "lichen"), "silver");
  // A review the clearing cannot picture whole is not previewed at all.
  reply(c, "teach", {...shown, demonstration:{lichen:"silver", things:["lantern","sign"]}}, shown.definition);
  assert.equal(read(c.prompt, "demonstration"), undefined);
  reply(c, "teach", {...shown, demonstration:{things:["lantern"]}}, shown.definition);
  assert.deepEqual(read(c.prompt, "demonstration"), {things:["lantern"]});
  reply(c, "teach", shown, shown.definition);
  assert(!JSON.stringify(drafts).includes("demonstration"));
  const extra = reply(c, "confirm", {...review, proposal:"new"});
  assert(!("demonstration" in extra));
  assert.equal(read(c.prompt, "demonstration"), undefined);
  reply(c, "teach", shown, shown.definition);
  c.edit();
  assert.equal(read(c.prompt, "demonstration"), undefined);
  assert.equal(c.prompt.value, shown.definition);
});

test("only a pending trial carries its private drawing across polls", () => {
  const demonstration = {lichen:"silver",mist:false,aurora:true};
  function confirm(response: Loose, words="Yes, try it") {
    const c = settled();
    reply(c,"say",{...review,question:{mark:"pine",words:"veil"},demonstration});
    c.type(words);
    const extra = reply(c,"confirm",response);
    assert(!("demonstration" in extra));
    assert(!read(c.prompt, "demonstration"));
    return c;
  }
  for (const response of [{failed:true},{stale:true},{reply:"Refused."}]) {
    assert.equal(confirm(response).castingPreview,undefined);
  }
  assert.equal(confirm({learned:true},"Yes").castingPreview,undefined);
  for (const status of ["merged","refused","undone"]) {
    const c = confirm({issue:7});
    for (const pending of ["open","building"]) {
      assert.equal(c.complete(told({id:7,status:pending,line:null})),null);
      assert.deepEqual(c.castingPreview,{mode:"confirm",question:{mark:"pine"},demonstration});
    }
    c.complete(told({id:7,status,line:"Done."}));
    assert.equal(c.castingPreview,undefined);
  }
  const c = confirm({issue:7});
  c.complete(told({id:7,status:"building"}), told({id:8,status:"open"}));
  assert.equal(c.castingPreview,undefined);
  assert.equal(c.issueId,7);
  const interrupted = confirm({issue:8});
  interrupted.clearCastingPreview();
  assert.equal(interrupted.castingPreview,undefined);
  assert.equal(interrupted.issueId,8);
  const leaving = confirm({issue:9});
  leaving.reset(true);
  assert.equal(leaving.castingPreview,undefined);
});

test("a discovered color pattern casts on yes and still accepts edits or refusal", () => {
  const c = settled();
  const question = {words:"green veil", color_pattern:true};
  reply(c, "say", {...review,question}, "Green veil.");
  c.type("No.");
  assert.deepEqual(c.submit(), {action:"dismiss"});
  c.type("Just the mist.");
  assert.equal(c.begin("confirm"), null);
  c.type("Yes.");
  assert.equal(extra(c.begin("confirm")).try_now, true);
});

test("spoken reviews keep corrections across reload and never save an approval", t => {
  tabStorage(t);
  const prompt = {...review, question:{words:"silver dew",mark:"fern"}, definition:"wear silver, then bring in the mist"};
  const c = settled("fern");
  reply(c, "say", prompt, "silver dew means "+prompt.definition);
  c.type("Just the mist.");
  assert.equal(c.begin("confirm"), null);
  const resumed = settled("fern");
  assert.ok(resumed.resumeLesson(markOf("fern"), loadLesson("fern")));
  const edit = reply(resumed, "teach", {...prompt,definition:"bring in the mist"}, resumed.prompt.value);
  assert.equal(edit.definition, prompt.definition);
  resumed.type("Yes.");
  assert.deepEqual(resumed.submit(), {action:"confirm",tryNow:true});
  resumed.type("Only remember it!");
  assert.deepEqual(resumed.submit(), {action:"confirm",tryNow:false});
  assert.equal(read(loadLesson("fern"), "value"),"bring in the mist");
  resumed.type("No!");
  assert.deepEqual(resumed.submit(), {action:"dismiss"});
  resumed.type("edit");
  assert.deepEqual(resumed.submit(), {action:"edit"});
  resumed.edit();
  assert.equal(resumed.prompt.value,"bring in the mist");
  assert.equal(resumed.begin("confirm"),null);
});

test("polite refusals end either step locally and leave corrections intact", () => {
  for (const prompt of [review, {ask:true, question:"q1"}]) {
    const c = settled();
    reply(c, "say", prompt, "Moonlichen.");
    for (const words of ["No.", "No, thanks.", "No thank you!", "Not now", "Never mind"]) {
      c.type(words);
      assert.deepEqual(c.submit(), {action:"dismiss"});
    }
    for (const text of ["No, just the mist.", "Yes, please", "no more mist"]) {
      c.type(text);
      assert.deepEqual(c.submit(), {action:"teach", text});
    }
  }
});

test("one-click sharing binds only the current review and never survives a reload", t => {
  tabStorage(t);
  const c = settled("fern");
  const question = {mark:"fern", words:"emberveil", memory:6};
  const lesson = {...review, question, definition:"gather wood, then add a log"};
  reply(c, "say", lesson, "Call that emberveil");
  assert(c.canApprove);
  assert.equal(c.submit(), null); // Empty Enter is not consent.
  assert.equal(read(loadLesson("fern"), "proposal"), undefined);
  const first = c.begin("confirm");
  assert.deepEqual(extra(first), {try_now:false, proposal:"p1", definition:lesson.definition, question});
  assert(!c.canApprove);
  assert.equal(c.begin("confirm"), null);
  c.receive(first, heard({...lesson, proposal:"p2"}));
  assert(c.canApprove);
  const restored = settled("fern");
  assert(restored.resumeLesson(markOf("fern"), loadLesson("fern")));
  assert(!restored.canApprove);
  assert.equal(restored.begin("confirm"), null);
  c.type("Just the log.");
  assert(!c.canApprove);
  assert.equal(c.begin("confirm"), null);
  assert.deepEqual(c.submit(), {action:"teach", text:"Just the log."});
  reply(c, "teach", {...lesson, proposal:"p3", definition:"add a log"}, c.prompt.value);
  const approved = reply(c, "confirm", {learned:true});
  assert.equal(approved.proposal, "p3");
  assert.equal(approved.definition, "add a log");
  assert.equal(approved.try_now, false);
  assert.equal(loadLesson("fern"), null);
  assert(!c.building);
  reply(c, "say", lesson);
  c.dismiss();
  assert.equal(c.prompt.mode, "say");
  assert.equal(loadLesson("fern"), null);
  assert.equal(c.begin("confirm"), null);
});

test("yes does what the spirit asked: try a safe lesson, never repeat a memory", () => {
  for (const [question,forest_loss,tryNow] of [[{}, false, true], [{}, true, false], [{memory:6}, false, false],
                                               [{color_pattern:true}, false, true]] as const) {
    const c = settled();
    reply(c, "say", {...review,question,forest_loss});
    assert.equal(extra(c.begin("confirm")).try_now, tryNow);
  }
});

test("a memory accepts a deliberate yes, a correction or a refusal", () => {
  const c = settled();
  const remembered = {...review, question:{words:"moonlichen", memory:2}};
  reply(c, "say", remembered, "Moonlichen.");
  c.type("Yes, try it!");
  assert.deepEqual(c.submit(), {action:"confirm",tryNow:false});
  c.type("N");
  assert.equal(c.begin("confirm"), null);
  c.type("No.");
  assert.deepEqual(c.submit(), {action:"dismiss"});
  c.type("Just the mist.");
  assert.deepEqual(c.submit(), {action:"teach", text:"Just the mist."});
  assert.equal(c.begin("confirm"), null);
  reply(c, "teach", {...remembered, proposal:"p2"}, "Just the mist.");
  c.type("Yes!");
  const {action} = c.submit()!;
  assert.equal(action,"confirm");
  const extra = reply(c,action,{learned:true});
  assert.equal(extra.try_now,false);
  assert.equal(extra.proposal,"p2");
  c.type("yes");
  assert.deepEqual(c.submit(),{action:"say",text:"yes"});
});

test("a homecoming needs a previous visit, even without a single echo", t => {
  tabStorage(t);
  window.localStorage = window.sessionStorage;
  assert.equal(arrive(markOf("moss")), false);
  assert.equal(arrive(markOf("birch")), false);
  assert.equal(arrive(markOf("moss")), true);
  assert.equal(seen, 0);
  discover(TurnId.make(6));
  assert.equal(arrive(markOf("new-moss")), false);
  assert.equal(arrive(markOf("moss")), true);
  assert.equal(seen, 6);
});

test("restoring or polling a return keeps the previous turn until the visitor acts", async t => {
  tabStorage(t);
  window.localStorage = window.sessionStorage;
  const session = await import("../web/src/session.ts");
  const mark = markOf("willow");
  const turn = (id: number) => ({mark, last:{id, status:"merged"}});
  session.arrive(mark);
  session.accept(forest({...turn(1), receipt:turn(1).last}));
  session.arrive(mark);
  session.accept(forest(turn(2)));
  session.arrive(mark); // The browser restored the page before the visitor opened it.
  session.accept(forest(turn(2)));
  const sent: unknown[] = [];
  t.mock.method(globalThis, "fetch", async (_: unknown, options: { body: string }) => {
    sent.push(JSON.parse(options.body).after);
    return Response.json({reply:""});
  });
  await session.post("command", "What changed?", {});
  await session.post("command", "What changed here?", {});
  session.arrive(mark);
  await session.post("command", "What changed?", {});
  assert.deepEqual(sent, [1, 1, 2]);
  assert.equal(seen, 0);
});

test("a discarded hint cannot displace a newer subject, and travel clears it", () => {
  const c = settled();
  const hint = c.begin("listen");
  c.type("trace moss bell");
  reply(c, "say", {about:"moss bell"}, c.prompt.value);
  assert.equal(c.receive(hint, heard({cue:"observe"})), false);
  reply(c, "listen", cue);
  assert.equal(reply(c, "command", {about:"moss bell"}, "trace that").about, "moss bell");
  c.reset();
  assert.equal(extra(c.begin("say", "trace that")).about, undefined);
});

test("a pending visitor pauses Undo even if the first receipt arrives late", () => {
  for (const outcome of ["refused", "unchanged", "changed"]) {
    const c = settled();
    reply(c, "say", {issue:7, undo:"mine"}, "build a bench");
    const pending = {id:8, status:"open", undoable:null};
    c.complete(told({id:7, status:"merged", line:"I added a bench.", changed:true}), told(pending));
    assert.equal(c.canUndo(told(pending)), false);
    const final = {id:8, status:outcome === "refused" ? "refused" : "merged",
      undoable:outcome === "changed" ? 8 : 7};
    c.complete(told(final));
    assert.equal(c.canUndo(told(final)), outcome !== "changed");
    if (outcome === "changed") assert.equal(c.begin("undo"), null);
    else assert.equal(extra(c.begin("undo")).undo, "mine");
  }
});

test("a correction to a demonstration survives reload, clarification and a stale reply", t => {
  tabStorage(t);
  const prompt = {...review, question:{mark:"fern",words:"moonlichen",memory:4}};
  for (const response of [{ask:true,question:prompt.question}, {stale:true}, {failed:true}]) {
    const c = settled("fern");
    reply(c, "say", prompt, "moonlichen");
    c.type("Just the mist.");
    const saved = loadLesson("fern"), back = settled("fern");
    assert.ok(back.resumeLesson(markOf("fern"), saved));
    assert.equal(back.prompt.value, "Just the mist.");
    assert.equal(back.begin("confirm"), null);
    reply(c, "teach", response, c.prompt.value);
    const field = response.stale ? "definition" : "value";
    assert.equal(read(c.prompt, field), "Just the mist.");
    assert.equal(read(loadLesson("fern"), field), "Just the mist.");
  }
  const c = settled("fern");
  reply(c, "say", prompt, "moonlichen");
  c.type("Yes!");
  assert.equal(read(loadLesson("fern"), "value"), prompt.definition);
});

test("a changed sequence keeps the name and original meaning for manual review", t => {
  tabStorage(t);
  const c = settled("fern");
  const definition = "wear silver, then bring in the mist";
  // Older tabs stored a whole sequence. Keep the text, never replay a stale observation.
  assert.ok(c.resumeLesson(markOf("fern"), {mark:"fern", mode:"name", sequence:definition, definition, value:"moonlichen"}));
  const back = settled();
  assert.ok(back.resumeLesson(markOf("fern"), loadLesson("fern")));
  assert.equal(back.prompt.value, "moonlichen");
  const request = reply(back, "invent", {ask:true,question:{mark:"fern",words:"moonlichen"}}, back.prompt.value);
  assert.equal(request.sequence, undefined);
  assert.equal(back.prompt.value, "wear silver, then bring in the mist");
});

test("an older read-only draft can be named and edited without the old approval", () => {
  const c = settled();
  assert.ok(c.resumeLesson(markOf("fern"), {mark:"fern", mode:"conflict", value:"wear silver", resume:"hello"}));
  assert.equal(c.prompt.mode, "name");
  c.type("moonlichen");
  reply(c, "invent", {ask:true, question:{mark:"fern", words:"moonlichen"}}, c.prompt.value);
  assert.equal(c.prompt.value, "wear silver");
  c.type("wear copper");
  assert.deepEqual(c.submit(), {action:"teach", text:"wear copper"});
  assert.equal(c.begin("confirm"), null);
  c.dismiss();
  assert.equal(c.prompt.value, "hello");
});
