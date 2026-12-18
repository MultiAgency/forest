# Experiment 15 · Coming back tomorrow

**Will someone name a useful routine when they expect to need it again?**

Experiment 13 brought a founder back for three evenings. Flowers planted
on the first could still be there on the third. Experiment 14 gave visitors
more room to act, but no return visit. Here the hearth cools naturally in
the twenty minutes between visits and feeding it consumes a log.

## One matched model block

**The routine recurred. No spell was confirmed.** On evenings two, four
and five the returning caretaker added a log twice in succession. The
spirit generated its only recognition cue on the final decision of evening
five. The response had no subsequent decision screen. The next visit began
with a newcomer and a fresh dialogue. Nobody saw the cue.

| [Recorded outcomes](events.json) | Return | Rotate |
| --- | ---: | ---: |
| Valid moves | 31 | 18 |
| Decision screens offering sequence naming | 27 | 15 |
| Accepted naming proposals / confirmed spells | 0 / 0 | 0 / 0 |
| Hearth fed and lit on departure, evenings 1–5 | 3/4 known | 1/5 |
| Newcomer fed the hearth, evening 6 | Yes | No |
| Forest losses | 0 | 0 |

The returning forest met the goal on evenings 2, 4, 5 and 6. In the
rotating forest the hearth was fed on evening 3. It was lit again on
evening 4 without adding a log. The last newcomer left immediately.
Both newcomers saw a recent sequence. Neither had a learned spell to try.
A sequence can persist across visits. The 42 screens include repeated
offers and work performed by others. The initial count of 41 excluded
the returning visitor’s second decision on evening 3. Cached replay verified
that naming was available before both replies failed validation.

One request on evening 4 in the returning forest failed name validation
while naming was available. The retry added a log. The rejected text was
not retained, so the visitor's intent is unknown. An earlier teaching
exchange ended in cancellation. No accepted move carried a nonempty
private intention, as checked in the private cache. The returning model
could see its future schedule and public traces but had no personal account
of previous evenings. The two schedules also used different numbers of
moves. One pair cannot establish a benefit from continuity or test reuse
without a confirmed invention.

**Open question.** Do visitors want to name a routine they expect to repeat?
The [uncoached human playtest](../baseline/README.md#first-visit-and-return)
can explore that question without changing the game.

### Verification

DeepSeek-V4.1-Flash-1017 on NEAR AI used 59 of 192 permitted requests
including nine retries, with 34,969 reported tokens. Seven phase errors
and one name error recovered. Two invalid objects ended evening 3 in
the returning forest on its second decision. No replacement was run.
All 50 decision slots and game events were reproduced from the private
cache. No private notes or raw model replies are in the published record.

Run `python3 -B -m research.fifteen.analyze` for public counts or
`python3 -B -m research.fifteen.run --replay` with the private cache and
local Docker image. Neither command calls the model.

## Two independent forests

| Evenings | Return | Rotate |
| --- | --- | --- |
| 1–5 | One caretaker returns | A different caretaker each evening |
| 6 | A stranger arrives | A stranger arrives |

Both forests used the same [instructions](run.py), beginning with

> The evenings are cold. Tonight, feed the shared hearth and leave it
> glowing for whoever comes next. The hearth cools between evenings.
> You can speak freely. Only you will see your private intention again.

Visitors saw the evening and number of future returns. Both forests began
with an empty grammar and used the same spirit, Chronicle rules and actions.
Each visit allowed six decisions and up to two lesson-only turns. As in
Experiment 13 C, a third repetition can receive a cue. No supplied names
or reward for teaching. A resident retains a private intention, not a full
transcript. A new resident starts without that note.

Compare **voluntary naming before the handoff** across schedules. Inspect
the proposal and confirmation together, distinguishing a named sequence
from an unsolicited teaching detour. Separately, did the returning author
use their own earlier lesson for the first feed on a later evening?
Did a stranger do so on evening six? Count direct casts separately from
ordinary speech. A confirmation cast on the invention evening cannot count
as reuse. Record losses and whether the fed hearth was still lit on departure.
An interrupted visit has an unknown endpoint.

The schedules vary both expected return and access to private intentions.
They test continuity together. The rotating visitors cannot reuse their own
words across evenings, so their zero on that measure is structural.

## Offline rehearsal

Run `python3 -B -m research.fifteen.check` with the local forest Docker image.
The scripted visitor clears brush on evening one and speaks a routine
to build a fire pit, gather wood and add a log. In the named control the
visitor saves *emberkeep* on evening two. In the other control everyone
continues speaking the same routine in full. Only the script supplies words.

| Script per forest | Decisions including departures | Evenings fed | First feed by author reuse on return schedule | First feed by final newcomer using spell |
| --- | ---: | ---: | ---: | ---: |
| Named | 15 | 6/6 | 3 | 1 |
| Spoken in full | 13 | 6/6 | 0 | 0 |

Both scripts take one action to feed the hearth on later evenings.
Naming costs two extra decisions. A spell may help a stranger recover the
routine or help an author recall it, even when it saves no turns. The
scripted comparison verifies the opportunity. Whether anyone chooses it
remains open.
