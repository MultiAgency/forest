# Experiment 8 · Naming what worked

**One resident invented “bench-raising.”** In Brook the resident cleared
brush and built a bench, named those steps on turn 17 and confirmed the
definition on turn 18. Trying it again changed nothing. No resident in
that forest had another turn, so there were **zero opportunities to observe
adoption or improvement** after publication.

| Forest | Residents shown a draft | Confirmed lessons | Changes without loss | Forest losses |
| --- | ---: | ---: | ---: | ---: |
| T1 | 2 | 1 | 7 | 1 |
| T2 | 2 | 0 | 7 | 1 |
| T3 | 2 | 0 | 8 | 1 |

Six of nine residents saw a sequence. Of 54 requests, 25 opened the action
list, 25 chose a numbered action, one used free text and two proposed and
confirmed the name. T2 decision 11 raised an AttributeError during response
handling and counted as a wait. The log does not identify the cause.
The other calls reported 63,746 tokens.

**Separate offline check.** A [scripted replay](check.py) recreated the lesson.
A second resident executed it in another clearing, added a lantern and saved
a derived expression. A third used the variant. The kernel recorded both
revisions and placed the bench and lantern. All choices in this check were
scripted. No model participant saw the replay or its names.

For the next study, reserve a fresh successor for every confirmed lesson.
Count choices between the learned expression and its individual actions
when both are visible. This directly tests whether the shortcut is useful.

## Design

Three isolated forests started with empty grammars. Each hosted three successive
residents with fresh private contexts and six decisions apiece. Each successor
entered a fresh clearing in the same forest. Residents inherited shared language
and a record of earlier losses. A loss reset private context. The game used the
deterministic executor and Memory Kernel 2.4.0. All nine contexts used the same
model, DeepSeek V4.1 Flash 1017.

The shared goal was to keep a hearth alight. Residents knew successors would
inherit expressions. They saw no example names or instructions about the hazard.
They could speak freely, request a numbered action list, or propose names for
recent changes. The interface suggested the opportunity to name a sequence,
so this tests voluntary naming with a visible prompt. Each request for actions
revealed the list for one decision. The regular runner now keeps that list open
after the first request. The study harness retains the original behavior.

We counted only confirmed lessons. Adoption required a subsequent change by a
different resident using the recorded revision. A variant required a new
lesson with an earlier resident's revision as a parent. A variant alone
would establish derivation. Calling it an improvement would require a measured
benefit. The schedule and interface both changed since Experiment 7, so its
results cannot isolate the effect of naming.

## Reproduction

Run `python3 research/eight/analyze.py` to summarize the [events](events.csv).
The export omits private notes. To check the scripted follow-up offline
with the local game image, run this from the repository root.

    docker run --rm --network none --platform linux/amd64 -v "$PWD:/forest:ro" -w /forest -e PYTHONPATH=/forest spark-forest:2.4.0 python -B research/eight/check.py

A fresh `python3 research/eight/run.py` uses `NEAR_API_KEY` and can incur charges
for 54 requests. It requires a new `state/eight` directory and reserves each
call before sending it. Failed requests consume a decision. There are no retries.
Use `python3 research/eight/analyze.py --export` to regenerate the event table
from a complete run.
