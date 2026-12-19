// Accessibility in a disposable forest: automated rules in every main state,
// then the promises no rule can check — the keyboard alone is enough, focus
// comes back from a dialog, replies are announced, and preferences are kept.
import assert from "node:assert/strict";
import { chromium, type Page } from "playwright";
import { AxeBuilder } from "@axe-core/playwright";
import { ready, speak, withForest } from "./browser.ts";

const RULES = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const SCREENS = [{name:"phone", width:390, height:844}, {name:"desktop", width:1440, height:900}] as const;

async function rules(page: Page, state: string) {
  const {violations} = await new AxeBuilder({page}).withTags(RULES).analyze();
  assert.deepEqual(violations.map(v => `${v.id}: ${v.nodes.map(n => n.target.join(" ")).join(", ")}`), [], state);
}
const focused = (page: Page) => page.evaluate(() => document.activeElement?.id ?? "");
const said = (page: Page) => page.locator("#line").innerText();

await withForest({}, async ({url}) => {
  const browser = await chromium.launch();
  try {
    for (const screen of SCREENS) {
      const context = await browser.newContext({viewport:screen, reducedMotion:"reduce"});
      const page = await context.newPage();
      const errors: string[] = [];
      page.on("pageerror", error => errors.push(error.message));
      const at = (state: string) => rules(page, `${screen.name}: ${state}`);
      // A pressed button may vanish. Focus then moves to the reply or the field, never nowhere.
      const kept = async (when: string) => assert.match(await focused(page), /^(text|line)$/, `focus is kept ${when}`);
      const title = screen.name === "phone" ? "Fern" : "Moss";

      await page.goto(url);
      await ready(page);
      await at("the opening");
      // The opening is spoken, and the one field is named for what it wants.
      assert.equal(await page.locator("#line").getAttribute("aria-live"), "polite");
      assert.ok((await page.locator("#text").getAttribute("aria-label"))?.trim());

      // From here on, the keyboard alone.
      await page.locator("#text").focus();
      await page.keyboard.type(title);
      await page.keyboard.press("Enter");
      await ready(page, "create");
      await at("naming a clearing");
      await page.getByRole("button", {name:"Create", exact:true}).focus();
      await page.keyboard.press("Enter");
      await ready(page, "say");
      await at("a new clearing");
      await kept("after Create");

      await page.locator("#suggest").focus();
      await page.keyboard.press("Enter");
      await page.locator("#ideas:not([hidden])").waitFor();
      await at("Ideas");
      await page.keyboard.press("Enter");
      await page.locator("#ideas").waitFor({state:"hidden"});

      const before = await said(page);
      await page.locator("#text").focus();
      await page.keyboard.type("build a bench");
      await page.keyboard.press("Enter");
      await page.locator("#undo:not([hidden])").waitFor();
      await at("after a change");
      assert.notEqual(await said(page), before, "the reply is written where it is announced");
      assert.ok(await page.locator("#undo").getAttribute("title"), "Undo says what it will undo");

      await speak(page, "dewbell means plant flowers", "confirm");
      await at("reviewing a lesson");
      for (const choice of await page.locator("#picks button").all())
        assert.ok((await choice.innerText()).trim(), "every choice has a name");
      await page.getByRole("button", {name:"No thanks", exact:true}).focus();
      await page.keyboard.press("Enter");
      await ready(page, "say");
      await kept("after declining a lesson");

      // Each dialog has a name, holds the keyboard, closes on Escape and gives focus back.
      for (const [opener, dialog, name] of [["folio", "book", "Living Chronicle"], ["makeWish", "wish", "Wish"]] as const) {
        await page.locator("#" + opener).focus();
        await page.keyboard.press("Enter");
        const open = page.getByRole("dialog", {name});
        await open.waitFor();
        await at(name);
        assert.ok(await page.evaluate(id => document.getElementById(id)!.matches(":modal"), dialog), `${name} is modal`);
        for (let presses = 0; presses < 12; presses++) {
          await page.keyboard.press("Tab");
          // Past the last control the browser's own chrome takes a turn. The page behind never does.
          assert.ok(await page.evaluate(id => document.activeElement === document.body
            || document.getElementById(id)!.contains(document.activeElement), dialog), `Tab never reaches the page behind ${name}`);
        }
        if (dialog === "book") {
          for (const section of ["Spells", "Earlier forests"]) {
            await open.getByRole("button", {name:section, exact:true}).click();
            await at(`${name}, ${section}`);
          }
        }
        await page.keyboard.press("Escape");
        await open.waitFor({state:"hidden"});
        assert.equal(await focused(page), opener, `closing ${name} returns focus to its button`);
      }

      // The sound button says whether it is on, and the choice outlives the visit.
      const sound = page.locator("#sound");
      assert.equal(await sound.getAttribute("aria-pressed"), "false", "the forest starts silent");
      await sound.focus();
      await page.keyboard.press("Enter");
      assert.equal(await sound.getAttribute("aria-pressed"), "true");
      await page.reload();
      await ready(page, "say");
      assert.equal(await sound.getAttribute("aria-pressed"), "true", "the sound preference is kept");
      await sound.click();
      assert.equal(await sound.getAttribute("aria-pressed"), "false");

      // With reduced motion nothing keeps moving, and nothing is wider than the screen.
      const moving = await page.evaluate(() => document.getAnimations()
        .filter(a => a.playState === "running" && a.effect?.getComputedTiming().iterations === Infinity).length);
      assert.equal(moving, 0, "reduced motion leaves nothing looping");
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing overflows sideways");

      // A lost connection is announced, and so is its return.
      await page.route("**/api/forest*", route => route.abort());
      await page.locator("#connection:not([hidden])").waitFor();
      assert.equal(await page.locator("#connection").getAttribute("role"), "status");
      await at("reconnecting");
      await page.unroute("**/api/forest*");
      await page.locator("#connection").waitFor({state:"hidden"});

      assert.deepEqual(errors, [], "no page errors");
      await context.close();
      console.log(`accessible on ${screen.name}`);
    }
  } finally {
    await browser.close();
  }
});
