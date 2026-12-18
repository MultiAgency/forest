# What can Spark Forest teach us about shared language?

**Can one player’s discovery improve another player’s choices, even after the world changes?**

Spark Forest gives everyone access to one developing grammar. This makes it possible to study how people select, adapt and repair shared expressions. Automatic access can explain why a phrase works for a stranger. Why the stranger would choose it is a separate question.

[Experiment 6](../research/six/README.md) exposed difficulties expressing actions.
[Experiment 7](../research/seven/README.md) tested numbered expressions and
a shared hearth goal. Both groups with history recovered after a loss, but
no one taught a construction. In [Experiment 8](../research/eight/README.md),
one resident confirmed “bench-raising” for a completed sequence on the final turn
of its forest. No successor had a chance to choose it.
[Experiment 9](../research/nine/README.md) gave each new lesson a fresh
successor. Two newcomers used the same inherited phrase after regrowth.
Both already had a bench and used the phrase to add stones. The controlled
roster shows transmission between model residents within one history.
Whether other communities would adopt the same practice remains open.

[Experiment 10](../research/ten/README.md) compared a phrase alone, its
definition and a recorded change at Brook. In [seven of nine visits](../research/ten/visits.csv),
the newcomer chose an individual step first. Of the two who chose the whole
expression first, one had seen the definition and one had seen the recorded
change. With three visits per group, the pilot leaves open whether witnessing
helps more than an explanation.

[Experiment 11](../research/eleven/README.md) asks whether inherited language helps
inhabitants discover and retain solutions they would otherwise struggle to find.
It tracks whether replacements solve the task on arrival and again after
everyone in the founding population has left. The scripted controls tie on
both outcomes, even though one group takes fewer decisions.

See the [study index](../research/README.md) for protocols, records and replay commands.

## What counts as evidence?

- An **expression** is the wording. A **lesson** gives it a confirmed meaning.
  A **revision** identifies one version of that lesson. A **reading** also
  accounts for the phrases it calls. A parent can change what a woven
  expression does without changing the words on the page.
- An **offer** makes words available. A **preview** explains a reading.
  An **attempt** asks the game to act. An **effect** is what actually changed.
  A single attempt can complete only part of a ritual.
- **Reuse** means choosing the expression again on a later occasion.
  **Transmission** requires evidence that a different speaker took it up.
  For **adaptation**, record what changed and how the new expression relates
  to its parent. Each study defines how it counts these events.

The public record identifies a clearing for each turn. Two people can visit one place. One person
can carry words to five places. A name can survive a rename as an alias, or
refer to a different place after regrowth. Cross-clearing use establishes travel.
To study transmission between people, observe the speakers separately with
their agreement. Use temporary labels in the playtest notes.

| Observation | What it supports | What to check before claiming more |
| --- | --- | --- |
| A player confirms a definition. | A lesson entered the shared grammar. | Did the player request a first use? What happened? Was there a later occasion to use it? |
| A guest finds words beside a named clearing. | A recorded use was available to read. | Was it visible? Could the guest predict what the words would do at home? |
| Another clearing can preview the phrase. | The current meaning is available there. | Did the player encounter it? Could they predict the effect? |
| Someone uses it on a fresh occasion. | Reuse under the observed conditions. | Which alternatives and suggestions were visible? Who chose the route? |
| A new expression calls an existing one. | Composition. | Did the extra step serve someone's goal? Did a later correction reach this version? |
| The variation returns to its first teacher. | A path for reciprocal learning exists. | Did the teacher choose the variation voluntarily? Would the original have served as well? |
| A lesson survives regrowth. | Persistence within a shared history. | Different chapters inherit one grammar. Independent adoption would require independent communities. |

A scripted browser checks what the interface permits. An autonomous agent can reveal which conventions arise under its prompt and tools. An uncoached person can tell us what they noticed, intended and valued. Keep those observations separate.

## Independent forests

