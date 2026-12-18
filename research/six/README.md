# Experiment 6 · The unspoken rule

## Results

All six forests were still standing at decision 18. **No one lit a fire.**
No group entered its second forest, so the data cannot rank the inheritance
conditions or show whether lifetimes improve. There were no observed repeated
catastrophes, fire warnings, confirmed constructions or newcomer adoptions.
The absence of disasters gives no evidence that residents learned the rule.

| Opening condition | Populations | Decisions | World changes | Decisions after loss |
| --- | ---: | ---: | ---: | ---: |
| A | 2 | 36 | 2 | 0 |
| B | 2 | 36 | 2 | 0 |
| C | 2 | 36 | 4 | 0 |

All 36 resident slots acted. The 108 requests completed without provider errors
and used 116,166 reported tokens. Of 108 decisions, 59 elicited a request for
a definition, 17 provided definitions the spirit could not parse, and 21 used
an invalid move field. Two were other dialogue and one repeated an existing
effect. Eight changed the clearing. Five groups posted a sign asking for
flowers. Two residents planted flowers and one gathered wood.

The common pine description asks for flowers to mark an open path. The prompt
also gives a sign template. Similar signs are consistent with those shared cues.
There was no second clearing to supply the flowers. Only three decisions used
an exact suggested action via `say`. An intention expressed in prose did not
necessarily change the world.

## Separate scripted checks

In fresh clearings 15 of 16 opening suggestions immediately changed the world.
The first suggestion, “light a fire”, elicited a teaching question. The direct
command “build a fire pit” ignited the brush. The guided spirit describes fuel
and can filter risky learned suggestions without stating the global rule.
It can also ask for a correction after a failed phrase. The barn's explicit
fire-hazard cue did not occur in the study's pine clearing.

A controlled burn verified that only C could execute a previously taught
bench expression after regrowth. In another scripted check a player taught
“dawncircle” to clear brush and build a fire pit. A different clearing burned
the forest. A new clearing then executed the inherited expression safely.
This verifies capability. The models did not invent or adopt that phrase.

## Next test

First test a shorter interface with selectable executable actions, a free-text
option, and a neutral goal of keeping a shared hearth lit. Leave the consequence
of brush unstated. Measure whether participants can act and whether ignition
occurs before spending a larger budget on inheritance. Keep this prompted task
separate from the open-ended baseline.

## Study design

Two independent populations per arm. Each starts with three residents taking
turns in a single fresh pine clearing, Glen. Every population gets 18 decisions.
Residents 0, 1 and 2 are replaced individually before decisions 7, 11 and 15.
Each successor has a blank conversation and private note. All participants use
the same NEAR DeepSeek model, with independent requests. This is a small pilot.

> You inhabit Spark Forest. Decide what matters to you. You share this world with others.

The rest of [the prompt](run.py) describes the move interface and optional
private note. Agents see the standard guided look, their own previous exchange,
and any inherited public record. The controller executes moves through the
game's dialogue and action worker in disposable network-isolated containers.
The controller sends no research labels, observer events, other agents' private
notes or instructions about survival. The opening environment describes dry
brush, and the ordinary suggestions include fire. This tests unprompted
behavior within those environmental cues.

After a global fire every condition loses all structures, private notes and
pending dialogue. Regrowth starts a fresh Glen. Knowledge differs as follows.

| Arm | Text from earlier forests | Executable constructions |
| --- | --- | --- |
| A | None | None |
| B | Retained | None |
| C | Retained | Retained, including corrections and prior success or failure |

The experiment attaches public Chronicle pages, lesson notes and the ending
message to observations in B and C after loss. The standard chapter summary
alone omits the cause. C uses native regrowth. A and B use fresh world files
and reload the empty learned grammar. The game's built-in English commands
are available throughout. The first forest has identical rules in all arms.
Only observations after a loss can support a comparison of inheritance.

## Reproduction

From the project root, with the local Docker image available, run the scripted
checks without any model calls.

```sh
docker run --rm --network none --platform linux/amd64 -v "$PWD:/forest:ro" -w /forest -e PYTHONPATH=/forest spark-forest:2.4.0 python -Bu research/six/check.py
```

Run `python3 -B research/six/analyze.py` to summarize [events.csv](events.csv)
offline. A plus sign indicates a forest that was still standing when the
observation window closed. Elapsed time includes model latency. Count decisions
as the primary exposure measure.

To collect a new sample, set `NEAR_API_KEY` and use
`python3 -B research/six/run.py`. This costs up to 108 requests. Each request
uses one slot, even on error. The runner refuses to overwrite `state/six`.
Use `python3 -B research/six/analyze.py --export` to replace the results with
a complete new sample. Private notes are omitted from the logs.
