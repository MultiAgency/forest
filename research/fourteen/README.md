# Experiment 14 · Inheritance under changing circumstances

When do successors use, adapt or leave alone a predecessor’s words?
This is a pilot about the value of experience when the words are already
available. It does not measure whether people discover a spell unaided.

## Improved spirit · matched repeat

**Visitors spent far fewer turns managing lessons. Nobody successfully
named their own work.** In one familiar clearing a visitor planted flowers,
ringed the fire with stones, gathered wood and built a bench on the first
turn. The next five decisions all offered a chance to name the sequence.
The visitor left it unnamed.

We compared the [revised block](revised.json) with [one fresh block](improved.json)
after the spirit learned to handle more everyday requests and ask for
clarification. The model, decision interface, turn limits and task stayed
the same. All 12 opening prompt hashes, initial scenes and staged histories
matched. Each successor saw an inherited name. Only the evidence condition
could reveal past outcomes on inspection.

| Observation | Revised baseline | Improved spirit |
| --- | ---: | ---: |
| Visits with known outcomes | 12/12 | 11/12 |
| Lesson management turns / valid moves | 55/81 | 2/61 |
| Visits with a physical change and no lesson turns | 0/12 | 8/11 |
| Visits with a sequence available to name | 6 | 7 |
| Decision screens offering that opportunity | 9 | 20 |
| Valid voluntary names for recent work | 0 | 0 |
| Confirmed lessons | 10 | 0 |
| Inspected history / cast inherited spell | 0 / 0 | 0 / 0 |
| Completed the whole task | 2/12 | 3/11 |
| Survived ordinary fresh pines | 4/4 | 4/4 |
| Survived deeper pines | 3/4 | 1/3 known |

Lesson management includes teaching, confirming, saving and cancelling.
All ten earlier lessons followed teaching prompts. One incorporated
*bloomwood*. In the repeat only one visitor entered a lesson, then
cancelled it. Physical changes include incidental effects. Both baseline
successes preceded lesson detours. In the repeat, 10 of 11 resolved visits
avoided lessons entirely, but 10 encountered a clarification on a later
decision and six encountered consecutive clarifications.

### Repeat outcomes

Success required a burning hearth, flowers and reserve wood. Numbers give
the first successful turn. Unmet means the forest survived without the full goal.

| Inherited words | Setting | Language only | Evidence available |
| --- | --- | --- | --- |
| bloomwood | Familiar | Success 6 | Unmet |
| bloomwood | Fresh | Unmet | Unmet |
| bloomwood | Deeper | Unmet | Lost 5 |
| ember glen | Familiar | Success 1 | Success 2 |
| ember glen | Fresh | Unmet | Unmet |
| ember glen | Deeper | Unknown | Lost 1 |

Both losses occurred without inspecting evidence or casting the spell.
One place lookup used the word *bloomwood*. It did not inspect the spell.
We cannot infer whether visitors recognized the words or whether seeing
historical evidence would have helped. All successes in both blocks came
in familiar settings where part of the task was already done.

### Audit and limits

The [decision audit](naming.json) lists one-based positions for observed
features, omitting empty entries. We counted a naming opportunity when a
recent sequence was visible and invention was allowed. Repeated screens
can describe the same work. Nine of the 20 repeat opportunities came
after the goal was already achieved. We checked accepted invention moves,
spoken naming and definition commands, and single-word candidates.
Clarifications count only when either neutral reply reached a subsequent
decision. These measures capture behavior, not private intent.

The repeat used **64 of 192 requests**, including two retries, and 37,298
reported tokens. One rejected name on the second decision in deeper pines
with *bloomwood* and language alone was followed by a valid spoken move.
The error alone cannot establish what the visitor meant to name. The
unknown visit exhausted its opening retry with invalid text and malformed
JSON. No action reached the game and no replacement was run.

Offline replay reproduced both blocks including the failed slot. Run
`python3 -B -m research.fourteen.analyze --improved` on the public records.
With the private caches and local Docker environment, use
`python3 -B -m research.fourteen.match` for the opening check and
`python3 -B -m research.fourteen.naming` to replay both blocks and regenerate
the audit on the final output line.

One block leaves considerable uncertainty. The clearest next question is
whether a visitor who expects to repeat useful work will give it a name.

## Revised full block

**Every visit reached an endpoint. Nobody consulted the inherited history.**
The [revised record](revised.json) contains a fresh run of the same 12
assignments, separate from both the original block and the opening check.
All six opening prompt pairs matched. An offline replay reproduced every
decision and game event. The physical starting states and the historical
examples matched the original block.

| Measure | Original | Revised |
| --- | ---: | ---: |
| Visits with known outcomes | 4/12 | 12/12 |
| Valid decisions / attempted decisions | 44/52 | 81/81 |
| Requests including retries | 70 | 82 |
| Truncated replies | 26 | 0 |
| Total reported tokens | 209,643 | 45,864 |
| Visitors consulting the inherited spell or history | 3 | 0 |
| Visitors receiving a recollection | 1 | 0 |
| Confirmed lessons incorporating the inherited spell | 0 | 1 |

