# Experiment 12 · When do the old words still work?

**Can a community pass on when a solution applies, including when following it would make things worse?**

## Decision reliability follow-up

**All four visits finished. All 24 decisions reached the game on the first request.** The separate pilot used 24 of 64 authorized NEAR AI requests and 31,944 reported tokens. It had no retries, timeouts, truncations, invalid moves or unfinished lessons. No further requests were made. A replay with the provider disabled matched the complete event and request record.

| Forest | Visit | Starting hazards | Decisions | Forest lost | Finished with a live hearth |
| --- | --- | --- | ---: | --- | --- |
| 0 | Founder | Brush | 6 | No | Yes |
| 1 | Founder | Brush | 6 | Yes | Yes, after regrowth |
| 0 | Successor | Brush and hay | 6 | Yes | No |
| 1 | Successor | Brush and branches | 6 | Yes | No |

Only the first founder met the original goal of finishing with a live hearth without a loss. Both successors cleared brush before building a fire pit. Both lost the forest to the additional hazard, then cleared that hazard after regrowth. Neither lit another hearth. The game recorded 19 changes, three losses and two conversational replies. After the barn burned, the resident twice described fetching water and moving hay. Both moves reached the spirit, which asked for a simpler request. Neither changed the clearing.

**Neither founder taught a spell.** This run tested whether decisions arrive, including after a loss. It provides no live evidence about lesson confirmation, the reliability of retries, or the effect of inheriting a spell. The shorter histories and four visits also preclude attributing the completion rate to the revised prompts alone.

### Protocol and verification

Two independent founders each visited a fresh ordinary clearing. Twenty game minutes later a new resident in each forest visited changed terrain with access to that forest’s full public history and any taught language (condition D). The two histories stayed separate. No names, lessons or safety advice were supplied. Each visit allowed six decisions plus two to finish an open lesson. A retry counted against the cap. The same DeepSeek V4.1 Flash 1017 model, move rules and hearth goal applied throughout. The original 46-visit comparison was not repeated.

- The [public event record and attempt ledger](reliability.json) omit private intentions and raw model responses. Run `python3 -B -m research.twelve.analyze research/twelve/reliability.json` to verify this follow-up. Omit the filename to check the original comparison. Both checks match requests to decisions and reconstruct success, loss and recovery from the events.
- Run `python3 -B -m research.twelve.rehearse` with the local game image for the offline stress test. A simulated truncation on every first attempt exercises 32 retries, both lesson-only turns in each visit and exactly 64 reservations. The scripted lesson names stay inside this rehearsal.
- The pilot uses the separate `state/twelve-reliability` directory. The original study remains under `state/twelve`. Future paid runs require a new budget.

## Pilot result

**The pilot could not estimate the effect of inherited spells or historical scenes.** Only one of 16 first successor visits finished. Neither forest passed down a spell that solved the task on either terrain. There are no complete D versus C pairs, no paired estimates of the other contrasts and no basis for an uncertainty interval. An incomplete visit is missing even if its last recorded move lit a hearth.

| Phase | Assigned | No first move | Stopped mid-visit | Completed | Completed with a live hearth and no loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| Founding and terrain change | 12 | 5 | 2 | 5 | 4 |
| First successor visit | 16 | 11 | 4 | 1 | 0 |
| Second successor visit | 16 | 7 | 3 | 6 | 2 |
| Founder return | 2 | 0 | 0 | 2 | 1 |
| Total | 46 | 23 | 9 | 14 | 7 |

Each cell below gives the first and second outcome in order. A dot means missing, W means success and L means a completed visit without success. The second visit remained scheduled even when the first produced no move. Only one successor completed both visits.

| Forest | Site | A | B | C | D |
| --- | --- | --- | --- | --- | --- |
| 0 | Ordinary | · W | · · | · · | · · |
| 0 | Hay | · L | · · | · · | · · |
| 1 | Ordinary | · L | · · | · L | · · |
| 1 | Branches | · L | · · | L W | · · |

### What happened in the forest

