// The real wire, Wire.fetch, against a fetch the test controls. One request
// owns its cancellation from the moment it is sent until its body is read.
import { afterEach, test } from "node:test";
import assert from "node:assert/strict";
import * as Cause from "effect/Cause";
import * as Effect from "effect/Effect";
import * as Exit from "effect/Exit";
import * as Fiber from "effect/Fiber";
import * as Layer from "effect/Layer";
import { TestClock } from "effect/testing";
import { Reply } from "../web/src/contract.ts";
import { hear, settle, Wire } from "../web/src/keeper.ts";

const real = globalThis.fetch, warn = console.warn;
afterEach(() => { globalThis.fetch = real; console.warn = warn; });

// A response whose headers have arrived. Its body arrives when the test says,
// or fails when the request's signal is aborted, as a browser's does.
type Body = { text?: string; fail?: unknown; never?: true };
type Call = { path: string; init: RequestInit; signal: AbortSignal };
function fixture(head: "never" | "refuse" | number, body: Body = {}) {
  const calls: Call[] = [];
  globalThis.fetch = ((path: string, init: RequestInit = {}) => {
    const signal = init.signal!;
    calls.push({path, init, signal});
    const aborted = new Promise<never>((_, reject) =>
      signal.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")), {once:true}));
    aborted.catch(() => {});
    if (head === "never") return aborted;
    if (head === "refuse") return Promise.reject(new TypeError("Failed to fetch"));
    const read = () => body.never ? aborted : body.fail !== undefined ? Promise.reject(body.fail) : Promise.resolve(body.text ?? "");
    return Promise.resolve({ok:head >= 200 && head < 300, status:head, text:read, json:() => read().then(JSON.parse)});
  }) as typeof fetch;
  return calls;
}

const post = {method:"POST", body:"{}"};
const ask = hear(Reply, "/api/confirm", 30000, post);
// Run to the end on a clock the test moves well past any patience.
const outcome = <A, E>(effect: Effect.Effect<A, E, Wire>) => Effect.runPromise(Effect.gen(function* () {
  const waiting = yield* Effect.forkChild(Effect.exit(effect));
  yield* TestClock.adjust(120000);
  return yield* Fiber.join(waiting);
}).pipe(Effect.provide(Layer.merge(Wire.fetch, TestClock.layer()))));
const tag = (exit: Exit.Exit<unknown, {readonly _tag: string}>) =>
  Exit.isSuccess(exit) ? "Success" : Cause.hasInterruptsOnly(exit.cause) ? "Interrupted"
    : Cause.hasDies(exit.cause) ? "Defect" : (Cause.squash(exit.cause) as {_tag: string})._tag;

test("a complete answer is read, and its request is left alone", async () => {
  const calls = fixture(200, {text:'{"reply":"I planted flowers.","issue":7}'});
  const exit = await outcome(ask);
  assert.deepEqual(Exit.isSuccess(exit) && exit.value, {reply:"I planted flowers.", issue:7});
  assert.equal(calls.length, 1);
  assert.equal(calls[0]!.signal.aborted, false);
  assert.equal(calls[0]!.init.method, "POST");
});

test("patience running out before the headers stops the request", async () => {
  const calls = fixture("never");
  assert.equal(tag(await outcome(ask)), "Unreachable");
  assert.equal(calls.length, 1);
  assert.ok(calls[0]!.signal.aborted, "the fetch was aborted");
});

test("patience running out while the body is still arriving stops the request", async () => {
  const calls = fixture(200, {never:true});
  assert.equal(tag(await outcome(ask)), "Unreachable");
  assert.equal(calls.length, 1);
  assert.ok(calls[0]!.signal.aborted, "the fetch was aborted although its headers had arrived");
});

test("interrupting a request stops it at either stage, and is not a failure to reach the keeper", async () => {
  for (const stage of ["headers", "body"]) {
    const calls = stage === "headers" ? fixture("never") : fixture(200, {never:true});
    const exit = await Effect.runPromise(Effect.gen(function* () {
      const waiting = yield* Effect.forkChild(ask);
      yield* Effect.yieldNow;
      yield* Effect.promise(() => new Promise(resolve => setImmediate(resolve)));
      return yield* Fiber.interrupt(waiting).pipe(Effect.andThen(Fiber.await(waiting)));
    }).pipe(Effect.provide(Layer.merge(Wire.fetch, TestClock.layer()))));
    assert.equal(tag(exit), "Interrupted");
    assert.equal(calls.length, 1);
    assert.ok(calls[0]!.signal.aborted);
  }
});

test("a body that is not JSON is unreadable, a body that stops arriving is unreachable", async () => {
  fixture(200, {text:"<html>busy</html>"});
  assert.equal(tag(await outcome(ask)), "Unreadable");
  fixture(200, {text:""});
  assert.equal(tag(await outcome(ask)), "Unreadable");
  fixture(200, {fail:new TypeError("network error")});
  assert.equal(tag(await outcome(ask)), "Unreachable");
});

test("a network failure is unreachable, and a refusal keeps the keeper's words", async () => {
  fixture("refuse");
  assert.equal(tag(await outcome(ask)), "Unreachable");
  fixture(503, {text:'{"reply":"The forest needs to restart."}'});
  const refused = await outcome(ask);
  assert.equal(tag(refused), "Refused");
  assert.equal(Exit.isFailure(refused) && (Cause.squash(refused.cause) as {reply?: string}).reply, "The forest needs to restart.");
  fixture(502, {text:"<html>Bad gateway</html>"});
  assert.equal(tag(await outcome(ask)), "Unreadable");
});

test("whatever goes wrong, the request was sent exactly once", async () => {
  const troubles: [number | "never" | "refuse", Body?][] = [
    ["never"], ["refuse"], [200, {never:true}], [200, {fail:new TypeError("reset")}], [200, {text:"{"}],
    [200, {text:'{"reply":3}'}], [500, {text:'{"reply":"Something went wrong at my end. Try again."}'}], [500, {text:""}],
    [200, {text:'{"reply":"Watch.","issue":7}'}]
  ];
  for (const [head, body] of troubles) {
    const calls = fixture(head, body);
    await outcome(ask);
    assert.equal(calls.length, 1, JSON.stringify([head, body]));
  }
});

test("an unreadable reply tells a developer where, and nothing a player wrote", async () => {
  const said: string[] = [];
  console.warn = (...words: unknown[]) => { said.push(words.join(" ")); };
  fixture(200, {text:JSON.stringify({reply:"a secret wish", issue:"proof-1234", question:{words:"dewbell", mark:7}})});
  assert.equal(tag(await outcome(hear(Reply, "/api/say?at=bookmark", 30000, post))), "Unreadable");
  assert.equal(said.length, 1);
  assert.match(said[0]!, /^Unreadable reply from \/api\/say: /);
  assert.match(said[0]!, /question\.mark \(InvalidType\)/);
  assert.doesNotMatch(said[0]!, /secret|proof|dewbell|bookmark/);
});

test("the page's runtime gives values for expected failures and throws a defect", async () => {
  fixture(200, {text:'{"reply":"Watch."}'});
  assert.deepEqual(await settle(ask.pipe(Effect.orElseSucceed(() => null))), {reply:"Watch."});
  fixture("refuse");
  assert.equal(await settle(ask.pipe(Effect.orElseSucceed(() => null))), null);
  fixture(200, {text:'{"reply":"Watch."}'});
  await assert.rejects(settle(ask.pipe(Effect.andThen(Effect.die(new RangeError("a bug"))), Effect.orElseSucceed(() => null))), RangeError);
});
