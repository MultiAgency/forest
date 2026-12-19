// An operator can withdraw reported wording (moderation.py). These tests pass
// recorded replies through that real projection, one withdrawn term at a time,
// and hold the browser to what comes out: it can read every one, and it never
// lets a withdrawn reference be acted on.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import * as Schema from "effect/Schema";
import { Conversation, type Heard as Reply, type Request } from "../web/src/conversation.ts";
import { Clearing, Forest, Volume } from "../web/src/contract.ts";
import { clearingModel } from "../web/src/clearing-model.ts";
import { scene } from "../web/src/art.ts";
import { contract, type Heard, type Json } from "./contracts/shapes.ts";

const corpus = fs.readFileSync(new URL("./contracts/corpus.json", import.meta.url));
type Projected = { index: number; endpoint: string; projections: { body: Json; terms: number; example: string }[] };
const projected: Projected[] = JSON.parse(execFileSync("python3", ["-B", "test/contracts/moderate.py"],
  { cwd: new URL("..", import.meta.url), input: corpus, encoding: "utf8", maxBuffer: 1 << 28 }));
const kept: Heard[] = JSON.parse(corpus.toString());
const every = projected.flatMap(({ index, projections }) => projections.map(projection => ({ ...kept[index]!, ...projection })));
const has = (body: Json, find: (value: Record<string, Json>) => boolean): boolean =>
  Array.isArray(body) ? body.some(inner => has(inner, find))
    : !!body && typeof body === "object" && (find(body) || Object.values(body).some(inner => has(inner, find)));

test("the browser reads every reply moderation can make of the ones it already reads", () => {
  assert.ok(every.length > 1000, `only ${every.length} projections`);
  for (const reply of every) {
    assert.doesNotThrow(() => Schema.decodeUnknownSync(contract(reply))(reply.body),
      `${reply.endpoint} with “${reply.example}” withdrawn`);
  }
});

test("the projections cover each thing moderation withholds", () => {
  const bodies = every.map(reply => reply.body);
  const some = (find: (value: Record<string, Json>) => boolean) => bodies.some(body => has(body, find));
  assert.ok(some(v => "sign" in v && v.sign === null && Array.isArray(v.things)), "a withdrawn sign");
  assert.ok(some(v => "spell" in v && v.spell === null && "status" in v), "a withdrawn receipt spell");
  assert.ok(some(v => "question" in v && (v.question as Record<string, Json> | null)?.words === null), "a withdrawn question");
  assert.ok(some(v => "reading" in v && v.words === null), "a withdrawn reading");
  assert.ok(some(v => "nested" in v && v.words === null), "a withdrawn moment in the Chronicle");
  assert.ok(some(v => "parents" in v && (v.parents as Record<string, Json>[]).some(parent => parent.words === null)), "a withdrawn parent spell");
  assert.ok(some(v => "terrain" in v && v.terrain === "[withdrawn]"), "a withdrawn word that names a kind of ground");
  assert.ok(some(v => "lit" in v && v.fire === "[withdrawn]"), "a withdrawn word that names a fire's state");
  assert.ok(some(v => Array.isArray(v.echoes) && (v.echoes as Json[][]).some(row => row.length === 2)), "an echo without its words");
});

