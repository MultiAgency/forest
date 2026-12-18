import { test } from "node:test";
import assert from "node:assert/strict";
import {
  clearingModel, memoryModel, spiritHome, carryPose, rosette, signLines, spellNotes
} from "../web/clearing-model.mjs";
import { scene } from "../web/art.mjs";

const home = {name:"ridge", terrain:"ridge", mark:"Fern", things:["fire pit","log pile"],
  lit:true, fire:"embers", title:"Night moss", mist:true};
const forest = {you:home.name, clearings:[home, {name:"barn",lit:true}, {name:"river",lit:false}]};

test("a ridge shows only other visible fires, and the drawing owns no saved data", () => {
  const c = clearingModel({...forest, fires:99, familiar:["welcome home"]});
  assert.equal(c.distant,1);
  assert.equal(c.logs,3);
  assert.equal(c.mist,true);
  assert.equal(c.lichen,"green");
  assert.equal(c.familiar,undefined);
  c.things.push("sign");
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
  const source={...home,things:["sign"],sign:{to:"Mosswoods"}};
  const c=clearingModel({you:home.name,clearings:[source]});
  assert.deepEqual(signLines(c),["→ Mosswoods"]);
  source.sign={text:"Wood & stone"};
  const written=clearingModel({you:home.name,clearings:[source]});
  assert.deepEqual(signLines(written),["Wood & stone"]);
  assert(scene(written).includes("Wood &#38; stone"));
  written.sign.text="Bring stones before dusk. Leave them beside the bench.";
  assert.deepEqual(signLines(written),["Bring stones","before dusk…"]);
  const full="x".repeat(28);
  assert.equal(signLines({sign:{to:full}}).join(""),"→ "+full);
  assert.equal(signLines({sign:{text:full}}).join(""),full);
  written.sign.text="a".repeat(120);
  assert.equal(signLines(written).join(""),"a".repeat(29)+"…");
  assert.equal(written.sign.text.length,120);
  assert.equal(source.sign.text,"Wood & stone");
});

test("color changes preserve the spirit's outline and a new title changes the sign", () => {
  const c = clearingModel(forest);
  const renamed = {...c, title:"Wild & quiet <pines>", lichen:"silver", things:[...c.things,"sign"]};
  const outline = model => rosette(model.name,model.lichen).lobes.map(({color,...shape})=>shape);
  assert.deepEqual(outline(c),outline(renamed));
  assert.notDeepEqual(outline(c),outline({...c,name:"far ridge"}));
  assert.deepEqual(signLines(renamed),["Wild & quiet","<pines>"]);
  const svg = scene(renamed);
  assert(svg.includes("&#60;pines&#62;") && !svg.includes("<pines>"));
});

test("the last log moves from its actual slot to the fire and the spirit returns to the kettle", () => {
  const before = {...clearingModel(forest),logs:1};
  const after = {...before,things:["fire pit","kettle"],fire:"blazing",logs:0};
  const pose = t => carryPose(before,after,t);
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
  assert.deepEqual(painted, {...clearingModel(forest), mist:false, lichen:"silver", aurora:true});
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