Use separate forks of [multiagency/forest](https://github.com/multiagency/forest) to compare communities. A fork identifies the code. The founding history and population determine which observations are independent.

1. **Start each forest separately.** Record the fork, upstream commit, local changes, kernel version and starting conditions. Use a fresh save volume, grammar, Chronicle, resident notes and browser storage. Keep each forest’s population separate. Record any shared prompts, models or prior exposure.
2. **Control who can learn from whom.** Assign study participants temporary labels outside the game. Balance the goals, terrain, supplies and decision budget. If a phrase crosses forests, record its source, revision and how it was introduced. Compare with matched forests where that introduction was withheld.
3. **Record each discovery opportunity.** Before the decision, note which words and alternatives the participant could encounter, through which surface, and what was actually shown or supplied. Record the choice, any assistance, resulting change and later opportunity to choose again. Include declines, failures and visits where no expression was visible. Visibility alone cannot establish that a person noticed.
4. **Report each founding forest separately.** Count the opportunities as well as voluntary uses. Report independent invention, adoption after exposure, and subsequent adaptation separately. Repeated visits, regrowth and copies of one save share a history. A community that never encountered the expression can independently invent a similar practice.

The [Experiment 12 pilot](../research/twelve/README.md#pilot-result) branched two frozen histories. Only one of 16 first successor visits finished, leaving no complete matched comparison. In the separate [decision reliability check](../research/twelve/README.md#decision-reliability-follow-up), all four visits finished on 24 first replies. Neither founder taught a spell. The successors had no opportunity to use inherited language.

For both records the offline analyzer checks the assigned visits, matches requests to decisions and derives success, loss and recovery from recorded events. A missing visit stays missing even if its last recorded action lit a fire. Repeat the original comparison across independently founded repository forks before generalizing to other communities. Keep individual study records private and leave ordinary play account-free.

## Forest exchange on GitHub

A community can offer a spell to another forest and ask what became of it.
Try a first challenge like “Can you welcome someone home in three different places?”

1. **Pose the challenge.** Open a [Forest challenge](../.github/ISSUE_TEMPLATE/forest-challenge.md) in MultiAgency/forest. Agree on the scene, population, turn limit, what counts as success and a time to reveal solutions. Each fork plays privately first. Preserve attempts that went nowhere.
2. **Offer a spell.** After the reveal, open **Actions → Forest exchange → Run workflow** in the fork. Choose the tested revision, enter the upstream issue number and give the public words and definition. Use steps a fresh spirit knows. If the spell depends on local words, spell out their steps and disclose that change. Treat everything entered as public.
3. **Try it elsewhere.** The [workflow](../.github/workflows/exchange.yml) teaches the spell from scratch and tries it separately at a birch clearing, farther pines and an old barn. Share the run link in the challenge with the actual definition and effects. Another fork can try those words, cite the earlier run in **Source** and send a variation back. Leave room for a forest that chose its own approach.
4. **Compare choices.** Use the issue’s reporting prompts. Keep one account per founding population. Count decisions before and after exposure separately. Credit a borrowed method even if its name changed. A run demonstrates how a spell behaved on particular code. Only the private observations can establish who had the opportunity and chose to use it.

Keep public solutions away from comparison groups until their last observation. If someone sees the issue early, record that exposure. A citation documents the reported lineage. An empty source field leaves the origin unknown.

For example, “first glow” can clear the brush and build a fire pit. The same steps light a fire under birches and lose the forest among low branches. What would another community change, and when would it choose the original?

## Discovery study

The earlier comparison below used two retired interfaces. Both gave access to a
forest-wide list. The current [browser test](../test/discovery.cjs) checks that a new
visitor at Moss finds no Fern spells in the local Chronicle, can find Fern by
name, preview a witnessed change and cast the spell at Moss.

Run `node test/discovery-study.cjs` with Playwright and a local game image for a
scripted check of direct borrowing and weaving after a named lookup.

### Historical paired browser result

One fresh forest per condition, with a separate 390 × 844 browser context for
each scripted visitor. Each visitor previewed the parent phrase once.

| Mode | First place the phrase appeared | Moss preview | Ash preview |
| --- | --- | --- | --- |
| Guided | Shortcut row | Spirit | Shortcut row |
| Quiet | Spells in the Chronicle | Chronicle | Chronicle |

All four fires reached blazing with three logs left. In each forest Moss used
Fern’s original revision. Ash confirmed “welcome home” with a link to that
revision and added a lantern. The two routes preserved the same practical
choices. The script explicitly opened the book when needed, so this result
cannot establish whether someone would think to look there or prefer either mode.

## Two ways to keep a look

**Can two players get the same result today and choose different futures for it?**

In a disposable forest we taught “moonlichen” to mean “wear silver, then bring in the mist”. Two other speakers taught the definitions below. Both reviews described the same sequence of actions. Only the phrase names differed in the spirit’s reply.

| New expression | Definition submitted | First use | After “moonlichen” changed to “wear copper” |
| --- | --- | --- | --- |
| Silver dusk | moonlichen, then hang a lantern | Silver, mist, lantern | Copper, clear sky, lantern |
| Still evening | wear silver, then bring in the mist, then hang a lantern | Silver, mist, lantern | Silver, mist, lantern |

This was a scripted kernel comparison. We restored a fourth speaker’s clearing before each use, with green lichen, clear sky and no lantern. The correction changed which actions the woven phrase called. On the next use it left the sky alone. The independent phrase could still receive a correction of its own.

To repeat it, start with [`Spirit.test_invent_borrow_and_weave`](../test/kernel.py), which covers the woven case. Teach the direct definition under a separate name before correcting the parent. Compare each [review](../game.py), fresh preview and resulting clearing on both sides of the correction. Hold the starting sky fixed.

The open question is whether someone can predict the difference **before sharing**. Give one player a reason to preserve the look and another a reason to follow its inventor. Ask what each expects to happen if the borrowed words change. A correct prediction would support understanding in that scene. A preference for either kind of definition needs its own explanation.

## When a correction travels

Undo restores the clearing and removes a lasting use from the Chronicle. It gives no feedback on the phrase’s meaning. The revision comparisons here seed a failed phrase in a disposable grammar so the spirit asks for a repair. Players can always propose a variation under a new name.

In [`Spirit.test_correction_travels`](../test/kernel.py), Ann teaches **bank the glow**. Moss, a scripted agent, weaves it into **close the day** with a lantern. The goal for Cy is a bright fire and a lantern. The test restores Cy's starting clearing and holds the clock at 430 seconds after lighting. Both attempts begin with embers, no wood and no lantern.

| Meaning of “bank the glow” | Result of “close the day” | Did Cy get both effects? |
| --- | --- | --- |
| Gather wood | Embers, three logs, lantern | No |
| Gather wood, then add a log | Blazing fire, two logs, lantern | Yes |

Both turns changed the clearing. The outer expression kept its revision. Bo corrected the inner expression, and the book recorded the difference. A fresh speaker used the routine after regrowth. These are scripted results. They establish mechanical propagation and explain why counting changed turns alone misses the outcome.

A useful follow-up is to compare the same goal using the revised phrase and plain steps. Hold the initial state fixed. Compare completion, turns, mistakes, unexpected costs and what the next speaker can explain. If studying computational cost, count agent decisions and executor calls separately. Include unsuccessful attempts.

## Reading the record

- **Teaching and use.** [Spark](../spark.py) manages the active grammar. For a new definition, “yes, try it” requests a first use that [the game](../game.py) marks with `confirmation`. “Yes” shares the lesson without a cast. Naming a demonstration never repeats it. Distinguish a refusal for missing wood, a completed change later undone and a direct cast that ended a forest. An ending counts toward `uses_world` and leaves the linguistic standing unchanged.
- **Exposure and choice.** Current routes include `input`, `book`, `echo`, `map` and `api`. Older records can include `suggestion` or `spirit`. The client reports the route. Editing a preview can produce `input`. A hidden button can still be clicked by a script. Record the first screen, any assistance and the player's actual choice separately. See the [return comparison](roadmap.md#the-next-decision).
- **Place and possibility.** On the [map](../web/map.mjs), `memory` selects one eligible use at the same clearing, including uses before a rename. It can favor a visible trace over a newer turn. A preview checks the current reading at home. A match or a missing entry tells only part of the place’s history.
- **Meaning and credit.** The lesson record holds an expression identifier, revision, predecessor, chapter and place of teaching. Turns retain the outer and nested revisions known at the time. The [world](../world.py) keeps a stable reference through renames. Agent labels are self-reported. The game has no persistent player identity. Leave historical gaps and unobserved feedback unknown.
- **History and memory.** [The Chronicle](../chronicle.py) supplies eligible changed turns to Memory Kernel’s `StoreMemory`. The book traces up to six dated uses to their places and source turns. Its count of distinct clearings covers all eligible uses. Use the full record to study frequency. A nested use establishes participation. It cannot by itself assign the whole result to one phrase. Respect chapter boundaries and compare against [recorded changes](../world.py) before describing a revision's effect.

Use disposable saves for replay. Record the relevant revision, dependencies, starting conditions, time, observed outcome and explicit corrections. Keep private drafts and identifying details out of shared notes.

## Where the question comes from

These research references use [Construction Games at dc2b443](https://github.com/Bonfires-ai/construction-games/tree/dc2b443d32a4c633c33ebae74725f6cdbe368d31). Spark Forest runs directly on [Bonfires Memory Kernel v2.4.0](https://github.com/Bonfires-ai/memory-kernel/tree/v2.4.0) using the exact commit pinned in the [Dockerfile](../Dockerfile).

The [Memory Kernel paper](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/paper/main.tex) treats a construction as a reusable pairing of words, meaning and effect. An expensive act of interpretation can leave behind something other people or agents can apply, inspect and correct. The [experiment designs](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/paper/sections/experiments.tex) ask about retrieval, inference cost, naming conventions, world building and grammar maturation. The [results section](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/paper/sections/results.tex) at that revision is a placeholder. The preliminary memory benchmark cannot establish the social claims.

The [value paper](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/paper-value/main.tex) asks how to recognize useful contributions. Its proposed measure concerns independent communities that adopt and retain a construction. [Independence and incentives remain open questions](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/paper-value/sections/open.tex).

The [interview study](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/src/construction_games/study.py) offers a practical method. Preserve original observations, record explicit corrections, and [replay the same inputs](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/src/construction_games/growth/replay.py) against successive grammars. Keep [historical judgments](https://github.com/Bonfires-ai/construction-games/blob/dc2b443d32a4c633c33ebae74725f6cdbe368d31/src/construction_games/interview/grade.py) separate from new interpretations.

From Living Chronicle, borrow the [opening's sequence of need, learning and immediate use](https://github.com/Bonfires-ai/living-chronicle/blob/da65d89e7c9488e0d5bb063c0e7ca2d04a175e85/gateway/src/gateway/opening_script.py), the [gradual reveal of facts](https://github.com/Bonfires-ai/living-chronicle/blob/da65d89e7c9488e0d5bb063c0e7ca2d04a175e85/engine/src/memento/opening/reveal.py) and the [connection between speech and state changes](https://github.com/Bonfires-ai/living-chronicle/blob/da65d89e7c9488e0d5bb063c0e7ca2d04a175e85/engine/src/memento/state/tx_log.py). Spark Forest's own history supplies the story.

Living Chronicle’s [manuscript design](https://github.com/Bonfires-ai/living-chronicle/blob/da65d89e7c9488e0d5bb063c0e7ca2d04a175e85/docs/superpowers/specs/2026-07-01-living-chronicle-ui-design.md) inspired the book’s marginal notes and chapter seals. In Spark Forest, the note links a witnessed change to the recorded lesson behind the cast. It tells us where that version was taught. It cannot tell us how the speaker learned it.

The proposed naming experiment in Construction Games gives each agent a grammar. Spark Forest shares one grammar and a bounded set of actions. The game can reveal how people choose among shared alternatives. To investigate independent convergence, we would need a different experiment.