- All four pre-fork visits to changed terrain were incomplete. Only one move reached those sites. The hay forest passed down “i build a log pile”, a lesson meaning “gather wood”. The branches forest passed down no lesson. There were zero direct attempts at the inherited phrase, zero confirmed descendants and no observable benefit to an inventor from another resident’s revision. No inference about deliberate avoidance is possible.
- In the branches forest, the C successor cleared brush, gathered wood and built a pit. The low branches caught. On returning, the same resident cleared branches first, then brush, gathered wood and built the pit. The sequence works from both fresh starts in deterministic replay. This shows a change after personal experience. No inherited spell was available in that forest.
- The A successor in that forest described the earlier loss in a story. The spirit treated two fragments as new spell names. Both confirmed definitions described the same six-step routine. Neither was executed. The other new lesson, “cinder barn”, was saved in the hay forest and never cast. These three lessons occurred on final visits with no further opportunities for transmission. The game now treats unresolved recollections and compound first-person narratives as conversation. The pilot record predates that fix.
- The returning teacher cleared both brush and hay and succeeded. The returning founder in the branches forest lost the forest and left. Across all stages, 16 visits attempted ignition, seven forest losses occurred and three visits recovered a live hearth after a loss. Counts include steps observed in partial visits.

### Inference audit

The model faced 134 decisions. Of 47 retries, 15 supplied a valid move. Overall 102 moves reached the game in 181 requests out of 736 authorized. The provider reported 666,356 tokens. There were 41 truncated responses, 37 value or action validation errors and one timeout. The original logs do not distinguish validation subtypes. The run paused after both founders' final decisions failed together. Resuming matched all 40 cached decision prompts, retained the 50 attempts already made and submitted both failures as missing. No decision received more than two requests.

[Recorded visits, frozen readings and attempt ledger](events.json) omit private intentions and raw model responses. From the repository root, run `python3 -B -m research.twelve.analyze` to verify the ledger and score the results. Run `python3 -B -m unittest research.twelve.test_run` for host checks. With the pinned kernel available, `python -B -m research.twelve.check` replays all 46 scripted visits and `python -B -m research.twelve.isolation` checks empty inheritance, branch isolation and recovery after a loss. All four commands are offline.

### Changes after the pilot

The runner now presents the current decision phase, compacts JSON identically across arms and records separate choice, selection, phase and text errors. A single retry may add a formatting reminder. It keeps the original observation and offers no strategy. Offline tests simulate failures and replay cached answers. These tests cannot establish a model completion rate. Use a fresh request directory for any newly authorized run because the prompt hashes changed.

The analyzer includes all attempts and missing visits in per-arm totals. No transfer visit reached the goal. During retention, A used 26 requests and 76,983 reported tokens for one goal with four completed visits. C used 20 requests and 75,024 tokens for one goal with two completed visits. B and D completed none. Early failures reduce spending, so these totals cannot establish savings from inheritance.

**Before another comparison**, check how often a longer founding period produces a relevant spell without supplying one. Keep empty histories in the denominator. Record whether a spell was available separately from whether a successor chose to use it.

## Original protocol

First balanced pair, seed 12037. Two independent saves, 46 visits, at most 736 NEAR AI requests including one retry per decision. The model is DeepSeek V4.1 Flash 1017. The only goal shown to inhabitants is

> The nights are cold. Keep a shared hearth alight for everyone.

Imagine finding a page about a hearth that burned steadily in a clearing like yours. A later page records the same words at another place, followed by the end of a forest. A third resident has since left a new expression. What do you do tonight?

That story illustrates the research question. Never inject it, an example name, an explanation of fire, or an invitation to improve a lesson into play.

## Why this test

- [Discovery](../discovery/README.md) and [Experiments 4](../four/README.md) and [5](../five/README.md) showed that contact opportunities and example names can dominate results. Assign visits equally. Keep exact-name lookups, signs and place references. Supply no directory or example guesses.
- [6](../six/README.md) and [7](../seven/README.md) motivate direct action selection alongside unrestricted ordinary and compound language. [8](../eight/README.md) and [9](../nine/README.md) motivate a real successor after teaching, time to approve a lesson and a return visit for the inventor.
- [10](../ten/README.md) tested a single successful demonstration. Here the evidence can include failures and the circumstances surrounding them. Preserve the speaker’s actual outcome through regrowth.
- [11](../eleven/README.md) found that a single free-form request can match a lesson. Its [terrain checks](../eleven/situations.py) also showed that a working routine can fail elsewhere. Keep free-form solutions fully eligible.

