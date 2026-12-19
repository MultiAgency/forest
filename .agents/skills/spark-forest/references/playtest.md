# Testing a choice in Spark Forest

| Kind of check | Where to start |
| --- | --- |
| Fast automated smoke checks | `npm test` and `python3 -B test.py` |
| Deep boundary checks | Run `python -B test.py --kernel` in the kernel environment or choose a disposable browser journey below. |
| Human observation | See **Hand the choice to a player** for `--play-guest` and `--play-return`. |

Start from the repository root. For an observed problem, reproduce the first mismatch. For a design question, name one competing explanation and change a condition that would distinguish them. Use a disposable forest. A loopback URL can still point at a real save.

Before testing a running build, verify the browser can load it. With PixiJS prepared, run `python3 -B scripts/check_startup.py http://127.0.0.1:8791 --mode regular` for the regular local game. It verifies the served assets, worker and public forest without entering a clearing. A stale process can serve the current HTML while returning 404 for its scripts. Keep scripted turns in the disposable journeys below.

## Choose the nearest check

| Player experience | Run first | Follow the decision |
| --- | --- | --- |
| A draft disappears, an answer arrives late or a review changes | `node --test test/conversation.test.ts` | [Conversation](../../../../web/src/conversation.ts) owns the prompt and turn. [Dialogue](../../../../web/src/dialogue.ts) sends requests. [Controls](../../../../web/src/controls.ts) display the result. |
| A player wants to name several recent steps | [Private lesson check](../../../../test/lesson-preview.ts) below | After six turns, say “Call that emberveil”. Decline, share and revise in separate attempts. Check that approval never repeats the steps. |
| A preview or first trial could cost the forest | `node test/hesitation.ts` | Compare the forest-loss warning and hesitation on **Preview** and at lesson review before “Yes, try it”. A blocked request gets no loss warning. **Yes** there only remembers and leaves the clearing intact. |
| Learning and casting sound alike or a sound setting is lost | `node test/sound.ts` | Compare the last note of the same spell. Reload with sound on and off, then try a first gesture. |
| The greeting recalls a change that no longer shows | `python -B test.py --kernel -k test_arrival`, then [discovery](../../../../test/discovery.ts) below | Compare `arrival_memory` with a map lookup after undo, replacement or a fire going cold. The greeting needs a surviving trace and leaves the spell unnamed. |
| The spirit misreads the hearth or interrupts typing | `dialogue` below | Compare `game.Dialogue.listen` with the visible stage. Check that listening leaves available actions in place, then type a new request. Check the [cost](../../../../actions.py) and the saved turn. |
| A borrowed look changes too much or feels identical everywhere | **One phrase, two clearings** below | Compare the approved steps, the saved change and its appearance in each place. |
| Can someone predict which spell will follow a correction? | **Two ways to keep a look** below | Record a prediction before approval. Then compare fresh previews, casts and the earlier record. |
| An example works but a variation is missing | `pattern` | Compare [local words](../../../../game.py) and the Chronicle before and after the first effective cast. Recognition while typing reflects experience in this place. |
| A visitor knows only a clearing’s name | **Hand the choice to a player** below, then `transfer` | Compare `game.place_memory` with the [map](../../../../web/src/map.ts). Verify that the reported effect occurred there and that a partial name clears it. |
| A teacher returns after someone adapts their words | `transfer` alone, then all scenarios | Follow the [notice](../../../../web/src/news.ts), a deliberate lookup by name, the preview and the [book](../../../../web/src/book.ts). |
| A fire stage, cost, undo or recorded effect feels wrong | `python3 -B .agents/skills/spark-forest/scripts/check_hearth.py` | Compare [actions.resolve](../../../../actions.py), [world.tend and Change.recorded](../../../../world.py) and [chronicle.passage](../../../../chronicle.py). |
| A place, teacher or correction seems to have changed history | `python3 -B test.py` and the relevant kernel test below | Check [place names and aliases](../../../../world.py), [lesson revisions](../../../../chronicle.py) and the exact saved use before changing the prose. |

## One phrase, two clearings

For a first attempt, give the second speaker a goal without naming a command. “You like the fog in Fern’s woods. Bring it home and keep your spirit copper.” Watch what they try before opening the book or offering help. Making a place feel right can be a complete success even if they never teach a phrase.

For a controlled replay, use two browsers in separate clearings in a disposable forest. Start Moss with copper lichen and a clear sky.

