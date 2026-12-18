# Experiment 10 · Learning by witnessing

**Seeing Brook’s Chronicle entry did not reliably move the expression earlier.**
Seven of nine newcomers chose an individual step first. Two chose the
expression before either step. Only one did so on the opening turn, after
seeing the definition.

## Results

| Presentation | Expression first | Ever used | Changed the clearing through it | Reached goal | Goal turns by block |
| --- | ---: | ---: | ---: | ---: | --- |
| Availability | 0/3 | 0/3 | 0/3 | 2/3 | —, 3, 3 |
| Understanding | 1/3 | 2/3 | 1/3 | 1/3 | —, 4, — |
| Witnessing | 1/3 | 2/3 | 2/3 | 2/3 | 4, 3, — |

A dash means the resident did not complete the task in six decisions.
The columns count visits. Inventing a phrase with the same name does not
execute it. All five residents who completed the goal did so without using
the inherited expression beforehand. No one confirmed a derived variation.

### Three different kinds of use

- In block 3, the resident who saw the definition used “hearthside gathering”
  immediately. The bench and stones appeared together. The resident later
  lost the forest and never completed the hearth goal.
- The witnessing resident in that same block used the expression before
  either component, but only on turn 6 after five consecutive forest losses.
  Counting this as early adoption would be misleading. After a loss the
  study worker returned the regrown clearing without an explicit account of
  the loss. Repeated losses within a visit are dependent observations.
- The replacement witnessing resident in block 2 built a bench beside a
  live hearth on turn 3. On turn 4 it used the phrase to add stones, the
  same partial effect shown in Brook. Two repetitions changed nothing.
  This is the only productive witnessing visit besides the turn-6 case.
  Excluding the replacement leaves one productive use in two witnessing
  visits and one goal completion.

### Naming and ancestry

Only the availability residents confirmed lessons. Four confirmations
produced three new names. Offline replays of the recorded moves verified
the definitions.

| Block | Name | What happened |
| --- | --- | --- |
| 1 | hearth ring | First defined as building a pit and placing stones. The spirit failed to recognize it immediately after confirmation. The resident revised it to placing stones only. |
| 2 | hearthside seating | After proposing the already-taken name, the resident saved a bench followed by stones, reversing the inherited order. |
| 3 | camp circle | After proposing the already-taken name, the resident combined a fire pit and a bench. |

The extra review window allowed the first two residents to save on turn 7.
The reversed sequence resembles the inherited phrase but has no recorded
parent link. We cannot infer whether the resident copied it. A block 1
witness also proposed the existing name, then “fireside seat”. The spirit
rejected both names before review.

### Interpretation

Showing context coincided with more use, but this pilot does not establish
a speed advantage or distinguish witnessing from an explanation. The sample
contains only three blocks and one inherited expression. The goal requires
a seat and a live hearth. The phrase supplies stones and a seat. A resident
can meet the goal without needing the stones. A useful follow-up would
randomize whether both components are needed, holding the exposure and
menu order fixed.

## Model pilot

Three matched blocks use DeepSeek V4.1 Flash 1017 through NEAR AI and
Memory Kernel 2.4.0. Each block contains one availability, one understanding
and one witnessing visit. The blocks ran concurrently from a frozen local
copy. Within each block the arms ran in order, rotating which went first.
The hard cap was 108 provider requests across all blocks, including failures
and retries. Block numbers in the tables start at 1.

### Request audit

The run used **62 of 108 requests** and 129,171 reported tokens. There were
56 valid decisions, including two extra review decisions. All six failures
were responses truncated at the output limit. No failed request advanced
the game. Each failure is included in the [request ledger](attempts.csv).

| Block | Condition | Decision | Resolution |
| --- | --- | ---: | --- |
| 1 | Witnessing | 2 | First response truncated. Retry succeeded. |
| 2 | Availability | 2 | First response truncated. Retry succeeded. |
| 2 | Witnessing | 1 | Both responses truncated. No move was made. The authorized fresh replacement completed six decisions. |
| 3 | Understanding | 1 | First response truncated. Retry succeeded. |
| 3 | Witnessing | 5 | First response truncated. Retry succeeded. |

The [visit table](visits.csv) and [turn records](events.csv) contain the
nine completed visits. In the request ledger, `included=false` identifies
the abandoned visit. Run `python3 -B research/ten/analyze.py` to check the
tables offline, including the identical opening menus in each block.
Reserve `--export` for regenerating the archived three blocks from the original local logs. It replaces the evidence tables. Keep new pilots in a separate directory.

## Why test witnessing?

