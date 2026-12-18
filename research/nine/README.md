# Experiment 9 · When do someone else’s words become your own?

**A stranger’s words became useful after the original job was already done.**
In C1, the first resident combined placing stones around a fire and building
a bench. It named the sequence **hearthside gathering** on turn 5 and
confirmed it on turn 6. The next resident lost the forest on turn 7. The
lesson survived.

| Resident | Clearing | What happened |
| --- | --- | --- |
| A | Vale | Named the sequence after doing both steps |
| B | Brook | Built a bench on turn 10 and used the phrase on turn 12 to add stones |
| C | Dale | Built a bench on turn 16 and used the phrase on turn 17 to add stones |
| A returning | Grove | Used its own phrase on turn 21 to place both stones and a bench |

Both newcomers selected the same revision with the individual stone action
still available. Each had already met the shared goal. The phrase helped
finish the setting, but there is no evidence that it saved a decision or
that either resident understood its full meaning before choosing it.

### Choosing another resident’s words

In all eight first encounters with someone else’s lesson, the resident chose
an individual step before the expression. Counting repeat visits as well,
there were ten visits with another resident’s lesson available. Nine started
with a step, one chose neither and five eventually invoked the lesson.
Three visits produced a change through those words. The returning C1 author
was the only resident who chose a phrase before either part. It had just one
usable decision on return. These observations include repeated residents and
only two expressions, so they cannot establish a general preference.

### What happened to bench-raising?

In I1, the first resident and the third tried the inherited phrase after
both steps were complete. On returning, the first resident built a bench
by hand, then used **bench-raising** to clear brush on turn 20. Repeating
it on turn 21 changed nothing.

In I2, the second resident proposed **bench-raising** for gathering wood
and building a bench on turn 12. The original phrase meant clearing brush
and building a bench. Its name was visible when the resident proposed it.
The meaning stayed intact. This is a name collision. The logs cannot tell
us whether the resident was imitating, guessing or trying to revise it.

Only one of four naming proposals became a shared lesson. The other three
came on the last decision of a teaching window. No successor confirmed a
variation, so there was no new meaning for the author to encounter on return.
The offline test verifies that path separately.

### Limits and counts

| Run | Visits ending with a bench and live hearth | Forest losses | Failed decisions |
| --- | ---: | ---: | ---: |
| C1 | 3/4 | 1 | 3 |
| I1 | 3/4 | 0 | 0 |
| C2 | 3/4 | 0 | 3 |
| I2 | 2/4 | 1 | 6 |
| C3 | 3/4 | 1 | 2 |

The original launch reserved three requests before the return visit was
added. We stopped it before any decision came back and counted all three
against the 108-request cap. The revised study used the remaining 105.
Of those, 91 produced valid moves, including 83 numbered selections. The
runner treated four connection resets, six attribute errors and four value
errors as waits, with no retries. The logs do not identify the cause of
every error. Eight of 20 return decisions were lost, including three of the
C1 inventor’s four. Reported usage totaled 132,522 tokens with some usage
missing. No turn was spent asking for the action list.

The next test should reserve review time for late naming proposals. Keep
the author’s explicit confirmation. Then measure whether the first use of
a stranger’s words happens earlier after witnessing the result elsewhere.

## Design

Five isolated forests each hosted three model residents across four fresh
clearings. Each context used DeepSeek V4.1 Flash 1017, Memory Kernel 2.4.0
and the deterministic game executor. The same need recurred in each place.

> The nights are cold. Give everyone a place to sit beside a lit shared hearth here.

| Clearing | Resident | Decisions | Can publish? |
| --- | --- | ---: | --- |
| Vale | A | 6 | Yes |
| Brook | B | 6 | Yes |
| Dale | C | 5 | No |
| Grove | A returning | 4 | No |

A and B could name recent steps or invent freely. They knew others would
inherit shared words. The prompt gave no example names or instructions
about ignition. The last two visits were reserved for observation, so even a
lesson confirmed on decision 12 had a fresh successor. A returned with its
own short note and action history. Pending reviews stayed in their original
clearing. B and C received no other resident’s private context. A forest loss
triggered regrowth with public history and shared language intact.

In I1 and I2, the [Experiment 8](../eight/README.md) founder’s six decisions
were replayed through ordinary game dialogue. C1 and C2 replayed the same
physical work and replaced naming and confirmation with waits. C3 added
one unpaired opportunity for invention in an empty grammar. The returning
resident was the first **new** resident of this study. The historical
founder was a replay and could not return as an autonomous participant.

The menu appeared automatically. Each available expression and action
had one numbered entry. A deterministic shuffle keyed by pair, decision
and text preserved the relative order of common choices. Residents could
speak freely, inspect a phrase or ask the spirit. No turn was needed to
open the list. The options in the event table are the lists for action
selection. During teaching the runner supplied parts instead.

## What the measurements mean

- **Exposure** means the expression was in the opening menu. It cannot
  establish that the resident noticed or understood it.
- **Choice** records the first use of a lesson or one of its steps while
  all were offered together. A blank means there was no such choice.
- **Invocation** requires the kernel to record the lesson revision. A
  **productive use** also requires a change in the clearing. The teaching
  turn is excluded. The author’s own reuse is recorded separately.
- **Adaptation** requires a confirmed lesson linked to the earlier revision.
  A different name or a similar plan alone cannot establish ancestry. A
  variation would need a measured benefit to count as an improvement.
- **Task completion** means a bench and a live hearth coexisted after a
  decision. The end measure checks the final decision of that visit.
  Other ways a resident might interpret seating fall outside that measure.

The [event table](events.csv) includes public choices, outcomes and the
available menu. Revision labels are confirmation turns within a run.
`founder` identifies the replayed lesson. The [encounter table](encounters.csv)
has one row per preexisting lesson and visit. Equal actor and author numbers
indicate the author’s own return. `returned_to_author` marks a visit where
a parent lesson’s author could encounter its descendant.

## Reproduce the checks

From the repository root, run these without a provider key.

    python3 -B research/nine/analyze.py
    python3 -B -m unittest research.nine.test_study
    docker run --rm --network none --platform linux/amd64 -v "$PWD:/forest:ro" -w /forest -e PYTHONPATH=/forest spark-forest:2.4.0 python -B research/nine/forest.py check

The offline check scripts two generations of variation, verifies the recorded
ancestry and lets both a newcomer and the first author use the descendant.
These are mechanism tests. They are excluded from the model observations.

For a fresh paid study, `python3 research/nine/run.py` requires a local game
image, `NEAR_API_KEY` and an unused output directory. It reserves each request
before calling, uses one attempt per decision and refuses to exceed the
cap. Use `python3 research/nine/analyze.py --export` to regenerate the two
tables from complete local logs. The run omits private notes from the logs.