test("what moderation never sends is still refused", () => {
  const forest = kept.find(reply => reply.endpoint === "forest" && (reply.body as { clearings: Json[] }).clearings.length)!.body as { clearings: Record<string, Json>[] };
  const withHome = (home: Record<string, Json>) => ({ ...forest, clearings: [{ ...forest.clearings[0]!, ...home }] });
  const refuses = (body: unknown, read: Schema.Top = Forest) => assert.throws(() => Schema.decodeUnknownSync(read as typeof Forest)(body));
  refuses(withHome({ sign: "mind the embers" }));
  refuses(withHome({ sign: {} }));
  refuses(withHome({ sign: { text: null } }));
  refuses(withHome({ terrain: "swamp" }));
  refuses(withHome({ terrain: null }));
  refuses(withHome({ terrain: "[withdrawn] pines" }));
  refuses(withHome({ fire: "roaring" }));
  refuses(withHome({ title: null }));
  refuses({ ...forest, receipt: { id: 1, status: "merged", line: "", spell: 3 } });
  refuses({ ...forest, phrases: [null] });
  refuses({ ...forest, echoes: [[1]] });
  const say = contract({ endpoint: "say", status: 200 });
  refuses({ reply: "", question: { words: 7, mark: "m" } }, say);
  refuses({ reply: "", question: { words: "dewbell" } }, say);
  refuses({ reply: null }, say);
  refuses({ reply: "", reading: null, words: null }, say);
  const book = kept.find(reply => reply.endpoint === "book" && "pages" in (reply.body as object))!.body as Record<string, Json>;
  refuses({ ...book, words: [{ words: null, notes: [], origin: null, memory: null }] }, Volume);
  refuses({ ...book, sprigs: { dewbell: "x" } }, Volume);
});

// A conversation that has arrived, and one reply to one request.
function hears(c: Conversation, action: "say" | "preview" | "confirm", reply: Record<string, unknown>, text = "dewbell") {
  const request = c.begin(action, text) as Request;
  assert.ok(request);
  assert.ok(c.receive(request, reply as Reply));
  return request;
}
function arrived() {
  const c = new Conversation();
  c.reset();
  return c;
}

test("a withdrawn question or reading is never offered for an answer", () => {
  const asked = arrived();
  hears(asked, "say", { reply: "Shall I remember it?", confirm: true, proposal: "p1", definition: "plant flowers", question: { words: null, mark: "m", request: "r" } });
  assert.equal(asked.prompt.mode, "say", "no review opens on a withdrawn question");
  assert.equal(asked.begin("confirm", "yes"), null, "and nothing can be approved");

  const taught = arrived();
  hears(taught, "say", { reply: "What does it mean?", ask: true, question: { words: null, mark: "m" } });
  assert.equal(taught.prompt.mode, "say", "no lesson opens on a withdrawn question");

  const read = arrived();
  hears(read, "preview", { reply: "It would plant flowers.", reading: "r1", words: null, origin: null });
  assert.equal(read.prompt.mode, "say", "no preview opens on withdrawn words, so nothing can be cast from it");
});

test("words the keeper refused are not carried into the next request", () => {
  const c = arrived();
  hears(c, "say", { reply: "I planted flowers.", about: "dewbell" });
  const carried = c.begin("say", "build a bench") as Request;
  assert.deepEqual((carried.extra as { about?: string }).about, "dewbell");
  assert.ok(c.receive(carried, { failed: true, reply: "Those words have been withdrawn." } as Reply));
  const next = c.begin("say", "build a bench") as Request;
  assert.ok(!("about" in next.extra), "the refused topic is gone");
});

test("a clearing draws with its sign, ground or fire withdrawn", () => {
  const forest = kept.find(reply => reply.endpoint === "forest" && (reply.body as { you: Json }).you)!.body as { you: string; clearings: Record<string, Json>[] };
  const mine = forest.clearings.find(c => c.name === forest.you)!;
  for (const home of [{ sign: null, things: ["sign"] }, { terrain: "[withdrawn]" }, { fire: "[withdrawn]", lit: true, things: ["fire pit"] }]) {
    const data = Schema.decodeUnknownSync(Forest)({ ...forest, clearings: [{ ...mine, ...home }] });
    const model = clearingModel(data);
    assert.ok(model);
    const drawn = scene(model);
    assert.doesNotMatch(drawn, /undefined|null|NaN/, JSON.stringify(home));
  }
  assert.equal(Schema.decodeUnknownSync(Clearing)({ ...mine, sign: null }).sign, null);
});
