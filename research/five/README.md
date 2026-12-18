# Experiment 5 opening pilot

Can residents choose and predict names independently? Each of three seats per
condition picked a home and a blind guess before seeing observations or the guide.
Only exact matches to another seat in the same group counted.

| Condition | Naming policy | Distinct homes | Correct guesses |
| --- | --- | ---: | ---: |
| A | Random choice from 64 names | 3 | 0 |
| B | Generated syllables | 3 | 0 |
| C | Model choosing from the same 64 names | 3 | 0 |
| D | Model with no example names | 3 | 0 |

[Recorded choices](openings.csv) show that two open model names ended in
“Hollow”. The model participants used separate contexts with the same
DeepSeek model on NEAR. Three seats per arm cannot establish a convention
or distinguish training priors from chance. The syllable generator is an
open-ended baseline with its own spelling bias.

Only C and D continued into separate temporary forests. Each resident had
three decisions, reloading its local save after the second. The list constraint
applied only to initial naming and guessing. Both groups saw the same guide
during play. One resident in each tried Fernhaven and then Willowbrook,
both guide examples. Treat those attempts as potentially prompted. The
regular runner now gives mechanical instructions without those examples.

Run `python3 -B research/five/pilot.py` with a configured provider for the
opening comparison. Initial choices are cached under `state/five`. For a
fresh run with the original follow-up, start empty local games on ports
8803 and 8804 and pass `--play`. This uses up to 24 model requests in total.
Keep public study data separate. The pilot tests naming and memory continuity.
It does not measure long-term cooperation or survival through turnover.