1. Fern teaches “moonlichen” as “wear silver, then bring in the mist”. Have Moss preview it at home. Can they predict what would change? Cancel and verify both clearings and any draft are intact.
2. Compare “bring in the mist” with “moonlichen” followed by “wear copper”. Reset the sky and color between attempts. Both routes give Moss the same look. Start with green lichen and repeat. Which route preserves the current color?
3. From green lichen and a clear sky, have Moss teach “copper veil” as “wear copper, then bring in the mist” and reply “Yes, try it”. Let Fern preview both names. Open a second tab on Moss and verify that Undo is absent. Use Undo in the original tab, then reload. Check that green returns, the mist lifts and Fern’s clearing stays intact. Fern can still use the phrase or weave a variation. Check the Chronicle for the difference between teaching a meaning and keeping its effect.

Trace the first difference to its source.

- **Meaning and history.** In the kernel environment, run `python -B test.py --kernel Spirit.test_invent_borrow_and_weave`. This covers a linked variation that adds a lantern, a correction, undo and an unchanged use. A phrase built from another phrase follows its later corrections. A definition written with independent actions can diverge.
- **Saved effects.** Run `python3 -B test.py ActionSelection.test_lichen_is_a_reversible_effect Forest.test_sky_does_not_change_the_fire`. Trace [the actions](../../../../actions.py) through [world.tend and Change.recorded](../../../../world.py). Check unrelated belongings, fire stage and wood at a fixed time.
- **Appearance.** Run `node --test test/clearing.test.ts`. Follow [the clearing model](../../../../web/src/clearing-model.ts) into [the drawing](../../../../web/src/clearing.ts). Use **Visual study** below to compare PixiJS and SVG on phone and desktop. Check that the same choices remain legible with reduced motion. The study uses fixtures and cannot prove a lesson was shared.

## Two ways to keep a look

**For human observation**, use the goals under “Trust in a shared language” in the [roadmap](../../../../docs/roadmap.md). Give each person one first encounter. Record their first choice before help. Keep the scripted comparison and its answers out of sight.

**For a scripted replay**, start with `python -B test.py --kernel Spirit.test_invent_borrow_and_weave` in the kernel environment. It covers the woven case. To compare both paths, use a fresh disposable forest with a fixed clock.

1. At Fern, teach “moonlichen” as “wear silver, then bring in the mist” and try it. At Moss, submit “Silver dusk means moonlichen, then hang a lantern”. At Ash, submit “Still evening means wear silver, then bring in the mist, then hang a lantern”.
2. Capture both [first views](game-ui-ux.md) before approval. Only Silver dusk should say it follows changes to “moonlichen”. To repeat the [prototype comparison](../../../../docs/research.md), reset the scene in a disposable copy and add only “I’ll keep these steps if other spells change.” to the plain review. Exercise **Share** and typed “Yes, try it” in separate runs.
3. At Reed, preview and cast each phrase from green lichen, clear sky and no lantern. Both should give silver, mist and a lantern. Restore with “wear green, then clear the mist, then clear the lantern” between casts. Undo would remove the witnessed use from the Chronicle.
4. As in `Spirit.repair` in [kernel.py](../../../../test/kernel.py), seed only the failed standing needed to invite a correction. At Fern, say “moonlichen”, teach “wear copper” and confirm it. Repeat both previews and casts at Reed. Silver dusk should give copper and a lantern, leaving the sky alone. Still evening should keep silver, mist and a lantern.
5. Check that the Chronicle keeps the earlier silver use and credits “moonlichen” only in Silver dusk. In a separate check, hold two fresh proposals across the correction. Only the woven one should require another review.

## Visual study

