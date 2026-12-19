// Disposable loopback forest only. Block external requests and inspect each delivery.
import assert from "node:assert/strict";
import { chromium, type Browser, type Page, type Request } from "playwright";
import { ready, shots, speak } from "./browser.ts";

const [url, out] = process.argv.slice(2);
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(url!));

const capture = shots(out);

async function checkLight(p: Page) {
  await p.emulateMedia({reducedMotion:"no-preference"});
  for (const [width,height] of [[375,667],[1280,768]] as const) {
    await p.setViewportSize({width,height});
    for (const [hour,kind] of [[6,"Seed"],[17,"Firefly"],[20,"Meteor"]] as const) {
      await p.clock.setFixedTime(new Date(Date.UTC(2026,5,1,hour)));
      const flight = await p.evaluate(() => {
        document.getElementById("makeWish")!.click();
        const [animation] = document.getElementById("wishLight")!.getAnimations({subtree:true});
        animation!.pause();
        animation!.currentTime = 400;
        return (animation!.effect as KeyframeEffect).target!.id;
      });
      assert.equal(flight,"wish"+kind);
      assert(await p.locator("#wishNote").isEditable());
      await capture(p,kind+width);
      await p.keyboard.press("Escape");
      await p.waitForFunction(() => !document.getElementById("wishLight")!.getAnimations({subtree:true}).length);
    }
  }
}

