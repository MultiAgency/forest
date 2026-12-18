# Experiment 4 · How do communities find one another?

**Signs spread existing knowledge. Optional clues helped isolated groups
make first contact.** Automatic nearby suggestions produced the most links
and deliveries. None of the conditions produced much reciprocal giving.

## Matched trials

Each arm used the same 40 seeds per starting network. Every home began with
one outgoing and one incoming lead. The first design used six reciprocal
pairs. After seeing that signs only pointed back to the other partner, we
repeated all arms with a single directed ring as a sensitivity check.
The ring already connects all homes. Analyze the two designs separately.

Fifteen independently submitted agent strategies chose names from a 64-name
space by preference, with collisions resolved in roster order. Twelve
residents made four moves apiece per season for ten seasons. Newcomers
replaced one resident each in seasons 5, 7 and 9, retaining public records
and the home's initial lead but losing private memory. Each policy saw a
fresh local view before planning the season. No mid-season feedback.
A seed matched roster, names, leads, terrain, replacements, shuffled
material bundles and action order across arms. All moves cost a slot.

The simulator uses Spark Forest's ecology and action resolver. It simplifies
language to executable two-item recipes and provenance to local contributor
and origin records. Seasonal furnishings reset and deliveries score separately.
This avoids awarding a furnishing twice. These are 320 simulations with
153,600 decision slots using the same 15 policies, including waits and
failed moves. There was no per-move model inference or live kernel dialogue.

Every arm allows exact guesses and local records. B adds nothing. D supplies
the nearest unknown title by Manhattan distance on a two-column grid at
each decision window. E lets a player spend a move to get a random unknown
title's prefix next season. F lets residents spend a move to post one
direction at home to a known place. D and E are simulator treatments only.

## Means over 40 populations per row

| Start | Arm | Links | Connected trials | Repeat routes | Deliveries | Transfers | Inherited | Forms | Agreement % | Items |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pairs | B | 12 | 0 | 2.23 | 20 | 17.45 | 4.75 | 13.22 | 35.47 | 351.43 |
| Pairs | D | 87.38 | 40 | 10.70 | 55.15 | 37.40 | 4.25 | 12.82 | 33.62 | 350.40 |
| Pairs | E | 25.62 | 37 | 4.38 | 28.65 | 24.18 | 4.60 | 13.28 | 34.72 | 351.07 |
| Pairs | F | 12 | 0 | 2.23 | 20 | 17.45 | 4.75 | 13.22 | 35.51 | 351.32 |
| Ring | B | 12 | 40 | 4.30 | 36.55 | 20.35 | 4.40 | 13.50 | 34.60 | 351.35 |
| Ring | D | 87.17 | 40 | 11.12 | 56.38 | 36.92 | 4.28 | 12.88 | 33.47 | 350.50 |
| Ring | E | 25.40 | 40 | 6.03 | 39.55 | 25.18 | 4.35 | 13.50 | 34.21 | 351.07 |
| Ring | F | 45.50 | 40 | 9.75 | 51.38 | 29.55 | 4.33 | 13.40 | 33.37 | 351.27 |

- Links count distinct directed home discoveries across residents, out of
  132. Connected trials count runs where all homes belong to one component
  ignoring edge direction. First contact always occurred in slot one and
  no home was isolated by degree. Those metrics hide disconnected pairs.
- No policy guessed without a lead or clue. E yielded 12.35 successful
  prefix guesses from 38.98 attempts in pairs and 10.60 from 37.38 on the
  ring. In F on the ring, 11.62 finds were attributed to signs and 25.27
  to records. Attribution uses the first lead seen and includes newcomers.
- Repeat routes count directed source–recipient pairs active in at least
  two seasons. Deliveries can be fetched or sent, up to 120 per run.
  F beat B on ring deliveries in 38 of 40 matched seeds. Across all arms
  reciprocal contributor pairs averaged at most 0.17 per run. Fetching
  does not count as giving. Renewable sources require no bargaining.
- Transfers count distinct resident and foreign recipe combinations used
  successfully. Inherited counts local recipes used by successors.
  Forms count distinct used spellings. Agreement compares spellings for
  the same material across home seats over the run, ignoring origin.
  A separate check comparing same-season uses producing the same item
  on the ring rose from 34.01% to 38.09% under F between the first and
  last three seasons. B rose similarly from 34.54% to 37.81%. Copying
  and independent invention are confounded. This is weak evidence for
  a distinctive convention effect. Items count furnishings out of 720.

**Next test** Compare signs alone with signs plus optional clues in
disconnected starts. Include participants who can choose to guess
unprompted. Track the first link outside each starting pair and whether
the next generation maintains it. This study did not test the combination.

## Reproduction

From the project root run `python3 -B research/four/run.py` to write new results under
`state/research/four/`. This regenerates the seed-zero ring traces for each arm
(`B.json`, `D.json`, `E.json` and `F.json`) in that directory. Run
`python3 -B research/four/analyze.py` to check the archived [results](results.csv),
count connected runs, compare early and late agreement, and count paired
wins. Add `--local` to analyze the new run. See [rules.txt](rules.txt) for the shared instructions and
[players](players/) for the submitted policies.