Run `./run.sh study` and open [the local clearing](http://127.0.0.1:8797/study). This mode needs Python 3. The [asset script](../../../../scripts/prepare_pixi.py) verifies the pinned PixiJS archive and caches it under `state/pixi`. Only the first download needs access to the npm registry. No Docker image, player or save is needed.

The [study](../../../../test/visual/study.ts) feeds local examples into [the game's clearing](../../../../web/src/clearing.ts). Choose **Cold**, type “tend the fire” and switch between PixiJS and SVG. Check the draft, the spirit's response and the fire stage. **Learn** and **Echo** demonstrate memory gestures without teaching the forest.

With Playwright and Chromium available, run `node test/visual/check.ts` in a second terminal. The [browser check](../../../../test/visual/check.ts) exercises phone and desktop layouts, six terrains, four fire stages, belongings, recognition, reload and WebGL loss while tending. It changes the device pixel ratio (DPR) from 1 to 2 to 3 and back to 1. The same canvas should keep its CSS size and render at up to 2×. For a different port, set `PREVIEW_PORT` in both terminals.

For real lessons, stop the study with Ctrl+C and run `./run.sh preview`. The preview uses the standalone Docker image described under “Run locally” in the [README](../../../../README.md). [The playable game](http://127.0.0.1:8797/) saves separately in `state/pixi/save/local`. The fixture at `/study` stays isolated. Ctrl+C stops the preview and preserves its save. Use a fresh disposable forest for scripted teaching.

## Browser journeys

Use Node 26, `npm ci --ignore-scripts`, `npm run build`, Playwright with Chromium, Docker and a local image built from the same tree. The last journey also needs Playwright’s Firefox and WebKit. `npm run test:browser` runs every journey below in order. See “Run locally” in the [README](../../../../README.md). Run `node --input-type=module -e 'import { chromium } from "playwright"'` to check module resolution. [CI](../../../../.github/workflows/tests.yml) pins the tested version. Interactive scenes also need the full Chromium browser, which `playwright install chromium` provides. If `web/pixi.min.mjs` is missing, run `python3 scripts/prepare_pixi.py` first.

Save every capture outside the checkout, at an absolute path under your session's temporary directory. A bare filename lands in the repository root. The [discovery](../../../../test/discovery.ts), [lesson](../../../../test/lesson-preview.ts), [wishes](../../../../test/wishes.ts) and [hesitation](../../../../test/hesitation.ts) journeys take a new screenshot directory as their last argument and refuse a relative one.

The [return check](../scripts/check_return.ts), [discovery study](../../../../test/discovery-study.ts), [hesitation check](../../../../test/hesitation.ts) and [sound check](../../../../test/sound.ts) each start a [disposable forest](../../../../test/browser.ts). The setup copies the game code and web assets, binds to loopback, verifies startup and keeps game time independent of the browser. The save disappears with the container.

~~~sh
node .agents/skills/spark-forest/scripts/check_return.ts dialogue
node .agents/skills/spark-forest/scripts/check_return.ts pattern
node .agents/skills/spark-forest/scripts/check_return.ts transfer
node .agents/skills/spark-forest/scripts/check_return.ts
~~~

The last command runs all three in one forest. Earlier lessons and existing clearings change the vocabulary and terrain. In `transfer` alone Fern starts in the pines. In the combined run Fern starts in the meadow. Use the same setup when comparing one variable. The [standalone build](../../../../Dockerfile) uses Bonfires Memory Kernel 2.4.0. Run `./run.sh` once to build it or use the build command in the [README](../../../../README.md). The default image is `spark-forest:2.4.0`. Set `SPARK_TEST_IMAGE` to test a specific tag of that build. Exit 1 reports gameplay findings. Exit 2 means the exercise stopped early.

**Read the first view before the click.** Playwright can scroll a control into view. The report labels returning players’ buttons and map details `full`, `partial` or `outside` by overlap with their scrolling area and the viewport. Inspect the screen for masking, wrapping and the keyboard. A clipped line can still be reachable. A visible one can go unnoticed.

**Check the guest record.** Deny storage and find Cinder Vale by name at three sizes. The map shows one witnessed change. The variation happened at Moss. Check that searching a partial name clears the record. Looking and scrolling should produce zero POSTs.

**Follow the return.** Fern taught a way to relight. Moss added a lantern. Check that the notice names the variation without adding it to the local spell list. After reload, find the original in the Chronicle and the variation by looking up Moss. Compare a preview with a cast. Verify three logs remain, a lantern appears, one new turn lands and both places appear in the history.

For two fresh visitors who each start without the inherited spell, run `node test/discovery-study.ts`. One repeats a witnessed use and one builds on it. The scripted route supplies the place name. Human discovery needs separate observation.

For the private lesson check, run `node test/lesson-preview.ts <disposable-loopback-url>` on a fresh, empty server. Compare `/?review=visual` with the default verbal review at the same place. Only the reviewing tab should show the proposed lichen or sky. **No thanks** should reveal any changes the other visitor made meanwhile. See “Private visual review” in the [baseline](../../../../research/baseline/README.md).

For first arrival, held Enter, draft recovery, two visitors at the last log, delayed requests, renames and map borrowing, run `node test/discovery.ts <disposable-loopback-url> <new-screenshot-directory>` against a separate fresh world. The [journey](../../../../test/discovery.ts) teaches public phrases. [CI](../../../../.github/workflows/tests.yml) shows the isolated setup.

In the final sequence, visitors teach by typing and pressing Enter. They name a single action, decline and accept a lesson, borrow a greeting, weave it into a second ritual and ask about its last direct use. They also open the Chronicle to follow the words through regrowth. Check the lesson before its first use, the two places that gained only stones and the one that gained both stones and a bench. Canceling a preview must restore the draft without spending a turn. Run the whole journey in order on one fresh server because earlier visits affect the terrain and vocabulary.

## Hand the choice to a player

Fern taught the spirit “wake the coals” at Cinder Vale. Moss added a lantern and called the result “welcome home”. Tonight Fern returns to cold ash, three logs and no lantern. Both phrases could help. Only one is a memory here.

Use the setup in **Browser journeys** above and a graphical desktop. Run one command per attempt. Setup stays off screen. Keep the terminal out of sight and give just one goal from “Try it without giving away the words” in the [roadmap](../../../../docs/roadmap.md).

~~~sh
node .agents/skills/spark-forest/scripts/check_return.ts transfer --play-guest
node .agents/skills/spark-forest/scripts/check_return.ts transfer --play-return
~~~

- **Fresh visit.** A 375 × 812 browser opens with an empty map. Tell the player only the name and their goal. Observe whether they look, enter the clearing, act or leave. An interactive guest starts without saved data. The automated check goes further by denying storage.
- **Return.** A 390 × 844 browser opens at Cinder Vale after the notice about Moss. Both browsers can make the same changes. The player can ask, open the book, type, look up Moss or leave the clearing as it is. Observe what they expect before they spend anything. Genuine recall requires someone who taught their own phrase earlier.

Game time stays fixed. Close the tab to discard the forest. Rerun to reset it. Reloading preserves world changes. Omitting `transfer` includes the earlier dialogue and pattern scenes. An interactive run checks setup and leaves the choice to the player. Run without a play flag to verify scripted outcomes. A physical phone needs a separately reachable, disposable forest.

## When the story and the state disagree

In the configured kernel environment, run `python -B test.py --kernel Spirit.test_correction_travels` or substitute a test below. Run the full `python -B test.py --kernel` suite for shared grammar changes. Report any untested layer explicitly.

- **Which return?** A reload can recover a pending definition from this tab. An independent browser at the same clearing must never inherit it. Restarting the server reloads confirmed grammar. Regrowth keeps shared words, starts new clearings and opens a new chapter. Test the right boundary in a disposable forest. For changes to [Spark](../../../../spark.py), compare the taught phrases, place of teaching, standing and a nested preview across restart.
- **What was approved?** `test_edit_and_cancel_are_bound_to_one_question` and `test_changed_dependency_needs_a_new_confirmation`. Check the [move contract](../../../../web/play.md). Unsent text lives in the tab.
- **Did the action land?** `test_poll_cannot_mix_a_new_reply_with_the_old_clearing`. Compare the issue, the matching world snapshot and the displayed clearing. A newer poll can supersede an older one. A lost response leaves the outcome uncertain.
- **Did a correction help?** `test_correction_travels`. Hold supplies and clock fixed. Compare the original goal, the outer phrase and the changed inner revision. Use the test’s seeded failure to exercise a revision. Undo alone must leave the lesson and its standing intact.
- **Who deserves credit?** `test_namesake_does_not_inherit_credit_across_regrowth` and `test_book_through_regrowth`. Inspect the recorded place, chapter, revision and effective change. A second clearing cannot establish a second person. A reused name proves little.
- **What can a visitor infer?** `test_map_only_quotes_live_exact_and_effective_uses`. Compare [map discovery](../../../../web/src/map.ts) and `game.place_memory` with what actually happened under the place name at the time.

[Kernel cases](../../../../test/kernel.py) · [Research limits](../../../../docs/research.md) · [Visual checks](../../../../test/visual/check.ts)

## Design references

The [GameDev collection](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) informed these checks. [Game Loop](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/workflows/game-loop) and [task routing](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/router) informed the development workflow. [Browser playtesting](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/web-engines/web-game-playtest) and [input](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/disciplines/input-systems) inform replay and repeat presses. [Dialogue](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/disciplines/dialogue-systems) and [utility AI](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/disciplines/ai-behavior-trees-utility-ai) inform choice, cost and eligibility. [Visual novel](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/genres/visual-novel), [survival crafting](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/genres/survival-crafting) and [save systems](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/main/skills/disciplines/save-systems) inform branching, resources and continuity.
