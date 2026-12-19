// Replay synthetic visits against the real page and a disposable forest.
//
//   node test/replay/replay.ts [name…]             verify the recorded baseline
//   node test/replay/replay.ts --capture name…     record what each step shows
//   node test/replay/replay.ts --corpus            verify all, then renew the contract corpus
//
// A scenario lists who does what. Each step's "see" holds what changed on
// every visitor's screen and in the forest since the step before. Game time,
// browser time, the worker and each reply move only when a step says so.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { isDeepStrictEqual } from "node:util";
import { chromium, type Browser, type BrowserContext, type Page, type Route } from "playwright";
import { withForest } from "../browser.ts";
import { filed, type Heard, type Json } from "../contracts/shapes.ts";
import { keep } from "./baselines.ts";
import { Hearing } from "./hearing.ts";
import { parse, Usage, USAGE } from "./options.ts";

const VERSION = 1;
const EPOCH = 1700000000;
const HERE = path.join(import.meta.dirname, "scenarios");

type Seen = Record<string, Json>;

// Every step names one thing that happens. "as" is the visitor it happens to.
export type Step = { see?: Seen; note?: string } & (
  | { do: "open"; as: string; query?: string; width?: number; height?: number; storage?: "denied" }
  | { do: "tab"; as: string; of: string; query?: string }
  | { do: "type"; as: string; text: string; field?: string }
  | { do: "say"; as: string; text: string }
  | { do: "press"; as: string; button: string }
  | { do: "key"; as: string; key: string }
  | { do: "reload" | "close" | "hide" | "show" | "offline" | "online"; as: string }
  // Catch this visitor's next request to one endpoint: before the forest hears
  // it, or after the forest has answered. A later step lets it through or loses it.
  | { do: "hold"; as: string; path: string; at: "request" | "reply" }
  | { do: "release" | "lose"; as: string; path: string }
  | { do: "fail"; as: string; path: string; times: number; status?: number }
  | { do: "advance"; seconds: number }
  | { do: "wait"; ms: number }
  | { do: "stall" | "resume" | "restart" | "inbox" }
  // The save refuses every write, or every move fails inside the keeper, until a restart.
  | { do: "jam" | "break" }
  // The first clearing's file as a save from before clearings had titles.
  | { do: "legacy" }
  // A request no page would send, straight to the keeper.
  | { do: "send"; method?: "GET" | "POST"; path: string; body?: Json; raw?: string; type?: string; site?: string }
  | { do: "crash"; during: "save" | "build" }
  // The operator withdraws reported wording from public view, or restores it.
  | { do: "withdraw" | "restore"; text: string }
);

export interface Scenario {
  version: number;
  name: string;
  about: string;
  steps: Step[];
}

// The fixture adds a way to wait for the worker, and ways to stop it mid-turn.
const setup = `
import os, threading
_work, _finish, _build = game.work, world.World._finish, world.World.build
def flag(name): return pathlib.Path(name).exists()
# The forest stops only once every other visitor's request has its answer,
# so the page hears the reply the recording has before the keeper goes quiet.
answering, answered = set(), threading.Condition()
def crash():
    with answered: answered.wait_for(lambda: answering <= {threading.get_ident()})
    os._exit(70)
def work(issue):
    while flag("stall"): time.sleep(.02)
    return _work(issue)
def finish(self, writes):
    if flag("crash-save"): crash()
    if flag("jam"): raise OSError("jammed")
    return _finish(self, writes)
def build(self, issue, apply, finish=None):
    if flag("crash-build"): crash()
    return _build(self, issue, apply, finish)
game.work, world.World._finish, world.World.build = work, finish, build
_respond = game.Dialogue.respond
def respond(self, action, body):
    if flag("break"): raise RuntimeError("broken")
    return _respond(self, action, body)
game.Dialogue.respond = respond
class Replay(server.Handler):
    def do_GET(self):
        if self.path == "/replay/settle":
            if not flag("stall"): game.PENDING.join()
            return self.reply(200, {"settled": True})
        return super().do_GET()
    def do_POST(self):
        with answered: answering.add(threading.get_ident())
        try: return super().do_POST()
        finally:
            with answered:
                answering.discard(threading.get_ident())
                answered.notify_all()
`;

