// Use a fresh disposable forest. The test creates places and teaches public phrases.
import assert from "node:assert/strict";
import { chromium, type APIRequestContext, type Browser, type Page, type Request } from "playwright";
import { ready, shots, speak, submit } from "./browser.ts";
import type { Forest, Mark, Reply } from "../web/src/contract.ts";
import type { Mode } from "../web/src/conversation.ts";

// The parts of a look at one clearing that these checks read.
type Look = { last: Forest["last"]; here: string[]; sign: unknown; neighbours: { sign: unknown }[] };
// Any answer to a move. Only entering a clearing names its mark.
type Answer = Reply & { mark?: Mark };

const [url, out] = process.argv.slice(2);
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(url!) && out, "Pass a disposable loopback URL and a new screenshot directory");
const capture = shots(out);

async function startupAndRecovery(browser: Browser) {
  const page = await browser.newPage({viewport:{width:390,height:384}, reducedMotion:"reduce"});
  page.setDefaultTimeout(12000);
  let release!: () => void, polls = 0;
  const waiting = new Promise<void>(resolve => { release = resolve; });
  await page.route("**/api/forest?*", async route => {
    if (++polls === 1) await waiting;
    if (polls === 2 || polls === 3) return route.fulfill({status:503, body:"{}"});
    await route.continue();
  });
  await page.goto(url!);
  await page.waitForSelector('#form[aria-busy="true"]');
  assert(await page.isDisabled("#text"));
  assert(await page.isDisabled("#send"));
  release();
  await page.fill("#text", "Mosslight");
  await page.waitForSelector("#connection:visible");
  assert(await page.isDisabled("#send"));
  await page.waitForSelector("#connection", {state:"hidden"});
  assert.equal(await page.inputValue("#text"), "Mosslight");
  assert(await page.isEnabled("#send"));
  const visibility = (hidden: boolean) => page.evaluate(value => {
    Object.defineProperty(document,"hidden",{configurable:true,value});
    document.dispatchEvent(new Event("visibilitychange"));
  }, hidden);
  await visibility(true);
  const paused = polls;
  await page.waitForTimeout(1700);
  assert.equal(polls, paused);
  await Promise.all([page.waitForRequest("**/api/forest?*"), visibility(false)]);
  await page.close();
}

async function visitor(browser: Browser) {
  const guest = await browser.newPage({viewport:{width:320,height:568},hasTouch:true,reducedMotion:"reduce"});
  guest.setDefaultTimeout(12000);
  await guest.goto(url!);
  await ready(guest,"enter");
  return guest;
}

// What a watching visitor was told and what their page showed, for a wait that
// times out: was the news never sent, sent late, or sent and not painted?
function onlooker(page: Page) {
  const started = Date.now(), heard: string[] = [];
  let asked = 0;
  page.on("request", r => { if (r.url().includes("/api/forest")) asked++; });
  page.on("response", async r => {
    if (!r.url().includes("/api/forest")) return;
    const at = Date.now() - started, took = Math.round(r.request().timing().responseEnd);
    const told = r.ok() ? await r.json().catch(() => null) as Forest | null : null;
    const home = told?.clearings.find(c => c.name === told.you);
    heard.push(`${at}ms +${took}ms ${r.status()} fire=${home?.fire ?? "none"} last=${told?.last?.id ?? "none"}`);
  });
  return async function seen<T>(wait: Promise<T>): Promise<T> {
    try { return await wait; }
    catch (error) {
      const shown = await page.evaluate(() => {
        const scene = document.querySelector<HTMLElement>("#scene [data-heat]");
        return {heat:scene?.dataset.heat, logs:scene?.dataset.logs, hidden:document.hidden,
          busy:document.getElementById("form")!.getAttribute("aria-busy"), reconnecting:!document.getElementById("connection")!.hidden};
      }).catch(() => "the page could not be read");
      throw new Error(`The watching visitor asked ${asked} times in ${Date.now() - started}ms and heard ${heard.length} answers.\n` +
        `Shown: ${JSON.stringify(shown)}\nHeard: ${heard.slice(-8).join(" | ")}`, {cause:error});
    }
  };
}

// A different browser knows the place name alone. The owner has just lit
// the fire, cleared brush and gathered logs together with one spell.
async function visitFern(browser: Browser) {
  const guest = await visitor(browser);
  const posts: string[] = [];
  guest.on("request", r => { if (r.method()==="POST") posts.push(new URL(r.url()).pathname); });
  const greeting = await speak(guest,"Fern");
  assert.match(greeting,/^Someone lit the fire here\. I remember the words they used\..*Flames leap above the logs\.$/);
  assert.equal(greeting.match(/remember the words/g)!.length,1);
  assert.doesNotMatch(greeting,/light a fire|stacked|cleared/i);
  assert.equal(await guest.inputValue("#text"),"");
  assert.equal(await guest.innerText("#send"),"Ask");
  assert.equal(await guest.locator("#picks button").count(),0);
  assert.deepEqual(posts,["/api/enter"]);
  await guest.waitForResponse("**/api/forest?*");
  assert.equal(await guest.innerText("#line"),greeting);
  assert(await guest.locator("#line").evaluate(el=>el.scrollHeight<=el.clientHeight+1));
  await capture(guest,"arrival");

  assert.equal(await speak(guest,"What words did they use?"),"Someone lit the fire here. They said “light a fire”.");
  assert.equal(await guest.inputValue("#text"),"");
  assert.equal(await guest.innerText("#send"),"Ask");
  await speak(guest,"What does that mean?","preview");
  assert.equal(await guest.inputValue("#text"),"light a fire");
  await guest.getByRole("button",{name:"Cancel",exact:true}).tap();
  await guest.fill("#text","leave the lantern");
  await guest.tap("#folio");
  await guest.locator("#paper .word").filter({hasText:"light a fire"}).tap();
  await ready(guest,"preview");
  await guest.getByRole("button",{name:"Cancel",exact:true}).tap();
  assert.equal(await guest.inputValue("#text"),"leave the lantern");
  assert.deepEqual(posts,["/api/enter","/api/say","/api/say","/api/book","/api/preview"]);
  await guest.waitForResponse("**/api/forest?*");
  assert.equal(await guest.innerText("#line"),"I’ll be here.");

  await speak(guest,"pine rest means build a bench","confirm");
  await guest.reload();
  await ready(guest,"teach");
  assert.match(await guest.innerText("#line"),/You were teaching me “pine rest”/);
  assert.doesNotMatch(await guest.innerText("#line"),/remember the words/);
  assert.equal(await guest.inputValue("#text"),"build a bench");
  await guest.close();
}

// Undo can uncover an older spell without changing the latest turn number.
async function arrivalAcrossUndo(browser: Browser) {
  const owner = await visitor(browser);
  await speak(owner,"Golden Hollow","create");
  await owner.tap("#send");
  await ready(owner,"say");
  for (const lesson of ["golden hour means build a bench", "mist garden means bring in the mist"]) {
    await speak(owner,lesson,"confirm");
    await speak(owner,"Yes, try it");
  }
  const answered = await visitor(browser), waiting = await visitor(browser);
  for (const page of [answered,waiting]) {
    assert.match(await speak(page,"Golden Hollow"), /brought in this mist/);
    await page.waitForSelector("#weather.misty");
  }
  const question = "What words did they use?";
  assert.match(await speak(answered,question), /They said “mist garden”/);
  const hold = Promise.withResolvers<void>();
  await waiting.route("**/api/say", async route => {
    await hold.promise;
    await route.continue();
  }, {times:1});
  const asked = waiting.waitForRequest("**/api/say");
  try {
    await submit(waiting,question);
    assert.ok((await asked).postDataJSON().arrival);
    await owner.tap("#undo");
    await ready(owner,"say");
    await answered.waitForSelector("#weather:not(.misty)");
  } finally { hold.resolve(); }
  await ready(waiting,"say");
  assert.match(await waiting.innerText("#line"), /can’t tell which words/);
  assert.doesNotMatch(await answered.innerText("#line"), /this mist|mist garden|golden hour/);
  assert.match(await speak(answered,"What does that mean?"), /Which words do you mean/);
  assert.match(await speak(answered,question), /built this bench.*“golden hour”/);
  for (const page of [owner,answered,waiting]) await page.close();
}

