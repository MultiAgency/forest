// The real spell ends each disposable forest. Regrow before the next viewport.
import assert from "node:assert/strict";
import { chromium, type Browser, type Page } from "playwright";
import { ready, shots, speak, submit, withForest } from "./browser.ts";
import type { Forest, Reply } from "../web/src/contract.ts";

// The pitch of each tone the page has started since it was last read.
declare global {
  interface Window { bells: number[] }
}

const capture = shots(process.argv[2]);

const names = ["Ann","Bo","Cy","Glen","Reed","Fern","Willow"];
const setup = `
for name in ${JSON.stringify(names)}:
    game.enter(name, create=True)
teacher = game.Dialogue("Willow")
for words, meaning in [
    ("emberveil", "clear the brush, then build a fire pit, then gather wood, then add a log, then wear silver, then bring in the mist"),
    ("silver drift", "wear silver, then bring in the mist"),
    ("hungry glow", "build a fire pit, then add a log")
]:
    teacher.invent(words)
    review = teacher.teach(meaning)
    assert teacher.confirm(review["proposal"], try_now=False)["learned"]
`;

async function observeBells(p: Page) {
  await p.click("#sound");
  await p.evaluate(()=>{
    window.bells = [];
    const start = OscillatorNode.prototype.start;
    OscillatorNode.prototype.start = function (...args) {
      if (this.frequency.value < 2200) window.bells.push(this.frequency.value);
      return start.apply(this,args);
    };
  });
}

async function overlongEdit(p: Page) {
  const correction = "a".repeat(201);
  await submit(p, correction);
  assert.match(await p.innerText("#line"), /shorten.*200/);
  assert.equal(await p.inputValue("#text"), correction);
  await p.fill("#text", "");
  assert.equal(await p.getByRole("button", {name:"Yes", exact:true}).count(), 0);
  assert.equal(await p.innerText("#send"), "Review");
  const next = p.waitForRequest(/\/api\/(teach|confirm)$/);
  await submit(p, "Yes, try it");
  assert.equal(new URL((await next).url()).pathname, "/api/teach");
  await ready(p, "teach");
  assert.match(await speak(p, "build a fire pit", "confirm"), /^If we try it here, we’d lose the forest/);
}

async function interruptedPreview(p: Page) {
  for (const [button, action] of [["Trace spell","command"], ["Cast","say"]] as const) {
    const warning = await speak(p, "What does start a fire mean?", "preview");
    assert.match(warning, /^We’d lose the forest/);
    await p.route("**/api/"+action, route => route.abort("connectionreset"), {times:1});
    await p.getByRole("button", {name:button, exact:true}).tap();
    await p.waitForSelector("#line:has-text('lost the reply')");
    assert.equal(await p.innerText("#send"), "Ask", button);
    assert.equal(await p.inputValue("#text"), "");
    assert.equal(await p.getAttribute("#form","data-mode"), "say");
  }
}

