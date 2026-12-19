import { test } from "node:test";
import assert from "node:assert/strict";
import {
  clearingModel as drawnModel, memoryModel as keptMemory,
  spiritHome, carryPose, rosette, signLines, spellNotes, added, glints, blooms, blossom
} from "../web/src/clearing-model.ts";
import type { Model, Opening } from "../web/src/clearing-model.ts";
import type { Forest } from "../web/src/contract.ts";
import type { Drawing } from "../web/src/conversation.ts";
import { scene, sprig } from "../web/src/art.ts";

// These tests write only the parts of a forest, a review or a place that a
// drawing reads. Each loose value is given its type here, once.
type Loose = Readonly<Record<string, unknown>>;
const clearingModel = (data: Loose, prompt?: Loose) => drawnModel(data as Forest, prompt as Drawing | undefined)!;
const memoryModel = (data: Loose) => keptMemory(data as Forest);
const sketch = (place: Loose) => place as Model;
// A field the model never carries.
const read = (from: unknown, key: string) => (from as Loose)[key];
// The same drawing, to a test that scribbles on it.
const own = (c: Model) => c as Model & { things: string[]; sign: { text: string } };

const home = {name:"ridge", terrain:"ridge", mark:"Fern", things:["fire pit","log pile"],
  lit:true, fire:"embers", title:"Night moss", mist:true};
const forest = {you:home.name, clearings:[home, {name:"barn",lit:true}, {name:"river",lit:false}]};

test("a ridge shows only other visible fires, and the drawing owns no saved data", () => {
  const c = clearingModel({...forest, fires:99, familiar:["welcome home"]});
  assert.equal(c.distant,1);
  assert.equal(c.logs,3);
  assert.equal(c.mist,true);
  assert.equal(c.lichen,"green");
  assert.equal(read(c, "familiar"),undefined);
  own(c).things.push("sign");
  assert(!home.things.includes("sign"));
  assert.equal(clearingModel({clearings:[], free:[{name:"meadow",terrain:"meadow",things:["brush"]}]}).logs,0);
});

test("new vocabulary can change memory without rebuilding the place", () => {
  const next = {...forest,phrases:["moonlichen","silver dusk"],rings:1,last:{status:"merged",composed:true}};
  assert.deepEqual(clearingModel(forest),clearingModel(next));
  assert.deepEqual(memoryModel(next),{lessons:2,rings:1,composed:true});
  assert(!memoryModel({...next,last:{status:"refused",composed:true}}).composed);
});

test("the board shows directions and a short, escaped inscription without changing the original", () => {
  const source: typeof home & { sign: { to?: string; text?: string } }={...home,things:["sign"],sign:{to:"Mosswoods"}};
  const c=clearingModel({you:home.name,clearings:[source]});
  assert.deepEqual(signLines(c),["→ Mosswoods"]);
  source.sign={text:"Wood & stone"};
  const written=clearingModel({you:home.name,clearings:[source]});
  assert.deepEqual(signLines(written),["Wood & stone"]);
  assert(scene(written).includes("Wood &#38; stone"));
  own(written).sign.text="Bring stones before dusk. Leave them beside the bench.";
  assert.deepEqual(signLines(written),["Bring stones","before dusk…"]);
  const full="x".repeat(28);
  assert.equal(signLines(sketch({sign:{to:full}})).join(""),"→ "+full);
  assert.equal(signLines(sketch({sign:{text:full}})).join(""),full);
  own(written).sign.text="a".repeat(120);
  assert.equal(signLines(written).join(""),"a".repeat(29)+"…");
  assert.equal(own(written).sign.text.length,120);
  assert.equal(source.sign.text,"Wood & stone");
});

test("color changes preserve the spirit's outline and a new title changes the sign", () => {
  const c = clearingModel(forest);
  const renamed = {...c, title:"Wild & quiet <pines>", lichen:"silver", things:[...c.things,"sign"]};
  const outline = (model: Model) => rosette(model.name,model.lichen).lobes.map(({color,...shape})=>shape);
  assert.deepEqual(outline(c),outline(renamed));
  assert.notDeepEqual(outline(c),outline({...c,name:"far ridge"}));
  assert.deepEqual(signLines(renamed),["Wild & quiet","<pines>"]);
  const svg = scene(renamed);
  assert(svg.includes("&#60;pines&#62;") && !svg.includes("<pines>"));
});

test("the last log moves from its actual slot to the fire and the spirit returns to the kettle", () => {
  const before = {...clearingModel(forest),logs:1};
  const after = {...before,things:["fire pit","kettle"],fire:"blazing" as const,logs:0};
  const pose = (t: number) => carryPose(before,after,t);
  assert.deepEqual(pose(0).spirit,spiritHome(before));
  assert.deepEqual(pose(0).log,[301,396]);
  assert.deepEqual(pose(.29).log,pose(.29).spirit);
  assert.deepEqual(pose(1).log,[195,390]);
  assert.deepEqual(pose(1).spirit,spiritHome(after));
});

test("a demonstration paints only the reviewed clearing over the latest live snapshot", () => {
  const review = {mode:"confirm", question:{mark:home.mark},
    demonstration:{mist:false, lichen:"silver", aurora:true, logs:0, things:[], fire:"cold"}};
  const painted = clearingModel(forest, review);
  // A review imagines its sky and color, never makes them. Changed sky is half there either way,
  // and the spirit tries a color on its threads while its body keeps the living one.
  assert.deepEqual(painted, {...clearingModel(forest), mist:true, aurora:true, dreamSky:["mist","aurora"], threads:"silver"});
  assert.equal(painted.lichen, "green");
  assert.equal(home.mist, true);
  const next = {...forest, clearings:[{...home, lichen:"copper", logs:1}]};
  assert.equal(clearingModel(next, review).logs, 1);
  assert.equal(clearingModel(next).lichen,"copper");
  for (const prompt of [{...review, mode:"teach"}, {...review, question:{mark:"elsewhere"}}]) {
    assert.deepEqual(clearingModel(next, prompt), clearingModel(next));
  }
  assert.deepEqual(clearingModel({...next, over:true}, review), clearingModel(next));
});