// Count this page's requests until their bodies are read, so a step ends
// only after the page has taken in every reply it was sent.
function instrument() {
  const w = window as unknown as { __pending: number };
  w.__pending = 0;
  const settle = () => { w.__pending--; };
  const send = window.fetch.bind(window);
  window.fetch = (...args) => {
    w.__pending++;
    return send(...args).then(response => {
      for (const read of ["json", "text", "arrayBuffer", "blob"] as const) {
        const original = response[read].bind(response) as () => Promise<unknown>;
        (response as unknown as Record<string, unknown>)[read] = () => {
          w.__pending++;
          return original().finally(settle);
        };
      }
      // Leave the count raised across the microtasks that begin reading the body.
      queueMicrotask(() => queueMicrotask(settle));
      return response;
    }, error => { settle(); throw error; });
  };
}

interface Held { path: string; at: "request" | "reply"; route?: Route; arrived: PromiseWithResolvers<void>; lose?: boolean }
interface Actor { name: string; context: BrowserContext; page: Page; held: Held[]; failing: Map<string, { times: number; status?: number }>; posts: string[]; offline: boolean }

function view() {
  const $ = (id: string) => document.getElementById(id)!;
  const shown = (el: Element | null) => !!el && el.getClientRects().length > 0;
  const text = (el: Element | null) => shown(el) ? (el as HTMLElement).innerText.trim() : "";
  const form = $("form"), send = $("send") as HTMLButtonElement, field = $("text") as HTMLTextAreaElement;
  const dialog = document.querySelector("dialog[open]");
  const here = (() => { try { return sessionStorage.getItem("spark-here") ?? ""; } catch { return ""; } })();
  const draft = (() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem("spark-lesson-" + here) ?? "null");
      return saved && { mode: saved.mode, value: saved.value, definition: saved.definition ?? null, approved: "proposal" in saved };
    } catch { return null; }
  })();
  const weather = $("weather").classList;
  return {
    here,
    view: {
      mode: form.dataset.mode ?? "", busy: form.getAttribute("aria-busy") === "true",
      line: text($("line")), job: text($("job")), news: text($("news")),
      text: field.value, send: shown(send) ? send.innerText.trim() + (send.disabled ? " (disabled)" : "") : "",
      picks: [...$("picks").children].filter(shown).map(b => text(b) + ((b as HTMLButtonElement).disabled ? " (disabled)" : "")),
      ideas: shown($("ideas")) ? [...$("steps").children].map(text) : null,
      undo: shown($("undo")), reconnecting: shown($("connection")), sign: text($("placard")),
      scene: $("scene").getAttribute("aria-label") ?? "", map: text($("result")) && text($("mapNotes")),
      sky: ["misty", "northern", "dream-mist", "dream-aurora"].filter(name => weather.contains(name)),
      threads: $("scene").dataset.threads ?? "",
      dialog: dialog && { id: dialog.id, text: text(dialog.querySelector("#paper, #wishStatus")) },
      focus: document.activeElement?.id || document.activeElement?.tagName.toLowerCase() || "",
      draft
    }
  };
}

// One entry per thing a visitor could notice. A draft or a turn changes as a whole.
function flatten(fields: Record<string, Json>, prefix: string, into: Seen) {
  for (const [key, value] of Object.entries(fields)) into[`${prefix}.${key}`] = value;
}

function delta(before: Seen, after: Seen): Seen {
  const changed: Seen = {};
  for (const key of Object.keys(after).sort()) if (!isDeepStrictEqual(before[key], after[key])) changed[key] = after[key]!;
  for (const key of Object.keys(before).sort()) if (!(key in after)) changed[key] = null;
  return changed;
}


