// The road to the keeper, driven through a wire the test controls and a clock
// that only moves when told to.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as Effect from "effect/Effect";
import * as Exit from "effect/Exit";
import * as Fiber from "effect/Fiber";
import * as Layer from "effect/Layer";
import { TestClock } from "effect/testing";
import { Reply, Wish } from "../web/src/contract.ts";
import { hear, Unreachable, Unreadable, Wire, type Answer } from "../web/src/keeper.ts";

type Sent = { path: string; init: RequestInit };

// A wire that records what was sent and answers as the test decides.
function wire(answer: (sent: Sent) => Effect.Effect<Answer, Unreachable | Unreadable>) {
  const sent: Sent[] = [];
  const layer = Layer.succeed(Wire, (path, init) => { sent.push({path, init}); return answer({path, init}); });
  return {sent, layer};
}
const run = <A, E>(effect: Effect.Effect<A, E, Wire>, layer: Layer.Layer<Wire>) =>
  Effect.runPromise(Effect.result(effect).pipe(Effect.provide(Layer.merge(layer, TestClock.layer()))));
const failure = async <A, E>(effect: Effect.Effect<A, E, Wire>, layer: Layer.Layer<Wire>) => {
  const result = await run(effect, layer);
  assert.equal(result._tag, "Failure");
  return result._tag === "Failure" ? result.failure : assert.fail();
};

test("an answer is read through its contract", async () => {
  const {layer} = wire(() => Effect.succeed({ok:true, body:{reply:"I planted flowers.", issue:7, later:true}}));
  const result = await run(hear(Reply, "/api/say", 30000), layer);
  assert.deepEqual(result._tag === "Success" && result.success, {reply:"I planted flowers.", issue:7});
});

test("an answer of another shape is unreadable, never half-trusted", async () => {
  for (const body of [null, [], "yes", {reply:3}, {reply:"", issue:"7"}]) {
    const {layer} = wire(() => Effect.succeed({ok:true, body}));
    assert.equal((await failure(hear(Reply, "/api/say", 30000), layer))._tag, "Unreadable");
  }
});

test("a refusal carries the keeper's words when it has any", async () => {
  const spoken = wire(() => Effect.succeed({ok:false, body:{reply:"Too many requests."}}));
  assert.deepEqual({...await failure(hear(Reply, "/api/say", 30000), spoken.layer)}, {_tag:"Refused", reply:"Too many requests."});
  const silent = wire(() => Effect.succeed({ok:false, body:{}}));
  assert.deepEqual({...await failure(hear(Reply, "/api/say", 30000), silent.layer)}, {_tag:"Refused", reply:undefined});
  const garbled = wire(() => Effect.succeed({ok:false, body:"<html>"}));
  assert.equal((await failure(hear(Reply, "/api/say", 30000), garbled.layer))._tag, "Unreadable");
});

test("patience runs out on the clock, and the request is stopped", async () => {
  let stopped = false;
  const {sent, layer} = wire(() => Effect.never.pipe(Effect.onInterrupt(() => Effect.sync(() => { stopped = true; }))));
  const outcome = await Effect.runPromise(Effect.gen(function* () {
    const waiting = yield* Effect.forkChild(Effect.result(hear(Wish, "/api/feedback", 10000)));
    yield* TestClock.adjust(9999);
    assert.equal(waiting.pollUnsafe(), undefined);
    yield* TestClock.adjust(1);
    return yield* Fiber.join(waiting);
  }).pipe(Effect.provide(Layer.merge(layer, TestClock.layer()))));
  assert.equal(outcome._tag === "Failure" && outcome.failure._tag, "Unreachable");
  assert.ok(stopped);
  assert.equal(sent.length, 1);
});

test("nothing is ever sent twice, whatever went wrong", async () => {
  const troubles: Effect.Effect<Answer, Unreachable | Unreadable>[] = [
    Effect.fail(new Unreachable()), Effect.fail(new Unreadable()),
    Effect.succeed({ok:false, body:{reply:"No."}}), Effect.succeed({ok:true, body:{}}), Effect.never
  ];
  for (const trouble of troubles) {
    const {sent, layer} = wire(() => trouble);
    const exit = await Effect.runPromise(Effect.gen(function* () {
      const waiting = yield* Effect.forkChild(Effect.exit(hear(Reply, "/api/confirm", 30000, {method:"POST", body:"{}"})));
      yield* TestClock.adjust(120000);
      return yield* Fiber.join(waiting);
    }).pipe(Effect.provide(Layer.merge(layer, TestClock.layer()))));
    assert.ok(Exit.isFailure(exit));
    assert.equal(sent.length, 1);
  }
});
