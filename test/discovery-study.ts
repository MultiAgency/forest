// One fresh server. No URL, saved map, account, model service or real forest.
import assert from "node:assert/strict";
import { chromium, type Browser } from "playwright";
import { ready, submit, withForest } from "./browser.ts";
import type { Forest } from "../web/src/contract.ts";

type Fields = Record<string, unknown>;
// One fully exposed place where an expression could be read.
type Exposure = { surface: string; words: string };

// What observe hangs on the page, and the function the script exposes to it.
declare global {
  interface Window {
    studyWords: Set<string>;
    studyScan: () => Promise<unknown[]> | undefined;
    exposure: (seen: Exposure) => Promise<void>;
  }
}

const report = (event: Fields) => console.log(JSON.stringify(event));

// The same lesson exists before either visitor arrives. Keep the clock and
// starting supplies fixed, including during an uncoached human observation.
const setup = `
import os
from unittest.mock import patch
for name in ("Fern", "Moss", "Ash"):
    game.enter(name, create=True)
    place = game.WORLD.of(name)
    place.update(things=["fire pit", "log pile"], logs=3, fed=1699998800)
    game.WORLD.keep(place)
if os.environ["STUDY_SEED"] == "yes":
    with patch.object(game, "start_action", game.work):
        teacher = game.Dialogue("Fern")
        teacher.say("wake the coals")
        review = teacher.teach("relight the fire")
        assert teacher.confirm(review["proposal"])["learned"]
        assert game.last("Fern")["outcome"] == "changed"
`;

// Read only the public lesson and action metadata, never raw input or drafts.
const outcomes = `
import json
from pathlib import Path
base = Path("state/local")
def rows(name):
    path = base/name
    return json.loads(path.read_text()) if path.exists() else []
lessons = rows("lessons.json")
turns = rows("issues.json")
for lesson in lessons:
    print(json.dumps(dict(event="lesson", **{k:lesson[k] for k in ("words","revision","woven_from","title")})))
for turn in turns:
    print(json.dumps(dict(event="turn", revision=(turn.get("phrase") or {}).get("revision"),
        **{k:turn.get(k) for k in ("id","title","source","outcome","status")})))
`;

// A fully exposed button is an opportunity to read, never evidence of attention.
// Record each surface once per expression per document. Do not count hidden or
// offscreen choices, or the forest response arriving on a background poll.
function observe() {
  const seen = new Set<string>();
  const selector = "#picks button, #paper button.word, #memoryWords, #line, #news";
  function scan() {
    if (document.hidden) return;
    const reports: Promise<void>[] = [];
    const book = document.querySelector<HTMLDialogElement>("#book")?.open;
    for (const el of document.querySelectorAll(selector)) {
      if (!!el.closest("#book") !== book) continue;
      const box = el.getBoundingClientRect();
      if (!box.width || !box.height || box.top < 0 || box.left < 0 ||
          box.bottom > innerHeight || box.right > innerWidth) continue;
      const hit = document.elementFromPoint(box.x+box.width/2, box.y+box.height/2);
      if (!el.contains(hit) && hit !== el.parentElement) continue;
      const surface = el.closest("#picks,#paper,#memoryWords,#line,#news")!.id;
      const clip = el.closest("#picks,#paper")?.getBoundingClientRect();
      if (clip && (box.left < clip.left-1 || box.right > clip.right+1 ||
          box.top < clip.top-1 || box.bottom > clip.bottom+1)) continue;
      for (const words of window.studyWords) {
        if (el.textContent !== words && !el.textContent.includes("“"+words+"”")) continue;
        const key = surface+"|"+words;
        if (seen.has(key)) continue;
        seen.add(key);
        reports.push(window.exposure({surface,words}));
      }
    }
    return Promise.all(reports);
  }
  window.studyWords = new Set(["wake the coals"]);
  window.studyScan = scan;
  setInterval(scan, 150);
  addEventListener("pointerdown", scan, true);
}