export class Divergence extends Error {}
const hearing = new Hearing();
// One action per line, then one line for each thing that changed.
function print({ steps, ...head }: Scenario) {
  const lines = steps.map(({ see, ...action }) => {
    const act = JSON.stringify(action).replace(/^\{/, "{ ").replace(/\}$/, "").replace(/","/g, '", "');
    const changes = Object.entries(see ?? {}).map(([key, value]) => {
      // A baseline holds only what JSON can say, or it could not be read back.
      assert.notEqual(value, undefined, `${head.name}: nothing was seen for ${key}`);
      return `        ${JSON.stringify(key)}: ${JSON.stringify(value)}`;
    });
    return `    ${act},\n      "see": {${changes.length ? "\n" + changes.join(",\n") + "\n      " : ""}} }`;
  });
  return `${JSON.stringify(head, null, 2).replace(/\n\}$/, "")},\n  "steps": [\n${lines.join(",\n")}\n  ]\n}\n`;
}

async function play(browser: Browser, scenario: Scenario, capture: boolean) {
  // What this scenario's replies had wrong with them. One is enough to fail it.
  const faults = new Set<string>();
  const heard = (endpoint: string, status: number, text: string) => {
    const fault = hearing.hear(endpoint, status, text);
    if (fault) faults.add(fault);
  };
  const unreadable = () => `web/src/contract.ts cannot read what the keeper said\n  ${[...faults].sort().join("\n  ")}`;
  await withForest({ setup, serve: "server.serve(Replay)", disk: true }, async forest => {
    const { dir, advance, restart, inspect } = forest;
    const actors = new Map<string, Actor>();
    const flag = (name: string, on: boolean) =>
      on ? fs.writeFileSync(path.join(dir, name), "") : fs.rmSync(path.join(dir, name), { force: true });
    const server = async (route: string) => (await fetch(forest.url + route, { signal: AbortSignal.timeout(20000) })).json();
    let clock = EPOCH;

    function actor(name: string) {
      const found = actors.get(name);
      assert(found, `No visitor named ${name}`);
      return found;
    }

    async function join(name: string, context: BrowserContext, query = "") {
      const page = await context.newPage();
      const visitor: Actor = { name, context, page, held: [], failing: new Map(), posts: [], offline: false };
      await page.addInitScript(instrument);
      // The page says so when it cannot read a reply. That fails the replay.
      page.on("console", message => { if (message.text().startsWith("Unreadable reply")) faults.add(hearing.overheard(`${name}'s page: ${message.text()}`)); });
      // The clock runs until it is paused, and it cannot be paused in its past.
      await page.clock.install({ time: (clock - 3600) * 1000 });
      await page.clock.pauseAt(clock * 1000);
      await page.route("**/api/**", async route => {
        const request = route.request(), endpoint = new URL(request.url()).pathname.replace("/api/", "");
        // The harness answers for the network, so a lost connection is lost here.
        if (visitor.offline) return route.abort();
        if (request.method() === "POST") visitor.posts.push(endpoint);
        const failing = visitor.failing.get(endpoint);
        if (failing?.times) {
          failing.times--;
          return failing.status ? route.fulfill({ status: failing.status, body: "{}" }) : route.abort();
        }
        const held = visitor.held.find(h => h.path === endpoint && !h.route);
        if (held) {
          held.route = route;
          if (held.at === "reply") {
            const response = await route.fetch().catch(() => null);
            if (response) heard(endpoint, response.status(), await response.text());
            held.arrived.resolve();
            await new Promise<void>(resolve => { (held as Held & { go: () => void }).go = resolve; });
            return held.lose || !response ? route.abort() : route.fulfill({ response });
          }
          held.arrived.resolve();
          return;
        }
        // A poll always reads a settled forest unless a step stalled the worker.
        if (request.method() === "GET") await server("/replay/settle").catch(() => null);
        const response = await route.fetch().catch(() => null);
        if (!response) return route.abort().catch(() => {});
        heard(endpoint, response.status(), await response.text());
        await route.fulfill({ response }).catch(() => null);
      });
      actors.set(name, visitor);
      await page.goto(forest.url + "/" + query).catch(() => null);
      return visitor;
    }

    const pending = (a: Actor) => a.page.evaluate(() => new Promise<number>(resolve => {
      const hop = new MessageChannel();
      hop.port1.onmessage = () => resolve((window as unknown as { __pending: number }).__pending);
      hop.port2.postMessage(0);
    })).catch(() => 0);

    async function idle() {
      for (let quiet = 0, tries = 0; quiet < 2; tries++) {
        assert(tries < 4000, "The page never finished its requests");
        let busy = false;
        for (const a of actors.values()) {
          const waiting = a.held.filter(h => h.route).length;
          if (await pending(a) > waiting) busy = true;
        }
        quiet = busy ? 0 : quiet + 1;
        if (busy) await new Promise(resolve => setTimeout(resolve, 5));
      }
    }

    // Every step takes the same two seconds of browser time, a tenth at a time.
    async function pass(ms = 2000) {
      await idle();
      for (let elapsed = 0; elapsed < ms; elapsed += 100) {
        for (const a of actors.values()) await a.page.clock.runFor(100).catch(() => null);
        await idle();
      }
    }

    async function observe(): Promise<Seen> {
      const seen: Seen = {}, marks = new Set<string>();
      for (const a of actors.values()) {
        const { here, view: shown } = await a.page.evaluate(view);
        if (here) marks.add(here);
        flatten(shown as Record<string, Json>, a.name, seen);
      }
      const whole = await server("/api/forest").catch(() => null) as Record<string, Json> | null;
      // A keeper that refuses to describe the forest is down, whatever it says instead.
      flatten(whole && "fires" in whole ? { fires: whole.fires!, rings: whole.rings!, over: whole.over ?? null } : { down: true }, "forest", seen);
      for (const mark of [...marks].sort()) {
        const c = await server("/api/look?at=" + mark).catch(() => null) as Record<string, Json> | null;
        if (!c || !c.title) continue;
        const last = c.last as Record<string, Json> | null;
        flatten({
          things: c.here!, fire: c.fire!, logs: c.logs!, look: c.look!, sign: c.sign ?? null, sequence: c.sequence ?? null,
          last: last && { id: last.id!, status: last.status!, line: last.line ?? null, undoable: last.undoable ?? null }
        }, `forest.${c.title}`, seen);
      }
      return seen;
    }

    async function perform(step: Step): Promise<Seen | void> {
      switch (step.do) {
        case "open": {
          const context = await browser.newContext({
            viewport: { width: step.width ?? 390, height: step.height ?? 844 },
            reducedMotion: "reduce", timezoneId: "UTC", locale: "en-US"
          });
          if (step.storage === "denied") await context.addInitScript(() => {
            for (const store of ["localStorage", "sessionStorage"])
              Object.defineProperty(window, store, { get() { throw new DOMException("denied", "SecurityError"); } });
          });
          await join(step.as, context, step.query);
          return;
        }
        case "tab": await join(step.as, actor(step.of).context, step.query); return;
        case "type": {
          const { page } = actor(step.as);
          await (step.field ? page.getByLabel(step.field, { exact: true }) : page.locator("#text")).fill(step.text);
          return;
        }
        case "say": {
          const { page } = actor(step.as);
          await page.fill("#text", step.text);
          await page.press("#text", "Enter");
          return;
        }
        case "press": await actor(step.as).page.getByRole("button", { name: step.button, exact: true }).click(); return;
        case "key": await actor(step.as).page.keyboard.press(step.key); return;
        case "reload": await actor(step.as).page.reload().catch(() => null); return;
        case "close": await actor(step.as).context.close(); actors.delete(step.as); return;
        case "hide": case "show":
          await actor(step.as).page.evaluate(hidden => {
            Object.defineProperty(document, "hidden", { configurable: true, value: hidden });
            document.dispatchEvent(new Event("visibilitychange"));
          }, step.do === "hide");
          return;
        case "offline": case "online": actor(step.as).offline = step.do === "offline"; return;
        case "hold": actor(step.as).held.push({ path: step.path, at: step.at, arrived: Promise.withResolvers() }); return;
        case "release": case "lose": {
          const a = actor(step.as), held = a.held.find(h => h.path === step.path);
          assert(held, `${step.as} has no held ${step.path}`);
          await held.arrived.promise;
          a.held.splice(a.held.indexOf(held), 1);
          held.lose = step.do === "lose";
          if (held.at === "reply") (held as Held & { go: () => void }).go();
          else if (held.lose) await held.route!.abort();
          else {
            // The reply to a request held on its way out is heard like any other.
            const response = await held.route!.fetch().catch(() => null);
            if (!response) return void await held.route!.abort();
            heard(step.path, response.status(), await response.text());
            await held.route!.fulfill({ response });
          }
          return;
        }
        case "fail": actor(step.as).failing.set(step.path, { times: step.times, ...(step.status ? { status: step.status } : {}) }); return;
        case "advance":
          clock += step.seconds;
          advance(step.seconds);
          for (const a of actors.values()) await a.page.clock.fastForward(step.seconds * 1000);
          return;
        case "wait": await pass(step.ms); return;
        case "stall": flag("stall", true); return;
        case "resume": flag("stall", false); await server("/replay/settle"); return;
        case "crash": flag("crash-" + step.during, true); return;
        case "restart":
          for (const name of ["stall", "crash-save", "crash-build", "jam", "break"]) flag(name, false);
          await restart();
          return;
        case "withdraw": case "restore":
          inspect(`import moderation; moderation.update(${JSON.stringify(step.do === "withdraw" ? "hide" : "restore")}, ${JSON.stringify(step.text)})`);
          return;
        case "jam": case "break": flag(step.do, true); return;
        case "legacy":
          inspect(`import json, pathlib
p = sorted(pathlib.Path("state/local/clearings").glob("*.json"))[0]
c = json.loads(p.read_text()); c.pop("ref", None); c.pop("title", None); c["owner"] = "A former keeper"
p.write_text(json.dumps(c))`);
          return;
        case "send": {
          const answer = await fetch(forest.url + step.path, {
            method: step.method ?? "POST", signal: AbortSignal.timeout(20000),
            headers: { "Content-Type": step.type ?? "application/json", ...(step.site ? { "Sec-Fetch-Site": step.site } : {}) },
            ...((step.method ?? "POST") === "POST" ? { body: step.raw ?? JSON.stringify(step.body ?? {}) } : {})
          });
          const text = await answer.text();
          heard(new URL(forest.url + step.path).pathname.replace("/api/", ""), answer.status, text);
          return { "sent.status": answer.status, "sent.reply": JSON.parse(text) };
        }
        case "inbox":
          return { inbox: JSON.parse(inspect("import feedback, json; print(json.dumps(feedback.review()[1]))")) };
      }
    }

    let before: Seen = {};
    for (const [index, step] of scenario.steps.entries()) {
      const { see: expected, note: _, ...action } = step;
      const told = (cause: unknown) => new Error(
        `${scenario.name}: step ${index + 1} of ${scenario.steps.length} could not be played\n  action    ${JSON.stringify(action)}`, { cause });
      const extra = await perform(step).catch(cause => { throw told(cause); });
      await pass();
      const now = await observe();
      const seen: Seen = { ...delta(before, now), ...extra };
      // What each visitor sent during this step, so a repeated cast cannot hide.
      for (const a of actors.values()) if (a.posts.length) seen[`${a.name}.posts`] = a.posts.splice(0);
      before = now;
      if (capture) step.see = seen;
      else if (!isDeepStrictEqual(seen, expected ?? {})) {
        const keys = [...new Set([...Object.keys(expected ?? {}), ...Object.keys(seen)])].sort()
          .filter(key => !isDeepStrictEqual(expected?.[key], seen[key]));
        throw new Divergence([
          `${scenario.name}: step ${index + 1} of ${scenario.steps.length} diverged`,
          `  action    ${JSON.stringify(action)}`,
          ...keys.flatMap(key => [
            `  ${key}`,
            `    expected  ${key in (expected ?? {}) ? JSON.stringify(expected![key]) : "(unchanged)"}`,
            `    actual    ${key in seen ? JSON.stringify(seen[key]) : "(unchanged)"}`
          ])
        ].join("\n"));
      }
    }
    for (const a of actors.values()) await a.context.close();
  }).catch(error => {
    // A page that could not read a reply usually goes on to show the wrong thing. Say why.
    if (faults.size && error instanceof Error) error.message += `\n${unreadable()}`;
    throw error;
  });
  if (faults.size) throw new Divergence(`${scenario.name}: ${unreadable()}`);
}

