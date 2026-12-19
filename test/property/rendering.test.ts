// Drawing reads the forest and the prompt. It never changes either, and the
// same snapshot always gives the same picture.
import { test } from "node:test";
import assert from "node:assert/strict";
import * as fc from "fast-check";
import { run } from "./replay.ts";
import * as Schema from "effect/Schema";
import { scene } from "../../web/src/art.ts";
import { clearingModel, memoryModel } from "../../web/src/clearing-model.ts";
import { Fire, Forest, Terrain } from "../../web/src/contract.ts";
import type { Drawing } from "../../web/src/conversation.ts";

const THINGS = ["brush", "hay", "branches", "fire pit", "log pile", "bench", "lantern", "stones", "flowers", "kettle", "rug", "tent", "hammock", "bunting", "sign"];
const things = fc.uniqueArray(fc.constantFrom(...THINGS), {maxLength:8});
const maybe = <T>(value: fc.Arbitrary<T>) => fc.option(value, {nil:undefined});
const strip = (o: object) => Object.fromEntries(Object.entries(o).filter(([, value]) => value !== undefined));

const clearing = (mark: string) => fc.record({
  name:fc.constant("pine clearing"), terrain:fc.constantFrom(...Terrain.literals), at:fc.constant([0, 0]), things,
  title:fc.constant("Fern"), mark:fc.constant(mark), look:fc.constant("The old pines are still."),
  ecology:fc.constant({offer:"timber", need:"flowers", purpose:"mark the path", supplied_by:null, renews:1, line:"We have timber."}),
  fire:fc.option(fc.constantFrom(...Fire.literals), {nil:null}), lit:fc.boolean(), burned:fc.constant(false),
  sign:maybe(fc.oneof(fc.record({text:fc.string({maxLength:40})}), fc.record({to:fc.constant("Moss")}))),
  fed:maybe(fc.nat(9)), logs:maybe(fc.nat(3)), tended:maybe(fc.nat(9)),
  lichen:maybe(fc.constantFrom("green", "silver", "copper")), mist:maybe(fc.boolean()), aurora:maybe(fc.boolean())
}).map(strip);

const forest = fc.record({
  home:clearing("here"), over:fc.boolean(), composed:fc.boolean(), phrases:fc.array(fc.constantFrom("dewbell", "emberveil"), {maxLength:2}), rings:fc.nat(3)
}).map(({home, over, composed, phrases, rings}) => Schema.decodeUnknownSync(Forest)({
  you:"pine clearing", mark:"here", sequence:null, receipt:null, clearings:[home], match:null, memory:null, arrival_memory:null,
  last:{id:1, status:"merged", line:"", undoable:1, composed, change:""},
  echoes:[], free:[], fires:1, rings, over:over ? {score:"Stood 1 minute, 1 lit clearing.", from:"pine clearing", line:"The forest is gone."} : null,
  phrases, ideas:[], asks:[]
}));

const drawing: fc.Arbitrary<Drawing | undefined> = maybe(fc.record({
  things:maybe(things), lichen:maybe(fc.constantFrom("silver", "copper")), mist:maybe(fc.boolean()), aurora:maybe(fc.boolean())
}).map(demonstration => Schema.decodeUnknownSync(Schema.Struct({mode:Schema.Literal("confirm"),
  question:Schema.Struct({mark:Forest.fields.mark.members[0]}), demonstration:Schema.Unknown}))({
  mode:"confirm", question:{mark:"here"}, demonstration:strip(demonstration)}) as Drawing));

function freeze<T>(value: T): T {
  if (value && typeof value === "object") { Object.values(value).forEach(freeze); Object.freeze(value); }
  return value;
}
test("drawing a clearing changes neither the forest nor the review", () => {
  fc.assert(fc.property(forest, drawing, (data, prompt) => {
    const before = JSON.stringify([data, prompt]);
    freeze(data); freeze(prompt);
    const model = clearingModel(data, prompt), again = clearingModel(data, prompt);
    assert.deepEqual(model, again);
    assert.deepEqual(memoryModel(data), memoryModel(data));
    assert.ok(model);
    assert.equal(scene(freeze(model)), scene(model));
    assert.equal(JSON.stringify([data, prompt]), before);
  }), run(300));
});

test("a private review adds only what it imagines, and nothing once the forest is gone", () => {
  fc.assert(fc.property(forest, drawing, (data, prompt) => {
    const live = clearingModel(data)!, reviewed = clearingModel(data, prompt)!;
    // What is really there is drawn the same with or without a review.
    for (const key of ["name", "terrain", "title", "mark", "look", "sign", "things", "fire", "lit", "fed", "logs", "tended", "lichen"] as const) {
      assert.deepEqual(reviewed[key], live[key], key);
    }
    for (const thing of reviewed.dream) assert.ok(!live.things.includes(thing));
    if (data.over || !prompt) assert.deepEqual(reviewed, live);
    if (!reviewed.dreamSky.includes("mist")) assert.equal(reviewed.mist, live.mist);
    if (!reviewed.dreamSky.includes("aurora")) assert.equal(reviewed.aurora, live.aurora);
  }), run(300));
});