// The same first lesson in two empty forests. Only an explicit trial can end one.
async function firstLesson(browser: Browser, url: string, trial: boolean) {
  const p = await browser.newPage({viewport:{width:375,height:812},isMobile:true,hasTouch:true,
    reducedMotion:trial ? "reduce" : "no-preference"});
  p.setDefaultTimeout(15000);
  await p.goto(url);
  await ready(p,"enter");
  await speak(p,"Pine Hollow","create");
  const button = (name: string) => p.getByRole("button",{name,exact:true});
  await button("Create").tap();
  await ready(p,"say");
  await p.waitForSelector("#grove");
  await observeBells(p);
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here")!);
  const state = async (issue=0): Promise<Forest> => (await p.request.get(url+"/api/forest",{params:{at,issue}})).json();
  const before = await state();
  const pose = (scale: number) => p.waitForFunction(expected =>
    Number(document.querySelector<HTMLElement>("#scene")!.style.getPropertyValue("--filament-scale") || 1) === expected, scale);
  async function review() {
    await speak(p,"start a fire","teach");
    const line = await speak(p,"light a fire","confirm");
    assert.match(line,/means build a fire pit\. Shall I remember it for the whole forest, without trying it here\?$/);
    assert.match(line,/^If we try it here, we’d lose the forest\. The dry brush would catch fire\./);
    assert.match(await p.innerText("#line > .warning"), /^If we try it here, we’d lose the forest/);
    assert.equal(await p.innerText("#job"),"Nothing saved yet.");
    assert.equal(await button("Yes").getAttribute("aria-describedby"), "line");
    await pose(.75);
    assert.equal(await p.locator(".memory-spark").count(),0);
    assert.deepEqual(await p.evaluate(()=>window.bells),[]);
    assert(await p.locator("#line").evaluate(el=>el.scrollTop===0 && el.scrollHeight<=el.clientHeight+1));
    assert.deepEqual(await state(),before);
  }
  await review();
  await capture(p,"lesson-"+(trial?"trial":"share"));
  if (!trial) {
    await overlongEdit(p);
    await speak(p,"Edit","teach");
    await pose(1);
    assert.equal(await p.inputValue("#text"),"build a fire pit");
    await speak(p,"build a fire pit","confirm");
    await pose(.75);
    await button("No thanks").tap();
    await ready(p,"say");
    await pose(1);
    assert.deepEqual(await state(),before);
    await review();
  }
  const confirmation = p.waitForResponse(url+"/api/confirm");
  if (trial) await speak(p,"Yes, try it","enter");
  else {
    await button("Yes").tap();
    await ready(p,"say");
  }
  await pose(1);
  const response = await confirmation;
  const sent: Record<string, unknown> = response.request().postDataJSON();
  assert.equal(sent.try_now,trial);
  assert(!("forest_loss" in sent));
  const {learned,issue}: Reply = await response.json();
  assert(learned);
  const after = await state(issue);
  assert(after.phrases.includes("start a fire"));
  if (trial) {
    assert.equal(after.receipt!.outcome,"lost");
    assert.match(await p.innerText("#line"),/dry brush went up.*Pine Hollow.*start a fire/);
  } else {
    assert.equal(issue,undefined);
    assert.deepEqual(after.clearings,before.clearings);
    assert.equal(after.last,null);
    assert.equal(after.over,null);
    assert.equal(await p.evaluate(()=>window.bells.splice(0).length),8); // Learning melody
    // The first direct Cast only reads the spell. Leaving that reading
    // restores the typed draft and never authorizes the next submission.
    for (const exit of ["Cancel", "Edit", "Escape"]) {
      await p.fill("#text","start a fire");
      await button("Cast").tap();
      await ready(p,"preview");
      assert.match(await p.innerText("#line > .warning"), /^We’d lose the forest here.*dry brush/);
      await pose(.75);
      assert.deepEqual(await state(),after);
      if (exit === "Escape") await p.keyboard.press("Escape");
      else await button(exit).tap();
      await ready(p,"say");
      assert.equal(await p.inputValue("#text"),"start a fire");
      assert.equal(await p.locator("#line .warning").count(),0);
      await pose(1);
    }
    assert.deepEqual(await p.evaluate(()=>window.bells),[]);
    await p.fill("#text","");
    await interruptedPreview(p);
    assert.deepEqual(await state(), after);
  }
  await p.close();
  console.log("Passed Pine Hollow",trial ? "Yes, try it" : "Edit, No thanks, Yes");
}

