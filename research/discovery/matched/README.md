# What changes when the forest suggests a name?

Three pairs of six-home forests compare local vocabulary and cross-clearing provenance (B) with the same rules plus one nearby title per decision window (D). [Rules given to participants](rules.txt) · [Runner](run.py) · [Scoring](score.py) · [Results](results.csv)

| Pair | B | D | Replacement seats after seasons 2 and 4 |
|---|---|---|---|
| 1 | [alder](alder.json) | [spruce](spruce.json) | 0, 1 |
| 2 | [cedar](cedar.json) | [birch](birch.json) | 4, 3 |
| 3 | [hazel](hazel.json) | [aspen](aspen.json) | 1, 5 |

Each linked trace includes two-season decisions, starting conditions, resolved events and final state. Run `python3 -B research/discovery/matched/score.py` to recompute the CSV. The replay checks all 648 moves against full saved states, setup equality, stock limits and actual item changes. New runs use `state/research/discovery/matched/`. Use `score.py --local` to score those traces.

## Design and limits

Each forest starts with six new Codex participants in fresh conversations. At the start of seasons three and five, one previously occupied seat changes hands. Newcomers start with their home records and no remembered discoveries. Continuing players keep their conversations. Participants were told to use only their own views on a shared filesystem. Isolation relied on instructions and separate contexts. All 48 participants used the same model family.

The three setups shuffle independent ranked ballots from [the previous experiment](../seasons/README.md), accepting the first unoccupied name on each usable ballot. Matching reuses the selected titles and positions within each pair. This controls title choice instead of measuring new independent settlement naming. The 64 possible titles and 12 original ballots limit generalization.

Players submit six moves together, three per season. The second season can use discoveries and lessons made personally in the first. Other players' new actions and vocabulary become visible only at the next decision. Submitting both seasons together limits feedback, especially after a miss. No player saw pending submissions. Within each matched pair the same random stream fixes initiative for every action slot and assigns each of the six possible supply bundles to one household per season. There is no fixed direction for giving. Unused stock and furnishings expire. All fires stay safe. Each home can add at most four items alone and six with help.

Both conditions show the title of seat 3 to seat 0 from season three, local Chronicle provenance and vocabulary from known places. D adds the closest unknown title by Manhattan distance on a two-column grid, breaking ties by seat. The name still requires a lookup. A visible name may occur through multiple channels. We attribute it first to records, then the shared inscription, then suggestions. These labels measure exposure, not intent.

## Reading the CSV

Totals count credited items out of 216 per forest, a theoretical scale. Full counts six-item home-seasons out of 36. Blind hits and attempts exclude known and displayed names. First contact uses action slots 1–18, with 19 reserved for no hit. Isolated means a home with no successful lookup going either direction. Undiscovered counts homes with no incoming lookup. Contact and isolation use homes across all residents.

Attempted counts build/use actions addressed to another name, even after a failed lookup. Worked counts those adding items. Absent name counts attempts addressed to unoccupied titles. Help counts the actual visitor items added, and needed restricts this to materials absent from the recipient's initial supply. Returned counts pairs of actual residents contributing both ways, not necessarily in different seasons.

Transfers counts distinct expression-reference and user pairs with a successful use by someone based outside the creator's home. Forms counts distinct used spellings excluding numeric home suffixes. Inherited counts unique predecessor references successfully used by the incoming resident of that same home. Successors counts newcomers doing so at least once.

Coining, early and late agreement compare distinct speaker–form pairs between residents for the same material, reporting matches over comparable pairs. Coining counts new words absent from that player's decision view, early and late count successful uses in seasons 1–2 and 5–6. Near and far are mean Jaccard similarities between sets of material–form combinations used by residents of adjacent homes versus more distant homes. The latter two measures pool six seasons by home including replacements. Vocabulary similarity alone cannot distinguish transfer from independent choices by the same model.

## Observations

| Across three forests per condition | B | D |
|---|---:|---:|
| Paired totals out of 216, in order | 137, 138, 139 | 147, 152, 138 |
| Items out of 648 | 414 | 437 |
| Fully furnished home-seasons out of 108 | 3 | 23 |
| First contact, mean action slot | 8.7 | 3.0 |
| Unassisted hits / guesses | 5/30 | no guesses |
| Homes isolated / never discovered, of 18 | 8 / 13 | 0 / 3 |
| Effective visitor actions / attempts | 3/26 | 32/58 |
| Visitor items from unavailable materials | 6 | 52 |
| Resident pairs returning help | 0 | 2 |
| Cross-home transmissions | 0 | 14 |
| Used forms per forest | 10, 9, 7 | 9, 8, 5 |
| Late agreement, pooled | 51/111 | 72/111 |
| Newcomers reusing a predecessor's expression | 6/6 | 5/6 |

D had more completed homes in every pair, but the total item differences were +10, +14 and −1. D's third forest accumulated only five used forms and seven transmissions. Its nearby and distant vocabulary similarities were both high (0.643 and 0.625). The data do not establish distinct regional dialects.

### Why provenance rarely led to discovery

An exploratory audit counted distinct resident and undiscovered title pairs mentioned by provenance at decision time (leads). B had zero. All three effective visitor actions came from seat 0 to seat 3 after the common inscription. Cedar's first was in season six, Hazel's in season five. Two recipient and name pairs appeared in records after their last decision. D had 26 leads at decision time and two lookups attributed to records. The unshown column counts resident and name pairs present in known records at a season end while still undiscovered but never present as leads in any decision view. This audit cannot tell how residents would have acted with faster feedback.

The pilot tests a simulated information design using Spark Forest's action resolver. It does not run the production grammar or browser. Three matched pairs are descriptive. Assignment-specific preferences, simultaneous moves, limited opportunities to read new records and one model family constrain interpretation. The next test should give both conditions feedback every season and compare the baseline with a single optional nearby clue after repeated misses. Preserve a separate count of guesses before the first clue.