async function journey(browser: Browser) {
  const errors: (string | number)[] = [], posts: string[] = [];
  async function player(name: string, width: number, height: number) {
    const context = await browser.newContext({viewport:{width,height}, hasTouch:true, reducedMotion:"reduce"});
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    page.on("console", m => { if (m.type()==="error") errors.push(m.text()); });
    page.on("pageerror", e => errors.push(e.message));
    page.on("requestfailed", r => errors.push(r.failure()!.errorText));
    page.on("response", r => { if (r.status()>=400) errors.push(r.status()); });
    page.on("request", r => { if (r.method()==="POST") posts.push(new URL(r.url()).pathname); });
    await page.goto(url!);
    await page.waitForSelector("#line:not(:empty)");
    assert.match(await page.innerText("#line"), /lichen spirit/);
    assert.doesNotMatch(await page.innerText("body"),/spell|magic|burn down/i);
    await page.fill("#text",name);
    await page.tap("#send");
    await page.getByRole("button",{name:"Create",exact:true}).tap();
    await page.waitForSelector("#line:has-text('What shall we do')");
    assert.equal(await page.innerText("#placard span"), name);
    assert.equal(await page.evaluate(() => localStorage.getItem("spark-forest")), null);
    return page;
  }
  const p = await player("Fern",390,844);
  const tap = (label: string) => p.getByRole("button",{name:label,exact:true}).tap();
  const shot = async (name: string) => {
    assert(await p.evaluate(()=> document.body.scrollWidth<=innerWidth &&
      document.querySelector("#send")!.getBoundingClientRect().bottom<=innerHeight+1));
    await capture(p,name);
  };
  assert.equal(await p.locator("#picks button").count(),0);
  assert.doesNotMatch(await p.innerText("#line"),/remember the words/);
  const composition = "One spell can hold several steps.";
  await shot("opening");
  const ideas = p.getByRole("button",{name:"Ideas",exact:true});
  assert.equal(await ideas.getAttribute("aria-expanded"),"false");
  const beforeIdeas = posts.length;
  await p.fill("#text","wear copper");
  await ideas.tap();
  await tap("bring in the mist");
  await p.press("#text","Escape");
  assert.equal(await p.inputValue("#text"),"wear copper, then bring in the mist");
  assert(await p.locator("#ideas").isHidden());
  assert.equal(posts.length,beforeIdeas);
  for (const question of ["What can we do?", "Any ideas?", "Ideas", "How do I make a spell?"]) {
    assert.match(await speak(p,question),/Ideas/);
    assert(await ideas.isVisible());
  }
  await tap("Ask the lichen spirit what it sees");
  await ready(p, "say");
  assert.equal(await p.locator("#picks button").count(), 0);
  assert.doesNotMatch(await p.innerText("#line"), /light a fire/i);
  await submit(p, "light a fire");
  await p.waitForSelector("#send:has-text('Review')");
  const question = await p.innerText("#line");
  assert.match(question,/“light a fire”/);
  assert.deepEqual(await p.locator("#picks button").allTextContents(),["Ideas","Cancel"]);
  assert(await p.locator("#ideas").isHidden());
  const beforeHint = posts.length;
  await ideas.tap();
  assert.equal(await ideas.getAttribute("aria-expanded"),"true");
  assert.equal(await p.innerText("#hint"),composition);
  assert.equal(await p.innerText("#line"),question);
  const steps = await p.locator("#steps button").allTextContents();
  for (const label of ["build a fire pit","clear the brush"]) assert(steps.includes(label));
  assert.equal(await p.inputValue("#text"),"");
  await shot("first-hint");
  await p.locator("#steps button").first().press("Escape");
  assert.equal(await ideas.getAttribute("aria-expanded"),"false");
  assert(await ideas.evaluate(el=>el===document.activeElement));
  assert.equal(posts.length,beforeHint);
  const draft = "clear the brush, then sing starlight";
  await submit(p, draft);
  await p.waitForSelector("#line:has-text('follow')");
  assert.equal(await p.inputValue("#text"),draft);
  assert(await p.locator("#text").evaluate(field=>field.scrollHeight<=field.clientHeight+1));
  await shot("repair");
  const meaning = "clear the brush, then build a fire pit";
  await p.fill("#text","");
  await ideas.press("Enter");
  await tap("clear the brush");
  await tap("build a fire pit");
  await ideas.tap();
  assert(await p.locator("#ideas").isHidden());
  assert.equal(await p.inputValue("#text"),meaning);
  await p.tap("#send");
  await p.waitForSelector('#form[data-mode="confirm"]');
  await submit(p, "edit");
  assert.equal(await p.inputValue("#text"),meaning);
  await p.setViewportSize({width:390,height:384});
  const box = await p.locator("#text").boundingBox();
  assert(box!.width > 200, "The keyboard-sized window squeezed the message field");
  // Taps supply “then” automatically. A player typing a list can leave it out.
  await submit(p, "clear the brush, build a fire pit, gather wood");
  await p.waitForSelector('#form[data-mode="confirm"]');
  assert.equal(await p.locator("#scene [data-logs]").getAttribute("data-logs"),"0");
  await shot("short-review");
  assert.equal(await p.evaluate(()=>document.activeElement!.id), "text");
  assert.deepEqual(await p.locator("#picks button").allTextContents(),["Yes","No thanks"]);
  assert(await p.locator("#text").isEditable());
  await p.setViewportSize({width:844,height:390});
  await shot("review");
  await p.fill("#text","Yes, try it");
  await p.keyboard.down("Enter");
  await p.waitForSelector('#scene [data-heat="blazing"][data-logs="3"]');
  await p.keyboard.down("Enter");
  await p.keyboard.up("Enter");
  assert.equal(posts.filter(path=>path==="/api/confirm").length,1);
  assert.match(await p.innerText("#job"),/3 logs/);
  await p.setViewportSize({width:1024,height:600});
  await p.locator("#undo").waitFor();
  await shot("learned");
  await visitFern(browser);
  await p.reload();
  await p.waitForSelector("#line:has-text('Welcome back')");
  assert.match(await p.innerText("#line"),/The fire’s warm\. Come sit with me\. Someone lit the fire here\./);
  await shot("return");
  assert(await p.locator("#undo").isHidden());
  await submit(p, "add a log");
  await p.waitForSelector('#scene [data-logs="2"]');
  assert.match(await p.innerText("#job"),/2 logs/);
  await tap("Undo");
  await p.waitForSelector('#scene [data-logs="3"]');
  const peer = await player("Moss",390,844);
  // A newcomer can discover a distant spell without being handed the whole vocabulary.
  assert.equal(await peer.locator("#picks button").count(),0);
  const borrow = async () => {
    await peer.tap("#folio");
    await peer.getByRole("heading",{name:"Moss",exact:true}).waitFor();
    assert.equal(await peer.locator("#paper .margin").count(),0);
    await peer.getByRole("button",{name:"Spells",exact:true}).tap();
    assert.doesNotMatch(await peer.innerText("#paper"), /light a fire/i);
    await peer.tap("#shut");
    await peer.tap("#where");
    await peer.fill("#query","Fern");
    await peer.press("#query","Enter");
    await peer.waitForSelector("#memoryWords:has-text('light a fire')");
    await peer.tap("#borrow");
  };
  await borrow();
  await peer.waitForSelector("#send:has-text('Cast')");
  assert.equal(await peer.locator('#scene [data-heat="blazing"]').count(),0);
  await capture(peer,"preview");
  await peer.tap("#send");
  await peer.waitForSelector('#scene [data-heat="blazing"][data-logs="3"]');
  await peer.locator("#undo").waitFor();
  assert.equal(await peer.innerText("#line strong"),"“light a fire”");
  assert.match(await peer.innerText("#line"),/cleared the brush.*lit a fire.*stacked firewood/);
  await capture(peer,"undo");
  await peer.tap("#folio");
  assert.equal(await peer.innerText("#paper .margin"),"Taught at Fern");
  assert.equal(await peer.innerText("#paper article p"),"Someone cleared the brush, lit a fire, and stacked firewood.");
  assert.equal(await peer.locator("#paper .seal, #paper a").count(),0);
  await capture(peer,"chronicle");
  await peer.tap("#shut");
  const watching = await visitor(browser);
  const watched = onlooker(watching);
  assert.match(await speak(watching,"Moss"),/Someone lit the fire here\. I remember the words/);
  await peer.getByRole("button",{name:"Undo",exact:true}).tap();
  await peer.waitForSelector('#scene [data-heat=""][data-logs="0"]');
  await peer.waitForSelector('#form[data-mode="say"][aria-busy="false"]');
  assert(await peer.locator("#undo").isHidden());
  assert.match(await peer.innerText("#line"),/still remember the words/);
  await watched(watching.waitForSelector('#scene [data-heat=""][data-logs="0"]'));
  assert.doesNotMatch(await watching.innerText("#line"),/remember the words/);
  await watching.close();
  await borrow();
  await peer.waitForSelector("#send:has-text('Cast')");
  await submit(peer, "Daybreak means light a fire, then hang a lantern");
  await peer.waitForSelector('#form[data-mode="confirm"]');
  assert.match(await peer.innerText("#line"),/follows changes to “light a fire”/);
  await submit(peer, "no");
  await peer.waitForSelector('#form[data-mode="say"]');
  assert.deepEqual<(string | number)[]>(errors,[]);

  // Looking up words from a half-written request should leave the request intact.
  const unfinished="when the last light";
  await p.fill("#text",unfinished);
  await p.tap("#folio");
  await tap("Spells");
  const witness=p.locator("#paper article > .witness").first();
  await witness.waitFor();
  assert.match(await witness.innerText(), /Fern.*cleared the brush.*lit a fire/s);
  assert.doesNotMatch(await witness.innerText(), /#\d+|recorded use/i);
  await shot("witness");
  await p.locator("#paper .word").filter({hasText:"light a fire"}).first().tap();
  await p.waitForSelector("#send:has-text('Cast')");
  assert.equal(await p.evaluate(()=>document.activeElement!.id),"line");
  await p.keyboard.press("Tab");
  assert.equal(await p.evaluate(()=>document.activeElement!.textContent),"Cancel");
  await p.keyboard.press("Escape");
  assert.equal(await p.evaluate(()=>document.activeElement!.id),"text");
  assert.equal(await p.inputValue("#text"),unfinished);

  // Editing closes the preview. Even an empty edit still has a draft behind it.
  await p.tap("#folio");
  await p.locator("#paper .word").filter({hasText:"light a fire"}).first().tap();
  await ready(p,"preview");
  await p.fill("#text","light a fire, then ");
  await p.fill("#text","");
  await p.tap("#where");
  await p.fill("#query","Moss");
  await p.tap("#find");
  await p.waitForSelector(".glade.selected");
  assert(await p.locator("#visit").isHidden());
  await p.tap("#where");
  await tap("Back to draft");
  assert.equal(await p.inputValue("#text"),unfinished);
  assert.equal(await p.evaluate(()=>document.activeElement!.id),"text");

  // Separate tabs at a shared clearing keep their own reviews.
  const idle = (page: Page) => page.locator('#form[aria-busy="false"]').waitFor();
  const lichen = async (color: string) => {
    await p.locator('#scene[data-lichen="'+color+'"]').waitFor();
    await idle(p);
  };
  const tab=await p.context().newPage();
  tab.setDefaultTimeout(12000);
  tab.on("pageerror", e=>errors.push(e.message));
  await tab.goto(url!);
  await tab.waitForSelector("#line:has-text('Welcome back')");
  await submit(p, "blue dawn");
  await p.waitForSelector("#send:has-text('Review')");
  await p.fill("#text","build a bench");
  await ideas.tap();
  assert.equal(await p.innerText("#hint"),composition);
  assert.match(await p.innerText("#line"),/blue dawn/);
  assert.equal(await p.inputValue("#text"),"build a bench");
  await submit(p, "build a bench");
  await p.waitForSelector("#line:has-text('build a bench')");
  await submit(tab, "meadow song");
  await tab.waitForSelector("#send:has-text('Review')");
  await submit(tab, "wear silver");
  await tab.waitForSelector("#line:has-text('wear silver')");
  const at=await p.evaluate(()=>sessionStorage.getItem("spark-here"));
  const read=async(): Promise<Forest>=> (await p.request.get(url+"/api/forest?at="+at)).json();
  const before=await read();
  assert(!before.phrases.includes("meadow song"));
  await tab.reload();
  await tab.waitForSelector('#form[data-mode="teach"]');
  assert.equal(await tab.inputValue("#text"),"wear silver");
  assert.match(await p.innerText("#line"),/blue dawn/);
  await submit(p, "no");
  await idle(p);
  assert.equal((await read()).last!.id,before.last!.id);
  await tab.press("#text","Enter");
  await tab.waitForSelector('#form[data-mode="confirm"]');
  await submit(tab, "yes, try it");
  await lichen("silver");
  await tab.locator("#undo").waitFor();
  assert(await p.locator("#undo").isHidden());
  assert(!(await read()).phrases.includes("blue dawn"));
  assert((await read()).phrases.includes("meadow song"));
  await tab.close();

  const third=await player("Rowan",390,844);
  await third.locator('#scene [data-place="meadow"]').waitFor({state:"attached"});
  // Hold an old poll until a newer action has landed. In particular, a
  // "building" reply must schedule a follow-up while the old poll is held.
  const held = Promise.withResolvers<Request>(), releasePoll = Promise.withResolvers<void>();
  await p.route("**/api/forest?*", async route => {
    const response = await route.fetch();
    held.resolve(route.request());
    await releasePoll.promise;
    await route.fulfill({response});
  }, {times:1});
  const oldPoll = await held.promise;
  await submit(p, "wear green");
  await lichen("");
  releasePoll.resolve();
  await (await oldPoll.response())!.finished();
  assert.equal(await p.locator("#scene").getAttribute("data-lichen"),"");
  await submit(p, "meadow song");
  await lichen("silver");

  // Inject a gateway response for one turn, then retry through the same controls.
  assert.deepEqual<(string | number)[]>(errors,[]);
  await p.route("**/api/say",route=>route.fulfill({status:502,contentType:"text/plain",body:"Bad Gateway"}),{times:1});
  await submit(p, "wear copper");
  await p.waitForSelector("#line:has-text('lost the reply')");
  assert.equal(await p.inputValue("#text"),"wear copper");
  await lichen("silver");
  assert(errors.includes(502));
  assert(errors.every(e=>e===502 || String(e).includes("502")),JSON.stringify(errors));
  errors.length=0;
  await p.tap("#send");
  await lichen("copper");

  // Naming and map discovery use the same preview as the book, without
  // putting the visitor's unfinished request or the other clearing at risk.
  await submit(p, "name this clearing Silver Fold");
  await p.waitForSelector('#form[data-mode="place"]');
  assert.equal(await p.inputValue("#text"),"Silver Fold");
  await p.tap("#send");
  await p.waitForSelector("#placard:has-text('Silver Fold')");
  await submit(p, "meadow song");
  await lichen("silver");
  await shot("silver-fold");
  const original = (await read()).last!.id;
  assert.equal(await p.locator("#picks button").count(),0);
  await p.tap("#folio");
  await tap("Spells");
  await p.locator("#paper").filter({hasText:"Let’s call that"}).waitFor();
  await p.tap("#shut");
  await submit(p, "Call that turning leaves");
  await p.waitForSelector('#form[data-mode="confirm"]');
  assert.match(await p.innerText("#line"), /turning leaves/);
  assert(!(await read()).phrases.includes("turning leaves"));
  await submit(p, "yes");
  await idle(p);
  assert.equal((await read()).last!.id, original);
  assert((await read()).phrases.includes("turning leaves"));
  await third.fill("#text", unfinished);
  await third.tap("#where");
  await third.fill("#query","Silver Fold");
  await third.press("#query","Enter");
  // The burning fire still takes priority here. Undo at Moss left its words intact.
  await third.waitForSelector("#memoryWords:has-text('light a fire')");
  assert.match(await third.innerText("#memoryUse"), /Someone lit a fire\./);
  assert.equal(await third.evaluate(()=>localStorage.getItem("spark-map")),null);
  assert(await third.locator("#borrow").isHidden());
  await third.tap("#where");
  assert.equal(await third.inputValue("#text"),unfinished);
  await third.fill("#text","");
  await third.tap("#where");
  await third.setViewportSize({width:320,height:568});
  await capture(third,"shared-map");
  // A bounding box can be on screen but clipped by the notes, under Enter.
  // Check the first view before Playwright scrolls a requested button into view.
  for (const control of ["#memoryUse", "#visit", "#borrow", "#query"]) {
    assert(await third.locator(control).evaluate(el => {
      const box = el.getBoundingClientRect();
      const clip = el.closest("#mapNotes")?.getBoundingClientRect();
      return box.top >= (clip?.top ?? 0) && box.bottom <= (clip?.bottom ?? innerHeight) + 1 &&
        box.left >= 0 && box.right <= innerWidth + 1 &&
        el.contains(document.elementFromPoint(box.left + box.width/2, box.top + box.height/2));
    }), control);
  }
  await third.tap("#borrow");
  await third.setViewportSize({width:390,height:844});
  await third.waitForSelector('#form[data-mode="preview"]');
  assert.equal(await third.evaluate(()=>document.activeElement!.id),"line");
  assert.equal(await third.inputValue("#text"),"light a fire");
  await third.getByRole("button",{name:"Cancel",exact:true}).tap();
  assert.equal(await third.inputValue("#text"),"");

  // Hold a real observation until the player has already changed the subject.
  let release!: () => void;
  const hold = new Promise<void>(resolve => { release = resolve; });
  await third.route("**/api/listen", async route => {
    const response = await route.fetch();
    await hold;
    await route.fulfill({response});
  }, {times:1});
  const response = third.waitForResponse(url+"/api/listen");
  await third.tap("#listen");
  await third.waitForSelector('#form[aria-busy="true"]');
  await third.fill("#text",unfinished);
  release();
  await (await response).finished();
  await idle(third);
  assert.equal(await third.inputValue("#text"),unfinished);
  assert.equal(await third.locator("#form").getAttribute("data-mode"),"say");
  // A new full name replaces the last result. Only the current clearing survives reload.
  await third.tap("#where");
  await third.fill("#query","Moss");
  await third.press("#query","Enter");
  await third.waitForSelector("#result strong:has-text('Moss')");
  const places = () => third.locator("#glades .glade text").allTextContents();
  assert.deepEqual((await places()).sort(),["Moss","Rowan"]);
  await third.reload();
  await third.waitForSelector("#placard:has-text('Rowan')");
  await third.tap("#where");
  assert.deepEqual(await places(),["Rowan"]);
  assert.deepEqual(errors,[]);
  console.log(browser.version(),posts);
}

async function similarNames(browser: Browser) {
  const page = await browser.newPage({viewport:{width:390,height:844}, reducedMotion:"reduce"});
  page.setDefaultTimeout(12000);
  const create = async (text: string): Promise<{mark: string}> => (await page.request.post(url+"/api/enter", {data:{text,create:true}})).json();
  const singular = await create("Mosswood"), plural = await create("Mosswoods");
  assert.notEqual(singular.mark,plural.mark);
  await page.addInitScript(mark => localStorage.setItem("spark-map", JSON.stringify([mark])),plural.mark);
  const places = () => page.locator("#glades .glade text").allTextContents();
  const find = async (name: string) => {
    await page.fill("#query",name);
    await page.press("#query","Enter");
  };
  await page.goto(url!);
  await page.waitForSelector("#line:not(:empty)");
  await page.click("#where");
  assert.deepEqual(await places(),[]);
  await find("mosswood");
  await page.getByRole("button",{name:"Enter Mosswood",exact:true}).waitFor();
  assert.deepEqual(await places(),["Mosswood"]);
  await page.fill("#query","Mosswoods");
  assert.deepEqual(await places(),[]);
  assert(await page.locator("#visit").isHidden());
  await page.route("**/api/forest?*find=Mosswoods",route=>route.fulfill({status:503,body:""}),{times:1});
  await page.press("#query","Enter");
  await page.waitForSelector("#result:has-text('reach the forest')");
  assert.deepEqual(await places(),[]);
  assert(await page.locator("#visit").isHidden());
  await page.press("#query","Enter");
  await page.getByRole("button",{name:"Enter Mosswoods",exact:true}).click();
  await page.waitForSelector("#placard:has-text('Mosswoods')");
  assert.equal(await page.evaluate(()=>sessionStorage.getItem("spark-here")),plural.mark);
  await page.click("#where");
  await find("Mosswood");
  await page.getByRole("button",{name:"Enter Mosswood",exact:true}).waitFor();
  await page.click("#where");
  const poll = await page.waitForRequest(r=>r.url().startsWith(url+"/api/forest?"));
  const params = new URL(poll.url()).searchParams;
  assert.equal(params.get("at"),plural.mark);
  assert(!params.has("known") && !params.has("focus"));
  await page.click("#where");
  await page.getByRole("button",{name:"Enter Mosswood",exact:true}).click();
  await page.waitForSelector("#placard span:text-is('Mosswood')");
  await page.click("#where");
  assert.deepEqual(await places(),["Mosswood"]);
  assert(await page.locator("#visit").isHidden());
  await page.click("#where");
  await page.click("#folio");
  await page.locator("#paper summary").filter({hasText:"Tend this clearing"}).click();
  await page.getByRole("button",{name:"Point to a clearing"}).click();
  assert.equal(await page.inputValue("#text"),"leave a sign pointing to ");
  await page.keyboard.insertText("Mosswoods");
  await page.press("#text","Enter");
  const pointer=page.getByRole("button",{name:"Sign → Mosswoods",exact:true});
  await pointer.waitFor();
  await page.reload();
  await pointer.click();
  await page.getByRole("button",{name:"Enter Mosswoods",exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>sessionStorage.getItem("spark-here")),singular.mark);
  await page.getByRole("button",{name:"Enter Mosswoods",exact:true}).click();
  await page.waitForSelector("#placard span:text-is('Mosswoods')");
  await page.click("#where");
  await find("Mosswood");
  await page.locator("#mapSign button").waitFor();
  await capture(page,"sign");
  await page.locator("#mapSign button").click();
  await page.waitForSelector("#result strong:text-is('Mosswoods')");
  assert(await page.locator("#mapSign").isHidden());
  await page.click("#where");
  await page.click("#folio");
  await page.locator("#paper summary").filter({hasText:"Tend this clearing"}).click();
  await page.getByRole("button",{name:"Write a sign"}).click();
  assert.equal(await page.inputValue("#text"),"leave a sign saying ");
  await page.keyboard.insertText("Bring wood, hang a lantern!");
  await page.press("#text","Enter");
  await page.waitForSelector('#scene[aria-label*="Someone left a sign"]');
  assert(await page.locator("#board").isHidden());
  assert.doesNotMatch(await page.innerText("#picks"),/Read sign/);
  assert.doesNotMatch(await page.innerText("#line"),/Bring wood/);
  await page.click("#where");
  await find("Mosswoods");
  await page.waitForSelector("#mapSign:has-text('Bring wood, hang a lantern!')");
  assert.equal(await page.locator("#mapSign button").count(),0);
  await page.click("#where");
  const seen: Look=await (await page.request.get(url+"/api/look?at="+plural.mark+"&find=Mosswood")).json();
  assert.deepEqual(seen.sign,{text:"Bring wood, hang a lantern!"});
  assert(!seen.here.includes("lantern"));
  assert.deepEqual(seen.neighbours[0]!.sign,{to:"Mosswoods"});
  await page.click("#folio");
  await page.waitForSelector("#paper article:has-text('the sign')");
  assert.doesNotMatch(await page.innerText("#paper"),/Bring wood, hang a lantern!/);
  await page.close();
}

async function interruptedTurns(browser: Browser) {
  const context = await browser.newContext({viewport:{width:390,height:844}, reducedMotion:"reduce"});
  context.setDefaultTimeout(12000);
  const page = await context.newPage();
  const undo = page.getByRole("button", {name:"Undo",exact:true});
  await page.goto(url!);
  await page.waitForSelector("#line:not(:empty)");
  // Looking up an unknown name never creates it. Lose only the response
  // to a deliberate creation and enter the very same place on retry.
  await submit(page, "Fir");
  await page.waitForSelector('#form[data-mode="create"]');
  assert.match(await page.innerText("#line"),/Anyone who finds it/);
  const lookup = async (): Promise<Forest> => (await context.request.get(url+"/api/forest?find=Fir")).json();
  assert.equal((await lookup()).match,null);
  let mark: string | undefined;
  await page.route("**/api/enter", async route => {
    const response = await route.fetch();
    const result: {mark: string} = await response.json();
    mark = result.mark;
    assert(!("key" in result));
    await route.abort("connectionreset");
  }, {times:1});
  await page.click("#send");
  await page.waitForSelector("#line:has-text('lost the reply')");
  assert(mark);
  await page.reload();
  await page.waitForSelector("#line:not(:empty)");
  const retried = page.waitForResponse(url+"/api/enter");
  await submit(page, "fir");
  assert.equal((await (await retried).json()).mark, mark);
  await page.waitForSelector("#line:has-text('What shall we do')");
  await submit(page, "build a bench");
  await undo.waitFor();

  await submit(page, "build a bench");
  await page.waitForSelector('#form[aria-busy="false"]');
  assert(await undo.isVisible(), "Doing nothing displaced Undo");

  // A second tab lands a change while the first tab's undo is in flight.
  const second = await browser.newPage({viewport:{width:1100,height:800}, reducedMotion:"reduce"});
  second.setDefaultTimeout(12000);
  await second.addInitScript(() => {
    for (const key of ["sessionStorage","localStorage"]) {
      Object.defineProperty(window,key,{get(){throw Error("storage disabled");}});
    }
  });
  await second.goto(url!);
  await second.click("#where");
  await second.fill("#query","Fir");
  await second.press("#query","Enter");
  await second.getByRole("button",{name:"Enter Fir"}).click();
  await second.waitForSelector('#scene[aria-label*="bench"]');
  const ownUndo = second.locator("#undo");
  assert(await ownUndo.isHidden());
  const held = Promise.withResolvers<number>(), release = Promise.withResolvers<void>();
  await page.route("**/api/undo", async route => {
    held.resolve(route.request().postDataJSON().issue);
    await release.promise;
    await route.continue();
  }, {times:1});
  const answer = page.waitForResponse(url+"/api/undo");
  await page.fill("#text", "my unfinished thought");
  await undo.click();
  assert(Number.isInteger(await held.promise));
  await submit(second, "hang a lantern");
  await second.waitForSelector('#scene[aria-label*="lantern"]');
  release.resolve();
  assert.equal((await (await answer).json()).stale, true);
  await page.waitForSelector('#scene[aria-label*="lantern"]');
  assert.equal(await page.inputValue("#text"), "my unfinished thought");
  assert(await undo.isHidden());
  const latest = async (): Promise<Forest["last"]> => (await (await page.request.get(url+"/api/forest?at="+mark)).json()).last;
  const previous = await latest();
  assert((await (await context.request.post(url+"/api/undo",{data:{at:mark, issue:previous!.id}})).json()).stale);
  assert.deepEqual(await latest(), previous);
  await ownUndo.click();
  await page.waitForSelector('#scene[aria-label*="bench"]:not([aria-label*="lantern"])');
  await second.waitForSelector('#scene[aria-label*="bench"]:not([aria-label*="lantern"])');

  // A delayed receipt must never give this tab Undo for someone else's change.
  const wood = Promise.withResolvers<number>(), deliver = Promise.withResolvers<void>();
  await page.route("**/api/say", async route => {
    const response = await route.fetch();
    wood.resolve((await response.json()).issue);
    await deliver.promise;
    await route.fulfill({response});
  }, {times:1});
  await submit(page, "gather wood");
  const first = await wood.promise;
  await second.waitForSelector('#scene [data-logs="3"]');
  await submit(second, "hang a lantern");
  await second.waitForSelector('#scene[aria-label*="lantern"]');
  deliver.resolve();
  await page.waitForSelector("#line:has-text('stacked firewood')");
  const undos: number[] = [];
  page.on("request", r => { if (r.url() === url+"/api/undo") undos.push(r.postDataJSON().issue); });
  const lantern = await latest();
  assert(lantern!.id > first);
  assert(await undo.isHidden());
  await submit(page,"not like that");
  await page.waitForSelector('#form[data-mode="teach"]');
  assert.deepEqual(await latest(),lantern);
  await page.getByRole("button",{name:"Cancel",exact:true}).click();
  await submit(second, "wear copper");
  await page.waitForSelector('#scene[data-lichen="copper"]');
  assert(await undo.isHidden());
  await second.fill("#text","an unfinished idea");
  await ownUndo.click();
  await page.waitForSelector('#scene[data-lichen=""][aria-label*="lantern"]');
  assert.equal(await second.inputValue("#text"),"an unfinished idea");
  assert.deepEqual(undos, []);

  // Escape leaves a rename the way Cancel does, without renaming anything.
  const title = await second.innerText("#placard span");
  await submit(second,"name this clearing Fir Hollow");
  await second.waitForSelector('#form[data-mode="place"]');
  await second.press("#text","Escape");
  await second.waitForSelector('#form[data-mode="say"]');
  assert.equal(await second.inputValue("#text"),"");
  assert(await second.locator("#text").evaluate(field => field === document.activeElement));
  assert.equal(await second.innerText("#placard span"),title);
  await submit(second,"name this clearing Fir Hollow");
  await second.getByRole("button",{name:"Rename",exact:true}).click();
  await page.waitForSelector("#placard:has-text('Fir Hollow')");
  assert.equal((await lookup()).clearings[0]!.title,"Fir Hollow");
  assert.equal((await lookup()).clearings[0]!.mark,mark);
  // Two visitors see the same last log. Resolve both requests against the live pile.
  await submit(second, "clear the brush, then build a fire pit, then gather wood");
  await second.waitForSelector('#scene [data-heat="blazing"][data-logs="3"]');
  await submit(second, "add a log, then add a log");
  await second.waitForSelector('#scene [data-logs="1"]');
  const feed = async (client: APIRequestContext): Promise<{issue: number}> => (await client.post(url+"/api/say", {data:{at:mark, text:"add a log"}})).json();
  const turns = await Promise.all([feed(context.request), feed(second.request)]);
  const ids = turns.map(turn=>turn.issue).sort((a,b)=>a-b);
  assert(ids[0]! < ids[1]!, JSON.stringify(turns));
  await second.waitForFunction(async ({mark,id}) => {
    const {last}: Forest = await (await fetch("/api/forest?at="+mark)).json();
    return last?.id===id && last.status==="refused";
  }, {mark,id:ids[1]!});
  const result: Forest=await (await context.request.get(url+"/api/forest?at="+mark+"&issue="+ids[0])).json();
  assert.equal(result.receipt!.id, ids[0]);
  assert.equal(result.receipt!.status,"merged");
  assert.match(result.receipt!.line!,/catching/);
  assert.match(result.last!.line!,/out of logs/);
  assert.equal(result.clearings[0]!.tended,3);
  assert(!result.clearings[0]!.things.includes("log pile"));
  await second.waitForSelector('#scene [data-logs="0"]');
  await page.waitForSelector('#scene [data-logs="0"]');
  console.log("Shared last log used once. Second reply:",result.last!.line);
  // A changed mind during creation must leave a way back to the current place.
  await page.click("#where");
  await page.fill("#query","Change of Heart");
  await page.press("#query","Enter");
  await page.click("#visit");
  await page.waitForSelector('#form[data-mode="create"]');
  await page.fill("#text","Another Name");
  await page.getByRole("button",{name:"Cancel",exact:true}).click();
  await page.waitForSelector('#form[data-mode="say"]');
  assert.equal(await page.innerText("#placard span"),"Fir Hollow");

  // The old rejection shortcut is ordinary, teachable language.
  await submit(page,"not like that means wear silver");
  await page.waitForSelector('#form[data-mode="confirm"]');
  await submit(page,"Yes, try it");
  await page.waitForSelector('#scene[data-lichen="silver"]');
  await page.waitForSelector('#form[aria-busy="false"]');
  await submit(page,"wear green");
  await page.waitForSelector('#scene[data-lichen=""]');
  await page.waitForSelector('#form[aria-busy="false"]');
  await page.fill("#text","not like that!");
  assert(await page.locator("#text.familiar").count());
  const spoken = page.waitForRequest(url+"/api/say");
  await page.press("#text","Enter");
  assert.equal((await spoken).postDataJSON().text,"not like that!");
  await page.waitForSelector('#scene[data-lichen="silver"]');
  assert.deepEqual(undos, []);
  await second.close();
  await context.close();
}

async function unfinishedLessons(browser: Browser) {
  const context = await browser.newContext({viewport:{width:390,height:844}, hasTouch:true, reducedMotion:"reduce"});
  const p = await context.newPage();
  p.setDefaultTimeout(12000);
  const tap = (name: string) => p.getByRole("button",{name,exact:true}).tap();
  const lessonReady = async (mode: Mode) => {
    await ready(p, mode);
    if (mode === "confirm") {
      assert(await p.locator("#text").isEditable());
      assert.deepEqual(await p.locator("#picks button").allTextContents(),["Yes","No thanks"]);
    }
  };
  const reload = async (mode: Mode, value: string) => {
    const count = posts.length;
    await p.reload();
    await lessonReady(mode);
    assert.equal(await p.inputValue("#text"),value);
    assert.deepEqual(posts.slice(count), [], "Reloading a draft must not send a turn or approve a lesson");
  };
  const post = async (move: string,data: Record<string, unknown>): Promise<Answer> => (await context.request.post(url+"/api/"+move,{data})).json();
  const create = async (text: string) => (await post("enter",{text,create:true})).mark;
  async function teach(at: string | undefined, question: Reply["question"], text: string) {
    const review = await post("teach",{at,question,text});
    assert(review.confirm, review.reply);
    const turn = await post("confirm",{at,...review});
    assert(turn.learned, turn.reply);
    await p.waitForFunction(async ({at,id}) => {
      const {receipt}: Forest = await (await fetch("/api/forest?at="+at+"&issue="+id)).json();
      return receipt?.status === "merged";
    }, {at,id:turn.issue});
    return turn;
  }

  const teacher = await create("Snowdrop");
  await p.goto(url!);
  await lessonReady("enter");
  const seed = await post("invent",{at:teacher,text:"dusk bell"});
  const initial = await teach(teacher,seed.question,"wear copper");
  await p.fill("#text","Foxglove");
  await tap("Enter");
  await tap("Create");
  await lessonReady("say");
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here"));
  const read = async (): Promise<Forest> => (await context.request.get(url+"/api/forest?at="+at)).json();
  const posts: string[] = [];
  p.on("request", r => { if (r.method()==="POST") posts.push(new URL(r.url()).pathname); });
  // The map protects drafts by disabling borrowing. A local book preview
  // can suspend the draft without changing the clearing.
  const local = await post("say",{at,text:"Mist veil means bring in the mist"});
  assert(local.confirm,local.reply);
  const saved = await post("confirm",{at,...local,source:"save"});
  assert(saved.learned,saved.reply);
  await p.fill("#text","a thought for later");
  await p.tap("#folio");
  await tap("Spells");
  await p.locator("#paper .word").filter({hasText:/mist veil/i}).first().tap();
  await lessonReady("preview");
  await submit(p, "violet hour");
  await lessonReady("teach");
  assert.doesNotMatch(await p.innerText("#picks"), /dusk bell/);
  await p.fill("#text","dusk bell");
  await reload("teach","dusk bell");
  await p.fill("#text","hang a lantern");
  await p.keyboard.insertText(", then dusk bell");
  const meaning = "hang a lantern, then dusk bell";
  await reload("teach",meaning);
  const other = await context.newPage();
  await other.goto(url!);
  await other.waitForSelector('#form[data-mode="say"]');
  assert.equal(await other.inputValue("#text"),"");
  await other.close();

  // An interrupted review and a reload during approval both require a new review.
  await p.route("**/api/teach", r => r.abort("connectionreset"), {times:1});
  await tap("Review");
  await p.waitForSelector("#line:has-text('lost the reply')");
  await reload("teach",meaning);
  await tap("Review");
  await lessonReady("confirm");
  await reload("teach",meaning);
  await tap("Review");
  await lessonReady("confirm");
  assert.match(await p.innerText("#line"), /hang a lantern, then wear copper/);
  assert(!posts.includes("/api/confirm"));

  // Another clearing takes the name. Only the new name needs replacing.
  const visitor = await create("Lily Bank");
  const rival = await post("invent",{at:visitor,text:"violet hour"});
  await teach(visitor,rival.question,"build a bench");
  const original = p.waitForRequest(url+"/api/confirm");
  await submit(p, "yes, try it");
  const oldProposal: unknown = (await original).postDataJSON().proposal;
  await lessonReady("name");
  assert.match(await p.innerText("#line"),/kept your meaning/);
  for (const words of ["trace dusk bell","bring flowers from Rowan"]) {
    await p.fill("#text",words);
    await tap("Next");
    await p.waitForSelector("#line:has-text('as a command')");
    await reload("name",words);
  }
  await p.fill("#text","silver hour");
  await reload("name","silver hour");
  await tap("Next");
  await lessonReady("teach");
  assert.equal(await p.inputValue("#text"),meaning);
  await tap("Review");
  await lessonReady("confirm");
  await p.route("**/api/confirm", r => r.abort("connectionreset"), {times:1});
  await submit(p, "yes, try it");
  await lessonReady("teach");
  assert.equal(await p.inputValue("#text"),meaning);
  await tap("Review");
  await lessonReady("confirm");

  // A late approval for the old name can only return a fresh review.
  await p.route("**/api/confirm", route => route.continue({
    postData:JSON.stringify({...route.request().postDataJSON(),proposal:oldProposal})
  }), {times:1});
  await submit(p, "yes, try it");
  await p.waitForSelector("#line:has-text('lesson has changed')");
  await lessonReady("confirm");
  assert.match(await p.innerText("#line"),/hang a lantern, then wear copper/);

  // Rolling back the source clearing leaves the borrowed meaning intact.
  const undone = await post("undo",{at:teacher,issue:initial.issue,undo:initial.undo});
  assert(!undone.ask && !undone.stale);
  const before = await read();
  assert.equal(before.last,null);
  assert(!before.phrases.includes("silver hour"));
  await submit(p, "yes, try it");
  await lessonReady("say");
  assert.equal(await p.inputValue("#text"),"a thought for later");
  const after = await read();
  assert.equal(after.clearings[0]!.lichen,"copper");
  assert(after.clearings[0]!.things.includes("lantern"));
  assert(after.phrases.includes("silver hour"));
  await reload("say","");
  assert.equal((await read()).last!.id,after.last!.id);

  // The server may have accepted the lesson before the connection broke.
  // Returning to this tab must never replay it or approve it a second time.
  await p.fill("#text","forest feast");
  await tap("Ask");
  await lessonReady("teach");
  await p.fill("#text","gather wood");
  await tap("Review");
  await lessonReady("confirm");
  let published!: Reply;
  await p.route("**/api/confirm", async route => {
    published = await (await route.fetch()).json();
    await route.abort("connectionreset");
  }, {times:1});
  await submit(p, "yes, try it");
  await p.waitForSelector("#line:has-text('lost the reply')");
  assert(published.learned);
  const count = posts.length;
  await reload("teach","gather wood");
  await p.waitForSelector('#scene [data-logs="3"]');
  assert.equal(posts.length,count);
  assert.equal((await read()).last!.id,published.issue);
  await tap("Cancel");
  await lessonReady("say");
  await reload("say","");

  // A long question and an open list of steps must leave the draft and
  // Review in view before any click can scroll them into reach.
  await speak(p, "call a private storm ".repeat(8).trim(), "teach");
  const longDraft = "gather wood, then ".repeat(10) + "plant flowers";
  await p.fill("#text",longDraft);
  await tap("Ideas");
  for (const [width,height] of [[320,568],[560,320],[840,501],[1440,740]] as const) {
    await p.setViewportSize({width,height});
    await p.waitForFunction(() => {
      const field = document.querySelector("#text")!;
      return field.scrollHeight - field.scrollTop <= field.clientHeight + 1;
    });
    assert(await p.evaluate(()=>["#line","#steps","#text","#send"].every(selector=>{
      const box = document.querySelector(selector)!.getBoundingClientRect();
      return box.height >= 44 && box.top >= 0 && box.bottom <= innerHeight + 1;
    })), "Lesson controls clipped at "+width+"×"+height);
  }
  await p.press("#text","Escape");
  assert(await p.locator("#ideas").isHidden());
  assert.equal(await p.inputValue("#text"),longDraft);
  await context.close();
}

async function seasonalDelivery(browser: Browser) {
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:"reduce"});
  page.setDefaultTimeout(15000);
  await page.goto(url!);
  await page.waitForSelector("#line:not(:empty)");
  await submit(page, "Silver Fold");
  await page.waitForSelector("#placard:has-text('Silver Fold')");
  await submit(page, "what do we need?");
  await page.waitForSelector("#line:has-text('Bring flowers')");
  await submit(page, "find Rowan");
  await page.waitForSelector("#ecology:has-text('have flowers')");
  const commands: {text: string}[] = [];
  page.on("request", r => {
    if (r.url().endsWith("/api/command")) commands.push(r.postDataJSON());
  });
  await page.click("#supply");
  await page.waitForSelector("#line:has-text('flowers from Rowan')");
  await submit(page, "what does meadow song do?");
  await page.getByRole("button",{name:"Trace spell"}).click();
  await page.waitForSelector("#line:has-text('First taught')");
  assert.deepEqual(commands.map(c=>c.text.toLowerCase()),["bring flowers from rowan","trace meadow song"]);
  assert(commands.every(c=>!("reading" in c)));
  await page.close();
}