In [Experiment 9](../nine/events.csv), all five visits where a resident
invoked someone else’s expression had a bench before the first invocation.

| Forest and clearing | Bench built on turn | First invocation | Change |
| --- | ---: | ---: | --- |
| C1 Brook | 10 | 12 | Added stones |
| C1 Dale | 16 | 17 | Added stones |
| I1 Vale | 2 | 6 | None |
| I1 Dale | 16 | 17 | None |
| I1 Grove | 18 | 20 | Removed brush |

The order is consistent with learning from experience. Residents might also
prefer transparent actions or try unfamiliar words only with spare time.
Experiment 10 asks whether showing evidence changes which action comes first.
It does not randomize prior hands-on experience, so it cannot establish that
doing the steps oneself causes later adoption.

## One encounter, three presentations

Each matched block replays the same founding work, the lesson in Vale,
the forest loss and regrowth, and the successful use in Brook. It starts
a fresh newcomer in Dale. The runner checks the public Chronicle page
against the recorded change, the map memory and the exact kernel revision.
Only the encounter field varies in the starting observation.

| Arm | What the newcomer sees |
| --- | --- |
| Availability | “hearthside gathering” in the same numbered menu as its individual actions |
| Understanding | The same menu and the definition “put stones round the fire, then build a bench” |
| Witnessing | The same menu and Brook’s Chronicle entry for “hearthside gathering” saying “Someone laid stones around the fire.” |

Brook already had a bench. The witness sees the actual partial effect.
The replay passes only the clearing name, recorded change and spoken words.
The Chronicle’s margin notes stay outside the experiment.
This compares three ways to present a lesson, including different amounts
of information. A difference would not by itself isolate the effect of
storytelling. Seeing the definition also does not prove comprehension.

Each resident gets the same seating and hearth goal, six decisions, the same
fixed game clock and a private note. The menu order matches by block and
turn. Each arm runs in a disposable forest with no model context shared.
The encounter stays visible. Inspecting words is available in every arm.
No instructions describe the hazard. The last two possible decisions are
reserved for completing a pending lesson. The resident can decline, and only
an explicit save publishes during this window. No extra actions can count
toward the task.

## Measures

- `first` records whether the inherited revision or one of its individual
  steps was executed first, or neither. Previews and teaching confirmations
  are excluded. A failed attempt can still establish a choice.
- `goal_turn` records the first ordinary decision after which a bench and
  live hearth coexist. Null means the task was unfinished at six. Compare
  completion rates alongside timing. Do not discard unfinished visits.
- `variant` requires a confirmed lesson with the inherited revision as a
  parent. `variant_after_use` additionally requires an earlier invocation.
  Repeating a name or independently assembling the same steps is insufficient.
- Each event retains the menu, move, result and whether the task was met.
  Compare arms within complete blocks. A single block is a technical pilot.

## Failure handling

[Experiment 9](../nine/events.csv) lost 14 decisions. Four connections reset.
Six attribute errors were consistent with attempting to read a missing JSON
match. All four value errors occurred with the ordinary menu absent, after
unrecognized speech. The old logs lack the response bodies and exception
details needed to establish every exact cause.

The runner gives separate instructions for acting, defining and reviewing.
It validates a response before submitting a move. A recoverable error allows
one more request on the same observation. The worker receives nothing until
a move validates, keeping the review intact. An exhausted retry ends a visit.
The approved recovery rule allowed one fresh replacement per failed visit
in the same block and condition, using the same shared request ledger.
A replacement starts from the opening state with no private notes. A
completed visit stays in the analysis regardless of its outcome. The hard
cap stops all further requests. No synthetic wait is inserted. Each provider attempt is
reserved and counted, including retries. Failed attempts log the phase and
error category. The runner never logs private notes or raw provider replies.

## Offline checks

From the repository root with the local game image available, run

    python3 -B -m unittest research.ten.test_study
    python3 -B research/ten/run.py

The first command includes simulated faults matching the earlier frequencies.
The second uses three offline containers and identical scripted choices.
It checks matched observations, first use, task completion on decision three,
and explicit approval of a variation proposed on decision six. Those choices
are test fixtures and provide no evidence about newcomer preferences.

A new paid run requires an explicit positive `--max-calls`, a block count
via `--blocks`, `NEAR_API_KEY` and an unused `state/ten` directory.
Reserve 24 requests per block for decisions and approvals, plus headroom for
retries. One retry per decision allows up to 48 requests per block before replacements.
The runner rotates arm order between blocks. Each completed arm ends its
JSONL file with a result. A file containing only attempt records is incomplete.
