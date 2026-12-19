// The browser's contract, checked against replies the Python application gave.
// The corpus holds one example of every differently shaped reply heard while
// replaying the scenarios: `node test/replay/replay.ts --corpus` renews it.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import * as Schema from "effect/Schema";
import { Fire, Reply, Terrain } from "../web/src/contract.ts";
import { contract, filed, type Heard } from "./contracts/shapes.ts";

const corpus: Heard[] = JSON.parse(fs.readFileSync(new URL("./contracts/corpus.json", import.meta.url), "utf8"));
const read = (endpoint: string, status = 200) => Schema.decodeUnknownSync(contract({ endpoint, status }));

test("every reply the forest gave is one the browser can read", () => {
  assert.ok(corpus.length > 50);
  for (const reply of corpus) assert.doesNotThrow(() => read(reply.endpoint, reply.status)(reply.body), filed(reply));
  assert.equal(new Set(corpus.map(filed)).size, corpus.length, "one example of each shape");
});

test("the corpus holds the keeper's refusals as well as its answers", () => {
  const statuses = new Set(corpus.map(reply => reply.status));
  for (const status of [200, 400, 403, 404, 415, 500, 503]) assert.ok(statuses.has(status), String(status));
  assert.ok(corpus.some(reply => reply.status === 200 && (reply.body as { failed?: boolean }).failed), "a refusal given as an answer");
});

test("a refusal is read as a refusal, and an answer is not read as one", () => {
  assert.doesNotThrow(() => read("say", 500)({ reply: "Something went wrong at my end. Try again." }));
  assert.doesNotThrow(() => read("feedback", 415)({ received: false }));
  assert.throws(() => read("say", 503)({ reply: 7 }));
  assert.throws(() => read("say", 503)([]));
  assert.throws(() => read("forest", 200)({ reply: "The forest needs to restart." }));
});

test("the corpus covers each kind of answer", () => {
  const heard = new Set(corpus.map(reply => reply.endpoint));
  for (const endpoint of ["forest", "enter", "say", "command", "teach", "invent", "confirm", "preview", "undo", "name", "listen", "book", "feedback"]) {
    assert.ok(heard.has(endpoint), endpoint);
  }
  const fields = new Set(corpus.flatMap(reply => Object.keys(reply.body as object)));
  const homes = corpus.flatMap(reply => (reply.body as { clearings?: Record<string, unknown>[] }).clearings ?? []);
  assert.ok(homes.some(home => home.sign === null) && homes.some(home => home.sign), "a sign, and one withdrawn");
  assert.ok(homes.some(home => home.fire === null) && homes.some(home => home.fire), "a fire, and none");
  for (const field of ["receipt", "arrival_memory", "memory", "echoes", "question", "proposal", "reading", "hearth",
    "undo", "issue", "stale", "lookup", "name_needed", "forest_loss", "whole_request", "provenance", "pages", "missing"]) {
    assert.ok(fields.has(field), field);
  }
});

test("a reply of another shape is refused", () => {
  const forest = corpus.find(reply => reply.endpoint === "forest")!.body as Record<string, unknown>;
  assert.throws(() => read("forest")({ ...forest, clearings: null }));
  assert.throws(() => read("forest")({ ...forest, last: { id: "7" } }));
  assert.throws(() => read("say")({ reply: 3 }));
  assert.throws(() => read("say")({ reply: "", issue: "7" }));
  assert.throws(() => read("feedback")({}));
});

test("the keeper's own question and drawing survive the round trip", () => {
  const asked = { words: "dewbell", mark: "m", request: "r", inventing: false, later: [1] };
  assert.deepEqual(Schema.decodeUnknownSync(Reply)({ reply: "", question: asked }).question, asked);
});

test("the closed sets are the ones the game defines", () => {
  const game = JSON.parse(execFileSync("python3", ["-B", "-c",
    "import json, world; print(json.dumps({'terrain': sorted(world.ECOLOGY), 'fire': sorted(world.FIRE_TEXT)}))"],
    { cwd: new URL("..", import.meta.url), encoding: "utf8" }));
  assert.deepEqual([...Terrain.literals].sort(), game.terrain);
  assert.deepEqual([...Fire.literals].sort(), game.fire);
});
