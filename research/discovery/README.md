# Discovery in Spark Forest

This is an offline simulation with stochastic rule-based agents. Python 3.13.1 produced
[the recorded estimates](results.md) from [the archived measurements](runs.csv).
Run `python3 -B research/discovery/summarize.py` from the project root to check those estimates.

To inspect individual decisions, run `python3 -B research/discovery/run.py` and then
`python3 -B research/discovery/summarize.py --local`. Both write under
`state/research/discovery/`. The simulator generates `trace-A.json` through `trace-D.json`
for seed zero of the base profile. These files can be regenerated locally.

## Design

Each scenario uses 200 paired seeds (0–199). Each seed supplies identical simultaneous title proposals, shuffled guess decks, turn order and per-agent per-round random streams across the four conditions. Separate populations, records and resources prevent information crossing between conditions. Each forest is one observation. No account, live save, browser, external model, production memory kernel or server is involved.

All conditions use Spark Forest's World.find, valid_title, action resolution, change detection, fire stages and log consumption. The experiment supplies local event lists, vocabulary, simulated provenance and a controller. The shipped game has shared grammar. A construction here is a reusable word pair with a fixed two-action meaning. There is no parsing, correction or composition.

- A provides exact names, local Chronicles and local vocabulary. Home records are visible each turn. Finding another place reveals its records and visiting to help refreshes them.
- B adds the name of the contributor's home and the source clearing of a used construction to records.
- C adds all invented constructions to B, immediately usable everywhere. Using one creates a local record with provenance. Merely seeing the vocabulary does not count as contact.
- D adds the closest unseen title by Manhattan distance on the game grid to B when searching without following a source. Ties follow settlement order. This tests geographic proximity, not spelling similarity.

Each of 12 safe clearings starts lit with three logs. Each resident has 16 turns. Twice, all residents are replaced by newcomers with no private knowledge. Fires, supplies, names and records persist. A storm removes furnishings at each replacement, giving successors the same reasons to reuse language. Each round advances the clock 120 seconds. All agents aim to explore, keep fires lit, furnish homes and help others.

One turn buys a lookup, invention, action or wait. Agents explore with probability 30%, following an available source first or a nearby tip with 80% probability, otherwise trying a shuffled unseen title. An already suggested title never earns blind credit. The common prior is a list of 96 plausible titles, with no occupancy information. Duplicate first choices receive unused titles. On other turns agents prioritize fire, then a randomly chosen missing furnishing pair. They help a known place in need with probability 35% or when their home is done. The controller checks need at known places without a separate turn cost. At embers agents feed the fire if possible. For other tasks they use a known applicable construction 90% of the time. Without one they invent with 55% probability. Otherwise they take one primitive action. Each meaning has 16 equiprobable possible expressions.

Sensitivity runs change one assumption each. Quiet halves exploration. Narrow halves the title pool. Creative permits invention on 20% of decisions with an available construction, leaving 80% for reuse. Stable removes storms. These are exploratory comparisons. The stable version was piloted first. Storms were added to avoid measuring later conventions almost exclusively on hearth tasks. Scenarios reuse seeds and are not independent replications of one another.

## Reading the measurements

- Blind successes count previously unseen exact matches per agent. Independent title convergence counts unordered pairs of identical initial proposals before exposure. Matching across arms makes this a balance check. Later renaming is outside the model.
- Contact is the first successful lookup of another home, irrespective of route. Unreached forests receive round 49. Isolation means no incoming or outgoing successful lookup to date.
- Transmission counts distinct invention–recipient pairs actually used by someone from another home. Duplicate independent inventions have separate identifiers. Diversity counts distinct surface forms used, collapsing duplicates. Reciprocity counts pairs of contemporaries that changed each other's homes in both directions.
- Agreement compares distinct speakers using the same meaning, counting each speaker–form once per generation and pooling eligible ordered pairs. Chance agreement is 6.25% under uniform independent choices. Compare first and third generations. This measures lexical coordination within a supplied template. It cannot demonstrate spontaneous syntax or place-naming traditions.
- Survival counts first-generation inventions used in generation three by a different home. Archives remain available, so this includes rediscovery. The denominator includes inventions never used by their inventor.
- Task completion is the percentage of clearing-rounds ending lit with a bench, lantern, flowers, sign, tent and rug. Lit percentage is reported separately.
- Intervals use mean paired differences plus or minus 1.96 standard errors across seeds. They describe simulation noise only. Pooled fractions divide summed numerators by summed denominators. No multiple-comparison correction or human generalization is intended.