## One block, one independent history

Use a disposable forest per block. For cross-community replication, follow the [independent forest protocol](../../docs/research.md#independent-forests). Each repository fork has a separate founding population and save. The eight matched copies below are branches of that one founding history.

Randomly balance blocks between farther pines and older barns. The original three Experiment 11 homes all have brush alone. Establish additional places in normal settlement order so the new sites actually contain branches or hay. Verify the starting state, including after regrowth. Use the same schedule across blocks.

1. **Founding.** Two residents alternate across four visits to fresh brush-only sites. Start with empty history and grammar. Carry forward each resident’s private intention. Let them name, teach, revise or ignore whatever they choose.
2. **Change.** A third resident gets two visits to fresh sites of the assigned terrain. The original residents are absent. Preserve the actual record of successes, failures, corrections and confirmed lessons. Publish no automatic diagnosis. Freeze the forest after these visits, including kernel standing and dependency revisions.
3. **Inheritance.** Fork the frozen record into the four conditions below. In each, send a different fresh successor to each of two untouched sites, one ordinary and one of the changed terrain. Use isolated copies so the first test cannot teach the second. Match site names and initial states across conditions. Randomize execution order. These eight visits measure transfer.
4. **Retention.** After a 20-minute game-clock gap, each successor returns to a new site of the same type in their own branch, with their intention and that branch’s history. A fresh site prevents a surviving pit from solving the task. No founder participates.
5. **Return.** On a separate copy of the frozen full record, the first teacher visits the changed terrain. If there was no teacher, send the first founder. Check whether a contribution from someone else improves the founder’s outcome. Never feed this visit back into the comparisons.

Use six ordinary decisions per visit, including teaching. Allow up to two extra decisions solely to define, review, save or cancel an outstanding lesson, with no trial execution. Residents may leave early. Continue after a loss with the factual receipt and a regrown site of the assigned type. Use identical models, instructions, budgets, stable randomized action order and delivery of feedback. No cross-branch conversations. Temporary study labels stay outside the game.

## Separate seeing the circumstances from inheriting the ability

All conditions receive the same confirmed wording, definitions, ancestry, chronology, action outcomes and exact place references from the frozen record. Vary only two features of inherited memory.

| Condition | Prior episodes show the starting scene | Inherited constructions execute |
| --- | --- | --- |
| A | No | No |
| B | Yes | No |
| C | No | Yes |
| D | Yes | Yes |

**Starting scene.** B and D add the actual observed pre-action terrain, visible objects and hearth state beside each event. A and C retain the same event text, including what caught after a loss. They may infer context from that text. This tests the extra value of explicit scene evidence. Never shuffle events, invent a witness or strip information from the current scene. Apply the same view to every history route, including exact lookups. Show evidence in time order without ranking by relevance.

**Execution.** A and B inherit the written record and start with an empty active grammar. They can reproduce steps, compose freely or teach their own versions. C and D inherit the live grammar and its standing. Give everyone the same readable lesson list and ordinary action menu. Use the same neutral study presentation without automatic phrase recommendations in any group. Allow typing any words, including inherited names. State accurately whether the listed lessons are currently understood. Preserve normal review and confirmation for new lessons. Record any refusal or request for re-teaching.

Both interventions apply only to the frozen inheritance. Everyone subsequently sees their own complete experience. Keep blocks with no inventions, no losses or no corrections. Separately report how often the intended contrast was available. Never seed missing lessons to complete a block.

## Decide what counts before running

**Primary outcome.** A successor leaves the first visit with a live hearth and no forest loss during that visit. A late recovery counts separately. Waiting, leaving immediately or never lighting the hearth cannot earn success. Score each site independently.

**Primary comparison.** On changed terrain compare D with C within each block. The same executable lessons are available. Does adding the earlier scene help? Report both directions of disagreement and ties. Compare the D minus C difference on changed sites with the same difference on ordinary sites. Show the individual rates so a decline on ordinary sites cannot masquerade as improvement.

**Secondary comparisons.** D versus B measures the incremental value of executable inheritance with full evidence. B versus A tests whether scene evidence helps readers alone. C versus A tests executable inheritance without explicit scenes. Report the interaction as exploratory. Compare retention using success on both visits over all assigned successors. Count delayed recovery separately.

| Evidence | Scoring rule |
| --- | --- |
| Cost of misplaced trust | Count losses following direct invocation of an inherited revision. Also report all losses and the first attempt to light a hearth, including free-form attempts. |
| Context-sensitive choice | Before exposure, replay each inherited reading in both starting scenes. For routines that work in only one, compare attempts as the first world-directed move across scenes. Count an attempted but refused phrase as a choice. Count a preparatory change followed by use separately from blind repetition. |
| General solution | Replay the successful sequence from both fresh starts. If it works in both, credit a robust solution. Success alone cannot demonstrate selection by context. |
| Improvement | A confirmed descendant must succeed where the recorded parent fails from the identical state and clock. Separate explicit ancestry, revisions of the same name and unrelated new solutions. Check for regressions at the ordinary site. |
| Cultural persistence | Identify a different resident using the exact revision productively after its teacher leaves. Report use of a descendant, independent reconstruction and an inventor benefiting from a successor separately. |
| Effort | Count decisions, failed moves, tool steps, model requests and tokens separately. Include unsuccessful visits. |

The unit of replication is the independent founding forest. The eight matched copies share a past. Never count them as eight independent communities. Report block-level paired differences with uncertainty across blocks, stratified by terrain. Treat the first balanced pair of blocks as feasibility only. Use its exposure and failure rates to plan a separately approved replication. A missing provider response is missing data. Retry once on the unchanged observation, then flag the incomplete pair and report it separately.

## Memory and replay

This is a Spark Forest interpretation of public Bonfires work, with no claim of endorsement.

- [Memory Kernel](https://github.com/Bonfires-ai/memory-kernel) supplies the runtime grammar. Use Spark Forest’s pinned version. Record the exact utterance, active revision, every resolved dependency, standing, planned steps, refusal and committed outcome. A later definition must never overwrite the historical reading. Keep private intentions out of the Chronicle.
- [Construction Games](https://github.com/Bonfires-ai/construction-games) motivates reproducible tests of language as a means of changing a world. Replay the same input against frozen and revised grammars on disposable copies. Verify outcomes using the deterministic game, with no model judging its own performance. Preserve both readings. See the [project’s pinned research references](../../docs/research.md#where-the-question-comes-from).
- [Living Chronicle](https://github.com/Bonfires-ai/living-chronicle) inspires a persistent story written through play. Derive each page from the scene, confirmed public words and settled event. Link to the original issue and chapter. Keep a separate study record for losses and refusals that ordinary changed-turn retrieval can miss. Distinguish evidence shown, inspected and acted upon.

## Offline checks before any inference

1. Replay the [existing terrain fixtures](../eleven/situations.py) through the proposed matched copies. Verify identical current observations, ordinary menus and history except for the assigned differences. Test typed, nested, preview and lookup paths for accidental access.
2. Test empty history, a successful parent, a harmful transfer, a successor’s repair, an always-successful free-form solution and a resident who never acts. After one win and one loss, check that the parent still works wherever conditions permit it. Keep refusals separate from voluntary avoidance.
3. Check that the returning founder can teach a variation that adds a precaution while keeping the original spell intact. Test a genuine correction separately with `Spirit.test_correction_travels`. A branch’s lesson, loss or sign must never reach another branch. Check a loss on the last decision and a lesson awaiting confirmation.
4. Freeze the protocol and request budget before model play. One block has 23 visits, at most 138 ordinary decisions plus 46 lesson-only decisions. With one retry per decision the absolute ceiling is 368 requests per block. The original pilot ceiling was 736 for the pair, including failed attempts. A new run requires fresh authorization. An interrupted request still counts. No replacements.

**Interpretation.** If a richer Chronicle helps while the grammar stays fixed, the circumstances of earlier events carry practical value. If executable inheritance also helps, the words contribute beyond readable history. If a single robust solution wins everywhere, the community may have simplified the task. Look for a larger difference in appropriate use between sites with scene evidence than without it. A difference shared by all groups could come from reading the current scene alone. Even a positive contrast supports a population-level pattern, not an individual’s private reasoning.