async function check(browser: Browser) {
  const p = await browser.newPage({viewport:{width:375,height:667},hasTouch:true,reducedMotion:"reduce",timezoneId:"UTC"});
  p.setDefaultTimeout(10000);
  const errors: string[] = [], posts: string[] = [], external: Request[] = [], requests: [string, string | null][] = [];
  p.on("pageerror", e => errors.push(e.message));
  const deliveries: Request[] = [];
  const endpoint = url+"/api/feedback";
  await p.context().route("**/*", route => {
    const r = route.request();
    if (r.url() === endpoint) deliveries.push(r);
    else requests.push([r.url(),r.postData()]);
    if (!r.url().startsWith(url+"/")) {
      external.push(r);
      return route.abort();
    }
    if (r.method() === "POST") posts.push(r.url());
    return route.continue();
  });
  const page = await p.goto(url!);
  assert.equal(page!.headers()["permissions-policy"],"geolocation=()");
  assert.equal(page!.headers()["referrer-policy"],"no-referrer");
  assert.equal((await p.request.get(endpoint)).status(),404);
  const invalid = await p.request.post(endpoint,{data:{receipt:"1".repeat(32),text:"test",at:"Fern"}});
  assert.equal(invalid.status(),400);
  assert.deepEqual(await invalid.json(),{received:false});
  assert.equal((await p.request.post(endpoint,{data:"not-json"})).status(),415);
  await ready(p,"enter");
  const wish = p.getByRole("button",{name:"Wish",exact:true});
  const note = p.locator("#wishNote");
  const send = p.locator("#wish").getByRole("button",{name:"Send",exact:true});
  const status = p.locator("#wishStatus");
  await wish.tap();
  assert(await p.getByRole("dialog",{name:"Wish",exact:true}).isVisible());
  assert.equal(await p.locator("#wishLight").evaluate(el=>el.getAnimations({subtree:true}).length),0);
  assert(await note.evaluate(el => document.activeElement === el));
  assert.equal(await p.locator("#wish a").count(),0);
  await note.fill("🌱".repeat(500));
  assert(await send.isEnabled());
  await note.press("End");
  await note.press("Enter");
  assert(await send.isDisabled());
  assert.match(await status.innerText(),/500/);
  await p.getByRole("button",{name:"Clear",exact:true}).tap();
  assert.equal(await note.inputValue(),"");
  await note.fill("  ");
  assert(await send.isDisabled());
  await p.keyboard.press("Escape");
  assert(await wish.evaluate(el => document.activeElement === el));
  assert.deepEqual(posts,[]);

  await speak(p,"Rain Hollow","create");
  await p.getByRole("button",{name:"Create",exact:true}).tap();
  await ready(p,"say");
  await capture(p,"mobile");
  // An echo that arrives behind a dialog must still be there on return.
  await wish.tap();
  await p.route("**/api/forest?*",async route => {
    const response = await route.fetch();
    await route.fulfill({response,json:{...await response.json(),echoes:[[1,"An echo from Rowan"]]}});
  });
  await p.waitForFunction(async () => (await import("/session.mjs")).data!.echoes?.[0]?.[1] === "An echo from Rowan");
  assert.equal(await p.innerText("#news"),"");
  await p.keyboard.press("Escape");
  await p.getByText("An echo from Rowan").waitFor();
  await p.unroute("**/api/forest?*");
  await p.click("#where");
  await p.fill("#query","Rowan");
  await wish.click();
  assert(await note.isVisible());
  await p.keyboard.press("Escape");
  assert(await p.isVisible("#query"));
  assert.equal(await p.inputValue("#query"),"Rowan");
  await p.click("#where");
  await speak(p,"private cloud song","teach");
  const lesson = "call a private storm";
  await speak(p,lesson,"teach");
  assert.doesNotMatch(await p.innerText("#keeper"),/wish/i);
  const before = posts.length;
  await wish.tap();
  assert.equal((await note.inputValue()).trim(),"");
  const text = "I wish I could find my way back.\nThe map closed & I lost my place. 🌿";
  await note.fill(text);
  await note.press("Enter");
  assert.deepEqual(external,[]);
  await note.fill(text);
  await capture(p,"wish");
  assert.doesNotMatch(await p.evaluate(()=> JSON.stringify([localStorage,sessionStorage])),/find my way back/);
  await p.getByRole("button",{name:"Close wish"}).tap();
  assert.equal(await p.inputValue("#text"),lesson);
  await wish.tap();
  assert.equal(await note.inputValue(),text);
  await p.keyboard.press("Escape");
  assert.equal(posts.length,before);
  await p.reload();
  await ready(p,"teach");
  assert.equal(await p.inputValue("#text"),lesson);

  await p.setViewportSize({width:1280,height:768});
  await wish.waitFor();
  assert(await wish.locator("svg").isVisible());
  assert.equal((await wish.innerText()).trim(),"");
  await capture(p,"corner");
  await wish.press("Enter");
  assert.equal(await note.inputValue(),"");
  await note.fill(text);
  assert.deepEqual(external,[]);
  assert.deepEqual<Request[]>(deliveries,[]);
  // Deliver the first wish to the real server, then lose only the reply.
  let release!: () => void;
  const hold = new Promise<void>(resolve => { release = resolve; });
  await p.route(endpoint,async route => {
    deliveries.push(route.request());
    const saved = await route.fetch();
    assert.equal(saved.status(),200);
    assert.equal(saved.headers()["cache-control"],"no-store");
    assert.deepEqual(await saved.json(),{received:true});
    await hold;
    await route.abort();
  },{times:1});
  await send.click();
  assert(await send.isDisabled());
  assert(!(await note.isEditable()));
  await p.keyboard.press("Escape");
  release();
  await wish.click();
  await status.filter({hasText:"Try sending again"}).waitFor();
  assert.equal(await note.inputValue(),text);
  assert(await note.isEditable());
  await send.click();
  await status.filter({hasText:"Thank you"}).waitFor();
  assert.equal(await note.inputValue(),"");
  assert(await send.isDisabled());
  assert.equal(deliveries.length,2);
  const first: {text: string; receipt: string} = deliveries[0]!.postDataJSON();
  assert.deepEqual(first,{text,receipt:first.receipt});
  assert.match(first.receipt,/^[0-9a-f]{32}$/);
  assert.deepEqual(deliveries[1]!.postDataJSON(),first);
  for (const request of deliveries) {
    assert.equal(request.method(),"POST");
    assert.equal(request.headers().referer,undefined);
    assert.equal(request.headers().cookie,undefined);
  }
  assert.equal((await p.request.get(endpoint)).status(),404);
  assert.equal((await p.request.get(url+"/state/feedback/wishes.sqlite3")).status(),404);
  assert.doesNotMatch(await (await p.request.get(url+"/api/forest")).text(),/find my way back/);
  await p.keyboard.press("Escape");
  assert.equal(await p.inputValue("#text"),lesson);
  await p.click("#folio");
  await p.waitForSelector("#paper h3");
  assert.doesNotMatch(await p.innerText("#paper"),/wish|private|find my way back/i);
  const beforeReport = posts.length;
  await p.tap("#report summary");
  const contact = p.locator("#report a");
  assert(await contact.isVisible());
  assert.equal(await contact.getAttribute("href"),"mailto:multiagentic@gmail.com?subject=Spark%20Forest%20conduct%20report");
  assert.equal(await contact.textContent(),"multiagentic@gmail.com");
  assert.equal(posts.length,beforeReport);
  assert(!await p.locator("#wish").isVisible());
  await p.click("#shut");
  await p.setViewportSize({width:840,height:664});
  await speak(p,"call a private storm ".repeat(8).trim(),"teach");
  const star = await wish.boundingBox(), map = await p.locator("#where").boundingBox();
  assert(star!.width >= 44 && star!.height >= 44 && star!.x + star!.width <= 840);
  assert(star!.y + star!.height <= map!.y || star!.x >= map!.x + map!.width);
  await speak(p,"wear silver","confirm");
  const turns = posts.length;
  await checkLight(p);
  assert.equal(posts.length,turns);
  await p.setViewportSize({width:375,height:667});
  await wish.tap();
  await note.fill("I wish the map were easier to read.");
  await send.tap();
  await status.filter({hasText:"Thank you"}).waitFor();
  assert.equal(deliveries.length,3);
  assert.notEqual(deliveries[2]!.postDataJSON().receipt,first.receipt);
  assert.deepEqual(external,[]);
  assert.doesNotMatch(JSON.stringify(requests),/find(?:\+|%20| )my(?:\+|%20| )way|timezone|localHour|geolocation/i);
  assert.doesNotMatch(await p.evaluate(()=> JSON.stringify([localStorage,sessionStorage])),/find my way back/);
  assert.deepEqual(errors,[]);
}

const browser = await chromium.launch();
try { await check(browser); }
finally { await browser.close(); }