async function namingMemory(browser: Browser) {
  const page=await browser.newPage({viewport:{width:390,height:720},reducedMotion:"reduce"});
  page.setDefaultTimeout(15000);
  await page.goto(url!);
  await page.waitForSelector("#line:not(:empty)");
  await submit(page, "Lily Dale");
  await page.getByRole("button",{name:"Create", exact:true}).click();
  await page.waitForSelector("#placard:has-text('Lily Dale')");
  const oversized = "build a bench" + " ".repeat(187) + ", then hang a lantern";
  await submit(page, oversized);
  await page.waitForSelector("#line:has-text('200 characters')");
  assert.equal(await page.inputValue("#text"), oversized);
  await submit(page, "wear silver, then bring in the mist");
  await page.waitForSelector('#scene[data-lichen="silver"]');
  assert.equal(await page.locator("#picks button").count(),0);
  await submit(page, "Moonlichen.");
  await page.waitForSelector('#form[data-mode="confirm"]');
  assert.match(await page.innerText("#line"), /silver.*mist/i);
  await submit(page, "No");
  await page.waitForSelector('#form[data-mode="say"]');
  await submit(page, "Let's call it moonlichen");
  await page.waitForSelector('#form[data-mode="confirm"]');
  assert.equal((await page.innerText("#line")).match(/Shall I remember/g)?.length, 1);
  await page.fill("#text", "Just the mist.");
  await page.reload();
  await page.waitForSelector('#form[data-mode="teach"]');
  assert.equal(await page.inputValue("#text"), "Just the mist.");
  await page.press("#text", "Enter");
  await page.waitForFunction(()=>document.querySelector<HTMLElement>("#form")!.dataset.mode === "confirm"
    && document.querySelector("#line")!.textContent.includes("bring in the mist")
    && !document.querySelector("#line")!.textContent.includes("silver"));
  await submit(page, "Yes.");
  await page.waitForSelector("#line:has-text('I’ll remember')");
  await submit(page, "What does moonlichen mean?");
  await page.waitForSelector("#line:has-text('means')");
  assert.match(await page.innerText("#line"), /bring in the mist/);
  assert.doesNotMatch(await page.innerText("#line"), /silver/);
  await page.close();
}

