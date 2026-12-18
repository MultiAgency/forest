// A fresh, disposable forest only. Both visitors enter the same place.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const [url, out] = process.argv.slice(2);
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(url));

const {ready, speak} = require("./browser.cjs");
const click = (p, name) => p.getByRole("button", {name, exact:true}).click();

async function compare(browser) {
  const errors = [];
  async function visit(visual) {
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
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here"));
  const state = async () => (await other.request.get(url+"/api/forest?at="+at)).json();
  const before = await state();
  for (const page of [other, p]) {
    await speak(page, name, "teach");
    await speak(page, meaning, "confirm");
  }
  await p.waitForSelector('#scene[data-lichen=silver] + #weather.misty');
  assert.equal(await p.innerText("#line"), await other.innerText("#line"));
  assert.equal(await p.getAttribute("#line", "aria-describedby"), "job");
  assert.match(await p.innerText("#job"), /Private preview/);
  assert.doesNotMatch(await other.innerText("#job"), /Private preview/);
  assert.equal(await other.locator("#scene").getAttribute("data-lichen"), "");
  assert.equal(await other.locator("#weather.misty").count(), 0);
  assert.deepEqual(await state(), before);
  if (out) await p.screenshot({path:out+"/lesson.png"});
  await speak(other,"No","say");
  await speak(other,"wear copper","say");
  await other.waitForSelector("#scene[data-lichen=copper]");
  await p.waitForFunction(async () => (await import("/session.mjs")).mine().lichen === "copper");
  assert.equal(await p.locator("#scene").getAttribute("data-lichen"), "silver");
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
  await p.waitForSelector("#scene[data-lichen=silver] > svg");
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
  await speak(p,"Yes","say");
  await p.waitForSelector("#scene[data-lichen=copper]");
  const saved = await state();
  assert.deepEqual(saved.last, prior.last);
  assert(saved.phrases.includes(name));
  await p.waitForSelector("#line .sprig .petal");
  assert.equal(await p.locator("#line .petal").first().evaluate(el=>el.getAnimations().length),0);
  const parent = await p.evaluate(()=>window.bells.splice(0));
  assert.equal(parent.length,8);
  if (out) await p.screenshot({path:out+"/remember.png"});
  assert.equal(await p.locator("#weather.misty").count(),0);

  await speak(p, "what does silver drift mean?", "preview");
  assert.deepEqual(await p.evaluate(()=>window.bells.splice(0)), parent.slice(0,4));
  await click(p,"Cancel");
  await speak(p, "dawn drift","teach");
  await speak(p, "silver drift, then call the aurora","confirm");
  await p.waitForSelector("#weather.misty.northern");
  await speak(p,"Yes, try it","say");
  await other.waitForSelector("#scene[data-lichen=silver] + #weather.misty.northern");
  assert.equal((await state()).last.id, prior.last.id+1);
  const child = await p.evaluate(()=>window.bells.splice(0));
  assert.equal(child.length,8);
  assert.deepEqual(parent.slice(0,4), child.slice(0,4));
  await p.click("#sound");
  await p.reload();
  await ready(p,"say");
  assert.match(await p.innerText("#line"),/same silver as the mist/);
  if (out) await p.screenshot({path:out+"/return.png"});

  // The spirit asks once. A pattern can be declined, or saved and cast together.
  await speak(other, "copper drift means wear copper, then bring in the mist", "confirm");
  await speak(other, "Yes");
  const turns = (await state()).last.id;
  for (const page of [p, other]) {
    const line = await speak(page, "Green drift.", "confirm");
    assert.match(line, /Shall I remember the pattern and cast the spell now\?/);
    assert.doesNotMatch(await page.innerText("#job"), /yes|cast|pattern/i);
    assert.equal((await state()).last.id, turns);
    await speak(page, page === p ? "No, thanks." : "Yes");
  }
  assert.equal((await state()).last.id, turns + 1);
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
  await speak(p, "wear silver");
  await speak(p, "bring in the mist");
  await speak(p, "call that moonlichen", "confirm");
  await speak(other, "plant flowers");
  const interrupted = await state();
  const again = await speak(p, "Yes", "confirm");
  assert.match(again, /clearing changed.*moonlichen.*silver.*mist/i);
  assert.doesNotMatch(again, /flowers/);
  assert(!(await state()).phrases.includes("moonlichen"));
  await p.reload();
  await ready(p, "teach");
  assert.equal(await p.inputValue("#text"), meaning);
  await speak(p, meaning, "confirm");
  await speak(p, "Yes");
  const learned = await state();
  assert.equal(learned.last.id, interrupted.last.id);
  assert(learned.phrases.includes("moonlichen"));
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch();
  try { await compare(browser); }
  finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