async function check(browser: Browser, url: string, width: number, height: number, painted: boolean, reduce: boolean, first: boolean) {
  const mobile = width < 500, errors: string[] = [], casts: Record<string, unknown>[] = [];
  const p = await browser.newPage({viewport:{width,height}, isMobile:mobile, hasTouch:mobile,
    reducedMotion:reduce ? "reduce" : "no-preference"});
  p.setDefaultTimeout(15000);
  p.on("pageerror", e => errors.push(e.message));
  if (!first) {
    for (const text of names) {
      const res = await p.request.post(url+"/api/enter", {data:{text,create:true}});
      assert((await res.json()).created);
    }
  }
  const time = Date.UTC(2026,0,1);
  await p.clock.install({time:new Date(time)});
  await p.goto(url);
  await ready(p,"enter");
  await speak(p,"Willow");
  await p.waitForSelector("#grove");
  if (!painted) await p.locator("#grove").evaluate(canvas=>canvas.dispatchEvent(new Event("webglcontextlost")));
  await p.waitForSelector(painted ? "#grove" : "#spirit");
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here")!);
  const state = async (issue=0): Promise<Forest> => (await p.request.get(url+"/api/forest",{params:{at,issue}})).json();
  const before = await state();
  await observeBells(p);
  // Hold the browser clock independently of the server and network.
  await p.clock.pauseAt(new Date(time+60000));
  const scale = () => p.evaluate(()=>{
    const roots = document.querySelector(".rhizines");
    if (roots) return new DOMMatrix(getComputedStyle(roots).transform).d;
    return Number(document.querySelector<HTMLElement>("#scene")!.style.getPropertyValue("--filament-scale") || 1);
  });
  const cancel = async () => {
    await p.getByRole("button",{name:"Cancel",exact:true}).click();
    await ready(p,"say");
    if (!reduce) {
      await p.clock.runFor(176);
      const halfway = await scale();
      assert(halfway > .95 && halfway < 1, "expected an eased release");
      await p.clock.runFor(208);
    }
    assert.equal(await scale(),1);
  };
  async function preview(words: string, risk: boolean, book=false) {
    const response = p.waitForResponse(url+(book ? "/api/preview" : "/api/say"));
    if (book) {
      await p.click("#folio");
      await p.getByRole("button",{name:"Spells",exact:true}).click();
      await p.locator("#paper .word").filter({hasText:words}).first().click();
      await ready(p,"preview");
    } else await speak(p,"what does "+words+" mean?","preview");
    const result: Reply = await (await response).json();
    assert.equal(result.forest_loss,risk);
    assert.equal(await p.locator("#line > .warning").count(),risk ? 1 : 0);
    if (risk) {
      assert.equal(await p.textContent("#line > .warning"),result.warning);
      assert.equal(await p.getAttribute("#send","aria-describedby"),"line");
      if (!painted) assert(await p.locator("#spirit .stardust").isHidden());
    }
    if (book) assert.equal(await p.evaluate(()=>document.activeElement!.id),"line");
    assert.equal(await p.locator("#line .sprig").count(),1);
    assert.equal(await p.locator(".memory-spark").count(),risk || reduce ? 0 : 13);
    assert.equal(await p.evaluate(()=>window.bells.splice(0).length),risk ? 0 : 4);
    assert.equal(await p.evaluate(()=>document.querySelector<HTMLElement>("#scene")!.dataset.mood || ""),"");
    assert.equal(await p.innerText("#send"),"Cast");
    if (risk) assert.match(await p.innerText("#line"),/low branches would catch fire/);
    if (words==="hungry glow") assert.match(result.reply,/out of logs/);
    return result;
  }
  await preview("silver drift",false);
  assert.equal(await scale(),1);
  if (first) {
    // Replace a pending reading directly through the book.
    await preview("emberveil",true,true);
    await p.clock.runFor(112);
    const mid = await scale();
    await p.evaluate(async ()=>(await import("/clearing.mjs")).useWatercolor(false));
    assert(Math.abs(await scale()-mid)<.00001);
    await p.clock.runFor(160);
    assert.equal(await scale(),.75);
    await p.evaluate(async ()=>(await import("/clearing.mjs")).useWatercolor(true));
    await preview("silver drift",false,true);
    await p.clock.runFor(384);
    assert.equal(await scale(),1);
  }
  await p.fill("#text","");
  await preview("hungry glow",false);
  assert.equal(await scale(),1);
  await p.fill("#text","");
  await preview("emberveil",true);
  // Inspect the whole reading before any click or keyboard scrolling.
  assert(await p.locator("#line").evaluate(el=>el.scrollTop===0 && el.scrollHeight<=el.clientHeight+1),
    "The warning, six steps and teaching place should fit at "+width);
  if (!reduce) {
    await p.clock.runFor(112);
    const halfway = await scale();
    assert(halfway > .85 && halfway < .94, "expected a partial tuck");
    await p.clock.runFor(112);
    assert((await scale()) > .75);
    await p.clock.runFor(32);
  }
  assert.equal(await scale(),.75);
  await p.clock.runFor(480);
  assert.equal(await scale(),.75);
  if (painted && reduce) {
    // Verify that the cue reaches the actual canvas, with all other motion off.
    const shot = () => p.locator("#grove").screenshot();
    const pose = (hesitating: boolean) => p.evaluate(async hesitating =>
      (await import("/clearing.mjs")).spiritCue({hesitating}), hesitating);
    const tucked = await shot();
    await pose(false);
    assert(!tucked.equals(await shot()));
    await pose(true);
    assert(tucked.equals(await shot()));
  }
  assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth &&
    document.querySelector("#send")!.getBoundingClientRect().bottom<=innerHeight+1));
  await capture(p,width+"-"+(painted?"pixi":"svg")+"-"+(reduce?"still":"motion"));
  await cancel();
  await preview("emberveil",true);
  if (!reduce) {
    // Changing the system preference mid-tuck must also cancel the next frame.
    await p.clock.runFor(112);
    await p.emulateMedia({reducedMotion:"reduce"});
    await p.waitForFunction(()=>Number(document.getElementById("scene")!.style.getPropertyValue("--filament-scale"))===.75);
  }
  await p.fill("#text","my own words");
  assert.equal(await scale(),1);
  assert.equal(await p.locator("#line .warning, #line .sprig").count(),0);
  assert.doesNotMatch(await p.innerText("#line"),/lose the forest/);
  if (!reduce) await p.emulateMedia({reducedMotion:"no-preference"});
  await p.clock.runFor(384);
  assert.equal(await scale(),1);
  assert.equal(await p.inputValue("#text"),"my own words");
  assert.deepEqual(await state(),before);

  if (first) {
    // A second visitor changes the supply while the first is reviewing.
    await preview("emberveil",true);
    await p.clock.runFor(256);
    const visitor = await browser.newPage();
    await visitor.goto(url);
    await ready(visitor,"enter");
    await speak(visitor,"Willow");
    await speak(visitor,"gather wood");
    await visitor.close();
    await p.clock.runFor(1600);
    await ready(p,"say");
    await p.clock.runFor(384);
    assert.equal(await scale(),1);
    assert.match(await p.innerText("#line"),/fire has changed/);
    assert.deepEqual(await p.evaluate(()=>window.bells.splice(0)),[185,185]); // Wood gathering
  }

  await p.click("#sound");
  const direct = p.waitForResponse(url+"/api/say");
  await speak(p,"emberveil","preview");
  const risk: Reply = await (await direct).json();
  assert(risk.forest_loss && risk.reading && !risk.issue);
  assert.equal(await p.textContent("#line > .warning"),risk.warning);
  await p.clock.runFor(112);
  const atCast = await scale();
  assert(reduce ? atCast === .75 : atCast > .75 && atCast < 1);
  p.on("request", r=>{ if (r.url()===url+"/api/say") casts.push(r.postDataJSON()); });
  const result = p.waitForResponse(url+"/api/say");
  if (mobile) await p.tap("#send");
  else {
    await p.keyboard.down("Enter");
    await p.keyboard.down("Enter"); // Held key
    await p.keyboard.up("Enter");
  }
  // No browser frames or timers advance between the input and the request.
  const {issue}: Reply = await (await result).json();
  assert(issue);
  assert.equal(casts.length,1);
  assert.equal(casts[0]!.reading,risk.reading);
  assert.deepEqual(casts[0]!.hearth,risk.hearth);
  assert(!("forest_loss" in casts[0]!));
  if (!reduce) await p.clock.runFor(384);
  assert.equal(await scale(),1);
  await p.clock.resume();
  await ready(p,"enter");
  const after = await state(issue);
  assert.equal(after.receipt!.outcome,"lost");
  assert.equal(after.clearings.find(c=>c.title==="Willow")!.logs,2);
  assert.equal(casts.length,1);
  assert.equal(await scale(),1);
  assert.deepEqual(errors,[]);
  await p.close();
  console.log("Passed",width,height,painted?"Pixi":"SVG",reduce?"reduced":"motion",mobile?"tap":"Enter");
}

const browser = await chromium.launch({args:["--enable-unsafe-swiftshader"]});
try {
  for (const trial of [false,true])
    await withForest({}, ({url})=>firstLesson(browser,url,trial));
  await withForest({setup}, async ({url})=>{
    let first = true;
    for (const [width,height] of [[1440,900],[390,844],[375,812],[375,667],[320,568]] as const) {
      for (const painted of [true,false]) for (const reduce of [false,true]) {
        await check(browser,url,width,height,painted,reduce,first);
        first = false;
      }
    }
  });
} finally { await browser.close(); }
