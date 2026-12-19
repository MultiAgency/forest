// Generated visits to one clearing: a player who types, asks, teaches, approves,
// changes their mind, reloads and leaves, while replies arrive in any order
// and other visitors change the place.
//
// The model below is a list of promises, not a second conversation. It knows
// which request may still answer, which review is on screen, and which change
// this visit may take back. Everything else is the conversation's business.
//
// A failure prints its seed, path and the shortest sequence that still fails.
// Run a failure again with the SEED, SHRINK and STEPS it printed: see replay.ts.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as fc from "fast-check";
import { run, steps as replayed } from "./replay.ts";
import { Conversation, type Lesson, type Request } from "../../web/src/conversation.ts";
import { Mark, Proposal, Reading, TurnId, UndoProof, type Reply, type Question } from "../../web/src/contract.ts";

const HERE = Mark.make("here");
const asked: Question = {words:"dewbell", mark:HERE};
const APPROVALS = ["yes", "yes, try it", "just remember it"];
const WORDS = ["", "plant flowers", "dewbell", "hang a lantern instead", "no thanks", "edit", ...APPROVALS];

type Model = {
  answering: Request | null;                               // the only request whose reply may land
  review: { proposal: Proposal; safe: boolean } | null;    // the review on screen
  mine: { issue: TurnId; proof: boolean; trial: boolean } | null;  // this visit's own pending turn
  undo: TurnId | null;                                     // the one change this visit may take back
  turns: number;                                           // turns the clearing has seen, anyone's
  standing: number | null;                                 // the latest change, which the keeper would take back
  tokens: number;
};
type Real = { c: Conversation; readonly s: fc.Scheduler; saved: string | null; faults: unknown[] };

const fresh = (real: Real) => new Conversation((draft: Lesson | null) => {
  real.saved = draft ? JSON.stringify({...draft, mark:HERE}) : null;
});

// What must hold after every step, whatever came before.
function check(m: Model, r: Real) {
  const p = r.c.prompt;
  if (p.mode === "confirm") assert.equal(p.proposal, m.review?.proposal, "a review shows only the latest proposal");
  if (r.c.canApprove) assert.ok(p.mode === "confirm" && m.review && !p.value.trim(), "only an untouched review can be approved");
  if (r.saved) {
    const kept = JSON.parse(r.saved);
    assert.ok(["teach", "name"].includes(kept.mode), "only a lesson's words are saved");
    for (const key of ["proposal", "demonstration", "tries", "forest_loss", "reading", "undo"]) assert.ok(!(key in kept), `${key} is never saved`);
  }
  for (let id = 0; id <= m.turns + 1; id++) {
    const offered = r.c.canUndo({id:TurnId.make(id), status:"merged", line:"", undoable:TurnId.make(id), composed:false, change:""});
    if (offered) assert.equal(id, m.undo, "Undo is offered only for this visit's own change");
  }
  if (r.faults.length) throw r.faults[0];
}

// The keeper's answers, as few fields as each needs.
const replies = {
  plain: (): Reply => ({reply:"I’m listening."}),
  failed: (): Reply => ({reply:"I lost the reply. Check the clearing before trying again.", failed:true}),
  stale: (): Reply => ({reply:"Those words have changed. Ask me again.", stale:true}),
  ask: (): Reply => ({reply:"What does it mean?", ask:true, question:asked}),
  review: (m: Model, safe = true): Reply => ({reply:"Shall I remember it?", confirm:true, question:asked,
    proposal:Proposal.make(`p${++m.tokens}`), definition:"plant flowers", forest_loss:!safe}),
  reading: (): Reply => ({reply:"“dewbell” means plant flowers.", reading:Reading.make("r"), words:"dewbell", origin:"Fern"}),
  cast: (m: Model, proof = true): Reply => ({reply:"", issue:TurnId.make(++m.turns), ...(proof && {undo:UndoProof.make(`u${m.turns}`)})}),
  learned: (): Reply => ({reply:"I’ll remember “dewbell”.", learned:true}),
  trial: (m: Model): Reply => ({reply:"", learned:true, issue:TurnId.make(++m.turns), undo:UndoProof.make(`u${m.turns}`)})
};
type Kind = keyof typeof replies;

type Step = fc.AsyncCommand<Model, Real>;
// A step is skipped when the model says it could not matter, so runs spend
// their length where something can happen.
const free = (m: Model) => !m.answering && !m.mine;
const step = (name: string, run: (m: Model, r: Real) => void | Promise<void>, when: (m: Readonly<Model>) => boolean = () => true): Step => ({
  check: when,
  run: async (m, r) => { await run(m, r); check(m, r); },
  toString: () => name
});

