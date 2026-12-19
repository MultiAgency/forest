// One short visit in each browser engine, in a disposable forest: arrive, make
// a change, teach and share a spell, cast it from a second visitor's context,
// lose the connection and recover, and return. Pass engine names to run fewer.
import assert from "node:assert/strict";
import { chromium, firefox, webkit, type Page } from "playwright";
import { ready, speak, withForest } from "./browser.ts";

const engines = {chromium, firefox, webkit};
// Buttons are pressed from the keyboard: headless WebKit on macOS can misplace the mouse.
async function press(page: Page, name: string) {
  await page.getByRole("button", {name, exact:true}).focus();
  await page.keyboard.press("Enter");
}
const chosen = process.argv.slice(2);
for (const name of chosen) assert.ok(name in engines, `Unknown engine ${name}. Choose from ${Object.keys(engines).join(", ")}.`);

await withForest({}, async ({url}) => {
  for (const [name, engine] of Object.entries(engines)) {
    if (chosen.length && !chosen.includes(name)) continue;
    const browser = await engine.launch();
    try {
      const errors: string[] = [];
      const visit = async () => {
        const context = await browser.newContext({viewport:{width:390, height:844}});
        const page = await context.newPage();
        page.on("pageerror", error => errors.push(error.message));
        await page.goto(url);
        await ready(page);
        return page;
      };
      const things = (page: Page, title: string) => page.evaluate(async title => {
        const forest = await (await fetch("/api/forest?find=" + encodeURIComponent(title))).json();
        return forest.match?.things ?? forest.clearings.find((c: {title: string}) => c.title === title)?.things;
      }, title);
      const [here, spell] = [`Fern ${name}`, {chromium:"dewbell", firefox:"moonbeam", webkit:"glowtime"}[name]!];

      const first = await visit();
      await speak(first, here, "create");
      await press(first, "Create");
      await ready(first, "say");
      // The clearing is drawn, by the painter or by the SVG fallback.
      await first.locator("#view.pixi #grove, #scene svg").first().waitFor();

      assert.match(await speak(first, "build a bench"), /bench/);
      await first.locator("#undo:not([hidden])").waitFor();
      await speak(first, `${spell} means plant flowers`, "confirm");
      await first.getByRole("button", {name:"No thanks", exact:true}).waitFor();
      assert.ok(!(await things(first, here)).includes("flowers"), "a review builds nothing");
      await press(first, "Yes");
      await first.waitForFunction(() => /flowers/.test(document.querySelector("#line")!.textContent));

      // A second visitor, with nothing in common but the forest, has the words.
      const second = await visit();
      await speak(second, `Moss ${name}`, "create");
      await press(second, "Create");
      await ready(second, "say");
      await speak(second, spell);
      await second.waitForFunction(() => /flowers/.test(document.querySelector("#line")!.textContent));
      assert.ok(!await second.locator("#undo").isHidden(), "the second visitor may undo their own cast");
      assert.deepEqual((await things(first, here)).filter((t: string) => t !== "brush"), ["bench", "flowers"], "the first clearing is untouched");

      // The connection drops with words in the field. They stay, and go once it returns.
      await first.route("**/api/**", route => route.abort());
      await first.locator("#connection:not([hidden])").waitFor();
      await first.fill("#text", "hang a lantern");
      await first.unroute("**/api/**");
      await first.locator("#connection").waitFor({state:"hidden"});
      assert.equal(await first.inputValue("#text"), "hang a lantern");
      await first.press("#text", "Enter");
      await first.waitForFunction(() => /lantern/.test(document.querySelector("#line")!.textContent));

      // Coming back finds the same clearing without asking again.
      await first.reload();
      await ready(first, "say");
      assert.deepEqual((await things(first, here)).filter((t: string) => t !== "brush"), ["bench", "flowers", "lantern"]);
      assert.deepEqual(errors, [], "no page errors");
      console.log(`${name} ${browser.version()}: a visit works`);
    } finally {
      await browser.close();
    }
  }
});
