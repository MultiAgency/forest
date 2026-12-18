const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const {ready, speak, withForest} = require("./browser.cjs");

withForest({}, async ({url}) => {
  const browser = await chromium.launch({args:["--enable-unsafe-swiftshader"]});
  try {
    const p = await browser.newPage({viewport:{width:375,height:812}, reducedMotion:"reduce"});
    const button = name => p.getByRole("button", {name,exact:true});
    const scene = p.getByRole("img", {name:/Bluebell Bend/}).first();
    await p.goto(url);
    await ready(p,"enter");
    await speak(p,"Bluebell Bend","create");
    await button("Create").click();
    await ready(p,"say");
    assert.match(await speak(p,"how do I teach a spell?"), /dewbell means plant flowers/);
    await speak(p,"dewbell means plant flowers","confirm");
    await button("Share and cast").click();
    await ready(p,"say");
    await button("Undo").waitFor();
    const before = await scene.getAttribute("aria-label");
    assert.match(before,/flowers/i);

    await speak(p,"ashfall means build a fire pit and add a log and add a log and add a log","confirm");
    assert.match(await speak(p,"Yes, try it"), /learned the spell.*out of logs/i);
    assert.equal(await scene.getAttribute("aria-label"),before);
    assert(await p.locator("#undo").isHidden());
    await button("Living Chronicle").click();
    await button("Spells").click();
    for (const words of ["dewbell","ashfall"]) await button("Follow these words: "+words).waitFor();
    console.log("Blocked trial kept the flowers and both spells, with no stale Undo.");
  } finally {
    await browser.close();
  }
}).catch(error => { console.error(error); process.exitCode = 1; });