// Teach by typing and pressing Enter. Read the resulting history through the book.
async function spokenLessons(browser: Browser) {
  const errors: string[] = [];
  async function enter(name: string, width=390) {
    const page = await browser.newPage({viewport:{width,height:width<500?812:760},reducedMotion:"reduce"});
    page.setDefaultTimeout(15000);
    page.on("pageerror", e => errors.push(e.message));
    await page.goto(url!);
    await ready(page, "enter");
    await speak(page, name, "create");
    await page.press("#text","Enter");
    await ready(page, "say");
    return page;
  }
  const view = async (page: Page): Promise<Look> => page.evaluate(async () => {
    const at = sessionStorage.getItem("spark-here");
    return (await fetch("/api/look?at="+at)).json();
  });

  const brook = await enter("Flower Brook");
  await speak(brook, "Plant flowers.");
  const before = await view(brook);
  assert.match(await speak(brook,"Let’s call that hello.","confirm"), /plant flowers/);
  await speak(brook,"No.");
  assert.match(await speak(brook,"Hello!"), /footsteps/);
  await speak(brook,"Call that hello","confirm");
  await speak(brook,"Yes!");
  assert.equal((await view(brook)).last!.id,before.last!.id);
  const willow = await enter("Pale Willow",1200);
  await speak(willow,"Hello!");
  assert((await view(willow)).here.includes("flowers"));
  const guest = await visitor(browser);
  const greeting = await speak(guest,"Pale Willow");
  assert.match(greeting,/^Someone planted flowers here\. I remember the words they used\./);
  assert.match(greeting,/It’s cold tonight\. Dry brush/);
  assert.doesNotMatch(greeting,/hello/i);
  assert(await guest.locator("#line").evaluate(el=>el.scrollHeight<=el.clientHeight+1));
  await capture(guest,"flowers");
  await guest.close();
  assert.match(await speak(willow,"Why did you do that?"),/plant flowers/);
  await speak(willow,"Hang a lantern.");
  const line = await speak(willow,"Call that lantern greeting","confirm");
  assert.match(line,/plant flowers.*lantern.*hello/);
  await speak(willow,"Yes");
  const moss = await enter("Moss Drift");
  await speak(moss,"Lantern greeting");
  const home = await view(moss);
  assert(home.here.includes("flowers") && home.here.includes("lantern"));
  assert.match(await speak(moss,"What other spells use hello?"),/lantern greeting/);
  assert.match(await speak(moss,"What happened last time?"),/Pale Willow.*planted flowers/);
  await speak(moss,"Dawn fog means wear silver then bring in the mist","confirm");
  const revised = await speak(moss,"Just the mist.","confirm");
  assert.match(revised,/mist/);
  assert.doesNotMatch(revised,/silver/);
  await speak(moss,"Just remember it.");
  assert.equal((await view(moss)).last!.id,home.last!.id);
  await speak(moss,"Morning visit means dawn fog, then wear silver","confirm");
  await speak(moss,"Yes, try it.");
  await moss.waitForSelector("#scene[data-lichen=silver] + #weather.misty");
  await willow.close();
  await moss.close();

  const vale = await enter("Vale");
  await speak(vale,"Hearthside gathering means put stones round the fire, then build a bench","confirm");
  assert.match(await speak(vale,"Just remember it."),/remember/);
  await vale.reload();
  await ready(vale,"say");
  assert.doesNotMatch(await vale.innerText("#line"),/remember the words/);
  await vale.click("#folio");
  await vale.getByRole("button",{name:"Spells",exact:true}).click();
  await vale.locator("#paper .story > summary").click();
  assert.equal(await vale.locator(".leaf").count(),1);
  assert.match(await vale.innerText(".reach"),/haven’t seen these words change a clearing/);
  await vale.close();
  await speak(brook,"Embersong means build a fire pit","confirm");
  await speak(brook,"Just remember it.");
  const fir = await enter("Still Fir");
  assert.match(await speak(fir,"Embersong","preview"),/lose the forest/);
  await fir.click("#send");
  await ready(fir,"enter");
  assert.match(await fir.innerText("#line"),/forest is gone/);
  const ash = await enter("New Ash",1100);
  assert.match(await speak(ash,"Do you remember embersong?"),/Still Fir.*forest fell/);
  assert.equal((await view(ash)).last,null);

  // After the spoken journey, read the closed chapter in the regrown forest.
  await ash.click("#folio");
  await ash.getByRole("button",{name:"Earlier forests",exact:true}).click();
  await ash.getByRole("heading",{name:"Forest 1",exact:true}).waitFor();
  await ash.locator("#paper .seal").waitFor();
  await capture(ash,"chapter");
  await ash.click("#shut");
  await brook.close();
  await fir.close();
  await ash.close();

  // A namesake can read the old chapter, but a woven use belongs to the whole spell.
  const namesake=await enter("Flower Brook",1100);
  await namesake.click("#folio");
  await namesake.getByRole("button",{name:"Earlier forests",exact:true}).click();
  const hello=namesake.locator("#paper article").filter({hasText:"“hello”"}).first();
  await hello.locator(".story > summary").click();
  const woven=hello.locator(".leaf").filter({hasText:"At Moss Drift"});
  await woven.locator("summary").click();
  assert.match(await woven.innerText(),/woven into “lantern greeting”[\s\S]*plant flowers, then hang a lantern/);
  await capture(namesake,"woven");
  await namesake.close();

  // Recreate the three witnessed uses from Experiment 9, including the middle one.
  for (const place of ["Brook","Dale"]) {
    const guest=await enter(place);
    await speak(guest,"Build a bench");
    await speak(guest,"Hearthside gathering");
    await guest.close();
  }
  const grove=await enter("Grove");
  await speak(grove,"Hearthside gathering");
  const last=(await view(grove)).last;
  const memory=await speak(grove,"Do you remember hearthside gathering?");
  assert.match(memory,/At (Brook|Dale), I found a bench already there/);
  assert.match(memory,/At Grove, a ring of stones and a bench appeared/);
  assert.equal((memory.match(/At (Brook|Dale|Grove),/g)||[]).length,2);
  assert.match(await speak(grove,"What happened last time?"),/at Grove/);
  assert.deepEqual((await view(grove)).last,last);
  await grove.fill("#text","a thought for later");
  await grove.click("#folio");
  await grove.getByRole("button",{name:"Spells",exact:true}).click();
  const toggle=grove.locator("#paper .story > summary");
  await toggle.press("Enter");
  const life=grove.locator("#paper .life");
  await life.waitFor();
  assert.deepEqual(await life.locator(".leaf small").allTextContents(),["At Vale","At Brook and Dale","At Grove"]);
  assert.equal(await life.locator(".regrowth").count(),1);
  await capture(grove,"life");
  const dale=life.locator(".leaf").filter({hasText:"At Brook and Dale"});
  await dale.locator("summary").click();
  assert.match(await dale.locator(".evidence").innerText(),/at Brook said.*at Dale said.*hearthside gathering.*bench/s);
  assert.match(await dale.locator("summary").innerText(),/already had a bench.*ring of stones/s);
  await grove.setViewportSize({width:1140,height:920});
  await capture(grove,"passage");
  await grove.setViewportSize({width:320,height:568});
  assert(await life.evaluate(el=>el.closest("#paper")!.scrollWidth<=el.closest("#paper")!.clientWidth));
  await toggle.click();
  await life.waitFor({state:"detached"});
  await toggle.click();
  await grove.getByRole("button",{name:"Preview here"}).click();
  await grove.waitForSelector('#form[data-mode="preview"]');
  await grove.getByRole("button",{name:"Cancel",exact:true}).click();
  assert.equal(await grove.inputValue("#text"),"a thought for later");
  assert.deepEqual((await view(grove)).last,last);
  assert.deepEqual(errors,[]);
  await grove.close();
}

const browser = await chromium.launch();
try {
  await startupAndRecovery(browser);
  await journey(browser);
  await interruptedTurns(browser);
  await similarNames(browser);
  await unfinishedLessons(browser);
  await seasonalDelivery(browser);
  await namingMemory(browser);
  await spokenLessons(browser);
  await arrivalAcrossUndo(browser);
} finally { await browser.close(); }
