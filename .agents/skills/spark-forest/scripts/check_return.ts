// Exercise the working tree in a disposable forest. No URL or existing save is accepted.
import assert from "node:assert/strict";
import type { Browser, Page } from "playwright";
import { ready, submit, withForest } from "../../../../test/browser.ts";
import type { ForestHandle } from "../../../../test/browser.ts";
import type { Fire, Forest, Volume } from "../../../../web/src/contract.ts";

const findings: string[] = [];
function check(ok: boolean | undefined, message: string) {
  if (!ok) findings.push(message);
}

// Keep the setup off screen. Only the return scene inherits a local bookmark.
async function playScene(fern: Page, url: string, mode: string) {
  const guest = mode === "--play-guest";
  const storageState = guest ? undefined : await fern.context().storageState();
  const viewport = guest ? {width:375, height:812} : fern.viewportSize();
  const chromium = fern.context().browser()!.browserType();
  await fern.close();
  const visible = await chromium.launch({headless:false});
  try {
    const page = await visible.newPage({viewport, storageState: storageState!, hasTouch:true, reducedMotion:"reduce"});
    const closed = new Promise(resolve => page.once("close", resolve));
    await page.goto(url);
    if (guest) {
      await page.locator('#form[data-mode="enter"][aria-busy="false"]').waitFor();
      assert.equal(await page.inputValue("#query"), "");
    } else {
      await page.locator('#scene [data-heat="cold"][data-logs="3"]').waitFor({state:"attached"});
      assert(!await page.locator("#news button").isVisible(), "Expected a return after the notice");
    }
    console.log("Ready for play. The game clock is paused. Close the tab to discard this forest.");
    await closed;
  } finally {
    await visible.close();
  }
}

