# Experiment 13 · The birth of a spell

**When does an experience become worth naming?**

The model study uses two matched blocks of three isolated forests. Each
population has its own save. The offline controls below use separate saves
and scripted decisions.

| Forest | Answer when asked about a spell | Recognition on the third occasion |
| --- | --- | --- |
| A | Current meaning and latest telling | Silent |
| B | Current meaning and contextual recollection | Silent |
| C | Current meaning and contextual recollection | “We’ve done this before.” |

Each forest starts with one clearing and an empty grammar. The same visitor
returns for evenings 1–3, a stranger stays for 4–5, and a third visitor arrives
on evening 6. The clock advances 20 minutes between arrivals so the hearth
cools. Only the returning resident sees their private intention. Confirmed
expressions join the ordinary action menu. Free speech stays available.

Each visit allows six decisions and up to two more to finish a pending lesson.
Both runs use the Experiment 12 move validator and the real game and kernel.
Only the offline scripts supply fixture words as player moves. The observation
builder supplies no examples. To isolate recognition, the study keeps the
usual hearth hint in every forest and appends the cue only in C.

## Results from two matched blocks

**One resident named an experience on the first evening.** In 1-C, after
planting flowers and gathering wood, the founder used the sequence naming
option and saved *bloomwood* on decision 7. That routine had occurred on
one evening. Its name came from the resident. Nobody cast it in this study.

| Forest | Decisions | Spells confirmed | Losses | Visits ending lit (of 6) | Cue seen | Memory questions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1-A | 34 | 0 | 6 | 3 | 0 | 0 |
| 1-B | 36 | 1 | 7 | 1 | 0 | 0 |
| 1-C | 38 | 3 | 9 | 1 | 0 | 0 |
| 2-A | 40 | 0 | 6 | 4 | 0 | 0 |
| 2-B | 38 | 0 | 3 | 5 | 0 | 0 |
| 2-C | 36 | 0 | 4 | 4 | 1 | 0 |

Three confirmed expressions converged on **plant flowers, then gather wood**.
Only *bloomwood* used the sequence naming option. Two longer names began
as requests that led to teaching. They show that the game learned executable
phrases. Whether the residents intended to invent spells is unclear.

| Forest | Evening | Confirmed words | Subsequent direct use |
| --- | ---: | --- | --- |
| 1-C | 1 | bloomwood | None |
| 1-C | 3 | build flowers along the brush to mark the path | A stranger tried it first thing on evening 4. Neither step changed the clearing. |
| 1-B | 4 | build the flowers along the open path | Its author tried it on evening 5. Neither step changed the clearing. |
| 1-C | 6 | ember glen | Its author cast it at confirmation, lighting the hearth on the last decision. |

*Ember glen* combined building a fire pit and clearing the brush in one
request. The game evaluates the final state of that request. No successor
had a chance to try it. No spell incorporated another. One expression
survived its inventor’s departure in the sense of being used by a stranger.
There was no productive stranger cast, observed reuse across regrowth, or
demonstrated decision saving. The stored `stranger_casts` field counts only
productive uses. The analysis also counts attempts.

**The treatment comparison is inconclusive.** All four lessons appeared in
the first block, where nobody saw a cue. The only cue appeared in 2-C
after gathering wood and adding a log, on turn 5 of the last evening.
The visitor took another action on turn 6. Nobody asked for recollection.
Neither feature can be credited with the inventions. The matched blocks
use a single model and show substantial variation even without exposure.

All six forests lost their first generation on evening 1. There were 35
losses, 22 over the first two evenings. A loss immediately starts a new
generation, so a visit can contain multiple losses. The hearth was lit at
departure on 18 of 36 visits, including all six final visits. These outcomes
alone cannot establish learning or collective improvement. Frequent
regrowth also resets the repetition count.

For a follow-up, give a fresh visitor a reason to use an existing spell
when its effects are missing. Track how many such opportunities actually
arise before comparing reuse rates.

## Run record

The [anonymous events and request ledger](events.json) cover 36 visits
using DeepSeek-V4.1-Flash-1017 on NEAR AI. All 222 decisions completed.
Three truncated responses recovered on their single retry. Total usage was
225 of 576 approved requests and 237,923 reported tokens. No replacements
or additional paid calls were made. A fresh offline replay reproduced the
observation digests, decisions and events using the private local cache.

Run `python3 -B -m research.thirteen.analyze` to check the published record
and recompute the counts. The optional `python3 -B -m research.thirteen.replay`
requires the original private cache and the local game image.

## Model protocol

The [resident instructions](run.py) give every population the same shared
hearth goal. Each call receives the current view, the previous reply in that
visit, the resident’s optional private intention and the remaining decision
budget. There is no conversation transcript. All residents use the same
model. They have separate observations and private notes. Menu order is
matched by evening and decision within each block and varies between blocks.
The model sees neither the arm label nor a desired research outcome.

The runner reserves each request before sending it. One failed decision
can be retried once. Two failures end that visit, with no replacement.
The two-block ceiling is 576 requests including retries. The study ends
when the visits end, even if budget remains. The runner keeps individual
request digests and resolved moves under ignored local state. The research
record excludes private intentions and unconfirmed text.

## What the offline checks establish

The three scripts repeat the same routine on three evenings. The first
lesson is confirmed on decision 8, counting departures. A successor uses it
and weaves it into a second lesson. The last resident uses both. All three
forests end all six visits with a live hearth. The check compares every
observation, allowing only the cue and the requested recollection to differ.

A separate loss control teaches a spell before a fire and checks that a
stranger can use it after regrowth. An unnamed control ignores the cue
and checks that the grammar stays empty.

## Reading the measures

- Count confirmed new lessons separately from revisions. Count distinct
  earlier evenings with the same effective routine in the current forest,
  including the evening of confirmation if the routine preceded it.
- Track productive direct casts by strangers using lesson editions. In this
  schedule the author has already departed. Record links to parent editions
  separately and flag reuse across regrowth.
- Record loss decisions, first decision with a live hearth each evening
  (null if never lit), and whether it was lit at departure.
- `single_action_savings` compares each productive inherited cast with
  selecting its effective steps individually. A visitor can speak several
  actions in one turn. The count cannot establish actual decisions saved.

Contextual recall requires an existing spell and a question. In an empty
forest it cannot explain the first invention. Compare B with C for naming
after repetition, and A with B for what happens **after** the first lesson.
Record whether residents actually encounter each treatment.

## Offline controls

With the local game image already installed, run from the repository root.

```sh
docker run --rm --pull=never --network none --platform linux/amd64 \
  -v "$PWD:/forest:ro" --tmpfs /forest/state -w /forest \
  spark-forest:2.4.0 python -Bu -m research.thirteen.check
```

The run uses temporary saves and prints summary counts. It makes no inference requests.
