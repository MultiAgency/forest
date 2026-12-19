// Run against the local study. No players, public lessons or saved turns.
import assert from "node:assert/strict";
import { chromium, type Browser, type ElementHandle } from "playwright";
import type { Forest } from "../../web/src/contract.ts";

// A fixture writes only the parts of a forest that the drawing reads. It is
// given its type once, in the page, where it reaches the drawing.
type Loose = Readonly<Record<string, unknown>>;

const url = process.argv[2] || `http://127.0.0.1:${process.env.PREVIEW_PORT || 8797}/study`;

async function check(browser: Browser) {
  const page = await browser.newPage({viewport:{width:390,height:844},reducedMotion:"reduce"});
  page.setDefaultTimeout(10000);
  const failures: string[]=[];
  page.on("pageerror",e=>failures.push(e.message));
  page.on("console",m=>{if(m.type()==="error")failures.push(m.text())});
  page.on("request",req=>{
    const path=new URL(req.url()).pathname;
    if(path==="/app.mjs" || path.startsWith("/art/") || path.startsWith("/api/")) failures.push(path);
  });
  const canvas=page.locator("#view.pixi #grove");
  // The study button overlaps the canvas and can retain a hover highlight.
  const shot=()=>canvas.screenshot({style:"#compare { visibility:hidden !important; }"});
  const toggle=async (name: string)=>{
    await page.click("#compare");
    await page.waitForFunction(n=>document.querySelector("#compare")!.textContent.startsWith(n),name);
  };
  await page.goto(url);
  await page.waitForSelector("body.study #compare");
  assert.equal(await page.locator("#picks").evaluate(n=>getComputedStyle(n).display),"grid",
    "The study stylesheet did not load");
  const first=await shot();
  assert.equal(await page.locator("#scene svg").count(),0);
  await page.reload();
  assert(first.equals(await shot()),"A fresh reload changed the procedural study");
  for(const [width,height] of [[375,415],[844,390],[390,844],[1440,900]] as const) {
    await page.setViewportSize({width,height});
    await canvas.waitFor();
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth &&
      document.querySelector("#form")!.getBoundingClientRect().bottom<=innerHeight+1));
    if(width===390 || width===1440) {
      const quiet=await shot();
      await page.fill("#text","tend the fire");
      assert(!quiet.equals(await shot()),"Recognition did not reach the painted spirit");
      await toggle("SVG");
      assert.equal(await page.locator("#spirit .rhizines").evaluate(n=>getComputedStyle(n).stroke),"rgb(255, 205, 101)");
      await toggle("PixiJS");
      assert.equal(await page.inputValue("#text"),"tend the fire");
      await page.fill("#text","");
      assert(quiet.equals(await shot()),"Recognition permanently changed the clearing");
    } else {
      await toggle("SVG");
      await toggle("PixiJS");
    }
  }
  // Chromium refreshes resolution media queries on a viewport change. Vary
  // the outer margin by a pixel while the clearing stays sized by height.
  await page.setViewportSize({width:1100,height:540});
  const session=await page.context().newCDPSession(page);
  const original=await canvas.elementHandle() as ElementHandle<HTMLCanvasElement>;
  const size=await canvas.evaluate(n=>[n.clientWidth,n.clientHeight]);
  for (const deviceScaleFactor of [1,2,3,1]) {
    await session.send("Emulation.setDeviceMetricsOverride",{
      width:1100+deviceScaleFactor,height:540,mobile:false,deviceScaleFactor
    });
    await page.waitForFunction(({el,dpr})=>{
      const scale=Math.min(2,dpr);
      return devicePixelRatio===dpr && el.isConnected && el.clientWidth>0 && el.clientHeight>0 &&
        el.width===Math.round(el.clientWidth*scale) && el.height===Math.round(el.clientHeight*scale);
    },{el:original,dpr:deviceScaleFactor});
    assert.deepEqual(await canvas.evaluate(n=>[n.clientWidth,n.clientHeight]),size);
  }
  await session.detach();
  await page.setViewportSize({width:390,height:844});
  assert(first.equals(await shot()),"Returning to 1× changed the clearing");
  const stages=new Set();
  for(const stage of ["Cold","Embers","Blazing","Burning"]) {
    await page.getByText(stage,{exact:true}).click();
    const result=await shot();
    stages.add(result.toString("base64"));
    assert.equal(result.equals(first),stage==="Burning",stage);
  }
  assert.equal(stages.size,4);

  // Change exactly one input. Exercise the production snapshot boundary.
  const fixture=(change: Loose={},memory: Loose={})=>page.evaluate(async ([change,memory])=>{
    const {renderClearing}=await import("/clearing.mjs");
    const c={name:"pine clearing",terrain:"pines",mark:"study",title:"Rowan",fire:"burning",lit:true,logs:3,
      things:["fire pit","kettle","log pile"],...change};
    renderClearing({you:c.name,clearings:[c],...memory} as Loose as Forest,true);
  },[change,memory]);
  for(const terrain of ["river","meadow","birch","barn","ridge","pines"]) {
    await fixture({terrain});
    assert.equal(first.equals(await shot()),terrain==="pines",terrain+" terrain did not change the scene");
  }
  for(const lichen of ["silver","copper","green"]) {
    await fixture({lichen});
    assert.equal(first.equals(await shot()),lichen==="green",lichen+" lichen");
  }
  for(const item of ["tent","bench","bunting","stones","rug","sign","hammock","lantern","flowers","hay","brush","branches"]) {
    await fixture({things:["fire pit","kettle","log pile",item]});
    assert(!first.equals(await shot()),item+" did not appear");
  }
  await fixture({tended:10});
  assert(!first.equals(await shot()),"Tending left no trace");
  await fixture({}, {phrases:["welcome home"]});
  const learned=await shot();
  assert(!first.equals(learned),"A lesson did not grow a filament");
  await fixture({}, {phrases:["welcome home"],last:{status:"merged",composed:true}});
  assert(!learned.equals(await shot()),"A woven meaning left no trace");
  await fixture({mist:true,aurora:true});
  await page.waitForSelector("#weather.misty.northern");
  await page.fill("#text","unfinished words");

  // Interrupt an animated trip with a lesson, then lose the WebGL context.
  await page.emulateMedia({reducedMotion:"no-preference"});
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const fed={logs:2,fed:8,fire:"blazing",lichen:"silver"};
  await fixture(fed);
  await fixture(fed,{phrases:["learned elsewhere"]});
  await page.waitForSelector("#scene.carrying #grove");
  await canvas.evaluate(n=>n.dispatchEvent(new Event("webglcontextlost")));
  await page.waitForSelector('#scene:not(.carrying) svg[data-heat="blazing"][data-logs="2"]');
  assert.equal(await page.inputValue("#text"),"unfinished words");
  assert.equal(await page.locator("#scene").getAttribute("data-lichen"),"silver");
  await fixture({fire:"cold",lit:false});
  await page.waitForSelector('#scene svg[data-heat="cold"]');
  assert.deepEqual(failures,[]);
  console.log("Study passed on mobile and desktop. Both renderers, four stages, six terrains, props, language and fallback.");
}

const browser = await chromium.launch({args:["--enable-unsafe-swiftshader"]});
try { await check(browser); } finally { await browser.close(); }
