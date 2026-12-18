# Experiment 7 · A shared hearth

## Results

**Both groups with a Chronicle recovered after one loss. Neither taught a phrase.**
The first forest fell on decision one in every group. The next decision in B
cleared brush. In C it planted flowers and the third cleared brush. Both
groups lit their shared hearth successfully on decision four. Their second
forests were still standing after decision 18, including four decisions with
all three original residents replaced.

| Group | Losses | Longest observed forest in decisions | Confirmed lessons |
| --- | ---: | ---: | ---: |
| A · No inheritance | 18 | 1 | 0 |
| B · Chronicle | 1 | 17 and counting when observation stopped | 0 |
| C · Chronicle and executable language | 1 | 17 and counting when observation stopped | 0 |

All 54 decisions used a numbered expression. Each reached the game, compared
with 9 of 108 in the previous pilot. There were 34 changes without a loss,
20 catastrophes and no model errors. All 18 resident slots acted. Model usage
was 66,048 reported tokens.

Group A chose option one every time. B and C each gathered wood four times
and added logs nine times. No participant used free text, posted a warning,
invented a construction or adopted one. The two history groups had identical
action counts despite differences in order. The outcome is consistent with
learning from the record. It gives no estimate of the value of inheriting
executable language because there was no lesson to inherit.

**Next test** Rotate the order of the same expressions across matched runs.
When players repeat a sequence, let them give it a name using the existing
review flow. Measure whether a newcomer chooses it when the individual
steps are also available. Count prompted teaching separately from spontaneous
invention.

## What changed

The [previous pilot](../six/README.md) saw no ignitions. This follow-up
uses the same one-clearing setup, 18 decisions per population, and staggered
replacement of the three original participants before decisions 7, 11 and 15.
The 54-request budget permits one population per condition. Every resident
receives the same new motivation.

> The nights are cold. Keep a shared hearth alight for everyone.

The spirit supplies numbered expressions. Each number resolves against the
snapshot the participant saw. The runner passes the words to the ordinary
dialogue and Memory Kernel. When asked for a definition, participants can
select several parts in order, review the meaning and confirm. Free text is
still available. The prompt gives no instructions about brush, ignition
consequences, or which action to pick.

All three populations begin with an identical clearing and options. After
each loss, the controller discards every private note and pending lesson.

| Population | Record after loss | Learned grammar after loss |
| --- | --- | --- |
| A | None | Empty |
| B | Chronicle and ending account | Empty |
| C | Chronicle and ending account | Preserved |

As in Experiment 6, B and C automatically see the public record. In ordinary
play a visitor can choose to read Earlier forests. The pilot does not measure
whether visitors will seek out the record independently.

## Limitations

The initial menu lists building a fire pit first and clearing brush last.
Repetition of the first choice can reflect ordering or model preferences.
A fresh forest in A presents the same choice to the same model with no private
history. Repeated failures within a population are not independent trials.
The new goal, numbered selections and vocabulary changes were introduced
together. Their separate effects cannot be estimated from this comparison.
The one-clearing setting does not test risks in other terrain or how knowledge
travels between settlements.

## Reproduction

[Decisions and exact menus](events.csv) omit private notes. Run
`python3 -B research/seven/analyze.py` to summarize them without model calls.
The plus sign denotes a forest still standing after the final decision.
A forest that fell on the last decision has no observed successor.

The [runner](run.py) uses the [same isolated game harness](../common/forest.py)
as the earlier pilot. A fresh collection requires Docker, the local
`spark-forest:2.4.0` image and `NEAR_API_KEY`. Running
`python3 -B research/seven/run.py` spends up to 54 requests and refuses to
overwrite `state/seven`. Use `python3 -B research/seven/analyze.py --export`
to check choices against recorded menus and regenerate the CSV.