async function visit(browser: Browser, url: string, mode: string, place: string, human: boolean) {
  const p = await browser.newPage({viewport:{width:390,height:844}, reducedMotion:"reduce"});
  p.setDefaultTimeout(15000);
  const shown: Exposure[] = [], previews: string[] = [], errors: string[] = [];
  const record = (fields: Fields) => report({mode,place,...fields});
  p.on("pageerror", e => errors.push(e.message));
  await p.exposeFunction("exposure", (data: Exposure) => {
    shown.push(data);
    record({event:"visible",...data});
  });
  await p.addInitScript(observe);
  p.on("response", async response => {
    const route = new URL(response.url()).pathname;
    if (!response.ok()) errors.push(route+" "+response.status());
    if (!["/api/preview","/api/listen","/api/forest"].includes(route)) return;
    const result: {phrases?: string[]; reading?: string; words?: string} | null = await response.json().catch(()=>null);
    if (result?.phrases) {
      await p.evaluate(words => {for (const word of words) window.studyWords.add(word);},result.phrases).catch(()=>{});
    } else if (result?.reading) {
      const source: string = response.request().postDataJSON().source;
      previews.push(source);
      record({event:"preview",words:result.words,source});
    }
  });
  const button = (name: string) => p.getByRole("button",{name,exact:true});
  await p.goto(url);
  await ready(p, "enter");
  await submit(p, place);
  await ready(p, "say");
  await p.waitForSelector('#scene[data-fire="cold"]');
  if (human) {
    p.on("request", request => {
      if (request.method() === "POST") record({event:"move",action:new URL(request.url()).pathname.split("/").pop()});
    });
    console.error("Ready. Close the page after the observation.");
    await p.waitForEvent("close",{timeout:0});
    return;
  }
  const phrase = "wake the coals";
  const at = await p.evaluate(()=>sessionStorage.getItem("spark-here"));
  const api = async (route: string): Promise<Fields> => (await p.request.get(url+"/api/"+route)).json();
  for (const route of ["forest","look"]) {
    assert(!JSON.stringify(await api(route+"?at="+at)).includes(phrase));
  }
  await p.click("#listen");
  await ready(p, "say");
  await p.click("#folio");
  await button("Spells").click();
  assert(!(await p.innerText("#paper")).includes(phrase));
  await p.click("#shut");
  await p.evaluate(()=>window.studyScan());
  assert(!shown.some(o=>o.words===phrase));
  await p.click("#where");
  await p.fill("#query","Fern");
  await p.press("#query","Enter");
  await p.waitForSelector("#memoryWords:has-text('wake the coals')");
  await p.evaluate(()=>window.studyScan());
  await p.click("#borrow");
  await ready(p, "preview");
  assert.deepEqual(previews,["map"]);
  assert.equal(await p.inputValue("#text"),phrase);
  assert.equal((await api("look?at="+at)).last,null);
  if (place==="Moss") await p.click("#send");
  else {
    await submit(p, "Welcome home means "+phrase+", then hang a lantern");
    await ready(p, "confirm");
    assert((await p.innerText("#line")).includes(phrase));
    assert.equal((await api("look?at="+at)).last,null);
    await submit(p, "Yes, try it");
  }
  await ready(p, "say");
  await p.waitForSelector('#scene[data-fire="blazing"]');
  const after = await api("forest?at="+at) as Forest;
  const home = after.clearings.find(c=>c.title===place)!;
  assert.equal(home.logs,3);
  assert.equal(home.things.includes("lantern"),place==="Ash");
  assert.equal(after.last!.status,"merged");
  assert.deepEqual(errors,[]);
  record({event:"goal",issue:after.last!.id,fire:home.fire,logs:home.logs,lantern:home.things.includes("lantern")});
  await p.close();
}

async function study(browser: Browser,mode: string,human: boolean,empty: boolean) {
  report({event:"start",mode,seeded:!empty,scripted:!human});
  const env = {STUDY_SEED: empty ? "no" : "yes"};
  await withForest({setup, env}, async ({url, inspect}) => {
    await visit(browser,url,mode,"Moss",human);
    if (!human) await visit(browser,url,mode,"Ash",false);
    const rows: Fields[] = inspect(outcomes).split("\n").map(s=>JSON.parse(s));
    for (const row of rows) report({mode,...row});
    if (!human) {
      const [seed,variation] = rows.filter(r=>r.event==="lesson");
      const uses = rows.filter(r=>r.event==="turn");
      assert.deepEqual(variation!.woven_from,[seed!.revision]);
      assert.deepEqual(uses.map(t=>t.revision),[seed!.revision,seed!.revision,variation!.revision]);
      assert.deepEqual(uses.map(t=>t.source),["confirmation","map","confirmation"]);
      assert(uses.every(t=>t.outcome==="changed"));
    }
  });
}

const args = process.argv.slice(2);
const human = args[0]==="--play";
const empty = args[1]==="--empty";
if (args.length && !(human && args.length===(empty?2:1)))
  throw Error("Usage: node test/discovery-study.ts [--play [--empty]]");
const browser = await chromium.launch({headless:!human});
try {
  await study(browser,"local",human,empty);
} finally { await browser.close(); }