async function exercise(browser: Browser, url: string, advance: ForestHandle["advance"], selected: string | undefined, interactive: string | null | undefined) {
  const errors: (string | [number, string])[] = [];
  const button = (p: Page, name: string) => p.getByRole("button", {name, exact:true});
  async function say(p: Page, text: string) {
    await ready(p);
    await submit(p, text);
    await ready(p);
  }
  async function join(name: string, width=390, height=844) {
    const p = await browser.newPage({viewport:{width,height}, hasTouch:true, reducedMotion:"reduce"});
    p.setDefaultTimeout(12000);
    p.on("pageerror", e => errors.push(e.message));
    p.on("response", r => { if (r.status() >= 400) errors.push([r.status(),new URL(r.url()).pathname]); });
    await p.goto(url);
    await p.waitForSelector("#line:not(:empty)");
    await say(p, name);
    await button(p, "Create").click();
    await ready(p, "say");
    await say(p, "clear the brush, then build a fire pit, then gather wood");
    await p.locator('#scene [data-heat="blazing"][data-logs="3"]').waitFor({state:"attached"});
    return p;
  }
  // Read a fresh server snapshot, independent of the page's cached state.
  async function snapshot(p: Page): Promise<Forest> {
    const at = await p.evaluate(()=>sessionStorage.getItem("spark-here")!);
    const res = await p.request.get(url+"/api/forest", {params:{at}});
    assert(res.ok());
    return res.json();
  }
  async function saved(p: Page) {
    const {clearings, you, last} = await snapshot(p);
    const home = clearings.find(c => c.name===you)!;
    return {home, turn:last?.id};
  }
  async function returnTo(p: Page, stage: Fire) {
    await p.reload();
    await ready(p, "say");
    await p.locator('#scene[data-fire="'+stage+'"]').waitFor();
  }
  // Measure before Playwright scrolls a control into view. A clipped line
  // is a reason to inspect the screen, not evidence that someone missed it.
  async function firstView(p: Page, region: string, selector: string) {
    return p.locator(region).locator(selector).evaluateAll((items, region) => {
      const row = document.querySelector(region)!.getBoundingClientRect();
      return items.map(item => {
        const b = item.getBoundingClientRect();
        const w = Math.min(row.right, innerWidth, b.right) - Math.max(0, row.left, b.left);
        const h = Math.min(row.bottom, innerHeight, b.bottom) - Math.max(0, row.top, b.top);
        const fit = w <= 0 || h <= 0 ? "outside" : w < b.width || h < b.height ? "partial" : "full";
        return {text:item.textContent, fit};
      });
    }, region);
  }
  async function observe(p: Page, when: string) {
    const choices = await firstView(p, "#picks", "button:visible");
    console.log(when, p.viewportSize(), {line:(await p.innerText("#line")).trim(), choices});
    return choices.map(choice => choice.text);
  }
  async function teach(p: Page, definition: string) {
    await ready(p,"teach");
    await say(p, definition);
    await ready(p,"confirm");
    await say(p, "Yes, try it");
    await ready(p,"say");
    assert.equal((await snapshot(p)).last?.status, "merged");
  }

  async function dialogue() {
    const ash = await join("Ash");
    for (const [stage, age, words, cost] of [
      ["embers", 500, "add a log", 1], ["cold", 1200, "relight the fire", 0]
    ] as const) {
      advance(age);
      await returnTo(ash, stage);
      const before = await saved(ash);
      await ash.tap("#listen");
      await ready(ash, "say");
      assert.deepEqual(await observe(ash, stage), []);
      assert.match(await ash.innerText("#line"), stage === "cold" ? /cold/ : /red heart beating under the ash/);
      assert.deepEqual(await saved(ash), before, "Listening spent a turn");
      await ash.tap("#listen");
      await ready(ash, "say");
      await say(ash, words);
      const after = await saved(ash);
      assert.equal(after.turn, before.turn! + 1);
      assert.equal(after.home.fire, "blazing");
      assert.equal(after.home.logs, before.home.logs! - cost);
    }
    await ash.close();
  }

  async function borrow(p: Page, title: string, words: string) {
    const before = await saved(p);
    await p.tap("#where");
    await p.fill("#query", title);
    await p.tap("#find");
    await p.locator("#memoryWords").filter({hasText:words}).waitFor();
    await p.tap("#borrow");
    await ready(p, "preview");
    assert.equal(await p.inputValue("#text"), words);
    assert.deepEqual(await saved(p), before, "Looking up a witnessed use changed the clearing");
  }

  async function pattern() {
    const leaf = await join("Leaf");
    const example = "make a cozy bench";
    await say(leaf, example);
    await observe(leaf,"new pattern");
    await teach(leaf, "build a bench, lay a rug, then hang a lantern");
    await leaf.reload();
    await ready(leaf, "say");
    await observe(leaf, "pattern after reload");
    const lists = await snapshot(leaf);
    assert(lists.phrases.includes(example), "The original example is missing");
    await leaf.tap("#folio");
    await button(leaf,"Spells").click();
    await leaf.locator("#paper .word").filter({hasText:example}).first().click();
    await ready(leaf,"preview");
    assert.equal(await leaf.inputValue("#text"), example);
    await button(leaf,"Cancel").click();
    await leaf.fill("#text", "make a cozy hammock");
    assert(!await leaf.locator("#text").evaluate(el=>el.classList.contains("familiar")),
           "A possible variation appeared as a local memory before use");
    await leaf.press("#text","Enter");
    await ready(leaf);
    check((await saved(leaf)).home.things.includes("hammock"), "The typed variation did not work");
    assert((await snapshot(leaf)).phrases.includes("make a cozy hammock"));
    await leaf.close();
  }

  async function transfer() {
    // Start each use cold, stocked and without a lantern. The inherited step
    // restores the fire. The new step adds the lantern. Neither spends wood.
    const fern = await join("Fern");
    const parent = "wake the coals", child = "welcome home";
    await say(fern, "name this clearing Cinder Vale");
    await button(fern, "Rename").click();
    await ready(fern, "say");
    advance(1200);
    await returnTo(fern, "cold");
    await say(fern, parent);
    await teach(fern, "relight the fire");
    const first = await saved(fern);
    assert.equal(first.home.fire, "blazing");
    assert.equal(first.home.logs, 3);
    assert(!first.home.things.includes("lantern"));
    await fern.goto("about:blank");
    const moss = await join("Moss", 1280, 720);
    advance(1200);
    await returnTo(moss, "cold");
    const second = await saved(moss);
    assert(!(await snapshot(moss)).phrases.includes(parent));
    await borrow(moss,"Cinder Vale",parent);
    await say(moss, child+" means "+parent+", then hang a lantern");
    await ready(moss, "confirm");
    assert((await moss.innerText("#line")).includes(parent));
    assert.deepEqual(await saved(moss), second, "Starting a variation ran the borrowed phrase");
    await say(moss, "Yes, try it");
    await ready(moss, "say");
    const woven = await saved(moss);
    assert.equal(woven.home.fire, "blazing");
    assert(woven.home.things.includes("lantern"));
    assert.equal(woven.home.logs, second.home.logs);
    await moss.close();
    advance(1200);
    if (interactive === "--play-guest") return playScene(fern, url, interactive);
    await fern.goto(url);
    await fern.locator('#scene[data-fire="cold"]').waitFor();
    const before = await saved(fern);
    assert.equal(before.home.logs, first.home.logs);
    const news = await fern.locator("#news").isVisible() ? await fern.innerText("#news") : "";
    console.log("Teacher on return", news);
    check([parent,child,"Moss"].every(word => news.includes(word)), "The return notice did not name both expressions and the second clearing");
    const notice = fern.locator("#news button");
    assert(!(await snapshot(fern)).phrases.includes(child), "A notice became a local cast");
    await observe(fern, "first return");
    const phone = fern.viewportSize();
    await fern.setViewportSize({width:1280, height:720});
    await observe(fern, "same return at desktop width");
    await fern.setViewportSize(phone!);

    // A later visit has the same need, but the personal notice was already shown.
    // Keep the clock still and leave the new words unused.
    await returnTo(fern, "cold");
    check(!await notice.isVisible(), "The same notice offered its preview again after reload");
    const original = await observe(fern, "reload before asking");
    assert(!original.includes(child) && !original.includes(parent));
    assert(await fern.locator("#undo").isHidden(), "Reload cannot inherit a turn receipt");
    assert.deepEqual(await saved(fern), before, "Reading a notice or reloading changed the clearing");
    if (interactive) return playScene(fern, url, interactive);

    // A fresh visitor knows only the place name. No bookmark or previous visit.
    const guest = await browser.newPage({viewport:{width:375,height:812},hasTouch:true,reducedMotion:"reduce"});
    const posts: string[] = [];
    guest.setDefaultTimeout(12000);
    guest.on("pageerror", e=>errors.push(e.message));
    guest.on("request", r=>{ if (r.method()==="POST") posts.push(r.url()); });
    await guest.addInitScript(()=>{
      Object.defineProperty(window,"localStorage",{get(){ throw new DOMException("Storage unavailable","SecurityError"); }});
    });
    await guest.goto(url);
    await guest.tap("#where");
    await guest.fill("#query","Cinder Vale");
    await guest.tap("#find");
    await guest.locator("#memory").waitFor();
    assert.equal(await guest.innerText("#memoryWords"), "“wake the coals”");
    const witnessed = await guest.innerText("#memoryUse");
    assert.equal(witnessed, "Someone rekindled the fire.");
    assert(!(await guest.innerText("#mapNotes")).includes(child));
    assert(await guest.locator("#borrow").isHidden());
    console.log("Guest location", await guest.innerText("#result"));
    const notes = guest.locator("#mapNotes");
    for (const [width,height] of [[375,812],[320,568],[1280,720]] as const) {
      await guest.setViewportSize({width,height});
      await notes.evaluate(n => { n.scrollTop = 0; });
      const lines = await firstView(guest, "#mapNotes", "#memoryWords, #memoryUse");
      console.log("Guest before scrolling", guest.viewportSize(), lines);
      if (lines.at(-1)!.fit !== "full") {
        await notes.evaluate(n => { n.scrollTop = n.scrollHeight; });
        const [use] = await firstView(guest, "#mapNotes", "#memoryUse");
        console.log("Guest memory after scrolling", guest.viewportSize(), use!.fit);
        check(use!.fit === "full", "Guest cannot reveal the full memory at "+width+" × "+height);
      }
    }
    await guest.setViewportSize({width:375,height:812});
    await guest.fill("#query","Cinder");
    await guest.tap("#find");
    await guest.locator("#memory").waitFor({state:"hidden"});
    assert.deepEqual(posts,[]);
    await guest.close();
    assert.deepEqual(await saved(fern), before, "A visit changed the keeper's game");
    console.log("Guest saw a witnessed use. No storage or moves.");
    await fern.tap("#folio");
    await button(fern,"Spells").click();
    await fern.locator("#paper .word").filter({hasText:parent}).first().click();
    await ready(fern,"preview");
    assert.match(await fern.innerText("#line"), /relight the fire/);
    assert.doesNotMatch(await fern.innerText("#line"), /lantern/);
    await button(fern,"Cancel").click();
    await fern.tap("#listen");
    await ready(fern,"say");
    assert.deepEqual(await observe(fern,"cold after listening"), []);
    await borrow(fern,"Moss",child);
    assert.match(await fern.innerText("#line"), /lantern/);
    await button(fern,"Cast").waitFor();
    assert.deepEqual(await saved(fern), before, "Preview submitted a turn or changed the home");
    const [use] = await Promise.all([
      fern.waitForRequest(r => r.url()===url+"/api/say"),
      button(fern,"Cast").click()
    ]);
    const {text, source}: {text: string; source: string} = use.postDataJSON();
    assert.equal(text, child);
    assert.equal(source, "map");
    console.log("Scripted reuse via", source);
    await ready(fern);
    await fern.locator('#scene[data-fire="blazing"]').waitFor();
    const after = await saved(fern);
    assert.equal(after.turn, woven.turn!+1, "Expected a single new turn after the second lesson");
    assert.equal(after.home.fire, "blazing");
    assert.equal(after.home.logs, before.home.logs);
    assert(after.home.things.includes("lantern") && !before.home.things.includes("lantern"));
    console.log("Original restored the fire. Variation restored the fire and added a lantern. No wood spent.");

    // Compare the Chronicle's evidence with the two real turns and the displayed entry.
    const [response] = await Promise.all([
      fern.waitForResponse(r => r.url()===url+"/api/book"),
      fern.tap("#folio")
    ]);
    const {words, pages}: Volume = await response.json();
    assert(pages.some(page => page.words===parent && page.line===witnessed),
           "The guest map and the Chronicle disagree about the original effect");
    const memory = words.find(row => row.words===child)?.memory;
    check(memory?.places===2 && memory.moments.some(m=>m.issue===woven.turn && m.title==="Moss")
          && memory.moments.some(m=>m.issue===after.turn && m.title==="Cinder Vale"),
          "Chronicle could not trace the new expression to both turns");
    check(words.find(row => row.words===parent)?.memory?.woven.includes(child),
          "The original lesson did not lead back to the new expression");
    await fern.locator("#paper article").first().waitFor();
    await button(fern,"Spells").click();
    const entry = fern.locator("#paper article").filter({has:fern.locator(":scope > .word").filter({hasText:child})}).first();
    await entry.locator("summary").click();
    const articles = await fern.locator("#paper article").allInnerTexts();
    check(articles.some(text => [parent,child,"Moss","Cinder Vale"].every(word=>text.includes(word))),
          "The rendered Chronicle did not connect both places and expressions");
    assert.deepEqual(await saved(fern), after, "Reading changed the clearing or submitted a turn");
    await fern.close();
  }

  for (const scenario of [dialogue, pattern, transfer]) {
    if (selected && selected!==scenario.name) continue;
    const count = findings.length;
    await scenario();
    const n = findings.length-count;
    const label = interactive && scenario === transfer ? interactive+" setup only" : scenario.name;
    console.log(label, n, n===1 ? "finding" : "findings");
  }
  assert.deepEqual(errors, []);
}

async function run() {
  const args = process.argv.slice(2);
  const usage = "node .agents/skills/spark-forest/scripts/check_return.ts [dialogue|pattern|transfer] [--play-guest|--play-return]";
  const interactive = ["--play-guest","--play-return"].includes(args.at(-1)!) ? args.pop() : null;
  if (args.length===1 && args[0]==="--help") return console.log(usage);
  if (args.length>1 || (args.length && !["dialogue","pattern","transfer"].includes(args[0]!)) ||
      (interactive && args.length && args[0] !== "transfer")) {
    throw Error(usage);
  }
  const { chromium } = await import("playwright");
  await withForest({}, async ({url, advance}) => {
    const browser = await chromium.launch();
    try {
      await exercise(browser, url, advance, args[0], interactive);
      if (findings.length) {
        console.log("Review these observations", findings);
        process.exitCode = 1;
      }
    } finally {
      await browser.close();
    }
  });
}
await run().catch(e => { console.error("Incomplete return check", e); process.exitCode=2; });
