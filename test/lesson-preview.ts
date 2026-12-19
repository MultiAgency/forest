// A fresh, disposable forest only. Both visitors enter the same place.
import assert from "node:assert/strict";
import { chromium, type Browser, type Page } from "playwright";
import { ready, shots, speak, submit } from "./browser.ts";
import type { Forest, Question } from "../web/src/contract.ts";

// What the page keeps for the script: the pitch of each tone it has started,
// and every frame on which a daydream flashed back to the real sky.
declare global {
  interface Window {
    bells: number[];
    flashes: [threads: string | undefined, fog: number][];
    sampleFrame: number;
  }
}

const [url, out] = process.argv.slice(2);
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(url!));

const capture = shots(out);
const click = (p: Page, name: string) => p.getByRole("button", {name, exact:true}).click();

async function waitForCopper(p: Page) {
  const session = await p.evaluateHandle(() => import("/session.mjs"));
  await p.waitForFunction(s => s.mine()?.lichen === "copper", session);
  await session.dispose();
}

async function compare(browser: Browser) {
  const errors: string[] = [];
  async function visit(visual: boolean) {
    const p = await browser.newPage({viewport:visual ? {width:390,height:844} : {width:1200,height:800},
      reducedMotion:visual ? "reduce" : "no-preference"});
    p.on("pageerror", e => errors.push(e.message));
    p.setDefaultTimeout(15000);
    await p.goto(url + (visual ? "/?review=visual" : "/"));
    await ready(p, "enter");
    await speak(p, "Cloud Hollow", visual ? "create" : "say");
    if (visual) await click(p, "Create");
    await ready(p, "say");
    return p;
  }

  const p = await visit(true), other = await visit(false);
  const name = "silver drift", meaning = "wear silver, then bring in the mist";
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here")!);
  const state = async (): Promise<Forest> => (await other.request.get(url+"/api/forest?at="+at)).json();
  const before = await state();
  for (const page of [other, p]) {
    await speak(page, name, "teach");
    await speak(page, meaning, "confirm");
  }
  // The spirit tries silver on its threads and imagines the mist half there.
  await p.waitForSelector('#scene[data-lichen=""][data-threads=silver] + #weather.misty.dream-mist');
  assert.equal(await p.innerText("#line"), await other.innerText("#line"));
  assert.equal(await p.getAttribute("#line", "aria-describedby"), "job");
  assert.match(await p.innerText("#job"), /Private preview/);
  assert.doesNotMatch(await other.innerText("#job"), /Private preview/);
  assert.equal(await other.locator("#scene").getAttribute("data-lichen"), "");
  assert.equal(await other.locator("#weather.misty").count(), 0);
  assert.deepEqual(await state(), before);
  await capture(p,"lesson");
  await speak(other,"No","say");
  await speak(other,"wear copper","say");
  await other.waitForSelector("#scene[data-lichen=copper]");
  await waitForCopper(p);
  assert.equal(await p.locator("#scene").getAttribute("data-threads"), "silver");
  await speak(p,"Edit","teach");
  await p.waitForSelector("#scene[data-lichen=copper]");
  assert.equal(await p.inputValue("#text"), meaning);
  await speak(p,"wear silver, then build a fire pit","confirm");
  assert.doesNotMatch(await p.innerText("#job"), /Private preview/);
  assert.equal(await p.locator("#scene").getAttribute("data-lichen"), "copper");
  await speak(p,"No","say");

  await p.evaluate(async () => (await import("/clearing.mjs")).useWatercolor(false));
  await speak(p, name, "teach");
  await speak(p, meaning, "confirm");
  await p.waitForSelector("#scene[data-threads=silver] > svg");
  await speak(p,"No","say");
  await p.waitForSelector("#scene[data-lichen=copper]");
  assert(!(await state()).phrases.includes(name));
  await speak(p, name, "teach");
  await speak(p, meaning, "confirm");
  const prior = await state();
  assert.equal(await p.getAttribute("#sound","aria-pressed"), "false");
  await p.click("#sound");
  await p.evaluate(() => {
    // Hear the actual oscillators scheduled by the game, excluding ambient birdsong.
    window.bells = [];
    const start = OscillatorNode.prototype.start;
    OscillatorNode.prototype.start = function (...args) {
      if (this.frequency.value < 2200) window.bells.push(this.frequency.value);
      return start.apply(this,args);
    };
  });
  await speak(p, "Just remember it", "say"); // Yes would also try it here.
  await p.waitForSelector("#scene[data-lichen=copper]");
  const saved = await state();
  assert.deepEqual(saved.last, prior.last);
  assert(saved.phrases.includes(name));
  await p.waitForSelector("#line .sprig .petal");
  assert.equal(await p.locator("#line .petal").first().evaluate(el=>el.getAnimations().length),0);
  const parent = await p.evaluate(()=>window.bells.splice(0));
  assert.equal(parent.length,8);
  await capture(p,"remember");
  assert.equal(await p.locator("#weather.misty").count(),0);

  await speak(p, "what does silver drift mean?", "preview");
  assert.deepEqual(await p.evaluate(()=>window.bells.splice(0)), parent.slice(0,4));
  await click(p,"Cancel");
  await speak(p, "dawn drift","teach");
  await speak(p, "silver drift, then call the aurora","confirm");
  await p.waitForSelector("#weather.misty.northern");
  await speak(p,"Yes, try it","say");
  await other.waitForSelector("#scene[data-lichen=silver] + #weather.misty.northern");
  assert.equal((await state()).last!.id, prior.last!.id+1);
  const child = await p.evaluate(()=>window.bells.splice(0));
  assert.equal(child.length,8);
  assert.deepEqual(parent.slice(0,4), child.slice(0,4));
  await p.click("#sound");
  await p.reload();
  await ready(p,"say");
  assert.match(await p.innerText("#line"),/same silver as the mist/);
  await capture(p,"return");

  // The spirit asks once. A pattern can be declined, or saved and cast together.
  await speak(other, "copper drift means wear copper, then bring in the mist", "confirm");
  await speak(other, "Yes");
  const turns = (await state()).last!.id;
  for (const page of [p, other]) {
    const line = await speak(page, "Green drift.", "confirm");
    assert.match(line, /Shall I remember the pattern for the whole forest and try it here\?/);
    assert.doesNotMatch(await page.innerText("#job"), /yes|cast|pattern/i);
    assert.equal((await state()).last!.id, turns);
    await click(page, page === p ? "No thanks" : "Yes");
    await ready(page, "say");
  }
  assert.equal((await state()).last!.id, turns + 1);
  assert((await state()).phrases.includes("green drift"));
  await other.waitForSelector('#scene[data-lichen=""] + #weather.misty');

  // Listening leaves the last action and the clearing name within reach.
  await speak(p, "clear the mist");
  await p.locator("#undo").waitFor();
  await p.click("#listen");
  await ready(p, "say");
  assert(await p.locator("#undo").isVisible());
  assert(await p.locator("#placard").isEnabled());
  assert.equal(await p.locator("#picks button").count(), 0);

  // A visitor changes the clearing during naming. Keep the original steps private
  // through a stale Yes and a reload, then save them without replaying either turn.
  await speak(p, "clear the mist"); // Unchanged work ends the previous routine.
  await speak(p, "wear silver");
  await speak(p, "bring in the mist");
  await speak(p, "call that moonlichen", "confirm");
  await speak(other, "plant flowers");
  const interrupted = await state();
  await click(p, "Yes");
  await ready(p, "confirm");
  const again = await p.innerText("#line");
  assert.match(again, /clearing changed.*moonlichen.*silver.*mist/i);
  assert.doesNotMatch(again, /flowers/);
  assert(!(await state()).phrases.includes("moonlichen"));
  await p.reload();
  await ready(p, "teach");
  assert.equal(await p.getByRole("button", {name:"Yes", exact:true}).count(), 0);
  assert.equal(await p.inputValue("#text"), meaning);
  await speak(p, meaning, "confirm");
  await click(p, "Yes");
  await ready(p, "say");
  const learned = await state();
  assert.equal(learned.last!.id, interrupted.last!.id);
  assert(learned.phrases.includes("moonlichen"));
  await p.emulateMedia({reducedMotion:"no-preference"});
  for (const painted of [true,false]) await handoff(p, other, state, painted);
  assert.deepEqual(errors, []);
}