test("a woven spell inherits the opening of its family's song", () => {
  const original = spellNotes([12345,12345]);
  const variation = spellNotes([12345,45678]);
  assert.deepEqual(original, spellNotes([12345,12345]));
  assert.deepEqual(original.slice(0,2), variation.slice(0,2));
  assert.notDeepEqual(original.slice(2), variation.slice(2));
  for (const seed of [0,1,0x7fffffff,0xffffffff]) {
    const notes = spellNotes([seed,seed]);
    assert.equal(notes.length,4);
    assert(notes.every(hz => hz >= 392 && hz <= 1047));
  }
});

test("a spell's new things arrive in the colors and blossom of its plate, and other changes stay green", () => {
  const was = sketch({...home, things:["fire pit"]}), now = sketch({...home, things:["fire pit","flowers"]});
  const plain = glints(now, was), original = glints(now, was, [12345,12345]), variation = glints(now, was, [12345,45678]);
  assert.equal(plain.length, 10);
  assert(plain.every(point => point[4] === undefined));
  assert.deepEqual(original.map(p => p.slice(0,4)), plain.map(p => p.slice(0,4)));
  const {leaf, petal, petals} = blossom([12345,12345]);
  assert.deepEqual(new Set(original.map(p => p[4])), new Set([leaf, petal]));
  // A relative keeps the family's leaf and shows its own petal.
  const family = (point: readonly unknown[]) => point[4] === leaf;
  assert.deepEqual(variation.map(family), original.map(family));
  assert.equal(variation.find(p => !family(p))![4], blossom([12345,45678]).petal);
  assert(sprig([12345,12345]).includes(petal) && sprig([12345,12345]).includes(leaf));
  const opening = {spell:[12345,12345], things:added(now, was)} satisfies Opening;
  assert.deepEqual(opening.things, ["flowers"]);
  assert.match(scene(now, was, opening), new RegExp(`class="glint"[^>]*fill="${petal}"`));
  assert.doesNotMatch(scene(now, was), new RegExp(`fill="${petal}"`));
  assert.deepEqual(glints(now, sketch({...was, mark:"elsewhere"}), [12345,12345]), []);
  // One blossom per thing the spell made, only for a spell, with the plate's petals.
  assert.deepEqual(blooms(now, undefined), []);
  assert.deepEqual(blooms(now, opening), [[152,448]]);
  assert.deepEqual(added(now, sketch({...was, mark:"elsewhere"})), []);
  // A returning visitor's blossom needs the remembered thing to still be here, somewhere to stand.
  assert.deepEqual(blooms(now, {spell:[12345,12345], things:["fire pit"]}), [[195,446]]);
  assert.deepEqual(blooms(now, {spell:[12345,12345], things:["bench"]}), []);
  assert.deepEqual(blooms(now, {spell:[12345,12345], things:["lichen"]}), []);
  const arrival = scene(now, undefined, opening);
  assert.equal(arrival.match(/class="arrival"/g)!.length, 1);
  assert.equal(arrival.match(/class="petal"/g)!.length, petals);
  assert.equal(sprig([12345,12345]).match(/class="petal"/g)!.length, petals);
  assert.doesNotMatch(scene(now, was), /class="arrival"/);
});

test("the spirit's daydream reuses the real drawings, unlit, and never imagines what already stands", () => {
  const place = {name:"x", terrain:"pines", mark:"m", things:["fire pit","bench"], fire:"burning", lit:true};
  const live = {you:"x", clearings:[place]};
  const review = (things: string[]) => ({mode:"confirm", question:{mark:"m"}, demonstration:{things}});
  const c = clearingModel(live, review(["lantern","bench","rug"]));
  // Standing things are never imagined.
  assert.deepEqual(c.dream, ["lantern","rug"]);
  // A lesson is pictured whole or not at all: a sign's words, a kettle or a fire pit cannot be imagined.
  for (const things of [["lantern","sign"], ["rug","kettle"], ["fire pit"]]) {
    const partial = {...review(things), demonstration:{things, mist:true, lichen:"copper"}};
    assert.deepEqual(clearingModel(live, partial), clearingModel(live));
  }
  assert.deepEqual(clearingModel(live).dream, []);
  assert.deepEqual(clearingModel(live, {...review(["rug"]), question:{mark:"elsewhere"}}).dream, []);
  assert.ok(!scene(clearingModel(live)).includes('class="dream"'));

  const svg = scene(c), at = svg.indexOf('<g class="dream"');
  const dream = svg.slice(at, svg.indexOf('<g data-layer="foreground">', at)), awake = svg.slice(0, at);
  assert.match(svg, /<filter id="dream"/);
  assert.ok(dream.includes('x="305" y="266"') && dream.includes('rx="96" ry="19"'));
  assert.ok(!awake.includes('x="305" y="266"') && !awake.includes('rx="96" ry="19"'));
  assert.ok(!dream.includes('class="glow"'), "an imagined lantern casts no light");
  // The wash takes the spirit's own thread color.
  const silver = scene(clearingModel({you:"x", clearings:[{...place, lichen:"silver"}]}, review(["rug"])));
  assert.notEqual(silver.match(/<filter id="dream".*?<\/filter>/)![0], svg.match(/<filter id="dream".*?<\/filter>/)![0]);
});