// Send a request. Its reply arrives whenever the scheduler says, perhaps
// after the player has moved on.
const send = (m: Model, r: Real, request: Request, kind: Kind, safe = true) => {
  const sentTo = r.c;
  m.answering = request;
  const reply = kind === "review" ? replies.review(m, safe) : kind === "cast" ? replies.cast(m, safe) : replies[kind](m);
  r.s.schedule(Promise.resolve(reply), `${request.action} → ${kind}`).then(() => {
    if (sentTo !== r.c) return;  // The reply reached a tab that is gone.
    const expected = m.answering === request;
    const before = JSON.stringify(r.c.prompt), couldUndo = m.undo;
    const accepted = sentTo.receive(request, reply);
    assert.equal(accepted, expected, "only the newest request may answer");
    if (!accepted) return assert.equal(JSON.stringify(r.c.prompt), before, "a superseded reply changes nothing");
    m.answering = null;
    if (request.action === "listen") return;
    if (request.action === "undo") { m.undo = null; return; }
    const trial = request.action === "confirm" && request.extra.try_now;
    if (reply.failed) { m.review = null; return; }
    m.review = reply.confirm && reply.proposal ? {proposal:reply.proposal, safe:!reply.forest_loss} : null;
    if (trial && reply.learned) m.undo = null;
    else assert.equal(m.undo, couldUndo);
    if (reply.issue) m.mine = {issue:reply.issue, proof:!!reply.undo, trial:!!trial};
    check(m, r);
  }).catch(fault => r.faults.push(fault));
};