// A normal-motion review must restore the actual sky on the first frame.
// Check the rendered opacity as well as the model's color and weather flags.
// The keeper's latest change, as it would report a turn nobody can take back.
const latest = (turn: {id: number; status: string; line: string | null}) => ({...turn, undoable:null, composed:false, change:""});

async function handoff(p: Page, other: Page, state: () => Promise<Forest>, painted: boolean) {
  await p.evaluate(async enabled => (await import("/clearing.mjs")).useWatercolor(enabled), painted);
  const sheet = painted ? "#grove" : "svg";
  await p.waitForSelector("#scene > "+sheet);
  const name = painted ? "silverveil" : "moonfall";
  const meaning = "wear silver, then bring in the mist";
  const review = () => speak(p, name+" means "+meaning, "confirm");
  const polls = /\/api\/forest\?.*\bissue=\d+/;
  // An imagined mist is half there and breathes; the spirit tries the color on its threads.
  const check = async (color: string, threads: string, mist: boolean, imagined: boolean) => {
    const [lichen, tried, misty, fog] = await p.evaluate(() => [
      document.querySelector<HTMLElement>("#scene")!.dataset.lichen,
      document.querySelector<HTMLElement>("#scene")!.dataset.threads,
      document.querySelector("#weather")!.classList.contains("misty"),
      Number(getComputedStyle(document.querySelector("#weather .fog")!).opacity)
    ] as const);
    assert.deepEqual([lichen, tried, misty], [color, threads, mist]);
    if (imagined) assert(fog >= .35 && fog <= .5, `an imagined mist is half there, not ${fog}`);
    else assert.equal(fog, mist ? 1 : 0);
    assert(await p.locator("#scene > "+sheet).isVisible());
  };
  await speak(other,"wear green, then clear the mist");
  await p.waitForSelector('#scene[data-lichen=""] + #weather:not(.misty)');
  await review();
  await check("","silver",true,true);
  await speak(other,"wear copper");
  await waitForCopper(p);
  const shared = await state();
  await check("copper","silver",true,true);
  await click(p,"No thanks");
  await check("copper","copper",false,false);
  assert(await p.locator("#text").isEditable());
  assert.deepEqual(await state(),shared);

  // A lost poll ends the private drawing while the receipt is still pending.
  // The retry must finish the original request without reapplying the preview.
  if (painted) {
    await review();
    const issue = shared.last!.id+1;
    await p.route("**/api/confirm",route => route.fulfill({json:{issue,reply:"Watch."}}),{times:1});
    const receipt = {id:issue,status:"refused",line:"I couldn't finish that."};
    await p.route(polls,route => route.fulfill({json:{...shared,last:latest(receipt),receipt}}),{times:1});
    await p.route(polls,route => route.abort(),{times:1});
    await submit(p,"Yes, try it");
    await p.waitForSelector('#scene[data-threads=copper]');
    assert.equal(await p.getAttribute("#form","aria-busy"),"true");
    await check("copper","copper",false,false);
    await ready(p,"say");
    assert.equal(await p.innerText("#line"),receipt.line);
    await check("copper","copper",false,false);
  }

  await review();
  await speak(p,"Edit","teach");
  await check("copper","copper",false,false);
  assert.equal(await p.inputValue("#text"),meaning);
  await speak(p,meaning,"confirm");
  await speak(p,"Just remember it","say");
  await check("copper","copper",false,false);
  assert.deepEqual((await state()).last,shared.last);

  await speak(p, name+" glow means "+meaning, "confirm");
  await check("copper","silver",true,true);
  // Return a pending receipt first, then hold the next real poll. Neither
  // closing the prompt nor painting a pending snapshot may flash copper:
  // the daydream holds until the cast makes it real.
  let release!: () => void, first = true;
  const hold = new Promise<void>(resolve => { release = resolve; });
  await p.route(polls, async route => {
    if (first) {
      first = false;
      const id = Number(new URL(route.request().url()).searchParams.get("issue"));
      const receipt = {id,status:"building",line:null};
      return route.fulfill({json:{...shared,last:latest(receipt),receipt}});
    }
    await hold;
    await route.continue();
  }, {times:2});
  await p.evaluate(() => {
    window.flashes = [];
    function sample() {
      const threads = document.querySelector<HTMLElement>("#scene")!.dataset.threads;
      const fog = Number(getComputedStyle(document.querySelector("#weather .fog")!).opacity);
      if (threads !== "silver" || fog < .35) window.flashes.push([threads,fog]);
      window.sampleFrame = requestAnimationFrame(sample);
    }
    sample();
  });
  let seen = 0;
  const next = p.waitForRequest(r => polls.test(r.url()) && ++seen === 2);
  try {
    await submit(p,"Yes, try it");
    await next;
    await check("copper","silver",true,true);
    assert.equal(await p.getAttribute("#form","aria-busy"),"true");
  } finally { release(); }
  await ready(p,"say");
  await check("silver","silver",true,false);
  assert.deepEqual(await p.evaluate(() => {
    cancelAnimationFrame(window.sampleFrame);
    return window.flashes;
  }),[]);
  assert.equal((await state()).last!.id,shared.last!.id+1);
  await speak(other,"wear copper");
  await p.waitForSelector("#scene[data-lichen=copper]");
}