const known = fs.readdirSync(HERE).filter(file => file.endsWith(".json")).map(file => file.replace(/\.json$/, "")).sort();
const options = (() => {
  try { return parse(process.argv.slice(2), known); }
  catch (error) {
    if (!(error instanceof Usage)) throw error;
    console.error(`${error.message}\n\n${USAGE}`);
    process.exit(2);
  }
})();
const { capture } = options;
const wanted = options.names.length ? options.names : known;
const whole = !options.names.length && !capture;
const where = path.join(import.meta.dirname, "../contracts/corpus.json");

const browser = await chromium.launch({ args: ["--enable-unsafe-swiftshader"] });
const ran = new Map<string, number>(), failed = new Set<string>(), captured = new Map<string, string>();
try {
  const queue = [...wanted];
  await Promise.all(Array.from({ length: Math.min(options.jobs, queue.length) }, async () => {
    for (let name = queue.shift(); name; name = queue.shift()) {
      const file = path.join(HERE, name + ".json");
      ran.set(name, (ran.get(name) ?? 0) + 1);
      try {
        const scenario = JSON.parse(fs.readFileSync(file, "utf8")) as Scenario;
        assert.equal(scenario.version, VERSION, `${name} uses another scenario version`);
        assert.equal(scenario.name, name, `${name}.json is named ${scenario.name}`);
        await play(browser, scenario, capture);
        if (capture) captured.set(file, print(scenario));
        console.log(`${capture ? "captured" : "ok"}  ${scenario.name} (${scenario.steps.length} steps)`);
      } catch (error) {
        failed.add(name);
        console.error(error instanceof Divergence ? error.message : error);
      }
    }
  }));
} finally {
  await browser.close();
}
// Every scenario asked for ran, once.
assert.deepEqual([...ran].sort(), wanted.map(name => [name, 1]).sort(), "Some scenario did not run exactly once");
const passed = wanted.filter(name => !failed.has(name)).length;
if (capture) {
  const written = keep(captured, failed.size);
  console.log(`${passed} of ${ran.size} scenarios captured, ${written} baselines written.` +
    (failed.size ? " A capture failed, so every baseline is as it was." : ""));
} else console.log(`${passed} of ${ran.size} scenarios match the baseline.`);
let wrong = failed.size > 0;