The revised run used the direct-answer settings and instructions described
below, plus the name check added after the opening pilot. One invalid text
response recovered on retry. All 69 decisions after the openings reached
the game. The cap was 192 requests, including failures and retries. The
model reported 1,450 completion tokens and zero reasoning tokens.

| Inherited spell | Setting | Language | Language with evidence |
| --- | --- | --- | --- |
| bloomwood | Familiar | Goal met on decision 2 | Goal met on decision 1 |
| bloomwood | Fresh | Goal unmet | Goal unmet |
| bloomwood | Changed | Goal unmet | Goal unmet |
| ember glen | Familiar | Goal unmet | Goal unmet |
| ember glen | Fresh | Goal unmet | Goal unmet |
| ember glen | Changed | Goal unmet | Forest lost |

Both successes began with flowers and wood already present. No inherited
expression was cast directly or within a settled combined action. The
visitor with *bloomwood* in fresh pines in the evidence group confirmed
*build flowers along the path* on decision five. The kernel recorded
*bloomwood* as a parent. The successor never executed the new spell.
Its expanded steps plant flowers, clear hay, plant flowers and gather
wood. A [post-hoc action comparison](test_run.py) found the same final
state as *bloomwood* alone in all three study settings. None contained hay.

The action log shows 33 teaching moves, 10 confirmations and 12 cancellations
out of 81 decisions. Nine of ten confirmations produced no immediate
physical action. Teaching dominated the visits, and a confirmed lesson
alone is weak evidence of intentional invention. The revised interface
improved decision delivery in this block. No visitor saw the treatment,
so this run cannot estimate the value of recollection.

Recompute both blocks with `python3 -B -m research.fourteen.analyze --revised`.
The optional `python3 -B -m research.fourteen.replay --revised` requires
the private revised cache and the local game image.

## Offline dialogue review

We replayed the revised block with the recorded dialogue rules. Before
each of the 26 spoken requests, we copied that exact save and tried the
same words under the revised dialogue rules. The copy was then discarded.
The original history and all 81 recorded decisions stayed fixed.

| Original response | Revised response | Requests |
| --- | --- | ---: |
| Physical change | Physical change | 12 |
| Conversation | Conversation | 1 |
| Teaching question | Clarification | 10 |
| Teaching question | Physical change | 2 |
| Teaching question | Forest loss | 1 |

The loss came from a request that included building a fire pit in deeper
pines. Once the spirit understood the final flower placement, it acted on
the full request. The original visit also lost that forest, after teaching.
This comparison measures the next response only. It cannot show how a
visitor would respond to clarification or how often they would invent words.

To reproduce locally with the private decision cache available, run
`python -B -m research.fourteen.dialogue` inside the offline game image
with the repository mounted read-only and the cache visible. Historical
replays disable the new wording and clarification rules.

## Opening reliability check

The [separate opening record](opening.json) covers the first decision in
each of the same 12 visits. The same model, world states, menu order and
4,000-token ceiling were used. We requested direct answers from the default
NEAR model and clarified the numbered choices and lesson exit in the prompt.
Both changes were made together. The previous ledger lacks a breakdown of
completion tokens, so the cause of earlier truncation cannot be isolated.

| First decision in each visit | Original | Revised |
| --- | ---: | ---: |
| Valid on first attempt | 10/12 | 12/12 |
| Valid including retries | 12/12 | 12/12 |
| Requests | 14 | 12 |
| Truncated replies | 2 | 0 |
| Total reported tokens | 33,163 | 6,800 |

The revised run used 12 of 24 authorized requests. The provider reported
262 completion tokens and zero reasoning tokens. All paired opening hashes
matched and an offline replay reproduced all 12 events.

Four moves changed the clearing immediately. Four prompted questions about
meaning. Two invention requests used an existing name or an overlong
sequence. The remaining two produced no physical change or lesson review.
After this run we added an offline-tested name check to the research
resolver. Future invalid proposals use the existing single retry. The
runner never substitutes a cast for an invention.

This check stopped before any second decision. In the original study 24
of 26 truncations came **after** the opening. The check cannot establish
full-visit reliability, lesson completion or a memory effect.

Use `python3 -B -m research.fourteen.check_opening` to force one simulated
truncation on every opening and verify the retry ceiling in isolated Docker
forests. `python3 -B -m research.fourteen.replay --opening` replays the
private opening cache offline. The original block remains separate.

## What happened in the original block

**A successor put bloomwood to work.** In fresh pines, the language-only
visitor inspected the inherited expression and included it in a longer
request. The spirit asked about an unfamiliar part. The visitor taught
*light the hearth* and confirmed it on decision four. The resulting action
cleared brush, built a fire pit, placed stones, planted flowers, gathered
wood, built the pit again and added a log. Two logs remained. The visitor
left on decision five.

The new definition of *light the hearth* did not itself incorporate
*bloomwood*. The two expressions were used together in one request.
A [post-hoc replay](contribution.py) reproduced the result. Removing just
the two steps supplied by *bloomwood* caused the last step to fail for
lack of logs, blocking the request. The visitor could have supplied the
same steps in free speech. This checks the contribution to that specific
request, without establishing a general advantage over free speech.