async function nameRoutine(browser: Browser) {
  const p = await browser.newPage({viewport:{width:375,height:667},hasTouch:true,reducedMotion:"reduce"});
  p.setDefaultTimeout(15000);
  await p.goto(url!);
  await ready(p, "enter");
  await speak(p, "Birch Hollow", "create");
  await click(p, "Create");
  await ready(p, "say");
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here")!);
  const state = async (): Promise<Forest> => (await p.request.get(url+"/api/forest?at="+at)).json();
  const draft = () => p.evaluate(()=>sessionStorage.getItem("spark-lesson-"+sessionStorage.getItem("spark-here")));
  const steps = ["clear the brush", "build a fire pit", "gather wood", "add a log",
                 "wear silver", "bring in the mist"];
  for (const step of steps) await speak(p,step);
  const before = await state();
  assert.equal(before.sequence, steps.join(", then "));
  const approvals: {try_now: boolean; question: Question; definition: string}[] = [];
  p.on("request", r => {
    if (r.url() === url+"/api/confirm") approvals.push(r.postDataJSON());
  });
  const share = p.getByRole("button",{name:"Yes",exact:true});
  const decline = p.getByRole("button",{name:"No thanks",exact:true});
  const line = await speak(p, "Call that emberveil", "confirm");
  assert(line.includes(before.sequence!));
  assert.deepEqual(await p.locator("#picks button").allTextContents(),["Yes","No thanks"]);
  await decline.tap();
  await ready(p, "say");
  assert.equal(await draft(),null);
  assert.deepEqual(await state(),before);
  assert.equal(approvals.length,0);

  await speak(p, "Call that emberveil", "confirm");
  await share.tap();
  await ready(p, "say");
  const saved = await state();
  assert.equal(approvals.length,1);
  assert.equal(approvals[0]!.try_now,false);
  assert.equal(approvals[0]!.question.memory,before.last!.id);
  assert.equal(approvals[0]!.definition,before.sequence);
  assert.equal(saved.last!.id,before.last!.id);
  assert(saved.phrases.includes("emberveil"));
  assert.equal(saved.sequence,null);
  assert.equal(await draft(),null);

  // Naming emberveil closed the first sequence. Correct a fresh demonstration.
  await speak(p, "wear copper");
  await speak(p, "clear the mist");
  const fresh = await state();
  assert.equal(fresh.sequence,"wear copper, then clear the mist");
  await speak(p, "Call that mistlift", "confirm");
  await p.fill("#text","Just the mist.");
  assert(await share.isDisabled());
  assert(await decline.isEnabled());
  await p.press("#text","Enter");
  await ready(p, "confirm");
  assert.doesNotMatch(await p.innerText("#line"), /copper|silver|log|brush/);
  assert.equal(approvals.length,1);
  await share.tap();
  await ready(p, "say");
  assert.equal(approvals[1]!.definition,"clear the mist");
  assert.equal(approvals[1]!.question.memory,fresh.last!.id);
  assert.equal(approvals[1]!.try_now,false);
  const corrected = await state();
  assert(corrected.phrases.includes("mistlift"));
  assert.equal(corrected.last!.id,fresh.last!.id);
  assert.equal(corrected.sequence,null);
  await p.close();
}

const browser = await chromium.launch({args:["--enable-unsafe-swiftshader"]});
try { await compare(browser); await nameRoutine(browser); }
finally { await browser.close(); }