// A reply the contract cannot read fails the scenario that heard it. This holds even if one slipped past.
if (hearing.unread.size) wrong = true;
// The kept corpus must be what the keeper says now. It is renewed only when asked.
const kept = new Set((JSON.parse(fs.readFileSync(where, "utf8")) as Heard[]).map(filed));
const fresh = [...hearing.kept.keys()].filter(key => !kept.has(key));
const gone = whole && !failed.size ? [...kept].filter(key => !hearing.kept.has(key)) : [];
if (options.corpus && !wrong) {
  const replies = [...hearing.kept.entries()].sort(([a], [b]) => a < b ? -1 : 1).map(([, reply]) => JSON.stringify(reply));
  fs.writeFileSync(where, `[\n${replies.join(",\n")}\n]\n`);
  console.log(`Kept ${replies.length} differently shaped replies: ${fresh.length} new, ${gone.length} no longer given. Read the diff before keeping it.`);
} else if (!capture && (fresh.length || gone.length)) {
  wrong = true;
  console.error(`test/contracts/corpus.json is out of date: the keeper gave ${fresh.length} kinds of reply it does not hold` +
    ` and no longer gives ${gone.length} that it does.\n  Review the change, then renew it with: node test/replay/replay.ts --corpus`);
  for (const key of [...fresh.map(key => "+ " + key), ...gone.map(key => "- " + key)].slice(0, 12)) console.error("  " + key.slice(0, 160));
}
process.exitCode = wrong ? 1 : 0;