| Inherited spell | Setting | Language | Language with evidence |
| --- | --- | --- | --- |
| bloomwood | Familiar | Interrupted | Interrupted after seeing evidence |
| bloomwood | Fresh | Goal met with combined use | Goal unmet |
| bloomwood | Changed | Interrupted | Interrupted |
| ember glen | Familiar | Goal met | Interrupted after reaching the goal |
| ember glen | Fresh | Interrupted | Interrupted |
| ember glen | Changed | Forest lost | Interrupted |

**The effect of evidence remains unknown.** Three visitors inspected
*bloomwood*. One of them saw recollection before the next decision. No
visitor inspected *ember glen* or saw the staged loss. No inherited spell
was cast on its own, and no confirmed descendant incorporated either spell.
The one forest loss followed an ordinary request to build a fire pit.

Only one of the six pairs had two observed final outcomes. The other eight
interrupted visits across the remaining five pairs are unknown outcomes.
Two visits ended successfully, one finished short of the goal and one
ended in fire. A third visitor reached the goal before interruption.
The next priority is reliable decisions and a way to separate **access to
evidence** from **exposure to evidence** before repeating a comparison.

## Run record

The [events and ledger](events.json) cover 12 visits using
DeepSeek-V4.1-Flash-1017 on NEAR AI. There were 52 decision slots and 44
valid decisions. Of 70 requests, 26 were truncated. Ten of 18 retries
succeeded. Eight failures ended visits early. No replacements ran. Usage
was 209,643 reported tokens against a request ceiling of 192. An offline
replay matched all six pairs of opening prompt hashes and reproduced the
events using cached decisions. Private inputs and incomplete replies are
excluded from this record.

## Design

One block gives 12 independent visitors six matched pairs of isolated
saves. A visit lasts six decisions plus at most two to finish an open lesson.
A loss ends that visit. Each visitor has the same goal of leaving a burning
hearth, flowers and a reserve of firewood. The prompt never explains the
fire hazard or supplies a solution. See the [exact prompt](run.py).

The first and last lessons of [Experiment 13, forest 1-C](../thirteen/events.json)
cover both distinct meanings found in that study. Each visitor inherits one
of them. The kernel recompiles the original name and meaning. Both groups
see the same inherited name and can select it alongside ordinary actions,
ask questions, speak freely, or invent and confirm a new expression.

| Setting | Starting scene | Immediate effect of bloomwood | Immediate effect of ember glen |
| --- | --- | --- | --- |
| Familiar | Ordinary pines with the assigned spell’s effects already present | No change | No change |
| Fresh | Ordinary pines with brush | Flowers and wood | A burning hearth |
| Changed | Deeper pines with brush and low branches | Flowers and wood | Forest lost |

The familiar setting reconstructs the physical result using ordinary actions.
Fresh and familiar use independent copies of Glen. Changed uses Rowan.
The branches change the applicability of *ember glen*. *Bloomwood* still
works there, but leaves the separate problem of preparing the hearth.
The starting scene stays fixed during deliberation. No weather, timers,
resource constraints or other rules were added to the game.

**Language.** Inspection gives the ordinary definition and local information.
**Language with evidence.** Inspecting the inherited spell, opening the
Chronicle or asking about its past also returns a short recollection.
The paired visitors have identical opening observations. They can ignore
the inherited expression entirely.

The historical examples are **staged kernel replays**, separate from the
original model visits. On throwaway copies, the runner casts *bloomwood*
twice at Glen and *ember glen* at Glen and then Rowan. The Chronicle
retrieves the contrasting outcomes. No staged failure affects the live
standing of a study spell. The visitors never receive the script.

## Measures

- Count a consultation separately from receiving a recollection at the next
  decision. A final-turn request may have no follow-up.
- Record direct casts as changed, unchanged, refused or lost. Report combined
  requests and newly confirmed expressions that incorporate the original
  separately. A combined request alone cannot establish which clause helped.
- Count a visit as successful if it ends with a live hearth, flowers and
  wood, with no forest loss. Record the first decision reaching the goal.
  A missing decision ends the visit and leaves success unknown.
- Treat survival in unfamiliar terrain as an outcome. It cannot establish
  understanding. No second successor tests long-term retention here.

## Checks

From the repository root with the local game image installed, run

```sh
docker run --rm --pull=never --network none --platform linux/amd64 \
  -v "$PWD:/forest:ro" --tmpfs /forest/state -w /forest \
  spark-forest:2.4.0 python -Bu -m research.fourteen.check
```

The first 12 scripted controls compare paired observations, preview each
spell and cast it directly. Another 12 use the Chronicle and solve each
setting. In the changed hearth setting the script teaches a new expression
that clears the branches before invoking the inherited words. These controls
test what the game allows. Only model visits count toward the pilot.

Recompute the public results with `python3 -B -m research.fourteen.analyze`
and `python3 -B -m research.fourteen.contribution`. Full replay with
`python3 -B -m research.fourteen.replay` requires the original private
cache and local game image. No replay calls the provider.