const all = [
  fc.constantFrom(...WORDS).map(text => step(`type ${JSON.stringify(text)}`, (m, r) => {
    const {mode} = r.c.prompt, busy = r.c.busy;
    if (m.answering?.action === "listen") m.answering = null;
    r.c.type(text);
    // Typing over a reading returns to the player's own words.
    if (!busy && mode !== "confirm") m.review = null;
  })),
  fc.tuple(fc.constantFrom(...WORDS.slice(1)), fc.constantFrom<Kind>("review", "review", "ask", "cast", "cast", "reading", "plain", "failed"), fc.boolean())
    .map(([text, kind, safe]) => step(`say ${JSON.stringify(text)} → ${kind}${safe ? "" : " (risky)"}`, (m, r) => {
      const request = r.c.begin("say", text);
      if (request) send(m, r, request, kind, safe);
    })),
  fc.constantFrom<Kind>("plain", "reading", "failed").map(kind => step(`preview → ${kind}`, (m, r) => {
    const request = r.c.begin("preview", "dewbell", "book");
    if (request) send(m, r, request, kind);
  }, free)),
  fc.constant(step("listen", (m, r) => {
    const request = r.c.begin("listen", "", "spirit");
    if (request) send(m, r, request, "plain");
  }, free)),
  fc.tuple(fc.constantFrom<Kind>("review", "review", "ask", "stale", "failed"), fc.boolean()).map(([kind, safe]) => step(`send the lesson → ${kind}`, (m, r) => {
    const command = r.c.submit();
    if (command?.action !== "teach") return;
    const request = r.c.begin("teach", command.text);
    if (request) send(m, r, request, kind, safe);
  }, free)),
  fc.constantFrom<Kind>("trial", "trial", "learned", "stale", "failed").map(kind => step(`press Yes → ${kind}`, (m, r) => {
    const p = r.c.prompt;
    const request = r.c.begin("confirm", "", "button");
    if (!request || request.action !== "confirm") return;
    assert.ok(p.mode === "confirm" && m.review, "approval needs a review on screen");
    assert.equal(request.extra.proposal, m.review.proposal, "approval names the review on screen");
    assert.ok(!p.value.trim() || APPROVALS.includes(p.value.trim()), "an edited review cannot be approved");
    if (!m.review.safe) assert.ok(!request.extra.try_now || p.value.trim() === "yes, try it", "Yes never casts what would end the forest");
    send(m, r, request, request.extra.try_now ? kind : kind === "trial" ? "learned" : kind);
  }, free)),
  fc.constant(step("edit", (m, r) => {
    if (!r.c.busy && r.c.prompt.mode === "confirm") m.review = null;
    r.c.edit();
    assert.ok(!r.c.canApprove);
  }, m => free(m) && !!m.review)),
  fc.constant(step("dismiss", (m, r) => {
    const {busy} = r.c, before = r.c.prompt;
    r.c.dismiss();
    if (r.c.prompt !== before) m.review = null;
    else assert.ok(busy || ["enter", "create", "arriving", "say"].includes(before.mode));
  })),
  fc.constant(step("press Undo", (m, r) => {
    const request = r.c.begin("undo");
    if (!request || request.action !== "undo") return;
    assert.equal(request.extra.issue, m.undo, "Undo names this visit's own change");
    send(m, r, request, "plain");
  }, m => free(m) && m.undo !== null)),
  fc.constantFrom("merged", "merged", "merged", "blocked", "blocked", "overtaken", "elsewhere").map(outcome => step(`the clearing reports: ${outcome}`, (m, r) => {
    const before = JSON.stringify(r.c.prompt);
    const turn = (id: number, undoable: number | null, status = "merged") =>
      ({id:TurnId.make(id), status, line:"It is done.", undoable:undoable === null ? null : TurnId.make(undoable), composed:false, change:""});
    if (!m.mine && outcome !== "elsewhere") {
      // A quiet poll: nothing has happened since the last one.
      if (m.standing !== null) r.c.complete(null, turn(m.standing, m.standing));
    } else if (outcome === "elsewhere") {
      // Another visitor's turn. It is theirs to take back.
      const theirs = ++m.turns;
      r.c.complete(null, turn(theirs, theirs));
      m.undo = null;
      m.standing = theirs;
    } else {
      const {issue, proof} = m.mine!;
      m.mine = null;
      // Another visitor may have acted after our turn began. Then theirs is the latest change.
      const overtaken = m.standing !== null && m.standing > issue;
      if (outcome === "merged") {
        const last = overtaken ? turn(m.standing!, m.standing) : turn(issue, issue);
        assert.ok(r.c.complete({id:issue, status:"merged", line:"I planted flowers.", changed:true}, last));
        m.undo = proof && !overtaken ? issue : null;
        if (!overtaken) m.standing = issue;
      } else if (outcome === "blocked") {
        // Nothing changed, so the keeper still names the earlier change, if any.
        const last = overtaken ? turn(m.standing!, m.standing) : turn(issue, m.standing, "refused");
        assert.ok(r.c.complete({id:issue, status:"refused", line:"I stopped at step 2. Nothing changed."}, last));
        if (m.undo !== m.standing) m.undo = null;
      } else {
        const later = ++m.turns;
        const settled = r.c.complete({id:TurnId.make(later), status:"merged", line:"Someone added a bench.", changed:true}, turn(later, later));
        assert.deepEqual(settled, {line:"The clearing changed again. Check the Chronicle."});
        m.undo = null;
        m.standing = later;
      }
    }
    assert.equal(JSON.stringify(r.c.prompt), before, "news from the clearing never touches the player's words");
  }, m => outcome === "elsewhere" || outcome === "merged" || !!m.mine)),
  fc.constant(step("reload the tab", (m, r) => {
    const kept = r.saved;
    r.c = fresh(r);
    r.c.reset();
    const resumed = r.c.resumeLesson(HERE, kept && JSON.parse(kept));
    Object.assign(m, {answering:null, review:null, mine:null, undo:null});
    assert.equal(resumed, !!kept, "a saved lesson comes back");
    assert.ok(!r.c.canApprove && r.c.prompt.mode !== "confirm", "a reload never restores an approval");
    assert.equal(r.c.begin("confirm", "", "button"), null);
    assert.equal(r.c.begin("undo"), null, "a new visit holds no Undo");
  })),
  fc.constant(step("arrive again", (m, r) => {
    r.c.reset();
    Object.assign(m, {answering:null, review:null, mine:null, undo:null});
    assert.equal(r.c.begin("undo"), null, "a new visit holds no Undo");
    assert.deepEqual(r.c.prompt, {mode:"say", value:""});
  }))
];

// Lessons, approvals and the clearing's news are where the promises live, so
// they come up most. Leaving ends everything, so it comes up least.
const [type, say, preview, listen, teach, yes, edit, dismiss, undo, news, reload, arrive] = all as Required<typeof all>;
const steps = [type, preview, listen, edit, dismiss, reload, arrive,
  ...[say, teach, undo].flatMap(often => Array(4).fill(often)), ...[yes, news].flatMap(often => Array(8).fill(often))];

test("no order of typing, replies, reloads and other visitors breaks a promise", async () => {
  await fc.assert(fc.property(fc.scheduler(), fc.commands(steps, {size:"max", maxCommands:60, ...(replayed && {replayPath:replayed})}), async (s, commands) => {
    const model: Model = {answering:null, review:null, mine:null, undo:null, turns:0, standing:null, tokens:0};
    const real: Real = {c:new Conversation(), s, saved:null, faults:[]};
    real.c = fresh(real);
    real.c.reset();
    await fc.scheduledModelRun(s, () => ({model, real}), commands);
    // Deliver every reply still on its way, and any that those set going.
    await s.waitIdle();
    check(model, real);
  }), run(4000));
});
